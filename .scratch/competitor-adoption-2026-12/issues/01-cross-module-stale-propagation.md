---
id: 01
title: 跨模块传播：依赖方模块文档标 stale 进 change_plan
status: deferred  # 2026-12-04 复评降级回雾区，见 Re-evaluation
claimed: 2026-12-03
resolved: 2026-12-03
created: 2026-12-03
map: competitor-adoption-2026-12
---

## Re-evaluation（2026-12-04 复评：降级回雾区）

价值假设被真实案例核查证伪：

1. **低频场景**：跨模块 API 演进（A 改签名牵连 B 文档）是低频事件——本仓近期提交多为模块内改动（如分页切片只动 `note_query.py` 自身，属 `MCP_Tools_Knowledge` 模块内部变更，现有"模块自身文件变更 → 标 stale"机制已覆盖）。
2. **兜底已存在**：lint_wiki 的 `stale_refs`（引用行号漂移）+ `stale_evidence`（content-hash 证据漂移）已能事后抓到"B 文档引用的 A 代码已变"——本票只是把"事后发现"提前为"事前标记"，增量价值有限。
3. **成本不低**：模块级聚合图 + 传播逻辑 + 双测试，约 2-3 天 + 长期维护。

**再入场条件**：lint_wiki 的 stale 检查实际报出"跨模块失真"案例（B 文档描述的 A 接口已变且未被现有机制捕获），有真实痛点证据再入场。设计定案（下方 Approach 节）保留，重新开票成本低。

## Problem

A 模块改了公开接口（签名/导出），依赖它的 B 模块文档不会更新——change_plan 现在只看模块自身文件变没变，不看"依赖我的模块变没变"。这是 lint_wiki 抓不到的 stale，跨模块 API 演进时文档静默失真。

## Context

- change_plan 算子框架：`codewiki/mcp/tools/change_plan.py`（ADR-0020，add/replan/delete/update 算子）
- 模块树/变更检测入口：`codewiki/mcp/tools/module_tree.py:374`（`_change_plan_info` 构建 plan）
- 依赖图数据：`codewiki/src/be/documentation_generator.py` 的 call-graph（`get_processing_order` 消费）
- 竞品参照：PorunC/CodeWiki `backend/app/services/incremental/planning.py`（变更沿依赖图传播）

## Approach（2026-12-03 定案）

五问裁决（用户确认"按推荐"）：

1. **触发条件 = reason 区分制**：模块 M 的文件变更 → 依赖 M 的模块标 `dependent_stale`（区别于直接变更的 `changed_files`/`stale_page`），宿主按 reason 排序执行（先直接变更后牵连）。不做符号级 diff（Q3 裁决出局）。
2. **传播深度 = 1 跳 + 父级联**：直接依赖方标 `dependent_stale`；这些模块的父模块按既有 `_parent_keys` cascade 机制标 `cascade`。传递闭包不追，二跳依赖靠 lint_wiki stale 检查兜底。
3. **数据源 = 模块级聚合图**：`build_dependency_graph` 落盘时顺带产出 `module_dependency_graph.json`（模块→模块依赖边，组件级图按 module_tree 的组件→模块映射聚合），`build_plan` 只消费聚合图。不建组件级遍历、不把组件 ID 泄漏进 plan。
4. **执行语义 = 注入触发源**：`dependent_stale` 页面的 op extra 加 `triggered_by: [模块名]` + `triggered_by_changed_files: [...]`，宿主聚焦"检查我对 X 的引用是否仍成立"，不全量重写。
5. **测试 = 单元 + 真实回放**：小 fixture 仓（A→B→C 链）断言传播正确性；本仓真实 `.meta/` 数据回放断言信噪比（传播覆盖率上限 ≤30% 模块数，防级联爆炸）。

**04 票转注（2026-12-03）**：实现本票时顺带产出目录聚类树（`module_tree.lite.json`，纯函数、byte-stable）作为宿主聚类的起点参考与聚合图的早期组件→模块映射——04 票关闭后其唯一真缺口并入本票。

## Out of scope

符号级传播（Q3 裁决出局）；传递闭包传播（二跳靠 lint_wiki 兜底）；级联爆炸治理（回放测试已覆盖）。

## Acceptance

1. 修改某模块文件 → 直接依赖方模块页面以 `dependent_stale` reason 出现在 change_plan.pending_pages，附 `triggered_by` 与 `triggered_by_changed_files`；
2. 被牵连模块的父模块以 `cascade` reason 进 plan；
3. 单元测试（A→B→C fixture）+ 本仓真实数据回放测试（传播覆盖率 ≤30%）全绿；
4. 既有测试全绿（`uv run python -m pytest tests/test_change_plan*.py -q`，具体文件名开工时确认）。
