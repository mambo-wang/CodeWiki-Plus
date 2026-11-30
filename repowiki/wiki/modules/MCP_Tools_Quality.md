---
metadata:
  code_fingerprint: sha256:dd0ef33d1fdd60695014ad7f9dcd0761d95ede69bc67e417432e803fc802f38b
  resource: codewiki/mcp/tools/
type: Module
title: MCP Tools Quality 知识质量、反馈与评审
description: 对知识库执行新鲜度、证据、采纳、结果反馈、聚合、doctrine、场景整合、代码评审、lint 和统计，把知识生命周期接入可观察的质量闭环。
tags: [mcp, quality, telemetry, adoption, freshness, doctrine, consolidation, review, lint, evidence]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z }
status: stable
stale_after: 2027-02-28
sources:
  - { id: adoption, resource: "repo://codewiki/mcp/tools/adoption.py", title: "检索采纳声明解析与去重" }
  - { id: telemetry, resource: "repo://codewiki/mcp/tools/telemetry.py", title: "共享与本地使用遥测" }
  - { id: freshness, resource: "repo://codewiki/mcp/tools/note_freshness.py", title: "类型感知新鲜度评估" }
  - { id: lifecycle, resource: "repo://codewiki/mcp/tools/note_lifecycle.py", title: "确认、拒绝与批量状态迁移" }
  - { id: consolidation, resource: "repo://codewiki/mcp/tools/note_consolidation.py", title: "已确认笔记到场景块的 Mode C 整合" }
  - { id: doctrine, resource: "repo://codewiki/mcp/tools/doctrine.py", title: "L3 doctrine 的 Mode C 刷新" }
  - { id: evidence, resource: "repo://codewiki/mcp/tools/evidence.py", title: "页面代码证据绑定与漂移" }
  - { id: review-changes, resource: "repo://codewiki/mcp/tools/review_changes.py", title: "变更评审上下文与报告校验" }
  - { id: wiki-lint, resource: "repo://codewiki/mcp/tools/wiki_lint.py", title: "Wiki 健康检查与评分" }
  - { id: wiki-stats, resource: "repo://codewiki/mcp/tools/wiki_stats.py", title: "语料统计与晋升候选" }
  - { id: aggregation, resource: "repo://codewiki/mcp/tools/aggregation_state.py", title: "聚合阈值、计数器与提醒" }
  - { id: outcome, resource: "repo://codewiki/mcp/tools/outcome_report.py", title: "知识使用结果反馈" }
aliases: ["MCP_Tools_Quality"]
---

# MCP Tools Quality

本模块把“写过知识”推进到“知识是否新鲜、是否被采用、使用后是否成功、是否应聚合”。质量信号分为三类：确定性检查（日期、引用、链接、容量）、使用反馈（hit、adopted、outcome）和需要 LLM 归纳的 Mode C 流程（scenario、doctrine、review report）。检查与提示不自动改内容，除显式状态迁移和 Mode C submit 外，大部分路径是 observe-only。

## Architecture Overview

```mermaid
flowchart TD
    Query[query_wiki hits] --> Telemetry[共享与本地 telemetry]
    Capture[assistant adoption declaration] --> Adopt[解析 去重 记录 adopted]
    Use[report_outcome] --> Telemetry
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
    Pages --> Lint[结构 链接 引用 容量 冲突 lint]
    Telemetry --> Stats[冷门 晋升 置信度 outcome 统计]
    Git[git diff] --> ReviewPrepare[review_changes prepare]
    Wiki --> ReviewPrepare
    ReviewPrepare --> ReviewLLM[LLM findings]
    ReviewLLM --> ReviewSubmit[校验并归档 review report]
    Injection[snippets and AGENTS module list] --> Budget[字符预算降级]
```

L1 是已确认笔记，L2 是 `wiki/scenarios/` 场景块，L3 是 `wiki/doctrine.md`。聚合只消费 confirmed/stable 知识；draft、deprecated、shadow 不直接进入这一晋升链。聚合提醒不是执行授权，达到阈值后仍需询问用户。

## Component Responsibilities

