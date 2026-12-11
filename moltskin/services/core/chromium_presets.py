"""Self-consistent real-world Chromium fingerprint bundle generator."""

from __future__ import annotations

import os
import random
from typing import Any

from moltskin._chromium import native as chromium_native
from moltskin._platforms import current as host_platform

from . import config, geoip

# Curated real-world hardware templates verified against official vendor spec
# sheets (Apple Silicon CPU core counts & Retina HiDPI @2 scales; Windows D3D11
# GPU + CPU pairings). Same-host native OS templates provide full Metal/D3D11 +
# host font rasterization consistency; cross-OS templates are explicitly flagged
# as compatibility simulations.
_MACOS_TEMPLATES: tuple[dict[str, Any], ...] = (
    {
        "label": "MacBook Air 13\" (Apple M1 · 8核 / 8GB)",
        "chromium_platform": "macos:14.6.0:arm64",
        "chromium_webgl": "Apple M1|Google Inc. (Apple)|ANGLE (Apple, ANGLE Metal Renderer: Apple M1, Unspecified Version)",
        "concurrency_choices": (8,),
        "memory_choices": (8,),
        "screen_window_pairs": (
            ("1440x900x24@2", "1280x800"),
            ("1920x1080x24@2", "1440x900"),
            ("2560x1440x24@1", "1440x900"),
        ),
    },
    {
        "label": "MacBook Air 13.6\" (Apple M2 · 8核 / 8-16GB)",
        "chromium_platform": "macos:14.6.0:arm64",
        "chromium_webgl": "Apple M2|Google Inc. (Apple)|ANGLE (Apple, ANGLE Metal Renderer: Apple M2, Unspecified Version)",
        "concurrency_choices": (8,),
        "memory_choices": (8,),
        "screen_window_pairs": (
            ("1470x956x24@2", "1280x800"),
            ("1440x900x24@2", "1280x800"),
            ("2560x1440x24@2", "1440x900"),
        ),
    },
    {
        "label": "MacBook Pro 14\"/16\" (Apple M1 Pro · 8/10核 / 16GB+)",
        "chromium_platform": "macos:14.6.0:arm64",
        "chromium_webgl": "Apple M1 Pro|Google Inc. (Apple)|ANGLE (Apple, ANGLE Metal Renderer: Apple M1 Pro, Unspecified Version)",
        "concurrency_choices": (8, 10),
        "memory_choices": (8,),
        "screen_window_pairs": (
            ("1512x982x24@2", "1280x800"),
            ("1728x1117x24@2", "1440x900"),
            ("2560x1440x24@2", "1920x1080"),
        ),
    },
    {
        "label": "MacBook Pro 14\"/16\" (Apple M2 Pro · 10/12核 / 16GB+)",
        "chromium_platform": "macos:14.6.0:arm64",
        "chromium_webgl": "Apple M2 Pro|Google Inc. (Apple)|ANGLE (Apple, ANGLE Metal Renderer: Apple M2 Pro, Unspecified Version)",
        "concurrency_choices": (10, 12),
        "memory_choices": (8,),
        "screen_window_pairs": (
            ("1512x982x24@2", "1280x800"),
            ("1728x1117x24@2", "1440x900"),
            ("2560x1440x24@2", "1920x1080"),
        ),
    },
    {
        "label": "MacBook Air / Pro (Apple M3 · 8核 / 8-16GB)",
        "chromium_platform": "macos:14.6.0:arm64",
        "chromium_webgl": "Apple M3|Google Inc. (Apple)|ANGLE (Apple, ANGLE Metal Renderer: Apple M3, Unspecified Version)",
        "concurrency_choices": (8,),
        "memory_choices": (8,),
        "screen_window_pairs": (
            ("1470x956x24@2", "1280x800"),
            ("1512x982x24@2", "1280x800"),
            ("1920x1080x24@2", "1440x900"),
        ),
    },
    {
        "label": "MacBook Pro 14\"/16\" (Apple M3 Pro · 11/12核 / 18GB+)",
        "chromium_platform": "macos:14.6.0:arm64",
        "chromium_webgl": "Apple M3 Pro|Google Inc. (Apple)|ANGLE (Apple, ANGLE Metal Renderer: Apple M3 Pro, Unspecified Version)",
        "concurrency_choices": (11, 12),
        "memory_choices": (8,),
        "screen_window_pairs": (
            ("1512x982x24@2", "1280x800"),
            ("1728x1117x24@2", "1440x900"),
            ("2560x1440x24@2", "1920x1080"),
        ),
    },
    {
        "label": "MacBook Pro / Mac mini (Apple M4 · 10核 / 16GB+)",
        "chromium_platform": "macos:14.6.0:arm64",
        "chromium_webgl": "Apple M4|Google Inc. (Apple)|ANGLE (Apple, ANGLE Metal Renderer: Apple M4, Unspecified Version)",
        "concurrency_choices": (10,),
        "memory_choices": (8,),
        "screen_window_pairs": (
            ("1512x982x24@2", "1280x800"),
            ("1920x1080x24@2", "1440x900"),
            ("2560x1440x24@2", "1920x1080"),
        ),
    },
)

