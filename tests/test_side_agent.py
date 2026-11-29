"""Tests for the built-in DeepSeek Side Agent (encrypted config, 3 modes, SSE confirm loop & UI)."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import threading
from typing import Any, Iterator
from urllib.parse import urlsplit

from fastapi.testclient import TestClient
import pytest

from chromium.native import CDP_STEALTH_CAPABILITY, default_binary, probe_capabilities
from moltskin.services.core import agent as side_agent
from moltskin.services.core import db, main
from moltskin.services.core.security import get_token


def _parse_sse(raw_text: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for block in raw_text.split("\n\n"):
        line = block.strip()
        if line.startswith("data:"):
            events.append(json.loads(line[5:].strip()))
    return events


def _native_ready() -> bool:
    if os.environ.get("MOLTSKIN_TEST_NATIVE_BROWSERS") != "1":
        return False
    try:
        binary, _, caps = probe_capabilities(default_binary())
    except Exception:  # noqa: BLE001
        return False
    return bool(binary and CDP_STEALTH_CAPABILITY in caps)


def test_deepseek_config_encryption_and_settings_isolation(data_dir):
    with TestClient(main.app, headers={"Authorization": f"Bearer {get_token()}"}) as client:
        init_cfg = client.get("/api/v1/agent/config").raise_for_status().json()["data"]
        assert init_cfg["has_api_key"] is False
        assert init_cfg["provider"] == "deepseek"
        assert init_cfg["model"] == "deepseek-chat"
        assert init_cfg["mode"] == "confirm_account"

        saved = (
            client.put(
                "/api/v1/agent/config",
                json={
                    "api_key": "sk-deepseek-prod-secret-8899",
                    "model": "deepseek-reasoner",
                    "mode": "confirm_publish",
                },
            )
            .raise_for_status()
            .json()["data"]
        )
        assert saved["has_api_key"] is True
        assert saved["masked_key"] == "sk-d••••8899"
        assert saved["model"] == "deepseek-reasoner"
        assert saved["mode"] == "confirm_publish"

        # Ciphertext stored in SQLite and never leaked in GET /settings
        raw_stored = db.get_setting(side_agent.SETTING_API_KEY)
        assert str(raw_stored).startswith("enc:v1:")
        public_settings = client.get("/api/v1/settings").raise_for_status().json()["data"]
        assert side_agent.SETTING_API_KEY not in public_settings


def test_confirmation_modes_unit_logic():
    approved: set[str] = set()
    # Read-only never needs confirmation
    assert side_agent._needs_confirmation("confirm_account", "list_profiles", {}, approved) is None

    # confirm_account pauses on first profile action, then allows non-publish actions on approved profile, then pauses on publish
    assert side_agent._needs_confirmation("confirm_account", "launch_profile", {"profile_id": "pf_1"}, approved) == "account"
    approved.add("pf_1")
    assert side_agent._needs_confirmation("confirm_account", "navigate_page", {"profile_id": "pf_1", "url": "https://x.com"}, approved) is None
    assert side_agent._needs_confirmation("confirm_account", "type_text_human", {"profile_id": "pf_1", "text": "draft"}, approved) is None
    assert (
        side_agent._needs_confirmation(
            "confirm_account",
            "click_element",
            {"profile_id": "pf_1", "selector": "#post-btn", "purpose": "publish_or_submit"},
            approved,
        )
        == "publish"
    )

    # confirm_publish allows launch/drafting automatically and only pauses on publish
    assert side_agent._needs_confirmation("confirm_publish", "launch_profile", {"profile_id": "pf_2"}, set()) is None
    assert side_agent._needs_confirmation("confirm_publish", "type_text_human", {"profile_id": "pf_2", "text": "draft"}, set()) is None
    assert (
        side_agent._needs_confirmation(
            "confirm_publish",
            "click_element",
            {"profile_id": "pf_2", "selector": "button[data-testid='tweetButton']"},
            set(),
        )
        == "publish"
    )

    # auto never pauses
    assert (
        side_agent._needs_confirmation(
            "auto",
            "click_element",
            {"profile_id": "pf_2", "selector": "#submit", "purpose": "publish_or_submit"},
            set(),
        )
        is None
    )


@pytest.mark.skipif(not _native_ready(), reason="Native Moltskin Chromium required")
def test_side_agent_confirm_flow_and_ui_drawer_with_native_chromium(data_dir, monkeypatch):
    from playwright.sync_api import expect, sync_playwright

    class MockSocialServer(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:  # noqa: D401
            return

        def do_GET(self) -> None:  # noqa: N802
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            html = """<!doctype html>
<html><body style="padding:28px;font-family:sans-serif">
  <h2>X Post Composer</h2>
  <textarea id="post-input" style="width:320px;height:90px;display:block;margin-bottom:12px"></textarea>
  <button id="publish-btn" onclick="window.__publishedText = document.getElementById('post-input').value; this.textContent='Published!';">Post</button>
  <script>
    window.__pasteCount = 0;
    window.__publishedText = '';
    document.addEventListener('paste', () => { window.__pasteCount++; }, true);
  </script>
