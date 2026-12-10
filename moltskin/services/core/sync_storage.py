"""Zero-dependency team sync storage backends: S3-compatible (SigV4), WebDAV, and Shared Folder.

Features:
- Persistent HTTP connection pooling (reuses TCP/TLS sessions across batch sync operations)
- Bounded automatic retries with exponential backoff on transient network / 429 / 5xx errors
- Structured S3 XML error parsing (AccessDenied, NoSuchBucket, SignatureDoesNotMatch, etc.)
- XXE / DOCTYPE rejection on all remote XML responses
- Symlink-escape & path-traversal guards on local shared folders
"""

from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import os
import posixpath
import threading
import time
import uuid
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote, urlparse
from xml.etree import ElementTree as ET

import httpx

_TRANSIENT_HTTP_STATUS = frozenset({408, 425, 429, 500, 502, 503, 504})
_MAX_RETRIES = 3
_S3_ERROR_HINTS = {
    "AccessDenied": "存储桶访问被拒绝，请检查 Access Key 读写权限",
    "InvalidAccessKeyId": "Access Key ID 无效或不存在",
    "SignatureDoesNotMatch": "签名校验失败，请检查 Secret Access Key、Region 或 Path-Style 设置",
    "NoSuchBucket": "指定的存储桶（Bucket）不存在，请先在云端创建",
    "PermanentRedirect": "存储桶区域或 Endpoint 不匹配，请核对 Endpoint 与 Region",
    "AuthorizationHeaderMalformed": "Region 参数与存储桶所在区域不匹配",
}


class SyncStorageError(RuntimeError):
    """Raised when a remote or shared sync storage operation fails."""


def _clean_rel_key(key: str) -> str:
    raw = str(key or "").replace("\\", "/").strip("/")
    if not raw:
        raise SyncStorageError("存储对象路径不能为空")
    parts = [p for p in raw.split("/") if p]
    if any(p in (".", "..") for p in parts):
        raise SyncStorageError("存储对象路径包含非法目录穿越段")
    return "/".join(parts)


def _clean_prefix(prefix: str) -> str:
    raw = str(prefix or "").replace("\\", "/").strip("/")
    if not raw:
        return ""
    parts = [p for p in raw.split("/") if p and p not in (".", "..")]
    return "/".join(parts)


def _validate_http_url(url: str, label: str) -> str:
    clean = str(url or "").strip().rstrip("/")
    parsed = urlparse(clean)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise SyncStorageError(f"{label} 必须是有效的 http:// 或 https:// 地址")
    return clean


def _safe_xml_parse(raw: bytes, context_label: str) -> ET.Element:
    head = raw[:4096].upper()
    if b"<!DOCTYPE" in head or b"<!ENTITY" in head:
        raise SyncStorageError(f"{context_label} 包含不安全的 XML 实体声明，已拒绝解析")
    try:
        return ET.fromstring(raw)
    except ET.ParseError as exc:
        raise SyncStorageError(f"{context_label} 响应 XML 无效：{exc}") from exc


def _parse_s3_error(resp: httpx.Response, action: str) -> str:
    code = ""
    msg = ""
    if resp.content and b"<" in resp.content[:256]:
        try:
            root = _safe_xml_parse(resp.content, "S3 错误响应")
            for el in root.iter():
                if el.tag.endswith("}Code") or el.tag == "Code":
                    code = (el.text or "").strip()
                elif el.tag.endswith("}Message") or el.tag == "Message":
                    msg = (el.text or "").strip()
        except SyncStorageError:
            pass
    hint = _S3_ERROR_HINTS.get(code)
    if hint:
        return f"S3 {action}失败：{hint}（{code}，HTTP {resp.status_code}）"
    if code or msg:
        detail = f"{code}: {msg}" if (code and msg) else (code or msg)
        return f"S3 {action}失败（HTTP {resp.status_code}）：{detail[:160]}"
    return f"S3 {action}失败（HTTP {resp.status_code}）"


