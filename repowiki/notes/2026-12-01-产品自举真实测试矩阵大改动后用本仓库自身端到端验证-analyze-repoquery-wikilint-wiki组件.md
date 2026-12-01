---
type: procedure
title: "产品自举真实测试矩阵：大改动后用本仓库自身端到端验证 analyze_repo→query_wiki→lint_wiki→组件 ID 契约"
tags: ["codewiki", "procedure"]
metadata:
  date: 2026-12-01
  confidence_level: weak
  task_id: 产品维护
  source_session: "7b837f9639c748b7a18f7a03e0dfdb5d"
  related_modules: ["codewiki/mcp/tools/analysis.py", "codewiki/mcp/tools/wiki_lint.py"]
  severity: medium
  source_ref: "conversations/conv-@command-improve-codebase-architecture-8cae49.md"
  scene: "架构改动后的端到端验证"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.1, at: 2026-12-01T05:04:27Z }
stale_after: 2027-05-30
origin: conversation

---

## Background

2026-12-01 架构深化（路径归一化 seam、语言分析器注册表、lint 检查注册表、task_manager 装饰器）合入后，用 CodeWiki 仓库自身跑真实 MCP 全流程验证（产品自举），而非只跑单元测试。

## 测试矩阵（四步）

1. **analyze_repo 全量分析**：`analyze_repo(repo_path=...)` 真实跑通（3570 组件、17 语言注册表全走真实代码），验证 files_failed 无激增、增量变更检测正常。注意 `analyze_repo` 不接受 `output_dir` 参数（已收敛为 repo_path 的纯函数），传了会报无效参数。
2. **query_wiki BM25 检索**：验证分页游标正常（`has_more: true` + `next_cursor`）、成本提示（est_tokens）生效。
3. **lint_wiki 全检查**：30 项检查全部执行；1233 个 issue 均为存量内容问题（no_outlinks 471、superseded_pages 272、undocumented 182 等），非代码缺陷——要区分「工具报的 issue」与「本次改动引入的回归」。
4. **组件 ID posix 契约**：用 `list_components(file_prefix=...)` 拉组件清单，脚本统计含反斜杠的组件 ID 数——analyzers/ 下 766 个组件 ID，0 个含反斜杠，证明路径归一化 seam 在 Windows 真实环境生效。

收尾按 lint_wiki 强制要求执行 `close_session` 触发 BM25 索引重建。

## Rationale

单元测试覆盖行为矩阵，但只有真实代码库能暴露「17 语言注册表全走真实代码」「Windows 真实路径」这类环境相关的集成问题。与《测试断言写死 POSIX 分隔符》互补：那条讲组件 ID 跨平台契约本身与修复方向判定，本条讲大改动后如何用产品自身端到端验证该契约是否真实生效。注意：禁止直接跑 `tests/smoke_test_mcp.py`（AGENTS.md 载明它有副作用——写真实 repowiki/ 并触发 git 操作），自举测试走 MCP 调用是受控替代。
