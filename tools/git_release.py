"""Guards for releasing from GitHub main only (clean tree, origin/main tip)."""

from __future__ import annotations

import os
import subprocess
import sys


def _run(args: list[str], *, check: bool = True) -> str:
    return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL).strip()


def working_tree_dirty() -> bool:
    out = subprocess.check_output(["git", "status", "--porcelain"], text=True)
    return bool(out.strip())


def current_branch() -> str:
    try:
        return _run(["git", "branch", "--show-current"])
    except subprocess.CalledProcessError:
        return ""


def head_sha() -> str:
    return _run(["git", "rev-parse", "HEAD"])


def origin_main_sha() -> str:
    subprocess.run(
        ["git", "fetch", "origin", "main", "--quiet"],
        check=False,
        capture_output=True,
    )
    return _run(["git", "rev-parse", "origin/main"])


def on_main_ref() -> bool:
    """True when local branch is main, or GitHub Actions is running for main."""
    if current_branch() == "main":
        return True
    if os.environ.get("GITHUB_ACTIONS") == "true":
        return os.environ.get("GITHUB_REF") == "refs/heads/main"
    return False


def assert_release_ready() -> None:
    """
    Refuse to publish unless GitHub main is the source of truth.

    - Working tree must be clean (no uncommitted changes).
    - Must be on main (or Actions checkout of refs/heads/main).
    - HEAD must match origin/main.
    """
    if working_tree_dirty():
        print(
            "Refusing to release: working tree is dirty. "
            "Commit, push to main, then release from main (or the Release workflow).",
            file=sys.stderr,
        )
        raise SystemExit(3)
    if not on_main_ref():
        print(
            "Refusing to release: GitHub main is the source of truth. "
            "Check out main (fully pushed) or run the Release GitHub Action.",
            file=sys.stderr,
        )
        raise SystemExit(3)
    try:
        if head_sha() != origin_main_sha():
            print(
                "Refusing to release: HEAD is not origin/main. "
                "Push main first, then release.",
                file=sys.stderr,
            )
            raise SystemExit(3)
    except subprocess.CalledProcessError:
        print(
            "Refusing to release: could not resolve origin/main. "
            "Fetch origin and ensure main exists on GitHub.",
            file=sys.stderr,
        )
        raise SystemExit(3) from None
