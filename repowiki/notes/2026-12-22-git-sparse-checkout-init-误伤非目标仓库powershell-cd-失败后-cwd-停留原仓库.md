---
type: pitfall
title: "git sparse-checkout init 误伤非目标仓库：PowerShell cd 失败后 CWD 停留原仓库"
tags: ["codewiki", "pitfall", "powershell"]
metadata:
  date: 2026-12-22
  confidence_level: weak
  task_id: 他山之石
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.5, at: 2026-12-22T03:56:31Z }
stale_after: 2027-06-20
---

## 现象

在 PowerShell 里执行 `git clone --depth 1 --filter=blob:none --no-checkout <url> D:/repos/knowledge-wiki-se-test && cd D:/repos/knowledge-wiki-se-test && git sparse-checkout init --cone && git checkout`，结果目标仓库克隆失败（early EOF），但后续命令继续执行——`git sparse-checkout init --cone` 作用到了 CWD 实际所在的另一个仓库（D:\repos\CodeWiki-Plus），把该仓库的 .git/info/sparse-checkout 写成 `/*` + `!/*/`（只检出根目录文件、排除所有子目录），codewiki/、repowiki/tasks/、repowiki/notes/ 等全部子目录从工作区消失。

## 根因

1. PowerShell 的 `&&` 在左侧命令失败时不执行右侧——但克隆失败后整条链中断，而**分号拼接的下一条命令仍会执行**；更隐蔽的是：`cd` 失败（目录不存在）后 CWD 不变，后续 git 命令静默作用于错误仓库。
2. `git sparse-checkout init` 是仓库级配置命令，不校验「这是不是你想操作的那个仓库」，直接改写当前仓库的检出范围。

## 症状识别（重要）

- 目录消失但 `git status` **不报 deleted**，反而提示「sparse checkout with N% of tracked files present」；
- git 索引（ls-files）完好，文件内容未丢；
- `.git/info/sparse-checkout` 存在且内容为 `/*` + `!/*/`。

遇到「目录消失 + git status 提示 sparse checkout」= 检出范围问题，不是文件丢失，不要慌着重置仓库。

## 修复

`git sparse-checkout disable` 一条命令恢复全量检出，文件全部回来，零数据丢失。

## 预防

- git 仓库级命令（sparse-checkout / worktree / config / update-ref）执行前先 `git rev-parse --show-toplevel` 确认 CWD 归属；
- PowerShell 里不要用 `;` 拼接「cd + git 仓库级命令」，cd 失败后续命令会静默作用于错误仓库；
- 克隆失败后不要继续执行同链路后续命令，先检查目录是否存在。
