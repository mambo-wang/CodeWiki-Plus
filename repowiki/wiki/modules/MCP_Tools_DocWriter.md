---
metadata:
  code_fingerprint: sha256:dd0ef33d1fdd60695014ad7f9dcd0761d95ede69bc67e417432e803fc802f38b
  resource: codewiki/mcp/tools/
type: Module
title: MCP Tools DocWriter 文档写入、变更计划与会话收尾
description: 将 Agent 生成的 Markdown 安全落入布局推导的 Wiki 目录，并维护 OKF 元数据、源码引用、页面清单、变更计划、任务账本和关闭时的派生索引。
tags: [mcp, documentation, okf, change-plan, manifest, job-ledger, mermaid, write-guard]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z }
status: stable
stale_after: 2027-02-28
sources:
  - { id: doc-writer, resource: "repo://codewiki/mcp/tools/doc_writer.py", title: "页面写入与编辑主流程" }
  - { id: change-plan, resource: "repo://codewiki/mcp/tools/change_plan.py", title: "确定性文档变更计划" }
  - { id: job-state, resource: "repo://codewiki/mcp/tools/job_state.py", title: "生成任务账本与恢复分级" }
  - { id: page-manifest, resource: "repo://codewiki/mcp/tools/page_manifest.py", title: "页面源码与证据指纹" }
  - { id: module-tree, resource: "repo://codewiki/mcp/tools/module_tree.py", title: "模块树保存与处理顺序" }
  - { id: page-router, resource: "repo://codewiki/mcp/tools/page_router.py", title: "页面路径解析与布局路由" }
  - { id: write-guard, resource: "repo://codewiki/mcp/tools/write_guard.py", title: "计划外写入观察与阻断" }
  - { id: close-session, resource: "repo://codewiki/mcp/tools/close_session.py", title: "会话关闭与缺失页收尾" }
  - { id: schema-generator, resource: "repo://codewiki/mcp/tools/schema_generator.py", title: "Wiki 文档约定生成" }
aliases: ["MCP_Tools_DocWriter"]
---

# MCP Tools DocWriter

本模块是 CodeWiki 的确定性落盘层：MCP 调用方提供页面内容和定位参数，模块决定真实目标路径、检查写入计划、修补 OKF frontmatter、校验 Mermaid、记录引用与源码指纹，再刷新日志、目录和搜索索引。生成语义由 LLM 决定，路径安全、覆盖策略、 provenance 合并和完成度判定由本模块执行。

## Architecture Overview

```mermaid
flowchart TD
    Call[write_doc_file or edit_doc_file] --> Resolve[按 session 与 workspace layout 推导输出目录]
    Resolve --> Guard[write guard 检查变更计划]
    Guard --> Existing{目标页面状态}
    Existing -->|新建| Build[生成或补丁 OKF frontmatter]
    Existing -->|共享池覆盖| Merge[合并 provenance]
    Existing -->|普通页面已存在| Reject[拒绝并要求 edit_doc_file]
    Build --> Mermaid[自动修复并校验 Mermaid]
    Mermaid --> Strict{strict 且仍有错误}
    Strict -->|是| Abort[删除临时产物并返回错误]
    Strict -->|否| Persist[加锁或原子写入]
    Persist --> Post[链接 引用 符号 证据 页面清单]
    Post --> Index[日志 目录 BM25 搜索索引]
    Index --> Notify[关联笔记复核提醒]
    Notify --> Push[best effort auto push]
    Tree[save_module_tree] --> Owed[计算叶优先处理顺序与 owed pages]
    Plan[build_plan] --> Ops[delete add replan update]
    Ops --> Guard
    Close[close_session] --> Gate[发布闸门 校验并回滚未通过页面]
    Gate --> Finalize[finalize change plan 与 finish job]
    Finalize --> Rebuild[重建索引 阅读指南 可选 HTML]
```

调用方不能靠传入 `output_dir` 选择任意写目录。`handle_write_doc_file` 通过 `resolve_output_dir(session, arguments)` 推导路径（`codewiki/mcp/tools/doc_writer.py:1446-1449`），页面路由再用 `candidate.relative_to(od)` 拒绝逃逸目标。这一分离让同一套 handler 同时服务 colocated 仓和 centralized 工作区。

