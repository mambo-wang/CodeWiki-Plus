---
type: lesson
title: "真实 A/B 测评路径：CodeBuddy CLI 可行（阻塞在 auth），Qoder 无 per-session MCP 开关"
tags: ["codebuddy", "lesson"]
metadata:
  date: 2026-12-12
  confidence_level: weak
  source_session: "58f39efb-b99e-8f90-acd1-f29e7cb9f145"
  related_modules: ["eval-scaffold", "codebuddy-cli"]
  severity: medium
  source_ref: "conversations/conv-在-D-repos-CodeWiki-Plus-仓库中搭建一套量化评估-codewiki-MCP-作用的实验脚手架。只新.md"
  scene: "评测与实验设计"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.4, at: 2026-12-12T11:28:05Z }
stale_after: 2027-06-10
origin: conversation

---

## Background

eval 脚手架用占位执行器验证通过后，调研「能否做真实 A/B 测评」（真实 agent + 真实 MCP 挂载）。

## 结论（2026-12-02 实测）

- **CodeBuddy CLI 是最佳路径**：支持非交互 `-p` + `--output-format json|stream-json`、每次调用级 `--mcp-config` 与 `--strict-mcp-config`（A 组挂 codewiki MCP、B 组空配置），还有 `--session-id`、`--max-turns`、`--model`。**阻塞点：认证**——`codebuddy -p ...` 返回 `Authentication required. Please use /login`，且 ANTHROPIC/OPENAI/CODEBUDDY/QODER API key 均未设置。
- **Qoder 不可选**：内置 `create_chat_session` 存在，但无 per-session MCP 开关——`manage_app_mcp` 只能全局/项目级启停 codewiki，做 A/B 要全局反复切换或第二工作区，污染面大。
- **claude CLI** 无认证 token，也不可用。

## 计划的真实执行器设计（待实施）

`eval/executors/codebuddy.py`：读 request JSON → A 组生成 codewiki MCP 配置（`uv run --no-sync --no-config --project <REPO_ROOT> python -m codewiki.mcp.server`，cwd 指向工作目录，`CODEWIKI_LANG=zh`）→ B 组 `{"mcpServers":{}}` + `--strict-mcp-config` → 调 `codebuddy -p <prompt> --output-format stream-json` → 解析 usage/token/tool-use 事件 → 写符合现有契约的 result JSON。先跑 2 任务 pilot 验证 A 真用了 MCP、B 没用，再扩全量。

## Rationale

值得持久化：这是「评测脚手架 → 真实执行」的关键路径结论，后续接真实测评时直接按此实施，不必重新调研 CLI 能力矩阵。
