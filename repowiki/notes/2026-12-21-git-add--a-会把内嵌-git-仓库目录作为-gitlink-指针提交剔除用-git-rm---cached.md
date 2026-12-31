---
type: pitfall
title: "git add -A 会把内嵌 git 仓库目录作为 gitlink 指针提交：剔除用 git rm --cached -f，预防靠 .gitignore"
tags: ["pitfall"]
metadata:
  date: 2026-12-21
  confidence_level: weak
  task_id: 发版本
  source_session: "f782d4b0d9f84b92ba3752a8608e7fb5"
  related_modules: ["git-workflow"]
  severity: medium
  source_ref: "conversations/conv-发布-5.17.5版本-@command-windows-python-release.md"
  scene: "git 提交工作流"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.5, at: 2026-12-21T11:14:29Z }
stale_after: 2027-06-19
origin: conversation

---

## 现象

v5.17.5 发布后同步知识库产物时（`git add -A && git commit`），`.scratch/research/knowledge-wiki-se`（竞品调研时克隆的仓库，内含 `.git`）被作为 **embedded git repository**（gitlink 指针）加进提交——推送这种指针无意义，且会让克隆者困惑（clone 后得到空目录）。

## 修复

趁未推送 `git reset --soft HEAD~1` 拆掉重提：`git rm --cached -f .scratch/research/knowledge-wiki-se` 剔除 gitlink 后重新提交（cd96545，83 文件），目录保留在工作区未跟踪状态。

## Rationale

`git add -A` 对含 `.git` 子目录的目录只记录 commit sha 指针（gitlink），不记录文件内容；这是 git 的 submodule 语义陷阱，与「add -A 扫入大量未跟踪文件」的体积污染是不同机制。调研克隆、vendored 仓库一律不该进主仓历史。

## 预防

把 `.scratch/research/` 加进 `.gitignore`，避免再被 `add -A` 扫到。
