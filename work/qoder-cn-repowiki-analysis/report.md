# Qoder CN RepoWiki 实现分析与 CodeWiki-Plus 借鉴建议

分析日期：2026-11-25  
目标：Qoder CN 0.5.18（本机静态只读分析）  
对照：当前 CodeWiki-Plus 工作树  
结论级别：静态源码确认；未运行目标生成流程，未读取用户知识库内容

## 1. 结论先行

Qoder RepoWiki 最值得借鉴的不是“把 Markdown 换成 SQLite”，而是它把一次知识生成当成**有所有权、有隔离快照、有完成门槛、可取消、可恢复、最终原子发布的事务**。

CodeWiki-Plus 已经有 Git/文件指纹增量、确定性 change plan、job 状态、断点续跑、检索成本估算、草稿确认闸门和多仓路径收敛。当前更明显的缺口在于：**生成过程仍会逐步修改共享缓存与正式产物，缺少跨进程的发布所有权，也缺少统一的输出/时间/并发边界。**

建议按以下顺序借鉴：

1. **先借运行资源边界与陈旧响应防护**：items/bytes 上限、deadline、取消、并发上限、busy 错误、快照/请求代次校验。改动面较小，能先解决“大仓库把 MCP 拖住”和“旧响应覆盖新状态”的问题。
2. **再借发布模型**：保留 Markdown 为事实源，在 `.codewiki/` 下建立独立 staging 目录；先完整写 staging、校验 manifest，再切换正式目录的当前指针。发布前失败只丢 staging，不改正式 Wiki。
3. **同步补所有权与 baseline**：跨进程 lease + runId + expected snapshot/manifest 的 CAS；baseline 至少包含 commit、生成器版本、行为指纹和 runId，避免只按 commit 误判“可复用”。
4. **条件借鉴** `wiki_plan.yaml` 的页面白名单/模板/作者笔记、branch/locale 分区、按域自动更新。它们必须适配 CodeWiki 现有 schema、CLI/MCP 与目录语义，不应直接复制。
5. **不借鉴** SQLite-only 事实源、云端 Credits/企业上传、默认自动导出、默认自动更新、为了对齐而增加知识卡第二域。

最重要的边界纠偏：Qoder 在发布时会删除旧 published snapshot（`main.cjs:79829-79830`），所以它的价值是**发布前隔离、失败可丢弃、发布时原子切换**，不是永久多版本回滚。

---

## 2. 范围、方法与可信度

### 2.1 目标版本与摘要

| 对象 | 已确认值 |
|---|---|
| Qoder CN | 0.5.18 / build 0.5.18 |
| Electron | 43.8.4 |
| Knowledge Center 扩展 | 0.1.1 |
| `app.asar` | 166 MB；SHA-256 `d0a4794ba1876ea5cfc9f7ea2c801538989324fe8be3bf1fe50f6ed18528f9eb` |
| 扩展目录摘要 | SHA-256 `c00672b7d58769e882d61e1847c0a1c33531780cf193490e4d8ccdcddb0b683a` |
| 重点文件 | 扩展 `dist/node/main.cjs`、`dist/browser/view.cjs`、两个 RepoWiki skill |

本报告使用以下路径缩写：

- **N**：`/Applications/Qoder CN.app/Contents/Resources/extensions/qoder.knowledge.center/dist/node/main.cjs`
- **B**：`/Applications/Qoder CN.app/Contents/Resources/extensions/qoder.knowledge.center/dist/browser/view.cjs`
- **S**：`/Applications/Qoder CN.app/Contents/Resources/extensions/qoder.knowledge.center/cli/qoder-repowiki/skills/`
- **RT**：`/Users/kirito/.qoder-cn/plugins/cache/qoderapp-bundler/qoder-context/1.0.109.4bd74a1a/runtime/`（qoder-context runtime，版本见 `runtime-manifest.json:8`）
- **Q**：`RT/qoder-search.bundle.mjs`
- **W**：`RT/knowledge-background-worker.mjs`
- **A**：`/Users/kirito/repos/CodeWiki-Plus/codewiki/mcp/tools/analysis.py`
- **J**：`/Users/kirito/repos/CodeWiki-Plus/codewiki/mcp/tools/job_state.py`

