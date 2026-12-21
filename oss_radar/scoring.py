"""Anti-spam star-farming filter, signal scoring, and trend clustering."""

from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any

SHORTENER_RE = re.compile(
    r"https?://(?:tinyurl\.com|bit\.ly|t\.co|goo\.gl|shorturl\.at|is\.gd|rb\.gy|cutt\.ly)/",
    re.IGNORECASE,
)
URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
SPAM_PHRASE_RE = re.compile(
    r"(?:"
    r"millions already using|"
    r"grab your free credits|"
    r"without all the annoying limits|"
    r"click here to|"
    r"free crack|download crack|keygen|license key generator|"
    r"uncensored ai|hot ai photos|ai companion|"
    r"best ai for generating images and videos for free|"
    r"get started free today"
    r")",
    re.IGNORECASE,
)

OSI_LICENSES = {
    "MIT",
    "APACHE-2.0",
    "BSD-2-CLAUSE",
    "BSD-3-CLAUSE",
    "ISC",
    "MPL-2.0",
    "GPL-2.0",
    "GPL-3.0",
    "LGPL-2.1",
    "LGPL-3.0",
    "AGPL-3.0",
    "UNLICENSE",
    "0BSD",
    "CC0-1.0",
    "ZLIB",
    "BOOST-1.0",
}

CLUSTER_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("voice-desktop-agent", re.compile(r"\b(skydive|voice\s*\+\s*screen|screen agent|desktop by voice|click-through screen|voice control)\b", re.I)),
    ("agent-skills", re.compile(r"\b(agent skill|skill\.md|claude code|codex|cursor skill|agents\.md|prompt workflow|skills for)\b", re.I)),
    ("mcp-and-tooling", re.compile(r"\b(mcp|model context protocol|stdio mcp|headless|agent tool|b-rep|3d modeling engine)\b", re.I)),
    ("native-rust-c-rewrite", re.compile(r"\b(gpui|zig|rebuilt in rust|pure-rust|native host|native binary|single binary|0\.\d+\s*mb|1\.\d+\s*mb|\d+-\d+\s*mb|file manager|task manager|remote desktop|rust alternative|app store.*rust)\b", re.I)),
    ("code-to-video", re.compile(r"\b(three\.js|html.*mp4|video editor|explainer|short drama|motion comic|remake viral videos|launch film)\b", re.I)),
    ("ai-security-redteam", re.compile(r"\b(pentest|penetration testing|red team|hacking agent|security audit|vulnerability|sandboxed runtime)\b", re.I)),
    ("local-inference", re.compile(r"\b(ollama|whisper|local inference|offline|metal|cuda|rocm|llama\.cpp|gguf|on-device)\b", re.I)),
    ("formal-verification", re.compile(r"\b(dependent(?:ly)?-typed|proof assistant|formal verification|verified compiler|lean4?)\b", re.I)),
    ("hardware-embedded", re.compile(r"\b(esp32|stm32|softsim|sdr|lte|firmware|arduino|riscv|risc-v)\b", re.I)),
]

RISK_THRESHOLD = 40


@dataclass
class RepoAssessment:
    full_name: str
    url: str
    description: str
    stars: int
    forks: int
    open_issues: int
    language: str
    license: str
    topics: list[str]
    created_at: str
    age_days: float
    stars_per_day: float
    fork_ratio: float
    signal_score: float
    risk_score: int
    is_suspicious: bool
    risk_reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    clusters: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _parse_iso(ts: str) -> datetime | None:
    if not ts:
        return None
    cleaned = ts.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None


def classify_clusters(text: str, language: str = "") -> list[str]:
    haystack = f"{text} {language}".strip()
    matched = [name for name, pattern in CLUSTER_RULES if pattern.search(haystack)]
    return matched or ["general-oss"]


