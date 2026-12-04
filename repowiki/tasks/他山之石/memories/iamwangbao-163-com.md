## 早期记忆（摘要）

**核心 ADR/机制定案：** ADR-0013：stable 笔记入库必须带 reason（draft/confirm 豁免），可选 test_ref/commit_ref/reviewed_by 映射 metadata.verification；limits.py 集中阈值（40 条/24KB/保留 20/摘要 4096 字）。ADR-0015：AGENTS.md 收敛为精简托管块+按需路由（cb305c7 已推送）；UserPromptSubmit active-settle 薄触发 fail-open；PreCompact、Stop+block、SubagentStart hook 均不做，subagent 约定写入 get_prompt(task-workflow)。

**B4/B5（内部模块，已实施验证）：** B4 计划写入门禁默认 observe，enforce 仅放行 pending 页面或精确 target；授权绑定 routed page key+计划 schema/hash+centralized 分区；同 stem 跨仓归因已修复；运营性门禁非安全边界。B5 聚类质量 validator 按完整 scope 文件分块估 token，缺测/逃逸/不可读显式进 unmeasured，不调 LLM、不自动改树。

**C3 artifact facts：** artifact_facts.py 接入 analyze_repo，artifact: 事实不进源码 components/依赖边/module tree；支持纯 artifact 增量，不执行工程命令。

**C2 语言薄适配（八语言全部完成验收）：** Rust（独立 tree-sitter-rust wheel+preflight，trait impl 唯一身份，未知 receiver 不猜尾名）；Ruby（tree-sitter-ruby 0.23.1，完整命名空间，#/· 身份，词法作用域保守 receiver；曾漏 _SRC_EXTS .rb/.rs 致 no_changes=true）；Vue（确定性 SFC 扫描器，脚本外等长掩码复用 JS/TS analyzer 保留行号，组件与脚本同名用 path::script.Name 并重映射，跨语言仅完整 path::symbol 精确命中，指纹全文流式 SHA-256）；Go（directory/package 精确解析、go.mod/local replace、import 可见性、隐式 interface method-set；interface 仅按方法名集合近似，dot/blank import 保守）；Scala（独立 wheel+preflight，声明 package/import 精确解析、companion $ 身份、Scala 2/3、wildcard 唯一命中、重载弃权、super 基类解析；完整类型推导/宏/动态派发/多基类线性化保守）；Dart/Flutter（dart.py/dart_imports.py/dart_flutter.py，library visible-scope：相对与 package URI、prefix、show/hide、export 闭包、part、私有名、遮蔽、继承字段链；Flutter 仅轻量确定性分类，不执行 analyzer）；Zig（tree-sitter-zig==1.1.2，path::logical_name，@import/re-export、build.zig 两种 addModule 映射，任一 Zig 变化保守全量重解析）；Lean 4（header scanner+Tree-sitter 引用提取，import/open/export/private/protected 精确 resolver，六平台 ABI 15 grammar 随包离线分发，Tree-sitter 下限升至 0.25.0，任一 Lean 变化全语言重解析）。

**code-review 修复（2026-11-27）：** 语义 manifest（go.mod/pubspec.yaml）变化经 analyze/watch 共用 helper 失效对应语言全部缓存；Vue 缓存节点仅复核语言相关边并用 _parsed_files 保留有效边；Zig 统一 realpath 边界与 canonical 相对 ID，拒绝绝对/../符号链接逃逸。

**提交状态：** commit fae7731e8fd428810ee7c7aaf4318f0a24eef3ca（feat: 扩展多语言分析并加固增量缓存）已按用户授权提交并推送，分支 feat/codewiki-upstream-b1-b5-c2-c3，仅含 codewiki/、pyproject.toml、uv.lock 与六个新增语言测试；文档、repowiki 笔记/任务记忆、telemetry、.qoder/settings.json、work/ 等并行会话产物未纳入。全量回归 1911 passed/2 skipped。

