# 事实台账

> 版本口径：REA 6.5.0；Qoder CN 0.5.18 / build 0.5.18；Knowledge Center 0.1.1；qoder-context runtime `1.0.109.4bd74a1a`。分析日期 2026-11-29。strength 只有 `measured`、`read-code`、`author-claim`、`inferred` 四种。正文不写源码行号，行号只留在本台账。

## E01

- claim: 本次使用的 REA 是 npm 包 `rea-agents` 6.5.0，许可证为 MIT。
- source: `file:/Users/kirito/.npm-global/lib/node_modules/rea-agents/package.json:1-46`；`command: REA_BIN="$(npm prefix -g)/bin/rea"; "$REA_BIN" --version (exit 0)`
- observed: `package.json` 中 `version` 为 `6.5.0`、`license` 为 `MIT`；终端输出 `REA 6.5.0`。
- strength: measured

## E02

- claim: 官方将 REA 定位为通过一个 CLI 和 MCP Server 连接 Agent 与逆向分析工具的产品。
- source: `url: https://github.com/morluto/rea`
- observed: README 写有 “One MCP for reverse engineering across binaries, applications, and runtime behavior”，并说明 CLI 使用相同工作流。
- strength: author-claim

## E03

- claim: 官方声称分析在本地执行，目标应用不会由 REA 上传；模型供应商仍有自己的数据政策。
- source: `file:/Users/kirito/.npm-global/lib/node_modules/rea-agents/README.md:59-65,251-290`
- observed: README 写有 “Analysis runs locally”；FAQ 写有 “REA analyzes targets locally. Your agent receives the tool results, and its model provider has its own data policy.”
- strength: author-claim

## E04

- claim: REA 支持原生二进制、JavaScript/Electron、.NET、网站、APK、固件与运行时行为等多类目标；原生深度分析可接 Hopper、Ghidra、IDA 或 Kuna，静态 JavaScript 分析不需要原生引擎。
- source: `file:/Users/kirito/.npm-global/lib/node_modules/rea-agents/README.md:164-202`
- observed: 支持目标表列出 Native binaries、JavaScript / Electron、Websites、.NET assemblies、Android APKs、Firmware、Process behavior 等；正文说明静态 JavaScript 与 .NET 检查不需要原生分析引擎。
- strength: author-claim

## E05

- claim: REA Evidence 是严格结构化的记录，核心字段包括 subject、provider、operation、parameters、raw_result、normalized_result、confidence、authority、limitations、locations 与 evidence_links。
- source: `file:/Users/kirito/.npm-global/lib/node_modules/rea-agents/dist/mcp/nativeValueTrace-DR9UE62L.js:961-1104`
- observed: `evidenceBaseSchema` 使用严格字段定义；`confidence` 枚举为 `observed|derived|inferred`；`authority` 枚举为 `shipped-artifact|controlled-replay|historical-reference|external-service|analyst-inference`。
- strength: read-code

## E06

- claim: Evidence ID 由规范化语义投影的 canonical digest 计算，语义投影不包含本地路径与显示名称。
- source: `file:/Users/kirito/.npm-global/lib/node_modules/rea-agents/dist/mcp/nativeValueTrace-DR9UE62L.js:1125-1146`
- observed: `semanticProjection` 只保留 subject 的 digest、format、architecture，以及 provider、profile、operation、parameters、结果、置信度、authority、environment、limitations、coverage、locations、links；`computeEvidenceId` 返回 `ev_${digest}`。
- strength: read-code

## E07

- claim: REA 的 MCP stdio 默认接收缓冲为 10 MiB；响应预算可用 `REA_MCP_MAX_RESPONSE_BYTES` 调整，但不得低于该下限。
- source: `file:/Users/kirito/.npm-global/lib/node_modules/rea-agents/dist/config/mcpResponseBudget.js:1-29`
- observed: `MINIMUM_RESPONSE_BYTES = 10 * 1024 * 1024`；schema 要求安全整数且不小于该值。
- strength: read-code

## E08