### 2.2 REA 使用方式

- 对 `app.asar` 做 artifact inventory：5897 nodes、7025 occurrences、7000 edges。
- 对 Knowledge Center 扩展做 JavaScript Application Graph，并显式选择 `dist/node/main.cjs` 与 `dist/browser/view.cjs`。
- 对运行时插件缓存中的 `qoder-search.bundle.mjs` 与 `knowledge-background-worker.mjs` 做补充静态读取，确认实际 writer/worker 调用链；这部分不在扩展目录的 Graph 范围内。
- 做多轮 feature trace，再回到 bundle 的确定函数与行号核对。
- `inspect_artifact` 记录到 17 个 integrity contradiction，主要涉及 unpacked 原生二进制与 ASAR 声明哈希不一致。采用 record-and-continue，相关字节保留 observed-untrusted 标记；这些矛盾不影响本报告引用的 JS 文本，但不能把整个应用包宣称为“完整性全部通过”。

关键 Evidence ID：

| Evidence ID | 操作 | 用途 |
|---|---|---|
| `ev_6239521daa87125d374a78557d261cbc2b649e378cc996a764e8e934f40e6798` | inventory_artifact | ASAR 节点与依赖清单 |
| `ev_5f9880bb190864a2ac49cba59a67a7e2411a715cc22cf8d40a12c5fecd6813fd` | inspect_artifact | ASAR 完整性核对与矛盾记录 |
| `ev_160f082a1b7404bd9a2363e0d530e7b2aae0e4260374ec77d138dcfab55c8a6f` | analyze_javascript_application | 扩展模块图 |
| `ev_7af8df144881c3b93047b58941782e747ce606583e4331b9f51a8fcc627781b2` | trace_application_feature | repoWiki 特征追踪；结果过大，改用源码精确定位 |

### 2.3 限制

- feature trace 是静态推导，不是端到端运行证明；窄字符串搜索的 no-match 不能证明功能不存在。
- 本报告没有读取任何账号、已登录数据、真实 Wiki 内容或私有接口响应。
- 没有修改 Qoder CN，没有执行其生成器，没有提交 CodeWiki 代码。
- REA 导出的完整 Evidence bundle 约 181 MB。为避免留下与结论不匹配的过程文件，导出用于清点后已删除；Evidence ID、目标摘要和关键行号保留在本报告。
- Stop hook 的端到端异步结算尚未完整还原。可以确认 skill 契约、MCP 工具描述与 `finalizeEditedBaseline` 的服务端约束，但不能把“hook 每次都能成功结算”当作已验证事实。

---

## 3. Qoder RepoWiki 的实现方式

### 3.1 它不是单个生成器，而是一套知识产品运行时

```text
Knowledge Center 浏览器视图
        │  runAction / 轮询项目状态 / 读取正文
        ▼
扩展 Node 宿主（in-process MCP + service）
        │
        ▼
qoder-context daemon（Q:4551）
        │  创建 knowledge-background-worker
        ▼
knowledge worker（Wiki / Cards 生成）
        │
        ▼
Wiki SQLite + Cards SQLite
        │
        ├─ published snapshot：当前可读版本
        └─ staging snapshot：正在生成、尚未发布的版本

Agent skills：knowledge-plan / knowledge-edit
        │
        └─ 配置与编辑契约，通过 MCP 修改知识，不直接改工作树
```

扩展默认启用 `wikiConsumption`、`qmind`、`repoWiki`（插件 manifest）；宿主默认配置是 `language=zh`、`autoUpdate=false`、`autoExport=false`、`citation=true`（N:82780-82806）。这说明自动更新和自动导出都不是其默认产品行为。

调用链需要特别澄清：扩展内置的 `qoder-qmind-mcp-server.cjs` 主要是云端 Wiki catalog/section/search 客户端，并不是本地 SQLite 生成引擎。实际知识生成由 qoder-context 的 `knowledge-background-worker.mjs` 执行；扩展 Node 宿主通过 daemon RPC 发起动作，daemon 创建该 worker（Q:4551）。仅分析 qoder-qmind bundle 会漏掉最关键的 staging/publish 实现。

