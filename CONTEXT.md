# CONTEXT.md

> Domain glossary and key decisions for this repo. Created by the engineering skills setup.
> Populate this lazily as terms get resolved — see `docs/agents/domain.md` and the
> `/domain-modeling` skill. You don't need to fill it in upfront.
>
> 根目录的 `GLOSSARY.md` 是指向本文件的符号链接：工程技能（`/tdd`、`/diagnosing-bugs`、
> `/domain-modeling` 等）按 `GLOSSARY.md` 读取时，读到的就是这里。**更新词条请写本文件**——
> 用编辑器直接保存 `GLOSSARY.md` 可能把软链接替换成独立副本，出现两份术语表。

## Glossary

### 多仓工作区

**setup intent（初始化意图）** — 用户对工作区模式的明确选择：`single`（单仓）或 `multi`（多仓
harness）。它决定工作区的管理边界，与知识采用 `centralized` 还是 `colocated` 布局是不同决策。
_Avoid_: 把知识布局当成工作区模式。

**workspace root（工作区根）** — 承载产品级资产、并容纳多个业务仓独立克隆的目录边界；它本身
不是某个业务仓。_Avoid_: 用业务仓根指代整个多仓工作区。

**registration table（业务仓登记表）** — 工作区成员仓的权威清单，规定哪些业务仓属于工作区及
其获取位置；导航页面只是它的派生视图。_Avoid_: 把 repo-map 当作成员关系事实源。

**centralized layout（集中式布局）** — 产品级与各业务仓知识统一归属工作区根，而非分散到各业务仓的
知识组织方式。_Avoid_: 把它理解为把多个业务仓合并为一个 Git 仓库。

**colocated layout（同仓布局）** — 各业务仓知识与其代码同仓归属、工作区根另承载产品级知识的
知识组织方式。_Avoid_: 把它当作唯一受支持布局。

**task memory** — 任务作用域的进度知识（本次做了什么、下一步、待办），累积于该任务的
memories，生命周期挂在任务上：一条任务记忆无论多老都只对该任务有意义，不按"年龄"晋升
为全局知识。与 Wiki 笔记（跨任务的通用经验，全局作用域）分轨互补。蒸馏直写落盘，不经
确认闸门（ADR-0002）；笔记的闸门保留。

**memory compaction** — 记忆巩固操作：把任务记忆中的旧条目有损压缩为文件头部摘要段，
并保留最近条目全文。产出直写不走确认闸门——它是可逆操作（原文全在 memory archive，
摘要不合格重跑一次即可），不属于"噪声知识进库"的闸门防御范围。

**memory archive** — 被压缩条目的原文存放地（memories-archive.md，append-only）。永不
进入任何自动加载路径，仅供人查证或压缩返工时回溯。

**review axes** — review_changes 代码审查的四类评审依据的规范短名，focus 枚举、上下文包
evidence 键、报告 axis 字段三处统一使用：`spec`（SPEC/设计文档）、`convention`（项目
Wiki 规范 + Doctrine）、`module_knowledge`（模块历史笔记）、`general`（内置通用
checklist）。评审对象 = 同一次 git 变更（since 或未提交），工具只做确定性收集与落盘，
推理外置给调用方 Agent（Doctrine 约束）。

**possibly_stale** — 对端新鲜度标注（by_file 时间线）：目标源文件的最后一次
git 提交晚于笔记日期（留 1 天缓冲吸收当天提交噪声）即为 true；判据不可得
（文件未跟踪、git 不可用、笔记无日期）时返回 null——"不知道"不是失败，不猜。
与 `stale_after`（笔记自身年龄轴）互补不替换：一个管"知识描述的对象变没变"，
一个管"知识多大了"。_Avoid_: mtime 判定（clone 场景全量假阳性，已否决）。

**file knowledge** — 文件维度的知识检索（`by_file`）：回答"改这个文件之前，
这里有哪些历史知识"。按路径段映射笔记的 related_modules/related_components，
输出只含标题、成本、状态的时间线，不含正文（渐进式披露第一层）。预检性质，
不进 usage heat 信号。

**est_tokens** — 检索结果的成本标注：展开该条全文大约要花多少 token。语义统一
不随层级变化（非 expand 结果与 expand 结果中同义）；expand 结果另有
content_tokens 表达本次实际返回量。决策提示口径，不用于计费或硬截断。
_Avoid_: 把 est_tokens 当"本次已花费"解读（那是 content_tokens / index_tokens）。

