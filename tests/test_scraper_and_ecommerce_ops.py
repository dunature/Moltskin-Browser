"""Tests for Scraper Hub (Pool Rotation, Circuit Breaker & Social Bridge) and E-Commerce Ops (Store Guard & Patrol)."""

from __future__ import annotations

from fastapi.testclient import TestClient
import pytest

from moltskin.services.core import cdp, db, ecommerce_ops, launcher, main, memory_governor, scraper_ops
from moltskin.services.core.security import get_token


@pytest.fixture
def api(data_dir):
    db.init_db()
    scraper_ops._window_cooldown_until.clear()
    with TestClient(
        main.app,
        headers={"Authorization": f"Bearer {get_token()}"},
        raise_server_exceptions=True,
    ) as client:
        yield client


def _insert_proxy(px_id: str, name: str, host: str, port: int, exit_ip: str, country: str = "US") -> str:
    now_iso = db.now()
    with db.session() as conn:
        conn.execute(
            """
            INSERT INTO proxies (
              id, name, protocol, host, port, exit_ip, country, timezone, latency_ms, status, created_at, updated_at
            ) VALUES (?, ?, 'http', ?, ?, ?, ?, 'America/New_York', 42, 'ok', ?, ?)
            """,
            (px_id, name, host, port, exit_ip, country, now_iso, now_iso),
        )
    return px_id


def test_store_guard_pre_launch_iron_gate(api):
    s1 = api.post("/api/v1/profiles", json={"name": "Amazon-US-Flagship", "social_platform": "amazon"}).json()["data"]
    s2 = api.post("/api/v1/profiles", json={"name": "Amazon-US-SubStore", "social_platform": "amazon"}).json()["data"]

    # 1. Enable Store Guard on s1 with NO proxy bound -> must block launch with STORE_GUARD_NO_PROXY
    g1 = api.post(f"/api/v1/ecommerce-ops/profiles/{s1['id']}/store-guard", json={"store_guard_enabled": True}).json()["data"]
    assert g1["store_guard_enabled"] is True
    assert g1["isolation_ok"] is False

    res_no_px = api.post(f"/api/v1/profiles/{s1['id']}/launch")
    assert res_no_px.status_code == 409
    assert res_no_px.json()["error"]["code"] == "STORE_GUARD_NO_PROXY"

    # 2. Bind dedicated static ISP proxy and lock its exit IP -> isolation check passes
    px1 = _insert_proxy("px_shop_1", "US Static ISP #1", "198.51.100.10", 8001, "48.45.79.140")
    with db.session() as conn:
        conn.execute("UPDATE profiles SET proxy_id=? WHERE id=?", (px1, s1["id"]))
    g_locked = api.post(
        f"/api/v1/ecommerce-ops/profiles/{s1['id']}/store-guard",
        json={"store_guard_enabled": True, "lock_current_ip": True},
    ).json()["data"]
    assert g_locked["bound_exit_ip"] == "48.45.79.140"
    assert g_locked["isolation_ok"] is True

    with db.session() as conn:
        prof_row = conn.execute("SELECT * FROM profiles WHERE id=?", (s1["id"],)).fetchone()
        px_row = conn.execute("SELECT * FROM proxies WHERE id=?", (px1,)).fetchone()
        ecommerce_ops.check_pre_launch_store_guard(conn, prof_row, px_row)

    # 3. Assign another proxy with the SAME exit_ip to s2 -> must block launch with STORE_GUARD_IP_CONFLICT
    px_dup = _insert_proxy("px_shop_dup", "Accidental Shared IP", "198.51.100.99", 8002, "48.45.79.140")
    with db.session() as conn:
        conn.execute("UPDATE profiles SET proxy_id=? WHERE id=?", (px_dup, s2["id"]))

    res_conflict = api.post(f"/api/v1/profiles/{s1['id']}/launch")
    assert res_conflict.status_code == 409
    assert res_conflict.json()["error"]["code"] == "STORE_GUARD_IP_CONFLICT"

    # 4. Fix s2 onto a distinct IP, then simulate IP drift on px1 -> must block with STORE_GUARD_IP_DRIFT
    px2 = _insert_proxy("px_shop_2", "US Static ISP #2", "203.0.113.20", 8003, "203.0.113.55")
    with db.session() as conn:
        conn.execute("UPDATE profiles SET proxy_id=? WHERE id=?", (px2, s2["id"]))
        conn.execute("UPDATE proxies SET exit_ip='203.0.113.88' WHERE id=?", (px1,))

    res_drift = api.post(f"/api/v1/profiles/{s1['id']}/launch")
    assert res_drift.status_code == 409
    assert res_drift.json()["error"]["code"] == "STORE_GUARD_IP_DRIFT"


