"""Built-in Platform CLI adapters for `moltskin-browser site <platform> <action>`.

Turns high-frequency platforms (YouTube, X, TikTok, Reddit, Amazon, Xiaohongshu,
GitHub, Hacker News) into one-line, token-efficient structured JSON commands
running on Moltskin's isolated multi-profile Chromium engine.
"""

from __future__ import annotations

import shutil
import time
from typing import Any
from urllib.parse import quote_plus


# External official CLIs detected on the host for the unified CLI directory.
EXTERNAL_CLIS: tuple[dict[str, str], ...] = (
    {
        "name": "douyin-open-cli",
        "platform": "抖音 (Douyin Official)",
        "binary": "douyin-open-cli",
        "purpose": "Official Douyin CLI (transcripts, comments, dry-run publish, AI clone)",
    },
    {
        "name": "gh",
        "platform": "GitHub Official",
        "binary": "gh",
        "purpose": "Official GitHub CLI (PRs, issues, releases, workflows)",
    },
)


SITE_SPECS: dict[str, dict[str, Any]] = {
    "youtube": {
        "label": "YouTube",
        "actions": ("search", "trending"),
        "default_profile": "YouTube · 频道主号",
        "example": 'moltskin-browser site youtube search "AI agent" --limit 8',
    },
    "x": {
        "label": "X (Twitter)",
        "actions": ("search", "home"),
        "default_profile": "X · 推文运营号",
        "example": 'moltskin-browser site x search "moltskin" --limit 8',
    },
    "tiktok": {
        "label": "TikTok",
        "actions": ("search", "feed"),
        "default_profile": "TikTok · 短视频主号",
        "example": 'moltskin-browser site tiktok search "ai tools" --limit 8',
    },
    "reddit": {
        "label": "Reddit",
        "actions": ("search", "hot"),
        "default_profile": "Reddit · 社区口碑号",
        "example": 'moltskin-browser site reddit search "local llm" --limit 8',
    },
    "amazon": {
        "label": "Amazon",
        "actions": ("search",),
        "default_profile": "Amazon · US 店",
        "example": 'moltskin-browser site amazon search "usb c hub" --limit 8',
    },
    "xhs": {
        "label": "小红书 (Xiaohongshu)",
        "actions": ("search", "explore"),
        "default_profile": "小红书主号",
        "example": 'moltskin-browser site xhs search "效率工具" --limit 8',
    },
    "github": {
        "label": "GitHub",
        "actions": ("search", "trending"),
        "default_profile": "agent-github",
        "example": 'moltskin-browser site github trending --limit 8',
    },
    "hn": {
        "label": "Hacker News",
        "actions": ("top", "search"),
        "default_profile": "agent-hn",
        "example": 'moltskin-browser site hn top --limit 10',
    },
}


def build_site_url(platform: str, action: str, query: str = "") -> str:
    """Resolve the direct target URL for a `(platform, action, query)` triple."""
    p = (platform or "").strip().lower()
    a = (action or "").strip().lower()
    q = (query or "").strip()
    enc = quote_plus(q)

    if p == "youtube":
        if a == "search":
            return f"https://www.youtube.com/results?search_query={enc}"
        if a == "trending":
            return "https://www.youtube.com/feed/trending"
    elif p == "x":
        if a == "search":
            return f"https://x.com/search?q={enc}&src=typed_query&f=live"
        if a == "home":
            return "https://x.com/home"
    elif p == "tiktok":
        if a == "search":
            return f"https://www.tiktok.com/search?q={enc}"
        if a == "feed":
            return "https://www.tiktok.com/"
    elif p == "reddit":
        if a == "search":
            return f"https://www.reddit.com/search/?q={enc}"
        if a == "hot":
            sub = q.lstrip("r/").strip()
            return f"https://www.reddit.com/r/{sub}/hot/" if sub else "https://www.reddit.com/hot/"
    elif p == "amazon":
        if a == "search":
            return f"https://www.amazon.com/s?k={enc}"
    elif p == "xhs":
        if a == "search":
            return f"https://www.xiaohongshu.com/search_result?keyword={enc}"
        if a == "explore":
            return "https://www.xiaohongshu.com/explore"
    elif p == "github":
        if a == "search":
            return f"https://github.com/search?q={enc}&type=repositories"
        if a == "trending":
            return "https://github.com/trending"
    elif p == "hn":
        if a == "top":
            return "https://news.ycombinator.com/"
        if a == "search":
            return f"https://hn.algolia.com/?q={enc}"

    raise ValueError(f"Unsupported platform/action: {platform!r} / {action!r}")


