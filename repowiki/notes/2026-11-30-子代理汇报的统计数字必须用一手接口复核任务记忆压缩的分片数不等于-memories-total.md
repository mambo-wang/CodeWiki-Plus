---
type: lesson
title: 子代理汇报的统计数字必须用一手接口复核：任务记忆压缩的分片数不等于 memories_total
tags:
- lesson
metadata:
  date: 2026-11-30
  confidence_level: weak
  task_id: 他山之石
  source_session: 09dc1c7f-2712-8d1a-a27f-f6d19df6605e
  related_modules:
  - mcp
  severity: medium
  source_ref: conversations/conv-看看以前借鉴过的项目，有什么新增功能值得我们借鉴吗.md
  scene: 主 Agent 派发任务记忆压缩子代理后的结果验收
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.16.8
  at: 2026-11-29 23:53:34+00:00
stale_after: '2027-05-29'
origin: conversation
verified:
- by: codewiki/5.16.8
  at: '2026-11-30T01:52:43Z'
---

## Background
2026-11-29 任务记忆压缩子代理汇报「memories_total 由 38 降至 20」。主 Agent 随后用 `get_task_context` 一手复核，发现任务整体 `memories_total=37`（compaction_due=false）——「20」只是当前用户分片（iamwangbao-163-com）压缩后的条数，任务整体还包含其他成员的记忆分片。

## 正确做法
子代理返回的统计数字（压缩前后条数、总数、覆盖数等）在向用户展示或写入任务记忆之前，主 Agent 必须用产品的一手接口（如 `get_task_context`、`wiki_stats`）复核，并区分口径：用户分片数 ≠ 任务 memories_total；「压缩 N 条」≠「总数降 N」。

## Rationale
子代理对统计口径的理解可能与产品语义不一致；不复核就把错误口径转述给用户或沉淀进任务记忆，会造成后续会话基于错误基线做压缩/容量判断。
