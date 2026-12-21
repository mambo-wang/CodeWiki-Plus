---
metadata:
  code_fingerprint: sha256:dd0ef33d1fdd60695014ad7f9dcd0761d95ede69bc67e417432e803fc802f38b
  resource: codewiki/mcp/tools/
type: Module
title: MCP Tools Knowledge 笔记、检索与知识索引
description: 管理笔记和第三方知识的写入、确认、冲突与批量导入，提供渐进式 Wiki 检索、BM25 排序、索引自愈、引用关系和阅读指南。
tags: [mcp, knowledge, notes, bm25, retrieval, provenance, conflict, source-registry, index]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z }
status: stable
stale_after: 2027-02-28
sources:
  - { id: note-ingest, resource: "repo://codewiki/mcp/tools/note_ingest.py", title: "笔记写入与自动归因" }
  - { id: note-writer, resource: "repo://codewiki/mcp/tools/note_writer.py", title: "状态、确认和续期原语" }
  - { id: note-types, resource: "repo://codewiki/mcp/tools/note_types.py", title: "笔记类型、新鲜度与合并策略" }
  - { id: note-query, resource: "repo://codewiki/mcp/tools/note_query.py", title: "渐进式 Wiki 查询" }
  - { id: wiki-search, resource: "repo://codewiki/mcp/tools/wiki_search.py", title: "统一搜索索引与查询覆盖" }
  - { id: retrieval, resource: "repo://codewiki/src/retrieval.py", title: "共享 BM25 与权威排序核" }
  - { id: source-ingest, resource: "repo://codewiki/mcp/tools/source_ingest.py", title: "第三方知识导入与撤回" }
  - { id: conflict-case, resource: "repo://codewiki/mcp/tools/conflict_case.py", title: "知识冲突案例与裁决" }
  - { id: batch-ingest, resource: "repo://codewiki/mcp/tools/batch_ingest.py", title: "批量知识导入" }
  - { id: index-freshness, resource: "repo://codewiki/mcp/tools/index_freshness.py", title: "搜索索引三层自愈" }
  - { id: reference-index, resource: "repo://codewiki/mcp/tools/reference_index.py", title: "页面组件与符号引用索引" }
  - { id: task-manager, resource: "repo://codewiki/mcp/tools/task_manager.py", title: "任务 CRUD 与任务记忆" }
  - { id: distill, resource: "repo://codewiki/mcp/tools/distill_conversation.py", title: "对话蒸馏 Mode A/B/C" }
aliases: ["MCP_Tools_Knowledge"]
---

# MCP Tools Knowledge

本模块把 Markdown 页面、笔记和第三方文档变成可检索、可追溯、可裁决的知识库。Markdown 是内容真源；搜索索引、引用索引、目录和阅读指南都是可重建派生物。检索不是单一关键词匹配，而是 BM25、文档权威、使用热度、生命周期过滤和 repo 范围共同作用的结果。

## Architecture Overview

```mermaid
flowchart TD
    Ingest[ingest_note] --> Validate[类型 状态 evidence 校验]
    Validate --> Dedup[slug 与正文去重]
    Dedup --> Match[自动匹配 related_modules]
    Match --> Note[写 notes 日期 slug md 与 OKF]
    Source[ingest_source] --> Gates[字节去重 名称冲突 版本门控]
    Gates --> Raw[raw sources 与 registry]
    Raw --> Refs[回写 related_pages source refs]
    Note --> Index[日志 目录 BM25]
    Raw --> Index
    Query[query_wiki] --> Fresh[ensure_fresh 三层检查]
    Fresh --> Mode{query mode}
    Mode -->|overview| Pack[总览 导航 frontmatter]
    Mode -->|directory| Constraints[组件约束索引]
    Mode -->|detail| Section[正文或指定 section]
    Mode -->|check| Check[top3 无 snippet]
    Mode -->|detail| Search[BM25 authority usage heat]
    Search --> Filter[lifecycle shadow repo scope]
    Filter --> Answer[结果 snippet coverage telemetry]
    Pages[wiki Markdown] --> RefIndex[reference index]
    Components[analysis components] --> RefIndex
    Components --> Guide[PageRank reading guide]
    Conflict[flag or adjudicate conflict] --> Status[deprecated 或 coexist]
    Status --> Index
```

