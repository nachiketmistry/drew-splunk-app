"""Read package id / version from drew_health/default/app.conf."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP_DIR = ROOT / "drew_health"
APP_CONF = APP_DIR / "default" / "app.conf"


def read_app_meta(app_conf: Path = APP_CONF) -> tuple[str, str]:
    """Return (package_id, version) from app.conf."""
    text = app_conf.read_text(encoding="utf-8")
    package_id = _stanza_value(text, "package", "id") or "drew_health"
    version = _stanza_value(text, "launcher", "version") or "0.0.0"
    return package_id, version


def _stanza_value(text: str, stanza: str, key: str) -> str | None:
    in_stanza = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            in_stanza = line[1:-1].strip() == stanza
            continue
        if not in_stanza or "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k.strip() == key:
            return v.strip()
    return None


def release_basename(package_id: str | None = None, version: str | None = None) -> str:
    pid, ver = read_app_meta()
    package_id = package_id or pid
    version = version or ver
    if not re.fullmatch(r"[A-Za-z0-9][\w.\-]*", package_id):
        raise ValueError(f"unsafe package id: {package_id!r}")
    if not re.fullmatch(r"\d+\.\d+\.\d+([\w.\-]*)?", version):
        raise ValueError(f"unexpected version: {version!r}")
    return f"{package_id}-{version}.tgz"
