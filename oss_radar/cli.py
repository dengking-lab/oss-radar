"""Command-line interface for oss-radar."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import __version__
from .github_api import (
    GitHubAPIError,
    fetch_open_issues,
    fetch_repository,
    normalize_repo,
    search_repositories,
)
from .mcp_server import serve_stdio
from .opportunities import RepoOpportunity, mine_opportunities
from .report import (
    SUPPORTED_LANGS,
    render_opportunity_lite_markdown,
    render_opportunity_markdown,
    render_scan_json,
    render_scan_lite_markdown,
    render_scan_markdown,
)
from .scoring import RISK_THRESHOLD, analyze_batch, assess_repo
from .site import render_board_html


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="oss-radar",
        description="Zero-dependency GitHub trending opportunity radar with Lite/Pro editions and EN/ZH i18n.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="Scan recent trending repos, filter spam, and rank signals.")
    scan.add_argument("--edition", choices=["lite", "pro"], default="pro", help="Output edition: lite (plain-language) or pro (full metrics & audit).")
    scan.add_argument("--lang", choices=list(SUPPORTED_LANGS), default="en", help="Display language for Lite reports and initial HTML board (default: en).")
    scan.add_argument("--days", type=int, default=7, help="Lookback window in days (default: 7).")
    scan.add_argument("--mode", choices=["created", "pushed"], default="created", help="Search by created or pushed date.")
    scan.add_argument("--language", help="Filter by programming language (e.g. rust, python).")
    scan.add_argument("--topic", help="Filter by GitHub topic (e.g. mcp, ai-agent).")
    scan.add_argument("--min-stars", type=int, default=100, help="Minimum star count (default: 100).")
    scan.add_argument("--min-signal", type=float, default=0.0, help="Minimum signal score for clean repos (Pro filter).")
    scan.add_argument("--risk-threshold", type=int, default=RISK_THRESHOLD, help=f"Risk score threshold to flag noise (default: {RISK_THRESHOLD}).")
    scan.add_argument("--limit", type=int, default=25, help="Max repositories to fetch (default: 25, max: 100).")
    scan.add_argument("--top", type=int, default=20, help="Max clean repos displayed in Markdown (default: 20; lite caps at 10).")
    scan.add_argument("--mine-issues", type=int, default=0, help="Mine top open issues for the top N clean repos.")
    scan.add_argument("--issue-limit", type=int, default=15, help="Open issues inspected per repo (default: 15).")
    scan.add_argument("--format", choices=["markdown", "json", "html"], default="markdown", help="Output format (markdown, json, or static html board).")
    scan.add_argument("--hide-filtered", action="store_true", help="Hide the filtered noise audit table (Pro).")
    scan.add_argument("--input-json", help="Read raw repository JSON array from file instead of calling GitHub API.")
    scan.add_argument("--output", "-o", help="Write report output to a file path.")

    opp = sub.add_parser("opportunities", help="Mine open issues of a repository for differentiation gaps.")
    opp.add_argument("repo", help="Target repository in owner/repo format.")
    opp.add_argument("--edition", choices=["lite", "pro"], default="pro", help="Output edition: lite (plain-language) or pro (evidence-backed).")
    opp.add_argument("--lang", choices=list(SUPPORTED_LANGS), default="en", help="Display language for Lite briefs (default: en).")
    opp.add_argument("--issue-limit", type=int, default=25, help="Max open issues to analyze (default: 25).")
    opp.add_argument("--format", choices=["markdown", "json"], default="markdown", help="Output format.")
    opp.add_argument("--output", "-o", help="Write output to a file path.")

    audit = sub.add_parser("audit", help="Run anti-spam and health audit on a single repository.")
    audit.add_argument("repo", help="Target repository in owner/repo format.")

    sub.add_parser("mcp", help="Run the zero-dependency stdio MCP server.")
    return parser


def _write_output(content: str, output_path: str | None) -> None:
    if output_path:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    else:
        sys.stdout.write(content)
        if not content.endswith("\n"):
            sys.stdout.write("\n")


def _cmd_scan(args: argparse.Namespace) -> int:
    days = max(1, args.days)
    since_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")

    if args.input_json:
        raw_items = json.loads(Path(args.input_json).read_text(encoding="utf-8"))
        if isinstance(raw_items, dict) and "items" in raw_items:
            raw_items = raw_items["items"]
        repos = [normalize_repo(item) for item in raw_items]
    else:
        repos = search_repositories(
            since_date,
            language=args.language,
            topic=args.topic,
            min_stars=args.min_stars,
            limit=args.limit,
            query_mode=args.mode,
        )

    clean, filtered, clusters = analyze_batch(repos, risk_threshold=args.risk_threshold)
    if args.min_signal > 0:
        clean = [r for r in clean if r.signal_score >= args.min_signal]

    opportunities: list[RepoOpportunity] = []
    if args.mine_issues > 0 and not args.input_json:
        for candidate in clean[: args.mine_issues]:
            try:
                issues = fetch_open_issues(candidate.full_name, limit=args.issue_limit)
                opportunities.append(mine_opportunities(candidate.full_name, issues))
            except (GitHubAPIError, ValueError) as exc:
                print(f"[warn] skipping issues for {candidate.full_name}: {exc}", file=sys.stderr)

    if args.format == "json":
        output = render_scan_json(
            since_date=since_date,
            clean=clean,
            filtered=filtered,
            clusters=clusters,
            opportunities=opportunities,
            edition=args.edition,
            lang=args.lang,
            risk_threshold=args.risk_threshold,
        )
    elif args.format == "html":
        output = render_board_html(
            since_date=since_date,
            clean=clean,
            filtered=filtered,
            clusters=clusters,
            opportunities=opportunities,
            risk_threshold=args.risk_threshold,
            default_lang=args.lang,
        )
    elif args.edition == "lite":
        output = render_scan_lite_markdown(
            since_date=since_date,
            clean=clean,
            filtered=filtered,
            clusters=clusters,
            opportunities=opportunities,
            max_rows=min(10, max(1, args.top)),
            lang=args.lang,
        )
    else:
        output = render_scan_markdown(
            since_date=since_date,
            clean=clean,
            filtered=filtered,
            clusters=clusters,
            opportunities=opportunities,
            show_filtered=not args.hide_filtered,
            max_rows=max(1, args.top),
            risk_threshold=args.risk_threshold,
        )

    _write_output(output, args.output)
    return 0


def _cmd_opportunities(args: argparse.Namespace) -> int:
    issues = fetch_open_issues(args.repo, limit=args.issue_limit)
    opp = mine_opportunities(args.repo, issues)
    if args.format == "json":
        content = json.dumps(opp.to_dict(), indent=2, ensure_ascii=False)
    elif args.edition == "lite":
        content = render_opportunity_lite_markdown(opp, lang=args.lang)
    else:
        content = render_opportunity_markdown(opp)
    _write_output(content, args.output)
    return 0


def _cmd_audit(args: argparse.Namespace) -> int:
    raw = fetch_repository(args.repo)
    assessment = assess_repo(raw)
    _write_output(json.dumps(assessment.to_dict(), indent=2, ensure_ascii=False), None)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "scan":
            return _cmd_scan(args)
        if args.command == "opportunities":
            return _cmd_opportunities(args)
        if args.command == "audit":
            return _cmd_audit(args)
        if args.command == "mcp":
            return serve_stdio()
    except (GitHubAPIError, ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0
