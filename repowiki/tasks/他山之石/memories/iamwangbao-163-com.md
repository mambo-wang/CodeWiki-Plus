## 早期记忆（摘要）

**核心 ADR：** ADR-0013：stable 笔记入库必须带 reason（draft/confirm 豁免），可选 test_ref/commit_ref/reviewed_by；阈值集中 limits.py（40 条/24KB/保留 20/摘要 4096 字）。ADR-0015：AGENTS.md 收敛为精简托管块+按需路由（cb305c7 已推送）；active-settle 薄触发 fail-open；PreCompact/Stop+block/SubagentStart hook 均不做。

**B4/B5/C3（已实施验证）：** B4 计划写入门禁默认 observe，enforce 仅放行 pending 页面或精确 target；运营性门禁非安全边界。B5 聚类 validator 按完整 scope 文件分块估 token，缺测/逃逸显式进 unmeasured，不调 LLM。C3 artifact_facts 接入 analyze_repo，artifact: 事实不进源码 components/依赖边/module tree，支持纯 artifact 增量。

**C2 八语言薄适配（完成验收）：** Rust（独立 wheel+preflight，trait impl 唯一身份）；Ruby（0.23.1，#/· 身份）；Vue（确定性 SFC 扫描器+等长掩码复用 JS/TS analyzer）；Go（package/import 精确解析）；Scala（companion $ 身份，重载弃权）；Dart/Flutter（library visible-scope）；Zig（build.zig 两种 addModule 映射）；Lean 4（import/open/export 精确 resolver，六平台 grammar 离线分发）。

**Windows 兼容批次（已推送 6e9ada99..145ffa1d 共 6 提交）：** 补交 vendored Lean Linux .so；六分析器+artifact_facts 路径正斜杠归一化；get_prompt 显式 output_dir 定位符+safe_write 文件锁重试。全量 pytest 1902 passed，OKF 127/127。

**借鉴项目增量复检（2026-11-29）：** 推荐实施三项：query_wiki 无损分页、MCP 调用元数据遥测、页内退化检查；其余五项按触发条件搁置。用户批准，顺序分页→遥测→退化检查。

**三切片（均已实施完成、未提交未推送）：** 切片1 query_wiki 分页——base64url 游标 {v,fp,g,s,f}；全序 (group asc, score desc, file asc)；过滤链前移→total_matched 精确；cursor_stale fail-open 回首页；仅默认检索路径分页。切片2 MCP 遥测——每用户独立 <uid>.tool_calls.jsonl，封闭枚举字段，绝不记录参数/响应/代码/用户文本；双层 fail-open；wiki_stats 带 p50/p95 汇总。切片3 页内退化检查——codewiki/src/page_degeneration.py+17 用例；lint_wiki 注册；doc_writer 在 write/edit/undo 复用 depth_warnings 返回非阻断告警；NFKC+casefold 归一化，重复段落≥200字符且≥5%，长句≥200且≥10%，异常增长仅已知正源长度时判定(>16000且>4x)；全量 1995 通过/3 失败（既有 httpx）；OKF 122/4 既有失败；当前 Wiki 扫描 0 误报。

**未决：** 三切片均未提交未推送（提交需单独授权）；遥测与页内退化设计决策草稿待确认。

**笔记确认：** 2026-11-27 确认 9 篇 stable/strong；2026-11-30 确认 5 篇蒸馏草稿；Vue/Go/Scala/Dart/Zig/Lean 决策草稿保持 draft 待逐篇确认，绝不自动确认。

**MCP 复核：** ClientSession 启动 codewiki 5.16.8 握手成功 53 工具；Qoder 宿主连接器 disabled、toolCount=0，未擅自启用。

**技能：** caveman/humanizer v2.11.2 已安装；skill-creator 容量 12；architecture 笔记不编译。

