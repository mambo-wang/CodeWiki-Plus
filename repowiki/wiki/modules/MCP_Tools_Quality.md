---
metadata:
  code_fingerprint: sha256:dd0ef33d1fdd60695014ad7f9dcd0761d95ede69bc67e417432e803fc802f38b
  resource: codewiki/mcp/tools/
type: Module
title: MCP Tools Quality 知识质量、反馈与评审
description: 对知识库执行新鲜度、证据、采纳、结果反馈、聚合、doctrine、场景整合、代码评审、lint 和统计，把知识生命周期接入可观察的质量闭环。
tags: [mcp, quality, telemetry, adoption, freshness, doctrine, consolidation, review, lint, evidence, pagination]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z }
status: stable
stale_after: 2027-02-28
sources:
  - { id: adoption, resource: "repo://codewiki/mcp/tools/adoption.py", title: "检索采纳声明解析与去重" }
  - { id: telemetry, resource: "repo://codewiki/mcp/tools/telemetry.py", title: "共享与本地使用遥测及工具调用遥测" }
  - { id: freshness, resource: "repo://codewiki/mcp/tools/note_freshness.py", title: "类型感知新鲜度评估" }
  - { id: lifecycle, resource: "repo://codewiki/mcp/tools/note_lifecycle.py", title: "确认、拒绝与批量状态迁移" }
  - { id: consolidation, resource: "repo://codewiki/mcp/tools/note_consolidation.py", title: "已确认笔记到场景块的 Mode C 整合" }
  - { id: doctrine, resource: "repo://codewiki/mcp/tools/doctrine.py", title: "L3 doctrine 的 Mode C 刷新" }
  - { id: evidence, resource: "repo://codewiki/mcp/tools/evidence.py", title: "页面代码证据绑定与漂移" }
  - { id: review-changes, resource: "repo://codewiki/mcp/tools/review_changes.py", title: "变更评审上下文与报告校验" }
  - { id: review-checklist, resource: "repo://codewiki/mcp/tools/review_checklist.py", title: "多语言评审清单与排除项" }
  - { id: change-analysis, resource: "repo://codewiki/mcp/tools/change_analysis.py", title: "Git diff 解析与密钥/二进制排除" }
  - { id: wiki-lint, resource: "repo://codewiki/mcp/tools/wiki_lint.py", title: "检查注册表驱动的 Wiki 健康检查与评分" }
  - { id: wiki-stats, resource: "repo://codewiki/mcp/tools/wiki_stats.py", title: "语料统计与晋升候选" }
  - { id: wiki-search, resource: "repo://codewiki/mcp/tools/wiki_search.py", title: "检索分页水合与游标指纹" }
  - { id: wiki-index, resource: "repo://codewiki/mcp/tools/wiki_index.py", title: "索引物化与重建" }
  - { id: prompt-server, resource: "repo://codewiki/mcp/tools/prompt_server.py", title: "系统提示构建与工作流参数归一" }
  - { id: aggregation, resource: "repo://codewiki/mcp/tools/aggregation_state.py", title: "聚合阈值、计数器与提醒" }
  - { id: outcome, resource: "repo://codewiki/mcp/tools/outcome_report.py", title: "知识使用结果反馈" }
  - { id: issue-tracker, resource: "repo://codewiki/mcp/tools/issue_tracker.py", title: "页面质量 issue 跟踪" }
aliases: ["MCP_Tools_Quality"]
---

# MCP Tools Quality

本模块把“写过知识”推进到“知识是否新鲜、是否被采用、使用后是否成功、是否应聚合”。质量信号分为三类：确定性检查（日期、引用、链接、容量）、使用反馈（hit、adopted、outcome、tool_call）和需要 LLM 归纳的 Mode C 流程（scenario、doctrine、review report）。检查与提示不自动改内容，除显式状态迁移和 Mode C submit 外，大部分路径是 observe-only。

lint 检查采用注册表模式：`_LintContext` 承载一次调用内共享的只读输入与惰性缓存，`_CHECK_RUNNERS` 把检查名映射到统一签名 `runner(ctx) -> List[issue]` 的执行器，新增检查只需注册一行，`handle_lint_wiki` 分发逻辑零改动。

## Architecture Overview