def _extractor_js(platform: str, limit: int) -> str:
    """Return an isolated-world JS snippet extracting compact structured items."""
    lim = max(1, min(30, int(limit or 8)))
    p = platform.lower()

    if p == "youtube":
        return f"""(() => {{
  const lim = {lim};
  const out = [];
  const cards = document.querySelectorAll('ytd-video-renderer, ytd-rich-item-renderer');
  for (const el of cards) {{
    if (out.length >= lim) break;
    const a = el.querySelector('a#video-title, a#video-title-link');
    if (!a) continue;
    const title = (a.getAttribute('title') || a.textContent || '').trim();
    const href = a.href || '';
    if (!title || !href) continue;
    const ch = (el.querySelector('ytd-channel-name a, #channel-name a, #text.ytd-channel-name')?.textContent || '').trim();
    const meta = Array.from(el.querySelectorAll('#metadata-line span')).map(s => s.textContent.trim()).filter(Boolean).join(' · ');
    out.push({{ title, author: ch, meta, url: href }});
  }}
  return {{ url: location.href, title: document.title, items: out }};
}})()"""

    if p == "x":
        return f"""(() => {{
  const lim = {lim};
  const out = [];
  const arts = document.querySelectorAll('article[data-testid="tweet"]');
  for (const art of arts) {{
    if (out.length >= lim) break;
    const text = (art.querySelector('[data-testid="tweetText"]')?.textContent || '').trim();
    const user = (art.querySelector('[data-testid="User-Name"]')?.textContent || '').trim();
    const timeEl = art.querySelector('time');
    const link = timeEl?.closest('a')?.href || '';
    const ts = timeEl?.getAttribute('datetime') || '';
    if (!text && !user) continue;
    out.push({{ author: user.slice(0, 80), text: text.slice(0, 280), time: ts, url: link }});
  }}
  const loginWall = /login|flow\\/login/i.test(location.pathname);
  return {{ url: location.href, title: document.title, login_required: loginWall, items: out }};
}})()"""

    if p == "tiktok":
        return f"""(() => {{
  const lim = {lim};
  const out = [];
  const links = document.querySelectorAll('a[href*="/video/"]');
  const seen = new Set();
  for (const a of links) {{
    if (out.length >= lim) break;
    const href = a.href || '';
    if (!href || seen.has(href)) continue;
    seen.add(href);
    const card = a.closest('[data-e2e], div') || a;
    const desc = (a.getAttribute('title') || card.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 180);
    const m = href.match(/\\/@([^\\/]+)\\//);
    out.push({{ author: m ? '@' + m[1] : '', title: desc, url: href }});
  }}
  return {{ url: location.href, title: document.title, items: out }};
}})()"""

    if p == "reddit":
        return f"""(() => {{
  const lim = {lim};
  const out = [];
  const posts = document.querySelectorAll('shreddit-post, [data-testid="post-container"], a[data-testid="post-title"]');
  const seen = new Set();
  for (const el of posts) {{
    if (out.length >= lim) break;
    let title = '', href = '', sub = '';
    if (el.tagName === 'SHREDDIT-POST') {{
      title = (el.getAttribute('post-title') || '').trim();
      href = el.getAttribute('permalink') ? new URL(el.getAttribute('permalink'), location.origin).href : '';
      sub = el.getAttribute('subreddit-prefixed-name') || '';
    }} else if (el.tagName === 'A') {{
      title = (el.textContent || '').trim();
      href = el.href || '';
    }} else {{
      const a = el.querySelector('a[href*="/comments/"]');
      title = (a?.textContent || '').trim();
      href = a?.href || '';
    }}
    if (!title || !href || seen.has(href)) continue;
    seen.add(href);
    out.push({{ title: title.slice(0, 200), subreddit: sub, url: href }});
  }}
  const blocked = /blocked by network security/i.test(document.body?.innerText || '');
  return {{ url: location.href, title: document.title, login_required: blocked, items: out }};
}})()"""

    if p == "amazon":
        return f"""(() => {{
  const lim = {lim};
  const out = [];
  const cards = document.querySelectorAll('div[data-component-type="s-search-result"]');
  for (const el of cards) {{
    if (out.length >= lim) break;
    const asin = el.getAttribute('data-asin') || '';
    const a = el.querySelector('h2 a, a.a-link-normal.s-no-outline');
    const title = (el.querySelector('h2')?.textContent || '').trim();
    if (!title) continue;
    const price = (el.querySelector('.a-price .a-offscreen')?.textContent || '').trim();
    const rating = (el.querySelector('.a-icon-alt')?.textContent || '').trim();
    const href = a?.href || (asin ? `https://www.amazon.com/dp/${{asin}}` : '');
    out.push({{ asin, title: title.slice(0, 180), price, rating, url: href }});
  }}
  return {{ url: location.href, title: document.title, items: out }};
}})()"""

    if p == "xhs":
        return f"""(() => {{
  const lim = {lim};
  const out = [];
  const cards = document.querySelectorAll('section.note-item');
  for (const el of cards) {{
    if (out.length >= lim) break;
    const title = (el.querySelector('.title, a.title span')?.textContent || '').trim();
    const author = (el.querySelector('.author .name, .name')?.textContent || '').trim();
    const likes = (el.querySelector('.like-wrapper .count, .count')?.textContent || '').trim();
    const a = el.querySelector('a[href*="/explore/"], a[href*="/search_result/"], a.cover');
    const href = a?.href || '';
    if (!title && !href) continue;
    out.push({{ title: title.slice(0, 160), author, likes, url: href }});
  }}
  const loginWall = Boolean(document.querySelector('.login-modal, .login-container'));
  return {{ url: location.href, title: document.title, login_required: loginWall, items: out }};
}})()"""

    if p == "github":
        return f"""(() => {{
  const lim = {lim};
  const out = [];
  const rows = document.querySelectorAll('article.Box-row, [data-testid="results-list"] > div');
  for (const el of rows) {{
    if (out.length >= lim) break;
    const a = el.querySelector('h2 a, a[href^="/"]');
    const repo = (a?.textContent || '').replace(/\\s+/g, '').trim();
    const href = a?.href || '';
    if (!repo || !href) continue;
    const desc = (el.querySelector('p')?.textContent || '').trim().slice(0, 200);
    const stars = (el.querySelector('a[href$="/stargazers"], [aria-label*="star"]')?.textContent || '').trim();
    out.push({{ repo, description: desc, stars, url: href }});
  }}
  return {{ url: location.href, title: document.title, items: out }};
}})()"""

    # Hacker News (top or Algolia search)
    return f"""(() => {{
  const lim = {lim};
  const out = [];
  const rows = document.querySelectorAll('tr.athing');
  if (rows.length) {{
    for (const tr of rows) {{
      if (out.length >= lim) break;
      const a = tr.querySelector('.titleline a');
      if (!a) continue;
      const sub = tr.nextElementSibling;
      const pts = (sub?.querySelector('.score')?.textContent || '').trim();
      out.push({{ title: a.textContent.trim(), points: pts, url: a.href }});
    }}
  }} else {{
    for (const art of document.querySelectorAll('article.Story')) {{
      if (out.length >= lim) break;
      const a = art.querySelector('.Story_title a');
      if (!a) continue;
      out.push({{ title: a.textContent.trim(), url: a.href }});
    }}
  }}
  return {{ url: location.href, title: document.title, items: out }};
}})()"""


