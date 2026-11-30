---
type: Conversation
title: "conversation 20261030T032214Z"
status: distilled
stale_after: 2027-01-28
generated: { by: codewiki/5.16.5, at: 2026-10-30T03:22:14Z }
captured_at: "2026-10-30T03:22:14Z"
content_hash: "sha256:890214f9acd1d4a5c7d0bb38c20fad552febb3d8f5feb9b3b1119e9b636cbfbf"
friction_score: 10
friction_signals: "correction=0,interrupt=0,repeat=0,user_turns=11"
keep_raw: false
link_to: ""
source_session: "0545f1a6caee476aa40bd29e52e72553"
task_id: "产品维护"
turn_count: 70
---

# Conversation Transcript

user: codewiki setup命令，生成的skill为什么没有根据语言生成不同的内容和名称 @SKILL.md:2-2
assistant: [tool: ask_followup_question · {"questions": "[{\"header\": \"任务关联\", \"multiSelect\": false, \"options\": [{\"description\": \"task_id=产品维护\", \"label\": \"产品…
user: <question>本会话要关联哪个任务？（列表里没有想要的任务时，可直接在弹框的输入框里输入新任务名后回车）</question>
<answers>
产品维护
</answers>
</question_item>
</questions>
</question_answer>
assistant: [tool: mcp_get_tool_description · {"toolRequests": "[[\"codewiki\", \"set_session_task\"], [\"codewiki\", \"get_task_context\"]]"}]
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "set_session_task", "arguments": "{\"source_session_id\": \"0545f1a6caee476aa40bd29e52e72553\", \…
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "get_task_context", "arguments": "{\"task_id\": \"产品维护\"}"}]
assistant: 任务已绑定「产品维护」。检测到 1 条待蒸馏积压 + 热层压缩红线，我先派发异步蒸馏 worker，同时处理压缩，然后回答你的问题。

