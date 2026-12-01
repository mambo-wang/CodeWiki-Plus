---
type: decision
title: registry.py 3509 行 schema/dispatch 拆分明确暂缓，okf 契约测试修复至 127/127
tags:
- decision
metadata:
  date: 2026-12-01
  confidence_level: shadow
  task_id: 产品维护
  related_modules:
  - mcp-registry
  - mcp-tools
  severity: medium
  source_ref: conversations/conv-@command-improve-codebase-architecture.md
  consolidated_into:
  - wiki/scenarios/发布与依赖治理方法.md
status: deprecated
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.0
  at: 2026-12-01 02:01:57+00:00
stale_after: '2027-12-01'
verified:
- by: human:iamwangbao-163-com
  at: '2026-12-01T02:12:48Z'
reject_reason: consolidated into 发布与依赖治理方法
---

## Decision

架构深化扫描（improve-codebase-architecture）识别出 5 个收敛点，其中 ④ `codewiki/mcp/registry.py`（3509 行）的 schema/dispatch 拆分**明确暂缓**：改动面最大，涉及 126 项工具 schema 的移动，风险与收益不成比例，建议单独 PR 处理，不与 ①②③⑤（路径归一化 seam、语言分析器注册表、wiki_lint 检查注册表、task_manager 前奏样板）捆绑交付。

## Rationale

- 同轮 okf 契约测试（tests/okf_regression_test.py）从 120 通过/6 失败修复至 **127 通过/0 失败**——6 条落后断言已随架构深化改动修复，CI 的 continue-on-error 可考虑移除。
- 拆分 registry.py 属于「改动面最大」的重构，按「重型分析先收窄范围」原则单独立项，避免一次 PR 混入过多无关变更。

## Evidence

- okf 契约测试 127/127 全绿（2026-11-30，feat/codewiki-upstream-b1-b5-c2-c3 分支）
- 全量 pytest 1938 passed / 12 skipped / 0 failed