**调研定案：** hindsight 不走；graphiti absorbed；cognee 8/8 证伪；agentmemory 三候选不立项，CODEWIKI_TOOLS=core 裁剪立项 P2 归产品维护；TDAM 真机制为 Skill 按需选择与 team_memory.enabled 总开关；2026-09 调研 11 项目/44 候选，0 采纳/15 deferred/29 excluded。

⚠️ 作废：CBM workspace manifest 曾被误读为 Rust Cargo manifest，结论已作废。

**坑与约定：** 不跑 tests/smoke_test_mcp.py；命令统一 `uv run python -m <pkg>`；提交/推送需用户明确授权；新语言按需触发；外部克隆放 D:/repos；telemetry 与 .codebuddy/memory 不提交；提交排除 .qoder/settings.json、会话 raw、work/、wiki log 与并行用户记忆。

> 原文归档于 memories-archive/iamwangbao-163-com.md，截至 2026-12-08，共 1 条。

### 2026-11-30 11:01 #9dqv

本会话三切片 code-review 已完成（HEAD=6e9ada9，仅审本会话 hunk，未提交）。Standards：2 硬违规（新增英文注释/docstring/schema 描述违反中文闸门；capability-matrix lint 清单仍写27项而registry已30项）+3 判断项（note_query BM25/fallback 分页逻辑重复；page_degeneration 三类重复告警构造重复；_depth_warnings/depth_warnings 命名过窄）。Spec：游标解码未校验 fp/g；指纹仅 canonical JSON 而未做参数值归一化（语义需澄清）；hop 先按未加权分数排序再乘 authority/heat，破坏全序；hop 种子 direct[:max_results] 使改页大小改变候选集但不触发 stale；dispatch 在序列化前记 success 且不识别 handler JSON error，非法cursor被记成功、序列化失败可能双写；loop检测先删标点，带标点重复长行也会命中“无标点循环”。无 scope creep。下一步：等待用户决定是否修复及修复范围；未授权前不改代码、不提交/推送。

### 2026-12-03 10:09 #g7i4

完成未覆盖竞品六项调研（PorunC/CodeWiki、codealmanac、ai-doc-gen、AutoDocs、open-repo-wiki、autodoc），报告落盘 docs/未覆盖竞品六项调研报告-2026-12.md。核心结论：P0 借鉴两项——PorunC 的增量更新管线（git diff→受影响模块→局部重生成）与 AutoDocs 的 DAG 分层并行摘要（SCC 缩点+拓扑分层+依赖摘要注入）；P1 为 codealmanac 健康度视图驱动维护队列与 lite 模式；P2 为检索图扩展与 wiki 派生 agent 规则文件。open-repo-wiki 已归档、autodoc 停更两年，均不借。六项目无一具备知识飞轮能力，我们的差异化护城河确认。

### 2026-12-03 17:31 #0utk

wayfinder 地图已建：.scratch/competitor-adoption-2026-12/map.md，5 张决策票（01 跨模块 stale 传播、02 依赖摘要注入、03 健康度维护队列、04 lite 模式、05 宿主导并行）。Charting 裁决：Q1(b) 筛选+落地路径；Q2(b) P0/P1 开票、P2/P3 留雾区；Q3(c) 跨模块传播替代符号级传播（SQLite 缓存已覆盖符号级收益主体）；Q4(c) 摘要注入先行、05 票为后续并行协议设计。下一步：按 01→02→04→03→05 顺序逐票解决。

### 2026-12-03 19:25 #byi2

01 票（跨模块 stale 传播）设计定案并关闭：①触发条件=reason 区分制，牵连模块标 dependent_stale（区别于 changed_files/stale_page），宿主按 reason 排序；②传播深度=1 跳+父级联（复用 _parent_keys cascade），传递闭包不追、二跳靠 lint_wiki 兜底；③数据源=build_dependency_graph 落盘时顺带产出模块级聚合图 module_dependency_graph.json，build_plan 只消费聚合图；④执行语义=op extra 注入 triggered_by + triggered_by_changed_files，宿主聚焦检查引用而非全量重写；⑤测试=A→B→C fixture 单测 + 本仓真实 .meta 数据回放（传播覆盖率 ≤30% 防爆炸）。下一步：02 票（依赖摘要注入）。

