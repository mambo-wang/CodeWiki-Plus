---
type: procedure
title: "评估历史分支是否值得合入 develop：内容时效性核对 + merge-tree 冲突预测 + 工作区隔离三步核查"
tags: ["codewiki", "procedure"]
metadata:
  date: 2026-12-01
  confidence_level: weak
  task_id: 产品维护
  source_session: "7b837f9639c748b7a18f7a03e0dfdb5d"
  related_modules: ["git-workflow", "release-workflow"]
  severity: medium
  source_ref: "conversations/conv-@command-improve-codebase-architecture-93c496.md"
  scene: "分支合并评估"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.0, at: 2026-12-01T03:09:59Z }
stale_after: 2027-05-30
origin: conversation

---

## Background

CodeWiki-Plus 仓库 develop 分支核对时发现 5 个分支有未合入提交（`fix/review-a5467805`、`feat/47-skill-scripts`、`chore/lint-tighten-post-17`、`pr-17`、`feat/mcp-refactor-and-incremental`），提交时间从 5 天前到 5 个月前不等。需要判断哪些值得合入。

## Decision/正确做法

评估历史分支是否值得合入，按三步核查：

1. **内容时效性核对**：在 develop 上 grep 分支修复的调用点，确认旧模式仍在（修复未过时）。例如 `fix/review-a5467805` 的 `_has_mermaid_syntax_errors` 统一判定——develop 上 3 处旧内联检查仍在，其中 2 处宽松匹配会误触发 `mermaid_warnings`，确认修复有效且未过时。
2. **merge-tree 冲突预测**：`git merge-tree $(git merge-base develop <branch>) develop <branch>` 实测冲突清单，逐块评估可解性（如「develop 侧多 2 行注释」属琐碎冲突）。
3. **工作区状态隔离**：本地有未提交改动时，先提交或 stash 再 merge，避免混入。repowiki 自动产物挡路时用 `git stash push -- repowiki` 定向暂存。

## Rationale

仅看提交时间会误判：5 天前的修复分支值得合入，5 个月前的实验分支（如 `feat/mcp-refactor-and-incremental`，混着非正式提交）可能已过时且冲突面大。三步核查把「值得合入」从直觉判断变为可验证结论，实测一次（`fix/review-a5467805` 合入 `ad035759`）零意外。

## 关联

- 补充 `notes/2026-08-26-fork-来源的-pr-与目标分支冲突时的维护者合入流程merge-tree-探测-worktree-push-fork.md`：那条讲 fork PR 的合入流程，本条讲**合入前的价值评估**。
- 补充 `notes/2026-12-01-合并分支遇-repowiki-自动产物冲突时git-stash-push-定向暂存再-popbump-提交只-add-版.md`：本条第 3 步引用该手法。
