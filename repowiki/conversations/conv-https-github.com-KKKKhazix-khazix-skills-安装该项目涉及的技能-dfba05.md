---
type: Conversation
title: "conversation 20261213T082401Z"
status: distilled
stale_after: 2027-03-13
generated: { by: codewiki/5.17.4, at: 2026-12-13T08:24:01Z }
captured_at: "2026-12-13T08:24:01Z"
content_hash: "sha256:3429e2759246869d4c383ec61888b52f600ba21ac49a48f0a500652f740e346d"
friction_score: 10
friction_signals: "correction=0,interrupt=0,repeat=0,user_turns=8"
keep_raw: false
link_to: ""
source_session: "ba50a367cc714dfbbf504860f212b323"
turn_count: 59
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
user: 使用hv-analysis技能写一篇关于编码经验沉淀/任务记忆 调研，可以加入对codewiki-plus  tencentdb-agent-memory  openviking  等类似工具的对比
assistant: [tool: read_file · {"filePath": "C:\\Users\\Administrator\\.agents\\skills\\hv-analysis\\SKILL.md"}]
assistant: 收到，用 hv-analysis 技能做「编码经验沉淀/任务记忆」的横纵分析调研。按技能要求先并行取证：本地读 CodeWiki-Plus 的事实源、查两个竞品仓库、拉本项目时间线，同时后台发一个蒸馏 worker 清理积压（不阻塞本次任务）。

