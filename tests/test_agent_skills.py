"""Agent skill catalog: index, load_skill tool, tool-name integrity, and scrape endpoint search."""

from __future__ import annotations

from moltskin.services.core import agent as side_agent
from moltskin.services.core import agent_skills, db


def _tool_names() -> set[str]:
    return {t["function"]["name"] for t in side_agent.AGENT_TOOLS}


def test_every_skill_is_well_formed_and_references_real_tools():
    skills = agent_skills.load_all()
    assert {"base-env", "social-ops", "ai-web", "ecommerce", "data-scrape", "memory"} <= set(skills)
    names = _tool_names()
    for s in skills.values():
        assert s.title and s.summary and s.body, s.name
        unknown = set(s.tools) - names
        assert not unknown, f"{s.name} references unknown tools: {unknown}"


def test_index_prompt_is_compact_and_lists_all_skills():
    text = agent_skills.index_prompt()
    for name in agent_skills.load_all():
        assert f"`{name}`" in text
    # index must stay small: it ships in every request
    assert len(text) < 1800


def test_load_skill_tool_returns_playbook_and_handles_unknown():
    res = side_agent.execute_agent_tool("load_skill", {"name": "data-scrape"})
    assert res["result"]["found"] is True
    assert "search_scrape_endpoints" in res["result"]["tools"]
    assert "红线" in res["result"]["playbook"]
    miss = side_agent.execute_agent_tool("load_skill", {"name": "nope"})
    assert miss["result"]["found"] is False and "data-scrape" in miss["result"]["error"]


def test_new_tools_are_registered_read_only_and_described():
    for name in ("load_skill", "search_scrape_endpoints", "run_scrape"):
        assert name in _tool_names()
        assert name in side_agent.READ_ONLY_TOOLS
        title, _detail, _prof = side_agent.describe_tool_call(name, {"name": "x", "platform": "hn", "action": "top"})
        assert title and title != name


def test_search_scrape_endpoints_filters_and_caps(data_dir):
    db.init_db()
    res = side_agent.execute_agent_tool("search_scrape_endpoints", {"platform": "tiktok", "limit": 5})["result"]
    assert res["shown"] == 5 and res["total_matched"] >= 30
    assert all(e["platform"] == "tiktok" for e in res["endpoints"])

    sub = side_agent.execute_agent_tool("search_scrape_endpoints", {"platform": "yt", "query": "rss"})["result"]
    assert {e["action"] for e in sub["endpoints"]} >= {"channel_rss", "playlist_rss"}
    assert all(e["route"] == "api" for e in sub["endpoints"])

    huge = side_agent.execute_agent_tool("search_scrape_endpoints", {"limit": 999})["result"]
    assert huge["shown"] == 15 and huge["total_matched"] >= 200


def test_run_scrape_compacts_result_and_reports_block(data_dir, monkeypatch):
    from moltskin.services.core import scraper_ops

    monkeypatch.setattr(
        scraper_ops,
        "execute_site_cli_action",
        lambda payload: {
            "platform": payload["platform"], "action": payload["action"], "mode": "fast_api", "elapsed_ms": 120,
            "count": 2, "markdown_preview": "x" * 5000,
            "items": [{"title": "t" * 400, "url": "https://e.com/1"}, {"title": "b", "url": "https://e.com/2"}],
        },
    )
    out = side_agent.execute_agent_tool("run_scrape", {"platform": "hn", "action": "top", "limit": 2})
    assert "markdown_preview" not in out["result"]
    assert len(out["result"]["items"][0]["title"]) == 160
    assert "采集完成" in out["summary"]

    monkeypatch.setattr(scraper_ops, "execute_site_cli_action", lambda p: {"login_required": True, "hint": "stop", "count": 0, "items": []})
    blocked = side_agent.execute_agent_tool("run_scrape", {"platform": "hn", "action": "top"})
    assert "已停止" in blocked["summary"]

    def boom(_):
        raise AssertionError("must not run for an unknown endpoint")

    monkeypatch.setattr(scraper_ops, "execute_site_cli_action", boom)
    bad = side_agent.execute_agent_tool("run_scrape", {"platform": "x", "action": "zzz"})
    assert bad["result"]["ok"] is False and "search_scrape_endpoints" in bad["result"]["next"]


def test_system_prompt_contains_skill_index(data_dir):
    db.init_db()
    msgs = side_agent.build_scoped_llm_messages(
        [{"role": "user", "content": "hi"}], pinned_profile_ids=[], touched_profile_ids=set()
    )
    assert msgs[0]["role"] == "system"
    assert "可用技能目录" in msgs[0]["content"] and "load_skill" in msgs[0]["content"]


def test_skill_files_hot_reload(tmp_path, monkeypatch):
    d = tmp_path / "skills"
    d.mkdir()
    (d / "demo.md").write_text("---\nname: demo\ntitle: D\nsummary: s\ntools: list_profiles\n---\nbody\n", encoding="utf-8")
    monkeypatch.setattr(agent_skills, "SKILLS_DIR", d)
    monkeypatch.setattr(agent_skills, "_CACHE", None)
    assert set(agent_skills.load_all()) == {"demo"}
    (d / "second.md").write_text("---\nname: second\ntitle: S\nsummary: s2\n---\nb2\n", encoding="utf-8")
    assert set(agent_skills.load_all()) == {"demo", "second"}


