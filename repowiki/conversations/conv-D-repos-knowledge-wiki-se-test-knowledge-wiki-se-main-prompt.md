---
type: Conversation
title: "conversation 20261222T235804Z"
status: distilled
stale_after: 2027-03-22
generated: { by: codewiki/5.17.5, at: 2026-12-22T23:58:04Z }
captured_at: "2026-12-22T23:58:04Z"
content_hash: "sha256:5016d06634f09b708aa56161007d83bf63c2c64e38a8a2205e9d466a34d4b2a2"
friction_score: 10
friction_signals: "correction=0,interrupt=0,repeat=0,user_turns=9"
keep_raw: false
link_to: ""
source_session: "3b38e320aa0b44f0803939bdfbb5d798"
task_id: "他山之石"
turn_count: 42
---

# Conversation Transcript

user: D:\repos\knowledge-wiki-se-test\knowledge-wiki-se-main\prompts 这是knowledge-wiki的提示词，你看看对我们来说有没有利用价值
assistant: [tool: ask_followup_question · {"questions": "[{\"header\": \"任务关联\", \"multiSelect\": false, \"options\": [{\"description\": \"调研其他项目（如 knowledge-wiki）的可借鉴之处\…
user: <question>本次会话要关联哪个任务？（列表里没有想要的，可直接在输入框输入新任务名后回车）</question>
<answers>
他山之石
</answers>
</question_item>
</questions>
</question_answer>
assistant: [tool: mcp_get_tool_description · {"toolRequests": "[[\"codewiki\", \"set_session_task\"], [\"codewiki\", \"get_task_context\"]]"}]
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "set_session_task", "arguments": "{\"source_session_id\": \"3b38e320aa0b44f0803939bdfbb5d798\", \…
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "get_task_context", "arguments": "{\"task_id\": \"他山之石\"}"}]
assistant: 已绑定任务「他山之石」。检测到两类后台积压（5 条待蒸馏 raw + 任务记忆红色压缩阈值），先异步派发 worker 处理，同时开始调研 prompts 目录。