</body></html>"""
            self.wfile.write(html.encode("utf-8"))

    social_srv = HTTPServer(("127.0.0.1", 0), MockSocialServer)
    port = social_srv.server_address[1]
    threading.Thread(target=social_srv.serve_forever, daemon=True).start()

    try:
        with TestClient(main.app, headers={"Authorization": f"Bearer {get_token()}"}) as client:
            client.put(
                "/api/v1/agent/config",
                json={"api_key": "sk-test-mock-deepseek", "model": "deepseek-reasoner", "mode": "confirm_account"},
            ).raise_for_status()

            prof = (
                client.post(
                    "/api/v1/profiles",
                    json={
                        "name": "X 创作者矩阵 #01",
                        "headless": True,
                        "social_platform": "x",
                        "account_username": "@moltskin_ai",
                    },
                )
                .raise_for_status()
                .json()["data"]
            )
            pid = prof["id"]

            round_counter = {"n": 0}

            def fake_deepseek_stream(
                messages: list[dict[str, Any]],
                *,
                model: str,
                api_key: str,
                cancel_event: threading.Event,
            ) -> Iterator[dict[str, Any]]:
                round_counter["n"] += 1
                n = round_counter["n"]
                if n == 1:
                    yield {"type": "reasoning", "delta": "先查询用户的 X 账号环境列表…"}
                    msg = {
                        "role": "assistant",
                        "content": "",
                        "reasoning_content": "先查询用户的 X 账号环境列表…",
                        "tool_calls": [
                            {
                                "id": "call_r1",
                                "type": "function",
                                "function": {"name": "list_profiles", "arguments": json.dumps({"platform": "x"})},
                            }
                        ],
                    }
                    yield {"type": "_assistant_done", "message": msg}
                elif n == 2:
                    yield {"type": "text", "delta": "已定位到您的 X 账号，准备打开窗口并输入贴文草稿。"}
                    msg = {
                        "role": "assistant",
                        "content": "已定位到您的 X 账号，准备打开窗口并输入贴文草稿。",
                        "tool_calls": [
                            {
                                "id": "call_r2_launch",
                                "type": "function",
                                "function": {"name": "launch_profile", "arguments": json.dumps({"profile_id": pid})},
                            },
                            {
                                "id": "call_r2_nav",
                                "type": "function",
                                "function": {
                                    "name": "navigate_page",
                                    "arguments": json.dumps({"profile_id": pid, "url": f"http://127.0.0.1:{port}/compose"}),
                                },
                            },
                            {
                                "id": "call_r2_type",
                                "type": "function",
                                "function": {
                                    "name": "type_text_human",
                                    "arguments": json.dumps(
                                        {"profile_id": pid, "selector": "#post-input", "text": "Hello DeepSeek 中控!"}
                                    ),
                                },
                            },
                        ],
                    }
                    yield {"type": "_assistant_done", "message": msg}
                elif n == 3:
                    yield {"type": "text", "delta": "草稿已输入完毕，请确认是否点击发布按钮："}
                    msg = {
                        "role": "assistant",
                        "content": "草稿已输入完毕，请确认是否点击发布按钮：",
                        "tool_calls": [
                            {
                                "id": "call_r3_pub",
                                "type": "function",
                                "function": {
                                    "name": "click_element",
                                    "arguments": json.dumps(
                                        {
                                            "profile_id": pid,
                                            "selector": "#publish-btn",
                                            "purpose": "publish_or_submit",
                                        }
                                    ),
                                },
                            }
                        ],
                    }
                    yield {"type": "_assistant_done", "message": msg}
                else:
                    yield {"type": "text", "delta": "✓ 推文已成功为您发布！"}
                    yield {"type": "_assistant_done", "message": {"role": "assistant", "content": "✓ 推文已成功为您发布！"}}

            monkeypatch.setattr(side_agent, "stream_deepseek_completion", fake_deepseek_stream)
            # Rebind default parameter reference via orchestrator methods using monkeypatched function
            orig_turn = side_agent.orchestrator.stream_user_turn
            orig_cfm = side_agent.orchestrator.stream_confirmation
            monkeypatch.setattr(
                side_agent.orchestrator,
                "stream_user_turn",
                lambda **kw: orig_turn(**{**kw, "completion_fn": fake_deepseek_stream}),
            )
            monkeypatch.setattr(
                side_agent.orchestrator,
                "stream_confirmation",
                lambda **kw: orig_cfm(**{**kw, "completion_fn": fake_deepseek_stream}),
            )

            binary, _, _ = probe_capabilities(default_binary())
            try:
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(executable_path=str(binary), headless=True)
                    page = browser.new_page(viewport={"width": 1360, "height": 820})

                    def serve(route):
                        req = route.request
                        u = urlsplit(req.url)
                        target = u.path + ("?" + u.query if u.query else "")
                        resp = client.request(req.method, target, headers=req.headers, content=req.post_data_buffer)
                        route.fulfill(status=resp.status_code, headers=dict(resp.headers), body=resp.content)

                    page.route("http://panel.test/**", serve)
                    page.goto("http://panel.test/#/windows", wait_until="networkidle")

                    # Pull out the right-hand Side Agent column!
                    page.locator("#openSideAgentBtn").click()
                    expect(page.locator("#agentDock")).to_have_class("agent-dock open")

                    # Send user instruction
                    page.locator("#agentInput").fill("给我的 X 账号发一条贴文：Hello DeepSeek 中控!")
                    page.locator("#agentSendBtn").click()

                    # 1st pause: Account Confirmation Card appears with @moltskin_ai
                    first_card = page.locator(".agent-confirm-card").first
                    expect(first_card).to_be_visible(timeout=15000)
                    expect(first_card).to_contain_text("@moltskin_ai")
                    expect(first_card).to_contain_text("请确认这是您要操作的账号窗口吗")

                    # Click confirm -> launches window, navigates, human-types draft, updates Live Monitor, and pauses at Publish!
                    first_card.locator('[data-cfm="yes"]').click()
                    pub_card = page.locator(".agent-confirm-card.publish")
                    expect(pub_card).to_be_visible(timeout=25000)
                    expect(page.locator("#agentLiveMonitor")).to_be_visible()

                    # Click confirm publish -> clicks #publish-btn and finishes!
                    pub_card.locator('[data-cfm="yes"]').click()
                    expect(page.locator("#agentTimeline")).to_contain_text("推文已成功为您发布", timeout=20000)

                    browser.close()

                # Verify inside the actual target Moltskin Chromium profile that text was human-typed (0 paste) & published!
                check = (
                    client.post(
                        f"/api/v1/profiles/{pid}/pages/evaluate",
                        json={"expression": "({pub: window.__publishedText, paste: window.__pasteCount})"},
                    )
                    .raise_for_status()
                    .json()["data"]["result"]
                )
                assert check["pub"] == "Hello DeepSeek 中控!"
                assert check["paste"] == 0
            finally:
                client.post(f"/api/v1/profiles/{pid}/stop")
    finally:
        social_srv.shutdown()