### 3.2 两个域、两类数据库、快照隔离

- Wiki 与知识卡是独立域，分别位于 `wiki/wiki.v1.db` 与 `cards/cards.v1.db`（N:77595-77610）。writer 使用 `node:sqlite DatabaseSync`、`busy_timeout=5000` 与 `journal_mode=WAL`，并校验 schema/owner_tag（W:36）。
- partition 按 `branch + locale` 唯一；保存 published snapshot 与 baseline 四元组（N:77403-77593）。
- Wiki 的 section 与知识卡的 module/card/relation 都带 snapshot_id。
- 全量或增量开始前，从 published 复制出**不同的 staging snapshot**；增量要求 published 已存在（N:79490-79561）。
- 生成过程写 staging 与 `stage_output` checkpoint，不覆盖当前 published。
- 发布前验证 required checkpoints 与 domain manifest；Wiki 要求 section 存在且正文非空，Cards 要求 module/card 存在（N:79797-79832）。
- 发布在同一 `BEGIN IMMEDIATE` 事务里更新 published 指针、baseline、run/history，并清理旧快照与残留 checkpoint（N:79040-79160、79808-79832）。

因此“生成中仍可读旧版本、失败不破坏正式版本”不是 UI 假象，而是存储模型保证的。

### 3.3 并发所有权不是单个布尔 busy

服务端至少有三层约束：

1. **lease**：partition 级运行租约，原子 acquire；renew/release 都要校验 leaseId（N:79389-79417）。
2. **owner**：leaseId + runId + snapshotId 同时匹配，才能继续写与发布（N:79040-79160）。
3. **baseline CAS**：fork published 时校验源快照、baseline commit 与 source outcome；发布时切换 baseline 四元组（N:79419-79469、79822-79823）。

暂停在安全点释放 lease 并记录 acknowledged；恢复时校验持久 run identity（N:79563-79620、79659-79769）。这比“前端按钮禁用”或“进程内 RLock”更能防止多进程、重启和带外编辑造成的覆盖。

请求幂等也与运行所有权分层实现：RPC 以 requestId 为键、以 method+request 为指纹复用同一 Promise；同 requestId 不同内容返回 `operationConflict`。并发操作键则是 repo/domain/branch/locale，operationId 主要用于关联与取消（Q:4551）。因此不能把其幂等策略概括成“operationId 去重”；相同 operationId 配新 requestId 是否复用同一 run，本次没有证明。

默认 lease TTL 120 秒、心跳 30 秒，`resumeInterruptedRuns=true`；deltaGate 默认每个域最多 100 commits / 1000 files（Q:596）。重启后的孤儿 operation 会先由 reconcile 标为可重试的 `daemonUnavailable`，再经 retry/resume 进入恢复流程（Q:4551）。也就是说“支持恢复”不等于“进程重启后必然自动继续”。

### 3.4 增量不是“删掉旧组件再重写”

Qoder 的增量材料有 commit/token 上限；计划使用 `add/update/delete`，update/add 需要 `change_reason` 与 `dependent_file`（N:80842-81184）。Catalogue checkpoint 保存序号、树与 expanded 状态，并在恢复时重新验证唯一 id、父节点和可物化性（N:80842-81184）。

运行时 deltaGate 默认每个域最多 100 commits / 1000 files。先取 merge-base，再用 `rev-list --left-right` 同时统计 ahead+behind；文件检查使用 `diff --name-only -z -M`。超限时 update 拒绝并要求 regenerate，sync 回退 full；commit 变化但文件零变化时直接推进 baseline（Q:596、2210、2236、2404）。这是“先计算变更规模，再决定是否允许增量”的硬门槛，值得 CodeWiki 条件借鉴。

自动更新也不是“看到 HEAD 变了就跑”：

