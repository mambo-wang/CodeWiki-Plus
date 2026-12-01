---
type: pitfall
title: git log 用 && 串联输出拼接易误判分叉；同标题提交须用 git show --stat 对比内容识别 cherry-pick 重复
tags:
- pitfall
metadata:
  date: 2026-12-01
  confidence_level: shadow
  task_id: 发版本
  source_session: 8629f2a0032a43dab57de557aad69f7b
  related_modules:
  - cli-commands-setup
  - release-workflow
  severity: medium
  source_ref: conversations/conv-@command-windows-python-release-发布小版本5.17.1.md
  scene: 发版本
status: deprecated
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.0
  at: 2026-12-01 01:47:43+00:00
stale_after: 2027-05-30
origin: conversation
reject_reason: 竞态重复：同一对话（conv-@command-windows-python-release-发布小版本5.17.1）被两个并行蒸馏
  worker 双重蒸馏。本条内容（输出拼接误判 + cherry-pick 识别）被合并版笔记 2026-12-01-发版合并-featuredevelop-时---ff-only-失败的三步排查输出拼接误判-cherry-pick-假分.md
  的步骤 1+2 完全覆盖，无独立增量。
---

## Background

codewiki-plus v5.17.1 发布（2026-11-30）时，步骤 2 需把 feature 分支 `feat/codewiki-upstream-b1-b5-c2-c3` 合入 develop。初步判断「分叉点即 develop HEAD，feature 只是领先，可 --ff-only」，但 `--ff-only` 失败，随后一连串误判：

1. 两个 `git log` 用 `&&` 串联执行，输出拼接在一起，被误读为「feature 领先 3 个提交」——实际是两个命令各自输出的拼接；
2. 短 hash 可能撞车，且两个 style 提交（develop 独有的 7b061658 与 feature 上的 a07ea314）标题完全相同，加剧了「同一提交」的错觉。

## 正确做法

- 理清分叉先用完整 hash 与提交图：`git rev-parse develop <feature>` + `git log --oneline --graph`，不要依赖 `&&` 串联的多命令拼接输出下结论；
- 判定「两个提交是否重复」用 `git show --stat <sha>` 逐个对比内容（作者/时间/改动文件），而不是只看标题或短 hash；
- 本例结论：develop 独有的 7b061658 与 feature 的 a07ea314 是 cherry-pick 重复（同作者同时间同改动），两分支真分叉但 style 改动内容完全相同，普通 `git merge` 即可自动解决，无需 rebase 或手工解冲突。

## Rationale

发布窗口内的分支状态误判会直接卡住 bump 提交与推送；「同标题 ≠ 同提交、拼接输出 ≠ 单命令输出」是可复用的判定纪律，本次实测有效（合并成功后完成 bump 986caeb1）。

## 关联

与 `notes/2026-11-30-发布期间并行会话可能抢先提交工作区改动提交前必须重查-git-log.md` 互补：那条讲提交前重查状态，本条讲分叉/重复提交的判定方法。
