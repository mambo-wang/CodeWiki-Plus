---
type: lesson
title: "git reset --soft 后暂存区残留会混入 commit——git add 只增不减，拆 commit 前必须 restore --staged 并用 show --stat 核对"
tags: ["lesson"]
metadata:
  date: 2026-10-29
  confidence_level: weak
  task_id: 产品维护
  source_session: "23bfb17d128a4fecb57c58b6e7d89639"
related_modules: ["release-workflow", "bc8bf815", "--only"]
  severity: medium
  source_ref: "conversations/conv-我先查一下-CodeBuddy-hooks-官方文档确认-`SessionEnd`-的-`matcher`-正确取值，同.md"
  scene: "发版流程 / git 提交拆分"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.16.4, at: 2026-10-29T09:09:22Z }
stale_after: 2027-04-27
origin: conversation
source_conversations: ['conversations/conv-@command-windows-python-release-发布版本5.16.3.md', 'conversations/conv-command-message-open-code-review-delegate-command-message-co-22dfc9.md', 'conversations/conv-@command-windows-python-release-发布5.17.4版本.md', 'conversations/conv-发布-5.17.5版本-@command-windows-python-release.md']

---

## Background

v5.16.5 发版拆 fix / bump 两个 commit 时，fix commit 两次混入暂存区里已有的 repowiki 产物（显示 5 files changed 而非预期的 2），需要本地反复 reset 重做。

## 正确做法

- `git reset --soft HEAD~n` 后暂存区保留全部原暂存内容，`git add <files>` 只增不减——不会移除其他已暂存项。
- 拆 commit 前先 `git restore --staged <不相关文件>` 显式移除暂存区残留，再 `git add` 目标文件提交。
- 每次 commit 后立即 `git show --stat --format=` 核对文件清单；推送前发现混入可本地 reset 重做，推送后则需 force-with-lease（又会触发 CI 的 force-push 脆弱性，代价更高）。

## Rationale

暂存区残留是「修复 commit 混入知识库产物」这类脏提交的高频根因；本会话两次踩中并实证「restore --staged + show --stat 核对」的可靠拆分口径，先核对再推送能避免连锁代价。与既有笔记《提交前清理暂存区测试残留并排除 .scratch 与 .codebuddy/teams 临时目录》互补：那条讲 pathspec 排除临时目录，本条讲 soft-reset 后的暂存区继承机制。

## git add -A 会把 .scratch/、docs/whitepaper 等未跟踪目录全部暂存：bump 提交前必须核对暂存区，改用 git add -u + 显式路径

> 合并自蒸馏候选：git add -A 会把 .scratch/、docs/whitepaper 等未跟踪目录全部暂存：bump 提交前必须核对暂存区，改用 git add -u + 显式路径

## 新实例：git add -A 扫入未跟踪目录（2026-10-26 发版 bump 提交）

发版 bump 提交前执行 `git add -A`，一次性暂存 157 个文件、8 万+行——混入 `.scratch/`（按约定不进公开仓库的会话内部工单目录）和 `docs/whitepaper/` 等与本次发布无关的未跟踪文件。

### 正确做法

- `git add -A` 后立即 `git diff --cached --stat` 与 `git diff --cached --name-only` 核对暂存区规模与文件清单
- 发现混入后 `git reset`，改用 `git add -u`（只加已跟踪文件的修改）+ 显式路径补充需要的未跟踪产物（如 `git add repowiki/conversations/`），本次收敛到 52 个文件
- 同主题既有笔记：`notes/2026-10-21-共享工作区多会话并行时提交必须用显式-pathspec禁止-git-add--a-扫入并行会话的改动.md`（多会话 index 污染隔离）、`notes/2026-09-20-提交前清理暂存区测试残留并排除-scratch-与-codebuddyteams-临时目录.md`（单会话临时目录排除）

### Rationale

发版提交要求内容精确可审计；`.scratch/` 误进公开仓库需回滚，且 8 万行 diff 会污染 PR 审查。

## 有既有暂存内容时只提交指定文件：git commit --only <path> 保留其他暂存不动

> 合并自蒸馏候选：有既有暂存内容时只提交指定文件：git commit --only <path> 保留其他暂存不动

## 新解法：git commit --only <path> 保留其他暂存不动（2026-11-28 蒸馏）

主文讲的解法是「先 restore --staged 清理再 add」；同一问题域存在更安全的另一解法：**`git commit --only <path> -m "..."` 只提交指定路径的工作树内容，其他已暂存文件原样保留在暂存区**——不被带入提交、也不被取消暂存，避免了 restore --staged 中途失败丢失暂存状态的风险。

实测（提交 `bc8bf815`，仅 README 一行新增）：提交后 `git status --short` + `git diff --cached --name-only` 复核，既有暂存的任务记忆/telemetry 文件保持不变。

适用判据：需要「只提交本次改动、完全不碰用户既有暂存」时首选 `--only`；需要彻底重构暂存区（拆 commit）时仍走主文的 restore --staged 路径。

## restore --staged 对中文路径不生效：PowerShell 下拆 commit 须用目录通配

> 合并自蒸馏候选：restore --staged 对中文路径不生效：PowerShell 下拆 commit 须用目录通配

## 新坑：restore --staged 对中文路径不生效，须用目录通配（2026-12-05 v5.17.4 发布）

v5.17.4 bump 提交混入 6 文件（预期 3）——会话前暂存区遗留的 repowiki 产物（含记忆压缩 worker 刚写入、被 auto_stage 暂存的任务记忆）被连带提交。按主文流程 reset --soft 拆分时，`git restore --staged "repowiki/tasks/他山之石/memories/..."` **对中文路径静默不生效**（PowerShell 编码问题），提交仍混入。

**解法**：用目录级通配避开中文路径——`git restore --staged -- repowiki/tasks`（按目录整体 unstage），再重新 add 目标文件提交。本次拆两次才干净，每次拆分后 `git show --stat --oneline HEAD` 复核。

**新增场景**：发布会话中后台 worker（记忆压缩/蒸馏）会持续写入 repowiki/ 产物，提交前要意识到这些文件可能已被 auto_stage 暂存。

## 后台 worker 并发写期间提交会混入其产物：提交前 git status 逐文件核对 + 提交后 show --stat 验证文件数

> 合并自蒸馏候选：后台 worker 并发写期间提交会混入其产物：提交前 git status 逐文件核对 + 提交后 show --stat 验证文件数

## 新实例：后台 worker 并发写期间精确 add 仍混入（2026-12-21 v5.17.5 发布）

方案 B 代码提交时只 `git add codewiki/mcp/tools/source_ingest.py tests/test_source_honesty.py` 两个文件，提交却显示 7 个文件——混入后台蒸馏/记忆压缩 worker 写的 repowiki 产物（蒸馏笔记 + 记忆压缩文件）。上文 2026-12-05 小节已提示「后台 worker 会持续写入 repowiki/ 产物」，本次实证了另一层：**此前会话遗留的 repowiki 产物已在暂存区**（git add 只增不减），精确 add 两个文件并不能保证提交只含这两个文件。

### 解法

`git reset --soft HEAD~1; git reset`（先退提交再清空暂存区）后精确重新 add 目标文件重提（ccd79f6，2 文件 53 行）。

### 双检查点

提交前 `git status --short` 逐文件核对暂存区 + 提交后立即 `git show <sha> --stat` 核对文件数与预期一致（本次预期 2 实际 7，当场发现）。有后台 worker 在跑时缺一不可——提交窗口内工作区还在被并发写入。
