"""Regression tests for P0/P1 security hardening (font traversal, backup secrets, updater fail-closed, kernel uninstall)."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
import pytest

from moltskin.services.core import backup, config, db, kernel_manager, main, secret_store, updater, vault


def test_fonts_route_blocks_traversal_and_windows_paths(data_dir):
    db.init_db()
    client = TestClient(main.app)

    for bad in (
        "../index.html",
        "..%2Findex.html",
        "..\\index.html",
        "..%5Cindex.html",
        "C:\\Windows\\win.ini",
        "C:%5CWindows%5Cwin.ini",
        "evil.txt",
        "sub/inter-400.woff2",
    ):
        resp = client.get(f"/fonts/{bad}")
        assert resp.status_code in (400, 404), f"Expected 400/404 for {bad!r}, got {resp.status_code}"

    ok = client.get("/fonts/inter-400.woff2")
    assert ok.status_code == 200


def test_backup_same_machine_os_key_backend_and_passphrase_cross_machine_all_secrets(data_dir, monkeypatch):
    db.init_db()
    key_a = Fernet.generate_key()
    key_b = Fernet.generate_key()
    active_key = {"k": key_a}

    # Simulate OS-backed Keychain/DPAPI (no plaintext proxy.key on disk!)
    monkeypatch.setattr(secret_store, "_master_key", lambda: active_key["k"])
    monkeypatch.setattr(backup, "_master_key", lambda: active_key["k"])
    assert not secret_store.key_path().exists()

    now = db.now()
    with db.session() as conn:
        vault._ensure_table(conn)
        conn.execute(
            "INSERT INTO proxies(id, name, protocol, host, port, username, password, status, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 'ok', ?, ?)",
            ("px_1", "US Res", "socks5", "1.2.3.4", 10001, "u1", secret_store.encrypt("proxy_sec_1"), now, now),
        )
        conn.execute(
            "INSERT INTO profiles(id, name, engine, user_data_dir, account_password, totp_secret, created_at, updated_at) "
            "VALUES (?, ?, 'chromium', 'pf_1', ?, ?, ?, ?)",
            (
                "pf_1",
                "Win 1",
                secret_store.encrypt("acct_pw_1"),
                secret_store.encrypt("JBSWY3DPEHPK3PXP"),
                now,
                now,
            ),
        )
        conn.execute(
            "INSERT INTO vault_items(id, title, platform, site_url, username, password_enc, totp_secret_enc, profile_id, notes, created_at, updated_at) "
            "VALUES (?, 'X Vault', 'x', 'https://x.com', '@u', ?, ?, 'pf_1', '', ?, ?)",
            ("v_1", secret_store.encrypt("vault_pw_1"), secret_store.encrypt("JBSWY3DPEHPK3PXQ"), now, now),
        )
        conn.execute(
            "INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)",
            ("sms_otp_gateway", json.dumps({"mode": "http_api", "api_token_enc": secret_store.encrypt("sms_tok_9")})),
        )
        conn.execute(
            "INSERT INTO trashed_profiles(id, name, engine, profile_json, sessions_json, extensions_json, trashed_at, purge_started) "
            "VALUES (?, 'Old Win', 'chromium', ?, '[]', '[]', ?, 0)",
            ("pf_old", json.dumps({"id": "pf_old", "name": "Old Win", "engine": "chromium", "account_password": secret_store.encrypt("trash_pw_1")}), now),
        )

    # 1. Same-machine backup WITHOUT proxy.key file on disk MUST restore cleanly under same OS key
    same_path = backup.create(include_profiles=False)
    same_bytes = same_path.read_bytes()
    res_same = backup.restore(same_bytes)
    assert res_same["manifest"]["app"] == "moltskin"

    # 2. Same-machine backup WITHOUT proxy.key MUST fail closed on a DIFFERENT machine key
    active_key["k"] = key_b
    with pytest.raises(ValueError, match="无法使用本机密钥解密"):
        backup.restore(same_bytes)

    # 3. Passphrase-protected portable backup MUST migrate ALL secret tables to key_b
    active_key["k"] = key_a
    port_path = backup.create(include_profiles=False, passphrase="StrongBackupPass!2026")
    port_bytes = port_path.read_bytes()

    active_key["k"] = key_b
    with pytest.raises(ValueError, match="备份口令"):
        backup.restore(port_bytes)
    with pytest.raises(ValueError, match="口令错误"):
        backup.restore(port_bytes, passphrase="wrong-password")

    backup.restore(port_bytes, passphrase="StrongBackupPass!2026")

    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        px_pw = conn.execute("SELECT password FROM proxies WHERE id='px_1'").fetchone()["password"]
        pf = conn.execute("SELECT account_password, totp_secret FROM profiles WHERE id='pf_1'").fetchone()
        vi = conn.execute("SELECT password_enc, totp_secret_enc FROM vault_items WHERE id='v_1'").fetchone()
        sms_cfg = json.loads(conn.execute("SELECT value FROM settings WHERE key='sms_otp_gateway'").fetchone()["value"])
        tr = json.loads(conn.execute("SELECT profile_json FROM trashed_profiles WHERE id='pf_old'").fetchone()["profile_json"])

    assert secret_store.decrypt(px_pw, key_b) == "proxy_sec_1"
    assert secret_store.decrypt(pf["account_password"], key_b) == "acct_pw_1"
    assert secret_store.decrypt(pf["totp_secret"], key_b) == "JBSWY3DPEHPK3PXP"
    assert secret_store.decrypt(vi["password_enc"], key_b) == "vault_pw_1"
    assert secret_store.decrypt(vi["totp_secret_enc"], key_b) == "JBSWY3DPEHPK3PXQ"
    assert secret_store.decrypt(sms_cfg["api_token_enc"], key_b) == "sms_tok_9"
    assert secret_store.decrypt(tr["account_password"], key_b) == "trash_pw_1"


def test_update_fails_closed_without_digest_and_parses_sha256sums(data_dir, monkeypatch):
    # 1. Multi-line SHA256SUMS.txt asset selection & exact filename digest matching
    assets = [
        {"name": "Moltskin-1.0.1-Setup-x64.exe", "browser_download_url": "https://ex/setup.exe", "size": 100},
        {"name": "Moltskin-1.0.1-Windows-x64.zip", "browser_download_url": "https://ex/win.zip", "size": 200},
        {"name": "SHA256SUMS.txt", "browser_download_url": "https://ex/SHA256SUMS.txt", "size": 194},
    ]
    chosen, sha_asset = updater._pick_platform_asset(assets, sys_platform="win32", machine="amd64")
    assert chosen is not None and chosen["name"] == "Moltskin-1.0.1-Setup-x64.exe"
    assert sha_asset is not None and sha_asset["name"] == "SHA256SUMS.txt"

    digest_exe = "a" * 64
    digest_zip = "b" * 64
    sums_text = f"{digest_exe}  Moltskin-1.0.1-Setup-x64.exe\n{digest_zip} *Moltskin-1.0.1-Windows-x64.zip\n"
    assert updater._parse_expected_sha256(sums_text, "Moltskin-1.0.1-Setup-x64.exe") == digest_exe
    assert updater._parse_expected_sha256(sums_text, "Moltskin-1.0.1-Windows-x64.zip") == digest_zip
    assert updater._parse_expected_sha256(sums_text, "Moltskin-1.0.1-other.exe") == ""

    # 2. Fail-closed when sha256_url is missing: must NEVER open installer
    opened: list[str] = []
    monkeypatch.setattr(updater.subprocess, "Popen", lambda *a, **kw: opened.append("popen"))
    mgr = updater.UpdateManager()
    mgr._run_download_and_apply(
        {
            "latest_version": "99.0.0",
            "asset_name": "Moltskin-99.0.0-Setup-x64.exe",
            "asset_size": 12,
            "download_url": "https://example.com/setup.exe",
            "sha256_url": "",
        }
    )
    assert mgr.current_info()["job"]["state"] == "error"
    assert "SHA-256" in mgr.current_info()["job"]["error"]
    assert opened == []


def test_kernel_uninstall_fails_closed_on_db_error(data_dir, monkeypatch):
    def boom():
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(kernel_manager.db, "session", boom)
    monkeypatch.setattr(kernel_manager.chromium_native, "build_catalog", lambda: ([], "159.0.8154.59", None))
    with pytest.raises(kernel_manager.KernelError, match="无法确认内核占用状态"):
        kernel_manager.uninstall_kernel("158.0.8127.88")
