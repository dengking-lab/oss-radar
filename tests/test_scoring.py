"""Unit tests for scoring and anti-spam detection."""

from datetime import datetime, timezone
import unittest

from oss_radar.scoring import analyze_batch, assess_repo

NOW = datetime(2026, 12, 21, 0, 0, 0, tzinfo=timezone.utc)


class ScoringTests(unittest.TestCase):
    def test_healthy_breakout_repo_passes_filter(self) -> None:
        repo = {
            "full_name": "lymvista/DeskDive",
            "description": "Open-source ~10-14 MB Rust alternative to OpenAI Skydive with <6 ms capture + stdio MCP.",
            "stars": 4564,
            "forks": 495,
            "open_issues": 18,
            "language": "Rust",
            "license": "MIT",
            "topics": ["mcp", "rust"],
            "created_at": "2026-12-15T09:45:49Z",
        }
        result = assess_repo(repo, now=NOW)
        self.assertFalse(result.is_suspicious)
        self.assertGreaterEqual(result.signal_score, 75.0)
        self.assertIn("native-rust-c-rewrite", result.clusters)
        self.assertIn("mcp-and-tooling", result.clusters)
        self.assertIn("voice-desktop-agent", result.clusters)

    def test_star_farmed_zero_fork_spam_is_filtered(self) -> None:
        spam = {
            "full_name": "IA-pour-adultes/ai-best-video-tool",
            "description": "Create hot AI photos and videos without all the annoying limits. Grab your free credits - https://tinyurl.com/ai-hot-git",
            "stars": 1241,
            "forks": 0,
            "language": "",
            "license": "",
            "created_at": "2026-12-19T07:54:36Z",
        }
        result = assess_repo(spam, now=NOW)
        self.assertTrue(result.is_suspicious)
        self.assertGreaterEqual(result.risk_score, 100)
        self.assertTrue(any("url_shortener" in r for r in result.risk_reasons))
        self.assertTrue(any("extreme_low_fork_ratio" in r for r in result.risk_reasons))

    def test_zero_fork_clone_without_marketing_url_still_caught(self) -> None:
        suspicious = {
            "full_name": "ChipBeeRegister/Lossless-Scaling-2026",
            "description": "Lossless Scaling is a versatile application for resizing images and videos.",
            "stars": 2864,
            "forks": 0,
            "language": "HTML",
            "license": "",
            "created_at": "2026-12-20T19:19:01Z",
        }
        result = assess_repo(suspicious, now=NOW)
        self.assertTrue(result.is_suspicious)
        self.assertLess(result.signal_score, 30.0)

    def test_batch_sorts_clean_and_aggregates_clusters(self) -> None:
        repos = [
            {
                "full_name": "a/spam",
                "description": "Click here to grab your free credits https://bit.ly/xyz",
                "stars": 900,
                "forks": 1,
                "language": "",
                "created_at": "2026-12-20T00:00:00Z",
            },
            {
                "full_name": "b/legit-skill",
                "description": "Reusable Agent Skill for Claude Code and Codex workflows.",
                "stars": 1600,
                "forks": 150,
                "language": "Python",
                "license": "MIT",
                "created_at": "2026-12-16T00:00:00Z",
            },
            {
                "full_name": "c/legit-rust-mcp",
                "description": "Tiny 1.2 MB pure-Rust MCP server for headless CAD modeling.",
                "stars": 3000,
                "forks": 290,
                "language": "Rust",
                "license": "Apache-2.0",
                "created_at": "2026-12-17T00:00:00Z",
            },
        ]
        clean, filtered, clusters = analyze_batch(repos, now=NOW)
        self.assertEqual(len(clean), 2)
        self.assertEqual(len(filtered), 1)
        self.assertEqual(clean[0].full_name, "c/legit-rust-mcp")
        self.assertEqual(filtered[0].full_name, "a/spam")
        self.assertGreaterEqual(clusters.get("agent-skills", 0), 1)
        self.assertGreaterEqual(clusters.get("mcp-and-tooling", 0), 1)


if __name__ == "__main__":
    unittest.main()
