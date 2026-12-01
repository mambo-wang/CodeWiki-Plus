---
type: workaround
title: lint_wiki 的 conversations/ stale_refs 是 raw 采集固有噪声，验证只看本次改动页面
tags:
- workaround
metadata:
  date: 2026-12-01
  confidence_level: shadow
  task_id: 产品维护
  source_session: 7b837f9639c748b7a18f7a03e0dfdb5d
  related_modules:
  - codewiki/mcp/tools/wiki_lint.py
  severity: medium
  source_ref: conversations/conv-@command-improve-codebase-architecture-257195.md
status: deprecated
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.1
  at: 2026-12-01 06:01:46+00:00
stale_after: 2027-01-15
origin: conversation
reject_reason: 用户审阅后拒绝
---

lint_wiki 全量跑出 110 个 stale_refs error 时先看文件分布：若全部来自 conversations/ 历史对话存档（raw 采集产物，含对话当时的临时链接），属固有噪声，非本次更新引入。验证口径：只核对本次修改的页面是否 CLEAN（按文件路径过滤 lint 结果），不要被全量 error 数吓到。历史遗留问题（如 team-memory-fusion.md 缺 type 字段的 1 个 error）单独记录，不混入本次变更的判断。