def assess_repo(
    repo: dict[str, Any],
    *,
    now: datetime | None = None,
    risk_threshold: int = RISK_THRESHOLD,
) -> RepoAssessment:
    """Compute anti-spam risk score, signal score, and trend clusters for one repo."""
    ref_now = now or datetime.now(timezone.utc)
    full_name = str(repo.get("full_name") or "")
    description = str(repo.get("description") or "").strip()
    url = str(repo.get("url") or (f"https://github.com/{full_name}" if full_name else ""))
    stars = max(0, int(repo.get("stars") or 0))
    forks = max(0, int(repo.get("forks") or 0))
    open_issues = max(0, int(repo.get("open_issues") or 0))
    language = str(repo.get("language") or "").strip()
    license_key = str(repo.get("license") or "").strip().upper()
    topics = [str(t) for t in (repo.get("topics") or [])]
    created_at = str(repo.get("created_at") or "")
    archived = bool(repo.get("archived") or False)
    disabled = bool(repo.get("disabled") or False)

    created_dt = _parse_iso(created_at)
    if created_dt is None:
        age_days = 7.0
    else:
        age_days = max(0.25, (ref_now - created_dt).total_seconds() / 86400.0)

    stars_per_day = round(stars / age_days, 1)
    fork_ratio = round((forks / stars) if stars > 0 else 0.0, 4)

    risk_score = 0
    risk_reasons: list[str] = []
    warnings: list[str] = []

    if archived or disabled:
        risk_score += 100
        risk_reasons.append("archived_or_disabled")

    if stars >= 100 and fork_ratio < 0.008:
        risk_score += 55
        risk_reasons.append(f"extreme_low_fork_ratio({fork_ratio * 100:.2f}%)")
    elif stars >= 100 and fork_ratio < 0.02:
        risk_score += 25
        risk_reasons.append(f"low_fork_ratio({fork_ratio * 100:.2f}%)")

    if age_days <= 3.0 and stars >= 200 and forks <= 3:
        risk_score += 50
        risk_reasons.append(f"fresh_zero_fork_spike({stars}★/{forks}🍴 in {age_days:.1f}d)")

    if SHORTENER_RE.search(description):
        risk_score += 45
        risk_reasons.append("url_shortener_in_description")

    if SPAM_PHRASE_RE.search(description):
        risk_score += 45
        risk_reasons.append("spam_marketing_language")

    if URL_RE.search(description) and not language and forks < 10:
        risk_score += 35
        risk_reasons.append("external_link_without_code")

    if not description:
        warnings.append("empty_description")
    if not license_key:
        warnings.append("no_license")
    elif license_key not in OSI_LICENSES:
        warnings.append(f"non_standard_license({license_key})")

    is_suspicious = risk_score >= risk_threshold

    # Signal score (0–100): emphasizes velocity, fork engagement health, freshness, and openness.
    velocity_pts = min(45.0, math.log10(max(1.0, stars_per_day)) * 13.5)

    if 0.04 <= fork_ratio <= 0.30:
        health_pts = 25.0
    elif 0.02 <= fork_ratio < 0.04:
        health_pts = 15.0
    elif fork_ratio > 0.30:
        health_pts = 22.0
    elif 0.008 <= fork_ratio < 0.02:
        health_pts = 8.0
    else:
        health_pts = 0.0

    if age_days <= 3:
        freshness_pts = 15.0
    elif age_days <= 7:
        freshness_pts = 13.0
    elif age_days <= 14:
        freshness_pts = 10.0
    elif age_days <= 30:
        freshness_pts = 6.0
    else:
        freshness_pts = 3.0

    openness_pts = 10.0 if license_key in OSI_LICENSES else (4.0 if license_key else 0.0)
    clarity_pts = 5.0 if len(description) >= 25 else (2.0 if description else 0.0)

    raw_signal = velocity_pts + health_pts + freshness_pts + openness_pts + clarity_pts
    if is_suspicious:
        raw_signal *= 0.25
    else:
        raw_signal = max(0.0, raw_signal - (risk_score * 0.3))

    signal_score = round(min(100.0, max(0.0, raw_signal)), 1)
    cluster_text = f"{full_name} {description} {' '.join(topics)}"
    clusters = classify_clusters(cluster_text, language)

    return RepoAssessment(
        full_name=full_name,
        url=url,
        description=description,
        stars=stars,
        forks=forks,
        open_issues=open_issues,
        language=language or "Unknown",
        license=license_key or "None",
        topics=topics,
        created_at=created_at,
        age_days=round(age_days, 1),
        stars_per_day=stars_per_day,
        fork_ratio=fork_ratio,
        signal_score=signal_score,
        risk_score=risk_score,
        is_suspicious=is_suspicious,
        risk_reasons=risk_reasons,
        warnings=warnings,
        clusters=clusters,
    )


def analyze_batch(
    repos: list[dict[str, Any]],
    *,
    now: datetime | None = None,
    risk_threshold: int = RISK_THRESHOLD,
) -> tuple[list[RepoAssessment], list[RepoAssessment], dict[str, int]]:
    """Score repos and split into (clean_ranked, filtered_noise, cluster_counts)."""
    clean: list[RepoAssessment] = []
    filtered: list[RepoAssessment] = []
    cluster_counts: dict[str, int] = {}

    for repo in repos:
        result = assess_repo(repo, now=now, risk_threshold=risk_threshold)
        if result.is_suspicious:
            filtered.append(result)
        else:
            clean.append(result)
            for cluster in result.clusters:
                cluster_counts[cluster] = cluster_counts.get(cluster, 0) + 1

    clean.sort(key=lambda r: (r.signal_score, r.stars_per_day, r.stars), reverse=True)
    filtered.sort(key=lambda r: (r.risk_score, r.stars), reverse=True)
    sorted_clusters = dict(sorted(cluster_counts.items(), key=lambda kv: kv[1], reverse=True))
    return clean, filtered, sorted_clusters