[tool: mcp_get_tool_description · {"toolRequests": "[[\"codewiki\", \"compact_task_memories\"]]"}]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki]
assistant: [tool: task · {"subagent_name": "distill-worker", "description": "补蒸馏产品维护任务积压", "prompt": "执行 CodeWiki 补蒸馏（Mode C：纯 MCP JSON 流程）。你已授权 codewiki MCP 工具。\n\n任务：清空…

[tool: task · {"subagent_name": "distill-worker", "description": "压缩产品维护任务记忆", "prompt": "执行 CodeWiki 任务记忆压缩（三步配方）。你已授权 codewiki MCP 工具。每次 codewiki MCP 调用都必须带上…

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\cli\\commands\\setup.py"}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\cli\\commands\\sync_skills.py"}]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\i18n.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\i18n.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.codebuddy\\skills\\codewiki-distill-conversations\\SKILL.md"}]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\i18n.py]
assistant: 两个子问题分开答——**名称不变是设计定案，内容其实是随语言变的**，你看到中文是因为语言解析链落在了 zh。

## 1. 名称恒为 `codewiki-<name>`：设计定案，不随语言变

`sync_skills.py` 模块注释写明了这是 ADR-0019 决策 3：

```27:30:codewiki/cli/commands/sync_skills.py
命名（决策 3）：skill 目录名恒为 ``codewiki-<kebab-name>``，不随 locale 变化
（skill name 必须是 ASCII slug；一层拍平布局下目录名即技能名，`codewiki-`
前缀是命名空间等价物）；--lang 决定整文件语言（frontmatter description、
正文样板与开关映射指引均中英双态）。
```

三个理由：
- **宿主约束**：skill name 必须是 ASCII slug，不能本地化；
- **命名空间**：`codewiki-` 前缀是与用户其他技能隔离的等价物，目录名即技能名；
- **prune 自洽**：全量覆盖 + prune 的口径是「目标目录 `codewiki-*` 全集 == 渲染集合」（`sync_skills.py:32-34`），目录名若随语言变，prune 会把另一语言的产物当陈旧目录删掉。

## 2. 内容语言：会变，但当前解析结果是 zh

`setup` 的 skill 段把解析出的语言透传给 `sync_repo`（`setup.py:158` 取 `i18n.lang()`，`setup.py:185` 传入）。语言解析链在 `i18n.py:154-155`：

> config 文件 `lang` 字段 > `$CODEWIKI_LANG` env > OS locale > `zh`

你这份 `.codebuddy/skills/codewiki-distill-conversations/SKILL.md` 是中文，说明四层都没指向 en：
1. `~/.codewiki/config.json` 没写 `"lang": "en"`（`i18n.py:59` 的默认配置路径）；
2. 没设 `CODEWIKI_LANG` 环境变量（setup 只有显式传 `--lang` 才会把它写进 `.mcp.json` 的 env，`setup.py:52-53`）；
3. OS locale 是中文 Windows → 推断为 zh；
4. 兜底默认就是 zh。

**想要英文产物**，任选其一：
- `codewiki setup --lang en`（一次性，同时会把 `CODEWIKI_LANG=en` 写进 `.mcp.json`）；
- `codewiki sync-skills --lang en`（只重生成技能文件）；
- 在 `~/.codewiki/config.json` 写 `"lang": "en"`（全局默认）。

---

后台同步：已绑定任务「产品维护」，并派发了两个异步子代理——① 补蒸馏 1 条积压 raw；② 热层记忆压缩（红线档，22 条超阈值）。结果出来我会向你汇报，蒸馏产出的草稿笔记届时需要你确认。
user: SKILL.md里的name字段，应该随语言变化吧，现在固定是英文呀
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\docs]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\adr\\0019-sync-skills-compile-mcp-prompts.md", "limit": 60}]
assistant: 不是——`name` 固定英文是 ADR-0019 的明确决策（决策 3），而且这条恰恰是**推翻了**你说的那种做法：

```38:40:docs/adr/0019-sync-skills-compile-mcp-prompts.md
### 3. 命名 = 恒 `codewiki-` 前缀，推翻 ADR-0017 决策 4

ADR-0017 决策 4（zh 用标题 slug、en 用 prompt name）在 skill 布局下不成立：skill name 必须是 ASCII slug，且一层拍平后目录名即技能名——zh/en 双写会产出两套目录、CJK 目录名跨宿主兼容性未验证。目录名恒为 `codewiki-<kebab-name>`……
```

早期命令薄壳时代（ADR-0017 决策 4）确实做过「zh 用中文标题 slug 命名」，但迁到 skill 布局后被有意推翻，理由有四：

1. **宿主硬约束**：skill name 必须是 ASCII slug，宿主解析器不认 CJK；
2. **目录名即技能名**：一层拍平布局下，name 本地化等于用中文建目录，跨宿主兼容性未验证；
3. **prune 会误杀**：覆盖策略是「全量覆盖 + prune，目标目录 `codewiki-*` 全集 == 本次渲染集合」（`sync_skills.py:32-34`）。若 name 随语言变，用 `--lang en` 跑一次就会把 zh 那套目录当陈旧产物整体删掉，两套产物无法共存；
4. **稳定标识符**：`/codewiki-<name>` 触发、`skill_match.parse_skill_frontmatter` 解析、AGENTS.md 里的引用都锚定这个名字。

本质区别：`name` 是**标识符**（像函数名，不本地化），`description`/标题/正文才是**内容**（随 `--lang` 中英双态）。用户找技能靠的是 description（这部分是会变的），触发靠稳定的 slug——两者分工不同。

如果你觉得中文用户不好找，可改进的方向是 description 写得更「中文可搜索」，而不是动 name。要改这个定案的话需要走 ADR 修订流程。
user: <teammate-message>
<from>distill-worker-1029</from>
<summary>Message from distill-worker-1029</summary>
<content>
任务「产品维护」补蒸馏完成（Mode C）。

## 结果摘要
- 处理 raw：1 条（conv-我先查一下-CodeBuddy-hooks-官方文档确认-`SessionEnd`-的-`matcher`-正确取值，同，33475 字符 / 123 轮），已归档至 repowiki/conversations/
- 新建草稿笔记：3 条（均为 draft，待确认）
- 去重抑制/合并：0 条 store 冲突裁决——首轮 submit 触发 3 条弱重复候选，逐条核对候选笔记后判定均为「related ≠ same」（不同故障模式/不同知识面），按 Doctrine 全部 store，未做 update/merge/skip
- 落盘任务记忆：0（skip_memories 生效，memories_skipped_reason=channel_exclusive）
- 失败/跳过：0

## 待确认草稿清单（建议在停顿点向用户展示）
1. `repowiki/notes/2026-10-29-ci-变更文件收集步骤对-force-push-脆弱basesha-旧快照致-lint-job-报错用空-commit.md`（pitfall，priority 80）——CI 用 pull_request.base.sha 做 diff range，force-push 后旧快照失效致「Collect changed Python files」步骤报错；恢复路径：空 commit 重新触发 CI
2. `repowiki/notes/2026-10-29-git-reset---soft-后暂存区残留会混入-commitgit-add-只增不减拆-commit-前必须-re.md`（lesson，priority 78）——soft reset 后 git add 只增不减，拆 commit 前必须 restore --staged + show --stat 核对
3. `repowiki/notes/2026-10-29-github-merge-api-响应的-merge-commit-sha-可能为-none打-tag-前应从-pr-a.md`（lesson，priority 72）——merge API 响应的 merge_commit_sha 可能为 None，打 tag 前从 PR API 取真实 merge commit

注：对话中的 MAX_PATH 根因与修复已有确认笔记（2026-10-28，stable/strong），未重复提取。

## skill_hint（只汇报，不执行）
笔记 1 命令密度为 3（阈值 3），系统提示可能值得编译成技能。如需评估：skill_creator(mode="prepare", sources=["notes"])——install 是用户确认动作，待用户指示。
</content>
</teammate-message>
assistant: [tool: send_message · {"type": "shutdown_request", "recipient": "distill-worker-1029", "content": "补蒸馏结果已收到，草稿清单已转呈用户确认。你的任务已完成，请关闭。", "summary": "确认收到结果，请求关闭"…
assistant: 补蒸馏完成，向你汇报结果（压缩子代理还在后台跑，完成后一并汇报）：

## 补蒸馏结果（1 条 raw 已清空）

处理了 1 条积压对话（CodeBuddy hooks SessionEnd matcher 调试，123 轮），产出 **3 条草稿笔记**待你确认：

| # | 笔记 | 类型 | 要点 |
|---|------|------|------|
| 1 | CI 变更文件收集对 force-push 脆弱 | pitfall | `pull_request.base.sha` 在 force-push 后失效，Lint job 报错；恢复：空 commit 重触发 |
| 2 | `git reset --soft` 后暂存区残留混入 commit | lesson | git add 只增不减，拆 commit 前必须 `restore --staged` + `show --stat` 核对 |
| 3 | GitHub merge API 响应的 `merge_commit_sha` 可能为 None | lesson | 打 tag 前应从 PR API 取真实 merge commit |

去重裁决：首轮 submit 触发 3 条弱重复候选，逐条核对后判定均为「related ≠ same」（不同故障模式），全部 store，无合并/跳过。对话中的 MAX_PATH 根因已有 stable 笔记覆盖，未重复提取。

**请确认**：这 3 条草稿是否 `confirm_note` 落盘？可逐条确认或整体确认。

另有一条 skill_hint（只汇报不执行）：笔记 1 命令密度达到阈值 3，可能值得编译成技能——是否评估由你决定。
user: <teammate-message>
<from>distill-worker-1029</from>
<summary>Message from distill-worker-1029</summary>
<content>
{"type":"shutdown_response","request_id":"shutdown-1793265046716","approve":true,"reason":"Auto-acknowledged by team-member runtime","from":"distill-worker-1029","timestamp":"2026-10-29T09:10:46.847Z"}
</content>
</teammate-message>
assistant: distill-worker-1029 已确认关闭。等待你的草稿确认决定，以及压缩子代理的结果。
user: 测过，可以是中文，没问题呀，看看能改吗  @command://grill-me
assistant: [tool: use_skill · grill-me]
assistant: [tool: use_skill · grilling]
assistant: 进入 grilling 模式。先自己核实几个事实，再开始提问。

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\src\skill_match.py]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\cli\utils\ide_config.py]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\prompts.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\prompts.py", "offset": 1690, "limit": 60}]
assistant: -

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\i18n.py]
assistant: [tool: search_file · distill-conversations]
assistant: [tool: search_file · distill*]
assistant: -

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\prompts.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\locales\zh.yaml]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\locales\en.yaml]
assistant: 事实核查完毕，进入 grilling。你实测「中文 name 没问题」动摇的是 ADR-0019 决策 3 的前提（「skill name 必须是 ASCII slug」），但决策 3 还有另外两条腿（目录名即技能名、prune 口径），改法不止一种。第一轮先问清改动的边界：

