---
metadata:
  code_fingerprint: sha256:dd0ef33d1fdd60695014ad7f9dcd0761d95ede69bc67e417432e803fc802f38b
  resource: codewiki/mcp/
type: Module
title: MCP Core 服务壳、工具注册表与运行上下文
description: 封装 stdio MCP 服务入口、工具动态分发、跨进程会话恢复、工作区布局、只读资源、国际化及可选 CBM 子进程桥接。
tags: [mcp, stdio, tool-registry, session, workspace, i18n, cbm]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z }
status: stable
stale_after: 2027-02-28
sources:
  - { id: server, resource: "repo://codewiki/mcp/server.py", title: "MCP stdio 服务入口" }
  - { id: registry, resource: "repo://codewiki/mcp/registry.py", title: "工具注册与分发" }
  - { id: session, resource: "repo://codewiki/mcp/session.py", title: "会话生命周期与缓存恢复" }
  - { id: workspace, resource: "repo://codewiki/mcp/workspace.py", title: "分析工作区文件管理" }
  - { id: resources, resource: "repo://codewiki/mcp/resources.py", title: "MCP 只读资源" }
  - { id: i18n, resource: "repo://codewiki/mcp/i18n.py", title: "进程级语言解析" }
  - { id: cbm-client, resource: "repo://codewiki/mcp/cbm_client.py", title: "CBM JSON-RPC 子进程客户端" }
aliases: ["MCP_Core"]
---

# MCP Core

MCP Core 是 CodeWiki 工具的协议与运行时边界：`server.py` 只负责建立 stdio 传输，`registry.py` 将工具名映射到 handler 并按并发模式执行，`session.py` 维护进程内会话并可从 SQLite 恢复图数据。工作区路径、语言、MCP resources 和 CBM 子进程均属于该层，不负责具体 Wiki 生成算法。

## Architecture Overview

```mermaid
flowchart TD
    Host[AI IDE MCP Client] -->|stdio JSON-RPC| Server[server main]
    Server --> List[list_tools]
    Server --> Call[call_tool]
    Server --> Prompts[prompts register]
    Server --> Resources[resources register]
    List --> Registry[registry REGISTRY]
    Call --> Dispatch[registry dispatch]
    Dispatch --> Import[动态导入 handler]
    Import --> Main[main_thread handler]
    Import --> Thread[asyncio.to_thread handler]
    Import --> Async[async handler]
    Thread --> Store[SessionStore]
    Thread --> Cache[AnalysisCache]
    Dispatch --> CBM{启用且成功?}
    CBM -->|是| Enriched[合并 CBM 字段]
    CBM -->|否| Original[保留原结果]
    Enriched --> Response[单个 TextContent]
    Original --> Response
```

协议层把异常收敛为文本 JSON，而不是让 MCP 请求直接失败。工具是否阻塞事件循环由注册项的 `mode` 决定；Tree-sitter 相关工具显式使用 `main_thread`，普通同步 handler 使用 `thread`。

## Component Responsibilities

