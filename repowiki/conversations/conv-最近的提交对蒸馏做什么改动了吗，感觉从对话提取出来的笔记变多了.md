---
type: Conversation
title: "conversation 20261201T122418Z"
status: distilled
stale_after: 2027-03-01
generated: { by: codewiki/5.17.3, at: 2026-12-01T12:24:18Z }
captured_at: "2026-12-01T12:24:18Z"
content_hash: "sha256:cc3e3250eb3aab3b3a5c40c0b90c4119b4aba191f34d6ef3dcc168e48706e04d"
friction_score: 0
friction_signals: "correction=0,interrupt=0,repeat=0,user_turns=2"
keep_raw: false
link_to: ""
source_session: "296bd45f93d34a51a8ba90f4d0043893"
turn_count: 29
---

# Conversation Transcript

user: 最近的提交对蒸馏做什么改动了吗，感觉从对话提取出来的笔记变多了
assistant: [tool: ask_followup_question · {"questions": "[{\"header\": \"任务关联\", \"multiSelect\": false, \"options\": [{\"description\": \"task_id=发版本\", \"label\": \"发版本…
user: <question>本次会话要关联哪个任务？（列表里没有想要的任务时，可直接在弹框的输入框里输入新任务名后回车）</question>
<answers>
跳过
</answers>
</question_item>
</questions>
</question_answer>
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.codebuddy\\agents\\distill-worker.md"}]

[tool: execute_command · git --no-pager log --oneline -25]
assistant: [tool: execute_command · git --no-pager log --oneline -15 -- codewiki/mcp/tools/distill.py codewiki/mcp/tools/task_memory.py "codewiki/**/distill*"]

[tool: search_file · *distill*]
assistant: [tool: execute_command · git --no-pager log --oneline -10 -- codewiki/mcp/tools/distill_conversation.py]

[tool: execute_command · git --no-pager log --since="2026-11-20" --oneline -- codewiki/mcp/tools/distill_conversation.py codewiki/mcp/tools/capture_conversatio…
assistant: [tool: execute_command · git --no-pager log --format="%h %ad %s" --date=short -8 -- codewiki/mcp/tools/distill_conversation.py]

[tool: execute_command · git --no-pager show d9fee680 --stat]
assistant: -

[tool: execute_command · git --no-pager log --format="%h %ad %s" --date=short --since="2026-11-01" -- codewiki/mcp/tools/distill_conversation.py codewiki/mcp/t…

[tool: execute_command · git --no-pager log --format="%h %ad %s" --date=short -5 33dcca2e]
assistant: -

[tool: execute_command · git --no-pager show b5b46fae --stat; git --no-pager show 87900c7f --stat]
assistant: -

[tool: execute_command · git --no-pager show 87900c7f -- codewiki/mcp/prompts.py | Select-String -Pattern "distill" -Context 3,3 | Select-Object -First 30]

[tool: execute_command · git --no-pager log --format="%h %ad %s" --date=short --since="2026-10-01" -- codewiki/mcp/tools/capture_conversation.py codewiki/hooks…
assistant: [tool: execute_command · git --no-pager show 87900c7f -- codewiki/mcp/prompts.py | findstr /i "distill"]
assistant: [tool: execute_command · git --no-pager diff 87900c7f^ 87900c7f -- codewiki/mcp/prompts.py | findstr /i /c:"distill" /c:"提取"]
assistant: [tool: execute_command · git --no-pager diff 87900c7f^ 87900c7f -- codewiki/mcp/prompts.py > %TEMP%\prompts_diff.txt && findstr /i "distill 提取" %TEMP%\prompts_…
assistant: [tool: execute_command · cmd /c "git --no-pager diff 87900c7f^ 87900c7f -- codewiki/mcp/prompts.py > %TEMP%\prompts_diff.txt 2>&1 && findstr /i /c:distill /c:提…
assistant: [tool: execute_command · git --no-pager diff 87900c7f^ 87900c7f -- codewiki/mcp/prompts.py | findstr /i "distill"]
assistant: [tool: execute_command · uv run python -c "import subprocess; d = subprocess.run(['git','--no-pager','diff','87900c7f^','87900c7f','--','codewiki/mcp/prompts.p…
assistant: -

[tool: execute_command · uv run python -c "import subprocess; d = subprocess.run(['git','--no-pager','diff','87900c7f^','87900c7f','--','codewiki/mcp/prompts.p…
assistant: [tool: execute_command · uv run python -c "import subprocess; d = subprocess.run(['git','--no-pager','show','b1b584f5'], capture_output=True, text=True, encodi…
assistant: [tool: mcp_get_tool_description · {"toolRequests": "[[\"codewiki\", \"query_wiki\"]]"}]
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"mode\": \"check\", \"query\": \"蒸馏 笔记 数量 变多 提取规范\", \"repo_path\":…
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"expand\": true, \"max_chars\": 12000, \"query\": \"蒸馏 笔记数量 提取规范 去重…
assistant: -

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\distill_conversation.py]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\prompts.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\prompts.py]
assistant: -

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\prompts.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\distill_conversation.py]
assistant: -

[tool: execute_command · git --no-pager log --format="%h %ad %s" --date=short -S "procedures (reusable multi-step action sequences" -- codewiki/mcp/tools/disti…
assistant: -

[tool: execute_command · git --no-pager log --format="%h %ad %s" --date=short -S "_title_tokens" -- codewiki/mcp/tools/distill_conversation.py]
assistant: 最近提交**没有**改动蒸馏的提取逻辑。核对结论如下：

## 代码事实

**蒸馏核心文件 `codewiki/multipart/tools/distill_conversation.py` 的提交历史**（依据：`git log` 实测）：

- 最后一次触碰是 `33dcca2e`（2026-09-23，纯 ruff 格式修复）
- 最后一次**功能性**改动是 `d9fee680`（2026-09-20，ADR-0014 蒸馏固定只产经验笔记）
- 提取规范（`_DISTILL_SYSTEM` 系统提示词）自 `45098b42`（2026-09-10，新增 procedures 流程型知识）以来未变

**近两周的提交都不在蒸馏提取链路上**：

| 提交 | 日期 | 内容 | 与蒸馏提取的关系 |
|---|---|---|---|
| `b5b46fae` | 12-01 | reject_note 软删除 / retire_note | 笔记**下游**生命周期，不影响产出数量 |
| `87900c7f` | 12-01 | 检索分页、遥测、文档深度治理 | 已核对 prompts.py diff，无蒸馏相关改动 |
| `d24ed356` | 12-01 | setup 升级链路对齐 | 无关 |
| `b1b584f5` | 10-21 | 采集剥离 IDE 注入标签 | 采集侧，反而**减少**噪声素材 |

## 那为什么感觉笔记变多了

三个更可能的原因（依据：`wiki/scenarios/对话蒸馏管线与raw暂存区.md`、`wiki/modules/ConversationMemory.md`）：

1. **ADR-0014（9-20 起）蒸馏固定 notes-only**：以前提取结果分两条通道——通用经验进 notes、任务进度进 memories；现在 memories 通道被砍掉（`memories_written` 恒为 0），**所有提取出的知识全部落成笔记**。如果你的体感跨度是几周，这是最大的结构性变化。
2. **补蒸馏不设条数上限**（9-17 起）：distill-worker 会清空全部历史积压，而不是只挑最近几条——积压被集中清空时会出现一波草稿笔记的「爆发」。
3. **近期会话本身知识密度高**：11 月底到 12 月初是密集的设计决策期（reject/retire 拆分、检索分页、文档深度治理），每条对话可提取内容自然更多。

另外提醒：这些新笔记目前都是 `status: draft`，需要 `confirm_note` 确认后才进入正式检索语料——如果你看到待确认列表变长，那只是草稿队列，不是正式知识库膨胀。

<!-- codewiki:referenced-docs: ["wiki/scenarios/对话蒸馏管线与raw暂存区.md", "wiki/modules/ConversationMemory.md"] -->

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.codebuddy\\memory\\2026-12-01.md", "limit": 30}]
assistant: 核查完成，结论已同步到工作记忆。简要重申：

**最近的提交没有改动蒸馏的提取逻辑。** `distill_conversation.py` 自 9 月下旬以来只有格式修复，提取规范（`_DISTILL_SYSTEM`）和去重阈值（priority 门 70、标题 Jaccard 0.6/0.35、BM25 冲突 2.5）全部未动。

你感觉笔记变多，最可能是这三个原因叠加：

1. **ADR-0014（9-20）蒸馏固定 notes-only**——原来分流到 memories 的任务进度知识现在全部落成笔记，单条对话的笔记产出量结构性上升；
2. **补蒸馏不设条数上限**——积压 raw 被集中清空时，草稿笔记会一波爆发（今天上午那 6 条架构深化草稿就是这种模式）；
3. **近期会话知识密度确实高**——11 月底到 12 月初是密集决策期。

另外注意：变多的都是 `draft` 草稿，确认闸门还在，正式语料没有膨胀。如果觉得草稿队列太长，可以在停顿点批量过一遍 confirm/reject。
