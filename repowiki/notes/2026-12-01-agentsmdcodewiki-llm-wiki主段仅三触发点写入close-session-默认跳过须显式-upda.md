---
type: architecture
title: "AGENTS.md「CodeWiki LLM Wiki」主段仅三触发点写入，close_session 默认跳过须显式 update_agents_md=true"
tags: ["architecture", "codewiki"]
metadata:
  date: 2026-12-01
  confidence_level: weak
  task_id: 产品维护
  source_session: "922bfecedb5540d8a24baa5a04dccf12"
  related_modules: ["codewiki/mcp/tools/agents_md.py", "codewiki/mcp/tools/close_session.py"]
  severity: medium
  source_ref: "conversations/conv-@command-codewiki-setup-会不会更新agents.md里的内容、更新codewiki相关skill.md"
  scene: "AGENTS.md 注入链路"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.1, at: 2026-12-01T04:58:48Z }
stale_after: 2027-12-01
origin: conversation

---

## Background

用户问 AGENTS.md 的「CodeWiki LLM Wiki」主段什么时候更新、是否每次 close_session 都会更新。经代码核对（agents_md.py、close_session.py、init_wiki.py、registry.py、prompts.py、workspace_bootstrap.py）确认。

## 结论：不是每次 close_session 都更新，默认跳过

写入方为 `write_agents_md`（codewiki/mcp/tools/agents_md.py:84），只动 `<!-- CodeWiki LLM Wiki -->` 标记块，幂等（内容相同不写盘，无 mtime 抖动）。三个触发点：

1. **init_wiki**：初始化 Wiki 时写入（init_wiki.py:272-278）；centralized 布局下的业务仓跳过（由工作区根 AGENTS.md 负责路由）。
2. **close_session + 显式 update_agents_md=true**：两个前置条件缺一不可——`update_agents_md` 默认 false（close_session.py:157；registry.py:651-659 的 schema 亦注明 default false、skip the AGENTS.md modification entirely）；`docs_generated` 为真，即本次会话实际写过文档（以 metadata.json 存在或 session.docs_written > 0 判定，close_session.py:186-192、246-258）。会话已关闭时普通调用返回 already_closed 什么都不做，须 `force=true` 才重跑注入。
3. **init_workspace / add_workspace_repo**：multi 工作区根的接线（workspace_bootstrap.py:689/828）。

## 表述缺口（坑）

`get_prompt` 的工作流正文（prompts.py:500）写的是「调用 close_session(repo_path=...) 完成（触发索引重建、AGENTS.md 注入…）」，但未提 `update_agents_md=true` 开关——按代码事实，照字面调用并不会注入 AGENTS.md，实际使用须显式带上该参数。

## Rationale

这是回答「为什么 close_session 之后 AGENTS.md 没更新」类问题的事实依据；工作流正文与实现之间的表述缺口值得后续修文档或在 prompt 正文中补上参数说明。与既有笔记《init prompt 任务管理接线修复》互补：那条讲 TEAM-MEMORY-TASK 块的接线收敛，本条讲 LLM Wiki 主段的写入触发条件。