| 组件 | 职责与边界 |
|---|---|
| `server.main` | 初始化语言、注册 prompts/resources/tools、建立 stdio server；启动时 fail-open 调用 `maybe_self_update`（只读本地状态文件+派生子进程，零网络零阻塞）；仅在 `__main__` 路径安装诊断钩子 |
| `registry.ToolDef` | 保存 MCP schema、`module:function` 路径、执行模式、是否注入 store |
| `registry.dispatch` | 注入默认 `repo_path`、动态导入、模式化调用、自动推送、CBM 增强、异常包装 |
| `SessionState` | 承载单次分析的组件存储、叶节点、模块树、缓存、工作区、watch 和变更状态；`component_changes` 保存本轮分析 diff（B3，供 save_module_tree 直接消费，无需第二份完整旧图）；`clustering_file_cache` 是会话内文件 token 测量缓存（B5，仅跳过未变文件重复读取） |
| `SessionStore` | 线程安全地创建/查找/恢复/淘汰会话，每仓库共享 `AnalysisCache`；`find_active`/`find_or_restore` 取**最新创建**的活跃会话（`_latest_active_locked` 反向遍历），同仓库多会话时不再命中旧会话 |
| `SessionWorkspace` | 固定每仓库工作区路径，写 JSON、组件源码和查询结果，只清理 `sources/` |
| `resources.register` | 暴露静态 capabilities/catalog/page-types，以及目录、模块树、索引状态模板 |
| `i18n` | 解析一次语言并加载目录，缺失键返回哨兵而非切换语言 |
| `CbmClient` | 通过换行 JSON-RPC 2.0 调用外部 codebase-memory-mcp，失败时静默降级 |

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `registry.dispatch` | 4 | 2 | 分发异常、执行模式和增强失败均不得破坏主结果 |
| `SessionStore` | 4 | 2 | TTL、容量、共享缓存与输出目录恢复规则 |
| `SessionWorkspace` | 3 | 1 | 路径按仓库固定，清理仅限源码副本 |
| `resources.register` | 2 | 1 | 资源错误转 JSON，能力计数来自注册表 |
| `i18n` | 3 | 1 | 进程级语言固定，缺键不运行时回退 |
| `CbmClient` | 3 | 2 | 子进程同步 I/O 加锁，所有连接失败可降级 |

## Key Data Flows and Contracts

### 工具调用契约

`dispatch(name, arguments, store) -> list[TextContent]` 正常返回一个 `TextContent`。未知工具的错误文本为 `{"error": "Unknown tool: <name>"}`；handler 抛错时同样转为 JSON 错误。错误消息包含 `repo_path` 时附加修复提示，引导调用方显式传仓库根目录。

默认目标只填“完全缺失”的 `repo_path`：取 registry 模块导入时的进程 CWD。显式 `repo_path` 永不被覆盖；这避免多仓库宿主因遗漏参数而误查默认仓库，但不能替代下游 session 的优先级规则。

执行模式有三种：

1. `main_thread`：在事件循环线程直接调用，用于不能并发访问 Tree-sitter 的路径。
2. `thread`：`await asyncio.to_thread(handler, ...)`，避免阻塞事件循环。
3. `async`：直接 await 协程。

`takes_store=False` 的 handler 只接收 arguments。调用后才执行写工具自动推送和 CBM 增强；任一后处理失败都不替换主结果。

### 会话、缓存与恢复

`SessionStore` 的会话 TTL 为 7200 秒，最多保留 10 个会话；淘汰按 `last_accessed` 选择最旧会话。同仓库活跃会话共享 `AnalysisCache`，但各自持有组件视图和工作区标识。

两个查找入口语义不同：

- `find_active()` 只查内存，不触碰 SQLite；`close_session` 可重复调用。
- `find_or_restore()` 在内存未命中且有新鲜缓存时重建查询会话，供跨进程只读查询使用。

恢复会话的 `output_dir` 始终由当前仓库布局重新推导，不继承旧路径。淘汰时会检查同仓库是否仍有其他活跃会话，避免删除仍被复用的工作区源文件。

### 工作区与资源

普通布局的工作区为 `<repo>/.codewiki/workspace`；集中式成员为 `<workspace>/.codewiki/<repo>/workspace`。布局探测失败时退回普通布局。组件 ID 经文件名净化、180 字符截断和 8 位 SHA-1 后缀映射为 `.src` 文件，降低重名与路径注入风险。

`SessionWorkspace.cleanup()` 只删除 `sources/` 下的文件，JSON 结果保留；旧 `.codewiki/sessions/*` 由单独方法清理。`write_json` 默认缩进，可切换 compact。

资源层暴露三类静态资源与三个 URI 模板。catalog 扫描 `wiki/` 和 `notes/`，标题取前 10 行的一级标题；module-tree 输出组件、children、is_leaf；index-status 汇总搜索文档数和图边数。资源读取异常以 JSON 字符串返回，capabilities 的工具数量直接从 registry 计算。