# Valid CPU logical core sets per Apple Silicon GPU model (for spec validation).
APPLE_SILICON_VALID_CORES: dict[str, tuple[int, ...]] = {
    "Apple M1": (8,),
    "Apple M2": (8,),
    "Apple M1 Pro": (8, 10),
    "Apple M2 Pro": (10, 12),
    "Apple M3": (8,),
    "Apple M3 Pro": (11, 12),
    "Apple M4": (8, 10),
}

_WINDOWS_TEMPLATES: tuple[dict[str, Any], ...] = (
    {
        "label": "Windows PC (Intel UHD 630 · 6-8核 / 8GB)",
        "chromium_platform": "windows:10.0.0:x86_64",
        "chromium_webgl": "Intel UHD 630|Google Inc. (Intel)|ANGLE (Intel, Intel(R) UHD Graphics 630 (0x00003E9B) Direct3D11 vs_5_0 ps_5_0, D3D11)",
        "concurrency_choices": (6, 8),
        "memory_choices": (8,),
        "screen_window_pairs": (
            ("1920x1080x24@1", "1440x900"),
            ("1920x1080x24@1.25", "1280x800"),
            ("1536x864x24@1.25", "1280x800"),
        ),
    },
    {
        "label": "Windows Laptop (Intel Iris Xe · 8/12核 / 16GB)",
        "chromium_platform": "windows:10.0.0:x86_64",
        "chromium_webgl": "Intel Iris Xe|Google Inc. (Intel)|ANGLE (Intel, Intel(R) Iris(R) Xe Graphics (0x00009A49) Direct3D11 vs_5_0 ps_5_0, D3D11)",
        "concurrency_choices": (8, 12),
        "memory_choices": (8,),
        "screen_window_pairs": (
            ("1536x864x24@1.25", "1280x800"),
            ("1920x1080x24@1.25", "1440x900"),
            ("2560x1440x24@1.25", "1440x900"),
        ),
    },
    {
        "label": "Windows Desktop (NVIDIA RTX 3060 · 12/16核 / 16GB+)",
        "chromium_platform": "windows:10.0.0:x86_64",
        "chromium_webgl": "NVIDIA GeForce RTX 3060|Google Inc. (NVIDIA)|ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 (0x00002503) Direct3D11 vs_5_0 ps_5_0, D3D11)",
        "concurrency_choices": (12, 16),
        "memory_choices": (8,),
        "screen_window_pairs": (
            ("1920x1080x24@1", "1440x900"),
            ("2560x1440x24@1", "1920x1080"),
            ("2560x1440x24@1.25", "1920x1080"),
        ),
    },
    {
        "label": "Windows Desktop (AMD Radeon RX 6600 · 12/16核 / 16GB+)",
        "chromium_platform": "windows:10.0.0:x86_64",
        "chromium_webgl": "AMD Radeon RX 6600|Google Inc. (AMD)|ANGLE (AMD, AMD Radeon RX 6600 (0x00000073) Direct3D11 vs_5_0 ps_5_0, D3D11)",
        "concurrency_choices": (12, 16),
        "memory_choices": (8,),
        "screen_window_pairs": (
            ("1920x1080x24@1", "1440x900"),
            ("2560x1440x24@1", "1920x1080"),
        ),
    },
)