def _request_with_retry(fn, label: str) -> httpx.Response:
    last_exc: Exception | None = None
    for attempt in range(_MAX_RETRIES):
        try:
            resp = fn()
            if resp.status_code in _TRANSIENT_HTTP_STATUS and attempt + 1 < _MAX_RETRIES:
                time.sleep(0.25 * (2**attempt))
                continue
            return resp
        except httpx.HTTPError as exc:
            last_exc = exc
            if attempt + 1 < _MAX_RETRIES:
                time.sleep(0.25 * (2**attempt))
                continue
    raise SyncStorageError(f"{label}网络请求失败：{last_exc}") from last_exc


class SyncStorageBackend(ABC):
    """Minimal object-store abstraction shared by Local Folder, WebDAV, and S3 SigV4."""

    def close(self) -> None:
        return None

    def __enter__(self) -> SyncStorageBackend:
        return self

    def __exit__(self, *_exc) -> None:
        self.close()

    @abstractmethod
    def get_bytes(self, key: str) -> bytes | None:
        """Return object bytes or None if the object does not exist (404)."""

    @abstractmethod
    def put_bytes(self, key: str, data: bytes, *, content_type: str = "application/octet-stream") -> None:
        """Create or overwrite an object."""

    @abstractmethod
    def delete(self, key: str) -> None:
        """Delete an object if it exists (idempotent on 404)."""

    @abstractmethod
    def list_keys(self, prefix: str = "") -> list[str]:
        """Return relative object keys beneath ``prefix``."""

    def test_connection(self) -> dict[str, Any]:
        """Verify read/write/delete connectivity using a temporary probe object."""
        probe_key = f".moltskin-probe-{uuid.uuid4().hex[:10]}.tmp"
        payload = b"moltskin-sync-ok"
        try:
            self.put_bytes(probe_key, payload, content_type="text/plain")
            got = self.get_bytes(probe_key)
            if got != payload:
                raise SyncStorageError("读写校验不一致，请检查存储权限或网络代理")
        finally:
            try:
                self.delete(probe_key)
            except Exception:  # noqa: BLE001
                pass
        return {"ok": True}


# ---------------------------------------------------------------------------
# 1. Shared Local Folder / SMB / iCloud / OneDrive / Syncthing directory
# ---------------------------------------------------------------------------


class LocalFolderStorage(SyncStorageBackend):
    def __init__(self, root_dir: str | Path, *, prefix: str = ""):
        raw = str(root_dir or "").strip()
        if not raw:
            raise SyncStorageError("请填写共享同步目录路径")
        base = Path(raw).expanduser().resolve()
        sub = _clean_prefix(prefix)
        self.root = (base / sub).resolve() if sub else base
        try:
            self.root.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise SyncStorageError(f"无法访问或创建同步目录（{self.root}）：{exc}") from exc

    def _resolve_path(self, key: str) -> Path:
        rel = _clean_rel_key(key)
        raw_target = self.root / rel
        # Guard against symlinks inside the sync directory redirecting outside self.root
        cur = self.root
        for part in Path(rel).parts:
            cur = cur / part
            if cur.is_symlink():
                raise SyncStorageError("同步目录内存在符号链接，已拒绝访问以防路径穿越")
        target = raw_target.resolve()
        try:
            target.relative_to(self.root)
        except ValueError as exc:
            raise SyncStorageError("目标路径超出同步目录边界") from exc
        return target

    def get_bytes(self, key: str) -> bytes | None:
        path = self._resolve_path(key)
        if not path.is_file():
            return None
        try:
            return path.read_bytes()
        except OSError as exc:
            raise SyncStorageError(f"读取同步文件失败：{exc}") from exc

    def put_bytes(self, key: str, data: bytes, *, content_type: str = "application/octet-stream") -> None:
        path = self._resolve_path(key)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.parent / f".{path.name}.{uuid.uuid4().hex[:8]}.tmp"
            tmp.write_bytes(data)
            os.replace(tmp, path)
        except OSError as exc:
            raise SyncStorageError(f"写入同步文件失败：{exc}") from exc

    def delete(self, key: str) -> None:
        path = self._resolve_path(key)
        try:
            if path.is_file():
                path.unlink()
        except OSError as exc:
            raise SyncStorageError(f"删除同步文件失败：{exc}") from exc

    def list_keys(self, prefix: str = "") -> list[str]:
        clean = _clean_prefix(prefix)
        start = (self.root / clean).resolve() if clean else self.root
        if not start.exists():
            return []
        try:
            start.relative_to(self.root)
        except ValueError:
            return []
        keys: list[str] = []
        for entry in start.rglob("*"):
            if entry.is_symlink() or not entry.is_file() or entry.name.startswith("."):
                continue
            rel = entry.relative_to(self.root).as_posix()
            keys.append(rel)
        return sorted(keys)


