---
type: Conversation
title: "conversation 20261212T110705Z"
status: distilled
stale_after: 2027-03-12
generated: { by: codewiki/5.17.4, at: 2026-12-12T11:07:05Z }
captured_at: "2026-12-12T11:07:05Z"
content_hash: "sha256:c5b4fcbeeffb396e02f11aa9d6bd96628a917994c73bb64455c8adc848f9e482"
friction_score: 0
friction_signals: "correction=0,interrupt=0,repeat=0,user_turns=2"
keep_raw: false
link_to: ""
source_session: "ba50a367cc714dfbbf504860f212b323"
turn_count: 10
---

# Conversation Transcript

user: https://github.com/KKKKhazix/khazix-skills 安装该项目涉及的技能
assistant: [tool: ask_followup_question · {"questions": "[{\"header\": \"任务关联\", \"multiSelect\": false, \"options\": [{\"description\": \"跨项目借鉴与调研\", \"label\": \"他山之石\"…
user: <question>本次会话要关联哪个任务？（安装 khazix-skills 项目的技能）若列表里没有想要的任务，可直接在弹框的输入框里输入新任务名后回车。</question>
<answers>
跳过
</answers>
</question_item>
</questions>
</question_answer>
assistant: [tool: execute_command · git clone --depth 1 https://github.com/KKKKhazix/khazix-skills "$env:TEMP\khazix-skills" 2>&1; Get-ChildItem "$env:TEMP\khazix-skills"…

[tool: execute_command · Write-Output "HOME=$HOME"; if (Test-Path "$HOME\.agents\skills") { Get-ChildItem "$HOME\.agents\skills" | Select-Object Name } else { …
assistant: 克隆成功，仓库包含 7 个技能目录。先看 README 和各技能结构确认安装方式：

[tool: execute_command · Get-ChildItem "$env:TEMP\khazix-skills" -Recurse -Depth 1 -File | Select-Object FullName | Format-Table -AutoSize -Wrap]

[tool: read_file · {"filePath": "C:\\Users\\Administrator\\AppData\\Local\\Temp\\khazix-skills\\README.md"}]
assistant: 仓库结构清晰：7 个技能（`agent-cast`、`leader`、`storage-analyzer`、`aihot`、`neat-freak`、`hv-analysis`、`khazix-writer`），每个目录含 `SKILL.md` 及配套脚本。本机共享技能库是 `~/.agents/skills/`（现有 `archify` 在此），按 README 的手动安装方式把整个技能目录复制过去：

[tool: execute_command · $src = "$env:TEMP\khazix-skills"; $dst = "$HOME\.agents\skills"; foreach ($s in @('agent-cast','aihot','hv-analysis','khazix-writer','…
assistant: 7 个技能已复制。验证安装完整性（源/目标文件数一致 + frontmatter 有效）：

[tool: execute_command · $src = "$env:TEMP\khazix-skills"; $dst = "$HOME\.agents\skills"; foreach ($s in @('agent-cast','aihot','hv-analysis','khazix-writer','…
assistant: 全部 7 个技能安装完成且文件数与源一致。清理临时克隆并记录工作记忆：

[tool: execute_command · Remove-Item "$env:TEMP\khazix-skills" -Recurse -Force; Write-Output "cleaned"]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.codebuddy\\memory\\2026-12-12.md"}]
assistant: [tool: write_to_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.codebuddy\\memory\\2026-12-12.md", "content": "# 2026-12-12\n\n## 安装 khazix-skills 技能包\n\n- 来源：…
assistant: 安装完成。`khazix-skills` 项目的全部 7 个技能已装入本机共享技能库 `~/.agents/skills/`（与既有 `archify` 同级，所有项目可用）：

| 技能 | 用途 |
|---|---|
| `agent-cast` | 多模型协作：叫本机其他 AI CLI 一起出方案、审改动（需 Python 3.9+，零依赖） |
| `leader` | 把模糊想法定义成清晰目标，产出 `/goal` 任务书 |
| `storage-analyzer` | 整机磁盘扫描，三色分级清理报告（HTML 交互式） |
| `aihot` | 一句话查 aihot.news 的 AI 日报/热点，无需 API Key |
| `neat-freak` | 会话收尾跑 `/neat`，对齐文档、AGENTS.md、Agent 记忆 |
| `hv-analysis` | 横纵分析法深度调研，产出万字 PDF 研究报告 |
| `khazix-writer` | 卡兹克公众号写作风格 |

安装方式按项目 README 的手动安装约定：整目录复制（含 `SKILL.md` + 配套脚本），已逐一校验源/目标文件数一致、frontmatter `name` 字段有效，临时克隆已清理。

两点提醒：
- README 明确说**插件方式和手动复制二选一**，别再走 `/plugin install`，否则技能列表会出现两份。
- `agent-cast` 要调用的目标工具（Codex、Gemini CLI 等）需先装好命令行版并登录，网页版不行；新技能在下次会话启动时生效。
