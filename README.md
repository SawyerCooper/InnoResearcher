<div align="center">

<img src="docs/assets/innoresearcher-logo.svg" alt="InnoResearcher Logo" width="56" height="56" />

# InnoResearcher

**Evidence-Grounded Deep Research Agent with Sequential Rolling-Manuscript Synthesis**

*Shanghai Institute of AI for Education (iAIE), East China Normal University (ECNU)*  
*Part of the [「启创·InnoSpark」 Intelligent Education Ecosystem](https://innospark.cn/)*

[![Project Page](https://img.shields.io/badge/Project_Page-Live_Showcase-525ef4?style=for-the-badge)](https://sawyercooper.github.io/InnoResearcher/)
[![Chinese Page](https://img.shields.io/badge/中文主页-InnoResearcher-7882ff?style=for-the-badge)](https://sawyercooper.github.io/InnoResearcher/?lang=zh)
[![Backbone](https://img.shields.io/badge/Backbone-DeepSeek--V4.1--Flash-2563eb?style=for-the-badge)](#drb1-corpus-profile)
[![License](https://img.shields.io/badge/License-Apache_2.0-0d946e?style=for-the-badge)](LICENSE)

<p>
  <strong>English</strong> &nbsp;|&nbsp;
  <a href="README_zh.md">简体中文</a> &nbsp;·&nbsp;
  <a href="#quick-start">Quick Start</a> &nbsp;·&nbsp;
  <a href="#system-architecture">Architecture</a> &nbsp;·&nbsp;
  <a href="#drb1-corpus-profile">Corpus Profile</a> &nbsp;·&nbsp;
  <a href="#curated-reports">Curated Reports</a> &nbsp;·&nbsp;
  <a href="#repository-layout">Files</a>
</p>

</div>

---

| **183.1** | **360.9** | **22 Domains** | **DeepSeek-V4.1-Flash** |
| :---: | :---: | :---: | :---: |
| Mean unique verified sources per report (`69–369`) | Mean structured evidence cards per report (`18,308` refs) | Balanced bilingual coverage (`50 EN` · `50 ZH`) | Lightweight backbone · Strict whitelist grounding (`0` leaks) |

## Overview

**InnoResearcher (`DeepSeek-V4.1-Flash`)** is an open-source, evidence-grounded Deep Research Agent developed at the **Shanghai Institute of AI for Education (iAIE), East China Normal University**. Built to unlock high evidence density and publication-grade synthesis on a lightweight Flash model, InnoResearcher separates initial web reconnaissance, structured evidence harvesting, sequential rolling-manuscript writing, and citation-preserving diff-patch refinement under a strict source-registry whitelist.

This repository provides the runnable **five-stage `innoresearcher` Python engine** (`src/innoresearcher/`), the **DeepResearch Bench (DRB1)** 100-task submission artifact ([`data/InnoResearcher_DeepSeek-V4.1-Flash.jsonl`](data/InnoResearcher_DeepSeek-V4.1-Flash.jsonl)), all **100 standalone Markdown reports** ([`reports/en/`](reports/en/) & [`reports/zh/`](reports/zh/)), and the interactive **GitHub Pages showcase** ([sawyercooper.github.io/InnoResearcher](https://sawyercooper.github.io/InnoResearcher/)).

> [!NOTE]
> **Official DRB1 (GPT-5.5 RACE) Evaluation Status:** *Verification In Progress.*  
> The complete 100-task submission has been delivered to the DeepResearch Bench team for independent 3-run `GPT-5.5` RACE evaluation. Verified official scores will be updated here and on the [project website](https://sawyercooper.github.io/InnoResearcher/) immediately upon confirmation.

---

## Quick Start

InnoResearcher requires **Python 3.12+** and [`uv`](https://docs.astral.sh/uv/) (works with any OpenAI-compatible LLM endpoint such as DeepSeek, OpenAI, OpenRouter, or vLLM):

```bash
# 1. Install dependencies
uv sync

# 2. Configure API credentials
cp .env.example .env
# Edit .env and set LLM_BASE_URL, LLM_API_KEY, and optionally EXA_API_KEY

# 3. Verify configuration, adapters, and connectivity
uv run innoresearcher doctor --config configs/default.yaml --env-file .env

# 4. Run an end-to-end research report (sequential rolling-manuscript mode by default)
uv run innoresearcher run \
  "Compare utility-scale LFP and sodium-ion grid storage economics in 2025." \
  --config configs/default.yaml \
  --env-file .env \
  --depth quick
```

**Options at a glance:**
- `--write-mode sequential|parallel`: Switch between rolling-manuscript sequential synthesis (`sequential`, default) and concurrent section drafting (`parallel`).
- `--depth quick|standard|deep`: Control multi-round retrieval depth and search budgets.
- `--from-jsonl <path> --id <n> --export-drb <out.jsonl>`: Load a task from a DRB-format JSONL file and export `{id, prompt, article}`.
- Offline smoke verification without API keys: `uv run innoresearcher doctor --config configs/default.yaml --skip-live` and `uv sync --extra dev && uv run pytest -q`.

---

## System Architecture

<p align="center">
  <img src="docs/assets/architecture-en.svg" alt="InnoResearcher End-to-End Evidence-Grounded Architecture" width="100%" />
</p>

| Phase | Core Mechanism | Key Engineering Design Choice |
| :--- | :--- | :--- |
| **01 · Adaptive Planning & Scout** *(Stage 1)* | **Scout-First Query Decomposition** — performs lightweight live web reconnaissance before defining analytical dimensions, scope boundaries, and initial search queries. | **No rigid pre-search entity lock**: lets real source availability shape the research frame instead of hallucinating fixed checklists before retrieval. |
| **02 · Evidence Hunting & Routing** *(Stages 2–3)* | **Multi-Round Hunter + Saturation Gate** — fail-open web & PDF ingestion extracts structured evidence cards (`[S:12hex]` + metrics + provenance), then ranks `Primary` & `Supporting` cards per chapter via **BM25**. | **Structured evidence routing**: keeps hundreds of verified sources accessible to each chapter (`360.9` cards/task) without lossy corpus summarization or context overflow. |
| **03 · Rolling Synthesis & Polish** *(Stages 4–5)* | **Sequential Rolling-Manuscript Writer + Targeted Diff-Patch Editor** — drafts chapters sequentially (`§1 → §2 → §3`) with prior manuscript visibility, followed by localized diff-patch edits locked to the citation whitelist. | **Coherence without citation drift**: prevents siloed cross-chapter repetition while preserving comparison tables and guaranteeing zero dropped unique citations. |

---

## DRB1 Corpus Profile

Across all 100 PhD-level tasks in DeepResearch Bench (`50` English + `50` Chinese), InnoResearcher maintains nearly identical retrieval and grounding depth in both languages:

| Metric | English (`n = 50`) | Chinese (`n = 50`) | All Tasks (`n = 100`) |
| :--- | :---: | :---: | :---: |
| **Unique Verified Sources / Report** *(mean / median)* | `180.0` / `180` *(69–279)* | `186.1` / `181` *(87–369)* | **`183.1` / `180`** *(69–369)* |
| **Structured Evidence Cards / Report** *(mean / median)* | `352.9` / `346` *(162–555)* | `368.9` / `356` *(166–738)* | **`360.9` / `348`** *(162–738)* |
| **Report Body Length** *(mean / median chars)* | `156,141` / `149,564` | `53,853` / `51,718` | **`104,997` / `81,205`** |
| **Total Registered Reference Entries** | — | — | **`18,308`** |
| **Citation Whitelist Integrity** *(leaks / editor errors)* | `0` / `0` | `0` / `0` | **`0` / `0`** *(mean reward `0.9999`)* |

<details>
<summary><strong>Explore Full 22-Domain Breakdown (100 Tasks)</strong></summary>

| Domain | Tasks | Avg. Unique Sources | Avg. Evidence Cards | Avg. Body Chars |
| :--- | :---: | :---: | :---: | :---: |
| Science & Technology | 16 | 193.2 | 403.3 | 109,212 |
| Finance & Business | 14 | 190.6 | 372.5 | 100,745 |
| Software Development | 10 | 178.8 | 318.6 | 96,648 |
| Education & Jobs | 8 | 196.5 | 372.5 | 120,938 |
| Health | 8 | 186.0 | 406.0 | 96,732 |
| Hardware | 4 | 201.0 | 384.0 | 93,018 |
| Art & Design | 4 | 194.2 | 323.2 | 102,555 |
| History | 4 | 192.8 | 337.8 | 121,386 |
| Literature | 4 | 190.8 | 399.8 | 113,241 |
| Industrial | 4 | 165.0 | 324.5 | 106,288 |
| Home & Hobbies | 2 | 205.5 | 340.0 | 111,482 |
| Software | 2 | 191.0 | 381.0 | 92,486 |
| Crime & Law | 2 | 176.0 | 348.5 | 119,254 |
| Games | 2 | 169.0 | 345.0 | 123,578 |
| Transportation | 2 | 163.0 | 357.5 | 95,718 |
| Entertainment | 2 | 162.0 | 283.0 | 109,915 |
| Religion | 2 | 159.5 | 296.5 | 128,499 |
| Fashion & Beauty | 2 | 159.5 | 356.0 | 103,095 |
| Travel | 2 | 152.5 | 320.0 | 85,832 |
| Social Life | 2 | 150.0 | 288.0 | 85,028 |
| Food & Dining | 2 | 143.5 | 367.0 | 105,348 |
| Sports & Fitness | 2 | 130.5 | 284.0 | 83,809 |

</details>

---

## Curated Reports

All 6 curated reports below can be read **in full with interactive `[n]` citation verification and chapter navigation** inside the [live workspace](https://sawyercooper.github.io/InnoResearcher/), or opened directly as raw Markdown:

| ID | Lang | Domain | Report Title | Sources | Cards | Links |
| :---: | :---: | :--- | :--- | :---: | :---: | :--- |
| `071` | EN | Education & Jobs | AIGC in K-12 Classrooms: A Global Case Atlas of Application Categories & Evidence | 259 | 429 | [Workspace](https://sawyercooper.github.io/InnoResearcher/#workspace) · [Raw .md](reports/en/071.md) |
| `021` | ZH | Education & Jobs | 人工智能与教育的双向作用：应用现状、落地场景、现实挑战与高端人才培养体系 | 273 | 433 | [Workspace](https://sawyercooper.github.io/InnoResearcher/?lang=zh#workspace) · [Raw .md](reports/zh/021.md) |
| `069` | EN | Software Development | Google A2A and Anthropic MCP: Layer Differences, Composition Patterns & Trade-offs | 120 | 228 | [Workspace](https://sawyercooper.github.io/InnoResearcher/#workspace) · [Raw .md](reports/en/069.md) |
| `014` | ZH | Science & Technology | 全球数学与量子计算交叉团队图谱：五维比较与未来5–10年突破潜力评估 | 369 | 738 | [Workspace](https://sawyercooper.github.io/InnoResearcher/?lang=zh#workspace) · [Raw .md](reports/zh/014.md) |
| `062` | EN | Science & Technology | Scaling Trapped-Ion Quantum Computing: A Comparative Assessment | 279 | 525 | [Workspace](https://sawyercooper.github.io/InnoResearcher/#workspace) · [Raw .md](reports/en/062.md) |
| `001` | ZH | Finance & Business | 中国九阶层收入与家庭财务状况：分层实证、中产口径与规模测算 | 172 | 378 | [Workspace](https://sawyercooper.github.io/InnoResearcher/?lang=zh#workspace) · [Raw .md](reports/zh/001.md) |

> Browse all 100 reports via [`reports/en/`](reports/en/) (`051.md–100.md`), [`reports/zh/`](reports/zh/) (`001.md–050.md`), or the searchable [100-Task Explorer](https://sawyercooper.github.io/InnoResearcher/#reports).

---

## Repository Layout

```text
InnoResearcher/
├── src/innoresearcher/                          # Runnable 5-stage Deep Research Engine (Apache-2.0)
│   ├── config.py                                # Explicit zero-global-state Pydantic configuration
│   ├── core/                                    # ModelRouter, source registry, citation resolver & metrics
│   ├── plugins/retrieval/                       # 13 public retrieval adapters, ReplayCache & WebFetcher
│   ├── research/                                # 5 composable stages (plan, evidence, synthesize, write, editor)
│   └── cli/                                     # Typer CLI (`innoresearcher run` & `innoresearcher doctor`)
├── configs/default.yaml                         # Default OpenAI-compatible & retrieval configuration
├── tests/                                       # Offline unit & mocked 5-stage E2E test suite
├── docs/                                        # GitHub Pages interactive showcase (bilingual EN/ZH)
│   ├── index.html · styles.css · app.js         # Full-text reader, citation inspector & SVG telemetry
│   ├── assets/                                  # Brand marks & bilingual vector architecture SVGs
│   └── data/                                    # Verified metrics, 100-task catalog & 6 full-text payloads
├── data/
│   └── InnoResearcher_DeepSeek-V4.1-Flash.jsonl # Official 100-task DRB1 submission file (17.5 MB)
├── reports/
│   ├── en/                                      # 50 standalone English Markdown reports (051.md–100.md)
│   └── zh/                                      # 50 standalone Chinese Markdown reports (001.md–050.md)
├── pyproject.toml · .env.example                # Python 3.12+ packaging & credential template
├── README.md · README_zh.md                     # Bilingual repository documentation
└── LICENSE                                      # Apache License 2.0
```

---

## Ecosystem, Citation & License

InnoResearcher is developed within the research ecosystem of the **Shanghai Institute of AI for Education (iAIE), East China Normal University**, complementing the **[「启创·InnoSpark」](https://innospark.cn/)** suite (`InnoSpark`, `InnoNest`, `InnoAgent`). For inquiries or verification feedback, please open an issue in this repository.

```bibtex
@misc{innoresearcher2026,
  title        = {InnoResearcher: Evidence-Grounded Deep Research Agent with Sequential Rolling-Manuscript Synthesis},
  author       = {{InnoResearcher Team}},
  howpublished = {Shanghai Institute of AI for Education (iAIE), East China Normal University},
  year         = {2026},
  url          = {https://sawyercooper.github.io/InnoResearcher/}
}
```

Released under the **Apache License 2.0** — see [`LICENSE`](LICENSE) for full details.
