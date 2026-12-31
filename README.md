<div align="center">

<img src="docs/assets/innoresearcher-logo.svg" alt="InnoResearcher Logo" width="56" height="56" />

# InnoResearcher

**Evidence-Grounded Deep Research Agent with Sequential Rolling-Manuscript Synthesis**

*Shanghai Institute of AI for Education (iAIE), East China Normal University (ECNU)*  
*Part of the [「启创·InnoSpark」 Intelligent Education Ecosystem](https://innospark.cn/)*

[![DRB1 Leaderboard](https://img.shields.io/badge/DRB1_Official-%232_Overall_%C2%B7_%231_Open--Source_(56.79)-0d946e?style=for-the-badge)](https://huggingface.co/spaces/muset-ai/DeepResearch-Bench-Leaderboard)
[![Project Page](https://img.shields.io/badge/Project_Page-Live_Showcase-525ef4?style=for-the-badge)](https://innoresearcher-home.innospark.cn/)
[![GitHub Pages](https://img.shields.io/badge/GitHub_Pages-Mirror-7882ff?style=for-the-badge)](https://sawyercooper.github.io/InnoResearcher/)
[![Backbone](https://img.shields.io/badge/Backbone-DeepSeek--V4.1--Flash-2563eb?style=for-the-badge)](#official-drb1-leaderboard-results)
[![License](https://img.shields.io/badge/License-Apache_2.0-0d946e?style=for-the-badge)](LICENSE)

<p>
  <strong>English</strong> &nbsp;|&nbsp;
  <a href="README_zh.md">简体中文</a> &nbsp;·&nbsp;
  <a href="#official-drb1-leaderboard-results">Leaderboard</a> &nbsp;·&nbsp;
  <a href="#education-academic-papers-corpus-showcase-670k-papers-db">670k+ Edu DB</a> &nbsp;·&nbsp;
  <a href="#quick-start">Quick Start</a> &nbsp;·&nbsp;
  <a href="#system-architecture">Architecture</a> &nbsp;·&nbsp;
  <a href="#curated-reports">Curated Reports</a> &nbsp;·&nbsp;
  <a href="#repository-layout">Files</a>
</p>

</div>

---

| **56.79** | **183.1 / 360.9** | **670,000+ Papers** | **DeepSeek-V4.1-Flash** |
| :---: | :---: | :---: | :---: |
| **DRB1 Official #2 · #1 Open-Source** *(GPT-5.5 RACE · Apache-2.0)* | Mean verified sources & evidence cards across 100 DRB1 tasks (`18,308` refs) | Vertical Chinese Education Academic DB showcase (`3` reports · `89` journals) | Lightweight backbone · Strict whitelist grounding (`0` leaks) |

## Overview

**InnoResearcher (`DeepSeek-V4.1-Flash`)** is an open-source (`Apache-2.0`), evidence-grounded Deep Research Agent developed at the **Shanghai Institute of AI for Education (iAIE), East China Normal University**. Built to unlock high evidence density and publication-grade synthesis on a lightweight Flash model, InnoResearcher separates live reconnaissance, multi-channel structured evidence harvesting, sequential rolling-manuscript writing, and citation-preserving diff-patch refinement under a strict source-registry whitelist.

On the official **DeepResearch Bench (DRB1 · GPT-5.5 RACE)** leaderboard, InnoResearcher achieves **56.79 Overall** — ranking **#2 globally** (just `0.03` behind closed-source #1), **#1 among all open-source systems** (`+0.47` over MIT-licensed `EvoCrew` on the same `DeepSeek-V4.1-Flash` backbone), and **#1 in Instruction Following (`56.59`)** among the Top 4.

Beyond open-web benchmarks, InnoResearcher's pluggable retrieval architecture extends natively to vertical academic knowledge bases—demonstrated by our **670,000+ Chinese Education Academic Papers Corpus (`edu_paper`) Showcase**, producing three full-continuum empirical reports across Higher, Vocational, and K-12 Education with **GB/T 7714** bibliography traceability and **`1.000`** structural citation precision.

This repository provides the runnable **five-stage `innoresearcher` Python engine** (`src/innoresearcher/`), the **DRB1** 100-task official submission ([`data/InnoResearcher_DeepSeek-V4.1-Flash.jsonl`](data/InnoResearcher_DeepSeek-V4.1-Flash.jsonl)), standalone Markdown reports ([`reports/en/`](reports/en/), [`reports/zh/`](reports/zh/), and [`reports/edu/`](reports/edu/)), and the interactive **project showcase** ([innoresearcher-home.innospark.cn](https://innoresearcher-home.innospark.cn/) · [GitHub Pages Mirror](https://sawyercooper.github.io/InnoResearcher/) — featuring **93 publicly showcased reports**, with **48** readable in full inside the interactive citation workspace).

---

## Official DRB1 Leaderboard Results

Official **DeepResearch Bench (DRB1 · GPT-5.5 RACE)** Top-4 snapshot ([HuggingFace Leaderboard](https://huggingface.co/spaces/muset-ai/DeepResearch-Bench-Leaderboard)):

| Rank | System | Overall | Comp. | Insight | Inst. | Read. | License |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 🥇 `1` | TerseMind DeepResearch | **56.82** | **58.03** | **58.25** | 56.34 | 51.26 | Closed-source |
| 🥈 `2` | **InnoResearcher (DeepSeek-V4.1-Flash)** *(**#1 Open-Source**)* | **56.79** | 57.64 | 58.10 | **56.59** | 51.89 | **Apache-2.0** |
| 🥉 `3` | Cellcog Max | 56.72 | 57.06 | 57.67 | 56.58 | **53.81** | Proprietary |
| `4` | EvoCrew (deepseek-v4.1-flash) | 56.32 | 56.61 | 57.99 | 56.01 | 51.89 | MIT |

---

## Education Academic Papers Corpus Showcase (670k+ Papers DB)

To evaluate domain-specialized academic synthesis beyond public web search, we connected our pluggable retrieval registry to **[EduPaper](https://search-site.innospark.cn/)** (`edu_paper` — **670,822** metadata records & **670,794** full-text reconstructed Markdown articles across **291** PKU/CSSCI/CSCD Chinese core education journals spanning **1977–2025 / 49 years**, with deterministic **GB/T 7714-2015** citations) alongside cross-lingual `Semantic Scholar` fusion. Across **3 live reports** covering China's full education continuum (**Higher, Vocational, and K-12 Education**), the system cited **357 unique peer-reviewed papers** (`292` Chinese journal articles across **`89`** journals + `65` international studies, `1,623` inline citation markers) with **`1.000`** structural citation precision and **`0`** internal ID leaks:

| Track | Report Title | Cited Sources | CN Journals | Cards | Body Chars | Links |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **Higher Education** (`edu_01`) | 人工智能与大语言模型赋能中国高等教育数字化转型：教学范式、评价改革、伦理治理与教师胜任力（2021—2025） | `93` *(93 CN)* | `53` | `152` | `51,914` | [Workspace](https://innoresearcher-home.innospark.cn/?lang=zh&sample=edu_01#workspace) · [Raw .md](reports/edu/edu_01.md) |
| **Vocational Education** (`edu_02`) | 中国职业教育数字化转型与产教融合（2021—2025）：四大主题现状、机制性瓶颈与分阶段推进路线 | `89` *(80 CN + 9 Int'l)* | `31` | `174` | `65,634` | [Workspace](https://innoresearcher-home.innospark.cn/?lang=zh&sample=edu_02#workspace) · [Raw .md](reports/edu/edu_02.md) |
| **K-12 Education** (`edu_03`) | 基础教育阶段人工智能自适应学习与精准教学：实证效果、应用边界与减负提质机制 | `175` *(119 CN + 56 Int'l)* | `47` | `325` | `55,751` | [Workspace](https://innoresearcher-home.innospark.cn/?lang=zh&sample=edu_03#workspace) · [Raw .md](reports/edu/edu_03.md) |

### Enabling the 670k+ Edu Paper DB Adapter (`edu_paper`)

The native `edu_paper` adapter ([`src/innoresearcher/plugins/retrieval/adapters/edu_paper.py`](src/innoresearcher/plugins/retrieval/adapters/edu_paper.py)) is included directly in this Apache-2.0 repository alongside the **13 open/public retrieval adapters** (`14` registered adapters total). For data-licensing and security reasons, **no API key is bundled** in this repository:

- **Default fail-open behavior**: Leaving `EDU_PAPER_API_KEY=` blank in `.env` keeps `edu_paper` cleanly unavailable while all public adapters run normally.
- **How to request an API key**: Visit the **[EduPaper Service Portal](https://search-site.innospark.cn/#apply)** (`search-site.innospark.cn`) to inspect the corpus (1977–2025, 291 core journals, 670,822 records) and apply directly, or email **[yhguo@mail.ecnu.edu.cn](mailto:yhguo@mail.ecnu.edu.cn)** (with your name/institution, use case, expected volume, and required scopes; typically approved within 1 business day by the **Shanghai Institute of AI for Education (iAIE), East China Normal University**).
- **Activating & verifying once you have a key**:
  ```bash
  # 1. Set EDU_PAPER_API_KEY=<your_key> in .env
  # 2. Verify edu_paper connectivity, ReplayCache, and GB/T 7714 citation resolution:
  uv run innoresearcher doctor --config configs/default.yaml --env-file .env \
    --adapter edu_paper --query "人工智能 高等教育数字化"
  ```
- **Isolating for open-web benchmarks**: To force-disable `edu_paper` even when `EDU_PAPER_API_KEY` is present in your environment, add `"edu_paper"` to `retrieval.adapters.disabled_adapters` in [`configs/default.yaml`](configs/default.yaml).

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
| **01 · Adaptive Planning & Scout** *(Stage 1)* | **Scout-First Query Decomposition** — performs lightweight live reconnaissance before defining analytical dimensions, scope boundaries, and initial search queries. | **No rigid pre-search entity lock**: lets real source availability shape the research frame instead of hallucinating fixed checklists before retrieval. |
| **02 · Evidence Hunting & Routing** *(Stages 2–3)* | **Multi-Round Hunter + Saturation Gate** — fail-open web, PDF, and pluggable academic-DB ingestion extracts structured evidence cards (`[S:12hex]` + metrics + provenance), then ranks `Primary` & `Supporting` cards per chapter via **BM25**. | **Structured evidence routing**: keeps hundreds of verified sources accessible to each chapter (`360.9` cards/task on DRB1) without lossy corpus summarization or context overflow. |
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
<summary><strong>Explore Full 22-Domain Breakdown (100 DRB1 Tasks)</strong></summary>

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

**48 curated reports** (`3` EduPaper 670k+ reports + `45` cross-domain DRB1 reports spanning all major disciplines) can be read **in full with interactive `[n]` citation verification and chapter navigation** inside the [live workspace](https://innoresearcher-home.innospark.cn/#workspace), including the flagship highlights below:

| ID | Track | Domain | Report Title | Sources | Cards | Links |
| :---: | :---: | :--- | :--- | :---: | :---: | :--- |
| `edu_01` | Edu DB | Higher Education | 人工智能与大语言模型赋能中国高等教育数字化转型（2021—2025） | 93 | 152 | [Workspace](https://innoresearcher-home.innospark.cn/?lang=zh&sample=edu_01#workspace) · [Raw .md](reports/edu/edu_01.md) |
| `edu_02` | Edu DB | Vocational Education | 中国职业教育数字化转型与产教融合（2021—2025） | 89 | 174 | [Workspace](https://innoresearcher-home.innospark.cn/?lang=zh&sample=edu_02#workspace) · [Raw .md](reports/edu/edu_02.md) |
| `edu_03` | Edu DB | K-12 Education | 基础教育阶段人工智能自适应学习与精准教学 | 175 | 325 | [Workspace](https://innoresearcher-home.innospark.cn/?lang=zh&sample=edu_03#workspace) · [Raw .md](reports/edu/edu_03.md) |
| `071` | DRB1 EN | Education & Jobs | AIGC in K-12 Classrooms: A Global Case Atlas of Application Categories & Evidence | 259 | 429 | [Workspace](https://innoresearcher-home.innospark.cn/?lang=en&sample=71#workspace) · [Raw .md](reports/en/071.md) |
| `021` | DRB1 ZH | Education & Jobs | 人工智能与教育的双向作用：应用现状、落地场景、现实挑战与高端人才培养体系 | 273 | 433 | [Workspace](https://innoresearcher-home.innospark.cn/?lang=zh&sample=21#workspace) · [Raw .md](reports/zh/021.md) |
| `042` | DRB1 ZH | Sports & Fitness | 中小学生每天综合体育活动2小时：现状测度、影响因素与政策落地路径 | 87 | 178 | [Workspace](https://innoresearcher-home.innospark.cn/?lang=zh&sample=42#workspace) · [Raw .md](reports/zh/042.md) |
| `069` | DRB1 EN | Software Development | Google A2A and Anthropic MCP: Layer Differences, Composition Patterns & Trade-offs | 120 | 228 | [Workspace](https://innoresearcher-home.innospark.cn/?lang=en&sample=69#workspace) · [Raw .md](reports/en/069.md) |
| `014` | DRB1 ZH | Science & Technology | 全球数学与量子计算交叉团队图谱：五维比较与未来5–10年突破潜力评估 | 369 | 738 | [Workspace](https://innoresearcher-home.innospark.cn/?lang=zh&sample=14#workspace) · [Raw .md](reports/zh/014.md) |
| `062` | DRB1 EN | Science & Technology | Scaling Trapped-Ion Quantum Computing: A Comparative Assessment | 279 | 525 | [Workspace](https://innoresearcher-home.innospark.cn/?lang=en&sample=62#workspace) · [Raw .md](reports/en/062.md) |
| `006` | DRB1 ZH | Finance & Business | 全球具身智能技术路线图谱：四条范式的工程权衡与代表公司全景 | 344 | 563 | [Workspace](https://innoresearcher-home.innospark.cn/?lang=zh&sample=6#workspace) · [Raw .md](reports/zh/006.md) |

> Browse all **93 publicly showcased reports** (**48** interactive full-text) in the searchable [Online Showcase Explorer](https://innoresearcher-home.innospark.cn/#reports), or open standalone files in [`reports/en/`](reports/en/) (`051.md–100.md`), [`reports/zh/`](reports/zh/) (`002.md–050.md`), and [`reports/edu/`](reports/edu/) (`edu_01.md–edu_03.md`).

---

## Repository Layout

```text
InnoResearcher/
├── src/innoresearcher/                          # Runnable 5-stage Deep Research Engine (Apache-2.0)
│   ├── config.py                                # Explicit zero-global-state Pydantic configuration
│   ├── core/                                    # ModelRouter, source registry, citation resolver & metrics
│   ├── plugins/retrieval/                       # 14 retrieval adapters (13 public + edu_paper), ReplayCache & WebFetcher
│   ├── research/                                # 5 composable stages (plan, evidence, synthesize, write, editor)
│   └── cli/                                     # Typer CLI (`innoresearcher run` & `innoresearcher doctor`)
├── configs/default.yaml                         # Default OpenAI-compatible & retrieval configuration
├── tests/                                       # Offline unit & mocked 5-stage E2E test suite
├── docs/                                        # GitHub Pages interactive showcase (bilingual EN/ZH)
│   ├── index.html · styles.css · app.js         # Full-text reader, citation inspector, leaderboard & SVG telemetry
│   ├── assets/                                  # Brand marks & bilingual vector architecture SVGs
│   └── data/                                    # Official scores, 93-report showcase catalog & 48 full-text payloads
├── data/
│   └── InnoResearcher_DeepSeek-V4.1-Flash.jsonl # Official 100-task DRB1 submission file (17.5 MB)
├── reports/
│   ├── edu/                                     # 3 vertical Chinese education reports (670k+ Papers DB, GB/T 7714)
│   ├── en/                                      # 50 standalone English DRB1 Markdown reports (051.md–100.md)
│   └── zh/                                      # 49 standalone Chinese DRB1 Markdown reports (002.md–050.md)
├── pyproject.toml · .env.example                # Python 3.12+ packaging & credential template
├── README.md · README_zh.md                     # Bilingual repository documentation
└── LICENSE                                      # Apache License 2.0
```

---

## Ecosystem, Citation & License

InnoResearcher is developed within the research ecosystem of the **Shanghai Institute of AI for Education (iAIE), East China Normal University**, complementing the **[「启创·InnoSpark」](https://innospark.cn/)** suite (`InnoSpark`, `InnoNest`, `InnoAgent`). For inquiries or feedback, please open an issue in this repository.

```bibtex
@misc{innoresearcher2026,
  title        = {InnoResearcher: Evidence-Grounded Deep Research Agent with Sequential Rolling-Manuscript Synthesis},
  author       = {Chang Song and Yongheng Guo and Hao Hao},
  howpublished = {Shanghai Institute of AI for Education (iAIE), East China Normal University},
  year         = {2026},
  url          = {https://innoresearcher-home.innospark.cn/}
}
```

Released under the **Apache License 2.0** — see [`LICENSE`](LICENSE) for full details.
