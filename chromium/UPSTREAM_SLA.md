# Chromium Upstream Maintenance & Security SLA

Custom Chromium forks carry a real long-term security risk if upstream CVE fixes fall behind. This document defines Moltskin's public Chromium tracking policy, target response SLAs, and semi-automated rebase workflow.

## 1. Tracked Release Channel

Moltskin tracks **Chromium Extended Stable / Stable** (pinned with both version and verified 40-char Gitiles commit hash in [`chromium/upstream.json`](upstream.json) and verified by [`chromium/verify_upstream.py`](verify_upstream.py)):

- **Security minor updates (same milestone, e.g. `M.0.YYYY.Z1 -> M.0.YYYY.Z2`)**:
  - Published roughly every 2 weeks by Google with security backports and minimal Blink/Content API churn.
  - Because minor security releases rarely alter patched call sites, Moltskin's patch set applies cleanly or via automatic 3-way merge (`git apply --3way`).
- **Major milestone upgrades (Extended Stable cycle, ~every 8 weeks)**:
  - Rebase all Moltskin patches onto the new Extended Stable milestone, run native fingerprint/compatibility tests, and publish updated desktop binaries.

## 2. Target Security Follow-up SLA

| Upstream Event | Target Rebase & Draft PR | Target Binary Release |
| --- | --- | --- |
| **Actively exploited 0-day / Critical CVE** (V8, Mojo, Skia, Sandbox escape) | **≤ 72 hours** (same-milestone security minor) | Immediately after native smoke verification |
| **Routine Stable / Extended Stable security minor** | **≤ 7 days** | Next scheduled patch release |
| **Major Chromium milestone (Extended Stable)** | **Every 8 weeks** | After full platform build & regression verification |

> **Honest status note**: Moltskin is currently in early Beta maintained by a small team. These SLAs represent our engineering targets backed by the automation below; if a release ever falls behind target, users are encouraged to check `chromium/upstream.json` before trusting high-value production accounts.

## 3. Semi-Automated Rebase Pipeline

To make single-maintainer / small-team upstream tracking sustainable without cloud disk overhead or unchecked AI edits:

1. **Zero-cost version check** ([`rebase_upstream.py check`](rebase_upstream.py)):
   - Queries Google's official Chrome VersionHistory API and Gitiles tag endpoint.
   - Exits immediately with zero LLM/token cost when `chromium/upstream.json` is already current.
2. **Pure-Git isolated rebase** (`rebase_upstream.py rebase`):
   - Protected by a non-blocking POSIX file lock (`chromium/.rebase.lock`) so scheduled runs never collide.
   - Creates an isolated branch `moltskin-rebase-<version>` on the local Chromium checkout and applies every patch as an individual commit (`git apply` → `git apply --3way`).
3. **Strictly scoped AI conflict assistance** (`--ai-fix`, optional):
   - Only invoked on actual 3-way merge conflicts (`conflict_files`).
   - Enforces a **file-path whitelist** (blocks any edit outside `conflict_files`, such as `args.gn` or unrelated security settings) and verifies zero leftover conflict markers before committing.
4. **Human-reviewed Draft PR** (`rebase_upstream.py export --draft-pr`):
   - Exports clean patches back to `chromium/patches/`, updates `chromium/upstream.json`, pushes to `chore/chromium-rebase-<version>`, and opens a **Draft PR** against `main`.
   - Automated runs **never push directly to `main`**.

### Local Scheduling (macOS `launchd`)

Use [`chromium/schedule_rebase.sh`](schedule_rebase.sh) manually or install [`chromium/com.moltskin.chromium-rebase.plist.template`](com.moltskin.chromium-rebase.plist.template) into `~/Library/LaunchAgents/` for weekly automated checks. Keep API keys exclusively in the gitignored `.env` file.

## 4. Patch Consolidation Roadmap (42 → ~10 Orthogonal Patches)

The current 42 patches (~7,800 lines total) accumulated chronologically, causing several Chromium files (Canvas, Audio, WebGL, Fonts, WebRTC) to be touched by 3–4 sequential patches. During the next major milestone upgrade with a live Chromium checkout, we plan to squash them into ~10 orthogonal subsystem patches (`01-canvas` through `10-windows`) so each upstream file is touched by at most one patch, cutting rebase conflict rates by more than half.