- claim: REA 工作流要求 summary-first、复用 retained parent evidence，并在 transport 超限时改用 `inspect_analysis_view` 或导出完整 Evidence，而不是重复执行同一分析。
- source: `file:/Users/kirito/.npm-global/lib/node_modules/rea-agents/skills/reverse-engineer-anything/SKILL.md:237-280`
- observed: 技能要求大目标先 `detail: "summary"`，用 `parent_evidence_id` 查看局部；`resource_constraint` 且 `details.resource: "transport"` 时按同会话 Evidence 读取视图；明确要求区分 observations、inferences、unknowns。
- strength: read-code

## E09

- claim: 目标版本锚为 Qoder CN 0.5.18，Knowledge Center 0.1.1，qoder-context runtime `1.0.109.4bd74a1a`；`app.asar` SHA-256 为 `d0a4794b…f9eb`。
- source: `command: REA_BIN="$(npm prefix -g)/bin/rea"; printf "REA "; "$REA_BIN" --version; printf "Qoder CN "; plutil -extract CFBundleShortVersionString raw "/Applications/Qoder CN.app/Contents/Info.plist"; printf "app.asar "; shasum -a 256 "/Applications/Qoder CN.app/Contents/Resources/app.asar" | cut -d" " -f1 (exit 0)`；`file:/Users/kirito/.qoder-cn/plugins/cache/qoderapp-bundler/qoder-context/1.0.109.4bd74a1a/runtime/runtime-manifest.json:1-20`；`file:/Applications/Qoder CN.app/Contents/Resources/extensions/qoder.knowledge.center/.qoder-app-plugin/plugin.json:1-20`
- observed: 终端输出 `REA 6.5.0`、`Qoder CN 0.5.18` 与完整 ASAR 哈希；manifest 记录 runtime `1.0.109.4bd74a1a`；扩展 manifest 记录 `0.1.1`。
- strength: measured

## E10

- claim: 对 `app.asar` 的 artifact inventory 得到 5897 个节点、7025 个 occurrence、7000 条边，并识别出 17 个 integrity contradiction。
- source: `file:/Users/kirito/repos/CodeWiki-Plus/work/qoder-cn-repowiki-analysis/report.md:50-65`；`file:/Users/kirito/.qoder-cn/projects/-Users-kirito-repos-CodeWiki-Plus/3c9359d0-e2e3-8d65-aa6f-56588796f580.jsonl:196`
- observed: REA summary 中 `node_count: 5897`、`occurrence_count: 7025`、`edge_count: 7000`、`integrity_contradictions: 17`；inventory Evidence ID 为 `ev_6239521daa87125d374a78557d261cbc2b649e378cc996a764e8e934f40e6798`。
- strength: measured

## E11

- claim: 对 Knowledge Center 扩展的 JavaScript 图分析显式选择了 `dist/node/main.cjs` 与 `dist/browser/view.cjs`；统计为 2 个 parsed JavaScript 文件、397 个模块、704475 个 AST 节点、1386 个 findings，6 个 inventoried 文件未纳入分析。
- source: `file:/Users/kirito/repos/CodeWiki-Plus/work/qoder-cn-repowiki-analysis/report.md:50-65`；`file:/Users/kirito/.qoder-cn/projects/-Users-kirito-repos-CodeWiki-Plus/3c9359d0-e2e3-8d65-aa6f-56588796f580.jsonl:237`
- observed: summary 的 `source_selection.requested_paths` 为两个 bundle；`statistics.parsed_javascript_files: 2`、`modules: 397`、`visited_ast_nodes: 704475`、`findings: 1386`；`unselected_files: 6`。Evidence ID 为 `ev_160f082a1b7404bd9a2363e0d530e7b2aae0e4260374ec77d138dcfab55c8a6f`。
- strength: measured

## E12

- claim: JavaScript 图明确报告 partial coverage，语义图保留 124186 个 unknowns，静态关系不能证明运行时执行。
- source: `file:/Users/kirito/.qoder-cn/projects/-Users-kirito-repos-CodeWiki-Plus/3c9359d0-e2e3-8d65-aa6f-56588796f580.jsonl:237`
- observed: `coverage.application.status: partial`、`coverage.semantic.status: partial`、`semantic_unknowns: 124186`；limitations 写明静态路径在动态或混淆表达下可能未解析，静态关系不声称运行时执行。
- strength: measured

