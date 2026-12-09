#!/usr/bin/env python3
"""
Publish a versioned GitHub Release.

Builds dist/<app>-<version>.tgz if needed, then `gh release create` with that
artifact. Artifacts are not committed to git — GitHub Releases is the store.
Splunkbase upload remains a separate portal step.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys

from tools.app_version import ROOT, read_app_meta, release_basename
from tools.package import package

DIST = ROOT / "dist"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--draft",
        action="store_true",
        help="create the GitHub Release as a draft",
    )
    args = parser.parse_args()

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

    checksum = artifact.with_suffix(artifact.suffix + ".sha256")
    files = [str(artifact)]
    if checksum.is_file():
        files.append(str(checksum))

    cmd = [
        "gh",
        "release",
        "create",
        tag,
        *files,
        "--title",
        f"{package_id} {version}",
        "--notes",
        f"Packaged `{package_id}` {version} from `drew_health/`.\n\n"
        "Install the `.tgz` in Splunk (Manage Apps → Install app from file), "
        "or extract under `$SPLUNK_HOME/etc/apps/`.\n\n"
        "Splunkbase certification/publish is a separate step.",
    ]
    if args.draft:
        cmd.append("--draft")

    print("running:", " ".join(cmd))
    return subprocess.run(cmd, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
