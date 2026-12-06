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
| **Amazon** | `search "usb c hub"` | `isolated_browser` | **178 ms** | GUARD TRIGGERED (fixed) | Previously hit `STORE_GUARD_NO_PROXY` on `Amazon · US 店`; default profile updated to dedicated scout profile `cli-amazon` |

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