# ---------------------------------------------------------------------------
# 2. WebDAV (Synology NAS, fnOS, Nextcloud, OwnCloud, Jianguoyun, Alist)
# ---------------------------------------------------------------------------


class WebDAVStorage(SyncStorageBackend):
    def __init__(
        self,
        base_url: str,
        *,
        username: str = "",
        password: str = "",
        prefix: str = "",
        timeout: float = 20.0,
    ):
        self.base_url = _validate_http_url(base_url, "WebDAV 地址")
        self.prefix = _clean_prefix(prefix)
        self.auth = (username, password) if (username or password) else None
        self.timeout = timeout
        self._client = httpx.Client(
            auth=self.auth,
            timeout=timeout,
            follow_redirects=True,
            limits=httpx.Limits(max_connections=8, max_keepalive_connections=6),
        )
        self._known_dirs: set[str] = set()
        self._dir_lock = threading.Lock()

    def close(self) -> None:
        try:
            self._client.close()
        except Exception:  # noqa: BLE001
            pass

    def _full_url(self, rel_key: str, *, trailing_slash: bool = False) -> str:
        rel = _clean_rel_key(rel_key) if rel_key else ""
        joined = "/".join(p for p in (self.prefix, rel) if p)
        encoded = "/".join(quote(seg, safe="") for seg in joined.split("/")) if joined else ""
        url = f"{self.base_url}/{encoded}" if encoded else self.base_url
        if trailing_slash and not url.endswith("/"):
            url += "/"
        return url

    def _ensure_dirs(self, rel_key: str) -> None:
        joined = "/".join(p for p in (self.prefix, _clean_rel_key(rel_key)) if p)
        parts = joined.split("/")[:-1]
        cur: list[str] = []
        for seg in parts:
            cur.append(quote(seg, safe=""))
            dir_key = "/".join(cur)
            with self._dir_lock:
                if dir_key in self._known_dirs:
                    continue
            dir_url = f"{self.base_url}/{dir_key}/"
            resp = _request_with_retry(lambda u=dir_url: self._client.request("MKCOL", u), "WebDAV 创建目录")
            if resp.status_code in (200, 201, 204, 301, 302, 405):
                with self._dir_lock:
                    self._known_dirs.add(dir_key)
            elif resp.status_code in (401, 403):
                raise SyncStorageError(f"WebDAV 认证或权限失败（HTTP {resp.status_code}）")

    def get_bytes(self, key: str) -> bytes | None:
        url = self._full_url(key)
        resp = _request_with_retry(lambda: self._client.get(url), "WebDAV 读取")
        if resp.status_code == 404:
            return None
        if resp.status_code >= 400:
            raise SyncStorageError(f"WebDAV 读取错误（HTTP {resp.status_code}）")
        return resp.content

    def put_bytes(self, key: str, data: bytes, *, content_type: str = "application/octet-stream") -> None:
        url = self._full_url(key)
        self._ensure_dirs(key)
        resp = _request_with_retry(
            lambda: self._client.put(url, content=data, headers={"Content-Type": content_type}),
            "WebDAV 写入",
        )
        if resp.status_code >= 400:
            raise SyncStorageError(f"WebDAV 写入错误（HTTP {resp.status_code}）")

    def delete(self, key: str) -> None:
        url = self._full_url(key)
        resp = _request_with_retry(lambda: self._client.delete(url), "WebDAV 删除")
        if resp.status_code not in (200, 202, 204, 404):
            raise SyncStorageError(f"WebDAV 删除错误（HTTP {resp.status_code}）")

    def _propfind(self, rel_dir: str, depth: str = "1") -> list[tuple[str, bool]]:
        url = self._full_url(rel_dir, trailing_slash=True)
        body = b'<?xml version="1.0" encoding="utf-8"?><d:propfind xmlns:d="DAV:"><d:prop><d:resourcetype/></d:prop></d:propfind>'
        resp = _request_with_retry(
            lambda: self._client.request(
                "PROPFIND",
                url,
                headers={"Depth": depth, "Content-Type": "application/xml; charset=utf-8"},
                content=body,
            ),
            "WebDAV 列目录",
        )
        if resp.status_code == 404:
            return []
        if resp.status_code >= 400:
            raise SyncStorageError(f"WebDAV 列目录错误（HTTP {resp.status_code}）")

        base_path = urlparse(self.base_url).path.rstrip("/")
        full_prefix = "/".join(p for p in (base_path, self.prefix) if p).strip("/")
        req_path = urlparse(url).path.rstrip("/")
        root = _safe_xml_parse(resp.content, "WebDAV PROPFIND")

        entries: list[tuple[str, bool]] = []
        for node in root.iter():
            if not (node.tag.endswith("}response") or node.tag == "response"):
                continue
            href_el = next((c for c in node.iter() if c.tag.endswith("}href") or c.tag == "href"), None)
            if href_el is None or not href_el.text:
                continue
            href_path = unquote(urlparse(href_el.text.strip()).path).rstrip("/")
            if href_path == req_path:
                continue
            is_dir = any(c.tag.endswith("}collection") or c.tag == "collection" for c in node.iter())
            clean_href = href_path.strip("/")
            if full_prefix:
                if clean_href == full_prefix:
                    continue
                if clean_href.startswith(full_prefix + "/"):
                    rel = clean_href[len(full_prefix) + 1 :]
                else:
                    continue
            else:
                rel = clean_href
            if rel:
                entries.append((rel, is_dir))
        return entries

    def list_keys(self, prefix: str = "") -> list[str]:
        clean = _clean_prefix(prefix)
        found: list[str] = []
        visited: set[str] = set()
        queue: list[str] = [clean]
        while queue:
            cur = queue.pop(0)
            if cur in visited:
                continue
            visited.add(cur)
            for rel, is_dir in self._propfind(cur, depth="1"):
                if is_dir:
                    if rel not in visited and len(visited) < 256:
                        queue.append(rel)
                elif not posixpath.basename(rel).startswith("."):
                    found.append(rel)
        return sorted(set(found))


