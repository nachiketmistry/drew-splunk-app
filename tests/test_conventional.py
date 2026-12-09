#!/usr/bin/env python3
"""Tests for Conventional Commits validation and release notes."""

from __future__ import annotations

import unittest

from tools.conventional import (
    build_release_notes,
    parse_commit,
    validate_commit_message,
)


class ValidateCommitMessageTests(unittest.TestCase):
    def test_accepts_feat(self):
        self.assertIsNone(
            validate_commit_message("feat(search): add drew_hc_search_kpis saved search")
        )

    def test_accepts_breaking_bang(self):
        self.assertIsNone(validate_commit_message("feat(api)!: change status payload shape"))

    def test_rejects_non_conventional(self):
        err = validate_commit_message("Add search reliability KPIs")
        self.assertIsNotNone(err)
        self.assertIn("Conventional Commits", err or "")

    def test_rejects_trailing_period(self):
        err = validate_commit_message("fix: correct macro expansion.")
        self.assertIsNotNone(err)

    def test_allows_merge(self):
        self.assertIsNone(
            validate_commit_message("Merge branch 'main' into slice-1-search-reliability")
        )


class ReleaseNotesTests(unittest.TestCase):
    def test_groups_by_type(self):
        commits = [
            parse_commit("feat(search): add kpis", sha="abcdef1"),
            parse_commit("fix(dashboard): plain table rows", sha="abcdef2"),
            parse_commit("feat(lookup)!: fail-open status lookup", sha="abcdef3"),
        ]
        notes = build_release_notes(
            [c for c in commits if c],
            package_id="drew_health",
            version="0.2.0",
        )
        self.assertIn("## Features", notes)
        self.assertIn("## Bug Fixes", notes)
        self.assertIn("## Breaking Changes", notes)
        self.assertIn("add kpis", notes)
        self.assertIn("fail-open status lookup", notes)


if __name__ == "__main__":
    unittest.main()