[tool: task · {"subagent_name": "distill-worker", "description": "补蒸馏 5 条 raw 积压", "prompt": "执行补蒸馏任务（Mode C：纯 MCP JSON 流程）。背景：SessionStart 提示共 5 条未蒸馏的历史对话积压（未…

[tool: task · {"subagent_name": "distill-worker", "description": "任务记忆红色压缩", "prompt": "执行任务记忆压缩（任务「他山之石」，压缩级别红色，阈值 40 条/24576 B 已越线）。\n\n硬性要求：每次调用 codewiki MC…

[tool: list_dir · {"target_directory": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\prompts"}]

[tool: search_file · *借鉴裁决*]
assistant: 两个后台 worker 已启动（补蒸馏 + 记忆压缩）。现在读取 knowledge-wiki 的全部提示词文件：

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\prompts\\_workspace.md"}]

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\prompts\\analyzer_system.md"}]

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\prompts\\extract_rules.md"}]

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\prompts\\extractor_system.md"}]

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\prompts\\image_transcription.md"}]

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\prompts\\incremental_update.md"}]

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\prompts\\language_en.md"}]

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\prompts\\language_zh.md"}]

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\prompts\\organizer_system.md"}]

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\prompts\\prune_deleted.md"}]

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\prompts\\qa_history.md"}]

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\prompts\\qa_system.md"}]

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\prompts\\resolver_system.md"}]

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\prompts\\steering.md"}]

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\prompts\\wiki_schema.md"}]
assistant: 15 个提示词文件已全部读完。现在对照本仓已有裁决与等价物，先读关键背景文件避免重复裁决：

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\repowiki\\notes\\2026-12-22-knowledge-wiki-借鉴裁决仅导入内容是数据不是指令防护建议采纳待拍板其余-8-项机制不借.md"}]

[tool: search_file · *.tpl]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\prompts.py]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\prompts.py", "offset": 560, "limit": 120}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\prompts.py", "offset": 588, "limit": 80}]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\templates\schema.yaml]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\prompt_server.py]
assistant: [tool: search_file · *.tpl]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\prompt_server.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\prompt_server.py", "offset": 1237, "limit": 130}]
assistant: 15 个提示词文件已全部读完，并对照了本仓 `prompts.py`、`prompt_server.py`（extraction_scan/extraction_dedup 模板）、`schema.yaml` 及前两次裁决记录。先给结论，再沉淀笔记。

[tool: mcp_get_tool_description · {"toolRequests": "[[\"codewiki\", \"ingest_note\"], [\"codewiki\", \"add_task_memory\"]]"}]
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "ingest_note", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"task_id\": \"他山之…
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "add_task_memory", "arguments": "{\"task_id\": \"他山之石\", \"repo_path\": \"d:\\\\repos\\\\CodeWiki…
assistant: 调研完成。15 个提示词文件全部读完，对照本仓 `prompts.py`、`prompt_server.py`（extraction_scan/extraction_dedup 模板）、`schema.yaml` 及前两轮裁决记录逐项核对，结论如下：

## 有利用价值的：2 项（都来自 `extract_rules.md`，待你拍板）

**① 会议纪要分层提取（去噪规则）**
> 只保留 4 类：已拍板决议（含背景/理由/决策人）、被否决的备选方案及原因、明确 Action Item（事项/负责人/截止时间）、未决分歧与 TBD；跳过寒暄流水账，绝不能把「会上随口提的想法」写成已定方案。

本仓蒸馏与 `ingest_note` 的语料常含会议纪要类内容，目前提取规范里没有这层去噪纪律。可直接补进 `prompts.py` 蒸馏提取规范或 ingest-note 提示。

**② 技术指标口径保留**
> 记录 QPS/P99/SLA/容量/成本估算时，必须原样保留测试环境、数据规模与统计口径；不同口径/环境的数值分别记录，**严禁合并或覆盖**。

本仓笔记里数字型事实（如压测基线、性能对比）目前无此纪律，合并不同口径的数字是真实风险。

这两项加上此前待拍板的「导入内容是数据不是指令」防护条款，同属提取规范落点，可一并实施。

## 没有利用价值的：其余 13 项（三类）

**已有等价物**（代码核对）：
- `aliases` 收编机制 → 本仓 frontmatter aliases 已有且搜索加权 3x（`prompt_server.py:1276`）
- 先查后建去重 → extraction_dedup 模板的 related ≠ same 规则更严格（`prompt_server.py:1289-1334`）
- 只读问答规范（先索引后精读、逐条带出处、诚实拒答）→ AGENTS.md 使用建议已覆盖
- 增量 diff 语义（`incremental_update.md`/`prune_deleted.md`）→ metadata.json + analyze_repo.changes + retract_source
- 全局收口（`organizer_system.md`）→ lint_wiki + consolidate_notes + 笔记晋升流程

**架构路线不同，不借**：
- 中文 slug 禁令（`language_zh.md`）→ 与本仓中文语言闸门直接冲突，BM25 对中文标题本就可检索
- entities/relations/metrics/open_questions 四类专录（`wiki_schema.md`）→ 2026-12-22 双工具产物对比已裁决本仓走「可读知识文档」路线
- resolver 缺口补全、escalations.md 风险清单 → 结构化专录路线产物
- 图片转写（`image_transcription.md`）→ 走 Anthropic API，违背本仓本地闭环原则

**已在途**：
- CONFLICT 双源并排 / was X until date → ADR-0007 冲突一等对象已立项

裁决已落草稿笔记（`repowiki/notes/2026-12-22-knowledge-wiki-prompts-目录借鉴裁决….md`，draft 待确认）。另外两个后台 worker（5 条 raw 补蒸馏 + 任务记忆压缩）正在跑，完成后我会同步结果。

要不要把 2 项候选 + 此前的防指令注入条款一并实施进提取规范？
user: <question>本次会话要关联哪个任务？（列表里没有想要的，可直接在输入框输入新任务名后回车）</question>
<answers>
他山之石
</answers>
</question_item>
</questions>
</question_answer>
<additional_input>
<teammate-message>
<from>memory-compact-worker</from>
<summary>Message from memory-compact-worker</summary>
<content>
任务「他山之石」记忆压缩完成。

执行结果：
- prepare：compaction_needed=true，待压条目 4 条（2026-12-21 09:54 ~ 2026-12-22 09:35：code review 修复、knowledge-wiki 官方版调研、调研收尾与系列15成文、对比节纠偏重写）
- submit：成功落盘。压缩 4 条（compressed=4），保留最近 20 条（kept=20），memories_total 由 24 → 20
- 摘要：合并 existing_summary 与 4 条新素材重写，首次提交超限（4889 > 4096），按报错删减 793+ 字后二次提交通过；正文无 ##/### 标题行
- 归档：4 条原文 verbatim 追加至 memories-archive/iamwangbao-163-com.md（append-only，可回溯）；legacy memories.md 无需收敛（legacy_converged=false）
- 分片：仅操作当前调用者分片 memories/iamwangbao-163-com.md，未触碰他人文件

摘要新增覆盖（相对旧摘要的增量）：P0-P3 code review 三项修复完成 + empty_output 遗留 medium（A/B 待用户决策）；Anthropic knowledge-wiki 官方版调研结论（五阶段架构、成本模型、唯一采纳「导入内容是数据不是指令」注入防护待拍板）；系列文章 15 落盘与对比节按用户纠偏重写为 ingest_source+query_wiki 链路口径；未决事项清单相应更新。
</content>
</teammate-message>
</additional_input>
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "get_task_context", "arguments": "{\"task_id\": \"他山之石\"}"}]

