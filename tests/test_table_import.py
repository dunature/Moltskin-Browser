"""Comprehensive tests for zero-dependency Excel/CSV/paste batch import & table export."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from moltskin.services.core import cookies as cookie_store, db, main, secret_store, security, table_import


@pytest.fixture
def api(data_dir):
    with TestClient(main.app, headers={"Authorization": f"Bearer {security.get_token()}"}) as client:
        yield client


def test_template_download_xlsx_and_csv_roundtrip(api):
    r_xlsx = api.get("/api/v1/import/table/template?format=xlsx")
    assert r_xlsx.status_code == 200
    assert "spreadsheetml.sheet" in r_xlsx.headers["content-type"]
    rows = table_import.read_xlsx_bytes(r_xlsx.content)
    assert rows[0] == table_import.TEMPLATE_HEADERS
    assert len(rows) == 3  # header + 2 sample rows

    r_csv = api.get("/api/v1/import/table/template?format=csv")
    assert r_csv.status_code == 200
    assert r_csv.content.startswith(b"\xef\xbb\xbf")
    parsed_csv = table_import.parse_delimited_text(table_import.decode_text_bytes(r_csv.content))
    assert parsed_csv[0] == table_import.TEMPLATE_HEADERS
    assert len(parsed_csv) == 3


def test_xlsx_upload_preview_commit_dedup_proxy_vault_and_cookies(api):
    # Pre-seed an existing proxy to verify deduplication & reuse
    existing_px = api.post(
        "/api/v1/proxies",
        json={
            "name": "existing-us",
            "protocol": "socks5",
            "host": "10.20.30.40",
            "port": 10001,
            "username": "u_shared",
            "password": "p_shared",
        },
    ).raise_for_status().json()["data"]

    sample_cookies = json.dumps([
        {"name": "sid", "value": "abc123", "domain": ".example.com", "path": "/", "secure": True}
    ])
    grid = [
        ["窗口名称", "平台", "账号/邮箱", "密码", "2FA", "代理IP", "分组", "所属模块", "起始页", "标签", "备注", "Cookie"],
        [
            "US-Account-01",
            "tiktok",
            "acct01@example.com",
            "SuperSecretPwd1!",
            "JBSWY3DPEHPK3PXP",
            "socks5://u_shared:p_shared@10.20.30.40:10001",
            "美区运营组",
            "社媒运营",
            "https://www.tiktok.com/",
            "主力,美区",
            "首号",
            sample_cookies,
        ],
        [
            "JP-Account-02",
            "Shopee,InternalERP",  # known platform -> social_platform; custom -> preserved in tags
            "acct02@example.com",
            "AnotherPwd2!",
            "",
            "20.30.40.50:8080:jpuser:jppass",
            "美区运营组",
            "跨境电商",
            "https://shopee.jp/",
            "日本",
            "二号",
            "",
        ],
        [
            "JP-Account-03",
            "x",
            "acct03@example.com",
            "ThirdPwd3!",
            "",
            "20.30.40.50:8080:jpuser:jppass",  # same proxy as row 2 -> reused inside same batch
            "美区运营组",
            "",
            "",
            "",
            "",
            "",
        ],
    ]
    xlsx_bytes = table_import.build_xlsx_bytes([("Accounts", grid)])

    # 1) Preview must not write to DB and must never echo plaintext secrets
    prev_resp = api.post(
        "/api/v1/import/table/preview",
        files={"file": ("accounts.xlsx", xlsx_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"reuse_proxy": "true"},
    )
    assert prev_resp.status_code == 200
    raw_preview_text = prev_resp.text
    assert "SuperSecretPwd1!" not in raw_preview_text
    assert "JBSWY3DPEHPK3PXP" not in raw_preview_text
    assert "p_shared" not in raw_preview_text
    assert "jppass" not in raw_preview_text

    prev = prev_resp.json()["data"]
    assert prev["summary"]["total_rows"] == 3
    assert prev["summary"]["valid_rows"] == 3
    assert prev["summary"]["error_rows"] == 0
    assert prev["summary"]["proxies_to_reuse"] == 2  # row 1 hits DB, row 3 hits row 2
    assert prev["summary"]["proxies_to_create"] == 1
    assert prev["summary"]["groups_to_create"] == 1
    assert prev["rows"][0]["cookie_count"] == 1
    assert prev["rows"][0]["has_password"] is True
    assert prev["rows"][0]["has_totp"] is True
    assert api.get("/api/v1/profiles").json()["data"]["items"] == []

    # 2) Commit
    commit_resp = api.post(
        "/api/v1/import/table/commit",
        files={"file": ("accounts.xlsx", xlsx_bytes, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        data={"reuse_proxy": "true", "sync_vault": "true", "randomize_fingerprint": "true"},
    )
    assert commit_resp.status_code == 200
    res = commit_resp.json()["data"]
    assert res["created"] == 3
    assert res["failed_count"] == 0
    assert res["proxies_created"] == 1
    assert res["proxies_reused"] == 2
    assert res["groups_created"] == 1
    assert res["vault_synced"] == 3
    assert res["cookies_imported"] == 1

    # Verify DB integrity, encryption, bindings, cookies & audit log redaction
    with db.session() as conn:
        p1 = conn.execute("SELECT * FROM profiles WHERE name='US-Account-01'").fetchone()
        p2 = conn.execute("SELECT * FROM profiles WHERE name='JP-Account-02'").fetchone()
        p3 = conn.execute("SELECT * FROM profiles WHERE name='JP-Account-03'").fetchone()
        assert p1 is not None and p2 is not None and p3 is not None
        assert p1["proxy_id"] == existing_px["id"]
        assert p2["proxy_id"] == p3["proxy_id"]
        assert p1["group_id"] == p2["group_id"] == p3["group_id"]
        # Encrypted credentials
        assert p1["account_password"] != "SuperSecretPwd1!"
        assert secret_store.decrypt(p1["account_password"]) == "SuperSecretPwd1!"
        assert secret_store.decrypt(p1["totp_secret"]) == "JBSWY3DPEHPK3PXP"
        # Known platform normalized; custom platform gracefully kept in tags
        assert p2["social_platform"] == "shopee"
        assert "InternalERP" in json.loads(p2["tags"])
        # Vault synced
        vault_count = conn.execute("SELECT COUNT(*) FROM vault_items").fetchone()[0]
        assert vault_count == 3
        # Logs contain no plaintext secrets
        logs_blob = json.dumps([dict(r) for r in conn.execute("SELECT * FROM logs").fetchall()], ensure_ascii=False)
        assert "SuperSecretPwd1!" not in logs_blob
        assert "JBSWY3DPEHPK3PXP" not in logs_blob
        assert "jppass" not in logs_blob

    # Cookie actually persisted to profile storage
    stored_cookies = cookie_store.read_cookies(p1["user_data_dir"], engine="chromium")
    assert any(c["name"] == "sid" and c["value"] == "abc123" for c in stored_cookies)


def test_gbk_csv_split_5col_proxy_and_validation_errors(api):
    csv_text = (
        "窗口名称,账号,密码,2FA,代理协议,代理主机,代理端口,代理账号,代理密码,备注\r\n"
        "华东店铺-01,shop01@demo.cn,Pass#1,,http,198.51.100.11,8888,pxu1,pxp1,正常行\r\n"
        "异常端口行,bad@demo.cn,Pass#2,,http,198.51.100.12,99999,pxu2,pxp2,端口超限\r\n"
        "异常2FA行,bad2@demo.cn,Pass#3,NOT-VALID-BASE32!!!,socks5,198.51.100.13,1080,,,密钥错误\r\n"
    )
    gbk_bytes = csv_text.encode("gb18030")

    prev = api.post(
        "/api/v1/import/table/preview",
        files={"file": ("stores.csv", gbk_bytes, "text/csv")},
    ).raise_for_status().json()["data"]
    assert prev["summary"]["total_rows"] == 3
    assert prev["summary"]["valid_rows"] == 1
    assert prev["summary"]["error_rows"] == 2
    assert prev["rows"][0]["name"] == "华东店铺-01"
    assert prev["rows"][0]["proxy_summary"] == "http://pxu1@198.51.100.11:8888"

    res = api.post(
        "/api/v1/import/table/commit",
        files={"file": ("stores.csv", gbk_bytes, "text/csv")},
    ).raise_for_status().json()["data"]
    assert res["created"] == 1
    assert res["failed_count"] == 2


def test_headerless_excel_paste_custom_mapping_and_excluded_rows(api):
    tsv = (
        "alpha\ta1@test.com\tpwdA\tsocks5://198.51.100.21:1080\n"
        "beta\tb2@test.com\tpwdB\tsocks5://198.51.100.22:1080\n"
    )
    prev = api.post(
        "/api/v1/import/table/preview",
        json={"pasted_text": tsv},
    ).raise_for_status().json()["data"]
    assert prev["had_header"] is False
    assert prev["summary"]["valid_rows"] == 2
    # Override mapping explicitly and exclude row 2
    mapping = {"name": 0, "account_username": 1, "account_password": 2, "proxy": 3}
    res = api.post(
        "/api/v1/import/table/commit",
        json={"pasted_text": tsv, "mapping": mapping, "excluded_rows": [2]},
    ).raise_for_status().json()["data"]
    assert res["created"] == 1
    assert res["skipped"] == 1
    items = api.get("/api/v1/profiles").json()["data"]["items"]
    assert [p["name"] for p in items] == ["alpha"]


def test_table_export_redaction_secrets_subset_and_formula_neutralization(api):
    px = api.post(
        "/api/v1/proxies",
        json={"name": "px1", "protocol": "socks5", "host": "198.51.100.55", "port": 1080, "username": "u1", "password": "MyProxyPassword!"},
    ).raise_for_status().json()["data"]
    p1 = api.post(
        "/api/v1/profiles",
        json={
            "name": "=HYPERLINK(\"http://evil.invalid\")",
            "account_username": "alice@example.com",
            "account_password": "MyAccountPassword!",
            "totp_secret": "JBSWY3DPEHPK3PXP",
            "proxy_id": px["id"],
            "remark": "+1+2",
        },
    ).raise_for_status().json()["data"]
    api.post("/api/v1/profiles", json={"name": "second-window"}).raise_for_status()

    # Default export redacts secrets and neutralizes formula injection
    r_safe = api.get("/api/v1/export/table?format=xlsx")
    assert r_safe.status_code == 200
    rows_safe = table_import.read_xlsx_bytes(r_safe.content)
    flat_safe = "\n".join("\t".join(r) for r in rows_safe)
    assert "MyAccountPassword!" not in flat_safe
    assert "MyProxyPassword!" not in flat_safe
    assert "JBSWY3DPEHPK3PXP" not in flat_safe
    # Formula prefix neutralized with leading single quote
    evil_row = next(r for r in rows_safe[1:] if "HYPERLINK" in r[0])
    assert evil_row[0].startswith("'=HYPERLINK")
    assert evil_row[-1].startswith("'+1+2")

    # Secret-included subset CSV export
    r_sec = api.get(f"/api/v1/export/table?format=csv&include_secrets=true&ids={p1['id']}")
    assert r_sec.status_code == 200
    rows_sec = table_import.parse_delimited_text(table_import.decode_text_bytes(r_sec.content))
    assert len(rows_sec) == 2  # header + 1 selected profile
    row_text = "\t".join(rows_sec[1])
    assert "MyAccountPassword!" in row_text
    assert "MyProxyPassword!" in row_text
    assert "JBSWY3DPEHPK3PXP" in row_text


def test_security_guards_xxe_auth_and_scoped_tokens(api):
    # XXE / DOCTYPE inside .xlsx must be rejected with 422
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(
            "xl/worksheets/sheet1.xml",
            '<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><worksheet/>',
        )
    r_xxe = api.post(
        "/api/v1/import/table/preview",
        files={"file": ("evil.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert r_xxe.status_code == 422

    # Unauthenticated calls denied
    denied = {"Authorization": "Bearer wrong-token"}
    assert api.get("/api/v1/import/table/template", headers=denied).status_code == 401
    assert api.post("/api/v1/import/table/preview", json={"pasted_text": "a,b"}, headers=denied).status_code == 401
    assert api.post("/api/v1/import/table/commit", json={"pasted_text": "a,b"}, headers=denied).status_code == 401
    assert api.get("/api/v1/export/table", headers=denied).status_code == 401

    # Read-only scoped token may fetch blank template, but cannot import or export data
    ro = security.create_scoped_token(name="readonly-bot", scopes=["read-only"])
    ro_hdr = {"Authorization": f"Bearer {ro['token']}"}
    assert api.get("/api/v1/import/table/template", headers=ro_hdr).status_code == 200
    assert api.post("/api/v1/import/table/preview", json={"pasted_text": "a,b"}, headers=ro_hdr).status_code == 403
    assert api.post("/api/v1/import/table/commit", json={"pasted_text": "a,b"}, headers=ro_hdr).status_code == 403
    assert api.get("/api/v1/export/table", headers=ro_hdr).status_code == 403


def test_table_import_ui_markup_rendered(api):
    import re
    from moltskin.services.core.web_templates import render_index_html

    html = render_index_html(Path(__file__).resolve().parents[1] / "web")
    assert 'id="tableImportBtn"' in html
    assert 'id="tableImportMask"' in html
    assert 'id="tableExportMask"' in html
    assert '/js/table-import.js' in html
    # Ensure every local /js/*.js script referenced by index.html is actually served (200)
    for src in re.findall(r'<script\s+src="(/js/[^"]+\.js)"', html):
        resp = api.get(src)
        assert resp.status_code == 200, f"Referenced script {src} returned {resp.status_code}"


def test_bitbrowser_and_adspower_json_and_base64_cookie_migration(api):
    import base64

    # 1. BitBrowser JSON export envelope with browserFingerPrint, noproxy, and Chrome 130+ cookies (sameSite: null, partitionKey: {})
    bit_cookies = [
        {
            "name": "auth_token",
            "value": "tok_bit_01",
            "domain": ".x.com",
            "path": "/",
            "secure": True,
            "httpOnly": True,
            "sameSite": None,
            "partitionKey": None,
            "expirationDate": 1999999999,
        }
    ]
    bit_payload = {
        "success": True,
        "data": {
            "list": [
                {
                    "name": "Bit-US-01",
                    "groupName": "比特迁移组",
                    "proxyMethod": 2,
                    "proxyType": "socks5",
                    "host": "45.67.89.10",
                    "port": 10808,
                    "proxyUserName": "bitu",
                    "proxyPassword": "BitSecretProxyPassword!",
                    "userName": "bit_acct@example.com",
                    "password": "BitSecretAccountPassword!",
                    "faSecretKey": "JBSWY3DPEHPK3PXP",
                    "remark": "主力美区号",
                    "url": "https://x.com/home",
                    "cookie": bit_cookies,
                    "browserFingerPrint": {
                        "ostype": "Win32",
                        "userAgent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36",
                    },
                },
                {
                    "name": "Bit-Direct-02",
                    "groupName": "比特迁移组",
                    "proxyMethod": 2,
                    "proxyType": "noproxy",
                    "host": "",
                    "port": 0,
                    "remark": "直连窗口",
                    "browserFingerPrint": {"ostype": "MacIntel"},
                },
            ]
        },
    }
    bit_bytes = json.dumps(bit_payload, ensure_ascii=False).encode("utf-8")

    prev = api.post(
        "/api/v1/import/table/preview",
        files={"file": ("bitbrowser-export.json", bit_bytes, "application/json")},
    ).raise_for_status()
    assert "BitSecretProxyPassword!" not in prev.text
    assert "BitSecretAccountPassword!" not in prev.text
    prev_data = prev.json()["data"]
    assert prev_data["detected_source"]["id"] == "bitbrowser"
    assert prev_data["summary"]["total_rows"] == 2
    assert prev_data["summary"]["valid_rows"] == 2
    assert prev_data["summary"]["error_rows"] == 0
    assert prev_data["summary"]["cookies_rows"] == 1
    assert prev_data["summary"]["proxies_to_create"] == 1
    assert prev_data["rows"][0]["cookie_count"] == 1
    assert prev_data["rows"][0]["os_family"] == "windows"
    assert prev_data["rows"][1]["proxy_summary"] == ""
    assert prev_data["rows"][1]["os_family"] == "macos"

    commit_res = api.post(
        "/api/v1/import/table/commit",
        files={"file": ("bitbrowser-export.json", bit_bytes, "application/json")},
    ).raise_for_status().json()["data"]
    assert commit_res["created"] == 2
    assert commit_res["cookies_imported"] == 1
    assert commit_res["proxies_created"] == 1

    # Verify cookies & UA & OS persisted cleanly on disk
    p1_id = commit_res["created_profiles"][0]["id"]
    with db.session() as conn:
        p1 = conn.execute("SELECT * FROM profiles WHERE id=?", (p1_id,)).fetchone()
    assert "Chrome/135.0.0.0" in p1["chromium_user_agent"]
    assert p1["chromium_platform"].startswith("windows:")
    loaded_cookies = cookie_store.read_cookies(Path(p1["user_data_dir"]), engine="chromium")
    assert any(c["name"] == "auth_token" and c["value"] == "tok_bit_01" for c in loaded_cookies)

    # 2. AdsPower JSON paste with base64-encoded cookie + nested user_proxy_config
    ads_cookie_b64 = base64.b64encode(
        json.dumps([{"name": "sessionid", "value": "ads_val_99", "domain": ".tiktok.com", "path": "/"}]).encode("utf-8")
    ).decode("ascii")
    ads_payload = {
        "code": 0,
        "data": {
            "list": [
                {
                    "acc_id": "k99881",
                    "name": "Ads-TK-01",
                    "group_name": "AdsPower迁移组",
                    "domain_name": "tiktok.com",
                    "username": "ads_user",
                    "password": "AdsPassword#1",
                    "fakey": "JBSWY3DPEHPK3PXP",
                    "cookie": ads_cookie_b64,
                    "user_proxy_config": {
                        "proxy_soft": "other",
                        "proxy_type": "http",
                        "proxy_host": "88.77.66.55",
                        "proxy_port": "8000",
                        "proxy_user": "adsu",
                        "proxy_password": "AdsProxyPass!",
                    },
                }
            ]
        },
    }
    ads_prev = api.post(
        "/api/v1/import/table/preview",
        json={"pasted_text": json.dumps(ads_payload, ensure_ascii=False)},
    ).raise_for_status().json()["data"]
    assert ads_prev["detected_source"]["id"] == "adspower"
    assert ads_prev["summary"]["valid_rows"] == 1
    assert ads_prev["summary"]["cookies_rows"] == 1
    assert ads_prev["rows"][0]["cookie_count"] == 1
    assert ads_prev["rows"][0]["proxy_summary"] == "http://adsu@88.77.66.55:8000"
    assert ads_prev["rows"][0]["startup_urls"] == ["https://tiktok.com"]

    ads_commit = api.post(
        "/api/v1/import/table/commit",
        json={"pasted_text": json.dumps(ads_payload, ensure_ascii=False)},
    ).raise_for_status().json()["data"]
    assert ads_commit["created"] == 1
    assert ads_commit["cookies_imported"] == 1
    p_ads_id = ads_commit["created_profiles"][0]["id"]
    with db.session() as conn:
        p_ads = conn.execute("SELECT user_data_dir FROM profiles WHERE id=?", (p_ads_id,)).fetchone()
    ads_loaded = cookie_store.read_cookies(Path(p_ads["user_data_dir"]), engine="chromium")
    assert any(c["name"] == "sessionid" and c["value"] == "ads_val_99" for c in ads_loaded)