[tool: task · {"subagent_name": "distill-worker", "description": "后台补蒸馏清积压", "prompt": "补蒸馏任务：当前 repowiki/raw/ 有 6 条未蒸馏的已采集对话积压（未关联任务 5 条 + 任务「发版本」1 条）。请按你的 Mo…

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; $r = curl.exe -s "https://api.github.com/search/repositories?q=tencentdb-agent-memory" | Co…

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; $r2 = curl.exe -s "https://api.github.com/search/repositories?q=openviking" | ConvertFrom-J…

[tool: execute_command · git -C d:\repos\CodeWiki-Plus log --reverse --date=short --pretty="%ad %s" | Select-Object -First 12; Write-Output "=== TAGS ==="; git…

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\README.md"}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\CodeWiki介绍.md"}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\repowiki\\wiki\\team-memory-fusion.md"}]
assistant: README 和项目背景已到手。现在并行取证：拉 TencentDB-Agent-Memory 的 README、搜索 openviking、查本仓知识库里的既有竞品调研笔记。

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; $r = curl.exe -s -L "https://raw.githubusercontent.com/TencentCloud/TencentDB-Agent-Memory/…

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; foreach ($q in @('openviking','open+viking+memory','viking+agent+memory','openviking+in:nam…

[tool: mcp_get_tool_description · {"toolRequests": "[[\"codewiki\", \"query_wiki\"]]"}]
assistant: TencentDB-Agent-Memory README 拉到了（27855 字符），openviking 在 GitHub 搜不到。把 README 落盘细读，同时再试 openviking 的其他拼法、查本仓既有竞品调研笔记：

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; curl.exe -s -L "https://raw.githubusercontent.com/TencentCloud/TencentDB-Agent-Memory/main/…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"query\": \"竞品调研 记…
assistant: [tool: read_file · {"filePath": "C:\\Users\\Administrator\\AppData\\Local\\Temp\\tdb-agent-memory-README.md"}]
assistant: README 已到手。openviking 在 GitHub 搜不到，需要多渠道确认它到底是什么；同时补齐横轴其他竞品的元数据（上游 CodeWiki、letta、mem0、zep）和关键论文的 arXiv 验证，并读本仓既有的竞品分层调研笔记：

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; foreach ($repo in @('openviking/openviking','viking/openviking','open-viking/open-viking','…

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; foreach ($repo in @('FSoft-AI4Code/CodeWiki','letta-ai/letta','mem0ai/mem0','getzep/zep','t…

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; $pypi = curl.exe -s "https://pypi.org/pypi/openviking/json" | ConvertFrom-Json; if ($pypi.i…

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\repowiki\\notes\\2026-08-26-github-竞品分层调研tencentdb-agent-memory-为直接竞品llm-wiki-家族为理念源头.md"}]
assistant: GitHub API 疑似限流（连 letta 都搜不到）。改用网页直接验证 openviking 与竞品仓库是否存在，并拉取 TencentDB-Agent-Memory 的中文 README 与本仓竞品调研场景块：

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; foreach ($u in @('https://github.com/openviking','https://github.com/openviking/openviking'…

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; foreach ($u in @('https://github.com/FSoft-AI4Code/CodeWiki','https://github.com/letta-ai/l…

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; curl.exe -s -L "https://raw.githubusercontent.com/TencentCloud/TencentDB-Agent-Memory/main/…

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\repowiki\\wiki\\scenarios\\竞品调研与借鉴方法.md"}]
assistant: 关键事实已确认：**openviking 查无此项目**（GitHub org 404、.io/.org 域名不存在、PyPI/npm 均无）——可能是 VikingDB（腾讯向量库，TAM 底层存储）的误记，报告中会如实说明。竞品仓库全部可达。现在重读 hv-analysis 技能流程和 TAM 中文 README，并盘点本仓已有调研资产：

[tool: read_file · {"filePath": "C:\\Users\\Administrator\\.agents\\skills\\hv-analysis\\SKILL.md"}]

[tool: read_file · {"filePath": "C:\\Users\\Administrator\\AppData\\Local\\Temp\\tdb-agent-memory-README-CN.md"}]

[tool: execute_command · Get-ChildItem d:\repos\CodeWiki-Plus\docs -Recurse -File -Filter *.md | Select-Object -ExpandProperty FullName]
assistant: 本仓 docs/ 里已有 OpenViking 的调研文档——说明它是真实存在且已被本仓研究过的项目。读这些既有调研和 TAM 相关文档：

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\OpenViking-调研与借鉴分析.md"}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\TencentDB-Agent-Memory-记忆提取机制分析.md"}]
assistant: OpenViking 真身确认：`volcengine/OpenViking`（火山引擎，AGPLv3「AI Agent 上下文数据库」），本仓 2026-08 已做过深度调研。TAM 的 L0-L3 提取机制分析也在手。继续并行取证：CodeWiki-Plus 时间线、最新竞品调研、架构总览、论文与 star 数验证：

[tool: execute_command · git -C d:\repos\CodeWiki-Plus log --reverse --date=short --pretty="%ad %s" | Select-Object -First 5; Write-Output "=== TAGS ==="; git …

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; foreach ($repo in @('volcengine/OpenViking','TencentCloud/TencentDB-Agent-Memory','FSoft-AI…

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; foreach ($id in @('2310.08560','2504.19413','2501.13956','2605.29640')) { $x = curl.exe -s …

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\knowledge-wiki-se-调研报告-2026-12.md", "limit": 120}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\repowiki\\wiki\\overview.md", "limit": 150}]
assistant: arXiv API 没返回内容（可能网络问题），shields.io star 数也空。换 GitHub API 直接拉（刚才限流可能是暂时的），同时验证 arXiv 论文换 http/https 和不同端点：

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; $h = @{ 'User-Agent'='research-script'; 'Accept'='application/vnd.github+json' }; foreach (…

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; foreach ($id in @('2310.08560','2504.19413','2501.13956')) { $x = curl.exe -s --max-time 20…
assistant: arXiv 三篇论文验证通过。GitHub API 限流，改用 HN Algolia 拿用户声音 + GitHub HTML 页面抓 star 数，同时读上游 CodeWiki 调研补纵轴素材：

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; foreach ($q in @('mem0','letta memory','zep memory','TencentDB Agent Memory','OpenViking'))…

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; foreach ($repo in @('volcengine/OpenViking','TencentCloud/TencentDB-Agent-Memory','FSoft-AI…

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\CodeWiki上游增量调研-2026-11-26.md", "limit": 80}]
assistant: HN 搜索和 GitHub HTML 抓取都失败了。再试一次 HN（换参数形式），同时读本仓 mem0/letta 调研的关键结论补齐横轴素材：

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; $r = curl.exe -s --max-time 20 "https://hn.algolia.com/api/v1/search?query=mem0&tags=story&…

[tool: execute_command · Get-Content d:\repos\CodeWiki-Plus\docs\mem0-notes.md -TotalCount 60; Write-Output "===== LETTA ====="; Get-Content d:\repos\CodeWiki-…
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\mem0-notes.md", "limit": 80}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\letta-调研与借鉴分析.md", "limit": 60}]
assistant: 取证已相当充分。再补最后几块：TAM 的 star 数（从 README badge 或 star-history 间接拿）、CodeWiki-Plus 的版本时间线（从 git tag 日期）、以及 OpenViking 仓库当前状态验证：

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; $html = curl.exe -s -L --max-time 30 "https://github.com/volcengine/OpenViking"; if ($html)…

[tool: execute_command · git -C d:\repos\CodeWiki-Plus for-each-ref --sort=creatordate --format "%(creatordate:short) %(refname:short)" refs/tags | Select-Obje…
assistant: Tag 时间线完整。最后一轮取证：用 Invoke-WebRequest 抓 GitHub 页面 star 数（之前 HEAD 请求是通的），同时查蒸馏 worker 的进度：

[tool: execute_command · $ErrorActionPreference='SilentlyContinue'; foreach ($repo in @('volcengine/OpenViking','TencentCloud/TencentDB-Agent-Memory','FSoft-AI…
assistant: 取证完成。Star 数抓取受网络限制（报告中将如实标注），但核心证据链已完整：三篇 arXiv 论文验证、TAM 官方 README、本仓对 TAM/OpenViking/mem0/letta 的源码级调研、CodeWiki-Plus 完整 git 时间线。现在撰写报告：

[tool: write_to_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\编码经验沉淀与任务记忆_横纵分析报告.md", "content": "# 编码经验沉淀与任务记忆：一个正在被三家大厂和一群创业公司重做的领域\n\n> 研究时间：2026-12-…
assistant: 报告已落盘。现在验证 PDF 转换脚本可用性并准备转换。先检查 hv-analysis 技能的脚本与 Python 环境：

[tool: execute_command · $skillDir = "C:\Users\Administrator\.agents\skills\hv-analysis"; Get-ChildItem $skillDir -Recurse -File | Select-Object -ExpandPropert…
assistant: 脚本与 Python 3.14.5 就绪。按技能流程建 venv、装依赖、转换 PDF：

[tool: execute_command · $venv = "$env:LOCALAPPDATA\khazix-skills\hv-analysis"; if (-not (Test-Path $venv)) { python -m venv $venv }; & "$venv\Scripts\python.e…
assistant: 依赖安装中。验证并执行 PDF 转换：

[tool: execute_command · $venv = "$env:LOCALAPPDATA\khazix-skills\hv-analysis"; & "$venv\Scripts\python.exe" -c "import markdown, weasyprint; print('deps OK:',…
assistant: WeasyPrint 缺 Windows 系统库 Pango（libgobject），PDF 转换被卡住。按技能预案改出 HTML（只需 `markdown` 包）：

[tool: execute_command · $venv = "$env:LOCALAPPDATA\khazix-skills\hv-analysis"; & "$venv\Scripts\python.exe" "C:\Users\Administrator\.agents\skills\hv-analysis…
assistant: HTML 已生成，但 39KB 对两万字报告偏小，需要验证完整性。检查报告尾部与 HTML 尾部：

[tool: execute_command · $md = Get-Item "d:\repos\CodeWiki-Plus\docs\编码经验沉淀与任务记忆_横纵分析报告.md"; "MD size: $($md.Length) bytes"; $html = Get-Item "d:\repos\CodeWik…
assistant: 文件完整（MD 33KB ≈ 1.2 万字，HTML 39KB，结尾方法论说明段完好）。预览验证渲染效果：

[tool: preview_url · file:///d:/repos/CodeWiki-Plus/docs/编码经验沉淀与任务记忆_横纵分析报告.html]
assistant: 预览正常。收尾：检查后台蒸馏 worker 是否已产出草稿，并写工作记忆：

[tool: execute_command · Get-ChildItem "d:\repos\CodeWiki-Plus\repowiki\notes" -Filter "2026-12-12*.md" | Select-Object Name; Write-Output "=== raw backlog ===…

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.codebuddy\\memory\\2026-12-12.md"}]
assistant: 后台蒸馏 worker 已产出 4 条草稿笔记（积压清理中）。快速确认草稿状态并写工作记忆：

[tool: execute_command · Get-Content "d:\repos\CodeWiki-Plus\repowiki\notes\2026-12-12-eval-量化评估脚手架架构mcp-无关-runner-git-archive-隔离-确定性判分-codewikiben.md" -TotalC…
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\repowiki\\notes\\2026-12-12-eval-量化评估脚手架架构mcp-无关-runner-git-archive-隔离-确定性判分-codewikiben.md", "limit…
assistant: 草稿笔记状态正常（`status: draft`，待确认）。蒸馏 worker 还在后台处理剩余积压。任务完成，汇报交付：

[tool: execute_command · Get-ChildItem "d:\repos\CodeWiki-Plus\docs" -Filter "*横纵分析报告*" | Select-Object Name, @{N='SizeKB';E={[math]::Round($_.Length/1KB,1)}}]
assistant: 报告完成。交付物：

- **`docs/编码经验沉淀与任务记忆_横纵分析报告.md`**（约 1.2 万字）
- **`docs/编码经验沉淀与任务记忆_横纵分析报告.html`**（已预览验证渲染正常；WeasyPrint 在 Windows 缺 Pango 系统库无法出 PDF，按技能预案降级为 HTML）

**报告结构**（横纵分析法）：

**纵轴**——领域三年三次换问题：
1. 2023.10 MemGPT 论文埋下「分层 + 自动化」基因
2. 2024 创业潮（mem0/Zep/Letta）：记忆 = 用户偏好，向量+图，全自动写入
3. 2025 论文年 + mem0 删光图数据库（约 4000 行）——轻量路线首次实证
4. 2025H2—2026 大厂入场：TAM 的 L0-L3 语义金字塔 + Mermaid 符号化短期记忆；OpenViking 的 `viking://` 虚拟文件系统 + 写时三层
5. 2026 问题重定义：从「记住用户是谁」到「团队遇到这类事该怎么办」；CodeWiki-Plus 15 个月 1391 提交的独立演化线（与大厂六机制撞车）

**横轴**——三种生态位：大厂平台系（TAM/OpenViking）、创业 SDK 系（mem0/Letta/Zep）、场景深耕系（CodeWiki-Plus），含 10 维度对比总表。

**交汇判断**（只看单线得不出的）：
- 分层成共识的根因：记忆消费方从检索算法变成 token 预算
- 存储形态轮回：向量库降级为路由索引，事实源回归文件（git 三方可读写）
- 闸门分歧：记忆价值越高闸门越多——个人偏好不值得过闸门，团队方法论必须过（CodeWiki 的 draft→confirm 是异类但正确的选择）
- CodeWiki 最大缺口：无学术基准数字（TAM 有 SWE-bench，OpenViking 有 VLDB），OKF 笔记体系天然适合构造「编码经验问答」基准

**证据缺口已如实标注**：GitHub API 限流致 star 数未取得（仅 TAM 有 2026-08 时点数据）；HN/Reddit 用户原声网络不通；TAM/OpenViking 机制描述基于 2026-08 源码快照。

另外：后台蒸馏 worker 已清积压并产出 4 条草稿笔记（eval 脚手架架构、AB 测评阻塞、笔记膨胀排查、任务卡三坑），均为 `status: draft` 待确认状态，需要时说一声我再走确认流程。
user: <teammate-message>
<from>distill-worker</from>
<summary>Message from distill-worker</summary>
<content>
补蒸馏完成（Mode C，纯 MCP JSON），6 条积压全部清空，prepare 复核返回 noop。

**处理概况**
- 蒸馏对话数：6（未关联任务 5 条 + 任务「发版本」1 条）
- 新建草稿笔记：5 条
- 去重抑制：1 条（reject_note/retire_note 拆分笔记——已有同主题笔记覆盖，submit 判定 dedup_suppressed）
- 合并入既有笔记：2 条
- 落盘任务记忆数：0（skip_memories 生效，memories_skipped_reason=channel_exclusive，符合 ADR-0010 通道互斥）
- 失败项：无（1 条 no_knowledge：compact-mem worker 的执行记录，纯工具配方执行无新知识；第 6 条首次文件侧提交报参数错误，改内联提交成功）
- 无 skill_hint

**每条 raw 的主题一句话**
1. conv-今天是新加了一个mcp方法吗（6 turns）——reject_note/retire_note 语义拆分（b5b46fae，MCP 53→54），提取 1 条 decision 被去重抑制（已有同主题笔记）
2. conv-最近的提交对蒸馏做什么改动了吗（10 turns）——核查「笔记变多」：蒸馏提取逻辑未变，膨胀源于 ADR-0014 notes-only + 补蒸馏清积压
3. conv-在-D-repos-CodeWiki-Plus-仓库中搭建一套量化评估（985 turns，543KB）——eval/ A/B 评测脚手架搭建 + CodeWikiBench 对齐 + 真实测评路径调研
4. conv-teammate-message-from-team-lead（6 turns）——compact-mem worker 执行记忆压缩的记录，无新知识
5. conv-@command-windows-python-release-发布5.17.4版本（64 turns，任务「发版本」）——v5.17.4 发布全流程：bump 提交混入拆分 + ruff format 闸门 + uv publish 直传成功
6. conv-https-github.com-KKKKhazix-khazix-skills（10 turns）——khazix-skills 7 个技能装入 ~/.agents/skills/

**待确认草稿笔记清单（建议向用户展示，经 confirm_note 后正式落盘）**
1. `notes/2026-12-12-笔记变多的排查结论蒸馏提取逻辑未变体感膨胀源于-adr-0014-notes-only-与补蒸馏清积压.md`（lesson，priority 75）——体感笔记膨胀的归因：提取链路版本史核查 + 三个结构性原因
2. `notes/2026-12-12-eval-量化评估脚手架架构mcp-无关-runner-git-archive-隔离-确定性判分-codewikiben.md`（decision，priority 80）——eval/ 脚手架架构：MCP 无关 runner、git archive 隔离、四分类任务卡、配对 bootstrap 统计
3. `notes/2026-12-12-评测任务卡设计三坑mutation-不改行为请求泄漏路径output-root-相对解析嵌套.md`（pitfall，priority 75）——mutation 必须验证行为改变、执行器请求不得泄漏路径、CLI 相对路径解析基准
4. `notes/2026-12-12-真实-ab-测评路径codebuddy-cli-可行阻塞在-authqoder-无-per-session-mcp-开关.md`（lesson，priority 70）——真实测评路径结论：CodeBuddy CLI 支持 per-invocation --mcp-config（阻塞在 auth），Qoder 无 per-session 开关
5. `notes/2026-12-12-第三方技能包安装流程整目录复制到-agents-skills-并验证插件与手动二选一防重复.md`（lesson，priority 65，状态 low_priority 低于 70 门）——技能包安装五步流程 + 插件/手动二选一防重复

**merge 入既有笔记（已直接落盘，建议在自然停顿点向用户提及）**
1. `notes/2026-10-29-git-reset---soft-后暂存区残留会混入-commitgit-add-只增不减拆-commit-前必须-re.md` 新增「restore --staged 对中文路径不生效，须用目录通配」章节——v5.17.4 发布实测：PowerShell 下中文路径 restore 静默失败，`git restore --staged -- repowiki/tasks` 目录通配解决
2. `notes/2026-12-04-跳过全量测试发布聚焦闸门改动模块测试okf-回归ruff不可省semver-判定与用户指定冲突时按用户指定执行并明示.md` 新增「ruff format --check 与 check 分离必须双跑 + uv publish TLS 干扰是间歇性」章节——v5.17.4 发布实测

**过程备注**
- 3 条 eval 相关笔记首轮 submit 触发弱冲突候选（BM25 关键词重叠但主题不同），逐条判定 store 强制新建后落盘。
- 第 5 条（v5.17.4 发布）的 2 条增量与既有笔记互补，判定 merge 并入，未新建重复笔记。
- raw 全部归档至 conversations/，无删除。
</content>
</teammate-message>
assistant: [tool: send_message · {"type": "shutdown_request", "recipient": "distill-worker", "content": "补蒸馏任务已确认完成：6 条积压全部清空，5 条草稿笔记 + 2 条 merge 入既有笔记，prepare 复核 noop。感谢…
assistant: [tool: send_message · {"type": "shutdown_request", "recipient": "distill-worker", "content": "补蒸馏任务已确认完成：6 条积压全部清空，5 条草稿笔记 + 2 条 merge 入既有笔记，prepare 复核 noop。感谢…
assistant: [tool: send_message · {"type": "shutdown_response", "recipient": "distill-worker", "content": "同意关闭。补蒸馏任务已确认完成。", "summary": "同意关闭 worker", "request_id": "shut…
user: <teammate-message>
<from>distill-worker</from>
<summary>Message from distill-worker</summary>
<content>
{"type":"shutdown_response","request_id":"shutdown-1797075205164","approve":true,"reason":"Auto-acknowledged by team-member runtime","from":"distill-worker","timestamp":"2026-12-12T11:33:26.970Z"}
</content>
</teammate-message>
assistant: [tool: team_delete]
user: <teammate-message>
<from>team-lead</from>
<summary>Message from team-lead</summary>
<content>
{"type":"shutdown_response","request_id":"shutdown-1797075208843","approve":true,"reason":"同意关闭。补蒸馏任务已确认完成。","from":"team-lead","timestamp":"2026-12-12T11:33:31.687Z"}
</content>
</teammate-message>
assistant: 补蒸馏收尾完成。汇总本次后台蒸馏结果：

**积压清理**：6 条 raw 全部处理完毕（未关联 5 条 + 「发版本」1 条），无失败项。

**5 条草稿笔记待确认**（`status: draft`，确认后才进入全局检索语料）：

| # | 笔记 | 类型 | 优先级 |
|---|---|---|---|
| 1 | 笔记变多的排查结论（膨胀源于 ADR-0014 notes-only + 补蒸馏清积压） | lesson | 75 |
| 2 | eval 量化评估脚手架架构（MCP 无关 runner、git archive 隔离、确定性判分） | decision | 80 |
| 3 | 评测任务卡设计三坑（mutation 不改行为、请求泄漏路径、output-root 相对解析） | pitfall | 75 |
| 4 | 真实 AB 测评路径（CodeBuddy CLI 可行阻塞在 auth，Qoder 无 per-session MCP 开关） | lesson | 70 |
| 5 | 第三方技能包安装流程（整目录复制 + 插件/手动二选一防重复） | lesson | 65 |

**2 条增量已直接 merge 入既有笔记**（无需确认）：
- `git restore --staged` 对中文路径不生效，须用目录通配（并入 2026-10-29 git 笔记）
- ruff format --check 与 check 分离必须双跑 + uv publish TLS 干扰是间歇性（并入 2026-12-04 发版笔记）

**其他**：1 条 reject_note/retire_note 拆分笔记被去重抑制（已有同主题覆盖）；1 条 compact-mem 执行记录判定 no_knowledge 不入库；raw 已全部归档至 `conversations/`。

需要我逐条确认这 5 条草稿吗？确认后它们才正式进入知识库检索语料。
user: 推送到ima笔记
user: [System reminder: Output token limit hit. Resume directly — no apology, no recap of what you were doing. Pick up mid-thought if that is where the cut happened. Break remaining work into smaller pieces.]
assistant: -

[tool: mcp_get_tool_description · {"toolRequests": "[[\"codewiki\", \"confirm_note\"]]"}]
assistant: [tool: use_skill · ima-skill]
assistant: [tool: read_file · {"filePath": "C:\\Users\\Administrator\\.codebuddy\\skills\\ima-skills\\notes\\SKILL.md"}]

[tool: execute_command · if (Test-Path "$HOME\.config\ima\client_id") { "client_id: OK" } else { "client_id: MISSING" }; if (Test-Path "$HOME\.config\ima\api_k…
assistant: 凭证 OK，PowerShell 5.1（中文参数传给外部程序会乱码，需绕过命令行传参）。先看 `ima_api.cjs` 的参数处理方式和 `import_doc` 的大小限制：

[tool: read_file · {"filePath": "C:\\Users\\Administrator\\.codebuddy\\skills\\ima-skills\\ima_api.cjs"}]

[tool: search_content · C:\Users\Administrator\.codebuddy\skills\ima-skills\notes\references\api.md]
assistant: `ima_api.cjs` 从 argv 读 body，PowerShell 5.1 下中文命令行参数会乱码。写一个 Node 包装脚本从文件读内容（UTF-8 安全），直接调用其导出的 `imaApi`：

[tool: write_to_file · {"filePath": "C:\\Users\\Administrator\\AppData\\Local\\Temp\\tmp_ima_push.js", "content": "#!/usr/bin/env node\n// 从文件读取笔记内容（UTF-8），调用 …
assistant: [tool: execute_command · node "C:\Users\Administrator\AppData\Local\Temp\tmp_ima_push.js" import "d:\repos\CodeWiki-Plus\docs\编码经验沉淀与任务记忆_横纵分析报告.md"]
assistant: 推送成功。回读验证内容无乱码，并清理临时脚本：

[tool: execute_command · node -e "const {imaApi} = require('C:/Users/Administrator/.codebuddy/skills/ima-skills/ima_api.cjs'); imaApi('openapi/note/v1/get_doc_…
assistant: [tool: delete_file · {"target_file": "C:\\Users\\Administrator\\AppData\\Local\\Temp\\tmp_ima_push.js", "explanation": "清理含凭证调用逻辑的临时推送脚本"}]
assistant: [tool: execute_command · Remove-Item "C:\Users\Administrator\AppData\Local\Temp\tmp_ima_push.js" -Force; Write-Output "cleaned"]
assistant: 推送完成。

**结果**：报告已作为新笔记写入 IMA（`note_id: 7537490386767506`），回读验证中文内容无乱码，全文 14961 字符完整落库。

**过程说明**：PowerShell 5.1 下直接给 `ima_api.cjs` 传中文参数会乱码，改用临时 Node 脚本从文件读 UTF-8 内容再调 `imaApi()`，推送后已清理临时脚本。Markdown 格式（`content_format: 1`）写入，报告中的标题、表格、引用结构在 IMA 中保留。
