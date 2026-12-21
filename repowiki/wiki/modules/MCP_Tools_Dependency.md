---
type: Module
title: MCP Tools Dependency 组件读取、影响分析与跨服务查询
description: 提供组件索引、源码切片、仓库文件浏览、依赖爆炸半径和跨服务拓扑查询，并通过会话懒加载与结果侧通道控制 MCP 输出。
metadata:
  resource: codewiki/mcp/tools/
tags: [dependency-analysis, blast-radius, source-reader, cross-service, mcp-tools, workspace-result]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z }
status: stable
stale_after: 2027-02-28
sources:
  - { id: component-list, resource: "repo://codewiki/mcp/tools/component_list.py", title: "组件索引与按文件摘要" }
  - { id: code-reader, resource: "repo://codewiki/mcp/tools/code_reader.py", title: "组件源码切片读取" }
  - { id: file-viewer, resource: "repo://codewiki/mcp/tools/file_viewer.py", title: "仓库文件与目录浏览" }
  - { id: file-param, resource: "repo://codewiki/mcp/tools/file_param.py", title: "大参数文件读取" }
  - { id: impact, resource: "repo://codewiki/mcp/tools/impact.py", title: "传递依赖影响分析" }
  - { id: cross-service, resource: "repo://codewiki/mcp/tools/cross_service.py", title: "跨服务拓扑查询" }
  - { id: workspace-result, resource: "repo://codewiki/mcp/tools/workspace_result.py", title: "会话解析与结果落盘" }
  - { id: schema-sync, resource: "repo://codewiki/mcp/tools/schema_sync.py", title: "schema.yaml 默认值同步" }
---

# MCP Tools Dependency

本模块是组件图和跨服务拓扑的查询门面。`list_components`、`read_code_components`、`view_repo_file` 为文档生成提供精确输入；`analyze_impact` 计算依赖传播；`query_cross_service` 读取工作区拓扑。所有会话型工具经 `resolve_session` 获取活跃或 SQLite 恢复的会话，避免每次查询重新分析仓库。

## Architecture Overview

```mermaid
flowchart TD
    Agent[IDE Agent] --> List[list_components]
    Agent --> Read[read_code_components]
    Agent --> View[view_repo_file]
    Agent --> Impact[analyze_impact]
    Agent --> Cross[query_cross_service]
    List --> Resolve[resolve_session]
    Read --> Resolve
    View --> Resolve
    Impact --> Resolve
    Resolve --> Active{内存 session?}
    Active -->|是| State[SessionState]
    Active -->|否且 repo_path| Restore[find_or_restore SQLite]
    Restore --> State
    State --> Lazy[LazyComponentStore]
    List --> Index[过滤与排序]
    Index --> Side[write_result]
    Read --> Disk[缓存源码缺失时读磁盘]
    Disk --> Sources[sources 目录]
    View --> Guard[resolve 与仓库边界校验]
    Guard --> Inline{超过 50000 字符?}
    Inline -->|是| ViewFile[工作区文件]
    Inline -->|否| Content[JSON content]
    Impact --> Graph[build_graph_from_components]
    Graph --> BFS[transitive_impact]
    BFS --> ImpactFile[impact_analysis.json]
    Cross --> Meta[工作区 repowiki/.meta]
    Meta --> Links[cross_service_links.json]
    Meta --> Routes[workspace_routes.json]
    Links --> Filter[all service method path trace]
    Routes --> Filter
```

查询结果通常写入 session 工作区，MCP 只返回文件路径和计数。该设计降低 stdio 负载，但调用方必须继续读取文件获取完整组件清单或影响明细。

## Component Responsibilities