❓ **Q1** - **改动范围：name 和目录名要不要一起动**：一层拍平布局下现状是「目录名 = frontmatter name = `codewiki-<kebab>`」。你说的「可以是中文」如果只改 frontmatter `name`、目录保持 `codewiki-distill-conversations/` 不动，那么 prune 口径（`sync_skills.py:32-34`，目标目录 `codewiki-*` 全集 == 渲染集合）、AGENTS.md/文档里的路径引用、git 历史全部不受影响，改动面最小。如果目录名也本地化成中文，`--lang en` 跑一次就会把 zh 那套目录当陈旧产物 prune 掉，还得改 prune 逻辑。你想要哪种？

➡️ 推荐：**只改 frontmatter `name`，目录名恒为 `codewiki-<kebab>` 不动**——兼容性风险和改动面都最小，且 prune 天然自洽。

---

❓ **Q2** - **你实测的具体是什么、在哪个宿主**：ADR-0019 当年排除中文 name 的理由之一是「跨宿主兼容性未验证」。本仓支持 codebuddy/qoder/trae 等多个宿主（`ide_config.py:67` 的 `IDEB_SPECS`）。你测的是 CodeBuddy 的 frontmatter `name: 中文` 能被识别和 `/中文` 触发？还是连中文目录名都测了？Qoder/TRAE 侧验过吗？

