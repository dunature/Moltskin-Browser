#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

echo "==> Running :core JVM unit tests..."
./gradlew :core:test --no-daemon

echo "==> Building High-Privilege GitHub Release APK..."
./gradlew :app:assembleRelease --no-daemon

APK_SRC="$ROOT_DIR/app/build/outputs/apk/release/app-release.apk"
if [ ! -f "$APK_SRC" ]; then
  APK_SRC="$ROOT_DIR/app/build/outputs/apk/release/app-release-unsigned.apk"
fi

OUT_DIR="$ROOT_DIR/build/github-release"
mkdir -p "$OUT_DIR"
APK_OUT="$OUT_DIR/Moltskin-Android-GitHub-HighPriv.apk"
cp "$APK_SRC" "$APK_OUT"

echo "==> Built APK: $APK_OUT"
shasum -a 256 "$APK_OUT"
