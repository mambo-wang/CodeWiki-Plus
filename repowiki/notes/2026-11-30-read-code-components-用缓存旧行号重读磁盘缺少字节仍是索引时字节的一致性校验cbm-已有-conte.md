---
type: architecture
title: read_code_components 用缓存旧行号重读磁盘，缺少「字节仍是索引时字节」的一致性校验（CBM 已有 content_verified/source_drift
  机制）
tags:
- '2585'
- architecture
- codewiki
- deusdata
- lazycomponentstore
metadata:
  date: 2026-11-30
  confidence_level: weak
  task_id: 他山之石
  source_session: 09dc1c7f-2712-8d1a-a27f-f6d19df6605e
  related_modules:
  - mcp
  - analysis
  severity: medium
  source_ref: conversations/conv-看看以前借鉴过的项目，有什么新增功能值得我们借鉴吗.md
  scene: 他山之石 2026-11 增量复检发现的本仓源码读取一致性缺口
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.16.8
  at: 2026-11-29 23:53:37+00:00
stale_after: '2027-11-30'
origin: conversation
verified:
- by: codewiki/5.16.8
  at: '2026-11-30T01:52:38Z'
---

## Background
CodeWiki 的 `read_code_components`（`codewiki/mcp/tools/code_reader.py`）经 [LazyComponentStore](../../codewiki/mcp/cache.py) 从 SQLite 缓存懒加载 [Node](../../codewiki/src/be/dependency_analyzer/models/core.py)，再按缓存中的 start/end 行号从磁盘重读 source_code 并落盘。若文件在索引后已被修改，会把「新字节配旧行号」写出去，且没有「文件字节仍是索引时字节」的校验。在本仓 `codewiki/mcp/tools` 下搜索 `content_verified|source_drift|store_generation|snippet.*hash` 均无匹配（2026-11-29 核对）。

## 外部参照（CBM，DeusData/codebase-memory-mcp）
提交 `1c1d5422056e14ffd7ce86727d291b34f04da26d`（fix(mcp): verify content for freshness and snippets; expose store generation #2585）的机制：
- 新鲜度判定从 mtime+size 改为 SHA-256 内容比较，区分 content_changed/content_match；
- `content_verified` 字段标记是否真正校验过哈希；
- code snippet 从同一次读取的缓冲区切片并校验，避免并发写入后新字节配旧行号；
- 字节与索引不一致时返回 `source_drift` 与 `reindex_then_retry` 提示；
- 响应携带 `store_generation`，但提交说明明确它不保证响应是原子快照。

## 处置状态
2026-11 增量复检（`docs/借鉴项目增量复检-2026-11.md`）将其列为「条件保留」候选：可借鉴「同缓冲读取 + 哈希校验 + 漂移提示」的绑定做法，不建议整套引入 store generation 协议；截至本笔记产出，用户尚未授权实施。

## Rationale
这是经代码核读确认的结构性事实（非猜测），且直接关系 read_code_components 落盘源码的正确性；后续做源码新鲜度/证据漂移相关工作时可免重复调研。
