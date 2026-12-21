---
type: procedure
title: "增量更新 Wiki 干净路径实操：无组件增删时计划全是 update_page，漂移修复分流为重盖章与补正文"
tags: ["codewiki", "procedure"]
metadata:
  date: 2026-12-20
  confidence_level: weak
  source_session: "300278a34cd5431e99f29699f7566ed4"
  related_modules: ["codewiki/mcp/tools/analysis.py", "codewiki/mcp/tools/change_plan.py", "codewiki/mcp/tools/wiki_lint.py"]
  severity: medium
  source_ref: "conversations/conv-user_command-commands-codewiki-更新单仓代码-Wiki-请增量更新代码仓库的-Wiki-文.md"
  scene: "Wiki 增量更新"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.4, at: 2026-12-20T13:25:36Z }
stale_after: 2027-06-18
origin: conversation

---

## Background

对 CodeWiki-Plus 执行「更新单仓代码 Wiki」命令（analyze_repo → save_module_tree → 按计划更新页面 → close_session），基线 5bd322d8..HEAD 之间 9 个 MCP 工具源码文件改动（+405/-14），无组件新增/删除/改名。本条记录实测跑通的干净路径。

## Procedure（实测步骤）

1. analyze_repo 首次调用可能超时（仓库较大），重试一次即可成功——首次调用已建立部分缓存。
2. `component_changes` 全空时 `tree_repair` 无操作、无 unresolved_deletions；notes/conversations/telemetry 等知识库产物文件的变更不触发源码组件变更。
3. save_module_tree(repair_mode="observe") 保存原树取 change_plan：本次 5 个算子全部为 update_page（MCP_Tools_Analysis、MCP_Tools_DocWriter、MCP_Tools_Quality、SharedConfig、overview），无 add/replan/delete。
4. 证据漂移与 change_plan 是两条独立信号线：lint 报 6 条 stale_evidence（LLM_Backend 4 条、DocVisualizer 1 条、SharedConfig 1 条），SharedConfig 随计划内重写消化，其余单独处理。
5. 逐页更新前用 `git diff <base>..HEAD --stat` 先看规模，diff 全文落盘到 .scratch/ 再分 offset 读取，避免 MCP 输出截断。
6. 漂移修复分流：源码行为声明仍准的（DocVisualizer 引用的 config.py 仅新增常量，meta_resolve 行为不变）只需 stamp_evidence 重新盖章；源码新增能力未写入页面的（LLM_Backend 的 doc_depth 深度契约注入，来自基线前提交 87900c7）需先补正文再盖章。
7. overview.md 只在模块页高层描述失准时才改；本次四个模块概述仍准确，检查后无需修改。
8. close_session 重建索引收尾；会话在 100 请求上限暂停时，未执行完的算子记 failed/skipped、job 变 degraded，下次续跑重放 pending。

## Rationale

增量更新的成本控制点在于区分「计划内页面重写」与「漂移盖章」两条线：前者按 change_plan 执行，后者按 lint stale_refs 清单执行，互不替代。漂移不都意味着正文过时——content_hash 过期但行为声明仍准的页面重盖章即可，避免无谓重写。与《增量更新工作流实操：ownership 双归属按语义裁决》互补：那条讲树修复触发 replan 的复杂路径，本条讲无组件增删的干净路径。
