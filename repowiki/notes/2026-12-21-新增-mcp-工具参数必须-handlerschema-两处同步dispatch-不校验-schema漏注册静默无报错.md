---
type: pitfall
title: "新增 MCP 工具参数必须 handler+schema 两处同步：dispatch 不校验 schema，漏注册静默无报错"
tags: ["pitfall"]
metadata:
  date: 2026-12-21
  confidence_level: weak
  task_id: 他山之石
  source_session: "eb5b46ecbba34a92b4e0e1e6c651ac72"
  related_modules: ["registry", "source_ingest"]
  severity: medium
  source_ref: "conversations/conv-https-github.com-RCliang-knowledge-wiki-se-调研这个项目的实现原理和工作流程，-64f340.md"
  scene: "MCP 工具参数注册"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.4, at: 2026-12-21T00:56:44Z }
stale_after: 2027-06-19
origin: conversation

---

## 现象

文档导入 P0 实施给 `ingest_source` 加了 `allow_scan` 参数（扫描件 PDF 用户同意令牌），handler 已实现，但未注册进 `codewiki/mcp/registry.py` 的 MCP schema——ingest_source 的 schema 里只有 `allow_sibling`。

## 根因

dispatch 层不做 schema 校验（handler 直接收 arguments dict），所以漏注册**不会导致调用被拒**——违反「新增 MCP 工具参数 handler+schema 两处」SOP 的错误静默存在，只有 code review 能抓到。

## 影响

宿主 Agent 在 schema 里看不到 `allow_scan`，可能不知道可以传；P0 扫描件闸门将永远无法放行（宿主不知道有同意令牌）。

## 正确做法

新增 MCP 工具参数时 handler 与 registry schema 两处同步；与 `allow_sibling` 对称注册，注明 user-consent token 语义。

## Rationale

「dispatch 不校验 schema」是非显然事实——多数人假设 schema 严格校验会报错，实际是静默的；本实例（2026-12-21 P0 实施 code review 发现）让「两处同步」SOP 有了具体失败模式：违反不报错、靠 review 兜底。
