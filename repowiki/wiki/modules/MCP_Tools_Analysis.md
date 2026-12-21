---
type: Module
title: MCP Tools Analysis 仓库分析、增量更新与工作区拓扑
description: 执行完整与增量依赖分析、制品事实采集、变更影响丰富、模块树修复诊断、后台图同步和多仓库工作区分析。
metadata:
  resource: codewiki/mcp/tools/
tags: [repository-analysis, incremental, git, dependency-graph, artifact-facts, workspace, watch, tree-repair]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z }
status: stable
stale_after: 2027-02-28
sources:
  - { id: analysis, resource: "repo://codewiki/mcp/tools/analysis.py", title: "仓库分析与变更丰富主流程" }
  - { id: artifact-facts, resource: "repo://codewiki/mcp/tools/artifact_facts.py", title: "构建与配置制品事实层" }
  - { id: change-analysis, resource: "repo://codewiki/mcp/tools/change_analysis.py", title: "行级 Git 变更影响分析" }
  - { id: watch, resource: "repo://codewiki/mcp/tools/watch.py", title: "后台增量图同步" }
  - { id: workspace-analyzer, resource: "repo://codewiki/mcp/tools/workspace_analyzer.py", title: "多仓库工作区分析" }
  - { id: ownership, resource: "repo://codewiki/mcp/tools/ownership.py", title: "确定性 owner 候选" }
  - { id: tree-repair, resource: "repo://codewiki/mcp/tools/tree_repair.py", title: "模块树观察与修复计划" }
  - { id: clustering-validator, resource: "repo://codewiki/mcp/tools/clustering_validator.py", title: "模块聚类质量诊断" }
  - { id: workspace-result, resource: "repo://codewiki/mcp/tools/workspace_result.py", title: "会话解析与大结果侧通道" }
---

# MCP Tools Analysis

本模块把仓库文件转换为持久化组件图、分析会话和可供 Agent 消费的变更计划。主入口 `handle_analyze_repo` 同时服务全量与增量分析；`watch_repo` 复用其失效规则在后台刷新图；`analyze_workspace` 将多仓库路由汇总为工作区拓扑。制品事实、owner 候选、树修复和聚类诊断都是确定性附加层，不调用 LLM。

## Architecture Overview

```mermaid
flowchart TD
    Call[analyze_repo] --> Layout[校验仓库并推导输出目录]
    Layout --> Sync[session_ff_only best effort]
    Sync --> Cache[获取共享 AnalysisCache]
    Cache --> Mode{增量且缓存新鲜?}
    Mode -->|否| Full[DependencyGraphBuilder 全量]
    Mode -->|是| Diff[Git 或指纹变更检测]
    Diff --> NoChange{无源码变化?}
    NoChange -->|是| Reuse[缓存重建 session 与响应]
    NoChange -->|否| Invalidate[删除变更文件旧组件与路由]
    Invalidate --> Builder[跳过未变化文件解析]
    Full --> Merge[合并完整组件图]
    Builder --> Merge
    Merge --> Leaves[重算叶节点]
    Leaves --> Persist[写 SQLite 与路由]
    Persist --> Session[创建 SessionState]
    Session --> Facts[artifact facts]
    Session --> Enrich[stale pages evidence owners tree repair]
    Enrich --> Files[project changes summary schema]
    Files --> Response[JSON 会话与统计]
    Watch[watch_repo] --> FP[指纹轮询]
    FP --> Builder
    Workspace[analyze_workspace] --> Repos[逐仓库 skipped incremental full deferred]
    Repos --> Call
    Workspace --> Topology[跨仓库路由匹配]
```

分析入口可能触发知识仓库的 ff-only Git 同步，因此不能在未授权仓库上随意执行。本模块的输出目录由布局推导，调用方传入的 `output_dir` 不能覆盖真实文档目标。

## Component Responsibilities

