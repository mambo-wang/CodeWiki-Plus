# knowledge-wiki-se 调研报告（2026-12-08）

> 源仓库：https://github.com/RCliang/knowledge-wiki-se（克隆于 `D:/repos/knowledge-wiki-se`）
> 调研任务：他山之石 · 本报告为单一项目深度调研，借鉴裁决对照 CodeWiki-Plus 现状逐项给出。

## 1. 项目定位

knowledge-wiki-se 是 Anthropic [knowledge-wiki](https://github.com/anthropics/knowledge-wiki)（Managed Agents 范式）的**自托管改造版**：把非结构化文档语料（txt/docx/pdf/xlsx/pptx/eml/csv）构建成结构化知识 wiki（entities/relations/metrics/open_questions 四区 + `_index.md` + `SKILL.md`），供只读 Q&A 检索。

改造核心（`kwiki/pipeline.py:1-18`）：用**确定性 asyncio 管线**替换上游的 Lead Agent + Dynamic Workflow，适配自托管 OpenAI 兼容服务器（Qwen 等弱模型）。五阶段严格顺序：

```
extract（并发，每批次 CoW overlay）→ resolve（单 agent，处理 open questions）
→ analyze（并发，核验补全）→ organize（单 agent，全局去重整理）→ finalize（sweep stubs + lint + commit）
```

与 CodeWiki-Plus 的根本差异：

| 维度 | knowledge-wiki-se | CodeWiki-Plus |
|---|---|---|
| LLM 位置 | **内置**（自带 AgentRunner 调 OpenAI 兼容 API） | **外置**（MCP 工具 + 宿主 LLM 驱动） |
| 语料 | 文档（Office/PDF/邮件） | 代码仓库（AST/依赖图/模块树） |
| 并发写安全 | CoW overlay + 确定性合并 | 宿主串行（05 票雾区） |
| 增量 | citation 行级追踪 + 变更批次重跑 | git diff + SQLite 缓存 + change_plan |

## 2. 实现原理与工作流

### 2.1 沙箱与 CoW overlay（`kwiki/tools.py`）

Agent 只见 5 个工具（`list_dir/read_file/write_file/patch_file/grep_search`，刻意精简防弱模型选错，`tools.py:12-14`），操作虚拟挂载树 `docs/`（只读语料）+ `wiki/`（可写）。**无 delete 工具**：重命名/合并留一行 `MOVED TO [[slug]]` stub，finalize 阶段 `sweep_stubs()` 统一清理（`tools.py:13-14`、`lint.py:219-230`）。

关键机制是 **overlay**（`tools.py:8-10`）：mount 可携带 overlay 目录，读穿透 overlay→base，写只落 overlay。并发批次各持独立 overlay，物理上不可能互相覆盖；跑完后由 `merge.merge_overlays` 确定性归并回 base。

写入校验（`tools.py:293-329`）：frontmatter 必填 name/description、slug 规则（小写 ASCII + 连字符）、entities 强制 `metadata.type` 枚举、`_schema.md` 为管线保护文件。非法 slug 会被**机械归一化**而非报错拒绝（`tools.py:350-360`，如 `Foo_Bar.md` → `foo-bar.md`），让弱模型第一次写就成功。

### 2.2 确定性 union 合并（`kwiki/merge.py`）

多批次归并规则（`merge.py:1-14`）：

- **单写者文件**：直接采用（含其删除，被信任）；
- **多写者文件**：对 base 做 **add-only 合并**——首批版本为主版本，其余批次相对 base **新增的行**按所在 `## heading` 插回主版本（去重），frontmatter aliases 取并集；**非主批次的删除被忽略**。设计哲学原文："a duplicated fact is cheap for the organizer to fold, a lost fact is invisible"（重复事实便宜、丢失事实不可见，`merge.py:10-11`）。
- 所有 multi-writer 文件进 MergeReport，organizer 阶段优先处理这些文件（`pipeline.py:402-406`）。

### 2.3 增量更新（`kwiki/incremental.py`）

对比已发布 commit 的语料目录，算出 added/modified/deleted（`incremental.py:16-33`；飞书文档的纯修订头变更被忽略，不触发模型工作）。然后：

- **citation 追踪**：wiki 页面内 `[source: slug]` 标记（`incremental.py:12`）。modified/deleted 文档的 slug 命中的 entities 页面进入 affected 集合；删除文档时**行级清理**——只删引用了被删文档的行，全部引用消失则整页删除（`incremental.py:59-77`）。
- **变更批次重跑**：只对 added+modified 文档重新分批跑 extract/analyze，任务指令附带 unified diff 摘录（前 4000 字符，`incremental.py:92-104`）。
- **organize 收窄**：增量模式下 organizer 的 wiki mount 设 `allowed_paths`，只允许编辑受影响页面 + git 变更文件（`incremental.py:107-115`），防止全局整理越权改写。

### 2.4 worktree 隔离构建与发布（`kwiki/worktree.py`）

构建在 detached worktree 上进行；发布要求主仓 clean 且 HEAD 等于构建基线，`merge --ff-only` 快进（`worktree.py:48-52`）；rollback 用 `commit-tree` 保留历史（`worktree.py:60-70`）。构建失败不污染已发布 wiki。

### 2.5 防自托管弱模型退化的 runner（`kwiki/runner.py`）

AgentRunner 是通用 OpenAI 兼容 tool-use 循环，带一组护栏（`runner.py:4-11`）：

- `max_steps` 上限 + 强制无工具收尾轮（`runner.py:45-48`）；
- **重复调用检测**：同 (tool, args) 连续 N 次直接拒绝，再犯终止任务（`runner.py:215-242`）；
- **write_file 同路径次数上限**（默认 2 次：创建 + 一次修正，`runner.py:35`）、**搜索连击检测**（连续 list_dir/grep 不读不写则终止）；
- 畸形 tool-call JSON 容忍回喂（`runner.py:109-115`）、Hermes/Qwen 风格内联 `⟦{"name":...}⟧` 恢复（`runner.py:256-272`）；
- 上下文预算：超限后折叠最早的工具返回（`runner.py:191-201`）；
- 每任务落 transcript JSONL + metrics（usage/耗时/状态）。

### 2.6 lint（`kwiki/lint.py`）

11 项检查：dangling_links（open_questions 红链合法）、path_links、bad_slugs、name_mismatch、bad_entity_types、split_aliases（别名只是"有限公司"这类后缀）、shared_aliases（多实体抢同一别名）、stubs、**not_indexed / indexed_missing**（`_index.md` 与实际文件双向一致性，`lint.py:112-113`）、oversized。其中 5 项 blocking 会 fail 构建（`lint.py:170`）。

### 2.7 断点续传（`kwiki/pipeline.py`）

`Checkpoint` dataclass 持久化到 `runs/<run_id>/checkpoint.json`，**每个任务完成后立即保存**（`pipeline.py:16-17`）；`--resume` 跳过已完成批次与阶段。extract 失败重试耗尽后 ABORT 整个构建（提取不完整则后续无意义，`pipeline.py:10-11`）；analyzer 失败可配置降级继续。

## 3. 借鉴评估（对照 CodeWiki-Plus 现状逐项裁决）

### ✅ 值得借鉴：CoW overlay + 确定性合并 → 05 票候选技术方案

**这是本次调研唯一实质增量。** CodeWiki-Plus 的 05 票（宿主导并行 docgen，`.scratch/competitor-adoption-2026-12/issues/05`）卡在"多 agent 并发写 wiki 互相覆盖、需设计 MCP 返回协议"上，当前回雾区等实测。overlay 提供了一条**不依赖宿主协议**的路径：

- `write_doc_file` / `edit_doc_file` 增加可选 overlay 参数（或 session 级 overlay 绑定），读穿透、写隔离；
- 新增确定性 `merge_overlays` 工具（或 analyze_repo 收尾自动归并），复用其"单写者直取 / 多写者 add-only + 报告"三分法；
- multi-writer 报告喂给宿主做人工裁决（对应其 organizer 优先处理 multi-writer 文件）。

**注意两点**：① union merge 是 add-only，对松散文档可行，对结构化 wiki 页（固定章节）可能产生重复段落——但我们已有页内退化检查兜底（`codewiki/src/page_degeneration.py`）；② 05 票再入场条件不变（01/02 落地后实测串行生成质量与耗时），overlay 只是再入场时的**候选方案之一**，不是立即立项的理由。

### ❌ 已有等价物（不立项）

| knowledge-wiki-se 机制 | CodeWiki-Plus 等价物 |
|---|---|
| not_indexed / indexed_missing 双向索引检查 | `lint_wiki` 的 stale_refs 检查 + fix=true 时 index 自愈重建（`codewiki/mcp/tools/wiki_lint.py:3199-3219`） |
| organize 的 allowed_paths 写收窄 | write_guard enforce 模式（只放行 pending 页面或精确 target） |
| metrics.json + transcripts | MCP 遥测 `<uid>.tool_calls.jsonl` + wiki_stats p50/p95 汇总 |
| strict_entity_types 枚举校验 | schema.yaml + page_type 路由 |
| PROTECTED（`_schema.md` 管线维护） | AGENTS.md 托管块 |
| MOVED TO stub + sweep | write_guard + 文档生命周期工具已有等价能力 |

### ❌ 不适用（架构/领域证伪）

- **runner 防退化护栏**（重复检测/write 上限/搜索连击/内联 call 恢复）：针对自托管弱模型的 agent loop 护栏，我们 LLM 外置、loop 在宿主侧，控制不了。证伪。
- **citation 行级追踪增量**：文档语料的 `[source: slug]` 行级标记不适用于代码仓库（代码引用是 AST 级）；且跨模块传播已被 01 票评估为低频场景降级回雾区，lint 事后兜底够用。证伪。
- **worktree 隔离构建 + ff-only 发布**：与"宿主直接在 repowiki/ 上工作"模式冲突（宿主在主 worktree，工具写隔离 worktree 会路径混乱）；我们逐页生成、失败页可单独重写，无整批污染风险。证伪。
- **checkpoint 断点续传**：我们的文档生成是宿主逐页落盘，文件存在即天然 checkpoint（page_manifest 可对比）；analyze_repo 本身无 LLM 秒级完成。证伪。
- **多格式文档预处理**（docx/pdf/xlsx/pptx/eml）：~~我们分析代码仓库，不消费 Office 语料。证伪。~~ **2026-12-20 复核修正**：此条证伪不成立——`ingest_source` 本就支持 PDF/DOCX/XLSX 导入（`codewiki/mcp/tools/source_ingest.py:291` `_CONVERTIBLE_SUFFIXES`），文档导入是实际存在的功能面。专项对比见第 5 节。
- **resolve 阶段集中处理 open questions**：对应我们的笔记 confirm 流程，领域不同。证伪。

## 4. 结论

knowledge-wiki-se 是"LLM 内置 + 文档语料"路线的成熟实现，其工程亮点（CoW overlay、确定性合并、弱模型护栏、断点续传）均围绕"自带 agent loop 的批处理构建"设计。对 LLM 外置、代码仓库路线的 CodeWiki-Plus：

- **1 项候选借鉴**：CoW overlay + 确定性合并，登记为 05 票（宿主导并行 docgen）雾区再入场时的候选技术方案；
- **6 项已有等价物**、**6 项架构/领域证伪**，不立项。

05 票再入场条件不变：等 01/02 落地后实测串行生成质量与耗时，并行边际收益显著时重新开票，届时 overlay 与"宿主协议显式声明写意图"两条路线对比选型。

## 5. 专项补充：文档导入功能对比（2026-12-20）

> 背景：第 3 节曾将「多格式文档预处理」证伪，理由是"不消费 Office 语料"。但 `ingest_source` 实际支持 PDF/DOCX/XLSX 导入（`codewiki/mcp/tools/source_ingest.py:291` `_CONVERTIBLE_SUFFIXES`），文档导入是真实功能面，故专项复核。

### 5.1 两者文档导入链路对比

| 环节 | knowledge-wiki-se（`kwiki/preprocess.py`） | CodeWiki-Plus（`codewiki/mcp/tools/source_ingest.py`） |
|---|---|---|
| 支持格式 | txt/md/csv/docx/pdf/xlsx/pptx/eml 共 8 种（`preprocess.py:23`） | md/pdf/docx/xlsx 共 4 种（`source_ingest.py:291`），pptx/eml/html 未放行 |
| 转换器 | 自研：pypdf 文本层 + python-docx + openpyxl + python-pptx + email 标准库 | markitdown[all]（实测注册 18 个转换器，含 PptxConverter/OutlookMsgConverter/HtmlConverter，能力已就位但白名单未放行） |
| **扫描件 PDF** | ✅ pypdfium2 渲染整页为 JPEG → 视觉模型转写；无文本层且无视觉模型时**显式报错拒绝**（`preprocess.py:124-127`） | ❌ markitdown PdfConverter 只读文本层，扫描件得到空文本，`convert_error="empty_output"` 仅记 registry 字段，**导入静默"成功"** |
| **图片内容** | ✅ PDF/DOCX/PPTX 内嵌图片 → 视觉模型转写为 `[图片转写]...[/图片转写]` 块；装饰图（<64px、重复图）自动跳过（`preprocess.py:44-104`） | ❌ 图片信息全部丢失 |
| **转换透明度** | ✅ 每份文档盖 `[SOURCE: name | type: pdf | as-of: 2026-03-01 | pictures: 3 transcribed, 1 skipped]` 溯源头 + `[提取说明]`（图片转写可能有误差/内容缺失）（`preprocess.py:337-361`） | ⚠️ sidecar 有 frontmatter，但无"图片未转写、内容缺失"这类诚实性声明 |
| 转换失败处理 | **fail-loud**：不支持的格式直接 raise，"silently skipped document would make the wiki answer as if it said nothing"（`preprocess.py:375-378`） | fail-open：`convert_error` 记字段不阻断导入（`source_ingest.py:366`），下游 Agent 不易察觉 |
| 溯源标注 | `[source: doc-slug | as-of: date]` 行级 citation，增量可按 citation 反查受影响页面 | `[^src:name]` 逐条 claim 标注 + frontmatter `source_ref`，能力等价 |
| 增量更新 | ✅ 对比已发布 commit 语料，added/modified/deleted → citation 反查 affected 页面 → 只重跑变更批次，附 unified diff 摘录（`incremental.py:45-104`） | ❌ 无文档级增量：重复导入同内容走 dedup 拦截，内容变更导入走 version-sibling 门（`source_ingest.py:689-694`），但**已消费该文档的 wiki 页面不会自动更新** |
| 分批打包 | ✅ 按 token 预算分批，大文件按段落切分保留 `[SOURCE:]` 头（`preprocess.py:395-421`） | 不适用（宿主逐文档处理） |

### 5.2 值得借鉴的 4 项（按优先级）

**P0 — 扫描件 PDF 检测与 fail-loud**（成本最低、价值最高）
- 现状：扫描件 PDF 导入后 sidecar 近乎空白，`convert_error="empty_output"` 只躺在 registry 里，宿主 Agent 与用户都无感知，后续 wiki 页面基于空内容生成。
- 借鉴：`preprocess.py:124-127` 的 `MIN_PDF_CHARS_PER_PAGE`（默认 40 字/页）判据——转换后若平均每页字符数低于阈值，返回结果中显式警告"疑似扫描件，文本层缺失，需 OCR 或视觉模型转写"，并建议 `retract_source` 或人工确认。纯 Python 判断，不引入新依赖。
- 落点：`_convert_to_markdown` 返回值增加 `scan_suspected` 字段 + `handle_ingest_source` 返回体透出。

**P1 — 转换透明度：溯源头 + 提取说明**
- 现状：sidecar frontmatter 无"这份文本是怎么来的、丢了什么"的声明，Agent 消费时无法区分"原文如此"与"转换丢失"。
- 借鉴：`stamp()`（`preprocess.py:355-361`）的 `[SOURCE: ...]` 头 + `conversion_note()`（`preprocess.py:346-352`）的 `[提取说明]`。落到我们体系即 sidecar frontmatter 增加结构化字段：`convert_status: partial`、`lost_content: images`、`transcribed_images: N`，并在 `_ensure_source_frontmatter` 中写入。
- 价值：与 OKF v0.2 的可信度理念同向——让下游知道证据的成色。

**P2 — 白名单扩容：pptx/eml/html**
- 现状：markitdown[all] 已装 PptxConverter/OutlookMsgConverter/HtmlConverter（实测确认），`_CONVERTIBLE_SUFFIXES` 只放行 3 种，能力闲置。
- 借鉴：`SUPPORTED` 集合（`preprocess.py:23`）覆盖 8 种格式。扩容只需改一行白名单 + 补测试，零新依赖。
- 落点：`_CONVERTIBLE_SUFFIXES` 增加 `.pptx`、`.eml`、`.html`（可选 `.csv`）。

**P3 — 文档级增量更新（citation 反查）**
- 现态：文档 v2 导入后，引用它的 wiki 页面不会自动标记 stale。
- 借鉴：`incremental.py:59-77` 的 citation 反查——version-sibling 检测命中时，grep 全库 `[^src:name]` 标注，把命中页面列入返回体的 `affected_pages`，提示宿主"这些页面基于旧版本生成，建议复核"。不做自动重写（我们 LLM 外置，重写权在宿主），只做**受影响面提示**。
- 价值：把 version-sibling 门从"拦截重复"升级为"变更传播起点"。

### 5.3 不借鉴的 2 项

- **视觉模型图片转写**：需要配置多模态模型端点，与"LLM 外置、工具纯本地"架构冲突；且我们的语料以代码仓库为主，图片密集型文档是边缘场景。P0 的 fail-loud 已覆盖主要风险（扫描件检测），真有图片转写需求时再议。
- **token 预算分批打包**：为内置 LLM 批处理设计，我们宿主逐文档处理，不适用。

### 5.4 小结

文档导入维度上，knowledge-wiki-se 的核心优势是**转换诚实性**（fail-loud + 溯源头 + 提取说明）与**增量传播**（citation 反查）。CodeWiki-Plus 的 `ingest_source` 在去重/版本门/registry 治理上更精细，但在"转换质量透明"与"变更后受影响面提示"上有明确差距。P0/P1 是纯本地、零新依赖的补强，建议随 OKF v0.2 backlog 排期；P2 一行白名单顺手做；P3 与 version-sibling 门联动，作为独立小工单。
