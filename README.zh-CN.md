<div align="center">

<picture>
  <img src="docs/logo-wordmark.svg" width="290" alt="Moltskin">
</picture>

### 自研 Chromium 158 防关联指纹浏览器 · 内置多窗口 AI 并发编排中控

<p>
  <a href="https://github.com/yushui2022/Moltskin/releases"><img src="https://img.shields.io/badge/版本-v0.12.0--beta-2563eb?style=flat-square" alt="v0.12.0-beta"></a>
  <img src="https://img.shields.io/badge/内核-Chromium_159.0.8154.59_(10_Orthogonal_C%2B%2B_Patches)-0f172a?style=flat-square" alt="Chromium 159.0.8154.59">
  <img src="https://img.shields.io/badge/运行平台-macOS_arm64_%7C_Windows_x64_%7C_Linux_x86__64-475569?style=flat-square" alt="运行平台">
  <a href="LICENSE"><img src="https://img.shields.io/badge/开源协议-MIT-16a34a?style=flat-square" alt="MIT"></a>
</p>

<p dir="ltr">
  <a href="README.md">English</a> ·
  <strong>简体中文</strong> ·
  <a href="README.zh-TW.md">繁體中文</a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a> ·
  <a href="README.ru.md">Русский</a> ·
  <a href="README.uk.md">Українська</a> ·
  <a href="README.pt.md">Português</a> ·
  <a href="README.vi.md">Tiếng Việt</a> ·
  <a href="README.th.md">ไทย</a> ·
  <a href="README.hi.md">हिन्दी</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.fr.md">Français</a> ·
  <a href="README.it.md">Italiano</a> ·
  <a href="README.pl.md">Polski</a> ·
  <a href="README.tr.md">Türkçe</a> ·
  <a href="README.id.md">Bahasa Indonesia</a> ·
  <a href="README.fa.md">فارسی</a> ·
  <a href="README.ar.md">العربية</a>
</p>

<p>
  <a href="#快速开始">安装包下载与快速开始</a> ·
  <a href="#五大业务工作空间">五大工作空间</a> ·
  <a href="#ai-agent-与-57-工具无痕-mcp">MCP 与 SDK</a> ·
  <a href="docs/API.md">API 文档</a>
</p>

</div>

---

<p align="center">
  <img src="docs/screenshots/product-showcase.png" width="100%" alt="Moltskin 产品全景 — 自研多环境隔离浏览器与多窗口 AI 实时编排中控">
</p>

> **当前阶段与适用边界（Beta）**：Moltskin 处于早期 Beta 迭代阶段，适合技术研究、二次开发、内部 QA 与测试账号试点；暂不建议在未经独立安全审计与备份演练前直接托付高价值主号。10 个正交 C++ 子系统补丁（由原 42 个增量补丁合并）聚焦于**跨接口指纹一致性与环境隔离控制**，不对第三方平台内部风控作结果保证。详见 [chromium/fingerprint-coverage.md](chromium/fingerprint-coverage.md)、[chromium/UPSTREAM_SLA.md](chromium/UPSTREAM_SLA.md) 与 [SECURITY.md](SECURITY.md)。

| 平台 | 当前成熟度 | 内核与分发形态 |
| :--- | :--- | :--- |
| **macOS (`arm64`)** | **Beta（`v0.12.0-beta`）** | 10 个正交补丁自研 Chromium `159.0.8154.59` · Developer ID 签名公证 `.dmg` |
| **Windows (`x64`)** | **Beta（预编译 `v0.9.0-beta.2` / 源码 `159`）** | 预编译 `.zip` 仍为旧版 `v0.9.0-beta.2`（暂未签名）；源码分支已同步 Chromium `159.0.8154.59` 构建脚本与 Inno Setup 安装器（待重新编译发布） |
| **Linux (`x86_64`)** | **Beta（源码）** | 10 个正交补丁自研 Chromium `159.0.8154.59` · 通过 `chromium/build_linux.py` 编译 |
| **iOS / Android** | **Early Alpha** | 原生移动端工程（`apps/ios/`、`apps/android/`），暂不发正式安装包，架构独立于桌面端 C++ 内核 |

