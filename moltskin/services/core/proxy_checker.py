"""代理连通性、多渠道出口探测与本机直连 IP 检测（纯自研 HTTP/SOCKS5 探测 + 离线 MMDB 兜底）。"""

from __future__ import annotations

from ipaddress import ip_address
from threading import Lock
import time
from typing import Any
from urllib.parse import quote
from urllib.request import getproxies

import httpx

from . import db, geoip, workbench_location
from .proxy_settings import normalize_host
from .secret_store import decrypt

PROBE_CHANNELS: dict[str, tuple[str, ...]] = {
    "ipinfo": (
        "https://ipinfo.io/json",
        "https://ip.decodo.com/json?provider=IPinfo",
        "https://api64.ipify.org?format=json",
        "https://checkip.amazonaws.com",
    ),
    "decodo": (
        "https://ip.decodo.com/json?provider=IPinfo",
        "https://ipinfo.io/json",
        "https://api64.ipify.org?format=json",
        "https://checkip.amazonaws.com",
    ),
    "ipapi": (
        "http://ip-api.com/json/?fields=status,countryCode,regionName,city,lat,lon,timezone,query",
        "https://ipinfo.io/json",
        "https://api64.ipify.org?format=json",
    ),
    "ipify": (
        "https://api64.ipify.org?format=json",
        "https://checkip.amazonaws.com",
    ),
}

_DIRECT_CACHE_TTL_SEC = 90.0
_direct_cache_lock = Lock()
_direct_cache: dict[str, tuple[float, dict[str, Any]]] = {}


def _system_proxy_url() -> str | None:
    """Return OS-level system proxy URL (macOS scutil / Windows registry / env) matching Chromium's 系统网络."""
    try:
        proxies = getproxies()
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(proxies, dict) or not proxies:
        return None
    for key in ("https", "http", "socks5", "socks", "all"):
        raw = str(proxies.get(key) or "").strip()
        if not raw:
            continue
        if "://" not in raw:
            scheme = "socks5" if key.startswith("socks") else "http"
            raw = f"{scheme}://{raw}"
        elif raw.startswith("socks://"):
            raw = "socks5://" + raw[len("socks://") :]
        elif raw.startswith("socks5h://"):
            raw = "socks5://" + raw[len("socks5h://") :]
        elif key == "https" and raw.startswith("https://"):
            http_equiv = str(proxies.get("http") or "").strip()
            if http_equiv.startswith("http://") or "127.0.0.1" in raw or "localhost" in raw:
                raw = "http://" + raw[len("https://") :]
        return raw
    return None


def _proxy_url(
    protocol: str,
    host: str,
    port: int,
    username: str | None = None,
    password: str | None = None,
) -> str:
    scheme = (protocol or "http").strip().lower()
    if scheme == "socks5h":
        scheme = "socks5"
    if scheme not in ("http", "https", "socks5"):
        raise ValueError(f"不支持的代理协议：{protocol}")
    clean_host = normalize_host(host)
    if ":" in clean_host and not clean_host.startswith("["):
        clean_host = f"[{clean_host}]"
    if not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError("代理端口范围无效")
    auth = ""
    if username:
        enc_user = quote(username, safe="")
        enc_pass = quote(password or "", safe="")
        auth = f"{enc_user}:{enc_pass}@" if password is not None else f"{enc_user}@"
    return f"{scheme}://{auth}{clean_host}:{port}"


def _str_field(val: Any) -> str | None:
    if isinstance(val, str) and val.strip():
        return val.strip()
    return None