`ingest_note`、`confirm_note`、`ingest_source` 和 `query_wiki` 共享同一输出目录解析规则。中心化布局下，共享页面可以积累多个 repo provenance；查询的 repo filter 保留当前 repo 分区、带该 repo 来源的共享页和无 provenance 的全局页。

## Component Responsibilities

| 组件 | 直接职责 |
|---|---|
| `note_ingest.handle_ingest_note` | 校验状态与证据、去重、模块归因、类型新鲜度和笔记落盘 |
| `note_lifecycle.handle_retire_note` | 退役笔记：标记 `deprecated` + `confidence_level: shadow`，保留文件与溯源链 |
| `note_writer._apply_status_to_file` | 在 sidecar lock 内修改 YAML 状态、verified、reason 与 stale_after |
| `note_types.freshness_windows` | 从类型表派生复核窗口，并支持 schema 覆盖 |
| `note_types.merge_fields_for` | 定义正文、模块、标题和标签的合并策略 |
| `batch_ingest.handle_batch_ingest` | 串行处理 note/source 项，聚合成报告并延迟 push |
| `conflict_case.handle_flag_conflict` | 为两个 claimant 创建 open/resolved 冲突案例 |
| `conflict_case.handle_adjudicate_conflict` | 执行 keep_a、keep_b、coexist、reject 四种裁决 |
| `source_ingest.handle_ingest_source` | 导入 PDF/MD/DOCX/HTML，执行去重、版本与覆盖门控 |
| `source_ingest.handle_retract_source` | 标记撤回或移入 `.trash` 并清理页面引用 |
| `note_query.handle_query_wiki` | 渐进式查询、生命周期过滤、repo scope 和检索遥测 |
| `note_query._select_page` | keyset 游标分页：截断前过滤、指纹失效与 total 下界 |
| `note_query._RelatedLoader` | 惰性链接图加载，仅水合当前页候选的 related 字段 |
| `task_manager._task_handler` | 装饰器统一注入 session/output_dir，消除 handler 前奏重复 |
| `task_manager._current_identity` | 解析 `(uid, source)`，repo-local 身份 pin 参与分片 |
| `distill_conversation._process_llm_output` | 蒸馏确定性半程：去重、冲突策略与双轨产物落盘 |
| `wiki_search.build_full_index` | 构建 SQLite 或 JSON 搜索索引，统一 freshness gate |
| `index_freshness.ensure_fresh` | 以文件数、路径集合和 mtime 采样自愈索引 |
| `retrieval.bm25_score` | 共享 BM25 核、frontmatter boosting 与权威乘数 |
| `retrieval.compute_usage_heat` | 计算对数饱和的检索/采纳热度与冷门惩罚 |
| `crosslink.handle_list_dependencies` | 从组件图生成反向依赖、模块图和高影响组件 |
| `reference_index.rebuild_index` | 从 Markdown 和组件图派生页面/组件/符号双向索引 |
| `reading_guide.generate_reading_guide` | 用组件依赖 PageRank 生成推荐阅读顺序 |
| `wiki_index.rebuild_index` / `append_log` | 重建目录与追加月度操作日志 |

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `handle_ingest_source` | 8 | 6 | 字节去重、名称冲突、版本门控和显式确认 |
| `handle_query_wiki` | 7 | 5 | 四种阅读模式、过滤、预算与遥测边界 |
| `handle_ingest_note` | 6 | 4 | 默认草稿、证据强度、去重与类型续期 |
| `wiki_search` / `retrieval` | 6 | 4 | BM25、权威、热度、标题保底与索引隔离 |
| `ensure_fresh` | 4 | 3 | 60 秒节流、三层检测与失败回退 |
| `handle_adjudicate_conflict` | 5 | 3 | 两方 claimant、四种动作与败方弃用 |
| `handle_batch_ingest` | 4 | 3 | 串行容错、批次 push 与报告侧信道 |
| `handle_retract_source` | 4 | 3 | 两种撤回模式、dry run 与 sidecar 清理 |
| `_apply_status_to_file` | 4 | 2 | 锁内 YAML round-trip、verified 追加与续期 |
| `rebuild_index`（reference） | 4 | 3 | 唯一符号映射、历史映射与重命名分类 |
| `handle_list_dependencies` | 3 | 2 | 方向过滤、模块聚合和大图侧信道 |
| `generate_reading_guide` | 3 | 2 | PageRank、top20 组件与空图降级 |

## Note Ingestion and Lifecycle

