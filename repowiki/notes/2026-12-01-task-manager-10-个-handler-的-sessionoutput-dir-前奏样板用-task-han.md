---
type: decision
title: task_manager 10 个 handler 的 session/output_dir 前奏样板用 @_task_handler 装饰器统一注入
tags:
- decision
metadata:
  date: 2026-12-01
  confidence_level: weak
  task_id: 产品维护
  source_session: 7b837f9639c748b7a18f7a03e0dfdb5d
  related_modules:
  - task-manager
  - mcp-tools
  severity: medium
  source_ref: conversations/conv-@command-improve-codebase-architecture.md
  scene: 架构深化-task_manager
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.0
  at: 2026-12-01 01:40:17+00:00
stale_after: '2027-12-01'
origin: conversation
verified:
- by: human:iamwangbao-163-com
  at: '2026-12-01T02:12:43Z'
---

## Decision

`codewiki/mcp/tools/task_manager.py` 中 10 个 handler（create_task/list_tasks/get_task/complete_task/delete_task/set_session_task/add_task_memory/get_task_context/compact_task_memories/search_task_memories）各自重复「解析 session → 解析 output_dir」前奏（约 491-498 行 × 10 处），收敛为 `@_task_handler` 装饰器统一注入 session 与 output_dir。

## Rationale

前奏样板是 MCP handler 的典型重复：签名各异但开头同构。装饰器注入比基类继承侵入性小，比每个 handler 手写更不易漏。验证：task 相关测试 112 passed，ruff 干净。
