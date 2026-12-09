#!/usr/bin/env python3
"""Run Splunk AppInspect against a packaged build (or build one first)."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from tools.app_version import ROOT, release_basename
from tools.package import package

DIST = ROOT / "dist"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--package",
        type=Path,
        help="path to .tgz (default: dist/<id>-<version>.tgz, building if missing)",
    )
    parser.add_argument(
        "--mode",
        default="test",
        choices=("test", "preview", "cloud"),
        help="AppInspect mode (default: test)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DIST / "appinspect_result.json",
        help="JSON report path",
    )
    args = parser.parse_args()

    if shutil.which("splunk-appinspect") is None:
        print(
            "splunk-appinspect not found. Install the cert group:\n"
            "  uv sync --group cert\n"
            "then re-run:\n"
            "  uv run --group cert python -m tools.appinspect",
            file=sys.stderr,
        )
        return 2

    pkg = args.package
    if pkg is None:
        expected = DIST / release_basename()
        pkg = expected if expected.is_file() else package(DIST)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "splunk-appinspect",
        "inspect",
        str(pkg),
        f"--mode={args.mode}",
        f"--output-file={args.output}",
    ]
    print("running:", " ".join(cmd))
    completed = subprocess.run(cmd, check=False)
    print(f"report: {args.output}")
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
