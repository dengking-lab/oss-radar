<div align="center">

# oss-radar

**一条零依赖命令：拦截刷星假热榜（`2,865★ / 0 Fork`），从爆款开源仓库的真实 Issue 里挖掘下一个 MVP 机会。**

[English](README.md) · **简体中文** · [公开每周看板 (GitHub Pages)](https://dengking-lab.github.io/oss-radar/?lang=zh) · [大众版样稿](examples/weekly-2026-12-20-lite-zh.md) · [专业版样稿](examples/weekly-2026-12-20.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab.svg)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0-16a34a.svg)](#快速开始)

</div>

---

原始 GitHub 排行榜噪音越来越大：零 Fork 刷星克隆、短链引流垃圾库和老牌大仓库掩盖了真正的趋势信号——而且**永远不会告诉你下一个差异化机会在哪里**。

**`oss-radar` 采用「单仓双面 + 全球化双语」设计：**
- **默认英文面向全球 + 一键切中文（`EN | 中文`）**：GitHub Pages 看板和 CLI 默认输出英文，加 `--lang zh` 或访问 `?lang=zh` 即可切换简体中文。
- **对外阅读层（大众版 Lite / GitHub Pages）**：零登录、免部署、每周自动更新的可视化看板与 30 秒白话摘要，面向泛科技读者、产品经理与创作者。
- **硬核内核层（专业版 Pro / CLI + MCP + Skill）**：全量量化指标、透明反刷星规则审计、可调阈值和证据级 Issue 挖掘，面向工程师与 AI Agent 工作流。

## 真实战果（2026-12-14 ～ 12-20 实测）

扫描本周 Top 25 新建仓库的真实结果：

| 原始榜单里混入的仓库 | `oss-radar` 的处理结果 |
| --- | --- |
| `ChipBeeRegister/Lossless-Scaling-2026`（0.3 天 **2,865★ / 0 Fork**） | **自动拦截（Risk 105）** — `extreme_low_fork_ratio(0.00%)`、`fresh_zero_fork_spike` |
| `IA-pour-adultes/ai-best-video-tool`（**1,241★ / 0 Fork**，含 `tinyurl.com`） | **自动拦截（Risk 180）** — `url_shortener_in_description`、`external_link_without_code` |
| `stefaniaeth2/uncensored-ai-photo-video-generator`（**1,446★ / 2 Fork**） | **自动拦截（Risk 185）** — `spam_marketing_language`、`fresh_zero_fork_spike` |
| `walidboulanouar/freefall`（**36.4k★ / 6.2k Fork**，MIT） | **高信号放行（Score 98.0）** → 挖出高赞痛点：`#63 Windows and Linux: help wanted`（115 条讨论，`cross-platform`） |

查看完整样稿：[大众精选版](examples/weekly-2026-12-20-lite-zh.md) · [专业分析版](examples/weekly-2026-12-20.md)。

---

## 大众版 vs. 专业版

| 维度 | 大众版（`--edition lite`） | 专业版（`--edition pro`） |
| --- | --- | --- |
| **面向人群** | 泛科技爱好者、产品经理、内容创作者、副业玩家 | 工程师、开源作者、AI 架构师、VC / 技术投研 |
| **阅读方式** | 30 秒看懂：星级推荐 + 🔥热度标签 + 易懂分类 | 全量量化表：`Score`、`Fork%`、`★/day`、`License` 与簇标签 |
| **刷星过滤** | 静默屏蔽并附一句防坑小贴士 | 完整审计表 + 规则明细 + `--risk-threshold` 可调阈值 |
| **机会挖掘** | 翻译成“大家在吐槽什么 → 你可以做什么” | 加权痛点信号频次 + 原始 Issue 链接 + JSON 导出 |
| **交付形态** | 免登录 GitHub Pages 看板 / 适合周刊与群聊转发 | CLI + stdio MCP Server + Agent Skill + GitHub Actions |

---

## 快速开始

仅需 Python 3.10+，**零第三方依赖**。默认复用本机 `gh` 登录态，也支持 `GITHUB_TOKEN` + 标准库 `urllib`。

```bash
git clone https://github.com/dengking-lab/oss-radar.git
cd oss-radar

# 大众精选版：中文大白话周报（不加 --lang 默认输出英文）
python3 -m oss_radar scan --edition lite --lang zh --days 7 --limit 25 --mine-issues 4

# 专业分析版：完整指标、审计表与自定义阈值
python3 -m oss_radar scan --edition pro --days 7 --limit 25 --risk-threshold 40 --min-signal 80 --mine-issues 4

# 一键生成无外部 CDN 依赖的静态公开看板（内置 EN/中文 与 Lite/Pro 切换）
python3 -m oss_radar scan --format html --lang zh --days 7 --limit 30 --mine-issues 5 --output _site/index.html

# 单独深挖某个爆款仓库的 Open Issue 机会点
python3 -m oss_radar opportunities walidboulanouar/freefall --edition lite --lang zh

# 体检单个仓库是否存在刷星风险
python3 -m oss_radar audit walidboulanouar/freefall
```

---

## MCP 与 Agent Skill

在 Claude Code / Codex / Cursor / Antigravity 中挂载 stdio MCP Server：

```json
{
  "mcpServers": {
    "oss-radar": {
      "command": "python3",
      "args": ["-m", "oss_radar", "mcp"],
      "cwd": "/path/to/oss-radar"
    }
  }
}
```

也可直接将 [`skills/oss-radar/`](skills/oss-radar/SKILL.md) 复制到你的 Agent 技能目录使用。

---

## 自动周更与 GitHub Pages 看板

仓库自带 [`.github/workflows/weekly-radar.yml`](.github/workflows/weekly-radar.yml)，每周一 `17:00 UTC`（太平洋时间周一早 `09:00`）自动生成双版周报并部署公开看板。Fork 后只需在仓库 **Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions** 即可开启。

## 测试与协议

```bash
python3 -m unittest discover -s tests -v
```

## 所属零依赖 Agent 可靠性三件套

- [oss-radar](https://github.com/dengking-lab/oss-radar) — 过滤刷星假热榜、从真实 Issue 挖掘机会
- [skill-guard](https://github.com/dengking-lab/skill-guard) — 审计与转换 `SKILL.md` / `AGENTS.md` / `.mdc`
- [mcp-doctor](https://github.com/dengking-lab/mcp-doctor) — MCP Server 健康体检、测速与工具投毒检测

开源协议：[MIT](LICENSE)
