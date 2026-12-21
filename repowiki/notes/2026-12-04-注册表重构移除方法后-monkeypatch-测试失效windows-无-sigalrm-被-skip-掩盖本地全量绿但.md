---
type: pitfall
title: 注册表重构移除方法后 monkeypatch 测试失效：Windows 无 SIGALRM 被 skip 掩盖，本地全量绿但 CI Linux 才暴露
tags:
- '53'
- callgraphanalyzer
- pitfall
metadata:
  date: 2026-12-04
  confidence_level: strong
  task_id: 发版本
  source_session: c5e5cd8d56f845edae5292356fa3ab90
  related_modules:
  - call_graph_analyzer
  - registry
  source_ref: conversations/conv-@command-windows-python-release-发布5.17.2版本.md
  scene: 发布 CI 失败排查
  verification:
    commit_ref: df4142be
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.3
  at: 2026-12-04 13:48:27+00:00
stale_after: '2027-06-02'
origin: conversation
verified:
- by: codewiki/5.17.3
  at: '2026-12-04T14:03:51Z'
---

## Background

v5.17.2 发布 PR #53 的 CI Test job 首跑失败，而本地全量测试全绿（2064 passed / 13 skipped）。失败测试：`tests/test_analyzer_correctness.py::test_parse_timeout_is_not_swallowed_by_analyzer`。

## Root cause

- e7c4adc0（语言分析器注册表重构）把 `CallGraphAnalyzer._analyze_javascript_file` 收敛为注册表分发，该方法已不存在，测试 monkeypatch 的旧方法名失效；
- 该测试依赖 `signal.SIGALRM`，Windows 上没有，本地跑被 skip——本地全量绿完全是假象，CI（Linux）才真正执行并失败；
- CI annotations 只显示 git exit 128（fetch 深度问题的表象），须直接拉 jobs API + 具体 job log 才能看到真实失败步骤。

## 正确做法

1. 语义等价的 patch 点是注册表里的 javascript 分析器工厂：改为 patch `registry._REGISTRY["javascript"]`（`codewiki/src/be/dependency_analyzer/analyzers/registry.py`），保持测试意图「超时异常不被分析器吞掉」不变；
2. 修复后本地跑该测试文件验证（Windows 上超时测试仍 skip，但至少验证 patch 目标存在），推送后 CI 复跑全绿（fix 提交 df4142be）。

## Rationale

重构把方法收敛为注册表分发时，monkeypatch 该方法的所有测试都会静默失效；平台条件 skip（SIGALRM）让本地闸门完全探测不到，只有 CI 能暴露。重构移除/改名方法时应同步 grep 测试中的 monkeypatch 引用。

## Pitfall

本地全量测试绿 ≠ CI 绿：带平台 skip 的测试在本地根本没执行。发布闸门以 CI 为准——本地 skip 数里可能藏着 CI 才执行的用例。