_DATACENTER_KEYWORDS: tuple[str, ...] = (
    "amazon", "aws", "digitalocean", "vultr", "choopa", "linode", "akamai connected cloud",
    "hetzner", "ovh", "contabo", "google cloud", "google llc", "microsoft", "azure",
    "alibaba", "aliyun", "tencent", "oracle", "datacamp", "m247", "tzulo", "psychz",
    "sharktech", "zenlayer", "cogent", "leaseweb", "hostinger", "kamatera", "upcloud",
    "constant company", "velia.net", "melbicom", "latitude.sh", "equinix",
    "cloudflare", "packethub", "cdn77", "serverius", "frantech", "buyvm", "gcore",
    "racknerd", "hostwinds", "bandwagon", "it7", "hetzner", "scaleway", "vultr",
    "ionos", "choopa", "colocrossing", "quadranet", "multacom", "hosthatch",
)


def classify_ip_org(org: str | None) -> tuple[str, str]:
    """Classify ASN / ISP organization string into `(ip_type, ip_type_label)`."""
    clean = (org or "").strip()
    if not clean:
        return ("unknown", "待识别网络类型")
    low = clean.lower()
    if any(kw in low for kw in _DATACENTER_KEYWORDS):
        return ("datacenter", "云服务器 / 机房 IP")
    return ("residential_isp", "本土宽带 / ISP")


def _parse_probe_response(response: httpx.Response) -> dict[str, Any]:
    text = response.text.strip()
    if not text:
        raise ValueError("探测接口返回空内容")
    if text.startswith("{"):
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError("探测接口 JSON 响应无效")

        # Support both flat IPinfo / ip-api payloads AND nested Decodo payloads:
        # e.g. {"ip": {"ip": "48.45.79.140"}, "country": {"code": "US"}, "city": {"name": "..."}, "location": {...}}
        ip_field = payload.get("ip")
        if isinstance(ip_field, dict):
            raw_ip = str(ip_field.get("ip") or ip_field.get("address") or "").strip()
        else:
            raw_ip = str(ip_field or payload.get("query") or payload.get("origin") or "").strip()
        if "," in raw_ip:
            raw_ip = raw_ip.split(",", 1)[0].strip()
        exit_ip = str(ip_address(raw_ip))

        country_field = payload.get("country")
        if isinstance(country_field, dict):
            country = _str_field(country_field.get("code") or country_field.get("iso_code"))
        else:
            country = _str_field(country_field) or _str_field(payload.get("countryCode"))
            if country and len(country) > 2 and isinstance(payload.get("country_code"), str):
                country = _str_field(payload.get("country_code"))

        region_field = payload.get("region")
        if isinstance(region_field, dict):
            region = _str_field(region_field.get("name") or region_field.get("code"))
        else:
            region = _str_field(region_field) or _str_field(payload.get("regionName"))

        city_field = payload.get("city")
        if isinstance(city_field, dict):
            city = _str_field(city_field.get("name"))
        else:
            city = _str_field(city_field)

        location_obj = payload.get("location") if isinstance(payload.get("location"), dict) else {}
        timezone = (
            _str_field(payload.get("timezone"))
            or _str_field(location_obj.get("time_zone"))
            or _str_field(location_obj.get("timezone"))
        )

        coords = geoip.parse_loc_pair(payload.get("loc"))
        if coords is None:
            lat = payload.get("lat") if payload.get("lat") is not None else location_obj.get("latitude")
            lon = payload.get("lon") if payload.get("lon") is not None else location_obj.get("longitude")
            if isinstance(lat, (int, float)) and isinstance(lon, (int, float)):
                coords = geoip.parse_loc_pair(f"{lat},{lon}")

        asn_obj = payload.get("asn") if isinstance(payload.get("asn"), dict) else {}
        isp_org = (
            _str_field(payload.get("org"))
            or _str_field(payload.get("isp"))
            or _str_field(payload.get("as"))
            or _str_field(asn_obj.get("name"))
        )

        return {
            "exit_ip": exit_ip,
            "country": country.upper() if country and len(country) == 2 else country,
            "region": region,
            "city": city,
            "timezone": timezone,
            "coords": coords,
            "isp_org": isp_org,
        }
    exit_ip = str(ip_address(text.splitlines()[0].strip()))
    return {"exit_ip": exit_ip, "country": None, "region": None, "city": None, "timezone": None, "coords": None, "isp_org": None}