```mermaid
flowchart TD
    Query[query_wiki hits] --> Telemetry[共享与本地 telemetry]
    Capture[assistant adoption declaration] --> Adopt[解析 去重 记录 adopted]
    Use[report_outcome] --> Telemetry
    ToolCall[MCP 工具调用] --> ToolTel[tool_call 事件流 独立文件]
    ToolTel --> Stats[冷门 晋升 置信度 outcome tool_calls 统计]
    Telemetry --> Stats
    Note[draft note] --> Confirm[confirm or reject]
    Confirm --> Stable[stable verified renewed]
    Confirm --> Counter[consolidation doctrine counters]
    Counter --> Hint{达到阈值且超过提醒间隔}
    Hint -->|是| Ask[返回 aggregation hint 询问用户]
    Ask --> Prepare[consolidate or refresh doctrine prepare]
    Prepare --> LLM[LLM 生成 report 或 doctrine]
    LLM --> Submit[确定性校验与提交]
    Submit --> Scene[L2 scenarios]
    Submit --> Doctrine[L3 doctrine]
    Scene --> Provenance[双向 source_notes consolidated_into]
    Pages[Wiki pages] --> Evidence[stamp evidence and drift]
    Pages --> Fresh[类型新鲜度]
    Pages --> LintCtx[_LintContext 惰性共享]
    LintCtx --> Registry[_CHECK_RUNNERS 30 项注册表]
    Registry --> Lint[结构 链接 引用 容量 冲突 lint]
    Git[git diff] --> Gate[secret binary noise oversized 闸门]
    Gate --> ReviewPrepare[review_changes prepare]
    Wiki --> ReviewPrepare
    ReviewPrepare --> ReviewLLM[LLM findings]
    ReviewLLM --> ReviewSubmit[校验并归档 review report]
    Search[search 分页] --> Hydrate[hydrate_candidates 按页水合]
    Search --> Fingerprint[游标指纹 索引代次失效]
    Injection[snippets and AGENTS module list] --> Budget[字符预算降级]
```

L1 是已确认笔记，L2 是 `wiki/scenarios/` 场景块，L3 是 `wiki/doctrine.md`。聚合只消费 confirmed/stable 知识；draft、deprecated、shadow 不直接进入这一晋升链。聚合提醒不是执行授权，达到阈值后仍需询问用户。

## Component Responsibilities

| 组件 | 直接职责 |
|---|---|
| `adoption.extract_adopted_docs` | 从 assistant turn 解析采纳声明、规范化路径并拒绝目录穿越 |
| `adoption.record_adoption_events` | 以 capture key 去重写入 adopted 事件 |
| `telemetry.record_hit` / `record_adopted` / `record_outcome` | 写共享/本地 JSONL，统一 sidecar lock |
| `telemetry.record_tool_call` / `tool_call_summary` | MCP 调用遥测：封闭枚举事件流与 p50/p95 汇总 |
| `telemetry.aggregate_usage` | 按 distinct capture key 折叠 adopted，汇总 hit/outcome |
| `note_freshness.evaluate_note_freshness` | 按 stale_after、类型窗口和近期检索延期判定新鲜度 |
| `note_lifecycle.handle_confirm_note` | 证据校验、stable 状态、verified 事件和续期 |
| `note_lifecycle.handle_batch_set_status` | 批量状态迁移、dry run、only_draft 和计数更新 |
| `aggregation_state.build_aggregation_hint` | 阈值跨越和提醒间隔控制，返回提示而非自动执行 |
| `note_consolidation.handle_consolidate_notes` | Mode C prepare/submit，场景容量与双向 provenance |
| `doctrine.handle_refresh_doctrine` | Mode C 刷新 L3，1200 字符默认上限与计数重置 |
| `evidence.handle_stamp_evidence` | 将 repo:// 区域绑定 content hash，幂等合并 sources |
| `evidence.collect_evidence_drift` | 返回 stale、missing、unresolvable 证据状态 |
| `injection_budget.apply_snippet_budget` | 超预算 snippet 降级为 description/score 指针 |
| `issue_tracker.handle_flag_issue` | 以稳定 FNV-1a id 跟踪页面质量问题 |
| `change_analysis.collect_git_changes` | 解析 git diff，排除密钥与二进制文件并记录原因 |
| `review_changes.handle_review_changes` | 采集 Git/规范/模块知识，应用评审闸门并校验评审报告 |
| `review_checklist.builtin_checklists` | 多语言清单与可选 exclusions（何时不应报告） |
| `wiki_lint._LintContext` | 检查执行上下文：共享输入与 anchor_map 惰性缓存 |
| `wiki_lint._CHECK_RUNNERS` | 检查名 → runner 注册表，30 项，新增检查零改动分发 |
| `wiki_lint.handle_lint_wiki` | 注册表分发、保序去重、严重度排序、健康分、受限修复与维护队列 |
| `wiki_lint._build_maintenance_queue` | ticket 03：按页聚合 issues 为 severity 排序的修复队列，附 fix_actions |
| `wiki_lint._FIX_ACTION_TEMPLATES` | ticket 03：每检查的静态修复建议模板，lint 保持只读 |
| `wiki_search.hydrate_candidates` | 把轻量页候选按页水合为完整结果条目 |
| `wiki_search.search_index_fingerprint` | 索引代次与查询参数指纹，旧游标强制失效 |
| `wiki_stats.handle_wiki_stats` | 汇总使用、新鲜度、置信度、outcome、tool_calls 与晋升候选 |
| `prompt_server._workflow_params` | 兼容嵌套与平铺两种调用风格的工作流参数归一 |
| `note_merge.merge_notes` | 纯函数预览或写入新 draft，不改源笔记 |
| `outcome_report.handle_report_outcome` | 将 success/failure 关联到同任务最近 adopted key |

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `handle_consolidate_notes` | 8 | 6 | 容量、校验、部分落盘、provenance 与计数重置 |
| `handle_lint_wiki` | 8 | 5 | 检查范围、注册表分发、unsupported claims、评分与受限修复 |
| `handle_review_changes` | 8 | 6 | 四轴证据、评审闸门、噪声过滤、报告 schema 与只读修复闸门 |
| `handle_refresh_doctrine` | 5 | 3 | Mode C、字符上限、draft strong 与计数重置 |
| `record_adoption_events` / `aggregate_usage` | 5 | 3 | assistant-only、路径安全与 distinct capture key |
| `handle_confirm_note` | 5 | 3 | 证据白名单、stable、verified 与续期 |
| `evaluate_note_freshness` | 4 | 3 | 日期优先级、60 天延期与无日期策略 |
| `handle_stamp_evidence` | 5 | 3 | 区域哈希、锁内合并与手工证据保护 |
| `handle_batch_set_status` | 4 | 3 | only_draft、dry_run、renew 与实际更新计数 |
| `handle_report_outcome` | 4 | 2 | 二值结果、文档存在性与任务谱系关联 |
| `record_tool_call` / `tool_call_summary` | 4 | 2 | 封闭枚举、独立事件流、fail-open 与隐私契约 |
| `collect_git_changes` | 4 | 3 | 密钥路径排除、二进制排除与排除原因记录 |
| `apply_snippet_budget` | 3 | 2 | 字符预算、降级标记与 token 估算 |
| `merge_notes` | 4 | 2 | 最少两源、默认追加、新 draft 与源不变 |
| `handle_wiki_stats` | 5 | 3 | 冷门、晋升、置信度、outcome 与 tool_calls 口径 |
| `handle_flag_issue` | 3 | 2 | 稳定 id、幂等 occurrence 与锁内 RMW |
| `hydrate_candidates` / `search_index_fingerprint` | 3 | 2 | 按页水合、候选谓词 fail-open 与游标指纹失效 |