**cost_hint** — 响应级成本提示：本次索引响应约多少 token（index_tokens）、
展开前 3 条 / 全部约多少（top3_tokens / expand_all_tokens）。作用是把 expand
从盲猜变成有预算的决策；与单条 est_tokens 是两层（条目级 vs 响应级）。

**frontmatter module** — `codewiki/src/frontmatter.py`：repowiki 页面 frontmatter
的读写一体层。读侧 `parse_frontmatter`（readers accept the union of all legacy
formats：json 编码标量、YAML 流式集合 `[a, b]`/`{ by: x }`、块列表、嵌套
metadata、`- key: value` 映射项）；写侧 `render_frontmatter`（任意 dict 序列化，
2026-09 落地）+ OKF 注入/私有元数据折叠（`inject_okf_frontmatter` /
`fold_private_metadata`）。往返不变量 `parse(render(x)) == x` 以
`tests/test_frontmatter_roundtrip.py` 固化——P1-2 `files` 字段的前置项已补齐。
页面类型路由（`PAGE_TYPE_DIRS`）在 `codewiki/src/config.py`，不属于本模块。
Slugify / 文件名约定同样不属于。永久接口约束：`capture_conversation` 输出
（`conv-*.md`）的 `status` 和 `task_id` 必须保持顶层单行键——stdlib-only hook
`.codebuddy/hooks/task_session_start.py` 逐行扫描它们且无法 import 本模块。

**retrieval kernel** — `codewiki/src/retrieval.py`：检索的文本级 kernel（deep
module，2026-09 架构评审候选 #2 落地）：tokenize（jieba CJK 分词 + regex 回
退）/ snippet / ontology 同义展开 / indexable text 构建（frontmatter 字段加
权）/ authority 乘子 / usage heat。公开常量 `K1`/`B`/`STOPWORDS`。SQLite 路径
（`AnalysisCache`）与 legacy JSON 路径都坐在这个 kernel 上，排序语义不会在两
个 adapter 之间漂移。kernel 是纯文本逻辑，不持有存储。

**SearchIndex adapter** — 检索 seam 后面的两个 adapter：`AnalysisCache`
（SQLite，活跃会话或磁盘上已有的 `.codewiki/analysis_cache.db`）与 legacy JSON
索引（`repowiki/.meta/search_index.json`）。interface（`SearchIndex` Protocol：
build/search/update_file）的唯一所有者是 `wiki_search.search`——调用方（handler、
distill 去重召回、by_file 预检）不自己选 adapter。freshness gate（build-if-
missing / 三级 stale check，`_ensure_index`）同样收口在 search 入口，每
output_dir 60s 节流。cache.py 已瘦身为纯 persistence adapter，kernel 私有
import 全仓归零。

**skill** — 从已确认知识编译出的行为指令资产（SKILL.md，Anthropic Agent Skill
规范）：消费方是宿主 IDE 按 description 自动触发改变 agent 行为，与 scenario
（检索知识，agent 主动 query_wiki 按需查阅）分轨互补。两区制生命周期：草稿区
`repowiki/skills/`（进索引进 lint、不生效）→ 人工确认后 install 到生效区
`.codebuddy/skills/`（IDE 发现即生效）。修订经 `metadata.revisions` 审计链，
退役 retire 保留正文。有效性反馈收敛到既有 `flag_issue` 通道，不开平行通道。
_Avoid_: 把 skill 当 scenario 的替身——一个进系统提示改变行为，一个进检索
供查阅；素材过期联动（stale）走技能自身标注，不改写素材源。

**tri-state gate（三态门控）** — 语义归并类新能力的统一开关词汇：`off`（不采集不
生效）/ `observe`（采集并记录「本应做什么」，不改核心结果）/ `enforce`（真正改变
结果）。纪律：新能力默认 `observe`，用离线数据证明收益且无误伤后才升 `enforce`。
本仓已有等价物（draft 笔记不生效、`low_adoption` 仅 warning、lint 只报不改、采集
hook 默认关）统一归入此词汇，不另造机制；登记面见 `docs/capability-matrix.md`。
_Avoid_: 为单个能力发明第四种状态、或绕过 observe 直接 enforce。