## E13

- claim: `trace_application_feature` 完成分析后，完整 MCP 响应超过 stdio 预算，返回 `resource_constraint`；错误明确说分析结果没有截断，并保留 Evidence ID。
- source: `file:/Users/kirito/.qoder-cn/projects/-Users-kirito-repos-CodeWiki-Plus/3c9359d0-e2e3-8d65-aa6f-56588796f580.jsonl:245`
- observed: `code: resource_constraint`、`operation: trace_application_feature`、`resource: transport`、`default_receive_buffer_bytes: 10485760`、`result_budget_bytes: 10484736`、`response_bytes_at_least: 10495169`；message 为 “The operation completed, but its complete MCP response exceeds the stdio response budget. The analysis result was not truncated.”；Evidence ID 为 `ev_7af8df144881c3b93047b58941782e747ce606583e4331b9f51a8fcc627781b2`。
- strength: measured

## E14

- claim: RepoWiki 的真正生成 worker 不在 Knowledge Center 扩展目录内，而在 qoder-context runtime；扩展 Node 宿主通过 daemon RPC 创建 `knowledge-background-worker.mjs`。
- source: `file:/Users/kirito/repos/CodeWiki-Plus/work/qoder-cn-repowiki-analysis/report.md:77-106`；`file:/Users/kirito/.qoder-cn/plugins/cache/qoderapp-bundler/qoder-context/1.0.109.4bd74a1a/runtime/qoder-search.bundle.mjs:4551`
- observed: 报告核对到 Browser View → 扩展 Node Host / in-process MCP → qoder-context daemon → knowledge worker → Wiki/Cards SQLite 的链路；仅分析扩展内置 qoder-qmind bundle 会漏掉 staging/publish。
- strength: read-code

## E15

- claim: 17 个 integrity contradiction 主要涉及 unpacked 原生二进制与 ASAR 声明哈希不一致；record-and-continue 后相关字节保留 observed-untrusted 标记。
- source: `file:/Users/kirito/repos/CodeWiki-Plus/work/qoder-cn-repowiki-analysis/report.md:50-72`
- observed: 报告记录 `inspect_artifact` 的 contradiction 数量为 17，并明确不能把整个应用包宣称为完整性全部通过。
- strength: measured

## E16

- claim: 尚未有证据证明 REA 得到了 Qoder 的完整原始源码，也不能据此承诺产品级 1:1 复刻。
- source: `file:/Users/kirito/repos/CodeWiki-Plus/work/qoder-cn-repowiki-analysis/report.md:67-73`；`file:/Users/kirito/.npm-global/lib/node_modules/rea-agents/README.md:659-665`
- observed: 报告限定为静态源码确认，未运行目标生成流程；官方说明原生分析返回 pseudocode/assembly，JavaScript/Electron 返回模块与关系。
- strength: inferred

## E17

- claim: 本次分析没有修改 Qoder CN，没有执行其生成器，没有读取账号、真实 Wiki 内容或私有接口响应。
- source: `file:/Users/kirito/repos/CodeWiki-Plus/work/qoder-cn-repowiki-analysis/report.md:67-73`
- observed: 报告限制写明未读取账号、已登录数据、真实 Wiki 内容或私有接口响应；未修改目标应用。
- strength: measured

## E18

- claim: RepoWiki 是两个独立知识域：Wiki 与知识卡分别使用 `wiki/wiki.v1.db` 与 `cards/cards.v1.db`，partition 按 branch + locale。
- source: `file:/Applications/Qoder CN.app/Contents/Resources/extensions/qoder.knowledge.center/dist/node/main.cjs:77403-77610`
- observed: SQLite schema 与路径定义包含两个数据库；partition 唯一键包含 branch 与 locale。
- strength: read-code

## E19

- claim: 生成从 published 快照复制出独立 staging 快照，写 checkpoint，发布前校验 manifest，再在同一 `BEGIN IMMEDIATE` 事务切换 published 指针与 baseline。
- source: `file:/Applications/Qoder CN.app/Contents/Resources/extensions/qoder.knowledge.center/dist/node/main.cjs:79040-79832`
- observed: `this.db.exec("BEGIN IMMEDIATE")`；代码包含 full/incremental staging、required checkpoint、domain manifest 校验、published 指针与 baseline 更新、旧快照清理。
- strength: read-code

