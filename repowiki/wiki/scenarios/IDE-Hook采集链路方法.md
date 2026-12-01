---
type: Scenario
title: IDE-Hook采集链路方法
description: hook 同步采集异步蒸馏、多宿主家族分发变体、MCP 不透传自定义子代理、hook 防御清单与 stdin BOM、非交互装技能、AGENTS.md 托管块
tags:
- CodeWiki-Plus
generated:
  by: codewiki/5.17.1
  at: '2026-12-01T00:00:00+00:00'
stale_after: '2027-03-01'
aliases:
- IDE-Hook采集链路方法
status: stable
metadata:
  summary: 补入 AGENTS.md 三块托管权威源、UserPromptSubmit 技能提示通道命中面、竞品 hook 盘点共识
  heat: 7
  confidence_level: weak
  source_notes:
  - notes/2026-08-29-subagent-定义的-frontmatter-按宿主家族分发同名文件不同-schema.md
  - notes/2026-09-04-agent-hook-注入的工程化防御与防漂移可复用模式caveman-提炼.md
  - notes/2026-09-04-在-codebuddy-使用跨-agent-技能纯-skillmd-直接装-codebuddyskillshooks-需.md
  - notes/2026-09-07-npx-skills-add-非交互环境停-tui用--y-跳过-a-指定-agentuniversal-目录始终落盘.md
  - notes/2026-09-07-powershell-管道给-stdin-注入-utf-8-bom-致-jsonloads-失败stdin-解码须-ut.md
  - notes/2026-08-23-distill-worker-subagent-定义随包发布hook-启用时自动拷贝到项目-codebuddyagent.md
  - notes/2026-08-23-hook-采集机制仅正式接线-codebuddyreadme-措辞用仅接线支持.md
  - notes/2026-09-07-skill-creator-工具设计定档scenario-直译-mode-c-两区制确认闸门不建自动评分门控.md
  - 'notes/2026-09-07-userpromptsubmit-的-ide-hook---enable-是-draft-技能提示通道advisory只.md'
  - notes/2026-09-08-codebuddy-hooks-matcher-语义sessionstart-只匹配-sourcestartupsess.md
  - notes/2026-09-10-弹框工具的-options-条数建议会诱导-agent-拆成多框须在注入文案里显式覆盖.md
  - notes/2026-09-10-userpromptsubmit-技能提示-hook-已实现并接线但命中面窄只匹配-draft且真机通道未验证.md
  - notes/2026-09-18-agentsmd-三个-codewiki-管理块的权威源与再生成入口.md
  - notes/2026-09-20-竞品-hookagentsmd-机制盘点路由层极简化是共识多事件采集是反面教材.md
  - notes/2026-09-16-修-subagenthook-定义只改已装副本会被-install-hooks-覆盖打回必须改随包源变体并加源变体守门测.md
---
## 工作场景
IDE hook 采集链路（capture_session_end.py → _ide_hook.py → capture_conversation）、subagent 定义分发与跨 Agent 技能安装、AGENTS.md 托管块治理。适用于开发/排查 IDE 对话采集、hook 注入引导、多宿主 subagent 与技能分发、AGENTS.md 精简。

## 适用条件
改 hook 脚本、排查「会话结束未归档」、部署蒸馏 subagent、把同一份配置/技能分发到多个 IDE 家族、非交互环境装技能、改 AGENTS.md 托管块。

