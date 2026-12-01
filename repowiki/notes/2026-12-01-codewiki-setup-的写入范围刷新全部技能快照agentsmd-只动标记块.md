---
type: architecture
title: "codewiki setup 的写入范围：刷新全部技能快照，AGENTS.md 只动标记块"
tags: ["architecture", "skillsyncoptions"]
metadata:
  date: 2026-12-01
  confidence_level: weak
  task_id: 产品维护
  source_session: "922bfecedb5540d8a24baa5a04dccf12"
  related_modules: ["codewiki/cli/commands/setup.py", "codewiki/cli/utils/skill_sync.py"]
  severity: medium
  source_ref: "conversations/conv-@command-codewiki-setup-会不会更新agents.md里的内容、更新codewiki相关skill.md"
  scene: "codewiki setup / 技能快照维护"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.1, at: 2026-12-01T04:58:40Z }
stale_after: 2027-12-01
origin: conversation

---

## Background

用户询问 `codewiki setup` 会不会更新 AGENTS.md 与 codewiki 相关技能内容。经代码核对（setup.py、skill_sync.py、ide_config.py、prompts.py）确认如下事实。

## 结论：技能快照会刷新，AGENTS.md 只在特定环节动标记块

**技能内容——会更新。** setup 的技能段 `_run_skill_segment` 调用 `sync_repo(repo_path, SkillSyncOptions(lang=lang, ide=ide, dry_run=dry_run, force=force, prune=False))`（codewiki/cli/commands/setup.py:126-144），把全部工作流提示词（`_PROMPT_REGISTRY`，薄壳渲染，权威内容仍在 MCP `get_prompt`）+ 静态技能 `codewiki-setup`（`_STATIC_SKILL_NAMES`，skill_sync.py:17，源文件为包内资产 codewiki/assets/skills/codewiki-setup/SKILL.zh.md）重新编译写入各宿主配置目录 `<ide>/skills/codewiki-*/SKILL.md`（skill_sync.py:219-299）。

- 幂等：内容相同则 unchanged；被手工改过的托管技能会报错拒绝覆盖，需 `--force`（skill_sync.py:281-284）。
- `prune=False`：setup 不删除过期的 `codewiki-*` 技能目录，只有单独跑 `codewiki sync-skills` 才 prune。

**AGENTS.md——setup 主流程（模式确认、.mcp.json、技能同步）不写，仅两个环节会碰且只动标记块：**

- hook 段：`_run_hook_segment` → `install_for_ide(inject_file=None)`（setup.py:122）→ 向 AGENTS.md upsert 任务记忆引导段 `<!-- TEAM-MEMORY-TASK:START/END -->`（ide_config.py:567 起），幂等，不改标记块外任何内容。
- multi 模式：`init_workspace` 写 AGENTS.md 约定块 `<!-- CodeWiki Workspace Conventions -->` + `<!-- CodeWiki LLM Wiki -->`（prompts.py:374-380），同样标记块隔离。

「CodeWiki LLM Wiki」主段（使用建议、知识沉淀规则）由 `init_wiki`/`close_session` 链路写入，setup 不碰；codewiki-setup 技能正文也明确「本技能不生成 Wiki 内容」。

## Rationale

升级包后跑 `codewiki setup` 是刷新各 IDE 技能快照的官方通道；明确 setup 与 init/close 链路对 AGENTS.md 的分工，可避免误期待 setup 更新 LLM Wiki 主段，也解释了为何手改过的托管技能重跑 setup 会被拦下要求 `--force`。与既有笔记《setup 生成的 .mcp.json 口径》互补：那条讲 .mcp.json 解释器快照约束，本条讲 setup 的整体写入范围与 AGENTS.md 分工。
