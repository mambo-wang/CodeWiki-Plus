---
type: pitfall
title: 发版合并 feature→develop 时 --ff-only 失败的三步排查：输出拼接误判 / cherry-pick 假分叉 / repowiki
  产物 stash
tags:
- pitfall
metadata:
  date: 2026-12-01
  confidence_level: shadow
  task_id: 发版本
  source_session: 8629f2a0032a43dab57de557aad69f7b
  related_modules:
  - release-process
  severity: medium
  source_ref: conversations/conv-@command-windows-python-release-发布小版本5.17.1.md
  scene: 发版-分支合并
  verification:
    commit_ref: 986caeb196f057617a9988f33a204373d83e5698
  consolidated_into:
  - wiki/scenarios/发布与依赖治理方法.md
status: deprecated
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.0
  at: 2026-12-01 01:47:52+00:00
stale_after: '2027-05-30'
origin: conversation
verified:
- by: human:iamwangbao-163-com
  at: '2026-12-01T02:11:19Z'
reject_reason: consolidated into 发布与依赖治理方法
---

## Background

v5.17.1 发版步骤 2（feature 分支合入 develop）时，`git merge --ff-only feat/codewiki-upstream-b1-b5-c2-c3` 失败。初判「分叉点即 develop HEAD，feature 只是领先，失败应是暂存区干扰」是错的；后续用 `&&` 串联两个 `git log` 查看双方独有提交，输出拼接又造成二次误判（误读为 feature 领先 4 个提交）。最终用 `git rev-parse` 完整 hash + `git log --graph` 核对才理清：feature 领先 3 个提交，develop 独有 1 个 style 提交（7b061658），两分支在 569c4fed（v5.17.0 bump）处分叉——真分叉。

## 排查三步（正确做法）

1. **排除输出误判**：不要用 `&&` 串联两个 `git log` 看双方独有提交——输出拼接无法区分边界，短 hash 还可能撞车。用 `git rev-parse <A> <B>` 拿完整 hash + `git log --oneline --graph` 看提交图。
2. **核对独有提交是否为 cherry-pick 重复**：`git show --stat` 对比两边独有提交——同作者、同时间、同改动即 cherry-pick 重复（本次 develop 独有的 7b061658 与 feature 的 a07ea314 内容完全相同）。内容已被对侧覆盖时，普通 `git merge` 可自动解决，不要当冲突处理。
3. **repowiki 自动产物冲突先 stash**：工作区有 repowiki/notes 等自动产物时合并会报冲突，`git stash push -m "pre-merge repowiki artifacts" -- <具体文件>` 后合并，合并成功再 `git stash pop` 恢复。stash 要指定具体文件路径，避免把 bump 相关改动一起收走。

## Rationale

`--ff-only` 失败有三种原因（暂存区脏 / 假分叉 / 真分叉），cherry-pick 重复造成的「假分叉」最易误判为需要手工解冲突；发版场景下分支状态复杂（feature 领先 + develop 独有 cherry-pick），记录排查顺序避免下次走弯路。本次普通 merge 一次成功，bump 提交 986caeb1 顺利落地。
