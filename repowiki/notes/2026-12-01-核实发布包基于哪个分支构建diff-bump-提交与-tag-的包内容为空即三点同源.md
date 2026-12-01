---
type: procedure
title: 核实发布包基于哪个分支构建：diff bump 提交与 tag 的包内容为空即三点同源
tags:
- '52'
- codewiki
- procedure
metadata:
  date: 2026-12-01
  confidence_level: weak
  task_id: 发版本
  source_session: 8629f2a0032a43dab57de557aad69f7b
  related_modules:
  - release
  severity: medium
  source_ref: conversations/conv-@command-windows-python-release-发布小版本5.17.1-bed4a8.md
  scene: 发版
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.1
  at: 2026-12-01 05:53:53+00:00
stale_after: '2027-05-30'
origin: conversation
verified:
- by: codewiki/5.17.1
  at: '2026-12-01T06:30:33Z'
---

## Background
CodeWiki-Plus 发版惯例是「bump 提交推 develop → PR 合并 main → tag 打在 merge commit 上」（tag 位置约定见 notes/2026-09-26-发版本-tag-位置约定统一tag-打在-pr-merge-commitmain废弃打在-develop-bump-co.md），构建点与 tag 点天然分离。用户问「5.17.1 版本是基于哪个分支编译出包的」时，不能只看 tag 指向回答。

## 方法
1. 定位构建点：包在本地 develop 分支的 bump 提交（986caeb1，chore: bump version to 5.17.1）上执行 uv build 产出双产物，uv publish 上传的就是这两个文件。
2. 定位 tag 指向：git rev-parse "v5.17.1^{commit}" 与 git log --oneline -1 "v5.17.1" 确认 v5.17.1 指向 PR #52 的 merge commit（748bc340，main 分支）。
3. 同源性验证：git diff --stat 986caeb1 v5.17.1 -- codewiki pyproject.toml uv.lock 输出为空，即 bump 提交与 tag 之间包内容完全一致（中间只隔一个 merge commit，无代码变更）。

结论口径：PyPI 产物内容 = develop@bump 提交 = tag（main@merge commit），三点同源无漂移。

## Pitfall
PowerShell 下 git rev-parse v5.17.1^{commit} 的 ^{} 会被 shell 干扰，须补引号写成 "v5.17.1^{commit}" 重跑。

## Rationale
构建分支与 tag 分离是本仓库发版惯例的固有形态，「包基于哪个分支」必须用包内容 diff 验证同源性后回答，单看 tag 指向会误答 main。与 notes/2026-10-26-发版时-tag-区间无新提交发布内容可能在未提交的工作区改动里提交只-add-具体文件.md 互补：那条讲发布内容判定，本条讲发布后同源性核实。