## Public Surface

| 入口 | 输入 | 输出/副作用 |
|---|---|---|
| `server.main` | 无 | 启动 stdio server；安装诊断并可能执行自更新 |
| `registry.get_all_tools` | 无 | 注册表内全部 MCP `Tool` schema |
| `registry.dispatch` | name、arguments、store | 单个 `TextContent`；可能自动推送和 CBM 增强 |
| `SessionStore.create` | repo/output/components/leaves/cache | 新 `SessionState`，刷新访问时间 |
| `SessionStore.get` | session_id | 活跃会话或 None |
| `SessionStore.find_active` | repo_path | 仅查内存，不恢复 SQLite |
| `SessionStore.find_or_restore` | repo_path | 活跃会话或由缓存重建的会话 |
| `SessionStore.remove` | session_id | 从内存移除会话，返回是否存在；不负责停止 watcher |
| `SessionStore.close_cache` | repo_path | 从共享缓存表移除并关闭该仓库 SQLite 连接 |
| `SessionWorkspace.write_json` | 文件名、数据、compact | 工作区 JSON 文件路径 |
| `SessionWorkspace.write_component_source` | 组件 ID、源码、语言 | `sources/` 下 `.src` 文件路径 |
| `resources.register` | MCP server | 注册 3 个静态资源与 3 个 URI 模板 |
| `prompts.register` | MCP server | 注册协议级 prompt list/get |
| `CbmClient.call` | 方法名、参数 | 解析后的 JSON/文本/None，失败不抛给调用方 |

`SessionStore.remove` 只移除内存条目，不停止 watcher 或关闭共享缓存；`close_cache` 用于服务器 shutdown 等明确释放连接的时刻。过期清理在工作区无其他活跃会话引用时才删除 `sources/`。

## Business Constraints

### `registry.dispatch`

- CBM 增强只能作用于 JSON 字符串结果，且主结果含 `error` 时跳过（confidence: 0.98）
  > Evidence: `if not isinstance(result, str): return result`；`if "error" in parsed: return result` — 明确限定增强输入，避免把错误或非 JSON 输出当成功数据。
- 默认 `repo_path` 只在没有显式目标时注入（confidence: 0.97）
  > Evidence: `if arguments.get("repo_path"): return` — 防止启动目录覆盖调用方选择。
- 未知执行模式返回错误而不是静默调用 handler（confidence: 0.9）
  > Evidence: 模式分支后的独立错误返回 — 配置错误必须显式暴露。

### `SessionStore.find_or_restore`

- 跨进程恢复只读取当前布局推导出的输出目录（confidence: 0.96）
  > Evidence: 恢复流程重新计算 output_dir，而非读取缓存中的旧值 — 防止仓库迁移后写入旧位置。
- 同仓库缓存对象在活跃会话间共享（confidence: 0.93）
  > Evidence: `get_cache(repo_path)` 按路径返回共享 `AnalysisCache` — 保证图数据一致性并减少连接开销。

### `SessionWorkspace`

- 清理操作不得删除共享 JSON 产物（confidence: 0.95）
  > Evidence: `cleanup` 的删除范围限定在 `sources/` — 查询结果和分析摘要需跨清理保留。
- 组件文件名必须带内容寻址后缀（confidence: 0.9）
  > Evidence: 净化名称后追加 8 字符 SHA-1 — 降低不同组件 ID 的落盘冲突。

### `i18n`

- 缺失翻译返回 `[missing-i18n-key] <key>`，不在运行时切换语言（confidence: 0.96）
  > Evidence: 查找失败分支直接构造哨兵字符串 — 使目录缺键可观测且保持输出语言一致。
- 非法显式语言回退到中文并记录 warning（confidence: 0.94）
  > Evidence: 配置/环境变量解析后校验 `zh`、`en` — 防止无效 locale 导致启动失败。

### `CbmClient`

