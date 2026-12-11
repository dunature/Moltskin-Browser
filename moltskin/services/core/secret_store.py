"""Encrypt proxy passwords, vault secrets, and 2FA seeds at rest.

Supports OS-backed master key protection while preserving 100% backward
compatibility with existing ``data/proxy.key`` installations:

- macOS: stores newly generated master keys in macOS Keychain via ``security``
  and writes only a non-secret ``proxy.key.ref`` pointer inside ``DATA_DIR``.
- Windows: protects newly generated master keys with Win32 DPAPI
  (``CryptProtectData`` / ``CryptUnprotectData``, current-user scope) inside
  ``proxy.key.dpapi`` so copying ``DATA_DIR`` to another host cannot decrypt it.
- Linux / headless / CI / ``MOLTSKIN_KEY_BACKEND=file``: falls back cleanly to
  ``data/proxy.key`` with POSIX mode ``0600``.
"""

from __future__ import annotations

import base64
import ctypes
from ctypes import wintypes
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys

from cryptography.fernet import Fernet, InvalidToken

from . import config

PREFIX = "enc:v1:"
KEY_NAME = "proxy.key"
KEYCHAIN_REF_NAME = "proxy.key.ref"
DPAPI_NAME = "proxy.key.dpapi"
LIBSECRET_REF_NAME = "proxy.key.libsecret"
KEYCHAIN_SERVICE = "org.moltskin.master-key"
DPAPI_PREFIX = "dpapi:v1:"


def key_path() -> Path:
    return config.DATA_DIR / KEY_NAME


def keychain_ref_path() -> Path:
    return config.DATA_DIR / KEYCHAIN_REF_NAME


def dpapi_key_path() -> Path:
    return config.DATA_DIR / DPAPI_NAME


def libsecret_ref_path() -> Path:
    return config.DATA_DIR / LIBSECRET_REF_NAME


def _backend_preference() -> str:
    return os.environ.get("MOLTSKIN_KEY_BACKEND", "auto").strip().lower()


def _keychain_account_for(data_dir: Path) -> str:
    digest = hashlib.sha256(str(data_dir.resolve()).encode("utf-8")).hexdigest()[:16]
    return f"moltskin-{digest}"


def _is_temp_dir(path: Path) -> bool:
    s = str(path.resolve()).lower()
    return any(tok in s for tok in ("/tmp/", "/var/folders/", "\\temp\\", "pytest"))


