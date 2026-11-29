# Moltskin

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo-wordmark-dark.webp">
    <img src="docs/logo-wordmark-light.webp" width="360" alt="Moltskin">
  </picture>
</p>

[English](README.md) · [更新记录](CHANGELOG.md) · [Chromium 内核构建与补丁说明](chromium/README.md) · [逐项指纹能力对照](chromium/fingerprint-coverage.md) · [API 文档](docs/API.md)

Moltskin 是开源、本地优先（Local-first）的多环境指纹浏览器，底层完全基于自研编译的 **Moltskin Chromium** 内核（锁定上游 `158.0.8127.88`，含 `0001`–`0033` 共 33 个 C++ 内核补丁），无任何第三方浏览器包依赖。每个窗口拥有独立的系统进程与 `user_data_dir` 数据目录，支持一键生成自洽真实硬件画像、直接粘贴代理商 `curl` 命令解析、跟随本机直连 IP 探测、对标 AdsPower 的社媒多账号矩阵运营套件（账密/2FA 自动填表、多窗口宫格同步器、拟人粘贴、共享书签与 Cookie Robot 自动养号）、`.crx`/`.zip` 扩展挂载、跨机便携登录态备份，以及无痕页面级 MCP / Python SDK 自动化控制。

> **macOS Apple Silicon 预览版：** 最新免编译独立体验包已发布至 [GitHub Releases](https://github.com/yushui2022/Moltskin/releases)，解压即可在本地运行，详见 [发布说明](docs/release-notes-0.8.0-alpha.2.md) 与 [macOS 安装指南](docs/release-macos-alpha.md)。

![Moltskin 浏览器窗口控制台](docs/screenshots/overview.png)

| 代理池与 `curl` 智能解析 | 行内快捷代理与直连模式 |
|---|---|
| ![代理池管理](docs/screenshots/proxies.png) | ![智能代理解析](docs/screenshots/smart-proxy.png) |

| 多窗口同步器与差异化群控 | 内置 DeepSeek 多窗口 AI 中控（同屏墙 + 记忆 + 交互卡） |
|---|---|
| ![多窗口同步器](docs/screenshots/synchronizer.png) | ![AI 中控侧栏](docs/screenshots/side-agent.png) |

---

## 核心特性

### 1. 纯自研 Moltskin Chromium 指纹内核（补丁 `0001`–`0033`）
- **一键随机生成自洽真实画像（`0011`、`0027`、`0033`）**：新建窗口左下角点击「一键随机生成指纹配置」（或批量新建开启自动画像），自动生成逻辑自洽的真实机型参数组合（`macOS` / `Windows` / `Linux`），同步覆盖 User-Agent、`Sec-CH-UA` 全量高熵 Client Hints（`Google Chrome` 品牌序列、系统版本、架构、位数，即使同时设置自定义 UA 与平台预设也绝不触发 Chromium 原生 `kUACHOverrideBlank` 高熵头置空，且无头运行零 `HeadlessChrome` 泄露）、屏幕分辨率与工作区尺寸、`devicePixelRatio`、WebGL1/WebGL2 渲染器（跨系统 Windows 自动启用 ANGLE D3D11 参数画像与 HLSL 着色器翻译）及 WebGPU `adapter.info`、原生 H.264/HEVC/AAC 社媒音视频硬解、CPU 核数（`hardwareConcurrency`）、内存容量（`deviceMemory`）与磁盘配额（Storage Quota 防关联偏移）。
- **边缘感知 Canvas/WebGL 像素噪声 & 保静音 AudioContext 噪声**：仅对文字、路径、渐变与抗锯齿边缘施加确定性单通道 `±1` 微扰，纯色填充与已知像素探针保持逐字节原样；音频噪声对离线渲染、解码与 `AnalyserNode` 施加听感不可闻的稳定微扰，静音帧保持严格零值。
- **语言、字体、语音与设备隐私**：按窗口同步 `Accept-Language`、Blink ICU 默认区域与匹配系统的语音合成列表；跨系统 Windows 画像自动白名单过滤 macOS 专有字体族；支持限制本机字体枚举、阻止摄像头/麦克风采集、虚拟化音视频设备标签与硬件上限保护。
- **代理定位拟真与 WebRTC 公网 IP 替换（`0031`）**：支持按代理出口 IP 自动解析经纬度并注入每窗口固定微抖动（`auto`）或自定义经纬度（`custom`）；默认阻断非代理 WebRTC UDP，并支持将 ICE 公网候选地址直接替换为代理出口 IP（`--moltskin-webrtc-public-ip`），兼顾零真实 IP 泄露与 PixelScan / BrowserScan 自然度校验。
- **自动化隐藏与无痕 CDP 通道（`0009`、`0030`）**：根级剥离 `AutomationControlled` 运行态特征，主窗口与 Worker 的 `navigator.webdriver` 恒为 `false`；内置自动化严格通过 `Page.createIsolatedWorld` 隔离域与硬件级 `Input` 可信事件驱动，底层硬性拦截 `Runtime.enable` 以规避反爬探针。

### 2. 对标商用软件的桌面双应用形态与专属起始页（`0032`）
- **macOS 控制面板与指纹浏览器完全独立**：
  - **`Moltskin.app`（控制面板客户端）**：翡翠绿控制台圆角图标，程序坞（Dock）与左上角菜单栏独立显示 **`Moltskin`**，集中管理全部环境、代理、分组、扩展与定时任务。
  - **`Moltskin Browser.app`（独立指纹窗口）**：深海蓝轨道地球圆角图标，程序坞与系统菜单栏独立显示 **`Moltskin Browser`**（彻底告别 `Chromium` 字样），并在每个打开窗口的 Dock 图标上自动打上原生窗口序号角标（`1`、`2`…）。
- **指纹窗口专属起始页（`workbench.html`）**：打开环境后进入深海蓝风格的独立环境起始页（也可按窗口设为「恢复上次打开的标签页」或「自定义多标签启动网址」），自带网址/搜索直达栏、`BrowserScan / PixelScan / CreepJS / IPinfo` 等快捷导航书签、实时出口 IP 归属地卡片与本窗口指纹实测摘要。

### 3. 智能代理解析（支持 `curl` 命令）与跟随本机直连 IP
- **直接粘贴购买的代理内容**：无需手工拆分字段，直接粘贴 **Decodo / Smartproxy**、Oxylabs、Bright Data、IPRoyal、PIA/922 等代理商后台复制的整段内容，例如：
  ```text
  美国
  curl -U "user-sp6od04qae-ip-48.45.79.140:Ph=K8Uba16mi8fSrgk" -x "isp.decodo.com:10001" "https://ip.decodo.com/json?provider=IPinfo"
  ```
  同样兼容 `curl --socks5-hostname ...`、`socks5h://user:pass@host:port`、`protocol://host:port:user:pass`、`host:port:user:pass` 及多行中英文键值格式，粘贴瞬间自动识别协议、主机、端口、子账号、含特殊字符密码、粘性 IP 备注与推荐查询渠道。
- **多渠道出口检测与行内 `✎` 快捷改代理**：支持 `IPinfo`、`Decodo (IPinfo)`、`IP-API`、`ipify + 本地离线库` 四种查询渠道；窗口列表每行「代理 IP」列旁提供 `✎` 按钮，一键弹出 **「修改代理（序号：X）」** 窗口完成粘贴、检测与绑定，并自动对齐空白时区和语言。
- **直连模式（跟随本机 IP）实时展示**：未绑定代理的环境自动显示橙色 **`直`** 角标及本机真实公网出口 IP 与国家（如 `223.166.x.x / 中国(CN)`）。
- **零密码泄露本地代理桥（`ProxyBridge`）**：代理密码使用本机 `Fernet` 密钥加密落盘；运行时由高性能 `asyncio` 本地回环代理桥完成上游 HTTP Basic / SOCKS5 认证，浏览器命令行与系统进程列表中绝不出现明文代理密码。

### 4. 对标 AdsPower 的社媒多账号矩阵运营套件
- **社媒账号凭证库、内置 2FA 动态码与生物特征一键填表**：内置 X (Twitter)、TikTok、Instagram、Facebook、Reddit、YouTube、Discord、LinkedIn、Telegram、Pinterest、Amazon 等 12 类社媒快捷预设；密码与 2FA 密钥（支持 Base32 密钥或 `otpauth://totp/...` 二维码链接）使用本机 `Fernet` 加密存储，环境起始页与控制面板实时展示 30 秒倒计时 6 位验证码，支持隔离域自动识别登录框/密码框/2FA 框并以拟人击键节奏一键填入。
- **拟人粘贴输入（Paste as Human Typing）**：发帖或回复长文案时逐字按双字母组节奏（含中英文混合输入）真实敲入，**零 `paste` 剪贴板 DOM 事件触发**，规避 TikTok / X / Reddit 等创作者后台的剪贴板批量粘贴风控。
- **多窗口一键排列与无痕多窗口同步器（Synchronizer）**：支持将多个已打开浏览器窗口一键按**宫格平铺（Grid）**、**横向并排（Horizontal）**或**层叠瀑布（Cascade）**自动对齐屏幕；内置基于 `Page.createIsolatedWorld` 隔离域的主从实时同步器（主控窗口点击、滚动、输入、跳转实时镜像至被控窗口），并支持**多窗口差异化文案群发（`paste_unique`）**——每行文案自动分发到不同窗口独立拟人输入，避免多号同文限流。
- **全局/分组共享书签栏与 Cookie Robot 自动养号**：支持导入 Netscape `bookmarks.html` 或批量网址，启动窗口时无损合并注入 Chromium 原生书签栏（同时保留用户在浏览器内手存的个人书签）；内置社媒矩阵、北美电商、科技创作者三套高权重站点预热模板（或自定义 URL），自动拟人滑动浏览积累自然第三方 Cookie 历史。

### 5. 内置 DeepSeek 多窗口 AI 中控（Side Agent）+ 外部 MCP / SDK
- **右侧可拉出、可调宽/宽屏的多窗口 AI 中控台（`⌘J` / `Ctrl+J`）**：无需安装外部客户端，直接在面板「设置」填入 **DeepSeek 官方 API Key**（支持 `deepseek-chat` V3 极速模型与 `deepseek-reasoner` R1 深度推理思考链，本机 `Fernet` 加密落盘），支持自由拖拽边缘调宽或一键切换 `⤢` 宽屏双栏工作台。
- **多窗口并发智能编排与「田 同屏」实时画面墙**：内置 `batch_launch_profiles`（多窗口批量启动并自动宫格排版）、`batch_dispatch_windows`（多线程并发控制多个窗口各自跳转、自动填表、按不同人设逐字拟人输入差异化文案）与 `compare_windows_snapshots`（跨窗口并发无痕巡检）；中控顶部实时监视器支持按窗口标签切换与 **`田 同屏` 双列多窗口实时画面墙**。
- **不同窗口独立长期记忆与智能上下文压缩**：每个指纹窗口拥有独立隔离的 SQLite 记忆库（`persona` 账号人设定位、`facts` 语言/标签/运营禁忌与最近操作轨迹，可通过顶部 `🧠` 记忆抽屉查看编辑或由 Agent 自动调用 `save_window_memory` 沉淀）；输入框支持 **`@ 绑定目标窗口`** 精准圈定上下文，按 `[窗口 #序号]` 分区注入提示词并自动折叠历史旧 DOM 元素快照，杜绝多账号串号与 Token 膨胀；支持 `🕒` 多会话历史持久化回溯。
- **5 类结构化交互卡片与三档安全确认模式**：
  - 内置 **🎯 多账号勾选卡**（匹配到多个社媒窗口时直接勾选目标）、**🛡 支持在线改稿的单/多窗确认卡**（执行前可直接在卡片文本框内微调每个窗口的贴文草稿）、**🚀 最终发布核对卡**、**🧠 窗口记忆更新卡** 与 **📊 多窗口并发执行战报卡**。
  - 支持随时一键切换 **🛡 核对确认**（默认，操作账号与点击发布前双重确认）、**✍ 仅发布确认**（自动开窗写草稿，仅发布前拦截确认）与 **⚡ 全自动托管** 三种模式。
- **外部 MCP Server（57 个工具）与 Python SDK**：同时支持 **Claude Code、OpenAI Codex、Claude Desktop、Cursor** 等外部 AI Agent 通过 MCP 编排多环境，底层共享同一套 `humanize.py` 拟人行为生物特征引擎。
- **扩展中心与跨机登录态备份**：支持 `.crx`（保留官方 32 位扩展 ID）与 `.zip` 扩展按窗口挂载；支持 JSON / Netscape / Playwright / Hubstudio Cookie 导入导出、跨环境存储同步及跨机器便携快照恢复。

---

## AI Agent 与无痕浏览器 MCP（Claude Code / Codex / Cursor）

Moltskin 内置生产级 **MCP（Model Context Protocol）Server**（[`moltskin/services/core/mcp_server.py`](moltskin/services/core/mcp_server.py)）与 **行为生物特征引擎**（[`moltskin/services/core/humanize.py`](moltskin/services/core/humanize.py)），让 **Claude Code、OpenAI Codex、Claude Desktop、Cursor** 等 AI 编程/自动化智能体直接调用你的指纹浏览器集群。

### 与普通 Playwright / Chrome MCP 的核心区别

| 对比维度 | 普通浏览器 MCP（Playwright / Chrome DevTools） | Moltskin 无痕指纹浏览器 MCP |
|---|---|---|
| **账号与指纹隔离** | 单一裸浏览器，多账号共享硬件指纹 | 每窗口独立系统进程、`user_data_dir` 与自洽真实硬件画像（`0001`–`0032`） |
| **代理与风控对齐** | 需手工挂全局代理，易暴露真实时区/WebRTC IP | 支持直接传入代理商 `curl -U ... -x ...` 文本，自动加密桥接并对齐时区、语言、经纬度与 WebRTC 公网 IP |
| **协议层反爬隐身** | 开启 `Runtime.enable` 与 `navigator.webdriver`，易触发 Cloudflare / Brotector 探针 | C++ 根级剥离 `AutomationControlled`，**硬性封禁 `Runtime.enable`**；DOM 快照与等待均运行于 `Page.createIsolatedWorld` 隔离域 |
| **行为生物特征（`humanize`）** | 鼠标 0ms 瞬移、死点几何正中心、0ms 按下抬起、整串文本瞬间注入 | 默认开启 **费茨定律（Fitts's Law）+ 最小急动度曲线（Minimum-Jerk）+ 三次贝塞尔手腕弧线 + 生理微震颤 + 过冲微调**、**截断二维高斯随机落点**（输入框自动偏左落点 + `elementFromPoint` 遮挡校验）、**惯性衰减多帧滚轮**与**双字母组击键动力学（Dwell/Flight 节奏 + 硬件级 `selectAll` 清空，全程 `InputEvent.isTrusted === true`）** |
| **多模态视觉与安全** | 常返回大体积 Base64 文本或明文暴露表单密码 | `snapshot_page` 自动将密码框脱敏为 `***`；`screenshot_page` 直接返回原生 MCP `ImageContent` 视觉图像块，多模态大模型可直接看图且不挤占文本上下文 |
| **零配置连接** | 需手动配置端口与鉴权密钥 | 自动探测源码 `./data` 与 macOS 桌面端 `~/Library/Application Support/Moltskin` 的运行端口及 `api.token` |

### 1. 接入客户端配置（先启动 `Moltskin.app` 或 `run.py`）

#### Claude Code（终端一行命令接入）
```bash
claude mcp add moltskin -- /path/to/Moltskin/.venv/bin/python /path/to/Moltskin/moltskin/services/core/mcp_server.py
```

#### OpenAI Codex CLI（编辑 `~/.codex/config.toml`）
```toml
[mcp_servers.moltskin]
command = "/path/to/Moltskin/.venv/bin/python"
args = ["/path/to/Moltskin/moltskin/services/core/mcp_server.py"]
```

#### Claude Desktop / Cursor（`claude_desktop_config.json` 或 `.cursor/mcp.json`）
```json
{
  "mcpServers": {
    "moltskin": {
      "command": "/path/to/Moltskin/.venv/bin/python",
      "args": ["/path/to/Moltskin/moltskin/services/core/mcp_server.py"]
    }
  }
}
```
> 若自定义了数据目录或端口，可在 `env` 中按需补充 `"MOLTSKIN_DATA_DIR"` 或 `"MOLTSKIN_API": "http://127.0.0.1:8765"`；默认安装（含 macOS 独立包）零环境变量即可自动发现。

### 2. 内置 57 个 MCP 工具全景

| 能力域 | MCP 工具列表 |
|---|---|
| **环境与指纹生命周期（13）** | `list_profiles`、`get_profile`、`create_profile`（支持一键自洽画像与直接传入 `proxy_text`）、`update_profile`、`trash_profile`、`batch_profiles`、`launch_profile`、`stop_profile`、`profile_status`、`verify_profile`、`run_self_test`、`reset_fingerprint`、`engine_info` |
| **智能代理解析与网络（8）** | `parse_proxy_text`（解析 `curl` / `socks5h://` / 代理商文本）、`test_proxy`、`get_direct_ip`（检测本机直连出口 IP）、`assign_profile_proxy`（切换直连 / 代理池 / 粘贴自定义代理）、`align_profile_proxy`（按出口 IP 对齐时区与语言）、`list_proxies`、`create_proxy`、`check_proxy` |
| **无痕与拟人页面操控（16）** | `list_pages`、`new_page`、`close_page`、`navigate_page`、`navigate_history`（`back` / `forward` / `reload`）、`wait_for_page`（隔离域异步等待）、`snapshot_page`（隔离域元素树 + 密码脱敏）、`move_mouse`、`click_page`、`hover_page`、`drag_page`、`scroll_page`、`fill_page`、`press_key`（以上交互默认开启 `humanize=True` 拟人轨迹与击键动力学，支持 `speed` 倍速调节）、`evaluate_page`、`screenshot_page`（原生视觉图像块） |
| **社媒运营、同步器与养号（7）** | `get_profile_totp`（获取实时 6 位 2FA 验证码）、`autofill_profile_login`（拟人一键填账号/密码/2FA）、`paste_as_human`（零剪贴板事件拟人打字）、`arrange_windows`（多窗口宫格/横向/层叠排列）、`broadcast_windows`（多窗口同步跳转/滚屏/差异化独立文案群发）、`warmup_profile`（Cookie Robot 自动浏览养号）、`manage_bookmarks`（共享书签栏管理与批量导入） |
| **登录态、扩展与调度（13）** | `get_cookies`、`set_cookies`、`copy_cookies`、`sync_profile_state`（跨环境同步 Cookie / LocalStorage / IndexedDB）、`list_extensions`、`set_profile_extensions`、`list_schedules`、`create_schedule`、`run_schedule`、`list_groups`、`create_group`、`list_tags`、`stats` |

### 3. 给 Claude / Codex 的自然语言指令示例

```text
帮我创建一个名为「US-Shop-01」的 Windows 指纹窗口，绑定下面这段代理并对齐出口时区，然后启动窗口打开 https://ipinfo.io/json 截图给我看：
美国
curl -U "user-sp6od04qae-ip-48.45.79.140:Ph=K8Uba16mi8fSrgk" -x "isp.decodo.com:10001" "https://ip.decodo.com/json?provider=IPinfo"
```

### 4. Python SDK 示例

```python
from moltskin.client import MoltskinClient

with MoltskinClient() as client:
    profile = client.create_profile(
        "us-store-01",
        os_family="windows",
        proxy_text='curl -U "user:pass" -x "isp.decodo.com:10001" "https://ip.decodo.com/json?provider=IPinfo"',
    )
    client.launch(profile["id"])
    client.navigate_page(profile["id"], "https://example.com")
    client.wait_for_page(profile["id"], text="Example Domain")
    print(client.snapshot_page(profile["id"])["text"])
    client.stop(profile["id"])
```

---

## 系统架构

```text
┌──────────────────────────────────────────────────────────────────┐
│  Moltskin 控制面板 (Moltskin.app / 纯原生 HTML·CSS·JS 前端)       │
└───────────────────────────────┬──────────────────────────────────┘
                                │ HTTP + Bearer Token (127.0.0.1)
┌───────────────────────────────▼──────────────────────────────────┐
│  FastAPI 本地核心服务 (moltskin/services/core)                    │
│  环境生命周期 · 智能代理解析 · 异步本地代理桥 · Cookie/存储同步   │
│  扩展管理 · 轻量登录态备份 · 定时任务 · 无痕隔离域 CDP / MCP      │
│  SQLite (WAL) + Fernet 密钥库 + 本地离线 MaxMind MMDB             │
└───────────────────────────────┬──────────────────────────────────┘
                                │ 每窗口独立进程 + 独立 user_data_dir
┌───────────────────────────────▼──────────────────────────────────┐
│  自研 Moltskin Chromium 158.0.8127.88 (Moltskin Browser.app)     │
│  C++ 内核补丁 0001..0033 (Blink / WebGL / Audio / Geo / WebRTC)  │
└──────────────────────────────────────────────────────────────────┘
```

---

## 快速开始

### 方式一：macOS Apple Silicon 独立发布包（开箱即用）
1. 从 [GitHub Releases](https://github.com/yushui2022/Moltskin/releases) 下载并解压 `Moltskin-<版本>-macOS-arm64.zip`（或在源码目录执行 `./release/macos/build_alpha.sh` 自行打包）。
2. 首次使用双击 **`Setup.command`** 自动创建 `.venv` 并安装轻量 Python 依赖。
3. 双击 **`Start Moltskin.command`** 启动独立的 `Moltskin` 桌面控制面板（也可运行一次 **`Install Moltskin.command`** 将启动器安装到 `~/Applications/Moltskin.app`）。

### 方式二：源码运行（macOS / Linux）
环境要求：Python 3.10+、[uv](https://github.com/astral-sh/uv)（或标准 `venv`），以及编译好的 **Moltskin Chromium** 内核包（macOS `arm64` 与 Ubuntu `x86_64` 编译步骤见 [chromium/README.md](chromium/README.md)，Linux 远程桌面窗口见 [chromium/remote/README.md](chromium/remote/README.md)）。

```bash
git clone https://github.com/yushui2022/Moltskin.git
cd Moltskin

uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt

# 指定本机编译好的 Moltskin Chromium 路径：
export MOLTSKIN_CHROMIUM_BINARY="$HOME/chromium-baseline/src/out/MoltskinHardwarePrivacy/Chromium.app"

# 启动独立桌面管理窗口与后台服务：
.venv/bin/python chromium/open_panel.py

# 或仅启动本地 Web 控制服务（浏览器访问 http://127.0.0.1:8765）：
.venv/bin/python run.py
```

---

## 目录结构

```text
Moltskin/
├── chromium/                 # 自研 Chromium 内核锁定版本、32 个 C++ 补丁、构建与桌面启动脚本
│   ├── patches/              # 0001..0032 内核补丁集
│   ├── macos_bundle.py       # macOS 双应用包（Moltskin / Moltskin Browser）品牌与图标注入
│   └── open_panel.py         # 桌面管理窗口启动器
├── moltskin/
│   ├── services/core/        # FastAPI、启动监管、智能代理解析、代理桥、无痕 CDP、备份与 MCP
│   └── client.py             # Python SDK 客户端
├── platforms/                # 宿主系统适配层（macOS / Linux / Windows 进程与锁管理）
├── release/macos/            # macOS 独立发行包构建脚本（build_alpha.sh）
├── web/                      # 控制面板（index.html）、指纹窗口起始页（workbench.html）与实测页
├── tests/                    # 单元、API、UI 与原生浏览器实机回归测试套件
└── run.py                    # HTTP 服务直接启动入口
```

---

## 常用环境变量

| 变量名 | 默认值 | 说明 |
|---|---|---|
| `MOLTSKIN_DATA_DIR` | `./data` | 数据库、浏览器环境目录、扩展、日志与 API Token 存储根目录 |
| `MOLTSKIN_CHROMIUM_BINARY` | 自动探测 | 指向 `Moltskin Browser.app` / `Chromium.app` 或 Linux `chrome` 可执行文件 |
| `MOLTSKIN_CHROMIUM_BUILDS_DIR` | 未设置 | 多版本内核目录（可为单个窗口固定指定内核版本） |
| `MOLTSKIN_GEOIP_DIR` | 自动探测 | 本地离线 MaxMind `.mmdb` 地理库目录 |
| `MOLTSKIN_HOST` | `127.0.0.1` | 本地 API 监听地址 |
| `MOLTSKIN_PORT` | `8765` | 本地 API 与面板端口 |
| `MOLTSKIN_HEADLESS` | 未设置 | 设为 `1` 时强制所有窗口以无头模式运行 |

---

## 测试验证

```bash
pip install -r requirements-dev.txt

# 快速 API 与代理解析单元测试（无需启动浏览器）：
.venv/bin/python -m pytest -q tests/test_smoke.py tests/test_smart_proxy_module.py

# 完整原生 Moltskin Chromium 实机指纹 + 面板交互 + 无痕 CDP 全量回归测试：
MOLTSKIN_TEST_NATIVE_BROWSERS=1 \
MOLTSKIN_CHROMIUM_BINARY="$HOME/chromium-baseline/src/out/MoltskinHardwarePrivacy/Chromium.app/Contents/MacOS/Chromium" \
.venv/bin/python -m pytest -q tests
```

---

## 许可证与免责声明

- **开源协议**：本项目采用 **Apache License 2.0** 许可证发布，详见 [LICENSE](LICENSE) 与第三方声明 [NOTICE](NOTICE)。
- **合规声明**：Moltskin 是浏览器环境隔离与管理工具，仅用于合法合规的软件测试、隐私保护、自有数据采集与符合目标平台规则的多账号运营；不提供批量注册、身份欺诈、接码或绕过实名核验等能力。