def _probe_urls_for_channel(channel: str | None) -> list[str]:
    selected = (channel or "").strip().lower()
    if selected and selected in PROBE_CHANNELS:
        return list(PROBE_CHANNELS[selected])
    configured = str(db.get_setting("proxy_check_url", "https://ipinfo.io/json") or "https://ipinfo.io/json").strip()
    defaults = PROBE_CHANNELS["ipinfo"]
    return [configured] + [u for u in defaults if u != configured]


def _enrich_with_local_geo(parsed: dict[str, Any], latency_ms: int) -> dict[str, Any]:
    exit_ip = parsed["exit_ip"]
    country = parsed.get("country")
    region = parsed.get("region")
    city = parsed.get("city")
    timezone = parsed.get("timezone")
    coords = parsed.get("coords")

    local_geo: dict[str, Any] = {}
    try:
        local_geo = workbench_location.lookup(exit_ip)
    except Exception:  # noqa: BLE001
        local_geo = {}

    if local_geo:
        country = country or local_geo.get("country")
        region = region or local_geo.get("region")
        city = city or local_geo.get("city")
        timezone = timezone or local_geo.get("timezone")
        if coords is None:
            coords = geoip.parse_loc_pair(local_geo.get("loc"))

    locale = geoip.locale_for_country(country) or None
    latitude = coords[0] if coords is not None else None
    longitude = coords[1] if coords is not None else None
    isp_org = parsed.get("isp_org")
    ip_type, ip_type_label = classify_ip_org(isp_org)

    return {
        "status": "slow" if latency_ms > 3000 else "ok",
        "exit_ip": exit_ip,
        "country": country,
        "region": region,
        "city": city,
        "timezone": timezone,
        "locale": locale,
        "latitude": latitude,
        "longitude": longitude,
        "latency_ms": latency_ms,
        "isp_org": isp_org,
        "ip_type": ip_type,
        "ip_type_label": ip_type_label,
        "error": None,
    }


def check_proxy(
    protocol: str,
    host: str,
    port: int,
    username: str | None = None,
    password: str | None = None,
    *,
    channel: str | None = None,
) -> dict[str, Any]:
    failed: dict[str, Any] = {
        "status": "failed",
        "exit_ip": None,
        "country": None,
        "region": None,
        "city": None,
        "timezone": None,
        "locale": None,
        "latitude": None,
        "longitude": None,
        "latency_ms": None,
        "error": None,
    }
    try:
        plain_password = decrypt(password)
        proxy_url = _proxy_url(protocol, host, int(port), username or None, plain_password)
    except ValueError as exc:
        failed["error"] = str(exc)
        return failed

    probe_urls = _probe_urls_for_channel(channel)
    parsed: dict[str, Any] | None = None
    last_error: str | None = None
    latency_ms: int | None = None

    try:
        with httpx.Client(
            proxy=proxy_url,
            timeout=12.0,
            trust_env=False,
            follow_redirects=True,
            headers={"Accept": "application/json", "User-Agent": "curl/8.7.1"},
        ) as client:
            for url in probe_urls:
                started = time.perf_counter()
                try:
                    resp = client.get(url)
                    resp.raise_for_status()
                    parsed = _parse_probe_response(resp)
                    latency_ms = int((time.perf_counter() - started) * 1000)
                    break
                except Exception as exc:  # noqa: BLE001
                    last_error = str(exc)
    except Exception as exc:  # noqa: BLE001
        failed["error"] = str(exc)
        return failed

    if parsed is None or latency_ms is None:
        failed["error"] = last_error or "代理探测失败"
        return failed

    return _enrich_with_local_geo(parsed, latency_ms)