## Adoption and Telemetry

采纳声明格式是 HTML 注释中的 JSON 路径列表：

```html
<!-- codewiki:referenced-docs: ["notes/pitfall-x.md", "wiki/modules/y.md"] -->
```

`extract_adopted_docs` 只扫描 assistant turns；JSON 损坏静默跳过；路径规范化后拒绝 `..`。返回去重排序路径，可选 existence filter。`looks_like_search_happened()` 用 `context_package`、`query_coverage`、`[unconfirmed]`、`matched_tokens` 判断是否可能发生过检索，避免无检索会话被误判为漏报。

`record_adoption_events` 写 per-user telemetry，同 capture key 在写侧去重；`aggregate_usage` 再按 distinct capture key 去重。所有 adoption 写入 best-effort，失败返回 0，不阻断 conversation capture。

遥测目录包括共享 `.meta/telemetry/<user>.jsonl` 与本地 `.meta/telemetry-local/`。文档事件有四类：

| 事件 | 写入方式 | 是否影响 usage heat |
|---|---|---|
| `hit` | user+doc+day 合并 | 是 |
| `adopted` | 追加，capture key 去重 | 通过 adopted 计数影响 |
| `by_file` | 独立管道 | 否 |
| `outcome` | 追加 success/failure | 不直接作为热度，仅统计 |

### Tool Call Telemetry（切片 2）

MCP 调用遥测使用独立事件文件 `<user>.tool_calls.jsonl`，与文档事件分离——`record_hit` 会整体读改写文档事件文件，把高频追加流混入其中会使每次命中重写时也重写工具调用历史。

`record_tool_call` 的隐私契约：只记录调用了哪个工具、已知 mode、成功/超时/错误、耗时和固定错误类别；绝不记录原始参数、响应、文件内容、查询文本或用户文本。自由文本参数值统一折叠为 `other`：

- `outcome` 只取 `success`/`timeout`/`error`；
- `error_type` 只取 `timeout`/`validation`/`handler_error`/`unknown`，仅非成功结果写入；
- `mode` 仅在命中 `_SAFE_MODES` 枚举（overview/directory/detail/check/by_file）时写入；
- 工具名经 `_sanitize_ident` 边界收敛：非法字符替换为 `_`、截断 64 字符、空值回退 `unknown`。

`tool_call_summary(output_dir, days=30)` 汇总所有用户的 tool_call 事件：按工具统计 calls/errors/timeouts/duration_ms_total，整体给出 p50/p95 耗时分位。目录缺失、文件不可读或单行损坏时返回空或部分摘要，绝不向调用方抛异常。`wiki_stats` 在有/无检索统计两条路径上都 best-effort 附带 `tool_calls` 段，零事件时不带该段。