**conflict case（冲突案卷）** — 一对互相矛盾的 Wiki 笔记的裁决记录，顶级 `conflicts/`
页面类型（ADR-0007）：frontmatter 携带 `claimants`（当事笔记）、`status:
open|resolved`、`resolution` 与裁决人/时间。是治理元数据不是知识——不进检索语料，
由检索在命中 claimant 时附加「存在未裁决冲突」标注。裁决动作集
`keep_a/keep_b/coexist/reject`，内部复用 `reject_note` 原语；账本即 git。只做
Agent 手动声明，不做自动发现（无 slot 底座 + 弱冲突误报前科，ADR-0007）。
_Avoid_: 把案卷写成普通 note（污染检索语料）、双向 `conflict_with` 引用（易漂移）。

**memory recall（任务记忆检索）** — 任务记忆的条目级按需召回（`search_task_memories`），
与注入路径（`get_task_context` 尾部整取）互补：一个管「开始任务时带什么」，一个管
「按关键词找回被截断/压缩的旧条目」。条目级颗粒度（`### 日期` 一条一记录），检索时
内存直算（永远新鲜、零持久化，不与 wiki 索引互作），archive 参与召回（压缩与检索
正交：压缩省注入成本，检索是主动付费的找回）。默认只搜本人，搜索侧隐私姿态不宽于
读取侧。自动压缩由 get_task_context 携带 compaction_action 派发指令驱动（red 档才派发；
待压条目正文只由 compact 的 prepare 交给子代理，不进主 Agent 上下文），异步子代理跑
prepare→写摘要→submit，无需用户确认（ADR-0002 直写语义延伸，可逆操作）。
_Avoid_: 把任务记忆并进 query_wiki 语料（分轨）、为检索持久化索引（wiki 全量重建
会静默清掉且污染语料统计）、为索引加后台进程（成本不可见）。

**outcome（使用结果信号）** — telemetry 第三事件类型（与 hit「看到」、adopted「引用」
并列）：用了某条知识之后任务结果是 success 还是 failure，双挂 doc（哪个知识）+
task_id（哪次任务经历）。采集是遥测不是落盘知识——免确认闸门（ADR-0002 同理）、
不碰 frontmatter；Agent 在任务自然收尾时经 `report_outcome` 顺手报（唯一能诚实
判断成败的时点），adopted 关联只在同任务谱系内抄 key（跨任务不挂）。消费全
observe：aggregate_usage/wiki_stats 的 success/failure 聚合、蒸馏 prepare 的
negative_examples 提示；自动降权不实施（小数据下误伤率高，升 enforce 需数据
说话，disputed_assets 预留判据见设计文档 §五）。失败的一句话 note 比失败本身
值钱（蒸馏反哺的原料）。
_Avoid_: 多档 result 分级（伪精度）、任务中途自报误用（Agent 判不了）、未攒数据
就影响排序或生命周期。

**主动沉淀（active settle）** — Agent 在自然停顿点直写任务记忆（`add_task_memory`）与
草稿笔记（`ingest_note(status="draft")`）的 prompt 驱动写入路径，与批处理路径（收尾
采集 → 下轮蒸馏）分轨互补：一个答"及时性"，一个答"漏网经验的兜底"。触发判据四条：
任务里程碑达成、关键技术决策落定、用户话题明显转向、收尾轮（强制兜底）。接线模型上
它是叠加标志（`active_settle`），不是 `wiring` 档位：trae/qwenwork 等采集链路断供的
宿主默认开，hook 宿主可显式开成"prompt 写 + hook 读"共存。记忆闸门保持无（ADR-0002），
笔记闸门保持有（两区制，ADR-0004）。_Avoid_: 字面每轮沉淀（记忆追加无去重，会把
记忆灌爆并反复触发压缩阈值）。

**原料标记（active_settle marker）** — `capture_conversation` 落盘的 `conv-*.md`
frontmatter 顶层单行键 `active_settle: true`，声明"本会话任务记忆已由 Agent 直写"。
蒸馏见到标记即**只产笔记、跳过记忆生成**——确定性规则，不靠提示约束，防止主动沉淀与
蒸馏再生的记忆双写（任务记忆追加无去重，双写即噪声）。无标记的存量行为不变。
frontmatter 单行键约束见 "frontmatter module" 词条（stdlib-only hook 逐行扫描）。