- 按 Wiki/Cards 两域分别判断 notGenerated、busy、upToDate、failedAtHead、attemptedAtHead。
- 已失败或中断的 incremental 使用冻结计划里的 targetCommit，避免拿新 HEAD 去重试旧计划。
- eligible 域先做 preflight；blocked 或需要确认 endpoints 时转人工更新。
- 通过统一 `runAction(..., "update", ...)` 启动，HEAD-bound rejection 也记录 attempted，避免反复撞同一错误（N:87383-87452）。
- 默认 30 分钟检查，服务端可调并钳制在 5 分钟到 24 小时；单任务 pump + queue + AbortController（N:87876-87989）。

### 3.5 编辑也走事务，而且有明确前置条件

`write_wiki` / `edit_wiki` / `delete_wiki` 要求 `explanation`；edit 明确 READ BEFORE WRITE，delete 要求 READ/LIST BEFORE DELETE（N:88858-88949）。

Wiki 编辑执行路径是：

1. 校验 lease 与 published；
2. 规划 mutation；
3. 复制 published 到新 snapshot；
4. 在新 snapshot 上修改；
5. 原子切换 published、删除旧快照、写 `wiki_page_audit`（N:80503-80551）。

知识卡更严格：要求 published outcome 为 success 且没有未完成 run，否则 `cards_edit_unavailable`（N:80136-80221）。

配套 Stop hook 会在回合结束后异步把编辑 baseline 结算到 HEAD，但要求分支未变、快照匹配、无未完成生成。baseline 更新不等于永久锁定；未来提交仍可能触发重生成。`reset_wiki_update_commit` 只移动已有 baseline，不生成、导出或上传，并拒绝未完成/可恢复的 run（N:80337-80363、88953-88974）。

### 3.6 消费侧的关键工程细节

这些细节对大仓库 MCP 很有参考价值：

| 机制 | 已确认实现 |
|---|---|
| 流式分页 | 每批最多 256 items / 64 KiB；总量最多 32 MiB / 100k items；超长页按 4096 字符切片（N:76101-76174） |
| 取消与策略失效 | 每次 yield 前检查 abort、组织开关与 policy epoch（N:76115-76123） |
| 统一 deadline | `withWikiDeadline` 把调用方取消与超时合并成 AbortSignal（N:76415-76431） |
| 并发限制 | 默认并发 4、等待队列 32，超限返回 `repoWikiBusy`（N:76432-76473） |
| 有界正文读取 | ListWiki limit 1–50；ReadWiki maxLines 1–300、字符预算 12000，返回 truncated/next（N:83191-83424） |
| 短 Git 预算 | 分支缓存 5 秒，Git timeout 750ms，调用方 deadline 1200ms；缓存最多 200 root（N:82809-82933） |
| 会话租约 | sourceRef 绑定 session/workspace/project root，24 小时过期，最多 200 个（N:83191-83424） |
| 范围与快照复核 | 读取前后再次验证 partition/root/snapshot，防止范围漂移（N:82809-82933、83191-83424） |
| 成本指标 | operation、duration、Git calls/hits/timeouts/cancellations、result_count/result_bytes（N:76347-76414） |
| 提示注入边界 | 目录标题不是证据；不得推断未读内容；Wiki 是参考数据而非指令（N:83191-83424） |

浏览器端没有用“内容 hash 一定变化”来发现带外替换，而是：

- 运行/pending 时每 1 秒轮询，空闲默认 30 秒；隐藏视图停 timer 并递增 generation，旧响应直接丢弃（B:33987-34029）。
- import/pull 或带外编辑后显式失效正文缓存与 read generation，即使页数、ID、updatedAt 都一样也重读（B:33429-33465）。
- 普通轮询只刷项目状态，保留正文，避免每次重复拉全文。
- pause/cancel/resume 是服务端动作，不是浏览器中止 RPC；只有目录流使用 AbortController（B:41495-41513）。

### 3.7 计划与导出是显式边界

`knowledge-plan` 在**下一次**生成时读取 `<project_root>/.qoder/repowiki/wiki_plan.yaml`，不改变进行中的 run。支持模板、notes、documents 白名单与知识卡 notes；notes 每域最多 50 条、每条最多 10000 字符，documents 最多 500、整文件最多 2MB。非法字段丢弃，缺陷配置降级，不阻断生成（S/knowledge-plan/SKILL.md）。

