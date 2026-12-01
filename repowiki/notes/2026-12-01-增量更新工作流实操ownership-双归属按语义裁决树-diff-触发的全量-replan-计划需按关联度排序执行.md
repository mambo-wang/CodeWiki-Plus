---
type: lesson
title: "增量更新工作流实操：ownership 双归属按语义裁决，树 diff 触发的全量 replan 计划需按关联度排序执行"
tags: ["analysiscache", "lesson"]
metadata:
  date: 2026-12-01
  confidence_level: weak
  task_id: 产品维护
  source_session: "7b837f9639c748b7a18f7a03e0dfdb5d"
  related_modules: ["codewiki/mcp/tools/module_tree", "codewiki/mcp/tools/analysis.py"]
  severity: medium
  source_ref: "conversations/conv-@command-improve-codebase-architecture-8cae49.md"
  scene: "架构改动后的 Wiki 增量更新"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.1, at: 2026-12-01T05:04:34Z }
stale_after: 2027-05-30
origin: conversation
source_conversations: ['conversations/conv-@command-improve-codebase-architecture-257195.md']

---

## Background

架构深化删除了 17 个样板方法、5 个 `_get_relative_path` 等组件后，跑「更新单仓代码 Wiki」工作流（analyze_repo → save_module_tree → 按计划更新页面）时遇到三类问题及裁决。

## 三类问题与裁决

**① ownership 双归属（ownership_tree_status=invalid）**：`cache.py::AnalysisCache` 同时归属 LLM_Backend 和 MCP_Cache（70 个组件完全重复，历史聚类错误）；`impact.py::_build_comp_module_index` 双归属 MCP_Tools_Dependency 和 MCP_Tools_Quality。裁决按语义归属：cache.py 是 MCP 缓存层 → MCP_Cache；impact.py 是依赖影响分析工具 → MCP_Tools_Dependency（与 component_list/cross_service 同族）。

**② unmatched_ids**：保存树后报 18 个树里引用但已不存在的组件（正是本次重构删除的）。直接从树中清除——留着会让 change_plan 持续报 unknown ID。另有 2400 个 leftover 组件（hooks、CLI 命令、scripts 从未被任何模块认领）属历史聚类欠账，按「增量更新只改计划内页面」原则本轮不处理。

**③ 树 diff 触发全量重写计划**：修复归属冲突后，change_plan 以 `tree: diff` 为 basis 给出 23 个算子（22 个 replan_subtree + 1 个 update_page），全部 pending——树的大规模变化让 22 个模块页全部进入待重写状态，但其中大部分与本次代码改动无关（upstream 合并的连带变更）。折中：执行计划但按优先级排序——先重写与本次架构改动直接相关的页面（AnalysisPipeline、AnalyzerUtils、MCP_Cache、MCP_Tools_Dependency、MCP_Tools_Quality、LLM_Backend），其余批量处理。页面更新时注意组件数变化同步（如 LLM_Backend 的「100 个已登记组件」在 cache.py 70 个组件移出后应为 30）。

## Rationale

修复归属冲突是正确动作（invalid 状态必须解决），但要预见到树修复本身会触发大面积 replan 计划；增量更新的成本控制点在于区分「树 diff 连带」与「代码变更真正受影响」的页面。若不修复树而用 observe 保存原始树，计划会回到按代码变更的口径，但 invalid 归属会持续告警——两难时优先修复数据正确性，用排序控制执行成本。与《算子计划的四条不显然约束》互补：那条讲计划机制的内部约束，本条讲实操中树修复与计划成本的权衡裁决。

## 增量 Wiki 更新实证流程与直接编辑页面绕过 job 账本的偏差

> 合并自蒸馏候选：增量 Wiki 更新实证流程与直接编辑页面绕过 job 账本的偏差

## 执行阶段实证与 job 账本偏差

23 个算子的执行流程：① 读 repowiki/.meta/change_plan.json 取算子清单（replan_subtree/update_page）；② 用 module_tree_fixed.json 确认变更文件归属哪个模块页；③ git diff <base>..HEAD 逐文件核对变更要点（--stat 先看规模，grep '^[+-].*def' 抽签名）；④ 重写页面保持既有 frontmatter 约定（code_fingerprint 等）；⑤ 零代码变更仅组件 ID 重排触发的 pending 直接跳过内容更新；⑥ lint_wiki(checks=['all']) 验证 + close_session(force) 重建 BM25 索引与 wikilink 图。

踩坑：页面用编辑工具直接改而不经 write_doc_file，job 账本（ADR-0020）显示 degraded/23 missing——账本口径与实际状态不符。不影响检索与 lint，下次全量重分析自然重置，但会误导依赖账本判断状态的后续会话。要么走 write_doc_file 入账，要么接受偏差并在汇报中显式说明。
