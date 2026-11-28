"""Verify macOS Control Panel (`Moltskin.app`) vs Fingerprint Browser (`Moltskin Browser.app`) separation."""

from __future__ import annotations

from pathlib import Path
import plistlib
import sys

import pytest

from chromium import macos_bundle
from chromium.native import CAPABILITY, DESKTOP_CAPABILITIES, DOCK_BADGE_CAPABILITY, InstalledBuild
from moltskin.services.core import chromium


@pytest.mark.skipif(sys.platform != "darwin", reason="macOS bundle branding only runs on darwin")
def test_panel_and_browser_bundles_have_distinct_names_ids_and_icons(tmp_path):
    # Build a synthetic Chromium.app skeleton
    browser_app = tmp_path / "Chromium.app"
    (browser_app / "Contents" / "MacOS").mkdir(parents=True)
    (browser_app / "Contents" / "Resources" / "zh_CN.lproj").mkdir(parents=True)
    binary = browser_app / "Contents" / "MacOS" / "Chromium"
    binary.write_bytes(b"#!/bin/sh\nexit 0\n")
    binary.chmod(0o755)
    (browser_app / "Contents" / "Info.plist").write_bytes(
        plistlib.dumps({
            "CFBundleExecutable": "Chromium",
            "CFBundleName": "Chromium",
            "CFBundleDisplayName": "Chromium",
            "CFBundleIdentifier": "org.chromium.Chromium",
            "CFBundleIconName": "AppIcon",
        })
    )
    (browser_app / "Contents" / "Resources" / "zh_CN.lproj" / "InfoPlist.strings").write_bytes(
        plistlib.dumps({"CFBundleGetInfoString": "Chromium 158.0"})
    )

    data_dir = tmp_path / "data"
    panel_exec = macos_bundle.ensure_panel_app(binary, data_dir)
    panel_app = data_dir / "Moltskin.app"
    assert panel_exec == panel_app / "Contents" / "MacOS" / "Chromium"

    panel_info = plistlib.loads((panel_app / "Contents" / "Info.plist").read_bytes())
    browser_info = plistlib.loads((browser_app / "Contents" / "Info.plist").read_bytes())

    assert panel_info["CFBundleName"] == "Moltskin"
    assert panel_info["CFBundleDisplayName"] == "Moltskin"
    assert panel_info["CFBundleIdentifier"] == "org.moltskin.panel"
    assert "CFBundleIconName" not in panel_info

    assert browser_info["CFBundleName"] == "Moltskin Browser"
    assert browser_info["CFBundleDisplayName"] == "Moltskin Browser"
    assert browser_info["CFBundleIdentifier"] == "org.moltskin.browser"
    assert "CFBundleIconName" not in browser_info

    panel_icns = (panel_app / "Contents" / "Resources" / "app.icns").read_bytes()
    browser_icns = (browser_app / "Contents" / "Resources" / "app.icns").read_bytes()
    assert panel_icns != browser_icns

    zh_strings = plistlib.loads(
        (browser_app / "Contents" / "Resources" / "zh_CN.lproj" / "InfoPlist.strings").read_bytes()
    )
    assert zh_strings["CFBundleDisplayName"] == "Moltskin Browser"
    assert "Chromium" not in zh_strings["CFBundleGetInfoString"]


def test_prepare_launch_passes_dock_badge_only_for_headed_capable_build(tmp_path, monkeypatch):
    caps = DESKTOP_CAPABILITIES | {CAPABILITY, DOCK_BADGE_CAPABILITY}
    monkeypatch.setattr(
        chromium,
        "resolve_build",
        lambda _v: InstalledBuild(tmp_path / "chrome", "158.0.8127.88", caps),
    )
    headed_args, _ = chromium.prepare_launch(tmp_path / "p1", "standard", False, dock_badge="2")
    assert "--moltskin-dock-badge=2" in headed_args

    headless_args, _ = chromium.prepare_launch(tmp_path / "p2", "standard", True, dock_badge="2")
    assert all(not a.startswith("--moltskin-dock-badge=") for a in headless_args)