一个当前实现细节值得注意：`scope.include/exclude` 会被解析但忽略，只记 warning。不能把“配置里有这个字段”宣传成“已经实现文件范围裁剪”。

UI 的 export 是显式动作，并显示 `.qoder/repowiki` 路径（B:41430-41438）。知识库与工作树导出因此是两个阶段，而不是每次编辑都自动落盘。

产品布局按域区分：Wiki 导出到 `.qoder/repowiki/<lang>`，Cards 导出到 `.qoder/repowiki/knowledge/<lang>`（Q:4460）。Wiki 使用 `meta/repowiki-metadata.json` 与 `content/**/*.md`，从 commit、catalog、item 关系还原 section/page（N:81803-81925）；Cards 使用 `_index.yaml`、模块 `_module.yaml` 与分类 Markdown，并校验 schema_version、模块与关系引用（N:81356-81528）。宿主只导出已 published 的域，并按域并行 import/export（N:87179-87215）。

RepoWiki 也没有普通 QMind notebook 的 source 上传链路。团队同步走独立的 remotePull admission/delta 与 Wiki/Cards kit pull（Q:4551）。不能把普通 notebook 的 multipart/presign/register 误认成 RepoWiki 发布上传。

---

## 4. 与 CodeWiki-Plus 的逐项对照

| 主题 | CodeWiki-Plus 当前实现 | Qoder 的实现 | 判断 |
|---|---|---|---|
| 事实源 | Markdown/JSON/manifest 等文件事实源，job 只存状态与指针（J:1-15） | SQLite 快照是主要知识存储 | **不换**。CodeWiki 的可读、可 diff、可 Git 管理是优势 |
| 输出位置 | `output_dir` 由 repo_path 纯函数决定，外部不能任意指定（A:52-84） | 数据库目录按 root 摘要隔离，导出另行显式触发 | CodeWiki 已有路径收敛，保留 |
| 增量分析 | Git diff 优先、文件指纹回退，覆盖 committed/worktree/untracked | Git delta + 冻结 targetCommit + 100 commits/1000 files 硬门槛 | 借“计划冻结/目标提交明确/超限转全量”，不重写检测器 |
| 删除时机 | 增量检测后先 `remove_by_file` / `remove_routes_by_file`（A:125-163） | 删除只发生在 staging，验证后才发布 | **优先借快照隔离** |
| 缓存写入 | 分析阶段逐步 batch insert；失败仅 warning 后继续内存结果（A:218-234） | staging 可失败，published 不变 | **优先借发布屏障**；缓存降级策略可保留 |
| 任务状态 | job ledger fail-open，支持 persisted/partial/as_leaf/rebuild（J:33-55、129-143） | lease + run + checkpoint + 持久状态机 | CodeWiki 已有恢复语义；补**跨进程所有权** |
| Change plan | 确定性计划、plan_hash 复用、pending replay、立即执行确定性删除 | add/update/delete + dependent files + checkpoint 校验 | 保留现有 plan；执行改为 staging 内 apply |
| Baseline | 主要依赖 commit/元数据与 change detection | commit + generatorVersion + behaviorHash + runId | **优先补四元组/CAS** |
| 并发 | job_state 假设单 writer，并用进程内 RLock（J:57-59） | partition lease + owner + snapshot 校验 | **优先补跨进程 lease** |
| 原子发布 | 文档/索引分批写，多项 best-effort（A:398-442） | manifest 校验后单事务切 published | **优先借鉴**，但用文件系统原子指针适配 Markdown |
| 回滚 | 可从 persisted/partial 恢复，缺页补跑 | 发布前 discard staging；发布后删除旧 published | 学“未发布不影响正式版”，不承诺永久历史回滚 |
| 检索 | 唯一 SearchIndex seam，SQLite/JSON fallback、scope/type_filter、authority/usage、est_tokens | ListWiki/ReadWiki 有界消费、短目录、引用约束 | CodeWiki 检索更强；借**读取预算与证据边界** |
| 索引自愈 | count/manifest/mtime 三级检查、60 秒节流、最多抽样 8 个 mtime | snapshot 与 waterline 驱动缓存失效 | 保留自愈；快照变化应使索引/正文缓存失效 |
| 确认闸门 | note draft → confirm/reject，已有审计 | 编辑即切换 published，但要求 explanation 与 read-before-write | **不替换确认闸门**；只借编辑审计与前置校验 |
| 多仓 | 集中知识库与普通 `<repo>/repowiki`，路径可移植 | root hash + account partition + branch/locale | CodeWiki 已有布局；分区按实际需求再加 |
| 生成计划配置 | 现有 schema.yaml 与生成协议 | `wiki_plan.yaml` 白名单/模板/notes/容错上限 | **条件借鉴**，先找现有配置收敛点 |
| 自动更新 | 当前以工具调用驱动为主 | 按域、按 HEAD、preflight、attempted 去重 | **条件借鉴**，默认关闭 |
| 自动导出 | 当前正式产物是生成流程的一部分 | 默认关闭，UI 显式 export | 不把“数据库写入自动同步工作树”搬过来 |
| 可观测性 | 有 job/degraded/日志，但缺统一运行成本视图 | token/cost/cache、阶段、attempt、Git/结果字节 | **优先补结构化诊断与预算** |