默认 telemetry enabled；schema 损坏也默认开启。所有写路径使用同一 sidecar lock。`recent_outcome_failures()` 默认取最近 30 天、最多 5 条，供 consolidate/distill 作为 negative examples。

### Business Constraints

- 采纳声明只能来自 assistant turn，不能把用户引用当作模型采纳。 (confidence: 0.98)
  > Evidence: `extract_adopted_docs` 只扫描 assistant turns — 采纳衡量的是模型实际使用。
- 损坏的采纳声明不得阻断会话采集。 (confidence: 0.97)
  > Evidence: JSON 损坏静默跳过；record 失败返回 0 — telemetry 是旁路，不是主流程依赖。
- 同一 capture key 对同一文档只能计一次采纳。 (confidence: 0.98)
  > Evidence: 写侧调用 `adopted_docs_for_key`，聚合侧按 distinct capture key 计数 — 防止重复捕获放大热度。
- by_file 不得污染检索热度。 (confidence: 0.96)
  > Evidence: `by_file` 事件留在独立管道，`aggregate_usage` 只折叠 hit/adopted/outcome — 文件定位不是语义检索。
- 遥测失败必须 fail-open。 (confidence: 0.94)
  > Evidence: 所有写路径 best-effort，默认 enabled 且 schema 损坏也开启 — 可观测性不能阻断知识操作。
- 工具调用遥测不得记录自由文本参数。 (confidence: 0.97)
  > Evidence: mode 仅命中封闭枚举才写入，其余折叠为 `other`；错误类别同样封闭 — 遥测是元数据，不是内容抓取。
- tool_call 事件流必须与文档事件文件分离。 (confidence: 0.95)
  > Evidence: 独立 `.tool_calls.jsonl` 后缀 — 避免 `record_hit` 的读改写放大为工具历史重写。

## Freshness and Lifecycle

`evaluate_note_freshness` 的判定顺序固定：

1. 有 `stale_after` 时以该日期为准；
2. 否则用 `date + 类型窗口`；
3. 已过期但最近 60 天有检索则标 `deferred`，仍视为 fresh；
4. 无 `stale_after` 也无日期信号时视为 fresh。

fallback 默认窗口 90 天，retrieval defer 60 天。只有 schema 显式声明 `conventions.note_types` 时才从权威类型表派生 `by_type`，避免覆盖旧 schema 的 `freshness.by_type`。

`confirm_note` 写 `status: stable`、追加 verified 事件并按类型续期。evidence 仅接受 `test_ref`、`commit_ref`、`reviewed_by`；未知 key 拒绝；无证据为 weak，有证据为 strong。`reject_note` 写 `deprecated` 且 `confidence_level: shadow`。

`batch_set_status` 支持 stable/deprecated、all/wiki/notes 范围、`only_draft`、`dry_run` 和 `renew`。批量 promote 成功后按实际更新数递增 aggregation counters，而不是按请求条目数递增。

### Business Constraints

- 近期检索可以延期过期，但不能抹除原始 due date。 (confidence: 0.95)
  > Evidence: 新鲜度结果同时保留 `due_date` 与 `deferred` — 延期是使用信号，不是永久续期。
- 未知 evidence key 必须拒绝，不能自封 strong。 (confidence: 0.99)
  > Evidence: `_known = ("test_ref", "commit_ref", "reviewed_by")`，未知键拒绝 — `codewiki/mcp/tools/note_lifecycle.py:81-89`。
- 批量确认计数必须按实际更新数增加。 (confidence: 0.96)
  > Evidence: batch promote 成功后按实际更新数递增 counters — 跳过非 draft 条目不应推进聚合阈值。
- 无日期信号的旧笔记不能被误判为过期。 (confidence: 0.92)
  > Evidence: `stale_after` 与 date 均缺失时返回 fresh — 兼容历史资产，等待显式补日期。

## Aggregation and Mode C

`aggregation_state.py` 在 `.meta/aggregate_state.json` 保存两个确认计数器和提醒位置。默认 consolidation threshold 10、doctrine threshold 50、hint interval 5、max scenarios 20（`codewiki/mcp/tools/aggregation_state.py:28-31`）。

`build_aggregation_hint` 只有在 counter 达到 threshold 且距上次提醒至少 interval 时才返回 hint，并持久化 `last_hinted_counter`。hint 只建议运行 consolidate 或 refresh doctrine，必须询问用户，不自动执行。`mark_consolidated()` 与 `mark_doctrine_refreshed()` 在成功后分别清零。

### Scenario Consolidation

`handle_consolidate_notes` 是 Mode C：

- `prepare` 返回 pending confirmed notes、scenario index、capacity warning、近期 failure outcomes 和系统提示。
- `submit` 接受 `report.scenarios`，action 为 created/updated/merged/deleted。
- deleted 场景正文必须恰为 `[DELETED]`，submit 随后清理软删除文件。
- 场景必须是 `type: Scenario`，路径不得逃逸，`source_notes` 必须存在。
- 双向 provenance 写为 `scene.metadata.source_notes ↔ note.metadata.consolidated_into`。
- dispositions 只可提交 deferred/excluded；excluded 必须有 reason；absorbed 由 source_notes 推导。