def test_ecommerce_dashboard_patrol_and_anti_hijack_monitor(api):
    px = _insert_proxy("px_tk_1", "US TikTok Shop IP", "192.0.2.15", 9000, "192.0.2.15")
    shop_win = api.post(
        "/api/v1/profiles",
        json={"name": "TikTokShop-US-Beauty", "social_platform": "tiktok", "proxy_id": px},
    ).json()["data"]
    buyer_win = api.post(
        "/api/v1/profiles",
        json={"name": "US-Buyer-Scout-01", "social_platform": "reddit"},
    ).json()["data"]

    store = api.post(
        "/api/v1/ecommerce-ops/stores",
        json={
            "profile_id": shop_win["id"],
            "platform": "TikTok Shop",
            "store_name": "GlowBeauty US Shop",
            "region": "US",
            "store_guard_enabled": True,
            "account_health_score": 96.5,
            "orders_today": 38,
            "gmv_today": 2890.40,
            "unshipped_urgent": 4,
            "low_stock_skus": 1,
        },
    )
    assert store.status_code == 201
    st_data = store.json()["data"]
    assert st_data["store_guard_enabled"] is True
    assert st_data["bound_exit_ip"] == "192.0.2.15"
    assert st_data["health_status"] == "urgent_action"

    # Guarded store window must NOT be allowed as a buyer scout for competitor/hijack scraping
    bad_listing = api.post(
        "/api/v1/ecommerce-ops/listings",
        json={
            "platform": "Amazon",
            "sku_or_asin": "B0CX92M8LP",
            "product_title": "Thunderbolt 4 Dock",
            "scout_profile_id": shop_win["id"],
            "our_price": 129.99,
            "buybox_price": 129.99,
            "seller_count": 1,
        },
    )
    assert bad_listing.status_code == 422

    # Valid buyer scout window + co-seller hijack (`seller_count=3`, `buybox_price=109.99`) -> hijack_alert=True
    ok_listing = api.post(
        "/api/v1/ecommerce-ops/listings",
        json={
            "platform": "Amazon",
            "sku_or_asin": "B0CX92M8LP",
            "product_title": "Thunderbolt 4 Dock",
            "scout_profile_id": buyer_win["id"],
            "our_price": 129.99,
            "buybox_price": 109.99,
            "seller_count": 3,
            "bsr_rank": 312,
            "rating": 4.8,
        },
    )
    assert ok_listing.status_code == 201
    lst = ok_listing.json()["data"]
    assert lst["hijack_alert"] is True
    assert lst["product_url"] == "https://www.amazon.com/dp/B0CX92M8LP"

    dash = api.get("/api/v1/ecommerce-ops/dashboard").json()["data"]
    assert dash["summary"]["total_stores"] >= 1
    assert dash["summary"]["guarded_stores"] >= 1
    assert dash["summary"]["hijack_alerts"] == 1
    assert dash["summary"]["total_orders_today"] == 38

    patrol_res = api.post("/api/v1/ecommerce-ops/stores/patrol-all", json={"auto_launch_slice": False}).json()["data"]
    assert patrol_res["patrolled_count"] >= 1

    csv_res = api.get("/api/v1/ecommerce-ops/stores/export.csv")
    assert csv_res.status_code == 200
    assert "GlowBeauty US Shop" in csv_res.text