## Component Responsibilities

| 组件 | 直接职责 |
|---|---|
| `doc_writer.handle_write_doc_file` | 新建或允许的共享池覆盖；frontmatter、Mermaid、guard 和写后副作用编排 |
| `doc_writer.handle_edit_doc_file` | `str_replace`、`insert`、`undo` 三种编辑；历史与引用重同步 |
| `doc_writer._build_okf_frontmatter` | 从 schema、页面类型、模块树、Git 和 source registry 生成 OKF 元数据 |
| `doc_writer._patch_existing_frontmatter` | 只补缺失键，保留已有值和无法解析的原始 frontmatter |
| `doc_writer._save_history` | 将编辑前快照追加到 `.meta/edit_history.json`，每文件最多 20 条 |
| `doc_writer._validate_mermaid` / `_auto_fix_mermaid` | 确定性语法检查与可自动修复错误处理 |
| `doc_writer._guard_page_write` / `_attach_write_guard` | 写入前评估 write guard，enforce 模式可阻断计划外写入 |
| `doc_writer._document_quality_warnings` | 文档质量警告（重复内容、深度不足等），observe-only |
| `doc_writer._find_doc_by_basename` | 按文件名定位文档，支持编辑入口的宽松解析 |
| `doc_writer._change_plan_info` | 读取 change plan 状态供写入响应回显 |
| `doc_writer.load_schema` | 严格/宽松加载 schema.yaml，strict 模式校验结构 |
| `doc_description.ensure_description` | 从正文导语补 description，供目录和检索摘要使用 |
| `change_plan.build_plan` | 对比新旧模块树、manifest 和 changed files，生成四类 operator |
| `change_plan.execute_deletions` | 安全执行计划内删除，阻止路径逃逸与跨 repo 分区误删 |
| `change_plan.finalize_plan` | 将未完成 operator 和仍缺失页面收敛为 failed 或 skipped |
| `job_state.start_job` / `decide_resume` | 持久化生成阶段、baseline、缺失页与 rebuild/partial/persisted 恢复级别 |
| `page_manifest.upsert_page_manifest` | 记录页面组件、源码文件、证据指纹、repo、producer 与 Git baseline |
| `module_tree.handle_save_module_tree` | 校验并保存模块树，产出 first snapshot、working copy 与叶优先顺序 |
| `page_router.resolve_doc_path` | 统一显式路径、page type 目录和 centralized repo 分区路由 |
| `schema_generator.generate_schema` | 推断项目约定并与已有 schema 合并，保留用户定制和注释 |
| `write_guard.evaluate_page_write` | 将实际写入映射到计划 operator；observe 警告、enforce 可阻断 |
| `close_session.handle_close_session` | 幂等关闭、发布闸门、缺失页扫描、计划/任务终态和派生页面重建 |
| `publish_gate.snapshot_owed_pages` | 在计划点（save_module_tree 后）记录欠下页面的尝试前镜像，按 (job_id, page_key) 幂等 |
| `publish_gate.validate_pages` | 客观校验：frontmatter 必需键、正文字节下限、页内退化 |
| `publish_gate.publish_or_rollback` | enforce 模式回滚未通过页面到尝试前镜像，撤销台账 written 记录并标记 degraded |
| `doc_writer._save_module_summary` | ticket 02：持久化模块 API 摘要到 .meta/module_summaries.json |
| `module_tree._build_dependency_summaries` | ticket 02：把依赖模块的持久化摘要注入 save_module_tree 响应（800/6000 字符上限） |
| `doc_update_notify.affected_notes` | 按模块关联找出需要复核的笔记，只提醒不改状态 |

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `handle_write_doc_file` | 8 | 5 | 路径、覆盖、frontmatter、Mermaid 与副作用顺序 |
| `build_plan` / `finalize_plan` | 6 | 4 | 确定性算子、固定顺序与未完成项终态 |
| `_build_okf_frontmatter` | 5 | 3 | 私有字段折叠、证据来源与 Git 降级 |
| `handle_edit_doc_file` | 5 | 4 | 三种编辑、历史上限、禁止侵入 frontmatter |
| `decide_resume` / `finish_job` | 5 | 3 | baseline 变化强制 rebuild，缺失页导致降级 |
| `upsert_page_manifest` | 4 | 3 | 文件与证据指纹决定页面过期 |
| `handle_save_module_tree` | 4 | 2 | 叶优先、未知组件和未分配组件校验 |
| `evaluate_page_write` | 3 | 3 | 计划映射失败在 enforce 下阻断 |
| `handle_close_session` | 4 | 3 | 重复关闭幂等，缺失页与算子决定 degraded |
| `generate_schema` | 3 | 2 | 默认约定与用户 schema 合并 |

