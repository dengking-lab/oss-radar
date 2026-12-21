# oss-radar

> **Zero-dependency GitHub trending opportunity radar** — filter out star-farmed spam, cluster emerging weekly trends, and mine open issues for concrete MVP differentiation angles. Ships as **CLI + stdio MCP Server + Agent Skill**.

零依赖的 GitHub 开源热榜机会雷达：自动过滤刷星/引流垃圾库、聚合每周趋势赛道、挖掘热门仓库高赞 Issue 里的真实痛点缺口。内置 **CLI、stdio MCP Server 和可复用 Agent Skill（`SKILL.md`）**。

---

## Why `oss-radar`?

Raw GitHub search and trending pages are increasingly polluted by zero-fork star-farmed spam repos (`2,800+ ★ / 0 🍴`), shortened marketing links, and viral noise — and they don't tell you **what to build next**.

| Capability | GitHub Trending | Star History | **`oss-radar`** |
| --- | :---: | :---: | :---: |
| Fresh weekly discovery (`created` / `pushed`) | ✓ | ✓ | ✓ |
| Anti-spam star-farming audit (transparent risk reasons) | — | — | **✓** |
| Trend clustering (`voice-desktop-agent`, `mcp-and-tooling`, etc.) | — | — | **✓** |
| **Issue-driven gap mining** with real issue links | — | — | **✓** |
| Zero external dependencies (Python 3.10+ stdlib) | — | — | **✓** |
| Stdio **MCP Server** + reusable **`SKILL.md`** | — | — | **✓** |
| GitHub Actions weekly digest workflow | — | — | **✓** |

---

## Quick Start

Requires Python 3.10+ and **zero pip dependencies**. Uses your existing `gh` CLI authentication automatically when available, or falls back to `GITHUB_TOKEN` + stdlib `urllib`.

```bash
git clone https://github.com/dengking-ai/oss-radar.git
cd oss-radar

# 1. Scan the last 7 days, filter spam, and mine issues from the top 4 breakout repos
python3 -m oss_radar scan --days 7 --limit 25 --mine-issues 4

# 2. Focus on a language or topic
python3 -m oss_radar scan --days 14 --language rust --min-stars 100
python3 -m oss_radar scan --days 30 --topic mcp --mine-issues 5 --format json

# 3. Deep-dive one breakout repository's open issues for MVP angles
python3 -m oss_radar opportunities walidboulanouar/freefall

# 4. Audit a single repo's organic health vs. star-farming risk
python3 -m oss_radar audit owner/repo
```

Optional install as a CLI entrypoint:

```bash
pip install --no-build-isolation -e .
oss-radar scan --days 7
```

---

## Real Output Snapshot (Week of Dec 14–20, 2026)

See [`examples/weekly-2026-12-20.md`](examples/weekly-2026-12-20.md) for a full live run. Highlights from scanning the top 25 newly created repos:

- **21 high-signal repos** surfaced and clustered (`mcp-and-tooling`, `agent-skills`, `voice-desktop-agent`, `native-rust-c-rewrite`, `local-inference`, `hardware-embedded`).
- **4 star-farmed spam repos automatically caught & audited** (`0.00%–0.14%` fork ratios, shortened links / marketing bait).
- **Issue-backed MVP angle surfaced** on `walidboulanouar/freefall`: top complaints cluster around `cross-platform` (`#63 Windows and Linux: help wanted`, 115 comments), `mcp-automation`, and `offline-byok`.

---

## MCP Server (Claude Code / Codex / Cursor / Antigravity)

```json
{
  "mcpServers": {
    "oss-radar": {
      "command": "python3",
      "args": ["-m", "oss_radar", "mcp"],
      "cwd": "/path/to/oss-radar"
    }
  }
}
```

Exposed tools (pure stdlib JSON-RPC 2.0 over stdio):
- `scan_trending_repos` — Weekly discovery + anti-spam filter + trend clusters
- `mine_repo_opportunities` — Open-issue gap mining + differentiation pitches
- `audit_repo_health` — Single-repo organic health & risk breakdown

## Agent Skill

Copy [`skills/oss-radar/`](skills/oss-radar/SKILL.md) into your agent's skills directory (e.g., `~/.agents/skills/oss-radar/`).

---

## Anti-Spam & Scoring Methodology

Every repository receives a **Risk Score** (`>= 40` flags as filtered noise, always visible in the audit table) and a **Signal Score** (`0–100`):

- **Risk signals:** extreme low fork ratio (`< 0.8%` for `>= 100★`), fresh zero-fork viral burst (`<= 3d`, `>= 200★`, `<= 3🍴`), URL shorteners, hype/spam phrases, external link with no detected code language, archived/disabled repos.
- **Signal score:** log-scaled star velocity (`★/day`), healthy fork ratio band (`4%–30%`), freshness bonus, OSI license openness, and concise description clarity.

---

## Automated Weekly Digest

Enable or manually dispatch [`.github/workflows/weekly-radar.yml`](.github/workflows/weekly-radar.yml) to publish a fresh report to the GitHub Actions Step Summary and downloadable artifact every Monday at `17:00 UTC` (`09:00 AM PT`).

---

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

[MIT](LICENSE)
