---
id: 03
title: 健康度视图驱动维护队列（freshness/orphan/stale 量化）
status: implemented
claimed: 2026-12-03
resolved: 2026-12-03
implemented: 2026-12-04
created: 2026-12-03
map: competitor-adoption-2026-12
---

## Implementation（2026-12-04 完成）

- `codewiki/mcp/tools/wiki_lint.py`：`_FIX_ACTION_TEMPLATES` 静态映射（14 个 check 的修复动作模板）+ `_build_maintenance_queue`（按 file 聚合、健康分排序、fix_actions 去重拼装、repo 级 issue 归 `<repo>`、健康分 floor 0）
- `handle_lint_wiki` 返回加 `maintenance_queue` 字段
- 测试：`tests/test_maintenance_queue.py` 8 项（聚合、排序、fix_action 映射、去重、repo 级分组、floor、空列表、未知 check）

## Problem

lint_wiki 目前是"规则检查报问题"，维护动作靠人脑排序。codealmanac 的 garden 工作流证明"量化健康度 → 按优先级排队 → 批量修复"是更高效的维护形态。我们的 page_manifest.json 已有页面级元数据，缺的是健康度量化与修复队列。

## Context

- 竞品参照：codealmanac `src/codealmanac/services/index/health_views.py`、`health_graph_views.py`（SQLite 索引量化 freshness/orphan/stale，garden agent 按健康度排序取修复队列）
- 既有基础：`repowiki/.meta/page_manifest.json`（页面级元数据）、lint_wiki 检查项
- 消费方：lint_wiki 返回结构 / 新的 MCP 工具

## Approach（2026-12-03 定案，2026-12-04 复评瘦身）

五问裁决（用户确认"按推荐"）：

1. **交付形态 = 扩展 lint_wiki 返回**：加 `maintenance_queue` 字段——按页面聚合的修复队列，每页含健康分、问题清单、修复动作建议。不新建工具（避免 lint 双跑与状态同步问题），一次调用全拿到，与既有 health_score 同源同算。
2. **页面级评分 = 复用全局模型按页聚合**：每页从 100 起扣（error -10 / warning -3 / info -1，与 `wiki_lint.py:3223-3232` 全局模型同构）。不做维度加权（权重需真实数据校准，现在拍脑袋是过早优化）；未来升级只改扣分表一处（单点收敛）。
3. **修复动作 = 检查项静态映射**：每个 check 预定义 `fix_action` 模板（stale_refs → replan 模块文档；orphan_pages → 补入链或归档；stale_evidence → 重新核对代码证据），与 `_CHECK_RUNNERS` 注册表同处定义，lint 时按页拼装。修复知识跟着检查定义走。
4. **与 change_plan 关系 = 队列只给建议**：宿主看完队列自行调 save_module_tree / generate_module_documentation。lint 保持只读契约，不做队列→算子的自动转换（队列是决策支持，不是执行器——"工具做簿记、决策在调用方"）。
5. **测试 = 单测 + 本仓真实回放**：fixture wiki 断言队列聚合/排序/fix_action 拼装正确；本仓 repowiki（200+ 页面）回放断言队列非空、聚合无遗漏、健康分与 issue 数一致。

**2026-12-04 复评瘦身**：交付重点从"健康分"改为"页面聚合队列 + fix_action"——宿主真正需要的是按页面聚合 + 按严重度排序 + 修复动作建议，健康分是中间产物，作为排序依据内部使用即可，不作为交付重点（避免引入需要校准的评分模型概念）。

## Out of scope

自动修复执行（队列只建议，修复由人/agent 按队列取）；维度加权评分（等真实使用数据）；队列→change_plan 算子自动转换。

## Acceptance

1. lint_wiki 返回含 `maintenance_queue`：按页面聚合、按严重度排序（健康分作为内部排序依据）、每页含 fix_action 建议；
2. fixture 单测 + 本仓真实 repowiki 回放测试全绿；
3. 既有测试全绿。
