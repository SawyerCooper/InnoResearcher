/* ==========================================================================
   InnoResearcher V2 Interactive Showcase Controller
   - Bilingual EN / ZH engine (?lang=zh|en, localStorage, circular FAB)
   - Full-Report On-Demand Workspace Viewer (clickable outline jump, full
     120-369 citation inspector + numeric jump, fullscreen reading mode)
   - Bilingual Vector SVG Architecture Diagram + Zoom Lightbox
   - Pure-SVG Dark Telemetry Charts + Searchable 100-task DRB1 Explorer
   ========================================================================== */

(() => {
  "use strict";

  const REPO_BASE = "https://github.com/SawyerCooper/InnoResearcher/blob/main/";

  const I18N = {
    en: {
      page_title: "InnoResearcher — Evidence-Grounded Deep Research Agent | iAIE, ECNU",
      nav_overview: "Overview",
      nav_architecture: "Architecture",
      nav_capabilities: "Capabilities",
      nav_reports: "100 Reports",
      nav_ecosystem: "Ecosystem",
      nav_github: "GitHub Repo",
      hero_badge: "DeepResearch Bench (DRB1) · DeepSeek-V4.1-Flash · InnoSpark Ecosystem",
      hero_title_1: "Evidence-Grounded Deep Research,",
      hero_title_2: "Built for Verifiable Long-Form Synthesis",
      hero_subtitle:
        "InnoResearcher autonomously decomposes complex research questions, harvests and structures hundreds of primary sources, and synthesizes publication-grade reports with strict whitelist citation traceability.",
      hero_cta_primary: "Explore 100 Reports",
      hero_cta_secondary: "Inspect DRB1 JSONL",
      ws_expand: "Fullscreen",
      ws_collapse: "Exit Fullscreen",
      ws_open_full: "Raw .md on GitHub",
      ws_sidebar_title: "Curated Full Reports (6)",
      filter_all: "All",
      ws_sidebar_note:
        "Scroll full reports, click any outline heading to jump, or click any [n] citation to verify its source.",
      ws_complete_badge: "Complete Full Text",
      ws_prompt_label: "DRB1 Research Prompt",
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
      ws_cite_jump_ph: "Jump #…",
      ws_inspector_outline: "Jump to Chapter",
      stat_completion: "DRB1 Completion (50 EN + 50 ZH)",
      stat_sources: "Mean Unique Sources / Report",
      stat_cards: "Mean Evidence Cards / Report",
      stat_grounding: "Whitelist Grounding · 0 ID Leaks",
      arch_title: "End-to-End Evidence-Grounded Architecture",
      arch_subtitle:
        "InnoResearcher decouples scout-first planning, multi-round evidence card harvesting with BM25 section routing, and sequential rolling-manuscript synthesis guarded by a citation-preserving diff-patch editor.",
      arch_fig_tag: "System Overview · Stages 1–5",
      arch_zoom: "Click to Zoom",
      arch_caption:
        "Adaptive Framing · Multi-Round Acquisition · BM25 Evidence Routing · Sequential Rolling Synthesis · Citation-Preserving Diff-Patch",
      sum1_tag: "Evidence Grounding",
      sum1_title: "Built on Registered Sources",
      sum1_desc:
        "Every factual assertion and comparison table is anchored to registered primary documents fetched during execution, preventing hallucinated URLs or orphaned citation indices.",
      sum2_tag: "Long-Form Coherence",
      sum2_title: "Rolling Manuscript Memory",
      sum2_desc:
        "Writing sequentially with prior manuscript visibility eliminates siloed repetition across chapters while maintaining rich quantitative detail and consistent analytical framing.",
      sum3_tag: "Backbone Efficiency",
      sum3_title: "High Density on Flash Models",
      sum3_desc:
        "Engineered on DeepSeek-V4.1-Flash to deliver an average of 183.1 unique sources and 360.9 evidence cards per task across all 22 DRB1 domains without frontier-model cost bloat.",
      caps_title_sub: "Engineered for Verifiable Research Depth",
      caps_intro:
        "Developed at the Shanghai Institute of AI for Education (iAIE, ECNU), InnoResearcher pairs a lightweight DeepSeek-V4.1-Flash backbone with disciplined evidence routing, sequential synthesis, and hard citation contracts—achieving 100/100 clean completion on DeepResearch Bench (DRB1).",
      pil1_title: "Strict Whitelist Citation Traceability",
      pil1_desc:
        "18,308 total reference entries verified across 100 tasks with zero internal-ID leaks, zero inline URL clutter, and a 0.9999 mean structural grounding score.",
      pil2_title: "Deep Multi-Source Acquisition",
      pil2_desc:
        "From 69 up to 369 unique verified sources per report (median 180), backed by 162–738 structured evidence cards spanning academic papers, policy reports, and live web data.",
      pil3_title: "Quantitative Tables & Analytical Rigor",
      pil3_desc:
        "Prioritizes structured multi-dimensional comparison tables, explicit statistical boundaries, and cross-source reconciliation over generic bullet summaries.",
      pil4_title: "Balanced Bilingual Coverage (22 Domains)",
      pil4_desc:
        "Equally engineered for 50 English and 50 Chinese PhD-level tasks across Education, Science & Tech, Finance, Law, History, Software, and Health.",
      dc1_eyebrow: "DeepResearch Bench (DRB1 · GPT-5.5)",
      dc1_title: "Official Leaderboard Verification",
      dc1_status_pending: "Verification In Progress",
      dc1_status_verified: "Official Verified",
      dc2_eyebrow: "100-Task Verified Telemetry",
      dc2_title: "Evidence & Source Depth by Domain",
      dc2_show_all: "Show all 22",
      dc2_show_top: "Show top 10",
      legend_src: "Avg. Unique Sources",
      legend_crd: "Avg. Evidence Cards",
      rep_title: "All 100 DRB1 Reports, Open for Inspection",
      rep_subtitle:
        "Browse every generated English and Chinese research report directly on GitHub or inspect the exact JSONL artifact submitted to DeepResearch Bench.",
      rep_search_ph: "Search by ID, title, prompt, or domain…",
      rep_tab_all: "All (100)",
      rep_all_domains: "All 22 Domains",
      rep_jsonl_link: "Download / View Official JSONL (17.5 MB) ↗",
      th_id: "ID",
      th_lang: "Lang",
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
      eco_c4_desc: "Autonomous evidence-grounded long-form research synthesis across 22 academic & applied domains.",
      meta_title: "Benchmark Submission Profile",
      meta_k1: "System Name",
      meta_k2: "Institution",
      meta_v2: "Shanghai Institute of AI for Education (iAIE), East China Normal University",
      meta_k3: "License / Code Status",
      meta_v3: "Proprietary (Closed-Source System; 100 DRB1 Reports Open for Verification)",
      meta_k4: "Submission Artifact",
      bib_title: "Citation",
      bib_copy: "Copy BibTeX",
      bib_copied: "Copied!",
      footer_org: "Shanghai Institute of AI for Education (iAIE), East China Normal University (ECNU)",
      footer_repo: "GitHub Repository",
      footer_contact: "Contact / Issues",
      footer_innospark: "InnoSpark Ecosystem",
      dyn_loading_report: "Loading complete report…",
      dyn_tail_summary: (n) =>
        `End of complete report · All ${n} registered references can be verified via inline [n] pills or the right inspector.`,
      dyn_showing: (n, total) => `Showing ${n} of ${total} reports`,
      dyn_preview: "Read Full",
      dyn_read_md: "Raw .md ↗",
      dyn_sources_unit: (n) => `${n} sources`,
      dyn_en_body: "EN Mean Body (50)",
      dyn_zh_body: "ZH Mean Body (50)",
      dyn_total_refs: "Total Ref Entries",
      dyn_foot_pending: "Protocol: 1× official article clean + 3× GPT-5.5 RACE scoring passes (averaged).",
      dyn_foot_verified: "Official 3-run GPT-5.5 RACE average verified by DeepResearch Bench team.",
      dim_overall: "Overall",
      dim_comp: "Comprehensiveness",
      dim_ins: "Insight",
      dim_inst: "Instruction Following",
      dim_read: "Readability",
    },
    zh: {
      page_title: "InnoResearcher — 循证驱动的长程深度研究智能体 | 华东师范大学上海智能教育研究院 (iAIE)",
      nav_overview: "总览",
      nav_architecture: "系统架构",
      nav_capabilities: "核心能力",
      nav_reports: "100 篇报告",
      nav_ecosystem: "启创生态",
      nav_github: "GitHub 仓库",
      hero_badge: "DeepResearch Bench (DRB1) · DeepSeek-V4.1-Flash · 启创·InnoSpark 生态",
      hero_title_1: "循证驱动的长程深度研究，",
      hero_title_2: "让每一条结论皆有据可循",
      hero_subtitle:
        "InnoResearcher 面向复杂研究议题自主完成规划拆解、百篇级一手信源广域采集与结构化抽取，以严格白名单溯源契约合成高信息密度长篇研究报告。",
      hero_cta_primary: "浏览 100 篇完整报告",
      hero_cta_secondary: "查看 DRB1 官方 JSONL",
      ws_expand: "全屏阅读",
      ws_collapse: "退出全屏",
      ws_open_full: "GitHub 原始 .md",
      ws_sidebar_title: "精选全文工作台（6 篇）",
      filter_all: "全部",
      ws_sidebar_note: "支持自由滚动阅读全文、点击右侧大纲直达对应章节，或点击任意 [n] 核验原始来源。",
      ws_complete_badge: "完整全文",
      ws_prompt_label: "DRB1 原始研究题目",
      ws_complete_note: "已到达本篇报告末尾，全文所有编号引用均可点击并在右侧溯源核验。",
      ws_open_github_file: "在 GitHub 查看原始 Markdown",
      ws_inspector_metrics: "本篇循证画像",
      kpi_sources: "独立来源数",
      kpi_cards: "结构化证据卡",
      kpi_sections: "一级章节数",
      kpi_table_rows: "表格总行数",
      ws_inspector_cite: "引用溯源核验器",
      ws_verify_source: "核验原始网页 ↗",
      ws_cite_jump_ph: "跳转编号…",
      ws_inspector_outline: "章节目录直达",
      stat_completion: "DRB1 全量完成（50 中 + 50 英）",
      stat_sources: "篇均独立可核验信息源",
      stat_cards: "篇均结构化证据卡",
      stat_grounding: "白名单引用闭环 · 0 内部泄露",
      arch_title: "端到端循证深度研究架构",
      arch_subtitle:
        "将先初探后规划、多轮广域证据卡猎取与 BM25 按章路由、以及滚动上下文串行撰写与白名单 Diff-Patch 精修清晰解耦，确保每条结论皆可追溯至一手信源。",
      arch_fig_tag: "系统总览 · 阶段 1–5",
      arch_zoom: "点击放大",
      arch_caption: "自适应规划 · 多轮广域采集 · BM25 证据路由 · 滚动串行合成 · 引用守恒 Diff-Patch",
      sum1_tag: "循证底座",
      sum1_title: "全部立足真实注册信源",
      sum1_desc:
        "每一条事实断言与表格数据均绑定执行期真实抓取并登记的一手文档，从源头杜绝虚构 URL 或悬空引用编号。",
      sum2_tag: "长文连贯",
      sum2_title: "滚动全文上下文记忆",
      sum2_desc:
        "串行撰写模式使后续章节直接感知前文已确立论据，避免跨章复抄与口径打架，同时保持高信息密度。",
      sum3_tag: "轻量高效",
      sum3_title: "Flash 基座释放高密产出",
      sum3_desc:
        "基于 DeepSeek-V4.1-Flash 轻量模型即可在 22 个学科实现篇均 183.1 独立来源与 360.9 张证据卡的高覆盖交付。",
      caps_title_sub: "以确定性工程约束守住研究深度",
      caps_intro:
        "InnoResearcher 由华东师范大学上海智能教育研究院（iAIE）团队研发，在轻量级 DeepSeek-V4.1-Flash 基座上融合严谨证据路由、滚动长文合成与硬性引用契约，在 DeepResearch Bench（DRB1）全部 100 题实现零编审错误交付。",
      pil1_title: "严格白名单引用溯源",
      pil1_desc:
        "100 篇报告累计沉淀 18,308 条有效参考文献条目，零内部标记泄露、正文零裸 URL，结构化溯源得分均值达 0.9999。",
      pil2_title: "百篇级多源深度采集",
      pil2_desc:
        "单篇覆盖 69 至 369 个独立可核验信源（中位数 180），背后由 162–738 张结构化证据卡支撑，兼顾学术论文、政策文件与行业数据。",
      pil3_title: "结构化对比表与严谨口径",
      pil3_desc:
        "坚持以多维定量对比表、清晰统计口径边界与多源交叉印证组织长文，而非松散的条目式拼凑。",
      pil4_title: "22 学科中英均衡覆盖",
      pil4_desc:
        "对 50 道中文与 50 道英文博士级研究任务一视同仁，横跨教育与就业、科学与技术、金融商业、法律、历史、软件与医疗健康。",
      dc1_eyebrow: "DeepResearch Bench (DRB1 · GPT-5.5)",
      dc1_title: "官方榜单独立核验状态",
      dc1_status_pending: "官方核验进行中",
      dc1_status_verified: "官方核验已发布",
      dc2_eyebrow: "100 题全量实测统计",
      dc2_title: "各学科篇均信源与证据卡深度",
      dc2_show_all: "展开全部 22 学科",
      dc2_show_top: "收起至前 10 学科",
      legend_src: "篇均独立来源数",
      legend_crd: "篇均证据卡数",
      rep_title: "全部 100 篇 DRB1 报告公开可查",
      rep_subtitle:
        "支持按语言、22 个学科及关键词即时检索全部中英文报告，一键跳转 GitHub 阅读完整 Markdown 或核验官方提交 JSONL。",
      rep_search_ph: "按题号、标题、研究问题或学科检索…",
      rep_tab_all: "全部 (100)",
      rep_all_domains: "全部 22 个学科",
      rep_jsonl_link: "查看 / 下载官方提交 JSONL (17.5 MB) ↗",
      th_id: "题号",
      th_lang: "语言",
      th_domain: "学科领域",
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
      eco_c4_desc: "面向 22 个学科的自主循证长程研究与可追溯报告合成系统。",
      meta_title: "DRB1 榜单投递元信息",
      meta_k1: "系统名称",
      meta_k2: "所属单位",
      meta_v2: "华东师范大学 上海智能教育研究院（iAIE）",
      meta_k3: "开放与许可状态",
      meta_v3: "闭源系统（Proprietary）；DRB1 全量 100 篇报告公开供查阅与评测核验",
      meta_k4: "官方提交文件",
      bib_title: "引用方式",
      bib_copy: "复制 BibTeX",
      bib_copied: "已复制！",
      footer_org: "华东师范大学 上海智能教育研究院（iAIE, ECNU）",
      footer_repo: "GitHub 仓库",
      footer_contact: "交流与反馈 (Issues)",
      footer_innospark: "启创·InnoSpark 官网",
      dyn_loading_report: "正在按需加载完整报告全文…",
      dyn_tail_summary: (n) =>
        `已阅读至全文末尾 · 本篇全部 ${n} 条已登记参考文献均可通过正文 [n] 或右侧核验器溯源查证。`,
      dyn_showing: (n, total) => `当前显示 ${n} / ${total} 篇报告`,
      dyn_preview: "工作台读全文",
      dyn_read_md: "原始 .md ↗",
      dyn_sources_unit: (n) => `${n} 独立源`,
      dyn_en_body: "英文篇均正文 (50 篇)",
      dyn_zh_body: "中文篇均正文 (50 篇)",
      dyn_total_refs: "累计有效参考文献",
      dyn_foot_pending: "官方流程：统一清洗 1 次 + 3 轮 GPT-5.5 RACE 独立评分取平均。",
      dyn_foot_verified: "DeepResearch Bench 官方团队 3 轮 GPT-5.5 RACE 平均核验结果。",
      dim_overall: "综合总分 Overall",
      dim_comp: "全面性 Comp",
      dim_ins: "洞察深度 Insight",
      dim_inst: "指令遵循 Inst",
      dim_read: "可读性 Read",
    },
  };

  const state = {
    lang: "en",
    userPickedSample: false,
    sampleFilter: "all",
    activeSampleId: 71,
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
    const src = state.lang === "zh" ? "assets/architecture-zh.svg" : "assets/architecture-en.svg";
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
    return state.samples.find((s) => s.id === state.activeSampleId) || state.samples[0] || null;
  }

  function getActiveFullData() {
    const s = getActiveSample();
    return s ? state.fullCache[s.id] || null : null;
  }

  function renderSampleList() {
    const listEl = $("#ws-sample-list");
    if (!listEl) return;
    listEl.textContent = "";
    const filtered = state.samples.filter(
      (s) => state.sampleFilter === "all" || s.lang === state.sampleFilter
    );
    filtered.forEach((s) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sample-item" + (s.id === state.activeSampleId ? " active" : "");
      btn.addEventListener("click", () => {
        state.userPickedSample = true;
        state.activeSampleId = s.id;
        state.activeCiteIdx = null;
        state.activeOutlineIdx = 0;
        renderWorkspace();
      });

      const top = document.createElement("div");
      top.className = "sample-item-top";
      const idSpan = document.createElement("span");
      idSpan.className = "sample-id";
      idSpan.textContent = `#${String(s.id).padStart(3, "0")} · ${s.lang.toUpperCase()}`;
      const srcSpan = document.createElement("span");
      srcSpan.className = "sample-src-tag";
      srcSpan.textContent = t("dyn_sources_unit")(s.unique_sources);
      top.append(idSpan, srcSpan);

      const titleDiv = document.createElement("div");
      titleDiv.className = "sample-title";
      titleDiv.textContent = s.title;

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
    let host = ref.url;
    try {
      host = new URL(ref.url).hostname.replace(/^www\./, "");
    } catch (_) {
      // keep raw url
    }
    $("#ins-cite-host").textContent = host;
    $("#ins-cite-url").href = ref.url;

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

    const fullUrl = REPO_BASE + sample.report_path;
    $("#ws-active-crumb").textContent = `${sample.report_path} · ${sample.title}`;
    $("#ws-full-md-link").href = fullUrl;
    $("#ws-tail-link").href = fullUrl;

    $("#ws-doc-id").textContent = `Task #${String(sample.id).padStart(3, "0")}`;
    $("#ws-doc-domain").textContent = state.lang === "zh" ? sample.topic_zh : sample.topic;
    $("#ws-doc-lang").textContent = sample.lang.toUpperCase();
    $("#ws-doc-title").textContent = sample.title;
    $("#ws-doc-prompt").textContent = sample.prompt;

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

    let full = state.fullCache[sample.id];
    if (!full) {
      bodyEl.textContent = "";
      const loading = document.createElement("div");
      loading.className = "ws-loading";
      loading.textContent = t("dyn_loading_report");
      bodyEl.appendChild(loading);
      try {
        full = await fetch(sample.full_data_path).then((r) => r.json());
        state.fullCache[sample.id] = full;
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

  /* ---------- Dark Telemetry Cards (Pure SVG) ---------- */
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
    pill.className = "status-pill " + (isVerified ? "status-verified" : "status-pending");

    panel.textContent = "";
    const note = document.createElement("p");
    note.className = "dark-note";
    note.textContent = state.lang === "zh" ? off.note_zh : off.note_en;
    panel.appendChild(note);

    const dims = [
      { key: "overall", label: t("dim_overall"), val: off.overall, accent: "#7c86ff" },
      { key: "comprehensiveness", label: t("dim_comp"), val: off.comprehensiveness, accent: "#6370f8" },
      { key: "insight", label: t("dim_ins"), val: off.insight, accent: "#818cf8" },
      { key: "instruction_following", label: t("dim_inst"), val: off.instruction_following, accent: "#38bdf8" },
      { key: "readability", label: t("dim_read"), val: off.readability, accent: "#a78bfa" },
    ];

    const W = 500;
    const rowH = 29;
    const H = dims.length * rowH + 8;
    const labelW = 148;
    const barMax = 278;
    const svg = createSvgEl("svg", {
      viewBox: `0 0 ${W} ${H}`,
      role: "img",
      "aria-label": "DRB1 GPT-5.5 RACE dimensions",
    });

    dims.forEach((d, idx) => {
      const y = idx * rowH + 6;
      const lbl = createSvgEl("text", {
        x: 0,
        y: y + 14,
        fill: "#d9dfff",
        "font-size": 12,
        "font-weight": idx === 0 ? 700 : 500,
      });
      lbl.textContent = d.label;
      svg.appendChild(lbl);

      svg.appendChild(
        createSvgEl("rect", {
          x: labelW,
          y: y + 3,
          width: barMax,
          height: 14,
          rx: 7,
          fill: "rgba(255,255,255,0.08)",
        })
      );

      if (isVerified && typeof d.val === "number") {
        const pct = d.val <= 1 ? d.val * 100 : d.val;
        const bw = Math.max(8, Math.min(barMax, (pct / 100) * barMax));
        svg.appendChild(
          createSvgEl("rect", {
            x: labelW,
            y: y + 3,
            width: bw,
            height: 14,
            rx: 7,
            fill: d.accent,
          })
        );
        const valTxt = createSvgEl("text", {
          x: labelW + barMax + 10,
          y: y + 14,
          fill: "#ffffff",
          "font-size": 12,
          "font-weight": 700,
        });
        valTxt.textContent = pct.toFixed(2);
        svg.appendChild(valTxt);
      } else {
        svg.appendChild(
          createSvgEl("rect", {
            x: labelW + 2,
            y: y + 5,
            width: barMax - 4,
            height: 10,
            rx: 5,
            fill: "none",
            stroke: "rgba(139,151,255,0.3)",
            "stroke-dasharray": "4 4",
          })
        );
        const valTxt = createSvgEl("text", {
          x: labelW + barMax + 10,
          y: y + 14,
          fill: "#fcd34d",
          "font-size": 11.5,
          "font-weight": 600,
        });
        valTxt.textContent = "Pending";
        svg.appendChild(valTxt);
      }
    });
    panel.appendChild(svg);

    const kpiRow = document.createElement("div");
    kpiRow.className = "dark-metric-row";
    const kpis = [
      { v: `${(corpus.en_mean_body_chars / 1000).toFixed(1)}k`, l: t("dyn_en_body") },
      { v: `${(corpus.zh_mean_body_chars / 1000).toFixed(1)}k`, l: t("dyn_zh_body") },
      { v: corpus.total_reference_entries.toLocaleString(), l: t("dyn_total_refs") },
    ];
    kpis.forEach((k) => {
      const box = document.createElement("div");
      box.className = "dark-mini-kpi";
      const st = document.createElement("strong");
      st.textContent = k.v;
      const sp = document.createElement("span");
      sp.textContent = k.l;
      box.append(st, sp);
      kpiRow.appendChild(box);
    });
    panel.appendChild(kpiRow);

    foot.textContent = isVerified ? t("dyn_foot_verified") : t("dyn_foot_pending");
  }

  function renderDomainChart() {
    if (!state.metrics) return;
    const wrap = $("#domain-chart-wrap");
    wrap.textContent = "";
    const allDomains = state.metrics.domains || [];
    const list = state.showAllDomains ? allDomains : allDomains.slice(0, 10);

    const W = 520;
    const rowH = 26;
    const labelW = 156;
    const barArea = 285;
    const H = list.length * rowH + 8;
    const maxVal = Math.max(450, ...allDomains.map((d) => d.avg_cards));

    const svg = createSvgEl("svg", {
      viewBox: `0 0 ${W} ${H}`,
      role: "img",
      "aria-label": "Average unique sources and evidence cards across DRB1 domains",
    });

    list.forEach((d, idx) => {
      const y = idx * rowH + 4;
      const name = state.lang === "zh" ? d.topic_zh : d.topic;
      const shortName = name.length > 20 ? name.slice(0, 19) + "…" : name;

      const lbl = createSvgEl("text", {
        x: 0,
        y: y + 14,
        fill: "#d6dcff",
        "font-size": 11.5,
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
          height: 12,
          rx: 6,
          fill: "rgba(56, 189, 248, 0.36)",
        })
      );

      const srcW = Math.max(4, (d.avg_sources / maxVal) * barArea);
      svg.appendChild(
        createSvgEl("rect", {
          x: labelW,
          y: y + 4,
          width: srcW,
          height: 12,
          rx: 6,
          fill: "#7480ff",
        })
      );

      const num = createSvgEl("text", {
        x: labelW + cardW + 7,
        y: y + 14,
        fill: "#c8d0f8",
        "font-size": 10.8,
        "font-weight": 600,
      });
      num.textContent = `${d.avg_sources} / ${d.avg_cards}`;
      svg.appendChild(num);
    });

    wrap.appendChild(svg);
  }

  /* ---------- 100-Task Corpus Explorer ---------- */
  function populateDomainDropdown() {
    const sel = $("#catalog-domain");
    if (!sel || !state.metrics) return;
    const prev = state.catDomain;
    sel.textContent = "";
    const optAll = document.createElement("option");
    optAll.value = "all";
    optAll.textContent = t("rep_all_domains");
    sel.appendChild(optAll);

    (state.metrics.domains || []).forEach((d) => {
      const opt = document.createElement("option");
      opt.value = d.topic;
      const label = state.lang === "zh" ? d.topic_zh : d.topic;
      opt.textContent = `${label} (${d.count})`;
      sel.appendChild(opt);
    });
    sel.value = prev;
  }

  function renderCatalog() {
    const tbody = $("#catalog-tbody");
    if (!tbody) return;
    const q = state.catQuery.trim().toLowerCase();

    const filtered = state.catalog.filter((item) => {
      if (state.catLang !== "all" && item.lang !== state.catLang) return false;
      if (state.catDomain !== "all" && item.topic !== state.catDomain) return false;
      if (q) {
        const hay = `${item.id} ${item.title} ${item.prompt} ${item.topic} ${item.topic_zh}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    $("#catalog-count").textContent = t("dyn_showing")(filtered.length, state.catalog.length);
    tbody.textContent = "";

    filtered.forEach((item) => {
      const tr = document.createElement("tr");

      const tdId = document.createElement("td");
      tdId.textContent = `#${String(item.id).padStart(3, "0")}`;
      tdId.style.fontWeight = "700";
      tdId.style.color = "var(--brand-indigo)";

      const tdLang = document.createElement("td");
      const lt = document.createElement("span");
      lt.className = "lang-tag " + (item.lang === "en" ? "lang-en" : "lang-zh");
      lt.textContent = item.lang.toUpperCase();
      tdLang.appendChild(lt);

      const tdTopic = document.createElement("td");
      tdTopic.textContent = state.lang === "zh" ? item.topic_zh : item.topic;
      tdTopic.style.whiteSpace = "nowrap";

      const tdTitle = document.createElement("td");
      const tMain = document.createElement("span");
      tMain.className = "cat-title-main";
      tMain.textContent = item.title;
      const tSub = document.createElement("span");
      tSub.className = "cat-title-prompt";
      tSub.textContent = item.prompt;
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
        prevBtn.addEventListener("click", () => {
          state.userPickedSample = true;
          state.sampleFilter = "all";
          $$(".mini-pill").forEach((b) => b.classList.toggle("active", b.dataset.sampleLang === "all"));
          state.activeSampleId = item.id;
          state.activeCiteIdx = null;
          state.activeOutlineIdx = 0;
          renderWorkspace();
          $("#workspace").scrollIntoView({ behavior: "smooth", block: "start" });
        });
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
        state.activeSampleId = state.lang === "zh" ? 21 : 71;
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

    // Curated workspace language filter
    $$(".mini-pill[data-sample-lang]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.sampleFilter = btn.dataset.sampleLang;
        $$(".mini-pill[data-sample-lang]").forEach((b) =>
          b.classList.toggle("active", b === btn)
        );
        const visible = state.samples.filter(
          (s) => state.sampleFilter === "all" || s.lang === state.sampleFilter
        );
        if (visible.length && !visible.some((s) => s.id === state.activeSampleId)) {
          state.activeSampleId = visible[0].id;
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
    const c = state.metrics.corpus;
    $("#stat-completion").textContent = `${c.total_tasks} / ${c.total_tasks}`;
    $("#stat-sources").textContent = String(c.mean_unique_sources);
    $("#stat-cards").textContent = String(c.mean_evidence_cards);
    $("#stat-grounding").textContent = "100%";
  }

  function renderAll() {
    applyStaticI18n();
    hydrateHeroRibbon();
    renderWorkspace();
    renderOfficialScoreCard();
    renderDomainChart();
    populateDomainDropdown();
    renderCatalog();
  }

  async function init() {
    state.lang = detectInitialLang();
    state.activeSampleId = state.lang === "zh" ? 21 : 71;
    applyStaticI18n();
    wireControls();
    initScrollSpy();

    try {
      const [metrics, catalog, samples] = await Promise.all([
        fetch("data/metrics.json").then((r) => r.json()),
        fetch("data/catalog.json").then((r) => r.json()),
        fetch("data/samples.json").then((r) => r.json()),
      ]);
      state.metrics = metrics;
      state.catalog = catalog;
      state.samples = samples;
      renderAll();
    } catch (err) {
      const crumb = $("#ws-active-crumb");
      if (crumb) crumb.textContent = "Failed to load showcase datasets.";
      console.error("InnoResearcher data load error:", err);
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