| 组件 | 职责 |
|---|---|
| `handle_analyze_repo` | 全量/增量编排、缓存合并、会话创建、结果与元数据落盘 |
| `_build_no_change_response` | 无源码变化时从缓存重建会话，仍生成权威空 diff |
| `_run_monorepo_cross_service` | 单仓库多子服务路由重标记、匹配、拓扑渲染与持久化 |
| `_find_affected_modules` | 文件到组件解析后反向 BFS，或回退路径匹配定位受影响模块 |
| `_enrich_stale_pages` | 将 page manifest 的文件级过期信号合并到 changes |
| `_enrich_stale_evidence` | 汇总 `repo://` 证据漂移，仅变化路径报告 |
| `_enrich_referencing_pages` | 重建引用索引，为删除/重命名组件找受影响页面 |
| `_enrich_ownership` | 为未归属变更组件生成确定性 owner 候选 |
| `_enrich_tree_repair` | 生成 observe 模式模块树修复计划，不直接改树 |
| `_collect_artifact_facts` | 采集并持久化 C3 制品事实，失败不阻断源码分析 |
| `_merge_artifact_changes` | 把 artifact-only 变化合并进增量变更列表 |
| `_expand_semantic_manifest_changes` | go.mod/pubspec.yaml 变化扩展为对应语言全部缓存文件 |
| `_load_incremental_module_tree` | 统一加载增量诊断模块树，显式区分缺失与损坏 |
| `analyze_artifact_facts` | 有界扫描构建、CI、容器、清单、schema、脚本事实 |
| `handle_analyze_changes` | 将 Git 行级 diff 映射到组件并计算爆炸半径 |
| `RepoWatcher` | 后台指纹轮询、增量刷新、状态与降级 |
| `handle_analyze_workspace` | 扫描子仓库、分级调度、汇总跨服务拓扑 |
| `validate_clustering` | 诊断微页、超大叶、跨叶同文件、漏文件与未知组件 |
| `repair_module_tree` | 重命名、删除、剪枝、受限新增归因和增长标记 |
| `resolve_session` / `write_result` | 统一会话解析与大结果文件侧通道 |

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `handle_analyze_repo` | 8 | 5 | 输出路径、增量失效、缓存合并与失败降级 |
| `analyze_artifact_facts` | 6 | 4 | 有界、只读、fail-open 且保留省略信息 |
| `RepoWatcher` | 5 | 3 | 指纹轮询幂等，异常停止并标记降级 |
| `handle_analyze_workspace` | 5 | 3 | 一 Git 一 Wiki，分级调度与布局门控 |
| `handle_analyze_changes` | 5 | 4 | 行级定位、秘密过滤与删除/新增限制 |
| `repair_module_tree` | 5 | 3 | 默认观察，受限归因且不创建新 leaf |
| `validate_clustering` | 4 | 2 | 完整文件 token 口径，不可测不得视为零 |
| `_enrich_ownership` | 3 | 2 | 严格多数证据，树损坏时降级 |

## Repository Analysis Pipeline

### 1. 路径与布局

`handle_analyze_repo` 先解析并验证 `repo_path`，通过布局函数推导输出目录。临时 `Config` 只用于分析器输入，真实文档仍写推导后的目标。解析 include/exclude 模式后获取共享 `AnalysisCache`。

入口 best-effort 调用 `session_ff_only(output_dir)`，失败只记录，不阻断分析。随后创建输出目录和 job ledger，确保长任务可追踪。

### 2. 全量与增量分支

增量分支要求 `incremental=true` 且缓存 `is_fresh()`。变化检测优先使用 Git，失败时退回文件指纹。无源码变化时进入 `_build_no_change_response`：

- 从全部元数据创建 `LazyComponentStore` 与叶节点；
- 创建新 session，写入权威空 `component_changes`；
- 记录当前 HEAD；
- 仍丰富 stale pages、引用页面、owner 与 tree repair；
- 返回 `cache_mode: sqlite`，不声称制品事实一定完整。

存在变化时，先捕获旧组件/路由，再按变更文件移除缓存记录。`_expand_semantic_manifest_changes` 把语义 manifest 变化扩展为对应语言的全部缓存源码文件——`go.mod` 变化扩展全部 `.go`，`pubspec.yaml` 扩展全部 `.dart`，Zig 与 Lean 的跨文件名称/可见域规则触发对应语言更广范围重解析。它们变化时，未修改的 caller 也必须重解析，否则缓存会恢复旧解析边。

`DependencyGraphBuilder` 接收未变化文件跳过集合和缓存组件。解析完成后合并未变化组件，在完整图上重算叶节点，避免 builder 仅看见变更文件而误判叶子。

### 3. 持久化与输出

组件分类为 added/deleted/renamed，写入 SQLite 和路由；缓存失败不阻断内存分析。识别到至少两个子服务时执行 monorepo 跨服务匹配：从缓存加载完整路由，按最长服务路径前缀重标记 `repo_name`，再整体写回。

随后创建 `ComponentMeta`、`LazyComponentStore` 和 session，保存组件 diff、分析选项与 analyzed commit。输出包括：

- `project.json`：项目分析信息；
- `changes.json`：文件/组件变化及丰富信号；
- `summary.json`：会话、组件、叶节点、语言、制品摘要；
- `schema.yaml`：文档约定快照；
- 索引日志、overview refs、metadata baseline、symbol map、文件指纹。

