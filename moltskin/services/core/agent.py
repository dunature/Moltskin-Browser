"""Built-in DeepSeek Central Control Side Agent with SSE streaming and confirmation modes."""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import re
import threading
import time
from typing import Any, Callable, Iterator
import uuid

import httpx

from . import (
    bookmarks_warmup,
    cdp,
    config,
    db,
    geoip,
    launcher,
    proxy_checker,
    proxy_parser,
    social_accounts,
    window_manager,
)
from .secret_store import decrypt, encrypt

DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODELS = ("deepseek-chat", "deepseek-reasoner")
AGENT_MODES = ("confirm_account", "confirm_publish", "auto")

SETTING_API_KEY = "agent_deepseek_key"
SETTING_MODEL = "agent_deepseek_model"
SETTING_MODE = "agent_default_mode"

_PUBLISH_HINT_RE = re.compile(
    r"(post|tweet|publish|submit|reply|send|share|confirm|delete|remove|发布|发帖|推文|发送|提交|确认发布|删除)",
    re.IGNORECASE,
)

READ_ONLY_TOOLS = frozenset(
    {
        "list_profiles",
        "get_profile_detail",
        "list_pages",
        "snapshot_page",
        "screenshot_page",
        "get_profile_totp",
        "parse_proxy_text",
    }
)


class AgentError(RuntimeError):
    """User-facing Side Agent configuration or runtime error."""


def get_agent_config() -> dict[str, Any]:
    raw_enc = db.get_setting(SETTING_API_KEY, "") or ""
    raw_key = ""
    if raw_enc:
        try:
            raw_key = decrypt(str(raw_enc)) or ""
        except Exception:  # noqa: BLE001
            raw_key = ""
    model = str(db.get_setting(SETTING_MODEL, "deepseek-chat") or "deepseek-chat")
    if model not in DEEPSEEK_MODELS:
        model = "deepseek-chat"
    mode = str(db.get_setting(SETTING_MODE, "confirm_account") or "confirm_account")
    if mode not in AGENT_MODES:
        mode = "confirm_account"

    masked = ""
    if raw_key:
        if len(raw_key) > 8:
            masked = f"{raw_key[:4]}••••{raw_key[-4:]}"
        else:
            masked = "••••"
    return {
        "provider": "deepseek",
        "base_url": DEEPSEEK_BASE_URL,
        "models": [
            {"id": "deepseek-chat", "label": "DeepSeek-V3 (deepseek-chat · 极速推荐)"},
            {"id": "deepseek-reasoner", "label": "DeepSeek-R1 (deepseek-reasoner · 深度推理)"},
        ],
        "has_api_key": bool(raw_key),
        "masked_key": masked,
        "model": model,
        "mode": mode,
    }


def _load_decrypted_api_key() -> str:
    raw_enc = db.get_setting(SETTING_API_KEY, "") or ""
    if not raw_enc:
        return ""
    try:
        return (decrypt(str(raw_enc)) or "").strip()
    except Exception:  # noqa: BLE001
        return ""


def update_agent_config(payload: dict[str, Any]) -> dict[str, Any]:
    if "api_key" in payload and payload["api_key"] is not None:
        key_val = str(payload["api_key"]).strip()
        if key_val == "__CLEAR__":
            db.set_setting(SETTING_API_KEY, "")
        elif key_val:
            db.set_setting(SETTING_API_KEY, encrypt(key_val) or "")
    if "model" in payload and payload["model"]:
        model = str(payload["model"]).strip()
        if model not in DEEPSEEK_MODELS:
            raise ValueError(f"仅支持 DeepSeek 官方模型：{', '.join(DEEPSEEK_MODELS)}")
        db.set_setting(SETTING_MODEL, model)
    if "mode" in payload and payload["mode"]:
        mode = str(payload["mode"]).strip()
        if mode not in AGENT_MODES:
            raise ValueError(f"不支持的执行确认模式：{mode}")
        db.set_setting(SETTING_MODE, mode)
    return get_agent_config()


def test_deepseek_connection(api_key_override: str = "", model_override: str = "") -> dict[str, Any]:
    key = api_key_override.strip() or _load_decrypted_api_key()
    if not key:
        raise AgentError("请先填写 DeepSeek API Key（sk-...）")
    model = (model_override or str(db.get_setting(SETTING_MODEL, "deepseek-chat") or "deepseek-chat")).strip()
    if model not in DEEPSEEK_MODELS:
        model = "deepseek-chat"

    t0 = time.monotonic()
    try:
        with httpx.Client(timeout=18.0, trust_env=True) as client:
            resp = client.post(
                f"{DEEPSEEK_BASE_URL}/chat/completions",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": "ping"}],
                    "max_tokens": 6,
                    "stream": False,
                },
            )
    except httpx.HTTPError as exc:
        raise AgentError(f"连接 DeepSeek 官方接口失败：{exc}") from exc

    latency_ms = round((time.monotonic() - t0) * 1000)
    if resp.status_code >= 400:
        try:
            detail = resp.json().get("error", {}).get("message") or resp.text[:200]
        except Exception:  # noqa: BLE001
            detail = resp.text[:200]
        raise AgentError(f"DeepSeek 接口返回 HTTP {resp.status_code}：{detail}")

    body = resp.json()
    return {
        "ok": True,
        "model": body.get("model", model),
        "latency_ms": latency_ms,
    }


# ---------------------------------------------------------------------------
# Tool Specifications for DeepSeek Tool Calling
# ---------------------------------------------------------------------------

