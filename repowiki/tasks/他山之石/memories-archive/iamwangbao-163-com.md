### 2026-09-04 12:12

完成 caveman（JuliusBrussee/caveman）仓库的技能生效机制研究：结论为多宿主分发提示词注入系统——SKILL.md 单事实源经三条链路注入（Claude Code Plugin hooks / CLI+Proxy 的 Native Pack / 通用 skills 目录）；核心机制是 SessionStart hook 的 stdout 作为隐藏系统上下文注入，compact/resume 触发重注入防压缩漂移。

### 2026-09-04 12:12

研究用的 clone 留在 d:/repos/CodeWiki-CN/.caveman-tmp/；对话收尾时向用户提出两个待办选项（整理成 repowiki comparison/query 笔记 or 清理临时目录），尚未收到决定——下一步需确认是否沉淀对比笔记及临时目录去留。

### 2026-09-04 12:23

caveman 研究收尾决定（2026-09-04）：1) 蒸馏草稿①「caveman 技能生效机制」用户拒绝，已 reject_note 标记 deprecated；2) 草稿②「Agent hook 注入的工程化防御与防漂移可复用模式」暂不处理，保留 draft 待定；3) .caveman-tmp/ clone 目录已按用户选择删除清理，无遗留待办。

### 2026-09-04 14:00

「他山之石」caveman 技能生效机制研究已完成（clone 临时目录 d:\repos\CodeWiki-CN\.caveman-tmp\），2 条 architecture 笔记已由用户确认落盘（stable）：2026-09-04-caveman-技能生效机制skillmd-单事实源经三条加载链路注入各-agent-上下文、2026-09-04-agent-hook-注入的工程化防御与防漂移可复用模式caveman-提炼。

### 2026-09-04 14:00

用户询问 CodeBuddy 使用方式后拍板：把 caveman 当普通 Skill「全量」安装到 ~/.codebuddy/skills/（复制 skills/ 下全部纯规则技能，含 caveman-commit/review/help）。安装动作在会话末尾仍在执行（PowerShell 查找 clone 目录），下一步：确认安装完成、新开会话验证 /caveman 触发与退出词，并清理 .caveman-tmp。

### 2026-09-04 14:00

主会话发现 raw/ 下另有 14 条「未关联任务」pending raw（各带 .lck 空锁，系某次未带 task_id 的 submit 误批处理所致，均未落盘副作用），建议由主 Agent 统一安排归属后再蒸馏；本 worker 未触碰。

### 2026-09-05 19:20

ponytail 技能生效机制研究完成：单份 SKILL.md 规则靠三层加载档位生效（T1 指令层=AGENTS.md 等常驻、T2 技能层=SKILL.md 渐进式披露、T3 hooks 层=仅 Claude Code/Codex 消费 claude-codex-hooks.json）；本机 CodeBuddy 为 T2，无自动激活/跨会话档位记忆，默认永远 full。已提炼 2 条 architecture 草稿（机制/工程手法）待确认。

### 2026-09-05 19:20

grill 拷问「ponytail/caveman 融合 CodeWiki MCP」第一轮 Q1–Q4 用户已答复并确认方向：Q1=b（产品能力：给 CodeWiki 增加代码精简+AI 回复精简）、Q2=按推荐三层分离（通用注入框架+规则包可换）、Q3=C（风格注入不落盘，自动注入可主张不违反 Doctrine 确认闸门）、Q4=C（先在 AGENTS.md/.codebuddy/skills 私有通道验证闭环再产品化）。

### 2026-09-05 19:20

下一步待办：hook-probe 探索代理核实 CodeWiki 现有 hook/注入设施事实（_ide_hook.py 采集方向 vs 注入方向需新增反向通道；CodeBuddy 是否支持 stdout 隐藏注入）返回后开第二轮拷问；融合方案尚未落地实现。

### 2026-09-05 23:20

2026-09-05：wikiskill（arXiv:2608.27454 开源实现）+ 论文解读调研完成，产出 comparison 页「自动生成SKILL可行性-wikiskill闭环-vs-CodeWiki编译复用」（wiki/comparisons/）。定档结论：能实现，推荐方案 C 半闭环（MVP=单向编译器 B：confirmed notes/scenarios → SKILL.md draft → 确认闸门 → .codebuddy/skills/）；不建自动评分门控（CodeWiki 无 held-out 基准）；素材源=notes/scenarios；生成走 Mode C；先仓库内闭环再家族分发。grill Q1-Q4 用户均按推荐处理。下一步待用户拍板：是否进入 skill-creator 设计/实现。

### 2026-09-05 23:39

2026-09-05（续）：grill 第二轮 Q6-Q9 用户仍全按推荐，skill-creator 设计定档并落 wiki/queries/skill-creator设计方案.md。定档：①产物粒度=scenario 直译为主 + 未吸收的高价值 pitfall/lesson/decision 单条补充；②选材=prepare 列候选 + 显式 topic/sources 指定，禁止全自动触发（Doctrine 显式触发）；③落盘=两区制，草稿 repowiki/skills/ 不生效 → 确认后 install 到 .codebuddy/skills/ 生效（单区 draft 标记方案否决：草稿期技能已被 IDE 触发，闸门形同虚设）；④更新=整份重写 + metadata.revisions 变更记录段（不做 unified diff）；⑤工具形态 skill_creator 四 mode：prepare/submit/install/retire，容量硬顶 12，批次最多新建 1 份。分工：consolidate_notes 产知识层 scenario，skill_creator 产行为层 SKILL，单向下游。未决：Q10 回流验证判定、Q11 lint 规则与容量取值。

### 2026-09-07 09:42

humanizer v2.11.2（AI 文本去 AI 味技能，基于 Wikipedia Signs of AI writing，5 大类 35 种 AI 写作模式）已按既有模式安装到用户级 C:\Users\Administrator\.codebuddy\skills\humanizer\（纯 SKILL.md + README，无 hooks/symlink 依赖，与 caveman 安装决策一致）；.humanizer-tmp 临时 clone 已删除。

### 2026-09-07 09:42

用户裁决（2026-09-05）：ponytail 机制草稿已 reject_note（status=deprecated）；ponytail/caveman 融合 decision 草稿经 get_task_context 核实实际未落盘（蒸馏 subagent 自报不可信，related_notes 复核为凭）无需 reject；humanizer 安装过程明确不沉淀笔记。

### 2026-09-07 09:42

遗留待办：2026-09-04 旧 draft「在 CodeBuddy 使用跨 Agent 技能：纯 SKILL.md 直接装 ~/.codebuddy/skills/（hooks 需 CLI/插件市场）」一直保留待定未裁决，等待用户确认生效 / reject / 继续保留。

### 2026-09-07 10:53

修复 _ide_hook.py 两处问题：stdin BOM 容错（utf-8-sig + lstrip，对齐 wrapper capture_session_end.py）与诊断输出定向 stderr（无载荷/disabled/envelope 诊断/无 turns 四处 print，stdout 只留 hookSpecificOutput 与捕获结果），补 2 个回归测试，54 测试全绿，已提交推送。

### 2026-09-07 10:53

用户评审「他山之石」补蒸馏的 4 条草稿：②output_dir 纯函数 ③skill-creator 定档 ④disposition 三值机制 confirm 转 stable；①跨仓库 output_dir 劫持 pitfall 被用户拒绝（deprecated）。

### 2026-09-07 10:53

遗留：IDE hook 修复待用户验收；CodeBuddy 对 UserPromptSubmit 是否喂 stdin、是否消费 stdout hookSpecificOutput 未真机验证；settings.json 的 UserPromptSubmit 段在无 draft 技能期间空转，可考虑暂时删除。

### 2026-09-10 20:32

### 2026-09-10 21:41

### 2026-09-10 21:42

2026-09-10 完成 teamai-cli 增量调研（基线 v0.20.0 → HEAD v0.23.1，新增 250 commit、3 篇设计文档），成果存档 `docs/teamai-cli-增量调研与借鉴分析-2026-09.md`（§6 为处置表）。

### 2026-09-10 21:42

8 个借鉴候选最终 0 采纳：#374/#375/#304/#368/#458/#380 直接 excluded，#378 降级为「frontmatter 自查 checklist」不立项，#336 经探测脚本实测（raw 8 条、含 tool-error 1 条、漏检率 0% < 20% 阈值）后也 excluded——本轮产出是证伪清单而非功能清单。

### 2026-09-10 21:42

#336 的 excluded 带前置条件：现有 raw 样本仅 8 条（蒸馏后删除导致），0% 是 n=1 的结果，不能当已证否；若要真判定需先开启 `keep_raw` 积累 raw 或改用 `repowiki/tasks/` 更大样本。

### 2026-09-10 21:42

#374 excluded 依赖一个用户假设：团队没有 `git worktree` 并行开发习惯。若该假设不成立（存在同仓多检出、知识需跨检出共享），#374 要从 excluded 退回探测。

### 2026-09-10 21:42

下一个待调研项目定为 claude-mem（「使用信号闭环」的另一条实现路线，可与已 excluded 的 #336 直接对照）；借鉴项目统一克隆到 `D:\repos`，目前仅 teamai-cli 到位，剩余约 20 个待补（上次批量克隆命令被取消）。

### 2026-09-11 07:04

### 2026-09-11 07:07

### 2026-09-11 07:23

### 2026-09-11 08:52

整体增量调研报告已落盘 docs/借鉴项目整体增量调研报告-2026-09.md：11 个项目全覆盖（codebase-memory-mcp 1182 / semantica 682 / WeKnora 588 / OpenViking 268 / llm_wiki 183 / claude-mem 36 / openwiki 34 / RepoWiki 23 / MindForge·wikiskill·AIO 无新增），44 候选 → 0 采纳 / 15 deferred / 29 excluded。

### 2026-09-11 08:52

分项目细节：docs/claude-mem-增量调研与借鉴分析-2026-09.md（f92996e/v13.23.1 → d095021d/v13.24.1，36 commit，7 候选 → 0 采纳 / 2 deferred / 5 excluded；核心是对方能力依托 OpenRouter 计费归因 + 插件市场分发，本仓无此前提）。

### 2026-09-11 08:52

三条方法论结论：① 一半候选本仓早有（最典型是 injection_budget.py:1 的 docstring 就写着借鉴自 OpenViking auto-recall）；② 他仓往服务端/队列/多租户走，本仓是本地 markdown + git + 同步 MCP 的主动不同取向，此类不是缺口；③ 主线是「成本/预算从软约束变硬约束」，本仓空档在扫描侧预算与 deprecated 笔记是否被新 ingest 复活。

### 2026-09-11 08:52

15 项 deferred 分三类：留档照抄 9（输入过滤无配置即恒等+编译失败不抛、增量基线失效兜底+单源失败仍写 state、去重 Jaccard 预筛、无损分页只在 end<allowed_count 才发 cursor 等）、转多仓工作区 1（workspace manifest 审批键）、自查项 3（wikilink 代码围栏切分 / ADR 是否整文件重写 / deprecated 是否被复活）——3 个自查项等用户裁决是否现在跑。

### 2026-09-11 08:52

口径修正（重要）：[tool-error] 只由 tool_digest 产生，仅 _ide_hook.py:273 与 capture_conversation.py:222 两个调用点，session-end 补采集不经过它 → 之前「8 条 raw 仅 1 条含 tool-error、漏检率 0%」测的是通道覆盖面而非漏检率，先定覆盖面再谈样本量。

### 2026-09-11 08:52

待办：3 条蒸馏草稿待用户 confirm（repowiki 版本化资产架构事实 / 小样本不能当证否 / 增量调研 SOP），第 2 条建议补入「通道覆盖面」这一层；本地 develop 领先 origin 7 个提交未推送。

### 2026-09-11 08:52

整体增量调研报告已落盘 docs/借鉴项目整体增量调研报告-2026-09.md：11 个项目全覆盖（codebase-memory-mcp 1182 / semantica 682 / WeKnora 588 / OpenViking 268 / llm_wiki 183 / claude-mem 36 / openwiki 34 / RepoWiki 23 / MindForge·wikiskill·AIO 无新增），44 候选 → 0 采纳 / 15 deferred / 29 excluded。

### 2026-09-11 08:52

分项目细节：docs/claude-mem-增量调研与借鉴分析-2026-09.md（f92996e/v13.23.1 → d095021d/v13.24.1，36 commit，7 候选 → 0 采纳 / 2 deferred / 5 excluded；核心是对方能力依托 OpenRouter 计费归因 + 插件市场分发，本仓无此前提）。

### 2026-09-11 08:52

三条方法论结论：① 一半候选本仓早有（最典型是 injection_budget.py:1 的 docstring 就写着借鉴自 OpenViking auto-recall）；② 他仓往服务端/队列/多租户走，本仓是本地 markdown + git + 同步 MCP 的主动不同取向，此类不是缺口；③ 主线是「成本/预算从软约束变硬约束」，本仓空档在扫描侧预算与 deprecated 笔记是否被新 ingest 复活。

