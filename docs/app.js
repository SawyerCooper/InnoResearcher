/* ==========================================================================
   InnoResearcher V3 Interactive Showcase Controller
   - Bilingual EN / ZH engine (?lang=zh|en, localStorage, circular FAB)
   - Official DRB1 (GPT-5.5 RACE) #2 Overall / #1 Open-Source (56.79) Panel
     + Top-4 Leaderboard Comparison Table
   - Vertical 670k+ Chinese Education Papers Corpus Showcase (3 Live Reports)
   - Full-Report On-Demand Workspace Viewer (48 curated reports: 3 Edu DB + 45 DRB1;
     clickable outline jump, web/DOI/GB-T 7714 citation inspector, fullscreen)
   - Bilingual Vector SVG Architecture Diagram + Zoom Lightbox
   - Pure-SVG Dark Telemetry Charts + Searchable 93-Report Public Explorer
   ========================================================================== */

(() => {
  "use strict";

  const REPO_BASE = "https://github.com/SawyerCooper/InnoResearcher/blob/main/";
  const LEADERBOARD_URL =
    "https://huggingface.co/spaces/muset-ai/DeepResearch-Bench-Leaderboard";
  const ASSET_VER = "20261230v1";

  const I18N = {
    en: {
      page_title: "InnoResearcher — #1 Open-Source Deep Research Agent on DRB1 | iAIE, ECNU",
      nav_overview: "Overview",
      nav_architecture: "Architecture",
      nav_capabilities: "Leaderboard",
      nav_edu: "Edu Corpus",
      nav_reports: "93 Reports",
      nav_ecosystem: "Ecosystem",
      nav_github: "GitHub Repo",
      hero_badge:
        "DRB1 Official #2 Overall · #1 Open-Source (56.79) · DeepSeek-V4.1-Flash · InnoSpark Ecosystem",
      hero_title_1: "Evidence-Grounded Deep Research,",
      hero_title_2: "Built for Verifiable Long-Form Synthesis",
      hero_subtitle:
        "Achieving 56.79 (#2 Overall, #1 Open-Source under Apache-2.0) on DeepResearch Bench (GPT-5.5) with a lightweight DeepSeek-V4.1-Flash backbone, InnoResearcher extends seamlessly from open-web investigation to a 670,000+ Chinese education academic papers corpus with strict whitelist citation traceability.",
      hero_cta_primary: "Explore 93 Reports",
      hero_cta_edu: "670k+ Edu Papers Showcase",
      hero_cta_secondary: "Official DRB1 Leaderboard",
      ws_expand: "Fullscreen",
      ws_collapse: "Exit Fullscreen",
      ws_open_full: "Raw .md on GitHub",
      ws_sidebar_title: "Interactive Full Reports (48)",
      ws_sample_search_ph: "Filter 48 full reports…",
      filter_all: "All",
      filter_edu: "670k+ Edu",
      ws_sidebar_note:
        "Scroll full reports, click any outline heading to jump, or click any [n] citation to verify its source or GB/T 7714 reference.",
      ws_complete_badge: "Complete Full Text",
      ws_gbt_badge: "Full Text · GB/T 7714",
      ws_prompt_label: "DRB1 Research Prompt",
      ws_prompt_label_edu: "Academic Research Prompt · 670k+ Edu Papers DB",
      ws_complete_note:
        "End of complete report. All numbered inline citations resolve against the registered bibliography in the right inspector.",
      ws_open_github_file: "Open Raw Markdown on GitHub",
      ws_inspector_metrics: "Report Grounding Profile",
      kpi_sources: "Unique Sources",
      kpi_cards: "Evidence Cards",
      kpi_sections: "Sections",
      kpi_table_rows: "Table Rows",
      ws_inspector_cite: "Verified Citation Inspector",
      ws_verify_source: "Verify Original Source ↗",
      ws_verify_doi: "Verify via DOI ↗",
      ws_verify_s2: "Verify on Semantic Scholar ↗",
      ws_cite_gbt_badge: "GB/T 7714 Peer-Reviewed Journal · 670k+ Edu DB",
      ws_cite_jump_ph: "Jump #…",
      ws_inspector_outline: "Jump to Chapter",
      stat_score: "DRB1 Official #2 · #1 Open-Source",
      stat_sources: "DRB1 Mean Sources · 360.9 Cards",
      stat_edu: "Edu Papers DB · 89 Core Journals",
      stat_grounding: "Whitelist Grounding · 0 ID Leaks",
      arch_title: "End-to-End Evidence-Grounded Architecture",
      arch_subtitle:
        "InnoResearcher decouples scout-first planning, multi-round evidence card harvesting across open-web & vertical academic channels with BM25 section routing, and sequential rolling-manuscript synthesis guarded by a citation-preserving diff-patch editor.",
      arch_fig_tag: "System Overview · Stages 1–5",
      arch_zoom: "Click to Zoom",
      arch_caption:
        "Adaptive Framing · Multi-Channel Acquisition (Web + PDF + Academic DBs) · BM25 Evidence Routing · Sequential Rolling Synthesis · Citation-Preserving Diff-Patch",
      sum1_tag: "Evidence Grounding",
      sum1_title: "Built on Registered Sources",
      sum1_desc:
        "Every factual assertion and comparison table is anchored to registered primary web documents or full-text peer-reviewed papers fetched during execution, preventing hallucinated URLs or orphaned citation indices.",
      sum2_tag: "Long-Form Coherence",
      sum2_title: "Rolling Manuscript Memory",
      sum2_desc:
        "Writing sequentially with prior manuscript visibility eliminates siloed repetition across chapters while maintaining rich quantitative detail and consistent analytical framing.",
      sum3_tag: "Backbone & Extensibility",
      sum3_title: "#1 Open-Source on Flash + Pluggable DBs",
      sum3_desc:
        "Delivers 56.79 (#2 Overall, #1 Open-Source) on DeepSeek-V4.1-Flash across 22 DRB1 domains, and plugs directly into vertical knowledge corpora such as our 670,000+ Chinese education papers database.",
      caps_title_sub: "Engineered for Verifiable Research Depth",
      caps_intro:
        "Developed at the Shanghai Institute of AI for Education (iAIE, ECNU), InnoResearcher pairs a lightweight DeepSeek-V4.1-Flash backbone with disciplined evidence routing, sequential synthesis, and hard citation contracts—reaching 56.79 on DeepResearch Bench (GPT-5.5) while extending cleanly to vertical academic corpora.",
      pil1_title: "Strict Whitelist Citation Traceability",
      pil1_desc:
        "18,308 DRB1 refs + 357 Edu DB peer-reviewed refs (1,623 inline markers) verified with zero internal-ID leaks, zero bare body URLs, and 99.99%+ grounding precision.",
      pil2_title: "Pluggable Web & Vertical Academic Retrieval",
      pil2_desc:
        "Ships with 14 retrieval adapters (13 open/public + native edu_paper for the 670k+ Chinese Edu Papers DB with GB/T 7714 citations; 69–369 sources/report on DRB1, median 180).",
      pil3_title: "Quantitative Tables & Instruction Precision",
      pil3_desc:
        "Leads the DRB1 Top 4 in Instruction Following (56.59) through structured comparison tables, explicit statistical boundaries, and disciplined scope adherence.",
      pil4_title: "Bilingual Generalization + Full-Continuum Education",
      pil4_desc:
        "100/100 completion across 22 DRB1 domains (50 EN + 50 ZH) plus 3 full-continuum Chinese education reports fusing core domestic journals with international meta-analyses.",
      dc1_eyebrow: "DeepResearch Bench (DRB1 · GPT-5.5 RACE)",
      dc1_title: "Official Leaderboard Results",
      dc1_status_pending: "Verification In Progress",
      dc1_status_verified: "Official #2 · #1 Open-Source",
      dc2_eyebrow: "100-Task DRB1 Verified Telemetry",
      dc2_title: "Evidence & Source Depth by Domain",
      dc2_show_all: "Show all 22",
      dc2_show_top: "Show top 10",
      legend_src: "Avg. Unique Sources",
      legend_crd: "Avg. Evidence Cards",
      edu_tag: "Vertical Academic Grounding · 670,000+ Papers DB",
      edu_title: "Education Academic Papers Corpus Showcase",
      edu_subtitle:
        "Demonstrating InnoResearcher's pluggable retrieval architecture in vertical domain research: connecting EduPaper (1977–2025, 291 Chinese PKU/CSSCI/CSCD core education journals, 670,822 metadata records & 670,794 full-text Markdown papers with deterministic GB/T 7714-2015 citations) alongside cross-lingual Semantic Scholar fusion across Higher, Vocational, and K-12 Education.",
      edu_kpi_1: "Indexed Chinese Education Papers",
      edu_kpi_2: "Cited Peer-Reviewed Papers (292 CN + 65 Int'l)",
      edu_kpi_3: "Unique Chinese Education Journals Cited",
      edu_kpi_4: "Structural Citation Precision · 1,623 Markers",
      edu_adapter_note:
        "Adapter open-sourced & ready to plug in: This repository ships with 13 open/public retrieval adapters plus the native edu_paper adapter for EduPaper (1977–2025, 291 core journals, 670,822 records, full-text Markdown + GB/T 7714-2015). No API key (EDU_PAPER_API_KEY) is bundled—it fails open safely when unset. Apply for an academic or developer key via the EduPaper portal or email yhguo@mail.ecnu.edu.cn (typically approved within 1 business day).",
      edu_portal_btn: "EduPaper Service Portal (search-site.innospark.cn) ↗",
      edu_apply_btn: "Request API Key · yhguo@mail.ecnu.edu.cn ↗",
      rep_title: "93 Showcased Reports · 48 Full-Text Interactive",
      rep_subtitle:
        "Browse 90 curated DeepResearch Bench (DRB1) English & Chinese reports plus 3 vertical reports grounded in EduPaper—48 of which can be read in full inside the interactive citation workspace, while the complete 100-task DRB1 submission remains open in JSONL.",
      rep_search_ph: "Search by ID, title, prompt, or domain…",
      rep_tab_all: "All (93)",
      rep_tab_edu: "Edu DB (3)",
      rep_all_domains: "All Domains (DRB1 + Edu DB)",
      rep_jsonl_link: "Download / View Official DRB1 JSONL (17.5 MB) ↗",
      th_id: "ID",
      th_lang: "Track",
      th_domain: "Domain",
      th_title: "Generated Report Title",
      th_sources: "Sources",
      th_cards: "Cards",
      th_action: "Inspect",
      eco_tag: "「启创·InnoSpark」 Intelligent Education Ecosystem",
      eco_title: "Connecting Foundation Models, Verifiable Knowledge & Research Agents",
      eco_desc:
        "InnoResearcher is developed within the research ecosystem of the Shanghai Institute of AI for Education (iAIE, ECNU), complementing the 「启创·InnoSpark」 suite of educational foundation models, knowledge engines, and agent platforms.",
      eco_c1_role: "Foundation Model",
      eco_c1_desc: "Education-specialized foundation LLM built for pedagogy, reasoning, and personalized learning.",
      eco_c2_role: "Knowledge Engine",
      eco_c2_desc: "Structured, traceable educational knowledge engine grounding downstream generation.",
      eco_c3_role: "Agent Platform",
      eco_c3_desc: "Task planning, memory, and multi-agent execution middle platform for real-world scenarios.",
      eco_c4_role: "Deep Research Agent",
      eco_c4_desc: "#1 Open-Source on DRB1 (56.79) & extensible to 670k+ education academic papers with GB/T 7714 traceability.",
      meta_title: "Benchmark & Release Profile",
      meta_k1: "System Name",
      meta_k_rank: "Official DRB1 Score",
      meta_v_rank: "#2 Overall (56.79) · #1 Open-Source (Apache-2.0)",
      meta_lb_link: "HF Leaderboard ↗",
      meta_k2: "Institution",
      meta_v2: "Shanghai Institute of AI for Education (iAIE), East China Normal University",
      meta_k3: "License & Releases",
      meta_v3: "Apache-2.0 Engine + 93 Showcased Reports (48 Full-Text Interactive) + 100-Task DRB1 JSONL",
      meta_k4: "DRB1 Submission",
      bib_title: "Citation",
      bib_copy: "Copy BibTeX",
      bib_copied: "Copied!",
      footer_authors: "Chang Song, Yongheng Guo, Hao Hao",
      footer_org: "Shanghai Institute of AI for Education (iAIE), East China Normal University (ECNU)",
      footer_repo: "GitHub Repository",
      footer_edupaper: "EduPaper Data Service",
      footer_lb: "DRB1 Leaderboard",
      footer_contact: "Contact / Issues",
      footer_innospark: "InnoSpark Ecosystem",
      dyn_loading_report: "Loading complete report…",
      dyn_tail_summary: (n) =>
        `End of complete report · All ${n} registered references can be verified via inline [n] pills or the right inspector.`,
      dyn_showing: (n, total) => `Showing ${n} of ${total} reports`,
      dyn_preview: "Read Full",
      dyn_read_md: "Raw .md ↗",
      dyn_sources_unit: (n) => `${n} sources`,
      dyn_papers_unit: (n) => `${n} papers`,
      dyn_completion: "DRB1 Completion (EN+ZH)",
      dyn_en_body: "DRB1 EN Body (50)",
      dyn_zh_body: "DRB1 ZH Body (50)",
      dyn_total_refs: "DRB1 Verified Refs",
      dyn_domain_foot: (c) =>
        `Range across 100 tasks: ${c.min_unique_sources}–${c.max_unique_sources} sources (median ${c.median_unique_sources}) · ${c.min_evidence_cards}–${c.max_evidence_cards} cards (median ${c.median_evidence_cards})`,
      lb_callout_title: "Rank #2 Overall · #1 Open-Source (Apache-2.0)",
      lb_callout_sub: "Only 0.03 behind closed-source #1 · #1 in Instruction Following (56.59) among Top 4",
      lb_fact_gap_k: "Gap to Closed #1",
      lb_fact_gap_v: "-0.03 pts",
      lb_fact_inst_k: "Instruction Following",
      lb_fact_inst_v: "56.59 (#1 in Top 4)",
      lb_fact_oss_k: "vs. #2 Open-Source",
      lb_fact_oss_v: "+0.47 (same Flash)",
      lb_fact_model_k: "Backbone",
      lb_fact_model_v: "DeepSeek-V4.1-Flash",
      ws_lang_edu_chip: "ZH · 670k+ Edu DB",
      dyn_foot_pending: "Protocol: 1× official article clean + 3× GPT-5.5 RACE scoring passes (averaged).",
      dyn_foot_verified: "Official DRB1 (GPT-5.5 RACE) Top-4 snapshot · HuggingFace Leaderboard",
      dyn_foot_lb_link: "View Live Leaderboard ↗",
      dim_overall: "Overall",
      dim_comp: "Comprehensiveness",
      dim_ins: "Insight",
      dim_inst: "Instruction Following",
      dim_read: "Readability",
      lb_th_rank: "#",
      lb_th_model: "System",
      lb_th_overall: "Overall",
      lb_th_comp: "Comp",
      lb_th_ins: "Insight",
      lb_th_inst: "Inst",
      lb_th_read: "Read",
      lb_th_lic: "License",
      lb_oss_tag: "#1 OSS",
      edu_stat_papers: "Papers",
      edu_stat_venues: "Journals",
      edu_stat_cards: "Cards",
      edu_stat_chars: "Chars",
      edu_btn_read: "Read in Workspace",
      edu_mix_cn_only: (cn) => `${cn} CN Core Journals`,
      edu_mix_hybrid: (cn, intl) => `${cn} CN + ${intl} Int'l`,
      edu_orig_title_prefix: "Original ZH report · ",
    },
    zh: {
      page_title: "InnoResearcher — DRB1 开源第一循证深度研究智能体 | 华东师范大学上海智能教育研究院 (iAIE)",
      nav_overview: "总览",
      nav_architecture: "系统架构",
      nav_capabilities: "榜单与能力",
      nav_edu: "67万论文库",
      nav_reports: "93 篇展示报告",
      nav_ecosystem: "启创生态",
      nav_github: "GitHub 仓库",
      hero_badge:
        "DRB1 官方总榜第 2 · 开源第 1（56.79）· DeepSeek-V4.1-Flash · 启创·InnoSpark 生态",
      hero_title_1: "循证驱动的长程深度研究，",
      hero_title_2: "让每一条结论皆有据可循",
      hero_subtitle:
        "基于轻量级 DeepSeek-V4.1-Flash 基座在 DeepResearch Bench（GPT-5.5）官方榜单斩获 56.79 分（全球总榜第 2、Apache-2.0 开源第 1），并支持无缝接入 67 万篇中文教育学核心论文库等垂域学术渠道，以严格白名单溯源契约合成高密度长篇研究报告。",
      hero_cta_primary: "浏览 93 篇展示报告",
      hero_cta_edu: "67 万教育论文库专题",
      hero_cta_secondary: "查看 DRB1 官方榜单",
      ws_expand: "全屏阅读",
      ws_collapse: "退出全屏",
      ws_open_full: "GitHub 原始 .md",
      ws_sidebar_title: "全文交互工作台（48 篇）",
      ws_sample_search_ph: "筛选 48 篇全文报告…",
      filter_all: "全部",
      filter_edu: "67万论文库",
      ws_sidebar_note:
        "支持自由滚动阅读全文、点击右侧大纲直达对应章节，或点击任意 [n] 核验原始网页、DOI 及 GB/T 7714 期刊引文。",
      ws_complete_badge: "完整全文",
      ws_gbt_badge: "全文 · GB/T 7714 引文",
      ws_prompt_label: "DRB1 原始研究题目",
      ws_prompt_label_edu: "67 万篇中文教育论文库研究题目",
      ws_complete_note: "已到达本篇报告末尾，全文所有编号引用均可点击并在右侧溯源核验。",
      ws_open_github_file: "在 GitHub 查看原始 Markdown",
      ws_inspector_metrics: "本篇循证画像",
      kpi_sources: "独立来源数",
      kpi_cards: "结构化证据卡",
      kpi_sections: "一级章节数",
      kpi_table_rows: "表格总行数",
      ws_inspector_cite: "引用溯源核验器",
      ws_verify_source: "核验原始网页 ↗",
      ws_verify_doi: "通过 DOI 核验原文 ↗",
      ws_verify_s2: "在 Semantic Scholar 核验 ↗",
      ws_cite_gbt_badge: "GB/T 7714 核心期刊 · 67 万教育论文库实证",
      ws_cite_jump_ph: "跳转编号…",
      ws_inspector_outline: "章节目录直达",
      stat_score: "DRB1 官方总榜第 2 · 开源第 1",
      stat_sources: "DRB1 篇均信源 · 360.9 证据卡",
      stat_edu: "中文教育论文库 · 89 种核心期刊",
      stat_grounding: "白名单引用闭环 · 0 内部泄露",
      arch_title: "端到端循证深度研究架构",
      arch_subtitle:
        "将先初探后规划、多渠道（公网 + 垂域学术论文库）证据卡猎取与 BM25 按章路由、以及滚动上下文串行撰写与白名单 Diff-Patch 精修清晰解耦，确保每条结论皆可追溯至一手信源或同行评议论文。",
      arch_fig_tag: "系统总览 · 阶段 1–5",
      arch_zoom: "点击放大",
      arch_caption:
        "自适应规划 · 多渠道采集（公网 + PDF + 学术论文库）· BM25 证据路由 · 滚动串行合成 · 引用守恒 Diff-Patch",
      sum1_tag: "循证底座",
      sum1_title: "全部立足真实注册信源",
      sum1_desc:
        "每一条事实断言与表格数据均绑定执行期真实抓取的一手网页或同行评议全文论文，从源头杜绝虚构 URL 或悬空引用编号。",
      sum2_tag: "长文连贯",
      sum2_title: "滚动全文上下文记忆",
      sum2_desc:
        "串行撰写模式使后续章节直接感知前文已确立论据，避免跨章复抄与口径打架，同时保持高信息密度。",
      sum3_tag: "轻量基座 · 垂域可扩展",
      sum3_title: "Flash 开源第一 + 可插拔论文库",
      sum3_desc:
        "依托 DeepSeek-V4.1-Flash 在 DRB1 22 学科拿下 56.79（总榜第 2、开源第 1），并可即插即用对接 67 万篇中文教育学论文库等垂域知识库。",
      caps_title_sub: "以确定性工程约束守住研究深度",
      caps_intro:
        "InnoResearcher 由华东师范大学上海智能教育研究院（iAIE）研发，在轻量级 DeepSeek-V4.1-Flash 基座上融合严谨证据路由、滚动长文合成与硬性引用契约，在 DeepResearch Bench（GPT-5.5）取得 56.79 分，并可扩展接入专业垂域学术库。",
      pil1_title: "严格白名单引用溯源",
      pil1_desc:
        "DRB1 18,308 条参考文献 + 教育论文库 357 篇核心文献（1,623 处行内标注），零内部泄露、零正文裸 URL，溯源精度 ≥ 99.99%。",
      pil2_title: "公网与垂域学术库可插拔检索",
      pil2_desc:
        "Apache-2.0 开源版内置 14 个检索适配器（13 个公开检索源 + 67 万中文教育论文库原生 edu_paper 接口，DRB1 单篇 69–369 独立信源，中位数 180）。",
      pil3_title: "定量对比表与指令遵循领先",
      pil3_desc:
        "在 DRB1 前四名中位居指令遵循维度第一（56.59），以多维定量对比表、清晰统计口径与范围聚焦取代松散拼凑。",
      pil4_title: "22 学科中英均衡 + 全学段教育实证",
      pil4_desc:
        "兼顾 DRB1 22 学科 100 题（50 英 + 50 中）通用泛化，以及覆盖高教、职教、基础教育全学段的中文核心期刊与国际元分析融合实证。",
      dc1_eyebrow: "DeepResearch Bench (DRB1 · GPT-5.5 RACE)",
      dc1_title: "官方榜单评测结果",
      dc1_status_pending: "官方核验进行中",
      dc1_status_verified: "官方总榜第 2 · 开源第 1",
      dc2_eyebrow: "DRB1 100 题全量实测统计",
      dc2_title: "各学科篇均信源与证据卡深度",
      dc2_show_all: "展开全部 22 学科",
      dc2_show_top: "收起至前 10 学科",
      legend_src: "篇均独立来源数",
      legend_crd: "篇均证据卡数",
      edu_tag: "垂域学术循证拓展 · 67 万篇中文教育论文库",
      edu_title: "67 万篇教育学论文库专题实证",
      edu_subtitle:
        "展现系统面向垂域专业知识库的可扩展检索与合成效果：接入 EduPaper 教育论文数据服务（1977—2025 年共 49 年、291 种北大/南大/CSCD 中文核心期刊，670,822 条元数据与 670,794 篇重建 Markdown 全文，标准 GB/T 7714-2015 著录），并与 Semantic Scholar 国际文献跨语种融合，系统完成高等教育、职业教育与基础教育三篇深度专题报告。",
      edu_kpi_1: "中文教育学学术论文库规模",
      edu_kpi_2: "三篇累计引用同行评议文献（292 中文期刊 + 65 国际）",
      edu_kpi_3: "覆盖中文教育学术期刊种数",
      edu_kpi_4: "结构化引用精度 · 1,623 处行内标注",
      edu_adapter_note:
        "检索接口已同步开源：本仓库内置 13 个公开检索适配器与 EduPaper 原生接口（edu_paper，覆盖 1977—2025 年 291 种核心期刊 670,822 条元数据，支持全文 Markdown 与标准 GB/T 7714-2015 著录）。出于数据授权规范，仓库不提供默认 API Key（未配置 EDU_PAPER_API_KEY 时自动静默跳过）；如需申请密钥，可前往 EduPaper 服务官网或致信 yhguo@mail.ecnu.edu.cn（通常 1 个工作日内审批）。",
      edu_portal_btn: "访问 EduPaper 服务官网 (search-site.innospark.cn) ↗",
      edu_apply_btn: "申请 API Key · yhguo@mail.ecnu.edu.cn ↗",
      rep_title: "93 篇展示报告，48 篇交互可读全文",
      rep_subtitle:
        "公开展示 90 篇跨学科 DRB1 中英文报告及 3 篇基于 EduPaper 67 万篇教育论文库生成的专题报告，其中 48 篇支持在交互工作台滚动阅读全文并逐条核验引用；DRB1 完整 100 题官方提交文件亦开放供评测复核。",
      rep_search_ph: "按题号、标题、研究问题或学科检索…",
      rep_tab_all: "全部 (93)",
      rep_tab_edu: "教育论文库 (3)",
      rep_all_domains: "全部领域（DRB1 学科 + 3 教育专题）",
      rep_jsonl_link: "查看 / 下载 DRB1 官方提交 JSONL (17.5 MB) ↗",
      th_id: "编号",
      th_lang: "轨道",
      th_domain: "学科 / 专题",
      th_title: "报告标题",
      th_sources: "来源数",
      th_cards: "证据卡",
      th_action: "查阅",
      eco_tag: "「启创·InnoSpark」智能教育生态",
      eco_title: "贯通模型、知识与智能体，赋能智能教育与学术研究",
      eco_desc:
        "InnoResearcher 孵化于华东师范大学上海智能教育研究院（iAIE），与「启创·InnoSpark」教育大模型、知识引擎及智能体平台协同演进，将可核验深度研究能力延伸至教育研究与通用科研场景。",
      eco_c1_role: "教育大模型",
      eco_c1_desc: "面向育人导向、教学推理与个性化学习的垂直教育大模型基座。",
      eco_c2_role: "教育知识引擎",
      eco_c2_desc: "结构化、可追溯的专业知识底座，为生成与推理提供可核验依据。",
      eco_c3_role: "智能体中台",
      eco_c3_desc: "承接任务规划、记忆管理与多智能体协同执行的教育智能体平台。",
      eco_c4_role: "深度研究智能体",
      eco_c4_desc: "DRB1 开源第一（56.79），并支持接入 67 万教育论文库实现 GB/T 7714 学术溯源合成。",
      meta_title: "评测榜单与开源发布信息",
      meta_k1: "系统名称",
      meta_k_rank: "DRB1 官方成绩",
      meta_v_rank: "全球总榜第 2（56.79）· 开源系统第 1（Apache-2.0）",
      meta_lb_link: "官方榜单 ↗",
      meta_k2: "所属单位",
      meta_v2: "华东师范大学 上海智能教育研究院（iAIE）",
      meta_k3: "开源协议与内容",
      meta_v3: "Apache-2.0 开源引擎 + 93 篇线上展示报告（48 篇交互全文） + 100 题 DRB1 官方 JSONL",
      meta_k4: "DRB1 官方提交",
      bib_title: "引用方式",
      bib_copy: "复制 BibTeX",
      bib_copied: "已复制！",
      footer_authors: "宋畅、郭永恒、郝昊",
      footer_org: "华东师范大学 上海智能教育研究院（iAIE, ECNU）",
      footer_repo: "GitHub 仓库",
      footer_edupaper: "EduPaper 论文数据服务",
      footer_lb: "DRB1 官方榜单",
      footer_contact: "交流与反馈 (Issues)",
      footer_innospark: "启创·InnoSpark 官网",
      dyn_loading_report: "正在按需加载完整报告全文…",
      dyn_tail_summary: (n) =>
        `已阅读至全文末尾 · 本篇全部 ${n} 条已登记参考文献均可通过正文 [n] 或右侧核验器溯源查证。`,
      dyn_showing: (n, total) => `当前显示 ${n} / ${total} 篇报告`,
      dyn_preview: "工作台读全文",
      dyn_read_md: "原始 .md ↗",
      dyn_sources_unit: (n) => `${n} 独立源`,
      dyn_papers_unit: (n) => `${n} 篇论文`,
      dyn_completion: "DRB1 全量完成（英+中）",
      dyn_en_body: "DRB1 英文篇均 (50)",
      dyn_zh_body: "DRB1 中文篇均 (50)",
      dyn_total_refs: "DRB1 有效参考文献",
      dyn_domain_foot: (c) =>
        `100 题区间分布：独立来源 ${c.min_unique_sources}–${c.max_unique_sources}（中位数 ${c.median_unique_sources}） · 证据卡 ${c.min_evidence_cards}–${c.max_evidence_cards}（中位数 ${c.median_evidence_cards}）`,
      lb_callout_title: "全球总榜第 2 · 开源系统第 1（Apache-2.0）",
      lb_callout_sub: "仅距闭源榜首 0.03 分 · 指令遵循（56.59）前四第一",
      lb_fact_gap_k: "距闭源榜首",
      lb_fact_gap_v: "仅差 0.03 分",
      lb_fact_inst_k: "指令遵循 Inst",
      lb_fact_inst_v: "56.59（前四第 1）",
      lb_fact_oss_k: "领先开源第 2",
      lb_fact_oss_v: "+0.47（同基座）",
      lb_fact_model_k: "基座模型",
      lb_fact_model_v: "DeepSeek-V4.1-Flash",
      ws_lang_edu_chip: "中文 · 67万论文库",
      dyn_foot_pending: "官方流程：统一清洗 1 次 + 3 轮 GPT-5.5 RACE 独立评分取平均。",
      dyn_foot_verified: "DRB1（GPT-5.5 RACE）官方前四实录 · HuggingFace Leaderboard",
      dyn_foot_lb_link: "前往官方实时榜单 ↗",
      dim_overall: "综合总分 Overall",
      dim_comp: "全面性 Comp",
      dim_ins: "洞察深度 Insight",
      dim_inst: "指令遵循 Inst",
      dim_read: "可读性 Read",
      lb_th_rank: "排名",
      lb_th_model: "系统名称",
      lb_th_overall: "总分",
      lb_th_comp: "全面性",
      lb_th_ins: "洞察",
      lb_th_inst: "指令",
      lb_th_read: "可读",
      lb_th_lic: "许可",
      lb_oss_tag: "开源第 1",
      edu_stat_papers: "引用文献",
      edu_stat_venues: "中文期刊",
      edu_stat_cards: "证据卡",
      edu_stat_chars: "正文字数",
      edu_btn_read: "工作台读全文",
      edu_mix_cn_only: (cn) => `${cn} 篇中文核心期刊`,
      edu_mix_hybrid: (cn, intl) => `${cn} 中文期刊 + ${intl} 国际文献`,
      edu_orig_title_prefix: "中文原文报告 · ",
    },
  };

  const state = {
    lang: "en",
    userPickedSample: false,
    sampleFilter: "all",
    sampleQuery: "",
    activeSampleId: "71",
    activeCiteIdx: null,
    activeOutlineIdx: 0,
    wsExpanded: false,
    wsLoadSeq: 0,
    fullCache: Object.create(null),
    showAllDomains: false,
    catLang: "all",
    catDomain: "all",
    catQuery: "",
    metrics: null,
    catalog: [],
    samples: [],
  };

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));

  function t(key) {
    return I18N[state.lang][key] ?? I18N.en[key] ?? key;
  }

  function isEduSample(item) {
    return item && item.collection === "edu_db";
  }

  function formatSampleId(item) {
    if (isEduSample(item)) {
      const n = String(item.id).replace(/^edu_/, "");
      return state.lang === "zh" ? `教育库 #${n}` : `Edu DB #${n}`;
    }
    return `Task #${String(item.id).padStart(3, "0")}`;
  }

  function formatShortId(item) {
    if (isEduSample(item)) {
      const n = String(item.id).replace(/^edu_/, "");
      return state.lang === "zh" ? `教育库 #${n}` : `EDU #${n}`;
    }
    return `#${String(item.id).padStart(3, "0")}`;
  }

  function detectInitialLang() {
    const params = new URLSearchParams(window.location.search);
    const qLang = (params.get("lang") || "").toLowerCase();
    if (qLang === "zh" || qLang === "en") return qLang;
    try {
      const saved = localStorage.getItem("innoresearcher_lang");
      if (saved === "zh" || saved === "en") return saved;
    } catch (_) {
      // ignore storage restrictions
    }
    return "en";
  }

  function syncArchitectureAssets() {
    const src =
      (state.lang === "zh" ? "assets/architecture-zh.svg" : "assets/architecture-en.svg") +
      `?v=${ASSET_VER}`;
    const img = $("#arch-diagram-img");
    const lbImg = $("#arch-lightbox-img");
    if (img) img.src = src;
    if (lbImg) lbImg.src = src;
  }

  function applyStaticI18n() {
    document.documentElement.lang = state.lang === "zh" ? "zh-CN" : "en";
    document.title = t("page_title");
    $$("[data-i18n]").forEach((el) => {
      const val = t(el.dataset.i18n);
      if (typeof val === "string") el.textContent = val;
    });
    $$("[data-i18n-placeholder]").forEach((el) => {
      const val = t(el.dataset.i18nPlaceholder);
      if (typeof val === "string") el.placeholder = val;
    });
    const fab = $("#lang-fab");
    if (fab) fab.textContent = state.lang === "en" ? "中文" : "EN";
    const toggleBtn = $("#toggle-domains-btn");
    if (toggleBtn) {
      toggleBtn.textContent = state.showAllDomains ? t("dc2_show_top") : t("dc2_show_all");
    }
    const expLbl = $("#ws-expand-label");
    if (expLbl) {
      expLbl.textContent = state.wsExpanded ? t("ws_collapse") : t("ws_expand");
    }
    const bibCode = $("#bibtex-block code");
    if (bibCode) {
      const bibAuthor =
        state.lang === "zh"
          ? "宋畅, 郭永恒, 郝昊"
          : "Chang Song and Yongheng Guo and Hao Hao";
      bibCode.textContent =
        `@misc{innoresearcher2026,\n` +
        `  title  = {InnoResearcher: Evidence-Grounded Deep Research Agent\n` +
        `            with Sequential Rolling-Manuscript Synthesis},\n` +
        `  author = {${bibAuthor}},\n` +
        `  howpublished = {Shanghai Institute of AI for Education (iAIE),\n` +
        `                  East China Normal University},\n` +
        `  year   = {2026},\n` +
        `  url    = {https://innoresearcher-home.innospark.cn/}\n` +
        `}`;
    }
    syncArchitectureAssets();
  }

  /* ---------- Safe Fast Markdown Renderer (DocumentFragment, Zero Raw HTML) ---------- */
  function appendInlineNodes(parent, text, refsMap) {
    const tokenRe = /(\*\*[^*]+\*\*|`[^`]+`|\[\d+\])/g;
    let last = 0;
    let m;
    while ((m = tokenRe.exec(text)) !== null) {
      if (m.index > last) {
        parent.appendChild(document.createTextNode(text.slice(last, m.index)));
      }
      const tok = m[0];
      if (tok.startsWith("**") && tok.endsWith("**")) {
        const strong = document.createElement("strong");
        appendInlineNodes(strong, tok.slice(2, -2), refsMap);
        parent.appendChild(strong);
      } else if (tok.startsWith("`") && tok.endsWith("`")) {
        const code = document.createElement("code");
        code.textContent = tok.slice(1, -1);
        parent.appendChild(code);
      } else if (/^\[\d+\]$/.test(tok)) {
        const num = tok.slice(1, -1);
        if (refsMap && refsMap[num]) {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "cite-btn";
          btn.dataset.cite = num;
          btn.textContent = tok;
          btn.addEventListener("click", () => selectCitation(num));
          parent.appendChild(btn);
        } else {
          parent.appendChild(document.createTextNode(tok));
        }
      }
      last = tokenRe.lastIndex;
    }
    if (last < text.length) {
      parent.appendChild(document.createTextNode(text.slice(last)));
    }
  }

  function renderMarkdownTo(container, md, refsMap) {
    const frag = document.createDocumentFragment();
    const lines = md.split("\n");
    let i = 0;
    let h2Index = 0;

    while (i < lines.length) {
      const trimmed = lines[i].trim();
      if (!trimmed) {
        i++;
        continue;
      }
      if (trimmed.startsWith("#### ")) {
        const h4 = document.createElement("h4");
        appendInlineNodes(h4, trimmed.slice(5).trim(), refsMap);
        frag.appendChild(h4);
        i++;
        continue;
      }
      if (trimmed.startsWith("### ")) {
        const h3 = document.createElement("h3");
        appendInlineNodes(h3, trimmed.slice(4).trim(), refsMap);
        frag.appendChild(h3);
        i++;
        continue;
      }
      if (trimmed.startsWith("## ")) {
        const h2 = document.createElement("h2");
        h2.id = `ws-sec-${h2Index}`;
        h2.dataset.secIdx = String(h2Index);
        h2Index++;
        appendInlineNodes(h2, trimmed.slice(3).trim(), refsMap);
        frag.appendChild(h2);
        i++;
        continue;
      }
      if (trimmed.startsWith("> ")) {
        const bq = document.createElement("blockquote");
        const qLines = [];
        while (i < lines.length && lines[i].trim().startsWith("> ")) {
          qLines.push(lines[i].trim().slice(2));
          i++;
        }
        appendInlineNodes(bq, qLines.join(" "), refsMap);
        frag.appendChild(bq);
        continue;
      }
      if (
        trimmed.startsWith("|") &&
        i + 1 < lines.length &&
        /^\|[\s:|-]+\|?$/.test(lines[i + 1].trim())
      ) {
        const headerCells = trimmed
          .replace(/^\|/, "")
          .replace(/\|$/, "")
          .split("|")
          .map((c) => c.trim());
        i += 2;
        const bodyRows = [];
        while (i < lines.length && lines[i].trim().startsWith("|")) {
          const cells = lines[i]
            .trim()
            .replace(/^\|/, "")
            .replace(/\|$/, "")
            .split("|")
            .map((c) => c.trim());
          bodyRows.push(cells);
          i++;
        }
        const wrap = document.createElement("div");
        wrap.className = "md-table-wrap";
        const table = document.createElement("table");
        const thead = document.createElement("thead");
        const hr = document.createElement("tr");
        headerCells.forEach((cell) => {
          const th = document.createElement("th");
          appendInlineNodes(th, cell, refsMap);
          hr.appendChild(th);
        });
        thead.appendChild(hr);
        table.appendChild(thead);

        const tbody = document.createElement("tbody");
        bodyRows.forEach((row) => {
          const tr = document.createElement("tr");
          headerCells.forEach((_, ci) => {
            const td = document.createElement("td");
            appendInlineNodes(td, row[ci] || "", refsMap);
            tr.appendChild(td);
          });
          tbody.appendChild(tr);
        });
        table.appendChild(tbody);
        wrap.appendChild(table);
        frag.appendChild(wrap);
        continue;
      }
      if (/^[-*]\s+/.test(trimmed)) {
        const ul = document.createElement("ul");
        while (i < lines.length && /^[-*]\s+/.test(lines[i].trim())) {
          const li = document.createElement("li");
          appendInlineNodes(li, lines[i].trim().replace(/^[-*]\s+/, ""), refsMap);
          ul.appendChild(li);
          i++;
        }
        frag.appendChild(ul);
        continue;
      }
      if (/^\d+\.\s+/.test(trimmed)) {
        const ol = document.createElement("ol");
        while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
          const li = document.createElement("li");
          appendInlineNodes(li, lines[i].trim().replace(/^\d+\.\s+/, ""), refsMap);
          ol.appendChild(li);
          i++;
        }
        frag.appendChild(ol);
        continue;
      }
      if (trimmed === "---" || trimmed === "***") {
        frag.appendChild(document.createElement("hr"));
        i++;
        continue;
      }
      const paraLines = [trimmed];
      i++;
      while (
        i < lines.length &&
        lines[i].trim() &&
        !lines[i].trim().startsWith("#") &&
        !lines[i].trim().startsWith("|") &&
        !lines[i].trim().startsWith("> ") &&
        !/^[-*]\s+/.test(lines[i].trim()) &&
        !/^\d+\.\s+/.test(lines[i].trim())
      ) {
        paraLines.push(lines[i].trim());
        i++;
      }
      const p = document.createElement("p");
      appendInlineNodes(p, paraLines.join(" "), refsMap);
      frag.appendChild(p);
    }

    container.textContent = "";
    container.appendChild(frag);
  }

  /* ---------- Interactive Full-Report Workspace ---------- */
  function getActiveSample() {
    const key = String(state.activeSampleId);
    return state.samples.find((s) => String(s.id) === key) || state.samples[0] || null;
  }

  function getActiveFullData() {
    const s = getActiveSample();
    return s ? state.fullCache[String(s.id)] || null : null;
  }

  function sampleMatchesFilter(s, filterVal) {
    if (filterVal === "all") return true;
    if (filterVal === "edu_db") return isEduSample(s);
    if (filterVal === "en") return !isEduSample(s) && s.lang === "en";
    if (filterVal === "zh") return !isEduSample(s) && s.lang === "zh";
    return true;
  }

  function openSampleInWorkspace(sampleId, shouldScroll = false) {
    state.userPickedSample = true;
    state.sampleFilter = "all";
    state.sampleQuery = "";
    const wsSearch = $("#ws-sample-search");
    if (wsSearch) wsSearch.value = "";
    $$(".mini-pill[data-sample-lang]").forEach((b) =>
      b.classList.toggle("active", b.dataset.sampleLang === "all")
    );
    state.activeSampleId = String(sampleId);
    state.activeCiteIdx = null;
    state.activeOutlineIdx = 0;
    renderWorkspace();
    const activeBtn = $("#ws-sample-list .sample-item.active");
    if (activeBtn && typeof activeBtn.scrollIntoView === "function") {
      activeBtn.scrollIntoView({ block: "nearest" });
    }
    if (shouldScroll) {
      const ws = $("#workspace");
      if (ws) ws.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  function renderSampleList() {
    const listEl = $("#ws-sample-list");
    if (!listEl) return;
    listEl.textContent = "";
    const sq = state.sampleQuery.trim().toLowerCase();
    const filtered = state.samples.filter((s) => {
      if (!sampleMatchesFilter(s, state.sampleFilter)) return false;
      if (sq) {
        const hay = `${s.id} ${s.title} ${s.title_en || ""} ${s.topic} ${s.topic_zh}`.toLowerCase();
        if (!hay.includes(sq)) return false;
      }
      return true;
    });
    filtered.forEach((s) => {
      const edu = isEduSample(s);
      const active = String(s.id) === String(state.activeSampleId);
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className =
        "sample-item" + (edu ? " sample-edu" : "") + (active ? " active" : "");
      btn.addEventListener("click", () => {
        state.userPickedSample = true;
        state.activeSampleId = String(s.id);
        state.activeCiteIdx = null;
        state.activeOutlineIdx = 0;
        renderWorkspace();
      });

      const top = document.createElement("div");
      top.className = "sample-item-top";
      const idSpan = document.createElement("span");
      idSpan.className = "sample-id" + (edu ? " sample-id-edu" : "");
      idSpan.textContent = edu
        ? `${formatShortId(s)} · GB/T`
        : `#${String(s.id).padStart(3, "0")} · ${s.lang.toUpperCase()}`;
      const srcSpan = document.createElement("span");
      srcSpan.className = "sample-src-tag";
      srcSpan.textContent = edu
        ? t("dyn_papers_unit")(s.unique_sources)
        : t("dyn_sources_unit")(s.unique_sources);
      top.append(idSpan, srcSpan);

      const titleDiv = document.createElement("div");
      titleDiv.className = "sample-title";
      titleDiv.textContent =
        edu && state.lang === "en" && s.title_en ? s.title_en : s.title;

      const topicDiv = document.createElement("div");
      topicDiv.className = "sample-topic";
      topicDiv.textContent = state.lang === "zh" ? s.topic_zh : s.topic;

      btn.append(top, titleDiv, topicDiv);
      listEl.appendChild(btn);
    });
  }

  function selectCitation(numStr) {
    const full = getActiveFullData();
    if (!full || !full.references || !full.references[String(numStr)]) return;
    state.activeCiteIdx = String(numStr);
    const ref = full.references[state.activeCiteIdx];

    $("#ins-cite-badge").textContent = `[${ref.idx}]`;
    $("#ins-cite-title").textContent = ref.title;

    const hostEl = $("#ins-cite-host");
    const linkEl = $("#ins-cite-url");
    const badgeEl = $("#ins-cite-badge-note");
    const hasUrl = typeof ref.url === "string" && /^https?:\/\//i.test(ref.url);

    if (ref.doi && hasUrl) {
      hostEl.textContent = `${ref.venue || "DOI"} · DOI:${ref.doi}`;
      linkEl.href = ref.url;
      linkEl.textContent = t("ws_verify_doi");
      linkEl.hidden = false;
      badgeEl.hidden = true;
    } else if (hasUrl) {
      let host = ref.url;
      try {
        host = new URL(ref.url).hostname.replace(/^www\./, "");
      } catch (_) {
        // keep raw url
      }
      hostEl.textContent = ref.venue ? `${ref.venue} · ${host}` : host;
      linkEl.href = ref.url;
      linkEl.textContent =
        ref.source_channel === "semantic_scholar"
          ? t("ws_verify_s2")
          : t("ws_verify_source");
      linkEl.hidden = false;
      badgeEl.hidden = true;
    } else {
      hostEl.textContent = ref.venue || "GB/T 7714";
      linkEl.hidden = true;
      badgeEl.textContent = t("ws_cite_gbt_badge");
      badgeEl.hidden = false;
    }

    const jumpInput = $("#ins-cite-jump");
    if (jumpInput && document.activeElement !== jumpInput) {
      jumpInput.value = String(ref.idx);
    }

    $$(".cite-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.cite === state.activeCiteIdx);
    });
  }

  function setActiveOutline(idx) {
    state.activeOutlineIdx = idx;
    $$(".outline-btn").forEach((btn) => {
      btn.classList.toggle("active", Number(btn.dataset.secIdx) === idx);
    });
  }

  function renderOutline(sample) {
    const ol = $("#ins-outline");
    ol.textContent = "";
    (sample.outline || []).forEach((heading, idx) => {
      const li = document.createElement("li");
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "outline-btn" + (idx === state.activeOutlineIdx ? " active" : "");
      btn.dataset.secIdx = String(idx);

      const numSpan = document.createElement("span");
      numSpan.className = "outline-num";
      numSpan.textContent = `${idx + 1}.`;
      const txtSpan = document.createElement("span");
      txtSpan.textContent = heading;
      btn.append(numSpan, txtSpan);

      btn.addEventListener("click", () => {
        const target = $(`#ws-sec-${idx}`);
        const scroller = $("#ws-doc-scroll");
        if (target && scroller) {
          const top = target.offsetTop - scroller.offsetTop - 12;
          scroller.scrollTo({ top: Math.max(0, top), behavior: "smooth" });
          setActiveOutline(idx);
        }
      });

      li.appendChild(btn);
      ol.appendChild(li);
    });
  }

  async function renderWorkspace() {
    renderSampleList();
    const sample = getActiveSample();
    if (!sample) return;

    const edu = isEduSample(sample);
    const fullUrl = REPO_BASE + sample.report_path;
    const displayTitle =
      edu && state.lang === "en" && sample.title_en ? sample.title_en : sample.title;

    $("#ws-active-crumb").textContent = `${sample.report_path} · ${displayTitle}`;
    $("#ws-full-md-link").href = fullUrl;
    $("#ws-tail-link").href = fullUrl;

    const idChip = $("#ws-doc-id");
    idChip.textContent = formatSampleId(sample);
    idChip.className = "doc-chip " + (edu ? "chip-emerald" : "chip-indigo");

    $("#ws-doc-domain").textContent = state.lang === "zh" ? sample.topic_zh : sample.topic;
    $("#ws-doc-lang").textContent = edu ? t("ws_lang_edu_chip") : sample.lang.toUpperCase();
    $("#ws-doc-cite-std").textContent = edu ? t("ws_gbt_badge") : t("ws_complete_badge");
    $("#ws-doc-title").textContent = displayTitle;

    const subEl = $("#ws-doc-subtitle");
    if (edu && state.lang === "en" && sample.title_en) {
      subEl.textContent = `${t("edu_orig_title_prefix")}${sample.title}`;
      subEl.hidden = false;
    } else {
      subEl.hidden = true;
    }

    $("#ws-prompt-label").textContent = edu
      ? t("ws_prompt_label_edu")
      : t("ws_prompt_label");
    $("#ws-doc-prompt").textContent =
      edu && state.lang === "en" && sample.prompt_en ? sample.prompt_en : sample.prompt;

    $("#ins-sources").textContent = String(sample.unique_sources);
    $("#ins-cards").textContent = String(sample.evidence_cards);
    $("#ins-sections").textContent = String(sample.section_count);
    $("#ins-tables").textContent = String(sample.table_rows);
    $("#ins-cite-total").textContent = `/ ${sample.total_references}`;
    const jumpInput = $("#ins-cite-jump");
    if (jumpInput) jumpInput.max = String(sample.total_references);

    $("#ws-tail-summary").textContent = t("dyn_tail_summary")(sample.total_references);
    renderOutline(sample);

    const bodyEl = $("#ws-doc-body");
    const scroller = $("#ws-doc-scroll");
    const reqId = ++state.wsLoadSeq;
    const cacheKey = String(sample.id);

    let full = state.fullCache[cacheKey];
    if (!full) {
      bodyEl.textContent = "";
      const loading = document.createElement("div");
      loading.className = "ws-loading";
      loading.textContent = t("dyn_loading_report");
      bodyEl.appendChild(loading);
      try {
        full = await fetch(`${sample.full_data_path}?v=${ASSET_VER}`).then((r) => r.json());
        state.fullCache[cacheKey] = full;
      } catch (err) {
        if (reqId === state.wsLoadSeq) {
          bodyEl.textContent = "Failed to load full report.";
        }
        console.error(err);
        return;
      }
    }

    if (reqId !== state.wsLoadSeq) return;

    renderMarkdownTo(bodyEl, full.body_md, full.references);
    if (scroller) scroller.scrollTop = 0;
    setActiveOutline(0);

    // Quick citation chips
    const strip = $("#ins-cite-strip");
    strip.textContent = "";
    const refKeys = Object.keys(full.references || {});
    refKeys.slice(0, 12).forEach((k) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "cite-btn";
      b.dataset.cite = k;
      b.textContent = `[${k}]`;
      b.addEventListener("click", () => selectCitation(k));
      strip.appendChild(b);
    });

    if (refKeys.length > 0) {
      const pick =
        state.activeCiteIdx && full.references[state.activeCiteIdx]
          ? state.activeCiteIdx
          : refKeys[0];
      selectCitation(pick);
    }
  }

  function setWorkspaceExpanded(expanded) {
    state.wsExpanded = expanded;
    const shell = $("#workspace");
    const backdrop = $("#ws-backdrop");
    const btn = $("#ws-expand-btn");
    const lbl = $("#ws-expand-label");
    shell.classList.toggle("is-expanded", expanded);
    backdrop.classList.toggle("open", expanded);
    btn.setAttribute("aria-expanded", String(expanded));
    lbl.textContent = expanded ? t("ws_collapse") : t("ws_expand");
    document.body.style.overflow = expanded ? "hidden" : "";
  }

  function setLightboxOpen(open) {
    const lb = $("#arch-lightbox");
    if (!lb) return;
    lb.hidden = !open;
    if (!state.wsExpanded) {
      document.body.style.overflow = open ? "hidden" : "";
    }
  }

  /* ---------- Dark Telemetry Cards (Pure SVG + Official Top-4 Table) ---------- */
  function createSvgEl(tag, attrs = {}) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, String(v)));
    return el;
  }

  function renderOfficialScoreCard() {
    if (!state.metrics) return;
    const off = state.metrics.official_drb1_gpt55;
    const corpus = state.metrics.corpus;
    const pill = $("#official-status-pill");
    const panel = $("#official-score-panel");
    const foot = $("#official-score-foot");

    const isVerified = off.status === "verified" && typeof off.overall === "number";
    pill.textContent = isVerified ? t("dc1_status_verified") : t("dc1_status_pending");

    panel.textContent = "";

    const split = document.createElement("div");
    split.className = "lb-hero-split";

    // Left Column: Compact Dark-Indigo Score Summary Tile (Zero redundant bars!)
    const summaryTile = document.createElement("div");
    summaryTile.className = "lb-summary-tile";

    const scoreRow = document.createElement("div");
    scoreRow.className = "lb-score-row";
    const big = document.createElement("div");
    big.className = "lb-score-big";
    big.textContent = isVerified ? off.overall.toFixed(2) : "—";
    const tag = document.createElement("span");
    tag.className = "lb-score-tag";
    tag.textContent = t("lb_oss_tag");
    scoreRow.append(big, tag);

    const headline = document.createElement("p");
    headline.className = "lb-summary-headline";
    headline.textContent = t("lb_callout_title");

    const facts = document.createElement("ul");
    facts.className = "lb-summary-facts";
    [
      [t("lb_fact_gap_k"), t("lb_fact_gap_v")],
      [t("lb_fact_inst_k"), t("lb_fact_inst_v")],
      [t("lb_fact_oss_k"), t("lb_fact_oss_v")],
      [t("lb_fact_model_k"), t("lb_fact_model_v")],
    ].forEach(([k, v]) => {
      const li = document.createElement("li");
      const sp = document.createElement("span");
      sp.textContent = k;
      const st = document.createElement("strong");
      st.textContent = v;
      li.append(sp, st);
      facts.appendChild(li);
    });

    summaryTile.append(scoreRow, headline, facts);
    split.appendChild(summaryTile);

    // Right Column: Crisp Light Glass Official Top-4 Leaderboard Table
    const rows = Array.isArray(off.leaderboard_top4) ? off.leaderboard_top4 : [];
    const wrap = document.createElement("div");
    wrap.className = "lb-table-wrap";
    if (isVerified && rows.length > 0) {
      const best = {
        overall: Math.max(...rows.map((r) => r.overall)),
        comprehensiveness: Math.max(...rows.map((r) => r.comprehensiveness)),
        insight: Math.max(...rows.map((r) => r.insight)),
        instruction_following: Math.max(...rows.map((r) => r.instruction_following)),
        readability: Math.max(...rows.map((r) => r.readability)),
      };

      const table = document.createElement("table");
      table.className = "lb-table";

      const thead = document.createElement("thead");
      const htr = document.createElement("tr");
      [
        t("lb_th_rank"),
        t("lb_th_model"),
        t("lb_th_overall"),
        t("lb_th_comp"),
        t("lb_th_ins"),
        t("lb_th_inst"),
        t("lb_th_read"),
        t("lb_th_lic"),
      ].forEach((label) => {
        const th = document.createElement("th");
        th.textContent = label;
        htr.appendChild(th);
      });
      thead.appendChild(htr);
      table.appendChild(thead);

      const tbody = document.createElement("tbody");
      rows.forEach((r) => {
        const tr = document.createElement("tr");
        if (r.highlight) tr.className = "lb-row-ours";

        const tdRank = document.createElement("td");
        const rk = document.createElement("span");
        rk.className = `lb-rank-badge lb-rank-${r.rank}`;
        rk.textContent = String(r.rank);
        tdRank.appendChild(rk);

        const tdModel = document.createElement("td");
        const cell = document.createElement("div");
        cell.className = "lb-model-cell";
        const mainLine = document.createElement("div");
        mainLine.className = "lb-model-main";
        const mParts = r.model.match(/^(.+?)\s*\(([^)]+)\)$/);
        if (mParts) {
          mainLine.appendChild(document.createTextNode(mParts[1].trim()));
          if (r.highlight) {
            const badge = document.createElement("span");
            badge.className = "lb-oss-pill";
            badge.textContent = t("lb_oss_tag");
            mainLine.appendChild(badge);
          }
          const subLine = document.createElement("span");
          subLine.className = "lb-model-sub";
          subLine.textContent = mParts[2].trim();
          cell.append(mainLine, subLine);
        } else {
          mainLine.appendChild(document.createTextNode(r.model));
          cell.appendChild(mainLine);
        }
        tdModel.appendChild(cell);

        const metricKeys = [
          "overall",
          "comprehensiveness",
          "insight",
          "instruction_following",
          "readability",
        ];
        const metricTds = metricKeys.map((k) => {
          const td = document.createElement("td");
          td.textContent = Number(r[k]).toFixed(2);
          if (r[k] === best[k]) td.className = "lb-best";
          return td;
        });

        const tdLic = document.createElement("td");
        const licSpan = document.createElement("span");
        licSpan.className = "lb-lic " + (r.is_open_source ? "lb-lic-oss" : "lb-lic-closed");
        licSpan.textContent = r.license;
        tdLic.appendChild(licSpan);

        tr.append(tdRank, tdModel, ...metricTds, tdLic);
        tbody.appendChild(tr);
      });
      table.appendChild(tbody);
      wrap.appendChild(table);
    }
    split.appendChild(wrap);
    panel.appendChild(split);

    foot.textContent = "";
    const footText = document.createElement("span");
    footText.textContent = t("dyn_foot_verified");
    const pills = document.createElement("div");
    pills.className = "lb-foot-pills";
    [
      [`${corpus.total_tasks}/${corpus.total_tasks}`, t("dyn_completion")],
      [`${(corpus.en_mean_body_chars / 1000).toFixed(1)}k`, t("dyn_en_body")],
      [`${(corpus.zh_mean_body_chars / 1000).toFixed(1)}k`, t("dyn_zh_body")],
      [corpus.total_reference_entries.toLocaleString(), t("dyn_total_refs")],
    ].forEach(([val, lbl]) => {
      const sp = document.createElement("span");
      const b = document.createElement("b");
      b.textContent = val + " ";
      sp.append(b, document.createTextNode(lbl));
      pills.appendChild(sp);
    });
    foot.append(footText, pills);
  }

  function renderDomainChart() {
    if (!state.metrics) return;
    const wrap = $("#domain-chart-wrap");
    wrap.textContent = "";
    const allDomains = state.metrics.domains || [];
    const list = state.showAllDomains ? allDomains : allDomains.slice(0, 10);

    const W = 548;
    const rowH = state.showAllDomains ? 27 : (state.lang === "en" ? 44 : 40);
    const labelW = 172;
    const barArea = 282;
    const H = list.length * rowH + 6;
    const maxVal = Math.max(450, ...allDomains.map((d) => d.avg_cards));

    const svg = createSvgEl("svg", {
      viewBox: `0 0 ${W} ${H}`,
      role: "img",
      "aria-label": "Average unique sources and evidence cards across DRB1 domains",
    });

    list.forEach((d, idx) => {
      const y = idx * rowH + (state.showAllDomains ? 4 : 8);
      const name = state.lang === "zh" ? d.topic_zh : d.topic;
      const shortName = name.length > 22 ? name.slice(0, 21) + "…" : name;

      const lbl = createSvgEl("text", {
        x: 0,
        y: y + 15,
        fill: "#d6dcff",
        "font-size": 11.8,
        "font-weight": d.topic === "Education & Jobs" ? 700 : 500,
      });
      lbl.textContent = `${shortName} (${d.count})`;
      svg.appendChild(lbl);

      const cardW = Math.max(4, (d.avg_cards / maxVal) * barArea);
      svg.appendChild(
        createSvgEl("rect", {
          x: labelW,
          y: y + 4,
          width: cardW,
          height: 13,
          rx: 6.5,
          fill: "rgba(56, 189, 248, 0.34)",
        })
      );

      const srcW = Math.max(4, (d.avg_sources / maxVal) * barArea);
      svg.appendChild(
        createSvgEl("rect", {
          x: labelW,
          y: y + 4,
          width: srcW,
          height: 13,
          rx: 6.5,
          fill: "#7480ff",
        })
      );

      const num = createSvgEl("text", {
        x: labelW + cardW + 8,
        y: y + 15,
        fill: "#c8d0f8",
        "font-size": 11.2,
        "font-weight": 600,
      });
      num.textContent = `${Number(d.avg_sources).toFixed(1)} / ${Number(d.avg_cards).toFixed(1)}`;
      svg.appendChild(num);
    });

    wrap.appendChild(svg);

    const domFoot = $("#domain-card-foot");
    if (domFoot && state.metrics.corpus) {
      domFoot.textContent = t("dyn_domain_foot")(state.metrics.corpus);
    }
  }

  /* ---------- Vertical Academic Showcase: 670k+ Edu Papers DB ---------- */
  function renderEduShowcase() {
    if (!state.metrics || !state.metrics.edu_paper_showcase) return;
    const edu = state.metrics.edu_paper_showcase;

    $("#edu-kpi-corpus").textContent = state.lang === "zh" ? "67 万+" : "670,000+";
    $("#edu-kpi-cited").textContent = String(edu.total_cited_sources);
    $("#edu-kpi-journals").textContent = String(edu.unique_chinese_journals);
    $("#edu-kpi-precision").textContent = Number(edu.mean_citation_precision).toFixed(3);

    const grid = $("#edu-cards-grid");
    if (!grid) return;
    grid.textContent = "";

    (edu.reports || []).forEach((rep) => {
      const card = document.createElement("article");
      card.className = "edu-card";

      const top = document.createElement("div");
      top.className = "edu-card-top";
      const stageBadge = document.createElement("span");
      stageBadge.className = "edu-stage-badge";
      stageBadge.textContent = state.lang === "zh" ? rep.stage_tag_zh : rep.stage_tag_en;

      const mixBadge = document.createElement("span");
      mixBadge.className = "edu-mix-badge";
      mixBadge.textContent =
        rep.intl_sources > 0
          ? t("edu_mix_hybrid")(rep.cn_journal_sources, rep.intl_sources)
          : t("edu_mix_cn_only")(rep.cn_journal_sources);
      top.append(stageBadge, mixBadge);

      const h3 = document.createElement("h3");
      h3.className = "edu-card-title";
      h3.textContent = state.lang === "zh" ? rep.title : rep.title_en;

      card.append(top, h3);

      if (state.lang === "en") {
        const sub = document.createElement("p");
        sub.className = "edu-card-sub";
        sub.textContent = rep.title;
        card.appendChild(sub);
      }

      const desc = document.createElement("p");
      desc.className = "edu-card-desc";
      desc.textContent = state.lang === "zh" ? rep.highlight_zh : rep.highlight_en;
      card.appendChild(desc);

      const stats = document.createElement("div");
      stats.className = "edu-card-stats";
      [
        { v: String(rep.unique_sources), l: t("edu_stat_papers") },
        { v: String(rep.unique_journals), l: t("edu_stat_venues") },
        { v: String(rep.evidence_cards), l: t("edu_stat_cards") },
        { v: `${(rep.body_chars / 1000).toFixed(1)}k`, l: t("edu_stat_chars") },
      ].forEach((st) => {
        const cell = document.createElement("div");
        cell.className = "edu-stat-cell";
        const strong = document.createElement("strong");
        strong.textContent = st.v;
        const span = document.createElement("span");
        span.textContent = st.l;
        cell.append(strong, span);
        stats.appendChild(cell);
      });
      card.appendChild(stats);

      const jWrap = document.createElement("div");
      jWrap.className = "edu-journal-tags";
      (rep.top_journals || []).slice(0, 4).forEach((j) => {
        const pill = document.createElement("span");
        pill.className = "edu-journal-pill";
        pill.textContent = `《${j}》`;
        jWrap.appendChild(pill);
      });
      card.appendChild(jWrap);

      const actions = document.createElement("div");
      actions.className = "edu-card-actions";
      const readBtn = document.createElement("button");
      readBtn.type = "button";
      readBtn.className = "btn btn-primary btn-sm";
      readBtn.textContent = t("edu_btn_read");
      readBtn.addEventListener("click", () => openSampleInWorkspace(rep.id, true));

      const rawLink = document.createElement("a");
      rawLink.className = "act-md-link";
      rawLink.href = REPO_BASE + rep.report_path;
      rawLink.target = "_blank";
      rawLink.rel = "noopener noreferrer";
      rawLink.textContent = t("dyn_read_md");

      actions.append(readBtn, rawLink);
      card.appendChild(actions);

      grid.appendChild(card);
    });
  }

  /* ---------- 93-Report Public Showcase Explorer ---------- */
  function populateDomainDropdown() {
    const sel = $("#catalog-domain");
    if (!sel) return;
    const prev = state.catDomain;
    sel.textContent = "";
    const optAll = document.createElement("option");
    optAll.value = "all";
    optAll.textContent = t("rep_all_domains");
    sel.appendChild(optAll);

    // Add Edu DB topics first
    const eduItems = state.catalog.filter((c) => isEduSample(c));
    eduItems.forEach((c) => {
      const opt = document.createElement("option");
      opt.value = c.topic;
      const label = state.lang === "zh" ? c.topic_zh : c.topic;
      opt.textContent = `${label} (1)`;
      sel.appendChild(opt);
    });

    // Compute exact domain counts dynamically from the displayed catalog
    const domainMap = new Map();
    state.catalog.forEach((c) => {
      if (isEduSample(c)) return;
      const cur = domainMap.get(c.topic) || { topic: c.topic, topic_zh: c.topic_zh, count: 0 };
      cur.count += 1;
      domainMap.set(c.topic, cur);
    });
    Array.from(domainMap.values())
      .sort((a, b) => b.count - a.count || a.topic.localeCompare(b.topic))
      .forEach((d) => {
        const opt = document.createElement("option");
        opt.value = d.topic;
        const label = state.lang === "zh" ? d.topic_zh : d.topic;
        opt.textContent = `${label} (${d.count})`;
        sel.appendChild(opt);
      });
    sel.value = prev;
    if (sel.value !== prev) {
      sel.value = "all";
      state.catDomain = "all";
    }
  }

  function renderCatalog() {
    const tbody = $("#catalog-tbody");
    if (!tbody) return;
    const q = state.catQuery.trim().toLowerCase();

    const filtered = state.catalog.filter((item) => {
      const edu = isEduSample(item);
      if (state.catLang === "edu_db" && !edu) return false;
      if (state.catLang === "en" && (edu || item.lang !== "en")) return false;
      if (state.catLang === "zh" && (edu || item.lang !== "zh")) return false;
      if (state.catDomain !== "all" && item.topic !== state.catDomain) return false;
      if (q) {
        const hay =
          `${item.id} ${item.title} ${item.title_en || ""} ${item.prompt} ${item.prompt_en || ""} ${item.topic} ${item.topic_zh}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    $("#catalog-count").textContent = t("dyn_showing")(filtered.length, state.catalog.length);
    tbody.textContent = "";

    filtered.forEach((item) => {
      const edu = isEduSample(item);
      const tr = document.createElement("tr");

      const tdId = document.createElement("td");
      tdId.textContent = formatShortId(item);
      tdId.style.fontWeight = "700";
      tdId.style.whiteSpace = "nowrap";
      tdId.style.color = edu ? "#0b7a5a" : "var(--brand-indigo)";

      const tdLang = document.createElement("td");
      const lt = document.createElement("span");
      lt.className = "lang-tag " + (edu ? "lang-edu" : item.lang === "en" ? "lang-en" : "lang-zh");
      lt.textContent = edu ? (state.lang === "zh" ? "教育库" : "EDU DB") : item.lang.toUpperCase();
      tdLang.appendChild(lt);

      const tdTopic = document.createElement("td");
      tdTopic.textContent = state.lang === "zh" ? item.topic_zh : item.topic;
      tdTopic.style.whiteSpace = "nowrap";

      const tdTitle = document.createElement("td");
      const tMain = document.createElement("span");
      tMain.className = "cat-title-main";
      tMain.textContent =
        edu && state.lang === "en" && item.title_en ? item.title_en : item.title;
      const tSub = document.createElement("span");
      tSub.className = "cat-title-prompt";
      tSub.textContent =
        edu && state.lang === "en" && item.prompt_en ? item.prompt_en : item.prompt;
      tdTitle.append(tMain, tSub);

      const tdSrc = document.createElement("td");
      tdSrc.className = "num";
      tdSrc.textContent = String(item.unique_sources);

      const tdCrd = document.createElement("td");
      tdCrd.className = "num";
      tdCrd.textContent = String(item.evidence_cards);

      const tdAct = document.createElement("td");
      tdAct.className = "act";
      if (item.curated) {
        const prevBtn = document.createElement("button");
        prevBtn.type = "button";
        prevBtn.className = "act-preview-btn";
        prevBtn.textContent = t("dyn_preview");
        prevBtn.addEventListener("click", () => openSampleInWorkspace(item.id, true));
        tdAct.appendChild(prevBtn);
      }
      const mdLink = document.createElement("a");
      mdLink.className = "act-md-link";
      mdLink.href = REPO_BASE + item.report_path;
      mdLink.target = "_blank";
      mdLink.rel = "noopener noreferrer";
      mdLink.textContent = t("dyn_read_md");
      tdAct.appendChild(mdLink);

      tr.append(tdId, tdLang, tdTopic, tdTitle, tdSrc, tdCrd, tdAct);
      tbody.appendChild(tr);
    });
  }

  /* ---------- Scroll Spy & Event Wiring ---------- */
  function initScrollSpy() {
    const sections = $$("main > section[id]");
    const pills = $$(".nav-pill[data-section]");
    if (!("IntersectionObserver" in window)) return;
    const obs = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            const id = entry.target.id;
            pills.forEach((p) => p.classList.toggle("active", p.dataset.section === id));
          }
        });
      },
      { rootMargin: "-25% 0px -60% 0px", threshold: 0.01 }
    );
    sections.forEach((s) => obs.observe(s));
  }

  function wireControls() {
    // Language switcher FAB
    $("#lang-fab").addEventListener("click", () => {
      state.lang = state.lang === "en" ? "zh" : "en";
      try {
        localStorage.setItem("innoresearcher_lang", state.lang);
      } catch (_) {
        // ignore
      }
      if (!state.userPickedSample) {
        state.activeSampleId = state.lang === "zh" ? "edu_01" : "71";
        state.activeCiteIdx = null;
        state.activeOutlineIdx = 0;
      }
      renderAll();
    });

    // Fullscreen workspace toggle
    $("#ws-expand-btn").addEventListener("click", () => {
      setWorkspaceExpanded(!state.wsExpanded);
    });
    $("#ws-backdrop").addEventListener("click", () => {
      setWorkspaceExpanded(false);
    });

    // Track active section while scrolling inside the document pane
    const scroller = $("#ws-doc-scroll");
    if (scroller) {
      let ticking = false;
      scroller.addEventListener("scroll", () => {
        if (ticking) return;
        ticking = true;
        requestAnimationFrame(() => {
          ticking = false;
          const heads = $$("#ws-doc-body h2[data-sec-idx]");
          if (!heads.length) return;
          const threshold = scroller.scrollTop + 48;
          let active = 0;
          heads.forEach((h) => {
            if (h.offsetTop - scroller.offsetTop <= threshold) {
              active = Number(h.dataset.secIdx);
            }
          });
          if (active !== state.activeOutlineIdx) setActiveOutline(active);
        });
      });
    }

    // Citation numeric jump input
    const jumpInput = $("#ins-cite-jump");
    if (jumpInput) {
      jumpInput.addEventListener("input", () => {
        const val = jumpInput.value.trim();
        if (val) selectCitation(val);
      });
    }

    // Architecture lightbox controls
    $("#arch-zoom-btn").addEventListener("click", () => setLightboxOpen(true));
    $("#arch-img-trigger").addEventListener("click", () => setLightboxOpen(true));
    $("#arch-lightbox-close").addEventListener("click", () => setLightboxOpen(false));
    $("#arch-lightbox").addEventListener("click", (e) => {
      if (e.target === $("#arch-lightbox")) setLightboxOpen(false);
    });

    // Global Escape handler for lightbox and fullscreen workspace
    document.addEventListener("keydown", (e) => {
      if (e.key !== "Escape") return;
      const lb = $("#arch-lightbox");
      if (lb && !lb.hidden) {
        setLightboxOpen(false);
      } else if (state.wsExpanded) {
        setWorkspaceExpanded(false);
      }
    });

    // Curated workspace collection/language filter & live search
    const wsSearchInput = $("#ws-sample-search");
    if (wsSearchInput) {
      wsSearchInput.addEventListener("input", (e) => {
        state.sampleQuery = e.target.value;
        renderSampleList();
      });
    }
    $$(".mini-pill[data-sample-lang]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.sampleFilter = btn.dataset.sampleLang;
        $$(".mini-pill[data-sample-lang]").forEach((b) =>
          b.classList.toggle("active", b === btn)
        );
        const visible = state.samples.filter((s) =>
          sampleMatchesFilter(s, state.sampleFilter)
        );
        if (
          visible.length &&
          !visible.some((s) => String(s.id) === String(state.activeSampleId))
        ) {
          state.activeSampleId = String(visible[0].id);
          state.activeCiteIdx = null;
          state.activeOutlineIdx = 0;
        }
        renderWorkspace();
      });
    });

    // Toggle 10 / 22 domains
    $("#toggle-domains-btn").addEventListener("click", () => {
      state.showAllDomains = !state.showAllDomains;
      $("#toggle-domains-btn").textContent = state.showAllDomains
        ? t("dc2_show_top")
        : t("dc2_show_all");
      renderDomainChart();
    });

    // Catalog search / filters
    $("#catalog-search").addEventListener("input", (e) => {
      state.catQuery = e.target.value;
      renderCatalog();
    });
    $$(".seg-tab[data-cat-lang]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.catLang = btn.dataset.catLang;
        $$(".seg-tab[data-cat-lang]").forEach((b) =>
          b.classList.toggle("active", b === btn)
        );
        renderCatalog();
      });
    });
    $("#catalog-domain").addEventListener("change", (e) => {
      state.catDomain = e.target.value;
      renderCatalog();
    });

    // Copy BibTeX
    $("#copy-bib-btn").addEventListener("click", async () => {
      const text = $("#bibtex-block").textContent;
      try {
        await navigator.clipboard.writeText(text);
        const btn = $("#copy-bib-btn");
        btn.textContent = t("bib_copied");
        setTimeout(() => {
          btn.textContent = t("bib_copy");
        }, 1600);
      } catch (_) {
        // fallback no-op
      }
    });
  }

  function hydrateHeroRibbon() {
    if (!state.metrics) return;
    const off = state.metrics.official_drb1_gpt55;
    const c = state.metrics.corpus;
    $("#stat-score").textContent =
      off && typeof off.overall === "number" ? off.overall.toFixed(2) : "—";
    $("#stat-sources").textContent = String(c.mean_unique_sources);
    $("#stat-edu").textContent = state.lang === "zh" ? "67 万+" : "670k+";
    $("#stat-grounding").textContent = "100%";
  }

  function renderAll() {
    applyStaticI18n();
    hydrateHeroRibbon();
    renderWorkspace();
    renderOfficialScoreCard();
    renderDomainChart();
    renderEduShowcase();
    populateDomainDropdown();
    renderCatalog();
  }

  async function init() {
    state.lang = detectInitialLang();
    state.activeSampleId = state.lang === "zh" ? "edu_01" : "71";
    applyStaticI18n();
    wireControls();
    initScrollSpy();

    try {
      const [metrics, catalog, samples] = await Promise.all([
        fetch(`data/metrics.json?v=${ASSET_VER}`).then((r) => r.json()),
        fetch(`data/catalog.json?v=${ASSET_VER}`).then((r) => r.json()),
        fetch(`data/samples.json?v=${ASSET_VER}`).then((r) => r.json()),
      ]);
      state.metrics = metrics;
      state.catalog = catalog;
      state.samples = samples;
      const qSample = new URLSearchParams(window.location.search).get("sample");
      if (qSample && samples.some((s) => String(s.id) === String(qSample))) {
        state.activeSampleId = String(qSample);
        state.userPickedSample = true;
      }
      renderAll();
    } catch (err) {
      const crumb = $("#ws-active-crumb");
      if (crumb) crumb.textContent = "Failed to load showcase datasets.";
      console.error("InnoResearcher data load error:", err);
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