`handle_ingest_note` 默认写 `status: draft`（`codewiki/mcp/tools/note_ingest.py:278`）。调用方要求直接写 `stable` 时必须给出 `reason`（`codewiki/mcp/tools/note_ingest.py:296-301`），否则返回错误。该闸门把“记录经验”和“确认知识”分成两个动作。

证据字段只接受 `test_ref`、`commit_ref`、`reviewed_by`。任一有效证据把 `confidence_level` 提升为 `strong`；缺省为 `weak`，`shadow` 必须显式声明。未提供 `related_modules` 且存在 session/module tree 时，工具自动匹配最多 5 个模块。

文件名是 `<YYYY-MM-DD>-<slug>.md`。同 slug 不同内容追加 6 位 hash；相同正文已存在则返回 `already_exists`。默认执行相似笔记冲突 advisory，但不阻断写入。私有元数据放入 `metadata:`，包括 `repo`/`repos`、`task_id`、`source_session`、`related_modules`、`related_components`、`scene`、`reason` 和 `verification`。

### Business Constraints

- 新笔记默认必须处于 draft，不能借写入动作绕过确认。 (confidence: 0.99)
  > Evidence: `note_status = _norm_status(arguments.get("status", "draft"))` — `codewiki/mcp/tools/note_ingest.py:278` 将草稿设为缺省状态。
- 直接写 stable 必须说明理由。 (confidence: 0.99)
  > Evidence: `if note_status == "stable" and not reason:` — `codewiki/mcp/tools/note_ingest.py:297-301` 返回明确错误。
- 只有三种证据字段可以提升置信度。 (confidence: 0.97)
  > Evidence: evidence 仅允许 `test_ref`、`commit_ref`、`reviewed_by` — 未知字段不能伪造强证据。
- 相同正文不得重复创建第二份知识资产。 (confidence: 0.96)
  > Evidence: 相同 body 已存在返回 `already_exists` — 避免检索重复和采纳计数分裂。
- 自动模块归因必须有上限。 (confidence: 0.92)
  > Evidence: `_auto_match_modules` 最多返回 5 个模块 — 阻止宽泛笔记关联到所有模块。

## Note Types and Freshness

类型表同时定义新鲜度、合并策略和晋升目标：

| 类型 | 新鲜度窗口 | 默认晋升目标 |
|---|---:|---|
| `workaround` | 45 天 | `query` |
| `known_issue` | 60 天 | `query` |
| `general` | 120 天 | 留空 |
| `pitfall` | 180 天 | `query` |
| `lesson` | 180 天 | `concept` |
| `bug_fix` | 180 天 | `query` |
| `decision` | 365 天 | `concept` |
| `architecture` | 365 天 | `concept` |
| `procedure` | 180 天 | 留空 |

默认合并策略是 `body: append`、`related_modules: replace`、`title: replace`、`tags: union`（`codewiki/mcp/tools/note_types.py:25-29`）。正文按来源时间升序追加并带来源标记，避免新笔记静默覆盖旧推理。

`note_writer._apply_status_to_file` 在 sidecar lock 内完成 YAML round-trip。`verified_by` 以 `verified: [{by, at}]` 追加；`renew_stale_after=True` 时按类型延长有效期。旧状态兼容映射为 `candidate → draft`、`confirmed → stable`、`rejected/superseded → deprecated`。状态变更后的日志、目录和 BM25 刷新统一走 `refresh_note_indexes()`，全部 best-effort。

### Business Constraints

- 类型窗口必须由类型表派生，不能给所有笔记同一个有效期。 (confidence: 0.97)
  > Evidence: `DEFAULT_NOTE_TYPES` 为各类型声明不同 `freshness_days` — 临时 workaround 比 architecture 更需频繁复核。
- 合并正文默认追加，不得用最新内容覆盖历史来源。 (confidence: 0.95)
  > Evidence: `_DEFAULT_MERGE_FIELDS` 中 `"body": "append"` — `codewiki/mcp/tools/note_types.py:25-29`。
- 状态变更和 verified 追加必须在同一锁内完成。 (confidence: 0.98)
  > Evidence: `_apply_status_to_file` 的 docstring 明确同一笔记不能交错写入 — 防止 verified 丢失或 frontmatter 撕裂。
- 索引刷新失败不能回滚已确认的笔记。 (confidence: 0.94)
  > Evidence: `refresh_note_indexes()` 对 log/index/BM25 均 best-effort — 派生索引可重建，内容状态是主操作。

## Query Modes and Retrieval

