"""Reproducible Multi-Profile Fingerprint Spoofing & Isolation Benchmark for Moltskin.

Evaluates 12 auditable anti-detect & fingerprint-consistency dimensions across
two completely distinct simulated identities (Profile A: US Windows RTX 3060;
Profile B: DE macOS Apple M3 Pro) plus a Profile A restart to verify:

  1. Determinism (Profile A Run 1 === Profile A Restart)
  2. Cross-Profile Uniqueness & Isolation (Profile A !== Profile B)
  3. Main-Window ↔ Web-Worker Consistency (zero Worker-side leaks)
  4. Anti-Anomaly Preservation (solid-fill Canvas & silent WebAudio remain exact)
  5. Stealth Integrity (`navigator.webdriver === false`, zero `cdc_*` / `HeadlessChrome`)

Usage:
    uv run python chromium/benchmark_fingerprint.py --md-out docs/fingerprint-benchmark-report.md
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from chromium import native as chromium_native  # noqa: E402
from moltskin.services.core import cdp, chromium as chromium_core  # noqa: E402

PROBE_HTML = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Moltskin Fingerprint Benchmark Probe</title></head>
<body>
  <canvas id="cGrad" width="260" height="80"></canvas>
  <canvas id="cSolid" width="40" height="40"></canvas>
  <div id="rectTarget" style="font-family:sans-serif;font-size:15px;display:inline-block;padding:4px 8px;">Moltskin Rect Probe 159</div>
  <script>
    async function sha256Hex(buf) {
      const hash = await crypto.subtle.digest("SHA-256", buf);
      return Array.from(new Uint8Array(hash)).map(b => b.toString(16).padStart(2, "0")).join("").slice(0, 16);
    }

    async function collectFingerprint(profileTag) {
      // 1. Automation & WebDriver
      const automationGlobals = Object.keys(window).filter(
        k => k.startsWith("cdc_") || k === "__playwright" || k === "__puppeteer_evaluation_script__"
      );

      // 2. Canvas 2D gradient (textured/edge) + solid fill preservation
      const cg = document.getElementById("cGrad");
      const gctx = cg.getContext("2d");
      const grad = gctx.createLinearGradient(0, 0, 260, 80);
      grad.addColorStop(0, "#176251");
      grad.addColorStop(0.5, "#2563eb");
      grad.addColorStop(1, "#f59e0b");
      gctx.fillStyle = grad;
      gctx.fillRect(0, 0, 260, 80);
      gctx.fillStyle = "#ffffff";
      gctx.font = "18px sans-serif";
      gctx.fillText("Moltskin FP Probe 159", 14, 48);
      const canvasUrl = cg.toDataURL("image/png");
      const canvasHash = await sha256Hex(new TextEncoder().encode(canvasUrl));

      const cs = document.getElementById("cSolid");
      const sctx = cs.getContext("2d");
      sctx.fillStyle = "#176251";
      sctx.fillRect(0, 0, 40, 40);
      const px = Array.from(sctx.getImageData(20, 20, 1, 1).data); // expect [23, 98, 81, 255]

      // 3. ClientRects fractional coordinates
      const rect = document.getElementById("rectTarget").getBoundingClientRect();
      const rectSig = `${rect.width.toFixed(6)}x${rect.height.toFixed(6)}`;

      // 4. WebAudio OfflineAudioContext (signal hash + silence preservation)
      async function renderAudio(gainVal) {
        const oac = new OfflineAudioContext(1, 4410, 44100);
        const osc = oac.createOscillator();
        const gain = oac.createGain();
        osc.type = "triangle";
        osc.frequency.value = 1000;
        gain.gain.value = gainVal;
        osc.connect(gain);
        gain.connect(oac.destination);
        osc.start(0);
        const buf = await oac.startRendering();
        return buf.getChannelData(0);
      }
      const audioSig = await renderAudio(0.5);
      const audioHash = await sha256Hex(new Float32Array(audioSig).buffer);
      const audioSilent = await renderAudio(0.0);
      let maxSilentAbs = 0;
      for (let i = 0; i < audioSilent.length; i++) {
        const a = Math.abs(audioSilent[i]);
        if (a > maxSilentAbs) maxSilentAbs = a;
      }

      // 5. WebGL debug renderer info
      let webglVendor = "", webglRenderer = "";
      try {
        const glc = document.createElement("canvas");
        const gl = glc.getContext("webgl") || glc.getContext("experimental-webgl");
        if (gl) {
          const ext = gl.getExtension("WEBGL_debug_renderer_info");
          if (ext) {
            webglVendor = gl.getParameter(ext.UNMASKED_VENDOR_WEBGL) || "";
            webglRenderer = gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) || "";
          }
        }
      } catch (_) {}

      // 6. UA-CH high-entropy values
      let uach = {};
      if (navigator.userAgentData && navigator.userAgentData.getHighEntropyValues) {
        try {
          uach = await navigator.userAgentData.getHighEntropyValues(["platform", "architecture", "platformVersion"]);
        } catch (_) {}
      }

      // 7. Dedicated Web Worker consistency (webdriver, hardwareConcurrency, deviceMemory, language)
      const workerProbe = await new Promise((resolve) => {
        const code = `self.onmessage = () => self.postMessage({
          webdriver: navigator.webdriver,
          hw: navigator.hardwareConcurrency,
          mem: navigator.deviceMemory,
          lang: navigator.language,
          ua: navigator.userAgent,
          tz: Intl.DateTimeFormat().resolvedOptions().timeZone,
        });`;
        const w = new Worker(URL.createObjectURL(new Blob([code], { type: "application/javascript" })));
        w.onmessage = (e) => { w.terminate(); resolve(e.data); };
        w.postMessage("go");
      });

      // 8. Storage isolation check
      const prevCookie = document.cookie;
      const prevLs = localStorage.getItem("moltskin_fp_owner") || "";
      if (profileTag) {
        document.cookie = `ms_owner=${profileTag}; path=/; max-age=3600`;
        localStorage.setItem("moltskin_fp_owner", profileTag);
      }

      return {
        webdriver: navigator.webdriver,
        automationGlobals,
        ua: navigator.userAgent,
        platform: navigator.platform,
        uachPlatform: uach.platform || (navigator.userAgentData ? navigator.userAgentData.platform : ""),
        uachArch: uach.architecture || "",
        hw: navigator.hardwareConcurrency,
        mem: navigator.deviceMemory,
        screen: `${screen.width}x${screen.height}`,
        dpr: window.devicePixelRatio,
        lang: navigator.language,
        intlLocale: Intl.DateTimeFormat().resolvedOptions().locale,
        tz: Intl.DateTimeFormat().resolvedOptions().timeZone,
        webglVendor,
        webglRenderer,
        canvasHash,
        solidPixel: px,
        rectSig,
        audioHash,
        maxSilentAbs,
        worker: workerProbe,
        prevCookie,
        prevLs,
      };
    }
    window.collectFingerprint = collectFingerprint;
  </script>
</body>
</html>
"""


