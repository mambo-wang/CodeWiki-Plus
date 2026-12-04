---
id: 04
title: lite 模式：跳过 LLM 的纯结构分析
status: dropped
claimed: 2026-12-03
resolved: 2026-12-03
created: 2026-12-03
map: competitor-adoption-2026-12
---

## Problem

`analyze_repo` 全量分析大仓时 LLM 成本高、耗时长，缺少一个"秒级出结构产物"的模式用于快速预览与 CI 结构回归。PorunC/CodeWiki 的 lite 模式（`backend/app/services/lite.py`）证明该形态可行：跳过全部 LLM 调用，纯结构分析出依赖图与模块树。

## Context

- 入口：`codewiki/mcp/tools/analysis.py` 的 `analyze_repo`（已有 `incremental` 参数先例）
- 产出物：模块树、依赖图、call-graph 数据（跳过文档生成与摘要）
- 竞品参照：PorunC/CodeWiki `backend/app/services/lite.py`
- 消费场景：CI 结构回归（对比两次 lite 产物的 diff）、大仓首次预览、开发中快速验证分析器改动

## Resolution（2026-12-03 关闭：调研判定被代码核对推翻）

代码核对发现票的前提不成立：`analyze_repo` 本身已无 LLM（`codewiki/mcp/tools/analysis.py:4` docstring 明示 "no LLM needed"），AST → 依赖图 → SQLite 全是确定性分析。PorunC 的 lite 模式成立是因为其完整管线内置 LLM（GraphRAG 索引、社区摘要、wiki 生成都在工具进程内），跳过才有收益；我们架构 LLM 外置在宿主，"跳过 LLM"是空集。

逐项拷问后剩余价值：
- 秒级结构分析 / 快速预览：已是现状，无增量；
- CI 结构回归：现有产物（components、dependency_graph、leaf_nodes）本就确定性可 diff，不需要新模式；
- 确定性模块树（不等宿主聚类）：唯一真缺口，但价值有限——宿主聚类是必经步骤，目录树只是降低聚类成本的起点参考。

**处置**：剩余价值（目录聚类树作为聚类起点 + 01 票聚合图的早期组件→模块映射）转注 01 票 Approach 备注，不单独立项。

## Approach（原案，已被 Resolution 推翻）

`analyze_repo` 加 `lite=True` 参数：跳过文档生成管线，只跑 AST → 依赖图 → 模块树，产物落盘格式与全量模式一致（便于 diff）。设计分叉：lite 产物是否写 repowiki 目录（建议写 `.meta/` 下独立文件避免污染 wiki）、CI 消费方式（JSON diff 阈值告警）。

## Out of scope

lite 模式下的增量（先全量 lite，增量 lite 后续再说）；文档生成。

## Acceptance

（原验收标准随 Resolution 作废——前提不成立。）