**退役（retired）** — 「新知识推翻旧知识」的统一降状态语义，跨通道一个概念两份实现：
笔记通道走 `reject_note`（置 deprecated），任务记忆通道走 supersede（置 superseded）。
共同纪律：**降状态、不物理删**（原文保留供审计/回溯），注入与检索路径跳过已退役条目。
_Avoid_: 把 superseded 与 deprecated 当两个概念各造一套机制；物理删除被推翻的条目。

**写入检查（write check）** — 任务记忆写入路径的确定性质量门（difflib 相似度去重 +
每压缩窗口软上限），与笔记通道的确认闸门（confirm gate）区分命名：一个零 LLM、写入即检、
fail-open（超限警告放行不硬拒），一个 LLM 重活、draft→confirm 两段式。两者互补不互替：
写入检查防"灌爆"，确认闸门防"噪声知识进库"。
_Avoid_: 把写入检查做成硬拒绝（违反 fail-open 边界）；与确认闸门混用术语。

**prompt registry（提示词注册表）** — 工作流提示词的单一真源（`prompts.py` 的
`_PROMPT_REGISTRY` + `_WORKFLOW_PROMPTS`，23 条）：name 固定 kebab-case，title/description/args 全走 i18n，
语言由 `config.json lang > $CODEWIKI_LANG > OS locale > zh` 决定。宿主技能文件
从它编译（ADR-0019），`get_prompt` 是唯一权威出口——任何落盘副本都是快照不是真源。
_Avoid_: 在 registry 之外另起提示词副本（双源漂移）。

**技能薄壳（skill stub）** — 工作流入口文件的内容形态：frontmatter 三行（`name:
codewiki-<kebab-name>` / `description`（双引号包裹）/ `disable-model-invocation: true`）
+ 正文只写"如何获取全文"（标题 + 描述 + `get_prompt(name=..., arguments={...})` 调用块
+ "以 get_prompt 返回内容为准"），不渲染提示词全文；整文件语言跟随 `--lang`（中英双态）。
权威在 MCP，薄壳只是手动触发的可见入口（ADR-0019；ADR-0017 时代为命令薄壳，已 supersede）。
_Avoid_: 把提示词全文渲染进技能文件（快照与真源必然漂移）；渲染 `status` 字段（工作流
技能不是 skill_creator 两区制产物）。

**宿主判定（host detection）** — 编译技能文件时对目标 IDE 的判定：显式 `--ide` →
只写该宿主 `skills/`；未指定 → 枚举仓库根 IDE 配置目录全写（**含 .codebuddy**——IDE
自动映射只有 prompt→command 通道，没有 prompt→skill 通道，codebuddy 不豁免）。兜底写
`.trae/skills/` 作仓库级登记处（ADR-0019）。_Avoid_: 把 `.trae/skills/` 当宿主原生目录
（登记处语义，不依赖宿主原生识别）；为 qwenwork 生成技能文件（无仓库配置目录）。

**derived text（转换文本）** — 二进制源（pdf/docx/xlsx）经 markitdown 转换出的 Markdown
sidecar（`raw/sources/<name>.converted.md`），registry 条目以 `derived_text` 字段指向它。
它是二进制源的可读投影：版本去重门的指纹、`[^src:...]` 行范围引用、抽取流程的通读
对象都锚定 sidecar 而非原始字节（原始文件保留仅供哈希锚定与重转，ADR-0018）。
转换 fail-open：未装 `[convert]` extra 或转换失败时 `derived_text: null` +
`convert_error` 结构化记录，导入照常成功。_Avoid_: 伪造原始 PDF 页码引用（markitdown
不保留页码）、转换失败硬拒入库、按需转换不落盘（去重门够不着）。

**generate job（生成作业）** — 一次 wiki 生成/更新的可观察、可续跑实体，账本落
`.meta/job.json`：阶段、尝试次数、基线 commit、页面计数、降级记录。续跑分四档
（`persisted` / `partial` / `as_leaf` / `rebuild`），粒度是页面而非 overview。只存状态
与指向既有产物的指针，不存内容副本——模块树、页面基线仍是各自真源。账本的创建与关闭只在
MCP 路径；CLI 老管线遇到已有账本时只追加页面写入与降级记录，不创建、不关闭（ADR-0020）。
_Avoid_: 新造 `run` 这个第四近义词（本仓已有 job / session / task）、给账本复制模块树或页面正文。

