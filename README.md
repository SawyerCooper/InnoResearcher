<div align="center">

<img src="docs/assets/innoresearcher-logo.svg" alt="InnoResearcher Logo" width="52" height="52" />

# InnoResearcher

**Evidence-Grounded Deep Research Agent with Sequential Rolling-Manuscript Synthesis**

*Shanghai Institute of AI for Education (iAIE), East China Normal University (ECNU)*  
*Part of the [「启创·InnoSpark」 Intelligent Education Ecosystem](https://innospark.cn/)*

[![Project Page](https://img.shields.io/badge/Project_Page-InnoResearcher-525ef4?style=for-the-badge)](https://sawyercooper.github.io/InnoResearcher/)
[![Chinese Page](https://img.shields.io/badge/中文主页-InnoResearcher-7882ff?style=for-the-badge)](https://sawyercooper.github.io/InnoResearcher/?lang=zh)
[![DRB1](https://img.shields.io/badge/DeepResearch_Bench-100%2F100_Tasks-10b981?style=for-the-badge)](data/InnoResearcher_DeepSeek-V4.1-Flash.jsonl)
[![License](https://img.shields.io/badge/License-Proprietary_(Open_for_Verification)-64748b?style=for-the-badge)](LICENSE)

</div>

---

## Overview

**InnoResearcher (`DeepSeek-V4.1-Flash`)** is a proprietary, evidence-grounded Deep Research Agent developed at the **Shanghai Institute of AI for Education (iAIE), East China Normal University**. Designed to pair lightweight backbone efficiency with strict source traceability, InnoResearcher decomposes PhD-level research questions, harvests and structures hundreds of primary sources, and synthesizes publication-grade reports with verifiable inline citations.

This public repository hosts the **official DeepResearch Bench (DRB1) 100-task submission dataset** (`50` English + `50` Chinese across all `22` benchmark domains), all **100 standalone readable Markdown reports**, and the interactive **GitHub Pages project showcase**:

- **Live Showcase (EN):** https://sawyercooper.github.io/InnoResearcher/
- **中文展示主页 (ZH):** https://sawyercooper.github.io/InnoResearcher/?lang=zh
- **Official DRB1 JSONL Artifact:** [`data/InnoResearcher_DeepSeek-V4.1-Flash.jsonl`](data/InnoResearcher_DeepSeek-V4.1-Flash.jsonl)

> **中文简介**：`InnoResearcher (DeepSeek-V4.1-Flash)` 由**华东师范大学上海智能教育研究院**研发，面向复杂长程研究任务构建了“自适应规划 → 广域采集与证据卡沉淀 → 证据路由与蓝图 → 滚动全文上下文串行撰写 → 引用守恒局部精修”五阶段流水线。本仓库公开 DeepResearch Bench（DRB1）全部 100 道基准题的原始提交文件与独立可读 Markdown 报告，供官方评测复核与同行查阅；核心系统代码保持闭源。

---

## DeepResearch Bench (DRB1) Status & Corpus Statistics

| Metric | Value | Notes |
|---|---|---|
| **System Name** | `InnoResearcher (DeepSeek-V4.1-Flash)` | Sequential rolling-manuscript architecture |
| **Official DRB1 (GPT-5.5 RACE)** | *Verification In Progress* | 100-task JSONL submitted for 3-run official average |
| **Task Coverage** | **100 / 100** (`50 EN` + `50 ZH`) | All 22 DRB1 domains, exact prompt alignment (`100/100`) |
| **Unique Verified Sources / Report** | **183.1 mean** (`180` median, `69–369` range) | `18,308` total registered bibliography entries |
| **Structured Evidence Cards / Report** | **360.9 mean** (`348` median, `162–738` range) | Extracted prior to chapter synthesis |
| **Mean Report Body Length** | `156,141` chars (EN) · `53,853` chars (ZH) | `13.28M` total characters including references |
| **Structural Grounding Hygiene** | **0** editor errors · **0** internal leaks | `100%` `[n]` inline citation + `## References` format |

---

## Five-Stage Conceptual Architecture

1. **Stage 1 — Adaptive Planning & Initial Scout**: Domain-aware decomposition of the user query into analytical dimensions, evaluation criteria, and scope boundaries informed by initial web reconnaissance.
2. **Stage 2 — Multi-Round Evidence Hunting & Extraction**: Resilient web and document retrieval with saturation gating, extracting quantitative findings and verifiable claims into structured evidence cards bound to registered source IDs.
3. **Stage 3 — Evidence Allocation & Blueprinting**: Hierarchical chapter planning paired with relevance-ranked routing of primary and supporting evidence cards to each target section.
4. **Stage 4 — Sequential Rolling-Manuscript Synthesis**: Chapter-by-chapter synthesis with rolling awareness of previously written sections, curbing cross-chapter repetition while preserving quantitative comparison tables and multi-source aggregation.
5. **Stage 5 — Citation-Preserving Targeted Refinement**: Localized diff-patch polishing and cross-chapter consistency checks that enforce strict whitelist citation retention without full-document rewrites.

---

## Repository Layout

```text
InnoResearcher/
├── docs/                                        # GitHub Pages showcase site (bilingual EN/ZH)
│   ├── index.html                               # Full-report interactive workspace, architecture & 100-task explorer
│   ├── styles.css                               # Visual system aligned to 启创·InnoSpark
│   ├── app.js                                   # Lazy full-text reader, citation inspector, SVG charts & i18n
│   ├── assets/                                  # Official iAIE logo & bilingual vector architecture SVGs
│   └── data/                                    # Verified metrics, 100-task catalog & 6 full-text JSON payloads
├── data/
│   └── InnoResearcher_DeepSeek-V4.1-Flash.jsonl # Official 100-task DRB1 submission file (17.5 MB)
├── reports/
│   ├── zh/                                      # 50 standalone Chinese Markdown reports (001.md–050.md)
│   └── en/                                      # 50 standalone English Markdown reports (051.md–100.md)
├── README.md
└── LICENSE
```

### Highlighted Curated Reports (Previewable Live on the Website)

| ID | Lang | Domain | Report Title | Sources | File |
|---:|:---:|---|---|---:|---|
| `071` | EN | Education & Jobs | AIGC in K-12 Classrooms: A Global Case Atlas of Application Categories & Evidence | 259 | [reports/en/071.md](reports/en/071.md) |
| `021` | ZH | Education & Jobs | 人工智能与教育的双向作用：应用现状、落地场景、现实挑战与高端人才培养体系 | 273 | [reports/zh/021.md](reports/zh/021.md) |
| `069` | EN | Software Development | Google A2A and Anthropic MCP: Layer Differences, Composition Patterns & Trade-offs | 120 | [reports/en/069.md](reports/en/069.md) |
| `014` | ZH | Science & Technology | 全球数学与量子计算交叉团队图谱：五维比较与未来5–10年突破潜力评估 | 369 | [reports/zh/014.md](reports/zh/014.md) |
| `062` | EN | Science & Technology | Scaling Trapped-Ion Quantum Computing: A Comparative Assessment | 279 | [reports/en/062.md](reports/en/062.md) |
| `001` | ZH | Finance & Business | 中国九阶层收入与家庭财务状况：分层实证、中产口径与规模测算 | 172 | [reports/zh/001.md](reports/zh/001.md) |

---

## Benchmark Verification

Evaluators can verify the official submission file directly against [`Ayanami0730/deep_research_bench`](https://github.com/Ayanami0730/deep_research_bench):

```bash
# Copy submission file into DeepResearch Bench raw_data directory
cp data/InnoResearcher_DeepSeek-V4.1-Flash.jsonl \
   /path/to/deep_research_bench/data/test_data/raw_data/InnoResearcher_DeepSeek-V4.1-Flash.jsonl

# Run official RACE evaluation (configure OPENROUTER_API_KEY or OPENAI_API_KEY first)
python -u deepresearch_bench_race.py "InnoResearcher_DeepSeek-V4.1-Flash" \
  --raw_data_dir data/test_data/raw_data \
  --query_file data/prompt_data/query.jsonl \
  --output_dir results/race/InnoResearcher_DeepSeek-V4.1-Flash
```

---

## Ecosystem & Citation

InnoResearcher is developed within the research ecosystem of the **Shanghai Institute of AI for Education (ECNU)** alongside the **[「启创·InnoSpark」](https://innospark.cn/)** suite (`InnoSpark`, `InnoNest`, `InnoAgent`). For inquiries or verification feedback, please open an issue in this repository.

```bibtex
@misc{innoresearcher2026,
  title        = {InnoResearcher: Evidence-Grounded Deep Research Agent with Sequential Rolling-Manuscript Synthesis},
  author       = {{InnoResearcher Team}},
  howpublished = {Shanghai Institute of AI for Education (iAIE), East China Normal University},
  year         = {2026},
  url          = {https://sawyercooper.github.io/InnoResearcher/}
}
```

## License

The **InnoResearcher** agent system, architecture implementation, prompts, and source code are **Proprietary** (`All Rights Reserved`). The published benchmark reports in `data/` and `reports/` are made publicly available for inspection and official benchmark verification; see [`LICENSE`](LICENSE) for full terms.
