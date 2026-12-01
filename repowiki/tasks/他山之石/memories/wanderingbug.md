### 2026-11-13 19:05 #s601

2026-11-13 读腾讯技术工程《不只是Memory：Ontology…》文章（TAM 团队；仓已改名 TencentCloud/TencentDB-Agent-Memory，19.9k→30.8k stars，v2→v3，Proxy 走 base URL 重定向注入）。本仓 8 月已调研 TAM，本文增量=本体/RSI 层；三层图谱与 58→65% 实验未开源无法代码核对（README 基准是 PersonaMem 48→76，勿混引）。12 候选处置：1 absorbed 候选待裁决（provenance 背撑 lint——实测 11 场景块 124 条源引用 3 断链（文件名截断、真实文件存在），wiki_lint 无检查读 source_notes/compiled_into，reject/confirm 不传播下游；更正传播 0 实例但结构缺口确认，与 supermemory/llm-wiki-compiler deferred 项三源收敛）；3 deferred（笔记适用条件模板+摘要披露、失败归因 guidance 并负反馈主线、评测卫生→质量量化主线参考项）；8 excluded（by_file/hop、cross_service HTTP 契约、三级遥测、确认闸门等多数已有等价）。报告 docs/TencentDB-Agent-Memory-Ontology文章借鉴分析-2026-11.md；处置笔记 draft 待 confirm。下一步：用户裁决 lint 背撑是否落地。EvoOntology=arXiv 2609.15779、Skill∞=arXiv 2610.35434 均核实存在。

### 2026-11-14 09:30 #plsn

2026-11-14 用户再问 Home Repo vs 多仓工作区哪个好（文章 opensource-research/articles/mattpocock-home-repo/article.md）。已独立复核昨日 draft 笔记《Home Repo 模式与多仓工作区同构》的代码引用全部属实：workspace_bootstrap.py:3-6（克隆进子目录+.gitignore 非 submodule）、:27-29（登记表唯一事实源）、:287-293（repo-map 导航行）、:721-747（layout 决策闸门不写盘）、workspace_analyzer.py:1-10（一 .git 一 repowiki+跨服务拓扑）、cross_service.py:1-5（跨服务链路查询）。结论口径：骨架同构、重心不同——Home Repo 解共享治理/配置去重（纯 markdown 指针），本仓解跨仓知识工程（确定性簿记+结构化检索）；两者可叠加不互斥。待用户裁决：①该 draft 是否 confirm；②三个借鉴点（共享 steering 去重/复用已有 checkout/规模渐进披露）是否立项。

### 2026-11-14 09:37 #xfg3

Grilling 第 1 轮 9 项决策全部按推荐落定（用户「按推荐」）：Q1 单点收敛——共享纯函数 helper，新检查 provenance_backstop 覆盖 scenarios source_notes + notes 回链双向；skill_lint possibly_stale 委托 helper（保留检查名与 warning 级别，去掉 break）。Q2 四种问题形态（missing / 非吸收 deprecated / 降级 draft / [DELETED] 软删）；吸收判别读顶层 reject_reason 关键词（聚合/吸收/consolidated/并入/成块/归入/合并进）；无 reason 的 deprecated 视为可疑；过滤空字符串；不可解析 frontmatter 跳过（okf_conformance §11 已报 error，不重复）。Q3 仅 warning 提示，不 auto-fix、不模糊候选，消息带 reject_reason。Q4 重建 2 个损坏场景 frontmatter（IDE-Hook采集链路方法、发布与依赖治理方法；文件名加引号、summary 取后块、heat 取 max），走 edit_doc_file str_replace；验收=严格 YAML 解析+重扫 0 断链。Q5 边界：传播标记机制维持缓做、不搭车笔记模板字段、确认闸门不动。Q6 consolidate_notes 与 skill_creator 两处 submit 都加目标存在性校验（缺失→条目 error）。Q7 检查名 provenance_backstop。Q8 i18n zh+en 双 yaml 键。Q9 全量同步含历史漂移：registry prose 25→27 并补 3 个漏项、capability-matrix 25→27+threshold_drift、okf_regression_test:1085 16→27（转绿一条已知失败）。下一步：第 2 轮问测试策略/commit 粒度/知识闭环，第 3 轮共识全景确认后才动手实现。