def check_direct_ip(*, channel: str = "ipinfo", force_refresh: bool = False) -> dict[str, Any]:
    """Probe the host machine's system-network public exit IP & country (respecting OS system proxy)."""
    chan = (channel or "ipinfo").strip().lower() or "ipinfo"
    sys_proxy = _system_proxy_url()
    cache_key = f"{chan}|{sys_proxy or 'direct'}"
    now = time.monotonic()
    if not force_refresh:
        with _direct_cache_lock:
            cached = _direct_cache.get(cache_key)
            if cached and (now - cached[0]) < _DIRECT_CACHE_TTL_SEC:
                return dict(cached[1])

    probe_urls = _probe_urls_for_channel(chan)
    parsed: dict[str, Any] | None = None
    last_error: str | None = None
    latency_ms: int | None = None
    proxy_candidates: list[str | None] = [sys_proxy, None] if sys_proxy else [None]

    for candidate_proxy in proxy_candidates:
        if parsed is not None:
            break
        try:
            client_kwargs: dict[str, Any] = {
                "timeout": 4.5,
                "trust_env": False,
                "follow_redirects": True,
                "headers": {"Accept": "application/json", "User-Agent": "curl/8.7.1"},
            }
            if candidate_proxy:
                client_kwargs["proxy"] = candidate_proxy
            with httpx.Client(**client_kwargs) as client:
                for url in probe_urls:
                    started = time.perf_counter()
                    try:
                        resp = client.get(url)
                        resp.raise_for_status()
                        parsed = _parse_probe_response(resp)
                        latency_ms = int((time.perf_counter() - started) * 1000)
                        break
                    except Exception as exc:  # noqa: BLE001
                        last_error = str(exc)
        except Exception as exc:  # noqa: BLE001
            last_error = str(exc)

    if parsed is None or latency_ms is None:
        return {
            "status": "failed",
            "exit_ip": None,
            "country": None,
            "region": None,
            "city": None,
            "timezone": None,
            "locale": None,
            "latitude": None,
            "longitude": None,
            "latency_ms": None,
            "error": last_error or "无法探测本机公网出口 IP",
        }

    result = _enrich_with_local_geo(parsed, latency_ms)
    with _direct_cache_lock:
        if result["status"] in ("ok", "slow"):
            _direct_cache[cache_key] = (time.monotonic(), dict(result))
    return result


def check_and_save(proxy: dict[str, Any], *, channel: str | None = None) -> dict[str, Any]:
    result = check_proxy(
        proxy["protocol"],
        proxy["host"],
        proxy["port"],
        proxy.get("username"),
        proxy.get("password"),
        channel=channel,
    )
    language = geoip.locale_for_country(result.get("country"), result.get("locale"))
    with db.session() as conn:
        conn.execute(
            "UPDATE proxies SET status=?, exit_ip=?, country=?, timezone=?, latitude=?, longitude=?, "
            "latency_ms=?, last_checked_at=?, updated_at=? WHERE id=?",
            (
                result["status"],
                result["exit_ip"],
                result["country"],
                result["timezone"],
                result["latitude"],
                result["longitude"],
                result["latency_ms"],
                db.now(),
                db.now(),
                proxy["id"],
            ),
        )
        # Keep auto-following profiles (`locale_auto = 1`) synchronized whenever the proxy's
        # exit region changes (e.g. rotating residential or switched upstream node), while
        # preserving explicit operator overrides (`locale_auto = 0`).
        if result["status"] in ("ok", "slow") and (result.get("timezone") or language):
            conn.execute(
                "UPDATE profiles SET "
                "browser_timezone = CASE WHEN ? != '' THEN ? ELSE browser_timezone END, "
                "browser_language = CASE WHEN ? != '' THEN ? ELSE browser_language END, "
                "updated_at = ? "
                "WHERE proxy_id = ? AND engine = 'chromium' AND COALESCE(locale_auto, 1) = 1",
                (
                    result.get("timezone") or "",
                    result.get("timezone") or "",
                    language or "",
                    language or "",
                    db.now(),
                    proxy["id"],
                ),
            )
    result["id"] = proxy["id"]
    return result
