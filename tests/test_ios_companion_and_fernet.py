"""Tests for Desktop <-> iOS companion pairing API and Fernet cross-platform compatibility."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient
import pytest

from moltskin.services.core import main, secret_store
from moltskin.services.core.security import get_token


def test_mobile_pair_info_requires_auth_and_returns_valid_moltskin_uri():
    unauth = TestClient(main.app)
    assert unauth.get("/api/v1/mobile/pair-info").status_code == 401

    authed = TestClient(main.app, headers={"Authorization": f"Bearer {get_token()}"})
    resp = authed.get("/api/v1/mobile/pair-info")
    assert resp.status_code == 200
    payload = resp.json()["data"]
    assert payload["token"] == get_token().strip()
    assert payload["pair_uri"].startswith("moltskin://pair?")

    parsed = urlparse(payload["pair_uri"])
    qs = parse_qs(parsed.query)
    assert qs["token"] == [get_token().strip()]
    assert qs["url"][0].startswith("http")


@pytest.mark.skipif(
    sys.platform != "darwin" or shutil.which("swift") is None,
    reason="Apple Swift/CryptoKit toolchain requires macOS",
)
def test_python_and_swift_fernet_tokens_are_mutually_compatible():
    from cryptography.fernet import Fernet

    key = Fernet.generate_key().decode("ascii")
    py_encrypted = secret_store.encrypt("Desktop->iOS AirDrop Cookie Key 2026!", key.encode("ascii"))
    assert py_encrypted is not None and py_encrypted.startswith("enc:v1:")

    ios_kit_dir = Path(__file__).resolve().parents[1] / "apps" / "ios" / "MoltskinKit"
    swift_Check = subprocess.run(
        ["swift", "test", "--filter", "testFernetDesktopCompatibleRoundTripAndTamperRejection"],
        cwd=ios_kit_dir,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert swift_Check.returncode == 0, swift_Check.stdout + swift_Check.stderr
