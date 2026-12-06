"""High-speed, vertically specialized Platform CLI adapters for `moltskin-browser site`.

Two-tier execution for maximum speed and token efficiency (~90% fewer tokens):
- Tier 1 (Direct API fast path, ~200–400ms): HN top/search, GitHub search/repo.
- Tier 2 (Fast isolated browser path, ~0.8–1.5s): non-blocking tab navigation
  (`wait=False`) + tight 200ms polling + embedded JSON / targeted DOM extraction
  for YouTube (search, trending, transcript, comments), Amazon (search, product),
  X (search, home, thread, profile), TikTok (search, feed, profile),
  Xiaohongshu (search, explore, note), Reddit (search, hot), GitHub trending.
"""

from __future__ import annotations

import json
import re
import shutil
import time
from typing import Any
from urllib.parse import quote_plus
from urllib.request import Request, urlopen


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
        "actions": ("search", "trending", "transcript", "comments"),
        "default_profile": "YouTube · 频道主号",
        "examples": [
            'moltskin-browser site youtube search "AI agent" --limit 5',
            'moltskin-browser site youtube transcript "https://www.youtube.com/watch?v=FwOTs4UxQS4"',
            'moltskin-browser site youtube comments "https://www.youtube.com/watch?v=FwOTs4UxQS4" --limit 8',
        ],
    },
    "amazon": {
        "label": "Amazon",
        "actions": ("search", "product"),
        "default_profile": "Amazon · US 店",
        "examples": [
            'moltskin-browser site amazon search "usb c hub" --limit 8',
            'moltskin-browser site amazon product B09B8V1LZ3',
        ],
    },
    "x": {
        "label": "X (Twitter)",
        "actions": ("search", "home", "thread", "profile"),
        "default_profile": "X · 推文运营号",
        "examples": [
            'moltskin-browser site x search "moltskin" --limit 8',
            'moltskin-browser site x profile "@elonmusk" --limit 5',
            'moltskin-browser site x thread "https://x.com/user/status/123456"',
        ],
    },
    "tiktok": {
        "label": "TikTok",
        "actions": ("search", "feed", "profile"),
        "default_profile": "TikTok · 短视频主号",
        "examples": [
            'moltskin-browser site tiktok search "ai tools" --limit 8',
            'moltskin-browser site tiktok profile "@tiktok" --limit 6',
        ],
    },
    "xhs": {
        "label": "小红书 (Xiaohongshu)",
        "actions": ("search", "explore", "note"),
        "default_profile": "小红书主号",
        "examples": [
            'moltskin-browser site xhs search "效率工具" --limit 8',
            'moltskin-browser site xhs note "https://www.xiaohongshu.com/explore/..."',
        ],
    },
    "reddit": {
        "label": "Reddit",
        "actions": ("search", "hot"),
        "default_profile": "Reddit · 社区口碑号",
        "examples": [
            'moltskin-browser site reddit search "local llm" --limit 8',
            'moltskin-browser site reddit hot LocalLLaMA --limit 8',
        ],
    },
    "github": {
        "label": "GitHub",
        "actions": ("search", "trending", "repo"),
        "default_profile": "agent-github",
        "examples": [
            'moltskin-browser site github repo yushui2022/Moltskin-Browser',
            'moltskin-browser site github search "fingerprint browser" --limit 6',
            'moltskin-browser site github trending --limit 8',
        ],
    },
    "hn": {
        "label": "Hacker News",
        "actions": ("top", "search"),
        "default_profile": "agent-hn",
        "examples": [
            'moltskin-browser site hn top --limit 10',
            'moltskin-browser site hn search "chromium" --limit 8',
        ],
    },
}


# ---------------------------------------------------------------------------
# Tier 1: Direct Public JSON Fast Path (~200–400ms, zero browser render wait)
# ---------------------------------------------------------------------------

def _http_get_json(url: str, timeout: float = 8.0) -> Any:
    req = Request(
        url,
        headers={
            "User-Agent": "Moltskin-CLI/1.0 (+https://github.com/yushui2022/Moltskin-Browser)",
            "Accept": "application/json",
        },
    )
    with urlopen(req, timeout=timeout) as resp:  # noqa: S310
        return json.loads(resp.read().decode("utf-8"))


