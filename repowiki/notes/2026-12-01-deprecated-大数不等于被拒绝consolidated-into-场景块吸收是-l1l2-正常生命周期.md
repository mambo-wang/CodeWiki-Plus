---
type: lesson
title: deprecated 大数不等于被拒绝：consolidated_into 场景块吸收是 L1→L2 正常生命周期
tags:
- lesson
metadata:
  date: 2026-12-01
  confidence_level: shadow
  task_id: 产品维护
  source_session: 7b837f9639c748b7a18f7a03e0dfdb5d
  related_modules:
  - codewiki/mcp/tools/note_consolidation.py
  severity: medium
  source_ref: conversations/conv-@command-improve-codebase-architecture-257195.md
status: deprecated
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.1
  at: 2026-12-01 06:01:37+00:00
stale_after: 2027-05-30
origin: conversation
reject_reason: 用户审阅后拒绝
---

用户误把 269 条 deprecated 理解为「被拒绝」。实测拆解：216+ 条是 consolidated_into——笔记被聚合吸收进 L2 场景块（wiki/scenarios/）后正常退役，知识换容器未丢失；19 条带显式 reject_reason（过时/重复/证伪）；约 34 条 superseded（被新版本取代）。provenance_backstop 检查明确 absorbed retirement 不告警。判读口径：看到大量 deprecated 先查退役原因分布（metadata 的 reject_reason / consolidated_into 指向），不要直觉等同于拒绝；真正的拒绝是显式 reject_reason 条目。