➡️ 推荐：**先只确认 CodeBuddy 实测细节；其他宿主要么同样实测一轮，要么接受「zh 中文 name 仅在已验证宿主生效」的渐进策略**——不建议拿未验证宿主直接全量上。

---

❓ **Q3** - **zh 的 name 取什么值**：i18n 里现成的中文标题是完整陈述句（如「蒸馏对话提取记忆和经验」，`zh.yaml:203`）。name 直接用这个标题？还是保留 `codewiki-` 前缀拼中文（`codewiki-蒸馏对话`）？注意 name 是用户 `/` 触发要敲的字符串，标题全长达 10+ 字。

➡️ 推荐：**直接用 i18n title 原文，不加前缀**——前缀的命名空间隔离职能已由目录层承担；若担心与用户自有技能撞名，再加前缀也不迟。

---

❓ **Q4** - **en 产物要不要对称处理**：现状 en 的 name 也是 `codewiki-<kebab>`。如果 zh 改成英文标题式 name，en 是保持 slug 不动（不对称，但 en 用户习惯不变），还是也改成英文 title（对称，但 `/codewiki-distill-conversations` 这个触发词就没了）？

➡️ 推荐：**en 保持 `codewiki-<kebab>` 不动**——本次诉求是中文用户体验，en 的 slug 本来就是英文可读的，没必要连带改变已发布行为。

回答这四个问题后，我再问第二轮（ADR 修订口径、`get_prompt(name=...)` 调用块是否保持英文、AGENTS.md/docs 引用同步范围）。
user: <teammate-message>
<from>compact-worker-1029</from>
<summary>Message from compact-worker-1029</summary>
<content>
任务「产品维护」记忆压缩完成。

结果：
- prepare 返回 compaction_needed=true，待压条目 2 条（2026-10-03 的 OCR 复审修正、get_prompt 工作流名缺口修复），summary_max_chars=4096。
- 摘要按 instruction 融合 existing_summary 与两条新条目重写（正文无 ## 标题行）。首次 submit 超 412 字，经三轮删减（4508→4402→4217→最终通过）后落盘。
- submit 成功：compressed=2，kept=20，memories_total=20（压缩前 22 条 → 压缩后 20 条 + 1 份早期记忆摘要）。
- 原文全量追加至 memories-archive/iamwangbao-163-com.md（可回溯），legacy_converged=false（无 legacy memories.md 需并入）。

