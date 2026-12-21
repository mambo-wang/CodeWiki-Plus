---
type: architecture
title: knowledge-wiki-se 实现原理：确定性五阶段流水线 + CoW overlay 并发写隔离（Anthropic knowledge-wiki
  自托管改造）
tags:
- architecture
- github
metadata:
  date: 2026-12-20
  confidence_level: weak
  task_id: 他山之石
  source_session: eb5b46ecbba34a92b4e0e1e6c651ac72
  related_modules:
  - CLI_Adapter
  - CLI_Commands
  - CLI_Config
  - CLI_Utils
  - MCP_Tools_Analysis
  severity: medium
  source_ref: conversations/conv-https-github.com-RCliang-knowledge-wiki-se-调研这个项目的实现原理和工作流程，.md
  scene: 竞品调研
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.4
  at: 2026-12-20 11:01:27+00:00
stale_after: '2027-12-20'
origin: conversation
verified:
- by: human:wangbao
  at: '2026-12-20T11:11:38Z'
---

## Background

调研 GitHub RCliang/knowledge-wiki-se（Anthropic knowledge-wiki 的自托管改造版）：把非结构化文档（txt/docx/pdf/xlsx/pptx/eml/csv）构建成结构化知识 wiki 供只读 Q&A。核心改造是用确定性 asyncio 管线替换上游的 Lead Agent + Dynamic Workflow，适配自托管弱模型。

## 五阶段流水线（kwiki/pipeline.py）

extract（并发，每批次 CoW overlay）→ resolve（单 agent 处理 open questions）→ analyze（并发核验补全）→ organize（单 agent 全局去重整理）→ finalize（sweep stubs + lint + commit）

## 关键机制

- CoW overlay 并发写隔离（tools.py）：Agent 只见 5 个精简工具，写落独立 overlay，跑完由 merge_overlays 确定性归并——单写者直取、多写者 add-only 合并（「重复事实便宜，丢失事实不可见」）
- 增量更新（incremental.py）：对比已发布 commit 算 added/modified/deleted，citation 反查受影响页面，只重跑变更批次
- 弱模型护栏（runner.py）：max_steps、重复调用检测、write 上限、搜索连击检测、上下文折叠
- worktree 隔离构建 + ff-only 发布，失败不污染已发布 wiki

## Rationale

该项目是 CodeWiki-Plus 竞品调研对象：CoW overlay + 确定性合并被登记为借鉴票候选，文档导入专项对比产出 P0-P3 四项借鉴（见同日 decision 笔记）。机制描述基于 2026-12 克隆的源码快照。