class _ProbeHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        body = PROBE_HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return


def _host_info() -> dict[str, Any]:
    catalog, default_ver, _ = chromium_native.build_catalog()
    binary = catalog[default_ver].binary if (default_ver and default_ver in catalog) else chromium_native.default_binary()
    _, version, caps = chromium_native.probe_capabilities(binary)
    cpu = platform.processor() or platform.machine()
    ram_gb = 0.0
    if sys.platform == "darwin":
        try:
            cpu = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
            mem_bytes = int(subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True).strip())
            ram_gb = round(mem_bytes / (1024**3), 1)
        except Exception:  # noqa: BLE001
            pass
    git_sha = ""
    try:
        git_sha = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:  # noqa: BLE001
        pass
    return {
        "os": f"{platform.system()} {platform.release()}",
        "arch": platform.machine(),
        "cpu": cpu,
        "ram_gb": ram_gb,
        "chromium_version": version,
        "capabilities_count": len(caps),
        "git_commit": git_sha,
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def _probe_profile(
    profile_dir: Path,
    url: str,
    *,
    tag: str,
    tz: str,
    launch_kwargs: dict[str, Any],
) -> dict[str, Any]:
    cmd, _ver = chromium_core.prepare_launch(
        profile_dir,
        local_fonts="standard",
        headless=True,
        port_scan_protection=True,
        **launch_kwargs,
    )
    # Insert remote debugging loopback flags BEFORE any trailing URLs
    extra_flags: list[str] = []
    if not any(a.startswith("--remote-debugging-port=") for a in cmd):
        extra_flags.append("--remote-debugging-port=0")
    if not any(a.startswith("--remote-debugging-address=") for a in cmd):
        extra_flags.append("--remote-debugging-address=127.0.0.1")
    if extra_flags:
        cmd[1:1] = extra_flags
    if not any(a.startswith(("http://", "https://", "about:")) for a in cmd[1:]):
        cmd.append("about:blank")

    env = dict(os.environ)
    tz_env = chromium_core.launch_environment(tz)
    if tz_env:
        env.update(tz_env)

    proc = subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        cdp.read_devtools_endpoint(profile_dir, timeout=20.0)
        deadline = time.perf_counter() + 10.0
        while time.perf_counter() < deadline:
            try:
                if cdp.list_pages(profile_dir):
                    break
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.03)
        cdp.navigate(profile_dir, url, wait_until="load", timeout=15.0)
        res = cdp.evaluate(profile_dir, f"window.collectFingerprint({json.dumps(tag)})", isolated=False, await_promise=True)["result"]
        return res
    finally:
        try:
            cdp.close_browser(profile_dir, timeout=4.0)
        except Exception:  # noqa: BLE001
            pass
        try:
            proc.wait(timeout=4.0)
        except subprocess.TimeoutExpired:
            proc.terminate()
            try:
                proc.wait(timeout=3.0)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=2.0)


