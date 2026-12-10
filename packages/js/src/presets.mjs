/**
 * Self-consistent real-world Chromium fingerprint generator (1:1 aligned with Python Moltskin presets).
 */

import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";

const MACOS_TEMPLATES = [
  {
    label: 'MacBook Air 13" (Apple M1)',
    chromium_platform: "macos:14.6.0:arm64",
    chromium_webgl: "Apple M1|Google Inc. (Apple)|ANGLE (Apple, ANGLE Metal Renderer: Apple M1, Unspecified Version)",
    webgpu: ["apple", "metal-3"],
    concurrency: [8],
    memory: [8],
    screens: [
      ["1440x900x24@2|1440x820", "1280x800"],
      ["1920x1080x24@2|1920x1000", "1440x900"],
    ],
  },
  {
    label: 'MacBook Pro 14" (Apple M2 Pro)',
    chromium_platform: "macos:14.6.0:arm64",
    chromium_webgl: "Apple M2 Pro|Google Inc. (Apple)|ANGLE (Apple, ANGLE Metal Renderer: Apple M2 Pro, Unspecified Version)",
    webgpu: ["apple", "metal-3"],
    concurrency: [10, 12],
    memory: [8],
    screens: [
      ["1512x982x24@2|1512x902", "1280x800"],
      ["1728x1117x24@2|1728x1037", "1440x900"],
    ],
  },
  {
    label: 'MacBook Pro (Apple M3)',
    chromium_platform: "macos:14.6.0:arm64",
    chromium_webgl: "Apple M3|Google Inc. (Apple)|ANGLE (Apple, ANGLE Metal Renderer: Apple M3, Unspecified Version)",
    webgpu: ["apple", "metal-3"],
    concurrency: [8],
    memory: [8],
    screens: [
      ["1470x956x24@2|1470x876", "1280x800"],
      ["1512x982x24@2|1512x902", "1440x900"],
    ],
  },
];

const WINDOWS_TEMPLATES = [
  {
    label: "Windows PC (Intel UHD 630)",
    chromium_platform: "windows:10.0.0:x86_64",
    chromium_webgl: "Intel UHD 630|Google Inc. (Intel)|ANGLE (Intel, Intel(R) UHD Graphics 630 (0x00003E9B) Direct3D11 vs_5_0 ps_5_0, D3D11)",
    webgpu: ["intel", "gen-9"],
    concurrency: [6, 8],
    memory: [8],
    screens: [
      ["1920x1080x24@1|1920x1040", "1440x900"],
      ["1536x864x24@1.25|1536x824", "1280x800"],
    ],
  },
  {
    label: "Windows Laptop (Intel Iris Xe)",
    chromium_platform: "windows:10.0.0:x86_64",
    chromium_webgl: "Intel Iris Xe|Google Inc. (Intel)|ANGLE (Intel, Intel(R) Iris(R) Xe Graphics (0x00009A49) Direct3D11 vs_5_0 ps_5_0, D3D11)",
    webgpu: ["intel", "gen-12lp"],
    concurrency: [8, 12],
    memory: [8],
    screens: [
      ["1920x1080x24@1.25|1920x1040", "1440x900"],
      ["2560x1440x24@1.25|2560x1400", "1440x900"],
    ],
  },
  {
    label: "Windows Desktop (NVIDIA RTX 3060)",
    chromium_platform: "windows:10.0.0:x86_64",
    chromium_webgl: "NVIDIA GeForce RTX 3060|Google Inc. (NVIDIA)|ANGLE (NVIDIA, NVIDIA GeForce RTX 3060 (0x00002503) Direct3D11 vs_5_0 ps_5_0, D3D11)",
    webgpu: ["nvidia", "ampere"],
    concurrency: [12, 16],
    memory: [8],
    screens: [
      ["1920x1080x24@1|1920x1040", "1440x900"],
      ["2560x1440x24@1|2560x1400", "1920x1080"],
    ],
  },
];

const LINUX_TEMPLATES = [
  {
    label: "Linux Workstation",
    chromium_platform: "linux:6.8.0:x86_64",
    chromium_webgl: "",
    webgpu: null,
    concurrency: [8, 12],
    memory: [8],
    screens: [
      ["1920x1080x24@1|1920x1040", "1440x900"],
      ["2560x1440x24@1|2560x1400", "1920x1080"],
    ],
  },
];

const ANDROID_TEMPLATES = [
  {
    label: "Android 15 · Google Pixel 9",
    chromium_platform: "android:15.0.0:arm64",
    chromium_webgl: "ARM Mali-G715|ARM|Mali-G715",
    webgpu: null,
    concurrency: [8],
    memory: [8],
    screens: [["412x915x24@2.625", "412x915"]],
  },
];

