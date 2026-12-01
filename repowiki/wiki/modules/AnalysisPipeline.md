---
type: Module
title: AnalysisPipeline
description: 仓库分析编排层，负责克隆与清理仓库、构建过滤后的文件树、调度多语言调用图分析，并提供跨服务匹配、基础设施扫描与拓扑渲染能力。
metadata:
  resource: codewiki/src/be/dependency_analyzer/analysis/
tags: [dependency-analysis, orchestration, call-graph, cross-service, repository]
generated: {by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z}
status: stable
stale_after: 2027-02-28
sources:
  - {id: analysis-service, resource: "repo://codewiki/src/be/dependency_analyzer/analysis/analysis_service.py", title: AnalysisService, last_modified: null}
  - {id: call-graph, resource: "repo://codewiki/src/be/dependency_analyzer/analysis/call_graph_analyzer.py", title: CallGraphAnalyzer, last_modified: null}
  - {id: cloning, resource: "repo://codewiki/src/be/dependency_analyzer/analysis/cloning.py", title: Git cloning utilities, last_modified: null}
  - {id: repo-analyzer, resource: "repo://codewiki/src/be/dependency_analyzer/analysis/repo_analyzer.py", title: Repository structure filtering, last_modified: null}
  - {id: service-detector, resource: "repo://codewiki/src/be/dependency_analyzer/analysis/service_detector.py", title: Monorepo service detection, last_modified: null}
  - {id: infra-scanner, resource: "repo://codewiki/src/be/dependency_analyzer/analysis/infra_scanner.py", title: Infrastructure scanner, last_modified: null}
  - {id: cross-service, resource: "repo://codewiki/src/be/dependency_analyzer/analysis/cross_service_matcher.py", title: CrossServiceMatcher, last_modified: null}
  - {id: topology, resource: "repo://codewiki/src/be/dependency_analyzer/analysis/topology_visualizer.py", title: TopologyVisualizer, last_modified: null}
---

# AnalysisPipeline

`AnalysisPipeline` 是依赖分析子系统的编排层。它把远程仓库或本地目录转换成过滤后的文件清单，再交给 `CallGraphAnalyzer` 生成组件、调用关系和路由节点。跨服务匹配、服务边界检测、基础设施扫描和拓扑渲染与编排层同目录，但由工作区层分别组合，不是 `analyze_repository_full()` 内部依次执行的固定阶段。

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `CallGraphAnalyzer.analyze_code_files` | 5 | 3 | 控制增量重解析、失败策略与解析顺序 |
| `CallGraphAnalyzer._resolve_callee` | 5 | 2 | 按语言与作用域防止跨语言误绑 |
| `AnalysisService.analyze_repository_full` | 4 | 2 | 远程全量分析及临时目录清理 |
| `RepoAnalyzer.analyze_repository_structure` | 4 | 2 | Git 忽略规则、边界与文件树过滤 |
| `CrossServiceMatcher._match_http_routes` | 4 | 2 | 跨仓库 HTTP 精确与模板匹配 |
| `clone_repository` | 3 | 2 | 浅克隆、五分钟超时与失败清理 |
| `detect_services` | 3 | 2 | 五路启发式检测并移除嵌套服务 |
| `timeout` | 2 | 1 | 仅 Unix 主线程提供信号超时 |

## Architecture Overview

```mermaid
flowchart TD
    Remote[GitHub URL] --> Clone[clone_repository]
    Local[Local repository] --> Structure
    Clone --> Service[AnalysisService]
    Service --> Structure[RepoAnalyzer]
    Structure --> Files[filtered file_tree]
    Files --> Extract[extract_code_files]
    Extract --> Filter[supported language filter]
    Filter --> Graph[CallGraphAnalyzer]
    Graph --> Lang[LanguageAnalyzers]
    Graph --> Routes[RouteExtractors]
    Lang --> Nodes[Node and CallRelationship]
    Routes --> RouteNodes[RouteNode]
    Nodes --> Resolve[cross-file resolution and dedupe]
    Resolve --> Result[AnalysisResult or dict]
    RouteNodes --> Match[CrossServiceMatcher]
    Match --> Topology[WorkspaceTopology]
    Topology --> Render[TopologyVisualizer]
```

`AnalysisService` 管远程仓库生命周期；`DependencyParser` 复用其受保护方法 `_analyze_structure()` 和 `_analyze_call_graph()` 处理本地仓库。`detect_services()`、`InfraScanner`、`CrossServiceMatcher` 和 `TopologyVisualizer` 是可组合的工作区能力，不直接参与单仓库 `AnalysisResult` 的构造。

## Component Responsibilities

### `AnalysisService`