### 2026-12-03 19:40 #29ze

02 票（依赖摘要注入）设计定案并关闭：①摘要为管线产物——generate_module_documentation 契约加 summary 字段（2-3 句 API 语义摘要），save 落盘 .meta/module_summaries.json；②工具内组装注入，摘要缺失降级为 crosslinks-only（渐进增强零破坏）；③双限预算：单模块 200 / 总 1500 token，超出按拓扑距离近依赖优先截断；④循环依赖零特殊处理——串行下先生成者摘要自然可被后生成者引用；⑤prompts.py 指引同步更新。下一步：04 票（lite 模式）。

### 2026-12-03 20:28 #ybhi

04 票（lite 模式）关闭（dropped）：代码核对推翻票的前提——analyze_repo 本身已无 LLM（analysis.py:4 docstring），PorunC 的 lite 成立是因为其管线内置 LLM，我们 LLM 外置架构下“跳过 LLM”是空集；CI diff 用现有确定性产物即可。唯一真缺口（目录聚类树作为聚类起点）转注 01 票。地图进度：01/02 设计定案关闭，04 dropped，剩 03 健康度队列、05 宿主导并行（02 已关，05 可毕业）。

### 2026-12-03 21:28 #f72y

03 票（健康度维护队列）设计定案并关闭：①交付形态=扩展 lint_wiki 返回加 maintenance_queue 字段（页面聚合+健康分排序+修复动作建议），不新建工具；②页面评分复用全局模型按页聚合（error -10/warning -3/info -1，与 wiki_lint.py:3223-3232 同构），维度加权留作后续调优；③修复动作=检查项静态映射（fix_action 模板与 _CHECK_RUNNERS 注册表同处定义）；④队列只建议不执行，lint 保持只读契约；⑤测试=fixture 单测+本仓 repowiki 真实回放。地图进度：01/02/03 设计定案关闭，04 dropped，剩 05 宿主导并行待毕业评估。

### 2026-12-03 21:39 #n2d4

05 票（宿主导并行）毕业评估后暂缓回雾区：02 落地前无实测数据支撑协议设计（违反「先实测再下结论」），再入场条件=01/02 实现落地后实测串行生成质量与耗时。设计上下文封存于票内。地图收整完毕：01/02/03 设计定案关闭、04 dropped、05 暂缓，地图 status=closed。下一步：三张定案票可拆实现工单进入排期（建议顺序 01→02→03，01 与 02 正交可并行）。

### 2026-12-04 11:47 #o7ki

特性价值复评（2026-12-04）：①01 跨模块 stale 传播降级回雾区——真实案例核查（note_query.py 分页切片属模块内变更，现有机制已覆盖）证伪“跨模块失真高频”假设，lint_wiki stale_refs/stale_evidence 已事后兜底，再入场条件=lint 实际报出跨模块失真案例；②02 依赖摘要注入维持 P0——高频（每次生成）+结构性口径漂移+双竞品验证；③03 健康度队列保留但瘦身——交付重点改为页面聚合队列+fix_action，健康分降为内部排序依据。当前可实施：02（P0）→03（P1）。

### 2026-12-04 16:09 #m9vf

02/03 票实现完成（2026-12-04）：①02 依赖摘要注入——write_doc_file 加 summary 参数落盘 .meta/module_summaries.json，get_processing_order 返回 dependency_summaries（组件 depends_on+模块树归属聚合，单模块 800/总 6000 字符预算），USER_PROMPT 加 DEPENDENCY_SUMMARIES 注入块，LEAF_SYSTEM_PROMPT WORKFLOW 教宿主产出 summary；②03 健康度维护队列——lint_wiki 返回加 maintenance_queue（按 file 聚合、健康分排序、14 个 check 的 fix_action 静态映射、repo 级 issue 归 <repo>）。测试 87 项全绿（含 22 项新增单测）。实现中修复一个自引入回归：_save_module_summary 插入时截断了 _record_page_manifest 的 job ledger 段导致 close_session 误报 degraded。

