---
type: Concept
title: "阅读指南"
generated: { by: codewiki/reading_guide.py, at: 2026-12-01T04:51:02Z }
stale_after: 2099-12-31
description: "> 基于 PageRank 依赖分析自动生成。排名越靠前的组件被越多模块依赖，建议优先阅读。"
---
# 阅读指南

> 基于 PageRank 依赖分析自动生成。排名越靠前的组件被越多模块依赖，建议优先阅读。
> 排序依据为 PageRank 得分（综合考虑被依赖数量及依赖方自身的重要性），
> 表中「直接被依赖数」列为原始入度，仅供参考。

## 推荐阅读顺序

| # | 组件 | 类型 | 所属模块 | 直接被依赖数 | PageRank | 文件 |
|---|------|------|----------|--------------|----------|------|
| 1 | `CLILogger.debug` | method | - | 137 | 0.0098 | codewiki/cli/utils/logging.py |
| 2 | `CrossServiceMatcher.match` | method | - | 54 | 0.0034 | ...ency_analyzer/analysis/cross_service_matcher.py |
| 3 | `LazyComponentStore.values` | method | - | 58 | 0.0031 | codewiki/mcp/cache.py |
| 4 | `TreeSitterTSAnalyzer._get_node_text` | method | - | 26 | 0.0030 | .../be/dependency_analyzer/analyzers/typescript.py |
| 5 | `ModuleProgressBar.update` | method | - | 50 | 0.0028 | codewiki/cli/utils/progress.py |
| 6 | `CallRelationship` | class | - | 32 | 0.0025 | codewiki/src/be/dependency_analyzer/models/core.py |
| 7 | `Node` | class | - | 28 | 0.0022 | codewiki/src/be/dependency_analyzer/models/core.py |
| 8 | `TreeSitterTSAnalyzer._find_child_by_type` | method | - | 19 | 0.0022 | .../be/dependency_analyzer/analyzers/typescript.py |
| 9 | `_text` | function | - | 23 | 0.0021 | ...ki/src/be/dependency_analyzer/analyzers/dart.py |
| 10 | `TreeSitterJSAnalyzer._get_node_text` | method | - | 19 | 0.0020 | .../be/dependency_analyzer/analyzers/javascript.py |
| 11 | `_fact` | function | - | 15 | 0.0020 | codewiki/mcp/tools/artifact_facts.py |
| 12 | `_first_child` | function | - | 16 | 0.0016 | ...ki/src/be/dependency_analyzer/analyzers/dart.py |
| 13 | `LazyComponentStore.keys` | method | - | 30 | 0.0016 | codewiki/mcp/cache.py |
| 14 | `atomic_write` | function | - | 37 | 0.0016 | codewiki/src/store.py |
| 15 | `load_schema` | function | - | 34 | 0.0014 | codewiki/mcp/tools/page_router.py |
| 16 | `TreeSitterJSAnalyzer._find_child_by_type` | method | - | 14 | 0.0014 | .../be/dependency_analyzer/analyzers/javascript.py |
| 17 | `CLILogger.error` | method | - | 28 | 0.0013 | codewiki/cli/utils/logging.py |
| 18 | `TreeSitterZigAnalyzer._text` | method | - | 12 | 0.0013 | ...iki/src/be/dependency_analyzer/analyzers/zig.py |
| 19 | `repo_relative_path` | function | - | 21 | 0.0013 | .../src/be/dependency_analyzer/utils/repo_paths.py |
| 20 | `KnowledgeStore.write` | method | - | 20 | 0.0012 | codewiki/src/store.py |

---
*基于 3570 个组件、6094 条依赖边计算。*