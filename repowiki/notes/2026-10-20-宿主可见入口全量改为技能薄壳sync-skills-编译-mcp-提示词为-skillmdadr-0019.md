---
type: decision
title: 宿主可见入口全量改为技能薄壳：sync-skills 编译 MCP 提示词为 SKILL.md（ADR-0019）
tags:
- decision
aliases:
- sync-skills
- 技能薄壳
- skill stub
- 宿主技能文件
- ADR-0019
metadata:
  date: 2026-10-20
  confidence_level: weak
  task_id: 日常维护
  related_modules:
  - cli
  - mcp
  source_ref: ADR-0019
  reason: ADR-0019 已在本次会话经用户批准计划并实施完成，按确认闸门先落草稿待 confirm_note
  verification:
    test_ref: tests/test_sync_skills.py
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.15.0
  at: 2026-10-20 10:16:52+00:00
stale_after: '2027-10-31'
verified:
- by: codewiki/5.15.0
  at: '2026-10-20T10:28:14Z'
- by: codewiki/5.16.6
  at: '2026-10-31T01:16:56Z'
source_conversations:
- conversations/conv-codewiki-setup命令，生成的skill为什么没有根据语言生成不同的内容和名称-@SKILL.md-2-2.md
source_conversations: ['conversations/conv-现在初始化或者执行codewiki-setup的时候会生成并拷贝24个skill到智能体对应目录，我发现有些skill给.md', 'conversations/conv-@command-windows-python-release-发布5.17.2版本.md']

---

## 决策

初始化阶段的「宿主可见入口」从命令薄壳（`.qoder/commands/codewiki/*.md` 等）全量改为技能薄壳（`<宿主配置目录>/skills/codewiki-<name>/SKILL.md`），CLI 由 `codewiki sync-commands` 替换为 `codewiki sync-skills`（后者保留源码但不再注册）。权威仍在 MCP `get_prompt`，SKILL.md 只是薄壳入口。

## 关键口径

- frontmatter 固定三行：`name: codewiki-<kebab-name>` / `description: "..."`（双引号包裹，en 含 `: ` 必须引号）/ `disable-model-invocation: true`（手动触发，常驻上下文归零，语义等价换格式的 command）。**不渲染 status 字段**。
- 命名恒 `codewiki-` 前缀，不随 locale 变化（推翻 ADR-0017 决策 4 的 locale slug）；`--lang` 决定整文件语言——正文样板与开关映射指引走 `_BODY_I18N` 双态表，en 产物不得残留中文段落。
- codebuddy 不再豁免：IDE 自动映射只有 prompt→command 通道，没有 prompt→skill 通道，故所有宿主（含 codebuddy）统一生成技能薄壳；仓库无任何 IDE 目录时兜底写 `.trae/skills/`。
- 全量覆盖 + prune：删除目标目录下不在渲染集合内的 `codewiki-*/` 目录（只碰前缀）。
- 产物入库：`.qoder/skills/*` 忽略但 `!.qoder/skills/codewiki-*/` 例外（目录被忽略时其内 negation 无效，必须忽略内容不忽略目录）。
- 开关映射指引（2026-09-29 事故语义）保留：enable_task_management/capture/clone 不注入默认 arguments，薄壳指引 Agent 把用户意愿映射进 arguments。

## 被推翻的旧口径

旧 stable 笔记《宿主命令映射口径仅 codebuddy 自动映射 MCP prompt，其余宿主均需 sync-commands 薄壳》（2026-10-09）的「codebuddy 豁免」结论被本决策推翻；ADR-0017 命令薄壳部分被 supersede（工具通道补丁部分仍有效）。

## 验证

- tests/test_sync_skills.py 30 个测试（frontmatter 三行、中英双态无残留、round-trip、prune、宿主判定、开关指引）。
- 实现：codewiki/cli/commands/sync_skills.py；步骤文案：codewiki/mcp/prompts.py `_SYNC_SKILLS_STEP` 单一模块级副本（消除 ADR-0017 时代双副本漂移温床）。

## 技能 frontmatter name 按语言国际化而目录名恒为 codewiki-kebab（ADR-0019 决策 3 修订）

> 合并自蒸馏候选：技能 frontmatter name 按语言国际化而目录名恒为 codewiki-kebab（ADR-0019 决策 3 修订）

## 修订记录（2026-10-30）：决策 3 的 name 前提被实测推翻

用户实测 CodeBuddy 与 Trae 均能识别中文 frontmatter name 并触发，原前提「skill name 必须是 ASCII slug」不成立。修订定案（已实施，65 passed / 1 skipped）：