## E20

- claim: RepoWiki 的运行所有权由 lease、runId、snapshotId 与 baseline CAS 共同约束，不是单个 busy 布尔值。
- source: `file:/Applications/Qoder CN.app/Contents/Resources/extensions/qoder.knowledge.center/dist/node/main.cjs:79040-79469`
- observed: `acquireLease`、`renewLease`、`releaseLease`、`assertLease`；继续写与发布要同时匹配 leaseId/runId/snapshotId；fork published 校验源快照与 baseline commit。
- strength: read-code

## E21

- claim: baseline 四元组为 commit、generatorVersion、behaviorHash、runId；默认 lease TTL 120 秒、心跳 30 秒、`resumeInterruptedRuns=true`。
- source: `file:/Users/kirito/repos/CodeWiki-Plus/work/qoder-cn-repowiki-analysis/report.md:120-132,305-311`；`file:/Users/kirito/.qoder-cn/plugins/cache/qoderapp-bundler/qoder-context/1.0.109.4bd74a1a/runtime/qoder-search.bundle.mjs:596`
- observed: runtime 默认值包含 `maxChangedCommits=100`、`maxChangedFiles=1000`、`resumeInterruptedRuns=true`、lease TTL 120、heartbeat 30；报告核对 baseline 四元组。
- strength: read-code

## E22

- claim: 增量更新有硬门槛：默认每域最多 100 commits / 1000 files；超限时 update 拒绝、sync 回退 full。变更计划冻结 targetCommit，避免重启后追逐新 HEAD。
- source: `file:/Users/kirito/repos/CodeWiki-Plus/work/qoder-cn-repowiki-analysis/report.md:134-146`；`file:/Users/kirito/.qoder-cn/plugins/cache/qoderapp-bundler/qoder-context/1.0.109.4bd74a1a/runtime/qoder-search.bundle.mjs:596,2209-2236,2404`
- observed: runtime 使用 `rev-list --left-right` 统计 ahead+behind，使用 `diff --name-only -z -M` 检查文件；超限分支要求 regenerate/full；失败或中断的 incremental 使用冻结计划里的 targetCommit。
- strength: read-code

## E23

- claim: Wiki 编辑要求 explanation 与 READ BEFORE WRITE，执行 copy-on-write 后原子切换 published 并写审计；baseline 更新不等于永久锁定。
- source: `file:/Applications/Qoder CN.app/Contents/Resources/extensions/qoder.knowledge.center/dist/node/main.cjs:80503-80551,88858-88974`
- observed: edit 路径复制 published 到新 snapshot、修改、切换 published、删除旧快照、写 `wiki_page_audit`；`finalizeEditedBaseline` 校验 lease、branch 与 snapshot；reset baseline 不触发生成。
- strength: read-code

## E24

- claim: 消费侧有明确预算：ListWiki limit 1–50；ReadWiki maxLines 1–300、字符预算 12000；目录流每批最多 256 items / 64 KiB，总量最多 32 MiB / 100k items；默认并发 4、等待队列 32。
- source: `file:/Applications/Qoder CN.app/Contents/Resources/extensions/qoder.knowledge.center/dist/node/main.cjs:76101-76473,83191-83424`
- observed: 代码包含 items/bytes 上限、`withWikiDeadline`、AbortSignal、`repoWikiBusy`、ListWiki/ReadWiki 的 continuation 与 truncated 字段。
- strength: read-code

## E25

- claim: `wiki_plan.yaml` 在下次生成开始时读取，不影响进行中的 run；支持 repowiki 全局模板、notes、documents 白名单与逐页 goal/hints/template，以及 knowledgecard notes。
- source: `file:/Applications/Qoder CN.app/Contents/Resources/extensions/qoder.knowledge.center/cli/qoder-repowiki/skills/knowledge-plan/SKILL.md:6-81`；`file:/Users/kirito/.qoder-cn/plugins/cache/qoderapp-bundler/qoder-context/1.0.109.4bd74a1a/runtime/knowledge-background-worker.mjs:2332,4323-4338`
- observed: skill schema 写明 `version: 1`、`repowiki.template|notes|documents`、`knowledgecard.notes`；worker 在 `hasAuthorPages` 为真时调用 `buildCatalogue(authorPages)`。
- strength: read-code

