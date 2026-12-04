# Moltskin Android 42 补丁 C++ Chromium 内核编译指南（Linux x86-64）

本文档用于在你的 **Linux x86-64** 机器上，将主仓 [chromium/patches/](../../chromium/patches/) 中的全部 **42 个 C++ 底层指纹补丁**（对应 `chromium/upstream.json` 锁定的 `158.0.8127.88`）交叉编译为 **Android `arm64-v8a` 满血内核 APK**，并一键打包进 Moltskin Android 高权限直装版。

---

## 1. Linux 宿主机要求

| 项目 | 最低要求 | 推荐配置（约 1~1.5 小时出包） |
|---|---|---|
| 系统架构 | Ubuntu 22.04 / 24.04 (**x86_64**) | Ubuntu 22.04 LTS x86_64 |
| 空闲磁盘 | **>= 140 GB**（源码 + Android SDK/NDK + 编译产物） | >= 200 GB NVMe SSD |
| 内存 | **>= 16 GB**（需配 16 GB swap） | >= 32 GB RAM |
| CPU | 8 核 | 16~32 核 |
| 路径要求 | **checkout 路径绝对不能包含空格或中文**（推荐 `/data/chromium-android`） | `/data/chromium-android` |

---

## 2. 方式一：Linux 裸机一步到位编译（推荐）

### 第 1 步：安装 `depot_tools` 并拉取 Moltskin 仓库

```bash
sudo apt-get update && sudo apt-get install -y git curl python3 unzip

# 安装 Chromium 官方 depot_tools
git clone https://chromium.googlesource.com/chromium/tools/depot_tools.git ~/depot_tools
export PATH="$HOME/depot_tools:$PATH"

# 拉取 Moltskin 主仓（路径不要含空格）
git clone https://github.com/yushui2022/Moltskin-Browser.git ~/Moltskin-Browser
cd ~/Moltskin-Browser
```

### 第 2 步：一键拉取源码、打 42 补丁并交叉编译 `arm64-v8a` 内核

```bash
# 首次运行：自动配置 target_os=['android']、同步锁定 commit、安装 Android 编译依赖、打 42 个补丁并编译
python3 chromium/build_android.py /data/chromium-android \
  --install-deps \
  --target chrome_public_apk \
  --cpu arm64 \
  --stage-into-app \
  --jobs "$(nproc)"
```

> **说明**：
> - 加上 `--stage-into-app` 后，编译完成会自动把生成的 `ChromePublic.apk` 拷贝到 `apps/android/app/src/main/assets/engines/moltskin-chromium-arm64.apk`。
> - 终端会同步打印产物路径与 `SHA-256` 校验值。

### 第 3 步：打出内置 C++ 内核的一体化 GitHub Release APK

```bash
cd ~/Moltskin-Browser/apps/android
./scripts/build_github_apk.sh
```

最终可分发的一体化包生成在：
- `apps/android/build/github-release/Moltskin-Android-GitHub-HighPriv.apk`

---

## 3. 方式二：Docker 容器编译（不污染宿主机系统）

如果不想在宿主机装 Chromium 依赖，可直接用仓库自带的 [chromium/Dockerfile.android](../../chromium/Dockerfile.android)：

```bash
cd ~/Moltskin-Browser
docker build -f chromium/Dockerfile.android -t moltskin-android-chromium .

mkdir -p /data/chromium-android
docker run --rm -it \
  -v /data/chromium-android:/work/chromium-android \
  -v "$(pwd)":/work/moltskin \
  moltskin-android-chromium \
  python3 /work/moltskin/chromium/build_android.py /work/chromium-android \
    --install-deps --stage-into-app --jobs "$(nproc)"
```

---

## 4. 手机端怎么启用 42 补丁 C++ 内核？

支持两种无缝衔接方式（已内置在 `apps/android/` 的 `ChromiumEngineManager.kt` 中）：

1. **一体化大包安装（推荐）**：用上面 `--stage-into-app` 打出大包安装到手机后，进入 **「密钥与远控」→「GitHub 高权限能力中心」→「42 补丁自研 C++ Chromium 内核」**，点一下 **Install** 即可一键释放并安装内核，随后打开开关即可。
2. **分包独立安装**：直接把编译出的 `ChromePublic.apk` 与 12 MB 主包分别装到手机，主 App 会自动检测到已安装的 C++ Chromium 内核并开放切换开关。

---

## 5. 后续增量重编与常见排查

- **改完补丁后快速增量重编（跳过拉源码，几分钟出包）**：
  ```bash
  python3 chromium/build_android.py /data/chromium-android \
    --prepared --stage-into-app --jobs "$(nproc)"
  ```
- **内存只有 16 GB 时防 OOM**：把 `--jobs` 调小到 `4` 或 `6`，并在 [chromium/args.android.gn](../../chromium/args.android.gn) 中保持 `use_thin_lto = false`、`symbol_level = 0`（默认已配好）。
- **本机预先干跑检查补丁序列**（macOS / Linux 通用，不实际编译）：
  ```bash
  python3 chromium/build_android.py /tmp/check --stage-into-app --dry-run
  ```
