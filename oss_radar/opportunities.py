"""Issue-driven gap and MVP differentiation mining."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any

GAP_SIGNALS: list[tuple[str, str, re.Pattern[str]]] = [
    (
        "cross-platform",
        "Ship native Windows / Linux parity if the breakout repo focuses on macOS (or vice versa).",
        re.compile(r"\b(windows|linux|macos|ubuntu|arm64|apple silicon|intel mac|cross[- ]platform)\b", re.I),
    ),
    (
        "offline-byok",
        "Support local/offline models (Ollama, llama.cpp, Whisper) and BYOK to eliminate lock-in.",
        re.compile(r"\b(offline|ollama|local model|whisper|byok|api key|openrouter|gemini|deepseek|qwen|provider|custom endpoint)\b", re.I),
    ),
    (
        "lightweight-performance",
        "Build a tiny, fast, single-binary/zero-dep alternative targeting startup time and low RAM.",
        re.compile(r"\b(memory|ram|cpu|slow|lag|freeze|heavy|bloat|lightweight|size|latency|battery|crash)\b", re.I),
    ),
    (
        "mcp-automation",
        "Expose a clean CLI + stdio MCP server + reusable Agent Skill (`SKILL.md`).",
        re.compile(r"\b(mcp|cli|headless|skill|automation|api|sdk|claude code|codex|cursor|headless)\b", re.I),
    ),
    (
        "safety-privacy",
        "Default to read-only/sandboxed execution with clear permission prompts and audit logs.",
        re.compile(r"\b(security|permission|sandbox|privacy|read[- ]only|telemetry|confirm|unsafe|token leak|allowlist)\b", re.I),
    ),
    (
        "setup-packaging",
        "Eliminate dependency hell with one-line install (`brew`/`npx`/`uvx`/Docker/binary).",
        re.compile(r"\b(install|docker|pip|npm|build fail|dependency|python version|compile|brew|winget|nix|packaging)\b", re.I),
    ),
    (
        "interop-porting",
        "Target missing hardware/backend ports or import/export formats requested by early adopters.",
        re.compile(r"\b(port|export|import|backend|vulkan|metal|cuda|rocm|webgl|onnx|glb|stl|obj|blender|figma|notion|esp32)\b", re.I),
    ),
]


@dataclass
class IssueEvidence:
    number: int
    title: str
    url: str
    comments: int
    reactions_plus1: int
    signals: list[str]


@dataclass
class RepoOpportunity:
    full_name: str
    issues_inspected: int
    top_signals: list[tuple[str, int]]
    angles: list[str]
    evidence: list[IssueEvidence] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "full_name": self.full_name,
            "issues_inspected": self.issues_inspected,
            "top_signals": [{"signal": k, "hits": v} for k, v in self.top_signals],
            "angles": self.angles,
            "evidence": [asdict(e) for e in self.evidence],
        }


def mine_opportunities(full_name: str, issues: list[dict[str, Any]], *, max_evidence: int = 5) -> RepoOpportunity:
    """Analyze open issues of a repository and surface differentiation angles."""
    counts: dict[str, int] = {}
    angle_map = {name: pitch for name, pitch, _ in GAP_SIGNALS}
    evidences: list[IssueEvidence] = []

    for issue in issues:
        text = " ".join(
            [
                str(issue.get("title") or ""),
                str(issue.get("body") or ""),
                " ".join(str(lbl) for lbl in (issue.get("labels") or [])),
            ]
        )
        matched = [name for name, _, pattern in GAP_SIGNALS if pattern.search(text)]
        if not matched:
            continue
        weight = 1 + (1 if int(issue.get("reactions_plus1") or 0) >= 3 or int(issue.get("comments") or 0) >= 5 else 0)
        for sig in matched:
            counts[sig] = counts.get(sig, 0) + weight

        evidences.append(
            IssueEvidence(
                number=int(issue.get("number") or 0),
                title=str(issue.get("title") or ""),
                url=str(issue.get("url") or ""),
                comments=int(issue.get("comments") or 0),
                reactions_plus1=int(issue.get("reactions_plus1") or 0),
                signals=matched,
            )
        )

    evidences.sort(key=lambda e: (len(e.signals), e.reactions_plus1, e.comments), reverse=True)
    ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
    angles = [angle_map[sig] for sig, _ in ranked[:3]]
    if not angles:
        if not issues:
            angles = ["No open non-PR issues found yet — inspect README, Discussions, or social threads."]
        else:
            angles = ["Inspect top issues manually — feedback did not trigger standard gap-signal keywords."]

    return RepoOpportunity(
        full_name=full_name,
        issues_inspected=len(issues),
        top_signals=ranked,
        angles=angles,
        evidence=evidences[:max_evidence],
    )