**真实 MCP 复核：** 正式 ClientSession 启动 codewiki 5.16.8 握手成功、53 工具；临时 Git+Lean/Makefile 仓验证首次/无变更/单文件增量/artifact-only 均通过。Qoder 宿主连接器 codewiki 当前 disabled、toolCount=0——服务端可用≠宿主工具目录已挂载，未擅自启用。

**笔记确认状态：** 2026-11-27 用户确认 9 篇 draft 转 stable/strong（upstream-borrowing master、B1 反向索引、B2 ownership、B3 tree repair、B4 写入门禁、B5 聚类 validator、C3 artifact facts、C2 Rust、C2 Ruby）；Vue/Go/Scala/Dart/Zig/Lean 决策草稿均保持 draft 待用户逐篇确认，绝不自动确认。consolidation_due 曾返回但聚合未获授权。

**技能：** caveman 与 humanizer v2.11.2 已安装；skill-creator 走 prepare/submit/install/retire，容量 12；architecture 笔记不在技能素材边界不编译；「install-hooks 需用 python -m codewiki.cli.main」pitfall deferred 等同类素材并入。

**调研结论（多轮定案）：** hindsight 重运行时路线不走；graphiti absorbed（malformed 保留 raw+parse_failed、复用中文分词、弱冲突<0.8）；cognee 8/8 证伪；agentmemory 三候选全不立项，CODEWIKI_TOOLS=core 裁剪开关立项 P2 归产品维护，RRF 融合与 related_notes 语义召回 excluded；TDAM v2.0.3 文章三层图谱/本体在开源代码零命中，真机制为 Skill 按需选择（MAX_CLIENT_LOADS=3）与 team_memory.enabled 总开关，可借鉴：经验带适用条件+被排除解释、失败归因四层；2026-09 调研 11 项目/44 候选，0 采纳/15 deferred/29 excluded（docs/借鉴项目整体增量调研报告-2026-09.md 等）。AGENTS.md 倾向精简路由（≤60 行+责任表）；commit 0ac6081 review 通过（2 Low 不阻塞）。

⚠️ 作废标记：CBM workspace manifest 曾被误读为 Rust Cargo manifest，该结论已作废，不构成批准。

**坑与约定：** 不跑 tests/smoke_test_mcp.py（会写真实 repowiki 并触发 session_ff_only git 操作）；命令统一 `uv run python -m <pkg>`（`uv run pytest` 报 trampoline 错误）；提交/推送需用户明确授权；新语言按需触发不自动展开；外部克隆放 D:/repos。

> 原文归档于 memories-archive/iamwangbao-163-com.md，截至 2026-11-30，共 14 条。

### 2026-11-28 05:25 #5126

非代码交付物已按用户授权提交并推送：commit 9ec88b5da362ab7909d0ddea653234b25aa893dc（docs: 归档多语言适配决策与任务记忆），包含 2 份任务文档、8 篇决策/经验草稿和本任务记忆；分支 feat/codewiki-upstream-b1-b5-c2-c3 已与 origin 同步。仍排除 .qoder/settings.json、telemetry、会话 raw、work/、wiki log 与并行用户记忆等运行时/并行会话产物。

### 2026-11-28 05:25 #5126

非代码交付物已按用户授权提交并推送：commit 9ec88b5da362ab7909d0ddea653234b25aa893dc（docs: 归档多语言适配决策与任务记忆），包含 2 份任务文档、8 篇决策/经验草稿和本任务记忆；分支 feat/codewiki-upstream-b1-b5-c2-c3 已与 origin 同步。仍排除 .qoder/settings.json、telemetry、会话 raw、work/、wiki log 与并行用户记忆等运行时/并行会话产物。

### 2026-11-28 05:29 #80ko

2026-11-28 会话：切换到 feat/codewiki-upstream-b1-b5-c2-c3 并拉取最新（HEAD 6e9ada99）。OCR 委托模式审查最近一次提交 6e9ada99（docs: 记录知识资产提交里程碑）：纯文档提交，仅 repowiki/tasks/他山之石/memories/iamwangbao-163-com.md +4 行，OCR 判定 0 可审查代码文件（unsupported_ext 排除）。人工核验：新增记忆条目 #5126 与其引用的 9ec88b5d 提交内容一致（11 文件 +432/-16，含 8 篇决策/经验草稿与任务记忆），分支与 origin 同步，无问题，Approve。