def run_fingerprint_benchmark() -> dict[str, Any]:
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _ProbeHandler)
    port = srv.server_address[1]
    url = f"http://127.0.0.1:{port}/probe"
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    tmp_root = Path(tempfile.mkdtemp(prefix="moltskin-fp-bench-"))
    try:
        host = _host_info()
        dir_a = tmp_root / "profile-a"
        dir_b = tmp_root / "profile-b"
        dir_a.mkdir()
        dir_b.mkdir()

        cfg_a = dict(
            chromium_platform="windows:10.0.0:x86_64",
            chromium_webgl="NVIDIA GeForce RTX 3060|Google Inc. (NVIDIA)|ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 (0x00002503) Direct3D11 vs_5_0 ps_5_0, D3D11)",
            chromium_screen="1920x1080x24@1",
            browser_language="en-US",
            hardware_concurrency=8,
            device_memory=8,
            canvas_noise_seed=100001,
            client_rects_noise_seed=100002,
            audio_noise_seed=100003,
            hardware_seed=100004,
        )
        cfg_b = dict(
            chromium_platform="macos:14.6.0:arm64",
            chromium_webgl="Apple M3 Pro|Google Inc. (Apple)|ANGLE (Apple, ANGLE Metal Renderer: Apple M3 Pro, Unspecified Version)",
            chromium_screen="1440x900x24@2",
            browser_language="de-DE",
            hardware_concurrency=12,
            device_memory=8,
            canvas_noise_seed=200001,
            client_rects_noise_seed=200002,
            audio_noise_seed=200003,
            hardware_seed=200004,
        )

        a1 = _probe_profile(dir_a, url, tag="profile-A", tz="America/New_York", launch_kwargs=cfg_a)
        a2 = _probe_profile(dir_a, url, tag="profile-A", tz="America/New_York", launch_kwargs=cfg_a)
        b1 = _probe_profile(dir_b, url, tag="profile-B", tz="Europe/Berlin", launch_kwargs=cfg_b)

        checks = [
            {
                "id": "FP01",
                "surface": "WebDriver & Automation Stealth (`0010`)",
                "passed": (
                    a1["webdriver"] is False
                    and b1["webdriver"] is False
                    and not a1["worker"].get("webdriver")
                    and not b1["worker"].get("webdriver")
                    and not a1["automationGlobals"]
                    and "HeadlessChrome" not in a1["ua"]
                    and "HeadlessChrome" not in b1["ua"]
                ),
                "evidence": "Window & Worker `webdriver=False`, 0 `cdc_` globals, no `HeadlessChrome` in UA",
            },
            {
                "id": "FP02",
                "surface": "Canvas 2D Determinism & Isolation (`0003`)",
                "passed": a1["canvasHash"] == a2["canvasHash"] and a1["canvasHash"] != b1["canvasHash"],
                "evidence": f"A1 `{a1['canvasHash']}` == A2 `{a2['canvasHash']}` ≠ B `{b1['canvasHash']}`",
            },
            {
                "id": "FP03",
                "surface": "Canvas Solid-Fill Anti-Anomaly (`0003`)",
                "passed": a1["solidPixel"] == [23, 98, 81, 255] and b1["solidPixel"] == [23, 98, 81, 255],
                "evidence": f"Solid `#176251` preserved exact RGBA `{a1['solidPixel']}` (edge-aware noise only)",
            },
            {
                "id": "FP04",
                "surface": "ClientRects Fractional Noise (`0003`)",
                "passed": a1["rectSig"] == a2["rectSig"] and a1["rectSig"] != b1["rectSig"],
                "evidence": f"A1 `{a1['rectSig']}` == A2 `{a2['rectSig']}` ≠ B `{b1['rectSig']}`",
            },
            {
                "id": "FP05",
                "surface": "WebAudio Determinism & Isolation (`0004`)",
                "passed": a1["audioHash"] == a2["audioHash"] and a1["audioHash"] != b1["audioHash"],
                "evidence": f"A1 `{a1['audioHash']}` == A2 `{a2['audioHash']}` ≠ B `{b1['audioHash']}`",
            },
            {
                "id": "FP06",
                "surface": "WebAudio Silence Preservation (`0004`)",
                "passed": a1["maxSilentAbs"] == 0.0 and b1["maxSilentAbs"] == 0.0,
                "evidence": f"Silent buffer max |amplitude| = `{a1['maxSilentAbs']}` (zero false noise on silence)",
            },
            {
                "id": "FP07",
                "surface": "WebGL Vendor & Renderer Spoofing (`0005`)",
                "passed": ("NVIDIA" in a1["webglRenderer"] and "Apple M3 Pro" in b1["webglRenderer"]),
                "evidence": f"A: `{a1['webglVendor']}` / RTX 3060 vs B: `{b1['webglVendor']}` / Apple M3 Pro",
            },
            {
                "id": "FP08",
                "surface": "Platform & UA-CH Alignment (`0008`)",
                "passed": (
                    a1["platform"] == "Win32"
                    and a1["uachPlatform"] == "Windows"
                    and b1["platform"] == "MacIntel"
                    and b1["uachPlatform"] == "macOS"
                ),
                "evidence": f"A: `{a1['platform']}`/`{a1['uachPlatform']}` vs B: `{b1['platform']}`/`{b1['uachPlatform']}`",
            },
            {
                "id": "FP09",
                "surface": "Hardware Concurrency (Window ↔ Worker) (`0008`)",
                "passed": (
                    a1["hw"] == 8 and a1["worker"]["hw"] == 8
                    and b1["hw"] == 12 and b1["worker"]["hw"] == 12
                ),
                "evidence": f"A: `{a1['hw']}` (Worker `{a1['worker']['hw']}`) vs B: `{b1['hw']}` (Worker `{b1['worker']['hw']}`)",
            },
            {
                "id": "FP10",
                "surface": "Screen Metrics & DPR (`0008`)",
                "passed": a1["screen"] == "1920x1080" and b1["screen"] == "1440x900",
                "evidence": f"A: `{a1['screen']}` @{a1['dpr']}x vs B: `{b1['screen']}` @{b1['dpr']}x",
            },
            {
                "id": "FP11",
                "surface": "Locale & Timezone (Window ↔ Worker) (`0009`)",
                "passed": (
                    a1["lang"] == "en-US" and a1["tz"] == "America/New_York" and a1["worker"]["tz"] == "America/New_York"
                    and b1["lang"] == "de-DE" and b1["tz"] == "Europe/Berlin" and b1["worker"]["tz"] == "Europe/Berlin"
                ),
                "evidence": f"A: `{a1['lang']}` / `{a1['tz']}` vs B: `{b1['lang']}` / `{b1['tz']}` (Worker aligned)",
            },
            {
                "id": "FP12",
                "surface": "Cross-Profile Cookie & Storage Isolation",
                "passed": (a2["prevLs"] == "profile-A" and "ms_owner=profile-A" in a2["prevCookie"] and b1["prevLs"] == "" and b1["prevCookie"] == ""),
                "evidence": "Profile A persisted across restart; Profile B saw 0 bytes of Profile A cookies/localStorage",
            },
        ]

        passed = sum(1 for c in checks if c["passed"])
        return {
            "host": host,
            "summary": {
                "total": len(checks),
                "passed": passed,
                "score_pct": round(passed / len(checks) * 100.0, 1),
            },
            "checks": checks,
            "raw": {"profile_a_run1": a1, "profile_a_restart": a2, "profile_b": b1},
        }
    finally:
        srv.shutdown()
        shutil.rmtree(tmp_root, ignore_errors=True)