| 组件 | 职责 |
|---|---|
| `handle_list_components` | 按文件前缀、类型、leaf 过滤组件，输出完整索引或文件摘要 |
| `handle_read_code_components` | 批量读取组件源码，懒加载 [Node](../../../codewiki/src/be/dependency_analyzer/models/core.py)，写 `.src` 文件 |
| `handle_view_repo_file` | 读取仓库内文件或列目录，限制路径穿越，大内容转工作区 |
| `read_param` / `read_json_param` | 支持 `<param>_file` 读取超大工具参数 |
| `handle_analyze_impact` | 组件/文件起点解析、传递影响、模块聚合与高风险组件 |
| `handle_query_cross_service` | 读取工作区拓扑，支持 all/by_service/by_method/by_path/trace |
| `resolve_session` | `session_id` 优先；否则用 `repo_path` 查找或恢复 |
| `write_result` | 将 dict/list/str 写工作区，返回 file 与 summary |
| `sync_schema_defaults` | 把安装默认值递归合并进既有 `schema.yaml`，只补缺失键、保留用户自定义值 |

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `handle_analyze_impact` | 6 | 3 | 起点校验、深度上限、模块聚合与高风险阈值 |
| `handle_view_repo_file` | 5 | 3 | 路径边界、截断顺序与大文件侧通道 |
| `handle_list_components` | 4 | 2 | 过滤语义、排序与结果文件模式 |
| `handle_read_code_components` | 3 | 2 | 懒加载、磁盘回退与部分失败 |
| `handle_query_cross_service` | 5 | 3 | 元数据路径回退、过滤校验与 trace 语义 |
| `read_param` | 2 | 2 | 文件参数优先，异常向调用方传播 |
| `resolve_session` | 3 | 2 | 会话优先级与跨进程恢复 |

## Component Index and Source Reading

### `list_components`

输入过滤条件：

- `file_prefix`：对 `relative_path` 做前缀匹配，统一反斜杠；
- `component_type`：精确匹配类型；
- `leaf_only=true`：只保留 `session.leaf_nodes` 中的 ID。

完整模式写 `component_list.json`，条目为 `{id, type, file}`，按 `(file, id)` 排序。摘要模式写 `component_summary.json`，按文件聚合 `count`、`types` 和 class-like 名称；class-like 集合为 class、interface、struct、enum、trait、protocol。摘要模式用于聚类，不包含依赖或源码。

返回体包含文件路径、total 或 total_files/total_components 和读取提示。启用 watch 时附加 `graph_stale`/`graph_sync`，未启用时不附加新鲜度声明。

### `read_code_components`

对每个 `component_ids`：

1. 从 `LazyComponentStore.get(cid)` 获取 [Node](../../../codewiki/src/be/dependency_analyzer/models/core.py)；
2. 优先使用 [Node](../../../codewiki/src/be/dependency_analyzer/models/core.py) 的 `source_code`；
3. 源码为空时按绝对 `file_path` 与行范围读取磁盘；
4. `strip()` 后写工作区 `sources/`；
5. 不存在 ID 进入 `not_found`，不阻断其他组件。

磁盘读取失败返回空字符串并记录 warning；行范围无效时可能回退读取整个文件。响应中的 `files` 是落盘文件名到组件 ID 的映射，`written` 为成功文件数。

### `view_repo_file`

`file_path` 相对 `session.repo_path` 解析后必须位于仓库根内，否则返回 outside repository 错误。目录模式返回排序后的名称、类型和文件大小。

文件读取使用 UTF-8 且替换非法字符。先应用正整数 `max_lines`，再检查 50,000 字符阈值；因此超大文件的前 N 行预览仍可保持较小。超过阈值时：

- 有工作区：写 `view_<净化相对路径>`，返回 `workspace_file`；
- 无工作区：截断内联 content 并附 notice。

响应始终尽可能给出 `total_lines`、`size` 和 `truncated`，便于调用方判断是否读取了完整内容。

## Dependency Impact Contract

`analyze_impact` 的起点可来自：

- `component_ids`：仅图中存在的 ID 生效，未知 ID 被忽略；
- `file_paths`：通过 `resolve_files_to_components` 展开为组件 ID。

没有任何有效起点时返回错误。`direction` 支持 `depended_by`、`depends_on`、`both`，默认 `depended_by`；`max_depth` 默认 10，上限 50；`include_paths=true` 时返回最短调用路径。

结果写入 `impact_analysis.json`：

- `affected_components`：组件 ID、名称、类型、文件、深度，可选 module 和 call_path；
- `module_impact`：按受影响数量降序的模块聚合，每模块组件列表最多 20 个；
- `high_risk_components`：受影响组件中直接依赖者数量至少 5 个，最多 20 个；
- `summary`：受影响总数、起点数、模块数、高风险数。