### 2026-11-28 08:10 #qtf0

2026-11-28 全量测试会话（feat/codewiki-upstream-b1-b5-c2-c3 分支）：
1. 全量 pytest 1902 passed / 12 skipped / 0 failed（Windows 本机），OKF 契约 127/127 全过（基线 121/5，修复 5 个落后断言并新增 2 个）。
2. 修复 6 个分析器 Windows 路径分隔符 bug（rust/vue/zig/lean/javascript/typescript 的 relpath 缺 .replace(os.sep, "/")）+ ast_parser._file_to_module_path 双分隔符替换 + analysis.py 两处 artifact_facts 路径归一化 + artifact_facts_path() 返回正斜杠。
3. 修复升级阻断问题：vendored Lean grammar 的 Linux .so 从未提交（.gitignore *.so 规则静默排除），从 xberg-io/tree-sitter-language-pack v1.14.3 的 parsers-linux-*.tar.zst 提取，sha256 与 provenance.json 完全匹配，已 git add。
4. 修复 safe_write 的 Windows 文件锁问题（os.replace 加 PermissionError 重试）。
5. 测试侧修复：test_vue utf-8 encoding、test_artifact_facts symlink skipif、test_runtime_boundaries 分隔符归一化、OKF 5 个落后断言。
6. prompt_server.py 新增显式 output_dir 定位符支持（修复 get_prompt 不注入 OKF 段的产品缺陷）。
待办：所有改动未提交，等用户醒来 review 后决定 commit 拆分。

### 2026-11-28 12:48 #yoog

2026-11-28 提交推送完成：6 个提交已推到 origin/feat/codewiki-upstream-b1-b5-c2-c3（6e9ada99..145ffa1d）：①69568713 补交 vendored Lean Linux .so（升级阻断修复）；②c28172da 六分析器+ast_parser+analysis/artifact_facts 路径正斜杠归一化；③45d3f2be get_prompt 显式 output_dir 定位符 + safe_write Windows 文件锁重试；④0dcb63cc 测试侧 Windows 兼容修复（编码/symlink/分隔符/OKF 5 断言）；⑤bf88ab04 python.py 补漏；⑥145ffa1d 蒸馏笔记与任务记忆归档。全量 pytest 1902 passed / 0 failed，OKF 127/127。telemetry 与 .codebuddy/memory 按约定未提交。

### 2026-11-29 22:52 #jkom

2026-11-29 完成借鉴项目增量复检，报告写入 docs/借鉴项目增量复检-2026-11.md（未提交）。结论：推荐依次考虑 query_wiki 无损分页、MCP 调用元数据遥测、生成内容页内退化/异常膨胀检查；条件保留源码读取内容新鲜度、分享前本机路径脱敏、LLM UsageLedger、技能调用遥测、扫描预算。TeamAI 技能 stub、llm_wiki 续跑、OpenViking 队列、Graphiti/semantica 服务端机制均判定已有等价物或架构不同。本次只调研，不实现、不提交。

### 2026-11-30 07:32 #wpwx

用户批准《借鉴项目增量复检-2026-11》落地裁决：本轮仅实施三项推荐候选——query_wiki 无损分页、MCP 工具调用元数据遥测、页内退化质量检查；源码新鲜度、路径脱敏、成本台账、技能遥测、扫描预算五项继续按触发条件搁置。实施顺序为分页→遥测→退化检查，三个独立可回退切片，均先补测试。分页采用轻量 opaque cursor，cursor_stale 时 fail-open 返回首页；先统一候选过滤链并引入 (score desc, file asc) 稳定排序，再实现 cursor，golden retrieval baseline 变更纳入验收。工具遥测使用独立 tool_calls.jsonl，仅记录 tool、mode、outcome、duration、error_type 等封闭枚举元数据，不落参数、响应、代码或用户正文，已核查不会污染 aggregate_usage replay。退化检查第一版只做 lint warning 与 write-time advisory，不阻止写入；阈值不照搬 WeKnora，需先基于现有语料测误报。当前进入契约细节确认阶段，尚未授权写代码、提交或推送。