### 2026-12-04 18:09 #h0ok

OCR 审查完成（12/12 文件覆盖）：0 Critical/High、2 Medium（已修复：①_build_dependency_summaries 总预算改为 append 前检查+O(1) 累计，不再超出 6000 字符上限；②_index 归属语义加注释）、3 Low（保持现状：排序稳定性、非 module 页 summary 静默忽略、空 entries 防御）。修复后 22 项单测全绿。schema.yaml 等 repowiki 数据文件确认为上一会话 analyze_repo 重生成产物，非本次改动。02/03 票实现+审查+修复全部完成，可提交。

### 2026-12-04 21:32 #wsgc

02/03 票已提交并推送 origin/develop：6e629bfa（feat: 依赖摘要注入与健康度维护队列，10 文件 +637 行，含 22 项新单测）+ c814c9a5（docs: 竞品六项调研报告与 wayfinder 落地地图，9 文件 +461 行）。telemetry 与 repowiki 重生成产物未随提交（按惯例排除）。他山之石本轮工作全部闭环：调研→地图→复评→实现→审查→修复→提交。

### 2026-12-05 08:55 #694e

完成系列14公众号文章《一周五个版本——5.17.x更新全解读》（docs/articles/，2026-12-05），覆盖 5.17.0~5.17.4 五版本：八语言薄适配+六增量工具、setup 统一、检索分页+页内退化检查、reject/retire 拆分、依赖摘要注入+健康度维护队列。写作前核实了 git tag 边界、22 项新增单测、2096 全量用例、竞品项目名（修正了初稿误写的系列12交叉引用）。已用 humanizer-zh 润色。

### 2026-09-10

teamai-cli 增量调研完成并存档：基线 docs/teamai-cli-调研与借鉴分析.md（2026-08-21 v0.20.0）→ 现 HEAD 9e7adc7（2026-09-10，v0.23.1/v0.24.0-beta.5），250 个新提交。存档为 docs/teamai-cli-增量调研与借鉴分析-2026-09.md。

两个最值得借鉴的合入：①#374 数据分区——~/.teamai/projects/<slug(anchor)>/，slug=basename+sha256 前 16 hex（8hex 不安全有论证），projectAnchor（worktree list 首项，共享身份）与 workspaceRoot（当前检出，资源落点）分离，明确否决 git-common-dir 方案，锁改 O_EXCL+owner token+回收哨兵；②#336 摩擦信号从 CodeBuddy transcript 确定性提取（interrupt/toolReject/toolError 三类，CodeBuddy 需读 messages/*.json blob，'User rejected this command' 只计人拒，isError 只计真失败），可直接移植补 CodeWiki friction_score 恒为 0 的缺口。次要：#375 role×project 正交+learnings 根层共享子目录私有、#304 WASM tree-sitter 可选降级+PARSE_SKIP gap、#368 KB Health 报告。

下一步待用户拍板：①摩擦信号移植 ②分区+锁 ③先立 ADR；以及是否把可复用机制沉淀为 repowiki note。借用项目统一克隆到 D:\repos 的动作只完成 teamai-cli（其余 20 个未克隆，上次批量克隆命令被取消）。

### 2026-09-10

grill 拷问后拍板 teamai-cli 借鉴处置（判据=只有实测缺口才做，Doctrine 归因调优 SOP）：8 个候选 0 个直接做、7 个 excluded、1 个待实测。

