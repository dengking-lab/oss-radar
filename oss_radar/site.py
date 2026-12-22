"""Zero-dependency static HTML dashboard generator for GitHub Pages (Lite/Pro + EN/ZH i18n)."""

from __future__ import annotations

import html
import json
from datetime import datetime, timezone
from typing import Any

from .opportunities import RepoOpportunity
from .report import CLUSTER_LABELS_I18N, SIGNAL_PITCH_I18N
from .scoring import RISK_THRESHOLD, RepoAssessment


def render_board_html(
    *,
    since_date: str,
    clean: list[RepoAssessment],
    filtered: list[RepoAssessment],
    clusters: dict[str, int],
    opportunities: list[RepoOpportunity] | None = None,
    risk_threshold: int = RISK_THRESHOLD,
    repo_url: str = "https://github.com/dengking-lab/oss-radar",
    default_lang: str = "en",
) -> str:
    """Render a self-contained, CDN-free static HTML board with Lite/Pro and EN/ZH switchers."""
    generated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    norm_lang = "zh" if (default_lang or "en").strip().lower().startswith("zh") else "en"
    data: dict[str, Any] = {
        "generated_utc": generated_utc,
        "since_date": since_date,
        "default_lang": norm_lang,
        "risk_threshold": risk_threshold,
        "repo_url": repo_url,
        "cluster_labels": CLUSTER_LABELS_I18N,
        "signal_pitches": SIGNAL_PITCH_I18N,
        "clusters": clusters,
        "clean": [r.to_dict() for r in clean],
        "filtered": [r.to_dict() for r in filtered],
        "opportunities": [o.to_dict() for o in (opportunities or [])],
    }
    safe_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    safe_repo_url = html.escape(repo_url, quote=True)

    return f"""<!DOCTYPE html>
<html lang="{norm_lang}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>OSS Radar — Weekly Anti-Spam GitHub Trending Board</title>
  <meta name="description" content="Zero-dependency GitHub trending opportunity radar: filters star-farming spam, clusters weekly trends, and mines real open issues." />
  <style>
    :root {{
      --bg: #f8fafc; --card: #ffffff; --border: #e2e8f0;
      --fg: #0f172a; --muted: #64748b; --subtle: #f1f5f9;
      --primary: #2563eb; --primary-fg: #ffffff;
      --ok: #15803d; --ok-bg: #dcfce7;
      --bad: #b91c1c; --bad-bg: #fee2e2;
      --warn: #b45309; --warn-bg: #fef3c7;
      --link: #1d4ed8;
    }}
    @media (prefers-color-scheme: dark) {{
      :root {{
        --bg: #0b1120; --card: #111827; --border: #1f2937;
        --fg: #f1f5f9; --muted: #94a3b8; --subtle: #1e293b;
        --primary: #3b82f6; --primary-fg: #0b1120;
        --ok: #4ade80; --ok-bg: rgba(74, 222, 128, 0.14);
        --bad: #f87171; --bad-bg: rgba(248, 113, 113, 0.14);
        --warn: #fbbf24; --warn-bg: rgba(251, 191, 36, 0.14);
        --link: #60a5fa;
      }}
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Noto Sans SC", sans-serif;
      background: var(--bg); color: var(--fg); line-height: 1.5; font-size: 14px;
    }}
    a {{ color: var(--link); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .wrap {{ max-width: 1080px; margin: 0 auto; padding: 24px 16px 48px; }}
    header {{ display: flex; flex-wrap: wrap; gap: 16px; justify-content: space-between; align-items: flex-start; padding-bottom: 18px; border-bottom: 1px solid var(--border); }}
    h1 {{ margin: 0; font-size: 24px; letter-spacing: -0.02em; }}
    .subtitle {{ margin: 4px 0 0; color: var(--muted); font-size: 14px; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
    .seg {{ display: inline-flex; padding: 3px; border: 1px solid var(--border); border-radius: 10px; background: var(--subtle); }}
    .seg button {{
      border: 0; background: transparent; color: var(--muted); padding: 6px 11px; border-radius: 7px;
      font-size: 13px; font-weight: 600; cursor: pointer; white-space: nowrap;
    }}
    .seg button.active {{ background: var(--primary); color: var(--primary-fg); }}
    .btn-link {{
      display: inline-flex; align-items: center; padding: 7px 12px; border-radius: 8px;
      border: 1px solid var(--border); background: var(--card); color: var(--fg); font-size: 13px; font-weight: 500;
    }}
    .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin: 18px 0; }}
    .kpi {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 14px 16px; }}
    .kpi-label {{ color: var(--muted); font-size: 12px; }}
    .kpi-val {{ font-size: 26px; font-weight: 700; font-variant-numeric: tabular-nums; margin-top: 2px; }}
    .ok {{ color: var(--ok); }} .bad {{ color: var(--bad); }}
    .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px; margin-bottom: 16px; }}
    .card h2 {{ margin: 0 0 12px; font-size: 16px; }}
    .chips {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; }}
    .chip {{
      border: 1px solid var(--border); background: var(--subtle); color: var(--fg);
      border-radius: 999px; padding: 4px 11px; font-size: 12px; cursor: pointer;
    }}
    .chip.active {{ background: var(--primary); color: var(--primary-fg); border-color: transparent; }}
    .search {{
      width: 100%; max-width: 360px; padding: 8px 11px; border: 1px solid var(--border);
      border-radius: 8px; background: var(--bg); color: var(--fg); font-size: 13px; margin-bottom: 12px;
    }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 12px; }}
    .repo-card {{ border: 1px solid var(--border); border-radius: 10px; padding: 14px; background: var(--bg); display: flex; flex-direction: column; gap: 6px; }}
    .row {{ display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }}
    .badge {{ font-size: 12px; padding: 2px 8px; border-radius: 999px; font-weight: 600; background: var(--subtle); color: var(--fg); }}
    .badge-ok {{ background: var(--ok-bg); color: var(--ok); }}
    .badge-bad {{ background: var(--bad-bg); color: var(--bad); }}
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; }}
    .meta {{ color: var(--muted); font-size: 12px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    .table-wrap {{ overflow-x: auto; }}
    th, td {{ text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--border); vertical-align: top; }}
    th {{ color: var(--muted); font-size: 12px; font-weight: 600; white-space: nowrap; }}
    .num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
    .opp {{ border-left: 3px solid var(--primary); padding: 10px 14px; margin-bottom: 10px; background: var(--bg); border-radius: 0 8px 8px 0; }}
    .hidden {{ display: none; }}
    footer {{ text-align: center; color: var(--muted); font-size: 12px; margin-top: 28px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>OSS Radar</h1>
        <p class="subtitle" id="header-sub"></p>
      </div>
      <div class="controls">
        <div class="seg" role="group" aria-label="Language switcher">
          <button id="lang-en" type="button">EN</button>
          <button id="lang-zh" type="button">中文</button>
        </div>
        <div class="seg" role="tablist" aria-label="Edition switcher">
          <button id="btn-lite" type="button">Lite</button>
          <button id="btn-pro" type="button">Pro</button>
        </div>
        <a class="btn-link" href="{safe_repo_url}" target="_blank" rel="noopener">GitHub</a>
      </div>
    </header>

    <section class="kpis" id="kpis"></section>

    <section class="card">
      <h2 id="clusters-title"></h2>
      <div class="chips" id="cluster-chips"></div>
      <input class="search" id="search" type="search" />
      <div id="lite-list" class="grid"></div>
      <div id="pro-list" class="table-wrap hidden"></div>
    </section>

    <section class="card" id="opp-section">
      <h2 id="opp-title"></h2>
      <div id="opp-body"></div>
    </section>

    <section class="card" id="audit-section">
      <h2 id="audit-title"></h2>
      <div id="audit-body"></div>
    </section>

    <footer id="footer-line"></footer>
  </div>

  <script id="radar-data" type="application/json">{safe_json}</script>
  <script>
    const DATA = JSON.parse(document.getElementById("radar-data").textContent);

    const UI = {{
      en: {{
        liteBtn: "Lite",
        proBtn: "Pro",
        subLite: (d) => `Weekly Open-Source Pulse (since ${{d}}) · Plain-language, anti-spam, 30-second digest`,
        subPro: (d, t) => `Weekly Trending & Anti-Spam Audit (since ${{d}}) · Full metrics, risk >= ${{t}} filtered`,
        kpisLite: ["Repos Scanned", "Genuine Breakouts", "Spam Filtered", "Lookback Since"],
        kpisPro: ["Scanned Repos", "High-Signal Repos", "Filtered Noise/Spam", "Lookback Since"],
        clustersLite: "Trending Themes & Featured Repos",
        clustersPro: "Trend Clusters & High-Signal Repositories",
        all: "All",
        searchPlaceholder: "Search repo, description, language...",
        heat: (spd) => spd >= 1500 ? "🔥 Viral" : spd >= 500 ? "🚀 Surging" : "📈 Rising",
        starsFmt: (n) => `${{n.toLocaleString()}} stars`,
        emptyDesc: "No description provided — open the repo to learn more.",
        emptyMatch: "No repositories matched your filter.",
        oppLite: "Build Ideas: What Users Are Asking For",
        oppPro: "Issue-Driven MVP Opportunities",
        issuesScanned: (n) => `${{n}} open issues scanned`,
        evidencePrefix: "Evidence:",
        commentsFmt: (n) => `${{n}} comments`,
        noSignals: "No standard gap signals triggered.",
        auditLiteTitle: "Anti-Spam Note",
        auditLiteBody: (n) => `Quietly filtered out <strong class="bad">${{n}}</strong> suspicious repos (e.g., thousands of stars with near-zero forks or shortened promo links). Switch to <strong>Pro</strong> to inspect the full audit table.`,
        auditProTitle: (t) => `Filtered Noise / Star-Farming Audit (risk >= ${{t}})`,
        auditEmpty: "No suspicious repositories caught in this run.",
        footer: (url, ts) => `Generated automatically by <a href="${{url}}" target="_blank" rel="noopener">oss-radar</a> · Zero dependencies · MIT License · Updated ${{ts}}`,
      }},
      zh: {{
        liteBtn: "大众版 Lite",
        proBtn: "专业版 Pro",
        subLite: (d) => `每周开源风向标（${{d}} 起）· 去术语、防刷星、30 秒看懂真热门`,
        subPro: (d, t) => `每周趋势与反刷星审计（${{d}} 起）· 全量量化指标，拦截 risk >= ${{t}}`,
        kpisLite: ["本周扫描新项目", "真实高热度项目", "已绕开刷星/假榜", "数据起始日期"],
        kpisPro: ["扫描仓库总数", "高信号仓库", "已拦截噪音/刷星", "回溯起始日期"],
        clustersLite: "本周热门方向与精选项目",
        clustersPro: "趋势赛道簇与高信号仓库",
        all: "全部",
        searchPlaceholder: "搜索仓库、简介、语言...",
        heat: (spd) => spd >= 1500 ? "🔥 爆火" : spd >= 500 ? "🚀 飙升" : "📈 走高",
        starsFmt: (n) => `收藏 ${{n.toLocaleString()}} 人`,
        emptyDesc: "暂无简介，点击项目主页查看详情。",
        emptyMatch: "没有匹配的仓库。",
        oppLite: "抄作业灵感：大家都在吐槽什么？",
        oppPro: "基于高赞 Issue 的 MVP 机会挖掘",
        issuesScanned: (n) => `已扫描 ${{n}} 个 Open Issue`,
        evidencePrefix: "原话线索：",
        commentsFmt: (n) => `${{n}} 条讨论`,
        noSignals: "未触发标准痛点关键词。",
        auditLiteTitle: "防坑小贴士",
        auditLiteBody: (n) => `本周已自动为你屏蔽 <strong class="bad">${{n}}</strong> 个异常仓库（上千收藏却几乎零二开/零代码，或简介含引流短链）。切换右上角「专业版 Pro」可查看完整拦截明细。`,
        auditProTitle: (t) => `刷星与噪音拦截审计（risk >= ${{t}}）`,
        auditEmpty: "本轮未发现可疑刷星仓库。",
        footer: (url, ts) => `由 <a href="${{url}}" target="_blank" rel="noopener">oss-radar</a> 自动生成 · 零依赖 · MIT 协议 · 更新于 ${{ts}}`,
      }},
    }};

    function detectInitialLang() {{
      const params = new URLSearchParams(window.location.search);
      const qLang = (params.get("lang") || "").toLowerCase();
      if (qLang.startsWith("zh")) return "zh";
      if (qLang.startsWith("en")) return "en";
      try {{
        const saved = localStorage.getItem("oss_radar_lang");
        if (saved === "en" || saved === "zh") return saved;
      }} catch {{}}
      if ((navigator.language || "").toLowerCase().startsWith("zh") && DATA.default_lang === "zh") return "zh";
      return DATA.default_lang === "zh" ? "zh" : "en";
    }}

    let lang = detectInitialLang();
    let edition = "lite";
    let activeCluster = "ALL";
    let query = "";

    const esc = (s) => String(s || "").replace(/[&<>"']/g, (m) => ({{ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }}[m]));
    const starsLabel = (score) => score >= 92 ? "⭐⭐⭐⭐⭐" : score >= 82 ? "⭐⭐⭐⭐" : "⭐⭐⭐";
    const clusterName = (slug) => (DATA.cluster_labels[lang] && DATA.cluster_labels[lang][slug]) || slug;

    function render() {{
      const t = UI[lang];
      document.documentElement.lang = lang;
      document.getElementById("lang-en").classList.toggle("active", lang === "en");
      document.getElementById("lang-zh").classList.toggle("active", lang === "zh");
      document.getElementById("btn-lite").textContent = t.liteBtn;
      document.getElementById("btn-pro").textContent = t.proBtn;
      document.getElementById("btn-lite").classList.toggle("active", edition === "lite");
      document.getElementById("btn-pro").classList.toggle("active", edition === "pro");
      document.getElementById("search").placeholder = t.searchPlaceholder;
      document.getElementById("footer-line").innerHTML = t.footer(esc(DATA.repo_url), esc(DATA.generated_utc));

      document.getElementById("header-sub").textContent = edition === "lite"
        ? t.subLite(DATA.since_date)
        : t.subPro(DATA.since_date, DATA.risk_threshold);

      const total = DATA.clean.length + DATA.filtered.length;
      const kpiLabels = edition === "lite" ? t.kpisLite : t.kpisPro;
      document.getElementById("kpis").innerHTML = [
        [kpiLabels[0], total, ""],
        [kpiLabels[1], DATA.clean.length, "ok"],
        [kpiLabels[2], DATA.filtered.length, "bad"],
        [kpiLabels[3], DATA.since_date, ""],
      ].map(([lbl, val, cls]) => `<div class="kpi"><div class="kpi-label">${{esc(lbl)}}</div><div class="kpi-val ${{cls}}">${{esc(val)}}</div></div>`).join("");

      const clusterEntries = Object.entries(DATA.clusters);
      document.getElementById("clusters-title").textContent = edition === "lite" ? t.clustersLite : t.clustersPro;
      document.getElementById("cluster-chips").innerHTML = [
        ["ALL", DATA.clean.length],
        ...clusterEntries,
      ].map(([slug, cnt]) => {{
        const label = slug === "ALL"
          ? `${{t.all}} (${{cnt}})`
          : (edition === "lite" ? `${{clusterName(slug)}} (${{cnt}})` : `${{slug}} (${{cnt}})`);
        return `<button class="chip ${{activeCluster === slug ? "active" : ""}}" data-cluster="${{esc(slug)}}">${{esc(label)}}</button>`;
      }}).join("");

      document.querySelectorAll(".chip").forEach((el) => {{
        el.addEventListener("click", () => {{ activeCluster = el.dataset.cluster; render(); }});
      }});

      const q = query.trim().toLowerCase();
      const rows = DATA.clean.filter((r) => {{
        if (activeCluster !== "ALL" && !r.clusters.includes(activeCluster)) return false;
        if (!q) return true;
        return `${{r.full_name}} ${{r.description}} ${{r.language}} ${{r.clusters.join(" ")}}`.toLowerCase().includes(q);
      }});

      const liteEl = document.getElementById("lite-list");
      const proEl = document.getElementById("pro-list");
      if (edition === "lite") {{
        liteEl.classList.remove("hidden");
        proEl.classList.add("hidden");
        liteEl.innerHTML = rows.length ? rows.map((r) => `
          <article class="repo-card">
            <div class="row">
              <a href="${{esc(r.url)}}" target="_blank" rel="noopener"><strong>${{esc(r.full_name)}}</strong></a>
              <span class="badge">${{t.heat(r.stars_per_day)}}</span>
            </div>
            <div class="meta">${{esc(clusterName(r.clusters[0]))}} · ${{starsLabel(r.signal_score)}} · ${{t.starsFmt(r.stars)}}</div>
            <div>${{esc(r.description || t.emptyDesc)}}</div>
          </article>
        `).join("") : `<p class="meta">${{esc(t.emptyMatch)}}</p>`;
      }} else {{
        liteEl.classList.add("hidden");
        proEl.classList.remove("hidden");
        proEl.innerHTML = rows.length ? `<table>
          <thead><tr><th>Score</th><th>Repo</th><th>Lang / Lic</th><th class="num">★</th><th class="num">Fork%</th><th class="num">★/day</th><th>Clusters</th><th>Summary</th></tr></thead>
          <tbody>${{rows.map((r) => `
            <tr>
              <td class="num ok"><strong>${{r.signal_score.toFixed(1)}}</strong></td>
              <td><a href="${{esc(r.url)}}" target="_blank" rel="noopener" class="mono">${{esc(r.full_name)}}</a></td>
              <td class="mono">${{esc(r.language)}} / ${{esc(r.license)}}</td>
              <td class="num mono">${{r.stars.toLocaleString()}}</td>
              <td class="num mono">${{(r.fork_ratio * 100).toFixed(1)}}%</td>
              <td class="num mono">${{r.stars_per_day.toLocaleString()}}</td>
              <td class="mono">${{r.clusters.slice(0, 3).map((c) => esc(c)).join(", ")}}</td>
              <td>${{esc(r.description || "(no description)")}}</td>
            </tr>`).join("")}}</tbody>
        </table>` : `<p class="meta">${{esc(t.emptyMatch)}}</p>`;
      }}

      const oppSec = document.getElementById("opp-section");
      if (!DATA.opportunities.length) {{
        oppSec.classList.add("hidden");
      }} else {{
        oppSec.classList.remove("hidden");
        document.getElementById("opp-title").textContent = edition === "lite" ? t.oppLite : t.oppPro;
        document.getElementById("opp-body").innerHTML = DATA.opportunities.map((o) => {{
          if (edition === "lite") {{
            const topSig = o.top_signals.length ? o.top_signals[0].signal : "";
            const pitch = topSig ? ((DATA.signal_pitches[lang] && DATA.signal_pitches[lang][topSig]) || o.angles[0]) : o.angles[0];
            const ev = o.evidence[0];
            return `<div class="opp">
              <strong>${{esc(o.full_name)}}</strong>
              <p style="margin:4px 0;">${{esc(pitch)}}</p>
              ${{ev ? `<div class="meta">${{t.evidencePrefix}} <a href="${{esc(ev.url)}}" target="_blank" rel="noopener">#${{ev.number}} ${{esc(ev.title)}}</a> (${{t.commentsFmt(ev.comments)}})</div>` : ""}}
            </div>`;
          }}
          return `<div class="opp">
            <div class="row">
              <strong>${{esc(o.full_name)}}</strong>
              <span class="meta mono">${{t.issuesScanned(o.issues_inspected)}}</span>
            </div>
            <div style="margin:6px 0;" class="mono">${{o.top_signals.map((s) => `<span class="badge badge-ok" style="margin-right:4px;">${{esc(s.signal)}}: ${{s.hits}}</span>`).join("") || `<span class="meta">${{esc(t.noSignals)}}</span>`}}</div>
            <ul style="margin:6px 0 8px; padding-left:18px;">${{o.angles.map((a) => `<li>${{esc(a)}}</li>`).join("")}}</ul>
            ${{o.evidence.slice(0, 3).map((ev) => `<div class="meta">• <a href="${{esc(ev.url)}}" target="_blank" rel="noopener">#${{ev.number}} ${{esc(ev.title)}}</a> (👍 ${{ev.reactions_plus1}} · 💬 ${{ev.comments}})</div>`).join("")}}
          </div>`;
        }}).join("");
      }}

      const auditTitle = document.getElementById("audit-title");
      const auditBody = document.getElementById("audit-body");
      if (edition === "lite") {{
        auditTitle.textContent = t.auditLiteTitle;
        auditBody.innerHTML = `<p style="margin:0; color:var(--muted);">${{t.auditLiteBody(DATA.filtered.length)}}</p>`;
      }} else {{
        auditTitle.textContent = t.auditProTitle(DATA.risk_threshold);
        auditBody.innerHTML = DATA.filtered.length ? `<div class="table-wrap"><table>
          <thead><tr><th class="num">Risk</th><th>Repo</th><th class="num">★</th><th class="num">Fork%</th><th>Reasons</th></tr></thead>
          <tbody>${{DATA.filtered.map((r) => `
            <tr>
              <td class="num"><span class="badge badge-bad mono">${{r.risk_score}}</span></td>
              <td class="mono">${{esc(r.full_name)}}</td>
              <td class="num mono">${{r.stars.toLocaleString()}}</td>
              <td class="num mono bad">${{(r.fork_ratio * 100).toFixed(2)}}%</td>
              <td class="mono">${{r.risk_reasons.map((x) => esc(x)).join(", ")}}</td>
            </tr>`).join("")}}</tbody>
        </table></div>` : `<p class="meta">${{esc(t.auditEmpty)}}</p>`;
      }}
    }}

    function setLang(next) {{
      lang = next;
      try {{ localStorage.setItem("oss_radar_lang", next); }} catch {{}}
      render();
    }}

    document.getElementById("lang-en").addEventListener("click", () => setLang("en"));
    document.getElementById("lang-zh").addEventListener("click", () => setLang("zh"));
    document.getElementById("btn-lite").addEventListener("click", () => {{ edition = "lite"; render(); }});
    document.getElementById("btn-pro").addEventListener("click", () => {{ edition = "pro"; render(); }});
    document.getElementById("search").addEventListener("input", (e) => {{ query = e.target.value; render(); }});
    render();
  </script>
</body>
</html>
"""
