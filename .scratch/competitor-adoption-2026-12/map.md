---
status: closed
created: 2026-12-03
closed: 2026-12-03
---

# Wayfinder 地图：竞品借鉴落地（2026-12 六项调研）

Part of: 他山之石任务 · 源报告 `docs/未覆盖竞品六项调研报告-2026-12.md`

## Destination

六项竞品调研的借鉴点完成落地裁决：每个入选项的落地方式定案到可拆实现工单的程度（决策票 + 必要的 prototype/research），出局的明确记录原因。地图关闭时，P0/P1 四项可直接进入实现排期。

## Notes

- 领域：CodeWiki-Plus 的分析/文档生成管线（`codewiki/src/be/documentation_generator.py`、`codewiki/mcp/tools/analysis.py`、`codewiki/mcp/tools/change_plan.py`）与质量工具（`lint_wiki`、`page_manifest`）。
- 每张票开工前先 `query_wiki` 查相关模块文档与 decision 笔记；设计票用 grilling + domain-modeling 技能。
- Charting 共识（2026-12-03，用户确认"按推荐"）：
  - Q1 目的地 = 筛选 + 落地路径（走到可拆实现工单为止，不是只做筛选）。
  - Q2 范围 = P0/P1 开票细做；P2/P3 留雾区，P0/P1 清完再毕业。
  - Q3 增量借鉴重定位 = **跨模块传播**（补 change_plan 的 stale 判据），不做符号级传播——SQLite 缓存已把未变文件分析成本降为零，符号级边际收益小。
  - Q4 DAG 摘要 = 先做**依赖摘要注入**（零架构风险），宿主导并行作为后续票（需单独设计 MCP 返回协议）。
- 代码事实（charting 时核对）：文件级增量已存在（`codewiki/mcp/tools/analysis.py:228-285` git 变更检测 + SQLite 缓存未变组件）；change_plan 已有确定性算子 add/replan/delete/update（ADR-0020）；模块文档生成是宿主 LLM 驱动（工具返回 prompt、宿主执行），工具内无 LLM 可并发。

## Decisions so far

- **01 跨模块 stale 传播**（2026-12-03 定案 → **2026-12-04 复评降级回雾区**）：价值假设被真实案例核查证伪——跨模块牵连是低频场景（本仓近期提交多为模块内改动），lint_wiki 的 stale_refs/stale_evidence 已事后兜底。再入场条件：lint 实际报出跨模块失真案例。设计定案保留于票内。
- **02 依赖摘要注入**（2026-12-03 关闭，**2026-12-04 复评维持 P0**）：高频（每次生成）+ 结构性口径漂移 + 双竞品验证（AutoDocs DAG 分层、PorunC 类似机制）。设计定案见 `issues/02-dependency-summary-injection.md` Approach 节。**2026-12-04 实现完成**（status=implemented）。
- **03 健康度维护队列**（2026-12-03 关闭，**2026-12-04 复评瘦身**）：交付重点从"健康分"改为"页面聚合队列 + fix_action"，健康分降为内部排序依据。设计定案见 `issues/03-health-score-maintenance-queue.md` Approach 节。**2026-12-04 实现完成**（status=implemented）。
- **04 lite 模式**（2026-12-03 关闭，dropped）：票的前提被代码核对推翻——`analyze_repo` 本身已无 LLM（`analysis.py:4`），"跳过 LLM"在 LLM 外置架构下是空集。目录聚类树作为聚类起点的剩余价值转注 01 票。详见 `issues/04-lite-mode.md` Resolution 节。
- **05 宿主导并行**（2026-12-03 毕业评估：暂缓回雾区）：02 落地前无实测数据支撑协议设计（违反「先实测再下结论」），再入场条件 = 01/02 实现落地后实测串行生成质量与耗时。设计上下文已封存于票内。**2026-12-08 增补**：knowledge-wiki-se 调研（`docs/knowledge-wiki-se-调研报告-2026-12.md`）确认其 CoW overlay + 确定性 union 合并（单写者直取/多写者 add-only + multi-writer 报告）可作为 05 票再入场时的候选技术方案——不依赖宿主协议、读穿透写隔离、合并零 LLM。

## Not yet specified

- **01 跨模块 stale 传播**（2026-12-04 复评后回雾区）：再入场条件 = lint_wiki 的 stale 检查实际报出"跨模块失真"案例（B 文档描述的 A 接口已变且未被现有机制捕获）。设计定案封存于票内。
- **05 宿主导并行**（2026-12-03 毕业评估后回雾区）：再入场条件 = 01/02 实现落地后实测串行生成质量与耗时，并行边际收益显著时重新开票。设计上下文已封存于 `issues/05-host-driven-parallel-docgen.md`。
- P2 检索图扩展（query_wiki 命中符号的图邻居注入上下文）：依赖 call-graph 消费方式被 02 票定型，毕业条件 = 02 关闭。
- P2 从 wiki 派生 agent 规则文件（AGENTS.md/CLAUDE.md 自动生成出口）：独立于 P0/P1，优先级排后；毕业条件 = P0/P1 全部关闭后重新评估。
- P3 telemetry 失败分类枚举：等下一次 telemetry 相关工作触发时顺手做。
- SCIP 符号绑定（长期观察）：仅当自研 import 解析精度成为实测瓶颈时开票。

## Out of scope

- **04 lite 模式**（2026-12-03 关闭，dropped）：调研判定被代码核对推翻——`analyze_repo` 本身已无 LLM（`analysis.py:4`），"跳过 LLM"在我们 LLM 外置架构下是空集；CI diff 用现有确定性产物即可。目录聚类树作为聚类起点的剩余价值转注 01 票。
- Louvain 社区检测划模块：与"目录即模块"显式约定冲突，社区边界不稳定（源报告 §1）。
- codealmanac 桌面 App 形态与 harness 适配器：MCP-first 路线已定（源报告 §2）。
- open-repo-wiki 全部：项目已归档（源报告 §5）。
- autodoc 全部：停更两年，核心思路已被 AutoDocs SCC 分层方案超越（源报告 §6）。
- ai-doc-gen 单 README 形态与 LangGraph 依赖：无 wiki 结构/检索/维护（源报告 §3）。
- 符号级增量传播（PorunC `incremental/planning.py` 的符号级做法）：SQLite 缓存已覆盖其收益主体（Q3 裁决，2026-12-03）。
