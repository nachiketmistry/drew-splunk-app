#!/usr/bin/env python3
"""Guard: monitoring-console deep-link macro stays deployment-aware."""

import os
import re
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
MACROS = os.path.join(ROOT, "drew_health", "default", "macros.conf")
DASHBOARD = os.path.join(
    ROOT,
    "drew_health",
    "default",
    "data",
    "ui",
    "views",
    "drew_health_search_reliability.xml",
)


def _macro_definition(name: str) -> str:
    with open(MACROS) as fh:
        text = fh.read().replace("\\\n", " ")
    match = re.search(
        rf"\[{re.escape(name)}\]\s*definition\s*=\s*(.*?)(?=\n\[|\Z)",
        text,
        flags=re.DOTALL,
    )
    assert match, f"macro [{name}] not found"
    return match.group(1)


class MonitoringConsoleLinkTests(unittest.TestCase):
    def test_macro_detects_mc_and_cmc(self):
        body = _macro_definition("drew_hc_monitoring_console_link")
        self.assertIn("splunk_monitoring_console", body)
        self.assertIn("splunk_instance_monitoring", body)
        self.assertIn("scheduler_activity_instance", body)
        self.assertIn("Cloud Monitoring Console", body)
        self.assertIn("Monitoring Console", body)
        self.assertIn("product_type", body)

    def test_dashboard_uses_smart_source_tokens(self):
        with open(DASHBOARD) as fh:
            text = fh.read()
        self.assertIn("drew_hc_monitoring_console_link", text)
        self.assertIn("enableSmartSources", text)
        self.assertIn(
            "$Detect monitoring console:result.console_name$",
            text,
        )
        self.assertIn(
            "$Detect monitoring console:result.link_path$",
            text,
        )
        self.assertNotIn(
            "On Splunk Cloud, use **Cloud Monitoring Console",
            text,
        )


if __name__ == "__main__":
    unittest.main()
