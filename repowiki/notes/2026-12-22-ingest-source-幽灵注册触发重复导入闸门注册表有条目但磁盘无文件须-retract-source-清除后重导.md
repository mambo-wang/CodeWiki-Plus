---
type: pitfall
title: "ingest_source 幽灵注册触发重复导入闸门：注册表有条目但磁盘无文件，须 retract_source 清除后重导"
tags: ["pitfall"]
metadata:
  date: 2026-12-22
  confidence_level: weak
  task_id: 他山之石
  source_session: "0be66cf1decd42edb6666d4bd6bc3feb"
  related_modules: ["ingest_source", "retract_source", "source_registry"]
  severity: medium
  source_ref: "conversations/conv-user_command-commands-codewiki-外部文档知识抽取-请导入外部文档并从中抽取结构化知识。采用-3f13c7.md"
  scene: "外部文档知识抽取"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.5, at: 2026-12-22T05:15:30Z }
stale_after: 2027-06-20
origin: conversation

---

## 背景

对同一 PDF（FDE 报告，4.15MB）以新注册名再次调用 `ingest_source` 时触发重复导入闸门：`source_registry.json` 里已有同内容（字节一致）的注册条目（当天上午双工具实测时以旧注册名「FDE 模式行业观察与实践」导入过），但 `repowiki/raw/sources/` 目录里实际没有 PDF 和 sidecar 文件——注册表有条目、磁盘无文件的「幽灵注册」。

## 现象与排查

- 注册表显示已注册（含 164KB sidecar 记录），`raw/sources/` 目录列表却看不到对应文件；
- 排查链：目录列表（含 -Force）→ `cmd /c dir /a` → 查 `repowiki/.trash/` → git status / check-ignore → 均未找到文件，确认注册表与磁盘不一致。

## 正确做法

1. 判定「是否已导入」不能只看 `source_registry.json`，必须核实 `raw/sources/` 的磁盘真实状态；
2. 确认幽灵注册后，调用 `retract_source(name=<旧注册名>, remove_refs=true)` 清除注册条目，再以新名重新 `ingest_source`；
3. 重导后以磁盘落盘（PDF + markitdown sidecar）与 `convert_status: ok` 为准。

## Rationale

重复导入闸门按内容判重，注册条目存在即拦截，磁盘文件缺失不会让它放行；幽灵注册会让「内容已导入」的假象挡住正常导入。与「batch_ingest 导入成功≠转换成功，必须查 batch_ingest_report.json」（notes/2026-10-21-batch-ingest-批量导入无格式白名单且转换失败-fail-open导入成功转换成功必须查-batch-inge.md）互补：一边是注册表说有而磁盘没有，一边是报告说成功而转换可能失败——共同教训是以磁盘/报告实测为准，不信单一簿记。

## Recovery

`retract_source(remove_refs=true)` 清除幽灵注册 → 重新 `ingest_source` → 核实磁盘落盘。
