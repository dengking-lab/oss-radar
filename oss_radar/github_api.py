"""Lightweight GitHub REST client using `gh api` (preferred) or stdlib urllib."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API_BASE = "https://api.github.com"
USER_AGENT = "oss-radar/0.1.0 (+https://github.com/dengking-lab/oss-radar)"


class GitHubAPIError(RuntimeError):
    """Raised when a GitHub API request fails."""


def _use_gh_cli() -> bool:
    """Return True if `gh` CLI is installed and should be preferred."""
    if os.environ.get("OSS_RADAR_USE_URLLIB") == "1":
        return False
    return shutil.which("gh") is not None


def _gh_api_get(path_with_query: str) -> Any:
    try:
        proc = subprocess.run(
            ["gh", "api", path_with_query],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise GitHubAPIError(f"Failed to invoke gh api: {exc}") from exc

    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout).strip()
        raise GitHubAPIError(f"gh api {path_with_query} failed: {err}")

    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise GitHubAPIError(f"Invalid JSON from gh api: {exc}") from exc


def _urllib_get(path_with_query: str) -> Any:
    url = f"{API_BASE}/{path_with_query.lstrip('/')}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read().decode("utf-8")
            return json.loads(data)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:400]
        raise GitHubAPIError(f"GitHub API HTTP {exc.code} for {path_with_query}: {body}") from exc
    except urllib.error.URLError as exc:
        raise GitHubAPIError(f"Network error contacting GitHub API: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise GitHubAPIError(f"Invalid JSON response from GitHub API: {exc}") from exc


def api_get(path: str, params: dict[str, Any] | None = None) -> Any:
    """Perform a read-only GET request against the GitHub REST API."""
    clean_path = path.lstrip("/")
    if params:
        query = urllib.parse.urlencode(params, doseq=True)
        path_with_query = f"{clean_path}?{query}"
    else:
        path_with_query = clean_path

    if _use_gh_cli():
        try:
            return _gh_api_get(path_with_query)
        except GitHubAPIError as gh_exc:
            # Fall back to direct urllib only if a token is absent or gh is unauthenticated.
            msg = str(gh_exc).lower()
            if "not logged in" in msg or "auth login" in msg or "no token" in msg:
                return _urllib_get(path_with_query)
            raise
    return _urllib_get(path_with_query)


def normalize_repo(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize a GitHub REST repository payload into a consistent dict."""
    license_obj = raw.get("license") or raw.get("licenseInfo")
    license_key = ""
    if isinstance(license_obj, dict):
        license_key = (license_obj.get("spdx_id") or license_obj.get("key") or "").strip()
    elif isinstance(license_obj, str):
        license_key = license_obj.strip()
    if license_key.upper() == "NOASSERTION":
        license_key = "OTHER"

    lang_val = raw.get("language")
    if not lang_val and isinstance(raw.get("primaryLanguage"), dict):
        lang_val = raw["primaryLanguage"].get("name")

    return {
        "full_name": raw.get("full_name") or raw.get("fullName") or raw.get("nameWithOwner") or "",
        "description": (raw.get("description") or "").strip(),
        "url": raw.get("html_url") or raw.get("url") or "",
        "stars": int(raw.get("stargazers_count") or raw.get("stargazersCount") or raw.get("stargazerCount") or 0),
        "forks": int(raw.get("forks_count") or raw.get("forksCount") or raw.get("forkCount") or 0),
        "open_issues": int(raw.get("open_issues_count") or raw.get("openIssuesCount") or 0),
        "language": (lang_val or "").strip(),
        "license": license_key,
        "topics": list(raw.get("topics") or []),
        "created_at": raw.get("created_at") or raw.get("createdAt") or "",
        "pushed_at": raw.get("pushed_at") or raw.get("pushedAt") or raw.get("updated_at") or "",
        "archived": bool(raw.get("archived") or raw.get("isArchived") or False),
        "disabled": bool(raw.get("disabled") or raw.get("isDisabled") or False),
        "is_fork": bool(raw.get("fork") or raw.get("isFork") or False),
        "size_kb": int(raw.get("size") or 0),
    }


def search_repositories(
    since_date: str,
    *,
    language: str | None = None,
    topic: str | None = None,
    min_stars: int = 50,
    limit: int = 30,
    query_mode: str = "created",
) -> list[dict[str, Any]]:
    """Search trending repositories created or pushed since `since_date` (YYYY-MM-DD)."""
    clauses = [f"{'pushed' if query_mode == 'pushed' else 'created'}:>={since_date}", "fork:false", "archived:false"]
    if min_stars > 0:
        clauses.append(f"stars:>={min_stars}")
    if language:
        clauses.append(f"language:{language}")
    if topic:
        clauses.append(f"topic:{topic}")

    per_page = max(1, min(int(limit), 100))
    payload = api_get(
        "search/repositories",
        {
            "q": " ".join(clauses),
            "sort": "stars",
            "order": "desc",
            "per_page": per_page,
        },
    )
    items = payload.get("items") or [] if isinstance(payload, dict) else []
    return [normalize_repo(item) for item in items]


def fetch_repository(full_name: str) -> dict[str, Any]:
    """Fetch a single repository by `owner/repo`."""
    owner, repo = _split_repo(full_name)
    payload = api_get(f"repos/{owner}/{repo}")
    return normalize_repo(payload)


def fetch_open_issues(full_name: str, *, limit: int = 20) -> list[dict[str, Any]]:
    """Fetch non-PR open issues sorted by thumbs-up reactions (falling back to comments)."""
    owner, repo = _split_repo(full_name)
    per_page = max(1, min(int(limit) * 2, 100))
    items = api_get(
        f"repos/{owner}/{repo}/issues",
        {
            "state": "open",
            "sort": "comments",
            "direction": "desc",
            "per_page": per_page,
        },
    )
    if not isinstance(items, list):
        return []

    issues: list[dict[str, Any]] = []
    for item in items:
        if "pull_request" in item:
            continue
        reactions = item.get("reactions") or {}
        labels = [
            lbl.get("name", "") if isinstance(lbl, dict) else str(lbl)
            for lbl in (item.get("labels") or [])
        ]
        issues.append(
            {
                "number": int(item.get("number") or 0),
                "title": (item.get("title") or "").strip(),
                "body": (item.get("body") or "")[:600].strip(),
                "url": item.get("html_url") or "",
                "comments": int(item.get("comments") or 0),
                "reactions_total": int(reactions.get("total_count") or 0),
                "reactions_plus1": int(reactions.get("+1") or 0),
                "labels": [l for l in labels if l],
                "created_at": item.get("created_at") or "",
            }
        )
    issues.sort(key=lambda x: (x["reactions_plus1"], x["comments"], x["reactions_total"]), reverse=True)
    return issues[:limit]


def _split_repo(full_name: str) -> tuple[str, str]:
    cleaned = full_name.strip().strip("/")
    parts = cleaned.split("/")
    if len(parts) != 2 or not all(parts):
        raise ValueError(f"Expected repository in 'owner/repo' format, got: {full_name!r}")
    return parts[0], parts[1]
