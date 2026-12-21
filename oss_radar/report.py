"""Markdown and JSON report formatters for oss-radar (Lite & Pro editions, EN/ZH i18n)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from .opportunities import RepoOpportunity
from .scoring import RISK_THRESHOLD, RepoAssessment

SUPPORTED_LANGS = ("en", "zh")

CLUSTER_LABELS_I18N: dict[str, dict[str, str]] = {
    "en": {
        "voice-desktop-agent": "Voice & Screen Agents",
        "agent-skills": "Agent Skills & Workflows",
        "mcp-and-tooling": "MCP & Agent Tooling",
        "native-rust-c-rewrite": "Tiny Native Rewrites",
        "code-to-video": "AI Video & Code Rendering",
        "ai-security-redteam": "AI Security & Red Team",
        "local-inference": "Local & Offline AI",
        "formal-verification": "Verified Code & Compilers",
        "hardware-embedded": "Hardware & Embedded",
        "general-oss": "General Open Source",
    },
    "zh": {
        "voice-desktop-agent": "语音/桌面操控助手",
        "agent-skills": "AI 技能包与工作流",
        "mcp-and-tooling": "AI 连接器与外挂工具",
        "native-rust-c-rewrite": "超轻量极速软件",
        "code-to-video": "AI 视频与内容创作",
        "ai-security-redteam": "AI 安全与检测",
        "local-inference": "本地离线运行 AI",
        "formal-verification": "高可靠代码验证",
        "hardware-embedded": "创意硬件与嵌入式",
        "general-oss": "其他热门开源",
    },
}

SIGNAL_PITCH_I18N: dict[str, dict[str, str]] = {
    "en": {
        "cross-platform": "Users keep asking for Windows/Linux parity — shipping cross-platform support is an easy win.",
        "offline-byok": "People want local/offline execution (Ollama, Whisper) or BYOK instead of paid lock-in.",
        "lightweight-performance": "The breakout repo feels heavy or slow — a tiny, fast, zero-bloat alternative stands out.",
        "mcp-automation": "Builders want to plug it into Claude Code, Cursor, or Codex via CLI, MCP, or Agent Skills.",
        "safety-privacy": "For desktop or data access, defaulting to read-only/sandboxed execution builds instant trust.",
        "setup-packaging": "Install friction is a top complaint — ship a one-line installer, binary, or Docker image.",
        "interop-porting": "Early adopters are asking for extra hardware ports or import/export formats.",
    },
    "zh": {
        "cross-platform": "很多用户抱怨“只支持单一系统”，做跨平台版本（如 Windows/Linux 友好）最容易获赞。",
        "offline-byok": "大家不想被单一付费接口绑死，支持本地免费跑或自填 Key 会很加分。",
        "lightweight-performance": "原工具偏笨重或占内存，主打“体积小、打开快、零配置”更容易出圈。",
        "mcp-automation": "用户希望直接接进 Claude/Cursor 等 AI 助手里自动调用，补上插件/技能包很吃香。",
        "safety-privacy": "涉及电脑操作或敏感数据，默认“只看不改 / 隐私保护”会让人更放心。",
        "setup-packaging": "吐槽安装部署太麻烦，做“一键安装版 / 整合包”就能解决大量痛点。",
        "interop-porting": "早期玩家急求兼容更多硬件或导出格式，抢先适配就能承接流量。",
    },
}

# Backwards-compatible aliases
CLUSTER_LABELS_LITE = CLUSTER_LABELS_I18N["en"]
SIGNAL_PITCH_LITE = SIGNAL_PITCH_I18N["en"]


def _norm_lang(lang: str) -> str:
    code = (lang or "en").strip().lower()
    if code.startswith("zh"):
        return "zh"
    return "en"


def _md_escape(text: str, max_len: int = 120) -> str:
    cleaned = " ".join((text or "").replace("|", "\\|").split())
    if len(cleaned) > max_len:
        return cleaned[: max_len - 1] + "…"
    return cleaned


def _lite_stars(signal_score: float) -> str:
    if signal_score >= 92:
        return "⭐⭐⭐⭐⭐"
    if signal_score >= 82:
        return "⭐⭐⭐⭐"
    return "⭐⭐⭐"


def _lite_heat(stars_per_day: float, lang: str) -> str:
    if lang == "zh":
        if stars_per_day >= 1500:
            return "🔥 爆火"
        if stars_per_day >= 500:
            return "🚀 飙升"
        return "📈 走高"
    if stars_per_day >= 1500:
        return "🔥 Viral"
    if stars_per_day >= 500:
        return "🚀 Surging"
    return "📈 Rising"


def render_scan_json(
    *,
    since_date: str,
    clean: list[RepoAssessment],
    filtered: list[RepoAssessment],
    clusters: dict[str, int],
    opportunities: list[RepoOpportunity] | None = None,
    edition: str = "pro",
    lang: str = "en",
    risk_threshold: int = RISK_THRESHOLD,
) -> str:
    payload: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "since_date": since_date,
        "edition": edition,
        "lang": _norm_lang(lang),
        "risk_threshold": risk_threshold,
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


def render_scan_lite_markdown(
    *,
    since_date: str,
    clean: list[RepoAssessment],
    filtered: list[RepoAssessment],
    clusters: dict[str, int],
    opportunities: list[RepoOpportunity] | None = None,
    max_rows: int = 10,
    lang: str = "en",
) -> str:
    """Plain-language weekly digest for general readers, PMs, and creators (EN default / ZH)."""
    code = _norm_lang(lang)
    labels = CLUSTER_LABELS_I18N[code]
    pitches = SIGNAL_PITCH_I18N[code]
    total = len(clean) + len(filtered)

    if code == "zh":
        lines = [
            f"# 本周开源风向标（大众精选版 · {since_date} 起）",
            "",
            f"> 不用懂技术指标，30 秒看懂本周真热门：共扫描 **{total}** 个新项目，"
            f"挑出 **{len(clean)}** 个真实活跃项目，已自动帮你绕开 **{len(filtered)}** 个疑似刷星/引流假热榜。",
            "",
            "## 本周最火的 3 个方向",
            "",
        ]
    else:
        lines = [
            f"# Weekly Open-Source Pulse (Lite Edition · since `{since_date}`)",
            "",
            f"> Skip the jargon — 30-second roundup of real momentum: scanned **{total}** new repos, "
            f"surfaced **{len(clean)}** genuine breakouts, and filtered out **{len(filtered)}** suspected spam/star-farmed repos.",
            "",
            "## Top 3 Trending Themes",
            "",
        ]

    ranked_clusters = [(k, v) for k, v in clusters.items() if k != "general-oss"][:3]
    if not ranked_clusters:
        ranked_clusters = list(clusters.items())[:3]
    if ranked_clusters:
        for idx, (slug, count) in enumerate(ranked_clusters, start=1):
            label = labels.get(slug, slug)
            if code == "zh":
                lines.append(f"{idx}. **{label}** — 本周有 **{count}** 个高热度新项目扎堆")
            else:
                lines.append(f"{idx}. **{label}** — **{count}** high-momentum repos clustered this week")
    else:
        lines.append("_本周暂无明显扎堆方向。_" if code == "zh" else "_No strong theme cluster this week._")

    lines.extend(["", "## 值得一看的精选项目" if code == "zh" else "## Featured Breakouts", ""])
    if clean:
        for idx, r in enumerate(clean[:max_rows], start=1):
            cat = labels.get(r.clusters[0], labels["general-oss"])
            empty_desc = "暂无简介（建议点开项目主页查看说明）" if code == "zh" else "No description provided — open the repo to learn more."
            summary = _md_escape(r.description, 100) or empty_desc
            lines.append(
                f"### {idx}. [{r.full_name}]({r.url}) · {_lite_heat(r.stars_per_day, code)} · {_lite_stars(r.signal_score)}"
            )
            if code == "zh":
                lines.append(f"- **分类：** {cat} ｜ **收藏：** {r.stars:,} 人")
                lines.append(f"- **干什么用：** {summary}")
            else:
                lines.append(f"- **Category:** {cat} · **Stars:** {r.stars:,}")
                lines.append(f"- **What it does:** {summary}")
            lines.append("")
    else:
        lines.append("_暂无符合条件的热门项目。_" if code == "zh" else "_No projects matched your filters._")
        lines.append("")

    if opportunities:
        lines.extend(["", "## 抄作业灵感：大家都在吐槽什么？" if code == "zh" else "## Build Ideas: What Users Are Asking For", ""])
        any_opp = False
        for opp in opportunities:
            if not opp.top_signals:
                continue
            any_opp = True
            top_sig = opp.top_signals[0][0]
            pitch = pitches.get(top_sig, opp.angles[0])
            if code == "zh":
                lines.append(f"- **基于 `{opp.full_name}`**：{pitch}")
                if opp.evidence:
                    ev = opp.evidence[0]
                    lines.append(f"  - 原话线索：[#{ev.number} {_md_escape(ev.title, 70)}]({ev.url})")
            else:
                lines.append(f"- **Inspired by `{opp.full_name}`:** {pitch}")
                if opp.evidence:
                    ev = opp.evidence[0]
                    lines.append(f"  - Evidence: [#{ev.number} {_md_escape(ev.title, 70)}]({ev.url})")
        if not any_opp:
            lines.append(
                "_本周暂未扫到高频共性吐槽，可直接关注上方精选方向。_"
                if code == "zh"
                else "_No recurring complaint clusters detected this week — explore the themes above._"
            )
        lines.append("")

    if filtered:
        if code == "zh":
            lines.extend([
                "## 防坑小贴士",
                "",
                f"本周已为你静默屏蔽 **{len(filtered)}** 个异常项目（普遍特征：上千收藏却几乎没人真实下载/二开，或简介带引流短链）。"
                "如需查看详细拦截明细，可切换专业版（`--edition pro`）。",
            ])
        else:
            lines.extend([
                "## Anti-Spam Note",
                "",
                f"Quietly filtered out **{len(filtered)}** suspicious repos (e.g., thousands of stars with near-zero forks or shortened promo links). "
                "Run with `--edition pro` to inspect the full audit table.",
            ])

    return "\n".join(lines).rstrip() + "\n"


def render_scan_markdown(
    *,
    since_date: str,
    clean: list[RepoAssessment],
    filtered: list[RepoAssessment],
    clusters: dict[str, int],
    opportunities: list[RepoOpportunity] | None = None,
    show_filtered: bool = True,
    max_rows: int = 20,
    risk_threshold: int = RISK_THRESHOLD,
) -> str:
    """Full technical & audit report for engineers, builders, and analysts (Pro edition)."""
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines: list[str] = [
        f"# OSS Radar Weekly Report — Pro Edition (since `{since_date}`)",
        "",
        f"> Generated at `{ts}` · Scanned **{len(clean) + len(filtered)}** repos · "
        f"High-signal: **{len(clean)}** · Filtered noise/spam (`risk >= {risk_threshold}`): **{len(filtered)}**",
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
            lic = r.license if not r.warnings or "no_license" not in r.warnings else "None ⚠️"
            lines.append(
                f"| **{r.signal_score:.1f}** | [{r.full_name}]({r.url}) | {r.language} | "
                f"{r.stars:,} | {r.forks:,} | {r.fork_ratio * 100:.1f}% | {r.stars_per_day:,.1f} | "
                f"{lic} | {cluster_str} | {summary} |"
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


def render_opportunity_lite_markdown(opp: RepoOpportunity, *, lang: str = "en") -> str:
    """Plain-language opportunity brief for non-technical builders (EN default / ZH)."""
    code = _norm_lang(lang)
    pitches = SIGNAL_PITCH_I18N[code]

    if code == "zh":
        lines = [f"## `{opp.full_name}` · 大家都在吐槽什么？", ""]
        if opp.top_signals:
            for sig, _ in opp.top_signals[:3]:
                lines.append(f"- {pitches.get(sig, sig)}")
        else:
            lines.append("- 暂时没有高频共性吐槽，建议直接体验项目并查看最新评论区。")
        if opp.evidence:
            lines.extend(["", "### 真实反馈线索"])
            for ev in opp.evidence[:3]:
                lines.append(f"- [#{ev.number} {_md_escape(ev.title, 85)}]({ev.url})（{ev.comments} 条讨论）")
        return "\n".join(lines).rstrip() + "\n"

    lines = [f"## `{opp.full_name}` · What Users Are Asking For", ""]
    if opp.top_signals:
        for sig, _ in opp.top_signals[:3]:
            lines.append(f"- {pitches.get(sig, sig)}")
    else:
        lines.append("- No recurring gap signals detected yet — check recent Discussions or comments manually.")
    if opp.evidence:
        lines.extend(["", "### Real Feedback Links"])
        for ev in opp.evidence[:3]:
            lines.append(f"- [#{ev.number} {_md_escape(ev.title, 85)}]({ev.url}) ({ev.comments} comments)")
    return "\n".join(lines).rstrip() + "\n"


def render_opportunity_markdown(opp: RepoOpportunity) -> str:
    """Detailed evidence-backed opportunity brief (Pro edition)."""
    lines = [f"## Opportunity Brief: `{opp.full_name}` ({opp.issues_inspected} open issues scanned)", ""]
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