任意 validation error 会使 counters 不重置，但此前已处理项可能已经落盘。因此 submit 不是全量事务，响应中的 processed/errors 才是实际结果。capacity red 时返回 `capacity_exceeded`，counters 同样不重置。

### Doctrine Refresh

`handle_refresh_doctrine` 同为 Mode C。输出 `wiki/doctrine.md`，默认硬上限 1200 字符（`codewiki/mcp/tools/doctrine.py:40`），schema 可配置但最小 200。prepare 返回当前 doctrine、scenario 列表与变更标记、统计和系统提示。系统提示要求 SOP、原则、决策逻辑、边界、反模式、Agent 规则六个维度，并应用五过滤器与五种增量策略。

submit 校验非空和字符上限，原子写入 OKF frontmatter。doctrine 固定 `status: draft`、`confidence_level: strong`，记录 `source_scenarios`。成功后重置 doctrine counter，并 best-effort 重建搜索索引。

### Business Constraints

- 达到聚合阈值只能产生提示，不能自动调用 LLM 或改知识。 (confidence: 0.98)
  > Evidence: `build_aggregation_hint` 只返回建议，docstring 明确“must ask the user” — 阈值不是执行授权。
- consolidate submit 必须按非事务实现理解。 (confidence: 0.97)
  > Evidence: validation error 时 counters 不重置，但此前处理项可能已落盘 — `codewiki/mcp/tools/note_consolidation.py:678` 附近的错误反馈明确处理数。
- 场景删除只能通过 `[DELETED]` 标记表达。 (confidence: 0.97)
  > Evidence: `_SOFT_DELETE_MARKER = "[DELETED]"`，deleted action 要求正文完全相等 — `codewiki/mcp/tools/note_consolidation.py:46,542`。
- doctrine 必须有字符硬上限。 (confidence: 0.98)
  > Evidence: `DEFAULT_DOCTRINE_MAX_CHARS = 1200` — L3 是压缩行为准则，不能膨胀成第二份全量 Wiki。
- doctrine 写入后仍为 draft，不能因 strong 自动视为 confirmed。 (confidence: 0.94)
  > Evidence: doctrine 写为 `status: draft`、`confidence_level: strong` — 生命周期与置信度是两个正交维度。

## Evidence, Budget, and Issue Tracking

`stamp_evidence` 将页面中的 `repo://` 代码区域以 content hash 绑定到 `sources`。中心化布局按 `entry.repo`、注册业务仓、`output_dir.parent` 顺序解析根目录。`collect_evidence_drift()` 返回：

| 状态 | 含义 |
|---|---|
| `stale` | 文件存在，但内容 hash 已变化 |
| `missing` | 引用的源码文件不存在 |
| `unresolvable` | 无法解析 repo 根或路径 |

无 `content_hash` 的旧条目跳过。证据只驱动 review，不自动改内容。`_merge_sources()` 在 `locked_rmw` 内按 id 幂等合并，hash 变化才更新。`append_evidence_block()` 仅在无 `sources:` 时外科式插入，避免自动 stamp 覆盖手工证据。

Injection budget 默认 `search_result_chars=1200`、`agents_md_module_lines=30`；0 表示关闭。snippet 累计超预算后降级为一行 description/score 指针并标 `degraded=True`。AGENTS.md 模块列表超限时按 telemetry hits 降序保留，其余折叠为指针。retrieval cost 默认 enabled，`chars_per_token=4`，`est_tokens=ceil(chars/4)` 仅作决策提示。

`issue_tracker` 使用 `.meta/issues.json`。issue id 是 `FNV-1a(issue_type::page_path)` 的 8 位 hex，重复 flag 幂等。支持 orphan_page、no_outlinks、missing_aliases、stale_source、broken_link、outdated_content、missing_section、low_coverage、custom；未知类型归 custom。整个 RMW 在 sidecar lock 内，重复 flag 保留原 description，新描述追加到 updates，occurrences 递增。

### Business Constraints

- 证据漂移只能触发复核，不能自动改写页面。 (confidence: 0.96)
  > Evidence: `collect_evidence_drift` 只返回状态，evidence 模块不生成替代内容 — 代码变化不必然意味着原结论错误。
- 自动证据注入不得覆盖已有手工 sources。 (confidence: 0.95)
  > Evidence: `append_evidence_block` 仅在无 `sources:` 时插入 — 保留人工 curation。
- 注入超预算时必须降级为指针，不能静默截断后半段。 (confidence: 0.96)
  > Evidence: snippet 超预算后返回一行 description/score 并标 `degraded=True` — 调用方可感知信息损失。