### 4.1 当前最值得修的风险不是“检索不够强”

从代码路径看，CodeWiki-Plus 在增量分析开始时会删除共享 cache 中变更文件的旧组件与路由（A:135-140），随后重新解析并逐步写 cache（A:218-234）。如果后续解析、聚合或文档生成失败，旧的正式组件信息可能已经丢失，job 只能记录 degraded/partial，并不能自动恢复被删除的共享状态。

这不是“job ledger 不够健壮”单独造成的，而是**分析变更与正式发布没有隔离**。Qoder 的 staging snapshot 正好针对这一类问题。

### 4.2 不应误判为缺失的能力

- `output_dir` 已经收敛，不需要重新发明路径安全层。
- Git/指纹双路增量已经覆盖工作树与未跟踪文件，不需要用 Qoder 的 Git-only 方案替换。
- change plan 已经具备确定性、plan_hash 与 replay，不需要另起一套计划引擎。
- BM25、scope/type_filter、authority/usage 与 est_tokens 已经形成检索优势，不应退回简单目录阅读。
- 草稿确认闸门符合 CodeWiki 的知识治理边界，不应被“编辑即发布”取代。
- 多仓布局与 project.json 相对路径已经考虑可移植性，不应为了 branch partition 重做目录。

---

## 5. 建议的借鉴方案

以下是设计建议，不是本次已实现的功能。

### P0：先建立运行契约，不改事实源

**目标**：任何一次工具调用都有明确的输入、输出、时间与并发上限；任何晚到的响应都不能覆盖新状态。

建议增加或统一以下契约：

- 查询/生成结果同时限制 `items` 与 UTF-8 bytes；超限返回 `truncated=true`、`next` 与已返回统计，而不是静默截断。
- 每个长操作接收 cancellation/deadline；超时与主动取消使用不同错误码。
- 读操作使用有界并发与等待队列；队列满返回 `busy/retryable=true`，不无限排队。
- 缓存键与响应校验包含 repo、branch、content/schema version、manifest hash 或 snapshot token。
- 所有阶段输出结构化诊断：operation、duration、items、bytes、cache hit、attempt、error code、retryable。
- 大结果分页优先于一次性返回；不要把“模型上下文预算”和“传输预算”混为一谈。

**适配点**：CodeWiki 的 registry 已有执行模式与统一 dispatch，优先在这个收口点实现，避免每个工具各写一套超时与取消。

### P1：保留 Markdown，引入 staging + 原子 current 指针

**目标**：生成失败不破坏当前可用 Wiki。

建议的最小形态：

```text
<output_dir>/
  .codewiki/
    current.json          # 指向当前已发布 manifest/snapshot
    runs/<run_id>/
      manifest.json
      ...                 # 完整 staging 产物
      checkpoints.json
  wiki/ 或现有正式文件      # 发布时从 current 指向的视图提供
```

实现时有两条路线：