无异常，无需用户确认。
</content>
</teammate-message>
assistant: [tool: send_message · {"type": "shutdown_request", "recipient": "compact-worker-1029", "content": "压缩结果已收到并转呈用户。你的任务已完成，请关闭。", "summary": "确认收到结果，请求关闭"}]
assistant: 压缩子代理已完成：热层 22 条 → 20 条 + 1 份早期记忆摘要（压缩 2 条，原文全量进 `memories-archive/` 可回溯），无需确认。

两件后台事项均已闭环。现在等你回答 grilling 第一轮的 4 个问题（改动范围/实测宿主/zh name 取值/en 是否对称），以及 3 条蒸馏草稿笔记的确认决定。
user: <teammate-message>
<from>compact-worker-1029</from>
<summary>Message from compact-worker-1029</summary>
<content>
{"type":"shutdown_response","request_id":"shutdown-1793265376704","approve":true,"reason":"Auto-acknowledged by team-member runtime","from":"compact-worker-1029","timestamp":"2026-10-29T09:16:18.212Z"}
</content>
</teammate-message>
assistant: -

[tool: team_delete]
assistant: 两个子代理均已关闭，团队已清理。等你回答 grilling 第一轮的 4 个问题（改动范围/实测宿主/zh name 取值/en 是否对称），以及 3 条蒸馏草稿笔记的确认决定。
user: Q2  codebuddy和trae都可以识别frontmatter的name   所以本次确定把frontmatter的name按语言做国际化
assistant: 收到 Q2 答案：codebuddy 和 trae 实测都能识别中文 frontmatter name，定案「name 按语言国际化」。这同时隐含回答了 Q1（只动 frontmatter name，目录名不动——否则 prune 会互杀）。重新计算 frontier，第二轮：

❓ **Q3** - **zh 的 name 取什么值**：i18n 里现成的中文标题是完整陈述句（如「蒸馏对话提取记忆和经验」，`zh.yaml:203`）。name 是用户 `/` 触发要敲的字符串，三个选项：
- (a) 直接用 i18n title 原文（10+ 字，敲起来长，但零新增翻译）
- (b) 加 `codewiki-` 前缀拼中文（`codewiki-蒸馏对话`，保留命名空间可见性）
- (c) 新增一套短中文名进 locales（如「蒸馏对话」，需要维护 23 条新翻译，zh/en 测试同步）

➡️ 推荐：**(a) 直接用 i18n title 原文**——不新增翻译面，description 本来就是 title 级别的语义，用户复制粘贴或模糊匹配都能触发。

---

❓ **Q4** - **en 的 name 是否对称改**：你说「按语言国际化」，严格对称的话 en 的 name 也应从 `codewiki-distill-conversations` 改成英文 title（"Distill conversations into memories and experience"）。但这会废掉已发布的 `/codewiki-<name>` 触发习惯，且 en slug 本来就可读。

➡️ 推荐：**en 保持 `codewiki-<kebab>` 不变**——本次诉求是中文用户体验；若你要严格对称，en 用 title 也可行，但属于行为变更需在 CHANGELOG 注明。

---

❓ **Q5** - **正文里的两处 name 引用怎么处理**：SKILL.md 正文有两处跟 name 相关：
- `get_prompt(name="distill-conversations", ...)` 调用块——这是 MCP prompt 标识符，**必须保持英文 kebab**（`prompts.py:1692-1695` 只认 registry 名，中文会直接查不到）
- 触发提示「由用户显式调用 /{skill_name} 触发」（`sync_skills.py:97-98`）——这个应该跟随本地化后的 name

➡️ 推荐：**调用块恒为英文 kebab，触发提示跟随本地化 name**——标识符与展示层分离。

---

❓ **Q6** - **静态技能 codewiki-setup 是否同样处理**：它不走 registry 渲染，是随包分发的静态文件（`assets/skills/codewiki-setup/SKILL.<lang>.md`，`sync_skills.py:58-59`）。zh 版 name 也改成中文？还是静态资产保持现状？