---

## 多窗口并发实机演示

一句自然语言指令同时调度横跨美国与新加坡住宅代理的 **5 个独立海外社媒环境**——右侧 2×2 实时同屏墙流畅呈现 60fps 画面，多路独立拟人光标在后台同步完成浏览与交互，全程不弹窗、不抢占当前桌面焦点。

<p align="center">
  <img src="docs/screenshots/live-multi-window-demo.gif" width="100%" alt="5 窗口并发 AI 拟人操控与 CreepJS 真机实测演示">
</p>

---

## 为什么选择 Moltskin？

| 核心维度 | 普通 Playwright / Chrome MCP | 闭源云端指纹浏览器 SaaS | **Moltskin (`v0.11`)** |
| :--- | :--- | :--- | :--- |
| **底层浏览器内核** | 原生裸 Chromium，多号同指纹易关联 | 闭源黑盒二进制，无法审计 | **开源锁定 `159.0.8154.59` + 10 项正交可审计 C++ 补丁（原 42 项合并）** |
| **账号与密钥主权** | 明文脚本或环境变量 | 账密、Cookie 同步至厂商云端 | **100% 本地优先 SQLite (WAL) + 本机 `Fernet` 加密** |
| **协议层反检测隐身** | 开启 `Runtime.enable`，暴露 `webdriver` | 外部 WebDriver / 端口易被扫描 | **C++ 根级剥离自动化特征 + 硬性封禁 `Runtime.enable` 隔离域操控** |
| **输入行为生物特征** | `0ms` 瞬移点击、触发剪贴板 `paste` 风控 | 简单机械录制回放 | **费茨定律最小急动度手腕弧线、高斯落点、双字母组零粘贴敲字** |
| **多窗口实时视口** | 外部独立窗口频繁弹窗抢占桌面焦点 | 仅支持外部独立窗口切换 | **后台静默保帧 + 控制台内嵌 60fps 二进制 WS 四宫格同屏墙** |
| **内存池与多工作台** | 窗口越多内存无限暴涨 | 仅手动开关窗口 | **时间片内存池自动休眠省内存 + 内置社媒 / AI / 跨境店铺 / 采集工作台** |

---

## 五大业务工作空间

1. **基础环境与独立邮箱窗口**：内置 **30 个主流平台**（覆盖海外社媒、跨境电商、AI 网页及 **Gmail / Outlook / Proton / Yahoo / 企业邮箱**），支持一窗多平台独立账密与实时 6 位 2FA 动态码自动匹配填入。
2. **AI 网页环境一致性工作台（`#/ai-web-hub`）**：面向 **Claude、ChatGPT、Gemini、Grok、Perplexity、DeepSeek** 提供同宿主零噪点真机 GPU 画像、WebRTC 强制走代理、固定出口 IP 漂移锁，以及一键 **五项环境自检**（代理地区、住宅宽带 vs 机房 IP 识别、出口 IP 漂移、真机画像、WebRTC 防泄露），降低可观测环境异常。
3. **跨境电商店铺防关联（`#/ecommerce-hub`）**：覆盖 **Amazon、TikTok Shop、Shopify、Shopee、Temu、eBay、Etsy、Walmart**，支持一店一固定 IP、打开前先测代理 IP、导入 Cookie 免登录与卖家书签栏。
4. **网页数据采集工作台（`#/scraper-hub`）**：支持按网址（含 `{1..N}` 自动翻页）、按关键词搜索（8 大平台）、抓目录子链接 3 种来源模式，内置 **AI 按要求自由提取**、自动挖邮箱/电话、Markdown 全文与网页截图归档。
5. **社媒运营与时间片内存池（`#/social-analytics`）**：支持账号粉丝自动同步、定时发帖日历、自动养号、竞品与询盘监听，以及空闲窗口自动保存标签页与 Cookie 休眠释放内存。

---

## 产品界面全景

