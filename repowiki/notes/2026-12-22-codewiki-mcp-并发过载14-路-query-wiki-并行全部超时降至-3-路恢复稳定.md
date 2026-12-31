---
type: pitfall
title: "codewiki MCP 并发过载：14 路 query_wiki 并行全部超时，降至 ≤3 路恢复稳定"
tags: ["pitfall"]
metadata:
  date: 2026-12-22
  confidence_level: weak
  source_session: "434ebc1ebc9c4d18bc29f6b5ff4560c0"
  severity: medium
  source_ref: "conversations/conv-user_command-commands-codewiki-外部文档知识抽取-请导入外部文档并从中抽取结构化知识。采用-6963c6.md"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.5, at: 2026-12-22T12:43:11Z }
stale_after: 2027-06-20
origin: conversation

---

外部文档知识抽取流程中去重检查环节对 10 个骨架项并行发起 14 路 query_wiki 调用（10 项检索 + 4 个 get_prompt），全部超时失败；分批 3 路仍超时；改逐个串行后恢复。轻量探测调用（mode=check 单词查询）确认 MCP 服务本身正常——是并发过载而非服务卡死。教训：对 codewiki MCP 的批量检索调用应控制在 ≤3 路并发，骨架项多时分批串行执行；超时先怀疑并发过载，用轻量调用探活区分「服务卡死」与「过载」。与端到端流程笔记互补：那条讲工序与检查点，本条讲去重环节的并发限流操作约束。