## 核心 SOP
1. 读 IDE transcript 先识别格式：index.json 的 messages 只有元数据且存在 messages/ 兄弟目录时，逐个读 `messages/<id>.json`（索引+分片结构）。
2. hook 执行模型「同步采集 + 异步蒸馏」：hook 只落 raw（subprocess.run timeout=60），LLM 蒸馏永远显式后台触发。
3. 改 hook 先改源副本（`codewiki/hooks/`）再同步项目副本。
4. hook 注入引导写硬性执行顺序 + 直接注入任务标题/task_id，软措辞不可靠。
5. 多 IDE 支持按家族归并：hooks.yaml 三家族 + 事件名映射表 + 安装探测，接线由 IDE_SPECS 驱动。
6. 配置合并用 `copy.deepcopy`；`hooks.get(event, [])` 取值后必须写回。
7. hook 采集机制仅正式接线 CodeBuddy（底层已兼容 Claude Code），README 用「仅接线支持」措辞。
8. distill-worker.md 权威版本存 `codewiki/agents/`（随包发布），hook 启用时自动拷贝到 `.codebuddy/agents/`；pyproject package-data 须声明 `"agents/*.md"`。
9. **多宿主分发按家族发变体**：CodeBuddy 变体用 `mcpServers: [codewiki]` 授权 MCP（勿写 `tools:` 白名单、勿用 `toolsMCP`），claude 家族省略 tools 行（继承最稳）；目标文件名恒定，变体缺失回退默认源。同名 ≠ 同 schema，同 schema ≠ 同权限模型，两层都要实测。改定义必须改随包源变体并加源变体守门测试——只修已装副本会被 install-hooks 强制覆盖打回。
10. **MCP 不透传自定义子代理**：确需 MCP 时改 spawn 宿主内置 general-purpose 子代理、以 distill-worker.md 正文当剧本。验证用子代理自己的 `mcp_list`；改完定义必须新开会话（subagent 注册表是启动时快照）。
11. **hook 防御清单**：规则单事实源 + 运行时读取注入；`requireSibling()` 校验兄弟模块形状；stdin 加 watchdog + unref；按首个完整 JSON 触发而非等 EOF；hook 永不非零退出；fail-open 优先；SessionStart 对 compact/resume 也重注入 + UserPromptSubmit 每轮轻提醒。
12. **stdin 解码一律 `utf-8-sig` + `lstrip("\ufeff")`**（PowerShell 管道可能注入多个 BOM）；验证 hook 优先用 `--conversation <file>` 文件方式。
13. **非交互装技能**：`npx skills add` 加 `-y` 跳过 TUI、`-a codebuddy` 指定 agent；Universal 目录 `~/.agents/skills/` 始终落盘；纯 SKILL.md 技能可直接复制到 `~/.codebuddy/skills/<id>/`。
14. **UserPromptSubmit 的 _ide_hook --enable 是 draft 技能提示通道（advisory）**：只提示不捕获，从 stdin 读事件载荷，把 prompt 与 `repowiki/skills/*/SKILL.md` 中 `status: draft` 的未安装技能做 containment 匹配后提示。命中面窄（只匹配 draft），真机通道未验证。
15. **CodeBuddy Hooks matcher 语义**：SessionStart 只匹配 source=startup、SessionEnd 只匹配 reason=other，空串匹配全部——不存在「换更宽/更具体的值就能多覆盖官方场景」的写法。
16. **弹框工具的 options 条数建议会诱导 Agent 拆成多框**：ask_followup_question 的 schema 建议 2-4 个 options，须在注入文案里显式覆盖（「一框列全，选项条数不受建议限制」）。
17. **AGENTS.md 三个 codewiki 管理块各有独立权威源**：CodeWiki LLM Wiki 块（locales zh/en.yaml 的 artifacts.agents_md.main）、Task memory 块、ACTIVE-SETTLE 块——直接手改 AGENTS.md 会被 install-hooks 覆盖打回，改权威源后重新生成。
18. **竞品 hook/AGENTS.md 盘点共识（ADR-0015）**：路由层极简化是共识，多事件采集是反面教材。

## 判断逻辑
- transcript 噪声只保留 user/assistant；hook 无 transcript 的生命周期事件一律 no-op。
- 注入系统三类失效：规则漂移、进程脆弱、资源浪费——防御逐条对应。
- 多宿主分发不能假设宿主能力一致，按家族裁剪而非共用一份。

## 禁忌与反模式
- 块剥离正则不要用 `^[ \t]*` 行首锚点（捕获层可能给行加角色前缀）。
- 不手工复制 distill-worker.md 到各项目（版本漂移），走随包发布自动拷贝。
- 不把 CodeBuddy 版 frontmatter 喂给 claude 家族宿主。
- 不只看 spawn 成功就认为 MCP 可用。
- 不直接手改 AGENTS.md 托管块（会被覆盖打回）。

## 关键事实依据
- transcript_path 指向 index.json（仅元数据），真实内容在 `messages/<id>.json`。
- 31 个智能体可收敛为 3 家族 schema。
- BOM 事故根因是主路径与 wrapper 的 stdin 防御不对齐（已补 `test_stdin_utf8_bom_tolerated`）。