def render_markdown(report: dict[str, Any]) -> str:
    h = report["host"]
    sm = report["summary"]
    lines = [
        "# Moltskin Fingerprint Spoofing & Isolation Benchmark Report",
        "",
        "> Reproducible **12-surface Anti-Detect Fingerprint Benchmark** launched through Moltskin's exact production pipeline (`chromium.prepare_launch`). Verifies cross-restart determinism, cross-profile divergence, Main-Window ↔ Web-Worker consistency, anti-anomaly preservation (solid Canvas / silent WebAudio), and process/storage isolation.",
        "",
        "## Test Environment",
        "",
        f"- **Timestamp (UTC)**: `{h['timestamp_utc']}`",
        f"- **Moltskin Commit**: `{h['git_commit']}`",
        f"- **Chromium Kernel**: `{h['chromium_version']}` (`{h['capabilities_count']}` native C++ capabilities)",
        f"- **Host**: `{h['os']}` (`{h['arch']}`), CPU `{h['cpu']}`, RAM `{h['ram_gb']} GB`",
        "- **Profiles Tested**:",
        "  - **Profile A** (`US-Win-RTX3060`): `Win32` · `Windows 10` · `RTX 3060` · `1920×1080` · `en-US` · `America/New_York` · `8 cores` (tested across Run 1 + Restart)",
        "  - **Profile B** (`DE-Mac-M3Pro`): `MacIntel` · `macOS 14.6` · `Apple M3 Pro` · `1440×900` · `de-DE` · `Europe/Berlin` · `12 cores`",
        "- **Reproduce**: `uv run python chromium/benchmark_fingerprint.py`",
        "",
        f"## Overall Fingerprint Integrity Score: **{sm['passed']}/{sm['total']} Passed ({sm['score_pct']:.1f}%)**",
        "",
        "| ID | Fingerprint & Anti-Detect Surface | Result | Verified Evidence (Profile A Run 1 / Restart vs. Profile B) |",
        "| :--- | :--- | :---: | :--- |",
    ]
    for c in report["checks"]:
        badge = "PASS" if c["passed"] else "FAIL"
        lines.append(f"| `{c['id']}` | {c['surface']} | **{badge}** | {c['evidence']} |")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run reproducible 12-surface Moltskin fingerprint benchmark.")
    parser.add_argument("--md-out", type=Path, default=None)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()

    report = run_fingerprint_benchmark()
    md = render_markdown(report)
    print(md)
    if args.md_out:
        args.md_out.parent.mkdir(parents=True, exist_ok=True)
        args.md_out.write_text(md, encoding="utf-8")
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if report["summary"]["passed"] == report["summary"]["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
