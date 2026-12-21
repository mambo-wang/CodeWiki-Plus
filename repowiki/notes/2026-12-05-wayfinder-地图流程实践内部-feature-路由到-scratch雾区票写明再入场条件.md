---
type: procedure
title: "wayfinder 地图流程实践：内部 feature 路由到 .scratch，雾区票写明再入场条件"
tags: ["github", "procedure"]
metadata:
  date: 2026-12-05
  confidence_level: weak
  task_id: 他山之石
  source_session: "a22071e012f744bcaea04650ac294de9"
  severity: medium
  source_ref: "conversations/conv-按-GitHub-当前热度-+-维护状态，值得关注的开源-code-wiki：-OpenDeepWiki-3.7k★：最.md"
  scene: "特性规划"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.3, at: 2026-12-05T00:42:40Z }
stale_after: 2027-06-03
origin: conversation

---

## Procedure

竞品借鉴落地采用的 wayfinder「Chart the map」流程（2026-12 实践）：

1. **地图路由**：纯内部 feature → `.scratch/<feature>/map.md`（依据 `docs/agents/issue-tracker.md:13`，不进公开仓库的 GitHub Issues）；
2. **Charting 共识**：先 grilling 定目的地形态（筛选+落地路径 vs 纯筛选）与评估范围（P0/P1 开票细做，P2/P3 进 "Not yet specified" 雾区）；
3. **逐票 Work through**：每票先代码事实核查（票的假设逐条对照代码），再 grilling 设计分叉（每题附推荐答案），用户确认后定案关票；
4. **雾区票写明再入场条件**：如 05 宿主导并行「等 02 落地后实测数据」、01 跨模块传播「等 lint 报出真实跨模块失真案例」——雾区不是丢弃，是延迟决策到有反馈信号时；
5. **毕业 ≠ 直接开做**：雾区票满足毕业条件时仍需毕业评估（设计输入是否存在，如 05 依赖 02 的实际效果数据，没有就降级回雾区）；
6. **关票后价值复评**：设计定案 ≠ 值得做——用真实案例核查价值假设（01 票在复评中被降级）；
7. **mis-scoped 票的处理**：resolution 揭示票本身前提错误时（04 lite 模式），关闭并在 map 的 Out of scope 记录原因，剩余价值转注到相关票。

## 产物结构

```
.scratch/competitor-adoption-2026-12/
├── map.md          ← 地图（目的地、共识、雾区、出局项）
└── issues/
    ├── 01-cross-module-stale-propagation.md
    ├── 02-dependency-summary-injection.md
    ├── 03-health-score-maintenance-queue.md
    ├── 04-lite-mode.md
    └── 05-host-driven-parallel-docgen.md
```

每张票含完整设计定案（Approach 节）与验收标准（Acceptance 节），达到「可拆实现工单」状态。

## Rationale

该流程把「调研结论→实施」之间的决策链显式化：每张票经过代码核对、grilling 定案、价值复评三道闸，本次实践中两张票（04、01）在闸口被证伪/降级，避免了 4-5 天伪需求投入。