- 同步子进程读写必须串行化（confidence: 0.96）
  > Evidence: `_SyncCbmProcess` 内部使用 `threading.Lock` — JSON-RPC 请求与响应不能并发交错。
- CBM 不可用不得阻断本地工具（confidence: 0.98）
  > Evidence: 连接、写入、超时和 JSON-RPC 错误均返回 `None` — 外部增强是可选能力。

## Boundaries and Exceptions

- 导入 `server` 不安装信号、atexit 或 faulthandler 诊断；这些副作用位于 `__main__`。
- 生命周期日志默认写 `~/.codewiki/server-lifecycle.log`，可用 `CODEWIKI_SERVER_LOG` 覆盖。
- `main()` 的 best-effort 自更新和 stdio 启动不属于工具 handler 契约。
- `CODEWIKI_CBM_DISABLED=1|true|yes` 可禁用 CBM；二进制依次从环境变量、常见安装位置和 `PATH` 查找。
- CBM 使用同步 subprocess I/O，但公开异步方法通过 `asyncio.to_thread` 执行，避免阻塞 MCP 事件循环。
- resources 的 catalog 是扫描结果，不保证所有页面都有完整 frontmatter；读取失败以资源内错误对象表达。

## Cross-References

- [MCP_Cache](MCP_Cache.md)：说明 `AnalysisCache` 的表结构、增量检测和搜索索引，是会话恢复的持久化基础。
- [MCP_Prompts](MCP_Prompts.md)：说明 `server` 注册的 prompts 与 `get_prompt` 工具如何共享工作流真源。
- [MCP_Tools_Analysis](MCP_Tools_Analysis.md)：说明哪些 handler 使用 `main_thread`，以及分析结果如何进入 [SessionStore](../../../codewiki/mcp/session.py)。
- [MCP_Tools_Dependency](MCP_Tools_Dependency.md)：说明查询工具如何经 `resolve_session` 使用本层会话与懒加载组件。
- 上游入口：`codewiki/mcp/server.py`；工具 schema 与执行模式：`codewiki/mcp/registry.py`。

## Source Coverage and Regression Checklist

本页把源码覆盖与回归检查合并为一张维护清单。更新对应模块时，先确认 `resource` 与 `sources` 列出的文件仍存在，再逐项核对组件归属、公开接口和副作用；只有源码事实发生变化时才更新正文与约束置信度。

| Source ID | 源码资源 | 回归核对重点 |
| --- | --- | --- |
| `server` | `repo://codewiki/mcp/server.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `registry` | `repo://codewiki/mcp/registry.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `session` | `repo://codewiki/mcp/session.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `workspace` | `repo://codewiki/mcp/workspace.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `resources` | `repo://codewiki/mcp/resources.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `i18n` | `repo://codewiki/mcp/i18n.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `cbm-client` | `repo://codewiki/mcp/cbm_client.py` | 组件、约束、接口与副作用是否仍与实现一致 |

建议按以下顺序复核：

1. 对照模块树确认本页组件仍只归属当前模块，没有新增孤儿或重复 owner。
2. 对照源码公开签名确认输入、输出、默认值和异常类型没有漂移。
3. 对照调用方确认文件写入、Git 操作、网络请求和进程退出等副作用仍被准确描述。
4. 对照失败路径确认部分成功、回滚、降级和重试语义没有被写成强保证。
5. 对照测试目录确认新增回归用例覆盖本页标记为高置信度的关键约束。
6. 重新运行 Mermaid 校验，确认架构图和时序图仍能渲染。
7. 重新运行 `lint_wiki`，优先处理本页的 stale refs、stale evidence 和 OKF 一致性问题。
8. 如果结论依赖未验证假设，应显式标记 `[candidate]`，不能通过提高置信度掩盖证据缺口。
9. 如果源码行为与页面命名不一致，应记录实际行为并说明限制，不按名称臆测设计意图。
10. 完成写回后调用 `close_session` 重建检索索引，并通过 `query_wiki` 验证本页可被检索。