| 多平台社媒环境配置与自动登录托管 | 多窗口实时同步与差异化文案群发 |
| :---: | :---: |
| <img src="docs/screenshots/create-profile.png" alt="多平台社媒环境配置与自动登录托管"> | <img src="docs/screenshots/synchronizer.png" alt="多窗口同步器"> |
| 支持多选主流海外社媒与电商平台图标，搭配自洽真机画像与零粘贴自动账密 / 2FA 登录填入。 | 主从实时镜像点击、滚轮与网页跳转，支持逐窗口仿真敲入不同文案防止多号限流。 |

| 本地加密密码保险箱与实时 2FA 动态码 | 住宅代理池与代理商命令一键识别 |
| :---: | :---: |
| <img src="docs/screenshots/social-vault.png" alt="本地加密密码保险箱与实时 2FA 动态码"> | <img src="docs/screenshots/proxies.png" alt="住宅代理池与代理商命令一键识别"> |
| 本机 `Fernet` 加密保管多平台账号密码，支持窗口绑定、实时 6 位 2FA 验证码与一键填入。 | 直接粘贴代理商后台 `curl -U ... -x ...` 命令即可自动拆解填表、探测延迟并对齐出口国家与时区。 |

---

## 系统架构

```mermaid
flowchart TB
    subgraph UI["桌面端工作台层 · Moltskin.app / Moltskin.exe"]
        direction LR
        Panel["多账号环境与代理台账<br/>社媒凭证库 · 2FA 动态码 · 同步器"]
        Viewport["60fps 二进制 WebSocket 同屏墙<br/>一键大屏接管 · 多路独立 AI 鼠标"]
        SideAgent["DeepSeek V4.1 / R1 多窗中控<br/>审批模式 / 自动模式 / Solo模式"]
    end

    subgraph Core["本地安全与并发编排守护层 · FastAPI (127.0.0.1)"]
        direction LR
        Orchestrator["多窗口并发波次执行器<br/>每窗口独立 Persona 记忆隔离"]
        StealthCDP["零 Runtime.enable 无痕 CDP<br/>Isolated World + 拟人生物特征引擎"]
        ProxyBridge["异步回环认证桥 ProxyBridge<br/>命令行零明文密码暴露"]
        Vault["SQLite WAL + Fernet 密钥库<br/>离线 MaxMind GeoIP 库"]
    end

    subgraph Kernel["进程级隔离指纹实例层 · Moltskin Chromium (159.0.8154.59)"]
        direction LR
        W1["#1 TikTok 美区主号<br/>Apple M3 · 美东 ISP · WebRTC 对齐"]
        W2["#2 X 开发者官号<br/>Apple M1 Pro · 美东 ISP · 独立 Canvas 微噪"]
        W3["#3 Instagram 穿搭号<br/>Windows 11 · 美东 ISP · 独立 Audio 微噪"]
        W4["#4 YouTube 评测号<br/>Mac Studio · 狮城 ISP · Asia/Singapore"]
    end

    UI <-->|"Bearer 鉴权 + 二进制实时流 (127.0.0.1)"| Core
    StealthCDP <-->|"DevToolsActivePort + 硬件级可信 Input"| Kernel
    ProxyBridge <-->|"加密上游 HTTP / SOCKS5 隧道"| Kernel
```

---

## 五大核心工程支柱

### 1. 自研 Chromium C++ 内核矩阵（`0001`–`0010`）

每个浏览器环境均运行在独立的系统进程与 `user_data_dir` 中，由编译进 Chromium `159.0.8154.59` 源码树的 **10 项正交 C++ 子系统补丁（由原 42 项增量补丁合并）** 提供底层硬件自洽与防关联隔离：