def _try_direct_fast_path(
    platform: str,
    action: str,
    query: str,
    limit: int,
    *,
    t0: float,
) -> dict[str, Any] | None:
    """Return fast-path structured JSON for public API endpoints, or None."""
    lim = max(1, min(30, int(limit or 8)))
    q = (query or "").strip()

    try:
        if platform == "hn" and action in ("top", "search"):
            if action == "top":
                api_url = f"https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage={lim}"
            else:
                api_url = f"https://hn.algolia.com/api/v1/search?query={quote_plus(q)}&tags=story&hitsPerPage={lim}"
            data = _http_get_json(api_url)
            items = [
                {
                    "title": h.get("title") or "",
                    "author": h.get("author") or "",
                    "points": h.get("points") or 0,
                    "comments": h.get("num_comments") or 0,
                    "url": h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID', '')}",
                    "hn_url": f"https://news.ycombinator.com/item?id={h.get('objectID', '')}",
                }
                for h in (data.get("hits") or [])[:lim]
            ]
            return {
                "platform": "hn",
                "action": action,
                "query": q,
                "mode": "fast_api",
                "elapsed_ms": int((time.monotonic() - t0) * 1000),
                "count": len(items),
                "items": items,
            }

        if platform == "github" and action == "search":
            api_url = f"https://api.github.com/search/repositories?q={quote_plus(q)}&sort=stars&per_page={lim}"
            data = _http_get_json(api_url)
            items = [
                {
                    "repo": r.get("full_name") or "",
                    "description": (r.get("description") or "")[:200],
                    "stars": r.get("stargazers_count") or 0,
                    "forks": r.get("forks_count") or 0,
                    "language": r.get("language") or "",
                    "url": r.get("html_url") or "",
                }
                for r in (data.get("items") or [])[:lim]
            ]
            return {
                "platform": "github",
                "action": "search",
                "query": q,
                "mode": "fast_api",
                "elapsed_ms": int((time.monotonic() - t0) * 1000),
                "count": len(items),
                "items": items,
            }

        if platform == "github" and action == "repo":
            slug = re.sub(r"^https?://github\.com/", "", q).strip("/")
            parts = [s for s in slug.split("/") if s]
            if len(parts) < 2:
                raise ValueError("github repo expects '<owner>/<name>' or a GitHub repo URL.")
            owner_repo = f"{parts[0]}/{parts[1]}"
            r = _http_get_json(f"https://api.github.com/repos/{owner_repo}")
            latest_tag = ""
            try:
                rel = _http_get_json(f"https://api.github.com/repos/{owner_repo}/releases/latest", timeout=4.0)
                latest_tag = rel.get("tag_name") or ""
            except Exception:
                pass
            return {
                "platform": "github",
                "action": "repo",
                "query": owner_repo,
                "mode": "fast_api",
                "elapsed_ms": int((time.monotonic() - t0) * 1000),
                "repo": {
                    "full_name": r.get("full_name") or owner_repo,
                    "description": r.get("description") or "",
                    "stars": r.get("stargazers_count") or 0,
                    "forks": r.get("forks_count") or 0,
                    "open_issues": r.get("open_issues_count") or 0,
                    "language": r.get("language") or "",
                    "license": (r.get("license") or {}).get("spdx_id") or "",
                    "latest_release": latest_tag,
                    "topics": r.get("topics") or [],
                    "updated_at": r.get("pushed_at") or "",
                    "url": r.get("html_url") or f"https://github.com/{owner_repo}",
                },
            }
    except ValueError:
        raise
    except Exception:
        return None
    return None


# ---------------------------------------------------------------------------
# Tier 2: URL Resolution & Platform-Specific Isolated-World Extractors
# ---------------------------------------------------------------------------

def _normalize_yt_url(q: str) -> str:
    s = (q or "").strip()
    if s.startswith("http"):
        return s
    return f"https://www.youtube.com/watch?v={s}"


def _normalize_amazon_product_url(q: str) -> str:
    s = (q or "").strip()
    if s.startswith("http"):
        return s
    return f"https://www.amazon.com/dp/{s}"


