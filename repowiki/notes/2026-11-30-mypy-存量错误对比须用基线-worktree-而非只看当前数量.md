---
type: lesson
title: mypy 存量错误对比须用基线 worktree 而非只看当前数量
tags:
- codewiki
- lesson
metadata:
  date: 2026-11-30
  confidence_level: shadow
  task_id: 产品维护
  source_session: 9263cf30e5a242ae9e39751c55061914
  related_modules:
  - cli_setup
  - workspace_bootstrap
  severity: medium
  source_ref: conversations/conv-拉取最新代码-18253b.md
  scene: 代码评审
  consolidated_into:
  - wiki/scenarios/代码评审与分析工具方法.md
status: deprecated
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.0
  at: 2026-11-30 12:19:35+00:00
stale_after: '2027-05-30'
origin: conversation
verified:
- by: human:iamwangbao-163-com
  at: '2026-12-01T02:11:23Z'
reject_reason: consolidated into 代码评审与分析工具方法
---

## Background

对 CodeWiki-Plus 仓库 `569c4fed`（v5.17.0 发版）到 HEAD 的 3 个提交做 code review 时，当前版本 mypy 报 19 个错误。仅看数量无法判断是否为本次变更引入。

## Decision/正确做法

用 `git worktree add .scratch/baseline-wt 569c4fed` 检出基线版本，对基线跑同样的 mypy 命令，逐条对比错误清单：基线 19 个错误（`workspace_bootstrap.py` 15 + `ide_config.py` 3 + `registry.py` 1），当前版本同为 19 个且全部为存量错误行号平移，确认**零新增**。对比完成后 `git worktree remove .scratch/baseline-wt --force` 清理。

## Rationale

mypy 全量基线有 519 个存量错误（`.qoder/mypy-baseline.txt`），只查变更文件时数量对比不可靠——存量错误会因行号平移而看似变化。基线 worktree 对比是判断「新增 vs 存量」的可靠方法，值得沉淀为评审 SOP。

## 适用范围

评审含 Python 变更的提交时，mypy 检查必须做基线对比，不能只看当前错误数。