## E26

- claim: `scope.include/exclude` 当前会被解析但忽略，只记 warning；不能把它当作已实现的文件范围裁剪。
- source: `file:/Applications/Qoder CN.app/Contents/Resources/extensions/qoder.knowledge.center/cli/qoder-repowiki/skills/knowledge-plan/SKILL.md:53-56,76-81`
- observed: skill 明确写“文件范围过滤当前被解析后忽略（记一条 warning）”并反复要求不要写看似生效的 scope 块。
- strength: read-code

## E27

- claim: RepoWiki 没有公开的详细/简洁档位；默认 Wiki prompt 要求 comprehensive、great detail、as detailed and complete as possible，主要控制面是 documents、goal/hints、template、preset 与执行预算。
- source: `file:/Users/kirito/repos/CodeWiki-Plus/work/qoder-cn-repowiki-analysis/report.md:188-196`；`file:/Users/kirito/.qoder-cn/plugins/cache/qoderapp-bundler/qoder-context/1.0.109.4bd74a1a/runtime/knowledge-background-worker.mjs:2494,2810,2891,3186,3915,4323-4385`
- observed: worker prompt 包含 “comprehensive”“great detail”“as detailed and complete as possible”；`documents` 非空时确定性构造 catalogue；AuthorTemplate 覆盖默认 TOC。
- strength: read-code

## E28

- claim: 知识卡通过自动注入 Project knowledge overview 与 `SearchKnowledge` 按需获取喂给 Agent；Wiki 通过 `@knowledge` 的 sourceRef，再用 `ListWiki/ReadWiki` 显式消费。
- source: `file:/Users/kirito/repos/CodeWiki-Plus/work/qoder-cn-repowiki-analysis/report.md:164-186`；`file:/Applications/Qoder CN.app/Contents/Resources/extensions/qoder.knowledge.center/dist/node/main.cjs:83191-83424`
- observed: `ReadWiki` 描述要求先读再引用，目录标题不是证据；ListWiki/ReadWiki 返回有界 excerpt 与 continuation；知识卡概览默认预算约 6000 字符。
- strength: read-code

## E29

- claim: CodeWiki-Plus 以 Markdown/JSON/manifest 文件为事实源，SQLite/JSON 是派生索引；生成由 IDE Agent 自身模型驱动，不要求额外 LLM API Key。
- source: `file:/Users/kirito/repos/CodeWiki-Plus/work/qoder-cn-repowiki-analysis/report.md:202-224`；`file:/Users/kirito/repos/CodeWiki-Plus/codewiki/mcp/tools/wiki_search.py:577-668`；`file:/Users/kirito/repos/CodeWiki-Plus/README.md:1-120`
- observed: 报告逐项对照事实源与输出位置；检索 seam 优先 SQLite，失败回退 JSON；README 说明使用 IDE 当前模型。
- strength: read-code

## E30

- claim: CodeWiki-Plus 的检索优势是 BM25、authority/usage 加权、scope/type_filter、wikilink 多跳、渐进阅读与 `est_tokens`。
- source: `file:/Users/kirito/repos/CodeWiki-Plus/codewiki/mcp/tools/wiki_search.py:559-637`；`file:/Users/kirito/repos/CodeWiki-Plus/codewiki/mcp/cache.py:1361-1380,1486-1553`
- observed: `search()` 支持 scope/type_filter/hop/authority/usage；每个结果可带 `est_tokens = ceil(len(full_text)/chars_per_token)`；BM25 后乘 authority 与 usage 权重，再做图谱扩展。
- strength: read-code

## E31

