---
type: pitfall
title: auto_evidence 自动注入会写坏 frontmatter：识别与修复
tags:
- pitfall
aliases:
- auto_evidence
- frontmatter 损坏
- 证据注入
- metadata 合并
metadata:
  date: 2026-11-29
  confidence_level: strong
  related_modules:
  - MCP_Tools_DocWriter
  - MCP_Tools_Quality
  severity: high
  root_cause: write_doc_file 的 auto_evidence 后处理把 code_fingerprint/resource 注入 frontmatter
    时产生非法 YAML（顶层私有键或 metadata 映射损坏），本次 9 个新建页中招。修复方向已立项：注入前 YAML 可解析校验，失败不注入不写盘。
  reason: 本会话一手踩坑（9 页中招），grilling Q14 裁决沉淀，待确认
  verification:
    reviewed_by: human:wanderingbug
status: stable
author: wanderingbug
generated:
  by: codewiki/5.16.8
  at: 2026-11-29 11:51:42+00:00
stale_after: '2027-05-28'
verified:
- by: human:wanderingbug
  at: '2026-11-29T11:53:44Z'
---

## 现象

新建页写入后 frontmatter 不可解析：metadata 块出现重复键、非法缩进或顶层混入 resource/code_fingerprint 私有键。lint 报 okf_conformance 错误。

## 识别

- 写入返回成功 ≠ frontmatter 合法；auto_evidence 是写后注入，损坏发生在返回之后。
- 用 yaml.safe_load 解析 frontmatter 验证；顶层出现 resource/code_fingerprint 即违规（OKF v0.2 私有键必须在 metadata 下）。

## 修复（本会话实测）

通过 edit_doc_file 把 code_fingerprint 与 resource 合并为一个合法 metadata 映射；顶层 resource 移入 metadata。修复脚本模式见 /tmp/codewiki_fix_evidence_metadata.py。

## 根治方向（已裁决 P0，未实现）

注入前先做 YAML 可解析校验，校验失败不注入不写盘；与写前 frontmatter/Mermaid 校验合并为同一防线。见决策笔记《RepoWiki 对比改进九项裁决》。