AGENT_TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "list_profiles",
            "description": "查询当前所有指纹浏览器窗口环境（返回序号 seq、profile_id、窗口名称、社媒平台 social_platform、账号用户名 account_username、运行状态 status、出口代理 IP 等）。当用户提到某个平台或账号时，必须先调用此工具核对准确窗口。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "可选：按名称、账号用户名或备注模糊筛选"},
                    "platform": {"type": "string", "description": "可选：按社媒平台筛选，如 x, tiktok, instagram, facebook, reddit, youtube"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "launch_profile",
            "description": "启动并打开指定的指纹浏览器桌面窗口。",
            "parameters": {
                "type": "object",
                "properties": {
                    "profile_id": {"type": "string", "description": "目标窗口的 profile_id（如 pf_xxx）"},
                },
                "required": ["profile_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "stop_profile",
            "description": "关闭正在运行的指纹浏览器窗口并保存便携登录态。",
            "parameters": {
                "type": "object",
                "properties": {
                    "profile_id": {"type": "string", "description": "目标窗口的 profile_id"},
                },
                "required": ["profile_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "arrange_windows",
            "description": "将当前打开的多个桌面浏览器窗口一键整齐排列在屏幕上。",
            "parameters": {
                "type": "object",
                "properties": {
                    "layout": {"type": "string", "enum": ["grid", "horizontal", "cascade"], "description": "宫格 grid、横向 horizontal 或层叠 cascade"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "navigate_page",
            "description": "在已打开的浏览器窗口中跳转到指定网址（如 https://x.com/compose/post 或 https://www.instagram.com/）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "profile_id": {"type": "string"},
                    "url": {"type": "string", "description": "完整的 http:// 或 https:// 网址"},
                },
                "required": ["profile_id", "url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "snapshot_page",
            "description": "在无痕隔离域读取当前页面的标题、URL、可见文本摘要以及可交互按钮/输入框的 CSS 选择器列表（点击按钮或输入文案前请先调用此工具查看准确 selector）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "profile_id": {"type": "string"},
                },
                "required": ["profile_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "screenshot_page",
            "description": "截取目标浏览器窗口的实时画面回传给用户查看。",
            "parameters": {
                "type": "object",
                "properties": {
                    "profile_id": {"type": "string"},
                },
                "required": ["profile_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "wait_for_page",
            "description": "等待页面加载出指定的 CSS 选择器或文本。",
            "parameters": {
                "type": "object",
                "properties": {
                    "profile_id": {"type": "string"},
                    "selector": {"type": "string", "description": "可选：等待可见的 CSS 选择器"},
                    "text": {"type": "string", "description": "可选：等待页面出现的文本"},
                    "timeout": {"type": "number", "description": "超时秒数，默认 8"},
                },
                "required": ["profile_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "autofill_login",
            "description": "自动识别当前登录页的用户名框、密码框、2FA 验证码框，并以拟人击键节奏填入该环境已托管保存的账密与实时 6 位 2FA 验证码。",
            "parameters": {
                "type": "object",
                "properties": {
                    "profile_id": {"type": "string"},
                    "submit": {"type": "boolean", "description": "填完后是否直接按回车提交登录，默认 false"},
                },
                "required": ["profile_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_profile_totp",
            "description": "获取目标窗口当前实时的 6 位 2FA 动态验证码及剩余有效秒数。",
            "parameters": {
                "type": "object",
                "properties": {
                    "profile_id": {"type": "string"},
                },
                "required": ["profile_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "type_text_human",
            "description": "以真人双字母组击键节奏逐字输入贴文、评论或表单内容（零 paste 剪贴板事件，防止社媒平台粘贴风控）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "profile_id": {"type": "string"},
                    "text": {"type": "string", "description": "要逐字输入的正文内容"},
                    "selector": {"type": "string", "description": "目标输入框或富文本区域的 CSS 选择器（如 textarea, [role='textbox']）；若已聚焦可留空"},
                    "clear": {"type": "boolean", "description": "输入前是否先清空原内容，默认 false"},
                },
                "required": ["profile_id", "text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "click_element",
            "description": "使用费茨定律与三次贝塞尔拟人鼠标曲线点击页面元素。注意：如果点击的是最终「发布/Post/Tweet/发送/提交」按钮，必须将 purpose 设为 'publish_or_submit'！",
            "parameters": {
                "type": "object",
                "properties": {
                    "profile_id": {"type": "string"},
                    "selector": {"type": "string", "description": "CSS 选择器或 text=按钮文字（例如 text=Post 或 [data-testid='tweetButton']）"},
                    "purpose": {
                        "type": "string",
                        "enum": ["navigate", "focus_input", "publish_or_submit", "other"],
                        "description": "点击意图：若为最终发帖/评论提交按钮必须传 publish_or_submit",
                    },
                },
                "required": ["profile_id", "selector"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "scroll_page",
            "description": "以惯性衰减滚轮上下滑动页面浏览内容（delta_y > 0 向下滑，< 0 向上滑）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "profile_id": {"type": "string"},
                    "delta_y": {"type": "number", "description": "滚动像素距离，默认 520"},
                },
                "required": ["profile_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "press_key",
            "description": "在当前窗口按下指定键盘按键（如 Enter, Tab, Escape, Backspace）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "profile_id": {"type": "string"},
                    "key": {"type": "string"},
                    "is_submit": {"type": "boolean", "description": "若此次按键会直接发布贴文或提交表单请传 true"},
                },
                "required": ["profile_id", "key"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "assign_profile_proxy",
            "description": "为指定停止状态的窗口切换直连模式或直接解析绑定一段购买的代理（如 curl -U ... -x ...）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "profile_id": {"type": "string"},
                    "mode": {"type": "string", "enum": ["direct", "custom"]},
                    "proxy_text": {"type": "string", "description": "当 mode='custom' 时粘贴的 curl 命令或代理字符串"},
                },
                "required": ["profile_id", "mode"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "warmup_profile",
            "description": "对指定窗口执行 Cookie Robot 自动浏览预热养号。",
            "parameters": {
                "type": "object",
                "properties": {
                    "profile_id": {"type": "string"},
                    "preset": {"type": "string", "enum": ["social_global", "ecommerce_us", "tech_creator"]},
                },
                "required": ["profile_id"],
            },
        },
    },
]

SYSTEM_PROMPT = """你是 **Moltskin AI 中控 Agent**，内嵌于 Moltskin 指纹浏览器控制面板右侧的智能体总控台。
你可以直接查询并无痕操控用户本地所有的独立指纹浏览器环境（底层全部启用拟人鼠标曲线、高斯落点、双字母组逐字输入与零 Runtime.enable 隐身保护）。

请严格遵守以下工作准则：
1. **先查库核对账号**：当用户提到任何账号（如「我的 IG 号」「X 2号」「TikTok 美区号」）时，第一步总是调用 `list_profiles` 查看所有窗口的序号、名称、平台与 `@用户名`。
   - 如果匹配到多个候选账号无法唯一确定，请用简短清晰的中文列出候选账号询问用户指的是哪一个。
   - 如果唯一匹配到一个账号，直接调用相应操作工具（系统会根据用户当前选择的确认模式自动弹出「账号确认卡片」，无需你在纯文字里空转等待，直接发起工具调用即可，除非存在歧义或用户还没给贴文正文）。
2. **社媒发帖与交互标准流**：
   - 若目标窗口尚未运行（`status != 'running'`），先调用 `launch_profile` 打开窗口；
   - 调用 `navigate_page` 进入对应平台页面（如 X 发帖可去 `https://x.com/compose/post` 或 `https://x.com/home`，Instagram 去 `https://www.instagram.com/`，TikTok 去 `https://www.tiktok.com/tiktokstudio/upload`）；
   - 调用 `snapshot_page` 查看当前页面真实可见的输入框/按钮选择器（如发现停留在登录页，可提示用户登录或调用 `autofill_login` 填入已存账密与 2FA）；
   - 输入贴文或评论时，优先先点击输入框聚焦，再调用 `type_text_human` 逐字拟人输入；
   - **关键规则**：点击最终的「发布 / Post / Tweet / Share / 发送 / 提交」按钮时，调用 `click_element` 必须传 `purpose="publish_or_submit"`！
3. **简洁专业的中文回复**：汇报进度与结果时条理清晰、精炼自然，不要编造未执行的浏览器状态。"""


# ---------------------------------------------------------------------------
# Helpers: Profile Metadata, Action Labels, Confirmation Gate & Execution
# ---------------------------------------------------------------------------


def _ordered_profiles_with_seq() -> list[dict[str, Any]]:
    launcher.reap_stale()
    with db.session() as conn:
        rows = conn.execute(
            """
            SELECT p.id, p.name, p.status, p.headless, p.user_data_dir, p.remark,
                   p.social_platform, p.account_username, p.account_password, p.totp_secret,
                   p.cookie_robot_warmed_at,
                   g.name AS group_name,
                   px.exit_ip AS proxy_ip, px.country AS proxy_country, px.protocol AS proxy_proto
            FROM profiles p
            LEFT JOIN groups g ON g.id = p.group_id
            LEFT JOIN proxies px ON px.id = p.proxy_id
            ORDER BY COALESCE(p.last_opened_at, p.created_at) DESC, p.name ASC
            """
        ).fetchall()
    out: list[dict[str, Any]] = []
    for idx, r in enumerate(rows, start=1):
        out.append(
            {
                "seq": idx,
                "id": r["id"],
                "name": r["name"],
                "status": r["status"],
                "headless": bool(r["headless"]),
                "user_data_dir": r["user_data_dir"],
                "group": r["group_name"] or "未分组",
                "social_platform": r["social_platform"] or "",
                "account_username": r["account_username"] or "",
                "has_password": bool(r["account_password"]),
                "has_totp": bool(r["totp_secret"]),
                "warmed": bool(r["cookie_robot_warmed_at"]),
                "proxy": f"{r['proxy_ip']} ({r['proxy_country'] or ''})" if r["proxy_ip"] else "直连（跟随本机 IP）",
                "remark": r["remark"] or "",
            }
        )
    return out


def _profile_brief(profile_id: str) -> dict[str, Any] | None:
    if not profile_id:
        return None
    for item in _ordered_profiles_with_seq():
        if item["id"] == profile_id:
            return item
    return None


def _running_profile_dir(profile_id: str) -> Path:
    launcher.reap_stale()
    with db.session() as conn:
        row = conn.execute(
            "SELECT id, name, status, user_data_dir FROM profiles WHERE id=?", (profile_id,)
        ).fetchone()
    if row is None:
        raise AgentError(f"窗口环境不存在：{profile_id}")
    if row["status"] != "running":
        raise AgentError(f"窗口「{row['name']}」尚未运行，请先调用 launch_profile 打开窗口")
    return config.stored_profile_directory(row["id"], row["user_data_dir"])


def _capture_preview_jpeg(profile_id: str) -> str | None:
    try:
        pdir = _running_profile_dir(profile_id)
        shot = cdp.screenshot(pdir, image_format="jpeg")
        b64 = shot.get("data_base64")
        if b64:
            return f"data:image/jpeg;base64,{b64}"
    except Exception:  # noqa: BLE001
        return None
    return None


def _is_high_impact_or_publish(tool_name: str, args: dict[str, Any]) -> bool:
    if tool_name in ("assign_profile_proxy", "stop_profile"):
        return True
    if tool_name == "autofill_login" and bool(args.get("submit")):
        return True
    if tool_name == "press_key" and (
        bool(args.get("is_submit")) or str(args.get("key") or "").lower() == "enter"
    ):
        return True
    if tool_name == "click_element":
        if str(args.get("purpose") or "") == "publish_or_submit":
            return True
        sel = str(args.get("selector") or "")
        if _PUBLISH_HINT_RE.search(sel):
            return True
    return False


def describe_tool_call(tool_name: str, args: dict[str, Any]) -> tuple[str, str, dict[str, Any] | None]:
    """Return `(step_title, step_detail, profile_brief)` for UI display."""
    pid = str(args.get("profile_id") or "")
    prof = _profile_brief(pid) if pid else None
    p_tag = f"#{prof['seq']} {prof['name']}" if prof else pid

    if tool_name == "list_profiles":
        q = args.get("query") or args.get("platform") or "全部"
        return ("检索浏览器环境列表", f"筛选条件：{q}", None)
    if tool_name == "launch_profile":
        return (f"启动浏览器窗口 · {p_tag}", prof["account_username"] if prof else "", prof)
    if tool_name == "stop_profile":
        return (f"关闭浏览器窗口 · {p_tag}", "", prof)
    if tool_name == "arrange_windows":
        return ("排列桌面浏览器窗口", f"布局：{args.get('layout') or 'grid'}", None)
    if tool_name == "navigate_page":
        return (f"打开网页 · {p_tag}", str(args.get("url") or ""), prof)
    if tool_name == "snapshot_page":
        return (f"无痕读取页面结构 · {p_tag}", "Page.createIsolatedWorld", prof)
    if tool_name == "screenshot_page":
        return (f"捕获窗口实时画面 · {p_tag}", "", prof)
    if tool_name == "wait_for_page":
        cond = args.get("selector") or args.get("text") or "页面就绪"
        return (f"等待页面元素 · {p_tag}", str(cond), prof)
    if tool_name == "autofill_login":
        return (f"拟人填入托管账密/2FA · {p_tag}", prof["account_username"] if prof else "", prof)
    if tool_name == "get_profile_totp":
        return (f"生成 6 位 2FA 动态码 · {p_tag}", "", prof)
    if tool_name == "type_text_human":
        preview = str(args.get("text") or "")
        short = preview[:48] + ("…" if len(preview) > 48 else "")
        return (f"仿真真人逐字输入 · {p_tag}", f"「{short}」", prof)
    if tool_name == "click_element":
        is_pub = _is_high_impact_or_publish(tool_name, args)
        prefix = "点击发布/提交按钮" if is_pub else "拟人轨迹点击元素"
        return (f"{prefix} · {p_tag}", str(args.get("selector") or ""), prof)
    if tool_name == "scroll_page":
        dy = float(args.get("delta_y") or 520)
        return (f"惯性滚轮浏览页面 · {p_tag}", f"{'向下' if dy >= 0 else '向上'} {abs(int(dy))}px", prof)
    if tool_name == "press_key":
        return (f"按下键盘按键 · {p_tag}", str(args.get("key") or ""), prof)
    if tool_name == "assign_profile_proxy":
        return (f"修改窗口代理设置 · {p_tag}", str(args.get("mode") or ""), prof)
    if tool_name == "warmup_profile":
        return (f"运行 Cookie Robot 养号 · {p_tag}", str(args.get("preset") or "social_global"), prof)
    return (tool_name, json.dumps(args, ensure_ascii=False)[:80], prof)


def _needs_confirmation(
    mode: str,
    tool_name: str,
    args: dict[str, Any],
    approved_profiles_in_turn: set[str],
) -> str | None:
    """Return `'publish'` or `'account'` if confirmation is needed, else `None`."""
    if tool_name in READ_ONLY_TOOLS or mode == "auto":
        return None
    high_impact = _is_high_impact_or_publish(tool_name, args)
    if mode == "confirm_publish":
        return "publish" if high_impact else None
    # mode == "confirm_account"
    if high_impact:
        return "publish"
    pid = str(args.get("profile_id") or "")
    if pid and pid in approved_profiles_in_turn:
        return None
    return "account"


def execute_agent_tool(tool_name: str, args: dict[str, Any]) -> tuple[dict[str, Any], str, str | None]:
    """Execute one agent tool in-process. Returns `(tool_result_dict, ui_summary, preview_jpeg_data_url)`."""
    if tool_name == "list_profiles":
        items = _ordered_profiles_with_seq()
        q = str(args.get("query") or "").strip().lower()
        plat = str(args.get("platform") or "").strip().lower()
        if plat == "twitter":
            plat = "x"
        if plat:
            items = [x for x in items if x["social_platform"] == plat]
        if q:
            items = [
                x
                for x in items
                if q in x["name"].lower()
                or q in x["account_username"].lower()
                or q in x["social_platform"].lower()
                or q in x["remark"].lower()
                or q in x["group"].lower()
            ]
        public_items = [{k: v for k, v in x.items() if k != "user_data_dir"} for x in items[:40]]
        return ({"total": len(public_items), "profiles": public_items}, f"找到 {len(public_items)} 个匹配窗口", None)

    if tool_name == "launch_profile":
        pid = str(args["profile_id"])
        prof = _profile_brief(pid)
        if not prof:
            raise AgentError(f"未找到环境：{pid}")
        if prof["status"] == "running":
            snap = _capture_preview_jpeg(pid)
            return ({"state": "running", "already_running": True, "profile_id": pid}, f"窗口 #{prof['seq']} 已在运行中", snap)
        res = launcher.launch(pid)
        time.sleep(0.45)
        snap = _capture_preview_jpeg(pid)
        return ({"state": "running", "session_id": res.get("session_id"), "profile_id": pid}, f"已打开窗口 #{prof['seq']}「{prof['name']}」", snap)

    if tool_name == "stop_profile":
        pid = str(args["profile_id"])
        prof = _profile_brief(pid)
        res = launcher.stop_profile(pid)
        return ({"state": res.get("state", "stopped"), "profile_id": pid}, f"已关闭窗口「{prof['name'] if prof else pid}」", None)

    if tool_name == "arrange_windows":
        layout = str(args.get("layout") or "grid")
        running = [
            (x["id"], config.stored_profile_directory(x["id"], x["user_data_dir"]))
            for x in _ordered_profiles_with_seq()
            if x["status"] == "running" and not x["headless"]
        ]
        if not running:
            return ({"count": 0, "message": "当前没有正在运行的桌面窗口"}, "暂无可排列的桌面窗口", None)
        arranged = window_manager.arrange_browser_windows(running, layout=layout)
        return ({"count": len(arranged), "layout": layout}, f"已按 {layout} 排列 {len(arranged)} 个窗口", None)

    if tool_name == "navigate_page":
        pid = str(args["profile_id"])
        url = str(args["url"]).strip()
        pdir = _running_profile_dir(pid)
        res = cdp.navigate(pdir, url, wait_until="domcontentloaded", timeout=22.0)
        time.sleep(0.35)
        snap = _capture_preview_jpeg(pid)
        return (
            {"url": res.get("url", url), "title": res.get("title", "")},
            f"已进入 {res.get('title') or url}",
            snap,
        )

    if tool_name == "snapshot_page":
        pid = str(args["profile_id"])
        pdir = _running_profile_dir(pid)
        res = cdp.snapshot(pdir, max_text_length=3500, max_elements=60)
        snap = _capture_preview_jpeg(pid)
        return (res, f"已读取页面快照（{len(res.get('elements') or [])} 个交互元素）", snap)

    if tool_name == "screenshot_page":
        pid = str(args["profile_id"])
        snap = _capture_preview_jpeg(pid)
        if not snap:
            raise AgentError("截取窗口画面失败，请确认窗口仍在运行")
        return ({"captured": True, "profile_id": pid}, "已回传窗口实时画面", snap)

    if tool_name == "wait_for_page":
        pid = str(args["profile_id"])
        pdir = _running_profile_dir(pid)
        res = cdp.wait_for(
            pdir,
            selector=args.get("selector") or None,
            text=args.get("text") or None,
            timeout=min(float(args.get("timeout") or 8.0), 25.0),
        )
        snap = _capture_preview_jpeg(pid)
        return (res, "目标页面元素已就绪", snap)

    if tool_name == "autofill_login":
        pid = str(args["profile_id"])
        pdir = _running_profile_dir(pid)
        with db.session() as conn:
            row = conn.execute(
                "SELECT account_username, account_password, totp_secret FROM profiles WHERE id=?", (pid,)
            ).fetchone()
        if not row:
            raise AgentError(f"环境不存在：{pid}")
        username = row["account_username"] or ""
        password = (decrypt(row["account_password"]) or "") if row["account_password"] else ""
        totp_sec = (decrypt(row["totp_secret"]) or "") if row["totp_secret"] else ""
        if not (username or password or totp_sec):
            raise AgentError("该窗口尚未在「社媒与账号」中保存用户名、密码或 2FA 密钥")
        res = social_accounts.autofill_credentials(
            str(pdir),
            username=username,
            password=password,
            totp_secret=totp_sec,
            submit=bool(args.get("submit", False)),
            speed=1.15,
        )
        snap = _capture_preview_jpeg(pid)
        fields_str = " / ".join(res.get("filled_fields") or []) or "未检测到可见登录框"
        return (res, f"自动填表完成：{fields_str}", snap)

    if tool_name == "get_profile_totp":
        pid = str(args["profile_id"])
        with db.session() as conn:
            row = conn.execute("SELECT totp_secret FROM profiles WHERE id=?", (pid,)).fetchone()
        if not row or not row["totp_secret"]:
            raise AgentError("该窗口未配置 2FA 密钥")
        code_info = social_accounts.generate_totp(decrypt(row["totp_secret"]) or "")
        return (code_info, f"当前 2FA 验证码：{code_info['code']}（剩余 {code_info['remaining_seconds']} 秒）", None)

    if tool_name == "type_text_human":
        pid = str(args["profile_id"])
        pdir = _running_profile_dir(pid)
        text = str(args.get("text") or "")
        res = social_accounts.paste_as_human_typing(
            str(pdir),
            text,
            selector=str(args.get("selector") or ""),
            clear=bool(args.get("clear", False)),
            submit=False,
            speed=1.25,
        )
        snap = _capture_preview_jpeg(pid)
        return (res, f"已拟人逐字输入 {len(text)} 个字符（零剪贴板粘贴事件）", snap)

    if tool_name == "click_element":
        pid = str(args["profile_id"])
        pdir = _running_profile_dir(pid)
        sel = str(args.get("selector") or "")
        res = cdp.click(pdir, selector=sel, humanize_input=True, speed=1.15)
        time.sleep(0.35)
        snap = _capture_preview_jpeg(pid)
        return (res, f"已拟人点击 {sel}", snap)

    if tool_name == "scroll_page":
        pid = str(args["profile_id"])
        pdir = _running_profile_dir(pid)
        dy = float(args.get("delta_y") if args.get("delta_y") is not None else 520.0)
        res = cdp.scroll(pdir, delta_y=dy, humanize_input=True, speed=1.2)
        snap = _capture_preview_jpeg(pid)
        return (res, f"已滑动页面至 Y={int(res.get('scroll_y') or 0)}", snap)

    if tool_name == "press_key":
        pid = str(args["profile_id"])
        pdir = _running_profile_dir(pid)
        key = str(args.get("key") or "Enter")
        res = cdp.press_key(pdir, key, humanize_input=True, speed=1.15)
        time.sleep(0.25)
        snap = _capture_preview_jpeg(pid)
        return (res, f"已按下按键 {key}", snap)

    if tool_name == "assign_profile_proxy":
        pid = str(args["profile_id"])
        prof = _profile_brief(pid)
        if not prof:
            raise AgentError(f"环境不存在：{pid}")
        if prof["status"] == "running":
            raise AgentError("修改代理前请先关闭该浏览器窗口")
        mode_val = str(args.get("mode") or "direct")
        if mode_val == "direct":
            with db.session() as conn:
                conn.execute("UPDATE profiles SET proxy_id=NULL, updated_at=? WHERE id=?", (db.now(), pid))
            return ({"mode": "direct", "profile_id": pid}, "已切换为直连模式（跟随本机 IP）", None)
        raw_txt = str(args.get("proxy_text") or "").strip()
        parsed = proxy_parser.parse_proxy_input(raw_txt)
        probe = proxy_checker.probe_proxy(
            parsed["protocol"], parsed["host"], parsed["port"], parsed["username"], parsed["password"], channel=parsed.get("channel") or "ipinfo"
        )
        px_id = f"px_{uuid.uuid4().hex[:12]}"
        ts = db.now()
        enc_pw = encrypt(parsed["password"]) if parsed.get("password") else None
        px_name = parsed.get("name") or f"{parsed['host']}:{parsed['port']}"
        with db.session() as conn:
            conn.execute(
                "INSERT INTO proxies(id, name, protocol, host, port, username, password, exit_ip, country, timezone, latitude, longitude, latency_ms, status, last_checked_at, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    px_id, px_name, parsed["protocol"], parsed["host"], parsed["port"],
                    parsed.get("username"), enc_pw, probe.get("exit_ip"), probe.get("country"),
                    probe.get("timezone"), probe.get("latitude"), probe.get("longitude"),
                    probe.get("latency_ms"), probe.get("status", "unchecked"), ts, ts, ts,
                ),
            )
            tz_val = probe.get("timezone") or ""
            loc_val = geoip.locale_for_country(probe.get("country")) or ""
            conn.execute(
                "UPDATE profiles SET proxy_id=?, browser_timezone=CASE WHEN browser_timezone='' THEN ? ELSE browser_timezone END, "
                "browser_language=CASE WHEN browser_language='' THEN ? ELSE browser_language END, updated_at=? WHERE id=?",
                (px_id, tz_val, loc_val, ts, pid),
            )
        return (
            {"mode": "custom", "proxy_id": px_id, "exit_ip": probe.get("exit_ip"), "country": probe.get("country")},
            f"已绑定代理 {probe.get('exit_ip') or parsed['host']} ({probe.get('country') or ''})",
            None,
        )

    if tool_name == "warmup_profile":
        pid = str(args["profile_id"])
        preset = str(args.get("preset") or "social_global")
        urls = bookmarks_warmup.WARMUP_PRESETS.get(preset, bookmarks_warmup.WARMUP_PRESETS["social_global"])[:3]
        pdir = _running_profile_dir(pid)
        rep = bookmarks_warmup.run_cookie_robot_on_directory(pdir, urls, dwell_seconds=1.2, scroll_rounds=1)
        ts = db.now()
        with db.session() as conn:
            conn.execute("UPDATE profiles SET cookie_robot_warmed_at=?, updated_at=? WHERE id=?", (ts, ts, pid))
        snap = _capture_preview_jpeg(pid)
        return (rep, f"已完成养号预热（访问 {rep['succeeded']}/{rep['visited_total']} 个站点）", snap)

    raise AgentError(f"未知的工具调用：{tool_name}")


# ---------------------------------------------------------------------------
# DeepSeek Streaming Chat Completions Client
# ---------------------------------------------------------------------------


def stream_deepseek_completion(
    messages: list[dict[str, Any]],
    *,
    model: str,
    api_key: str,
    cancel_event: threading.Event,
) -> Iterator[dict[str, Any]]:
    """Stream one DeepSeek `/chat/completions` turn and yield incremental events + final message."""
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "tools": AGENT_TOOLS,
        "stream": True,
    }
    if model == "deepseek-chat":
        payload["temperature"] = 0.2

    content_parts: list[str] = []
    reasoning_parts: list[str] = []
    tool_Map: dict[int, dict[str, str]] = {}

    try:
        with httpx.Client(timeout=httpx.Timeout(90.0, connect=15.0), trust_env=True) as client:
            with client.stream(
                "POST",
                f"{DEEPSEEK_BASE_URL}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json=payload,
            ) as resp:
                if resp.status_code >= 400:
                    raw_err = resp.read().decode("utf-8", errors="replace")
                    try:
                        msg = json.loads(raw_err).get("error", {}).get("message") or raw_err[:240]
                    except Exception:  # noqa: BLE001
                        msg = raw_err[:240]
                    raise AgentError(f"DeepSeek API 错误 (HTTP {resp.status_code})：{msg}")

                for line in resp.iter_lines():
                    if cancel_event.is_set():
                        raise AgentError("已手动停止当前 Agent 任务")
                    if not line or not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue
                    choices = chunk.get("choices") or []
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}

                    r_delta = delta.get("reasoning_content")
                    if r_delta:
                        reasoning_parts.append(r_delta)
                        yield {"type": "reasoning", "delta": r_delta}

                    c_delta = delta.get("content")
                    if c_delta:
                        content_parts.append(c_delta)
                        yield {"type": "text", "delta": c_delta}

                    for tc in delta.get("tool_calls") or []:
                        idx = int(tc.get("index", 0))
                        entry = tool_Map.setdefault(idx, {"id": "", "name": "", "arguments": ""})
                        if tc.get("id"):
                            entry["id"] = tc["id"]
                        fn = tc.get("function") or {}
                        if fn.get("name"):
                            entry["name"] += fn["name"]
                        if fn.get("arguments"):
                            entry["arguments"] += fn["arguments"]
    except httpx.HTTPError as exc:
        raise AgentError(f"网络请求 DeepSeek 失败：{exc}") from exc

    tool_calls_out: list[dict[str, Any]] = []
    for idx in sorted(tool_Map):
        item = tool_Map[idx]
        tool_calls_out.append(
            {
                "id": item["id"] or f"call_{uuid.uuid4().hex[:10]}",
                "type": "function",
                "function": {"name": item["name"], "arguments": item["arguments"] or "{}"},
            }
        )

    assistant_msg: dict[str, Any] = {
        "role": "assistant",
        "content": "".join(content_parts) if content_parts else ("" if tool_calls_out else ""),
    }
    if reasoning_parts and model == "deepseek-reasoner":
        assistant_msg["reasoning_content"] = "".join(reasoning_parts)
    if tool_calls_out:
        assistant_msg["tool_calls"] = tool_calls_out

    yield {"type": "_assistant_done", "message": assistant_msg}


# ---------------------------------------------------------------------------
# Stateful Multi-Turn Agent Session & Confirmation Loop
# ---------------------------------------------------------------------------


@dataclass
class PendingConfirmation:
    confirm_id: str
    confirm_kind: str  # "account" | "publish"
    mode: str
    model: str
    remaining_calls: list[dict[str, Any]]
    profile: dict[str, Any] | None
    actions: list[dict[str, str]]


@dataclass
class AgentSession:
    session_id: str
    messages: list[dict[str, Any]] = field(default_factory=lambda: [{"role": "system", "content": SYSTEM_PROMPT}])
    approved_profiles_in_turn: set[str] = field(default_factory=set)
    pending: PendingConfirmation | None = None
    cancel_event: threading.Event = field(default_factory=threading.Event)
    updated_at: float = field(default_factory=time.time)


class AgentOrchestrator:
    """Manages Side Agent conversations, confirmation gates, and SSE event streams."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sessions: dict[str, AgentSession] = {}

    def get_or_create_session(self, session_id: str = "") -> AgentSession:
        with self._lock:
            # Prune stale sessions (> 12h)
            cutoff = time.time() - 43200
            for sid in [k for k, v in self._sessions.items() if v.updated_at < cutoff]:
                self._sessions.pop(sid, None)
            if session_id and session_id in self._sessions:
                sess = self._sessions[session_id]
                sess.updated_at = time.time()
                return sess
            new_sid = session_id or f"ag_{uuid.uuid4().hex[:12]}"
            sess = AgentSession(session_id=new_sid)
            self._sessions[new_sid] = sess
            return sess

    def reset_session(self, session_id: str) -> dict[str, Any]:
        with self._lock:
            old = self._sessions.pop(session_id, None)
            if old:
                old.cancel_event.set()
            new_sess = AgentSession(session_id=f"ag_{uuid.uuid4().hex[:12]}")
            self._sessions[new_sess.session_id] = new_sess
            return {"session_id": new_sess.session_id}

    def stop_session(self, session_id: str) -> dict[str, Any]:
        with self._lock:
            sess = self._sessions.get(session_id)
            if sess:
                sess.cancel_event.set()
                if sess.pending is not None:
                    # Append cancelled tool results so message history stays valid
                    for tc in sess.pending.remaining_calls:
                        sess.messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": tc["id"],
                                "content": json.dumps({"cancelled": True, "reason": "用户已停止操作"}, ensure_ascii=False),
                            }
                        )
                    sess.pending = None
        return {"stopped": True, "session_id": session_id}

    def stream_user_turn(
        self,
        *,
        user_message: str,
        session_id: str = "",
        mode: str = "",
        model: str = "",
        completion_fn: Callable[..., Iterator[dict[str, Any]]] | None = None,
    ) -> Iterator[str]:
        fn_impl = completion_fn or stream_deepseek_completion
        sess = self.get_or_create_session(session_id)
        sess.cancel_event = threading.Event()
        sess.approved_profiles_in_turn.clear()

        # If a previous confirmation was left dangling, close its tool_calls cleanly before new user message
        if sess.pending is not None:
            for tc in sess.pending.remaining_calls:
                sess.messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "content": json.dumps({"cancelled": True, "reason": "用户发起了新指令"}, ensure_ascii=False),
                    }
                )
            sess.pending = None

        # DeepSeek R1 rule: clear reasoning_content on prior turns before starting a new user message
        for msg in sess.messages:
            if msg.get("role") == "assistant":
                msg.pop("reasoning_content", None)

        cfg = get_agent_config()
        eff_mode = mode if mode in AGENT_MODES else cfg["mode"]
        eff_model = model if model in DEEPSEEK_MODELS else cfg["model"]
        api_key = _load_decrypted_api_key()

        yield _sse({"type": "session", "session_id": sess.session_id, "mode": eff_mode, "model": eff_model})

        if not api_key and fn_impl is stream_deepseek_completion:
            yield _sse(
                {
                    "type": "error",
                    "code": "NO_API_KEY",
                    "message": "尚未配置 DeepSeek API Key，请点击右上角「配置 API」或前往「设置」填写。",
                }
            )
            yield _sse({"type": "done"})
            return

        sess.messages.append({"role": "user", "content": user_message.strip()})
        yield from self._drive_loop(sess, mode=eff_mode, model=eff_model, api_key=api_key, completion_fn=fn_impl)

    def stream_confirmation(
        self,
        *,
        session_id: str,
        confirm_id: str,
        approved: bool,
        mode_override: str = "",
        completion_fn: Callable[..., Iterator[dict[str, Any]]] | None = None,
    ) -> Iterator[str]:
        fn_impl = completion_fn or stream_deepseek_completion
        sess = self.get_or_create_session(session_id)
        sess.cancel_event = threading.Event()
        pending = sess.pending
        if pending is None or pending.confirm_id != confirm_id:
            yield _sse({"type": "error", "code": "CONFIRM_EXPIRED", "message": "该确认请求已过期或已处理"})
            yield _sse({"type": "done"})
            return

        sess.pending = None
        eff_mode = mode_override if mode_override in AGENT_MODES else pending.mode
        eff_model = pending.model
        api_key = _load_decrypted_api_key()

        yield _sse({"type": "session", "session_id": sess.session_id, "mode": eff_mode, "model": eff_model})

        if not approved:
            for tc in pending.remaining_calls:
                sess.messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "content": json.dumps(
                            {"approved": False, "message": "用户取消了此次操作，请询问用户是否需要更换账号或调整内容"},
                            ensure_ascii=False,
                        ),
                    }
                )
            yield _sse({"type": "confirm_resolved", "confirm_id": confirm_id, "approved": False})
            yield from self._drive_loop(sess, mode=eff_mode, model=eff_model, api_key=api_key, completion_fn=fn_impl)
            return

        if pending.profile and pending.profile.get("id"):
            sess.approved_profiles_in_turn.add(pending.profile["id"])
        yield _sse({"type": "confirm_resolved", "confirm_id": confirm_id, "approved": True})

        # Execute the approved leading call immediately, then check any remaining calls in the batch
        paused = yield from self._execute_tool_batch(
            sess,
            pending.remaining_calls,
            mode=eff_mode,
            model=eff_model,
            first_already_approved=True,
        )
        if paused:
            yield _sse({"type": "done", "awaiting_confirm": True})
            return

        yield from self._drive_loop(sess, mode=eff_mode, model=eff_model, api_key=api_key, completion_fn=fn_impl)

    def _drive_loop(
        self,
        sess: AgentSession,
        *,
        mode: str,
        model: str,
        api_key: str,
        completion_fn: Callable[..., Iterator[dict[str, Any]]],
    ) -> Iterator[str]:
        max_rounds = 14
        try:
            for _ in range(max_rounds):
                if sess.cancel_event.is_set():
                    raise AgentError("已停止当前任务")

                assistant_msg: dict[str, Any] | None = None
                for ev in completion_fn(
                    sess.messages, model=model, api_key=api_key, cancel_event=sess.cancel_event
                ):
                    if ev["type"] == "_assistant_done":
                        assistant_msg = ev["message"]
                    else:
                        yield _sse(ev)

                if assistant_msg is None:
                    break
                sess.messages.append(assistant_msg)

                tool_calls = assistant_msg.get("tool_calls") or []
                if not tool_calls:
                    break

                paused = yield from self._execute_tool_batch(
                    sess, tool_calls, mode=mode, model=model, first_already_approved=False
                )
                if paused:
                    yield _sse({"type": "done", "awaiting_confirm": True})
                    return

            yield _sse({"type": "done", "awaiting_confirm": False})
        except AgentError as exc:
            yield _sse({"type": "error", "code": "AGENT_ERROR", "message": str(exc)})
            yield _sse({"type": "done", "awaiting_confirm": False})
        except Exception as exc:  # noqa: BLE001
            yield _sse({"type": "error", "code": "INTERNAL_ERROR", "message": f"执行异常：{exc}"})
            yield _sse({"type": "done", "awaiting_confirm": False})

    def _execute_tool_batch(
        self,
        sess: AgentSession,
        tool_calls: list[dict[str, Any]],
        *,
        mode: str,
        model: str,
        first_already_approved: bool,
    ) -> Iterator[str]:
        for idx, tc in enumerate(tool_calls):
            if sess.cancel_event.is_set():
                raise AgentError("已手动停止当前任务")
            fn = tc.get("function") or {}
            t_name = str(fn.get("name") or "")
            raw_args = fn.get("arguments") or "{}"
            try:
                parsed_args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
            except Exception:  # noqa: BLE001
                parsed_args = {}

            if not (idx == 0 and first_already_approved):
                gate_kind = _needs_confirmation(mode, t_name, parsed_args, sess.approved_profiles_in_turn)
                if gate_kind is not None:
                    remaining = tool_calls[idx:]
                    actions_preview: list[dict[str, str]] = []
                    primary_prof: dict[str, Any] | None = None
                    for rem_tc in remaining:
                        r_fn = rem_tc.get("function") or {}
                        r_name = str(r_fn.get("name") or "")
                        try:
                            r_args = json.loads(r_fn.get("arguments") or "{}")
                        except Exception:  # noqa: BLE001
                            r_args = {}
                        title, detail, prof = describe_tool_call(r_name, r_args)
                        if primary_prof is None and prof is not None:
                            primary_prof = prof
                        actions_preview.append({"tool": r_name, "title": title, "detail": detail})

                    confirm_id = f"cfm_{uuid.uuid4().hex[:10]}"
                    public_prof = (
                        {k: v for k, v in primary_prof.items() if k != "user_data_dir"}
                        if primary_prof
                        else None
                    )
                    sess.pending = PendingConfirmation(
                        confirm_id=confirm_id,
                        confirm_kind=gate_kind,
                        mode=mode,
                        model=model,
                        remaining_calls=remaining,
                        profile=public_prof,
                        actions=actions_preview,
                    )
                    yield _sse(
                        {
                            "type": "confirm_required",
                            "confirm_id": confirm_id,
                            "confirm_kind": gate_kind,
                            "profile": public_prof,
                            "actions": actions_preview,
                        }
                    )
                    return True

            title, detail, prof = describe_tool_call(t_name, parsed_args)
            call_id = tc.get("id") or f"call_{idx}"
            public_prof = {k: v for k, v in prof.items() if k != "user_data_dir"} if prof else None

            yield _sse(
                {
                    "type": "step_start",
                    "call_id": call_id,
                    "tool": t_name,
                    "title": title,
                    "detail": detail,
                    "profile": public_prof,
                }
            )
            try:
                result_obj, summary, snap_url = execute_agent_tool(t_name, parsed_args)
                ok = True
            except Exception as exc:  # noqa: BLE001
                result_obj = {"error": str(exc)}
                summary = f"失败：{exc}"
                snap_url = None
                ok = False

            sess.messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call_id,
                    "content": json.dumps(result_obj, ensure_ascii=False),
                }
            )
            db.log("agent.tool", prof["id"] if prof else None, {"tool": t_name, "ok": ok})
            yield _sse(
                {
                    "type": "step_done",
                    "call_id": call_id,
                    "tool": t_name,
                    "ok": ok,
                    "title": title,
                    "summary": summary,
                    "profile": public_prof,
                    "preview_image": snap_url,
                }
            )
        return False


def _sse(data: dict[str, Any]) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


orchestrator = AgentOrchestrator()