### 2026-09-11 08:52

15 项 deferred 分三类：留档照抄 9（输入过滤无配置即恒等+编译失败不抛、增量基线失效兜底+单源失败仍写 state、去重 Jaccard 预筛、无损分页只在 end<allowed_count 才发 cursor 等）、转多仓工作区 1（workspace manifest 审批键）、自查项 3（wikilink 代码围栏切分 / ADR 是否整文件重写 / deprecated 是否被复活）——3 个自查项等用户裁决是否现在跑。

### 2026-09-11 08:52

口径修正（重要）：[tool-error] 只由 tool_digest 产生，仅 _ide_hook.py:273 与 capture_conversation.py:222 两个调用点，session-end 补采集不经过它 → 之前「8 条 raw 仅 1 条含 tool-error、漏检率 0%」测的是通道覆盖面而非漏检率，先定覆盖面再谈样本量。

### 2026-09-04 12:12

完成 caveman（JuliusBrussee/caveman）仓库的技能生效机制研究：结论为多宿主分发提示词注入系统——SKILL.md 单事实源经三条链路注入（Claude Code Plugin hooks / CLI+Proxy 的 Native Pack / 通用 skills 目录）；核心机制是 SessionStart hook 的 stdout 作为隐藏系统上下文注入，compact/resume 触发重注入防压缩漂移。

### 2026-09-04 12:12

研究用的 clone 留在 d:/repos/CodeWiki-CN/.caveman-tmp/；对话收尾时向用户提出两个待办选项（整理成 repowiki comparison/query 笔记 or 清理临时目录），尚未收到决定——下一步需确认是否沉淀对比笔记及临时目录去留。

### 2026-09-04 12:23

caveman 研究收尾决定（2026-09-04）：1) 蒸馏草稿①「caveman 技能生效机制」用户拒绝，已 reject_note 标记 deprecated；2) 草稿②「Agent hook 注入的工程化防御与防漂移可复用模式」暂不处理，保留 draft 待定；3) .caveman-tmp/ clone 目录已按用户选择删除清理，无遗留待办。

### 2026-09-04 14:00

「他山之石」caveman 技能生效机制研究已完成（clone 临时目录 d:\repos\CodeWiki-CN\.caveman-tmp\），2 条 architecture 笔记已由用户确认落盘（stable）：2026-09-04-caveman-技能生效机制skillmd-单事实源经三条加载链路注入各-agent-上下文、2026-09-04-agent-hook-注入的工程化防御与防漂移可复用模式caveman-提炼。

### 2026-09-04 14:00

用户询问 CodeBuddy 使用方式后拍板：把 caveman 当普通 Skill「全量」安装到 ~/.codebuddy/skills/（复制 skills/ 下全部纯规则技能，含 caveman-commit/review/help）。安装动作在会话末尾仍在执行（PowerShell 查找 clone 目录），下一步：确认安装完成、新开会话验证 /caveman 触发与退出词，并清理 .caveman-tmp。

### 2026-09-04 14:00

主会话发现 raw/ 下另有 14 条「未关联任务」pending raw（各带 .lck 空锁，系某次未带 task_id 的 submit 误批处理所致，均未落盘副作用），建议由主 Agent 统一安排归属后再蒸馏；本 worker 未触碰。

### 2026-09-05 19:20

ponytail 技能生效机制研究完成：单份 SKILL.md 规则靠三层加载档位生效（T1 指令层=AGENTS.md 等常驻、T2 技能层=SKILL.md 渐进式披露、T3 hooks 层=仅 Claude Code/Codex 消费 claude-codex-hooks.json）；本机 CodeBuddy 为 T2，无自动激活/跨会话档位记忆，默认永远 full。已提炼 2 条 architecture 草稿（机制/工程手法）待确认。

### 2026-09-05 19:20

grill 拷问「ponytail/caveman 融合 CodeWiki MCP」第一轮 Q1–Q4 用户已答复并确认方向：Q1=b（产品能力：给 CodeWiki 增加代码精简+AI 回复精简）、Q2=按推荐三层分离（通用注入框架+规则包可换）、Q3=C（风格注入不落盘，自动注入可主张不违反 Doctrine 确认闸门）、Q4=C（先在 AGENTS.md/.codebuddy/skills 私有通道验证闭环再产品化）。

### 2026-09-05 19:20

下一步待办：hook-probe 探索代理核实 CodeWiki 现有 hook/注入设施事实（_ide_hook.py 采集方向 vs 注入方向需新增反向通道；CodeBuddy 是否支持 stdout 隐藏注入）返回后开第二轮拷问；融合方案尚未落地实现。

### 2026-09-05 23:20

2026-09-05：wikiskill（arXiv:2608.27454 开源实现）+ 论文解读调研完成，产出 comparison 页「自动生成SKILL可行性-wikiskill闭环-vs-CodeWiki编译复用」（wiki/comparisons/）。定档结论：能实现，推荐方案 C 半闭环（MVP=单向编译器 B：confirmed notes/scenarios → SKILL.md draft → 确认闸门 → .codebuddy/skills/）；不建自动评分门控（CodeWiki 无 held-out 基准）；素材源=notes/scenarios；生成走 Mode C；先仓库内闭环再家族分发。grill Q1-Q4 用户均按推荐处理。下一步待用户拍板：是否进入 skill-creator 设计/实现。

### 2026-09-05 23:39

2026-09-05（续）：grill 第二轮 Q6-Q9 用户仍全按推荐，skill-creator 设计定档并落 wiki/queries/skill-creator设计方案.md。定档：①产物粒度=scenario 直译为主 + 未吸收的高价值 pitfall/lesson/decision 单条补充；②选材=prepare 列候选 + 显式 topic/sources 指定，禁止全自动触发（Doctrine 显式触发）；③落盘=两区制，草稿 repowiki/skills/ 不生效 → 确认后 install 到 .codebuddy/skills/ 生效（单区 draft 标记方案否决：草稿期技能已被 IDE 触发，闸门形同虚设）；④更新=整份重写 + metadata.revisions 变更记录段（不做 unified diff）；⑤工具形态 skill_creator 四 mode：prepare/submit/install/retire，容量硬顶 12，批次最多新建 1 份。分工：consolidate_notes 产知识层 scenario，skill_creator 产行为层 SKILL，单向下游。未决：Q10 回流验证判定、Q11 lint 规则与容量取值。

### 2026-09-07 09:42

humanizer v2.11.2（AI 文本去 AI 味技能，基于 Wikipedia Signs of AI writing，5 大类 35 种 AI 写作模式）已按既有模式安装到用户级 C:\Users\Administrator\.codebuddy\skills\humanizer\（纯 SKILL.md + README，无 hooks/symlink 依赖，与 caveman 安装决策一致）；.humanizer-tmp 临时 clone 已删除。

### 2026-09-07 09:42

用户裁决（2026-09-05）：ponytail 机制草稿已 reject_note（status=deprecated）；ponytail/caveman 融合 decision 草稿经 get_task_context 核实实际未落盘（蒸馏 subagent 自报不可信，related_notes 复核为凭）无需 reject；humanizer 安装过程明确不沉淀笔记。

### 2026-09-07 09:42

遗留待办：2026-09-04 旧 draft「在 CodeBuddy 使用跨 Agent 技能：纯 SKILL.md 直接装 ~/.codebuddy/skills/（hooks 需 CLI/插件市场）」一直保留待定未裁决，等待用户确认生效 / reject / 继续保留。

### 2026-09-07 10:53

修复 _ide_hook.py 两处问题：stdin BOM 容错（utf-8-sig + lstrip，对齐 wrapper capture_session_end.py）与诊断输出定向 stderr（无载荷/disabled/envelope 诊断/无 turns 四处 print，stdout 只留 hookSpecificOutput 与捕获结果），补 2 个回归测试，54 测试全绿，已提交推送。

### 2026-09-07 10:53

用户评审「他山之石」补蒸馏的 4 条草稿：②output_dir 纯函数 ③skill-creator 定档 ④disposition 三值机制 confirm 转 stable；①跨仓库 output_dir 劫持 pitfall 被用户拒绝（deprecated）。

### 2026-09-07 10:53

遗留：IDE hook 修复待用户验收；CodeBuddy 对 UserPromptSubmit 是否喂 stdin、是否消费 stdout hookSpecificOutput 未真机验证；settings.json 的 UserPromptSubmit 段在无 draft 技能期间空转，可考虑暂时删除。

### 2026-09-11 08:52

待办：3 条蒸馏草稿待用户 confirm（repowiki 版本化资产架构事实 / 小样本不能当证否 / 增量调研 SOP），第 2 条建议补入「通道覆盖面」这一层；本地 develop 领先 origin 7 个提交未推送。

### 2026-09-12 08:28

### 2026-09-12 08:56

### 2026-09-18 15:11 #mxom

graphiti 调研闭环：报告落盘 docs/graphiti-调研与借鉴分析.md；借鉴点经 grill 裁决后实施 ADR-0011（归产品维护）——蒸馏 LLM 输出防御性校验（解析失败保留 raw + parse_failed 状态）+ 中文标题分词复用 retrieval.tokenize（弱冲突带对中文生效）+ 缺字段 note 剔除记 invalid_note。全量测试 1165 passed。不做：检索 recipe 预设化、退役时间维度。

### 2026-09-18 16:44 #seek

ADR-0011 Round 2 完成（grill 第二轮）：实测发现子集标题误杀风险（0.75 直落强重复带），实施 _is_title_subset 降级规则——真子集且 sim∈[0.6,0.8) 降级到弱冲突带，≥0.8 近全同改写仍走快路径（全量测试抓到 0.857 同义改写反例后修正）；parse_error 写入 raw frontmatter 供下轮 worker 可见。73 passed 验证。教训：改判定带阈值后必须实测真实标题对分布。

### 2026-09-18 17:23 #fhi1

调研 atomicstrata/llm-wiki-compiler（llmwiki v1.3.0，TypeScript/Node≥24，MIT，作者 Ethan Joffe，活跃度高——最后提交 2026-09-17）。定位：Karpathy LLM Wiki 模式的通用知识编译器，原始素材（md/PDF/URL/YouTube）→ 带引用的可互链 Markdown wiki。核心机制已代码核对：①CLP 配置化生命周期 profile（.llmwiki/profile.json 声明实体/关系/生命周期FSM/工作流/信任门，写路径 fail-closed 强制，引擎无领域分支）；②意图日志+单一变更执行器 seam（src/trust/journal.ts、executor.ts，批次原子性契约，crash 恢复 replay）；③计算式 freshness 层（state.json 哈希对比，fresh/stale/orphaned/unverified 四态，refresh --stale 定向修复）；④eval 量化评估（health/citation coverage/depth/support/graph health + 阈值 + 历史delta，src/eval/index.ts）；⑤review policy 自动扣留（低置信/矛盾/违规schema/违规出处四类 hold 模式）；⑥MCP server 10+ 工具；⑦OKF 开放知识格式交换 + Ed25519 签名模板分发。对 CodeWiki-Plus 的可借鉴点：eval 量化门禁、freshness 四态分类、意图日志原子性、profile-as-data 原则；明确不借：TS 技术栈、CLP 全量 FSM 机制（对代码 wiki 场景过重）。

### 2026-09-18 17:28 #oc38

完成 cognee（topoteretes/cognee v1.5.4）调研，报告落盘 docs/cognee-调研与借鉴分析.md。核心发现：cognee 的 improve() 是会话→永久图谱桥接总入口（7 stage 全 fail-open），四个底座无关的可借鉴工程习惯——①水位线增量持久化（成功才推进、失败重试、陈旧检测，修 O(n²)）；②LIVE 确定性+ BATCH LLM 两级提取（错误轨迹零成本成 lesson，每 10 条才付一次 LLM）；③脱敏先行（错误文本入库前正则抹 secret/JWT/UUID）；④流式加权 w+=α(r−w) 替代裸计数（反馈与频率双通道）。明确不借：图库底座、无确认闸门的自动加权、truth subspace 质心、全局上下文索引分桶摘要。下一步候选：把①②③落成 CodeWiki 采集/蒸馏通道的具体设计方案。

### 2026-09-19 09:25 #llhc

cognee 调研 grill 复核定稿：8 个借鉴点全部证伪、0 采纳（6 条本仓已有等价实现：pending-status≈水位线、tool_digest 错误链≈LIVE 快路径、secret_redact≈脱敏、submit 单次多产出、usage_heat 三件套≈流式加权、file_lock+noop≈抢锁放弃；2 条语义不同不采纳：raw 优先级标记无排队前提、novelty 限定同类节点集违背 related≠same Doctrine）。报告 docs/cognee-调研与借鉴分析.md §三/§五已按证伪结论改写，cognee 价值定位为「独立收敛互证」。另：5 条蒸馏草稿笔记已全部 confirm 为 stable（llm-wiki-compiler 处置、noop 竞争处置、confirm_note 文件名坑、Experience 通道不立项、任务记忆状态滞后）。

