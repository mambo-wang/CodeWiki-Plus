---
type: Conversation
title: "conversation 20261031T013622Z"
status: distilled
stale_after: 2027-01-29
generated: { by: codewiki/5.16.6, at: 2026-10-31T01:36:22Z }
captured_at: "2026-10-31T01:36:22Z"
content_hash: "sha256:2712ded2dd70bee85d15d04263e4d223a0ba6b9846808ba938caadda04564247"
friction_score: 25
friction_signals: "correction=0,interrupt=0,repeat=1,user_turns=10"
keep_raw: false
link_to: ""
source_session: "183913c20fab44a9996c660b1278cb6b"
task_id: "产品维护"
turn_count: 34
---

# Conversation Transcript

user: 我在内网电脑使用codewiki的时候，发现一个小问题，就是编译的技能里只有SKILL.md没有相关脚本，看可以优化吗？下面是问题复盘：  背景

编译 linseer-preset-multimodal-asset 技能时，正文直接照搬笔记里的工具名 hf_download.py / zip_assets.py，但这两个脚本是用户本机（G:\models）的本地工具，不在技能包、也不在工作区，导致技能不可移植、触发时找不到脚本。



教训

技能（SKILL.md）正文引用任何脚本/工具时，必须保证该脚本内置在技能包内（如 scripts/ 子目录），或用内联命令/代码替代，绝不能引用外部环境的本地文件路径或脚本名。



正确做法

编译技能前先排查正文里出现的脚本名/文件路径，确认其归属；

需要复用的脚本 → 标准化后放进技能包 scripts/ 目录，正文用相对路径 scripts/xxx.py 引用；

简单的下载/打包操作 → 直接内联标准做法（huggingface_hub 的 snapshot_download / 标准 zipfile 非流式写入），不依赖外部脚本。
assistant: [tool: ask_followup_question · {"questions": "[{\"header\": \"任务关联\", \"multiSelect\": false, \"options\": [{\"description\": \"task_id=发版本\", \"label\": \"发版本…
user: <question>本次会话要关联哪个任务？（列表里没有想要的任务时，可直接在弹框的输入框里输入新任务名后回车）</question>
<answers>
产品维护
</answers>
</question_item>
</questions>
</question_answer>
assistant: [tool: mcp_get_tool_description · {"toolRequests": "[[\"codewiki\", \"set_session_task\"], [\"codewiki\", \"get_task_context\"]]"}]
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "set_session_task", "arguments": "{\"source_session_id\": \"183913c20fab44a9996c660b1278cb6b\", \…
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "get_task_context", "arguments": "{\"task_id\": \"产品维护\"}"}]
assistant: 任务已绑定「产品维护」。检测到压缩 red 档 + 1 条本任务蒸馏积压，先派发两个异步子代理处理，同时开始分析你的问题。

