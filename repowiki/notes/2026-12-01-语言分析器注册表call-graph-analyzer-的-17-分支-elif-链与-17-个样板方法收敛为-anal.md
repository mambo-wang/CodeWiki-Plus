---
type: architecture
title: 语言分析器注册表：call_graph_analyzer 的 17 分支 elif 链与 17 个样板方法收敛为 _analyze_with() 单入口
tags:
- analyzercontext
- architecture
metadata:
  date: 2026-12-01
  confidence_level: weak
  task_id: 产品维护
  source_session: 7b837f9639c748b7a18f7a03e0dfdb5d
  related_modules:
  - call-graph-analyzer
  - dependency-analyzer
  severity: medium
  source_ref: conversations/conv-@command-improve-codebase-architecture.md
  scene: 架构深化-分析器注册表
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.0
  at: 2026-12-01 01:43:29+00:00
stale_after: '2027-12-01'
origin: conversation
verified:
- by: human:iamwangbao-163-com
  at: '2026-12-01T02:12:09Z'
---

## Background

`call_graph_analyzer.py` 原有 17 分支语言分发 elif 链（约 362-395 行）+ 17 个 `_analyze_<lang>_file` 样板方法，每加一种语言要改 3 处；其中 11 个是纯样板（import → call → collect），6 个有语言特有逻辑（python/go/rust/ruby/lean/zig）；c/cpp/zig 分支无异常保护。

## 结构

新建 `codewiki/src/be/dependency_analyzer/analyzers/registry.py`：`AnalyzerContext` dataclass + 每语言一个工厂函数的注册表。`call_graph_analyzer.py` 删除 17 个样板方法（约 250 行），elif 链收敛为 `_analyze_with()` 单入口，统一异常保护在 seam 处。**lean 异常上抛契约保留**：lean 分析失败必须 re-raise（外层 `_analyze_code_file` 的 except 判断 `file_info.get("language") == "lean"`），不要在 `_analyze_with` 内重复判断。

## 实施中的两个坑

1. `AnalyzerContext.rust_impls` 的 dataclass 默认类型误写为 `dict`，实际语义是 `list[tuple]`——`analyze_rust_file` 内 `impl_bases.extend(...)` 后 `_analyze_with` 里 `call_relationships.extend(relationships)` 报 `'dict' object has no attribute 'extend'`。新增 context 字段时默认类型必须与消费方语义核对。
2. 测试直接构造 `CallGraphAnalyzer()` 调 `_analyze_with` 会缺 `_analyzer_ctx` 属性（该属性只在 `analyze()` 里初始化）——重构内部方法时须检查测试是否绕过正常初始化路径。

## Rationale

新增语言分析器从「改 3 处 + 抄对路径逻辑」变为「注册 1 行工厂」。验证：分析器回归 343 passed, 6 skipped，ruff 干净。