- `analyze_repository_full(github_url, include_patterns, exclude_patterns)`：克隆仓库，构建文件树，生成调用图，读取根目录 README，组装 `AnalysisResult`。
- `analyze_repository_structure_only()`：只克隆并扫描文件结构，返回 `repository`、`file_tree`、`file_summary`。
- `analyze_local_repository(repo_path, max_files=100, languages=None)`：本地入口；按语言过滤后截取前 `max_files` 个文件，返回精简字典而非 `AnalysisResult`。
- `_clone_repository()` 把临时目录加入 `_temp_directories`；正常路径、异常路径和 `cleanup_all()` 都调用 `cleanup_repository()`。
- 模块级 `analyze_repository()` 与 `analyze_repository_structure_only()` 保留 `(result, None)` 兼容返回形式。

### `CallGraphAnalyzer`

- `extract_code_files()` 按 `CODE_EXTENSIONS` 从文件树提取代码文件；不在此方法内排除测试文件。
- `_route_contextual_headers()` 根据 C++ 信号和仓库 C/C++ 组成，把歧义 `.h` 路由为 C 或 C++。
- `_analyze_code_file()` 在安全读取后跳过疑似压缩文件，经 `analyzers/registry.py` 的语言注册表分派（`get_language_analyzer(language)` 返回工厂，未注册语言静默跳过），再执行 HTTP/MQ 路由提取。
- `_analyze_with(analyzer, file_path, content, repo_dir, language)` 是统一执行入口：调用工厂、收集组件与调用边；`AnalyzerContext` dataclass 承载跨文件状态（Python 项目模块、Go 可见域、Lean 仓库级解析状态、Rust impl 索引）。
- `analyze_code_files()` 汇总节点和关系，执行语言专用的跨文件解析、缓存合并、去重和 Cytoscape 可视化数据生成。
- `_resolve_call_relationships()` 先保留已解析且目标存在的边，再解析剩余引用，最后过滤已判定为外部符号的未解析边。

### 文件树与仓库边界

- `RepoAnalyzer` 生成仅包含文件、目录、相对路径、扩展名和字节大小的树；空目录不保留，权限错误被跳过。
- `GitIgnoreFilter` 在 Git worktree 内调用 `git ls-files --others --ignored --exclude-standard --directory -z`；非 Git 目录回退到 `pathspec.GitIgnoreSpec`。
- `RepositoryBoundaryFilter` 跳过未声明的嵌套 Git checkout，但保留 `.gitmodules` 中声明且未逃逸的子模块路径。
- 默认排除模式与调用方 `exclude_patterns` 合并；调用方 `include_patterns` 非空时完全替换默认包含模式。

### 工作区能力

- `detect_services()` 依次使用 compose、Dockerfile、构建清单、约定目录和 Spring 配置检测 monorepo 子服务。
- `InfraScanner.scan()` 合并 compose、`.env` 与 Spring 配置中的服务信息，返回 `Dict[str, InfraServiceInfo]`。
- `CrossServiceMatcher.match()` 只执行 HTTP 和 MQ 两个已实现阶段，输出匹配链接和未匹配路由。
- `TopologyVisualizer` 将 `WorkspaceTopology` 渲染为 Mermaid、服务对聚合摘要、API 表和未匹配路由表。

## 关键约束与异常

### `AnalysisService.analyze_repository_full`

1. 全量分析必须包含结构统计和调用图统计；`analysis_type` 固定为 `full`（confidence: 0.98）。
   > Evidence: `AnalysisResult(... summary={**structure_result["summary"], **call_graph_result["call_graph"], "analysis_type": "full"})` — 结果类型和摘要合并由构造函数直接决定。
2. 任何阶段失败都转换为 `RuntimeError("Repository analysis failed: ...")`，原异常仅作为消息内容保留（confidence: 0.97）。
   > Evidence: `except Exception as e: ... raise RuntimeError(f"Repository analysis failed: {str(e)}")` — 统一包装远程入口异常。
3. README 只查仓库根目录的四个固定名称，且读取前必须通过路径安全检查（confidence: 0.95）。
   > Evidence: `possible_readme_names = ["README.md", "README", "readme.md", "README.txt"]`；`assert_safe_path(base, p)` — 名称集合与安全检查相邻执行。
4. 清理失败不会回滚已生成结果；清理函数返回布尔值，但编排层不检查它（confidence: 0.9）。
   > Evidence: `self._cleanup_repository(temp_dir)` 后直接 `return analysis_result`；`_cleanup_repository()` 忽略 `cleanup_repository()` 的返回值。

### `CallGraphAnalyzer.analyze_code_files`