def list_site_directory() -> dict[str, Any]:
    """Return all built-in platform CLIs and detected host official CLIs."""
    external = []
    for item in EXTERNAL_CLIS:
        path = shutil.which(item["binary"])
        external.append({**item, "installed": bool(path), "path": path or ""})
    return {
        "builtin_sites": [
            {
                "platform": key,
                "label": spec["label"],
                "actions": list(spec["actions"]),
                "example": spec["example"],
            }
            for key, spec in SITE_SPECS.items()
        ],
        "external_official_clis": external,
    }


def run_site_action(
    session: Any,
    platform: str,
    action: str,
    *,
    query: str = "",
    profile: str = "",
    limit: int = 8,
    kernel: str = "",
    proxy: str = "",
    wait_seconds: float = 10.0,
) -> dict[str, Any]:
    """Execute a built-in platform CLI action on an isolated Moltskin profile."""
    p = (platform or "").strip().lower()
    a = (action or "").strip().lower()
    if p not in SITE_SPECS:
        raise ValueError(f"Unknown platform '{platform}'. Available: {', '.join(SITE_SPECS)}")
    spec = SITE_SPECS[p]
    if a not in spec["actions"]:
        raise ValueError(f"Unsupported action '{action}' for {p}. Available: {', '.join(spec['actions'])}")
    if a == "search" and not (query or "").strip():
        raise ValueError(f"'search' on {p} requires a non-empty query.")

    target_url = build_site_url(p, a, query)

    # Pick profile: explicit -> matching default profile if present -> create default
    chosen_profile = (profile or "").strip()
    if not chosen_profile:
        existing = session.list_profiles()
        by_name = {str(x.get("name") or ""): x for x in existing}
        if spec["default_profile"] in by_name:
            chosen_profile = spec["default_profile"]
        else:
            # Match any profile whose name contains the platform label or key
            for x in existing:
                nm = str(x.get("name") or "").lower()
                if p in nm or spec["label"].split()[0].lower() in nm:
                    chosen_profile = str(x["name"])
                    break
        if not chosen_profile:
            chosen_profile = f"cli-{p}"

    prof_info = session.use_profile(chosen_profile, create=True, kernel=kernel, proxy=proxy)
    session.open_or_reuse_tab(target_url)

    # Poll briefly until structured items appear or timeout expires
    extractor = _extractor_js(p, limit)
    deadline = time.monotonic() + max(2.0, float(wait_seconds))
    extracted: dict[str, Any] = {"url": target_url, "title": "", "items": []}
    while True:
        try:
            res = session.js(extractor, isolated=True)
            if isinstance(res, dict) and isinstance(res.get("result"), dict):
                payload = res["result"]
            elif isinstance(res, dict) and isinstance(res.get("value"), dict):
                payload = res["value"]
            else:
                payload = res
            if isinstance(payload, dict):
                extracted = payload
                if extracted.get("items") or extracted.get("login_required"):
                    break
        except Exception:
            pass
        if time.monotonic() >= deadline:
            break
        time.sleep(0.6)

    items = extracted.get("items") or []
    result: dict[str, Any] = {
        "platform": p,
        "action": a,
        "query": query,
        "profile": prof_info.get("name") or chosen_profile,
        "profile_id": prof_info.get("id") or "",
        "url": extracted.get("url") or target_url,
        "title": extracted.get("title") or "",
        "count": len(items),
        "items": items[:limit],
    }
    if extracted.get("login_required"):
        result["login_required"] = True
        result["hint"] = "This platform requires login or verification in the visible Moltskin window."
    return result