`handle_query_wiki` 提供四种渐进式阅读模式，另有 `by_file` 文件定位模式：

| 模式 | 返回内容 | 预算与副作用 |
|---|---|---|
| `overview` | doctrine 前 1300 字符、overview 前 1500 字符、frontmatter 列表、scene 导航 | 建立全局上下文，不展开所有正文 |
| `directory` | 匹配页面的 Component Constraint Index | 每页最多 2000 字符，先定位组件 |
| `detail` | frontmatter 与正文或指定 section | 正文/section 最多 5000 字符 |
| `check` | top 3 命中 | 不返回 snippet，不记录 retrieval stats |
| `by_file` | 文件相关知识 | 不增加 usage heat |

公共参数包括 `max_results`（1–20）、`hop`（0–3）、`max_chars`（500–20000，默认 3000）、`repo`、`origin_filter`、`task_id` 和 `include_shadow`。默认过滤 `deprecated`；draft 标题加 `[unconfirmed]`。默认过滤 `confidence=shadow`，只有 `include_shadow=true` 才纳入参考性知识。open conflict 的 claimant 会附加 `open_conflict`。

### 无损分页（切片 1）

大结果集支持 keyset 游标分页：`page_size`（1–50）与 `cursor` 参数。候选阶段按 `(group, score desc, file)` 排序，`_encode_cursor` 把 `{v, fp, g, s, f}` 编码为 base64url 不透明游标；下一页用 `_is_after_cursor` 做 keyset 过滤，跳过已返回候选。游标内嵌查询指纹 `fp`，索引重建或查询参数变化后指纹失配，返回 `cursor_stale=true` 并从第一页重新开始，不静默翻页新候选集。

过滤在截断前执行：`_make_page_candidate_filter` 在候选阶段应用 status/origin/task_id/shadow/repo 过滤，保证分页不会把本应被过滤的候选挤进结果。单次分页查询枚举候选数上限 `_MAX_PAGED_CANDIDATES=5000`；未超限时 `total_matched` 精确，超限后降为下界（`total_exact=false`、`truncated=true`），避免无界扫描。`_RelatedLoader` 惰性打开链接图缓存（每次查询最多一次），只为当前页候选水合 `related` 字段；缓存缺失或损坏时省略该字段，不报错。Windows 下 `_last_commit_time` 的 git 子进程加 `CREATE_NO_WINDOW`，避免 IDE 派生的 MCP server 每次调用闪窗。

### Business Constraints

- 渐进式查询必须先给上下文或目录，不能默认展开全部正文。 (confidence: 0.96)
  > Evidence: `overview`、`directory`、`detail`、`check` 分别有独立返回预算 — 控制注入 token 并保留逐层阅读路径。
- check 模式不得产生 snippet 或检索热度。 (confidence: 0.96)
  > Evidence: `check` 只取 top 3，不返回 snippet、不记录 retrieval stats — 避免轻量存在性检查污染热度。
- deprecated 与 shadow 知识默认不可见。 (confidence: 0.98)
  > Evidence: `continue # skip deprecated/rejected notes entirely` 与 `include_shadow = bool(arguments.get("include_shadow", False))` — 生命周期与置信度是检索门槛。
- repo filter 不能简单按路径前缀裁剪共享知识。 (confidence: 0.94)
  > Evidence: `_repo_scope_match` 保留当前 repo 分区、带该 repo provenance 的共享页和无 provenance 全局页 — 共享页仍可能适用于当前仓。
- BM25 异常时必须回退到旧关键词检索。 (confidence: 0.92)
  > Evidence: 默认路径失败后调用 `_legacy_keyword_search()` — 搜索可用性高于单一索引实现。
- 分页过滤必须在截断前执行，不能截断后再过滤。 (confidence: 0.97)
  > Evidence: `_make_page_candidate_filter` 在候选阶段应用生命周期过滤 — 截断后过滤会把应过滤候选挤进页内。
- 游标指纹失配后必须显式失效，不能静默翻页。 (confidence: 0.97)
  > Evidence: `cursor_stale = bool(cursor_payload and cursor_payload.get("fp") != fingerprint)` — 索引重建后旧游标翻页会跳过或重复候选。
- 分页候选枚举必须有上限。 (confidence: 0.95)
  > Evidence: `_MAX_PAGED_CANDIDATES` 上限 5000，超限后 total 降为下界 — 避免无界扫描大语料。

