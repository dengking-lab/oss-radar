---
name: oss-radar
description: Scan GitHub weekly trending repositories, filter out star-farming and spam repos, cluster emerging tech trends, and mine open issues for high-signal MVP differentiation opportunities. Use when researching open-source trends, validating an idea, or generating a weekly GitHub opportunity digest.
---

# OSS Radar Skill

Use this skill to turn noisy GitHub trending lists into verified, issue-backed open-source product opportunities.

## Quick Commands

Run from a checkout of `oss-radar` (zero external dependencies; Python 3.10+ stdlib only):

```bash
# Scan the last 7 days, filter spam, and mine top open issues from the top 5 repos
python3 -m oss_radar scan --days 7 --limit 30 --mine-issues 5

# Focus on a niche (e.g., Rust or MCP topic)
python3 -m oss_radar scan --days 14 --language rust --min-stars 100
python3 -m oss_radar scan --days 30 --topic mcp --mine-issues 5 --format json

# Deep-dive one repository's open issues for differentiation gaps
python3 -m oss_radar opportunities owner/repo

# Audit whether a viral repository has healthy organic signals or star-farming risk
python3 -m oss_radar audit owner/repo
```

## MCP Integration

Add `oss-radar` as a stdio MCP server in your agent config:

```json
{
  "mcpServers": {
    "oss-radar": {
      "command": "python3",
      "args": ["-m", "oss_radar", "mcp"]
    }
  }
}
```

Available MCP tools:
- `scan_trending_repos` — Returns high-signal repos, trend clusters, and filtered spam audit.
- `mine_repo_opportunities` — Extracts recurring gap signals (`cross-platform`, `offline-byok`, `lightweight-performance`, `mcp-automation`, `safety-privacy`, `setup-packaging`) from open issues.
- `audit_repo_health` — Computes fork/star ratio, license openness, marketing-bait risk score, and velocity.

## Workflow Guidelines

1. Always cross-check `filtered_noise` — confirm legitimate meme/docs repos weren't misclassified before discarding.
2. Never chase a single viral repo blindly; look for clusters with **2+ independent repos** gaining stars the same week.
3. Ground every MVP proposal in concrete issue URLs returned by `mine_repo_opportunities`.
4. Avoid commercializing non-OSI or unlicensed repositories without confirming license terms.