## Write and Edit Contracts

### 写入入口

`handle_write_doc_file(arguments, store)` 的关键输入是 `session_id`、`filename`、`content`、`page_type`、`module_name`、`component_ids` 和 `strict`。返回 JSON 描述落盘路径、摘要、源码引用、Mermaid 结果、写后动作和可能的错误。

- 普通页面已存在时返回 `File already exists ... Use edit_doc_file to modify it.`（`codewiki/mcp/tools/doc_writer.py:1517`）。
- centralized 共享池页面允许后写覆盖，但 `merge_provenance()` 合并旧、新和当前 repo 来源（`codewiki/mcp/tools/doc_writer.py:1586-1591`），避免最后一次写入抹掉其他仓 provenance。
- `strict=True` 时，自动修复后仍存在 Mermaid 错误会删除文件并返回 `Mermaid validation failed in strict mode`（`codewiki/mcp/tools/doc_writer.py:1608-1616`）。
- 默认非 strict 模式保留自动修复结果；校验失败不必然阻断，但结果中会暴露 Mermaid 状态。

### 编辑入口

`handle_edit_doc_file` 的 `command` 只接受三种语义：

| 命令 | 输入 | 约束与结果 |
|---|---|---|
| `str_replace` | `old_string`、`new_string`、`replace_all` | 优先只在正文查找，避免误改 frontmatter；未找到即报错 |
| `insert` | `position`、`content` | 禁止向 YAML frontmatter 插入内容；按头部、尾部或锚点定位 |
| `undo` | 无新正文 | 从 `.meta/edit_history.json` 恢复最近快照，并尝试修复损坏拼接 |

编辑完成后重新执行 `_locked_transform(doc_path, _resync_source_refs)`（`codewiki/mcp/tools/doc_writer.py:2023-2024`）。因此正文新增或删除 `[^src:name:range]` 后，`source_refs`、`chunk_refs` 与 OKF `sources` 不应停留在旧状态。

## OKF Frontmatter Generation

`_build_okf_frontmatter` 不是简单拼接调用方字段，而是重建页面生命周期和证据关系：

1. 无 frontmatter 时生成完整 OKF；已有 frontmatter 走 `_patch_existing_frontmatter`，只补缺失键。
2. 模块页从模块树收集源码文件，但 `sources` 最多取排序后的前 5 个（`codewiki/mcp/tools/doc_writer.py:508`）。
3. `generated_from` 优先使用短 Git SHA；Git 不可用时退化为时间戳标识。
4. 私有字段折叠到 `metadata:`，完整 `components` 不落盘，只保留 `component_count`，控制页面体积。
5. 扫描 `[^src:name]`、`[^src:name:start-end]` 与已注册 bare footnote，形成 `source_refs`、`chunk_refs` 和 `sources`。
6. `stale_after` 由 `conventions.default_stale_days` 计算，默认 90 天（`codewiki/mcp/tools/doc_writer.py:274-283`）。

### Business Constraints

- 已有 frontmatter 的字段不得被自动生成值静默覆盖。 (confidence: 0.95)
  > Evidence: `_patch_existing_frontmatter()` 的语义是只补缺失键；YAML 无法解析时原样返回 — 保留用户手工元数据比自动整齐更重要。
- 页面源码清单必须设上限，防止大模块把 OKF frontmatter 撑成巨型文件列表。 (confidence: 0.93)
  > Evidence: `return sorted(files)[:5]` — `codewiki/mcp/tools/doc_writer.py:508` 明确截断为 5 个来源。
