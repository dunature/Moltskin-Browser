"""Tests for the Fernet-encrypted Password Vault API and storage."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from moltskin.services.core import db, main
from moltskin.services.core.security import get_token


@pytest.fixture
def api(data_dir):
    db.init_db()
    with TestClient(
        main.app,
        headers={"Authorization": f"Bearer {get_token()}"},
        raise_server_exceptions=True,
    ) as client:
        yield client


def test_vault_crud_encryption_totp_and_profile_import(api):
    # 1. Generate strong password
    gen = api.get("/api/v1/vault/generate-password")
    assert gen.status_code == 200
    pw = gen.json()["data"]["password"]
    assert len(pw) >= 18

    # 2. Create encrypted vault item with TOTP
    secret_pw = "SuperSecret#Vault2026!"
    totp_b32 = "JBSWY3DPEHPK3PXP"
    created = api.post(
        "/api/v1/vault",
        json={
            "title": "TikTok US Store",
            "platform": "TikTok",
            "site_url": "https://www.tiktok.com/login",
            "username": "shop@example.com",
            "password": secret_pw,
            "totp_secret": totp_b32,
            "notes": "primary store",
        },
    )
    assert created.status_code == 201, created.text
    item = created.json()["data"]
    vid = item["id"]
    assert item["has_password"] is True
    assert item["has_totp"] is True
    assert len(item["totp_code"]) == 6
    assert item["totp_code"].isdigit()
    assert "password" not in item
    assert "totp_secret" not in item

    # 3. Verify SQLite stores Fernet ciphertext (never plaintext)
    with db.session() as conn:
        raw = conn.execute("SELECT password_enc, totp_secret_enc FROM vault_items WHERE id = ?", (vid,)).fetchone()
    assert raw["password_enc"] and secret_pw not in raw["password_enc"]
    assert raw["totp_secret_enc"] and totp_b32 not in raw["totp_secret_enc"]

    # 4. List & search never expose plaintext password
    listed = api.get("/api/v1/vault?q=TikTok")
    assert listed.status_code == 200
    items = listed.json()["data"]
    assert len(items) == 1
    assert "password" not in items[0]

    # 5. Reveal decrypts password accurately
    rev = api.post(f"/api/v1/vault/{vid}/reveal")
    assert rev.status_code == 200
    assert rev.json()["data"]["password"] == secret_pw
    assert len(rev.json()["data"]["totp_code"]) == 6

    # 6. Update title without overwriting password
    upd = api.patch(f"/api/v1/vault/{vid}", json={"title": "TikTok US Main"})
    assert upd.status_code == 200
    assert upd.json()["data"]["title"] == "TikTok US Main"
    assert api.post(f"/api/v1/vault/{vid}/reveal").json()["data"]["password"] == secret_pw

    # 7. Import from profiles & deduplicate
    p_resp = api.post(
        "/api/v1/profiles",
        json={
            "name": "Import Source",
            "engine": "chromium",
            "social_platform": "x",
            "account_username": "@builder_x",
            "account_password": "ProfilePassword!99",
        },
    )
    assert p_resp.status_code == 201
    imp1 = api.post("/api/v1/vault/import-from-profiles").json()["data"]
    assert imp1["imported"] == 1
    imp2 = api.post("/api/v1/vault/import-from-profiles").json()["data"]
    assert imp2["imported"] == 0
    assert imp2["skipped"] >= 1

    # 8. Delete works
    assert api.delete(f"/api/v1/vault/{vid}").status_code == 200
    assert api.post(f"/api/v1/vault/{vid}/reveal").status_code == 404
