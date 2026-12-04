"""Cross-compile the pinned 42-patch Moltskin Chromium for Android (arm64-v8a) on x86-64 Linux.

With depot_tools on PATH on an x86-64 Linux host (>= 140 GB free disk, >= 16 GB RAM):
    python3 chromium/build_android.py ~/chromium-android --install-deps --jobs $(nproc)
    python3 chromium/build_android.py ~/chromium-android --prepared --stage-into-app --jobs $(nproc)
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

if __package__:
    from . import build_linux
else:
    import build_linux


MODULE = Path(__file__).resolve().parent
REPO_ROOT = MODULE.parent
SOURCE_URL = "https://chromium.googlesource.com/chromium/src.git"
OUTPUT = Path("out/MoltskinAndroid")

TARGET_APK_PATHS = {
    "chrome_public_apk": Path("apks/ChromePublic.apk"),
    "system_webview_apk": Path("apks/SystemWebView.apk"),
    "content_shell_apk": Path("apks/ContentShell.apk"),
}


def ensure_android_target_os(gclient_file: Path) -> None:
    """Ensure `.gclient` includes `target_os = ['android']` so Android SDK/NDK/sysroots sync."""
    text = gclient_file.read_text(encoding="utf-8")
    if "target_os" not in text:
        text = text.rstrip() + "\ntarget_os = ['android']\n"
        gclient_file.write_text(text, encoding="utf-8")
    elif "'android'" not in text and '"android"' not in text:
        raise ValueError(f"{gclient_file} defines target_os without 'android'; add 'android' before syncing.")


def render_args_gn(target_cpu: str) -> bytes:
    base = (MODULE / "args.android.gn").read_text(encoding="utf-8")
    lines = []
    replaced = False
    for line in base.splitlines():
        if line.strip().startswith("target_cpu"):
            lines.append(f'target_cpu = "{target_cpu}"')
            replaced = True
        else:
            lines.append(line)
    if not replaced:
        lines.append(f'target_cpu = "{target_cpu}"')
    return ("\n".join(lines) + "\n").encode("utf-8")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build(
    checkout: Path,
    *,
    jobs: int,
    target: str,
    target_cpu: str,
    install_deps: bool,
    prepared: bool,
    stage_into_app: bool,
    dry_run: bool = False,
) -> Path:
    pin = json.loads((MODULE / "upstream.json").read_text(encoding="utf-8"))
    patches = sorted((MODULE / "patches").glob("*.patch"))
    if not patches:
        raise ValueError("No patches found under chromium/patches/")

    src = checkout / "src"
    output = src / OUTPUT
    apk_rel = TARGET_APK_PATHS[target]
    apk_path = output / apk_rel

    if dry_run:
        print(f"[dry-run] Chromium pin: {pin['version']} ({pin['commit']})")
        print(f"[dry-run] Patches to apply: {len(patches)} ({patches[0].name} .. {patches[-1].name})")
        print(f"[dry-run] Target: {target} ({target_cpu}) -> {apk_path}")
        if stage_into_app:
            staged = REPO_ROOT / "apps/android/app/src/main/assets/engines" / f"moltskin-chromium-{target_cpu}.apk"
            print(f"[dry-run] Stage destination: {staged}")
        return apk_path

    gclient = checkout / ".gclient"
    if not gclient.is_file():
        if prepared:
            raise ValueError("--prepared requires a previously synced Android gclient checkout")
        if any(entry.name != ".moltskin-build.lock" for entry in checkout.iterdir()):
            raise ValueError("Use an empty directory or an existing Chromium gclient checkout")
        subprocess.run(["gclient", "config", "--name=src", SOURCE_URL], cwd=checkout, check=True)
    ensure_android_target_os(gclient)

    if src.exists():
        if not (src / ".git").exists():
            raise ValueError(f"{src} is not a Git checkout")
        build_linux.check_revision(src, pin["commit"])

    if not prepared:
        subprocess.run(
            ["gclient", "sync", "--no-history", "--nohooks", "--revision", "src@" + pin["commit"]],
            cwd=checkout,
            check=True,
        )
    build_linux.check_revision(src, pin["commit"])

    if install_deps:
        subprocess.run(
            [str(src / "build/install-build-deps.sh"), "--android", "--no-prompt"],
            cwd=src,
            check=True,
        )
    if not prepared:
        subprocess.run(["gclient", "runhooks"], cwd=src, check=True)

    output.mkdir(parents=True, exist_ok=True)
    args_file = output / "args.gn"
    desired = render_args_gn(target_cpu)
    if args_file.exists() and args_file.read_bytes() != desired:
        raise ValueError(f"Build settings differ at {args_file}. Review or remove it before rebuilding.")

    build_linux.apply_series(src, patches)
    if not args_file.exists():
        args_file.write_bytes(desired)

    subprocess.run(["gn", "gen", str(OUTPUT)], cwd=src, check=True)
    subprocess.run(["autoninja", "-C", str(OUTPUT), "-j", str(jobs), target], cwd=src, check=True)

    if not apk_path.is_file():
        raise ValueError(f"Expected APK was not produced at {apk_path}")

    digest = sha256_file(apk_path)
    print(f"Built Moltskin Android Chromium {pin['version']} ({len(patches)} patches)", flush=True)
    print(f"APK: {apk_path}", flush=True)
    print(f"SHA256: {digest}", flush=True)

    if stage_into_app:
        engines_dir = REPO_ROOT / "apps/android/app/src/main/assets/engines"
        engines_dir.mkdir(parents=True, exist_ok=True)
        staged = engines_dir / f"moltskin-chromium-{target_cpu}.apk"
        shutil.copy2(apk_path, staged)
        print(f"Staged embedded engine APK -> {staged}", flush=True)

    return apk_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Cross-compile the pinned 42-patch Moltskin Chromium APK for Android on x86-64 Linux."
    )
    parser.add_argument("checkout", type=Path, help="empty directory or Android gclient checkout containing src/")
    parser.add_argument("--jobs", type=int, default=max(4, os.cpu_count() or 4), help="parallel ninja jobs")
    parser.add_argument(
        "--target",
        choices=sorted(TARGET_APK_PATHS.keys()),
        default="chrome_public_apk",
        help="Chromium Android APK target (default: chrome_public_apk)",
    )
    parser.add_argument("--cpu", choices=("arm64", "arm", "x64"), default="arm64", help="target Android ABI")
    parser.add_argument("--install-deps", action="store_true", help="run Chromium Android Linux build-deps installer")
    parser.add_argument("--prepared", action="store_true", help="reuse synced checkout with completed gclient hooks")
    parser.add_argument(
        "--stage-into-app",
        action="store_true",
        help="copy finished engine APK into apps/android/app/src/main/assets/engines/ for bundled distribution",
    )
    parser.add_argument("--dry-run", action="store_true", help="print build plan and verify patch series without compiling")
    args = parser.parse_args()

    if args.jobs < 1:
        parser.error("--jobs must be positive")
    if not args.dry_run:
        if sys.platform != "linux" or platform.machine().lower() not in {"x86_64", "amd64"}:
            parser.error("Android Chromium cross-compilation requires an x86-64 Linux host (use --dry-run to preview).")
        for tool in ("git", "gn", "autoninja", *(() if args.prepared else ("gclient",))):
            if not shutil.which(tool):
                parser.error(f"{tool} is missing from PATH; install git and depot_tools.")

    checkout = args.checkout.expanduser().resolve()
    if not args.dry_run and any(c.isspace() for c in str(checkout)):
        parser.error("Chromium needs a checkout path without spaces (e.g. /data/chromium-android).")

    try:
        if args.dry_run:
            build(
                checkout,
                jobs=args.jobs,
                target=args.target,
                target_cpu=args.cpu,
                install_deps=args.install_deps,
                prepared=args.prepared,
                stage_into_app=args.stage_into_app,
                dry_run=True,
            )
            return

        import fcntl

        checkout.mkdir(parents=True, exist_ok=True)
        with (checkout / ".moltskin-build.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                sys.exit(f"Another Moltskin build is using {checkout}")
            build(
                checkout,
                jobs=args.jobs,
                target=args.target,
                target_cpu=args.cpu,
                install_deps=args.install_deps,
                prepared=args.prepared,
                stage_into_app=args.stage_into_app,
            )
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        sys.exit(f"Android Chromium build failed: {exc}")


if __name__ == "__main__":
    main()
