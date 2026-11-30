---
type: Module
title: GraphAndSort
description: 把分析结果转换为持久化依赖图，并在组件图上执行 SCC 检测、环消解、拓扑排序、PageRank、影响分析与叶子节点筛选。
metadata:
  resource: codewiki/src/be/dependency_analyzer/
tags: [dependency-graph, topology, tarjan, pagerank, traversal, sorting]
generated: {by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z}
status: stable
stale_after: 2027-02-28
sources:
  - {id: ast-parser, resource: "repo://codewiki/src/be/dependency_analyzer/ast_parser.py", title: DependencyParser, last_modified: null}
  - {id: graph-builder, resource: "repo://codewiki/src/be/dependency_analyzer/dependency_graphs_builder.py", title: Dependency graph builder, last_modified: null}
  - {id: topo-sort, resource: "repo://codewiki/src/be/dependency_analyzer/topo_sort.py", title: Graph algorithms, last_modified: null}
---

# GraphAndSort

`GraphAndSort` 位于调用图分析与下游文档/工具消费之间。它把 `AnalysisService` 的序列化函数转换为 `Node.depends_on`，保存依赖图 JSON，并在有向图上提供排序、关键节点和影响范围查询。图的方向约定贯穿全部算法：边 `A -> B` 始终表示 `A` 依赖 `B`。

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `detect_cycles` | 3 | 2 | Tarjan SCC 检测，但忽略自环 |
| `resolve_cycles` | 3 | 3 | 每个 SCC 只删第一条边 |
| `topological_sort` | 4 | 2 | Kahn 排序并返回依赖优先顺序 |
| `get_leaf_nodes` | 4 | 2 | 按入度定义叶子并做阈值裁剪 |
| `transitive_impact` | 4 | 2 | 有向/无向 BFS 与最短路径 |
| `DependencyParser._build_components_from_analysis` | 4 | 3 | 名称映射、fallback 与依赖写入 |
| `build_graph_from_components` | 3 | 2 | 过滤外部目标并保留内部依赖 |

## Architecture Overview

```mermaid
flowchart TD
    Analysis[AnalysisService result] --> Parser[DependencyParser]
    Cached[skip paths and cached components] --> Parser
    Parser --> Components[Node map]
    Components --> Save[dependency_graph.json]
    Components --> Graph[build_graph_from_components]
    Graph --> Leaves[get_leaf_nodes]
    Graph --> Cycles[detect_cycles]
    Cycles --> Resolve[resolve_cycles]
    Resolve --> Topo[topological_sort]
    Resolve --> DFS[dependency_first_dfs]
    Graph --> Rank[compute_pagerank]
    Graph --> Impact[transitive_impact]
    Components --> Output[components keep_leaf_nodes routes]
```

`DependencyParser` 负责格式转换和持久化；`topo_sort.py` 只接收普通字典图，不依赖 Pydantic 对象。因此排序算法可用于调用图，也可用于任意同方向约定的组件依赖图。

## 图方向示例

```text
组件 A 依赖 B 和 C：
graph = {"A": {"B", "C"}, "B": set(), "C": set()}

natural incoming edges:
B <- A
C <- A

get_leaf_nodes():
B、C 没有其他节点依赖它们，因此是 leaf。

topological_sort():
B/C 先进入结果，A 最后进入；反转后 A 可能先输出。
```

该示例说明 leaf 与拓扑顺序不是同一概念：leaf 关注“是否被别人依赖”，拓扑排序关注“依赖是否已经处理”。`dependency_first_dfs()` 则从无 dependents 的 A 出发，先访问 B/C，再输出 A。

## Component Responsibilities

### `ast_parser.py`

- `DependencyParser.__init__()` 接收 include/exclude 配置并创建 `AnalysisService`。
- `parse_repository()` 依次执行结构分析、增量调用图分析和组件图构建，并保存 `self.routes`。
- `_build_components_from_analysis()` 为每个有 `component_id` 的函数创建 `Node`，建立 legacy ID 映射和裸名映射。
- `save_dependency_graph()` 把 `depends_on` 集合转列表，以 UTF-8 JSON 保存。

### `dependency_graphs_builder.py`

- 确保输出目录存在，以清洗后的仓库名生成 `<repo>_dependency_graph.json`。
- 从全局 `Config` 读取 include/exclude 模式并传给 parser。
- 组合 `build_graph_from_components()` 与 `get_leaf_nodes()`，再过滤错误语义的叶子 ID。
- 返回 `components`、`keep_leaf_nodes`、`routes` 三部分。

### `topo_sort.py`