_LINUX_TEMPLATES: tuple[dict[str, Any], ...] = (
    {
        "label": "Linux Workstation (8/12核 / 8GB)",
        "chromium_platform": "linux:6.8.0:x86_64",
        "chromium_webgl": "",
        "concurrency_choices": (8, 12),
        "memory_choices": (8,),
        "screen_window_pairs": (
            ("1920x1080x24@1", "1440x900"),
            ("2560x1440x24@1", "1920x1080"),
        ),
    },
)

_ANDROID_TEMPLATES: tuple[dict[str, Any], ...] = (
    {
        "label": "Android 15 · Google Pixel 9",
        "chromium_platform": "android:15.0.0:arm64",
        "chromium_webgl": "ARM Mali-G715|ARM|Mali-G715",
        "concurrency_choices": (8,),
        "memory_choices": (8,),
        "screen_window_pairs": (
            ("412x915x24@2.625", "412x915"),
            ("393x852x24@3", "393x852"),
        ),
    },
    {
        "label": "Android 14 · Galaxy S24",
        "chromium_platform": "android:14.0.0:arm64",
        "chromium_webgl": "Qualcomm Adreno 740|Qualcomm|Adreno (TM) 740",
        "concurrency_choices": (8,),
        "memory_choices": (8,),
        "screen_window_pairs": (
            ("412x915x24@2.625", "412x915"),
            ("390x844x24@3", "390x844"),
        ),
    },
)

_IOS_TEMPLATES: tuple[dict[str, Any], ...] = (
    {
        "label": "iOS 18 · iPhone 16 Pro",
        "chromium_platform": "ios:18.2:arm64",
        "chromium_webgl": "Apple GPU (iOS)|Apple Inc.|Apple GPU",
        "concurrency_choices": (6,),
        "memory_choices": (8,),
        "screen_window_pairs": (
            ("393x852x24@3", "393x852"),
            ("430x932x24@3", "430x932"),
        ),
    },
    {
        "label": "iOS 17 · iPhone 15",
        "chromium_platform": "ios:17.6:arm64",
        "chromium_webgl": "Apple GPU (iOS)|Apple Inc.|Apple GPU",
        "concurrency_choices": (6,),
        "memory_choices": (4, 8),
        "screen_window_pairs": (
            ("390x844x24@3", "390x844"),
            ("393x852x24@3", "393x852"),
        ),
    },
)

# Coherent (website language, IANA timezone) pairs used when generating a
# random profile without a checked proxy. Every language here is supported by
# config.CHROMIUM_BROWSER_LANGUAGES and aligns Chromium's default SpeechSynthesis
# voice automatically via --moltskin-locale.
_LOCALE_TIMEZONE_PAIRS: tuple[tuple[str, str], ...] = (
    ("en-US", "America/New_York"),
    ("en-US", "America/Los_Angeles"),
    ("en-US", "America/Chicago"),
    ("en-GB", "Europe/London"),
    ("ja-JP", "Asia/Tokyo"),
    ("de-DE", "Europe/Berlin"),
    ("fr-FR", "Europe/Paris"),
)


def _installed_major_version(chromium_version: str = "") -> str:
    try:
        if chromium_version:
            return chromium_version.split(".", 1)[0]
        _, default_ver, _ = chromium_native.build_catalog()
        if default_ver:
            return default_ver.split(".", 1)[0]
    except Exception:  # noqa: BLE001
        pass
    return "158"


def _reduced_user_agent(os_family: str, major: str) -> str:
    if os_family == "android":
        return (
            f"Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 "
            f"(KHTML, like Gecko) Chrome/{major}.0.0.0 Mobile Safari/537.36"
        )
    if os_family == "ios":
        return (
            f"Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 "
            f"(KHTML, like Gecko) CriOS/{major}.0.0.0 Mobile/15E148 Safari/604.1"
        )
    if os_family == "macos":
        os_token = "Macintosh; Intel Mac OS X 10_15_7"
    elif os_family == "linux":
        os_token = "X11; Linux x86_64"
    else:
        os_token = "Windows NT 10.0; Win64; x64"
    return (
        f"Mozilla/5.0 ({os_token}) AppleWebKit/537.36 "
        f"(KHTML, like Gecko) Chrome/{major}.0.0.0 Safari/537.36"
    )