**page-level skip（页面级跳过）** — 生成时"这一页已存在就跳过、缺哪页补哪页"的粒度约定。
`overview.md` 只代表 overview 页本身，不再充当整轮或全模块的短路信号；两个 backend 共用
`module_page_present` 判定，父模块页同理（ADR-0020）。_Avoid_: 用 overview 存在推断"全在"、
把跳过粒度做回整轮、把模块失败吞成成功退出。

**operator plan（算子计划）** — 更新路径的中间产物：由确定性 diff 产出的可重放算子列表
（`add_subtree` / `replan_subtree` / `delete_subtree` / `update_page`），执行器逐算子
落账、失败不中断其余、重放跳过已完成。LLM 只在无法确定性推导处介入（如新模块命名）。
与页面基线分工：计划说"接下来改什么"，基线说"已写成什么样"（ADR-0020）。实现落点为
`.meta/change_plan.json` + `codewiki/mcp/tools/change_plan.py`；本次尝试的欠账页面集合由计划
（`pending_pages`）而非"全部模块"决定，未触及的既有页不算缺失。MCP 先行，CLI 尚未消费计划。
_Avoid_: 把计划生产做成第二个 orchestrator、把 LLM 决策藏进执行器。

**analysis basis（分析基准）** — 一次生成尝试所依据的输入状态三元组：`base_commit` +
`code_fingerprint`（`module_tree.json` + `symbol_map.json` 内容哈希）+ `schema_fingerprint`
（`schema.yaml` 语义规范化哈希）。分两个采样点：job 基准在 `analyze_repo` 开头采样、管续跑档位；
计划基准在 `save_module_tree` 新树落盘后采样、管计划重放。因为 `code_fingerprint` 哈希的是
**本流程自己会改写的产物**，job 基准在分析产物被改写后必须重新采样（`refresh_basis`），
否则下一次尝试会把上一轮自己的写入读成外部漂移。排除 `page_manifest` 与
`.meta/module_summaries.json`（执行中会变，纳入即自我失效）（ADR-0021）。
_Avoid_: 用 HEAD commit 单独代表分析基准、把执行期会变的产物纳入指纹、用带进程缓存的
`load_schema` 算指纹。

**basis_changed（基准漂移）** — 显式原因码，回答"为什么没沿用上一轮的计划/档位"。
`base_commit` / `code_fingerprint` 漂移 → 新 job + `rebuild`；仅 `schema_fingerprint` 漂移 →
保留档位但阻断重放并回传提示。与 `changes.method`（怎么比的）、`changes.reason`（为什么没走
增量）分工，不合并（ADR-0021）。_Avoid_: 静默重放旧计划、约定变更触发全量重生成、把漂移
记进 `degraded[]`（它不是降级）。

**decision reason code（增量降级原因码）** — 增量决策的显式结果，回答"为什么没走增量"，
与 `changes.method`（git / fingerprint / mtime，回答"怎么比的"）分工。阈值类原因首版
`observe`：只记 `would_downgrade`，不改行为；晋级 `enforce` 须有离线数据。不编码当前
机制下永不触发的值（如无祖先检查时的 `no_common_ancestor`）。_Avoid_: 用布尔标志代替
原因码、编码假信号。

**schema diagnostics（配置诊断列表）** — `schema.yaml` 解析的结构化问题列表（非首错即停、
非静默 `{}`），错误码区分缺失 / 解析失败 / 未知类型 / 未知章节 / 目录冲突。fail-open：
诊断 warning 回传，不阻断生成（与写入检查同一纪律）。_Avoid_: 为兼容 Qoder 再引入
`wiki_plan.yaml` 作为第二种项目级配置格式。

**publish gate（发布闸门）** — `close_session` 最开头对本次尝试「欠下的页」做的一次客观校验
（ADR-0021 D7/D8）。校验对象是 job 的 `planned_keys` 全集而非只取缺失页——已写成的页同样要过
闸门。客观缺陷阻断（`page_missing` / `page_unreadable` / `frontmatter_invalid` /
`page_too_small` / `page_degenerated`），深度与退化告警只提示。`conventions.publish.mode` 三态
`off`（不建快照、不校验）/ `observe`（只出报告）/ `enforce`（拦截并回滚），默认 `enforce`——这是
对「tri-state gate 新能力默认 observe」的**显式豁免**：阻断项全是客观缺陷而非阈值判断，不存在
「误伤待观察」的收益区间（设计 D8）；登记见 `docs/capability-matrix.md`「生成与更新」节。它跑在
索引重建、BM25、reading guide、HTML 导出与 AGENTS.md 之前，避免派生产物把待回滚页编进去。
_Avoid_: 把 `blocked` / `kept` / `rolled_back` 当问题条数（它们是页数）、把闸门当生成期间的读隔离
（B 方案不提供）。