def test_scraper_store_isolation_template_extraction_and_social_bridge(api):
    guarded_shop = api.post("/api/v1/profiles", json={"name": "Shopify-Main-Store", "social_platform": "shopify"}).json()["data"]
    scout = api.post("/api/v1/profiles", json={"name": "Scraper-Scout-01", "social_platform": "tiktok"}).json()["data"]
    api.post(f"/api/v1/ecommerce-ops/profiles/{guarded_shop['id']}/store-guard", json={"store_guard_enabled": True})

    # Guarded store profile must be rejected from scraper rotation pool
    rejected = api.post(
        "/api/v1/scraper-ops/jobs",
        json={
            "name": "Bad Pool Job",
            "template_key": "kol_contact",
            "target_urls": ["https://www.tiktok.com/@creator1"],
            "pool_profile_ids": [guarded_shop["id"]],
        },
    )
    assert rejected.status_code == 422

    # Valid KOL job
    job = api.post(
        "/api/v1/scraper-ops/jobs",
        json={
            "name": "US Desk Setup KOL Discovery",
            "template_key": "kol_contact",
            "target_urls": ["https://www.tiktok.com/@minimal_mac_desk", "https://www.tiktok.com/@ergoworkflow"],
            "pool_profile_ids": [scout["id"]],
            "rotate_every_n_urls": 2,
            "swap_out_after": True,
        },
    ).json()["data"]
    assert job["progress_total"] == 2

    rec = api.post(
        f"/api/v1/scraper-ops/jobs/{job['id']}/records",
        json={
            "source_url": "https://www.tiktok.com/@minimal_mac_desk",
            "profile_id": scout["id"],
            "title": "Minimal Mac Desk (@minimal_mac_desk) | TikTok",
            "text": "215.4K Followers · 3.8M Likes\nBusiness & sponsorships: partnerships@minimalmacdesk.io\nDaily studio setups & Thunderbolt dock reviews.",
        },
    ).json()["data"]
    assert rec["data"]["handle"] == "@minimal_mac_desk"
    assert rec["data"]["followers"] == "215.4K"
    assert rec["data"]["email"] == "partnerships@minimalmacdesk.io"
    assert rec["exported_to_social"] is False

    # Export CSV & JSONL
    csv_text = api.get("/api/v1/scraper-ops/records/export.csv").text
    jsonl_text = api.get("/api/v1/scraper-ops/records/export.jsonl").text
    assert "partnerships@minimalmacdesk.io" in csv_text
    assert "@minimal_mac_desk" in jsonl_text

    # Push scraped KOL directly into Social Ops `#page-social-radar`
    pushed = api.post(
        "/api/v1/scraper-ops/records/push-to-social",
        json={"record_ids": [rec["id"]]},
    ).json()["data"]
    assert pushed["pushed_count"] == 1

    # Duplicate push should skip cleanly
    pushed_again = api.post(
        "/api/v1/scraper-ops/records/push-to-social",
        json={"record_ids": [rec["id"]]},
    ).json()["data"]
    assert pushed_again["pushed_count"] == 0
    assert pushed_again["skipped_already"] == 1

    signals = api.get("/api/v1/social-ops/signals?sentiment=high_intent").json()["data"]
    assert any(s["author_handle"] == "@minimal_mac_desk" and "partnerships@minimalmacdesk.io" in s["content"] for s in signals)


