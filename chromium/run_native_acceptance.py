"""Run native Moltskin Chromium acceptance tests and generate a reproducible Markdown/JSON report.

Usage:
    uv run python chromium/run_native_acceptance.py \
        --binary /path/to/Chromium \
        --output-md data/native-acceptance-report.md \
        --output-json data/native-acceptance-report.json
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from chromium import native as chromium_native  # noqa: E402

UPSTREAM_JSON = REPO_ROOT / "chromium" / "upstream.json"
TESTS_DIR = REPO_ROOT / "tests"


def discover_native_test_files(tests_dir: Path = TESTS_DIR) -> list[Path]:
    """Return all Chromium native & patch regression test modules in sorted order."""
    return sorted(
        p
        for p in tests_dir.glob("test_chromium_*.py")
        if p.is_file() and p.name != "test_chromium_rebase_upstream.py"
    )


def parse_junit_xml(xml_path: Path) -> dict[str, Any]:
    """Parse pytest JUnit XML into structured totals and per-module stats."""
    tree = ET.parse(xml_path)
    root = tree.getroot()
    suites = root.findall(".//testsuite") if root.tag == "testsuites" else [root]

    by_module: dict[str, dict[str, Any]] = {}
    total_tests = 0
    total_failures = 0
    total_errors = 0
    total_skipped = 0
    failed_cases: list[dict[str, str]] = []

    for suite in suites:
        for case in suite.findall("testcase"):
            classname = case.attrib.get("classname", "unknown")
            module_name = classname.split(".")[-1] if "." in classname else classname
            if not module_name.startswith("test_"):
                parts = [p for p in classname.split(".") if p.startswith("test_")]
                module_name = parts[0] if parts else classname
            entry = by_module.setdefault(
                module_name,
                {"module": module_name, "passed": 0, "failed": 0, "skipped": 0, "duration": 0.0},
            )
            dur = float(case.attrib.get("time") or 0.0)
            entry["duration"] += dur
            total_tests += 1

            failure = case.find("failure")
            error = case.find("error")
            skipped = case.find("skipped")
            if failure is not None or error is not None:
                entry["failed"] += 1
                if failure is not None:
                    total_failures += 1
                else:
                    total_errors += 1
                node = failure if failure is not None else error
                failed_cases.append(
                    {
                        "module": module_name,
                        "name": case.attrib.get("name", ""),
                        "message": (node.attrib.get("message") or "").strip()[:240],
                    }
                )
            elif skipped is not None:
                entry["skipped"] += 1
                total_skipped += 1
            else:
                entry["passed"] += 1

    total_failed = total_failures + total_errors
    total_passed = total_tests - total_failed - total_skipped
    modules_list = sorted(
        ({**v, "duration": round(v["duration"], 2)} for v in by_module.values()),
        key=lambda x: x["module"],
    )
    return {
        "total": total_tests,
        "passed": total_passed,
        "failed": total_failed,
        "skipped": total_skipped,
        "modules": modules_list,
        "failed_cases": failed_cases,
    }


def render_markdown_report(report: dict[str, Any]) -> str:
    """Format the structured acceptance report as a clean GitHub-flavored Markdown summary."""
    status_badge = "PASS" if report["ok"] else "FAIL"
    lines = [
        f"## Moltskin Native Chromium Acceptance Report — `{report['chromium_version']}` ({status_badge})",
        "",
        f"- **Generated (UTC)**: `{report['generated_at']}`",
        f"- **Host**: `{report['host_os']} {report['host_arch']}` (`Python {report['python_version']}`)",
        f"- **Chromium Binary Version**: `{report['chromium_version']}` (pinned in `chromium/upstream.json`: `{report['pinned_version']}` @ `{report['pinned_commit'][:12]}`)",
        f"- **Version Matches Pin**: `{report['version_matches_pin']}`",
        f"- **Native C++ Capabilities Probed**: `{len(report['capabilities'])}`",
        f"- **Test Totals**: **`{report['summary']['passed']} passed`**, `{report['summary']['failed']} failed`, `{report['summary']['skipped']} skipped` ({report['elapsed_seconds']}s)",
        "",
        "### Per-Module Results",
        "",
        "| Test Module | Passed | Failed | Skipped | Duration |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ]
    for mod in report["summary"]["modules"]:
        lines.append(
            f"| `{mod['module']}` | {mod['passed']} | {mod['failed']} | {mod['skipped']} | {mod['duration']:.2f}s |"
        )

    if report["summary"]["failed_cases"]:
        lines.extend(["", "### Failures", ""])
        for fc in report["summary"]["failed_cases"]:
            lines.append(f"- `{fc['module']}::{fc['name']}` — {fc['message']}")

    lines.extend(
        [
            "",
            "<details>",
            f"<summary>Probed Moltskin C++ Capabilities ({len(report['capabilities'])})</summary>",
            "",
            ", ".join(f"`{c}`" for c in report["capabilities"]),
            "",
            "</details>",
        ]
    )
    return "\n".join(lines) + "\n"


def run_acceptance(
    *,
    binary: Path,
    test_files: list[Path] | None = None,
) -> dict[str, Any]:
    if not binary.exists():
        raise FileNotFoundError(f"Chromium binary not found: {binary}")

    pin = json.loads(UPSTREAM_JSON.read_text(encoding="utf-8"))
    resolved_bin, version, caps = chromium_native.probe_capabilities(binary)
    files = test_files if test_files is not None else discover_native_test_files()

    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="moltskin-native-accept-") as tmpdir:
        junit_path = Path(tmpdir) / "junit.xml"
        env = os.environ.copy()
        env["MOLTSKIN_CHROMIUM_BINARY"] = str(resolved_bin)
        env["MOLTSKIN_TEST_NATIVE_BROWSERS"] = "1"
        cmd = [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            f"--junitxml={junit_path}",
            *[str(f) for f in files],
        ]
        proc = subprocess.run(cmd, cwd=str(REPO_ROOT), env=env, text=True)
        elapsed = round(time.monotonic() - t0, 2)
        summary = (
            parse_junit_xml(junit_path)
            if junit_path.is_file()
            else {"total": 0, "passed": 0, "failed": 1, "skipped": 0, "modules": [], "failed_cases": []}
        )

    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "host_os": platform.system(),
        "host_arch": platform.machine(),
        "python_version": platform.python_version(),
        "binary": str(resolved_bin),
        "chromium_version": version,
        "pinned_version": pin["version"],
        "pinned_commit": pin["commit"],
        "version_matches_pin": version == pin["version"],
        "capabilities": sorted(caps),
        "elapsed_seconds": elapsed,
        "pytest_returncode": proc.returncode,
        "summary": summary,
        "ok": proc.returncode == 0 and summary["failed"] == 0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run native Moltskin Chromium acceptance suite & emit report.")
    parser.add_argument(
        "--binary",
        type=Path,
        default=None,
        help="Path to Moltskin Chromium executable (defaults to MOLTSKIN_CHROMIUM_BINARY or chromium.native.default_binary()).",
    )
    parser.add_argument("--output-md", type=Path, default=None, help="Write Markdown acceptance report to this file.")
    parser.add_argument("--output-json", type=Path, default=None, help="Write JSON acceptance report to this file.")
    parser.add_argument("tests", nargs="*", help="Optional subset of test files to run.")
    args = parser.parse_args(argv)

    binary = args.binary or chromium_native.default_binary()
    selected = [Path(t) for t in args.tests] if args.tests else None

    report = run_acceptance(binary=binary, test_files=selected)
    md = render_markdown_report(report)

    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.output_md:
        args.output_md.parent.mkdir(parents=True, exist_ok=True)
        args.output_md.write_text(md, encoding="utf-8")

    print(md)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