def _normalize_handle(q: str) -> str:
    return (q or "").strip().lstrip("@").strip("/")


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
        if a in ("transcript", "comments"):
            return _normalize_yt_url(q)
    elif p == "amazon":
        if a == "search":
            return f"https://www.amazon.com/s?k={enc}"
        if a == "product":
            return _normalize_amazon_product_url(q)
    elif p == "x":
        if a == "search":
            return f"https://x.com/search?q={enc}&src=typed_query&f=live"
        if a == "home":
            return "https://x.com/home"
        if a == "thread":
            return q if q.startswith("http") else f"https://x.com/i/status/{q}"
        if a == "profile":
            return f"https://x.com/{_normalize_handle(q)}"
    elif p == "tiktok":
        if a == "search":
            return f"https://www.tiktok.com/search?q={enc}"
        if a == "feed":
            return "https://www.tiktok.com/"
        if a == "profile":
            return f"https://www.tiktok.com/@{_normalize_handle(q)}"
    elif p == "xhs":
        if a == "search":
            return f"https://www.xiaohongshu.com/search_result?keyword={enc}"
        if a == "explore":
            return "https://www.xiaohongshu.com/explore"
        if a == "note":
            return q if q.startswith("http") else f"https://www.xiaohongshu.com/explore/{q}"
    elif p == "reddit":
        if a == "search":
            return f"https://www.reddit.com/search/?q={enc}"
        if a == "hot":
            sub = q.lstrip("r/").strip()
            return f"https://www.reddit.com/r/{sub}/hot/" if sub else "https://www.reddit.com/hot/"
    elif p == "github":
        if a == "search":
            return f"https://github.com/search?q={enc}&type=repositories"
        if a == "trending":
            return "https://github.com/trending"
        if a == "repo":
            return q if q.startswith("http") else f"https://github.com/{q.strip('/')}"
    elif p == "hn":
        if a == "top":
            return "https://news.ycombinator.com/"
        if a == "search":
            return f"https://hn.algolia.com/?q={enc}"

    raise ValueError(f"Unsupported platform/action: {platform!r} / {action!r}")