初稿两个判断被证伪：①「friction_score 恒为 0 是缺口」——实际 friction.py 已有打分（correction×20+interrupt×20+repeat×15+规模档，min_user_turns=4），且 [tool-error:] 行已由 tool_digest.py:213-237 写进 raw，只是没计数；②「锁缺 owner token」——store.py:166-189 用 OS flock，比 teamai 的 O_EXCL+owner token+陈旧回收更强（后者是无 flock 的替代品）。

#336 探测结果：repowiki/raw 仅剩 8 条、含 tool-error 的仅 1 条，漏检率 0%（阈值 20%），但该会话 score=5 已被覆盖 → excluded，原因「实测无缺口」；附样本量警告：n=1 不足以证否，复测需 keep_raw 积累或改用 repowiki/tasks 更大样本。

其余 excluded 原因：#374 模型相反（我们知识随仓库版本化 vs 他们机器数据搬出业务仓）+ 身份解析我们用宿主 *_PROJECT_DIR 更靠前；#375 分发维度 vs 归属维度（related≠same）；#304 tree-sitter 我们是主线；#368 无趋势数据；#458/#465 无删除用例；#380 无分发形态。frontmatter 三条转自查 checklist 不立项。

处置表已写入 docs/teamai-cli-增量调研与借鉴分析-2026-09.md §6，§1/§2/§3 的初稿判断已就地加修正。待用户确认是否沉淀 lesson 笔记：借鉴调研前先查本仓是否已有该能力，别把「没宣传」当「没做」。

### 2026-09-11

继续「docs 里借鉴过的项目自上次借鉴后的新合入」调研。先跑全景扫描：11 个本地克隆逐个 git fetch + rev-list --count --since=<各调研文档标注的基线日期> origin/HEAD。增量：codebase-memory-mcp 1182、semantica 682、WeKnora 588、OpenViking 268、llm_wiki 183、claude-mem 36、openwiki 34、RepoWiki 23，MindForge / wikiskill / AIO 均 0。全景表写进 docs/claude-mem-增量调研与借鉴分析-2026-09.md 附 A。

本轮深挖 claude-mem（基线 2026-09-02 f92996e/v13.23.1 → d095021d/v13.24.1，36 commit），产出 docs/claude-mem-增量调研与借鉴分析-2026-09.md，处置：7 候选 0 采纳 / 2 deferred / 5 excluded。两项 deferred：①#3898 tool_uses 的四条工程不变量（upsert ON CONFLICT、自读工具跳过、64KB 截断+原文 content_hash、原始 body 只按 id 取）留档，承接 teamai #336 的 per-call friction 计数；②#3960 skill_invoked 技能遥测——本仓 telemetry 只有 hit/adopted/by_file，无技能维度事件，是真缺口，但技能命中率尚未成为任何在办项判定输入，故 deferred 到 skill_creator 验证阶段。核心证伪：claude-mem 新增能力依托「OpenRouter 计费归因 + 插件市场分发」两个本仓没有的前提。

下一轮队列（已排）：OpenViking（268，#4858 输入过滤 / #4900 跨宿主 turn 捕获 / #4779 队列自愈 / #4906 recall 装配，与采集注入同层，候选密度最高）→ openwiki（34，#859 指纹忽略 Windows ctime 漂移、#777/#841 AGENTS.md 托管块）→ WeKnora（588，文档健康检查）。

### 2026-09-11（续）

本轮连带发现一条会推翻旧结论口径的事实：`[tool-error: …]` 行只由 tool_digest 产生，而它在本仓只有两个调用点（_ide_hook.py:268、capture_conversation.py:221），session-end 的 transcript 补采集（capture_session_end.py）不经过 tool_digest。因此 teamai #336 上次实测「8 条 raw 中仅 1 条含 tool-error、漏检率 0%」测的其实是**通道覆盖面**而非漏检率——复测前必须先回答「工具失败信号在几条通道上被采集、各自覆盖多少会话」，否则加大样本只是放大同样偏差。已写进 docs/claude-mem-增量调研与借鉴分析-2026-09.md §1.3。