## Search Index and Ranking

`wiki_search.SearchIndex` Protocol 统一 SQLite `AnalysisCache` 与旧 JSON 适配器。SQLite 路径优先读取 `project.json.cache_db`，相对路径按 repo root 解析，再回退 `.codewiki/analysis_cache.db`；`_cache_serves_output_dir()` 防止 session cache 跨 repo 污染。JSON 索引优先 `.meta/search_index.json`，兼容根目录旧文件。

`_ensure_index()` 是唯一 freshness gate，每个 output_dir 最多每 60 秒扫描一次 inventory。全量索引覆盖 wiki Markdown、根级 Markdown、notes、`skills/**/SKILL.md` 和 `raw/sources`。skill 页面可被索引但不进入普通 query 召回，形成入口隔离。

`index_freshness.ensure_fresh` 执行三层检查：文件数量、索引 doc key 集合与磁盘路径集合、最多 8 个文件的 mtime 采样。重建失败时回退旧索引并标记 `index_stale`，不阻断搜索。

排序顺序是 BM25 → authority multiplier → usage heat → note title floor：

- BM25 参数 `K1=1.5`、`B=0.75`（`codewiki/src/retrieval.py:33-34`）。
- authority 限制在 0.7–1.3；decision +0.15，pitfall/procedure +0.12，lesson/architecture +0.10，workaround +0.05；draft -0.25，deprecated -0.35，shadow -0.30；doctrine +0.20，scenario +0.15，raw/sources -0.20。
- usage heat 使用 `1 + min(boost_cap, 0.03*ln(1+hits) + adopted_weight*ln(1+adopted))`，默认 `boost_cap=0.15`、`adopted_weight=0.06`。180 天未检索且历史 hits≥3 的文档扣 0.2，最低 0.8。
- note 标题命中 query token 且分数大于 0 时，将分数至少提升到 threshold，避免标题精确命中被通用阈值误杀。

### Business Constraints

- 索引缓存必须绑定 output_dir，不能跨 repo 复用会话缓存。 (confidence: 0.97)
  > Evidence: `_cache_serves_output_dir()` 检查缓存服务目标 — 中心化工作区中不同 repo 的 doc key 与 provenance 不同。
- 索引自愈不能读取所有文件内容。 (confidence: 0.93)
  > Evidence: 三层检查均基于 inventory、key 集合和 mtime 采样 — 将新鲜度 gate 保持为 O(inventory)。
- 索引重建失败后必须继续使用旧索引搜索。 (confidence: 0.96)
  > Evidence: `ensure_fresh` 捕获重建异常并返回 False，调用方标记 `index_stale` — 搜索降级优于不可用。
- 热度不能无限压过相关性。 (confidence: 0.95)
  > Evidence: `heat = 1.0 + min(float(cfg.get("boost_cap", 0.15)), boost)` — `codewiki/src/retrieval.py:655` 对热度增益设硬上限。
- 第三方 raw source 必须被权威排序降权。 (confidence: 0.94)
  > Evidence: `_SOURCE_AUTHORITY = -0.20` — `codewiki/src/retrieval.py:489` 明确其未经复核属性。

## Third-Party Source Ingestion

`handle_ingest_source` 接受 `source_ref`、`name`、`source_type`、`description`、`version`、`related_pages`、`overwrite` 和 `allow_sibling`。文件复制到 `raw/sources/`，注册到 `source_registry.json`，并回写相关页面的 `source_ref`/`source_refs` 与 OKF `sources`。

导入按顺序执行四组门控：

1. **字节级去重**：SHA-256 相同且未撤回，返回 `duplicate` 与 `requires_user_confirmation`。`overwrite=true` 也只能覆盖同名 identifier，不能另建重复副本。
2. **名称冲突**：同名注册了不同内容且未显式 overwrite，返回 `conflict`，不存储新文件。
3. **声明的 supersede**：frontmatter 声明替换已注册来源时返回 `supersede_declared`，要求用户选择替换或保留并存。
4. **版本兄弟检测**：正文 fingerprint 相似度达到 `SIMILAR_LOW` 时返回 `version_sibling`；`allow_sibling=true` 是用户确认并存的信号。

PDF/DOCX/XLSX 等在版本门控前于内存转换成 Markdown，使相似度检测覆盖二进制内容；只有所有门控通过后才写 `.converted.md` sidecar，blocked import 不留下孤儿 sidecar。转换失败 fail-open。未注册同名文件已存在时，新文件使用 mtime 派生的 6 位 hash 后缀，保留旧文件。