- 非共享池页面不得通过 write 入口覆盖。 (confidence: 0.97)
  > Evidence: `{"error": f"File already exists: {filename}. Use edit_doc_file to modify it."}` — `codewiki/mcp/tools/doc_writer.py:1517` 将新建与编辑分成不同契约。
- 共享池覆盖必须合并 provenance，而非采用最后一次写入。 (confidence: 0.96)
  > Evidence: `merged = merge_provenance(` — `codewiki/mcp/tools/doc_writer.py:1591` 在 centralized 共享页覆盖路径中调用。
- [candidate] 无法解析的 frontmatter 应保留原文并让后续 lint 报告问题，而不是由写工具猜测修复。 (confidence: 0.55)
  > Evidence: 解析失败时原样返回的行为有代码依据，但“应由 lint 报告”的产品意图未见直接实现；需维护者确认。

## Change Plan and Write Guard

`change_plan.py` 把模块树变化映射为四类 operator：

| operator | 触发条件 | 执行效果 |
|---|---|---|
| `delete_subtree` | 模块或页面从树中删除 | 删除对应页面/manifest 项，受路径边界保护 |
| `add_subtree` | 新模块或缺失页面 | 按父先子后顺序生成 owed page |
| `replan_subtree` | 源码文件变化或证据漂移 | 叶优先要求重新生成受影响子树 |
| `update_page` | 共享页、overview 等聚合内容变化 | 更新已有聚合页 |

固定执行顺序是 `delete → add (parent before child) → replan (leaf first) → update`（`codewiki/mcp/tools/change_plan.py:18`）。`build_plan` 是确定性纯函数；plan hash 排除状态和时钟字段，使同一输入得到稳定计划标识。plan 自带 basis 四元组（base_commit、code_fingerprint、schema_fingerprint、changed_files_digest，`codewiki/mcp/tools/basis.py:32`）；重放时 basis 不匹配则算子重新进入 pending（D5 重放闸门）。

`execute_deletions()` 不盲信计划中的路径。它自行解析目标并检查 output_dir 边界与 centralized repo 分区，防止旧计划或手工篡改计划删到其他仓页面。`finalize_plan()` 在关闭阶段把仍缺失的 pending 页标为 `failed`，其余未执行项标为 `skipped`，避免关闭后仍显示“一切待办”。

`write_guard.evaluate_page_write` 把实际页面映射到预期 operator。observe 模式只记录计划外写入；enforce 模式可拒绝。enforce 下若页面路径存在但无法映射到合法计划，应视为阻断而不是继续写。

### Business Constraints

- 计划执行顺序不得由调用方随机决定。 (confidence: 0.97)
  > Evidence: `Execution order is fixed — delete → add (parent before child) → replan` — `codewiki/mcp/tools/change_plan.py:18` 固定依赖顺序。
- 计划哈希不得包含状态或时钟，否则同一逻辑计划每次比较都会变化。 (confidence: 0.93)
  > Evidence: `compute_plan_hash` 的设计说明明确排除状态和时钟字段 — 保持计划身份稳定。
- 删除必须由执行器再次校验，不能仅信任计划生成结果。 (confidence: 0.94)
  > Evidence: `execute_deletions()` 自行执行删除并检查路径逃逸、中心化分区 — 计划文件属于可持久化输入，存在损坏或篡改可能。
- 收尾不得把未执行算子留在 pending。 (confidence: 0.96)
  > Evidence: `finalize_plan` 将仍缺失的 pending 页标 `failed`，其余未执行项标 `skipped` — 关闭后任务状态必须可判定。
- [candidate] enforce 模式应作为 CI 或无人值守生成的默认值。 (confidence: 0.4)
  > Evidence: 当前 schema 支持 observe/enforce，但未见强制默认值；是否默认 enforce 属部署策略。

## Job Ledger and Resume

Job ledger 记录分析到收尾的阶段：`analyzing → analyzed → planned → generating → finalizing → done`，另有 `degraded`、`failed`。`done` 与 `failed` 是终态（`codewiki/mcp/tools/job_state.py:50`）。

`decide_resume` 的输入包括当前 job、baseline、计划与磁盘缺失页；job 在 `analyze_repo` 开头采样 basis 三元组（base_commit、code_fingerprint、schema_fingerprint，`codewiki/mcp/tools/basis.py:28`），baseline 变化即 basis 漂移：