| 组件 | 直接职责 |
|---|---|
| `adoption.extract_adopted_docs` | 从 assistant turn 解析采纳声明、规范化路径并拒绝目录穿越 |
| `adoption.record_adoption_events` | 以 capture key 去重写入 adopted 事件 |
| `telemetry.record_hit` / `record_adopted` / `record_outcome` | 写共享/本地 JSONL，统一 sidecar lock |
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
| `review_changes.handle_review_changes` | 采集 Git/规范/模块知识并校验评审报告 |
| `wiki_lint.handle_lint_wiki` | 执行 20+ 检查、严重度排序、健康分与修复限制 |
| `wiki_stats.handle_wiki_stats` | 汇总使用、新鲜度、置信度、outcome 与晋升候选 |
| `note_merge.merge_notes` | 纯函数预览或写入新 draft，不改源笔记 |
| `outcome_report.handle_report_outcome` | 将 success/failure 关联到同任务最近 adopted key |

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `handle_consolidate_notes` | 8 | 6 | 容量、校验、部分落盘、provenance 与计数重置 |
| `handle_lint_wiki` | 7 | 4 | 检查范围、unsupported claims、评分与受限修复 |
| `handle_review_changes` | 7 | 5 | 四轴证据、噪声过滤、报告 schema 与只读修复闸门 |
| `handle_refresh_doctrine` | 5 | 3 | Mode C、字符上限、draft strong 与计数重置 |
| `record_adoption_events` / `aggregate_usage` | 5 | 3 | assistant-only、路径安全与 distinct capture key |
| `handle_confirm_note` | 5 | 3 | 证据白名单、stable、verified 与续期 |
| `evaluate_note_freshness` | 4 | 3 | 日期优先级、60 天延期与无日期策略 |
| `handle_stamp_evidence` | 5 | 3 | 区域哈希、锁内合并与手工证据保护 |
| `handle_batch_set_status` | 4 | 3 | only_draft、dry_run、renew 与实际更新计数 |
| `handle_report_outcome` | 4 | 2 | 二值结果、文档存在性与任务谱系关联 |
| `apply_snippet_budget` | 3 | 2 | 字符预算、降级标记与 token 估算 |
| `merge_notes` | 4 | 2 | 最少两源、默认追加、新 draft 与源不变 |
| `handle_wiki_stats` | 4 | 3 | 冷门、晋升、置信度与 outcome 口径 |
| `handle_flag_issue` | 3 | 2 | 稳定 id、幂等 occurrence 与锁内 RMW |

## Adoption and Telemetry

采纳声明格式是 HTML 注释中的 JSON 路径列表：

```html
<!-- codewiki:referenced-docs: ["notes/pitfall-x.md", "wiki/modules/y.md"] -->
```

`extract_adopted_docs` 只扫描 assistant turns；JSON 损坏静默跳过；路径规范化后拒绝 `..`。返回去重排序路径，可选 existence filter。`looks_like_search_happened()` 用 `context_package`、`query_coverage`、`[unconfirmed]`、`matched_tokens` 判断是否可能发生过检索，避免无检索会话被误判为漏报。

`record_adoption_events` 写 per-user telemetry，同 capture key 在写侧去重；`aggregate_usage` 再按 distinct capture key 去重。所有 adoption 写入 best-effort，失败返回 0，不阻断 conversation capture。

遥测目录包括共享 `.meta/telemetry/<user>.jsonl` 与本地 `.meta/telemetry-local/`。事件有四类：

| 事件 | 写入方式 | 是否影响 usage heat |
|---|---|---|
| `hit` | user+doc+day 合并 | 是 |
| `adopted` | 追加，capture key 去重 | 通过 adopted 计数影响 |
| `by_file` | 独立管道 | 否 |
| `outcome` | 追加 success/failure | 不直接作为热度，仅统计 |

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

`prepare` 收集 Git diff、带行号 changed sources、影响分析、规范与模块知识，写 workspace `review_context.json`。`since` 模式用 `git show HEAD:<path>` 读取版本内容，未提交模式读工作树。排除 vendor、generated、snapshot 噪声和单文件超过 2000 changed lines 的 diff。untracked 新文件附全文，因为不在分析图谱内。