| 补丁能力域 | 补丁编号 | C++ 根级实现机制 |
| :--- | :--- | :--- |
| **核心开关与共享头文件** | `0001` | 统一管理 Moltskin 启动参数、渲染进程透传以及 `chrome/`、`content/`、`blink/` 共享的 `moltskin_*.h` 头文件。 |
| **原生系统外壳与工作台工具栏** | `0002` | 原生支持 macOS 双应用分离角标、面板快捷链接与 Windows/macOS 原生工作台工具栏。 |
| **边缘感知 Canvas 与 ClientRects** | `0003` | 仅对文字、路径、渐变抗锯齿边缘施加确定性单通道 `±1` 微扰（2D/Offscreen/Blob 全链路一致，纯色块保持原样）；原生 `float32` 亚像素 `ClientRects`/`TextMetrics` 微扰。 |
| **保静音 Audio 微噪** | `0004` | 覆盖 `OfflineAudioContext`、`decodeAudioData`、`AnalyserNode` 与输出声道数的确定性微扰（静音帧严格保持精确零值）。 |
| **WebGL1/2 与 WebGPU 参数自洽** | `0005` | 同步 WebGL1/2 限制参数、扩展白名单、WebGPU `adapter.info` 以及动态 D3D11 HLSL `WEBGL_debug_shaders` 调试源码。 |
| **跨系统字体过滤与 WebFont 白名单** | `0006` | 在 Blink 与浏览器字体访问管理器层实施跨系统本地字体与 CSS/WebFont 白名单过滤。 |
| **经纬度微抖动、WebRTC 与端口扫描防护** | `0007` | 按代理出口注入经纬度微抖动；WebRTC 虚拟代理 `srflx` 候选同步覆盖 `onicecandidate`、多 `m=` 段 SDP 与 `getStats()` 并管控 IPv6 中继；媒体采集策略与本地回环端口扫描防护。 |
| **Navigator、UA-CH、屏幕与移动仿真** | `0008` | 严格校准桌面真机核数与缩放规格，完整构造 `Sec-CH-UA` 高熵头并剥离 `HeadlessChrome`，对齐硬件/内存/配额微抖动，支持 Android/iOS 触控视口与插件仿真。 |
| **跨平台语言、时区与语音对齐** | `0009` | 按窗口同步 `Accept-Language`、Blink/ICU 区域、Windows ICU 进程级 `TZ` 独立时区接管（杜绝读取宿主注册表时区）与默认 `SpeechSynthesis` 语音对齐。 |
| **CDP 隐身与自动化特征消除** | `0010` | Blink/Content 根级关闭 `AutomationControlled`（主线程与 Worker `navigator.webdriver === false`）并消除自动化提示栏特征。 |

> **同宿主原生画像与跨系统边界说明**：默认与推荐方案为**同宿主原生系统画像**（macOS 宿主使用 Apple Silicon 原生画像、Windows 宿主使用 Windows 原生画像），此时 GPU 底层光栅化、原生着色器后端与系统字形度量完全自洽。跨系统预设属于接口层兼容模拟（对齐 UA-CH、WebGL 参数/扩展白名单、动态着色器符号与 CSS 字体族列表），不改变宿主底层图形驱动像素输出与共用字体文件度量。逐项实测范围与已知边界见：[chromium/README.md](chromium/README.md) · [chromium/fingerprint-coverage.md](chromium/fingerprint-coverage.md)。

### 2. 零跳前 60fps 内嵌二进制实时视口（`live_view.py`）
- **后台静默保帧不抢焦点**：启动或由 AI 操控多个浏览器窗口时，外部窗口全程静默留在后台（`panel_dock_shim.m` + `--disable-backgrounding-occluded-windows` 保持遮挡窗口合成器 60fps 满帧渲染），绝不弹窗打断你当前的工作。
- **2×2 四宫格同屏墙与一键接管**：通过单连接多路复用二进制 WebSocket 实时推送画面帧与真实光标位置；点击任意窗口的 **「内嵌操控 / 接管操控」** 即可在控制台大屏直接鼠标点击、滚轮滑动、切换标签页与中文输入法扫码登录。

