---
type: Module
title: DependencyAnalyzer
description: CodeWiki 的多语言代码分析顶层模块，包含仓库结构分析、符号与调用关系提取、HTTP/MQ 路由提取、依赖图构建、叶优先排序，以及可组合的服务探测和跨服务匹配能力。
metadata:
  resource: codewiki/src/be/dependency_analyzer/
tags: [dependency-analysis, tree-sitter, call-graph, multi-language, topology]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:11:15Z }
status: stable
stale_after: 2027-02-28
---

# DependencyAnalyzer

## 模块职责

`DependencyAnalyzer` 把本地或远程代码仓库转换为可供文档生成和知识检索消费的结构化分析结果。它的职责边界从仓库克隆、文件树构建开始，覆盖多语言符号解析、调用关系解析、HTTP/MQ 路由提取、服务与基础设施识别、跨服务链接匹配，最终产出组件索引、依赖图和叶优先处理顺序。

当前模块树为其分配了 6 个叶子模块，共覆盖 964 个组件、49 个源码文件。父模块本身不保存组件，组件全部由子模块认领；这种结构让编排、解析、建模、图算法和公共能力可以独立演进。

## 子模块架构

| 子模块 | 组件数 | 文件数 | 职责 |
| --- | ---: | ---: | --- |
| [AnalysisPipeline](AnalysisPipeline.md) | 153 | 8 | 仓库克隆与结构校验、调用图分析；服务/基础设施探测、跨服务匹配与拓扑可视化由 MCP 工作区组合 |
| [AnalyzerModels](AnalyzerModels.md) | 11 | 3 | `Node`、`Repository`、`CallRelationship`、`RouteNode`、`CrossServiceLink`、`WorkspaceTopology` 等数据契约 |
| [AnalyzerUtils](AnalyzerUtils.md) | 27 | 6 | 外部符号归一、路径与路由键规范化、入口点判定、安全文件访问、日志配置 |
| [GraphAndSort](GraphAndSort.md) | 21 | 3 | 依赖图构建、Tarjan 强连通分量环检测、叶节点提取与拓扑排序 |
| [LanguageAnalyzers](LanguageAnalyzers.md) | 680 | 23 | Python、JavaScript、TypeScript、Java、Kotlin、C#、C、C++、PHP、Go、Rust、Ruby、Dart、Scala、Lean、Zig、Vue 等语言分析器 |
| [RouteExtractors](RouteExtractors.md) | 72 | 6 | HTTP 路由与 Kafka、RabbitMQ、RocketMQ 等消息路由提取 |

```mermaid
graph TD
    SRC[本地或远程源码仓库] --> AP[AnalysisPipeline](AnalysisPipeline.md)
    AP --> CG[CallGraphAnalyzer]
    CG --> LA[LanguageAnalyzers](LanguageAnalyzers.md)
    CG --> RE[RouteExtractors](RouteExtractors.md)
    LA --> AM[AnalyzerModels](AnalyzerModels.md)
    RE --> AM
    AM --> GS[GraphAndSort](GraphAndSort.md)
    GS --> ORDER[叶优先处理顺序]
    ORDER --> LLM[LLM_Backend](LLM_Backend.md)
    AM -. 工作区工具组合 .-> SD[ServiceDetector / InfraScanner]
    AM --> CSM[CrossServiceMatcher]
    SD --> CSM
    CSM --> TV[TopologyVisualizer]
    AM --> TV
    TV --> LLM
    AU[AnalyzerUtils](AnalyzerUtils.md) -. 符号与路径规范化 .-> LA
    AU -. 路由键与入口点 .-> RE
    AU -. 图构建支撑 .-> GS
```

## 组件职责

### AnalysisPipeline

`AnalysisService` 是单仓库分析入口，负责把仓库输入转换为完整的 `AnalysisResult`。它先通过 `cloning` 与 `repo_analyzer` 完成远程仓库克隆或本地仓库结构分析，再调用 `CallGraphAnalyzer` 提取组件、调用关系和路由；它本身不执行服务探测、跨服务匹配或叶优先排序。

`CallGraphAnalyzer` 根据文件扩展名和仓库语言配置调度具体语言分析器，并把各分析器返回的组件合并到统一索引。它同时维护跨文件符号解析索引，处理 Python 点分包名、Go 包名、Rust `impl` 块、Scala 声明包、Vue 单文件组件和 Zig 模块等语言特有的作用域规则。

`DependencyParser` 与 `DependencyGraphBuilder` 在文档生成链路中解析仓库、保存依赖图、提取叶节点，并从解析器收集 HTTP/MQ 路由。`ServiceDetector`、`InfraScanner`、`CrossServiceMatcher` 与 `TopologyVisualizer` 是 MCP 工作区工具组合调用的能力，用于在单仓库分析结果之外构建跨仓库服务拓扑，不属于 `AnalysisService` 的单仓库职责。

### AnalyzerModels

