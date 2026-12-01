## 早期记忆（摘要）

**竞品调研（定案）：** GitHub 类似项目分三层——直接竞品 TencentDB Agent Memory（重点盯防）；理念源头 Karpathy LLM Wiki 家族；通用记忆中间件 mem0/Letta/Zep/Cognee（设计参考）。腾讯云 Harness 文章三项借鉴全部不立项：PreToolUse 硬拦截→absorbed（claude-mem v13 反证 DENY 已被行业放弃，既有 P2-2 软闸门已覆盖）；等待 skill→deferred 归「发版本」线；close-loop→excluded 超产品边界。仅采纳「不在中间任何一步静默停下」写作原则。不借 Obsidian vault+REST，不做全量衰减高频扫描。

**Prompt 正文原则（定案）：** 渲染正文只描述当前实现，不引用 ADR 编号/设计文档地址/历史决策变动；Python 源码注释里的 ADR 指针保留供维护者溯源。

**Windows 闪窗修复：** 根因是 IDE 无控制台拉起 MCP server，git 子进程新分配控制台闪现。git_sync.py windows_creationflags()（CREATE_NO_WINDOW|CREATE_NEW_PROCESS_GROUP）覆盖 run_git_bounded 及 config/doc_writer/note_query/workspace_bootstrap 4 处；需重启 MCP server 生效。

**ingest_source 格式机制（ADR-0018 定案）：** 官方口径 PDF/MD/DOCX/HTML/XLSX；_CONVERTIBLE_SUFFIXES={.pdf,.docx,.xlsx}（pptx/epub 未验证不承诺）。markitdown sidecar：原始文件无条件保留；ingest 一次性转换、版本去重门前纯内存完成，存 raw/sources/<name>.converted.md；[convert] 未装 fail-open；convert_error 三分类；sidecar 随 auto_push 入库；跨格式 version_sibling 门基于转换文本指纹；retract 把 sidecar 一并移 .trash。

**任务管理接线修复（2026-09-29）：** init-wiki/init-workspace 答「否」失效根因是命令薄壳不注入开关参数。定案维持 opt-out，双通道修复：薄壳 _SWITCH_HINTS/_switch_block 映射指引 + 渲染正文用户意愿闸门句；sync-commands 升为必做。