### 3. 多窗口并发 AI 编排中控（`DeepSeek V4.1 Flash` / `R1`）
- **真多线程波次并发操控**：跨不同 `profile_id` 的页面跳转、自动填表、拟人打字与元素点击通过 `ThreadPoolExecutor` 真并发波次下发，同屏墙多窗口同步亮起炫彩受控光环并驱动各自独立的原生箭头指针。
- **三档安全执行策略**：底部一键切换 **`审批模式`**（操作账号与最终发布双重拦截核验）、**`自动模式`**（自动开窗拟稿，仅最终发布前挂起审批）与 **`Solo模式`**（全自主并发托管）。
- **每窗口独立 Persona 记忆库**：每个指纹窗口拥有独立 SQLite 持久化的账号定位（`persona`）、固定规则（`facts`）与操作轨迹；支持 `@` 引用指定窗口精准圈定上下文，杜绝多账号人设串词。

### 4. 智能代理解析与零密码泄露本地认证桥（`ProxyBridge`）
- **直接粘贴代理商整段命令**：无需手工拆字段，直接粘贴 **Decodo / Smartproxy**、Oxylabs、Bright Data、IPRoyal 等代理商后台复制的测试命令即可识别：
  ```bash
  新加坡
  curl -U "user-region-sg-ip-144.225.200.9:<YOUR_PROXY_PASSWORD>" -x "isp.decodo.com:10001" "https://ip.decodo.com/json?provider=IPinfo"
  ```
- **零明文泄露 `ProxyBridge`**：代理密码经本机 `Fernet` 密钥加密存储，运行时由进程内高性能 `asyncio` 本地回环认证桥完成上游握手，Chromium 命令行参数与进程列表中绝不暴露任何明文账密，且免除浏览器代理认证弹窗。

### 5. 对标商用旗舰的社媒矩阵运营套件
- **官方品牌图标多平台凭证库 + 内置 2FA 动态验证码 + 一键拟人填表**（覆盖 TikTok、X、Instagram、YouTube、Reddit、Discord、Facebook、LinkedIn、Telegram、Pinterest、Amazon）。
- **零剪贴板事件拟人打字（Paste as Human Typing）**：按双字母组停顿与飞行时间动力学逐字敲入中英文长文案，全程**零 `paste` DOM 事件触发**。
- **共享书签栏无损注入与 Cookie Robot 自动养号**：启动时无损合并团队预设书签并保留手存书签；内置社媒、北美电商、科技创作者预热池自动积累自然浏览轨迹。

---

## AI Agent 与 57 工具无痕 MCP

除了内置的右侧 AI 中控台，你还可以将 **Claude Code、OpenAI Codex、Cursor、Claude Desktop、Antigravity** 一行命令接入 [`mcp_server.py`](moltskin/services/core/mcp_server.py)，共享同一套零 `Runtime.enable` 隔离域 CDP 与 [`humanize.py`](moltskin/services/core/humanize.py) 拟人行为生物特征引擎：

```bash
# Claude Code 一行接入（自动探测运行中的 Moltskin 端口与 api.token）
claude mcp add moltskin -- /path/to/Moltskin/.venv/bin/python /path/to/Moltskin/moltskin/services/core/mcp_server.py
```

<details>
<summary><strong>展开查看 Codex / Cursor / Claude Desktop 配置与全部 57 个内置 MCP 工具清单</strong></summary>

#### OpenAI Codex CLI（`~/.codex/config.toml`）
```toml
[mcp_servers.moltskin]
command = "/path/to/Moltskin/.venv/bin/python"
args = ["/path/to/Moltskin/moltskin/services/core/mcp_server.py"]
```

#### Cursor / Claude Desktop（`mcp.json`）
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