### 2026-09-19 09:32 #zj2v

完成 memos（usememos/memos，HEAD 7e3d3c6，2026-09-19）调研，报告落盘 docs/memos-调研与借鉴分析.md。核心发现：其 MCP server（server/mcp/）协议合规工程是迄今调研项目最高水平——OpenAPI 驱动工具目录+白名单、进程内回环执行、annotations 方法推导+覆盖表修正、structuredContent 对象形规范化（修 #6022）、错误结果不带 schema（修 #6139）、任务级 eval（15 QA 钉种子数据）。处置：absorbed 1 条（registry 加 annotations 参数，写类工具标 destructiveHint，建议立项小改动）；deferred 3 条（structuredContent/outputSchema 与错误形状同根、任务级 eval 并入质量量化主线与 llm-wiki-compiler 调研合流）；excluded 6 条（无 OpenAPI 前提、无 SQL 存储、stdio 无 TTL 需求等）。

### 2026-09-19 19:06 #w7jl

Grill 轮裁决 memos 调研的 annotations 借鉴：absorbed 但挂起搭车（不单独立项），等下次 registry 契约变更时顺路落地。判定标准采用 memos「覆盖/删除既有状态 → destructive」：destructive 集合 = {edit_doc_file, reject_note, delete_task}，confirm_note/ingest_note/batch_set_status 不标。SDK 层已核实支持（mcp/types.py:1329 Tool.annotations）。MCP 协议术语不进 CONTEXT.md。草稿笔记已落盘：notes/2026-09-19-mcp-工具-annotations-挂起待搭车sdk-已支持判定标准采用-memos-覆盖既有状态说.md（待 confirm_note）。报告 docs/memos-调研与借鉴分析.md 处置表已同步更新。

### 2026-09-19 19:27 #9tx3

supermemory 调研完成，报告落盘 docs/supermemory-调研与借鉴分析.md。基线 HEAD 57b430b（2026-09-18），本地克隆 D:\repos\supermemory。核心结论：开源仓是客户端/集成层（MCP server、tools SDK、SMFS、MemoryBench），核心引擎闭源。12 项候选处置：6 项 excluded（确认闸门/双层记忆/成组蒸馏/检索缓存/采纳计数均已有等价，Claude memory 适配器方向相反）、3 项 deferred（derives+isLatest 挂知识飞轮主线；SMFS 文件系统哲学归 Cli能力任务；MemoryBench 归质量量化主线——同根信号第三次出现）、2 项归任务参考（annotations 四档为已裁决提供第二佐证；SKILL.md 范本归技能提取任务）。

### 2026-09-19 22:34 #6huc

supermemory「值得借鉴落地吗」grill 复核定案：无立即落地项。关键验证：supermemory「declined 即 forgotten」本仓已完全等价且是更精细三层设计（handler 层跳过 deprecated note_query.py:1030/465/672 + 索引层 -0.35 降权压出 top-N 槽位 retrieval.py:485 + 蒸馏去重豁免 apply_authority=False distill_conversation.py:678）。曾误判降权是死代码被代码核对证伪——降权作用于排序层在 handler 过滤之前。derives/isLatest 维持 deferred（知识形态不同）；SMFS 哲学归 Cli能力、MemoryBench 归质量量化、SKILL.md 范本归技能提取，均不推送等任务自然消费。报告 §3 处置表 #1 已改写为已验证等价。决策笔记已落草稿待确认。

### 2026-09-19 22:45 #yoy8

## hindsight 调研（2026-09-19）
- 克隆 D:\repos\hindsight（HEAD 0a58d69，2026-09-19 当日提交，vectorize-io 出品，约 4740 文件），报告落盘 `docs/hindsight-调研与借鉴分析.md`。
- 定位：生物拟态长期记忆系统（hindsight-api Python 引擎 + coding-agents TS 集成包接 18 个编码 Agent），重基建重 LLM（Postgres+embedding+cross-encoder，每次 retain 都跑 LLM 提取），与本仓架构前提相反。
- 核心收获在集成层认知：①索引抑制——注入块列知识页清单导致 40 轮实测 0 次搜索（全拿注入 id 直接 read），absorbed 为注入设计约束（本仓现状已部分符合，只列 3 条最新笔记）；②consolidation prompt 两条规则 absorbed 进 distill/聚合 prompt：每条 op 必带 reason、NO COMPUTATION（不推断未明说的数字）。
- deferred 2：knowledge page delta 刷新（等再生成成本成痛点）、4 臂检索+每臂截断+RRF 融合（等 query_wiki 多路召回需求）。
- 其余 excluded：工具指南反复注入、引用致谢、降级留痕、mission 外置等本仓已有等价；Memory Defense/云端 bank 前提不成立。

### 2026-09-19 23:11 #ar98

letta 调研完成（2026-09-19）：letta-ai/letta main 分支只是 landing page，当前实现在 letta-ai/letta-code（TS 编码 agent）。报告落盘 docs/letta-调研与借鉴分析.md。核心机制：.letta 目录 MemFS（Markdown+frontmatter）、memory 工具写入即 git commit 且 reason 必填、reflection 子代理默认每 25 step 触发在隔离 worktree 改记忆、mergePolicy auto/explicit 显式合并、失败压制自动反思、记忆与 Skill 同通道沉淀。借鉴点：worktree 隔离合并、commit-on-write+reason、step-count 触发、失败压制、限额集中管理（directory-limits.ts 模式）。不借鉴：云端 MemFS 同步、LLM 自由编辑记忆、遥测、Mods。

### 2026-09-19 23:23 #hge5

## hindsight 借鉴 grill 拷问定案（2026-09-19）
- grill 五题全按推荐落定：①absorbed 语义=必须有可指认落点（prompt/文档/代码行），否则降级 deferred；②两条规则只落 _DISTILL_SYSTEM；③reason+NO COMPUTATION 合并成一条；④deferred 不定触发信号（deferred 是留档不是 backlog）；⑤索引抑制不动代码。
- 已落地：_DISTILL_SYSTEM 新增第 6 条纪律「Reasoned and literal」（codewiki/mcp/tools/distill_conversation.py），tests/test_distill_p1.py 补断言，全量 1169 passed 零回归。
- ADR-0012 已写入 docs/adr/；decision 草稿笔记已补「落地」章节；调研报告处置表 #3 改为 absorbed（已落地）。
- 待办：两条草稿笔记（索引抑制 pitfall、distill 规则 decision）仍待用户 confirm_note。

### 2026-09-20 10:56 #d489

letta 借鉴 grill 拷问定案（2026-09-20）：ADR-0013 已落盘 docs/adr/0013-letta-stable-reason-and-limits-module.md。落地两项：① ingest_note 加可选 reason 字段进 frontmatter，status=stable 直写时必填（draft/confirm_note/batch_set_status/add_task_memory 豁免）；② 新建 codewiki/mcp/tools/limits.py 收敛 task_manager 压缩阈值组（40 条/24KB/keep 20/摘要 4096）与写入窗口软限（5 条），lint_wiki 加 threshold_drift 检查防文案漂移。排除四项：worktree 隔离（consolidate 已有两段式）、step-count 触发（轮与 step 不同构）、失败压制（触发稀疏，自我修正推翻初判）、技能同通道（skill_hint 已有）。顺序 E 先 B 后（同文件 registry.py 避免冲突）。调研报告 §四已同步处置状态。

### 2026-09-20 11:17 #vj5o

ADR-0013 方案 B 修订（2026-09-20）：ingest_note stable 直写除 reason 必填外，新增可选 evidence 字段（test_ref/commit_ref/reviewed_by），复用 confirm_note 语义——提供时记 metadata.verification 并升 confidence_level=strong。分工：reason 管可见性（防静默，自报意图声明，可被编造），evidence 管验证（人工可核验的结构化锚点）。ADR 已补能力边界声明。另：聚合 frontmatter 折行 pitfall 笔记已确认入库（stable）。

### 2026-11-27 00:23 #hwb1