**rollback journal（回滚日志）** — `<meta>/publish/<job_id>/` 下的尝试前页面镜像：每轮尝试在
计划点（`save_module_tree` 之后）快照一次，`journal.json` 记 `overwrite` / `create`、备份路径与
尝试前指纹。同 `job_id` + 同 `page_key` 只保留**首次**镜像（续跑不能把上一轮写坏的内容当基线）；
新 job 快照时清掉更早 job 的日志目录（防中断尝试把镜像攒成垃圾）。本机运行态：登记进
`TEAM_LAYOUT_REBUILDABLE_FILES`、`.gitignore` 与 `git_sync.auto_stage` 的目录守卫
（`_STAGE_NEVER_META_DIRS`）。回滚是 job 级操作（`_atomic_write_bytes` 逐字节恢复，在
`store.locked` 内），不写 `edit_history.json`。_Avoid_: 逐个写入点挂钩备份（`doc_writer` 有多处
落盘位置，易漏且贵）。

## Key decisions

- [ADR-0001 — 任务记忆保持 Markdown，不迁移 JSONL](docs/adr/0001-task-memory-stays-markdown.md)（2026-08-24）
- [ADR-0002 — 任务记忆直写落盘，不设确认闸门](docs/adr/0002-task-memories-direct-write.md)（2026-08-24）
- [ADR-0003 — 对端新鲜度判据用 git 提交时间而非 mtime](docs/adr/0003-possibly-stale-uses-git-commit-time.md)（2026-09-02）
- [ADR-0004 — 技能与场景分轨，两区制守确认闸门](docs/adr/0004-skill-scenario-split-two-zone-gate.md)（2026-09-06）
- [ADR-0005 — 证据漂移信号仅在代码变更路径参与增量决策，no_changes 路径保持静默](docs/adr/0005-evidence-drift-silent-on-no-changes.md)（2026-09-06）
- [ADR-0006 — 会话绑定凭证退役而非销毁，归属继承三级回退](docs/adr/0006-session-binding-attribution-tombstone.md)（2026-09-11）
- [ADR-0007 — 冲突案卷是独立页面类型，不是笔记](docs/adr/0007-conflict-case-page-type.md)（2026-09-12）
- [ADR-0008 — 主动沉淀与蒸馏双写路径用原料标记确定性去重](docs/adr/0008-active-settle-deterministic-dedup.md)（2026-09-17）
- [ADR-0009 — 任务记忆退役（supersede）与写入检查](docs/adr/0009-task-memory-supersede-and-write-check.md)（2026-09-18）
- [ADR-0010 — 任务记忆通道互斥：补蒸馏路径固定只产经验笔记](docs/adr/0010-task-memory-channel-mutual-exclusion.md)（2026-09-18）
- [ADR-0017 — MCP prompt 编译为宿主命令文件（sync-commands）](docs/adr/0017-sync-commands-compile-mcp-prompts.md)（2026-09-27；命令薄壳部分已被 ADR-0019 supersede）
- [ADR-0018 — 二进制源文件保留 + markitdown 转换 sidecar](docs/adr/0018-binary-source-keep-and-markitdown-sidecar.md)（2026-09-27）
- [ADR-0019 — MCP prompt 编译为宿主技能文件（sync-skills）](docs/adr/0019-sync-skills-compile-mcp-prompts.md)（2026-10-20）
- [ADR-0020 — 生成状态收敛到 job，更新路径采用算子计划](docs/adr/0020-update-path-operator-plan-and-job-state.md)（2026-10-25）
- [ADR-0021 — 分析基准指纹与发布闸门](docs/adr/0021-analysis-basis-fingerprint-and-publish-gate.md)（2026-12-08；S1 提交 `a5f30b6`，S2-B 提交 `d8baf80`）
