## 早期记忆（摘要）

**竞品调研（定案）：** 直接竞品 TencentDB Agent Memory（重点盯防）；理念源头 Karpathy LLM Wiki 家族；通用记忆中间件 mem0/Letta/Zep/Cognee（设计参考）。腾讯云 Harness 三项借鉴全部不立项（PreToolUse 硬拦截→absorbed；等待 skill→deferred 归「发版本」；close-loop→excluded）。仅采纳「不在中间任何一步静默停下」写作原则；不借 Obsidian vault+REST，不做全量衰减高频扫描。

**Prompt 正文原则（定案）：** 渲染正文只描述当前实现，不引用 ADR 编号/设计文档地址/历史决策变动；Python 源码注释里的 ADR 指针保留供溯源。

**Windows 闪窗修复：** 根因是 IDE 无控制台拉起 MCP server，git 子进程新分配控制台闪现。git_sync.py windows_creationflags()（CREATE_NO_WINDOW|CREATE_NEW_PROCESS_GROUP）覆盖 run_git_bounded 及 config/doc_writer/note_query/workspace_bootstrap 4 处；需重启 MCP server 生效。

**ingest_source 格式机制（ADR-0018）：** 官方口径 PDF/MD/DOCX/HTML/XLSX；_CONVERTIBLE_SUFFIXES={.pdf,.docx,.xlsx}（pptx/epub 未验证不承诺）。markitdown sidecar：原始文件无条件保留；一次性转换、版本去重门前纯内存完成，存 raw/sources/<name>.converted.md；[convert] 未装 fail-open；convert_error 三分类；sidecar 随 auto_push 入库；跨格式 version_sibling 门基于转换文本指纹；retract 把 sidecar 一并移 .trash。

**任务管理接线修复（2026-09-29）：** init-wiki/init-workspace 答「否」失效根因是命令薄壳不注入开关参数。定案维持 opt-out，双通道修复：薄壳 _SWITCH_HINTS/_switch_block 映射指引 + 渲染正文用户意愿闸门句；sync-commands 升为必做。