> [superseded 2026-11-27 by #t2wh]

B4 计划写入门禁与 B5 聚类质量 validator 已实施，均作为内部模块接入既有 MCP handler、不新增工具。B4 默认 observe，enforce 仅放行 pending 页面或精确 target；按实际 routed 路径、计划 schema/hash 身份与当前 centralized 仓分区判定，delete-only 不授权重建；计划外写入落审计且不污染 plan_hash。B5 按完整 scope 文件分块估算 token，父模块聚合后代并集；缺测/逃逸/不可读显式进入 unmeasured，部分缺测不判微页；使用轻量组件元数据与会话签名缓存，异常降级 unavailable，不自动改树。两轮独立审查的安全边界与性能问题均已修复，schema 中英模板同步。验证：B4 专项 39、B5 专项 20、联合 189、相邻 B1-B5 63、B4 周边 107；全量 1537 passed/2 skipped；MCP 契约 121 passed/5 failed（既有 OKF/frontmatter/confirm gate 基线，无新增）；ruff、相关 mypy、stdio 53 工具/schema/prompt、diff check 通过；未运行 smoke。已更新后续借鉴清单并生成 B4/B5 两篇 decision draft（待用户 confirm，未自动确认）。本轮未提交、未推送。下一步仅在明确需求下启动 C1/C2/C3，不自动展开。

### 2026-09-20 12:03 #l5dy

ADR-0013 E 项实施完成（2026-09-20）：① 新建 codewiki/mcp/tools/limits.py（压缩阈值组 40/24KB/keep20/4096 + 写入窗口软限 5 + 压缩级别 0.75/0.875）；② task_manager.py 改为 import + 历史私有名 re-export，行为等价；③ wiki_lint.py 新增 threshold_drift 检查（扫 registry.py/prompts.py 文案 vs limits.py 常量，锚定正则避免 50KB 误报）+ registry schema enum 同步；④ 首日即抓到真实漂移：registry.py:2953 compact 描述写 2048 实际常量 4096，已修文案；⑤ 新增 tests/test_threshold_drift.py 6 用例全过，全量 1168+6 passed。B 项（ingest_note reason 必填 + evidence 可选）待实施。

### 2026-11-27 00:25 #t2wh

> [superseded 2026-11-27 by #4xve]

B4 计划写入门禁与 B5 聚类质量 validator 已实施，均作为内部模块接入既有 MCP handler、不新增工具。B4 默认 observe，enforce 仅放行 pending 页面或精确 target；按实际 routed 路径、计划 schema/hash 身份与当前 centralized 仓分区判定，delete-only 不授权重建；计划外写入落审计且不污染 plan_hash。B5 按完整 scope 文件分块估算 token，父模块聚合后代并集；缺测/逃逸/不可读显式进入 unmeasured，部分缺测不判微页；使用轻量组件元数据与会话签名缓存，异常降级 unavailable，不自动改树。两轮独立审查的安全边界与性能问题均已修复，schema 中英模板同步。验证：B4 专项 39、B5 专项 20、联合 189、相邻 B1-B5 63、B4 周边 107；全量 1524 passed/2 skipped/1 warning；MCP 契约 121 passed/5 failed（既有 OKF/frontmatter/confirm gate 基线，无新增）；ruff、相关 mypy、stdio 53 工具/schema/prompt、diff check 通过；未运行 smoke。已更新后续借鉴清单并生成 B4/B5 两篇 decision draft（待用户 confirm，未自动确认）。本轮未提交、未推送。下一步仅在明确需求下启动 C1/C2/C3，不自动展开。

### 2026-11-27 00:50 #4xve

> [superseded 2026-11-27 by #7hpa]

B4 计划写入门禁与 B5 聚类质量 validator 已实施并完成最终验证，均作为内部模块接入既有 MCP handler、不新增工具。B4 默认 observe，enforce 仅放行 pending 页面或精确 target；按实际 routed page key、计划 schema/hash 身份与当前 centralized 仓分区判定，delete-only 不授权重建；计划外写入落审计且不污染 plan_hash。最终审查修复了同 stem 跨仓归因：plan 构建/delete/replan/manifest 查询、删除执行、mark_op_done 与 job ledger 均按当前分区及实际 page key 结算；query/entity/他仓模块页只计 other_written，不误关缺页 job，overview 保留明确例外。B5 按完整 scope 文件分块估算 token，父模块聚合后代并集；缺测/逃逸/不可读显式进入 unmeasured，部分缺测不判微页；使用轻量组件元数据与会话签名缓存，异常降级 unavailable，不自动改树。验证：B4 专项 39、B5 专项 20、B1-B5 联合 63、跨仓修复后 B4 周边 114、文档写入/路由周边 51；最终全量 1531 passed/2 skipped/1 warning；MCP 契约 121 passed/5 failed（既有 OKF/frontmatter/confirm gate 基线，无新增）；核心 5 文件与新增专项测试 mypy、ruff、diff check 通过；未运行 smoke。已更新后续借鉴清单并保留 B4/B5 两篇 decision draft（待用户 confirm，未自动确认）。本轮未提交、未推送。下一步仅在明确需求下启动 C1/C2/C3，不自动展开。

### 2026-09-20 12:25 #5c41

ADR-0013 B 项实施完成（2026-09-20）：① note_ingest.py 加 reason 校验（status=stable 必填，缺失拒绝并提示改走 draft→confirm；draft 可选）+ evidence 处理（复用 confirm_note 语义：test_ref/commit_ref/reviewed_by，提供时升 confidence_level=strong 并记 metadata.verification，未知 key 拒绝）；② reason/verification 写进 frontmatter metadata；③ registry.py ingest_note schema 加 reason/evidence 参数描述，status 描述同步更新；④ 新增 tests/test_ingest_reason_evidence.py 7 用例，修 4 处既有裸 stable 调用补 reason；⑤ 全量 1182 passed。ADR-0013 全部落地（E+B）。

### 2026-09-20 19:39 #ki12

完成 hook/AGENTS.md 竞品调研（claude-mem、hindsight、teamai-cli、letta-code、openwiki、better-harness、caveman、project-cairn）。核心结论：①AGENTS.md 应瘦身成路由层（cairn ≤60 行预算 + 文档职责表），细节外置 wiki 按需检索；②task-memory 协议存在 AGENTS.md 块与 SessionStart hook 双通道重复注入，应单点收敛（建议保留 hook 硬通道，AGENTS.md 留一行指针）；③hook 可借鉴 teamai-cli golden fixture 钉渲染输出、claude-mem 原生 async:true（需真机验证 CodeBuddy 支持）；④明确不借 claude-mem 六事件全采集（噪音）、inline bash 路径解析、letta commit-on-write（模型相反）。下一步：向用户确认优化方案后落地。

### 2026-09-20 20:43 #f5gt

ADR-0015 落地完成：AGENTS.md 托管块瘦身与注入通道收敛。改动：①zh.yaml/en.yaml CodeWiki 块 89→45 行（保留采纳声明/标注依据/语言闸门，纠正识别三步流程并入使用建议第 3 条，归档示例 JSON 删除指向 get_prompt(ingest-note)，路由表压成单行）；②prompts.py _TASK_MEMORY_AGENTS_SECTION 40→8 行指针式（hook 注入优先，未注入时按 task-workflow prompt 执行，全文收敛到 hook 硬通道+prompt）；③本仓 AGENTS.md 163→97 行，Team memory fusion 节外移到 repowiki/wiki/team-memory-fusion.md；④本仓两块用产品渲染器刷新（_build_section + upsert_agents_section）。全量测试 1109 passed。golden fixture（D5）deferred 到下次动 ide_config.py 前补。待办：commit 未做（等用户确认）。

### 2026-11-27 06:58 #r0xt

> [superseded 2026-11-27 by #sdc2]

C2 第二语言 Ruby 薄适配已实施：独立 tree-sitter-ruby 0.23.1 + grammar preflight，保留完整 namespace、#/. 方法身份、词法常量/继承作用域与保守接收者推断；跨文件裸调用延迟解析且不做尾名猜测。两轮审查反例已修复。验证：Ruby 专项 43 passed、Ruby/Rust 68 passed、加入 correctness/latest compat 联合 81 passed；真实 Ruby 标准库 19 样本得到 956 组件/2823 关系；正式 stdio MCP 首次 16 组件。增量复测发现并修复 AnalysisCache._SRC_EXTS 缺 .rb/.rs，导致无改动全量误报；修复后 no_changes=true，单文件新增只报 support.rb 与 #report。OKF 契约 121/5 与基线一致。backlog 已更新，Ruby 决策草稿保持 draft。最终全量测试正在复跑；未提交、未推送、未确认草稿。

### 2026-09-20 21:26 #os6r

ADR-0015 已提交推送：cb305c7 feat: ADR-0015 AGENTS.md 托管块瘦身与注入通道收敛（5 文件，+102/-196），已推送 origin/develop。排除项：repowiki/schema.yaml（auto-sync 副作用重写，非本次改动）、.codebuddy/memory（工作记忆）。后续 deferred 项：①UserPromptSubmit 薄触发提升主动沉淀命中率（方案已给出，用户暂不做）；②golden fixture 测试（下次动 ide_config.py 前补）。

### 2026-11-27 13:45 #9a8p

> [superseded 2026-11-27 by #4yy7]

C2 Scala package-aware 薄适配已完成代码与专项验收：独立 tree-sitter-scala wheel、grammar preflight、声明 package/import 精确解析、companion `$` 身份、Scala 2/3 类型/方法、wildcard 唯一命中、重载弃权、词法 receiver 作用域、缓存嵌套身份与旧边重裁决、继承基类优先及顶层后备、构造参数字段链 package 固化；`.scala/.sc` 与 SBT manifest/service/artifact 接入已同步。三轮审查反例均有回归，Scala 专项 42 passed、语言联合 173 passed，ruff/mypy/diff check 通过；OKF 为既有 121/5。正式 stdio MCP 首次 5 组件、无变更及单文件 5→6 增量通过。决策草稿 notes/2026-11-27-scala-analyzer-应保留组件-id-并按声明-package-精确解析.md 已可检索且保持 draft。最终全量仍在运行；未提交、未推送、未确认草稿。

### 2026-11-27 16:51 #allr

> [superseded 2026-11-27 by #l5so]

C2 Zig 薄适配已实现并通过专项/联合/正式 MCP 验证，最终全量回归正在运行。使用独立 tree-sitter-zig==1.1.2 wheel，保留 path::logical_name 组件 ID；覆盖容器、泛型、@import/re-export、build.zig addModule、调用/实例化/类型边。未知 receiver 不猜尾名；任一 Zig 变化全量重解析 Zig，非 Zig 增量合并存活缓存。alias-only 文件纳入指纹，build.zig 同时是 build artifact 并提取源码引用。独立审查发现并修复显式类型初始化漏调用边、block 局部类型污染、删除文件指纹永久误报三个问题。Zig 专项 21 passed，语言/artifact/tree/change 联合 273 passed，ruff/mypy/diff check/lock check 通过；OKF 121/5 为既有基线。正式 stdio 首次 4 组件，无变更、单文件增量、build.zig 映射、alias 删除后下一轮收敛均通过。backlog/调研已回填，Zig 决策笔记保持 draft 未确认。本轮未提交、未推送；下一语言候选 Lean 4 不自动展开。

### 2026-09-21 10:08 #y1a8

UserPromptSubmit active-settle 薄触发已实现（ADR-0015 后续，grill 2026-09-21 两轮）：①_ide_hook.py 加 ACTIVE_SETTLE_REMINDER 常量（混合措辞：回看补写+前瞻自查）与 _repo_has_active_tasks()（读 tasks/.index.json，fail-open）；②_handle_user_prompt 输出改为技能提示与提醒拼接（技能在前）；③test_skill_match.py 补 5 条断言（注入/无任务静默/非 active 静默/拼接顺序/索引损坏 fail-open）。全量 1131 passed。决策记录：PreCompact 不做（Q1 超集）、Stop+block 不做（无 transcript 无法验证+循环风险）、触发条件用「仓库有 active 任务」代理信号（绑定落盘方案 deferred）。待办：commit 未做。

### 2026-09-21 11:12 #iyy2

SubagentStart hook 评估定案（他山之石后续）：不做。理由：①CodeBuddy 是否支持该事件未验证；②沉淀责任应留在主 Agent——subagent 上下文窄、无任务级视野做四问过滤、跑完即销毁，直接落盘会绕过确认闸门（笔记）或灌爆任务记忆（直写）；③主 Agent 收到 subagent 返回值的那一刻就是天然停顿点，已被 active-settle 通道覆盖。正确增强点是「发起 subagent 的返回值约定」：已增补进 get_prompt(task-workflow) 的「会话进行中」节——主 Agent 派发子任务时 prompt 末尾加「返回结果时报告三件事：做了什么、关键发现、值得沉淀的经验（若有）」，过滤/查重/落盘全在主 Agent。distill-worker 是特例不冲突。全量测试 1130 passed（1 个并发测试 flaky 单独跑通过）。待办：commit 未做。

### 2026-09-21 15:18 #6txu

Workspace Conventions 模板瘦身完成（ADR-0015 同款收敛）：①两个模板（agents-md-workspace-centralized.md.tpl / agents-md-workspace.md.tpl）的「新业务仓接入清单」8→2 行——手工三步与 add_workspace_repo 工具事务式同步四处重复，收敛为工具名+get_prompt(add-workspace-repo) 指针，手工兜底三步移入该 prompt 注意事项；②分支策略 3→1 行（删解释留规则）。48→40 行。全量 1136 passed。待办：commit 未做。

### 2026-09-24 20:55 #fnyx

完成 agentmemory（rohitg00/agentmemory）源码调研并存档 repowiki/wiki/queries/agentmemory-调研.md。核心发现：重运行时路线（常驻 iii-engine、hooks 全量自动采集、264 函数、BM25+向量+图 RRF 检索、四层记忆巩固+衰减驱逐）。三项借鉴候选全部不立项：合成压缩→absorbed（与确认闸门冲突）；自动衰减驱逐→deferred（与「候选必有去向」Doctrine 冲突，等 lint_wiki low_adoption 数据）；slots 固定槽位→excluded（MEMORY.md+AGENTS.md+任务记忆三件套已覆盖）。总体判断：全自动采集/巩固/驱逐路线 CodeWiki 明确不走，本次调研价值在确认架构边界。

### 2026-09-25 21:35 #dvsa

skill hint 评估裁决（2026-09-25）：蒸馏 worker 提示笔记「hook 注册命令用 python -m 包内入口」命令密度 4 可能值得编译成技能。经 skill_creator prepare + 材料实读裁决不编译（no_action 已提交）：① 该笔记是 architecture 类型，不在 skill 素材边界内（素材只收 scenarios + stable pitfall/lesson/decision）；② 内容是结构认知（回答「hook 行为更新要不要改 settings.json」），非可触发行为指令，编译无触发场景。顺带发现：prepare 标记 worth_compiling=true 的同主题 pitfall「全局 codewiki.exe 无法 import 本地包，install-hooks 需用 python -m codewiki.cli.main」——deferred：信息量单薄（一条命令选择），单独成技能碎片化，等同类素材积累后并入。

### 2026-09-25 22:03 #o805

agentmemory Round 2 小优化 grill 定案（2026-09-25，用户裁决「按推荐」）：① MCP 工具面裁剪开关立项（P2）——CODEWIKI_TOOLS=core 环境变量，registry 加 filter，参考 agentmemory core-8 思路按本仓场景重定义核心集，归产品维护；② 会话多样性约束 deferred（等 lint_wiki 重复笔记数据）；③ RRF 融合 excluded（单流 BM25 无第二路可融，未来加向量检索时再议）；④ related_notes 语义召回 excluded（注入场景要确定性，task_id 精确匹配是特性不是缺陷）。已核对本仓等价物：同义词扩展（ontology.yaml）、CJK 分词（jieba+regex 降级）、SHA-256 去重（capture content_hash）均已有，无需行动。调研文档已更新第六节+处置表（repowiki/wiki/queries/agentmemory-调研.md）。

### 2026-11-19 15:45 #at1g

TDAM 增量调研（2026-11-19，基线 906b582 → HEAD 42d4cde，46 commits，v2.0.2→v2.0.3）：①文章《本体与 RSI》核心的三层图谱/bug_fixed/本体在开源代码零命中（grep 全仓 0 结果）——那是腾讯内部研发实践，未开源，开源仓只有四类资产（Chat Memory/Skill/Wiki/CodeGraph）。②开源增量两个真机制：Skill 按需选择（MemoryProxy/src/skill/selection/，JEV 决策服务可插拔 provider，client_tool 交付=proxy 伪造 tool_use 让客户端自己 curl 加载，MAX_CLIENT_LOADS=3/失败熔断 2 次，detect.ts:50-56 的 SYNTHETIC_USER_PATTERNS 合成用户消息识别）+ team_memory.enabled 实例级总开关（fail-open 全路径回退 true）。③本仓实测（probe_synthetic_user.py，4052 条 user 消息）：question-echo 4.6%/manually-attached-skills 0.8%/continued-session 0.6%，均低于 20% 阈值 → 噪声过滤候选 excluded（无实测缺口）。④文章可借鉴认知（非代码）：经验需带适用条件+被排除解释、失败归因到具体对象（概念/映射/检索/执行四层）、「读过但没落实」需追踪经验是否改变行为。

### 2026-11-26 09:53 #896z

完成 commit 0ac6081（fix: 续接会话时避免重复选择任务）的 code review：41 项测试全过、ruff 干净、四个 hook 副本哈希一致。核心逻辑为三级恢复（binding > transcript > raw 索引）+ 跳过终态 + 绑定失败重试，实现与测试匹配。发现 2 个 Low（raw 索引回退可能返回过时归属；异步弹框后任意用户文本被当作答案）与 2 个 Info，结论 Approve 不阻塞。

### 2026-11-27 01:07 #7hpa

B4 计划写入门禁与 B5 聚类质量 validator 已实施并完成最终验证，均作为内部模块接入既有 MCP handler、不新增工具。B4 默认 observe，enforce 仅放行 pending 页面或精确 target；按实际 routed page key、计划 schema/hash 身份与当前 centralized 仓分区判定，delete-only 不授权重建；计划外写入落审计且不污染 plan_hash。最终审查修复同 stem 跨仓归因：plan 构建/delete/replan/manifest 查询、删除执行、mark_op_done 与 job ledger 均按当前分区及实际 page key 结算；query/entity/他仓模块页只计 other_written，不误关缺页 job，overview 保留明确例外。旧计划兼容边界已收口：overview 只选 canonical 页；无 key 删除拒绝 query 路径；无 key update 仅唯一安全匹配时授权/结算，显式路径优先、bare stem 歧义保持 pending，并覆盖 notes；canonical overview 可由默认 module 类型正确结算。B5 按完整 scope 文件分块估算 token，父模块聚合后代并集；缺测/逃逸/不可读显式进入 unmeasured，部分缺测不判微页；使用轻量组件元数据与会话签名缓存，异常降级 unavailable，不自动改树。验证：B4 专项 43、B5 专项 20、B1-B5 联合 63、最终 plan/job/guard/centralized/写入路由联合 172、提示词 19；最终全量 1538 passed/2 skipped/1 warning；MCP 契约 121 passed/5 failed（既有 OKF/frontmatter/confirm gate 基线，无新增）；核心文件与新增专项测试 mypy、ruff、diff check 通过；未运行 smoke。已更新后续借鉴清单并保留 B4/B5 两篇 decision draft（待用户 confirm，未自动确认）。本轮未提交、未推送。下一步仅在明确需求下启动 C1/C2/C3，不自动展开。

### 2026-11-27 05:31 #6px5

C3 artifact facts 已实施并验证（2026-11-27）：新增 codewiki/mcp/tools/artifact_facts.py 并接入 analyze_repo，artifact: 事实不进入源码 components/依赖边/module tree；支持纯 artifact 改动增量、centralized per-repo 元数据、失败/截断/遗漏显式化，不执行工程命令或导出环境值/命令正文。独立审查修复 Make 泄漏、路径正则、FIFO 阻塞、CI 误报、TOML 行号等边界。验证：专项 39、相邻联合 76、全量 1577 passed/2 skipped/1 warning；MCP 契约 121/5 与既有基线一致；正式 stdio 工具仍 53 个，临时仓实测 artifact-only 变更且源码 component ID 不变。决策草稿 2026-11-27-artifact-facts-应作为源码图外的确定性事实层.md 保持 draft。下一步按用户授权进入 C2：先 grammar preflight，再 Rust；Rust 已被扩展名/白名单收集但缺 analyzer 分派，拟用独立 tree-sitter-rust wheel 避免首用下载。B1-B5/C3 均未提交推送，C1 继续条件项。

### 2026-11-27 06:34 #obim

C2 Rust 薄适配已完成并验收：CallGraphAnalyzer 解析前 grammar preflight，独立 tree-sitter-rust wheel 与 analyzers/rust.py；保留 src 模块路径、trait impl 唯一方法身份、调用路径和接收者，禁止未知/外部调用尾名误绑。两轮独立审查反例均有回归，专项 25 passed，正式 stdio MCP 新鲜仓 10 组件，MCP 契约 121/5 与基线一致；最终全量 1602 passed, 2 skipped。当前继续 C2 第二语言 Ruby；Rust 决策草稿仍 draft，未提交推送。

### 2026-11-27 07:09 #sdc2

C2 第二语言 Ruby 薄适配已完成并验收：独立 tree-sitter-ruby 0.23.1 + grammar preflight，保留完整 namespace、#/. 方法身份、词法常量/继承作用域与保守接收者推断；跨文件裸调用延迟解析且不做尾名猜测。两轮审查反例已修复。验证：Ruby 专项 43 passed、Ruby/Rust 68 passed、加入 correctness/latest compat 联合 81 passed；真实 Ruby 标准库 19 样本得到 956 组件/2823 关系；正式 stdio MCP 首次 16 组件。增量复测发现并修复 AnalysisCache._SRC_EXTS 缺 .rb/.rs，导致无改动全量误报；修复后 no_changes=true，单文件新增只报 support.rb 与 #report。OKF 契约 121/5 与基线一致。最终全量回归（已纳入缓存修复和两项指纹回归）为 1645 passed, 2 skipped, 1 warning。backlog 已更新，Ruby 决策草稿保持 draft。任务记忆早期摘要已压缩 1 条并保留 20 条。本轮未提交、未推送、未确认草稿；下一语言候选为 Vue SFC，但本轮停在 Ruby 收尾，不自动扩项。

### 2026-11-27 08:47 #xc95

本轮 9 篇决策草稿已由用户明确确认，全部转为 stable/strong：上游借鉴总稿、B1 反向索引、B2 ownership、B3 tree repair、B4 write guard、B5 clustering validator、C3 artifact facts、C2 Rust、C2 Ruby。confirm_note 返回 consolidation_due，但用户未授权聚合，按闸门不执行。最终全量回归为 1645 passed, 2 skipped, 1 warning。已按用户授权新建分支 feat/codewiki-upstream-b1-b5-c2-c3，准备只提交本轮相关代码、测试、清单、确认笔记与当前用户任务记忆，rebase 到最新 origin/develop 后推送。下一语言为 Vue SFC。

### 2026-11-27 09:36 #7rko

C2 第三语言 Vue SFC 薄适配已完成并验收：新增确定性 SFC 扫描器，脚本外等长掩码后复用 JS/TS analyzer，保留原文件行号；提取组件、Options API 成员、脚本函数、导入与模板组件/表达式边。组件与脚本同名时使用 path::script.Name 并重映射关系；Vue caller 仅对完整 path::symbol 放行精确跨语言命中。审查发现的插值伪标签、ID 冲突、跨语言精确解析、前 64KiB 指纹漏检均已先红后绿修复；指纹改为全文流式 SHA-256，旧缓存升级后首次可能全量重算。验证：Vue 专项 25 passed，Vue/Rust/Ruby/correctness/latest compat 联合 106 passed，最终全量 1670 passed/2 skipped/1 warning；ruff、mypy、diff check 通过；MCP 契约 121/5 与既有基线一致；正式 stdio 首次 9 组件，无变更与单文件新增 ArticleList.reset 增量均正确。backlog 已更新，Vue 决策笔记保持 draft 未确认。本轮未提交、未推送；下一语言候选 Go package-aware 仍按需求触发，不自动展开。

### 2026-11-27 10:44 #n88f

Go package-aware 薄适配已完成：保留本地组件 ID 与 route extractor，新增 directory/package 精确解析、go.mod/local replace、仓库 import 可见性、隐式 interface method-set，以及 MCP/watch 增量缓存 package 合并；外部 qualified type、同名包函数/方法、陈旧 interface 边均有回归覆盖。Go 专项 25 项、相邻联合 131 项通过；最终全量 1694 passed, 2 skipped, 1 warning（第 25 项 Go 反例在全量收集后新增，已由专项覆盖）；正式 stdio MCP 首次/无变更/单文件增量通过。边界：interface 仅按方法名集合近似，不校验完整签名/指针接收者/嵌入接口；dot/blank import 保守。下一步：保留 Go 决策草稿待用户确认；提交与推送仍需用户明确授权。

### 2026-11-27 14:06 #4yy7

C2 Scala package-aware 薄适配已完成并验收：独立 tree-sitter-scala wheel、grammar preflight、声明 package/import 精确解析、companion `$` 身份、Scala 2/3 类型/方法、wildcard 唯一命中、重载弃权、词法 receiver 作用域、缓存嵌套身份与旧边重裁决、继承基类优先及顶层后备、`super` 基类解析、构造参数字段链 package 固化；`.scala/.sc` 与 SBT manifest/service/artifact 接入已同步。三轮审查反例均有回归：Scala 43 passed、语言联合 174 passed、Scala/artifact 82 passed，ruff/mypy/diff check 通过；OKF 为既有 121/5。正式 stdio MCP 首次/无变更/单文件 5→6 增量通过，super 临时仓只连 lib.Base.work。最终全量（清除本机代理环境后）：1738 passed, 2 skipped, 1 warning。决策草稿 notes/2026-11-27-scala-analyzer-应保留组件-id-并按声明-package-精确解析.md 已可检索且保持 draft。边界：完整类型推导、宏、动态派发、重载目标选择、多基类线性化，以及跨文件同包重载/顶层后备仍保守。未提交、未推送、未确认草稿。

### 2026-11-27 15:40 #ya5h

Dart/Flutter C2 语言切片完成：独立 tree-sitter-dart wheel 与 grammar preflight，新增 dart.py/dart_imports.py/dart_flutter.py，实现 visible-scope 解析（相对与 package URI、prefix、show/hide、export 闭包、part、library 私有名、词法遮蔽、继承成员与字段链），接入 CallGraph、SQLite metadata 原始引用复核、旧缓存迁移、pubspec 语义依赖、CLI/prompt/review/服务识别/artifact facts。Flutter 仅做轻量确定性分类，不执行 analyzer 或生成代码，不承诺完整类型推导/泛型/动态派发。验证：Dart 专项 36 passed；语言/artifact/tree repair 联合 257 passed；最终全量 1774 passed, 2 skipped, 1 warning；ruff check/format、git diff --check、新增三模块 mypy 通过；OKF 保持 121 passed/5 failed 既有基线。正式 stdio MCP 验证首次分析、无变更、单文件增量、package/prefix/part 边、pubspec 改名与 artifact-only pubspec，工具总数仍 53。决策草稿：repowiki/notes/2026-11-27-dart-analyzer-应按-library-visible-scope-精确解析并持久化原始引用.md（draft，未确认）。当前代码、文档与草稿均未提交、未推送；未开始 Zig。

### 2026-11-27 09:36 #7rko

C2 第三语言 Vue SFC 薄适配已完成并验收：新增确定性 SFC 扫描器，脚本外等长掩码后复用 JS/TS analyzer，保留原文件行号；提取组件、Options API 成员、脚本函数、导入与模板组件/表达式边。组件与脚本同名时使用 path::script.Name 并重映射关系；Vue caller 仅对完整 path::symbol 放行精确跨语言命中。审查发现的插值伪标签、ID 冲突、跨语言精确解析、前 64KiB 指纹漏检均已先红后绿修复；指纹改为全文流式 SHA-256，旧缓存升级后首次可能全量重算。验证：Vue 专项 25 passed，Vue/Rust/Ruby/correctness/latest compat 联合 106 passed，最终全量 1670 passed/2 skipped/1 warning；ruff、mypy、diff check 通过；MCP 契约 121/5 与既有基线一致；正式 stdio 首次 9 组件，无变更与单文件新增 ArticleList.reset 增量均正确。backlog 已更新，Vue 决策笔记保持 draft 未确认。本轮未提交、未推送；下一语言候选 Go package-aware 仍按需求触发，不自动展开。

### 2026-11-27 10:44 #n88f

Go package-aware 薄适配已完成：保留本地组件 ID 与 route extractor，新增 directory/package 精确解析、go.mod/local replace、仓库 import 可见性、隐式 interface method-set，以及 MCP/watch 增量缓存 package 合并；外部 qualified type、同名包函数/方法、陈旧 interface 边均有回归覆盖。Go 专项 25 项、相邻联合 131 项通过；最终全量 1694 passed, 2 skipped, 1 warning（第 25 项 Go 反例在全量收集后新增，已由专项覆盖）；正式 stdio MCP 首次/无变更/单文件增量通过。边界：interface 仅按方法名集合近似，不校验完整签名/指针接收者/嵌入接口；dot/blank import 保守。下一步：保留 Go 决策草稿待用户确认；提交与推送仍需用户明确授权。

### 2026-11-27 14:06 #4yy7

C2 Scala package-aware 薄适配已完成并验收：独立 tree-sitter-scala wheel、grammar preflight、声明 package/import 精确解析、companion `$` 身份、Scala 2/3 类型/方法、wildcard 唯一命中、重载弃权、词法 receiver 作用域、缓存嵌套身份与旧边重裁决、继承基类优先及顶层后备、`super` 基类解析、构造参数字段链 package 固化；`.scala/.sc` 与 SBT manifest/service/artifact 接入已同步。三轮审查反例均有回归：Scala 43 passed、语言联合 174 passed、Scala/artifact 82 passed，ruff/mypy/diff check 通过；OKF 为既有 121/5。正式 stdio MCP 首次/无变更/单文件 5→6 增量通过，super 临时仓只连 lib.Base.work。最终全量（清除本机代理环境后）：1738 passed, 2 skipped, 1 warning。决策草稿 notes/2026-11-27-scala-analyzer-应保留组件-id-并按声明-package-精确解析.md 已可检索且保持 draft。边界：完整类型推导、宏、动态派发、重载目标选择、多基类线性化，以及跨文件同包重载/顶层后备仍保守。未提交、未推送、未确认草稿。

### 2026-11-27 15:40 #ya5h

Dart/Flutter C2 语言切片完成：独立 tree-sitter-dart wheel 与 grammar preflight，新增 dart.py/dart_imports.py/dart_flutter.py，实现 visible-scope 解析（相对与 package URI、prefix、show/hide、export 闭包、part、library 私有名、词法遮蔽、继承成员与字段链），接入 CallGraph、SQLite metadata 原始引用复核、旧缓存迁移、pubspec 语义依赖、CLI/prompt/review/服务识别/artifact facts。Flutter 仅做轻量确定性分类，不执行 analyzer 或生成代码，不承诺完整类型推导/泛型/动态派发。验证：Dart 专项 36 passed；语言/artifact/tree repair 联合 257 passed；最终全量 1774 passed, 2 skipped, 1 warning；ruff check/format、git diff --check、新增三模块 mypy 通过；OKF 保持 121 passed/5 failed 既有基线。正式 stdio MCP 验证首次分析、无变更、单文件增量、package/prefix/part 边、pubspec 改名与 artifact-only pubspec，工具总数仍 53。决策草稿：repowiki/notes/2026-11-27-dart-analyzer-应按-library-visible-scope-精确解析并持久化原始引用.md（draft，未确认）。当前代码、文档与草稿均未提交、未推送；未开始 Zig。

### 2026-11-27 16:59 #l5so

C2 Zig 语言薄适配已完成并验收：使用独立 tree-sitter-zig==1.1.2 wheel 与 grammar preflight，保留 <relative_path>::<logical_name> 组件 ID；覆盖容器/泛型、@import/re-export、build.zig 两种 addModule 映射、调用/构造器/实例化/类型引用。Zig caller 只接受完整 ID 精确解析；任一 Zig 变化保守全量重解析，非 Zig 增量合并存活缓存。alias-only 指纹、删除清理、block 局部作用域、显式类型初始化调用边均已修复；build.zig 同时作为 build artifact 并提取源码引用；源码发现、CallGraph、watch、CLI、prompt、review、服务识别与 artifact facts 已接入。验证：Zig 专项 21 passed、联合 273 passed、最终全量 1795 passed/2 skipped；ruff、mypy、diff、lock、wheel 构建通过；MCP 契约 121/5 为既有基线；正式 stdio 首次/无变更/单文件/build.zig/artifact/删除收敛通过。backlog 与决策草稿已更新，草稿未确认。本轮未提交、未推送；下一语言候选 Lean 4 不自动展开。

### 2026-11-27 16:59 #l5so

C2 Zig 语言薄适配已完成并验收：使用独立 tree-sitter-zig==1.1.2 wheel 与 grammar preflight，保留 <relative_path>::<logical_name> 组件 ID；覆盖容器/泛型、@import/re-export、build.zig 两种 addModule 映射、调用/构造器/实例化/类型引用。Zig caller 只接受完整 ID 精确解析；任一 Zig 变化保守全量重解析，非 Zig 增量合并存活缓存。alias-only 指纹、删除清理、block 局部作用域、显式类型初始化调用边均已修复；build.zig 同时作为 build artifact 并提取源码引用；源码发现、CallGraph、watch、CLI、prompt、review、服务识别与 artifact facts 已接入。验证：Zig 专项 21 passed、联合 273 passed、最终全量 1795 passed/2 skipped；ruff、mypy、diff、lock、wheel 构建通过；MCP 契约 121/5 为既有基线；正式 stdio 首次/无变更/单文件/build.zig/artifact/删除收敛通过。backlog 与决策草稿已更新，草稿未确认。本轮未提交、未推送；下一语言候选 Lean 4 不自动展开。

### 2026-11-27 18:36 #d1qq

C2 Lean 4 薄适配已完成：保留 path::logical_name 组件 ID，新增 header scanner、Tree-sitter 引用提取与 import/open/export/private/protected 精确 resolver；六平台 ABI 15 grammar 随包离线分发，Tree-sitter 下限升至 0.25.0。任一 Lean 变化全语言重解析，非 Lean 增量合并存活缓存；import-only 指纹、watch、Git 删除收敛、Lake 服务识别与 artifact facts 均已接入。Lean 专项 103、Lean/watch 最终 113、联合 179、全量 1898 passed/2 skipped；mypy 0 error，ruff/锁文件/diff 检查通过；最终 wheel 六平台 SHA-256 全通过；正式 stdio MCP 首次/无变更/单文件增量通过；MCP 契约维持 121/5 既有基线。决策草稿 repowiki/notes/2026-11-27-lean-analyzer-应按-import-可见域精确解析并离线分发-grammar.md 保持 draft，待用户逐篇确认；下一步仍需用户明确授权提交/推送。

### 2026-11-27 18:36 #d1qq

C2 Lean 4 薄适配已完成：保留 path::logical_name 组件 ID，新增 header scanner、Tree-sitter 引用提取与 import/open/export/private/protected 精确 resolver；六平台 ABI 15 grammar 随包离线分发，Tree-sitter 下限升至 0.25.0。任一 Lean 变化全语言重解析，非 Lean 增量合并存活缓存；import-only 指纹、watch、Git 删除收敛、Lake 服务识别与 artifact facts 均已接入。Lean 专项 103、Lean/watch 最终 113、联合 179、全量 1898 passed/2 skipped；mypy 0 error，ruff/锁文件/diff 检查通过；最终 wheel 六平台 SHA-256 全通过；正式 stdio MCP 首次/无变更/单文件增量通过；MCP 契约维持 121/5 既有基线。决策草稿 repowiki/notes/2026-11-27-lean-analyzer-应按-import-可见域精确解析并离线分发-grammar.md 保持 draft，待用户逐篇确认；下一步仍需用户明确授权提交/推送。

### 2026-11-27 21:24 #ee8z

真实 MCP 复核完成：通过正式 ClientSession/StdioServerParameters 启动 codewiki 5.16.8，握手成功且列出 53 个工具；临时 Git+Lean/Makefile 仓库验证首次 3 组件、无变更 no_changes=true、Point 单文件新增 Geo.jump、Main 单文件增量、list_components/list_dependencies 精确解析到 Geo.jump、Makefile artifact-only 变更及 get_task_context（pending_raw_count=0）均通过。MCP handler 契约仍为 121 passed/5 failed 既有基线。Qoder 宿主连接器状态另经 manage_app_mcp 只读查询：codewiki 当前 disabled、toolCount=0，所以服务端可用不等于宿主工具目录已挂载；未擅自启用或修改连接器配置。

### 2026-11-27 21:24 #ee8z

真实 MCP 复核完成：通过正式 ClientSession/StdioServerParameters 启动 codewiki 5.16.8，握手成功且列出 53 个工具；临时 Git+Lean/Makefile 仓库验证首次 3 组件、无变更 no_changes=true、Point 单文件新增 Geo.jump、Main 单文件增量、list_components/list_dependencies 精确解析到 Geo.jump、Makefile artifact-only 变更及 get_task_context（pending_raw_count=0）均通过。MCP handler 契约仍为 121 passed/5 failed 既有基线。Qoder 宿主连接器状态另经 manage_app_mcp 只读查询：codewiki 当前 disabled、toolCount=0，所以服务端可用不等于宿主工具目录已挂载；未擅自启用或修改连接器配置。

### 2026-11-27 22:24 #p2d6

完成 code-review 修复：语义 manifest（go.mod/pubspec.yaml）变化通过 analyze/watch 共用 helper 失效对应语言全部缓存 caller；go.mod 纳入 mtime/fingerprint，vendor/testdata 嵌套 manifest 不参与指纹。Vue 缓存节点仅复核语言相关边，并用 _parsed_files 保留指向未重解析且仍存在 JS/TS 缓存目标的有效边。Zig 统一 realpath 边界和 canonical 相对 ID，覆盖 build.zig root、import、re-export、declared_in，拒绝绝对/../符号链接逃逸；修正 build.zig 测试素材。验证：八语言+watch 345 passed；相邻分析/缓存 66 passed；清理 NO_PROXY 后全量 1911 passed/2 skipped；ruff/format/diff check 通过；mypy 16 个 cache.py 既有错误；MCP 契约 121 passed/5 failed 既有基线。未提交、未推送。

### 2026-11-27 22:24 #p2d6

完成 code-review 修复：语义 manifest（go.mod/pubspec.yaml）变化通过 analyze/watch 共用 helper 失效对应语言全部缓存 caller；go.mod 纳入 mtime/fingerprint，vendor/testdata 嵌套 manifest 不参与指纹。Vue 缓存节点仅复核语言相关边，并用 _parsed_files 保留指向未重解析且仍存在 JS/TS 缓存目标的有效边。Zig 统一 realpath 边界和 canonical 相对 ID，覆盖 build.zig root、import、re-export、declared_in，拒绝绝对/../符号链接逃逸；修正 build.zig 测试素材。验证：八语言+watch 345 passed；相邻分析/缓存 66 passed；清理 NO_PROXY 后全量 1911 passed/2 skipped；ruff/format/diff check 通过；mypy 16 个 cache.py 既有错误；MCP 契约 121 passed/5 failed 既有基线。未提交、未推送。

### 2026-11-28 05:23 #5w2t

已按用户授权提交并推送代码：commit fae7731e8fd428810ee7c7aaf4318f0a24eef3ca（feat: 扩展多语言分析并加固增量缓存），分支 feat/codewiki-upstream-b1-b5-c2-c3，本地与 origin 同步。提交仅含 codewiki/、pyproject.toml、uv.lock 和六个新增语言测试；未纳入文档、repowiki 笔记/任务记忆、telemetry、.qoder/settings.json、work/ 等并行会话产物。全量回归 1911 passed/2 skipped。

### 2026-11-28 05:23 #5w2t

已按用户授权提交并推送代码：commit fae7731e8fd428810ee7c7aaf4318f0a24eef3ca（feat: 扩展多语言分析并加固增量缓存），分支 feat/codewiki-upstream-b1-b5-c2-c3，本地与 origin 同步。提交仅含 codewiki/、pyproject.toml、uv.lock 和六个新增语言测试；未纳入文档、repowiki 笔记/任务记忆、telemetry、.qoder/settings.json、work/ 等并行会话产物。全量回归 1911 passed/2 skipped。

### 2026-11-28 05:25 #5126

非代码交付物已按用户授权提交并推送：commit 9ec88b5da362ab7909d0ddea653234b25aa893dc（docs: 归档多语言适配决策与任务记忆），包含 2 份任务文档、8 篇决策/经验草稿和本任务记忆；分支 feat/codewiki-upstream-b1-b5-c2-c3 已与 origin 同步。仍排除 .qoder/settings.json、telemetry、会话 raw、work/、wiki log 与并行用户记忆等运行时/并行会话产物。

### 2026-11-28 05:25 #5126

非代码交付物已按用户授权提交并推送：commit 9ec88b5da362ab7909d0ddea653234b25aa893dc（docs: 归档多语言适配决策与任务记忆），包含 2 份任务文档、8 篇决策/经验草稿和本任务记忆；分支 feat/codewiki-upstream-b1-b5-c2-c3 已与 origin 同步。仍排除 .qoder/settings.json、telemetry、会话 raw、work/、wiki log 与并行用户记忆等运行时/并行会话产物。

### 2026-11-28 05:29 #80ko

2026-11-28 会话：切换到 feat/codewiki-upstream-b1-b5-c2-c3 并拉取最新（HEAD 6e9ada99）。OCR 委托模式审查最近一次提交 6e9ada99（docs: 记录知识资产提交里程碑）：纯文档提交，仅 repowiki/tasks/他山之石/memories/iamwangbao-163-com.md +4 行，OCR 判定 0 可审查代码文件（unsupported_ext 排除）。人工核验：新增记忆条目 #5126 与其引用的 9ec88b5d 提交内容一致（11 文件 +432/-16，含 8 篇决策/经验草稿与任务记忆），分支与 origin 同步，无问题，Approve。

### 2026-11-28 08:10 #qtf0

2026-11-28 全量测试会话（feat/codewiki-upstream-b1-b5-c2-c3 分支）：
1. 全量 pytest 1902 passed / 12 skipped / 0 failed（Windows 本机），OKF 契约 127/127 全过（基线 121/5，修复 5 个落后断言并新增 2 个）。
2. 修复 6 个分析器 Windows 路径分隔符 bug（rust/vue/zig/lean/javascript/typescript 的 relpath 缺 .replace(os.sep, "/")）+ ast_parser._file_to_module_path 双分隔符替换 + analysis.py 两处 artifact_facts 路径归一化 + artifact_facts_path() 返回正斜杠。
3. 修复升级阻断问题：vendored Lean grammar 的 Linux .so 从未提交（.gitignore *.so 规则静默排除），从 xberg-io/tree-sitter-language-pack v1.14.3 的 parsers-linux-*.tar.zst 提取，sha256 与 provenance.json 完全匹配，已 git add。
4. 修复 safe_write 的 Windows 文件锁问题（os.replace 加 PermissionError 重试）。
5. 测试侧修复：test_vue utf-8 encoding、test_artifact_facts symlink skipif、test_runtime_boundaries 分隔符归一化、OKF 5 个落后断言。
6. prompt_server.py 新增显式 output_dir 定位符支持（修复 get_prompt 不注入 OKF 段的产品缺陷）。
待办：所有改动未提交，等用户醒来 review 后决定 commit 拆分。

### 2026-11-28 12:48 #yoog

2026-11-28 提交推送完成：6 个提交已推到 origin/feat/codewiki-upstream-b1-b5-c2-c3（6e9ada99..145ffa1d）：①69568713 补交 vendored Lean Linux .so（升级阻断修复）；②c28172da 六分析器+ast_parser+analysis/artifact_facts 路径正斜杠归一化；③45d3f2be get_prompt 显式 output_dir 定位符 + safe_write Windows 文件锁重试；④0dcb63cc 测试侧 Windows 兼容修复（编码/symlink/分隔符/OKF 5 断言）；⑤bf88ab04 python.py 补漏；⑥145ffa1d 蒸馏笔记与任务记忆归档。全量 pytest 1902 passed / 0 failed，OKF 127/127。telemetry 与 .codebuddy/memory 按约定未提交。

### 2026-11-29 22:52 #jkom

2026-11-29 完成借鉴项目增量复检，报告写入 docs/借鉴项目增量复检-2026-11.md（未提交）。结论：推荐依次考虑 query_wiki 无损分页、MCP 调用元数据遥测、生成内容页内退化/异常膨胀检查；条件保留源码读取内容新鲜度、分享前本机路径脱敏、LLM UsageLedger、技能调用遥测、扫描预算。TeamAI 技能 stub、llm_wiki 续跑、OpenViking 队列、Graphiti/semantica 服务端机制均判定已有等价物或架构不同。本次只调研，不实现、不提交。

### 2026-11-30 07:32 #wpwx

用户批准《借鉴项目增量复检-2026-11》落地裁决：本轮仅实施三项推荐候选——query_wiki 无损分页、MCP 工具调用元数据遥测、页内退化质量检查；源码新鲜度、路径脱敏、成本台账、技能遥测、扫描预算五项继续按触发条件搁置。实施顺序为分页→遥测→退化检查，三个独立可回退切片，均先补测试。分页采用轻量 opaque cursor，cursor_stale 时 fail-open 返回首页；先统一候选过滤链并引入 (score desc, file asc) 稳定排序，再实现 cursor，golden retrieval baseline 变更纳入验收。工具遥测使用独立 tool_calls.jsonl，仅记录 tool、mode、outcome、duration、error_type 等封闭枚举元数据，不落参数、响应、代码或用户正文，已核查不会污染 aggregate_usage replay。退化检查第一版只做 lint warning 与 write-time advisory，不阻止写入；阈值不照搬 WeKnora，需先基于现有语料测误报。当前进入契约细节确认阶段，尚未授权写代码、提交或推送。

### 2026-11-30 07:35 #xbli

用户以“按推荐/继续”接受第二轮实施契约。分页：采用 keyset cursor，base64 JSON 含 v、fp、last_score、last_file；fp=index built_at+规范化查询/过滤参数指纹；cursor_stale 时 fail-open 返回首页；total_matched 在完整候选≤5000 时精确，否则 lower_bound 且 truncated=true；max_results 仍默认10/上限20，仅默认 query/search 路径适用，overview/by_file 不扩契约；golden baseline 可重生成，但必须先证明候选成员不变、只是同分排序确定化。遥测：per-user 独立 tool_calls.jsonl，仅 ts/user/t=tool_call/tool/mode/outcome/duration_ms/error_type 封闭枚举，不落参数、响应、代码、路径正文或用户文本；wiki_stats 默认增加轻量汇总，fail-open。退化检查：新增 page_degeneration，默认 warning、schema 可配置，不阻止写入；剥离 frontmatter/code/table/headings，检测 normalized paragraph/long sentence/short line 自重复，异常膨胀仅在有来源材料长度时启用；先在现有 wiki/notes 跑误报基线。write-time 复用 _depth_warnings/advisory。设计裁决追加到原报告，暂不新建 ADR。下一步需用户明确授权后才能开始编码；本轮仍未实施。

### 2026-11-30 08:29 #0f1a

用户明确回复“开始实施”，授权范围按 Q18 推荐执行：本轮仅实施第 1 个 query_wiki 分页切片，包括稳定排序、过滤链前移、keyset cursor、total_matched/has_more 语义、cursor_stale fail-open、相关测试、本地验证、golden baseline 成员不变证明与重生成、在 docs/借鉴项目增量复检-2026-11.md 追加落地状态。暂不实施 MCP 工具遥测和页内退化 lint，不提交、不推送。4 篇蒸馏草稿笔记仍保持 draft，未获逐篇确认。

### 2026-11-30 09:09 #ka3n

切片1（query_wiki 无损分页）已实施完成、本地验证通过、未提交未推送。契约：base64url 游标 {v,fp,g,s,f}；全序 (group asc, score desc, file asc)；过滤链前移到截断前 → total_matched 精确，超 _MAX_PAGED_CANDIDATES=5000 退化为下界(total_exact=false,truncated=true)；fp 含索引 built_at+归一化查询/过滤参数但**不含 max_results**（翻页可改页大小）；索引重建/查询形状变化 → cursor_stale=true 回第一页；非法游标返回 error；仅默认检索路径分页。改动：note_query.py(游标/候选过滤器/_RelatedLoader/响应字段+legacy 兜底分页)、wiki_search.py(page_mode/hydrate_candidates/search_index_fingerprint/稳定排序)、cache.py(AnalysisCache.search page_mode+hop group=1+批量 title/source)、registry.py(query_wiki schema 加 cursor，外科式插入，文件有并行会话脏改动)、新增 tests/test_query_pagination.py(11 用例)。验证：分页 11/11、相关 36 项通过；大范围回归 1963 通过/3 失败(test_latest_compat httpx Invalid port，与检索无关)；golden no drift；okf 122 通过/4 失败(既有 ingest/lint 断言)；ruff 全过、mypy 仅剩 6 条与 baseline 同类存量；MCP dispatch 端到端实测 5 篇 3 页无损翻完。报告已追加第九节落地裁决与实施状态。下一步：切片2(遥测)、切片3(页内退化检查)已设计但未授权；提交需单独授权。

### 2026-11-30 10:09 #y08q

切片2（MCP 调用遥测）已实施完成、验证通过、未提交未推送；用户已明确确认此前 5 篇草稿笔记全部转 stable（分页那篇带 test_ref 为 strong，其余 4 篇 plain confirm 为 weak）。切片2契约：每用户独立 `<uid>.tool_calls.jsonl`（沿用 telemetry/telemetry-local 目录模式），append-only；字段 ts,user,t=tool_call,tool,mode,outcome,duration_ms，非成功加 error_type；outcome∈success|timeout|error，error_type∈timeout|validation|handler_error|unknown；工具名白名单≤64，mode 仅 overview/directory/detail/check/by_file，其它折叠 other；绝不记录原始参数/响应/查询/代码/错误消息/用户文本。关键决策：不能并入文档事件流文件，因为 record_hit 会整文件 read-modify-write，高频遥测混入会拖垮命中路径；aggregate_usage 因 tool_call 无 doc 天然忽略。registry.dispatch 成功/_ToolTimeout/通用异常各记一次，未知工具/非法模式/参数型异常归 validation，其余 handler_error；写器与调用方双层 fail-open；输出目录只从显式 output_dir 或布局感知 repo_path 推导，归属不明跳过。wiki_stats 在空/正常两条路径都带 tool_calls 汇总（按工具、错误/超时、error_type、duration 总计/p50/p95），零事件不带段。验证：新增 15 用例全过；全量 1978 通过/3 失败/2 跳过（3 个失败仍为既有 test_latest_compat httpx Invalid port，与本次无关）；分页+遥测 26 项复测通过；golden no drift；okf 122 通过/4 失败（既有 ingest/lint 断言）；ruff 全过；mypy 4 条均有 baseline 同因存量。报告第九节已追加切片2实施状态；另产出一篇遥测设计决策草稿，待用户确认。下一步：切片3（页内退化检查）已设计但未授权；提交/推送需单独授权。

### 2026-11-30 10:33 #j52s

切片3（页内退化检查）已实施完成、验证通过、未提交未推送。新增 codewiki/src/page_degeneration.py 与 tests/test_page_degeneration.py(17 用例)；lint_wiki 注册 page_degeneration，扫描 wiki/ 与 schema module 目录，跳过系统文件/非审计目录；doc_writer 在 write/edit/undo 复用 depth_warnings 返回非阻断告警；registry 的 write/edit schema 增加 source_char_count(minimum 1)，中英文模板与 schema_generator 默认配置同步。算法：保留行号屏蔽 frontmatter/围栏/表格/标题，NFKC+casefold+仅字母数字归一化；重复段落≥200字符且≥5%，长句≥200且≥10%，短行忽略前8次后≥200且≥20%，无标点循环按64字符块第三次起计且≥512/占行>50%；异常增长仅已知正源长度时判定(>16000且>4x)。验证：专属17/17、相关78、team_layout 14/14；全量1995通过/3失败/2跳过，失败仍为既有 test_latest_compat httpx Invalid port；golden no drift；OKF 122通过/4既有失败；ruff/format/diff check通过；mypy 17条均有baseline同因存量；当前Wiki扫描0误报；MCP dispatch端到端确认lint检出repeated_paragraph且write返回abnormal_growth仍created。报告第九节已追加切片3实施状态。另产出页内退化设计决策草稿1篇，待用户逐篇确认；补蒸馏积压仍为2(子代理无MCP未执行)。三个切片均已完成；提交/推送需单独授权。

### 2026-11-30 11:01 #9dqv

本会话三切片 code-review 已完成（HEAD=6e9ada9，仅审本会话 hunk，未提交）。Standards：2 硬违规（新增英文注释/docstring/schema 描述违反中文闸门；capability-matrix lint 清单仍写27项而registry已30项）+3 判断项（note_query BM25/fallback 分页逻辑重复；page_degeneration 三类重复告警构造重复；_depth_warnings/depth_warnings 命名过窄）。Spec：游标解码未校验 fp/g；指纹仅 canonical JSON 而未做参数值归一化（语义需澄清）；hop 先按未加权分数排序再乘 authority/heat，破坏全序；hop 种子 direct[:max_results] 使改页大小改变候选集但不触发 stale；dispatch 在序列化前记 success 且不识别 handler JSON error，非法cursor被记成功、序列化失败可能双写；loop检测先删标点，带标点重复长行也会命中“无标点循环”。无 scope creep。下一步：等待用户决定是否修复及修复范围；未授权前不改代码、不提交/推送。

### 2026-12-03 10:09 #g7i4

完成未覆盖竞品六项调研（PorunC/CodeWiki、codealmanac、ai-doc-gen、AutoDocs、open-repo-wiki、autodoc），报告落盘 docs/未覆盖竞品六项调研报告-2026-12.md。核心结论：P0 借鉴两项——PorunC 的增量更新管线（git diff→受影响模块→局部重生成）与 AutoDocs 的 DAG 分层并行摘要（SCC 缩点+拓扑分层+依赖摘要注入）；P1 为 codealmanac 健康度视图驱动维护队列与 lite 模式；P2 为检索图扩展与 wiki 派生 agent 规则文件。open-repo-wiki 已归档、autodoc 停更两年，均不借。六项目无一具备知识飞轮能力，我们的差异化护城河确认。

### 2026-12-03 17:31 #0utk

wayfinder 地图已建：.scratch/competitor-adoption-2026-12/map.md，5 张决策票（01 跨模块 stale 传播、02 依赖摘要注入、03 健康度维护队列、04 lite 模式、05 宿主导并行）。Charting 裁决：Q1(b) 筛选+落地路径；Q2(b) P0/P1 开票、P2/P3 留雾区；Q3(c) 跨模块传播替代符号级传播（SQLite 缓存已覆盖符号级收益主体）；Q4(c) 摘要注入先行、05 票为后续并行协议设计。下一步：按 01→02→04→03→05 顺序逐票解决。

### 2026-12-03 19:25 #byi2

01 票（跨模块 stale 传播）设计定案并关闭：①触发条件=reason 区分制，牵连模块标 dependent_stale（区别于 changed_files/stale_page），宿主按 reason 排序；②传播深度=1 跳+父级联（复用 _parent_keys cascade），传递闭包不追、二跳靠 lint_wiki 兜底；③数据源=build_dependency_graph 落盘时顺带产出模块级聚合图 module_dependency_graph.json，build_plan 只消费聚合图；④执行语义=op extra 注入 triggered_by + triggered_by_changed_files，宿主聚焦检查引用而非全量重写；⑤测试=A→B→C fixture 单测 + 本仓真实 .meta 数据回放（传播覆盖率 ≤30% 防爆炸）。下一步：02 票（依赖摘要注入）。

### 2026-12-03 19:40 #29ze

02 票（依赖摘要注入）设计定案并关闭：①摘要为管线产物——generate_module_documentation 契约加 summary 字段（2-3 句 API 语义摘要），save 落盘 .meta/module_summaries.json；②工具内组装注入，摘要缺失降级为 crosslinks-only（渐进增强零破坏）；③双限预算：单模块 200 / 总 1500 token，超出按拓扑距离近依赖优先截断；④循环依赖零特殊处理——串行下先生成者摘要自然可被后生成者引用；⑤prompts.py 指引同步更新。下一步：04 票（lite 模式）。

### 2026-12-03 20:28 #ybhi

04 票（lite 模式）关闭（dropped）：代码核对推翻票的前提——analyze_repo 本身已无 LLM（analysis.py:4 docstring），PorunC 的 lite 成立是因为其管线内置 LLM，我们 LLM 外置架构下“跳过 LLM”是空集；CI diff 用现有确定性产物即可。唯一真缺口（目录聚类树作为聚类起点）转注 01 票。地图进度：01/02 设计定案关闭，04 dropped，剩 03 健康度队列、05 宿主导并行（02 已关，05 可毕业）。

### 2026-12-03 21:28 #f72y

03 票（健康度维护队列）设计定案并关闭：①交付形态=扩展 lint_wiki 返回加 maintenance_queue 字段（页面聚合+健康分排序+修复动作建议），不新建工具；②页面评分复用全局模型按页聚合（error -10/warning -3/info -1，与 wiki_lint.py:3223-3232 同构），维度加权留作后续调优；③修复动作=检查项静态映射（fix_action 模板与 _CHECK_RUNNERS 注册表同处定义）；④队列只建议不执行，lint 保持只读契约；⑤测试=fixture 单测+本仓 repowiki 真实回放。地图进度：01/02/03 设计定案关闭，04 dropped，剩 05 宿主导并行待毕业评估。

### 2026-12-03 21:39 #n2d4

05 票（宿主导并行）毕业评估后暂缓回雾区：02 落地前无实测数据支撑协议设计（违反「先实测再下结论」），再入场条件=01/02 实现落地后实测串行生成质量与耗时。设计上下文封存于票内。地图收整完毕：01/02/03 设计定案关闭、04 dropped、05 暂缓，地图 status=closed。下一步：三张定案票可拆实现工单进入排期（建议顺序 01→02→03，01 与 02 正交可并行）。

### 2026-12-04 11:47 #o7ki

特性价值复评（2026-12-04）：①01 跨模块 stale 传播降级回雾区——真实案例核查（note_query.py 分页切片属模块内变更，现有机制已覆盖）证伪“跨模块失真高频”假设，lint_wiki stale_refs/stale_evidence 已事后兜底，再入场条件=lint 实际报出跨模块失真案例；②02 依赖摘要注入维持 P0——高频（每次生成）+结构性口径漂移+双竞品验证；③03 健康度队列保留但瘦身——交付重点改为页面聚合队列+fix_action，健康分降为内部排序依据。当前可实施：02（P0）→03（P1）。

### 2026-12-04 16:09 #m9vf

02/03 票实现完成（2026-12-04）：①02 依赖摘要注入——write_doc_file 加 summary 参数落盘 .meta/module_summaries.json，get_processing_order 返回 dependency_summaries（组件 depends_on+模块树归属聚合，单模块 800/总 6000 字符预算），USER_PROMPT 加 DEPENDENCY_SUMMARIES 注入块，LEAF_SYSTEM_PROMPT WORKFLOW 教宿主产出 summary；②03 健康度维护队列——lint_wiki 返回加 maintenance_queue（按 file 聚合、健康分排序、14 个 check 的 fix_action 静态映射、repo 级 issue 归 <repo>）。测试 87 项全绿（含 22 项新增单测）。实现中修复一个自引入回归：_save_module_summary 插入时截断了 _record_page_manifest 的 job ledger 段导致 close_session 误报 degraded。

### 2026-12-04 18:09 #h0ok

OCR 审查完成（12/12 文件覆盖）：0 Critical/High、2 Medium（已修复：①_build_dependency_summaries 总预算改为 append 前检查+O(1) 累计，不再超出 6000 字符上限；②_index 归属语义加注释）、3 Low（保持现状：排序稳定性、非 module 页 summary 静默忽略、空 entries 防御）。修复后 22 项单测全绿。schema.yaml 等 repowiki 数据文件确认为上一会话 analyze_repo 重生成产物，非本次改动。02/03 票实现+审查+修复全部完成，可提交。

### 2026-12-04 21:32 #wsgc

02/03 票已提交并推送 origin/develop：6e629bfa（feat: 依赖摘要注入与健康度维护队列，10 文件 +637 行，含 22 项新单测）+ c814c9a5（docs: 竞品六项调研报告与 wayfinder 落地地图，9 文件 +461 行）。telemetry 与 repowiki 重生成产物未随提交（按惯例排除）。他山之石本轮工作全部闭环：调研→地图→复评→实现→审查→修复→提交。

### 2026-12-05 08:55 #694e

完成系列14公众号文章《一周五个版本——5.17.x更新全解读》（docs/articles/，2026-12-05），覆盖 5.17.0~5.17.4 五版本：八语言薄适配+六增量工具、setup 统一、检索分页+页内退化检查、reject/retire 拆分、依赖摘要注入+健康度维护队列。写作前核实了 git tag 边界、22 项新增单测、2096 全量用例、竞品项目名（修正了初稿误写的系列12交叉引用）。已用 humanizer-zh 润色。

### 2026-12-08 12:09 #wyj6

knowledge-wiki-se 调研完成（报告 docs/knowledge-wiki-se-调研报告-2026-12.md）：Anthropic knowledge-wiki 的自托管改造版，LLM 内置 + 文档语料路线。五阶段确定性管线（extract→resolve→analyze→organize→finalize），核心机制：CoW overlay 并发写隔离 + 确定性 union 合并（单写者直取/多写者 add-only）、citation 行级增量、worktree 隔离构建、弱模型 runner 护栏、checkpoint 断点续传、11 项 lint。借鉴裁决：1 项候选（overlay+合并 → 05 票雾区候选方案，再入场条件不变）；6 项已有等价物（索引检查=stale_refs、写收窄=write_guard、遥测、枚举校验、保护文件、stub 清理）；6 项架构/领域证伪（runner 护栏、citation 增量、worktree 发布、checkpoint、多格式预处理、resolve 阶段）。地图 map.md 已同步增补 05 票备注。

### 2026-12-20 19:46 #xt3u

文档导入诚实性 P0-P3 全部实施完成（全量测试 2152 通过）：P0 扫描件 PDF 闸门（40字/页判据 + allow_scan 确认参数）；P1 sidecar 溯源 frontmatter（复用 inject_okf_frontmatter，convert_status/lost_content 折叠进 metadata）；P2 白名单扩容 .pptx/.msg（eml 无 markitdown 转换器不承诺）；P3 citation 反查（_find_citing_pages，retract remove_refs 与 overwrite 两触发点返回 affected_pages）。测试 tests/test_source_honesty.py 14 项，设计方案已更新为已实施状态。

### 2026-12-21 09:54 #g2yy

Code review 三项修复完成（allow_scan 补 schema、sample 遍历 patterns、文档对齐）。OCR 委托评审发现 1 medium：P0 闸门未覆盖 empty_output 场景（空文本扫描件不触发闸门仍静默导入），A=纳入闸门（改既有 fail-open 行为）/ B=附加提示语（轻量），待用户决策；1 low：schema.yaml 488 行行尾符噪声（提交时还原）。补蒸馏产出 2 条草稿待确认：P0-P3 实施落地 decision（含两处偏离原裁决：P1 复用 inject_okf_frontmatter、P2 只加 pptx/msg）+ 去重抑制吞修正 pitfall。

### 2026-12-21 18:53 #y74x

完成 Anthropic 官方 knowledge-wiki（claude-quickstarts/managed-agents/knowledge-wiki）源码级调研：1 Lead（Sonnet 5.5，只读 glob/read，不碰原文不写 wiki）+ 4 Worker（Haiku 5.5：extractor/resolver/analyzer/organizer）动态工作流，五阶段 Extract→Resolve→Analyze→Organize→Report；抽取失败重试 1 次再败即中止整库（防残缺 wiki）；/​_schema.md 种子规则（entities/relations/metrics/open_questions 四目录，8 类实体，slug 规则，单写者规则防并发覆盖）；冲突不覆盖写 CONFLICT 双源并排、被替代值写 was X until <date>；analyzer 写后回读校验最多 3 轮；organizer 单线程合并重复页留 MOVED TO 存根；确定性收尾 sweep_stubs()+wiki_lint()；成本：core 档 8 份 SEC 文件 2.8MB 建库 23 分钟 $16（基准均值 $19），Haiku 查 wiki vs Sonnet 搜原文约 1/15 单答成本、约 240 问回本；已知限制：热点实体页约 5% 并发写丢失、store 单文件 100KB 上限。与 CodeWiki 差异：它是「一次性建库+只读问答」模式，无增量、无确认闸门、绑定 Claude Managed Agents Beta。文章还介绍了作者自部署魔改版 knowledge-wiki-se（OpenAI 兼容接口+本地 Git+asyncio 状态机+CoW overlay 治并发写丢失），此前 2026-12-20 已单独调研过该仓库。

### 2026-12-22 08:57 #9u5f

knowledge-wiki 调研收尾：①借鉴裁决完成——唯一采纳「导入内容是数据不是指令」注入防护（蒸馏读 raw、ingest_source 消化外部文档两个口子，落点 prompts.py 蒸馏规范与 ingest 工作流提示各加一句，待用户拍板实施）；其余候选（抽取失败即中止/单写者规则/economics 成本核算/分层提示词/CONFLICT 留痕/sweep+lint 收尾）经代码核对均为不借（语义不匹配或已有等价物），5% 写丢失显式权衡披露留档 deferred。②系列文章 15 已写完落盘 docs/articles/CodeWiki-Plus系列15：Anthropic开源knowledge-wiki——一次性建库的经济学.md（叙事式：8 份 SEC 文件当主角走五道门，含与 CodeWiki-Plus 八维对比表，风格检查 PASS），版本锚点 claude-quickstarts@9089c6a。③调研草稿笔记（2026-12-21-anthropic-knowledge-wiki-源码调研…）仍待确认。

### 2026-12-22 09:35 #u9r0

系列文章 15 对比节重写：用户指出对比维度不对——knowledge-wiki 应与 CodeWiki-Plus 的文档导入（ingest_source）+检索（query_wiki）链路对比，而非整个知识飞轮。已重写第九节：八环节对比表（消化方式/失败语义/溯源粒度/冲突处理/检索模型/语料退役/格式覆盖/成本模型），新增两段分析（质量哲学分歧：信任工程 vs 信任闸门；检索模型差异：预计算导航 vs BM25 渐进披露），借鉴裁决保留但措辞改为文档链路口径。风格检查 PASS。

### 2026-12-22 10:33 #dup5

系列 15 配图：mermaid 流程图改为 diagram-design 技能重绘——Architecture 类型、doc-inline 960×600、balanced 细节、默认浅色皮肤，产物 docs/articles/series15-knowledge-wiki-pipeline.html + .png（1920×1202），self_check 通过，文章内 mermaid 块已替换为图片引用，style_check PASS。