- 重复 issue flag 必须幂等。 (confidence: 0.97)
  > Evidence: id 由 issue_type 与 page_path 稳定哈希，重复时只追加 updates — `codewiki/mcp/tools/issue_tracker.py` 的 RMW 语义。

## Review Changes

`handle_review_changes` 采用四轴评审：spec、convention、module_knowledge、general，裁决顺序为 `spec > convention > module_knowledge > general`。

### 评审闸门（ADR-0016）

`_review_gate` 在 prepare 阶段应用评审专属排除（与 `collect_git_changes` 的 vendor 语义分离）：

- **noise**：`vendor/`、`node_modules/`、`dist/`、`build/`、`.venv/`、`third_party/` 等目录，以及 `.min.js`、`.lock`、`.snap`、`.pb.go`、`_pb2.py` 等生成物后缀；
- **oversized**：单文件 changed lines 超过 `_OVERSIZED_LINE_CAP=2000` 的 diff。

被排除文件不进入评审包，但以 `excluded` 列表 + `excluded_summary` 分类计数保留在响应中——排除是显式声明，不是静默丢弃。

`collect_git_changes` 侧另有安全闸门：`_is_secret_path` 纯路径字符串判断密钥文件（`.env` 家族、`.pem`/`.key` 后缀、`.ssh/` 目录、`id_rsa` 等精确名，`.env.example` 模板豁免），`_binary_paths_from_diff` 从 `Binary files ... differ` 行提取二进制路径。密钥与二进制文件带原因进入 `excluded`，绝不进入 `changes`/`untracked`，凭据内容不可能流入评审上下文。

### prepare 与 submit

`prepare` 收集 Git diff、带行号 changed sources、影响分析、规范与模块知识，写 workspace `review_context.json`。`since` 模式用 `git show HEAD:<path>` 读取版本内容，未提交模式读工作树。untracked 新文件附全文，因为不在分析图谱内；同一文件多来源块以 `setdefault` 聚合。

`submit` 校验 report：title、非空 findings，以及每项的 id、axis、severity、file、title、evidence、suggestion。`rule_ref` 文件不存在仅 warning。`_coverage_warnings` 读取上次 prepare 的 `review_context.json` 文件清单，对照 findings + skipped：每个 changed file 必须有 finding 或 skip reason，否则软 warning——防止评审只检查部分变更。

报告归档到 `<workspace>/review_reports/<timestamp>-<slug>.json`，不进入 query_wiki。

### 评审清单

`review_checklist` 内置通用 10 项和 Python 5 项；`LANG_BY_EXT` 支持多语言扩展名映射（scala、dart、zig、lean、vue 等），当前只有 Python 专属条目。条目可携带 `exclusions`（“何时不应报告”），缺失翻译时不注入。项目覆盖文件 `<output_dir>/review_checklist.yaml` 同 id 替换、未知 id 追加，损坏 YAML 回退内置。

### Business Constraints

- 评审报告是只读产物，未经用户同意不得自动修复。 (confidence: 0.99)
  > Evidence: `fix_gate` 明确“先向用户展示 findings 与修复方案，未经用户明确同意不得自动修复” — `codewiki/mcp/tools/review_changes.py:621`。
- 每个 changed file 必须被 finding 或 skip reason 覆盖。 (confidence: 0.95)
  > Evidence: `_coverage_warnings` 对未覆盖文件产生软 warning — 防止评审只检查部分变更。
- 密钥文件必须凭路径排除，不得读内容判断。 (confidence: 0.98)
  > Evidence: `_is_secret_path` 是纯路径字符串检查，密钥与二进制带原因进 excluded — 凭据内容不能流入评审上下文。
- 规范优先级必须高于模块惯例。 (confidence: 0.96)
  > Evidence: 裁决顺序固定为 spec > convention > module_knowledge > general — 局部经验不能覆盖明确规范。
- 大文件 diff 必须排除以控制上下文。 (confidence: 0.93)
  > Evidence: 单文件 >2000 changed lines 标 oversized 排除 — 避免生成文件或大规模重构挤爆评审预算。
- 评审排除必须显式记录原因，不能静默丢弃。 (confidence: 0.96)
  > Evidence: excluded 列表携带 path+reason，excluded_summary 分类计数 — 排除本身是可审计决策。

## Lint and Statistics

### 检查注册表

`_ALL_CHECKS` 共 30 项：stale_refs、undocumented、broken_links、cycles、coverage、orphan_pages、no_outlinks、missing_aliases、stale_sources、superseded_pages、overview_stale、unsupported_claims、repetitive_content、documentation_depth、page_degeneration、isolated_components、stale_notes、stale_evidence、note_clusters、okf_conformance、scenario_capacity、scenario_orphan、skill_sections、skill_lint、low_adoption、layout_violations、team_layout_gitignore、open_conflicts、threshold_drift、provenance_backstop。