def _macos_keychain_read(account: str) -> bytes | None:
    if sys.platform != "darwin":
        return None
    proc = subprocess.run(
        ["security", "find-generic-password", "-s", KEYCHAIN_SERVICE, "-a", account, "-w"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return None
    raw = proc.stdout.strip().encode("ascii")
    return raw or None


def _macos_keychain_write(account: str, key: bytes) -> bool:
    if sys.platform != "darwin":
        return False
    secret_str = key.decode("ascii")
    if any(ch in account for ch in ('"', "\\", "\r", "\n")) or any(
        ch in secret_str for ch in ('"', "\\", "\r", "\n")
    ):
        return False
    # Pass the secret through `security -i` stdin so it never appears in process argv (`ps`).
    cmd_line = (
        f'add-generic-password -U -s "{KEYCHAIN_SERVICE}" '
        f'-a "{account}" -w "{secret_str}"\n'
    )
    proc = subprocess.run(
        ["security", "-i"],
        input=cmd_line,
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode == 0


class _DataBlob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _win_dpapi_protect(plaintext: bytes) -> bytes | None:
    if sys.platform != "win32":
        return None
    try:
        crypt32 = ctypes.windll.crypt32
        kernel32 = ctypes.windll.kernel32
        buf = ctypes.create_string_buffer(plaintext)
        in_blob = _DataBlob(len(plaintext), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
        out_blob = _DataBlob()
        # CRYPTPROTECT_UI_FORBIDDEN = 0x1
        if not crypt32.CryptProtectData(
            ctypes.byref(in_blob), None, None, None, None, 0x1, ctypes.byref(out_blob)
        ):
            return None
        try:
            return ctypes.string_at(out_blob.pbData, out_blob.cbData)
        finally:
            kernel32.LocalFree(out_blob.pbData)
    except (AttributeError, OSError):
        return None


def _win_dpapi_unprotect(ciphertext: bytes) -> bytes | None:
    if sys.platform != "win32":
        return None
    try:
        crypt32 = ctypes.windll.crypt32
        kernel32 = ctypes.windll.kernel32
        buf = ctypes.create_string_buffer(ciphertext)
        in_blob = _DataBlob(len(ciphertext), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
        out_blob = _DataBlob()
        if not crypt32.CryptUnprotectData(
            ctypes.byref(in_blob), None, None, None, None, 0x1, ctypes.byref(out_blob)
        ):
            return None
        try:
            return ctypes.string_at(out_blob.pbData, out_blob.cbData)
        finally:
            kernel32.LocalFree(out_blob.pbData)
    except (AttributeError, OSError):
        return None


def _linux_libsecret_read(account: str) -> bytes | None:
    if not sys.platform.startswith("linux") or not shutil.which("secret-tool"):
        return None
    proc = subprocess.run(
        ["secret-tool", "lookup", "service", KEYCHAIN_SERVICE, "account", account],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    if proc.returncode != 0:
        return None
    raw = proc.stdout.strip().encode("ascii")
    return raw or None


def _linux_libsecret_write(account: str, key: bytes) -> bool:
    if not sys.platform.startswith("linux") or not shutil.which("secret-tool"):
        return False
    proc = subprocess.run(
        ["secret-tool", "store", "--label", "Moltskin Master Key", "service", KEYCHAIN_SERVICE, "account", account],
        input=key.decode("ascii"),
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    return proc.returncode == 0


def key_storage_mode() -> str:
    """Report which key protection backend is currently backing ``DATA_DIR``."""
    if keychain_ref_path().is_file():
        return "macos-keychain"
    if dpapi_key_path().is_file():
        return "windows-dpapi"
    if libsecret_ref_path().is_file():
        return "linux-libsecret"
    return "file-0600"


def _persist_master_key(key: bytes, *, prefer_existing_backend: bool = False) -> str:
    """Persist ``key`` to the active OS keyring or 0600 file backend and return backend name."""
    pref = _backend_preference()
    plain_path = key_path()
    ref_path = keychain_ref_path()
    dpapi_path = dpapi_key_path()
    ls_path = libsecret_ref_path()

    allow_os = pref in {"os", "keychain", "dpapi", "libsecret"} or (
        pref == "auto" and not _is_temp_dir(config.DATA_DIR)
    )
    if prefer_existing_backend:
        if ref_path.is_file() and sys.platform == "darwin":
            account = ref_path.read_text(encoding="ascii").strip().removeprefix("keychain:") or _keychain_account_for(config.DATA_DIR)
            if _macos_keychain_write(account, key):
                return "macos-keychain"
        if dpapi_path.is_file() and sys.platform == "win32":
            protected = _win_dpapi_protect(key)
            if protected is not None:
                dpapi_path.write_text(DPAPI_PREFIX + base64.b64encode(protected).decode("ascii") + "\n", encoding="ascii")
                return "windows-dpapi"
        if ls_path.is_file() and sys.platform.startswith("linux"):
            account = ls_path.read_text(encoding="ascii").strip().removeprefix("libsecret:") or _keychain_account_for(config.DATA_DIR)
            if _linux_libsecret_write(account, key):
                return "linux-libsecret"

    if allow_os and sys.platform == "darwin":
        account = _keychain_account_for(config.DATA_DIR)
        if _macos_keychain_write(account, key):
            ref_path.write_text(f"keychain:{account}\n", encoding="ascii")
            try:
                ref_path.chmod(0o600)
            except OSError:
                pass
            return "macos-keychain"

    if allow_os and sys.platform == "win32":
        protected = _win_dpapi_protect(key)
        if protected is not None:
            dpapi_path.write_text(DPAPI_PREFIX + base64.b64encode(protected).decode("ascii") + "\n", encoding="ascii")
            return "windows-dpapi"

    if allow_os and sys.platform.startswith("linux"):
        account = _keychain_account_for(config.DATA_DIR)
        if _linux_libsecret_write(account, key):
            ls_path.write_text(f"libsecret:{account}\n", encoding="ascii")
            try:
                ls_path.chmod(0o600)
            except OSError:
                pass
            return "linux-libsecret"

    plain_path.write_bytes(key)
    try:
        plain_path.chmod(0o600)
    except OSError:
        pass
    return "file-0600"


def _master_key() -> bytes:
    config.ensure_dirs()
    pref = _backend_preference()
    plain_path = key_path()
    ref_path = keychain_ref_path()
    dpapi_path = dpapi_key_path()
    ls_path = libsecret_ref_path()

    # 1. Existing OS-backed Keychain reference (macOS)
    if ref_path.is_file() and pref != "file":
        ref_text = ref_path.read_text(encoding="ascii").strip()
        account = ref_text.removeprefix("keychain:") or _keychain_account_for(config.DATA_DIR)
        loaded = _macos_keychain_read(account)
        if loaded:
            return loaded

    # 2. Existing OS-backed DPAPI blob (Windows)
    if dpapi_path.is_file() and pref != "file":
        raw_text = dpapi_path.read_text(encoding="ascii").strip()
        if raw_text.startswith(DPAPI_PREFIX):
            blob = base64.b64decode(raw_text[len(DPAPI_PREFIX):])
            loaded = _win_dpapi_unprotect(blob)
            if loaded:
                return loaded.strip()

    # 3. Existing OS-backed libsecret reference (Linux desktop)
    if ls_path.is_file() and pref != "file":
        ref_text = ls_path.read_text(encoding="ascii").strip()
        account = ref_text.removeprefix("libsecret:") or _keychain_account_for(config.DATA_DIR)
        loaded = _linux_libsecret_read(account)
        if loaded:
            return loaded

    # 4. Existing legacy plaintext 0600 key file (backward-compatible)
    if plain_path.is_file():
        key = plain_path.read_bytes().strip()
        if not key:
            raise ValueError("代理密钥文件为空")
        return key

    # 5. Provision a new master key
    key = Fernet.generate_key()
    _persist_master_key(key)
    return key


def rotate_master_key() -> dict[str, object]:
    """Generate a fresh Fernet master key and re-encrypt all database secrets atomically."""
    from . import backup, db

    old_key = _master_key()
    new_key = Fernet.generate_key()
    backend = _persist_master_key(new_key, prefer_existing_backend=True)
    try:
        if config.DB_PATH.is_file():
            with db.session() as conn:
                backup._migrate_all_secrets(conn, old_key)
    except Exception:
        _persist_master_key(old_key, prefer_existing_backend=True)
        raise
    return {"rotated": True, "backend": backend}


def _fernet() -> Fernet:
    try:
        return Fernet(_master_key())
    except (ValueError, TypeError) as exc:
        raise ValueError("代理密钥无效") from exc


def is_encrypted(value: str | None) -> bool:
    return isinstance(value, str) and value.startswith(PREFIX)


def encrypt(value: str | None, key: bytes | None = None) -> str | None:
    if not value:
        return value
    if is_encrypted(value):
        return value
    cipher = Fernet(key) if key is not None else _fernet()
    token = cipher.encrypt(value.encode("utf-8")).decode("ascii")
    return PREFIX + token


def decrypt(value: str | None, key: bytes | None = None) -> str | None:
    if not value:
        return value
    if not is_encrypted(value):
        return value
    cipher = Fernet(key) if key is not None else _fernet()
    try:
        return cipher.decrypt(value[len(PREFIX):].encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError, TypeError) as exc:
        raise ValueError("代理密码无法解密，请重新填写") from exc


def ensure_key_file_mode() -> None:
    for path in (key_path(), keychain_ref_path()):
        if path.exists():
            try:
                os.chmod(path, 0o600)
            except OSError:
                pass