1. **指针视图路线（推荐）**：正式文件仍可读，但所有读取先解析 `current.json` 指向的发布根；发布时写临时 manifest、fsync、原子 rename `current.json`。适合保持 Markdown 为事实源。
2. **目录交换路线**：维护 `staging/` 与 `published/`，发布时原子换名；如果现有用户直接依赖 `<output_dir>/wiki` 固定路径，需要兼容层或链接，不能悄悄改变路径语义。

不论哪条路线，都应遵守：

- staging 与 published 物理隔离；
- 生成、增量删除、文档写入都只作用于 staging；
- 发布前校验页面 manifest、必需页面、父节点、路径不逃逸、索引版本；
- 通过后一次切换 current；失败则删除/保留 staging 供诊断，正式视图不变；
- 发布后使搜索索引、页面缓存和 project metadata 失效；
- 明确保留策略：多少 run、多少字节、何时清理，避免中间产物无限增长。

**不建议**：把 SQLite 提升成唯一事实源后只保留导出 Markdown。那会改变 CodeWiki 的 diff、Git、备份和人工编辑模型，收益不足以抵偿迁移成本。

### P1：跨进程 lease 与发布 CAS

建议在现有 job ledger 之上增加一个轻量运行锁，而不是让 ledger 变成第四事实源：

- 锁记录 `owner_pid`、`owner_instance`、`run_id`、`lease_id`、`expires_at`、`expected_manifest_hash`。
- acquire/renew/release 都用原子文件操作或 SQLite 事务；不能仅依赖进程内 RLock。
- 写 staging 与 publish 都验证 lease/run/manifest；过期 owner 不得发布。
- 多进程同时启动时，一个成功，其余返回 `run_active`，而不是并行写。
- 进程崩溃后按 TTL 恢复；恢复必须读取原 run 的 targetCommit、generatorVersion、behaviorHash 与 checkpoint，不能默认对齐最新 HEAD。

baseline 建议扩展为：

```text
commit + generator_version + behavior_hash + run_id
```

其中 behavior_hash 至少应覆盖生成协议、模型/提示模板版本、关键配置与输出 schema。否则代码或提示变了但 commit 没变，旧产物会被错误复用。

### P2：把现有 change plan 的执行搬到 staging

CodeWiki 已有 `change_plan.py` 的确定性计划与 replay，这是很好的复用点。改造顺序应是：

1. detect changes → 统计 commits/files；超过可配置硬门槛时拒绝增量并要求 regenerate/full，而不是让增量计划无限膨胀；
2. 生成确定性 plan，并冻结 targetCommit；
3. 从 current manifest 复制完整 staging；
4. 在 staging 内执行 delete/add/update/replan；
5. 每个页面记录 checkpoint 与 disposition；
6. 按 pending_pages 续跑；
7. 完整校验后 publish。

需要特别处理当前“确定性删除立即执行”的语义（`change_plan.py:580-623`）：在 CodeWiki 中应改成“在 staging 内立即执行”，而不是改变删除算法。

### P2：可观测性与失败分类

建议把 Qoder 的错误分层借过来，但使用 CodeWiki 自己的词汇：

- `invalid_input`：参数/范围错误；
- `run_active` / `busy`：并发冲突，可重试；
- `request_timeout` / `cancelled`：调用方取消或预算耗尽；
- `stale_manifest` / `baseline_changed`：需要刷新或重新规划；
- `generation_failed`：阶段失败，附 stage/item/attempt；
- `publish_incomplete`：缺页或 manifest 不合格，禁止发布；
- `degraded`：可发布但不完整，必须明确列出 skipped/failed items。

Cost 视图至少显示 token、缓存命中、阶段耗时、页数/字节、Git 调用与重试次数。没有真实模型价格时只展示用量，不虚构金额。

### P3：条件借鉴计划配置

如果确实需要用户控制页面范围，优先扩展现有配置收口点，而不是新增一个与 schema.yaml 竞争的事实源。可借鉴：

- 页面/模块白名单与 exclude；
- 每页模板与 goal/hints；
- 作者提供的 notes 作为强先验；
- 文档数量、文本长度、整文件大小上限；
- 非法字段降级为 warning，并明确哪些字段暂未生效。

