---
type: Module
title: MCP Cache SQLite 图缓存、增量检测与检索索引
description: 持久化组件、依赖、路由、文件指纹与搜索索引，提供懒加载组件存储、Git/指纹增量检测和带图扩展的 BM25 检索。
metadata:
  resource: codewiki/mcp/cache.py
tags: [sqlite, cache, incremental-analysis, lazy-loading, bm25, search-index, wiki-links]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z }
status: stable
stale_after: 2027-02-28
sources:
  - { id: cache, resource: "repo://codewiki/mcp/cache.py", title: "SQLite 缓存与检索实现" }
  - { id: session, resource: "repo://codewiki/mcp/session.py", title: "缓存消费者与恢复入口" }
  - { id: analysis, resource: "repo://codewiki/mcp/tools/analysis.py", title: "增量分析调用方" }
  - { id: watch, resource: "repo://codewiki/mcp/tools/watch.py", title: "指纹轮询调用方" }
---

# MCP Cache

`cache.py` 将一次仓库分析转换为可跨进程复用的 SQLite 快照，并在同一数据库中维护组件依赖、文件指纹、搜索文档、词项、符号、Wiki 链接和路由。`LazyComponentStore` 让查询阶段只反序列化元数据，按 ID 访问时再加载完整 `Node`，避免整图源码常驻内存。

## Architecture Overview

```mermaid
flowchart TD
    Analyzer[DependencyGraphBuilder] --> Insert[batch_insert_components]
    Insert --> Components[(components)]
    Insert --> Dependencies[(dependencies)]
    Insert --> Routes[(routes)]
    Files[仓库文件] --> Fingerprint[SHA256 与 mtime size]
    Fingerprint --> FP[(file_fingerprints)]
    Meta[(repo_meta)] --> Fresh{组件数大于零?}
    Fresh -->|是| Detect[detect_changes]
    Detect --> Git[Git 提交与工作树差异]
    Detect --> Fallback[文件指纹扫描]
    Git --> Changed[changed_files]
    Fallback --> Changed
    Changed --> Analyzer
    Docs[Wiki Markdown 与笔记] --> Rebuild[rebuild_search_index]
    Rebuild --> SearchDocs[(search_index)]
    Rebuild --> Tokens[(search_token_index)]
    Rebuild --> Stats[(search_stats)]
    Query[search 查询] --> BM25[BM25 与权重]
    SearchDocs --> BM25
    Stats --> BM25
    BM25 --> Graph[链接图 BFS 扩展]
    Links[(wiki_links)] --> Graph
    Graph --> Results[最多 20 条结果]
    Components --> Lazy[LazyComponentStore LRU]
```

数据库连接使用 `check_same_thread=False`、30 秒超时、WAL 和 `synchronous=NORMAL`。缓存是否“新鲜”由组件数量决定，不由时间戳决定；文件是否变化才走 Git 或指纹判断。

## Component Responsibilities

| 组件 | 职责 |
|---|---|
| `AnalysisCache` | 建表/迁移、组件与依赖 upsert、文件变更检测、搜索和链接图查询 |
| `ComponentMeta` | 不携带源码的组件元数据，可重建完整 `Node` |
| `LazyComponentStore` | 元数据迭代、按 ID 懒加载、默认 500 项 LRU、单项失效 |
| `default_cache_db` | 按普通/集中式布局返回每仓库数据库路径 |
| `analysis_meta_dir` / `resolve_analysis_meta_file` | 定位分析 JSON，并兼容旧 `meta_resolve` 名称 |
| `_hash_file` / `_fp_detect` | 流式计算文件 SHA-256，比较 mtime、大小和内容指纹 |
| `_detect_git_changes` | 汇总提交范围、暂存、未暂存和未跟踪文件 |
| `rebuild_search_index` / `update_search_doc` | 建立或局部更新检索文档、词项、统计与链接 |
| `_extract_wiki_links` | 解析 wikilink 与本地 Markdown 链接，构建无向图 |

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `AnalysisCache` | 8 | 4 | 缓存路径、增量语义、索引一致性和检索边界 |
| `LazyComponentStore` | 3 | 1 | 元数据与源码分离，LRU 容量固定 |
| `detect_changes` | 4 | 3 | Git 与指纹双路径，删除必须幂等 |
| `search` | 5 | 3 | BM25 权重、技能隔离、图扩展与结果上限 |
| `graph_expand` 种子上限 | 2 | 1 | `candidate_limit=None` 时种子集受 `_MAX_UNBOUNDED_SEEDS=500` 防御上限约束 |
| `update_search_doc` | 2 | 1 | 删除与内容更新时间语义不同 |
| `_extract_wiki_links` | 2 | 1 | 仅本地链接，忽略自环 |