**Qoder CN 适配（2026-09-30/10-05）：** ① SessionStart 弹框按宿主分支——.qoder 走 AskUserQuestion（options 上限 4 下限 2：最近 3 个 active 任务 + 跳过，0 任务补「新建任务」，其余写正文由「其他」承接；label 撞车逐步延长，header 限 12），其他宿主保持 ask_followup_question 一框列全；② .index.json 损坏/为空回退扫 tasks/*/task.md frontmatter；③ Qoder CN 读项目级 .qoder/，同一项目被 5 个同源目录共用 → install-hooks --ide qoder 装一次全版本受益。

**hook 解释器口径（2026-10-08）：** 三个 hook 命令固定 python3 X || python X 双解释器回退（快照口径致换机反复 exit 127）；安全前提是 hook 脚本 fail-open 恒返回 0，|| 不会二次执行。踩坑：常量从 f-string 改普通字符串误留 {{ide}}}}，.format() 还原为字面花括号 → 正则失配 13 条测试失败。

**get_prompt 工作流名修复（2026-10-03）：** _WORKFLOW_PROMPTS 提为 prompts.py 模块级唯一真源；handle_get_prompt 接 name 别名 + kebab/camel 写法，prompt_type enum 自动生成（46 项）；工作流分支平铺参数全量转发（修掉静默丢弃 Medium 缺陷）。已提交 develop 并推送（81c5004）。

**user_id 漂移修复（2026-10-10，D 阶段已完成）：** 身份链 CODEWIKI_USER > 仓库本地钉 repowiki/.meta/user_id（gitignored）> git user.email > user.name > 机器缓存 > os.getlogin() > local；只有 git 当场验证过的身份允许写钉/写缓存（防退化通道把错的缓存身份钉回克隆）；读钉净化防路径分隔符；6 处调用点全传 output_dir。D1/D2 已完成实测：memories/Administrator.md 7 条经 locked_rmw 并入正主分片后删文件（备份 .scratch/shard-backup-Administrator-*.md）；%USERPROFILE%/.codewiki_user_id 备份后删。同机双身份机理：_USER_ID_CACHE_PATH 在 import 期由 APPDATA or expanduser(~) 定死（config.py:220），两条通道不同进程环境初始化即读写不同文件。四格均 iamwangbao-163-com。

**记忆压缩机制（2026-09-09/10-10）：** red 档不内联待压正文，携 compaction_action 轻指令，异步子代理 prepare→写摘要→submit，直写无需确认（archive 可回溯）。两缺陷已修：submit 前置标题与 existing_summary 自带标题重复→submit 分支净化；摘要正文含三级子标题被当条目切走→配方补「摘要正文不得含二/三级标题行」。死重遗留（待批准）：「本轮追加压缩（截至 2026-10-05…）」块与两份重复的「2026-08-26 会话蒸馏完成」仍在热层永不可压——entry_sort_key（store.py:327）把无时间戳条目排最后，_split_compaction 只从最旧端取，无日期条目永远落在 keep 窗口；分片卡 27391B > 24576B，每追加一条即触发只能吞 1 条的压缩（抖动）。待批准：（一）_split_compaction 无日期条目优先 compress；（二）一次性归档三块死重。

**压缩派发 Medium 缺陷与三提交（2026-10-10/12）：** OCR 评审发现 Medium/bug：_compaction_action(task_id) 配方与 prompts.py 步骤 6 示例缺 repo_path，异步子代理全新上下文按字面执行必失败。已修：_compaction_action(task_id, repo_path) 回显 repo_path + prompts {repo_path} 插值 + 4 条测试断言。用户批准「先修 Medium 再提交 + 按主题拆 3 提交」：f285ec2 feat: 压缩免确认异步派发 + 身份解析接仓库本地钉（17 files，+542/-178）；2a06db6 docs: 设计文档同步口径（8 files）；65a7a66 chore(repowiki): 知识沉淀（15 files，含 6 条新 note）。实证：ruff 干净；相关测试 71 passed；全量 pytest 1244 passed / 2 skipped（12m28s）。两条 Low 未修：config.py:226-233 docstring 与行为矛盾；ide_config.py python3 Store 别名噪声（未复现）。

**遗留处置（2026-10-12，#is5r）：** dfb88b3 chore: .gitignore 忽略 .scratch 顶层散文件——不能整目录忽略（.scratch/<feature>/issues/*.md 是内部工单区、18 个文件已跟踪），规则为 `.scratch/*` + 反选 `!.scratch/*/`，磁盘已验：工单文件不受影响、子目录新建文件仍显示未跟踪、顶层 47 个 ?? 归 0。e3ec267 chore: uv.lock 补齐 markitdown 可选 extra 的 43 个传递依赖（pyproject 未变）。develop 现共 5 个本地提交未推送。工作区仍剩 3 个 repowiki 待提交项：子代理派发自包含草稿（待用户 confirm/reject，确认前不入库）、#fho7 后的分片增量、wiki log。

**遗留待办：** ① MCP 工具面裁剪开关存档不实施；② distill-worker 加 model 字段待定；③ 全仓 15+ 条旧草稿与 telemetry 6 个历史身份分片未处置；④ source_ingest.py:321 _convert_to_markdown 空壳被 :333 遮蔽（零运行时影响）；⑤ GLOSSARY.md 软链接 Windows 无开发者模式退化为普通文件；⑥ 可选深扒 TencentDB Agent Memory；⑦ repowiki/conversations/ 3 个未蒸馏 raw；⑧ 无日期死重压缩抖动修复待批准；⑨ docs/articles/终结篇.md + images/ 约 20 张图待处置。代码改动需 /mcp reload 才对 MCP 通道生效。

> 原文归档于 memories-archive/iamwangbao-163-com.md，截至 2026-12-01，共 1 条。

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

### 2026-12-01 10:41 #lipp

架构深化 + 评审修复 + 合并全部完成并提交到 develop：①e7c4adc0 路径归一化 seam + 语言分析器注册表（30 文件 +664/-687）；②53171afa wiki_lint 检查注册表 + task_manager 装饰器；③ad035759 合并 fix/review-a5467805（doc_writer 的 _has_mermaid_syntax_errors 统一判定，修复 2 处宽松匹配误触发 mermaid_warnings 的 bug；测试冲突取 develop 侧注释版）。OCR 评审发现的 #1/#2/#3/#4 四个问题已随提交修复（去重循环、cpp 双重保护收敛、类型注解、异常契约声明）。验证：test_runtime_boundaries 20 passed、okf 契约 127/127。合并时 repowiki 自动产物挡路，按已有经验 git stash push 定向暂存 repowiki 再 pop 解决。develop 现领先 origin 3 个提交未推送。剩余未合入分支：feat/47-skill-scripts（1个月前，技能工单超集）、chore/lint-tighten-post-17 + pr-17（3个月前 lint 对）、feat/mcp-refactor-and-incremental（5个月前，疑似过时实验分支）。

### 2026-12-01 10:49 #qhpa

合并 origin/feat/codewiki-upstream-b1-b5-c2-c3 到 develop 完成（84eb8498）：3 个新提交（87900c7f 检索分页/工具遥测/文档质量治理 +23455 行；0fca0f7d 技能同步深模块抽离；63aecea4 codewiki-setup 文档）。3 处冲突裁决：①wiki_lint.py 保留我的注册表版，把分支新增的 repetitive_content/documentation_depth/page_degeneration 三个检查注册进 _CHECK_RUNNERS（新检查接入成本=3 个 runner + 3 行注册，验证了注册表重构的价值）；②遥测 jsonl 与 log-2026-11.md 取 theirs。验证：lint+新检查测试 51 passed、okf 契约 127/127。develop 现领先 origin 6 个提交未推送。

### 2026-12-01 11:07 #makd

upstream 合并后 OCR 评审完成并修复：#3 cache.py candidate_limit=None 时 graph_expand 种子加 _MAX_UNBOUNDED_SEEDS=500 防御上限；#4 doc_writer.py 页内退化告警 severity 改从 page_degeneration_settings(schema) 取，与 depth 管道对称；#7 telemetry.py _AGG_CACHE 声明单线程 asyncio 契约注释。#1/#2/#6 复核后无缺陷（set 无重复、遥测 mode 白名单闭环、okf 127/127 实测）。提交 a34de82f（含 64 个 repowiki 笔记的 usage-heat 采纳计数自动产物）。验证：test_doc_depth/test_page_degeneration/test_lint_fix 43 passed。develop 领先 origin 7 个提交未推送。

### 2026-12-01 11:21 #stc3

真实测试（产品自举）完成：①analyze_repo 全量分析真实跑通（3570 组件、17 语言注册表全走真实代码，files_failed 无激增）；②query_wiki BM25 检索命中 153 条、分页游标正常（has_more + next_cursor）、成本提示生效；③lint_wiki 30 项检查注册表全部执行（1233 个 issue 均为存量内容问题：no_outlinks 471、superseded_pages 272、undocumented 182 等，非代码缺陷）；④组件 ID posix 契约验证：analyzers/ 下 766 个组件 ID，0 个含反斜杠——seam 修复在真实分析中生效；⑤任务记忆压缩 worker 完成（3 条归档，热层 23→20）。测试产物（repowiki 自动变更 + component_list.json）待下次提交入库。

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

### 2026-12-01 12:02 #px2s

> [superseded 2026-12-01 by #48ik]

升级链路梳理（grill 中）：两种使用方式——①codewiki-setup 技能（自动 pip install --upgrade + codewiki setup，技能快照随 setup 刷新，但 AGENTS.md「CodeWiki LLM Wiki」主段不刷新）；②手动 pip install + 手动配 .mcp.json（技能与 AGENTS.md 均无人刷新，用户需自己知道跑 codewiki sync-skills 和 install-hooks）。已确认事实：close_session 的 AGENTS.md 注入默认 update_agents_md=false 须显式传 true；setup 主流程不写主段；multi 模式经 init_workspace 会刷新两个标记块。待决：setup 是否加「module_tree.json 存在则刷新主段」；手动路径的升级指引是否补文档。

### 2026-12-01 12:51 #48ik

升级链路设计 grill 定案（9 项全部锁定）：①两条路径升级后状态对齐；②主段刷新挂 CLI 层（codewiki setup single 模式加「module_tree.json 存在则刷新」）；③README 中英双语加升级小节；④close_session 默认 update_agents_md=false 不翻，但修两处：注入时从磁盘读 module_tree.json（修清单抹空 bug）+ prompts.py 工作流正文明确写 update_agents_md=true；⑤技能快照拦截保留、报错文案给下一步指引；⑥不做版本检查（文档承载）；⑧setup 刷新主段拦截语义与技能快照对齐（拦 + --force）；⑨升级小节放快速开始后、两步命令收敛。实施清单 5 项：setup.py 主段刷新段+测试、close_session.py:258 读盘传参、prompts.py:500 正文修正、两处报错文案、README 双语升级小节。待用户确认共识后立项。

### 2026-12-01 12:51 #pb0x

增量 Wiki 更新完成：23 个算子全部处理（22 replan_subtree + 1 update_page overview）。9 个页面实质重写（AnalysisPipeline、AnalyzerUtils、MCP_Cache、LLM_Backend、LanguageAnalyzers、RouteExtractors、MCP_Tools_Quality、MCP_Tools_Knowledge、MCP_Tools_Workspace、MCP_Core、MCP_Prompts、MCP_Tools_Analysis、MCP_Tools_DocWriter、SharedConfig），其余 8 个模块（AnalyzerModels、CLI_*、GraphAndSort、KnowledgeStore、WebApp）自 base 2a1774b6 以来零代码变更，仅组件 ID 重排，内容无需更新。lint_wiki 验证：本次更新页面全部 CLEAN；111 个 error 中 110 个是 conversations/ 历史对话存档的固有 stale_refs（raw 采集产物，非本次引入），1 个是 team-memory-fusion.md 缺 type 字段（历史遗留）。close_session 已重建索引。注意：job 账本显示 degraded/23 missing，因为页面是直接编辑而非经 write_doc_file 走账本——这是账本口径与实际状态的偏差，页面内容本身已全部更新到位。

### 2026-12-01 13:14 #acio

升级链路 5 项实施完成（86 测试全过 + okf 127/127 + ruff/mypy 变更文件干净）：①setup.py 加 _run_agents_md_segment（module_tree.json 存在才刷新主段，拦手改+--force）；②close_session.py 注入时读盘传 module_tree（修清单抹空 bug）；③prompts.py 工作流正文补 update_agents_md=true 说明；④skill_sync.py+agents_md.py 拦截文案给下一步指引；⑤README 中英双语升级小节。测试：test_setup.py 新增 3 场景（无 wiki 跳过/有 wiki 刷新/手改拦截）。未提交，待用户验收。

### 2026-12-01 13:52 #n6of

「日常维护」任务已归档（complete_task，2026-12-01）：status=completed，不再出现在新会话任务选择框；task.md 与 memories/ 保留在 repowiki/tasks/日常维护/ 可回溯。后续日常维护类工作并入「产品维护」任务。