`AnalyzerModels` 定义子模块之间的稳定数据契约。组件节点使用 `Node` 表达，调用边使用 `CallRelationship` 表达，路由使用 `RouteNode` 表达，跨服务匹配结果使用 `CrossServiceLink` 和 `WorkspaceTopology` 表达。模型集中在少量文件中，避免语言分析器各自定义不兼容的字典结构。

### AnalyzerUtils

公共工具处理跨语言共享的规范化问题：`external_symbols` 识别并过滤外部符号，`path_canonicalizer` 统一仓库路径和路由键，`patterns` 与入口点逻辑识别服务入口，`security` 提供受限路径读取，`logging_config` 统一日志配置。这些能力不改变分析语义，但决定不同分析器结果能否正确合并。

### GraphAndSort

`DependencyParser` 与 `DependencyGraphBuilder` 基于组件和调用关系构建有向图。`topo_sort` 使用 Tarjan 算法识别强连通分量，对环进行消解或标记，再提取叶节点并生成稳定的处理顺序。该顺序是 LLM 自底向上生成文档的重要输入，由图构建层负责，而不是 `AnalysisService` 的返回步骤。

### LanguageAnalyzers

语言分析器以 Tree-sitter 或语言自带解析器为基础，为每种语言提供组件提取和调用关系解析。新语言接入时通常需要同时提供分析器、扩展名映射和必要的路由提取支持；模块通过注册表与文件类型分派保持 `CallGraphAnalyzer` 的调度逻辑稳定。

### RouteExtractors

路由提取器从框架注解、路由注册调用和配置文件中抽取 HTTP 端点，并从消息队列模式中抽取生产者与消费者。输出统一为 `RouteNode`，当前内置提取覆盖 HTTP 与 MQ；gRPC、GraphQL 只是协议枚举值，不能据此认定已有对应提取器。

## 跨模块数据流

```mermaid
sequenceDiagram
    participant Caller as CLI / MCP 工具
    participant AS as AnalysisService
    participant RA as RepoAnalyzer
    participant CG as CallGraphAnalyzer
    participant LA as LanguageAnalyzers
    participant RE as RouteExtractors
    participant OUT as 分析结果

    Caller->>AS: analyze_local_repository / analyze_repository_full
    AS->>RA: 构建文件树并应用 include/exclude
    RA-->>AS: 文件列表与仓库信息
    AS->>CG: analyze_code_files
    CG->>LA: 按语言分派解析
    LA-->>CG: Node / CallRelationship
    CG->>RE: 提取 HTTP / MQ 路由
    RE-->>CG: RouteNode
    CG-->>AS: 组件、调用边、路由
    AS-->>OUT: AnalysisResult（不含叶优先顺序）

    participant DP as DependencyGraphBuilder
    participant GS as GraphAndSort
    Caller->>DP: build_dependency_graph
    DP->>DP: 解析仓库并收集 parser.routes
    DP->>GS: 构建有向图
    GS-->>DP: 叶节点与处理顺序
    DP-->>Caller: components / leaf_nodes / routes
```

## 设计约束

- **唯一组件身份**：组件 ID 使用 `file_path::name`，同一组件只能归属于一个文档模块，避免重复生成和检索歧义。
- **语言扩展必须保留组件身份**：Vue、Scala、Zig 等分析器不能只返回裸符号名；必须保留文件路径和声明作用域，否则跨文件解析会错配。
- **外部符号与项目内符号分离**：第三方库调用可以保留为关系元数据，但不能被误判为本仓库组件。
- **环不能阻塞文档生成**：拓扑排序必须识别强连通分量，并为环内节点给出确定性顺序。
- **跨服务匹配依赖规范化路由键**：路径模板、HTTP 方法和消息主题需要先规范化，再进入匹配阶段。
- **大仓库分析必须可增量**：MCP 层通过缓存和文件指纹复用未变化文件结果，`DependencyAnalyzer` 的输出需要支持该增量消费方式。

## 相关模块

- [AnalysisPipeline](AnalysisPipeline.md)：分析编排与仓库输入处理。
- [AnalyzerModels](AnalyzerModels.md)：统一数据契约。
- [AnalyzerUtils](AnalyzerUtils.md)：跨语言规范化与公共工具。
- [GraphAndSort](GraphAndSort.md)：依赖图、环检测和叶优先排序。
- [LanguageAnalyzers](LanguageAnalyzers.md)：多语言组件与调用关系解析。
- [RouteExtractors](RouteExtractors.md)：HTTP 与消息路由提取。
- [LLM_Backend](LLM_Backend.md)：消费分析结果生成文档。
- [MCP_Tools_Analysis](MCP_Tools_Analysis.md)：暴露 `analyze_repo`、`analyze_workspace` 等工具。
- [MCP_Tools_Dependency](MCP_Tools_Dependency.md)：暴露组件、依赖、跨服务和影响面查询。
- [MCP_Cache](MCP_Cache.md)：缓存组件索引与增量分析结果。
- [SharedConfig](SharedConfig.md)：提供仓库路径、包含/排除模式和输出目录配置。