[tool: send_message · {"type": "shutdown_request", "recipient": "memory-compact-worker", "content": "压缩任务已完成并复核，感谢工作，请关闭。"}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.codebuddy\\memory\\2026-12-22.md"}]
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "add_task_memory", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"task_id\": \…
user: <teammate-message>
<from>memory-compact-worker</from>
<summary>Message from memory-compact-worker</summary>
<content>
{"type":"shutdown_response","request_id":"shutdown-1797943050524","approve":true,"reason":"Auto-acknowledged by team-member runtime","from":"memory-compact-worker","timestamp":"2026-12-22T12:37:31.619Z"}
</content>
</teammate-message>
assistant: 任务记忆压缩 worker 已回报完成。按协议做一手复核（`get_task_context`）后同步：压缩生效但聚合口径仍是红色，按 `compaction_action` 派第二轮压缩 worker 验证；同时把本会话调研成果补进工作记忆。

[tool: task · {"subagent_name": "distill-worker", "description": "任务记忆第二轮红色压缩", "prompt": "执行任务记忆压缩第二轮（任务「他山之石」，repo_path=\"d:\\repos\\CodeWiki-Plus\"）。背景：第一轮压…
assistant: [tool: send_message · {"type": "shutdown_request", "recipient": "distill-backlog-worker", "content": "本会话的蒸馏积压已由后续轮次处理（SessionStart 提示的 4 条未关联 + 2 条本任务积压已另行安排）…
assistant: 后台事务同步：

**任务记忆压缩（第一轮完成，已一手复核）**
- worker 报的 24→20 是分片口径；聚合口径 `memories_total` 41→38（压缩 4 条 + 本会话新增 1 条）
- 压缩后仍为红色——疑似字节阈值超在 keep-20 窗口内（对照 draft 笔记「任务记忆压缩存在工具终态」），已派第二轮 worker 验证：要么压掉残余条目，要么以 `compaction_needed=false` 坐实终态

**补蒸馏 worker**：已请求关闭（积压已另行安排处理）

**本会话调研成果**已补进工作记忆；裁决草稿笔记在 `repowiki/notes/2026-12-22-knowledge-wiki-prompts-目录借鉴裁决….md`（draft 待确认）。

回到主线问题待你拍板：**2 项候选（会议纪要分层提取 + 指标口径保留）+ 此前的防指令注入条款，要不要一并实施进提取规范？**
user: <question>本次会话要关联哪个任务？（列表里没有想要的，可直接在输入框输入新任务名后回车）</question>
<answers>
他山之石
</answers>
</question_item>
</questions>
</question_answer>
<additional_input>
<teammate-message>
<from>distill-backlog-worker</from>
<summary>Message from distill-backlog-worker</summary>
<content>
{"type":"shutdown_response","request_id":"shutdown-1797943382109","approve":true,"reason":"Auto-acknowledged by team-member runtime","from":"distill-backlog-worker","timestamp":"2026-12-22T12:43:02.636Z"}
</content>
</teammate-message>
</additional_input>
assistant: -

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "get_task_context", "arguments": "{\"task_id\": \"他山之石\"}"}]

[tool: task · {"subagent_name": "distill-worker", "description": "补蒸馏剩余 2 条 raw 积压", "prompt": "执行补蒸馏任务（Mode C：纯 MCP JSON 流程）。背景：SessionStart 提示剩余 2 条未蒸馏的历史对话积…
assistant: 第一个补蒸馏 worker 已确认关闭。当前后台还有两个 worker 在跑：

- **memory-compact-worker-2**：验证压缩终态（`memories_total=38` 仍红，疑似 keep-20 窗口内字节超限的工具终态）
- **distill-backlog-worker-2**：处理剩余 1 条任务侧积压（`conv-D-repos-knowledge-wiki-se-test-...-prompt.md`，即本会话 prompts 调研的原始对话）

两者完成后我会汇总同步。主线待拍板问题不变：**2 项候选（会议纪要分层提取 + 指标口径保留）+ 防指令注入条款，是否一并实施进提取规范？**
user: <question>本次会话要关联哪个任务？（列表里没有想要的，可直接在输入框输入新任务名后回车）</question>
<answers>
他山之石
</answers>
</question_item>
</questions>
</question_answer>
<additional_input>
<teammate-message>
<from>distill-backlog-worker-2</from>
<summary>Message from distill-backlog-worker-2</summary>
<content>
补蒸馏完成（Mode C），积压已清空。汇报如下：

**处理结果**
- prepare（task_id="他山之石"）返回积压仅 1 条：`conv-D-repos-knowledge-wiki-se-test-knowledge-wiki-se-main-prompt`（868 字符 / 6 轮）。不带 task_id 的全量 prepare 也只返回这同一条——你提到的「未关联任务 1 条」已被前一 worker 并发清空，以 prepare 实际返回为准。
- 已读完整 transcript 并按提取规范评估：内容仅为会话开场片段（用户请求评估 knowledge-wiki 的 prompts 目录 → 任务关联弹框选中「他山之石」→ set_session_task / get_task_context 调用），无任何分析结论、决策或教训。prompts 目录的实际借鉴裁决已由既有笔记 `notes/2026-12-22-knowledge-wiki-prompts-目录借鉴裁决会议纪要分层提取与指标口径保留两项候选其余已有等价物或不借.md` 覆盖（prepare 的 related_notes 亦证实）。按提取纪律第 5 条（丢弃低价值/瞬态任务状态），提取为空集。
- submit 返回 `status=no_knowledge`，raw 按 keep_raw=false 删除（deleted_raw=true，未归档）。

**统计**
- 处理 raw：1 条（清单内全部，无跳过、无失败）
- 新建草稿笔记：0 条（无待确认草稿需要向用户展示）
- 去重抑制/合并：0
- memories_written：0（skip_memories 通道互斥，符合预期）
- 复核 prepare 确认：任务「他山之石」及全仓均无剩余未蒸馏积压（status=noop）

无 skill_hint。无失败项。本轮积压清空完毕。
</content>
</teammate-message>
</additional_input>
assistant: -

[tool: send_message · {"type": "shutdown_request", "recipient": "distill-backlog-worker-2", "content": "补蒸馏积压已清空并复核确认，工作完成，请关闭。"}]
assistant: 补蒸馏 worker-2 已回报：积压全部清空——最后 1 条 raw（本会话 prompts 调研的开场片段）经评估无独立经验价值（实际裁决已由草稿笔记覆盖），按提取纪律丢弃，`status=no_knowledge`。任务「他山之石」及全仓均无剩余未蒸馏积压。

当前仅剩 **memory-compact-worker-2** 在跑（验证压缩终态），完成后我汇总同步。

主线待拍板问题不变：**2 项候选（会议纪要分层提取 + 指标口径保留）+ 防指令注入条款，是否一并实施进提取规范？**
user: <question>本次会话要关联哪个任务？（列表里没有想要的，可直接在输入框输入新任务名后回车）</question>
<answers>
他山之石
</answers>
</question_item>
</questions>
</question_answer>
<additional_input>
<teammate-message>
<from>distill-backlog-worker-2</from>
<summary>Message from distill-backlog-worker-2</summary>
<content>
{"type":"shutdown_response","request_id":"shutdown-1797943550129","approve":true,"reason":"Auto-acknowledged by team-member runtime","from":"distill-backlog-worker-2","timestamp":"2026-12-22T12:45:51.185Z"}
</content>
</teammate-message>
</additional_input>
assistant: distill-backlog-worker-2 已确认关闭。当前仅剩 **memory-compact-worker-2** 在跑（验证压缩终态），等它回报后我汇总同步全部后台事务。

主线待拍板问题不变：**2 项候选（会议纪要分层提取 + 指标口径保留）+ 防指令注入条款，是否一并实施进提取规范？**
user: <question>本次会话要关联哪个任务？（列表里没有想要的，可直接在输入框输入新任务名后回车）</question>
<answers>
他山之石
</answers>
</question_item>
</questions>
</question_answer>
<additional_input>
<teammate-message>
<from>memory-compact-worker-2</from>
<summary>Message from memory-compact-worker-2</summary>
<content>
任务记忆压缩第二轮（任务「他山之石」）完成，结果如下：

1. **prepare 结果**：compaction_needed=true，待压条目 1 条——正是第一轮压缩后新增的「2026-12-22 10:33 系列 15 配图（diagram-design 重绘 mermaid → series15-knowledge-wiki-pipeline.html/.png，self_check/style_check 通过）」记忆（#dup5）。你的两个猜想中后者成立：窗口外还有 1 条可压（新增条目把最旧一条挤出了 keep_recent=20 窗口）。

2. **submit 结果**：compressed=1, kept=20, memories_total=20。摘要处理方式：把该条并入既有摘要的「Anthropic knowledge-wiki 调研」段落（配图信息与系列 15 文章同属一个工作流），同时去掉了旧摘要末尾的归档元信息行（「> 原文归档于 memories-archive/...」——归档位置由 submit 自动维护，不属于摘要正文）。摘要正文无任何 ##/### 标题行，4096 字限内。原文已按 owner 追加进 memories-archive/iamwangbao-163-com.md。

3. **终态坐实**：submit 后再跑一次 prepare 复核，返回 compaction_needed=false（entries_total=20，低于 40 条阈值且窗口外无条目）。第一轮红色告警的根因就是窗口外那 1 条残余，现已清掉；当前 20 条全在 keep 窗口内，后续只有再新增约 20 条（把窗口填满并溢出）才会触发下一轮压缩。

结论：本轮压缩 1 条，任务记忆已到终态（20 条，无需再压）。
</content>
</teammate-message>
</additional_input>
assistant: -

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "get_task_context", "arguments": "{\"task_id\": \"他山之石\", \"max_memories\": 1}"}]

[tool: send_message · {"type": "shutdown_request", "recipient": "memory-compact-worker-2", "content": "第二轮压缩完成并经一手复核确认终态，工作出色，请关闭。"}]
assistant: 第二轮压缩完成，我已一手复核。更新工作记忆后汇总：
user: <teammate-message>
<from>memory-compact-worker-2</from>
<summary>Message from memory-compact-worker-2</summary>
<content>
{"type":"shutdown_response","request_id":"shutdown-1797943591117","approve":true,"reason":"Auto-acknowledged by team-member runtime","from":"memory-compact-worker-2","timestamp":"2026-12-22T12:46:32.549Z"}
</content>
</teammate-message>
assistant: 全部后台事务完成，汇总如下：

## 后台事务收尾汇总

**任务记忆压缩（两轮，终态）**
- 第一轮：压缩 4 条（2026-12-21 ~ 12-22 的 code review 修复、官方版调研、系列15成文、对比节纠偏），保留 20 条
- 第二轮：压掉窗口外残余 1 条（系列15配图记忆并入摘要），`prepare` 复核 `compaction_needed=false`——**终态坐实**
- 我的一手复核：`memories_total=37`（分片 20 + 其他成员 17），`compaction_due=false`，橙色。第一轮红色根因就是窗口外那 1 条残余，不是工具终态失效；后续再弹红色告警时先跑 `prepare` 看窗口外条目，`compaction_needed=false` 才是真正终态

**补蒸馏（两批，积压清空）**
- 第一批 worker 处理了 5 条积压中的 4 条；第二批 worker 处理剩余 1 条（本会话 prompts 调研开场片段，无独立经验价值，按提取纪律丢弃，`status=no_knowledge`）
- 复核确认：任务「他山之石」及全仓 `pending_raw_count=0`，**无剩余未蒸馏积压**

**待确认草稿笔记**（蒸馏产出 + 本会话裁决，等你确认后正式落盘）：
- `2026-12-22-knowledge-wiki-prompts-目录借鉴裁决….md`（本会话裁决）
- `2026-12-22-knowledge-wiki-借鉴裁决仅导入内容是数据不是指令….md`（官方版机制裁决）
- `2026-12-22-外部文档知识抽取端到端流程….md`、`2026-12-22-竞品对比维度必须对齐场景….md` 等（蒸馏产出）

## 主线待拍板

**2 项候选（会议纪要分层提取 + 指标口径保留）+ 防指令注入条款，是否一并实施进提取规范？** 确认后我动手改 `prompts.py`（蒸馏提取规范 + ingest-note 提示两处落点）。