const IOS_TEMPLATES = [
  {
    label: "iOS 18 · iPhone 16 Pro",
    chromium_platform: "ios:18.2:arm64",
    chromium_webgl: "Apple GPU (iOS)|Apple Inc.|Apple GPU",
    webgpu: null,
    concurrency: [6],
    memory: [8],
    screens: [["393x852x24@3", "393x852"]],
  },
];

const LOCALE_TIMEZONE_PAIRS = [
  ["en-US", "America/New_York"],
  ["en-US", "America/Los_Angeles"],
  ["en-US", "America/Chicago"],
  ["en-GB", "Europe/London"],
  ["ja-JP", "Asia/Tokyo"],
];

export function deterministicU32(seedText, salt) {
  const digest = crypto.createHash("sha256").update(`${seedText}:${salt}`).digest();
  const val = digest.readUInt32BE(0);
  return val === 0 ? 1 : val;
}

export function hostOsFamily() {
  if (process.platform === "darwin") return "macos";
  if (process.platform === "win32") return "windows";
  return "linux";
}

function reducedUserAgent(osFamily, major) {
  if (osFamily === "macos") {
    return `Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/${major}.0.0.0 Safari/537.36`;
  }
  if (osFamily === "linux") {
    return `Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/${major}.0.0.0 Safari/537.36`;
  }
  if (osFamily === "android") {
    return `Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/${major}.0.0.0 Mobile Safari/537.36`;
  }
  if (osFamily === "ios") {
    return `Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/${major}.0.0.0 Mobile/15E148 Safari/604.1`;
  }
  return `Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/${major}.0.0.0 Safari/537.36`;
}

export function loadOrCreateFingerprint(profileDir, options = {}) {
  const fpPath = path.join(profileDir, ".moltskin-fingerprint.json");
  let fp = null;
  if (!options.seed && fs.existsSync(fpPath)) {
    try {
      const loaded = JSON.parse(fs.readFileSync(fpPath, "utf8"));
      if (loaded && typeof loaded === "object" && loaded.chromium_platform) {
        fp = loaded;
      }
    } catch {
      fp = null;
    }
  }

  if (!fp) {
    const rawOs = String(options.osFamily || "auto").toLowerCase();
    const targetOs = rawOs === "auto" ? hostOsFamily() : rawOs;
    const seedStr = String(options.seed ?? deterministicU32(profileDir, "preset"));
    const templates =
      targetOs === "macos"
        ? MACOS_TEMPLATES
        : targetOs === "linux"
          ? LINUX_TEMPLATES
          : targetOs === "android"
            ? ANDROID_TEMPLATES
            : targetOs === "ios"
              ? IOS_TEMPLATES
              : WINDOWS_TEMPLATES;

    const pick = (arr, salt) => arr[deterministicU32(seedStr, salt) % arr.length];
    const tpl = pick(templates, "tpl");
    const [screen, windowSize] = pick(tpl.screens, "scr");
    const [language, timezone] = pick(LOCALE_TIMEZONE_PAIRS, "loc");
    const major = String(options.chromiumVersion || "159.0.8154.59").split(".")[0] || "159";

    fp = {
      os_family: targetOs,
      template_label: tpl.label,
      chromium_platform: tpl.chromium_platform,
      chromium_user_agent: reducedUserAgent(targetOs, major),
      chromium_webgl: tpl.chromium_webgl,
      webgpu: tpl.webgpu,
      chromium_screen: screen,
      browser_window_size: windowSize,
      chromium_hardware_concurrency: pick(tpl.concurrency, "cpu"),
      chromium_device_memory: pick(tpl.memory, "mem"),
      browser_language: language,
      browser_timezone: timezone,
      canvas_noise_seed: deterministicU32(seedStr, "canvas"),
      client_rects_noise_seed: deterministicU32(seedStr, "rects"),
      audio_noise_seed: deterministicU32(seedStr, "audio"),
      hardware_seed: deterministicU32(seedStr, "hardware"),
    };
    try {
      fs.writeFileSync(fpPath, JSON.stringify(fp, null, 2) + "\n", { mode: 0o600 });
    } catch {
      // ignore non-fatal write errors
    }
  }

  if (options.language) fp = { ...fp, browser_language: options.language };
  if (options.timezone) fp = { ...fp, browser_timezone: options.timezone };
  if (options.windowSize) fp = { ...fp, browser_window_size: options.windowSize };
  return fp;
}