返回 JSON 包含 session/workspace/output 路径、统计、文件定位、artifact facts、changes、cache mode 和可选 cross-service/job 数据。最后释放组件 `source_code` 降低常驻内存。

## Change Enrichment

多个信号故意共存，不做强制去重：

| 信号 | 依据 | 语义 |
|---|---|---|
| `affected_modules` | Git diff + 依赖图 | 哪些模块可能受代码变化影响 |
| `stale_pages` | page manifest + 变更文件 | 文件级共享页面漂移 |
| `stale_evidence_pages` | `repo://` 证据核验 + basis 漂移报告（D4） | 页面引用是否仍可解析/命中；basis 漂移时一并报告 |
| `referencing_pages` | 引用索引 | 删除/重命名组件被哪些页面引用 |
| `effective_owner_candidates` | 同文件/同目录/邻居投票 | 未归属组件应归哪个模块 |
| `tree_repair` | 组件 diff + 模块树 | 可执行的确定性修复计划 |

`_find_affected_modules` 优先把变更文件映射为组件，再以 `depended_by` 方向做最大深度 10 的传递影响；失败时回退文件路径匹配。overview 只有实际引用受影响模块时才标过期。

无变化路径只丰富 `stale_pages`，不采集 evidence drift；证据漂移等待显式 `lint_wiki(checks=["stale_evidence"])`。变化路径的 evidence hint 只要求复核，不自动重写页面，因为漂移可能来自代码迁移而非语义失效。

## Artifact Facts

`artifact_facts.py` 是只读事实层，不是第二张依赖图。事实 ID 使用独立 `artifact:` 命名空间，不进入源码组件存储。

发现阶段遵循 gitignore 和仓库边界，跳过符号链接、锁文件、依赖/构建目录、`repowiki`、fixtures、vendor 等；秘密文件名和证书后缀被排除。只打开普通文件并使用非阻塞标志，避免 FIFO 或设备文件挂起采集。

默认上限：250 个解析文件、每文件 65,536 字节、每文件 100 个单元、总计 2,000 条事实。文件数上限只限制解析，所有候选仍计算完整文件指纹，因此超限后的新增/删除仍可见。解析仅读文件前缀，但指纹覆盖全文。

支持的事实类型：

- CI：GitHub workflow/job、GitLab、CircleCI、Buildkite、Azure、Bitbucket；Jenkins 仅文件级事实。
- 容器：Compose service、Dockerfile stage；环境变量值和 command/entrypoint 只记录“已省略”标记。
- Manifest：package.json、pyproject.toml、requirements、setup.cfg 等。
- Build：Makefile target，以及 Zig/Lean 等文件级事实。
- Schema：OpenAPI、Proto、JSON Schema。
- Script：解释器、行数和静态引用。

结果状态为 `ok`、`partial` 或 `unavailable`。失败、截断、文件/单元/事实超限均进入 warnings 和 summary；持久化失败也降级为 partial。分析层将 artifact-only 变化合并进源码变化（`_merge_artifact_changes`），避免构建配置变化被误报为无变化。

## Git Change Impact

`handle_analyze_changes` 支持 `since` 提交范围和 `worktree` 工作树两种模式；`since` 优先。diff 使用 `--unified=0`，新增行映射新文件行号，删除行锚定到删除点前最近的新文件行。

定位过程把行号与组件 `[start_line, end_line]` 求交，再沿 `depended_by`、`depends_on` 或 `both` 做传递影响，最大深度上限 50。结果包含变更组件、受影响组件、深度、测试建议，并写入 `change_analysis.json`。

边界明确：

- 未跟踪文件尚不在图中，只提示重新 `analyze_repo`；
- 整函数删除后组件已不存在，删除锚点报告为 `deleted_unlocated`；
- 变更行不在任何组件内时报告 `file_level_changes`；
- 测试文件默认不在分析图中，测试建议靠命名约定和文件系统存在性；
- 秘密路径与二进制在扩展名过滤前排除，且不读取秘密文件内容。

## Background Watch

`RepoWatcher` 每次轮询调用 `cache._fp_detect()`，而不是 Git 差异检测。原因是有未提交改动的仓库会在每次 Git diff 中重复出现，无法形成幂等轮询。刷新后更新现存文件指纹并删除已消失文件指纹。

间隔默认 2 秒且最小 1 秒；一个间隔内的多次保存合并为一批。刷新复用 `_expand_semantic_manifest_changes` 及 Zig/Lean 失效规则，移除旧组件/路由、跳过未变化文件解析、合并完整图、重算叶节点并替换 session 的懒加载存储。

