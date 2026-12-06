# Moltskin Platform CLI (`moltskin-browser site`) Verification & Benchmark Report

- **Tested At**: `2026-12-06 20:34:44 +08:00` (`2026-12-06T12:34:44Z`)
- **Host Environment**: `macOS arm64` · Python `3.12` · Moltskin Chromium `159.0.8154.59`
- **Scope**: **12 Platforms · 41 Vertical Actions** (`moltskin/site_cli.py` + `moltskin/browser_cli.py`)

---

## 1. Offline Unit Test Coverage (`pytest`)

- `tests/test_browser_cli.py` + `tests/test_site_cli.py`: **All passed (`0` failed)**
  - Verifies 12 platform registrations & 41 actions (`youtube`, `x`, `tiktok`, `instagram`, `linkedin`, `bilibili`, `douyin`, `xhs`, `amazon`, `reddit`, `github`, `hn`)
  - Verifies platform aliases (`yt`, `twitter`, `ig`, `bili`, `dy`, `xiaohongshu`, `amz`, `li`, `gh`)
  - Verifies URL builders across all 12 platforms
  - Verifies output formatters (`--format json`, `--format md`, `--format table`)
  - Verifies input validation errors for unknown platforms, unsupported actions, and missing required queries

---

## 2. Live Execution Benchmark (`2026-12-06 20:34:44 +08:00`)

Measured end-to-end against live public sites and Moltskin's local daemon (`127.0.0.1:8765`, Chromium `159.0.8154.59`) with zero manual environment variables:

| Platform | Action | Execution Mode | Measured `elapsed_ms` | Result | Notes |
| :--- | :--- | :--- | ---: | :--- | :--- |
| **Bilibili** | `user 946974` | `fast_api` | **156 ms** | PASS (`profile_meta`) | Creator stats (19.26M followers, 134M likes, 959 videos) |
| **Bilibili** | `hot --limit 5` | `fast_api` | **169 ms** | PASS (`5` items) | Live popular feed with views & BV links |
| **Bilibili** | `video BV1ypkyzWEus` | `fast_api` | **178 ms** | PASS (`video`) | Video stats (views, likes, coins, replies, desc) |
| **Hacker News** | `search chromium --limit 5` | `fast_api` | **755 ms** | PASS (`5` items) | Algolia HN JSON API |
| **Hacker News** | `top --limit 5` | `fast_api` | **809 ms** | PASS (`5` items) | Front page stories with points & comment counts |
| **YouTube** | `search "AI agent" --limit 5` | `isolated_browser` | **96 ms** | PASS (`5` items) | Reused open tab; returned title, author, duration, views, URL |
| **TikTok** | `profile @tiktok --limit 4` | `isolated_browser` | **109 ms** | PASS (`profile_meta` + `4` items) | Followers (`97.5M`), likes (`470.6M`), bio & recent videos |
| **GitHub** | `trending --limit 5` | `isolated_browser` | **2,903 ms** | PASS (`5` items) | Trending repositories with stars & descriptions |
| **YouTube** | `channel @JeffSu --limit 4` | `isolated_browser` | **8,131 ms** | PASS (`profile_meta`) | Channel name & bio extracted (video grid hydrates lazily) |
| **Xiaohongshu** | `search "效率工具"` | `isolated_browser` | **2,691 ms** | LOGIN WALL (`login_required: true`) | Cleanly detected login modal; works after 1-time QR login in profile |
| **Reddit** | `hot --limit 5` | `isolated_browser` | **1,895 ms** | LOGIN WALL (`login_required: true`) | Cleanly detected network gate on exit IP; works after login |
| **X (Twitter)** | `search "moltskin"` | `isolated_browser` | **9,340 ms** | LOGIN REQUIRED | X search requires 1-time login in the bound profile |
| **Amazon** | `search "usb c hub" --limit 5` | `isolated_browser` (`cli-amazon`) | **4,577 ms** (冷启动) / **1,401 ms** (复用新词) / **235 ms** (同页复用) | PASS (`5` items) | 使用独立侦察窗口 `cli-amazon`，自动跳过主力店铺 `Amazon · US 店` 保护 |

---

## 2.1 冷启动 vs 复用窗口耗时实测对比（`2026-12-06 20:39 +08:00`）

为了让耗时口径完全透明，以下在同一台机器上对 `cli-amazon` 做了连续三次真实计时：

| 阶段 | 命令 | 实测耗时 (`elapsed_ms`) | 返回条数 | 说明 |
| :--- | :--- | ---: | ---: | :--- |
| **1. 冷启动（Cold Start）** | `moltskin-browser site amazon search "usb c hub" --limit 5` | **4,577 ms** | 5 | 自动新建隔离环境 + 拉起全新 Chromium 159 进程 + 加载页面并提取 |
| **2. 复用窗口 · 新关键词（Warm New Query）** | `moltskin-browser site amazon search "mechanical keyboard" --limit 5` | **1,401 ms** | 5 | 复用已运行窗口，仅执行新页面导航 + 隔离世界提取（提速 **3.3×**） |
| **3. 复用窗口 · 同页提取（Warm Same Tab）** | `moltskin-browser site amazon search "usb c hub" --limit 5` | **235 ms** | 5 | 标签页已加载，直接隔离世界秒级提取（提速 **19.5×**） |

> 完整命令清单与各命令典型耗时见 [cli-reference.md](cli-reference.md)。

---

## 3. Reproducing This Benchmark

```bash
# Run offline unit tests
uv run pytest tests/test_browser_cli.py tests/test_site_cli.py -q

# Inspect the 12-platform directory
moltskin-browser site list --format md

# Sample fast-path & isolated-browser live checks
moltskin-browser site bilibili hot --limit 5 --format table
moltskin-browser site bilibili user 946974 --format table
moltskin-browser site hn top --limit 5 --format table
moltskin-browser site youtube search "AI agent" --limit 5 --format table
moltskin-browser site tiktok profile "@tiktok" --limit 4 --format table
```
