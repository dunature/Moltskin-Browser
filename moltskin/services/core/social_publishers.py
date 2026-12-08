"""Multi-platform social media publishing adapters driven by Moltskin CDP.

Supports all 12 major global & Chinese social platforms:
  TikTok, X, Instagram, YouTube, Xiaohongshu, Douyin, Bilibili,
  Threads, Reddit, LinkedIn, Facebook, Pinterest.

Each adapter follows a unified, resilient lifecycle:
  1. Navigate to the platform's creator studio / composer URL
  2. Detect expired login walls early (fail loudly instead of pretending success)
  3. Trigger composer dialog when needed (Instagram, YouTube, LinkedIn, Threads)
  4. Attach local video / image files via CDP set_file_input
  5. Fill title & full caption/body (no 500-char truncation) with humanized typing
  6. In `auto` mode, advance wizard steps and click the final Publish/Post button
     In `draft` mode, stop right before publishing and leave the window open for review
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import cdp

# Canonical platform studio / publish URLs
PLATFORM_STUDIO_URLS: dict[str, str] = {
    "TikTok": "https://www.tiktok.com/tiktokstudio/upload",
    "X": "https://x.com/compose/post",
    "Instagram": "https://www.instagram.com/",
    "YouTube": "https://studio.youtube.com/",
    "Xiaohongshu": "https://creator.xiaohongshu.com/publish/publish",
    "Douyin": "https://creator.douyin.com/creator-micro/content/upload",
    "Bilibili": "https://member.bilibili.com/platform/upload/video/frame",
    "Threads": "https://www.threads.net/",
    "Reddit": "https://www.reddit.com/submit",
    "LinkedIn": "https://www.linkedin.com/feed/",
    "Facebook": "https://business.facebook.com/latest/composer",
    "Pinterest": "https://www.pinterest.com/pin-creation-tool/",
}

PLATFORM_HOME_URLS: dict[str, str] = {
    "TikTok": "https://www.tiktok.com/explore",
    "X": "https://x.com/home",
    "Instagram": "https://www.instagram.com/",
    "YouTube": "https://www.youtube.com/",
    "Xiaohongshu": "https://www.xiaohongshu.com/explore",
    "Douyin": "https://www.douyin.com/",
    "Bilibili": "https://www.bilibili.com/",
    "Threads": "https://www.threads.net/",
    "Reddit": "https://www.reddit.com/",
    "LinkedIn": "https://www.linkedin.com/feed/",
    "Facebook": "https://www.facebook.com/",
    "Pinterest": "https://www.pinterest.com/",
}

# Friendly aliases so Chinese / lowercase / shorthand names resolve cleanly
_PLATFORM_ALIASES: dict[str, str] = {
    "tiktok": "TikTok",
    "x": "X",
    "twitter": "X",
    "instagram": "Instagram",
    "ig": "Instagram",
    "youtube": "YouTube",
    "yt": "YouTube",
    "xiaohongshu": "Xiaohongshu",
    "xhs": "Xiaohongshu",
    "rednote": "Xiaohongshu",
    "小红书": "Xiaohongshu",
    "douyin": "Douyin",
    "抖音": "Douyin",
    "bilibili": "Bilibili",
    "b站": "Bilibili",
    "threads": "Threads",
    "reddit": "Reddit",
    "linkedin": "LinkedIn",
    "facebook": "Facebook",
    "fb": "Facebook",
    "pinterest": "Pinterest",
}

_LOGIN_URL_HINTS = (
    "/login",
    "/signin",
    "/sign-in",
    "/i/flow/login",
    "accounts.google.com/v3/signin",
    "passport.bilibili.com",
    "accounts/login",
    "/auth/login",
)

_VIDEO_EXTS = {".mp4", ".mov", ".webm", ".m4v", ".mkv", ".avi"}


def normalize_platform(raw: str | None) -> str:
    s = (raw or "").strip()
    if not s:
        return "X"
    return _PLATFORM_ALIASES.get(s.lower(), s)


@dataclass
class PublishResult:
    platform: str
    studio_url: str
    publish_mode: str = "auto"
    login_required: bool = False
    uploaded_count: int = 0
    title_filled: bool = False
    body_filled: bool = False
    published: bool = False
    steps: list[str] = field(default_factory=list)
    warning: str = ""

    @property
    def summary(self) -> str:
        if self.login_required:
            return f"{self.platform} 登录态已失效，请先在窗口内重新登录（{self.studio_url}）"
        done_parts: list[str] = []
        if self.uploaded_count:
            done_parts.append(f"上传 {self.uploaded_count} 个素材")
        if self.title_filled:
            done_parts.append("填入标题")
        if self.body_filled:
            done_parts.append("填入正文")
        if self.published:
            done_parts.append("已点击发布")
        if done_parts:
            tail = ""
            if self.publish_mode == "draft":
                tail = "（草稿模式 · 窗口已保留待人工确认）"
            elif not self.published:
                tail = f"（未找到发布按钮，窗口已保留待确认{f'：{self.warning}' if self.warning else ''}）"
            return f"{self.platform}：{'、'.join(done_parts)}{tail}"
        if self.warning:
            return f"{self.platform} 发布页已打开，但未完成自动填充：{self.warning}"
        return f"已就绪 {self.platform} 创作者发布页（{self.studio_url}）"


def _eval_js(profile_dir: Path, expr: str) -> Any:
    try:
        res = cdp.evaluate(profile_dir, expr)
        if isinstance(res, dict) and "value" in res:
            return res["value"]
        return res
    except Exception:  # noqa: BLE001
        return None


def _current_url(profile_dir: Path) -> str:
    val = _eval_js(profile_dir, "window.location.href")
    return str(val or "")


def _check_login_required(profile_dir: Path) -> bool:
    url = _current_url(profile_dir).lower()
    if any(hint in url for hint in _LOGIN_URL_HINTS):
        return True
    # Check if page has a prominent password input and no contenteditable / file input
    res = _eval_js(
        profile_dir,
        """(() => {
          const hasPwd = !!document.querySelector("input[type='password']");
          const hasEditor = !!document.querySelector("[contenteditable='true'], textarea, input[type='file']");
          return hasPwd && !hasEditor;
        })()""",
    )
    return bool(res)


def _wait_any_selector(profile_dir: Path, selectors: tuple[str, ...] | list[str], timeout: float = 8.0) -> str | None:
    deadline = time.time() + max(0.5, timeout)
    sel_json = json.dumps(list(selectors))
    js = f"""(() => {{
      const sels = {sel_json};
      for (const s of sels) {{
        const el = document.querySelector(s);
        if (el) return s;
      }}
      return "";
    }})()"""
    while time.time() < deadline:
        try:
            raw = cdp.evaluate(profile_dir, js)
            found = raw["value"] if isinstance(raw, dict) and "value" in raw else raw
        except Exception:  # noqa: BLE001
            return None
        if isinstance(found, str) and found:
            return found
        time.sleep(0.35)
    return None


def _click_first(
    profile_dir: Path,
    selectors: tuple[str, ...] = (),
    texts: tuple[str, ...] = (),
    *,
    timeout: float = 4.0,
) -> bool:
    """Try clicking the first matching CSS selector, then fallback to visible button text match."""
    deadline = time.time() + max(0.5, timeout)
    while time.time() < deadline:
        for sel in selectors:
            try:
                cdp.click(profile_dir, selector=sel, humanize_input=True)
                return True
            except Exception:  # noqa: BLE001
                continue
        if texts:
            texts_json = json.dumps([t.lower() for t in texts])
            try:
                raw = cdp.evaluate(
                    profile_dir,
                    f"""(() => {{
                      const wants = {texts_json};
                      const nodes = Array.from(document.querySelectorAll(
                        "button, [role='button'], a[role='button'], div[role='button'], ytcp-button"
                      ));
                      for (const want of wants) {{
                        for (const el of nodes) {{
                          const r = el.getBoundingClientRect();
                          if (r.width < 8 || r.height < 8) continue;
                          if (el.disabled || el.getAttribute('aria-disabled') === 'true') continue;
                          const txt = (el.innerText || el.textContent || el.getAttribute('aria-label') || '').trim().toLowerCase();
                          if (txt === want || (want.length >= 2 && txt.startsWith(want) && txt.length <= want.length + 10)) {{
                            el.scrollIntoView({{block: 'center'}});
                            el.click();
                            return true;
                          }}
                        }}
                      }}
                      return false;
                    }})()""",
                )
                clicked = raw["value"] if isinstance(raw, dict) and "value" in raw else raw
            except Exception:  # noqa: BLE001
                return False
            if clicked:
                return True
        time.sleep(0.4)
    return False


def _fill_first(
    profile_dir: Path,
    selectors: tuple[str, ...],
    text: str,
    *,
    max_len: int = 4000,
    timeout: float = 5.0,
) -> bool:
    val = (text or "").strip()
    if not val:
        return False
    val = val[:max_len]
    found = _wait_any_selector(profile_dir, selectors, timeout=timeout)
    ordered = ([found] if found else []) + [s for s in selectors if s != found]
    for sel in ordered:
        try:
            cdp.fill(profile_dir, sel, val, humanize_input=True, speed=1.4)
            return True
        except Exception:  # noqa: BLE001
            continue
    return False


def _upload_files(
    profile_dir: Path,
    local_files: list[str],
    selectors: tuple[str, ...] = ("input[type='file']",),
    *,
    wait_after: float = 1.5,
) -> int:
    if not local_files:
        return 0
    _wait_any_selector(profile_dir, selectors, timeout=6.0)
    for sel in selectors:
        try:
            cdp.set_file_input(profile_dir, local_files, selector=sel)
            time.sleep(wait_after)
            return len(local_files)
        except Exception:  # noqa: BLE001
            continue
    try:
        cdp.set_file_input(profile_dir, local_files)
        time.sleep(wait_after)
        return len(local_files)
    except Exception:  # noqa: BLE001
        return 0


def _has_video(local_files: list[str]) -> bool:
    return any(Path(f).suffix.lower() in _VIDEO_EXTS for f in local_files)


def _compose_caption(title: str, body: str, *, separate_title: bool) -> tuple[str, str]:
    t = (title or "").strip()
    b = (body or "").strip()
    if separate_title:
        return t, b
    if t and b and t.lower() not in b.lower():
        return "", f"{t}\n\n{b}"
    return "", (b or t)


def publish_to_platform(
    profile_dir: str | Path,
    *,
    platform: str,
    title: str = "",
    body: str = "",
    local_files: list[str] | None = None,
    target_url: str = "",
    publish_mode: str = "auto",
) -> PublishResult:
    """Execute platform-aware publishing flow over CDP for any of the 12 supported platforms."""
    pdir = Path(profile_dir)
    plat = normalize_platform(platform)
    mode = "draft" if str(publish_mode).lower() == "draft" else "auto"
    files = list(local_files or [])
    studio_url = (target_url or "").strip() or PLATFORM_STUDIO_URLS.get(plat, "https://x.com/compose/post")
    result = PublishResult(platform=plat, studio_url=studio_url, publish_mode=mode)

    cdp.navigate(pdir, studio_url, wait_until="domcontentloaded", timeout=22.0)
    time.sleep(1.5)
    result.steps.append(f"navigated:{studio_url}")

    if _check_login_required(pdir):
        result.login_required = True
        result.steps.append("login_required")
        return result

    auto = mode == "auto"

    if plat == "X":
        _publish_x(pdir, result, title=title, body=body, files=files, auto=auto)
    elif plat == "TikTok":
        _publish_tiktok(pdir, result, title=title, body=body, files=files, auto=auto)
    elif plat == "YouTube":
        _publish_youtube(pdir, result, title=title, body=body, files=files, auto=auto)
    elif plat == "Instagram":
        _publish_instagram(pdir, result, title=title, body=body, files=files, auto=auto)
    elif plat == "Xiaohongshu":
        _publish_xiaohongshu(pdir, result, title=title, body=body, files=files, auto=auto)
    elif plat == "Douyin":
        _publish_douyin(pdir, result, title=title, body=body, files=files, auto=auto)
    elif plat == "Bilibili":
        _publish_bilibili(pdir, result, title=title, body=body, files=files, auto=auto)
    elif plat == "Threads":
        _publish_threads(pdir, result, title=title, body=body, files=files, auto=auto)
    elif plat == "Reddit":
        _publish_reddit(pdir, result, title=title, body=body, files=files, auto=auto)
    elif plat == "LinkedIn":
        _publish_linkedin(pdir, result, title=title, body=body, files=files, auto=auto)
    elif plat == "Facebook":
        _publish_facebook(pdir, result, title=title, body=body, files=files, auto=auto)
    elif plat == "Pinterest":
        _publish_pinterest(pdir, result, title=title, body=body, files=files, auto=auto)
    else:
        _publish_generic(pdir, result, title=title, body=body, files=files, auto=auto)

    return result


def _publish_x(pdir: Path, res: PublishResult, *, title: str, body: str, files: list[str], auto: bool) -> None:
    _, caption = _compose_caption(title, body, separate_title=False)
    if files:
        res.uploaded_count = _upload_files(pdir, files, ("input[data-testid='fileInput']", "input[type='file']"), wait_after=2.0)
    if caption:
        res.body_filled = _fill_first(
            pdir,
            ("[data-testid='tweetTextarea_0']", "div[role='textbox'][contenteditable='true']", "[contenteditable='true']"),
            caption,
            max_len=4000,
        )
    if auto and (res.body_filled or res.uploaded_count):
        time.sleep(0.8)
        res.published = _click_first(
            pdir,
            ("[data-testid='tweetButton']", "[data-testid='tweetButtonInline']"),
            ("post", "发帖", "发布"),
            timeout=6.0,
        )


def _publish_tiktok(pdir: Path, res: PublishResult, *, title: str, body: str, files: list[str], auto: bool) -> None:
    _, caption = _compose_caption(title, body, separate_title=False)
    if files:
        res.uploaded_count = _upload_files(
            pdir, files, ("input[type='file'][accept*='video']", "input[type='file']"), wait_after=3.5
        )
    if caption:
        res.body_filled = _fill_first(
            pdir,
            (".public-DraftEditor-content", "[contenteditable='true'][role='combobox']", "[contenteditable='true']"),
            caption,
            max_len=2200,
            timeout=8.0,
        )
    if auto and (res.uploaded_count or res.body_filled):
        time.sleep(1.5)
        res.published = _click_first(
            pdir,
            ("button[data-e2e='post_video_button']", "button[data-e2e='post-btn']"),
            ("post", "发布"),
            timeout=8.0,
        )


def _publish_youtube(pdir: Path, res: PublishResult, *, title: str, body: str, files: list[str], auto: bool) -> None:
    t, b = _compose_caption(title, body, separate_title=True)
    if files:
        _click_first(pdir, ("#upload-icon", "#create-icon", "ytcp-button#create-icon"), ("create", "upload videos", "创建", "上传视频"), timeout=4.0)
        time.sleep(0.8)
        _click_first(pdir, ("tp-yt-paper-item#text-item-0",), ("upload videos", "上传视频"), timeout=2.5)
        res.uploaded_count = _upload_files(pdir, files, ("input[type='file'][name='Filedata']", "input[type='file']"), wait_after=3.5)
    if t:
        res.title_filled = _fill_first(
            pdir,
            ("ytcp-social-suggestions-textbox#title-textarea #textbox", "#textbox[aria-label*='title' i]", "#textbox"),
            t,
            max_len=100,
            timeout=8.0,
        )
    if b:
        res.body_filled = _fill_first(
            pdir,
            ("ytcp-social-suggestions-textbox#description-textarea #textbox", "#textbox[aria-label*='viewer' i]"),
            b,
            max_len=5000,
            timeout=4.0,
        )
    if auto and res.uploaded_count:
        _click_first(pdir, ("tp-yt-paper-radio-button[name='VIDEO_MADE_FOR_KIDS_NOT_MFK']",), timeout=2.5)
        for _ in range(3):
            if _click_first(pdir, ("#next-button",), ("next", "继续", "下一步"), timeout=3.0):
                time.sleep(0.7)
        _click_first(pdir, ("tp-yt-paper-radio-button[name='PUBLIC']",), ("public", "公开"), timeout=3.0)
        time.sleep(0.6)
        res.published = _click_first(pdir, ("#done-button",), ("publish", "发布", "保存"), timeout=6.0)


def _publish_instagram(pdir: Path, res: PublishResult, *, title: str, body: str, files: list[str], auto: bool) -> None:
    _, caption = _compose_caption(title, body, separate_title=False)
    _click_first(pdir, ("svg[aria-label='New post']", "svg[aria-label='新建帖子']", "a[href*='create']"), ("create", "new post", "创建", "新建"), timeout=5.0)
    time.sleep(0.8)
    if files:
        res.uploaded_count = _upload_files(pdir, files, ("form input[type='file']", "input[type='file']"), wait_after=2.5)
        # Advance Crop -> Filter -> Caption steps
        for _ in range(2):
            if _click_first(pdir, (), ("next", "下一步", "继续"), timeout=4.0):
                time.sleep(0.9)
    if caption:
        res.body_filled = _fill_first(
            pdir,
            ("div[aria-label*='caption' i][role='textbox']", "div[aria-label*='说明'][role='textbox']", "div[role='textbox'][contenteditable='true']"),
            caption,
            max_len=2200,
            timeout=6.0,
        )
    if auto and (res.uploaded_count or res.body_filled):
        time.sleep(0.8)
        res.published = _click_first(pdir, (), ("share", "分享", "发布"), timeout=6.0)


def _publish_xiaohongshu(pdir: Path, res: PublishResult, *, title: str, body: str, files: list[str], auto: bool) -> None:
    t, b = _compose_caption(title, body, separate_title=True)
    if files and not _has_video(files):
        _click_first(pdir, (".creator-tab",), ("上传图文", "图文"), timeout=3.5)
        time.sleep(0.6)
    if files:
        res.uploaded_count = _upload_files(pdir, files, ("input.upload-input", "input[type='file']"), wait_after=3.0)
    if t:
        res.title_filled = _fill_first(
            pdir,
            ("input[placeholder*='标题']", ".titleInput input", "input.d-text"),
            t,
            max_len=20,
            timeout=6.0,
        )
    if b:
        res.body_filled = _fill_first(
            pdir,
            ("#quillEditor .ql-editor", ".ql-editor", "div[contenteditable='true'][role='textbox']", "[contenteditable='true']"),
            b,
            max_len=1000,
            timeout=6.0,
        )
    if auto and (res.uploaded_count or res.title_filled or res.body_filled):
        time.sleep(1.0)
        res.published = _click_first(pdir, ("button.publishBtn", ".publishBtn"), ("发布", "发布笔记"), timeout=6.0)


def _publish_douyin(pdir: Path, res: PublishResult, *, title: str, body: str, files: list[str], auto: bool) -> None:
    t, b = _compose_caption(title, body, separate_title=True)
    if files and not _has_video(files):
        _click_first(pdir, (), ("发布图文", "图文"), timeout=3.0)
        time.sleep(0.6)
    if files:
        res.uploaded_count = _upload_files(pdir, files, ("input[type='file']",), wait_after=3.5)
    if t:
        res.title_filled = _fill_first(
            pdir,
            ("input[placeholder*='标题']", "input[placeholder*='作品标题']"),
            t,
            max_len=30,
            timeout=6.0,
        )
    if b:
        res.body_filled = _fill_first(
            pdir,
            (".zone-container[contenteditable='true']", "[contenteditable='true']", "textarea"),
            b,
            max_len=1000,
            timeout=6.0,
        )
    if auto and (res.uploaded_count or res.body_filled):
        time.sleep(1.2)
        res.published = _click_first(pdir, ("button.button--1SZwR",), ("发布",), timeout=6.0)


def _publish_bilibili(pdir: Path, res: PublishResult, *, title: str, body: str, files: list[str], auto: bool) -> None:
    t, b = _compose_caption(title, body, separate_title=True)
    if files:
        res.uploaded_count = _upload_files(pdir, files, ("input[type='file'][accept*='video']", "input[type='file']"), wait_after=3.5)
    if t:
        res.title_filled = _fill_first(pdir, ("input[placeholder*='标题']", ".video-title input"), t, max_len=80, timeout=8.0)
    if b:
        res.body_filled = _fill_first(pdir, (".ql-editor", "textarea[placeholder*='简介']", "textarea"), b, max_len=2000, timeout=5.0)
    if auto and res.uploaded_count:
        time.sleep(1.2)
        res.published = _click_first(pdir, (".submit-add",), ("立即投稿", "投稿"), timeout=6.0)


def _publish_threads(pdir: Path, res: PublishResult, *, title: str, body: str, files: list[str], auto: bool) -> None:
    _, caption = _compose_caption(title, body, separate_title=False)
    _click_first(pdir, ("svg[aria-label='Create']", "[aria-label='Create']", "[aria-label='发帖']"), ("post", "new thread", "发帖", "创建"), timeout=4.0)
    time.sleep(0.7)
    if files:
        res.uploaded_count = _upload_files(pdir, files, ("input[type='file']",), wait_after=2.0)
    if caption:
        res.body_filled = _fill_first(pdir, ("div[role='textbox'][contenteditable='true']", "[contenteditable='true']"), caption, max_len=500, timeout=6.0)
    if auto and (res.body_filled or res.uploaded_count):
        time.sleep(0.8)
        res.published = _click_first(pdir, (), ("post", "发布"), timeout=6.0)


def _publish_reddit(pdir: Path, res: PublishResult, *, title: str, body: str, files: list[str], auto: bool) -> None:
    t, b = _compose_caption(title, body, separate_title=True)
    if files:
        _click_first(pdir, (), ("images & video", "media"), timeout=3.0)
        res.uploaded_count = _upload_files(pdir, files, ("input[type='file']",), wait_after=2.0)
    if t:
        res.title_filled = _fill_first(pdir, ("textarea[name='title']", "input[name='title']", "faceplate-textarea-input"), t, max_len=300, timeout=6.0)
    if b:
        res.body_filled = _fill_first(pdir, ("div[role='textbox'][contenteditable='true']", "textarea[name='body']", "textarea"), b, max_len=4000, timeout=4.0)
    if auto and (res.title_filled or res.body_filled or res.uploaded_count):
        time.sleep(0.8)
        res.published = _click_first(pdir, ("button[type='submit']", "#submit-post-button"), ("post",), timeout=6.0)


def _publish_linkedin(pdir: Path, res: PublishResult, *, title: str, body: str, files: list[str], auto: bool) -> None:
    _, caption = _compose_caption(title, body, separate_title=False)
    _click_first(pdir, ("button.share-box-feed-entry__trigger",), ("start a post", "开始发帖"), timeout=5.0)
    time.sleep(0.8)
    if files:
        res.uploaded_count = _upload_files(pdir, files, ("input[type='file']",), wait_after=2.0)
    if caption:
        res.body_filled = _fill_first(pdir, (".ql-editor[contenteditable='true']", "div[role='textbox']"), caption, max_len=3000, timeout=6.0)
    if auto and (res.body_filled or res.uploaded_count):
        time.sleep(0.8)
        res.published = _click_first(pdir, ("button.share-actions__primary-action",), ("post", "发布"), timeout=6.0)


def _publish_facebook(pdir: Path, res: PublishResult, *, title: str, body: str, files: list[str], auto: bool) -> None:
    _, caption = _compose_caption(title, body, separate_title=False)
    if files:
        res.uploaded_count = _upload_files(pdir, files, ("input[type='file']",), wait_after=2.5)
    if caption:
        res.body_filled = _fill_first(pdir, ("div[role='textbox'][contenteditable='true']", "[contenteditable='true']"), caption, max_len=4000, timeout=6.0)
    if auto and (res.body_filled or res.uploaded_count):
        time.sleep(0.8)
        res.published = _click_first(pdir, (), ("publish", "post", "发布"), timeout=6.0)


def _publish_pinterest(pdir: Path, res: PublishResult, *, title: str, body: str, files: list[str], auto: bool) -> None:
    t, b = _compose_caption(title, body, separate_title=True)
    if files:
        res.uploaded_count = _upload_files(pdir, files, ("input[data-test-id='storyboard-upload-input']", "input[type='file']"), wait_after=2.5)
    if t:
        res.title_filled = _fill_first(pdir, ("#storyboard-selector-title", "input[placeholder*='title' i]"), t, max_len=100, timeout=6.0)
    if b:
        res.body_filled = _fill_first(pdir, (".public-DraftEditor-content", "[contenteditable='true']", "textarea"), b, max_len=500, timeout=5.0)
    if auto and (res.uploaded_count or res.title_filled or res.body_filled):
        time.sleep(0.8)
        res.published = _click_first(pdir, ("button[data-test-id='storyboard-creation-nav-done']",), ("publish", "发布"), timeout=6.0)


def _publish_generic(pdir: Path, res: PublishResult, *, title: str, body: str, files: list[str], auto: bool) -> None:
    _, caption = _compose_caption(title, body, separate_title=False)
    if files:
        res.uploaded_count = _upload_files(pdir, files, ("input[type='file']",), wait_after=1.5)
    if caption:
        res.body_filled = _fill_first(pdir, ("[contenteditable='true']", "textarea", "[role='textbox']"), caption, max_len=4000)
    if auto and (res.body_filled or res.uploaded_count):
        res.published = _click_first(pdir, (), ("publish", "post", "发布", "立即发布"), timeout=4.0)