def resolve_os_family(os_family: str = "auto") -> str:
    normalized = (os_family or "auto").strip().lower()
    if normalized == "auto":
        family = host_platform.family
        return family if family in ("macos", "windows", "linux") else "windows"
    if normalized == "mobile":
        # Prefer Android Chrome on Chromium so BoringSSL JA3/JA4 & HTTP/2 frames
        # match the JS fingerprint natively without WebKit TLS divergence.
        return "android"
    if normalized not in ("macos", "windows", "linux", "android", "ios"):
        raise ValueError("不支持的画像系统类型，可选 auto / mobile / macos / windows / linux / android / ios")
    return normalized


def generate_chromium_preset(
    os_family: str = "auto",
    *,
    chromium_version: str = "",
    seed: int | None = None,
    proxy_country: str = "",
    proxy_timezone: str = "",
) -> dict[str, Any]:
    """Generate a complete, spec-verified Chromium fingerprint bundle."""
    target_os = resolve_os_family(os_family)
    host_os = host_platform.family
    cross_os = bool(host_os in ("macos", "windows", "linux") and target_os != host_os)
    rng = random.Random(seed if seed is not None else int.from_bytes(os.urandom(8), "big"))
    templates = (
        _MACOS_TEMPLATES
        if target_os == "macos"
        else _LINUX_TEMPLATES
        if target_os == "linux"
        else _ANDROID_TEMPLATES
        if target_os == "android"
        else _IOS_TEMPLATES
        if target_os == "ios"
        else _WINDOWS_TEMPLATES
    )
    chosen = rng.choice(templates)
    screen, window_size = rng.choice(chosen["screen_window_pairs"])
    concurrency = rng.choice(chosen["concurrency_choices"])
    memory = rng.choice(chosen["memory_choices"])
    major = _installed_major_version(chromium_version)
    ua = config.validate_chromium_user_agent(_reduced_user_agent(target_os, major))

    # Align website language (and therefore Chromium's default SpeechSynthesis voice)
    # plus timezone to the bound proxy when available, or pick a coherent regional pair.
    px_country = (proxy_country or "").strip().upper()
    px_tz = (proxy_timezone or "").strip()
    if px_country or px_tz:
        derived_lang = geoip.locale_for_country(px_country) or "en-US"
        if derived_lang not in config.CHROMIUM_BROWSER_LANGUAGES:
            derived_lang = "en-US"
        derived_tz = px_tz if (px_tz and config.valid_browser_timezone(px_tz)) else ""
        if not derived_tz:
            derived_tz = next((tz for lg, tz in _LOCALE_TIMEZONE_PAIRS if lg == derived_lang), "America/New_York")
        browser_language, browser_timezone = derived_lang, derived_tz
    else:
        browser_language, browser_timezone = rng.choice(_LOCALE_TIMEZONE_PAIRS)

    tls_native_aligned = target_os != "ios"
    if target_os == "android":
        fidelity_note = (
            "移动端 Chromium 同源画像（BoringSSL JA3/JA4 与 HTTP/2 帧特征和 Android Chrome 原生一致）"
        )
    elif target_os == "ios":
        fidelity_note = (
            "移动端 iOS 兼容模拟（底层 TLS 握手仍为 Chromium BoringSSL 而非 WebKit SecureTransport，高风控站点建议优先选用 Android 画像）"
        )
    elif cross_os:
        fidelity_note = (
            "跨系统兼容模拟（已启用跨平台字体过滤与亚像素 ClientRects 防关联微扰，高风控平台建议使用同系统原生画像）"
        )
    else:
        fidelity_note = (
            "原生同宿主画像（TLS/HTTP2、GPU 着色器、字体度量、默认朗读声音与真机硬件规格一致）"
        )

    return {
        "os_family": target_os,
        "host_os_family": host_os,
        "cross_os_simulated": cross_os,
        "tls_native_aligned": tls_native_aligned,
        "fidelity_note": fidelity_note,
        "template_label": chosen["label"],
        "chromium_platform": chosen["chromium_platform"],
        "chromium_user_agent": ua,
        "chromium_webgl": chosen["chromium_webgl"],
        "chromium_screen": screen,
        "browser_window_size": window_size,
        "browser_language": browser_language,
        "browser_timezone": browser_timezone,
        "chromium_hardware_concurrency": concurrency,
        "chromium_device_memory": memory,
        "chromium_canvas_noise": True,
        "chromium_audio_noise": True,
        "geolocation": "auto",
        "webrtc_policy": "proxy",
    }