- claim: CodeWiki-Plus 已有草稿确认闸门、任务记忆与对话蒸馏；这些不应被 RepoWiki 的“编辑即发布”取代。
- source: `file:/Users/kirito/repos/CodeWiki-Plus/codewiki/mcp/tools/note_ingest.py:261-295`；`file:/Users/kirito/repos/CodeWiki-Plus/codewiki/mcp/tools/note_lifecycle.py:1-160`；`file:/Users/kirito/repos/CodeWiki-Plus/codewiki/mcp/tools/task_manager.py:1-60,450-500`
- observed: `ingest_note` 默认 `status: draft`；`confirm_note/reject_note` 管理生命周期；任务记忆直写，不需要确认，与笔记确认闸门分离。
- strength: read-code

## E32

- claim: CodeWiki-Plus 当前增量分析会先删除共享 cache 中变更文件的旧组件与路由，job 锁是进程内 `RLock`；尚无 `generation_plan` 或 `wiki_plan` 实现。
- source: `file:/Users/kirito/repos/CodeWiki-Plus/codewiki/mcp/tools/analysis.py:225-266`；`file:/Users/kirito/repos/CodeWiki-Plus/codewiki/mcp/tools/job_state.py:49-59`；`file:/Users/kirito/repos/CodeWiki-Plus/codewiki/templates/schema.yaml:1-255`
- observed: `remove_by_file` 与 `remove_routes_by_file` 在解析前执行；`_LOCK = threading.RLock()`；schema 含 doc_types/required_sections/dimensions/update_policy/page_types/extraction_granularity，但无 generation_plan。
- strength: read-code

## E33

- claim: 基于静态对照，推测 CodeWiki-Plus 可借鉴 RepoWiki 的事务边界，但应保留 Markdown 事实源、现有 schema/page_router、检索与确认闸门；优先顺序是资源预算 → staging + manifest + 原子 current → lease + baseline CAS，再条件加入 generation plan。
- source: `file:/Users/kirito/repos/CodeWiki-Plus/work/qoder-cn-repowiki-analysis/report.md:243-361,418-426`
- observed: 报告给出 P0–P3 方案，并明确不借鉴 SQLite-only、云端 Credits、默认自动更新/导出、以编辑发布替代 draft/confirm。
- strength: inferred

## E34

- claim: 从操作记录推测，文章中的 RepoWiki 机制结论来自 REA Evidence 与随后的定向源码核对，不是 REA 单次工具调用直接给出的完整答案。
- source: `file:/Users/kirito/repos/CodeWiki-Plus/work/qoder-cn-repowiki-analysis/report.md:50-73,77-198`
- observed: 流程依次使用 artifact inventory、inspect_artifact、JavaScript graph、feature trace，再补充 runtime 静态读取与函数级核对；trace 超限后改用源码精确定位。
- strength: inferred

## E35

- claim: RepoWiki 宿主默认配置为 `language=zh`、`citation=true`，`autoUpdate=false`、`autoExport=false`；自动更新与自动导出不是默认产品行为。
- source: `file:/Applications/Qoder CN.app/Contents/Resources/extensions/qoder.knowledge.center/dist/node/main.cjs:82781-82806`；`file:/Users/kirito/repos/CodeWiki-Plus/work/qoder-cn-repowiki-analysis/report.md:104`
- observed: `DEFAULT_REPO_WIKI_CONFIG` 中 `autoUpdate` 与 `autoExport` 均为 `false`；UI export 是显式动作。
- strength: read-code

## E36

- claim: RepoWiki 默认 Wiki 执行预算为 `session.maxOutputTokens=16000`、`pageMinBytes=250`、`catalogueMaxDepth=4`；这些是执行护栏，不是全局详细度档位。
- source: `file:/Users/kirito/.qoder-cn/plugins/cache/qoderapp-bundler/qoder-context/1.0.109.4bd74a1a/runtime/knowledge-background-worker.mjs:4323-4385`；`file:/Users/kirito/repos/CodeWiki-Plus/work/qoder-cn-repowiki-analysis/report.md:188-196`
- observed: 默认配置包含 `maxOutputTokens: 16e3`、`pageMinBytes: 250`、`catalogueMaxDepth: 4`；默认 prompt 同时要求 comprehensive 与 great detail。
- strength: read-code