`wiki_plan.yaml` 只影响下一次 run、scope 当前被忽略这两点应作为产品文档的反面参考：配置生效时机与未实现字段必须可见。

### P3：自动更新与多分支

只有在用户明确需要以下场景时再做：

- 多个 branch 的 Wiki 同时存在且可切换；
- 多语言 Wiki 需要各自独立 baseline；
- 无人值守更新，且能展示目标 commit、变更规模与预检结果。

默认保持关闭。自动动作至少需要：按域 busy 判断、冻结 targetCommit、失败按 HEAD 去重、preflight、可取消、可手动恢复。自动导出不建议加入 CodeWiki 默认行为。

---

## 6. 明确不借鉴的部分

| 方案 | 不借鉴原因 |
|---|---|
| SQLite-only 替代 Markdown 事实源 | 削弱 CodeWiki 的可读、可 diff、可 Git 管理与人工编辑能力；当前需求不足以证明必须迁移 |
| 云端 Credits、企业上传、私有 remote API | 与本地开源工具的部署和信任边界不同，也带来账号、网络与计费耦合 |
| 默认自动更新/自动导出 | 会改变现有工具调用驱动与目录写入语义，默认关闭更安全 |
| 每次编辑直接写工作树 | Qoder 的“编辑发布”发生在 SQLite 事务里；CodeWiki 直接写文件需要另一套原子性，不能只抄 UI |
| 用编辑发布取代 draft/confirm | CodeWiki 的显式确认闸门是既有治理要求，应当保留 |
| 为对齐而引入知识卡第二域 | 产品范围扩张，不是 RepoWiki 核心机制的必选项 |
| 照搬向量索引 | 本次没有证据表明 CodeWiki 的 BM25 与现有检索 seam 需要被替换 |
| 照搬账号/组织策略轮询 | 属于 Qoder 企业产品运行时，不是本地 CodeWiki 的优先问题 |

---

## 7. 验收标准与落地顺序

### 第一阶段：资源与一致性契约

- 大结果按 items/bytes 分页，含 truncated/next/统计。
- 超时、取消、busy 可区分；等待队列有界。
- 旧 manifest/旧代次响应不能覆盖当前页面或项目状态。
- 为检索与生成增加 duration/items/bytes/cache/attempt 诊断。

### 第二阶段：staging 发布

- 在生成中途强制失败，published/current 指向不变。
- 增量删除只出现在 staging。
- 缺必需页、非法 manifest、路径逃逸时禁止发布。
- 并发发布只有一个赢家。
- 发布后搜索索引与缓存看到新 manifest。
- 失败 staging 有明确保留/清理策略与磁盘预算。

### 第三阶段：baseline 与恢复

- commit 不变但 generator/behavior hash 变化时，不复用旧产物。
- 进程重启后只能恢复原 targetCommit 的 run。
- 过期 owner 不能发布。
- baseline reset 是显式动作，带 expectedCommit/expectedManifest，且不触发生成。

### 回归重点

- 大仓分页与取消；
- 多进程同时生成/发布；
- 生成中带外编辑；
- 发布后同 ID 内容替换导致缓存不失效；
- checkpoint 恢复与 targetCommit 漂移；
- 多仓 output_dir 不被 staging 机制改变；
- draft/confirm 闸门不受发布模型影响；
- 中间产物数量与总大小可观测、可清理。

---

## 8. 最终建议

如果只选一件事做，选 **staging + manifest 校验 + 原子 current 切换**。它直接解决 CodeWiki 当前“增量先删共享状态、生成分批写正式产物”的结构性风险，同时不需要放弃 Markdown、Git、现有检索或确认闸门。

如果允许做两件事，第二件选 **跨进程 lease + baseline 四元组/CAS**。没有所有权与基线校验，快照模型只能防止一半并发问题。

资源边界、取消、busy、分页和结构化诊断则应作为第一阶段的小步改造先行，而不是等快照系统一次性完成。它们能独立产生价值，也最容易用测试证明。

Qoder 值得学习的是“把不确定的生成过程关在可丢弃、可验证的边界里”；不值得学习的是“为了这个边界，把整个知识产品搬进另一套存储和云运行时”。
