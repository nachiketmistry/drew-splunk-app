#!/usr/bin/env python3
"""Build a versioned Splunk app archive into dist/ (gitignored; publish via GitHub Releases)."""

from __future__ import annotations

import argparse
import hashlib
import tarfile
from pathlib import Path

from tools.app_version import APP_DIR, ROOT, read_app_meta, release_basename

DIST = ROOT / "dist"
EXCLUDE_DIR_NAMES = {"__pycache__", ".git", ".DS_Store"}
EXCLUDE_SUFFIXES = {".pyc", ".pyo"}


def _exclude(tarinfo: tarfile.TarInfo) -> tarfile.TarInfo | None:
    parts = Path(tarinfo.name).parts
    if any(p in EXCLUDE_DIR_NAMES for p in parts):
        return None
    if Path(tarinfo.name).suffix in EXCLUDE_SUFFIXES:
        return None
    return tarinfo


def package(out_dir: Path = DIST) -> Path:
    package_id, version = read_app_meta()
    out_dir.mkdir(parents=True, exist_ok=True)
    dest = out_dir / release_basename(package_id, version)
    if not APP_DIR.is_dir():
        raise SystemExit(f"missing app directory: {APP_DIR}")

    with tarfile.open(dest, "w:gz") as tar:
        tar.add(APP_DIR, arcname=package_id, filter=_exclude)

    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    (out_dir / f"{dest.name}.sha256").write_text(f"{digest}  {dest.name}\n", encoding="utf-8")
    print(f"wrote {dest.relative_to(ROOT)} ({dest.stat().st_size} bytes)")
    print(f"sha256 {digest}")
    return dest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        default=DIST,
        help="output directory (default: dist/)",
    )
    args = parser.parse_args()
    package(args.out)


if __name__ == "__main__":
    main()