| 条件 | resume tier | 含义 |
|---|---|---|
| 无 job、job 已终态、baseline 变化 | `rebuild` | 不能沿用旧任务，重新生成 |
| 有缺失页 | `partial` | 保留已完成产物，只补缺失部分 |
| 其他 | `persisted` | 使用已持久化结果继续 |

账本读写采用 fail-open：损坏 ledger 会记录问题并降级，不阻断正常生成。`finish_job` 则根据缺失页和未完成 operator 将最终任务标记为 `degraded`，只有完成度满足条件才进入 `done`。

### Business Constraints

- baseline 变化后不得继续使用旧任务状态。 (confidence: 0.97)
  > Evidence: `decide_resume` 将 baseline 变化归为 `rebuild` — 旧页面可能基于不同源码快照。
- 有缺失页的恢复只能是 partial，不能宣称完整完成。 (confidence: 0.96)
  > Evidence: 缺失页判断位于 baseline/终态判断之后，返回 `partial` — 保留可复用产物但不掩盖缺口。
- 账本损坏不得使生成入口不可用。 (confidence: 0.92)
  > Evidence: `job_state` 的读写按 fail-open 设计 — ledger 是辅助恢复状态，不是页面内容真源。
- 任务进入 done 前必须检查页面与 operator 完成度。 (confidence: 0.95)
  > Evidence: `finish_job` 结合 missing pages 和未完成 operator 产生 `degraded` — 防止假完成。

## Page Manifest and Module Tree

[Page](../../../codewiki/src/store.py) manifest 是页面级源码事实索引，位于 `<output_dir>/.meta/page_manifest.json`。每条记录包含 `git_head`、`components`、`files`、`source_fingerprint`、`repo`、`producer`、`written_at`。

- `compute_source_fingerprint()` 聚合 `sources[].content_hash`；源码内容变化会推动页面过期。
- `compute_code_fingerprint()` 哈希 `module_tree.json + symbol_map.json`，用于识别图谱结构变化。
- `detect_stale_pages()` 在引用文件变化或证据指纹漂移时返回过期页面。
- manifest 只负责事实和判定，不自动重写页面内容。

`module_tree.handle_save_module_tree` 先校验未知 component id 和未分配 component，再保存 first snapshot 与 working copy。`_get_processing_order()` 产生 leaf-first 顺序。存在 change plan 时只把 pending page 记为 owed；无计划时记录全部模块与 overview。clustering validation 是 observe-only，不会因质量评分拒绝保存。

ADR-0020（决策 3）后，`save_module_tree` 读取被替换的旧树并与新树对比，把组件 diff 保存到会话（`component_changes`），后续 `write_doc_file`/`edit_doc_file` 的 write guard 与页面归因直接消费该 diff，无需保留第二份完整旧图。`_change_plan_info` 在保存时记录计划页面集，供 job ledger 与写入响应回显。

### Business Constraints

- 页面是否过期必须由源码或证据指纹驱动，不能只看页面文件 mtime。 (confidence: 0.96)
  > Evidence: `compute_source_fingerprint` 聚合 `sources[].content_hash`，`detect_stale_pages` 比较引用文件与指纹 — 页面未编辑不代表知识仍有效。
- 模块树保存前必须拒绝未知 component id。 (confidence: 0.95)
  > Evidence: `_validate_module_tree()` 检测未知 component id 和未分配 component — 防止后续页面归因失真。
- 叶模块必须先于聚合模块处理。 (confidence: 0.97)
  > Evidence: `_get_processing_order()` 产生 leaf-first 顺序 — overview 需要消费已生成的叶模块结果。
- clustering 质量信号不得阻断保存。 (confidence: 0.93)
  > Evidence: clustering validation 为 observe-only — 诊断与正确性校验分离。
- 保存模块树时必须读取被替换的旧树来计算组件 diff。 (confidence: 0.96)
  > Evidence: ADR-0020 决策 3 — save 读取旧树对比新树，write guard 与页面归因消费该 diff，无需第二份完整旧图。