### 2026-11-30 07:35 #xbli

用户以“按推荐/继续”接受第二轮实施契约。分页：采用 keyset cursor，base64 JSON 含 v、fp、last_score、last_file；fp=index built_at+规范化查询/过滤参数指纹；cursor_stale 时 fail-open 返回首页；total_matched 在完整候选≤5000 时精确，否则 lower_bound 且 truncated=true；max_results 仍默认10/上限20，仅默认 query/search 路径适用，overview/by_file 不扩契约；golden baseline 可重生成，但必须先证明候选成员不变、只是同分排序确定化。遥测：per-user 独立 tool_calls.jsonl，仅 ts/user/t=tool_call/tool/mode/outcome/duration_ms/error_type 封闭枚举，不落参数、响应、代码、路径正文或用户文本；wiki_stats 默认增加轻量汇总，fail-open。退化检查：新增 page_degeneration，默认 warning、schema 可配置，不阻止写入；剥离 frontmatter/code/table/headings，检测 normalized paragraph/long sentence/short line 自重复，异常膨胀仅在有来源材料长度时启用；先在现有 wiki/notes 跑误报基线。write-time 复用 _depth_warnings/advisory。设计裁决追加到原报告，暂不新建 ADR。下一步需用户明确授权后才能开始编码；本轮仍未实施。

### 2026-11-30 08:29 #0f1a

用户明确回复“开始实施”，授权范围按 Q18 推荐执行：本轮仅实施第 1 个 query_wiki 分页切片，包括稳定排序、过滤链前移、keyset cursor、total_matched/has_more 语义、cursor_stale fail-open、相关测试、本地验证、golden baseline 成员不变证明与重生成、在 docs/借鉴项目增量复检-2026-11.md 追加落地状态。暂不实施 MCP 工具遥测和页内退化 lint，不提交、不推送。4 篇蒸馏草稿笔记仍保持 draft，未获逐篇确认。

### 2026-11-30 09:09 #ka3n

切片1（query_wiki 无损分页）已实施完成、本地验证通过、未提交未推送。契约：base64url 游标 {v,fp,g,s,f}；全序 (group asc, score desc, file asc)；过滤链前移到截断前 → total_matched 精确，超 _MAX_PAGED_CANDIDATES=5000 退化为下界(total_exact=false,truncated=true)；fp 含索引 built_at+归一化查询/过滤参数但**不含 max_results**（翻页可改页大小）；索引重建/查询形状变化 → cursor_stale=true 回第一页；非法游标返回 error；仅默认检索路径分页。改动：note_query.py(游标/候选过滤器/_RelatedLoader/响应字段+legacy 兜底分页)、wiki_search.py(page_mode/hydrate_candidates/search_index_fingerprint/稳定排序)、cache.py(AnalysisCache.search page_mode+hop group=1+批量 title/source)、registry.py(query_wiki schema 加 cursor，外科式插入，文件有并行会话脏改动)、新增 tests/test_query_pagination.py(11 用例)。验证：分页 11/11、相关 36 项通过；大范围回归 1963 通过/3 失败(test_latest_compat httpx Invalid port，与检索无关)；golden no drift；okf 122 通过/4 失败(既有 ingest/lint 断言)；ruff 全过、mypy 仅剩 6 条与 baseline 同类存量；MCP dispatch 端到端实测 5 篇 3 页无损翻完。报告已追加第九节落地裁决与实施状态。下一步：切片2(遥测)、切片3(页内退化检查)已设计但未授权；提交需单独授权。

### 2026-11-30 10:09 #y08q