`submit` 校验 report：title、非空 findings，以及每项的 id、axis、severity、file、title、evidence、suggestion。`rule_ref` 文件不存在仅 warning。每个 changed file 必须有 finding 或 skip reason，否则软 warning。报告归档到 `<workspace>/review_reports/<timestamp>-<slug>.json`，不进入 query_wiki。

`review_checklist` 内置通用 10 项和 Python 5 项；支持多语言扩展名映射，但当前只有 Python 专属条目。项目覆盖文件 `<output_dir>/review_checklist.yaml` 同 id 替换、未知 id 追加，损坏 YAML 回退内置。

### Business Constraints

- 评审报告是只读产物，未经用户同意不得自动修复。 (confidence: 0.99)
  > Evidence: `fix_gate` 明确“先向用户展示 findings 与修复方案，未经用户明确同意不得自动修复” — `codewiki/mcp/tools/review_changes.py:621`。
- 每个 changed file 必须被 finding 或 skip reason 覆盖。 (confidence: 0.95)
  > Evidence: `_coverage_warnings` 对未覆盖文件产生软 warning — 防止评审只检查部分变更。
- 规范优先级必须高于模块惯例。 (confidence: 0.96)
  > Evidence: 裁决顺序固定为 spec > convention > module_knowledge > general — 局部经验不能覆盖明确规范。
- 大文件 diff 必须排除以控制上下文。 (confidence: 0.93)
  > Evidence: 单文件 >2000 changed lines 被排除 — 避免生成文件或大规模重构挤爆评审预算。

## Lint and Statistics

`wiki_lint._ALL_CHECKS` 包含 stale_refs、undocumented、broken_links、cycles、coverage、orphan_pages、no_outlinks、missing_aliases、stale_sources、superseded_pages、overview_stale、unsupported_claims、isolated_components、stale_notes、stale_evidence、note_clusters、okf_conformance、scenario_capacity、scenario_orphan、skill_sections、skill_lint、low_adoption、layout_violations、team_layout_gitignore、open_conflicts、threshold_drift、provenance_backstop。

扫描排除 `.trash`、`.hook-debug`、`.meta`；通用审计还排除 `conflicts`。`unsupported_claims` 规则是 confidence 标记后两行内没有 `> Evidence:` 即 unsupported；candidate 永远 unsupported；unsupported 比例超过 30% 产生 warning。

`fix=True` 只在 stale_refs 全部指向 `wiki/index.md` 时重建索引，不修改内容文件。每次 lint 先 best-effort `ensure_index()`。stale_refs 与 broken_links 同 file+line 去重。severity 排序 error→warning→info。健康分从 100 开始，error -10、warning -3、info -1，最低 0。有 session 时完整结果写 `lint_report.json`。

`wiki_stats` 即使无 telemetry 也返回 aggregation、freshness 和 confidence。支持 `sort_by=hit_count|last_hit|first_hit|file_path`、limit 1–200、min_hits、include_zero_hit。`total_distinct_queries` 实际是有 hit 的不同日期数，不是不同 query 文本数。promotion candidate 必须 stable、adopted≥3、age≥14 天且未标 promoted_to。confidence 分布扫描 notes、scenarios、doctrine，无标记计 unstamped。outcome ratio 为 success/(success+failure)。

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

- 笔记写入、确认原语和检索入口见 [MCP_Tools_Knowledge](./MCP_Tools_Knowledge.md)；本模块消费其 draft/stable、hit 和页面元数据。
- 页面证据、manifest 和 lint 修复入口见 [MCP_Tools_DocWriter](./MCP_Tools_DocWriter.md)；本模块不替代写入路径更新页面。
- 中心化 provenance、共享页和 telemetry 目录边界见 [MCP_Tools_Workspace](./MCP_Tools_Workspace.md)。
- 变更影响、组件图与模块树见 [MCP_Tools_Analysis](./MCP_Tools_Analysis.md)；review 和 evidence 以其为事实输入。
- 任务关联、确认与蒸馏流程见 [MCP_Prompts](./MCP_Prompts.md)；aggregation hint、review fix gate 和 Mode C submit 都依赖上层 Agent 遵守闸门。