模块索引来自 `session.module_tree`，同名模块只保留首次写入的映射；无模块树时不生成 module 字段和模块聚合。高风险阈值是排序提示，不是语义风险证明。

## Cross-Service Query Contract

`query_cross_service` 不依赖 [SessionStore](../../../codewiki/mcp/session.py)，直接读取工作区 `.meta`。`workspace_path` 默认当前目录，元数据定位顺序为：

1. `<workspace>/repowiki/.meta`；
2. 旧 `<workspace>/workspace-wiki/.meta`；
3. 首个包含 `cross_service_links.json` 的非隐藏直接子目录的 `.meta`。

`filter_value` 为主参数，兼容 `repo_name` 和 `service` 别名。非 `all` 过滤必须提供非空值，否则返回错误，避免空子串匹配全部数据。

| filter_type | 行为 |
|---|---|
| `all` | 返回 links、routes 中未匹配 links 的 route、协议统计 |
| `by_service` | 服务名大小写不敏感匹配 client_repo/server_repo，并分 as_client/as_server |
| `by_method` | HTTP 方法大小写不敏感等值匹配；MQ 的 null method 安全处理 |
| `by_path` | path 前缀匹配，大小写不敏感 |
| `trace` | route_key 精确匹配，汇总 clients、servers 和 route_details |

links 文件损坏时返回读取错误；routes 损坏被忽略，因此 trace 可能只有 clients/servers 而没有 route_details。文件缺失时不主动运行分析，返回空集合。

## Parameter and Result Side Channels

`read_param(arguments, name)` 在存在 `<name>_file` 时读取该文件，否则返回内联值。文件路径可相对当前目录解析；实现注释虽要求绝对路径，但代码会将相对路径 `resolve()`。读取异常不捕获，由 handler 或 registry 统一处理。

`read_json_param` 接受已解析的 dict/list，也可将字符串按 JSON 解析。该机制用于模块树、文档正文等大参数，避免 MCP stdio 传输超长入参。

`write_result` 在 session 或 workspace 缺失时返回 `{"_inline": true, "data": data}`，不会假装已落盘。有工作区时，str 写文本，其他值写 JSON；`compact=True` 使用最小分隔符。响应只含 `file` 和调用方 summary，完整数据需读文件。

`resolve_session` 优先使用内部兼容的 `session_id`，否则将 `repo_path` 解析为绝对路径并调用 `find_or_restore`。新公共 schema 不暴露 session_id，推荐始终传 repo_path。store 为 None 时返回 None，支持无会话 handler 自行降级。

## Business Constraints

### `handle_analyze_impact`

- 没有有效组件起点时必须返回错误（confidence: 0.97）
  > Evidence: `if not start_ids:` 分支 — 防止空图遍历被误报为成功分析。
- BFS 深度必须限制在 50 以内（confidence: 0.95）
  > Evidence: `max_depth = min(int(...), 50)` — 控制大图查询成本。
- 高风险组件必须至少有 5 个直接依赖者（confidence: 0.93）
  > Evidence: 列表过滤条件 `reverse_count.get(cid, 0) >= 5` — 明确排序提示门槛。
- 模块聚合组件列表最多保留 20 个（confidence: 0.9）
  > Evidence: `info["components"][:20]` — 控制结果可读性，完整明细仍在组件列表。

### `handle_view_repo_file`

- 解析后的路径必须位于仓库根内（confidence: 0.98）
  > Evidence: `target.relative_to(repo_root)` 失败即返回错误 — 阻止路径穿越读取。
- 行数截断必须先于大文件判断（confidence: 0.94）
  > Evidence: `max_lines` 分支位于 `_MAX_INLINE_CHARS` 检查之前 — 保证预览请求不被全文侧通道覆盖。
- 大文件返回必须标明 truncated 和 total_lines（confidence: 0.93）
  > Evidence: 两个大文件响应均包含这两个字段 — 调用方可识别不完整内容。

### `handle_list_components`

- 完整清单必须稳定排序（confidence: 0.92）
  > Evidence: `entries.sort(key=lambda c: (c["file"], c["id"]))` — 降低跨运行 diff 噪声。