执行模型：`_LintContext` 持有 output_dir、module_tree、components 与选中检查集合，`anchor_map` 等昂贵派生数据按需构建一次、跨检查复用；`_CHECK_RUNNERS` 把每个检查名映射到 `runner(ctx)` 统一签名，`handle_lint_wiki` 经 `dict.fromkeys(checks)` 保序去重后逐项分发——调用方传重复检查名时同一检查只执行一次，issues 不翻倍。新增检查只需在 `_ALL_CHECKS` 与 `_CHECK_RUNNERS` 各注册一行，分发逻辑零改动。

三个文档质量检查（87900c7f 引入）：

- **repetitive_content**：检测正文高度重复的 wiki 页面，heading 骨架仅作为佐证不单独触发；index/log/overview/reading-guide 等派生页面排除。
- **documentation_depth**：按“项目配置优先于内置默认”契约检查模块页深度，缺节/空节/实现与验证证据不足默认 warning 不阻塞；schema 未启用时跳过。
- **page_degeneration**：检查同一页内的重复正文、无标点循环与异常膨胀，扫描 wiki 根与模块目录，系统文件排除。

### 扫描范围与修复

扫描排除 `.trash`、`.hook-debug`、`.meta`；通用审计还排除 `conflicts`（其健康度由 open_conflicts 专项负责）。`unsupported_claims` 规则是 confidence 标记后两行内没有 `> Evidence:` 即 unsupported；candidate 永远 unsupported；unsupported 比例超过 30% 产生 warning。

`fix=True` 只在 stale_refs 全部指向 `wiki/index.md` 时重建索引，不修改内容文件。每次 lint 先 best-effort `ensure_index()`——team-layout 下 index.md 是可重建派生文件，新克隆可能没有副本，物化在检查运行前完成，避免检查误报其缺失。stale_refs 与 broken_links 同 file+line 去重。severity 排序 error→warning→info。健康分从 100 开始，error -10、warning -3、info -1，最低 0。有 session 时完整结果写 `lint_report.json`。`_build_maintenance_queue`（ticket 03）按页聚合 issues：每页统计 issue_count、by_severity、健康分（复用全局扣分模型）与 fix_actions（来自 `_FIX_ACTION_TEMPLATES` 静态模板），按健康分升序输出修复队列；无 file 的 repo 级 issue 归入 `<repo>`。lint 本身保持只读，修复动作只建议宿主。

### 统计口径

`wiki_stats` 即使无 telemetry 也返回 aggregation、freshness 和 confidence。支持 `sort_by=hit_count|last_hit|first_hit|file_path`、limit 1–200、min_hits、include_zero_hit。`total_distinct_queries` 实际是有 hit 的不同日期数，不是不同 query 文本数。promotion candidate 必须 stable、adopted≥3、age≥14 天且未标 promoted_to。confidence 分布扫描 notes、scenarios、doctrine，无标记计 unstamped。outcome ratio 为 success/(success+failure)。tool_calls 段由 `tool_call_summary` best-effort 提供，零事件时省略。

### Business Constraints

- candidate 或缺少 Evidence 的规则不能被 lint 视为已支持。 (confidence: 0.98)
  > Evidence: candidate 永远 unsupported；confidence 后两行无 `> Evidence:` 即 unsupported — 把证据要求变成可执行检查。
- lint fix 不得改写正文知识。 (confidence: 0.97)
  > Evidence: `fix=True` 仅在特定 stale_refs 场景重建 index — 自动修复限制在派生文件。
- lint 前必须尝试刷新搜索索引。 (confidence: 0.94)
  > Evidence: `handle_lint_wiki` 先 best-effort `ensure_index()` — 避免旧索引制造假过期。
- 健康分必须遵循固定严重度权重。 (confidence: 0.97)
  > Evidence: 100 起步，error -10、warning -3、info -1，clamp 0 — 与 index 健康分保持一致。
- 晋升候选必须同时满足稳定、采用和年龄门槛。 (confidence: 0.96)
  > Evidence: stable、adopted≥3、age≥14 天、未标 promoted_to — 高采用不能替代确认状态。
- 重复检查名不得导致 issues 翻倍。 (confidence: 0.97)
  > Evidence: 分发循环用 `dict.fromkeys(checks)` 保序去重 — 同一检查一次调用只执行一次。
- 文档质量检查默认 warning，不得阻塞 lint。 (confidence: 0.93)
  > Evidence: documentation_depth 缺节/空节默认 warning — 深度是引导信号，不是硬错误。

## Search Pagination

`wiki_search` 为大结果集提供游标分页：候选阶段只携带评分元数据（file、title、score、matched_tokens、usage），`hydrate_candidates` 在选定页内为每个候选读取一次摘要与 token 估算——分页不引入超过当前页返回内容的额外 I/O。候选谓词 `candidate_filter` 异常时 fail-open 保留候选，瞬时读取错误不能静默丢弃知识。

