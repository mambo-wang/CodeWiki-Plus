---
type: Module
title: AnalyzerModels
description: 依赖分析器与工作区拓扑共享的 Pydantic 数据契约，定义组件、调用边、仓库结果、路由节点、跨服务链接及工作区拓扑。
metadata:
  resource: codewiki/src/be/dependency_analyzer/models/
tags: [models, pydantic, contracts, dependency-analysis, workspace-topology]
generated: {by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z}
status: stable
stale_after: 2027-02-28
sources:
  - {id: core, resource: "repo://codewiki/src/be/dependency_analyzer/models/core.py", title: Core graph models, last_modified: null}
  - {id: analysis, resource: "repo://codewiki/src/be/dependency_analyzer/models/analysis.py", title: Analysis result models, last_modified: null}
  - {id: cross-service, resource: "repo://codewiki/src/be/dependency_analyzer/models/cross_service.py", title: Cross-service topology models, last_modified: null}
---

# AnalyzerModels

`AnalyzerModels` 是分析子系统的线格式（wire format）层。模型本身不执行解析，但通过必填字段、枚举默认值和集合字段约束调用方可以提交什么、下游可以依赖什么。语言分析器、调用图构建器、跨服务匹配器、MCP handler 与文档生成器共同使用这些类型。

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `Node` | 5 | 3 | 组件身份、源码位置与语言元数据 |
| `CallRelationship` | 3 | 2 | 有向调用关系与解析状态 |
| `AnalysisResult` | 4 | 2 | 单仓库分析结果容器 |
| `RouteNode` | 4 | 2 | 服务端或客户端路由事实 |
| `CrossServiceLink` | 3 | 2 | 跨仓库路由匹配结果 |
| `WorkspaceTopology` | 3 | 1 | 多仓库路由、链接与未匹配项 |
| `Repository` / `NodeSelection` | 2 | 1 | 仓库身份与图选择参数 |

## Architecture Overview

```mermaid
flowchart LR
    Parsers[LanguageAnalyzers] --> Node[Node]
    Parsers --> Edge[CallRelationship]
    Repo[Repository] --> Result[AnalysisResult]
    Node --> Result
    Edge --> Result
    Tree[file_tree and summary] --> Result
    Extractor[RouteExtractors] --> Route[RouteNode]
    Route --> Matcher[CrossServiceMatcher]
    Matcher --> Link[CrossServiceLink]
    Repo --> Topology[WorkspaceTopology]
    Route --> Topology
    Link --> Topology
    Selection[NodeSelection] --> Writer[graph document writer]
    Result --> Handler[MCP or dependency parser]
```

`Node` 与 `CallRelationship` 是单仓库调用图的基础模型；`Repository` 和 `AnalysisResult` 描述一次分析。`RouteNode`、`CrossServiceLink`、`WorkspaceTopology` 组成跨仓库维度，不能从单个 `AnalysisResult` 自动恢复全部跨服务信息。

## Component Responsibilities

### 核心图模型：`models/core.py`

| 类型 | 职责 |
|---|---|
| `Node` | 表示一个代码组件，同时承载位置、源码、语言、限定名和依赖集合。 |
| `CallRelationship` | 表示一条从调用方到被调方的有向关系，并记录是否已解析。 |
| `NodeSelection` | 表示下游渲染时选择的节点集合、是否包含关系以及自定义显示名。 |

`Node.id` 是稳定组件 ID；`component_id` 用于标识所属服务/组件，二者不是同一概念。`file_path` 与 `relative_path` 同时存在，调用方不应假设其中一个是另一个的格式化结果。

`CallRelationship.is_resolved` 是下游筛选的关键开关。未解析关系仍然可以进入原始调用图，但 Cytoscape 可视化等消费者只显示已解析边。

### 单仓库分析模型：`models/analysis.py`

| 类型 | 职责 |
|---|---|
| `Repository` | 描述分析目标的 URL、名称、克隆路径和分析 ID。 |
| `AnalysisResult` | 汇总仓库、函数节点、调用关系、文件树、摘要、可视化数据与 README。 |

`AnalysisResult.functions` 的类型是 `List[Node]`，不是字典。`AnalysisService.analyze_local_repository()` 返回同名键的字典，是为兼容调用方而存在的另一契约，不应与 `AnalysisResult` 混用。

### 跨服务模型：`models/cross_service.py`

| 类型 | 职责 |
|---|---|
| `RouteProtocol` | 路由协议枚举：HTTP、gRPC、GraphQL、MQ。 |
| `RouteRole` | 路由角色枚举：服务端、客户端。 |
| `RouteNode` | 表示一个仓库内发现的路由端点。 |
| `CrossServiceLink` | 表示客户端路由与服务端路由之间的匹配关系。 |
| `WorkspaceTopology` | 表示工作区多个仓库的路由、链接与未匹配路由。 |

