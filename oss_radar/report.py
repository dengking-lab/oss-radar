"""Markdown and JSON report formatters for oss-radar."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from .opportunities import RepoOpportunity
from .scoring import RepoAssessment


def _md_escape(text: str, max_len: int = 120) -> str:
    cleaned = " ".join((text or "").replace("|", "\\|").split())
    if len(cleaned) > max_len:
        return cleaned[: max_len - 1] + "…"
    return cleaned


def render_scan_json(
    *,
    since_date: str,
    clean: list[RepoAssessment],
    filtered: list[RepoAssessment],
    clusters: dict[str, int],
    opportunities: list[RepoOpportunity] | None = None,
) -> str:
    payload: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "since_date": since_date,
        "summary": {
            "total_scanned": len(clean) + len(filtered),
            "clean_count": len(clean),
            "filtered_noise_count": len(filtered),
            "clusters": clusters,
        },
        "trending": [r.to_dict() for r in clean],
        "filtered_noise": [r.to_dict() for r in filtered],
        "opportunities": [o.to_dict() for o in (opportunities or [])],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def render_scan_markdown(
    *,
    since_date: str,
    clean: list[RepoAssessment],
    filtered: list[RepoAssessment],
    clusters: dict[str, int],
    opportunities: list[RepoOpportunity] | None = None,
    show_filtered: bool = True,
    max_rows: int = 20,
) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines: list[str] = [
        f"# OSS Radar Weekly Report (since `{since_date}`)",
        "",
        f"> Generated at `{ts}` · Scanned **{len(clean) + len(filtered)}** repos · "
        f"High-signal: **{len(clean)}** · Filtered noise/spam: **{len(filtered)}**",
        "",
        "## Trend Clusters",
        "",
    ]

    if clusters:
        lines.append("| Cluster | Repos |")
        lines.append("| --- | ---: |")
        for name, count in clusters.items():
            lines.append(f"| `{name}` | {count} |")
    else:
        lines.append("_No high-signal clusters found._")

    lines.extend(["", "## High-Signal Rising Repositories", ""])
    if clean:
        lines.append("| Score | Repo | Lang | ★ | 🍴 | Fork% | ★/day | License | Clusters | Summary |")
        lines.append("| ---: | --- | --- | ---: | ---: | ---: | ---: | --- | --- | --- |")
        for r in clean[:max_rows]:
            cluster_str = ", ".join(f"`{c}`" for c in r.clusters[:3])
            summary = _md_escape(r.description, 90) or "_(no description)_"
            lines.append(
                f"| **{r.signal_score:.1f}** | [{r.full_name}]({r.url}) | {r.language} | "
                f"{r.stars:,} | {r.forks:,} | {r.fork_ratio * 100:.1f}% | {r.stars_per_day:,.1f} | "
                f"{r.license} | {cluster_str} | {summary} |"
            )
    else:
        lines.append("_No clean repositories matched your filters._")

    if opportunities:
        lines.extend(["", "## Issue-Driven MVP Opportunities", ""])
        for opp in opportunities:
            lines.append(f"### `{opp.full_name}` ({opp.issues_inspected} open issues scanned)")
            if opp.top_signals:
                sig_line = ", ".join(f"`{k}` ({v})" for k, v in opp.top_signals[:4])
                lines.append(f"- **Top gap signals:** {sig_line}")
            lines.append("- **Recommended differentiation angles:**")
            for angle in opp.angles:
                lines.append(f"  - {angle}")
            if opp.evidence:
                lines.append("- **Evidence issues:**")
                for ev in opp.evidence[:3]:
                    sigs = ", ".join(ev.signals)
                    lines.append(
                        f"  - [#{ev.number} {_md_escape(ev.title, 80)}]({ev.url}) "
                        f"(👍 {ev.reactions_plus1} · 💬 {ev.comments} · `{sigs}`)"
                    )
            lines.append("")

    if show_filtered and filtered:
        lines.extend(["", "## Filtered Noise / Star-Farming Audit", ""])
        lines.append("| Risk | Repo | ★ | 🍴 | Fork% | Reasons |")
        lines.append("| ---: | --- | ---: | ---: | ---: | --- |")
        for r in filtered:
            reasons = ", ".join(f"`{reason}`" for reason in r.risk_reasons)
            lines.append(
                f"| {r.risk_score} | `{r.full_name}` | {r.stars:,} | {r.forks:,} | "
                f"{r.fork_ratio * 100:.2f}% | {reasons} |"
            )

    return "\n".join(lines).rstrip() + "\n"


def render_opportunity_markdown(opp: RepoOpportunity) -> str:
    lines = [f"## Opportunity Brief: `{opp.full_name}`", ""]
    if opp.top_signals:
        sig_line = ", ".join(f"`{k}` ({v})" for k, v in opp.top_signals)
        lines.append(f"**Gap signals:** {sig_line}")
        lines.append("")
    lines.append("### Differentiation Angles")
    for angle in opp.angles:
        lines.append(f"- {angle}")
    if opp.evidence:
        lines.append("")
        lines.append("### Evidence Issues")
        for ev in opp.evidence:
            sigs = ", ".join(ev.signals)
            lines.append(
                f"- [#{ev.number} {_md_escape(ev.title, 95)}]({ev.url}) "
                f"— 👍 {ev.reactions_plus1}, 💬 {ev.comments} (`{sigs}`)"
            )
    return "\n".join(lines).rstrip() + "\n"