ADR-0018 引入 markitdown 转换链：`_convert_to_markdown` 在版本门控前于内存完成转换，转换文本参与相似度 fingerprint；门控全部通过后才把 sidecar 落盘到 raw 文件旁（sidecar 名跟随最终 dest_name，含 hash 后缀冲突场景），registry 记录 `derived_text` 与 `convert_error`。撤回时（ADR-0018）sidecar 与 raw 文件一起移入 `.trash`，不留孤儿派生物。

### Business Constraints

- 字节重复来源不得静默跳过或换名存储。 (confidence: 0.99)
  > Evidence: duplicate 分支返回 `requires_user_confirmation: True`，并禁止 `overwrite=true` 时使用不同 name — `codewiki/mcp/tools/source_ingest.py:525-576`。
- 版本门控通过前不得写 converted sidecar。 (confidence: 0.96)
  > Evidence: sidecar 在所有 gates 通过后才落盘 — `codewiki/mcp/tools/source_ingest.py:767-778` 明确此顺序。
- raw Markdown 必须带 OKF frontmatter。 (confidence: 0.94)
  > Evidence: `_ensure_source_frontmatter(dest_path, name, description, output_dir)` — 无 frontmatter 的 `.md` 注入 `type: Source`、`status: stable`。
- 覆盖旧来源必须移入 `.trash`，不得直接删除。 (confidence: 0.95)
  > Evidence: `_retire_registered_file()` 与 overwrite 路径将旧 raw 文件移至 `.trash` — 保留可恢复副本。
- 撤回时 converted sidecar 必须与 raw 文件一起退役。 (confidence: 0.96)
  > Evidence: ADR-0018 retract 路径按 `derived_text` 定位 sidecar 并移入 `.trash` — 不留孤儿派生物。

## Retraction and Conflicts

`handle_retract_source` 支持两种模式：

- `flag_stale`（默认）：registry 标为 `retracted`，保留文件，引用页面由 lint 报 stale source。
- `remove_refs`：raw 文件与 converted sidecar 移入 `.trash`，清理正文 `[^src:...]`、`[^name]` 和 frontmatter 引用。

`dry_run=true` 只报告将移动的文件和待清理引用数量，不修改 registry。日志与搜索索引刷新是 best-effort。

冲突案例位于顶层 `conflicts/`，不进入知识索引。case 状态只有 `open | resolved`；claimants 必须恰好是两个不同页面。同一 pair 或 `group_key` 已有 open case 时返回 `exists`。裁决动作是 `keep_a`、`keep_b`、`coexist`、`reject`；前两者复用 `_apply_status_to_file()` 将败方置 `deprecated`，后两者保持双方内容不变。

### Business Constraints

- 撤回默认只标记，不删除文件。 (confidence: 0.97)
  > Evidence: `mode = arguments.get("mode", "flag_stale")` — `codewiki/mcp/tools/source_ingest.py:865` 保留审计与 lint 信号。
- dry run 不得修改 registry 或文件。 (confidence: 0.98)
  > Evidence: dry_run 分支直接返回 `would_move_to_trash` 和 `would_clean_refs` — `codewiki/mcp/tools/source_ingest.py:879-893`。
- 冲突 case 必须恰好有两个不同 claimant。 (confidence: 0.97)
  > Evidence: claimants 数量与路径相等性在 flag 路径校验 — 防止把多源分歧误压缩成二选一。
- coexist 与 reject 不得修改双方知识状态。 (confidence: 0.95)
  > Evidence: 只有 `keep_a`/`keep_b` 调用 `_apply_status_to_file` 弃用败方 — 并存和误报解决是内容无关的裁决。

## Batch Ingestion, References, and Guides

`handle_batch_ingest` 支持 inline `items` 或 `items_file`，每项 `kind` 为 `note` 或 `source`，兼容 `type` 别名。项串行执行，单项失败不终止整批；`defer_push()` 把 N 次 push 抑制为批次边界一次。完整报告写 `.meta/batch_ingest_report.json`，MCP 响应只返回摘要和路径。

`crosslink.handle_list_dependencies` 从 session components 构建反向依赖，支持 `depends_on`、`depended_by`、`both`、`module_level` 和 `component_ids`。模块图聚合 component→module 索引并排除同模块边。high-impact 阈值来自 `schema.lint.high_impact_threshold`，默认 5，最多返回 20 个。完整结果写 workspace `dependencies.json`；超过 5000 边时提示调用方过滤。

