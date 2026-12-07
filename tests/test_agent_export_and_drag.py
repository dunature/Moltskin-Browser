"""Tests for Agent multi-format export (xlsx/csv/json/md) and dragged endpoint context."""

from __future__ import annotations

import io
import json
import zipfile

import pytest
from fastapi.testclient import TestClient

from moltskin.services.core import agent, data_export, db, main
from moltskin.services.core.security import get_token


@pytest.fixture
def api(data_dir):
    db.init_db()
    with TestClient(main.app, headers={"Authorization": f"Bearer {get_token()}"}) as client:
        yield client


def test_export_dataset_all_formats():
    rows = [
        {"title": "热门视频 A", "likes": 1234, "author": "@alice", "tags": ["ai", "tech"]},
        {"title": "热门视频 B", "likes": 567, "author": "@bob", "tags": ["dev"]},
    ]
    # XLSX: valid zip containing required OOXML parts & Chinese strings
    xlsx_bytes, mime, fname = data_export.export_dataset("xlsx", title="TikTok 热门", rows=rows)
    assert "spreadsheetml.sheet" in mime and fname.endswith(".xlsx")
    with zipfile.ZipFile(io.BytesIO(xlsx_bytes), "r") as zf:
        names = set(zf.namelist())
        assert {"[Content_Types].xml", "xl/workbook.xml", "xl/worksheets/sheet1.xml", "xl/styles.xml"} <= names
        sheet = zf.read("xl/worksheets/sheet1.xml").decode("utf-8")
        assert "热门视频 A" in sheet and "1234" in sheet and 'state="frozen"' in sheet

    # CSV: UTF-8 BOM + header + rows
    csv_bytes, csv_mime, csv_name = data_export.export_dataset("csv", title="TikTok 热门", rows=rows)
    assert "text/csv" in csv_mime and csv_name.endswith(".csv")
    assert csv_bytes.startswith(b"\xef\xbb\xbf")
    csv_text = csv_bytes.decode("utf-8-sig")
    assert "title,likes,author,tags" in csv_text and "热门视频 A" in csv_text

    # JSON
    json_bytes, json_mime, json_name = data_export.export_dataset("json", title="TikTok 热门", rows=rows)
    assert "application/json" in json_mime and json_name.endswith(".json")
    assert json.loads(json_bytes.decode("utf-8"))[0]["likes"] == 1234

    # Markdown
    md_bytes, md_mime, md_name = data_export.export_dataset("md", title="TikTok 热门", rows=rows, summary="共 2 条")
    assert "text/markdown" in md_mime and md_name.endswith(".md")
    md_text = md_bytes.decode("utf-8")
    assert "# TikTok 热门" in md_text and "| title | likes | author | tags |" in md_text

    with pytest.raises(ValueError):
        data_export.export_dataset("pdf", rows=rows)


def test_agent_export_endpoint_returns_downloadable_files(api):
    rows = [{"name": "Item 1", "score": 99}]
    for fmt, expected_ext in (("xlsx", ".xlsx"), ("csv", ".csv"), ("json", ".json"), ("md", ".md")):
        res = api.post("/api/v1/agent/export-data", json={"format": fmt, "title": "测试导出", "rows": rows})
        assert res.status_code == 200
        assert expected_ext in res.headers.get("content-disposition", "")
        assert len(res.content) > 10
    bad = api.post("/api/v1/agent/export-data", json={"format": "exe", "rows": rows})
    assert bad.status_code == 422


def test_scoped_messages_include_all_module_awareness_and_attached_endpoints(api):
    msgs = agent.build_scoped_llm_messages(
        [{"role": "user", "content": "抓一下热门"}],
        pinned_profile_ids=[],
        touched_profile_ids=set(),
        workspace="base",
        attached_endpoints=[{"platform": "tiktok", "action": "trending", "title": "TikTok 热门视频"}],
    )
    sys_prompt = msgs[0]["content"]
    assert "默认掌握 Moltskin 全部业务模块" in sys_prompt
    assert "tiktok/trending" in sys_prompt and "TikTok 热门视频" in sys_prompt


def test_run_scrape_attaches_inline_screenshot_on_empty_browser_result(api, monkeypatch):
    from moltskin.services.core import scraper_ops

    fake_shot = "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/"
    monkeypatch.setattr(
        scraper_ops,
        "execute_site_cli_action",
        lambda payload: {
            "platform": "amazon",
            "action": "movers_shakers",
            "mode": "isolated_browser",
            "profile": "111",
            "profile_id": "pf_test_111",
            "url": "https://www.amazon.com/gp/movers-and-shakers/",
            "title": "亚马逊 销售飙升榜",
            "count": 0,
            "items": [],
            "elapsed_ms": 1200,
        },
    )
    monkeypatch.setattr(agent, "_capture_preview_jpeg", lambda pid, **kw: fake_shot if pid == "pf_test_111" else None)

    out = agent._tool_run_scrape({"platform": "amazon", "action": "movers_shakers", "profile": "111"})
    assert out["preview_image"] == fake_shot
    assert out["result"].get("screenshot_captured") is True
    assert out["card"] is not None
    assert out["card"]["card_type"] == "scrape_data"
    assert out["card"]["screenshot"] == fake_shot

    # Normal non-empty browser scrape also attaches screenshot
    monkeypatch.setattr(
        scraper_ops,
        "execute_site_cli_action",
        lambda payload: {
            "platform": "amazon",
            "action": "movers_shakers",
            "mode": "isolated_browser",
            "profile": "111",
            "profile_id": "pf_test_111",
            "count": 1,
            "items": [{"title": "Product A", "price": "$19.99"}],
            "elapsed_ms": 900,
        },
    )
    ok_out = agent._tool_run_scrape({"platform": "amazon", "action": "movers_shakers", "profile": "111"})
    assert ok_out["card"]["screenshot"] == fake_shot
    assert len(ok_out["card"]["rows"]) == 1