1. Zig 和 Lean 的变化会触发该语言全量重解析，不能只解析差量文件（confidence: 0.99）。
   > Evidence: `skipped_paths = {p for p in skipped_paths if Path(p).suffix.lower() not in {".zig", ".lean"}}` — 这两种扩展名从跳过集合移除。
2. 缺少 `dart_raw_dependencies` 的旧 Dart 缓存必须重解析，避免按目标名复活失效边（confidence: 0.98）。
   > Evidence: `and "dart_raw_dependencies" not in node.metadata` — 旧缓存路径被移出 `skip_file_paths`。
3. Lean 单文件异常直接中止仓库分析；其他语言的单文件异常在 `_analyze_with` 内记日志后继续，不计入 files_failed 统计（confidence: 0.99）。
   > Evidence: `_analyze_with` 的 `except Exception` 分支 `if language == "lean": raise`；其余语言 `logger.error` 后 return——原 c/cpp/zig 分支异常上抛计 files_failed 的行为已废弃，统一吞掉保证部分失败不阻断全仓分析。
4. grammar 预检发生在逐文件循环之前，请求的受支持 grammar 无法加载时不得退化为零节点（confidence: 0.98）。
   > Evidence: `ensure_grammars(f["language"] for f in code_files)` 位于 `for idx, file_info in enumerate(code_files, 1)` 之前。
5. 最终调用边按 `(caller, callee)` 去重，只保留第一次出现的关系（confidence: 0.98）。
   > Evidence: `key = (rel.caller, rel.callee)`；`if key not in seen` — 去重不考虑行号。

风险：`languages_found` 从过滤后的 `code_files` 推导，不等于实际成功解析的语言集合；`files_analyzed` 也只统计未从循环抛出的文件，分析器内部吞掉的异常仍可能被计为成功。可视化只包含 `is_resolved=True` 的边，未解析调用不会出现在 Cytoscape 边中。

### `CallGraphAnalyzer._resolve_callee`

1. Go、Scala、Dart、Lean 使用各自的作用域解析器，失败后不得按裸名回退（confidence: 0.99）。
   > Evidence: `_has_authoritative_resolution()` 对这五种语言返回 `True`，未解析边随后被过滤。
2. Zig 只接受完整组件 ID，不接受裸方法名（confidence: 0.98）。
   > Evidence: `if "::" not in relationship.callee: return None`。
3. Ruby 隐式调用保留 `ruby:implicit:` 身份，限定调用不得降级为裸方法名（confidence: 0.96）。
   > Evidence: `implicit = callee_name.startswith(RUBY_IMPLICIT_PREFIX)`；注释明确禁止把 `Missing.run` 降级成 `run`。
4. 全局回退命中已知调用方语言时不接受不同语言的目标（confidence: 0.97）。
   > Evidence: `if target and target.language and target.language != caller_language: return None`。
5. 通用精确索引或简单名索引只在候选唯一时返回（confidence: 0.99）。
   > Evidence: `_unique_match()` 使用 `return matches[0] if len(matches) == 1 else None`。

### `RepoAnalyzer` 与 `clone_repository`

- Git 忽略规则优先通过 Git 自身计算，以保留嵌套 `.gitignore`、全局排除和 tracked-file 语义（confidence: 0.98）。
  > Evidence: `git ls-files --others --ignored --exclude-standard --directory -z` — 查询的是 Git 判定的忽略路径。
- 符号链接和不逃逸仓库根目录的路径被拒绝（confidence: 0.99）。
  > Evidence: `if path.is_symlink(): return None`；`if not path.resolve().is_relative_to(base_path.resolve()): return None`。
- 子模块路径必须位于 owner 内，绝对路径与逃逸路径会被警告并跳过（confidence: 0.98）。
  > Evidence: `if relative.is_absolute() or path == owner or not path.is_relative_to(owner): ... continue`。
- `git clone` 使用 `--depth 1 --filter=blob:none`，超时为 300 秒（confidence: 0.99）。
  > Evidence: 参数列表包含 `"--depth", "1", "--filter=blob:none"`，并设置 `timeout=300`。
- 超时、非零退出和找不到 Git 都会清理临时目录并抛出 `RuntimeError`（confidence: 0.98）。
  > Evidence: 三个异常分支均先调用 `cleanup_repository_safe(temp_dir)` 再 `raise RuntimeError`。

### `CrossServiceMatcher`

- HTTP 精确匹配只连接不同仓库；同一仓库的 client/server 不生成跨服务链接（confidence: 0.99）。
  > Evidence: `if srv_repo == repo_name: continue`。