- 摘要模式不得输出组件源码或依赖（confidence: 0.9）
  > Evidence: 摘要条目仅含 count/types/classes — 保持聚类输入紧凑。

### `handle_read_code_components`

- 缓存源码缺失时必须回退磁盘切片（confidence: 0.94）
  > Evidence: `if not source: source = _read_source_from_disk(node)` — 支持 SQLite 恢复后的懒加载 [Node](../../../codewiki/src/be/dependency_analyzer/models/core.py)。
- 单个组件缺失不得阻断整批读取（confidence: 0.93）
  > Evidence: 不存在时追加 not_found 后 continue — 保留部分成功结果。

### `handle_query_cross_service`

- 非 all 过滤必须提供非空 filter_value（confidence: 0.96）
  > Evidence: 空值提前返回 error — 防止空字符串匹配全部服务或路径。
- 元数据定位必须兼容旧 workspace-wiki 布局（confidence: 0.91）
  > Evidence: 首个路径不存在时回退旧目录 — 支持历史工作区。
- trace 必须按 route_key 精确匹配（confidence: 0.93）
  > Evidence: `_trace_route` 对 links/routes 均使用等值比较 — 避免前缀查询混淆不同路由。

### `read_param`

- 文件参数优先于内联参数（confidence: 0.95）
  > Evidence: `file_path` 为真时直接返回文件内容 — 大参数路径具有明确优先级。
- JSON 读取必须保留已解析 dict/list（confidence: 0.92）
  > Evidence: `isinstance(raw, (dict, list))` 直接返回 — 兼容程序化调用。

## Schema Default Sync Contract

`sync_schema_defaults` 是 setup 命令的 schema 段后端，把安装包内置默认值合并进既有项目的 `schema.yaml`：

1. 文件缺失返回 `missing`，不创建；解析失败或顶层非映射返回 `invalid` 并带 warning，不落盘；
2. `_add_missing` 递归补缺失键（`copy.deepcopy` 默认值），已存在键递归下钻，`null` 值保留并记 warning；
3. `_sync_required_sections` 只在当前列表精确匹配历史 3 章节默认（`LEGACY_SECTION_TITLES`）且 `upgrade_known_defaults=true` 时才升级为新 8 章节默认，否则记入 `preserved`；自定义章节列表永不覆盖；
4. 无变更返回 `unchanged`；`dry_run=true` 返回 `preview` 不写盘；否则更新 `generated_at` 并经 `atomic_write` 落盘，返回 `updated`。

`_defaults()` 从 `schema_generator._get_defaults()` 取默认并叠加 `_DEFAULT_EXPORT`，只保留 `_SYNC_KEYS` 白名单内的键——`code_routing` 等内部键不参与同步。`SchemaSyncResult.changed` 仅由 `added`/`upgraded` 驱动，`preserved`/`warnings` 不算变更。

## Boundaries and Exceptions

- `list_components` 的 `leaf_only` 使用分析时保存的叶节点集合，不等于临时过滤后的新叶子。
- `read_code_components` 的磁盘回退信任 [Node](../../../codewiki/src/be/dependency_analyzer/models/core.py) 中持久化路径；调用方不应把跨仓库缓存混用。
- `view_repo_file` 可读取仓库内任意文件，包括未被分析器索引的文件；它不执行秘密文件过滤。
- `analyze_impact` 基于静态依赖图，不证明运行时一定调用，也不覆盖反射和动态注册。
- `query_cross_service` 是拓扑查询，不执行实时网络请求；结果新鲜度取决于最近一次 workspace/repo 分析。
- CBM 可在 registry 后处理中增强 trace 和 impact，但本模块不依赖 CBM 成功。

## Cross-References

- [MCP_Core](MCP_Core.md)：会话恢复、工作区落盘、工具分发与 CBM 增强。
- [MCP_Cache](MCP_Cache.md)：`LazyComponentStore`、组件元数据、依赖边与路由持久化。
- [MCP_Tools_Analysis](MCP_Tools_Analysis.md)：生成组件图、模块树、watch 状态和跨服务元数据。
- [MCP_Prompts](MCP_Prompts.md)：代码分析、影响评审、跨服务追踪工作流规定这些工具的调用顺序。