顺手做了下轮两项的预检（已落文档附 B）：OpenViking #4724（camelCase isError）→ excluded，数据面不同（本仓走 hook payload 的 is_error，他们修 AI SDK/transcript 的 isError），附前瞻提醒：将来若加 transcript 直读通道必须同时认 isError；openwiki #859（指纹忽略 Windows ctime 漂移）→ excluded，本仓指纹基于内容（doc_similarity.compute_fingerprint:109、page_manifest.compute_source_fingerprint:104），不用 stat 元数据。

下一轮开工点：OpenViking 深挖（基线 2026-08-21，268 commit），候选清单：#4900 跨宿主 turn 协议保留捕获、#4906 从装配 prompt 召回、#4858 recall/capture 的可配置正则输入过滤（对照 _FRAMEWORK_NOISE）、#4779 dsh 队列进程内排空自愈、#4907 缺失任务记录视为已删除（对照 task 索引 stale 条目）、#4559 跳过争用的父级新鲜度更新。

### 2026-09-11（整体报告）

11 个借鉴项目全部完成增量扫描，产出 docs/借鉴项目整体增量调研报告-2026-09.md。合计 44 候选：0 采纳 / 15 deferred / 29 excluded。三路并行采集（OpenViking+openwiki / WeKnora+llm_wiki / CBM+semantica+RepoWiki），本仓对照与裁决由主 Agent 完成，子代理只做事实采集。

三条结论：①一半以上候选本仓早有等价物——最典型是 OpenViking 的 auto-recall 预算机制，本仓 codewiki/mcp/tools/injection_budget.py:1 的 docstring 第一行就写着「V2, OpenViking auto-recall 借鉴」，已落地；另有 deprecated≈墓碑、内容指纹 upsert、多信号确定性排序、git≈修订历史等 6 个样本，坐实「借鉴调研先证伪」那条 stable 笔记。②他仓集体往服务端/队列/多租户走，本仓是本地 markdown + git + 同步 MCP，属主动不同（未知 task_id 显式报错、stale 索引就地跳过）。③真主线是「成本/预算从软约束变硬约束」（CBM 无损分页、WeKnora 砍 LLM 重排、llm_wiki 早停、OpenViking 超预算丢弃、RepoWiki 扫描预算），本仓 injection_budget 在注入侧已就位，空档在扫描侧预算与 deprecated 防重灌。

15 项 deferred 分三类：留档照抄（#1-9）、转其他任务裁决（#10 CBM workspace manifest 审批 → 多仓工作区）、自查项（#13 wikilink 重写代码围栏、#14 ADR 是否整文件重写、#15 deprecated 是否会被新 ingest 复活）。

口径提醒：提交数 rev-list --count（含 merge）与 --no-merges 差异很大（CBM 1182 vs 727），报告里已写明，以后别当矛盾。

### 2026-09-12

HL-Mem 调研（docs/HL-Mem-调研与借鉴分析.md，基线 v1.1.7/aa5d0688）经 grill-with-docs 两轮拷问定稿：16 候选处置不变（4 absorbed / 5 deferred / 7 excluded），但范围收窄：①A1 冲突一等对象——源码实测剥离≈重写（纯函数约 1800 行 + SQLite 绑定约 2200+ 行），自动发现依赖 slot 注册表底座被排除，只做手动声明；定稿顶级 conflicts/ 页面类型（ADR-0007，否决 notes/conflicts/ 与双向引用），已立项任务「冲突一等对象」，排期与 Phase5 批次二错开。②A3 反馈延寿降档并入 Phase5（公式 BayesianUsefulnessPolicy 37 行纯函数可直抄，三层夹紧），任务记忆已转注 Phase5。③A2 能力矩阵落点定 docs/capability-matrix.md（非 repowiki，产品元文档不进知识语料），已编写：首次登记约 20 项，发现 registry 描述 22 vs 实际 24 checks 漂移待修。④A4 三态门控（tri-state gate）已落 CONTEXT.md glossary + CONTRIBUTING.md。⑤C7 降级口径（检索无结果明确回「未检索到」）已落 agents.md 使用建议第 5 条。克隆已归位 D:/repos/hl_mem；Experience 通道已立项「Experience-通道调研」待排期。二次复核修正报告三处事实错误：矩阵实为 7 列 39 条非 4 列 37 条；C8 与 Phase5 T7 的矛盾已补注；补记 service_health 槽位二次夹紧。

