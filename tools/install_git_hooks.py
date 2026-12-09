#!/usr/bin/env python3
"""Point this clone at .githooks/ (Conventional Commits commit-msg hook)."""

from __future__ import annotations

import subprocess
import sys

from tools.app_version import ROOT

HOOKS_DIR = ROOT / ".githooks"


def main() -> int:
    if not (HOOKS_DIR / "commit-msg").is_file():
        print(f"missing {HOOKS_DIR / 'commit-msg'}", file=sys.stderr)
        return 1
    subprocess.check_call(
        ["git", "config", "core.hooksPath", ".githooks"],
        cwd=ROOT,
    )
    # Ensure hook is executable on checkout (git tracks mode).
    mode = (HOOKS_DIR / "commit-msg").stat().st_mode
    if not (mode & 0o111):
        (HOOKS_DIR / "commit-msg").chmod(mode | 0o111)
    print("Configured core.hooksPath=.githooks (commit-msg enforces Conventional Commits).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
