---
type: pitfall
title: 知识聚合实操两坑：write_doc_file 不覆盖已有场景块；reject 退役前须核对源笔记确已落块
tags:
- codewiki
- pitfall
metadata:
  date: 2026-12-01
  confidence_level: weak
  task_id: 发版本
  source_session: 8629f2a0032a43dab57de557aad69f7b
  related_modules:
  - consolidate_notes
  - write_doc_file
  - edit_doc_file
  severity: medium
  source_ref: conversations/conv-@command-windows-python-release-发布小版本5.17.1-bed4a8.md
  scene: 知识聚合
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.1
  at: 2026-12-01 05:54:03+00:00
stale_after: '2027-05-30'
origin: conversation
verified:
- by: codewiki/5.17.1
  at: '2026-12-01T06:30:42Z'
---

## Background
一次 consolidate_notes 聚合 50 条 pending 笔记进 7 个现有场景块（全 UPDATE、不新建），退役 48 条源笔记，2 条运维笔记 excluded（RDS/Windows Server 运维，与 CodeWiki 方法论无关；excluded 必填原因）。

## 坑 1：write_doc_file 拒绝覆盖已有文件
更新现有场景块不能走 write_doc_file（文件已存在即拒绝），须改用 edit_doc_file 的 str_replace；单次替换载荷超限时，用 old_string_file/new_string_file 文件侧通道——先把完整新段落写入 .scratch/consol/<块名>.md，再传路径分批替换。

## 坑 2：reject 不等于内容已进块
48 条 reject 中核对发现 9 条笔记在目标场景块里缺正文/溯源条目（内容未真正落进块）。若不回补就提交报告，退役后知识即丢失。

## 正确做法
聚合步骤 3（退役被吸收源笔记）之后、步骤 4（提交报告）之前，逐条核对每个场景块的 frontmatter source_notes 溯源与正文是否覆盖全部被 reject 的笔记；缺了先补齐（补 frontmatter 溯源条目 + 正文吸收段落）再提交。

## Rationale
reject 是退役动作、笔记文件仅保留审计轨迹；「先核对落块再退役」是本次 50 条聚合实测踩出、聚合 skill 流程未显式覆盖的检查点。与 notes/2026-11-14-场景块-frontmatter-损坏会复发手工修复治标含三连字符的源文件名须加引号.md 互补：那条讲 frontmatter 写入侧损坏防御，本条讲聚合流程的完整性检查点。
