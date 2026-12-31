<div align="center">

<img src="docs/assets/innoresearcher-logo.svg" alt="InnoResearcher Logo" width="56" height="56" />

# InnoResearcher

**循证驱动的长程深度研究智能体 · 滚动全文上下文合成架构**

*华东师范大学 · 上海智能教育研究院（iAIE, ECNU）*  
*[「启创·InnoSpark」智能教育生态](https://innospark.cn/)成员*

[![DRB1 官方榜单](https://img.shields.io/badge/DRB1_官方榜单-总榜第2_%C2%B7_开源第1_(56.79)-0d946e?style=for-the-badge)](https://huggingface.co/spaces/muset-ai/DeepResearch-Bench-Leaderboard)
[![中文主页](https://img.shields.io/badge/中文主页-国内直连-525ef4?style=for-the-badge)](https://innoresearcher-home.innospark.cn/?lang=zh)
[![GitHub Pages](https://img.shields.io/badge/GitHub_Pages-国际镜像-7882ff?style=for-the-badge)](https://sawyercooper.github.io/InnoResearcher/?lang=zh)
[![Backbone](https://img.shields.io/badge/基座模型-DeepSeek--V4.1--Flash-2563eb?style=for-the-badge)](#drb1-官方榜单成绩)
[![License](https://img.shields.io/badge/开源协议-Apache_2.0-0d946e?style=for-the-badge)](LICENSE)

<p>
  <a href="README.md">English</a> &nbsp;|&nbsp;
  <strong>简体中文</strong> &nbsp;·&nbsp;
  <a href="#drb1-官方榜单成绩">官方榜单</a> &nbsp;·&nbsp;
  <a href="#67-万篇教育学论文库专题实证">67万论文库</a> &nbsp;·&nbsp;
  <a href="#快速开始">快速开始</a> &nbsp;·&nbsp;
  <a href="#系统架构">系统架构</a> &nbsp;·&nbsp;
  <a href="#精选报告导览">精选报告</a> &nbsp;·&nbsp;
  <a href="#仓库结构">仓库结构</a>
</p>

</div>

---

| **56.79** | **183.1 / 360.9** | **67 万+ 论文库** | **DeepSeek-V4.1-Flash** |
| :---: | :---: | :---: | :---: |
| **DRB1 官方总榜第 2 · 开源第 1** *（GPT-5.5 RACE · Apache-2.0）* | DRB1 100 题篇均来源与证据卡（累计 `18,308` 条引用） | 接入中文教育学论文库实证（`3` 篇全学段报告 · `89` 种期刊） | 轻量基座 · 严格白名单溯源（`0` 泄露） |

## 项目简介

**InnoResearcher（`DeepSeek-V4.1-Flash`）** 是由**华东师范大学上海智能教育研究院（iAIE）**研发并开源（`Apache-2.0`）的循证驱动深度研究智能体。系统旨在基于轻量级 Flash 基座实现高信息密度与可核验的长篇研究报告合成，将联网初探规划、多渠道结构化证据卡猎取、按章 BM25 路由、滚动全文上下文串行撰写与引用守恒局部精修纳入统一的信源白名单契约之中。

在 **DeepResearch Bench（DRB1 · GPT-5.5 RACE）** 官方榜单上，InnoResearcher 取得 **56.79** 综合总分——位列**全球总榜第 2**（仅距闭源榜首 `0.03` 分）、**全部开源系统第 1**（较同为 `DeepSeek-V4.1-Flash` 基座的 MIT 开源系统 `EvoCrew` 领先 `+0.47` 分），并在**指令遵循维度（`56.59`）**位居榜单前四之首。

除通用公网研究基准外，InnoResearcher 的可插拔检索架构可无缝对接垂直专业知识库——我们在**67 万篇中文教育学学术论文库（`edu_paper`）**专题实证中，结合 `Semantic Scholar` 国际文献跨语种融合，系统完成了覆盖**高等教育、职业教育与基础教育**全学段的三篇深度专题报告，全面输出标准 **GB/T 7714** 参考文献著录，实现 **`1.000`** 结构化引用精度与零幻觉溯源。

本公开仓库完整提供可运行的 **5 阶段 `innoresearcher` 开源引擎代码**（`src/innoresearcher/`）、**DRB1** 100 道基准题的官方提交文件（[`data/InnoResearcher_DeepSeek-V4.1-Flash.jsonl`](data/InnoResearcher_DeepSeek-V4.1-Flash.jsonl)）、独立可读 Markdown 报告（[`reports/zh/`](reports/zh/)、[`reports/en/`](reports/en/) 与 [`reports/edu/`](reports/edu/)），以及交互式**项目主页**（国内直连：[innoresearcher-home.innospark.cn](https://innoresearcher-home.innospark.cn/?lang=zh) · GitHub Pages 镜像：[sawyercooper.github.io/InnoResearcher](https://sawyercooper.github.io/InnoResearcher/?lang=zh) —— 线上展示 **93 篇精选公开报告**，其中 **48 篇**支持交互工作台全文阅读与逐条溯源）。

---

## DRB1 官方榜单成绩

**DeepResearch Bench（DRB1 · GPT-5.5 RACE）** 官方榜单前四实录（[HuggingFace 官方实时榜单](https://huggingface.co/spaces/muset-ai/DeepResearch-Bench-Leaderboard)）：

| 排名 | 系统名称 | Overall 总分 | Comp. 全面性 | Insight 洞察 | Inst. 指令 | Read. 可读性 | 开源许可 |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 🥇 `1` | TerseMind DeepResearch | **56.82** | **58.03** | **58.25** | 56.34 | 51.26 | Closed-source |
| 🥈 `2` | **InnoResearcher (DeepSeek-V4.1-Flash)** *（**开源第 1**）* | **56.79** | 57.64 | 58.10 | **56.59** | 51.89 | **Apache-2.0** |
| 🥉 `3` | Cellcog Max | 56.72 | 57.06 | 57.67 | 56.58 | **53.81** | Proprietary |
| `4` | EvoCrew (deepseek-v4.1-flash) | 56.32 | 56.61 | 57.99 | 56.01 | 51.89 | MIT |

---

## 67 万篇教育学论文库专题实证

为验证系统在垂直专业学术知识库上的循证深度，我们将可插拔检索框架接入 **[EduPaper 教育论文数据服务](https://search-site.innospark.cn/)**（`edu_paper` —— 连续收录 **1977—2025 年共 49 年**、**291 种**北大 / 南大 / CSCD 中文核心期刊，含 **670,822 条**论文元数据、**670,794 篇**重建 Markdown 全文与确定性 **GB/T 7714-2015** 引文），并与 `Semantic Scholar` 国际教育文献跨语种融合。在覆盖中国**高等教育、职业教育、基础教育**全学段的三篇专题实证中，累计引用 **357 篇独立同行评议文献**（含 **`89`** 种中文教育学核心期刊的 `292` 篇论文 + `65` 篇国际研究、`1,623` 处行内标注），实现 **`1.000`** 结构化引用精度与 **`0`** 内部标记泄露：

| 学段专题 | 报告标题 | 引用文献 | 中文期刊 | 证据卡 | 正文字数 | 查阅入口 |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **高等教育**（`edu_01`） | 人工智能与大语言模型赋能中国高等教育数字化转型：教学范式、评价改革、伦理治理与教师胜任力（2021—2025） | `93` *（93 中文期刊）* | `53` 种 | `152` | `51,914` | [工作台全文](https://innoresearcher-home.innospark.cn/?lang=zh&sample=edu_01#workspace) · [原始 .md](reports/edu/edu_01.md) |
| **职业教育**（`edu_02`） | 中国职业教育数字化转型与产教融合（2021—2025）：四大主题现状、机制性瓶颈与分阶段推进路线 | `89` *（80 中文 + 9 国际）* | `31` 种 | `174` | `65,634` | [工作台全文](https://innoresearcher-home.innospark.cn/?lang=zh&sample=edu_02#workspace) · [原始 .md](reports/edu/edu_02.md) |
| **基础教育**（`edu_03`） | 基础教育阶段人工智能自适应学习与精准教学：实证效果、应用边界与减负提质机制 | `175` *（119 中文 + 56 国际）* | `47` 种 | `325` | `55,751` | [工作台全文](https://innoresearcher-home.innospark.cn/?lang=zh&sample=edu_03#workspace) · [原始 .md](reports/edu/edu_03.md) |

### 启用 67 万篇中文教育学论文库接口（`edu_paper`）

本 Apache-2.0 公开仓库现已同步内置 **67 万篇中文教育学论文库原生检索适配器**（[`src/innoresearcher/plugins/retrieval/adapters/edu_paper.py`](src/innoresearcher/plugins/retrieval/adapters/edu_paper.py)），与原有的 **13 个公开检索适配器**共同组成 **14 个可插拔检索源**（支持全文 Markdown 自动落盘与标准 GB/T 7714 引文著录）。出于学术数据授权与安全规范，**本仓库不提供默认 API Key**：

- **默认安全降级（Fail-Open）**：在 `.env` 中将 `EDU_PAPER_API_KEY=` 留空时，系统会自动跳过 `edu_paper` 并正常使用全部公开检索适配器，不影响开箱运行。
- **如何申请 API Key**：前往 **[EduPaper 服务官网](https://search-site.innospark.cn/#apply)**（`search-site.innospark.cn`）浏览 1977—2025 年 291 种核心期刊 670,822 条语料详情并一键发起邮件申请，或直接致信 **[yhguo@mail.ecnu.edu.cn](mailto:yhguo@mail.ecnu.edu.cn)**（注明姓名与机构、使用场景、预计调用量与所需权限），通常 1 个工作日内审批并分配独立配额（**华东师范大学上海智能教育研究院 iAIE**）。
- **配置密钥后快速验证**：
  ```bash
  # 1. 在 .env 中填入申请到的 EDU_PAPER_API_KEY=<your_key>
  # 2. 使用 doctor 探针验证论文库连通性、ReplayCache 缓存与 GB/T 7714 引用闭环：
  uv run innoresearcher doctor --config configs/default.yaml --env-file .env \
    --adapter edu_paper --query "人工智能 高等教育数字化"
  ```
- **纯公网评测隔离**：若环境变量中已配置 `EDU_PAPER_API_KEY`，但希望在通用公网基准评测中禁用该渠道，可在 [`configs/default.yaml`](configs/default.yaml) 的 `retrieval.adapters.disabled_adapters` 中加入 `"edu_paper"` 即可强制隔离。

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
| **02 · 广域证据猎取与路由** *（阶段 2–3）* | **多轮广域猎取 + 饱和度门控 + BM25 路由** — 容错抓取网页、PDF 与可插拔垂域学术论文库，沉淀带 `[S:12hex]` 白名单锚点的结构化证据卡，并按相关性将**主责卡**与**支撑卡**映射至章节蓝图。 | **结构化无损证据路由**：DRB1 篇均沉淀 `360.9` 张定量证据卡，避免暴力压缩丢失细节，也避免全库硬塞导致上下文过载。 |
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

**48 篇精选报告**（含 3 篇 67 万中文教育论文库实证 + 45 篇跨学科 DRB1 代表报告）均可在[在线交互工作台](https://innoresearcher-home.innospark.cn/?lang=zh#workspace)完整滚动阅读、按章跳转并点击任意 `[n]` 核验原始网页、DOI 或 GB/T 7714 期刊引文，下表列举部分代表案例：

| 编号 | 轨道 | 学科 / 专题 | 报告标题 | 来源数 | 证据卡 | 查阅入口 |
| :---: | :---: | :--- | :--- | :---: | :---: | :--- |
| `edu_01` | 67万论文库 | 高等教育 | 人工智能与大语言模型赋能中国高等教育数字化转型（2021—2025） | 93 | 152 | [工作台全文](https://innoresearcher-home.innospark.cn/?lang=zh&sample=edu_01#workspace) · [原始 .md](reports/edu/edu_01.md) |
| `edu_02` | 67万论文库 | 职业教育 | 中国职业教育数字化转型与产教融合（2021—2025） | 89 | 174 | [工作台全文](https://innoresearcher-home.innospark.cn/?lang=zh&sample=edu_02#workspace) · [原始 .md](reports/edu/edu_02.md) |
| `edu_03` | 67万论文库 | 基础教育 | 基础教育阶段人工智能自适应学习与精准教学 | 175 | 325 | [工作台全文](https://innoresearcher-home.innospark.cn/?lang=zh&sample=edu_03#workspace) · [原始 .md](reports/edu/edu_03.md) |
| `021` | DRB1 中文 | 教育与就业 | 人工智能与教育的双向作用：应用现状、落地场景、现实挑战与高端人才培养体系 | 273 | 433 | [工作台全文](https://innoresearcher-home.innospark.cn/?lang=zh&sample=21#workspace) · [原始 .md](reports/zh/021.md) |
| `071` | DRB1 英文 | 教育与就业 | AIGC in K-12 Classrooms: A Global Case Atlas of Application Categories & Evidence | 259 | 429 | [工作台全文](https://innoresearcher-home.innospark.cn/?lang=en&sample=71#workspace) · [Raw .md](reports/en/071.md) |
| `042` | DRB1 中文 | 体育与健身 | 中小学生每天综合体育活动2小时：现状测度、影响因素与政策落地路径 | 87 | 178 | [工作台全文](https://innoresearcher-home.innospark.cn/?lang=zh&sample=42#workspace) · [原始 .md](reports/zh/042.md) |
| `014` | DRB1 中文 | 科学与技术 | 全球数学与量子计算交叉团队图谱：五维比较与未来5–10年突破潜力评估 | 369 | 738 | [工作台全文](https://innoresearcher-home.innospark.cn/?lang=zh&sample=14#workspace) · [原始 .md](reports/zh/014.md) |
| `069` | DRB1 英文 | 软件开发 | Google A2A and Anthropic MCP: Layer Differences, Composition Patterns & Trade-offs | 120 | 228 | [工作台全文](https://innoresearcher-home.innospark.cn/?lang=en&sample=69#workspace) · [Raw .md](reports/en/069.md) |
| `062` | DRB1 英文 | 科学与技术 | Scaling Trapped-Ion Quantum Computing: A Comparative Assessment | 279 | 525 | [工作台全文](https://innoresearcher-home.innospark.cn/?lang=en&sample=62#workspace) · [Raw .md](reports/en/062.md) |
| `006` | DRB1 中文 | 金融与商业 | 全球具身智能技术路线图谱：四条范式的工程权衡与代表公司全景 | 344 | 563 | [工作台全文](https://innoresearcher-home.innospark.cn/?lang=zh&sample=6#workspace) · [原始 .md](reports/zh/006.md) |

> 查看全部 **93 篇线上公开展示报告**（**48 篇**工作台可读全文）：[在线检索目录](https://innoresearcher-home.innospark.cn/?lang=zh#reports)，或直接浏览仓库内 [`reports/edu/`](reports/edu/)（`edu_01.md–edu_03.md`）、[`reports/zh/`](reports/zh/)（`002.md–050.md`）与 [`reports/en/`](reports/en/)（`051.md–100.md`）。

---

## 仓库结构

```text
InnoResearcher/
├── src/innoresearcher/                          # 可运行 5 阶段深度研究引擎源码（Apache-2.0）
│   ├── config.py                                # 零全局状态的显式 Pydantic 配置模型
│   ├── core/                                    # 分级模型路由、信源注册表、引用解析与报告诊断
│   ├── plugins/retrieval/                       # 14 个检索适配器（13 公开 + edu_paper）、ReplayCache 与网页抓取器
│   ├── research/                                # 5 阶段流水线（规划、取证、蓝图、滚动撰写、精修）
│   └── cli/                                     # 命令行入口（`innoresearcher run` / `doctor`）
├── configs/default.yaml                         # 通用 OpenAI 兼容模型与检索默认配置
├── tests/                                       # 离线单元测试与 5 阶段 Mock 端到端测试集
├── docs/                                        # GitHub Pages 中英双语交互展示站
│   ├── index.html · styles.css · app.js         # 完整全文阅读器、引用核验器、榜单表与 SVG 数据图
│   ├── assets/                                  # 品牌徽标与中/英双语矢量架构图
│   └── data/                                    # 官方榜单成绩、93 篇公开检索索引与 48 篇交互全文数据
├── data/
│   └── InnoResearcher_DeepSeek-V4.1-Flash.jsonl # DRB1 官方 100 题提交文件（17.5 MB）
├── reports/
│   ├── edu/                                     # 3 篇 67 万中文教育学论文库实证报告（edu_01.md–edu_03.md）
│   ├── zh/                                      # 49 篇独立中文 DRB1 报告（002.md–050.md）
│   └── en/                                      # 50 篇独立英文 DRB1 报告（051.md–100.md）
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
  author       = {宋畅, 郭永恒, 郝昊},
  howpublished = {Shanghai Institute of AI for Education (iAIE), East China Normal University},
  year         = {2026},
  url          = {https://innoresearcher-home.innospark.cn/}
}
```

本项目基于 **Apache License 2.0** 开源发布，详见 [`LICENSE`](LICENSE)。