### 2026-11-14 09:38 #f1uk

2026-11-14 补蒸馏完成（TAM 会话 164 轮 → 5 条 draft，积压清零）：溯源背撑现状/场景块 frontmatter 损坏复发/审计口径三坑/lint 新增检查同步点清单/微信文章取材。主 Agent 抽查三处关键断言属实：wiki_lint.py:1893-1894 okf §11 已把解析失败报 error；IDE-Hook采集链路方法.md:27/33 损坏仍在（截断源名+重复 summary/heat 块）；note_consolidation.py:562-578 submit 不校验源目标存在。重要进展：raw 会话显示用户已要求落地溯源背撑 lint（不再是「是否落地」待裁决），grill 第 1 轮 9 问未答：收敛策略/四类失效形态/severity/两个损坏场景块重建/两 submit 加校验/命名 provenance_backstop/i18n/计数文案。下一步＝回答 grill 9 问。skill_hint：lint 同步点清单（procedure）可编译技能，待用户确认。5 条草稿待 confirm/reject。

### 2026-11-19 20:36 #e9qf

【里程碑：溯源背撑 lint 全部落地 + 知识闭环完成（2026-11-19）】① 实现：wiki_lint 共享 helper _classify_provenance_target（8 形态，吸收判定读顶层 reject_reason 中英关键词）+ 新检查 provenance_backstop（第 27 项，warning，正向 scenarios.source_notes + 反向 notes 回链存在性）+ skill_lint possibly_stale 委托 helper 去 break；consolidate_notes/skill_creator 两处 submit 加源目标存在性校验（缺失→entry error）；i18n zh+en 7 键（t() 位置参数名 key，格式化变量用 field）；registry/capability-matrix/okf 计数 25→27 同步含历史漂移闭合。② 数据修复：IDE-Hook采集链路方法、发布与依赖治理方法两个损坏场景 frontmatter 经 edit_doc_file 修复，全库重扫 provenance_backstop=0、possibly_stale=0（消除 7 条吸收性误报）。③ 验证：聚焦 pytest 134+30+38 全过；okf 121 通过/5 失败（27项断言转绿，已知失败 6→5）；mypy 新增 0（余 8 条皆基线，行号平移）；ruff 干净。④ 知识闭环：TAM 处置笔记改「已裁决·已落地」含 Q1-Q12 裁决记录，报告处置表同步；用户弹框选择「两份都确认」，TAM 处置笔记 + Home Repo 对比笔记均 confirm_note 转 stable。⑤ 待办：提交拆两笔（feat 代码 / fix repowiki 数据），等用户明说「提交」才执行；stage 只含本任务文件，勿 sweeping 并行会话已 stage 的 notes/log/reading-guide。边界不变：更正传播盖章缓做、不加笔记模板字段、confirm/reject 闸门不动。

### 2026-11-19 21:48 #efve

【收尾：已提交并推送（2026-11-19）】用户明说「提交推送代码」后拆两笔落地：① 0e7eb18 feat 溯源背撑 lint + submit 存在性校验（14 文件，代码/测试/i18n/registry/capability-matrix/分析报告）；② b811e8f fix(repowiki) 两个场景 frontmatter 修复（3 文件含 page_manifest）。pathspec 限定提交，并行会话 staged 的 notes/tasks/log/reading-guide 原样未动（含本会话知识闭环对 TAM 处置笔记/Home Repo 笔记的修改，留给并行会话提交）。已推 origin develop（5e7d07e..b811e8f）。双轴审查（OCR + code-review）无阻塞项；遗留 low/judgement 项未修：lint 分类器无逃逸守卫、英文注释语言闸门软违规、basename 解析三处重复、「溯源背撑」未入 CONTEXT.md 术语表、reason 回退链超 spec 字面口径（建议笔记补记）。本任务无待办。

