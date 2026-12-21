"""Unit tests for issue opportunity mining, report rendering, and MCP JSON-RPC handling."""

import json
import unittest

from oss_radar.mcp_server import handle_message
from oss_radar.opportunities import mine_opportunities
from oss_radar.report import render_scan_json, render_scan_markdown
from oss_radar.scoring import analyze_batch


class OpportunityAndProtocolTests(unittest.TestCase):
    def test_mine_opportunities_ranks_signals_and_preserves_evidence(self) -> None:
        issues = [
            {
                "number": 12,
                "title": "Add Windows support and Ollama offline mode",
                "body": "Currently macOS only and requires paid cloud API key.",
                "url": "https://github.com/org/repo/issues/12",
                "comments": 14,
                "reactions_plus1": 28,
                "labels": ["enhancement"],
            },
            {
                "number": 19,
                "title": "Expose stdio MCP server for Claude Code",
                "body": "Would love a headless CLI + MCP interface.",
                "url": "https://github.com/org/repo/issues/19",
                "comments": 6,
                "reactions_plus1": 11,
                "labels": [],
            },
        ]
        opp = mine_opportunities("org/repo", issues)
        signal_names = [s for s, _ in opp.top_signals]
        self.assertIn("cross-platform", signal_names)
        self.assertIn("offline-byok", signal_names)
        self.assertIn("mcp-automation", signal_names)
        self.assertEqual(opp.evidence[0].number, 12)
        self.assertTrue(opp.angles)

    def test_report_markdown_and_json_include_audit_table(self) -> None:
        clean, filtered, clusters = analyze_batch(
            [
                {
                    "full_name": "org/real",
                    "description": "Fast Rust CLI with MCP server.",
                    "stars": 1200,
                    "forks": 120,
                    "language": "Rust",
                    "license": "MIT",
                    "created_at": "2026-12-16T00:00:00Z",
                },
                {
                    "full_name": "org/spam",
                    "description": "Free credits https://tinyurl.com/abc",
                    "stars": 800,
                    "forks": 0,
                    "language": "",
                    "created_at": "2026-12-20T00:00:00Z",
                },
            ]
        )
        md = render_scan_markdown(
            since_date="2026-12-14",
            clean=clean,
            filtered=filtered,
            clusters=clusters,
            show_filtered=True,
        )
        self.assertIn("org/real", md)
        self.assertIn("org/spam", md)
        self.assertIn("Filtered Noise / Star-Farming Audit", md)

        raw_json = render_scan_json(
            since_date="2026-12-14",
            clean=clean,
            filtered=filtered,
            clusters=clusters,
        )
        parsed = json.loads(raw_json)
        self.assertEqual(parsed["summary"]["clean_count"], 1)
        self.assertEqual(parsed["summary"]["filtered_noise_count"], 1)

    def test_mcp_initialize_tools_list_and_notification(self) -> None:
        init_resp = handle_message(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}}
        )
        assert init_resp is not None
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "oss-radar")

        # Notifications produce no response.
        notif = handle_message({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self.assertIsNone(notif)

        tools_resp = handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        assert tools_resp is not None
        names = [t["name"] for t in tools_resp["result"]["tools"]]
        self.assertEqual(
            names,
            ["scan_trending_repos", "mine_repo_opportunities", "audit_repo_health"],
        )

        unknown_resp = handle_message({"jsonrpc": "2.0", "id": 3, "method": "does/not-exist"})
        assert unknown_resp is not None
        self.assertEqual(unknown_resp["error"]["code"], -32601)


if __name__ == "__main__":
    unittest.main()
