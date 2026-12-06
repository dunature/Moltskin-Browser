"""Offline unit tests for Moltskin's 12-platform CLI (`moltskin/site_cli.py`)."""

from __future__ import annotations

import json
import pytest

from moltskin import site_cli


def test_site_directory_has_12_platforms_and_41_actions():
    directory = site_cli.list_site_directory()
    assert directory["platforms_count"] == 12
    assert directory["actions_count"] == 41
    keys = {s["platform"] for s in directory["builtin_sites"]}
    assert keys == {
        "youtube", "x", "tiktok", "instagram", "linkedin", "bilibili",
        "douyin", "xhs", "amazon", "reddit", "github", "hn",
    }
    ext_names = {e["name"] for e in directory["external_official_clis"]}
    assert {"douyin-open-cli", "gh"} <= ext_names


def test_platform_aliases_resolve_cleanly():
    assert site_cli.resolve_platform("yt") == "youtube"
    assert site_cli.resolve_platform("twitter") == "x"
    assert site_cli.resolve_platform("ig") == "instagram"
    assert site_cli.resolve_platform("bili") == "bilibili"
    assert site_cli.resolve_platform("dy") == "douyin"
    assert site_cli.resolve_platform("xiaohongshu") == "xhs"
    assert site_cli.resolve_platform("amz") == "amazon"
    assert site_cli.resolve_platform("li") == "linkedin"
    assert site_cli.resolve_platform("gh") == "github"


@pytest.mark.parametrize(
    ("platform", "action", "query", "expected_sub"),
    [
        ("youtube", "search", "AI agent", "youtube.com/results?search_query=AI+agent"),
        ("youtube", "channel", "@JeffSu", "youtube.com/@JeffSu/videos"),
        ("youtube", "transcript", "FwOTs4UxQS4", "youtube.com/watch?v=FwOTs4UxQS4"),
        ("x", "search", "moltskin", "x.com/search?q=moltskin"),
        ("x", "profile", "@elonmusk", "x.com/elonmusk"),
        ("tiktok", "profile", "@tiktok", "tiktok.com/@tiktok"),
        ("ig", "profile", "@instagram", "instagram.com/instagram/"),
        ("linkedin", "jobs", "AI Engineer", "linkedin.com/jobs/search/?keywords=AI+Engineer"),
        ("bili", "user", "946974", "space.bilibili.com/946974/video"),
        ("bili", "video", "BV1ypkyzWEus", "bilibili.com/video/BV1ypkyzWEus"),
        ("dy", "hot", "", "douyin.com/hot"),
        ("xhs", "search", "效率工具", "xiaohongshu.com/search_result?keyword="),
        ("amazon", "product", "B09B8V1LZ3", "amazon.com/dp/B09B8V1LZ3"),
        ("reddit", "hot", "LocalLLaMA", "reddit.com/r/LocalLLaMA/hot/"),
        ("github", "trending", "", "github.com/trending"),
        ("hn", "top", "", "news.ycombinator.com/"),
    ],
)
def test_build_site_url_all_platforms(platform: str, action: str, query: str, expected_sub: str):
    url = site_cli.build_site_url(platform, action, query)
    assert expected_sub in url


def test_format_site_output_json_md_table():
    sample = {
        "platform": "youtube",
        "action": "search",
        "query": "AI agent",
        "mode": "isolated_browser",
        "elapsed_ms": 96,
        "count": 1,
        "items": [{"title": "AI Agents Explained", "author": "Jeff Su", "url": "https://youtu.be/abc"}],
    }
    as_json = json.loads(site_cli.format_site_output(sample, "json"))
    assert as_json["count"] == 1

    as_md = site_cli.format_site_output(sample, "md")
    assert "| # |" in as_md and "AI Agents Explained" in as_md

    as_table = site_cli.format_site_output(sample, "table")
    assert "[youtube search] AI agent (96ms · isolated_browser)" in as_table
    assert "AI Agents Explained" in as_table

    dir_md = site_cli.format_site_output(site_cli.list_site_directory(), "md")
    assert "12 Platforms · 41 Actions" in dir_md


def test_run_site_action_validation_errors():
    class _DummySession:
        pass

    with pytest.raises(ValueError, match="Unknown platform"):
        site_cli.run_site_action(_DummySession(), "unknown_site", "search", query="x")

    with pytest.raises(ValueError, match="Unsupported action"):
        site_cli.run_site_action(_DummySession(), "youtube", "nonexistent", query="x")

    with pytest.raises(ValueError, match="requires a target"):
        site_cli.run_site_action(_DummySession(), "amazon", "product", query="")
