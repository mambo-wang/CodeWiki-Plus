---
type: lesson
title: "entity 页 metadata.category 是自由字段无枚举校验——模板建议 class|interface|enum|data_model|service，实际可传任意值"
tags: ["lesson"]
metadata:
  date: 2026-12-22
  confidence_level: weak
  source_session: "434ebc1ebc9c4d18bc29f6b5ff4560c0"
  severity: medium
  source_ref: "conversations/conv-user_command-commands-codewiki-外部文档知识抽取-请导入外部文档并从中抽取结构化知识。采用-6963c6.md"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.5, at: 2026-12-22T12:41:41Z }
stale_after: 2027-06-20
origin: conversation

---

entity 页面的 metadata.category 取值机制（代码核对）：①模板建议值来自 entity_page prompt（codewiki/mcp/tools/prompt_server.py:1027）：class|interface|enum|data_model|service 共 5 个；②但代码无硬编码枚举校验，write_doc_file 的 frontmatter_extra 传什么写什么；③category 在 PRIVATE_FRONTMATTER_KEYS 中（codewiki/src/frontmatter.py:53），非 OKF v0.2 标准键，统一折叠到 metadata: 下（doc_writer.py:1404-1418 的合并逻辑：标准键留顶层，producer-private 键折进 metadata）。实测：外部文档抽取场景写了 service（order-service 等 3 个）、org（trade-team）、person（张伟）——后两个超出模板建议但被接受。含义：跨场景复用 entity 页时 category 语义可能漂移（代码场景 5 类 vs 文档导入场景 org/person），若要约束需在 prompt 层加枚举校验而非代码层。