watch 只维护 SQLite 图和 session，不执行文档、schema、overview 写入。任何未预期异常将 watcher 标为 `degraded`、停止循环并记录日志，不把异常抛入 MCP 请求线程。查询工具通过 `graph_stale`/`graph_sync` 暴露状态；watch 未启用时不声称图新鲜。

## Workspace Analysis

`analyze_workspace` 只扫描工作区的直接子目录，寻找包含 `.git` 的仓库，并跳过隐藏目录和常见依赖/构建目录。设计约束是“一个 `.git` 一个 repowiki”。

每个子仓库按三级调度：

| 模式 | 条件 | 行为 |
|---|---|---|
| `skipped` | HEAD 等于持久化 anchor、工作树干净、缓存存在 | 不重跑分析，复用缓存路由和摘要 |
| `incremental` | 有 anchor 但代码/工作树变化 | 调用 `analyze_repo` 增量更新 |
| `full` | 无 anchor，或非集中式布局 | 调用 `analyze_repo` 全量 |
| `deferred` | 集中式首次运行且未请求生成仓库 Wiki | 只利用现有缓存做拓扑 |

集中式布局默认不生成各仓库完整 Wiki；`generate_repo_wikis=true` 才放行。工作区 overview 固定写 `<workspace>/repowiki/overview.md`，子仓库目标由布局决定。

跨服务分析从每个仓库 SQLite 加载完整路由，转换为 `RouteNode` 后匹配，输出 `cross_service_links.json`、`workspace_routes.json` 和可选 `infra_services.json`。没有路由时仍写空 JSON，明确表示分析已运行但未发现调用。单个仓库失败记录到 errors，不阻断其他仓库和总览生成。

若工作区本身是 Git 仓库且没有子仓库，则回退为 monorepo，委托 `handle_analyze_repo` 做子服务检测，并创建轻量工作区 session 供知识工具使用。

## Deterministic Tree Tools

### Owner 候选

`close_ownership` 先验证模块树不存在组件多归属。对已归属组件直接解析；方法 ID 可向上查找类 owner。未归属组件按同文件严格多数、同目录严格多数、依赖邻居严格多数顺序取证。没有严格多数时保留未解决状态，不强行分配。

### 模块树修复

`repair_module_tree` 默认 `mode=observe`，只返回操作计划。只有显式 `apply=True` 才附带修复后的内存副本，仍不写文件。流程为 rename → delete → prune → add → growth：

- rename 目标已占用时报告 conflict；
- delete 只处理 diff 明确列出的 ID；
- 后序剪除空节点；
- add 仅接受同文件严格多数、同目录唯一 leaf 或一跳邻居严格多数；
- growth 只标记新增比例，默认阈值 0.33，不创建新 leaf、不调用聚类器。

### 聚类诊断

token 口径是模块完整 scope 文件当前文本字符数除以 `chars_per_token`，不是组件源码切片之和。默认 `chars_per_token=4`，叶页阈值 1000/32000 token；不可读、缺失、非普通文件或逃逸仓库的文件进入 `unmeasured_files`，绝不按 0 token 判为微页。

诊断覆盖微页、超大 leaf、同文件跨多个 leaf、未覆盖文件、未知组件 ID、无法定位组件和不可测文件。输出始终是 observe 模式，不修改提交的模块树。

## Business Constraints

### `handle_analyze_repo`

- 输出目录必须由当前布局推导（confidence: 0.98）
  > Evidence: 入口忽略调用方 output_dir 覆盖并调用布局函数 — 防止跨布局写入错误知识库。
- 无变化路径仍须创建权威空 diff 会话（confidence: 0.94）
  > Evidence: `_build_no_change_response` 显式设置 added/deleted/renamed 为空 — 区分 fresh analyze 与仅缓存恢复。
- 增量合并后必须在完整图重算叶节点（confidence: 0.95）
  > Evidence: 合并 cached unchanged components 后调用 `get_leaf_nodes` — 避免仅解析变更文件造成错误叶子。
- 缓存写入失败不得丢弃本次内存分析（confidence: 0.93）
  > Evidence: 持久化异常被记录后继续构建 session — 单次结果仍可用。
- 无代码变化时不自动报告 evidence drift（confidence: 0.91）
  > Evidence: 该路径只调用 `_enrich_stale_pages` — 将证据复核留给显式 lint。

### `analyze_artifact_facts`

- 采集不得执行任何仓库制品（confidence: 0.98）
  > Evidence: 解析仅使用文本读取与正则/YAML/TOML/JSON 解析 — 降低构建脚本执行风险。