- frontmatter `name` 按语言国际化：zh 产物 name 为 `codewiki-<中文标题>`（标题取自 `codewiki/mcp/locales/zh.yaml` 的 title，如 `codewiki-蒸馏对话提取记忆和经验`）；en 产物维持 `codewiki-<kebab>` 完全不变。
- **目录名恒为 `codewiki-<kebab>` 不动**：prune 口径（`codewiki/cli/commands/sync_skills.py:32-34`，目标目录 `codewiki-*` 全集 == 本次渲染集合）决定目录名本地化会让 `--lang en` 把 zh 目录当陈旧产物整体删掉。
- 实现收敛在 `sync_skills.py` 新增的 `_localized_skill_name()`；静态资产 `codewiki/assets/skills/codewiki-setup/SKILL.zh.md` name 行同步改中文；`docs/adr/0019` 已加修订记录。行为变更：zh 技能触发词从 `/codewiki-<kebab>` 变为 `/codewiki-<中文标题>`。
- 遗留：qoder 宿主未实测中文 name（只验了 codebuddy/trae），回退点集中在 `_localized_skill_name()` 一处。

## 7 个 codewiki 技能改为模型可自动触发（修订 ADR-0019 全手动口径）：registry auto 元数据 + 模板条件渲染

> 合并自蒸馏候选：7 个 codewiki 技能改为模型可自动触发（修订 ADR-0019 全手动口径）：registry auto 元数据 + 模板条件渲染

## 修订记录（2026-10-24）：决策 2 的「全部手动触发」被修订为 7 技能 auto

用户指定 7 个技能改为模型可自动触发（非评估建议的 8 个只读型清单）：`search-wiki`、`ingest-note`、`distill-conversations`、`task-workflow`、`consolidate-knowledge`、`skill-creator`、`promote-note`。其余 17 个保持手动（含破坏性/一次性/重型流水线类）。上文「关键口径」中 `disable-model-invocation: true` 对这 7 个不再适用。

实现（commit `484b775`，已推送 develop）：
1. `codewiki/mcp/prompts.py` — `_PROMPT_REGISTRY` 7 条加 `"auto": True` 元数据；
2. `codewiki/cli/commands/sync_skills.py` — 模板条件渲染：auto 技能不写 `disable-model-invocation`，以 `# model-invocable` 注释行占位（仓内解析器 `skill_match.py:119` 跳过 `#` 行，安全）；hint 文案双态，模板占位符从 `manual_hint` 改名 `trigger_hint`（OCR 评审发现双态语义漂移后修复）；
3. `tests/test_sync_skills.py` — auto 集合钉死断言 + 4 项专项测试，47 passed。
4. 同步把 7 个 auto 技能的 description 从「工作流摘要」口径改写为「触发条件」口径（zh+en 共 14 处，`locales/zh.yaml`/`en.yaml`）——description 是模型自动路由的唯一依据，摘要口径不含触发时机会导致误触发偏高。

遗留观察项：`distill-conversations` 放开与 Team Doctrine「不自动蒸馏：触发永远显式」边界冲突（用户明确要求，已照做），需观察误触发情况；回退只需删该条 `"auto": True` + 重跑 `codewiki sync-skills`。

## codewiki-setup 静态资产 name 恒为 kebab：与 ADR-0019 修订表面冲突时查证技能市场决策后补齐测试断言与例外条款

> 合并自蒸馏候选：codewiki-setup 静态资产 name 恒为 kebab：与 ADR-0019 修订表面冲突时查证技能市场决策后补齐测试断言与例外条款

## 修订记录（2026-12-01）：codewiki-setup 静态资产 name 恒为 kebab（技能市场发布例外）

v5.17.2 发布前核对工作区未提交改动时发现：`codewiki/assets/skills/codewiki-setup/SKILL.zh.md` 与 `.codebuddy/skills/codewiki-setup/SKILL.md` 的 frontmatter name 从中文标题改回了 `codewiki-setup`（kebab），与上文 2026-10-30 修订（zh 静态资产 name 用中文标题）表面冲突，且 `tests/test_sync_skills.py::test_static_setup_skill_in_render_set` 断言 zh 静态资产用本地化名——直接提交测试会红，按断言回滚则可能撤销有意决策。

查证证据链后确认是有意改动而非误改：`git show 63aecea4` 明确「`codewiki-setup` 自身由技能市场独立发布和升级」——技能市场要求 name 与目录名一致的 ASCII slug，工作区把 assets（随 PyPI 包发布）与宿主生效区两处同步改 kebab 是配套改动。裁决后补齐配套：更新测试断言 + ADR-0019 追加 2026-12-01 例外条款，随 fix 提交 5b57dead 入库。

### 方法论：工作区改动与既有 ADR/测试断言冲突时的裁决流程

1. `git log --oneline -5 -- <冲突文件>` 找最近改动来源；
2. `git show <提交> --stat -- <文件>` 核对提交意图；
3. 读 ADR 修订记录与 repowiki/notes 查既有决策链；
4. 确认有意改动后补齐配套（测试断言 + ADR 例外条款）一并提交，不按测试断言方向回滚——否则会破坏技能市场发布前提；若不补齐断言与 ADR，会留下文档与代码漂移。
