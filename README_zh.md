<div align="center">

<img src="docs/assets/innoresearcher-logo.svg" alt="InnoResearcher Logo" width="56" height="56" />

# InnoResearcher

**循证驱动的长程深度研究智能体 · 滚动全文上下文合成架构**

*华东师范大学 · 上海智能教育研究院（iAIE, ECNU）*  
*[「启创·InnoSpark」智能教育生态](https://innospark.cn/)成员*

[![中文主页](https://img.shields.io/badge/中文主页-在线交互预览-525ef4?style=for-the-badge)](https://sawyercooper.github.io/InnoResearcher/?lang=zh)
[![English Page](https://img.shields.io/badge/Project_Page-English-7882ff?style=for-the-badge)](https://sawyercooper.github.io/InnoResearcher/)
[![Backbone](https://img.shields.io/badge/基座模型-DeepSeek--V4.1--Flash-2563eb?style=for-the-badge)](#drb1-全量语料画像)
[![License](https://img.shields.io/badge/开源协议-Apache_2.0-0d946e?style=for-the-badge)](LICENSE)

<p>
  <a href="README.md">English</a> &nbsp;|&nbsp;
  <strong>简体中文</strong> &nbsp;·&nbsp;
  <a href="#快速开始">快速开始</a> &nbsp;·&nbsp;
  <a href="#系统架构">系统架构</a> &nbsp;·&nbsp;
  <a href="#drb1-全量语料画像">语料画像</a> &nbsp;·&nbsp;
  <a href="#精选报告导览">精选报告</a> &nbsp;·&nbsp;
  <a href="#仓库结构">仓库结构</a>
</p>

</div>

---

| **183.1** | **360.9** | **22 个学科** | **DeepSeek-V4.1-Flash** |
| :---: | :---: | :---: | :---: |
| 篇均独立可核验信息源（`69–369`） | 篇均结构化证据卡（累计 `18,308` 条引用） | 中英均衡博士级覆盖（`50 英` · `50 中`） | 轻量基座 · 严格白名单溯源（`0` 泄露） |

## 项目简介

**InnoResearcher（`DeepSeek-V4.1-Flash`）** 是由**华东师范大学上海智能教育研究院（iAIE）**研发并开源的循证驱动深度研究智能体。系统旨在基于轻量级 Flash 基座实现高信息密度与可核验的长篇研究报告合成，将联网初探规划、结构化证据卡猎取、按章 BM25 路由、滚动全文上下文串行撰写与引用守恒局部精修纳入统一的信源白名单契约之中。

本公开仓库完整提供可运行的 **5 阶段 `innoresearcher` 开源引擎代码**（`src/innoresearcher/`）、**DeepResearch Bench（DRB1）** 100 道基准题的官方提交文件（[`data/InnoResearcher_DeepSeek-V4.1-Flash.jsonl`](data/InnoResearcher_DeepSeek-V4.1-Flash.jsonl)）、全部 **100 篇独立可读 Markdown 报告**（[`reports/zh/`](reports/zh/) 与 [`reports/en/`](reports/en/)），以及交互式 **GitHub Pages 项目主页**（[sawyercooper.github.io/InnoResearcher/?lang=zh](https://sawyercooper.github.io/InnoResearcher/?lang=zh)）。

> [!NOTE]
> **DRB1 官方评测状态（`GPT-5.5 RACE`）：** *官方独立复核进行中。*  
> 全量 100 题报告已提交至 DeepResearch Bench 官方团队进行 3 轮 `GPT-5.5` RACE 独立打分取平均，正式成绩确认后将第一时间同步更新至本页与[项目主页](https://sawyercooper.github.io/InnoResearcher/?lang=zh)。

---

## 快速开始

InnoResearcher 基于 **Python 3.12+** 与 [`uv`](https://docs.astral.sh/uv/)，兼容任意 OpenAI 协议大模型接口（DeepSeek、OpenAI、OpenRouter、vLLM 等）：

```bash
# 1. 安装依赖
uv sync

# 2. 配置环境变量与密钥
cp .env.example .env
# 编辑 .env，填入 LLM_BASE_URL、LLM_API_KEY（推荐同时配置 EXA_API_KEY）

# 3. 连通性与适配器体检
uv run innoresearcher doctor --config configs/default.yaml --env-file .env

# 4. 运行端到端深度研究报告生成（默认采用顺序滚动全文上下文模式）
uv run innoresearcher run \
  "对比 2025 年公用事业级磷酸铁锂与钠离子电网储能的经济性与可靠性。" \
  --config configs/default.yaml \
  --env-file .env \
  --depth quick
```

**常用参数：**
- `--write-mode sequential|parallel`：在顺序滚动上下文撰写（`sequential`，默认）与章节并行撰写（`parallel`）之间切换。
- `--depth quick|standard|deep`：调节多轮检索深度与预算档位。
- `--from-jsonl <path> --id <n> --export-drb <out.jsonl>`：直接从 DRB 格式 JSONL 读题并导出 `{id, prompt, article}`。
- 无 API Key 离线自检：`uv run innoresearcher doctor --config configs/default.yaml --skip-live` 及 `uv sync --extra dev && uv run pytest -q`。

---

## 系统架构

<p align="center">
  <img src="docs/assets/architecture-zh.svg" alt="InnoResearcher 端到端循证深度研究架构图" width="100%" />
</p>

| 阶段模块 | 核心机制 | 关键工程取舍 |
| :--- | :--- | :--- |
| **01 · 自适应规划与初探** *（阶段 1）* | **Scout-First 联网初探与拆解** — 先进行轻量实时信源摸底，再确定核心分析维度、范围边界与初始检索式。 | **拒绝检索前死锁实体**：让真实可及的一手信源塑造研究框架，避免检索前凭空生成脱离现实证据的僵化清单。 |
| **02 · 广域证据猎取与路由** *（阶段 2–3）* | **多轮广域猎取 + 饱和度门控 + BM25 路由** — 容错抓取网页与 PDF，沉淀带 `[S:12hex]` 白名单锚点的结构化证据卡，并按相关性将**主责卡**与**支撑卡**映射至章节蓝图。 | **结构化无损证据路由**：篇均沉淀 `360.9` 张定量证据卡，避免暴力压缩丢失细节，也避免全库硬塞导致上下文过载。 |
| **03 · 滚动串行撰写与精修** *（阶段 4–5）* | **滚动全文上下文写手 + 定向 Diff-Patch 编审** — 按 `§1 → §2 → §3` 顺序撰写并实时感知前文已落盘内容，最后由受白名单硬锁保护的局部补丁编辑器完成精修。 | **高连贯且零引用漂移**：根治并行孤岛写作导致的跨章复抄与口径冲突，同时保留高密度对比表并确保有效引用零丢失。 |

---

## DRB1 全量语料画像

在 DeepResearch Bench 全部 100 道博士级任务（`50` 英文 + `50` 中文）上，InnoResearcher 在中英文双语下均保持高度均衡的检索与循证深度：

| 指标维度 | 英文任务（`n = 50`） | 中文任务（`n = 50`） | 全量汇总（`n = 100`） |
| :--- | :---: | :---: | :---: |
| **篇均独立可核验来源** *（均值 / 中位数）* | `180.0` / `180` *（69–279）* | `186.1` / `181` *（87–369）* | **`183.1` / `180`** *（69–369）* |
| **篇均结构化证据卡** *（均值 / 中位数）* | `352.9` / `346` *（162–555）* | `368.9` / `356` *（166–738）* | **`360.9` / `348`** *（162–738）* |
| **篇均正文长度** *（均值 / 中位数字符）* | `156,141` / `149,564` | `53,853` / `51,718` | **`104,997` / `81,205`** |
| **累计有效参考文献条目** | — | — | **`18,308`** |
| **白名单引用卫生** *（内部泄露 / 编审报错）* | `0` / `0` | `0` / `0` | **`0` / `0`** *（均分 `0.9999`）* |

<details>
<summary><strong>展开查看全部 22 个学科覆盖明细（100 题）</strong></summary>

| 学科领域 | 题数 | 篇均独立来源 | 篇均证据卡 | 篇均正文字符 |
| :--- | :---: | :---: | :---: | :---: |
| 科学与技术（Science & Technology） | 16 | 193.2 | 403.3 | 109,212 |
| 金融与商业（Finance & Business） | 14 | 190.6 | 372.5 | 100,745 |
| 软件开发（Software Development） | 10 | 178.8 | 318.6 | 96,648 |
| 教育与就业（Education & Jobs） | 8 | 196.5 | 372.5 | 120,938 |
| 医疗与健康（Health） | 8 | 186.0 | 406.0 | 96,732 |
| 硬件工程（Hardware） | 4 | 201.0 | 384.0 | 93,018 |
| 艺术与设计（Art & Design） | 4 | 194.2 | 323.2 | 102,555 |
| 历史学（History） | 4 | 192.8 | 337.8 | 121,386 |
| 文学研究（Literature） | 4 | 190.8 | 399.8 | 113,241 |
| 工业制造（Industrial） | 4 | 165.0 | 324.5 | 106,288 |
| 家居与兴趣（Home & Hobbies） | 2 | 205.5 | 340.0 | 111,482 |
| 软件应用（Software） | 2 | 191.0 | 381.0 | 92,486 |
| 法律与犯罪（Crime & Law） | 2 | 176.0 | 348.5 | 119,254 |
| 游戏产业（Games） | 2 | 169.0 | 345.0 | 123,578 |
| 交通运输（Transportation） | 2 | 163.0 | 357.5 | 95,718 |
| 娱乐文化（Entertainment） | 2 | 162.0 | 283.0 | 109,915 |
| 宗教与哲学（Religion） | 2 | 159.5 | 296.5 | 128,499 |
| 时尚与美妆（Fashion & Beauty） | 2 | 159.5 | 356.0 | 103,095 |
| 旅行交通（Travel） | 2 | 152.5 | 320.0 | 85,832 |
| 社会生活（Social Life） | 2 | 150.0 | 288.0 | 85,028 |
| 食品与餐饮（Food & Dining） | 2 | 143.5 | 367.0 | 105,348 |
| 体育与健身（Sports & Fitness） | 2 | 130.5 | 284.0 | 83,809 |

</details>

---

## 精选报告导览

以下 6 篇跨领域代表报告均可在[在线交互工作台](https://sawyercooper.github.io/InnoResearcher/?lang=zh#workspace)完整滚动阅读、按章跳转并点击任意 `[n]` 核验原始网页，亦可直接查阅仓库内原始 Markdown：

| 题号 | 语言 | 学科领域 | 报告标题 | 来源数 | 证据卡 | 查阅入口 |
| :---: | :---: | :--- | :--- | :---: | :---: | :--- |
| `021` | 中文 | 教育与就业 | 人工智能与教育的双向作用：应用现状、落地场景、现实挑战与高端人才培养体系 | 273 | 433 | [工作台全文](https://sawyercooper.github.io/InnoResearcher/?lang=zh#workspace) · [原始 .md](reports/zh/021.md) |
| `071` | 英文 | 教育与就业 | AIGC in K-12 Classrooms: A Global Case Atlas of Application Categories & Evidence | 259 | 429 | [工作台全文](https://sawyercooper.github.io/InnoResearcher/#workspace) · [原始 .md](reports/en/071.md) |
| `014` | 中文 | 科学与技术 | 全球数学与量子计算交叉团队图谱：五维比较与未来5–10年突破潜力评估 | 369 | 738 | [工作台全文](https://sawyercooper.github.io/InnoResearcher/?lang=zh#workspace) · [原始 .md](reports/zh/014.md) |
| `069` | 英文 | 软件开发 | Google A2A and Anthropic MCP: Layer Differences, Composition Patterns & Trade-offs | 120 | 228 | [工作台全文](https://sawyercooper.github.io/InnoResearcher/#workspace) · [原始 .md](reports/en/069.md) |
| `062` | 英文 | 科学与技术 | Scaling Trapped-Ion Quantum Computing: A Comparative Assessment | 279 | 525 | [工作台全文](https://sawyercooper.github.io/InnoResearcher/#workspace) · [原始 .md](reports/en/062.md) |
| `001` | 中文 | 金融与商业 | 中国九阶层收入与家庭财务状况：分层实证、中产口径与规模测算 | 172 | 378 | [工作台全文](https://sawyercooper.github.io/InnoResearcher/?lang=zh#workspace) · [原始 .md](reports/zh/001.md) |

> 查看全部 100 篇报告：[`reports/zh/`](reports/zh/)（`001.md–050.md`）、[`reports/en/`](reports/en/)（`051.md–100.md`）或网页版[全量检索目录](https://sawyercooper.github.io/InnoResearcher/?lang=zh#reports)。

---

## 仓库结构

```text
InnoResearcher/
├── src/innoresearcher/                          # 可运行 5 阶段深度研究引擎源码（Apache-2.0）
│   ├── config.py                                # 零全局状态的显式 Pydantic 配置模型
│   ├── core/                                    # 分级模型路由、信源注册表、引用解析与报告诊断
│   ├── plugins/retrieval/                       # 13 个公开检索适配器、ReplayCache 与网页抓取器
│   ├── research/                                # 5 阶段流水线（规划、取证、蓝图、滚动撰写、精修）
│   └── cli/                                     # 命令行入口（`innoresearcher run` / `doctor`）
├── configs/default.yaml                         # 通用 OpenAI 兼容模型与检索默认配置
├── tests/                                       # 离线单元测试与 5 阶段 Mock 端到端测试集
├── docs/                                        # GitHub Pages 中英双语交互展示站
│   ├── index.html · styles.css · app.js         # 完整全文阅读器、引用核验器与 SVG 数据图
│   ├── assets/                                  # 品牌徽标与中/英双语矢量架构图
│   └── data/                                    # 统计指标、100 题检索索引与 6 篇完整全文数据
├── data/
│   └── InnoResearcher_DeepSeek-V4.1-Flash.jsonl # DRB1 官方 100 题提交文件（17.5 MB）
├── reports/
│   ├── zh/                                      # 50 篇独立中文 Markdown 报告（001.md–050.md）
│   └── en/                                      # 50 篇独立英文 Markdown 报告（051.md–100.md）
├── pyproject.toml · .env.example                # Python 3.12+ 打包配置与密钥模板
├── README.md · README_zh.md                     # 中英双语仓库说明文档
└── LICENSE                                      # Apache License 2.0 开源协议
```

---

## 启创生态、引用与许可

InnoResearcher 孵化于**华东师范大学上海智能教育研究院（iAIE）**，与**[「启创·InnoSpark」](https://innospark.cn/)**智能教育生态（`InnoSpark`、`InnoNest`、`InnoAgent`）协同演进。如有交流与评测反馈，欢迎在本仓库提交 Issue。

```bibtex
@misc{innoresearcher2026,
  title        = {InnoResearcher: Evidence-Grounded Deep Research Agent with Sequential Rolling-Manuscript Synthesis},
  author       = {{InnoResearcher Team}},
  howpublished = {Shanghai Institute of AI for Education (iAIE), East China Normal University},
  year         = {2026},
  url          = {https://sawyercooper.github.io/InnoResearcher/}
}
```

本项目基于 **Apache License 2.0** 开源发布，详见 [`LICENSE`](LICENSE)。