### 2026-11-26 07:08 #qoau

【里程碑：CodeWiki 上游增量调研完成（2026-11-26）】对比 FSoft-AI4Code/CodeWiki 050dd26..f07bb46（191 commits），本地 develop@7cd5740；报告 docs/CodeWiki上游增量调研-2026-11-26.md。结论：不整仓 merge。P0 先借 parse timeout BaseException、构造器入组件、C/C++ declarator helper、Git stdin=DEVNULL、Mermaid daemon thread；P1 借 nested Git 边界、reference index、ownership closure、tree repair、write guard 补到 ADR-0020 job/change_plan 旁，不搬整套 updater。新语言、UsageLedger、artifact、provider/TechDocs/Docker 按明确需求单独立项。下一步待用户选择是否实施切片 A；未改业务代码、未提交。

### 2026-11-26 13:04 #wt3i

【grill-with-docs 第 1 轮已拍板（2026-11-26）】用户“按推荐”：①首批只做切片 A 六项 correctness/stability：parse timeout、JS/TS 构造器、C/C++ declarator、Git stdin=DEVNULL、Mermaid daemon thread、nested Git boundary；B/C/D 不混入。②全部薄适配，保留本地 Node ID、跨服务路由、增量缓存、PageRank/transitive impact；不整文件覆盖 analyzer，不引入整套 updater。③每项先补可复现缺陷的回归测试，再修；聚焦测试+ruff+变更文件 mypy，最后全量 pytest；MCP 契约只要求不新增失败。④本轮更新调研报告处置与切片，切片 B 语义确定后再决定是否新增 ADR。下一步继续 grill 切片 A 的逐项设计与验收。

### 2026-11-26 13:17 #ckjm

【grill-with-docs 第 2 轮已拍板（2026-11-26）】用户“按推荐”：①Timeout 仅改 BaseException，保留 30 秒与平台保护，测试手动触发 signal handler。②Constructor 只改 JS/TS，保留现有 ID 与 __proto__/prototype 排除，验收节点+调用边。③C/C++ 新增共享 declarator helper；C++ 修定义及现有类内声明，不扩展全局声明。④Git stdin 修全部 11 个产品代码直接调用点，不动临时脚本，不加 wrapper。⑤Mermaid 内部 valid/invalid/unavailable 三态+daemon thread；unavailable 不阻断写入，明确返回 validation unavailable。⑥嵌套 Git 解析根 .gitmodules，仅放行声明子模块，文件树与 fallback gitignore 同边界。下一步收敛实施顺序、测试组织与提交粒度。

### 2026-11-26 13:47 #2tmn

【grill-with-docs 第 3 轮已拍板（2026-11-26）】用户“按推荐”：实施分三批独立验证/回退：①Timeout+JS/TS constructor；②C/C++ shared declarator helper；③Git stdin+Mermaid+nested Git boundary。新增 tests/test_analyzer_correctness.py 与 tests/test_runtime_boundaries.py，不使用 smoke test。设计树已无未决分支；待用户最终确认后更新调研报告并实施，不新增 ADR、不预先 commit。

### 2026-11-26 15:45 #fyec

【里程碑：上游六项 correctness/stability 薄适配完成（2026-11-26）】已落地 timeout BaseException、JS/TS constructor、共享 C/C++ declarator、11 个 Git DEVNULL 调用、Mermaid daemon+三态、nested Git 边界；独立审查补修冗余括号 declarator。25 项专项回归、128 项相关 MCP 测试通过；最终全量 1428 passed/2 skipped；MCP 契约 121/5，基线 120/6 无新增失败；ruff 通过，新增 helper/tests mypy 0，存量 84 未清理。报告 docs/CodeWiki上游增量调研-2026-11-26.md 已补第十二节，现有经验笔记仍 draft；未提交 git。补蒸馏 submit 参数类型错误，1 条 raw 按约束保留待下次处理。下一步由用户决定是否提交或启动切片 B。