切片2（MCP 调用遥测）已实施完成、验证通过、未提交未推送；用户已明确确认此前 5 篇草稿笔记全部转 stable（分页那篇带 test_ref 为 strong，其余 4 篇 plain confirm 为 weak）。切片2契约：每用户独立 `<uid>.tool_calls.jsonl`（沿用 telemetry/telemetry-local 目录模式），append-only；字段 ts,user,t=tool_call,tool,mode,outcome,duration_ms，非成功加 error_type；outcome∈success|timeout|error，error_type∈timeout|validation|handler_error|unknown；工具名白名单≤64，mode 仅 overview/directory/detail/check/by_file，其它折叠 other；绝不记录原始参数/响应/查询/代码/错误消息/用户文本。关键决策：不能并入文档事件流文件，因为 record_hit 会整文件 read-modify-write，高频遥测混入会拖垮命中路径；aggregate_usage 因 tool_call 无 doc 天然忽略。registry.dispatch 成功/_ToolTimeout/通用异常各记一次，未知工具/非法模式/参数型异常归 validation，其余 handler_error；写器与调用方双层 fail-open；输出目录只从显式 output_dir 或布局感知 repo_path 推导，归属不明跳过。wiki_stats 在空/正常两条路径都带 tool_calls 汇总（按工具、错误/超时、error_type、duration 总计/p50/p95），零事件不带段。验证：新增 15 用例全过；全量 1978 通过/3 失败/2 跳过（3 个失败仍为既有 test_latest_compat httpx Invalid port，与本次无关）；分页+遥测 26 项复测通过；golden no drift；okf 122 通过/4 失败（既有 ingest/lint 断言）；ruff 全过；mypy 4 条均有 baseline 同因存量。报告第九节已追加切片2实施状态；另产出一篇遥测设计决策草稿，待用户确认。下一步：切片3（页内退化检查）已设计但未授权；提交/推送需单独授权。

### 2026-11-30 10:33 #j52s

切片3（页内退化检查）已实施完成、验证通过、未提交未推送。新增 codewiki/src/page_degeneration.py 与 tests/test_page_degeneration.py(17 用例)；lint_wiki 注册 page_degeneration，扫描 wiki/ 与 schema module 目录，跳过系统文件/非审计目录；doc_writer 在 write/edit/undo 复用 depth_warnings 返回非阻断告警；registry 的 write/edit schema 增加 source_char_count(minimum 1)，中英文模板与 schema_generator 默认配置同步。算法：保留行号屏蔽 frontmatter/围栏/表格/标题，NFKC+casefold+仅字母数字归一化；重复段落≥200字符且≥5%，长句≥200且≥10%，短行忽略前8次后≥200且≥20%，无标点循环按64字符块第三次起计且≥512/占行>50%；异常增长仅已知正源长度时判定(>16000且>4x)。验证：专属17/17、相关78、team_layout 14/14；全量1995通过/3失败/2跳过，失败仍为既有 test_latest_compat httpx Invalid port；golden no drift；OKF 122通过/4既有失败；ruff/format/diff check通过；mypy 17条均有baseline同因存量；当前Wiki扫描0误报；MCP dispatch端到端确认lint检出repeated_paragraph且write返回abnormal_growth仍created。报告第九节已追加切片3实施状态。另产出页内退化设计决策草稿1篇，待用户逐篇确认；补蒸馏积压仍为2(子代理无MCP未执行)。三个切片均已完成；提交/推送需单独授权。

### 2026-11-30 11:01 #9dqv

本会话三切片 code-review 已完成（HEAD=6e9ada9，仅审本会话 hunk，未提交）。Standards：2 硬违规（新增英文注释/docstring/schema 描述违反中文闸门；capability-matrix lint 清单仍写27项而registry已30项）+3 判断项（note_query BM25/fallback 分页逻辑重复；page_degeneration 三类重复告警构造重复；_depth_warnings/depth_warnings 命名过窄）。Spec：游标解码未校验 fp/g；指纹仅 canonical JSON 而未做参数值归一化（语义需澄清）；hop 先按未加权分数排序再乘 authority/heat，破坏全序；hop 种子 direct[:max_results] 使改页大小改变候选集但不触发 stale；dispatch 在序列化前记 success 且不识别 handler JSON error，非法cursor被记成功、序列化失败可能双写；loop检测先删标点，带标点重复长行也会命中“无标点循环”。无 scope creep。下一步：等待用户决定是否修复及修复范围；未授权前不改代码、不提交/推送。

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