| 函数 | 职责 |
|---|---|
| `build_graph_from_components` | 把组件依赖转换为普通邻接字典。 |
| `get_leaf_nodes` | 找出没有其他组件依赖它的节点。 |
| `detect_cycles` | 用 Tarjan 算法返回强连通分量。 |
| `resolve_cycles` | 通过删边尝试构造无环图。 |
| `topological_sort` | Kahn 排序，输出依赖优先列表。 |
| `dependency_first_dfs` | 从根节点出发生成依赖优先遍历。 |
| `compute_pagerank` | 计算被依赖程度导向的重要性分数。 |
| `find_isolated_nodes` | 找入度和出度均为零的节点。 |
| `transitive_impact` | 沿依赖方向或反方向做有限深度 BFS。 |
| `resolve_files_to_components` | 用路径相等或后缀匹配定位组件。 |

## 关键约束与异常

### 组件图构建

1. 边 `A -> B` 只表示 `A depends_on B`，不能按“被调用方向”以外的语义解释（confidence: 0.99）。
   > Evidence: `graph.setdefault(node_id, set()).add(dep_id)`，其中 `dep_id` 来自 `node.depends_on`。
2. 依赖目标不在 `components` 中时边被丢弃，图不会保留指向外部节点的悬空边（confidence: 0.99）。
   > Evidence: `if dep_id not in components: continue`。
3. `leaf` 定义为没有其他节点依赖它，即自然图中入度为零，而不是出度为零（confidence: 0.99）。
   > Evidence: `depended_by[dep_id].add(node_id)`，最终收集 `not dependents` 的节点。
4. `get_leaf_nodes()` 默认阈值是 `max(400, int(len(components) * 0.05))`，不是固定 5% 或固定 400（confidence: 0.99）。
   > Evidence: `threshold = max(400, int(len(components) * 0.05))`。
5. 当叶子数超过阈值时，会移除仍被其他节点依赖的叶子，但不去重新的叶节点集合；返回结果可能少于阈值而不是严格截断（confidence: 0.92）。
   > Evidence: 代码执行集合差运算后直接返回，没有再次迭代或切片。

### `DependencyParser` 的身份与 fallback

1. 没有 `component_id` 的函数不会进入组件图，即使它存在于原始 `functions` 列表中（confidence: 0.99）。
   > Evidence: `if not component_id: continue`。
2. legacy ID 使用 `<file_path>:<name>`，与主要组件 ID 的 `path::name` 形式不同，映射表负责兼容两种关系目标（confidence: 0.98）。
   > Evidence: `legacy_id = f"{node_data["file_path"]}:{node_data["name"]}"`。
3. 裸名映射只保存第一个同名组件；重名节点的结果依赖函数列表顺序（confidence: 0.99）。
   > Evidence: `name_to_id.setdefault(name, node_id)`。
4. caller 必须已存在于组件图中；未知 caller 的关系被跳过，callee 才允许 legacy/裸名 fallback（confidence: 0.98）。
   > Evidence: `if caller_id not in self.components: continue`；随后才解析 callee。
5. 模块 ID 对 `::` 取文件部分，对点分 ID 取父模块；两种身份格式并存（confidence: 0.96）。
   > Evidence: `if "::" in node_id: ... else: module_id = node_id.rsplit(".", 1)[0]`。

风险：裸名 fallback 在跨文件重名时可能绑定到错误组件；`name_to_id` 只保留首个候选，没有歧义检测。该风险由上游调用图解析优先填充限定 ID 来降低，但模型层不强制。

### 环检测与消解

1. `detect_cycles()` 只返回长度大于 1 的 SCC；自环不会被报告为环（confidence: 0.99）。
   > Evidence: `if len(scc) > 1: cycles.append(scc)`。
2. Tarjan 算法使用显式栈与索引表，递归实现可能受 Python 递归深度限制（confidence: 0.9）。
   > Evidence: `_strongconnect(v)` 递归访问 `strongconnect(w)`，没有显式深度参数。
3. `resolve_cycles()` 复制输入图，不原地修改调用方数据（confidence: 0.99）。
   > Evidence: `graph = {node: set(deps) for node, deps in graph.items()}`。
4. 每个 SCC 只删除从头找到的第一条实际边，然后立即 `break`；复杂 SCC 不一定一次变成无环（confidence: 0.99）。
   > Evidence: 找到边后 `graph[node].remove(dep)` 并 `break`，没有重复检测循环。
5. 自环既不在 `detect_cycles()` 结果中，也不会被 `resolve_cycles()` 删除，可能使后续 Kahn 排序无法完成（confidence: 0.97）。
   > Evidence: 自环被 SCC 长度条件排除；resolve 只遍历检测返回的 cycles。

### 排序与遍历

1. `topological_sort()` 先消解已检测到的多节点环，再执行 Kahn 算法（confidence: 0.99）。
   > Evidence: `graph = resolve_cycles(graph)` 位于入度计算之前。