枚举允许调用方声明更多协议，但当前路由提取器和匹配器只实现 HTTP 与 MQ；模型支持不等于分析流水线支持。

## 字段使用约定

| 字段 | 消费方应如何理解 |
|---|---|
| `Node.id` | 调用图中的稳定节点身份，不应与显示名混用。 |
| `Node.component_id` | 节点所属组件或服务边界，不能替代 `id`。 |
| `Node.relative_path` | 面向仓库内展示与匹配的路径。 |
| `Node.file_path` | 分析时使用的文件路径，可能带仓库前缀。 |
| `Node.component_type` | 粗粒度图类型，用于 class/interface/struct/function 筛选。 |
| `Node.node_type` | 语言细分类，例如 Dart mixin 或 Rust union。 |
| `Node.qualified_name` | 语言作用域限定名，用于跨文件解析。 |
| `Node.depends_on` | 直接依赖的组件 ID 集合。 |
| `Node.metadata` | 语言缓存与解析上下文，不属于稳定公共 schema。 |
| `CallRelationship.caller` | 调用方组件 ID 或待解析引用。 |
| `CallRelationship.callee` | 被调方 ID；未解析时可能是简单名或限定引用。 |
| `CallRelationship.is_resolved` | 下游是否可把该边视为已确定调用。 |
| `RouteNode.route_key` | 跨仓库匹配使用的协议内身份键。 |
| `RouteNode.role` | SERVER 表示提供端点，CLIENT 表示发起调用。 |
| `CrossServiceLink.confidence` | 匹配置信度，不是路由提取置信度。 |
| `WorkspaceTopology.unmatched_routes` | 未形成跨仓库链接的原始路由。 |

## 关键约束与异常

### `Node`

1. `id`、`name`、`component_type`、`file_path`、`relative_path` 是必填字段，缺少任一项不能构造最小节点（confidence: 0.99）。
   > Evidence: `id: str`、`name: str`、`component_type: str`、`file_path: str`、`relative_path: str` 均未赋默认值。
2. `depends_on` 是字符串集合，序列化后不保证顺序，也不能表达重复依赖（confidence: 0.98）。
   > Evidence: `depends_on: Set[str] = set()` — 集合类型天然去重。
3. `metadata` 是开放字典，语言分析器可以附加非通用事实，但跨模块消费者不能假定固定键存在（confidence: 0.95）。
   > Evidence: `metadata: Dict[str, Any] = {}` — 类型明确允许任意值。
4. Dart 增量正确性依赖 `metadata["dart_raw_dependencies"]`；该键是缓存有效性契约的一部分（confidence: 0.99）。
   > Evidence: 字段注释明确说明原始引用用于复核 receiver/可见域变化后的增量边；`CallGraphAnalyzer` 缺少该键时重解析 Dart 文件。
5. `node_type`、`component_type` 与 `display_name` 的用途不同；Dart 将 mixin/extension/widget 等细类放在 `node_type`，用较粗的 `component_type` 参与图筛选（confidence: 0.96）。
   > Evidence: Dart analyzer 同时设置这些字段；`get_display_name()` 优先返回 `display_name`。

风险：模型没有约束 `id` 的全局唯一性，也没有约束 `component_id`、`language` 或源码位置之间存在一致关系；这些不变量由解析器建立。

### `CallRelationship`

1. `caller` 与 `callee` 是必填字符串，但模型不保证目标已存在或可解析（confidence: 0.99）。
   > Evidence: 两个字段无默认值；`is_resolved` 默认是 `False`。
2. `is_resolved=False` 是默认契约；调用方不得仅因关系存在就把它画成确定调用（confidence: 0.98）。
   > Evidence: `is_resolved: bool = False`。
3. `call_line` 可以为空；行号不是识别关系的必要条件，调用图去重也不依赖它（confidence: 0.97）。
   > Evidence: `call_line: Optional[int] = None`；`CallGraphAnalyzer._deduplicate_relationships()` 只使用调用方和被调方。

### `AnalysisResult`

1. `repository`、`functions`、`relationships` 是必填容器；空列表是合法结果，但缺失字段不是（confidence: 0.99）。
   > Evidence: `repository: Repository`、`functions: List[Node]`、`relationships: List[CallRelationship]` 无默认值。
2. `file_tree` 与 `summary` 是必填字段，但模型不规定其内部键结构（confidence: 0.95）。
   > Evidence: `file_tree: Dict[str, Any]`、`summary: Dict[str, Any]`。
