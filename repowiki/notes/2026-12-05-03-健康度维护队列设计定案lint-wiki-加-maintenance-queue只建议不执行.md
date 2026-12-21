---
type: decision
title: "03 健康度维护队列设计定案：lint_wiki 加 maintenance_queue，只建议不执行"
tags: ["decision"]
metadata:
  date: 2026-12-05
  confidence_level: weak
  task_id: 他山之石
  source_session: "a22071e012f744bcaea04650ac294de9"
  related_modules: ["wiki-lint"]
  severity: medium
  source_ref: "conversations/conv-按-GitHub-当前热度-+-维护状态，值得关注的开源-code-wiki：-OpenDeepWiki-3.7k★：最.md"
  scene: "wiki 维护效率"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.3, at: 2026-12-05T00:42:25Z }
stale_after: 2027-12-05
origin: conversation

---

## Decision

lint_wiki 返回值加 `maintenance_queue` 字段：按页面聚合、按健康分排序、每页附 fix_action 修复建议。定案要点：

1. **扩展 lint_wiki 而非新工具**：一次调用全拿到，避免「lint 先跑一遍、队列工具再跑一遍」的成本与状态同步问题；
2. **页面评分与全局 health_score 同构**：同一套扣分规则（error -10 / warning -3 / info -1）按页聚合，零新概念、结果可解释；按维度加权留作后续调优（权重需真实使用数据校准，现在拍脑袋是过早优化）；
3. **fix_action 是检查项静态映射**：每个 check 预定义修复动作模板（stale_refs→replan 该模块文档；orphan_pages→补入链或归档；stale_evidence→重新核对代码证据），修复知识跟着检查定义走（与 _CHECK_RUNNERS 注册表同处，单点收敛）；
4. **队列只建议不执行**：lint 保持只读契约，宿主看完队列自行决定调什么工具——「队列是决策支持，不是执行器」，与「工具做簿记、决策在调用方」的 Doctrine 一致；
5. **交付瘦身**：健康分作为排序依据内部使用，交付重点是「页面聚合队列 + fix_action」而非分数本身。

## 实现落点

`codewiki/mcp/tools/wiki_lint.py`：`_FIX_ACTION_TEMPLATES`（14 个 check 的修复动作静态映射）+ `_build_maintenance_queue`（按 file 聚合、健康分排序、fix_actions 去重、repo 级 issue 归 `<repo>`）。

## Rationale

宿主拿到 200 条平铺 issue 仍要自己决定先修哪页、每页修什么——把决策成本从消费者转移到工具（借鉴 codealmanac garden 的页面级聚合 + 优先级排序 + 修复指引核心）。真痛点 + 成本低（1-2 天，改动集中在返回结构）。
