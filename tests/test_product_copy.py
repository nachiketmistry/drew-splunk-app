#!/usr/bin/env python3
"""Guard: customer-visible drew_health strings must not ship internal planning."""

import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
VIEWS = os.path.join(ROOT, "drew_health", "default", "data", "ui", "views")
APP_CONF = os.path.join(ROOT, "drew_health", "default", "app.conf")
SAVEDSEARCHES = os.path.join(ROOT, "drew_health", "default", "savedsearches.conf")

# Phrases that belong in agent docs, not product UI / description= fields.
FORBIDDEN = (
    r"\bthis slice\b",
    r"\bslice by slice\b",
    r"\bWIP\b",
    r"\bfor now\b",
    r"\bnot applied yet\b",
    r"\buntil proven\b",
    r"\bshipped but\b",
    r"\bmacros\.conf\b",
    r"\breports status in Slack\b",
    r"\bfilled by Drew\b",
    r"\bno colour in this slice\b",
    r"\bdeep-link\b",
    r"\bMC or CMC\b",
)


def _visible_app_conf_text(path: str) -> str:
    """Return label=/description=/author= values only (not comments)."""
    chunks = []
    with open(path) as fh:
        for line in fh:
            if re.match(r"^\s*(label|description|author)\s*=", line, re.I):
                chunks.append(line)
    return "\n".join(chunks)


def _visible_savedsearch_descriptions(path: str) -> str:
    chunks = []
    with open(path) as fh:
        for line in fh:
            if re.match(r"^\s*description\s*=", line, re.I):
                chunks.append(line)
    return "\n".join(chunks)


def _view_texts() -> list[tuple[str, str]]:
    out = []
    if not os.path.isdir(VIEWS):
        return out
    for name in os.listdir(VIEWS):
        if not name.endswith((".xml", ".html")):
            continue
        path = os.path.join(VIEWS, name)
        with open(path) as fh:
            out.append((path, fh.read()))
    return out


class ProductCopyTests(unittest.TestCase):
    def test_views_have_no_internal_planning(self):
        patterns = [re.compile(p, re.I) for p in FORBIDDEN]
        for path, text in _view_texts():
            for pat in patterns:
                self.assertIsNone(
                    pat.search(text),
                    f"{pat.pattern!r} found in customer view {path}",
                )

    def test_app_and_savedsearch_descriptions_clean(self):
        patterns = [re.compile(p, re.I) for p in FORBIDDEN]
        blobs = [
            (APP_CONF, _visible_app_conf_text(APP_CONF)),
            (SAVEDSEARCHES, _visible_savedsearch_descriptions(SAVEDSEARCHES)),
        ]
        for path, text in blobs:
            for pat in patterns:
                self.assertIsNone(
                    pat.search(text),
                    f"{pat.pattern!r} found in {path}",
                )


if __name__ == "__main__":
    unittest.main()
