#!/usr/bin/env python3
"""Offline unit tests for drew_status_lookup.py — fail-open behaviour."""

from __future__ import print_function

import csv
import io
import os
import sys
import unittest

BIN_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), os.pardir, "drew_health", "bin")
)
sys.path.insert(0, BIN_DIR)

import drew_status_lookup as dsl  # noqa: E402


def _rows():
    return [
        {"metric": "skip_ratio_high_priority", "value": "0.02"},
        {"metric": "skip_ratio_default_priority", "value": "0.11"},
    ]


class FailOpenLookupTests(unittest.TestCase):
    def test_disabled_returns_empty_status(self):
        cfg = {
            "enabled": False,
            "endpoint": "https://example.invalid/status",
            "timeout": 3,
        }

        def boom(*_a, **_k):
            raise AssertionError("fetch must not run when disabled")

        out = dsl.lookup(_rows(), cfg=cfg, fetch_fn=boom, token_fn=lambda _c: "tok")
        self.assertEqual(len(out), 2)
        for row in out:
            self.assertEqual(row.get("status"), "")
            self.assertEqual(row.get("warn"), "")
            self.assertEqual(row.get("crit"), "")

    def test_timeout_returns_empty_status_and_run_lookup_exits_0(self):
        cfg = {
            "enabled": True,
            "endpoint": "https://example.invalid/status",
            "timeout": 0.01,
        }

        def timeout_fetch(*_a, **_k):
            raise dsl.URLError("timed out")

        out = dsl.lookup(
            _rows(), cfg=cfg, fetch_fn=timeout_fetch, token_fn=lambda _c: "tok"
        )
        for row in out:
            self.assertEqual(row.get("status"), "")

        stdin = io.StringIO("metric,value\nskip_ratio_high_priority,0.02\n")
        stdout = io.StringIO()
        code = dsl.run_lookup(
            stdin=stdin,
            stdout=stdout,
            cfg=cfg,
            fetch_fn=timeout_fetch,
            token_fn=lambda _c: "tok",
        )
        self.assertEqual(code, 0)
        result = list(csv.DictReader(io.StringIO(stdout.getvalue())))
        self.assertEqual(result[0].get("status"), "")

    def test_bad_json_returns_empty_status(self):
        cfg = {
            "enabled": True,
            "endpoint": "https://example.invalid/status",
            "timeout": 3,
        }

        def bad_json(*_a, **_k):
            raise ValueError("unexpected JSON shape from Drew status API")

        out = dsl.lookup(
            _rows(), cfg=cfg, fetch_fn=bad_json, token_fn=lambda _c: "tok"
        )
        for row in out:
            self.assertEqual(row.get("status"), "")
            self.assertEqual(row.get("warn"), "")
            self.assertEqual(row.get("crit"), "")

        stdin = io.StringIO("metric\nskip_ratio_high_priority\n")
        stdout = io.StringIO()
        self.assertEqual(
            dsl.run_lookup(
                stdin=stdin,
                stdout=stdout,
                cfg=cfg,
                fetch_fn=bad_json,
                token_fn=lambda _c: "tok",
            ),
            0,
        )

    def test_good_response_fills_status_and_thresholds(self):
        cfg = {
            "enabled": True,
            "endpoint": "https://example.invalid/status",
            "timeout": 3,
        }
        payload = {
            "skip_ratio_high_priority": {
                "status": "green",
                "warn": "0.05",
                "crit": "0.10",
            },
            "skip_ratio_default_priority": {
                "status": "yellow",
                "warn": "0.10",
                "crit": "0.20",
            },
        }

        out = dsl.lookup(
            _rows(),
            cfg=cfg,
            fetch_fn=lambda *_a, **_k: payload,
            token_fn=lambda _c: "tok",
        )
        by_metric = {r["metric"]: r for r in out}
        self.assertEqual(by_metric["skip_ratio_high_priority"]["status"], "green")
        self.assertEqual(by_metric["skip_ratio_high_priority"]["warn"], "0.05")
        self.assertEqual(by_metric["skip_ratio_high_priority"]["crit"], "0.10")
        self.assertEqual(by_metric["skip_ratio_default_priority"]["status"], "yellow")

        stdin = io.StringIO(
            "metric,value\nskip_ratio_high_priority,0.02\nskip_ratio_default_priority,0.11\n"
        )
        stdout = io.StringIO()
        code = dsl.run_lookup(
            stdin=stdin,
            stdout=stdout,
            cfg=cfg,
            fetch_fn=lambda *_a, **_k: payload,
            token_fn=lambda _c: "tok",
        )
        self.assertEqual(code, 0)
        result = list(csv.DictReader(io.StringIO(stdout.getvalue())))
        self.assertEqual(result[0]["status"], "green")
        self.assertEqual(result[1]["status"], "yellow")

    def test_missing_endpoint_fails_open(self):
        cfg = {"enabled": True, "endpoint": "", "timeout": 3}

        def boom(*_a, **_k):
            raise AssertionError("fetch must not run without endpoint")

        out = dsl.lookup(_rows(), cfg=cfg, fetch_fn=boom, token_fn=lambda _c: "tok")
        for row in out:
            self.assertEqual(row.get("status"), "")

    def test_normalize_list_payload(self):
        payload = dsl._normalize_payload(
            [
                {
                    "metric": "skip_ratio_high_priority",
                    "status": "red",
                    "warn": "0.05",
                    "crit": "0.10",
                }
            ]
        )
        self.assertEqual(payload["skip_ratio_high_priority"]["status"], "red")


if __name__ == "__main__":
    unittest.main()
