---
type: pitfall
title: 并行蒸馏 worker 竞态：shutdown_response 到达才算关停，未 ack 重派会双重蒸馏同一 raw
tags:
- codewiki
- pitfall
metadata:
  date: 2026-12-01
  confidence_level: weak
  task_id: 发版本
  source_session: 8629f2a0032a43dab57de557aad69f7b
  related_modules:
  - distill_conversation
  - team-memory
  severity: medium
  source_ref: conversations/conv-@command-windows-python-release-发布小版本5.17.1-bed4a8.md
  scene: 多智能体蒸馏协作
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.1
  at: 2026-12-01 05:53:43+00:00
stale_after: '2027-05-30'
origin: conversation
verified:
- by: codewiki/5.17.1
  at: '2026-12-01T06:30:27Z'
---

## Background
CodeWiki 补蒸馏采用「主 Agent 派异步 distill-worker subagent」模式。v5.17.1 发布会话中，主 Agent 派出 distill-worker-新积压 处理蒸馏积压后，误判其为重复派工发出 shutdown_request；未收到 shutdown_response 就认定已关停，又重派了 distill-worker-积压重派。实际两个 worker 都在运行，先后蒸馏了同一条 raw 对话（conv-@command-windows-python-release-发布小版本5.17.1），产出 3 条主题重叠的草稿笔记：一方 1 条合并版「发版合并 feature/develop 时 --ff-only 失败的三步排查」，另一方 2 条（git log && 拼接误判分叉 + repowiki 产物定向 stash）。

## Root cause
- shutdown_request 发出不等于 worker 已关停：60s 未 ack 才强制终止，期间 worker 仍在工作。
- 后派 worker 的 prepare 探活发生在先派 worker submit 落盘之前，就会看到同一条积压，双方各自建笔记。

## 正确做法
1. 同一积压只派一个 worker；收到 shutdown_response 才算关停，未 ack 前不得认定已停、不得重派。
2. 发现双重蒸馏产物时，评审逐条读全文后裁决去重：保留覆盖完整排查链路的合并版与有独立语义的笔记（本次保留「pull 冲突 stash 后丢弃 vs merge 冲突 stash 后 pop 恢复」的区分），reject 纯重复（deprecated 状态保留审计轨迹）。
3. worker 汇报「submit 返回 noop / 积压已被并行流程处理」时，经 prepare 探活 + 笔记落盘核验确认即可，不重复处理。

## Rationale
竞态重复草稿若不裁决会污染检索语料；本条是 Doctrine「同一积压只派一个 worker：shutdown_response 到达才算关停」的完整案例与恢复路径。与 notes/2026-11-28-sessionstart-注入的蒸馏积压清单可能与-raw-frontmatter-的-task-id-归属不一致以-p.md 互补：那条讲 prepare 阶段清单口径不一致，本条讲 shutdown/重派阶段的竞态。关联场景块：repowiki/wiki/scenarios/对话蒸馏管线与raw暂存区.md。