- 文件解析上限不得隐藏新增和删除（confidence: 0.96）
  > Evidence: 候选全部计算指纹，仅 `parsed_candidates` 受限 — 保证增量变化可见。
- 截断、失败、超限必须显式进入状态与 warnings（confidence: 0.95）
  > Evidence: `has_degradation` 汇总 failed/truncated/omitted/facts_omitted — 防止部分事实被当作完整事实。
- 事实不得混入源码组件命名空间（confidence: 0.94）
  > Evidence: 文档声明独立 namespace，ID 使用 `artifact:` 前缀 — 避免污染依赖图。

### `RepoWatcher`

- 轮询必须使用指纹检测而非 Git diff（confidence: 0.97）
  > Evidence: `refresh_once` 调用 `cache._fp_detect()` — 防止未提交改动导致无限刷新。
- 删除文件后必须移除其指纹（confidence: 0.95）
  > Evidence: `remove_file_fingerprints(gone)` — 下一轮不得重复报告删除。
- 未预期异常必须停止 watch 并标记 degraded（confidence: 0.94）
  > Evidence: `_loop` 捕获异常、设置状态后 break — 明确退回手动模式。

### `handle_analyze_workspace`

- 集中式首次运行默认不得生成各仓库完整 Wiki（confidence: 0.94）
  > Evidence: `deferred` 分支要求 `generate_repo_wikis` 才分析 — 保持既有轻量拓扑行为。
- 工作区 overview 必须写固定 `repowiki` 路径（confidence: 0.93）
  > Evidence: `output_dir = workspace_path / "repowiki"` — 调用方不能改变产品级知识位置。
- 无路由也必须写空拓扑文件（confidence: 0.9）
  > Evidence: `total_routes == 0` 时仍创建两个空 JSON — 区分“分析过无结果”和“未分析”。

### `handle_analyze_changes`

- 秘密文件必须在读取内容前排除（confidence: 0.97）
  > Evidence: `_is_secret_path` 在扩展名过滤和 untracked 读取前执行 — 防止凭据进入分析结果。
- 无法定位的删除必须显式报告（confidence: 0.95）
  > Evidence: 锚点不在组件范围时加入 `deleted_unlocated` — 不静默遗漏删除影响。
- 未跟踪文件不得猜测为已有组件（confidence: 0.94）
  > Evidence: `is_untracked` 分支直接进入提示列表 — 图中尚不存在该文件。

### `repair_module_tree`

- 默认只能观察，不能修改磁盘模块树（confidence: 0.98）
  > Evidence: `apply=False` 默认且函数只操作 deepcopy — 修复必须由调用方显式提交。
- 新增归因不得创建新 leaf（confidence: 0.95）
  > Evidence: growth 阶段只追加 warning — 聚类仍由独立流程负责。
- 重命名冲突必须保留原树并报告（confidence: 0.93）
  > Evidence: 目标 ID 已分配时进入 conflict 分支 — 避免静默覆盖归属。

### `validate_clustering`

- 不可测文件不得按 0 token 判为微页（confidence: 0.96）
  > Evidence: 微页判断要求 `measured and not partial` — 防止缺文件造成错误合并建议。
- token 必须按完整 scope 文件计量（confidence: 0.94）
  > Evidence: `token_basis: full_scope_file_text` 且读取完整文件 — 与组件切片成本区分。

## Boundaries and Exceptions

- 所有丰富步骤均为诊断或计划，不直接改写 Wiki 正文或模块树。
- `write_result` 在无工作区时返回 `{"_inline": true, "data": ...}`，调用方需自行处理内联回退。
- 制品事实无法覆盖动态生成内容，`partial`/`unavailable` 时不能把构建部署文档视为已更新。
- 工作区扫描不是递归 Git 搜索；嵌套仓库不会自动成为独立子仓库。
- watch 只更新图，不更新文档；文档新鲜度仍需生成/增量工作流和 lint。
- `analyze_changes` 的测试建议是命名启发式，不代表测试覆盖证明。

## Cross-References

- [MCP_Cache](MCP_Cache.md)：提供组件/路由持久化、指纹检测、搜索与链接图。
- [MCP_Core](MCP_Core.md)：提供工具执行模式、[SessionStore](../../../codewiki/mcp/session.py)、工作区和 CBM 后处理。
- [MCP_Prompts](MCP_Prompts.md)：生成与增量工作流规定本模块结果如何被 Agent 消费。
- [MCP_Tools_Dependency](MCP_Tools_Dependency.md)：消费分析产生的组件图、路由和会话。