### 2026-09-12（存储与压缩机制专题）

六参考项目（hl_mem/claude-mem/mem0/CBM/OpenViking/teamai-cli）存储与压缩机制对比已完成，产出 repowiki/wiki/queries/参考项目记忆存储与压缩机制对比-2026-09.md。要点：①「压缩」四分类（写入时/归纳式/上下文预算/衰减）不可混用；②全场只有 teamai-cli self 模式与本仓一样知识随业务仓 git 版本化；③OpenViking merge_policy 与本仓 Doctrine 合并纪律几乎逐句对应（独立收敛互证）；④HL-Mem Mental Model 归纳 ⇔ compact_task_memories 同一形态。

**重要修正（作废一条转注）**：整体调研报告 deferred #10「CBM workspace manifest 审批键」系误读——CBM 的 workspace manifest 实为 Rust Cargo.toml workspace 清单（跨 crate 导入解析，pass_lsp_cross.c:478-488），与审批/多仓无关。此前转注到「多仓工作区」任务的这条参考已失效，实施多仓工作区时勿再消费该参考。

### 2026-12-08 12:09 #wyj6

knowledge-wiki-se 调研完成（报告 docs/knowledge-wiki-se-调研报告-2026-12.md）：Anthropic knowledge-wiki 的自托管改造版，LLM 内置 + 文档语料路线。五阶段确定性管线（extract→resolve→analyze→organize→finalize），核心机制：CoW overlay 并发写隔离 + 确定性 union 合并（单写者直取/多写者 add-only）、citation 行级增量、worktree 隔离构建、弱模型 runner 护栏、checkpoint 断点续传、11 项 lint。借鉴裁决：1 项候选（overlay+合并 → 05 票雾区候选方案，再入场条件不变）；6 项已有等价物（索引检查=stale_refs、写收窄=write_guard、遥测、枚举校验、保护文件、stub 清理）；6 项架构/领域证伪（runner 护栏、citation 增量、worktree 发布、checkpoint、多格式预处理、resolve 阶段）。地图 map.md 已同步增补 05 票备注。

### 2026-12-20 19:46 #xt3u

文档导入诚实性 P0-P3 全部实施完成（全量测试 2152 通过）：P0 扫描件 PDF 闸门（40字/页判据 + allow_scan 确认参数）；P1 sidecar 溯源 frontmatter（复用 inject_okf_frontmatter，convert_status/lost_content 折叠进 metadata）；P2 白名单扩容 .pptx/.msg（eml 无 markitdown 转换器不承诺）；P3 citation 反查（_find_citing_pages，retract remove_refs 与 overwrite 两触发点返回 affected_pages）。测试 tests/test_source_honesty.py 14 项，设计方案已更新为已实施状态。

### 2026-12-21 09:54 #g2yy

Code review 三项修复完成（allow_scan 补 schema、sample 遍历 patterns、文档对齐）。OCR 委托评审发现 1 medium：P0 闸门未覆盖 empty_output 场景（空文本扫描件不触发闸门仍静默导入），A=纳入闸门（改既有 fail-open 行为）/ B=附加提示语（轻量），待用户决策；1 low：schema.yaml 488 行行尾符噪声（提交时还原）。补蒸馏产出 2 条草稿待确认：P0-P3 实施落地 decision（含两处偏离原裁决：P1 复用 inject_okf_frontmatter、P2 只加 pptx/msg）+ 去重抑制吞修正 pitfall。