- HTTP 模板回退只比较路径段数相同的候选，`{}` 匹配任意非空段（confidence: 0.98）。
  > Evidence: `fuzzy_index[seg_count]` 分桶；`path_matches_template()` 先比较 `len(c_segs) != len(t_segs)`。
- 精确匹配置信度为 `1.0`，HTTP 模板匹配置信度为 `0.8`（confidence: 0.99）。
  > Evidence: 两个构造分支分别写入 `confidence=1.0` 与 `confidence=0.8`。
- MQ 只按 `route_key` 精确匹配 producer 与 consumer，且排除同仓库（confidence: 0.98）。
  > Evidence: `consumer_index[route.route_key]`；`if cons_repo == repo_name: continue`。

## 关键数据流与接口契约

### 远程全量分析

输入是 GitHub URL 和可选 include/exclude glob。远程 URL 先经 `sanitize_github_url()` 转为克隆地址，但 `_parse_repository_info()` 仍解析原始 URL；带额外路径或查询参数的 URL 可能使克隆目标与展示元数据不一致。该边界属于调用方需要归一化 URL 的理由，代码没有在服务层再次校验。

返回 `AnalysisResult`：

- `functions` 是 `Node.model_dump()` 列表；`relationships` 是 `CallRelationship.model_dump()` 列表。
- `summary` 合并 `total_files`、`total_size_kb` 与调用图统计，并增加 `analysis_type`、`languages_analyzed`。
- `routes` 由 `CallGraphAnalyzer.analyze_code_files()` 返回，但 `AnalysisResult` 模型没有 `routes` 字段，因此远程全量结果不保留路由列表。
- 成功返回前删除克隆目录；`Repository.clone_path` 仍保留已删除的临时路径。

### 本地增量分析

`DependencyParser.parse_repository()` 把 `skip_file_paths` 与 `cached_components` 传入 `_analyze_call_graph()`。跳过路径同时按原值和仓库相对路径归一化。缓存合并不是通用复制：Go 会重算隐式接口链接；Scala 会丢弃可能因新增声明而歧义的旧边；Dart 在重建 visible scope 后复核原始引用；Vue、Zig、Lean 只保留仍存在文件和仍存在目标的边。

### 超时与失败语义

`timeout(30)` 只在存在 `SIGALRM` 且运行于主线程时生效；Windows 或 `asyncio.to_thread` 工作线程直接放弃超时保护。`TimeoutError` 继承 `BaseException`，目的是绕过语言分析器内的 `except Exception`，由 `_analyze_code_file()` 统一捕获。其他异常大多被限制在单文件范围，Lean 除外。

## Cross-References

- [AnalyzerModels](./AnalyzerModels.md)：`AnalysisResult`、`Node`、`CallRelationship`、路由与拓扑模型。
- [AnalyzerUtils](./AnalyzerUtils.md)：文件过滤、安全读取、外部符号识别、grammar 与路径规范化。
- [GraphAndSort](./GraphAndSort.md)：`DependencyParser` 消费本模块结果并构建依赖图。
- [LanguageAnalyzers](./LanguageAnalyzers.md)：`CallGraphAnalyzer` 分派的语言专用解析器。
- [RouteExtractors](./RouteExtractors.md)：HTTP/MQ `RouteNode` 的生产者。
- 上层持久化与工作区编排参见仓库内 `repowiki/wiki/modules/MCP_Tools_Analysis.md` 与 `repowiki/wiki/modules/DependencyAnalyzer.md`。

## Source Coverage and Regression Checklist

本页把源码覆盖与回归检查合并为一张维护清单。更新对应模块时，先确认 `resource` 与 `sources` 列出的文件仍存在，再逐项核对组件归属、公开接口和副作用；只有源码事实发生变化时才更新正文与约束置信度。

| Source ID | 源码资源 | 回归核对重点 |
| --- | --- | --- |
| `analysis-service` | `repo://codewiki/src/be/dependency_analyzer/analysis/analysis_service.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `call-graph` | `repo://codewiki/src/be/dependency_analyzer/analysis/call_graph_analyzer.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `cloning` | `repo://codewiki/src/be/dependency_analyzer/analysis/cloning.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `repo-analyzer` | `repo://codewiki/src/be/dependency_analyzer/analysis/repo_analyzer.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `service-detector` | `repo://codewiki/src/be/dependency_analyzer/analysis/service_detector.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `infra-scanner` | `repo://codewiki/src/be/dependency_analyzer/analysis/infra_scanner.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `cross-service` | `repo://codewiki/src/be/dependency_analyzer/analysis/cross_service_matcher.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `topology` | `repo://codewiki/src/be/dependency_analyzer/analysis/topology_visualizer.py` | 组件、约束、接口与副作用是否仍与实现一致 |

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