### 2026-11-26 19:30 #uwyb

【收尾：代码与知识提交推送（2026-11-26）】代码提交 a546780 已推送到 origin/develop，本地与远端同步；用户随后明确要求把笔记和任务记忆也一起提交推送。本轮知识提交限定 repowiki/notes 与本任务 wanderingbug.md，排除 telemetry、原始会话及并行工作树改动；临时 rebase stash 已清理。

### 2026-11-26 19:33 #1j1u

【交付：知识与后续 backlog（2026-11-26）】笔记与任务记忆提交 bb0880b 已推送 origin/develop，本地与远端同步；用户要求把尚未落地但值得借鉴的上游机制整理成仓库清单并提交。清单只收 MCP 主线可薄适配项，按优先级、触发条件、边界和验收组织；provider/CLI/交付形态等 standalone 条件项不作为当前 backlog。

### 2026-11-26 19:39 #27wt

【排序建议：后续 backlog（2026-11-26）】后续借鉴清单已提交 2087bd1，尚未推送。建议不是全部立即做：先 B1 反向引用索引，再 B2 ownership closure，随后 B3 tree repair；B5 聚类 validator 与 B4 write guard 独立但优先级较低，等出现实际质量或计划外写入痛点再做。C1 UsageLedger、C2 语言分析器、C3 artifact facts 分别由 CodeWiki 自有 LLM 调用、目标仓库语言需求、部署密集 monorepo 触发。下一步建议只立项 B1。

### 2026-11-26 20:31 #04hm

2026-11-26 B1 反向引用索引已实现：analyze_repo 的 changes 稳定返回 component_changes/referencing_pages；索引位于 .meta/reference_index.json，可重建且不 auto-stage。rename 仅认同跨度一对一，符号引用只取唯一代码标识符，历史符号基线存入 SQLite repo_meta.reference_symbols。全量 1434 passed/2 skipped，MCP 契约 121 passed/5 failed（无新增失败）。下一步等待用户指示是否提交推送，之后按清单推进 B2 ownership closure。

### 2026-11-26 21:14 #w1nb

B2 ownership closure 已完成并接入 analyze_repo.changes：owner 取 module tree 完整路径，支持 enclosing class 回溯；规则按同文件→同目录严格多数→一跳正反依赖邻居，平局保留全部，唯一相对多数不采纳。删除项用旧图，SQLite incremental 与 legacy/full 均在覆盖缓存前快照；无法归属删除进入 unresolved_deletions。ownership_tree_status/warning 区分 loaded/missing/invalid，未分配项不丢失。工具只返回候选，不改树/正文，不进入 change_plan/job_state。最终验证：专项 9、相邻 47、全量 1444 passed/2 skipped，MCP 契约 121/5 无新增，ruff 通过，ownership.py mypy 无错误。下一步 B3 tree repair；本轮未提交推送。

### 2026-11-26 22:51 #ycml

B3 tree repair 已完成并接入 analyze_repo.changes.tree_repair 与 save_module_tree：默认 observe 返回计划且保存宿主原树，显式 apply 才应用 rename→delete→后序剪空→add；add 按同文件严格多数→同目录唯一 leaf→一跳正反依赖邻居严格多数，orphan/untracked/冲突显式保留，growth 阈值 0.33 只告警。复用 B1 component_changes 与 B2 owner 逻辑；重复归属报错，rename 源缺失时目标回到 add，同仓重分析取最新创建会话，缓存恢复会话无 diff 拒绝 apply。验证：B3 专项 21、相邻 43、提示词 19、最终会话/watch/清理 40；全量 1465 passed/2 skipped；MCP 契约 121/5 与基线一致；stdio schema/prompt 通过；ruff、核心 mypy、diff check 通过。backlog 已标记 B1/B2/B3 完成，下一步 B4 write guard 与 B5 validator；本轮未提交推送。
