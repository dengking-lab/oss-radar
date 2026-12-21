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

TOOLS: list[dict[str, Any]] = [
    {
        "name": "scan_trending_repos",
        "description": (
            "Search recent high-momentum GitHub repositories, filter out star-farming/spam noise, "
            "score signal health, and group repositories into trend clusters."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "days": {"type": "integer", "minimum": 1, "maximum": 90, "default": 7},
                "language": {"type": "string", "description": "Optional programming language filter."},
                "topic": {"type": "string", "description": "Optional GitHub topic filter."},
                "min_stars": {"type": "integer", "minimum": 0, "default": 100},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 20},
                "include_filtered": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "mine_repo_opportunities",
        "description": (
            "Fetch top open issues from a GitHub repository and extract recurring gap signals "
            "(cross-platform, offline/BYOK, lightweight, MCP/CLI, safety, setup) with MVP angles."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo": {"type": "string", "description": "Repository in owner/repo format."},
                "issue_limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 20},
            },
            "required": ["repo"],
        },
    },
    {
        "name": "audit_repo_health",
        "description": (
            "Run the anti-spam and signal health audit on a single GitHub repository "
            "(fork/star ratio, license openness, marketing bait detection, trend cluster)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo": {"type": "string", "description": "Repository in owner/repo format."},
            },
            "required": ["repo"],
        },
    },
]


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
            return _text_result(json.dumps(payload, indent=2, ensure_ascii=False))

        if name == "mine_repo_opportunities":
            repo_name = str(args.get("repo") or "").strip()
            issue_limit = max(1, min(int(args.get("issue_limit", 20)), 50))
            issues = fetch_open_issues(repo_name, limit=issue_limit)
            opp = mine_opportunities(repo_name, issues)
            return _text_result(json.dumps(opp.to_dict(), indent=2, ensure_ascii=False))

        if name == "audit_repo_health":
            repo_name = str(args.get("repo") or "").strip()
            raw = fetch_repository(repo_name)
            assessment = assess_repo(raw)
            return _text_result(json.dumps(assessment.to_dict(), indent=2, ensure_ascii=False))

        return _text_result(f"Unknown tool: {name}", is_error=True)
    except (ValueError, GitHubAPIError, KeyError) as exc:
        return _text_result(str(exc), is_error=True)


def _text_result(text: str, *, is_error: bool = False) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": text}],
        "isError": is_error,
    }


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
