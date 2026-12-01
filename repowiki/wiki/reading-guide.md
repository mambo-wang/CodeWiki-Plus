---
type: Concept
title: "Reading Guide"
generated: { by: codewiki/reading_guide.py, at: 2026-11-29T03:44:41Z }
stale_after: 2099-12-31
description: "> Generated automatically from PageRank dependency analysis. Components ranked higher are depended on by more modules — read them first."
---
# Reading Guide

> Generated automatically from PageRank dependency analysis. Components ranked higher are depended on by more modules — read them first.
> Ranking is by PageRank score (weighing both how many dependents a component has and how important those dependents are),
> The "Direct Dependents" column is the raw in-degree and is provided for reference only.

## Recommended reading order

| # | Component | Type | Module | Direct Dependents | PageRank | File |
|---|------|------|----------|--------------|----------|------|
| 1 | `TreeSitterTSAnalyzer._get_node_text` | method | - | 26 | 0.0054 | .../be/dependency_analyzer/analyzers/typescript.py |
| 2 | `LazyComponentStore.values` | method | - | 57 | 0.0039 | codewiki/mcp/cache.py |
| 3 | `TreeSitterTSAnalyzer._find_child_by_type` | method | - | 19 | 0.0039 | .../be/dependency_analyzer/analyzers/typescript.py |
| 4 | `CallRelationship` | class | - | 32 | 0.0034 | codewiki/src/be/dependency_analyzer/models/core.py |
| 5 | `LazyComponentStore.items` | method | - | 68 | 0.0033 | codewiki/mcp/cache.py |
| 6 | `AnalysisCache.search` | method | - | 33 | 0.0033 | codewiki/mcp/cache.py |
| 7 | `Node` | class | - | 28 | 0.0031 | codewiki/src/be/dependency_analyzer/models/core.py |
| 8 | `TreeSitterJSAnalyzer._get_node_text` | method | - | 19 | 0.0031 | .../be/dependency_analyzer/analyzers/javascript.py |
| 9 | `_text` | function | - | 23 | 0.0028 | ...ki/src/be/dependency_analyzer/analyzers/dart.py |
| 10 | `CLILogger.debug` | method | - | 55 | 0.0026 | codewiki/cli/utils/logging.py |
| 11 | `_fact` | function | - | 15 | 0.0026 | codewiki/mcp/tools/artifact_facts.py |
| 12 | `KnowledgeStore.relpath` | method | - | 37 | 0.0022 | codewiki/src/store.py |
| 13 | `TreeSitterJSAnalyzer._find_child_by_type` | method | - | 14 | 0.0021 | .../be/dependency_analyzer/analyzers/javascript.py |
| 14 | `_first_child` | function | - | 16 | 0.0021 | ...ki/src/be/dependency_analyzer/analyzers/dart.py |
| 15 | `NamespaceResolver.resolve` | method | - | 76 | 0.0020 | ...iki/src/be/dependency_analyzer/analyzers/php.py |
| 16 | `TreeSitterTSAnalyzer._add_relationship` | method | - | 8 | 0.0018 | .../be/dependency_analyzer/analyzers/typescript.py |
| 17 | `TreeSitterJSAnalyzer._get_relative_path` | method | - | 9 | 0.0018 | .../be/dependency_analyzer/analyzers/javascript.py |
| 18 | `TreeSitterZigAnalyzer._text` | method | - | 12 | 0.0017 | ...iki/src/be/dependency_analyzer/analyzers/zig.py |
| 19 | `TreeSitterJSAnalyzer._get_component_id` | method | - | 8 | 0.0016 | .../be/dependency_analyzer/analyzers/javascript.py |
| 20 | `atomic_write` | function | - | 37 | 0.0016 | codewiki/src/store.py |

---
*Computed from 2702 components and 4782 dependency edges.*