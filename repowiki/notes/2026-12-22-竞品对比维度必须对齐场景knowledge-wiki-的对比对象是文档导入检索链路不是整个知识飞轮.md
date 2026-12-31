---
type: lesson
title: "竞品对比维度必须对齐场景：knowledge-wiki 的对比对象是文档导入+检索链路，不是整个知识飞轮"
tags: ["codewiki", "lesson"]
metadata:
  date: 2026-12-22
  confidence_level: weak
  task_id: 他山之石
  source_session: "ce55f927dc1b433d92b3523f94921c9d"
  related_modules: ["MCP_Tools_SourceIngest", "MCP_Tools_NoteQuery"]
  severity: medium
  source_ref: "conversations/conv-https-mp.weixin.qq.com-s-OXkUzyiaploUzVqly3simQ-分析文章里说的-Anth.md"
  scene: "竞品调研"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.5, at: 2026-12-22T04:19:22Z }
stale_after: 2027-06-20
origin: conversation

---

## Background

写 CodeWiki-Plus 系列 15 文章（Anthropic knowledge-wiki 对比）时，初版拿 knowledge-wiki 的全貌对比 CodeWiki-Plus 的整个知识飞轮，被用户纠正：「对比的维度不对，knowledge-wiki 应该跟 CodeWiki-Plus 的文档导入及文档检索功能做对比」。

## 正确做法

- **先对齐场景再列表**：knowledge-wiki 的场景是「外部文档语料 → 蒸馏 → 问答」，对应的只是 CodeWiki-Plus 的 `ingest_source`（导入）+ `query_wiki`（检索）链路，不是 draft→confirm 闸门、任务记忆、多仓工作区那些飞轮设施。
- **拿对方全貌比自己全貌会比出假差异**：对比对象错位时，比出来的「差异」其实是场景错配，误导读者。
- **对比表每格先核对双方代码**：重写时逐格核对了本仓 `source_ingest.py`（扫描件闸门、sidecar、retract_source）与 `note_query.py`（BM25、check 预检、est_tokens），再对照 knowledge-wiki 源码，产出八环节对比表（消化方式/失败语义/溯源粒度/冲突处理/检索模型/语料退役/格式覆盖/成本模型）。

## Rationale

值得持久化：这是被用户纠正的方法论教训，适用于所有竞品对比文章与借鉴裁决——对比前先问「双方各自解决的是同一个问题吗」，场景对不齐就收窄对比面。与既有调研结论笔记（knowledge-wiki-se 实现原理、P0-P3 借鉴裁决）主题相邻但知识不同：本条讲对比方法论，那些讲具体调研结论。
