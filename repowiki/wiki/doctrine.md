---
type: Doctrine
title: Team Operating Doctrine
status: stable
generated:
  by: codewiki/5.17.1
  at: 2026-12-01 03:29:30+00:00
metadata:
  source_scenarios:
  - wiki/scenarios/IDE-Hook采集链路方法.md
  - wiki/scenarios/MCP-Server薄壳架构与参数约定.md
  - wiki/scenarios/Wiki页面生成约定与数据结构.md
  - wiki/scenarios/代码评审与分析工具方法.md
  - wiki/scenarios/任务记忆系统设计方法.md
  - wiki/scenarios/发布与依赖治理方法.md
  - wiki/scenarios/多仓工作区初始化与增量分析.md
  - wiki/scenarios/对话蒸馏管线与raw暂存区.md
  - wiki/scenarios/技能提取与注入资产治理.md
  - wiki/scenarios/竞品调研与借鉴方法.md
  - wiki/scenarios/跨进程锁与临时文件治理方法.md
  notes_at_refresh: 154
  confidence_level: weak
verified:
- by: human:iamwangbao-163-com
  at: '2026-12-01T03:50:24Z'
stale_after: '2027-05-30'
---

# Team Operating Doctrine

> **Operating Thesis**: 工具做确定性簿记，推理决策在调用方与用户手里；入库必经显式确认闸门。

## Core Principles
- 无状态工具+LLM 外置：提取/聚合/压缩走 prepare→推理→submit，工具不持模型。
- 确认闸门对等：落盘知识先 draft、confirm 生效，绝不静默确认。
- 显式优于缓存：路径与归属「显式参数>布局推导>session 缓存」。
- 单点收敛：同构逻辑只留一份，新逻辑先找收敛点。
- 候选必有去向：一律落 absorbed/deferred/excluded，排除必填原因。

## Reusable SOPs
- 知识聚合：先问用户→prepare 取清单→分组写场景块（UPDATE>MERGE>CREATE）→退役吸收→submit→lint。
- 竞品调研：克隆源码读代码而非文档站，结论带文件:行号，先过代码核对，明确不借什么。
- 新增 MCP 工具：handler+schema 两处，交付前跑全量测试。
- 归因调优：先实测计数再下结论，直觉根因须被数据证伪。
- 分支合并排查：--ff-only 失败分开跑双向 git log（&& 拼接会误判）；同标题提交 --stat 对比识别 cherry-pick；产物冲突定向 stash。

## Decision Logic
- 收敛通用层前先枚举调用点确认语义一致，否则只改收口点。
- 成本可见性优先于新造能力：先让调用方看到代价再按需展开。
- 语义不同的信号并存不去重；合并判定 related≠same。
- 锚点选可观测稳定 ID；捷径分支也须持久化。
- 文档站是宣传口径，代码是事实口径，冲突时代码优先。

## Boundaries
- 不自动蒸馏/聚合/刷新 Doctrine：hint 先问用户，触发永远显式。
- 不把中文/结构化文本交给 shell 中间层：一律落文件或用精确 subprocess。
- 不依赖下游幂等当安全网；不绕过 dispatch/schema 校验直连 handler。
- 不静默失败：配置损坏打日志，兜底要么做要么删；不假设数据形状，先读格式再动手。
- 依赖升级勿顺手放宽 lint。

## Agent Rules
- 调用工具前先读描述确认参数名；路径显式传 repo_path。
- 子代理自报结果须独立复核后再转述；重提交必须携带完整正文。
- 同一积压只派一个 worker：shutdown_response 到达才算关停。
- 重型分析先收窄范围，逐文件→落盘→压缩；聚合后必跑 lint；注入/采集 fail-open。

---

> 更新：2026-12-01 · 场景：11 · 笔记：139