`search_index_fingerprint` 把索引构建时间（`index_built_at`，依次尝试 session 缓存、standalone 只读连接、JSON 索引）与归一化查询/过滤参数哈希为 `fp1-` 前缀指纹并内嵌游标。索引重建或查询/过滤组合变化后，旧游标必须失效，不能静默翻页新候选集。

### Business Constraints

- 分页水合只读当前页，不得预读后续页。 (confidence: 0.95)
  > Evidence: `hydrate_candidates` 仅处理传入候选列表 — 分页的 I/O 成本与页大小成正比。
- 索引代次变化后旧游标必须失效。 (confidence: 0.97)
  > Evidence: 游标内嵌 `search_index_fingerprint`，built_at 或参数变化即失配 — 防止跨代次静默翻页。
- 候选过滤失败必须保留候选。 (confidence: 0.94)
  > Evidence: `_apply_candidate_filter` 异常时 fail-open keep — 瞬时错误不能变成知识丢失。

## Prompt Server

`prompt_server` 构建 get_prompt 系统提示。章节约束以 `page_types.module` 为权威配置，顶层 `required_sections` 仅作兼容回退；行数约束只保留 overview 上限——旧键 `min_leaf_doc_lines` 仍在 schema 中兼容保留但不再注入提示词，行数指标会诱导生成无用样板。

逐模块撰写模板改为两级取用：先取 `system_leaf` 通用深度契约（含子模块的父模块改用 `system_complex`），再取 `user` 模板叠加项目 schema 约束；篇幅由可追溯事实密度决定，不设行数下限；Mermaid 图仅在多步骤流程、状态转换或三个以上组件交互时需要，不为凑篇幅增加样板、重复结论或空章节。

`_workflow_params` 兼容两种调用风格：命令薄壳写嵌套 `arguments={...}`，宿主常把参数平铺在工具入参上。平铺的 `action`/`url` 若被丢掉，构建器会静默按默认值渲染（用户要 status 却拿到接线指引），比报错更难察觉，因此两种都得接住，嵌套值优先；`prompt_type` 已担当标识符时，平铺的 `name` 视为工作流参数而非 `name` 别名。

### Business Constraints

- 行数下限不得注入提示词。 (confidence: 0.95)
  > Evidence: `min_leaf_doc_lines` 不再进入系统提示 — 行数指标诱导样板文本，深度由 documentation_depth 检查引导。
- 工作流参数必须同时接住嵌套与平铺。 (confidence: 0.96)
  > Evidence: `_workflow_params` 先合并嵌套再 setdefault 平铺 — 静默按默认渲染比报错更难察觉。

## Merge and Outcome Feedback

`merge_notes(output_dir, files, schema, write=False, new_title=None)` 至少需要两个源文件，按年龄升序。默认正文 oldest-first append，每段带来源标记；标题和 related_modules 默认 replace，tags union。产物始终 `status: draft`，不修改源笔记；源笔记由调用方在确认后退役。`write=True` 时使用唯一文件名和 `locked_write`。

`handle_report_outcome` 只接受 success/failure。文档必须存在；task_id 显式参数优先，否则从 session binding 解析。它将 outcome 与同任务谱系的最近 adopted key 关联，只写 telemetry，不修改 frontmatter，也没有确认闸门。

### Business Constraints

- 合并产物必须是 draft，源笔记不得被隐式退役。 (confidence: 0.97)
  > Evidence: `merge_notes` 产物始终 draft，源文件不变 — 合并是提案，确认后才改变知识生命周期。
- outcome 只接受二值结果，不允许自创评分。 (confidence: 0.98)
  > Evidence: `_VALID_RESULTS = ("success", "failure")` — `codewiki/mcp/tools/outcome_report.py:30` 保持统计口径简单。
- outcome 必须关联已采用文档，不能孤立记录。 (confidence: 0.94)
  > Evidence: 使用同任务谱系最近 adopted key — 使 success/failure 能回到具体引用行为。

## Cross-References

- 笔记写入、确认原语和检索入口见 [MCP_Tools_Knowledge](./MCP_Tools_Knowledge.md)；本模块消费其 draft/stable、hit 和页面元数据。`wiki_search` 的 BM25 核与索引构建在 Knowledge 侧描述，本页只覆盖分页水合与游标指纹。
- 页面证据、manifest 和 lint 修复入口见 [MCP_Tools_DocWriter](./MCP_Tools_DocWriter.md)；本模块不替代写入路径更新页面。
- 中心化 provenance、共享页和 telemetry 目录边界见 [MCP_Tools_Workspace](./MCP_Tools_Workspace.md)。
- 变更影响、组件图与模块树见 [MCP_Tools_Analysis](./MCP_Tools_Analysis.md)；review 和 evidence 以其为事实输入。
- 任务关联、确认与蒸馏流程见 [MCP_Prompts](./MCP_Prompts.md)；aggregation hint、review fix gate 和 Mode C submit 都依赖上层 Agent 遵守闸门。