## Persistence Model

核心表及职责：

| 表 | 内容与关键约束 |
|---|---|
| `repo_meta` | 仓库级键值；旧 `output_dir` 不作为缓存真源 |
| `components` | 组件元数据、源码、结构签名、文件路径与行范围 |
| `dependencies` | caller 到 callee 的依赖边 |
| `file_fingerprints` | mtime、大小和 SHA-256，用于无 Git 降级检测 |
| `search_index` | 文档路径、标题、正文、片段、authority、usage heat |
| `search_token_index` | 文档词项与频率，支撑 BM25 |
| `search_stats` | 文档频率、平均文档长度、索引构建时间 |
| `symbols` | 符号到组件/文件映射 |
| `wiki_links` | 文档间有向链接，查询时按无向图扩展 |
| `routes` | 路由协议、方法、路径、组件与框架元数据 |

普通布局数据库为 `<repo>/.codewiki/analysis_cache.db`；集中式成员为 `<workspace>/.codewiki/<repo>/analysis_cache.db`。普通布局分析元数据在 `<output_dir>/.meta`，集中式成员在 `<workspace>/.codewiki/<repo>`。

`ComponentMeta.to_node(source_code="", docstring="")` 从持久化字段重建 `Node`。`LazyComponentStore.__getitem__` 未命中 LRU 时读取 SQLite；迭代仅产生元数据，不会把整图源码全部加载。默认 LRU 为 500，`invalidate(id)` 可单独驱逐。

## Incremental Data Flow

### Git 检测

当仓库可用 Git 且存在分析基线时，`detect_changes` 合并：

1. 上次分析提交到当前 HEAD 的 diff；
2. 暂存区相对 HEAD 的 diff；
3. 工作区相对暂存区的 diff；
4. 未跟踪文件。

过滤 `.codewiki/` 以避免分析产物触发循环更新。路径统一为正斜杠并转仓库相对路径；已经确认删除且从缓存移除的路径不会持续报告。基线不可达或 Git 不可用时退回指纹检测。

### 指纹检测

`_hash_file` 以 1 MiB 块流式计算完整文件 SHA-256。扫描跳过隐藏目录及常见依赖/构建目录；比较 mtime 和大小可快速排除未变文件，必要时再读内容。Go 的 `go.mod`、Dart 的 `pubspec.yaml` 等清单会作为语言级语义变化处理。

增量写入只 upsert 变化组件，并删除/重建这些组件的出边；未变化组件及其入边保留。若恢复的缓存节点源码为空，插入时尽量沿用旧的源码哈希，避免结构重建造成伪内容变化。

### 删除与路径匹配

`remove_by_file` 支持精确路径、斜杠规范化、相对路径和带目录的后缀匹配。后缀匹配要求路径包含目录层级，减少 basename 相同造成的误删。文件指纹行在确认删除后移除，watch 下一次轮询因此保持幂等。

## Search and Link Graph

索引范围包括 Wiki 页面、根 Markdown、notes、草稿区 `SKILL.md` 和 `raw/sources` 文本。重建时移除生成的 crosslinks 区，避免导航文本污染词频；完整重建由 sidecar lock 跨进程串行化。

检索流程：

1. 对查询分词，并应用 ontology/同义词扩展；
2. 从 `search_token_index` 计算 BM25；
3. authority 与 usage heat 作为乘数；
4. 应用标题匹配下限，notes 的标题命中获得额外保底；
5. 通过 Wiki 链接图做无向 BFS 扩展，默认衰减 0.5；
6. 截取最多 300 字符片段，返回最多 20 条结果。

默认分数阈值为 0.1，可返回估算 token 数。技能文档进入索引以支持 lint，但始终从搜索召回中排除，防止未确认行为指令被当作知识引用。

`update_search_doc` 会移除已消失文档、更新文档和词项行。内容变化刷新 `index_built_at`，纯删除不刷新时间戳。链接解析支持 `[[target|alias]]` 和 `[text](path.md)`，忽略 HTTP 外链，按 stem、标题、slug 和相对 `../` 路径解析，且不写自环。

## Interface Contracts

- `AnalysisCache.is_fresh()`：仅表示组件数大于零，不证明仓库当前无变化。
- `batch_insert_components(..., incremental=True)`：调用方负责先移除变更文件的旧组件；缓存不自行推断完整 diff。
- `get_all_metas()`：返回不含完整源码的 `ComponentMeta`，适合构建 session。
- `detect_changes()`：返回变更文件及方法信息；无变化仍需由分析层决定复用响应。
- `rebuild_search_index()`：重建可覆盖跨进程并发；单文档写路径使用 `update_search_doc`。
- `search(...)`：结果受阈值、默认 20 条上限和技能隔离约束，不等于原始文件搜索。