**Qoder CN 适配（2026-09-30/10-05）：** ① SessionStart hook 弹框按宿主分支——.qoder 走 AskUserQuestion（options 硬上限 4、硬下限 2：最近 3 个 active 任务 + 跳过，0 任务补「新建任务」，其余写正文由「其他」承接；label 撞车逐步延长，header 限 12），其他宿主保持 ask_followup_question 一框列全；② .index.json 损坏/为空时回退扫 tasks/*/task.md frontmatter；③ 实测 Qoder CN 读项目级 .qoder/，同一项目 .qoder/ 被 5 个同源目录共用 → install-hooks --ide qoder 装一次全版本受益。

**hook 解释器口径（2026-10-08 定案）：** 三个 hook 命令固定 `python3 X || python X` 双解释器回退（快照口径导致换机反复 exit 127）。安全前提：hook 脚本 fail-open 恒返回 0，`||` 不会二次执行。踩坑：常量从 f-string 改普通字符串时误留 {{ide}}}}，.format() 还原为字面花括号 → 正则失配 13 条测试失败。

**get_prompt 工作流名缺口修复（2026-10-03）：** _WORKFLOW_PROMPTS 提到 prompts.py 模块级成为工作流名→渲染函数唯一真源；handle_get_prompt 接住 name 别名 + kebab/camel 写法，prompt_type enum 自动生成（46 项）；工作流分支平铺参数全量转发进 params（修掉静默丢弃 Medium 缺陷）。已提交 develop 并推送（81c5004）。

**user_id 漂移修复（2026-10-10）：** 新链 CODEWIKI_USER > 仓库本地身份钉 repowiki/.meta/user_id（gitignored）> git user.email > user.name > 机器缓存 > os.getlogin() > local；只有 git 当场验证过的身份允许写钉/写缓存（用户定案「git 优先于缓存」，防退化通道写错的缓存身份重新钉回克隆）。读钉时净化防路径分隔符。6 处调用点全传 output_dir。真机验证 user=iamwangbao-163-com, user_source=pin；Administrator 分片降为他人层。旧 MCP 服务进程缓存旧模块，新代码需 /mcp reload 才生效。待批准：D 存量合并（Administrator.md 4.5KB 并入正主分片）与 %USERPROFILE%\.codewiki_user_id 残留清理。

**记忆压缩机制（2026-10-09/10-10 定案）：** red 档不内联待压条目正文，携带 compaction_action 轻指令，异步子代理自己 prepare→写摘要→submit，直写无需用户确认（archive 可回溯）。真机复跑暴露两个落盘缺陷已修：① submit 总是前置「早期记忆摘要」标题而 existing_summary 自带该标题，子代理整段粘回致标题重复——task_manager.py submit 分支加净化（caller 摘要以该标题开头则剥掉，与读侧 :299/:783 同口径）；② 摘要正文含三级子标题被解析器当条目切走（热层虚高 21 条）——compaction_action 配方已补「existing_summary 是素材不是正文，摘要正文不得含二级/三级标题行」。新增测试 test_compact_submit_does_not_double_the_summary_heading，71 passed，ruff 干净。遗留（不修自愈）：磁盘热层仍有历史重复标题 + 误当条目块，21 条 < 40 阈值无法再 submit，下次真正触发压缩时整体重写自然归位。「2026-08-26 会话蒸馏完成」双份是 HEAD 旧重复（近重复检查上线前沉积），非压缩造成。MCP 服务进程缓存旧模块，净化逻辑需 /mcp reload 生效。

**遗留待办：** ① MCP 工具面裁剪开关（CODEWIKI_TOOLS=core + registry filter）存档不实施；② distill-worker 加 model 字段待用户决定；③ 全仓 15+ 条旧草稿与 telemetry 6 个历史身份分片未处置；④ source_ingest.py:321 _convert_to_markdown 空壳被 :333 同名遮蔽（零运行时影响）；⑤ GLOSSARY.md 软链接在 Windows 无开发者模式时退化为普通文件；⑥ 可选深扒 TencentDB Agent Memory 逐点对比；⑦ user_id 修复 D 阶段存量合并与残留清理待批准。

> 原文归档于 memories-archive/iamwangbao-163-com.md，截至 2026-12-01，共 1 条。

### 2026-10-10 17:56 #1sfq

D + 草稿处置完成，但压缩那一段的结论需修正（2026-10-10，supersedes #zb6u）：①D1/D2 均已完成并实测——`memories/Administrator.md` 7 条经 `locked_rmw` 原样并入正主分片后删文件（备份 .scratch/shard-backup-Administrator-*.md，git 索引已记 D）；`%USERPROFILE%/.codewiki_user_id`（内容 Administrator）备份后删——机理：`_USER_ID_CACHE_PATH` 在 **import 期**由 `APPDATA or expanduser(~)` 定死（config.py:220），两条通道以不同进程环境初始化就会读写两个不同文件，这就是同机双身份的物理形态；healthy/无钉/degraded/MCP 四格均 `iamwangbao-163-com`（pin / git-email / pin / pin）。②四条草稿全部 confirm_note(strong, evidence=test_ref)，逐条对码核实过；我自己写错的假测试名已改回真实的 `tests/test_source_convert.py::test_convertible_suffixes`。③压缩腿：第二轮 compressed 1 / kept 20 / memories_total 20，磁盘实测单一摘要标题、摘要正文无标题行——**但「泄入摘要的 ### 块已自然归位」那句错了**：那个 `### 本轮追加压缩（截至 2026-10-05…）` 块仍在热层（现 :92），与两份重复的 `### 2026-08-26 会话蒸馏完成` 一起成为**永不可压的死重**：`entry_sort_key`（store.py:327）把无时间戳条目排到最后（(1,"")），而 `_split_compaction` 只从最旧端取 compress，所以无日期条目永远落在 keep 窗口内——后果是分片卡在 27391B > 24576B 字节线上，每追加一条就立刻重新触发一次只能吞 1 条真日期的压缩（抖动）。待批准的两个动作：（一）`_split_compaction` 把无日期条目提到 superseded 之后、有日期条目之前优先 compress（语义变化：keep 窗口成员判定不再纯按时间）；（二）一次性用 locked_rmw 将现存三块无日期死重先归档再从热层 dropping。另：archive 里同一时间戳标题最多重复 10 次（历史 legacy 收敛反复重归档，append-only 设计容忍），本轮未动。全仓仍有 15 条更旧草稿（09-20×9、09-21×2、09-22/10-05/10-09 各若干）与 telemetry 6 个历史身份分片未处置；`source_ingest.py:321` 只有 docstring 的 `_convert_to_markdown` 空壳被 :333 同名遮蔽（未修，零运行时影响）。工作区全部未提交；本轮代码改动需 /mcp reload 才对 MCP 通道生效。

### 2026-10-10 18:16 #mrvt

OCR 委托评审完成（2026-10-10，工作区 13 个可审文件，覆盖率 13/13=100%，未做任何修改——用户只要求「审查代码」）。发现 1 中 2 低：①**Medium/bug**：压缩派发指令缺 repo_path——`task_manager.py:1164 _compaction_action(task_id)` 的三步配方和 `prompts.py:1381` 步骤 6 的示例调用都只带 task_id，而 `handle_compact_task_memories:1260-1265` 在无 session 且无 repo_path 时直接返回 `repo_path is required` 错误；异步子代理是全新上下文、唯一信息来源就是这条指令，按字面执行必失败（本轮我自己派发时是手工补的 repo_path，即旁证）。修法：`_compaction_action(output_dir, task_id)` 带上仓库根（output_dir.parent），配方写 `repo_path=<仓库根>`，prompts.py 用现成的 `{repo_path}` 插值同步。②Low：`config.py:226-233` `_read_user_id_cache` docstring 仍称「避免每次冷启动跑 git 子进程」，新链路里缓存已降到 git 之后（只在 git 不可用时兜底），注释与行为矛盾。③Low（未复现，需确认）：`ide_config.py:142-147` 的 `python3 X || python X`——Windows 上 python3 若命中 Microsoft Store 执行别名，横幅走 stdout 且非零退出，UserPromptSubmit 分支（stdout 被宿主机器解析）会拼接噪声；本机根本无 python3 故无法复现。核验通过的点：三个 JSON 的 9 处 command 与常量逐字一致（不产生重复注册）；.gitignore 的 repowiki/.meta/user_id 与 gitignore_entries() 生成式一致且 check-ignore 命中；删掉的 _resolve_python_cmd/_PYTHON_CMD 全仓无残留、os/shutil 非死导入；_relative_hook_suffix 与 _is_codewiki_prompt_cmd 对新命令仍能识别并迁移历史条目；task_manager 引用的 SUMMARY_HEADING/_COMPACTION_* 常量全部存在（不会 NameError），_prepare_compaction_payload 仍被 :1297 使用（非死代码）；全仓已无 user_id() 无参调用点。越界提示（md 不在 OCR 范围）：docs/任务记忆退役与写入检查设计方案.md:23 仍写内联 compaction_work 与旧行号。

### 2026-10-12 11:09 #fho7

提交完成（2026-10-10，用户批准「先修 Medium 再提交」+「按主题拆 3 个提交」）：develop 上三个本地提交，**未推送**。f285ec2 feat: 压缩免确认异步派发 + 身份解析接仓库本地钉（17 files，+542/-178：9 个 codewiki py + 4 tests + 3 宿主 settings + .gitignore）；2a06db6 docs: 设计文档同步口径（8 files：CONTEXT/README + 6 个设计文档）；65a7a66 chore(repowiki): 知识沉淀（15 files，含6 条新 note 入库、memories/Administrator.md 删除）。提交前提交后实证：ruff check/format 全干净；两个相关测试文件 71 passed；全量 pytest 1244 passed / 2 skipped（12m28s，exit 0）——skip 数比早前记录多 1，但在我未改动的文件里（这两个文件本次 0 skip）。Medium 修法落地：_compaction_action(task_id, repo_path) 把调用方自己的 repo_path 回显进配方①③两处 + 一句「子代理无会话上下文」说明，prompts 步骤 6 用 {repo_path} 插值同步，测试加 4 条断言钉住。遗留未入库（等用户点头）：uv.lock +879/-3（markitdown 可选依赖 43 个包的补锁，pyproject 未变，建议单独 chore 提交便于单独 revert）；.scratch/ 47 个未忽略的一次性发布脚本与结果文件（含两份身份备份）——选项是删或加 .gitignore 规则；docs/articles/终结篇.md + images/ 约 20 张图（更早遗留）；repowiki/conversations/ 3 个未蒸馏 raw。代码改动需用户 /mcp reload 才在 MCP 通道生效。

### 2026-10-12 11:25 #is5r

遗留两项已按用户口径处置（2026-10-12）：dfb88b3 chore: .gitignore 忽略 .scratch **顶层散文件**——不能整目录忽略！本仓约定 .scratch/<feature>/issues/*.md 是内部工单区呓 18 个文件已跟踪，故规则为 `.scratch/*` + 反选 `!.scratch/*/`（磁盘已验：18 个工单文件不受影响、子目录新建文件仍显示未跟踪、顶层 47 个 ?? 归 0）。e3ec267 chore: uv.lock 补齐 markitdown 可选 extra 的 43 个传递依赖（pyproject 未变）。develop 现共 5 个本地提交未推送。工作区仍剩 3 个 repowiki 待提交项：子代理派发自包含草稿（**待用户 confirm/reject，确认前不入库**）、#fho7 后的分片增量、wiki log。

### 2026-10-12 11:26 #26g3

收尾（2026-10-12）：上一条 #is5r 里“待提交 3 项”已按用户「提交」入库——子代理派发自包含 lesson 草稿仍为 status: draft（文件入库不等于晋升，待用户 confirm/reject）、任务分片含 #fho7/#is5r 本轮新增、wiki log 同步。commit 后 develop 共 6 个本地提交未推送；工作区只剩 3 个未跟踪 raw 对话与 docs/articles 终结篇旧遗留（都按用户口径不动）。

### 2026-10-12 11:34 #nqvc

本轮 OCR 委托评审闭环已推送：6 个提交（f285ec2..99e4ec0）push 到 origin/develop（81c5004..99e4ec0，fast-forward），Medium 缺陷「压缩派发指令缺 repo_path」的修复随之上线；工作区已跟踪改动归 0，未跟踪仅剩 3 个 repowiki/conversations raw 暂存件。另记一笔待决事项：未跟踪的 docs/articles/CodeWiki-Plus终结篇….md、docs/articles/images/、根目录 vibe_images/ 于 2026-10-12 11:24 被移入 Windows 回收站（非 git 动作，git 从未跟踪过这三者，IDE 本地历史零命中），回收站里仍在、可整件还原，是否恢复待用户决定。

### 2026-10-26 10:25 #nyek

2026-10-26：ADR-0020 P1-3 算子计划链路已实现并通过聚焦测试；随后按 incremental-update 工作流完成 Wiki 增量更新，KnowledgeStore / MCP_Tools_DocWriter / MCP_Tools_Knowledge / MCP_Tools_Quality / MCP_Tools_Workspace 五页重写并重打整文件证据，lint_wiki(stale_refs+stale_evidence) 0 issue，close_session 后 job=done。下一步：提交并推送这批代码+Wiki 变更；另有 13 条 draft 笔记待用户确认后再 batch_set_status 提升。

### 2026-10-26 10:26 #7ss1

2026-10-26：ADR-0020 P1-3 代码 + 增量 Wiki 变更已提交并推送 develop（提交 d561097，rebase 到远程 5.16.3 之后；冲突仅 telemetry/log 追加区，按双方并集解决）。提交前 68 项聚焦测试全过，lint_wiki(stale_refs+stale_evidence) 0 issue，job=done。遗留：repowiki/wiki/reading-guide.md 被重生成成英文版（与中文产出闸门冲突），有意未纳入提交，留待定夺；另有 13 条 draft 笔记待确认。

### 2026-10-28 19:38 #ow41

## SessionEnd capture 长路径修复（2026-10-28）

- **根因**：CodeBuddy IDE transcript 存储路径含 3 段 UUID，messages/<id>.json 达 261+ 字符，超 Windows 260 MAX_PATH；index.json（225 字符）可读而消息文件 stat 全失败 → `_try_expand_codebuddy_index` 展开为空 → capture 报「no usable turns」→ raw/ 始终为空。hook_capture.log 10-23 至 10-28 共 5 条记录证实。
- **修复**：`codewiki/mcp/_ide_hook.py` 新增 `_win_long_path()` helper（Windows 下给绝对路径加 `\\?\` 前缀，UNC 转 `\\?\UNC\`，非 Windows no-op），在 `_load_transcript` 入口单点应用，下游 messages/ 拼接自动继承前缀。本仓即包源码仓，源头修所有 Windows 用户受益，不依赖用户机管理员权限。
- **验证**：聚焦测试 40 passed（含 2 个新回归测试：`test_win_long_path_unit`、`test_expand_codebuddy_index_long_path`）；ruff check/format 干净；mypy 干净；真机验证——用真实 CodeBuddy 会话（index 232 字符、消息文件 269 字符）修复前必返 None，修复后成功展开 14 轮对话。
- **未做**：方案 A（系统 LongPathsEnabled=1）未执行，作为用户本机可选缓解；改动未提交。

### 2026-10-28 22:04 #m0ix

## v5.16.5 发版完成（2026-10-28）

- **发布内容**：MAX_PATH 修复（fix 5ce63ae）+ 版本 bump（82c2a02）+ CI retrigger 空 commit（c45b4cb），PR #45 合并，merge commit 9e53173，tag v5.16.5 打在 merge commit 上。
- **PyPI**：uv publish 一次成功（TLS 干扰本次未复现，未走 curl.exe 绕法），5.16.5 双产物已核对（whl 1056171 / sdist 18299768）。
- **新踩坑**：① CI「Collect changed Python files」步骤用 `github.event.pull_request.base.sha`，force-push 后 diff range 失效导致 Lint job 失败（不是 lint 本身问题）——绕法是补空 commit 重新触发；② 本地 ruff format --check 干净 ≠ CI 干净，CI 是对 changed files 跑的，本地需同口径验证；③ soft reset 重拆 commit 时 `git add` 不会移除已暂存项，必须显式 `git restore --staged` 排除文件。
- **待办**：CI diff-range 对 force-push 脆弱是 workflow 缺陷，可考虑后续修（用 merge-base 或 PR 事件重算）。

### 2026-10-30 11:01 #buiv

## 技能 name 语言感知改造（2026-10-30，已实施未提交）

- **定案**：ADR-0019 决策 3 修订——原前提「skill name 必须 ASCII slug」被实测推翻（codebuddy/trae 均可识别中文 frontmatter name）。目录名恒为 `codewiki-<kebab>` 不变（prune 口径/git 历史/文档引用的稳定锚点）；frontmatter `name` 语言感知：zh 用 `codewiki-<中文标题>`（如 `codewiki-初始化单仓Wiki工作区`），en 保持 `codewiki-<kebab>`；`get_prompt(name=...)` 调用块恒英文 kebab（MCP 标识符不本地化）；触发提示 `/<skill_name>` 跟随本地化 name。
- **改动**：sync_skills.py 新增 `_localized_skill_name()` + docstring 修订；静态资产 SKILL.zh.md name 改中文（`codewiki-一键安装或升级CodeWiki并接线当前项目`）；ADR-0019 决策 3 加修订记录；test_sync_skills.py 5 处断言改写 + 2 个新测试；本仓三宿主技能文件已重生成（24 stubs × 3 hosts）。
- **验证**：test_sync_skills + test_setup + test_i18n 共 65 passed / 1 skipped；ruff check/format 干净。
- **行为变更**：zh 用户技能触发词从 `/codewiki-<kebab>` 变为 `/codewiki-<中文标题>`（无 CHANGELOG 文件，说明并入 ADR 修订记录）。
- **待办**：改动未提交；qoder 宿主未实测中文 name（渐进策略，未验证宿主出问题再回退）。

### 2026-10-31 09:39 #x88n

## skill-creator 技能包脚本资产通道定案（2026-10-30/31 grill）

- **背景**：内网用户编译 linseer-preset-multimodal-asset 技能时，正文照搬笔记里的本机脚本名（hf_download.py / zip_assets.py，G:\models 本地工具），技能不可移植。
- **定案（Q1-Q15）**：submit report.skills[] 新增可选 scripts[]=[{filename,content}]，agent 显式传入（不做工作区路径抓取）；落盘 skills/<name>/scripts/ 扁平目录（filename 拒路径分隔符/../空白，先拒原始串再规范化）；updated 全量替换（区别于 source_refs 只增不减）；引用提取认规范写法 scripts/xxx.py + 裸文件名，扩展名白名单 .py/.sh/.ps1/.js/.ts/.rb/.pl；严重级拆分：规范写法缺文件=submit error，裸名缺文件=lint warning；脚本内容过敏感串扫描（绝对路径/密钥）命中拒收；漂移哈希扩展覆盖 scripts 全部文件内容；install 先清空生效区 scripts/ 再复制；retire 删生效区整个技能目录（顺带修现状只删单文件的残留缺陷）；lint 加孤儿脚本 warning；不设大小/数量限制（用户定案，靠 8KB 正文上限间接约束）；不做通用 assets/、子目录、文件侧通道。
- **下一步**：to-spec 流程发布 GitHub Issue（ready-for-agent），测试接缝复用 tests/test_skill_creator.py 的 _call handler 直调 + test_skill_pages.py lint 模式，无新接缝。

### 2026-10-31 15:56 #hpa3

Issue #47（skill-creator 技能包 scripts/ 资产通道）已实现并交付 PR #48（ready for review，base main，closing #47）。4 commits：fcabb39 submit scripts[] 通道（校验 5 规则 + 全量替换落盘 + _extract_script_refs 单点）、a75ca30 install 清空再复制/retire 目录级删除/_normalized_hash 扩展覆盖脚本、d63bfd7 lint 两条 warning（unresolved_script_ref/unreferenced_script）、9daad95 code-review 修复（unresolved_script_ref 回归 spec 严重级拆分只报裸名、_write_scripts 改 rmtree 整目录替换、拒纯点文件名）。验证：全量 1378 passed/2 skipped，okf 契约 120/6 与已知基线一致，ruff 干净。决策记录：unresolved_script_ref 只报裸名引用（规范写法缺文件归 submit error 层，lint 不重复）；空 scripts[] 现删除整个 scripts/ 目录（与 install 侧语义对齐）。下一步：等 PR review 合并；worktree t01/t02/t03 清理动作被用户跳过（保留在 d:\repos\cw-wt\）。

### 2026-11-02 11:02 #52y6

PR #48 二轮 code-review 复审通过：上轮 3 项修复确认到位；新发现多点文件名 bug（my.tool.py 过校验但提取器 _SCRIPT_STEM 不含点、永远无法构成引用→lint 误报孤儿），修复=a6352f0：_SCRIPT_FILENAME_RE 收紧为 [A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+)? 单扩展点，校验字符集与提取器 stem 对齐，51 passed。决策：选「收紧校验」而非「放宽提取器」——宁缺勿滥，保持提取正则不动的回归风险最小。PR 现 5 commits 可合，等用户合并。

### 2026-11-03 09:01 #yv02

用 mattpocock retro 框架对本品做了一轮体检（2026-11-03，未改任何文件）：①护栏静默失效——CI 的 okf_regression_test 仍 continue-on-error 且有 6 条断言落后产品变更（AGENTS.md 载明），mypy 也 continue-on-error，handler 契约实际无硬门；②.pre-commit-config.yaml 存在但本机 .git/hooks/pre-commit 未安装，Agent 直接 commit 不走钩子；③工具面税实测 53 个工具、tools/list 载荷 94632 字符（description 43852），单 query_wiki 5838；④无 CODING_STANDARDS.md，机械型规则散在 AGENTS.md/Doctrine 里、未下沉为确定性检查；⑤AGENTS.md 任务记忆段与 SessionStart 注入重复，属 no-op 候选。按 retro 判据的建议形态：①②修接线而非写规则，④机械型转 linter/CI 规则。待用户决定是否立项。另：记忆压缩抖动未处理（无时间戳死重条目使字节阈值卡线，热层 29665B > 24576B）。

### 2026-11-30 19:23 #0hft

全量测试通过（2026-11-30，feat/codewiki-upstream-b1-b5-c2-c3 分支，含统一 setup 重构 3 提交）：全量 pytest 1938 passed / 12 skipped / 0 failed（11m07s，exit 0）；MCP handler 契约测试 okf_regression_test.py 127 通过 / 0 失败——此前基线为 120/6（6 条断言落后产品变更且 CI continue-on-error），本轮全绿说明落后断言已修复，CI 可考虑移除 continue-on-error。同轮完成记忆压缩：8 条归档，热层 20 条。

### 2026-12-01 09:29 #6t18

架构深化实施（improve-codebase-architecture 扫描后落地）：①路径归一化 seam 已完成——新建 codewiki/src/be/dependency_analyzer/utils/repo_paths.py 的 repo_relative_path()（realpath+relpath+posix 归一化统一），16 个语言分析器 + 5 个 route extractor 全部迁移，修复了 kotlin/java/csharp/cpp/c/php 六分析器缺正斜杠归一化、route_extractors 相对 CWD 计算（连 repo_path 都不传）两个真实 bug；extractor 签名统一加 repo_path 参数，RouteExtractor 类型别名改 4 参。②语言分析器注册表已完成——新建 analyzers/registry.py（AnalyzerContext dataclass + 17 语言工厂注册表），call_graph_analyzer 的 17 分支 elif 链与 17 个样板方法删除，收敛为 _analyze_with() 单入口；lean 异常上抛契约保留（language=='lean' 时 re-raise）。③wiki_lint 检查注册表已完成——_LintContext + _CHECK_RUNNERS 27 项注册，handle_lint_wint 的 27 个连续 if 收敛为循环，检查函数原地未动（测试 import 不受影响）。⑤task_manager 前奏样板已完成——@_task_handler 装饰器统一注入 session/output_dir，10 个 handler 迁移。验证：分析器回归 343 passed、lint 测试 120 passed、task 测试 112 passed、okf 契约 127 通过 0 失败、ruff 干净。未做：④registry.py 3509 行 schema/dispatch 拆分（改动面最大，涉及 126 项 schema 移动，建议单独 PR）。测试新增 tests/test_dependency_paths.py（8 项行为矩阵）。

### 本轮追加压缩（截至 2026-10-05，原文归档于 memories-archive/iamwangbao-163-com.md）

**auto_push 链路（核心事实，codewiki/src/git_sync.py）：**
- 核心逻辑 auto_push()：_resolve_auto_push 读 schema.yaml conventions.git_sync.auto_push（默认 False，本仓库已开 true）；auto_push 开启时 auto_stage 自动失效（互斥）。
- 执行顺序：暂存区守卫 → git add -A 只暂存 repowiki/ 子树 → unstage .lck → 用仓库现有 git 身份 commit（message 前缀 codewiki:）→ 无 upstream 则跳过推送保留本地提交 → push 失败走 fetch+rebase 重试≤5 次（冲突 abort），永不 force-push/reset，失败保留本地提交下次搭载（D12 失败契约）。
- 触发锚点两类：handler 自带（close_session/capture_conversation/distill_conversation/batch_ingest/ingest_note/write_doc_file）+ registry.py _PUSH_ON_WRITE 的 12 个工具由 dispatch() 经 auto_push_into_result 统一收口；batch_ingest 用 defer_push() 抑制子项推送、批边界只推一次。

**auto_push 预暂存守卫重构（已定案）：**
- 根因：原守卫在暂存区存在用户手动 add 的任何内容时整体中止 auto_push，导致频繁静默跳过（用户反馈「经常没提交推送」）；force-push 诉求被否决（D10「永不 force」，改写远端历史危及他人提交）。
- 修复：改为路径限定提交 `git commit -m msg -- <repowiki/>`，只提交知识子树；用户暂存的业务文件留在暂存区、不被卷入也不阻塞同步；子树内用户暂存的知识内容随行（已接受）。相关测试改写通过（12+11）；MCP server 需重启生效。

**get_prompt 工具通道 OCR 评审（条目 #scvp，已被 #b0tu supersede，结论以热层为准）：**
- 第三轮委托评审 13/13 文件全覆盖，4 条发现均确认并已修。最关键（Medium）：workflow 分支最初只把平铺的 repo_path/workspace_path 转给构建器，其余平铺参数（action/url/name 等）被静默丢弃（静默错路）；修复为 `_workflow_params()`（prompt_server.py:364）平铺全量转发（工具 plumbing 键除外）+ 嵌套优先，且 `prompt_type` 已作标识符时把 `name` 归还构建器（remove-workspace-repo 必填参数正是 name）。
- 三条 Low 教训：arguments/variables 非 dict 时在 try 外抛栈（改 isinstance 逐项合并）；新增错误字符串须与同文件既有英文报错（`Unknown prompt_type`）同构，不留中文运行时字符串；断言涉及路径的测试硬编码 `/tmp/...` 在 Windows（_resolve_path 走 normpath）必红，须用 os.path.join(os.getcwd(), …)。真机 stdio 三路径复验全绿，全量 pytest 1237 passed/1 skipped，ruff 干净；当时未提交。

> 原文归档于 memories-archive/iamwangbao-163-com.md，截至 2026-10-10，共 3 条。

### 2026-08-26 会话蒸馏完成（4 条 raw 对话 → 6 条 stable 笔记）

- 输入：repowiki/raw/ 下 4 条 raw（主体为「变更评估与代码评审」144 轮长对话）
- 结果：6 条 store + 2 条 skip（与 2026-08-25 已有 stable 笔记重复）+ 2 条无知识（SessionEnd 信封、命令重复），均已清理/归档
- 6 条确认 stable 笔记：query_wiki 全量重建索引、type-filter 单值精确匹配、analyze-repo 并行时序竞态、load-project-checklist 静默回退、changed-components 行区间近似、read-versioned-lines untracked 空列表
- 待办：aggregation_hint 提示 consolidate_notes（58 条确认、阈值 10）与 refresh_doctrine（阈值 25）到期，已询问用户，待用户决定是否执行

### 2026-08-26 会话蒸馏完成（4 条 raw 对话 → 6 条 stable 笔记）

- 输入：repowiki/raw/ 下 4 条 raw（主体为「变更评估与代码评审」144 轮长对话）
- 结果：6 条 store + 2 条 skip（与 2026-08-25 已有 stable 笔记重复）+ 2 条无知识（SessionEnd 信封、命令重复），均已清理/归档
- 6 条确认 stable 笔记：query_wiki 全量重建索引、type-filter 单值精确匹配、analyze-repo 并行时序竞态、load-project-checklist 静默回退、changed-components 行区间近似、read-versioned-lines untracked 空列表
- 待办：aggregation_hint 提示 consolidate_notes（58 条确认、阈值 10）与 refresh_doctrine（阈值 25）到期，已询问用户，待用户决定是否执行

### 2026-12-01 10:41 #lipp

架构深化 + 评审修复 + 合并全部完成并提交到 develop：①e7c4adc0 路径归一化 seam + 语言分析器注册表（30 文件 +664/-687）；②53171afa wiki_lint 检查注册表 + task_manager 装饰器；③ad035759 合并 fix/review-a5467805（doc_writer 的 _has_mermaid_syntax_errors 统一判定，修复 2 处宽松匹配误触发 mermaid_warnings 的 bug；测试冲突取 develop 侧注释版）。OCR 评审发现的 #1/#2/#3/#4 四个问题已随提交修复（去重循环、cpp 双重保护收敛、类型注解、异常契约声明）。验证：test_runtime_boundaries 20 passed、okf 契约 127/127。合并时 repowiki 自动产物挡路，按已有经验 git stash push 定向暂存 repowiki 再 pop 解决。develop 现领先 origin 3 个提交未推送。剩余未合入分支：feat/47-skill-scripts（1个月前，技能工单超集）、chore/lint-tighten-post-17 + pr-17（3个月前 lint 对）、feat/mcp-refactor-and-incremental（5个月前，疑似过时实验分支）。

### 2026-12-01 10:49 #qhpa

合并 origin/feat/codewiki-upstream-b1-b5-c2-c3 到 develop 完成（84eb8498）：3 个新提交（87900c7f 检索分页/工具遥测/文档质量治理 +23455 行；0fca0f7d 技能同步深模块抽离；63aecea4 codewiki-setup 文档）。3 处冲突裁决：①wiki_lint.py 保留我的注册表版，把分支新增的 repetitive_content/documentation_depth/page_degeneration 三个检查注册进 _CHECK_RUNNERS（新检查接入成本=3 个 runner + 3 行注册，验证了注册表重构的价值）；②遥测 jsonl 与 log-2026-11.md 取 theirs。验证：lint+新检查测试 51 passed、okf 契约 127/127。develop 现领先 origin 6 个提交未推送。

### 2026-12-01 11:07 #makd

upstream 合并后 OCR 评审完成并修复：#3 cache.py candidate_limit=None 时 graph_expand 种子加 _MAX_UNBOUNDED_SEEDS=500 防御上限；#4 doc_writer.py 页内退化告警 severity 改从 page_degeneration_settings(schema) 取，与 depth 管道对称；#7 telemetry.py _AGG_CACHE 声明单线程 asyncio 契约注释。#1/#2/#6 复核后无缺陷（set 无重复、遥测 mode 白名单闭环、okf 127/127 实测）。提交 a34de82f（含 64 个 repowiki 笔记的 usage-heat 采纳计数自动产物）。验证：test_doc_depth/test_page_degeneration/test_lint_fix 43 passed。develop 领先 origin 7 个提交未推送。
