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

    def test_lite_edition_hides_jargon_and_keeps_plain_guidance(self) -> None:
        from oss_radar.report import render_opportunity_lite_markdown, render_scan_lite_markdown

        clean, filtered, clusters = analyze_batch(
            [
                {
                    "full_name": "org/voice-app",
                    "description": "Voice + screen agent alternative to Skydive.",
                    "stars": 5000,
                    "forks": 600,
                    "language": "Python",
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
            ],
            risk_threshold=40,
        )
        opp = mine_opportunities(
            "org/voice-app",
            [
                {
                    "number": 5,
                    "title": "Need Windows version",
                    "body": "macOS only right now.",
                    "url": "https://github.com/org/voice-app/issues/5",
                    "comments": 12,
                    "reactions_plus1": 9,
                }
            ],
        )
        md_en = render_scan_lite_markdown(
            since_date="2026-12-14",
            clean=clean,
            filtered=filtered,
            clusters=clusters,
            opportunities=[opp],
        )
        self.assertIn("Weekly Open-Source Pulse", md_en)
        self.assertIn("Voice & Screen Agents", md_en)
        self.assertIn("Anti-Spam Note", md_en)
        self.assertNotIn("url_shortener_in_description", md_en)
        self.assertNotIn("Fork%", md_en)

        md_zh = render_scan_lite_markdown(
            since_date="2026-12-14",
            clean=clean,
            filtered=filtered,
            clusters=clusters,
            opportunities=[opp],
            lang="zh",
        )
        self.assertIn("大众精选版", md_zh)
        self.assertIn("语音/桌面操控助手", md_zh)
        self.assertIn("防坑小贴士", md_zh)

        opp_en = render_opportunity_lite_markdown(opp)
        self.assertIn("What Users Are Asking For", opp_en)
        self.assertIn("cross-platform", opp_en)

        opp_zh = render_opportunity_lite_markdown(opp, lang="zh")
        self.assertIn("大家都在吐槽什么", opp_zh)
        self.assertIn("跨平台", opp_zh)

    def test_custom_risk_threshold_toggles_filtering(self) -> None:
        borderline = [
            {
                "full_name": "org/borderline",
                "description": "Tiny app with no forks yet.",
                "stars": 950,
                "forks": 0,
                "language": "HTML",
                "created_at": "2026-12-14T00:00:00Z",
            }
        ]
        clean_strict, filtered_strict, _ = analyze_batch(borderline, risk_threshold=40)
        self.assertEqual(len(clean_strict), 0)
        self.assertEqual(len(filtered_strict), 1)

        clean_loose, filtered_loose, _ = analyze_batch(borderline, risk_threshold=80)
        self.assertEqual(len(clean_loose), 1)
        self.assertEqual(len(filtered_loose), 0)

    def test_render_board_html_embeds_safe_json_and_switcher(self) -> None:
        from oss_radar.site import render_board_html

        clean, filtered, clusters = analyze_batch(
            [
                {
                    "full_name": "org/demo",
                    "description": "Tiny MCP server </script><script>alert(1)</script>",
                    "stars": 1500,
                    "forks": 180,
                    "language": "Rust",
                    "license": "MIT",
                    "created_at": "2026-12-16T00:00:00Z",
                }
            ]
        )
        html_out = render_board_html(
            since_date="2026-12-14",
            clean=clean,
            filtered=filtered,
            clusters=clusters,
        )
        self.assertIn('<html lang="en">', html_out)
        self.assertIn('id="lang-en"', html_out)
        self.assertIn('id="lang-zh"', html_out)
        self.assertIn('"default_lang": "en"', html_out)
        self.assertIn("<\\/script>", html_out)
        self.assertNotIn("</script><script>alert(1)</script>", html_out)


if __name__ == "__main__":
    unittest.main()
