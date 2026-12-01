---
type: workaround
title: 合并分支遇 repowiki 自动产物冲突时：git stash push 定向暂存再 pop，bump 提交只 add 版本文件+产物
tags:
- workaround
metadata:
  date: 2026-12-01
  confidence_level: shadow
  task_id: 发版本
  source_session: 8629f2a0032a43dab57de557aad69f7b
  related_modules:
  - release-workflow
  - team-memory-fusion
  severity: medium
  source_ref: conversations/conv-@command-windows-python-release-发布小版本5.17.1.md
  scene: 发版本
  verification:
    commit_ref: 986caeb196f057617a9988f33a204373d83e5698
  consolidated_into:
  - wiki/scenarios/发布与依赖治理方法.md
status: deprecated
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.0
  at: 2026-12-01 01:47:49+00:00
stale_after: '2027-01-15'
origin: conversation
verified:
- by: human:iamwangbao-163-com
  at: '2026-12-01T02:11:21Z'
reject_reason: consolidated into 发布与依赖治理方法
---

## Background

codewiki-plus 发布流程中，`repowiki/` 下的自动产物（蒸馏草稿笔记、任务记忆 `repowiki/tasks/<task>/memories/*.md`）会随会话进行不断落盘。执行分支合并（步骤 2）时，这些未提交的工作区改动会与 merge 冲突，导致合并失败。

## 正确做法

1. 合并前用**定向 stash** 暂存产物：`git stash push -m "pre-merge repowiki artifacts" -- <具体冲突路径>`（可多次执行，每次带不同路径）；
2. 执行 merge；
3. 合并成功后 `git stash pop` 恢复产物（多次 stash 时逐个 pop，先 `git stash list` 确认）；
4. bump 提交时**只 `git add` 版本相关文件**（`pyproject.toml`、`codewiki/__init__.py`、`uv.lock`），repowiki 产物按本项目惯例随 bump 一并入库（显式 add 对应路径）。

## Rationale

v5.17.1 发布实测：stash→merge→pop 一次通过，bump 提交 986caeb1 干净落盘。定向 stash（带 `-- <paths>`）比全量 stash 安全，不会误卷走其他进行中的改动。

## 关联

- 是 `notes/2026-11-30-codewiki-plus-发版-8-步主干流程实测跑通v5170含各步检查点.md` 步骤 2 的补充：该笔记描述主干流程，本条补充合并遇 repowiki 产物冲突时的具体处置。
- 与 `notes/2026-10-30-运行中的-mcp-server-持续重写-telemetrylog-自动产物致-git-pull-冲突checkout.md` 同手法不同场景：那条是 pull 冲突且 stash 后**丢弃**（产物以远端为准）；本条是 merge 冲突且 stash 后 **pop 恢复**（产物需保留随 bump 入库）。