3. `visualization` 默认为空字典，`readme_content` 默认为 `None`，两者都是可选增强数据（confidence: 0.98）。
   > Evidence: `visualization: Dict[str, Any] = {}`、`readme_content: Optional[str] = None`。
4. 模型没有 `routes` 字段；通过本类型返回的远程分析结果不会携带调用图阶段生成的 `RouteNode` 列表（confidence: 0.99）。
   > Evidence: 全部字段仅包含 repository、functions、relationships、file_tree、summary、visualization、readme_content；`AnalysisService` 也未向构造函数传入 routes。

### `RouteNode`

1. `route_key`、`path`、`component_id`、`repo_name`、`file_path` 是路由身份和归属的必填字段（confidence: 0.99）。
   > Evidence: 五个字段均无默认值。
2. `protocol` 默认 HTTP，`role` 默认 SERVER；客户端提取器必须显式改为 `RouteRole.CLIENT`（confidence: 0.99）。
   > Evidence: `protocol: RouteProtocol = RouteProtocol.HTTP`、`role: RouteRole = RouteRole.SERVER`。
3. `method` 与 `line_number` 可以为空，适用于 MQ 或不提供 HTTP 方法的路由来源（confidence: 0.96）。
   > Evidence: `method: Optional[str] = None`、`line_number: Optional[int] = None`。
4. `extra` 是开放字典，可保存 broker、topic、client kind 等提取器特定数据，但没有统一 schema（confidence: 0.93）。
   > Evidence: `extra: Dict[str, Any] = field(default_factory=dict)`。

### `CrossServiceLink` 与 `WorkspaceTopology`

1. `CrossServiceLink.confidence` 默认 `1.0`；非精确匹配的构造方必须主动降低它（confidence: 0.99）。
   > Evidence: `confidence: float = 1.0`；HTTP 模板匹配显式写入 `0.8`。
2. 链接同时保存客户端和服务端的仓库、组件、函数信息，不能只靠路径还原调用方向（confidence: 0.98）。
   > Evidence: 字段包括 `client_repo`、`server_repo`、`client_component`、`server_component`、`client_function`、`server_function`。
3. `WorkspaceTopology.repos`、`routes`、`links`、`unmatched_routes` 都是列表，模型不保证 links 与 unmatched 互斥（confidence: 0.9）。
   > Evidence: 四个列表字段由调用方填充；`CrossServiceMatcher` 通过独立 unmatched 收集步骤维护二者。

## 数据流与序列化边界

1. 语言分析器创建 `Node` 和 `CallRelationship`，调用图解析器修改 `is_resolved`、`language` 或目标 ID。
2. `AnalysisService` 使用 `model_dump()` 转字典；兼容入口也返回字典，因此消费者必须区分原始模型与序列化结果。
3. `DependencyParser._build_components_from_analysis()` 把函数字典重新构造成 `Node`，再写入 `depends_on`；它不读取原始 `Node` 对象。
4. `CrossServiceMatcher` 以 `RouteNode` 为输入、以 `CrossServiceLink` 为输出，最后由 `WorkspaceTopology` 汇总。
5. Pydantic 校验只覆盖字段类型和必填性，不验证组件 ID 是否真实存在、路由键是否规范化或链接是否指向输入集合；这些语义检查仍在分析器内完成。

## Cross-References

- [AnalysisPipeline](./AnalysisPipeline.md)：生产、解析并序列化这些模型。
- [LanguageAnalyzers](./LanguageAnalyzers.md)：构造 `Node`、`CallRelationship` 并填充语言元数据。
- [RouteExtractors](./RouteExtractors.md)：构造 `RouteNode`。
- [GraphAndSort](./GraphAndSort.md)：把序列化函数重新构建为带 `depends_on` 的节点。
- 工作区消费入口参见仓库内 `repowiki/wiki/modules/MCP_Tools_Analysis.md`。

## Source Coverage and Regression Checklist

本页把源码覆盖与回归检查合并为一张维护清单。更新对应模块时，先确认 `resource` 与 `sources` 列出的文件仍存在，再逐项核对组件归属、公开接口和副作用；只有源码事实发生变化时才更新正文与约束置信度。

| Source ID | 源码资源 | 回归核对重点 |
| --- | --- | --- |
| `core` | `repo://codewiki/src/be/dependency_analyzer/models/core.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `analysis` | `repo://codewiki/src/be/dependency_analyzer/models/analysis.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `cross-service` | `repo://codewiki/src/be/dependency_analyzer/models/cross_service.py` | 组件、约束、接口与副作用是否仍与实现一致 |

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
