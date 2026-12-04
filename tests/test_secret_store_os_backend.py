"""Tests for OS-backed master key protection (macOS Keychain & Windows DPAPI) in secret_store."""

from __future__ import annotations

import base64
import sys

from cryptography.fernet import Fernet

from moltskin.services.core import config, secret_store


def test_file_backend_round_trip_and_backward_compat(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setenv("MOLTSKIN_KEY_BACKEND", "file")

    ct = secret_store.encrypt("s3cr3t-proxy-pass")
    assert secret_store.is_encrypted(ct)
    assert secret_store.decrypt(ct) == "s3cr3t-proxy-pass"
    assert secret_store.key_storage_mode() == "file-0600"
    assert (tmp_path / secret_store.KEY_NAME).is_file()


def test_macos_keychain_backend_does_not_write_raw_key_to_data_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setenv("MOLTSKIN_KEY_BACKEND", "os")
    monkeypatch.setattr(sys, "platform", "darwin")

    store: dict[str, bytes] = {}

    def fake_write(account: str, key: bytes) -> bool:
        store[account] = key
        return True

    def fake_read(account: str) -> bytes | None:
        return store.get(account)

    monkeypatch.setattr(secret_store, "_macos_keychain_write", fake_write)
    monkeypatch.setattr(secret_store, "_macos_keychain_read", fake_read)

    ct = secret_store.encrypt("keychain-protected-secret")
    assert secret_store.decrypt(ct) == "keychain-protected-secret"
    assert secret_store.key_storage_mode() == "macos-keychain"
    assert not (tmp_path / secret_store.KEY_NAME).exists()
    ref_text = (tmp_path / secret_store.KEYCHAIN_REF_NAME).read_text(encoding="ascii")
    assert ref_text.startswith("keychain:moltskin-")
    assert store and next(iter(store.values())).decode("ascii") not in ref_text


def test_windows_dpapi_backend_stores_protected_blob(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setenv("MOLTSKIN_KEY_BACKEND", "os")
    monkeypatch.setattr(sys, "platform", "win32")

    monkeypatch.setattr(secret_store, "_win_dpapi_protect", lambda b: b"DPAPI_HDR:" + b[::-1])
    monkeypatch.setattr(
        secret_store,
        "_win_dpapi_unprotect",
        lambda b: b[len(b"DPAPI_HDR:"):][::-1] if b.startswith(b"DPAPI_HDR:") else None,
    )

    ct = secret_store.encrypt("dpapi-protected-secret")
    assert secret_store.decrypt(ct) == "dpapi-protected-secret"
    assert secret_store.key_storage_mode() == "windows-dpapi"
    assert not (tmp_path / secret_store.KEY_NAME).exists()
    raw_blob = (tmp_path / secret_store.DPAPI_NAME).read_text(encoding="ascii").strip()
    assert raw_blob.startswith(secret_store.DPAPI_PREFIX)
    decoded = base64.b64decode(raw_blob[len(secret_store.DPAPI_PREFIX):])
    assert decoded.startswith(b"DPAPI_HDR:")


def test_legacy_plaintext_key_still_preferred_even_when_os_mode_available(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setenv("MOLTSKIN_KEY_BACKEND", "auto")
    legacy_key = Fernet.generate_key()
    (tmp_path / secret_store.KEY_NAME).write_bytes(legacy_key)

    ct = secret_store.encrypt("legacy-value")
    assert secret_store.decrypt(ct, key=legacy_key) == "legacy-value"
    assert secret_store.key_storage_mode() == "file-0600"
