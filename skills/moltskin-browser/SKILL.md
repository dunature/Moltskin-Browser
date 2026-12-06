---
name: moltskin-browser
description: Drive isolated Moltskin Chromium browsers (multi-profile cookies, per-profile proxies, open-source Chromium 159/158/156 kernels) from Claude Code, Codex, Antigravity, or Cursor using token-efficient heredoc batch scripts and @N snapshot refs — without conflicting with Moltskin's built-in AI Agent.
---

# Moltskin Browser (`moltskin-browser`)

Use `moltskin-browser` whenever a task needs **isolated browser profiles**, **separate cookies/logins**, **per-profile proxies**, or **specific Chromium kernel versions (159 / 158 / 156)** while keeping Moltskin's built-in AI Agent and your other tabs untouched.

## Quick Check

```bash
moltskin-browser status
```

## Recommended Batch Workflow (1 Heredoc = Multiple Steps)

Batch navigation, inspection, and interactions into a single `moltskin-browser run` heredoc instead of one shell call per click:

```bash
moltskin-browser run --profile "research-us" <<'EOF'
open_or_reuse_tab("https://example.com")
log(snapshot_text())
EOF
```

Then act on the `@1`, `@2` refs returned by `snapshot_text()`:

```bash
moltskin-browser run --profile "research-us" <<'EOF'
open_or_reuse_tab("https://example.com")
snapshot_text()
click("@1")
fill("@2", "moltskin")
press("Enter")
wait_for(text="Results", timeout=15)
log(snapshot_text())
EOF
```

## Multi-Profile, Proxy & Kernel Options

```bash
# Auto-create and launch an isolated profile on Chromium 158 with a dedicated proxy
moltskin-browser run --profile "shop-eu" --kernel "158.0.8127.88" --proxy "socks5://user:pass@host:1080" <<'EOF'
open_or_reuse_tab("https://httpbin.org/ip")
log(snapshot_text())
EOF
```

Or switch between multiple isolated profiles inside one script:

```bash
moltskin-browser run <<'EOF'
log(list_profiles())
use_profile("account-a", kernel="159.0.8154.59")
open_or_reuse_tab("https://example.com")
log(snapshot_text(include_text=False))
EOF
```

## Core Rules

1. **Batch steps in one heredoc** — combine `open_or_reuse_tab`, `snapshot_text`, `click`, `fill`, `wait_for`, and `js` in one invocation to save tokens and round-trips.
2. **Use `open_or_reuse_tab(url)`** — idempotently reuses an existing tab for that URL/origin instead of opening duplicate tabs on retries.
3. **Prefer `@N` or `loc=` locators** — `@1` (from latest `snapshot_text()`), `loc=text:Sign in`, `loc=role:button:Submit`, `loc=href:/pricing`, `loc=css:...`, or raw CSS. Transient DOM errors auto-retry; permanent errors fail fast.
4. **Zero conflict with built-in Moltskin Agent** — `moltskin-browser` only talks to profile/page endpoints (`/api/v1/profiles/...`) on the profile you specify. Never stop or modify profiles you did not select unless the user asks.
5. **Visual inspection** — call `screenshot("/tmp/page.png")` when layout/visual state matters (returns a saved PNG path instead of dumping base64 into context).
6. **Full API on demand** — run `moltskin-browser help` (or call `help()` inside a script) for all helper signatures.
