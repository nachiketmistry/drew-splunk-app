#!/usr/bin/env python3
"""Guard: drew_hc_* saved searches must not use write / job-chaining commands."""

from __future__ import print_function

import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
SAVEDSEARCHES = os.path.join(
    ROOT, "drew_health", "default", "savedsearches.conf"
)
MACROS = os.path.join(ROOT, "drew_health", "default", "macros.conf")

FORBIDDEN = (
    "collect",
    "outputlookup",
    "sendemail",
    "savedsearch",
    "loadjob",
    "delete",
)


def _search_bodies():
    """Collect search= values and drew_hc_* macro definitions that feed them."""
    bodies = []
    for path in (SAVEDSEARCHES, MACROS):
        if not os.path.isfile(path):
            continue
        with open(path, "r") as fh:
            text = fh.read()
        # Flatten line continuations for simple scanning
        flat = text.replace("\\\n", " ")
        for match in re.finditer(
            r"^(?:search|definition)\s*=\s*(.*)$", flat, flags=re.MULTILINE
        ):
            bodies.append(match.group(1))
    return bodies


class SavedSearchNoWriteTests(unittest.TestCase):
    def test_no_forbidden_commands_in_kpi_searches(self):
        bodies = _search_bodies()
        self.assertTrue(bodies, "expected search/definition stanzas to scan")
        # Command tokens as SPL commands: leading pipe or start, optional spaces
        for body in bodies:
            lower = body.lower()
            for cmd in FORBIDDEN:
                pattern = re.compile(
                    r"(^|\|)\s*" + re.escape(cmd) + r"\b", re.IGNORECASE
                )
                self.assertIsNone(
                    pattern.search(lower),
                    "forbidden command '%s' found in: %s" % (cmd, body[:120]),
                )


if __name__ == "__main__":
    unittest.main()
