<div align="center">

# oss-radar

**Catch star-farmed spam (`2,865★ / 0 forks`) and mine real GitHub Trending MVP opportunities in one zero-dependency command.**

**English** · [简体中文](README.zh-CN.md) · [Live Weekly Board (GitHub Pages)](https://dengking-lab.github.io/oss-radar/) · [Lite Sample](examples/weekly-2026-12-20-lite.md) · [Pro Sample](examples/weekly-2026-12-20.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab.svg)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0-16a34a.svg)](#quick-start)

</div>

---

Raw GitHub search and trending lists are noisy: zero-fork spam clones, shortened promo links, and huge legacy repos hide the real signals — and never tell you **what gap to build next**.

**`oss-radar` is a single-repo, dual-audience radar:**
- **Public front door (Lite / GitHub Pages):** A zero-login, auto-updated weekly board & plain-language digest for everyday readers, PMs, and creators.
- **Builder engine (Pro / CLI + MCP + Skill):** Full metrics, transparent anti-spam risk reasons, tunable thresholds, and issue-backed MVP briefs for engineers and AI agents.

## Live Proof (Week of Dec 14–20, 2026)

From scanning the top 25 newly created GitHub repos:

| What Raw Search Showed | What `oss-radar` Did |
| --- | --- |
| `ChipBeeRegister/Lossless-Scaling-2026` (**2,865★ / 0 forks** in 0.3d) | **Blocked (Risk 105)** — `extreme_low_fork_ratio(0.00%)`, `fresh_zero_fork_spike` |
| `IA-pour-adultes/ai-best-video-tool` (**1,241★ / 0 forks**, `tinyurl.com`) | **Blocked (Risk 180)** — `url_shortener_in_description`, `external_link_without_code` |
| `stefaniaeth2/uncensored-ai-photo-video-generator` (**1,446★ / 2 forks**) | **Blocked (Risk 185)** — `spam_marketing_language`, `fresh_zero_fork_spike` |
| `walidboulanouar/freefall` (**36.4k★ / 6.2k forks**, MIT) | **Surfaced (Score 98.0)** → Mined top gap: `#63 Windows and Linux: help wanted` (115 comments, `cross-platform`) |

See full snapshots: [Pro Report](examples/weekly-2026-12-20.md) · [Lite Digest](examples/weekly-2026-12-20-lite.md).

---

## Lite vs. Pro Edition (Same Tool, Two Reading Modes)

| Dimension | Lite (`--edition lite`) | Pro (`--edition pro`) |
| --- | --- | --- |
| **Audience** | Tech enthusiasts, PMs, creators, indie builders | Engineers, OSS maintainers, AI architects, investors |
| **Presentation** | 30-second plain-language digest, star ratings, heat badges | Full table: `Score`, `Fork%`, `★/day`, `License`, clusters |
| **Anti-Spam** | Quietly filtered with a brief safety note | Full audit table + exact rules + `--risk-threshold` |
| **Gap Mining** | "What users complain about → What to build" | Weighted signals + raw Issue links + JSON export |
| **Delivery** | Public GitHub Pages board / shareable weekly note | CLI + stdio MCP Server + Agent Skill + GitHub Actions |

---

## Quick Start

Requires Python 3.10+ and **zero pip dependencies**. Uses `gh` CLI automatically when authenticated, or falls back to `GITHUB_TOKEN` + stdlib `urllib`.

```bash
git clone https://github.com/dengking-lab/oss-radar.git
cd oss-radar

# Lite edition (plain-language weekly digest, English default; add --lang zh for Chinese)
python3 -m oss_radar scan --edition lite --lang en --days 7 --limit 25 --mine-issues 4

# Pro edition (full metrics, audit table & tunable thresholds)
python3 -m oss_radar scan --edition pro --days 7 --limit 25 --risk-threshold 40 --min-signal 80 --mine-issues 4

# Build a standalone zero-login web dashboard (EN/ZH & Lite/Pro switchers, CDN-free)
python3 -m oss_radar scan --format html --lang en --days 7 --limit 30 --mine-issues 5 --output _site/index.html

# Mine a breakout repo's open issues for differentiation gaps
python3 -m oss_radar opportunities walidboulanouar/freefall --edition pro

# Audit a single repo's organic health vs. star-farming risk
python3 -m oss_radar audit walidboulanouar/freefall
```

Optional CLI install:

```bash
pip install --no-build-isolation -e .
oss-radar scan --days 7
```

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

Tools exposed (pure stdlib JSON-RPC 2.0 over stdio):
- `scan_trending_repos` — Weekly discovery, anti-spam filter, trend clusters
- `mine_repo_opportunities` — Open-issue gap mining & differentiation angles
- `audit_repo_health` — Single-repo organic health & risk breakdown

## Agent Skill

Copy [`skills/oss-radar/`](skills/oss-radar/SKILL.md) into your agent's skills directory (e.g. `~/.agents/skills/oss-radar/`).

---

## Automated Weekly Board (GitHub Pages)

The included workflow [`.github/workflows/weekly-radar.yml`](.github/workflows/weekly-radar.yml) runs every Monday at `17:00 UTC` (`09:00 AM PT`) to generate:
1. `_site/index.html` — static **EN/ZH** & **Lite/Pro** toggleable board deployed to GitHub Pages (defaults to English; append `?lang=zh` for Chinese)
2. `_site/weekly-lite-en.md`, `_site/weekly-lite-zh.md` & `_site/weekly-pro.md` — workflow summary + downloadable artifacts

To activate on your fork: **Settings → Pages → Build and deployment → Source: GitHub Actions**.

---

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Agent Reliability Stack

- [oss-radar](https://github.com/dengking-lab/oss-radar) — Discover real trending repos & mine issue gaps
- [skill-guard](https://github.com/dengking-lab/skill-guard) — Audit & convert `SKILL.md` / `AGENTS.md` / `.mdc`
- [mcp-doctor](https://github.com/dengking-lab/mcp-doctor) — Probe, benchmark & lint MCP servers

## Glama MCP Server Listing

[![dengking-lab/oss-radar MCP server](https://glama.ai/mcp/servers/dengking-lab/oss-radar/badges/score.svg)](https://glama.ai/mcp/servers/dengking-lab/oss-radar)

`oss-radar` is listed on [Glama MCP Servers](https://glama.ai/mcp/servers/dengking-lab/oss-radar), where you can:

- Browse the server's tools and check its quality score.
- Test the server online using [MCP Inspector](https://glama.ai/mcp/inspector).

A hardened non-root `Dockerfile` and `glama.json` are included in the repository root.

## License

[MIT](LICENSE)
