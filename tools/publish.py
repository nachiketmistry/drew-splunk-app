#!/usr/bin/env python3
"""
Publish a versioned GitHub Release from GitHub main only.

Builds dist/<app>-<version>.tgz if needed, then `gh release create` with that
artifact and notes generated from Conventional Commits since the last v* tag.

Never release uncommitted work. GitHub `main` is the source of truth — prefer
the Release workflow (Actions → Release) over local `make publish`.

Artifacts are not committed to git — GitHub Releases is the store.
Splunkbase upload remains a separate portal step.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from tools.app_version import ROOT, read_app_meta, release_basename
from tools.conventional import release_notes_since_last_tag
from tools.git_release import assert_release_ready
from tools.package import package

DIST = ROOT / "dist"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--draft",
        action="store_true",
        help="create the GitHub Release as a draft",
    )
    parser.add_argument(
        "--notes-file",
        type=Path,
        help="use this markdown file instead of auto-generated notes",
    )
    parser.add_argument(
        "--skip-git-guard",
        action="store_true",
        help=argparse.SUPPRESS,  # emergency only; not for normal use
    )
    args = parser.parse_args()

    if not args.skip_git_guard:
        assert_release_ready()

    package_id, version = read_app_meta()
    tag = f"v{version}"
    artifact = DIST / release_basename(package_id, version)
    if not artifact.is_file():
        package(DIST)
    if not artifact.is_file():
        print(f"missing artifact: {artifact}", file=sys.stderr)
        return 1

    if shutil.which("gh") is None:
        print(
            f"built {artifact.relative_to(ROOT)} but gh CLI not found; "
            "install gh to create the GitHub Release.",
            file=sys.stderr,
        )
        return 2

    if args.notes_file:
        notes = args.notes_file.read_text(encoding="utf-8")
    else:
        notes = release_notes_since_last_tag(package_id, version)

    checksum = artifact.with_suffix(artifact.suffix + ".sha256")
    files = [str(artifact)]
    if checksum.is_file():
        files.append(str(checksum))

    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", suffix=".md", delete=False
    ) as fh:
        fh.write(notes)
        notes_path = fh.name

    try:
        cmd = [
            "gh",
            "release",
            "create",
            tag,
            *files,
            "--title",
            f"{package_id} {version}",
            "--notes-file",
            notes_path,
            "--target",
            "main",
        ]
        if args.draft:
            cmd.append("--draft")

        print("release notes:\n" + notes)
        print("running:", " ".join(cmd))
        return subprocess.run(cmd, check=False).returncode
    finally:
        Path(notes_path).unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
