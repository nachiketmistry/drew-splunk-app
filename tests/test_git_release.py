#!/usr/bin/env python3
"""Guards: release only from clean GitHub main."""

import os
import unittest
from unittest import mock

from tools import git_release


class GitReleaseGuardTests(unittest.TestCase):
    def test_dirty_tree_refuses(self):
        with (
            mock.patch.object(git_release, "working_tree_dirty", return_value=True),
            self.assertRaises(SystemExit) as ctx,
        ):
            git_release.assert_release_ready()
        self.assertEqual(ctx.exception.code, 3)

    def test_non_main_refuses(self):
        with (
            mock.patch.object(git_release, "working_tree_dirty", return_value=False),
            mock.patch.object(git_release, "on_main_ref", return_value=False),
            self.assertRaises(SystemExit) as ctx,
        ):
            git_release.assert_release_ready()
        self.assertEqual(ctx.exception.code, 3)

    def test_main_behind_origin_refuses(self):
        with (
            mock.patch.object(git_release, "working_tree_dirty", return_value=False),
            mock.patch.object(git_release, "on_main_ref", return_value=True),
            mock.patch.object(git_release, "head_sha", return_value="aaa"),
            mock.patch.object(git_release, "origin_main_sha", return_value="bbb"),
            self.assertRaises(SystemExit) as ctx,
        ):
            git_release.assert_release_ready()
        self.assertEqual(ctx.exception.code, 3)

    def test_ready_when_clean_main_matches_origin(self):
        with (
            mock.patch.object(git_release, "working_tree_dirty", return_value=False),
            mock.patch.object(git_release, "on_main_ref", return_value=True),
            mock.patch.object(git_release, "head_sha", return_value="abc"),
            mock.patch.object(git_release, "origin_main_sha", return_value="abc"),
        ):
            git_release.assert_release_ready()

    def test_on_main_ref_respects_actions_env(self):
        with mock.patch.dict(
            os.environ,
            {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/main"},
            clear=False,
        ):
            with mock.patch.object(git_release, "current_branch", return_value=""):
                self.assertTrue(git_release.on_main_ref())


if __name__ == "__main__":
    unittest.main()
