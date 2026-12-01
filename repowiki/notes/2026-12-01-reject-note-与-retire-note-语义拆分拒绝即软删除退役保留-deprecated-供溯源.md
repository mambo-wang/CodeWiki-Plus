---
type: decision
title: "reject_note 与 retire_note 语义拆分：拒绝即软删除，退役保留 deprecated 供溯源"
tags: ["decision"]
metadata:
  date: 2026-12-01
  confidence_level: weak
  task_id: 产品维护
  related_modules: ["codewiki/mcp/tools/note_lifecycle.py", "codewiki/mcp/registry.py", "codewiki/mcp/tools/note_consolidation.py"]
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.1, at: 2026-12-01T07:45:22Z }
stale_after: 2027-12-01
---

## 决策

reject_note 与 retire_note 从同一实现拆分为两种语义（2026-12-01，用户裁决）：

- **reject_note（评审拒绝）**：文件移入 `repowiki/.trash/` 软删除（与 retract_source 同口径），删除前把 reject_reason 与 confidence_level=shadow 写入副本 frontmatter 供审计；搜索索引与 index.md 同步清理。返回 status=deleted。被拒绝的草稿不是知识，不该留在 notes/ 占坑。
- **retire_note（退役，新增工具）**：文件保留在 notes/ 并标记 deprecated（confidence_level=shadow），从检索剔除但保留溯源链——场景块的 source_notes、consolidated_into 回链都指向它。吸收退役的 reason 约定为 `consolidated into <场景块标题>`。

## 背景

此前 reject_note 同时承载两种语义：评审拒绝与聚合吸收退役（consolidate prompt 第 4 步用 reject_note(reason='consolidated into ...')），行为都是只标记 deprecated 不删文件。用户裁决：拒绝的笔记应删除，退役的笔记保留。

## 影响面

- conflict_case.py 裁决败方走 _apply_status_to_file（保留 deprecated），语义归入退役，无需改动。
- consolidate prompt / 聚合技能 / repowiki-conclusion-update 技能 / locales / schema 模板的「退役」指引全部从 reject_note 改为 retire_note。
- 存量 deprecated 笔记不受影响（退役语义不变）。

## 验证

聚焦测试 46 项通过；okf_regression_test 128 项通过；全量 pytest 2065 passed / 13 skipped。