# ---------------------------------------------------------------------------
# 3. S3-Compatible Object Storage (Cloudflare R2, Aliyun OSS, COS, MinIO, AWS S3)
# ---------------------------------------------------------------------------


def _hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _s3_signing_key(secret_key: str, date_stamp: str, region: str, service: str = "s3") -> bytes:
    k_date = _hmac_sha256(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    k_region = _hmac_sha256(k_date, region)
    k_service = _hmac_sha256(k_region, service)
    return _hmac_sha256(k_service, "aws4_request")


class S3SigV4Storage(SyncStorageBackend):
    def __init__(
        self,
        *,
        endpoint: str,
        bucket: str,
        access_key: str,
        secret_key: str,
        region: str = "auto",
        prefix: str = "",
        path_style: bool = True,
        timeout: float = 20.0,
    ):
        self.endpoint = _validate_http_url(endpoint, "S3 Endpoint")
        self.bucket = str(bucket or "").strip().strip("/")
        self.access_key = str(access_key or "").strip()
        self.secret_key = str(secret_key or "").strip()
        self.region = str(region or "auto").strip() or "auto"
        self.prefix = _clean_prefix(prefix)
        self.path_style = bool(path_style)
        self.timeout = timeout
        if not self.bucket:
            raise SyncStorageError("请填写存储桶名称（Bucket）")
        if not self.access_key or not self.secret_key:
            raise SyncStorageError("请填写 Access Key ID 与 Secret Access Key")
        self._client = httpx.Client(
            timeout=timeout,
            follow_redirects=True,
            limits=httpx.Limits(max_connections=8, max_keepalive_connections=6),
        )

    def close(self) -> None:
        try:
            self._client.close()
        except Exception:  # noqa: BLE001
            pass

    def _object_key(self, rel_key: str) -> str:
        rel = _clean_rel_key(rel_key)
        return f"{self.prefix}/{rel}" if self.prefix else rel

    def _build_request_url_and_host(self, object_key: str = "") -> tuple[str, str, str]:
        parsed = urlparse(self.endpoint)
        scheme = parsed.scheme
        netloc = parsed.netloc
        base_path = parsed.path.rstrip("/")
        enc_key = "/".join(quote(seg, safe="-_.~") for seg in object_key.split("/")) if object_key else ""
        if self.path_style:
            canonical_uri = f"{base_path}/{quote(self.bucket, safe='-_.~')}"
            if enc_key:
                canonical_uri += f"/{enc_key}"
            host_header = netloc
            url = f"{scheme}://{netloc}{canonical_uri}"
        else:
            host_header = f"{self.bucket}.{netloc}"
            canonical_uri = f"{base_path}/{enc_key}" if enc_key else (base_path or "/")
            url = f"{scheme}://{host_header}{canonical_uri}"
        if not canonical_uri.startswith("/"):
            canonical_uri = "/" + canonical_uri
        return url, host_header, canonical_uri

    def _signed_headers(
        self,
        method: str,
        canonical_uri: str,
        host_header: str,
        *,
        query_params: list[tuple[str, str]] | None = None,
        payload: bytes = b"",
        content_type: str | None = None,
    ) -> dict[str, str]:
        now = dt.datetime.now(dt.timezone.utc)
        amz_date = now.strftime("%Y%m%dT%H%M%SZ")
        date_stamp = now.strftime("%Y%m%d")
        payload_hash = hashlib.sha256(payload).hexdigest()

        canonical_query = "&".join(
            f"{quote(k, safe='-_.~')}={quote(v, safe='-_.~')}"
            for k, v in sorted(query_params or [])
        )
        hdrs: dict[str, str] = {
            "host": host_header,
            "x-amz-content-sha256": payload_hash,
            "x-amz-date": amz_date,
        }
        if content_type:
            hdrs["content-type"] = content_type

        sorted_keys = sorted(hdrs.keys())
        canonical_headers = "".join(f"{k}:{hdrs[k].strip()}\n" for k in sorted_keys)
        signed_header_names = ";".join(sorted_keys)
        canonical_request = "\n".join(
            [method.upper(), canonical_uri, canonical_query, canonical_headers, signed_header_names, payload_hash]
        )
        credential_scope = f"{date_stamp}/{self.region}/s3/aws4_request"
        string_to_sign = "\n".join(
            [
                "AWS4-HMAC-SHA256",
                amz_date,
                credential_scope,
                hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
            ]
        )
        signing_key = _s3_signing_key(self.secret_key, date_stamp, self.region)
        signature = hmac.new(signing_key, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
        auth_header = (
            f"AWS4-HMAC-SHA256 Credential={self.access_key}/{credential_scope}, "
            f"SignedHeaders={signed_header_names}, Signature={signature}"
        )
        out = {
            "Authorization": auth_header,
            "x-amz-content-sha256": payload_hash,
            "x-amz-date": amz_date,
        }
        if content_type:
            out["Content-Type"] = content_type
        return out

    def get_bytes(self, key: str) -> bytes | None:
        obj_key = self._object_key(key)
        url, host, uri = self._build_request_url_and_host(obj_key)
        resp = _request_with_retry(
            lambda: self._client.get(url, headers=self._signed_headers("GET", uri, host)),
            "S3 读取",
        )
        if resp.status_code == 404:
            return None
        if resp.status_code >= 400:
            raise SyncStorageError(_parse_s3_error(resp, "读取"))
        return resp.content

    def put_bytes(self, key: str, data: bytes, *, content_type: str = "application/octet-stream") -> None:
        obj_key = self._object_key(key)
        url, host, uri = self._build_request_url_and_host(obj_key)
        resp = _request_with_retry(
            lambda: self._client.put(
                url,
                content=data,
                headers=self._signed_headers("PUT", uri, host, payload=data, content_type=content_type),
            ),
            "S3 写入",
        )
        if resp.status_code >= 400:
            raise SyncStorageError(_parse_s3_error(resp, "写入"))

    def delete(self, key: str) -> None:
        obj_key = self._object_key(key)
        url, host, uri = self._build_request_url_and_host(obj_key)
        resp = _request_with_retry(
            lambda: self._client.delete(url, headers=self._signed_headers("DELETE", uri, host)),
            "S3 删除",
        )
        if resp.status_code not in (200, 202, 204, 404):
            raise SyncStorageError(_parse_s3_error(resp, "删除"))

    def list_keys(self, prefix: str = "") -> list[str]:
        clean_sub = _clean_prefix(prefix)
        full_prefix = "/".join(p for p in (self.prefix, clean_sub) if p)
        if full_prefix and not full_prefix.endswith("/"):
            full_prefix += "/"
        keys: list[str] = []
        token: str | None = None

        for _ in range(25):
            params: list[tuple[str, str]] = [("list-type", "2")]
            if full_prefix:
                params.append(("prefix", full_prefix))
            if token:
                params.append(("continuation-token", token))
            url, host, uri = self._build_request_url_and_host("")
            query_str = "&".join(f"{quote(k, safe='-_.~')}={quote(v, safe='-_.~')}" for k, v in sorted(params))
            resp = _request_with_retry(
                lambda q=query_str, p=params: self._client.get(
                    f"{url}?{q}",
                    headers=self._signed_headers("GET", uri, host, query_params=p),
                ),
                "S3 列举对象",
            )
            if resp.status_code >= 400:
                raise SyncStorageError(_parse_s3_error(resp, "列举对象"))
            root = _safe_xml_parse(resp.content, "S3 ListObjectsV2")
            for elem in root.iter():
                if elem.tag.endswith("}Key") or elem.tag == "Key":
                    k = (elem.text or "").strip()
                    if not k or k.endswith("/"):
                        continue
                    rel = k[len(self.prefix) + 1 :] if (self.prefix and k.startswith(self.prefix + "/")) else k
                    if rel and not posixpath.basename(rel).startswith("."):
                        keys.append(rel)
            is_trunc = next(
                (
                    (e.text or "").strip().lower() == "true"
                    for e in root.iter()
                    if e.tag.endswith("}IsTruncated") or e.tag == "IsTruncated"
                ),
                False,
            )
            next_tok = next(
                (
                    (e.text or "").strip()
                    for e in root.iter()
                    if e.tag.endswith("}NextContinuationToken") or e.tag == "NextContinuationToken"
                ),
                "",
            )
            if is_trunc and next_tok:
                token = next_tok
            else:
                break
        return sorted(set(keys))


def build_storage(cfg: dict[str, Any]) -> SyncStorageBackend:
    """Instantiate the configured SyncStorageBackend from decrypted config dict."""
    provider = str(cfg.get("provider") or "").strip().lower()
    prefix = str(cfg.get("prefix") or "moltskin-team").strip()
    if provider == "local":
        return LocalFolderStorage(str(cfg.get("local_dir") or ""), prefix=prefix)
    if provider == "webdav":
        return WebDAVStorage(
            str(cfg.get("webdav_url") or ""),
            username=str(cfg.get("webdav_user") or ""),
            password=str(cfg.get("webdav_password") or ""),
            prefix=prefix,
        )
    if provider == "s3":
        return S3SigV4Storage(
            endpoint=str(cfg.get("s3_endpoint") or ""),
            bucket=str(cfg.get("s3_bucket") or ""),
            access_key=str(cfg.get("s3_access_key") or ""),
            secret_key=str(cfg.get("s3_secret_key") or ""),
            region=str(cfg.get("s3_region") or "auto"),
            prefix=prefix,
            path_style=bool(cfg.get("s3_path_style", True)),
        )
    raise SyncStorageError("请先选择有效的团队同步存储类型（S3 兼容 / WebDAV / 共享目录）")
