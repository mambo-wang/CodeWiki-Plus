---
type: pitfall
title: "untracked 新组件不进模块树、不触发树级变更：增量计划会漏掉全新文件的功能，须用 git diff --stat 对照树核查"
tags: ["pitfall"]
metadata:
  date: 2026-12-20
  confidence_level: weak
  source_session: "300278a34cd5431e99f29699f7566ed4"
  related_modules: ["codewiki/mcp/tools/analysis.py", "codewiki/mcp/tools/module_tree.py"]
  severity: medium
  source_ref: "conversations/conv-user_command-commands-codewiki-更新单仓代码-Wiki-请增量更新代码仓库的-Wiki-文.md"
  scene: "Wiki 增量更新"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.4, at: 2026-12-20T13:26:01Z }
stale_after: 2027-06-18
origin: conversation

---

## 现象

增量更新时，`basis.py`、`publish_gate.py`、`change_plan.py`、`job_state.py`、`close_session.py`、`git_sync.py`、`prompt_template.py` 的组件都不在 module_tree.json 中（untracked），analyze_repo 的 component_changes 为空、tree_repair 无操作——但这些文件实际承载了本次最重要的新功能（基准指纹、发布闸门等）。

## 根因

模块树是历史聚类的快照，从未被任何模块认领的组件不参与树 diff。「组件无变更」≠「文件无变更」：change_plan 只覆盖树内组件归属的页面，全新文件要靠宿主主动发现。

## 正确做法

增量更新不能只信 component_changes：用 `git diff <base>..HEAD --stat` 拿到全部变更文件，对照 module_tree.json 核查归属（实测用临时 python 脚本按模块列出组件归属）；untracked 的变更文件按功能语义归入对应模块页，在页面更新时一并写入。

## Rationale

与既有笔记《untracked 新文件不在分析图谱内，review_changes changed_sources 切片为空》同族：那条讲 review_changes 评审切片漏新文件，本条讲增量更新计划漏新文件——同一根因（新文件不在图谱/树内）在两个工具上的表现。与《增量更新工作流实操》中「2400 个 leftover 组件属历史聚类欠账」互补：那条讲存量欠账，本条讲增量新文件的盲区。