def _extractor_js(platform: str, action: str, limit: int) -> str:
    """Return an isolated-world JS snippet (sync or async) for structured extraction."""
    lim = max(1, min(30, int(limit or 8)))
    p = platform.lower()
    a = action.lower()

    if p == "youtube" and a == "transcript":
        return f"""(async () => {{
  const html = document.documentElement.innerHTML;
  const title = (document.querySelector('h1.ytd-watch-metadata, h1.title')?.textContent || document.title || '').trim();
  const channel = (document.querySelector('ytd-channel-name a, #owner-name a')?.textContent || '').trim();
  let tracks = [];
  try {{
    const m = html.match(/"captionTracks":(\\[.*?\\])(?=,"audioTracks"|,"translationLanguages"|\\}})/);
    if (m) tracks = JSON.parse(m[1]);
  }} catch (_) {{}}
  if (!tracks.length) {{
    return {{ url: location.href, title, author: channel, ready: Boolean(title), has_transcript: false, transcript_text: '', segments: [] }};
  }}
  const pick = tracks.find(t => /^en/i.test(t.languageCode || '')) || tracks.find(t => /^zh/i.test(t.languageCode || '')) || tracks[0];
  let segments = [];
  try {{
    const res = await fetch(pick.baseUrl + '&fmt=json3', {{ credentials: 'include' }});
    const txtRaw = await res.text();
    if (txtRaw.trim().startsWith('{{')) {{
      const data = JSON.parse(txtRaw);
      for (const ev of (data.events || [])) {{
        const txt = (ev.segs || []).map(s => s.utf8 || '').join('').replace(/\\s+/g, ' ').trim();
        if (txt) segments.push({{ start_sec: Math.round((ev.tStartMs || 0) / 1000), text: txt }});
      }}
    }}
  }} catch (_) {{}}
  if (!segments.length) {{
    try {{
      const res2 = await fetch(pick.baseUrl, {{ credentials: 'include' }});
      const xml = await res2.text();
      const doc = new DOMParser().parseFromString(xml, 'text/xml');
      for (const node of doc.querySelectorAll('text')) {{
        const txt = (node.textContent || '').replace(/\\s+/g, ' ').trim();
        if (txt) segments.push({{ start_sec: Math.round(Number(node.getAttribute('start') || 0)), text: txt }});
      }}
    }} catch (_) {{}}
  }}
  const fullText = segments.map(s => s.text).join(' ').slice(0, 6000);
  return {{
    url: location.href,
    title,
    author: channel,
    language: pick.languageCode || '',
    has_transcript: segments.length > 0,
    segment_count: segments.length,
    transcript_text: fullText,
    segments: segments.slice(0, {max(lim * 4, 24)}),
  }};
}})()"""

    if p == "youtube" and a == "comments":
        return f"""(() => {{
  window.scrollBy(0, 700);
  const lim = {lim};
  const out = [];
  const rows = document.querySelectorAll('ytd-comment-thread-renderer');
  for (const el of rows) {{
    if (out.length >= lim) break;
    const author = (el.querySelector('#author-text')?.textContent || '').trim();
    const text = (el.querySelector('#content-text')?.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 280);
    const likes = (el.querySelector('#vote-count-middle')?.textContent || '').trim();
    if (!text) continue;
    out.push({{ author, text, likes }});
  }}
  return {{ url: location.href, title: document.title, items: out }};
}})()"""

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
    const dur = (el.querySelector('ytd-thumbnail-overlay-time-status-renderer #text, badge-shape')?.textContent || '').trim();
    out.push({{ title, author: ch, duration: dur, meta, url: href }});
  }}
  return {{ url: location.href, title: document.title, items: out }};
}})()"""

    if p == "amazon" and a == "product":
        return """(() => {
  const title = (document.querySelector('#productTitle')?.textContent || '').trim();
  const brand = (document.querySelector('#bylineInfo')?.textContent || '').trim();
  const price = (document.querySelector('.a-price .a-offscreen, #priceblock_ourprice, #priceblock_dealprice')?.textContent || '').trim();
  const rating = (document.querySelector('#acrPopover .a-icon-alt, span[data-hook="rating-out-of-text"]')?.textContent || '').trim();
  const reviews = (document.querySelector('#acrCustomerReviewText')?.textContent || '').trim();
  const avail = (document.querySelector('#availability span')?.textContent || '').trim();
  const bullets = Array.from(document.querySelectorAll('#feature-bullets li span.a-list-item'))
    .map(el => el.textContent.replace(/\\s+/g, ' ').trim())
    .filter(t => t && !/Make sure this fits/i.test(t))
    .slice(0, 6);
  const m = location.pathname.match(/\\/dp\\/([A-Z0-9]{10})/i);
  return {
    url: location.href,
    title: title || document.title,
    product: title ? { asin: m ? m[1] : '', title, brand, price, rating, reviews, availability: avail, bullets } : null,
  };
})()"""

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
    const reviews = (el.querySelector('span[aria-label$="ratings"], .s-underline-text')?.textContent || '').trim();
    const sponsored = Boolean(el.querySelector('.puis-sponsored-label-text'));
    const href = a?.href || (asin ? `https://www.amazon.com/dp/${{asin}}` : '');
    out.push({{ asin, title: title.slice(0, 180), price, rating, reviews, sponsored, url: href }});
  }}
  return {{ url: location.href, title: document.title, items: out }};
}})()"""

    if p == "x" and a == "profile":
        return f"""(() => {{
  const lim = {lim};
  const bio = (document.querySelector('[data-testid="UserDescription"]')?.textContent || '').trim();
  const name = (document.querySelector('[data-testid="UserName"]')?.textContent || '').trim();
  const followers = (document.querySelector('a[href$="/verified_followers"] span, a[href$="/followers"] span')?.textContent || '').trim();
  const following = (document.querySelector('a[href$="/following"] span')?.textContent || '').trim();
  const out = [];
  for (const art of document.querySelectorAll('article[data-testid="tweet"]')) {{
    if (out.length >= lim) break;
    const text = (art.querySelector('[data-testid="tweetText"]')?.textContent || '').trim();
    const timeEl = art.querySelector('time');
    if (!text) continue;
    out.push({{ text: text.slice(0, 280), time: timeEl?.getAttribute('datetime') || '', url: timeEl?.closest('a')?.href || '' }});
  }}
  const loginWall = /login|flow\\/login/i.test(location.pathname);
  return {{ url: location.href, title: document.title, login_required: loginWall, profile_meta: {{ name, bio, followers, following }}, items: out }};
}})()"""

    if p == "x":
        return f"""(() => {{
  const lim = {lim};
  const out = [];
  for (const art of document.querySelectorAll('article[data-testid="tweet"]')) {{
    if (out.length >= lim) break;
    const text = (art.querySelector('[data-testid="tweetText"]')?.textContent || '').trim();
    const user = (art.querySelector('[data-testid="User-Name"]')?.textContent || '').trim();
    const timeEl = art.querySelector('time');
    const link = timeEl?.closest('a')?.href || '';
    const ts = timeEl?.getAttribute('datetime') || '';
    const likes = (art.querySelector('[data-testid="like"]')?.textContent || '').trim();
    const replies = (art.querySelector('[data-testid="reply"]')?.textContent || '').trim();
    const retweets = (art.querySelector('[data-testid="retweet"]')?.textContent || '').trim();
    if (!text && !user) continue;
    out.push({{ author: user.slice(0, 80), text: text.slice(0, 280), likes, retweets, replies, time: ts, url: link }});
  }}
  const loginWall = /login|flow\\/login/i.test(location.pathname);
  return {{ url: location.href, title: document.title, login_required: loginWall, items: out }};
}})()"""

    if p == "tiktok" and a == "profile":
        return f"""(() => {{
  const lim = {lim};
  const name = (document.querySelector('[data-e2e="user-title"]')?.textContent || '').trim();
  const subtitle = (document.querySelector('[data-e2e="user-subtitle"]')?.textContent || '').trim();
  const bio = (document.querySelector('[data-e2e="user-bio"]')?.textContent || '').trim();
  const followers = (document.querySelector('[data-e2e="followers-count"]')?.textContent || '').trim();
  const likes = (document.querySelector('[data-e2e="likes-count"]')?.textContent || '').trim();
  const out = [];
  const seen = new Set();
  for (const a of document.querySelectorAll('a[href*="/video/"]')) {{
    if (out.length >= lim) break;
    if (!a.href || seen.has(a.href)) continue;
    seen.add(a.href);
    const desc = (a.getAttribute('title') || a.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 160);
    out.push({{ title: desc, url: a.href }});
  }}
  return {{ url: location.href, title: document.title, profile_meta: {{ name, subtitle, bio, followers, likes }}, items: out }};
}})()"""

    if p == "tiktok":
        return f"""(() => {{
  const lim = {lim};
  const out = [];
  const seen = new Set();
  for (const a of document.querySelectorAll('a[href*="/video/"]')) {{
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

    if p == "xhs" and a == "note":
        return f"""(() => {{
  const lim = {lim};
  const title = (document.querySelector('#detail-title, .title')?.textContent || '').trim();
  const desc = (document.querySelector('#detail-desc, .desc')?.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 1200);
  const author = (document.querySelector('.author-wrapper .username, .username')?.textContent || '').trim();
  const likes = (document.querySelector('.like-wrapper .count')?.textContent || '').trim();
  const comments = [];
  for (const c of document.querySelectorAll('.comment-item, .parent-comment')) {{
    if (comments.length >= lim) break;
    const ca = (c.querySelector('.author-wrapper .name, .name')?.textContent || '').trim();
    const ct = (c.querySelector('.content')?.textContent || '').trim().slice(0, 200);
    if (ct) comments.push({{ author: ca, text: ct }});
  }}
  const loginWall = Boolean(document.querySelector('.login-modal, .login-container'));
  return {{ url: location.href, title: title || document.title, login_required: loginWall, note: (title || desc) ? {{ title, author, likes, desc, comments }} : null }};
}})()"""

    if p == "xhs":
        return f"""(() => {{
  const lim = {lim};
  const out = [];
  for (const el of document.querySelectorAll('section.note-item')) {{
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

    if p == "reddit":
        return f"""(() => {{
  const lim = {lim};
  const out = [];
  const seen = new Set();
  for (const el of document.querySelectorAll('shreddit-post, [data-testid="post-container"], a[data-testid="post-title"]')) {{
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

    if p == "github":
        return f"""(() => {{
  const lim = {lim};
  const out = [];
  for (const el of document.querySelectorAll('article.Box-row, [data-testid="results-list"] > div')) {{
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

    return f"""(() => {{
  const lim = {lim};
  const out = [];
  for (const tr of document.querySelectorAll('tr.athing')) {{
    if (out.length >= lim) break;
    const a = tr.querySelector('.titleline a');
    if (!a) continue;
    const pts = (tr.nextElementSibling?.querySelector('.score')?.textContent || '').trim();
    out.push({{ title: a.textContent.trim(), points: pts, url: a.href }});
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
                "examples": list(spec["examples"]),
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
    """Execute a built-in platform CLI action (fast API path or fast isolated browser)."""
    t0 = time.monotonic()
    p = (platform or "").strip().lower()
    a = (action or "").strip().lower()
    if p not in SITE_SPECS:
        raise ValueError(f"Unknown platform '{platform}'. Available: {', '.join(SITE_SPECS)}")
    spec = SITE_SPECS[p]
    if a not in spec["actions"]:
        raise ValueError(f"Unsupported action '{action}' for {p}. Available: {', '.join(spec['actions'])}")
    requires_query = a in ("search", "transcript", "comments", "product", "thread", "profile", "note", "repo")
    if requires_query and not (query or "").strip():
        raise ValueError(f"'{a}' on {p} requires a target query / URL / handle.")

    # Tier 1: Sub-second public API fast path when no custom profile/proxy override is requested
    if not profile and not proxy:
        fast = _try_direct_fast_path(p, a, query, limit, t0=t0)
        if fast is not None:
            return fast

    # Tier 2: Fast isolated browser path (non-blocking navigation + 200ms polling)
    target_url = build_site_url(p, a, query)
    chosen_profile = (profile or "").strip()
    if not chosen_profile:
        existing = session.list_profiles()
        by_name = {str(x.get("name") or ""): x for x in existing}
        if spec["default_profile"] in by_name:
            chosen_profile = spec["default_profile"]
        else:
            for x in existing:
                nm = str(x.get("name") or "").lower()
                if p in nm or spec["label"].split()[0].lower() in nm:
                    chosen_profile = str(x["name"])
                    break
        if not chosen_profile:
            chosen_profile = f"cli-{p}"

    prof_info = session.use_profile(chosen_profile, create=True, kernel=kernel, proxy=proxy)
    session.open_or_reuse_tab(target_url, wait=False)

    extractor = _extractor_js(p, a, limit)
    deadline = time.monotonic() + max(2.0, float(wait_seconds))
    extracted: dict[str, Any] = {"url": target_url, "title": "", "items": []}
    while True:
        try:
            res = session.js(extractor, isolated=True, await_promise=True)
            if isinstance(res, dict) and isinstance(res.get("result"), dict):
                payload = res["result"]
            elif isinstance(res, dict) and isinstance(res.get("value"), dict):
                payload = res["value"]
            else:
                payload = res
            if isinstance(payload, dict):
                extracted = payload
                done = bool(
                    extracted.get("items")
                    or extracted.get("has_transcript")
                    or extracted.get("product")
                    or extracted.get("note")
                    or extracted.get("login_required")
                    or (extracted.get("profile_meta") and any(extracted["profile_meta"].values()))
                )
                if done:
                    break
        except Exception:
            pass
        if time.monotonic() >= deadline:
            break
        time.sleep(0.2)

    elapsed_ms = int((time.monotonic() - t0) * 1000)
    result: dict[str, Any] = {
        "platform": p,
        "action": a,
        "query": query,
        "mode": "isolated_browser",
        "elapsed_ms": elapsed_ms,
        "profile": prof_info.get("name") or chosen_profile,
        "profile_id": prof_info.get("id") or "",
        "url": extracted.get("url") or target_url,
        "title": extracted.get("title") or "",
    }
    for key in ("author", "language", "has_transcript", "segment_count", "transcript_text", "segments", "product", "note", "profile_meta"):
        if key in extracted and extracted[key] not in (None, ""):
            result[key] = extracted[key]
    if "items" in extracted:
        items = extracted.get("items") or []
        result["count"] = len(items)
        result["items"] = items[:limit]
    if extracted.get("login_required"):
        result["login_required"] = True
        result["hint"] = "This platform requires login or verification in the visible Moltskin window."
    return result