#### 57 个内置无痕 MCP 工具全景
| 能力域 | 工具列表 |
| :--- | :--- |
| **环境与指纹生命周期（13）** | `list_profiles`、`get_profile`、`create_profile`、`update_profile`、`trash_profile`、`batch_profiles`、`launch_profile`、`stop_profile`、`profile_status`、`verify_profile`、`run_self_test`、`reset_fingerprint`、`engine_info` |
| **智能代理解析与网络（8）** | `parse_proxy_text`、`test_proxy`、`get_direct_ip`、`assign_profile_proxy`、`align_profile_proxy`、`list_proxies`、`create_proxy`、`check_proxy` |
| **无痕拟人页面操控（16）** | `list_pages`、`new_page`、`close_page`、`navigate_page`、`navigate_history`、`wait_for_page`、`snapshot_page`、`move_mouse`、`click_page`、`hover_page`、`drag_page`、`scroll_page`、`fill_page`、`press_key`、`evaluate_page`、`screenshot_page` |
| **社媒运营、同步器与养号（7）** | `get_profile_totp`、`autofill_profile_login`、`paste_as_human`、`arrange_windows`、`broadcast_windows`、`warmup_profile`、`manage_bookmarks` |
| **登录态、扩展与定时调度（13）** | `get_cookies`、`set_cookies`、`copy_cookies`、`sync_profile_state`、`list_extensions`、`set_profile_extensions`、`list_schedules`、`create_schedule`、`run_schedule`、`list_groups`、`create_group`、`list_tags`、`stats` |

</details>

### Python SDK 示例

```python
from moltskin.client import MoltskinClient

with MoltskinClient() as client:
    profile = client.create_profile(
        "us-creator-01",
        os_family="macos",
        proxy_text='curl -U "user:<YOUR_PROXY_PASSWORD>" -x "isp.decodo.com:10001" "https://ip.decodo.com/json?provider=IPinfo"',
    )
    client.launch(profile["id"])
    client.navigate_page(profile["id"], "https://abrahamjuliot.github.io/creepjs/")
    print(client.snapshot_page(profile["id"])["title"])
    client.stop(profile["id"])
```

---

## 快速开始

