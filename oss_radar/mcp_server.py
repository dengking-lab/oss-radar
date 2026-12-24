"""Zero-dependency stdio MCP server (JSON-RPC 2.0) for oss-radar."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from typing import Any

from . import __version__
from .github_api import GitHubAPIError, fetch_open_issues, fetch_repository, search_repositories
from .opportunities import mine_opportunities
from .scoring import analyze_batch, assess_repo

PROTOCOL_VERSION = "2024-11-05"

REPO_ASSESSMENT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "full_name": {"type": "string", "description": "Repository name in owner/repo format."},
        "url": {"type": "string", "description": "GitHub repository URL."},
        "description": {"type": "string", "description": "Repository description text."},
        "stars": {"type": "integer", "description": "Total GitHub star count."},
        "forks": {"type": "integer", "description": "Total GitHub fork count."},
        "open_issues": {"type": "integer", "description": "Open issue count."},
        "language": {"type": "string", "description": "Primary repository language."},
        "license": {"type": "string", "description": "Detected SPDX license identifier or empty string."},
        "topics": {"type": "array", "items": {"type": "string"}, "description": "GitHub topic tags."},
        "created_at": {"type": "string", "description": "ISO 8601 repository creation timestamp."},
        "age_days": {"type": "number", "description": "Repository age in days."},
        "stars_per_day": {"type": "number", "description": "Average stars gained per day."},
        "fork_ratio": {"type": "number", "description": "Fork-to-star ratio."},
        "signal_score": {"type": "number", "description": "Organic momentum signal score."},
        "risk_score": {"type": "integer", "description": "Anti-spam risk score (higher means noisier)."},
        "is_suspicious": {"type": "boolean", "description": "True when risk_score meets or exceeds threshold."},
        "risk_reasons": {"type": "array", "items": {"type": "string"}, "description": "Triggered anti-spam rule names."},
        "warnings": {"type": "array", "items": {"type": "string"}, "description": "Non-blocking quality warnings."},
        "clusters": {"type": "array", "items": {"type": "string"}, "description": "Assigned trend cluster labels."},
    },
    "required": [
        "full_name",
        "url",
        "description",
        "stars",
        "forks",
        "open_issues",
        "language",
        "license",
        "topics",
        "created_at",
        "age_days",
        "stars_per_day",
        "fork_ratio",
        "signal_score",
        "risk_score",
        "is_suspicious",
        "risk_reasons",
        "warnings",
        "clusters",
    ],
}

TOOLS: list[dict[str, Any]] = [
    {
        "name": "scan_trending_repos",
        "title": "Scan Trending GitHub Repositories",
        "description": (
            "Search recently created GitHub repositories, filter out star-farming and spam noise, score organic signal health, "
            "and group clean repositories into trend clusters. Use this for broad market discovery across many repos; "
            "use audit_repo_health to inspect one known repo, or mine_repo_opportunities to analyze a repo's open issues. "
            "Read-only live GitHub API lookup; returns structured counts, clusters, and ranked repositories, or an error if the GitHub request fails."
        ),
        "annotations": {
            "title": "Scan Trending GitHub Repositories",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "days": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 90,
                    "default": 7,
                    "description": "Lookback window in days (1-90) for newly created repositories.",
                },
                "language": {
                    "type": "string",
                    "description": "Optional programming language filter (for example, 'Python' or 'Rust').",
                },
                "topic": {
                    "type": "string",
                    "description": "Optional GitHub topic filter (for example, 'mcp' or 'ai-agents').",
                },
                "min_stars": {
                    "type": "integer",
                    "minimum": 0,
                    "default": 100,
                    "description": "Minimum star count required for candidate repositories.",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 20,
                    "description": "Maximum number of GitHub repositories to fetch and evaluate (1-50).",
                },
                "include_filtered": {
                    "type": "boolean",
                    "default": True,
                    "description": "Whether to include blocked spam/noise entries in filtered_noise.",
                },
            },
            "additionalProperties": False,
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "since_date": {"type": "string", "description": "Computed start date (YYYY-MM-DD, UTC)."},
                "clean_count": {"type": "integer", "description": "Number of repositories passing anti-spam checks."},
                "filtered_noise_count": {"type": "integer", "description": "Number of flagged spam/noise repositories."},
                "clusters": {
                    "type": "object",
                    "additionalProperties": {"type": "integer"},
                    "description": "Trend cluster label mapped to repository count.",
                },
                "trending": {"type": "array", "items": REPO_ASSESSMENT_SCHEMA, "description": "Ranked clean repositories."},
                "filtered_noise": {"type": "array", "items": REPO_ASSESSMENT_SCHEMA, "description": "Flagged spam/noise repositories when include_filtered is true."},
            },
            "required": ["since_date", "clean_count", "filtered_noise_count", "clusters", "trending"],
        },
    },
    {
        "name": "mine_repo_opportunities",
        "title": "Mine GitHub Issue Opportunities",
        "description": (
            "Fetch top open non-PR issues from a single GitHub repository and extract recurring differentiation gap signals "
            "(cross-platform, offline/BYOK, lightweight performance, MCP/CLI, safety/privacy, setup packaging, interop/porting) "
            "plus concrete MVP angles and linked issue evidence. Use this when deciding what to build around a breakout repo; "
            "use audit_repo_health to score star-farming risk, or scan_trending_repos to discover repos first. "
            "Read-only live GitHub API lookup; returns an error for invalid owner/repo format or failed API requests."
        ),
        "annotations": {
            "title": "Mine GitHub Issue Opportunities",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo": {
                    "type": "string",
                    "description": "Target GitHub repository in owner/repo format.",
                },
                "issue_limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 50,
                    "default": 20,
                    "description": "Maximum number of top open issues to inspect (1-50).",
                },
            },
            "required": ["repo"],
            "additionalProperties": False,
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "full_name": {"type": "string", "description": "Analyzed repository in owner/repo format."},
                "issues_inspected": {"type": "integer", "description": "Number of open issues analyzed."},
                "top_signals": {
                    "type": "array",
                    "description": "Weighted gap signals sorted by frequency.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "signal": {"type": "string"},
                            "hits": {"type": "integer"},
                        },
                        "required": ["signal", "hits"],
                    },
                },
                "angles": {"type": "array", "items": {"type": "string"}, "description": "Actionable MVP differentiation pitches."},
                "evidence": {
                    "type": "array",
                    "description": "Top matching open issues backing the signals.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "number": {"type": "integer"},
                            "title": {"type": "string"},
                            "url": {"type": "string"},
                            "comments": {"type": "integer"},
                            "reactions_plus1": {"type": "integer"},
                            "signals": {"type": "array", "items": {"type": "string"}},
                        },
                        "required": ["number", "title", "url", "comments", "reactions_plus1", "signals"],
                    },
                },
            },
            "required": ["full_name", "issues_inspected", "top_signals", "angles", "evidence"],
        },
    },
    {
        "name": "audit_repo_health",
        "title": "Audit Single Repo Health",
        "description": (
            "Run the anti-spam and organic signal health audit on one GitHub repository, evaluating fork-to-star ratio, "
            "license openness, marketing-bait heuristics, risk reasons, and trend cluster tags. Use this to vet a specific repo; "
            "use scan_trending_repos to discover trending cohorts, or mine_repo_opportunities to inspect its open issues. "
            "Read-only live GitHub API lookup; returns an error for invalid owner/repo format or inaccessible repositories."
        ),
        "annotations": {
            "title": "Audit Single Repo Health",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo": {
                    "type": "string",
                    "description": "Target GitHub repository in owner/repo format.",
                },
            },
            "required": ["repo"],
            "additionalProperties": False,
        },
        "outputSchema": REPO_ASSESSMENT_SCHEMA,
    },
]


def _validate_repo_name(raw_repo: Any) -> str:
    repo_name = str(raw_repo or "").strip()
    if "/" not in repo_name or len([p for p in repo_name.split("/") if p]) != 2:
        raise ValueError(f"Invalid repository '{repo_name}'; expected 'owner/repo' format.")
    return repo_name


def _call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    try:
        if name == "scan_trending_repos":
            days = max(1, min(int(args.get("days", 7)), 90))
            since_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
            repos = search_repositories(
                since_date,
                language=args.get("language") or None,
                topic=args.get("topic") or None,
                min_stars=int(args.get("min_stars", 100)),
                limit=max(1, min(int(args.get("limit", 20)), 50)),
            )
            clean, filtered, clusters = analyze_batch(repos)
            payload: dict[str, Any] = {
                "since_date": since_date,
                "clean_count": len(clean),
                "filtered_noise_count": len(filtered),
                "clusters": clusters,
                "trending": [r.to_dict() for r in clean],
            }
            if args.get("include_filtered", True):
                payload["filtered_noise"] = [r.to_dict() for r in filtered]
            return _text_result(json.dumps(payload, indent=2, ensure_ascii=False), structured=payload)

        if name == "mine_repo_opportunities":
            repo_name = _validate_repo_name(args.get("repo"))
            issue_limit = max(1, min(int(args.get("issue_limit", 20)), 50))
            issues = fetch_open_issues(repo_name, limit=issue_limit)
            opp_dict = mine_opportunities(repo_name, issues).to_dict()
            return _text_result(json.dumps(opp_dict, indent=2, ensure_ascii=False), structured=opp_dict)

        if name == "audit_repo_health":
            repo_name = _validate_repo_name(args.get("repo"))
            raw = fetch_repository(repo_name)
            assessment_dict = assess_repo(raw).to_dict()
            return _text_result(json.dumps(assessment_dict, indent=2, ensure_ascii=False), structured=assessment_dict)

        return _text_result(f"Unknown tool: {name}", is_error=True)
    except (ValueError, GitHubAPIError, KeyError) as exc:
        return _text_result(str(exc), is_error=True)


def _text_result(text: str, *, is_error: bool = False, structured: dict[str, Any] | None = None) -> dict[str, Any]:
    res: dict[str, Any] = {
        "content": [{"type": "text", "text": text}],
        "isError": is_error,
    }
    if structured is not None and not is_error:
        res["structuredContent"] = structured
    return res


def handle_message(msg: dict[str, Any]) -> dict[str, Any] | None:
    """Handle one JSON-RPC 2.0 message and return a response dict (or None for notifications)."""
    method = msg.get("method")
    msg_id = msg.get("id")
    params = msg.get("params") or {}

    if msg_id is None:
        # Notifications (e.g., notifications/initialized) require no response.
        return None

    if method == "initialize":
        client_version = params.get("protocolVersion") or PROTOCOL_VERSION
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": client_version,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "oss-radar", "version": __version__},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        tool_name = str(params.get("name") or "")
        arguments = params.get("arguments") or {}
        if not isinstance(arguments, dict):
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {"code": -32602, "message": "arguments must be an object"},
            }
        return {"jsonrpc": "2.0", "id": msg_id, "result": _call_tool(tool_name, arguments)}

    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def serve_stdio() -> int:
    """Run the stdio JSON-RPC loop until EOF."""
    for line in sys.stdin:
        stripped = line.strip()
        if not stripped:
            continue
        try:
            msg = json.loads(stripped)
        except json.JSONDecodeError as exc:
            err_resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
            sys.stdout.write(json.dumps(err_resp) + "\n")
            sys.stdout.flush()
            continue

        if not isinstance(msg, dict):
            continue
        response = handle_message(msg)
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0