def test_workspace_hint_names_workspace_and_skill_and_single_window_rule():
    hint = agent_skills.workspace_hint("social")
    assert "社媒运营" in hint and "`social-ops`" in hint and "一个" in hint and "数据采集" in hint
    scraper_hint = agent_skills.workspace_hint("scraper")
    assert "数据采集" in scraper_hint and "`data-scrape`" in scraper_hint
    assert agent_skills.workspace_hint("") == "" and agent_skills.workspace_hint("bogus") == ""


def test_system_prompt_includes_current_workspace(data_dir):
    db.init_db()
    msgs = side_agent.build_scoped_llm_messages(
        [{"role": "user", "content": "hi"}], pinned_profile_ids=[], touched_profile_ids=set(), workspace="social"
    )
    assert "当前所在工作台：社媒运营" in msgs[0]["content"]


def _capture_scrape(monkeypatch, profiles):
    from moltskin.services.core import scraper_ops

    seen: dict[str, str] = {}

    def fake(payload):
        seen.update(payload)
        name = payload.get("profile")
        if name and not any(p["name"] == name for p in profiles):  # site_cli creates the window on first use
            profiles.append({"id": f"id-{name}", "name": name, "social_platform": "", "account_username": "", "status": "running", "seq": 99})
        return {"count": 0, "items": [], "mode": "fast_api"}

    monkeypatch.setattr(scraper_ops, "execute_site_cli_action", fake)
    monkeypatch.setattr(side_agent, "_ordered_profiles_with_seq", lambda: profiles)
    return seen


_OPS = {"id": "p1", "name": "TikTok · 短视频主号", "social_platform": "tiktok", "account_username": "me", "status": "stopped", "seq": 1}
_PLAIN = {"id": "p2", "name": "我的采集号", "social_platform": "", "account_username": "", "status": "running", "seq": 2}


def test_run_scrape_asks_for_window_first_then_remembers_single_choice(data_dir, monkeypatch):
    db.init_db()
    seen = _capture_scrape(monkeypatch, [dict(_OPS), dict(_PLAIN)])

    first = side_agent.execute_agent_tool("run_scrape", {"platform": "tiktok", "action": "search", "query": "ai"})["result"]
    assert first["needs_window_choice"] is True and not seen  # nothing ran yet
    names = {c["name"]: c for c in first["candidates"]}
    assert names["TikTok · 短视频主号"]["ops_account"] is True and names["我的采集号"]["ops_account"] is False
    assert first["default_new_window"] == "数据采集" and "问用户" in first["next"]

    # user picks an existing window -> runs and is remembered
    side_agent.execute_agent_tool("run_scrape", {"platform": "tiktok", "action": "search", "query": "ai", "profile": "我的采集号"})
    assert seen["profile"] == "我的采集号"

    # ANY other platform now reuses that same single window with no further question
    seen.clear()
    side_agent.execute_agent_tool("run_scrape", {"platform": "instagram", "action": "profile", "query": "@a"})
    assert seen["platform"] == "instagram" and seen["profile"] == "我的采集号"

    # user later chooses to create the shared window -> overrides the remembered one
    seen.clear()
    side_agent.execute_agent_tool("run_scrape", {"platform": "x", "action": "search", "query": "q", "new_window": True})
    assert seen["profile"] == "数据采集"
    seen.clear()
    side_agent.execute_agent_tool("run_scrape", {"platform": "reddit", "action": "popular"})
    assert seen["profile"] == "数据采集"


def test_run_scrape_forgets_missing_window_and_asks_again(data_dir, monkeypatch):
    db.init_db()
    db.set_setting(side_agent.SETTING_SCRAPE_WINDOW, "已删除的窗口")
    seen = _capture_scrape(monkeypatch, [_PLAIN])
    res = side_agent.execute_agent_tool("run_scrape", {"platform": "tiktok", "action": "search", "query": "ai"})["result"]
    assert res["needs_window_choice"] is True and not seen


def test_run_scrape_blocks_ops_windows_unless_user_allowed(data_dir, monkeypatch):
    db.init_db()
    seen = _capture_scrape(monkeypatch, [_OPS, _PLAIN])
    blocked = side_agent.execute_agent_tool(
        "run_scrape", {"platform": "tiktok", "action": "profile", "query": "@x", "profile": "TikTok · 短视频主号"}
    )
    assert blocked["result"]["ok"] is False and "allow_account_window" in blocked["result"]["next"] and not seen
    side_agent.execute_agent_tool(
        "run_scrape",
        {"platform": "tiktok", "action": "profile", "query": "@x", "profile": "p1", "allow_account_window": True},
    )
    assert seen["profile"] == "p1"


def test_run_scrape_public_api_needs_no_window_and_never_asks(data_dir, monkeypatch):
    db.init_db()
    seen = _capture_scrape(monkeypatch, [_OPS, _PLAIN])
    out = side_agent.execute_agent_tool("run_scrape", {"platform": "hn", "action": "top"})
    assert "needs_window_choice" not in out["result"]
    assert seen["profile"] == ""  # keeps the sub-second fast path