def test_scraper_pool_rotation_swap_out_and_cooldown_circuit_breaker(api, monkeypatch):
    w1 = api.post("/api/v1/profiles", json={"name": "Scout-A", "social_platform": "reddit"}).json()["data"]
    w2 = api.post("/api/v1/profiles", json={"name": "Scout-B", "social_platform": "reddit"}).json()["data"]

    launched_pids: list[str] = []
    hibernated_pids: list[str] = []

    def _fake_launch(pid: str, actor: str = "local", background: bool = False):
        launched_pids.append(pid)
        with db.session() as conn:
            conn.execute(
                "INSERT INTO sessions(id, profile_id, pid, state, started_at) VALUES (?, ?, 999950, 'running', ?)",
                (f"ss_{len(launched_pids)}", pid, db.now()),
            )
            conn.execute("UPDATE profiles SET status='running' WHERE id=?", (pid,))
        return {"profile_id": pid, "state": "running"}

    def _fake_hibernate(pid: str, *, reason: str = "idle", force: bool = False):
        hibernated_pids.append(pid)
        with db.session() as conn:
            conn.execute("UPDATE sessions SET state='stopped', ended_at=? WHERE profile_id=?", (db.now(), pid))
            conn.execute("UPDATE profiles SET status='ready', hibernated_at=? WHERE id=?", (db.now(), pid))
        return {"hibernated": True}

    current_url = {"val": ""}

    def _fake_navigate(_dir, url: str, **_kw):
        current_url["val"] = url
        return {"url": url, "title": "Thread", "ready_state": "complete"}

    call_counter = {"n": 0}

    def _fake_snapshot(_dir, **_kw):
        call_counter["n"] += 1
        # Simulate Scout-B hitting a 429 rate-limit on its first attempt -> must enter cooldown & rotate back to Scout-A!
        if call_counter["n"] == 2:
            return {
                "url": current_url["val"],
                "title": "429 Too Many Requests",
                "text": "429 Too Many Requests - rate limit exceeded, please wait.",
                "elements": [],
            }
        return {
            "url": current_url["val"],
            "title": "Looking for multi-account social browser | Reddit",
            "text": "Posted by u/saas_founder · 1.2K upvotes\nCurrent tool is too expensive and wish it had lower RAM usage. How much is enterprise pricing?",
            "elements": [],
        }

    monkeypatch.setattr(launcher, "launch", _fake_launch)
    monkeypatch.setattr(memory_governor, "hibernate_profile", _fake_hibernate)
    monkeypatch.setattr(cdp, "navigate", _fake_navigate)
    monkeypatch.setattr(cdp, "scroll", lambda *_a, **_k: {})
    monkeypatch.setattr(cdp, "snapshot", _fake_snapshot)
    monkeypatch.setattr("time.sleep", lambda _s: None)

    job = api.post(
        "/api/v1/scraper-ops/jobs",
        json={
            "name": "Reddit Pain Point Wave",
            "template_key": "social_pain_points",
            "target_urls": [
                "https://www.reddit.com/r/saas/comments/1",
                "https://www.reddit.com/r/saas/comments/2",
                "https://www.reddit.com/r/saas/comments/3",
            ],
            "pool_profile_ids": [w1["id"], w2["id"]],
            "rotate_every_n_urls": 1,
            "scroll_rounds": 1,
            "swap_out_after": True,
        },
    ).json()["data"]

    res = api.post(f"/api/v1/scraper-ops/jobs/{job['id']}/run", json={"async_run": False}).json()["data"]
    assert res["status"] == "completed"
    assert res["captured_count"] == 3
    assert res["progress_done"] == 3
    assert w1["id"] in launched_pids and w2["id"] in launched_pids
    assert len(hibernated_pids) >= 3

    # Now test full pool cooldown pause when every window encounters a verification gate (never bypassing CAPTCHAs!)
    monkeypatch.setattr(
        cdp,
        "snapshot",
        lambda *_a, **_k: {
            "url": "https://example.com/challenge",
            "title": "Security Check",
            "text": "Verify you are human before continuing",
            "elements": [],
        },
    )
    scraper_ops._window_cooldown_until.clear()
    job2 = api.post(
        "/api/v1/scraper-ops/jobs",
        json={
            "name": "Gated Target Test",
            "template_key": "b2b_lead_directory",
            "target_urls": ["https://example.com/directory"],
            "pool_profile_ids": [w1["id"]],
            "scroll_rounds": 0,
        },
    ).json()["data"]
    res2 = api.post(f"/api/v1/scraper-ops/jobs/{job2['id']}/run", json={"async_run": False}).json()["data"]
    assert res2["status"] == "paused_cooldown"
    assert "验证" in res2["cooldown_reason"] or "冷却" in res2["cooldown_reason"]
