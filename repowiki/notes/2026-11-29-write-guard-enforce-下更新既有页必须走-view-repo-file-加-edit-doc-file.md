---
type: pitfall
title: write_guard enforce 下更新既有页必须走 view_repo_file 加 edit_doc_file
tags:
- pitfall
aliases:
- write guard
- enforce 拒绝
- edit_doc_file
- view_repo_file
metadata:
  date: 2026-11-29
  confidence_level: strong
  related_modules:
  - MCP_Tools_DocWriter
  severity: medium
  root_cause: write_doc_file 面向新页；enforce 模式只放行计划内页面或显式匹配 target，既有页直接 write 会被拒绝（本次
    24 页被拒）。
  reason: 本会话一手踩坑，grilling Q14 裁决沉淀，待确认
  verification:
    reviewed_by: human:wanderingbug
status: stable
author: wanderingbug
generated:
  by: codewiki/5.16.8
  at: 2026-11-29 11:51:39+00:00
stale_after: '2027-05-28'
verified:
- by: human:wanderingbug
  at: '2026-11-29T11:53:43Z'
---

## 现象

write_guard_mode=enforce 时，对既有页面调用 write_doc_file 被拒绝。

## 正确姿势

1. `view_repo_file(repo_path, file_path="repowiki/wiki/modules/X.md")` 取现状——路径是**仓库根相对**，不是 repowiki 相对。
2. `edit_doc_file(command="str_replace", old_string_file=<现状快照>, new_string_file=<新稿>, write_guard_mode="enforce")`。
3. 非计划内页面需显式传 target。

## 两个连带坑

- view_repo_file 会从 SQLite 恢复分析会话，**不需要也不应该**先跑 analyze_repo；多跑一次反而可能报 "No leaf nodes found in the graph"。
- 增量 analyze 会先更新指纹：第一次 analyze 后再跑增量，可能得到空 diff（指纹已新鲜），修树要用 list_components 重建而不是反复 analyze。

## 证据

本会话 33 页更新实测：24 页经此路径通过；脚本模式见 /tmp/codewiki_write_pages.py。