`reference_index.rebuild_index` 以 Markdown 为内容真源，识别页面链接、显式 component id 和代码片段中的唯一 symbol。symbol 只有名称唯一时才自动映射，并保留历史映射。`classify_component_changes()` 将删除组件和同跨度唯一定位的重命名分类为 added/deleted/renamed。

`generate_reading_guide` 对组件依赖图计算 PageRank，默认输出 top 20 components 和 top 10 modules，写入带 OKF frontmatter 的 `wiki/reading-guide.md`。空图或无分数返回 None，异常记录 warning 后返回 None。

### Business Constraints

- 批量导入不得因单项失败丢弃整批结果。 (confidence: 0.96)
  > Evidence: `handle_batch_ingest` 串行处理且单项失败继续 — 完整报告保留逐项状态。
- 模块依赖图必须排除同模块边。 (confidence: 0.94)
  > Evidence: `_build_module_dependency_graph` 聚合时排除同模块边 — 模块图只表达跨模块耦合。
- 符号自动映射必须要求名称唯一。 (confidence: 0.97)
  > Evidence: `_unique_symbols()` 仅保留唯一 symbol 映射 — 避免同名类或函数错误回链。
- 大依赖结果必须使用文件侧信道。 (confidence: 0.93)
  > Evidence: 完整结果写 `dependencies.json`，MCP 返回摘要；`len(entries) > 5000` 时提示过滤 — 控制响应体积。

## Task Manager and Distillation

`task_manager` 的全部 handler 经 `@_task_handler` 装饰：session 解析与 output_dir 归一（含 ValueError → JSON error）在装饰器统一注入，被装饰函数签名变为 `func(arguments, store, session, output_dir)`，新增 handler 不再复制 6 行前奏。

身份解析升级为 `_current_identity(output_dir) -> (uid, source)`：repo-local 身份 pin 参与解析，因为环境派生 rung（APPDATA 缓存、git config）在 IDE 派生的 service-state MCP server 中不可用，否则同一个人会被拆成两个记忆分片。`source` 回显在工具响应中（身份可见性），漂移显式暴露而不是静默沉积新分片。

`distill_conversation` 移除了 `skip_memories` 参数：task_id 过滤的 catch-up 蒸馏不再有"只产经验笔记"的旁路，统一走双轨产出（notes + memories）。`skip_memories=True` 仅在响应中显式声明原因，不再作为可配置开关。

### Business Constraints

- task handler 的 session/output_dir 注入必须由装饰器统一完成。 (confidence: 0.97)
  > Evidence: `@_task_handler` 包装全部 handler，前奏不再逐个复制 — 漂移时只改一处。
- 身份解析必须让 repo-local pin 参与，防止 IDE 场景拆分记忆分片。 (confidence: 0.96)
  > Evidence: `_current_identity` 传入 output_dir 调用 `resolve_user_id` — 环境派生 rung 在 service-state server 中不可用。
- 身份来源必须回显在响应中。 (confidence: 0.95)
  > Evidence: `source` 字段随工具响应返回 — 漂移显式暴露，不静默沉积新分片。
- 蒸馏必须保持双轨产出，不得提供跳过任务记忆的旁路开关。 (confidence: 0.94)
  > Evidence: `skip_memories` 参数已删除，task 过滤 catch-up 统一双轨 — 任务记忆与经验笔记互补，不可偏废。

## Cross-References

- 页面写入、OKF 和 manifest 见 [MCP_Tools_DocWriter](./MCP_Tools_DocWriter.md)；本模块读取其产生的页面与元数据。
- 检索采纳、新鲜度、lint 和统计见 [MCP_Tools_Quality](./MCP_Tools_Quality.md)；本模块记录 hit，质量模块消费 hit/adopted/outcome。
- 中心化 repo 过滤与 provenance 见 [MCP_Tools_Workspace](./MCP_Tools_Workspace.md)；共享页范围不能脱离布局规则解释。
- 模块树、组件图和 symbol map 见 [MCP_Tools_Analysis](./MCP_Tools_Analysis.md)；引用索引和阅读指南以其为图输入。
- 笔记确认与蒸馏提示见 [MCP_Prompts](./MCP_Prompts.md)；draft、conflict 和 aggregation hint 都需要上层 Agent 按契约处理。
