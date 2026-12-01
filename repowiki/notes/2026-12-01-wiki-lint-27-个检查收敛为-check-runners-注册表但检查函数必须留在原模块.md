---
type: decision
title: wiki_lint 27 个检查收敛为 _CHECK_RUNNERS 注册表但检查函数必须留在原模块
tags:
- decision
metadata:
  date: 2026-12-01
  confidence_level: weak
  task_id: 产品维护
  source_session: 7b837f9639c748b7a18f7a03e0dfdb5d
  related_modules:
  - wiki-lint
  - mcp-tools
  severity: medium
  source_ref: conversations/conv-@command-improve-codebase-architecture.md
  scene: 架构深化-lint注册表
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.0
  at: 2026-12-01 01:43:36+00:00
stale_after: '2027-12-01'
origin: conversation
verified:
- by: human:iamwangbao-163-com
  at: '2026-12-01T02:12:45Z'
---

## Decision

`codewiki/mcp/tools/wiki_lint.py`（2949 行）的 `handle_lint_wiki` 中 27 个连续 if 检查调用，收敛为 `_LintContext` + `_CHECK_RUNNERS` 注册表驱动的循环。**检查函数原地不动、不拆文件**——因为测试直接 `import _check_*` 函数，移动会破坏所有测试 import。

## Rationale

原计划把 27 个检查拆包到独立模块，但改动面大（2949 行文件 + 27 个检查 + 测试引用）。按「先收窄范围」原则改为低风险高收益的编排层收敛：新增 lint 检查从「2949 行文件里找位置插 if」变为「注册 1 行 runner」，同时零测试破坏。这是「编排层收敛优先于文件拆分」的一个实例：当测试与模块内部符号强耦合时，先收敛调用编排，符号位置后动。

## 验证

lint 相关测试 120 passed。