- [candidate] manifest 缺失时应自动全量重建而不是忽略过期。 (confidence: 0.5)
  > Evidence: 读取与保存逻辑存在，但缺失 manifest 的产品恢复策略需结合调用方确认。

## Routing, Schema, and Closing

`page_router.resolve_doc_path` 支持显式 `wiki/...` 路径、按 page type 路由和 centralized repo 分区。`compute_link_path` 为跨目录页面生成相对链接；系统文件不能作为普通业务页面写入。

`schema_generator._get_defaults()` 设置 `min_leaf_doc_lines=200`、`max_overview_doc_lines=300`、`auto_crosslink=True`、`okf_frontmatter=True`、`default_stale_days=90`。Git 同步默认 advisory，`auto_push=False`、`auto_stage=True`。发布闸门默认 `publish: {mode: enforce, min_page_bytes: 200}`（S2-B，`codewiki/mcp/tools/schema_generator.py:41`）。生成 schema 时与已有 YAML 合并，保留用户自定义内容和注释。

`handle_close_session` 在无活动 session 且未传 `force` 时返回 `already_closed`（`codewiki/mcp/tools/close_session.py:166-170`）。正常关闭会：

1. finalize change plan 并 finish job；
2. 扫描未确认文档，返回 `draft_pending`；
3. 重建 index、月度日志、BM25 与 reading guide；
4. 可选生成 HTML export 和 AGENTS.md；
5. 缺失页或未完成 operator 使 job 进入 `degraded`。

### Business Constraints

- 重复关闭必须幂等，不能重复刷新或改写全部页面。 (confidence: 0.98)
  > Evidence: `if already_closed and not force:` 返回 `status="already_closed"` — `codewiki/mcp/tools/close_session.py:167-170`。
- 默认自动推送必须关闭，Git 写入只能 advisory 或显式启用。 (confidence: 0.94)
  > Evidence: schema 默认 `auto_push=False`、`auto_stage=True`，git sync 为 advisory — 避免文档工具隐式改变远端。
- 关闭结果必须暴露未确认草稿。 (confidence: 0.93)
  > Evidence: `resp["draft_pending"]` 来自 `_scan_draft_docs` — 草稿确认闸门不能在会话收尾时被隐藏。

## Side Effects and Failure Boundaries

写后动作按顺序执行：wikilink 转 Markdown、Mermaid 校验、wiki-link 注入、crosslink、evidence、symbol link、page manifest、code fingerprint、index/log、BM25 更新、关联笔记提醒、auto push。多数索引、日志和推送动作是 best-effort；它们失败会记录或降级，但不回滚已写入页面。

需要区分三类失败：

| 失败类型 | 是否落盘 | 调用方应做什么 |
|---|---|---|
| 路径非法、页面冲突、guard enforce 拒绝 | 否 | 修正参数或计划，不要原样重试 |
| strict Mermaid 校验失败 | 临时文件被删除 | 修复图语法后重新提交 |
| 写后索引/日志/推送失败 | 主页面通常已落盘 | 读取返回的降级信息，单独重建或重试副作用 |
| consolidate 之外的任务状态不完整 | 页面可能存在 | 用 missing pages 与 plan summary 判定恢复级别 |
| 发布闸门回滚（enforce） | 未通过校验的页面恢复尝试前镜像 | 补齐后可续跑；job 处于 degraded |

## Cross-References

- 页面内容来源与仓库分析见 [MCP_Tools_Analysis](./MCP_Tools_Analysis.md)；本模块消费其 module tree、component diff 与 analysis metadata。
- 检索与索引消费见 [MCP_Tools_Knowledge](./MCP_Tools_Knowledge.md)；写入后的 BM25、source registry 和引用索引在该模块读取。
- 质量检查与证据漂移见 [MCP_Tools_Quality](./MCP_Tools_Quality.md)；lint、stale evidence 和 adoption 不直接修改本模块页面。
- 输出目录、provenance 和 centralized 分区见 [MCP_Tools_Workspace](./MCP_Tools_Workspace.md)；写路径与 workspace membership 必须一致。
- 笔记确认与任务记忆流程见 [MCP_Prompts](./MCP_Prompts.md)；`draft_pending` 是提示，不替代确认动作。