➡️ 推荐：**同步改**——它和 registry 产物同目录共存，口径不一致会让用户困惑；改法是直接编辑 `SKILL.zh.md` 的 name 行。

---

❓ **Q7** - **定案落地范围**：ADR-0019 决策 3 需加修订记录（原前提「skill name 必须是 ASCII slug」被实测推翻，但目录名恒定的结论保留）；`sync_skills.py` docstring 同步；测试断言改（现有测试大概率断言 name 为 `codewiki-<name>`）；README/CHANGELOG 是否提及？

➡️ 推荐：**ADR 修订 + docstring + 测试三处必改；CHANGELOG 加一条行为变更说明；README 不动**（README 未展开技能名细节）。

回答后我出最终方案汇总，经你确认再动代码。
user: Q3选B name取 @zh.yaml:86-86  文件的title  其他按推荐
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\locales\zh.yaml]

[tool: search_content · d:\repos\CodeWiki-Plus\tests]
assistant: [tool: search_file · *sync_skill*]

[tool: search_file · *setup*]
assistant: -

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\tests\\test_sync_skills.py"}]
assistant: 定案齐了。最终方案汇总，确认后动代码：

## 改动方案（Q1-Q7 全部落定）

**核心**：frontmatter `name` 按语言国际化——zh 用 `codewiki-<中文标题>`（如 `codewiki-初始化单仓Wiki工作区`），en 保持 `codewiki-<kebab>` 不变；**目录名恒为 `codewiki-<kebab>` 不动**（prune 口径、git 历史、文档引用全部不受影响）。

### 改动清单

1. **`codewiki/cli/commands/sync_skills.py`**
   - `_render_skill`：name 行改为语言感知——zh 时 `codewiki-{title}`，en 时维持 `codewiki-{name}`。title 已是入参，零新增数据源
   - 触发提示 `/{skill_name}`（`manual_hint`/`auto_hint`）跟随本地化 name
   - `get_prompt(name="...")` 调用块**恒为英文 kebab**（MCP 标识符，`prompts.py:1692-1695` 只认 registry 名）
   - docstring 同步（决策 3 修订口径）

2. **静态资产 `codewiki/assets/skills/codewiki-setup/SKILL.zh.md`**：name 行同步改中文

3. **`docs/adr/0019-*.md`**：决策 3 加修订记录（2026-10-30：原前提「skill name 必须 ASCII slug」被 codebuddy/trae 实测推翻；目录名恒定结论保留）

4. **测试 `tests/test_sync_skills.py`**：受影响断言改写——
   - `test_skill_frontmatter_three_lines`（:144 断言 `name: codewiki-init-wiki`）
   - `test_skill_points_to_get_prompt`（:157 断言 `/codewiki-init-wiki`）
   - `test_frontmatter_roundtrip_via_skill_match_parser`（:420 断言 `fm["name"] == dir_name`——zh 下将不再相等，改为断言 zh name == `codewiki-{title}`、en name == dir_name）
   - `test_static_setup_skill_in_render_set`（:75 断言 `name: codewiki-setup`）
   - 新增：zh/en name 语言感知断言、`get_prompt` 调用块恒英文断言

5. **CHANGELOG**：行为变更一条（zh 技能触发词从 `/codewiki-<kebab>` 变为 `/codewiki-<中文标题>`）

6. **本仓产物刷新**：跑 `codewiki sync-skills` 重生成 `.codebuddy/.qoder/.trae` 三处技能文件

### 不改的

- 目录名、prune 逻辑、`_PROMPT_REGISTRY`、locales（title 复用，零新增翻译）
- en 产物行为完全不变

确认后我开始实施。
user: 开始实施
assistant: 开始实施。先读静态资产与 CHANGELOG。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\assets\\skills\\codewiki-setup\\SKILL.zh.md"}]

[tool: search_file · CHANGELOG*]
assistant: [tool: search_file · *.md]
assistant: [tool: search_file · CHANGELOG*]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\README.md]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\README.md]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\tests\\test_setup.py"}]