> **桌面安装包下载（零外部环境依赖，开箱即用）：**
> - **macOS Apple Silicon（Apple 官方签名公证 `.dmg`）**：下载 [`Moltskin-0.12.0-beta-macOS-arm64.dmg`](https://github.com/yushui2022/Moltskin/releases/download/v0.12.0-beta/Moltskin-0.12.0-beta-macOS-arm64.dmg)，拖入 `Applications` 双击即用，内置设置页一键无损更新 · [查看发布说明](https://github.com/yushui2022/Moltskin/releases/tag/v0.12.0-beta)
> - **Windows 10 / 11 x64（便携绿色一体包 `.zip`）**：下载 [`Moltskin-0.9.0-beta.2-Windows-x64.zip`](https://github.com/yushui2022/Moltskin/releases/download/v0.9.0-beta.2-windows.1/Moltskin-0.9.0-beta.2-Windows-x64.zip)，解压后双击 **`Moltskin.exe`** 直开（内置自研内核与便携运行环境，不写注册表）· [查看发布说明](https://github.com/yushui2022/Moltskin/releases/tag/v0.9.0-beta.2-windows.1)

### 方式一：macOS Apple Silicon 独立客户端 `.dmg`（Apple 官方公证签名，拖拽即装）
1. 从 [GitHub Releases](https://github.com/yushui2022/Moltskin/releases/tag/v0.12.0-beta) 下载 [`Moltskin-0.12.0-beta-macOS-arm64.dmg`](https://github.com/yushui2022/Moltskin/releases/download/v0.12.0-beta/Moltskin-0.12.0-beta-macOS-arm64.dmg)。
2. 双击打开镜像，将 **`Moltskin`** 拖入右侧 **`Applications`** 文件夹。
3. 在「应用程序」或启动台中双击 **`Moltskin`** 即可直接进入工作台（内置自研内核、独立运行环境、右上角菜单栏常驻管家，以及设置页一键无损版本升级）。

### 方式二：Windows 10 / 11 x64 便携客户端 `.zip`（免安装绿色包，双击直开）
1. 从 [GitHub Releases](https://github.com/yushui2022/Moltskin/releases/tag/v0.9.0-beta.2-windows.1) 下载 [`Moltskin-0.9.0-beta.2-Windows-x64.zip`](https://github.com/yushui2022/Moltskin/releases/download/v0.9.0-beta.2-windows.1/Moltskin-0.9.0-beta.2-Windows-x64.zip)。
2. 解压完整压缩包到任意可写目录（建议路径不含中文和空格；后续手动更新版本时保留目录内的 `data\` 文件夹即可无损继承全部环境与登录态）。
3. 双击 **`Moltskin.exe`** 直接打开桌面工作台（内置自研 Chromium 158 与便携 Python 3.11，无需安装 Python，不写注册表；若首次触发 SmartScreen 提示，点击「更多信息 → 仍要运行」即可）。

### 方式三：从源码运行（macOS / Windows / Linux）

```bash
git clone https://github.com/yushui2022/Moltskin.git
cd Moltskin

uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt

# 指定自研 Moltskin Chromium 路径（macOS .app 或 Windows Browser\chrome.exe，编译指南见 chromium/README.md）：
export MOLTSKIN_CHROMIUM_BINARY="/path/to/Moltskin Browser.app"

# 启动独立桌面工作台与本地守护服务：
.venv/bin/python chromium/open_panel.py

# 或直接启动本地 HTTP/WebSocket 服务（http://127.0.0.1:8765）：
.venv/bin/python run.py
```

---

## 自动化验证与回归测试

```bash
# 运行单元、API、代理解析、加密库与前端契约回归测试：
.venv/bin/pytest

# 连同自研 Moltskin Chromium 真机内核启动、指纹防关联与内嵌实时投屏全量验证：
MOLTSKIN_TEST_NATIVE_BROWSERS=1 .venv/bin/pytest
```

---

## 目录结构

```text
Moltskin/
├── apps/
│   └── ios/                  # 原生 iOS 17+ 物理沙盒多开浏览器、隔离世界 AI 控窗与电脑远控伴侣端
├── chromium/                 # Chromium 159.0.8154.59 跨平台构建脚本、macOS/Windows 打包与进程隔离组件
│   └── patches/              # 0001..0010 共 10 项正交 C++ 子系统补丁（由原 42 项增量补丁合并）
├── moltskin/
│   ├── services/core/        # FastAPI 核心服务、并发 AI 中控、60fps 实时投屏桥、本地代理桥、无痕 CDP、更新器与 MCP
│   └── client.py             # Python SDK 客户端
├── platforms/                # 跨平台进程、窗口与目录锁适配层（macOS / Windows / Linux）
├── release/                  # macOS 签名公证 DMG（release/macos/）与 Windows 原生启动器（release/windows/）
├── web/                      # 零构建工作台前端（index.html）、独立指纹起始页（workbench.html）与离线字体
└── tests/                    # API、UI、拟人隐身操控与真实浏览器内核逐项指纹回归测试集
```

## 开源协议

MIT License — 详见 [LICENSE](LICENSE) 与 [NOTICE](NOTICE)。

---

## 免责与合规声明

1. **仅供学习与技术研究**：本项目旨在探索 Chromium 浏览器内核隐私保护、多环境进程隔离与确定性自动化测试架构，**仅供安全研究、跨境合规测试与技术学习参考**。
2. **地域与网络合规限制**：**严禁在中国大陆地区（不含港澳台地区）违规使用本项目**，亦严禁针对中国大陆境内的任何网站、平台、应用或信息系统实施批量注册、自动化操控或未授权访问。本软件仅为本地浏览器内核与环境管理工具，**内置不包含、亦不提供任何跨境联网（VPN / 翻墙）或绕过网络监管的功能与服务**。
3. **合法用途与责任自负**：严禁将本项目用于任何违反使用者所在地法律法规或违反第三方平台服务条款的行为（包括但不限于网络攻击、恶意爬取、欺诈、刷量控评、黑灰产等）。本软件按“原样（AS IS）”开源提供，使用者下载、编译或运行本项目即视为已充分知悉并同意自行承担全部合规义务与法律风险，项目作者及贡献者不对因使用或滥用本项目引发的任何直接、间接或连带损失承担责任。