## Business Constraints

### `AnalysisCache`

- 输出目录不得作为跨会话缓存真源（confidence: 0.97）
  > Evidence: 旧 `output_dir` meta 行被忽略，路径由当前布局函数计算 — 防止迁移后的知识库写回失效路径。
- 新鲜度必须至少存在一个组件（confidence: 0.95）
  > Evidence: `is_fresh` 判断组件计数 `> 0` — 空缓存不能用于免分析复用。
- 增量依赖写入只处理变更组件的出边（confidence: 0.93）
  > Evidence: upsert 后按 changed components 删除并重建 outgoing dependencies — 保留未变化子图，降低写放大。
- 搜索重建必须跨进程串行（confidence: 0.92）
  > Evidence: sidecar lock 包围完整索引重建 — 避免两个 MCP 进程同时覆盖统计和词项。
- SQLite 必须启用 WAL（confidence: 0.91）
  > Evidence: 连接初始化执行 `PRAGMA journal_mode=WAL` — 支持读写并发并降低锁争用。

### `detect_changes`

- Git 检测必须包含未跟踪文件（confidence: 0.95）
  > Evidence: 提交、暂存、未暂存 diff 后追加 untracked 集合 — 新文件不能等到提交才进入分析。
- Git 不可用或基线不可达时必须退回指纹检测（confidence: 0.94）
  > Evidence: 检测分支在无 repo/无 baseline 时调用 `_fp_detect` — 非 Git 仓库仍可增量分析。
- 已删除文件不得在后续轮询重复出现（confidence: 0.92）
  > Evidence: 检测时对照现存文件并清理已确认删除的缓存记录 — 保证 watch 幂等。

### `LazyComponentStore`

- 迭代不得触发全量 [Node](../../../codewiki/src/be/dependency_analyzer/models/core.py) 反序列化（confidence: 0.96）
  > Evidence: 迭代产生 `ComponentMeta`，完整读取集中在 `__getitem__` — 控制大仓库内存峰值。
- LRU 未命中必须能从 SQLite 恢复完整 [Node](../../../codewiki/src/be/dependency_analyzer/models/core.py)（confidence: 0.95）
  > Evidence: `__getitem__` 在缓存缺失时读取组件行 — 淘汰不改变查询结果。

### `search`

- 技能文档不得进入召回结果（confidence: 0.98）
  > Evidence: 结果过滤显式排除 skill 路径 — 索引用于检查，不代表行为指令已确认。
- 图扩展必须忽略方向并使用衰减（confidence: 0.9）
  > Evidence: BFS 同时遍历入边和出边，默认 decay 为 0.5 — 相关知识发现不依赖链接书写方向。
- 单次结果最多 20 条且片段最多 300 字符（confidence: 0.93）
  > Evidence: 检索上限和 snippet 截断常量 — 控制 MCP stdio 输出体积。

### `update_search_doc`

- 删除文档不刷新索引构建时间（confidence: 0.88）
  > Evidence: 时间戳更新仅位于内容更新分支 — 将“内容重建”与“删除维护”区分。

## Boundaries and Exceptions

- 缓存写入失败在分析层通常是非致命的：本次仍可使用内存图，但跨进程恢复能力下降。
- `is_fresh` 与 `no_changes` 不等价，调用方必须继续执行 Git/指纹检测。
- 搜索索引是 Markdown/文本检索，不执行源码语义搜索；CBM 增强由 registry 后处理完成。
- 链接解析只处理本地文件，不访问 HTTP URL，也不保证所有相对链接都对应已存在页面。
- 指纹扫描依赖文件系统元数据；mtime/大小未变但内容被刻意保留元数据篡改的情况，可能需强制重建确认。

## Cross-References

- [MCP_Core](MCP_Core.md)：`SessionStore` 创建共享缓存并执行 TTL 淘汰和跨进程恢复。
- [MCP_Tools_Analysis](MCP_Tools_Analysis.md)：`handle_analyze_repo` 使用变更检测、组件 upsert、元数据和搜索索引。
- [MCP_Tools_Dependency](MCP_Tools_Dependency.md)：查询 handler 通过 `LazyComponentStore` 读取组件与依赖。
- [MCP_Prompts](MCP_Prompts.md)：不直接访问 SQLite，但生成文档的 schema 与布局约定决定索引输入。