[tool: search_content · d:\repos\CodeWiki-Plus]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\assets\\skills\\codewiki-setup\\SKILL.en.md"}]
assistant: 事实齐了。注意到仓库没有 CHANGELOG 文件（发版走 git tag），行为变更说明并入 ADR 修订记录。开始改代码。

**1. `sync_skills.py`：name 语言感知**
assistant: **2. 静态资产 `SKILL.zh.md`：name 改中文**
assistant: **3. ADR-0019 决策 3 修订记录**
assistant: **4. 测试改写**
assistant: -
assistant: -
assistant: 跑聚焦测试验证：

[tool: execute_command · cd /d/repos/CodeWiki-Plus && uv run python -m pytest tests/test_sync_skills.py tests/test_setup.py -q -p no:cacheprovider 2>&1 | tail …
assistant: 49 passed / 1 skipped，全绿。跑 lint，然后重生成本仓三处技能文件：

[tool: execute_command · cd d:/repos/CodeWiki-Plus && uv run python -m ruff check codewiki/cli/commands/sync_skills.py tests/test_sync_skills.py && uv run pyth…
assistant: [tool: execute_command · cd d:/repos/CodeWiki-Plus && uv run codewiki sync-skills 2>&1 | tail -8]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.codebuddy\\skills\\codewiki-distill-conversations\\SKILL.md"}]
assistant: 产物验证通过：name 已本地化为 `codewiki-蒸馏对话提取记忆和经验`，`get_prompt(name="distill-conversations")` 调用块保持英文 kebab，触发提示跟随本地化 name。最后跑一次全量相关测试确认无回归：

[tool: execute_command · cd d:/repos/CodeWiki-Plus && uv run python -m pytest tests/test_sync_skills.py tests/test_setup.py tests/test_i18n.py -q -p no:cachepr…
assistant: 实施完成，65 passed / 1 skipped 全绿。按主动沉淀协议补写任务记忆：

[tool: mcp_get_tool_description · {"toolRequests": "[[\"codewiki\", \"add_task_memory\"]]"}]
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "add_task_memory", "arguments": "{\"content\": \"## 技能 name 语言感知改造（2026-10-30，已实施未提交）\\n\\n- **定案…
assistant: -

[tool: write_to_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.codebuddy\\memory\\2026-10-30.md", "content": "# 2026-10-30\n\n## 技能 name 语言感知改造（产品维护任务）\n\n- A…
assistant: 实施完成。汇总：

## 改动清单

| 文件 | 改动 |
|------|------|
| `codewiki/cli/commands/sync_skills.py` | 新增 `_localized_skill_name()`：zh → `codewiki-<中文标题>`，en → `codewiki-<kebab>`；docstring 同步修订口径 |
| `codewiki/assets/skills/codewiki-setup/SKILL.zh.md` | name 改 `codewiki-一键安装或升级CodeWiki并接线当前项目`，触发提示同步 |
| `docs/adr/0019-sync-skills-compile-mcp-prompts.md` | 决策 3 加修订记录（2026-10-30），含行为变更说明 |
| `tests/test_sync_skills.py` | 5 处断言改写 + 2 个新测试（zh/en name 语言感知、get_prompt 恒英文） |
| `.codebuddy/.qoder/.trae` 三处 skills | 已重生成（24 stubs × 3 hosts） |

## 验证

- 聚焦 + 回归：`test_sync_skills` + `test_setup` + `test_i18n` 共 **65 passed / 1 skipped**
- ruff check / format 干净
- 产物抽查：`codewiki-distill-conversations/SKILL.md` name 已是 `codewiki-蒸馏对话提取和经验`，`get_prompt(name="distill-conversations")` 保持英文 kebab

## 效果

zh 用户现在可以用 `/codewiki-蒸馏对话提取记忆和经验` 这样的中文触发词调用技能；en 产物行为完全不变；目录名、prune、git 历史零影响。

改动未提交，需要提交时说一声。另外提醒：qoder 宿主未实测中文 name（当时只验了 codebuddy/trae），如遇问题回退点在 `_localized_skill_name()` 一处。