[tool: task · {"subagent_name": "distill-worker", "description": "异步压缩任务记忆", "prompt": "你是压缩执行子代理，负责对 CodeWiki 任务记忆热层执行压缩。每次调用 codewiki MCP 工具都必须显式传 repo_path=…

[tool: task · {"subagent_name": "distill-worker", "description": "异步补蒸馏积压对话", "prompt": "你是补蒸馏子代理，负责清空 CodeWiki 仓库的未蒸馏对话积压。每次调用 codewiki MCP 工具都必须显式传 repo_path…

[tool: search_file · *skill*]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\skill_creator.py"}]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki]

[tool: search_file · *skill*]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\skill-creator需求与设计方案.md"}]
assistant: 问题已定位。这属于给 `skill_creator` 增加新能力（技能包脚本资产支持），按流程先加载头脑风暴技能梳理方案。

[tool: use_skill · brainstorming]
assistant: 两个后台子代理（记忆压缩、补蒸馏）已在跑，不阻塞。先按头脑风暴流程对齐需求。

## 我理解的问题

`skill_creator` 编译出的技能只有 `SKILL.md` 单文件。当正文引用脚本（如 `hf_download.py`）时，这些脚本既不在技能包里也不随 install 带走——在内网/新机器上技能触发后找不到脚本，不可移植。你希望技能包能自包含：脚本要么内置进技能包 `scripts/` 子目录，要么正文直接内联标准做法。

## 现状核实（代码事实）

- submit 只写单文件：`_create_skill_file` / `_update_skill_file` 落 `skills/<name>/SKILL.md`，无任何资产通道（`skill_creator.py:567-650`）
- install 也只复制 SKILL.md：`_mode_install` 生成 `.codebuddy/skills/<name>/SKILL.md`，不搬其他文件（`skill_creator.py:686-774`）
- 写作规范只禁绝对路径和密钥，没有「脚本引用必须自包含」规则（`_SKILL_WRITING_SYSTEM`，`skill_creator.py:129-172`）
- lint 敏感串检查同样只有 absolute_path / secret_key 两类（`skill_creator.py:86-104`）

## 方案方向（初步）

1. **提示层**：写作规范加规则 + lint 加检查（正文引用 `xxx.py` 但技能目录无该文件 → warning），脚本靠作者内联。改动小，但长脚本内联会撞 8KB 正文上限。
2. **资产层**：submit 的 `report.skills[]` 增加 `scripts[]`（文件名+内容），落 `skills/<name>/scripts/`；install 连同 `scripts/` 一起复制到生效区。彻底解决可移植性，但要动 submit/install/lint/漂移哈希四处。
3. **两者结合**：资产通道 + lint 兜底检查。

我倾向方案 3：资产通道是根治，lint 检查防漏网（比如作者忘了把脚本挂进 scripts[]，正文却引用了）。

**关键问题**：脚本内容从哪来？编译技能时，agent 需要把「标准化后的脚本全文」作为 submit 参数传入（脚本可能几 KB，走 MCP 参数没问题），还是你期望工具能从笔记/工作区里自动抓取指定路径的脚本文件？前者简单可控，后者要处理路径归属判断（正是这次翻车的根源）。
user: <question>本次会话要关联哪个任务？（列表里没有想要的任务时，可直接在弹框的输入框里输入新任务名后回车）</question>
<answers>
产品维护
</answers>
</question_item>
</questions>
</question_answer>
<additional_input>
<teammate-message>
<from>compaction-worker</from>
<summary>Message from compaction-worker</summary>
<content>
「产品维护」任务记忆压缩完成：

- prepare：compaction_needed=true，待压条目 1 条（2026-10-05 #b0tu，Qoder CN 适配 + get_prompt 工作流通道已提交 develop 的进展记录），existing_summary 非空（已并入新摘要）。
- submit：成功落盘。压缩 1 条，保留最近 20 条，memories_total=20。原文已追加至 memories-archive/iamwangbao-163-com.md（可回溯）。
- 新摘要覆盖：竞品调研结论、Prompt 正文原则、Windows 闪窗修复、ingest_source 格式机制、任务管理接线修复、Qoder CN 适配、user_id 漂移修复、OCR 复审修正、get_prompt 工作流通道修复、2026-10-05 提交记录、蒸馏压缩闭环、五项未决事项。
- 过程备注：摘要初稿 4251 字符超 4096 上限，按报错差额三轮删减后 4096 内提交成功；正文未含任何 `##`/`###` 标题行，无标题重复问题。
</content>
</teammate-message>
</additional_input>
assistant: 任务关联已完成（本会话开头已绑定「产品维护」，无需重复弹框）。

**后台进展同步**：记忆压缩完成——「产品维护」热层压缩 1 条（2026-10-05 #b0tu），保留最近 20 条，memories_total=20，原文已归档可回溯。补蒸馏子代理仍在后台处理积压，完成后我会展示待确认草稿。

回到正题——上一轮的问题还等你拍板：**脚本内容从哪来？**

1. **agent 显式传入**：submit 时把标准化后的脚本全文放进 `scripts[]` 参数（简单可控，我推荐这个）
2. **工具自动抓取**：submit 传工作区路径，工具去读该文件（要处理路径归属判断，正是这次翻车的根源）

你选哪个方向？或者对整体方案（资产通道 + lint 兜底）有其他想法也可以直接说。
user: <question>本次会话要关联哪个任务？（列表里没有想要的任务时，可直接在弹框的输入框里输入新任务名后回车）</question>
<answers>
产品维护
</answers>
</question_item>
</questions>
</question_answer>
<additional_input>
<teammate-message>
<from>distill-worker</from>
<summary>Message from distill-worker</summary>
<content>
补蒸馏完成汇报（Mode C，repo_path=d:\repos\CodeWiki-Plus）：

## 处理统计
- 处理对话：3 条（任务「产品维护」1 条 + 未关联任务 2 条），全部 submit 成功
- 提取笔记：6 条 → 落盘 5 条（store 4 + merge 1），skip 1 条
- memories_written：0（通道互斥，skip_memories 生效，符合预期）
- 任务「日常维护」1 条积压按指示跳过，未触碰

## 各对话结果
1. **conv-codewiki-setup命令...skill为什么没有根据语言生成...**（产品维护）：3 条笔记
   - decision「技能 frontmatter name 按语言国际化而目录名恒为 codewiki-kebab」→ **merge** 进既有 ADR-0019 决策笔记（notes/2026-10-20-宿主可见入口全量改为技能薄壳sync-skills-编译-mcp-提示词为-skillmdadr-0019.md，追加「修订记录（2026-10-30）」章节）
   - pitfall「sync-skills 的 prune 口径决定技能目录名不能本地化」→ **skip**（核心论据已含在 merge 内容里，单独存会碎片化）
   - pitfall「SKILL.md 正文的 get_prompt(name=...) 调用块必须恒为英文 kebab」→ **store**，落盘 notes/2026-10-30-skillmd-正文的-get-promptname-调用块必须恒为英文-kebab.md
2. **conv-【Mattpocock-Skills 全流程实战】**（未关联）：1 条 procedure「B 站视频内容获取路径：公开 API 拿元数据/章节，无字幕时以简介+源码核对降级」→ store，落盘 notes/2026-10-30-b-站视频内容获取路径公开-api-拿元数据章节无字幕时以简介源码核对降级.md（弱重复候选分数极低且主题无关，判定误报直接 store）
3. **conv-system-reminder-The-user-selected...**（未关联，Better Harness 文章补充超长会话，154 万字符）：2 条笔记。会话中的「管道尾端吞退出码」「repo_path 缺省落错目录」「smoke_test 破坏性写」等教训经核对已在库（2026-10-14/2026-10-21 笔记 + AGENTS.md），未重复提取；新提取：
   - procedure「公众号手机端可读信息图管线：640 画布反推字号 + SVG→PNG(msedge 3x) + 351px 栏宽验证」→ store
   - pitfall「uv sync --frozen 会剪掉手工 uv sync pip install 的包」→ store
   - 技术备注：该条内联 submit 因载荷过大失败（先报 stateless/llm 错误，重试报 JSON 无效），改走 distilled_file 文件侧通道成功，暂存文件已被工具自动清理

## 待确认草稿清单（建议向用户展示）
1. notes/2026-10-30-skillmd-正文的-get-promptname-调用块必须恒为英文-kebab.md（pitfall）
2. notes/2026-10-30-b-站视频内容获取路径公开-api-拿元数据章节无字幕时以简介源码核对降级.md（procedure）
3. notes/2026-10-30-公众号手机端可读信息图管线640-画布反推字号-svgpngmsedge-3x-351px-栏宽验证.md（procedure）
4. notes/2026-10-30-uv-sync---frozen-会剪掉手工-uv-pip-install-的包.md（pitfall）
5. notes/2026-10-20-宿主可见入口全量改为技能薄壳sync-skills-编译-mcp-提示词为-skillmdadr-0019.md 的修订追加（decision 修订，merge 已落盘）

## skill_hint（只汇报，不执行）
submit 返回 skill_hint：笔记「公众号手机端可读信息图管线」类型为 procedure，读起来像可执行行为指令，可能值得编译成技能。原文提示：如需评估可走 skill_creator(mode="prepare", sources=["notes"])，需用户确认后执行。

## 异常记录
- 最后一次 submit 响应中出现一条 conv-现在初始化或者执行codewiki-setup...（日常维护）的 missing_result 条目，系该工具对未处理对话的悬空状态回显，非本次处理产物；该对话按指示属于「日常维护」范围，已跳过。
</content>
</teammate-message>
</additional_input>
assistant: [tool: send_message · {"type": "shutdown_request", "recipient": "compaction-worker", "content": "压缩任务已完成，感谢。请关闭。"}]

[tool: send_message · {"type": "shutdown_request", "recipient": "distill-worker", "content": "补蒸馏任务已完成，感谢。请关闭。"}]
assistant: 两个后台子代理都已完成，先同步结果，再等你对方案问题的拍板。

## 后台任务结果

**记忆压缩**：「产品维护」热层压缩 1 条，保留 20 条，原文已归档。

**补蒸馏**（3 条积压对话 → 5 条落盘，均为草稿待确认）：

| # | 笔记 | 类型 | 来源 |
|---|---|---|---|
| 1 | `notes/2026-10-30-skillmd-正文的-get-promptname-调用块必须恒为英文-kebab.md` | pitfall | 产品维护 |
| 2 | `notes/2026-10-20-宿主可见入口全量改为技能薄壳sync-skills-编译-mcp-提示词为-skillmdadr-0019.md` 修订追加（merge 已落盘） | decision 修订 | 产品维护 |
| 3 | `notes/2026-10-30-b-站视频内容获取路径公开-api-拿元数据章节无字幕时以简介源码核对降级.md` | procedure | 未关联 |
| 4 | `notes/2026-10-30-公众号手机端可读信息图管线640-画布反推字号-svgpngmsedge-3x-351px-栏宽验证.md` | procedure | 未关联 |
| 5 | `notes/2026-10-30-uv-sync---frozen-会剪掉手工-uv-pip-install-的包.md` | pitfall | 未关联 |

另有 1 条 skip（sync-skills prune 口径，论据已含在 merge 内容里）。

**待你确认**：以上 5 条草稿是否 `confirm_note` 转正？可全部确认或指出要 reject 的。

另外蒸馏器提示：笔记 4（公众号信息图管线）像可执行行为指令，可能值得编译成技能——这个等本次技能资产通道做完后再评估，正好当测试素材。

## 回到主线问题

上一轮的方案问题还等你拍板——**脚本内容从哪来？**

1. **agent 显式传入**（推荐）：submit 时把标准化后的脚本全文放进 `scripts[]` 参数，工具落盘到 `skills/<name>/scripts/`。简单可控，agent 在编译时已读过脚本内容。
2. **工具自动抓取**：submit 传工作区路径，工具去读文件。要处理路径归属判断（正是这次翻车的根源），复杂且易错。

整体方案我倾向：**资产通道（方案 2 的目录结构）+ lint 兜底检查**——submit 支持 `scripts[]`，install 连同 `scripts/` 一起复制到生效区，lint 新增「正文引用 `xxx.py` 但技能目录无此文件」的 warning。

你确认方向后我写设计文档。
user: <question>本次会话要关联哪个任务？（列表里没有想要的任务时，可直接在弹框的输入框里输入新任务名后回车）</question>
<answers>
产品维护
</answers>
</question_item>
</questions>
</question_answer>
<additional_input>
<teammate-message>
<from>distill-worker</from>
<summary>Message from distill-worker</summary>
<content>
{"type":"shutdown_response","request_id":"shutdown-1793352997623","approve":true,"reason":"Auto-acknowledged by team-member runtime","from":"distill-worker","timestamp":"2026-10-30T09:36:38.607Z"}
</content>
</teammate-message>

<teammate-message>
<from>compaction-worker</from>
<summary>Message from compaction-worker</summary>
<content>
{"type":"shutdown_response","request_id":"shutdown-1793352996820","approve":true,"reason":"Auto-acknowledged by team-member runtime","from":"compaction-worker","timestamp":"2026-10-30T09:36:38.630Z"}
</content>
</teammate-message>
</additional_input>
assistant: -

[tool: team_delete]
assistant: 两个子代理已关闭，团队已清理。

现在等你对主线问题的拍板：

1. **5 条蒸馏草稿笔记**是否确认转正？（可全部确认或指出要 reject 的）
2. **技能脚本资产通道**的方案方向：脚本内容由 agent 显式传入 `scripts[]`（我推荐），还是工具从工作区路径自动抓取？

确认后我写设计文档。
user: @command://grill-me
assistant: [tool: use_skill · grill-me]
assistant: -

[tool: use_skill · grilling]
assistant: 进入 grill 模式。当前设计树根节点是「技能包自包含」，我把第一轮边界问题全部铺开，每题带推荐答案。

---

❓ **Q1** - **脚本内容来源**：submit 时脚本全文从哪来？
- (a) agent 显式传入：`scripts[]` = [{filename, content}]，agent 编译时已读过脚本、负责标准化后全文传入
- (b) 工具自动抓取：submit 传工作区路径，工具读文件——需要处理路径归属判断（正是 linseer 翻车的根源：`G:\models\hf_download.py` 在工作区外）

➡️ 推荐 **(a)**。显式优于布局推导（Doctrine），agent 在编译时本来就要读素材，顺手全文传入最可控；(b) 要引入「路径是否在 output_dir 内」的判断逻辑，且抓来的脚本未经标准化，把这次翻车的根源又请回来。

---

❓ **Q2** - **资产范围**：MVP 只支持可执行脚本，还是通用资产目录？
- (a) 只做 `scripts/`（.py/.sh/.ps1 等可执行文件）
- (b) 通用 `assets/`（脚本 + 模板文件 + 配置样例等）

➡️ 推荐 **(a)**。本次翻车场景就是脚本；通用资产是臆测需求（Doctrine「成本可见性优先于新造能力」），等真有模板类需求再扩。

---

❓ **Q3** - **漂移哈希是否纳入脚本内容**：`installed_hash` 目前只算 `name + description + body`（`skill_creator.py:667-675`）。脚本修订后，生效区旧脚本要不要触发 drift warning？
- (a) 纳入：哈希覆盖 scripts/ 全部文件内容，脚本变了 lint 提示 reinstall
- (b) 不纳入：脚本漂移不检测，MVP 从简

➡️ 推荐 **(a)**。不纳入的话，脚本修了 bug 而生效区还是旧版，用户毫无感知——这比正文漂移更危险（脚本是真要执行的）。实现成本低（排序后逐文件哈希拼接）。

---

❓ **Q4** - **lint 检查强度**：正文引用 `xxx.py` 但技能目录 `scripts/` 无此文件，报什么级别？
- (a) warning（lint 提示，不阻塞 submit）
- (b) error（submit 直接拒收）

➡️ 推荐 **(a) warning**。submit 时校验「正文引用的脚本必须在 scripts[] 里」作为 error（确定性规则，收口在提交时）；lint 只兜底查历史存量和引用写法漂移（如正文写 `scripts/xxx.py` 但文件名对不上）。理由：submit 是唯一写入口，error 在这里最有效；lint 对已落盘内容只提示不强制，与既有 possibly_stale 同级。

---

❓ **Q5** - **脚本预算**：单脚本大小上限、每技能脚本数量上限怎么定？
- (a) 单脚本 ≤ 32KB、每技能 ≤ 5 个
- (b) 不设限，靠 8KB 正文上限间接约束
- (c) 其他数值

➡️ 推荐 **(a)**。不设限的话一个技能能塞进几 MB 脚本，install 复制、git 仓库、MCP 参数载荷都会被撑爆；32KB 对标准化工具脚本足够宽裕（本次翻车的下载/打包脚本典型在 2-5KB）。

---

❓ **Q6** - **敏感串扫描覆盖面**：`_sensitive_scan` 目前只扫 `description + body`（`skill_creator.py:526`）。脚本内容要不要同样过绝对路径/密钥扫描？
- (a) 要，脚本内容同样扫描，命中拒收
- (b) 不要，脚本是要真执行的，路径写死难免

➡️ 推荐 **(a)**。脚本恰恰是最容易藏密钥和本机绝对路径的地方（`G:\models` 就是活例）；命中绝对路径应拒收并提示改用参数/环境变量传入——可执行脚本写死绝对路径本身就是反模式。

---

另外两个悬而未决的事项一并处理：**5 条蒸馏草稿笔记**是否确认转正？这个和 grill 无关，你一句话即可。
user: Q5 B  其他按推荐，笔记转正
assistant: 收到：Q1-Q4、Q6 按推荐，Q5 选 B（不设脚本大小/数量限制，靠 8KB 正文上限间接约束），5 条笔记转正。先执行笔记确认，再继续 grill 下一轮。

[tool: mcp_get_tool_description · {"toolRequests": "[[\"codewiki\", \"confirm_note\"], [\"codewiki\", \"add_task_memory\"]]"}]
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "confirm_note", "arguments": "{\"note_file\": \"2026-10-30-skillmd-正文的-get-promptname-调用块必须恒为英文-k…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "confirm_note", "arguments": "{\"note_file\": \"2026-10-30-b-站视频内容获取路径公开-api-拿元数据章节无字幕时以简介源码核对降级.…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "confirm_note", "arguments": "{\"note_file\": \"2026-10-30-公众号手机端可读信息图管线640-画布反推字号-svgpngmsedge-3…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "confirm_note", "arguments": "{\"note_file\": \"2026-10-30-uv-sync---frozen-会剪掉手工-uv-pip-install-…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "confirm_note", "arguments": "{\"note_file\": \"2026-10-20-宿主可见入口全量改为技能薄壳sync-skills-编译-mcp-提示词为-…
assistant: 5 条笔记已全部转正（stable）。继续 grill 第二轮——基于已定决策（显式传入、只做 `scripts/`、哈希纳入、submit error + lint warning、不设限、脚本过敏感扫描），新的边界问题：

---

❓ **Q7** - **updated 时 scripts[] 的合并语义**：`action=updated` 再提交时，`scripts[]` 是全量替换还是增量合并？
- (a) 全量替换：本次 submit 的 scripts[] 就是该技能脚本的完整真相，没传的旧脚本被删除
- (b) 增量合并：像 `source_refs` 那样只增不减（`skill_creator.py:619-623`）

➡️ 推荐 **(a) 全量替换**。source_refs 是溯源指针、只增合理；脚本是可执行内容，bug 修复后旧版必须消失，增量合并会让废弃脚本永远清不掉，且与「漂移哈希覆盖全部脚本」的语义一致。

---

❓ **Q8** - **install/retire 的目录级处理**：当前 install 只写 SKILL.md、retire 只删 SKILL.md（`effect_file.unlink()`，`skill_creator.py:816-826`）。加了 scripts/ 后：
- (a) install 复制整个 `scripts/` 到生效区；retire 删除生效区整个技能目录（含残留 scripts/）
- (b) install 复制 scripts/；retire 维持只删 SKILL.md（scripts/ 留在生效区）

➡️ 推荐 **(a)**。retire 后生效区残留脚本目录 = IDE 还能扫到死资产；(b) 是明确的垃圾泄漏。顺带修掉现状缺陷：即便没有 scripts/，retire 也应删整个 `<name>/` 目录而非单文件。

---

❓ **Q9** - **正文引用脚本的规范写法**：lint/submit 校验按什么 pattern 匹配「正文引用了脚本」？
- (a) 只认规范写法 `scripts/xxx.py`，裸文件名 `xxx.py` 不校验（漏网靠人眼）
- (b) 两种都认：`scripts/xxx.py` 和裸 `xxx.py`（含 .sh/.ps1）都提取，命中即要求 scripts[] 有对应文件

➡️ 推荐 **(b)**。这次翻车的正文恰恰是裸写 `hf_download.py`——只认规范写法等于对事故形态免疫失效；(b) 的误报面可控（正文提到 `setup.py`、`conftest.py` 这类通用文件名时可能误报，但 submit error 信息里给出具体文件名，作者一眼能判断是改引用还是补脚本）。

---

❓ **Q10** - **MCP 载荷风险预案**：Q5 选了不设限，但内联大脚本可能撞 MCP 参数上限（蒸馏 submit 就撞过，被迫走 `distilled_file` 文件侧通道）。MVP 要不要预留文件侧通道？
- (a) 不做，撞了再加（YAGNI）
- (b) 同步做 `scripts_file` 侧通道

➡️ 推荐 **(a)**。标准化工具脚本典型 2-5KB，离载荷上限很远；真撞上限说明脚本本身该瘦身或拆分，报错信息正好逼作者面对。侧通道是双倍实现面，等第一个真实案例再立项。
user: 按推荐
assistant: 第三轮——实现层的边界问题，这轮过后设计树应该就清了：

---

❓ **Q11** - **scripts[] 文件名安全规则**：filename 允许什么形态？
- (a) 扁平目录 + 安全字符集：文件名不得含路径分隔符、`..`、空白；MVP 不支持 `scripts/sub/dir/x.py` 子目录
- (b) 允许相对子路径，工具负责拼接与逃逸校验

➡️ 推荐 **(a)**。工具脚本扁平放一层足够；子目录是臃测需求，且每多一层路径拼接就多一份逃逸校验面。校验复用既有思路：先拒原始串再规范化（`skill_creator.py:506-513` 的教训）。

---

❓ **Q12** - **引用匹配的扩展名白名单**：Q9 认两种写法，但「裸文件名」匹配总得圈定哪些扩展名算脚本引用，否则正文里任何 `xxx.md`、`xxx.yaml` 都会被当成引用。建议白名单：`.py` `.sh` `.ps1` `.js` `.ts` `.rb` `.pl`。够不够，要不要增删？

➡️ 推荐就用这 7 个，宁缺勿滥——漏掉的扩展名顶多少一次校验，多收的会放大误报。

---

❓ **Q13** - **裸文件名误报的严重级拆分**：Q4 定了「引用无对应脚本 = submit error」，但配合 Q9(b) 的裸名匹配，正文里提一句「对 `setup.py` 跑 pytest」就会被 error 卡住，逼作者要么改写要么真塞个 setup.py 进去——摩擦太大。拆分：
- (a) `scripts/xxx.py` 规范写法 → submit error（作者明确意图引用技能资产，缺文件就是缺陷）
- (b) 裸 `xxx.py` → lint warning（可能是泛指通用文件名，提示但不阻塞）

➡️ 推荐 **(a)+(b) 拆分**。规范写法是强承诺、裸名是弱信号，严重级跟着信号强度走；这也让 Q9(b) 的误报面从「阻塞」降级为「提示」，摩擦可接受。

---

❓ **Q14** - **孤儿脚本检查**：反向情况——`scripts/` 里有文件但正文从没引用过（死资产，会被 install 原样搬进生效区）。lint 要不要报？
- (a) 报 warning（`unreferenced_script`）
- (b) 不查

➡️ 推荐 **(a)**。死脚本进生效区 = IDE 扫到永远不会被用的可执行文件，和 retire 残留是同一类垃圾；lint 提示成本极低。

---

❓ **Q15** - **install 的脚本替换语义**：reinstall 时生效区 `scripts/` 里可能有上一版的旧脚本（Q7 定了草稿区全量替换，但生效区是复制目标）。install 要不要先清空生效区 scripts/ 再复制？
- (a) 清空再复制（镜像 Q7 语义，草稿区是唯一真相）
- (b) 只覆盖同名文件（旧的多余脚本残留）

➡️ 推荐 **(a)**。草稿区全量替换 + 生效区只覆盖 = 两区脚本集合悄悄分叉，drift 哈希还测不出来（哈希只算草稿区）；清空再复制让 install 保持幂等且两区一致。
user: 按推荐
assistant: Q11-Q15 全部按推荐定案。设计树的边界问题已全部走完——剩下的都是实现细节（写作规范文本、registry schema 字段、测试用例），不构成需要你拍板的分叉。

## 共识汇总（请确认）

**目标**：`skill_creator` 编译的技能包自包含——正文引用的脚本内置在技能包 `scripts/` 目录，install 随包带走，杜绝 linseer 式「引用外部本机脚本」的不可移植缺陷。

| # | 决策 |
|---|---|
| Q1 | 脚本内容由 agent 显式传入 `scripts[]`（filename + content），不做工作区路径抓取 |
| Q2 | MVP 只做 `scripts/` 可执行脚本，不做通用 assets |
| Q3 | 漂移哈希覆盖 scripts/ 全部文件内容，脚本修订触发 drift warning |
| Q4/Q13 | 严重级拆分：`scripts/xxx.py` 规范写法缺文件 = submit **error**；裸 `xxx.py` 缺文件 = lint **warning** |
| Q5 | 不设脚本大小/数量限制 |
| Q6 | 脚本内容过敏感串扫描（绝对路径/密钥），命中拒收 |
| Q7 | updated 时 scripts[] 全量替换（区别于 source_refs 只增不减） |
| Q8 | install 复制整个 scripts/；retire 删除生效区整个技能目录（顺带修掉现状只删单文件的残留缺陷） |
| Q9/Q12 | 引用匹配认规范写法 + 裸文件名，扩展名白名单 `.py .sh .ps1 .js .ts .rb .pl` |
| Q10 | 不做文件侧通道，撞 MCP 载荷上限再说 |
| Q11 | filename 扁平安全字符集，不支持子目录 |
| Q14 | lint 报孤儿脚本 warning（scripts/ 有文件但正文未引用） |
| Q15 | install 先清空生效区 scripts/ 再复制，保持两区一致 |

**改动面**：`skill_creator.py`（submit 校验+落盘、install/retire 目录级处理、哈希扩展）、`wiki_lint.py`（两条新检查）、`registry.py` schema、`prompts.py` 写作规范、测试、设计文档。

确认无误我就写设计文档（放 `docs/`，沿用本仓设计方案文档惯例），文档过目后再进实施计划。
user: @command://to-spec
assistant: [tool: use_skill · to-spec]