2. `reverse_adj[node]` 保存依赖该节点的 dependents；算法出队的是依赖已经处理完成的节点（confidence: 0.98）。
   > Evidence: `reverse_adj[dep].add(node)`，处理后执行 `for dependent in reverse_adj[node]`。
3. 排序结果最后反转，使被依赖者先于依赖者出现（confidence: 0.99）。
   > Evidence: 函数末尾 `result.reverse()`。
4. 若环消解后仍有节点未输出，函数记录警告并返回图中 key 的插入顺序，不抛异常（confidence: 0.98）。
   > Evidence: `if len(result) != len(graph): logger.warning(...)`。
5. `dependency_first_dfs()` 的 root 是没有其他节点依赖它的节点，即自然图入度为零；遍历先访问依赖再 append 当前节点（confidence: 0.98）。
   > Evidence: root 来自 `not has_dependents[node]`；DFS 中先递归 `deps` 后 `result.append(node)`。

### PageRank、影响与路径解析

1. `compute_pagerank()` 沿反向边传播分数，被多个组件依赖的节点获得更高重要性（confidence: 0.98）。
   > Evidence: 邻接遍历 `for dependent in reverse_adj[node]: contributions[dependent] += ...`。
2. PageRank 默认阻尼为 `0.85`，最多 100 次迭代，收敛阈值为 `1e-6`（confidence: 0.99）。
   > Evidence: 函数默认参数与循环条件直接给出三项数值。
3. `transitive_impact()` 默认沿 depended_by 方向查询“谁依赖我”，也可以查询 depends_on 或 both（confidence: 0.99）。
   > Evidence: 参数 `direction="depended_by"`；分支处理 `depends_on` 与 `both`。
4. BFS 最大深度默认为 10；起点深度为 0，所以深度 1 才是直接邻居（confidence: 0.98）。
   > Evidence: `max_depth: int = 10`；初始 `(start, 0)`，扩展条件为 `depth < max_depth`。
5. `both` 方向合并同节点时保留较小深度和较短路径，避免覆盖出更差路径（confidence: 0.98）。
   > Evidence: 比较 `new_depth < existing_depth or (new_depth == existing_depth and new_path < existing_path)`。
6. `resolve_files_to_components()` 允许相对路径相等或互相后缀匹配，可能把 `a/foo.py` 与 `foo.py` 视为同文件（confidence: 0.92）。
   > Evidence: 同时检查 `component_path.endswith(file_path)` 与 `file_path.endswith(component_path)`。

## 关键数据流与接口契约

`parse_repository()` 接收 `skip_file_paths` 和 `cached_components`，不是只接收一个仓库路径。调用图结果中的 `routes` 被单独保存在 parser 上，与 `components`、`keep_leaf_nodes` 一起返回，避免依赖图 JSON 承担路由拓扑职责。

`build_dependency_graph()` 的默认 `valid_types` 是 `class`、`interface`、`struct`；如果组件中完全没有这三种类型，才加入 `function`。随后过滤空字符串及包含错误语义的叶子 ID。该过滤是生成下游输入的启发式步骤，不代表这些节点在调用图中无效。

JSON 持久化只转换 `depends_on` 集合，不复制整个模型；可视化、源码、metadata 等其他字段是否输出由保存函数实际选取的字典决定。

## Cross-References

- [AnalysisPipeline](./AnalysisPipeline.md)：提供原始 functions、relationships、routes 和增量缓存。
- [AnalyzerModels](./AnalyzerModels.md)：定义 `Node`、`CallRelationship` 与 `AnalysisResult`。
- [AnalyzerUtils](./AnalyzerUtils.md)：提供文件过滤和启发式入口规则。
- [LanguageAnalyzers](./LanguageAnalyzers.md)：决定 component_type、qualified_name 与依赖边质量。
- 下游文档选择逻辑参见仓库内 `repowiki/wiki/modules/DependencyAnalyzer.md`。

## Source Coverage and Regression Checklist

本页把源码覆盖与回归检查合并为一张维护清单。更新对应模块时，先确认 `resource` 与 `sources` 列出的文件仍存在，再逐项核对组件归属、公开接口和副作用；只有源码事实发生变化时才更新正文与约束置信度。

| Source ID | 源码资源 | 回归核对重点 |
| --- | --- | --- |
| `ast-parser` | `repo://codewiki/src/be/dependency_analyzer/ast_parser.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `graph-builder` | `repo://codewiki/src/be/dependency_analyzer/dependency_graphs_builder.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `topo-sort` | `repo://codewiki/src/be/dependency_analyzer/topo_sort.py` | 组件、约束、接口与副作用是否仍与实现一致 |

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
