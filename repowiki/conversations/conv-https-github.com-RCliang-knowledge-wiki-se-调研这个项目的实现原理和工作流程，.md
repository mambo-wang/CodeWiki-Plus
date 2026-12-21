---
type: Conversation
title: "conversation 20261220T104544Z"
status: distilled
stale_after: 2027-03-20
generated: { by: codewiki/5.17.4, at: 2026-12-20T10:45:44Z }
captured_at: "2026-12-20T10:45:44Z"
content_hash: "sha256:b2a689624530da104a167bba9df9a41d6c7ecb04fdb03ae5c8ea6cc437459b97"
friction_score: 0
friction_signals: "correction=0,interrupt=0,repeat=0,user_turns=3"
keep_raw: false
link_to: ""
source_session: "eb5b46ecbba34a92b4e0e1e6c651ac72"
task_id: "他山之石"
turn_count: 58
---

# Conversation Transcript

user: https://github.com/RCliang/knowledge-wiki-se 调研这个项目的实现原理和工作流程，并看一下是否值得我们codewiki-plus项目借鉴   @command://wayfinder  ，我其实文档导入功能是否可以参考此项目做优化
assistant: [tool: use_skill · research]
assistant: 我来调研这个项目。先克隆仓库到本地，同时了解我们 codewiki-plus 现有的文档导入功能。

[tool: execute_command · git clone --depth 1 https://github.com/RCliang/knowledge-wiki-se.git "d:\repos\CodeWiki-Plus\.scratch\research\knowledge-wiki-se" 2>&1]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki]
assistant: 克隆命令的 stderr 是 git 的正常进度输出，先确认克隆结果并浏览项目结构。

[tool: list_dir · {"target_directory": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se"}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\README.md"}]

[tool: list_dir · {"target_directory": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki"}]
assistant: README 信息量很大。现在深入读核心实现——重点是 5 阶段流水线、文档预处理（导入）、增量更新这三块，这与用户关心的「文档导入功能优化」直接相关。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki\\pipeline.py"}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki\\preprocess.py"}]
assistant: 继续深入调研。先看 knowledge-wiki-se 的增量同步、工具沙箱和合并机制，同时了解 codewiki-plus 现有的文档导入实现。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki\\incremental.py"}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki\\tools.py", "limit": 150}]
assistant: 现在看 knowledge-wiki-se 的合并机制和飞书同步，同时了解 codewiki-plus 现有的文档导入实现。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki\\merge.py"}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\source_ingest.py"}]
assistant: 继续看 worktree 隔离、飞书同步机制，以及 codewiki-plus 的 batch_ingest 做对比。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki\\worktree.py"}]

[tool: list_dir · {"target_directory": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki\\sync"}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki\\sync\\feishu.py", "limit": 120}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki\\runner.py", "limit": 100}]
assistant: 现在看 codewiki-plus 导入文档后的处理流程，以及 knowledge-wiki-se 的提示词设计，做最后对比。

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\batch_ingest.py]

[tool: list_dir · {"target_directory": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\prompts"}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\prompts\\extractor_system.md"}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\prompts\\wiki_schema.md"}]
assistant: 再看 codewiki-plus 的 batch_ingest 和导入文档的下游消费方式，完成对比。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\batch_ingest.py", "limit": 80}]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools]
assistant: 再看 codewiki-plus 导入文档的下游消费链路——导入后内容如何进入 wiki，以及 doc_similarity 模块。

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\prompt_server.py]
assistant: 再确认两个关键细节：codewiki-plus 的 source_registry 是否记录文件 hash（增量能力），以及格式转换能力。

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\source_ingest.py]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\prompts\\extractor_system.md"}]
assistant: 核心文件内容已被压缩清理，为确保报告准确，重新读取关键实现文件。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki\\pipeline.py"}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki\\preprocess.py"}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki\\incremental.py"}]
assistant: -

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki\\merge.py"}]
assistant: -

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki\\tools.py", "limit": 120}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki\\runner.py", "limit": 80}]
assistant: -

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki\\sync\\feishu.py", "limit": 100}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\research\\knowledge-wiki-se\\kwiki\\worktree.py", "limit": 80}]
assistant: 核心源码已读完。再快速确认 codewiki-plus 的 source_ingest 关键段落和 docs 目录约定，然后写调研报告。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\source_ingest.py", "offset": 460, "limit": 120}]

[tool: list_dir · {"target_directory": "d:\\repos\\CodeWiki-Plus\\docs"}]
assistant: 发现 `docs/` 下已有一份 `knowledge-wiki-se-调研报告-2026-12.md`，先读它确认是否已有调研成果，避免重复工作。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\knowledge-wiki-se-调研报告-2026-12.md"}]
assistant: 已有报告把「多格式文档预处理」证伪了，但理由（“我们分析代码仓库，不消费 Office 语料”）与 `source_ingest.py` 实际支持 PDF/DOCX/XLSX 导入矛盾——这正是用户今天问的点。先确认我们转换失败/空内容时的落盘行为，再做专项对比。

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\source_ingest.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\source_ingest.py", "offset": 760, "limit": 60}]
assistant: 已有报告（2026-12-08）把「多格式文档预处理」证伪了，理由是“不消费 Office 语料”——但这与 `source_ingest.py` 支持 PDF/DOCX/XLSX 导入的事实矛盾。这正是用户今天问的点，需要专项复核。先确认两个细节：markitdown 依赖声明和 sidecar 的 `[^src:...]` 机制。

[tool: search_content · d:\repos\CodeWiki-Plus\pyproject.toml]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\source_ingest.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\source_ingest.py", "offset": 960, "limit": 40}]
assistant: 已有报告（12-08）总体结论我认同，但它把「多格式文档预处理」证伪的理由是“不消费 Office 语料”——这与我们 `ingest_source` 实际支持 PDF/DOCX/XLSX 导入矛盾，正是用户本次的关注点。先验证 markitdown 对 pptx 的支持情况，再写专项补充。

[tool: execute_command · cd /d d:\repos\CodeWiki-Plus && uv run python -c "from markitdown import MarkItDown; import inspect, markitdown; print(markitdown.__ve…
assistant: [tool: execute_command · cd d:\repos\CodeWiki-Plus; uv run python -c "from markitdown import MarkItDown; import inspect; from markitdown._markitdown import _Ma…
assistant: [tool: execute_command · cd d:\repos\CodeWiki-Plus; uv sync --frozen --extra convert 2>&1 | Select-Object -Last 3]
assistant: [tool: execute_command · cd d:\repos\CodeWiki-Plus; uv run python -c "from markitdown import MarkItDown; import inspect; from markitdown._markitdown import _Ma…
assistant: -

[tool: execute_command · cd d:\repos\CodeWiki-Plus; uv run python -c "from markitdown import MarkItDown; import inspect; src=inspect.getsource(MarkItDown.__ini…
assistant: [tool: execute_command · cd d:\repos\CodeWiki-Plus; uv run python -c "from markitdown import MarkItDown; md = MarkItDown(); print(sorted({c.converter.__name__ …
assistant: -

[tool: execute_command · cd d:\repos\CodeWiki-Plus; uv run python -c "from markitdown import MarkItDown; md = MarkItDown(); print(sorted({type(c.converter).__n…
assistant: markitdown 支持 pptx/eml/html 等，但 `_CONVERTIBLE_SUFFIXES = {".pdf", ".docx", ".xlsx"}` 只放行了 3 种。核心对比已清楚，写补充报告。先看已有报告的 git 状态，避免覆盖未提交内容。

[tool: execute_command · cd d:\repos\CodeWiki-Plus; git status --short docs/knowledge-wiki-se-调研报告-2026-12.md; git log --oneline -3 -- docs/knowledge-wiki-se-调…
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\knowledge-wiki-se-调研报告-2026-12.md", "offset": 100, "limit": 10}]
assistant: [tool: read_lints · {"paths": "[\"docs/knowledge-wiki-se-调研报告-2026-12.md\"]"}]
assistant: [tool: write_to_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.codebuddy\\memory\\2026-12-20.md", "content": "## 2026-12-20\n\n### knowledge-wiki-se 调研（GitHub…
assistant: 调研完成。发现 `docs/` 下已有一份 12-08 的调研报告，但其「多格式文档预处理证伪」结论与 `ingest_source` 实际支持 PDF/DOCX/XLSX 导入矛盾，我已修正该条并补充了第 5 节文档导入专项对比。

## knowledge-wiki-se 实现原理与工作流程

**定位**：Anthropic knowledge-wiki 的自托管改造版——把非结构化文档（txt/docx/pdf/xlsx/pptx/eml/csv）构建成结构化知识 wiki，供只读 Q&A。核心改造是用**确定性 asyncio 管线**替换上游的 Lead Agent + Dynamic Workflow，适配自托管弱模型。

**五阶段流水线**（`kwiki/pipeline.py`）：

```
extract（并发，每批次 CoW overlay）→ resolve（单 agent 处理 open questions）
→ analyze（并发核验补全）→ organize（单 agent 全局去重整理）→ finalize（sweep stubs + lint + commit）
```

**关键机制**：
- **CoW overlay 并发写隔离**（`tools.py`）：Agent 只见 5 个精简工具，写落独立 overlay，跑完由 `merge_overlays` 确定性归并——单写者直取、多写者 add-only 合并（"重复事实便宜，丢失事实不可见"）
- **增量更新**（`incremental.py`）：对比已发布 commit 算 added/modified/deleted，citation 反查受影响页面，只重跑变更批次
- **弱模型护栏**（`runner.py`）：max_steps、重复调用检测、write 上限、搜索连击检测、上下文折叠
- **worktree 隔离构建** + ff-only 发布，失败不污染已发布 wiki

## 借鉴裁决（对照 codewiki-plus 现状）

已有报告的总体结论我认同：**CoW overlay + 确定性合并**是唯一实质增量，登记为 05 票候选；其余多为已有等价物或架构证伪。

但针对你问的**文档导入**，原报告证伪不成立（`ingest_source` 本就支持 PDF/DOCX/XLSX），专项对比后值得借鉴 4 项：

| 优先级 | 借鉴点 | 现状差距 | 成本 |
|---|---|---|---|
| **P0** | 扫描件 PDF 检测 fail-loud | markitdown 只读文本层，扫描件得到空文本仍"导入成功"，`convert_error` 只躺 registry | 纯 Python 判据（40 字/页），零依赖 |
| **P1** | 转换透明度（溯源头+提取说明） | sidecar 无"丢了什么"声明，Agent 分不清"原文如此"与"转换丢失" | frontmatter 加 `convert_status`/`lost_content` 字段 |
| **P2** | 白名单扩容 pptx/eml/html | markitdown[all] 已装对应转换器（实测确认），`_CONVERTIBLE_SUFFIXES` 只放行 3 种 | 一行白名单+测试 |
| **P3** | 文档级增量 citation 反查 | 文档 v2 导入后，引用它的 wiki 页面不会标记 stale | version-sibling 命中时 grep `[^src:name]` 列 `affected_pages` 提示宿主复核 |

不借鉴：视觉模型图片转写（与 LLM 外置架构冲突，P0 已覆盖主要风险）、token 分批打包（为内置 LLM 设计）。

完整对比表见 `docs/knowledge-wiki-se-调研报告-2026-12.md` 第 5 节。P0/P1 纯本地零依赖，建议随 OKF v0.2 backlog 排期；P2 顺手做；P3 可作独立小工单。
user: 继续，接下来做什么，是澄清需求还是写设计方案？
assistant: 直接写设计方案，不需要单独澄清轮。理由：P0-P2 需求明确、机制清晰；P3 的开放问题可以在方案里给出推荐决策并标注备选，比 Q&A 轮次更高效。

写方案前先查一个潜在重叠：仓库里已有 `新鲜度机制设计方案.md` 和 `index_freshness.py`，P3（文档变更→受影响页面提示）可能与新鲜度机制重叠，需要确认边界。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\新鲜度机制设计方案.md", "limit": 100}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\index_freshness.py", "limit": 120}]
assistant: 两个现有机制都不与 P3 冲突（新鲜度是“笔记多久没被验证”的时间性复核，P3 是“文档变更后的受影响面传播”），可以独立设计。现在重读 `source_ingest.py` 关键段落确认实现细节，然后写设计方案。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\source_ingest.py", "offset": 270, "limit": 130}]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\source_ingest.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\source_ingest.py", "offset": 640, "limit": 120}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\source_ingest.py", "offset": 760, "limit": 80}]
assistant: 再看 `_ensure_source_frontmatter` 的 sidecar frontmatter 结构（P1 落点）和 docs 目录的设计文档命名惯例。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\source_ingest.py", "offset": 166, "limit": 60}]

[tool: search_file · *设计方案*.md]
assistant: 信息已齐。最后确认 registry.py 工具描述位置（P2 需同步）和现有测试文件，然后写设计方案。

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\registry.py]

[tool: search_file · test_source_ingest*.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki]

[tool: search_file · test_*ingest*.py]
assistant: [tool: search_file · test_*source*.py]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp]
assistant: 信息已齐：P3 与新鲜度机制正交（时间性复核 vs 事件性传播），`html` 已走文本直读通道无需进转换白名单，sidecar 目前无 frontmatter。直接写设计方案。

[tool: write_to_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\文档导入诚实性增强设计方案-P0至P3四项.md", "content": "# 文档导入诚实性增强设计方案（P0–P3 四项）\n\n> 源起：knowledge-wiki-se…
assistant: [tool: read_lints · {"paths": "[\"docs/文档导入诚实性增强设计方案-P0至P3四项.md\"]"}]
assistant: 直接写设计方案，无需澄清轮——P0-P2 需求明确，P3 的开放问题在方案内给出推荐决策即可。

方案已落盘：`docs/文档导入诚实性增强设计方案-P0至P3四项.md`

## 方案要点

**P0 扫描件 PDF 闸门**（0.5d）：40 字/页判据（pypdf 读页数，markitdown 既有依赖零新增），命中返回 `status: scan_suspected` + `requires_user_confirmation`，仿 version-sibling 门交互——不落盘、由宿主问询，用户确认后以 `allow_scan=True` 放行。

**P1 sidecar 溯源 frontmatter**（0.5d）：`xxx.converted.md` 目前是裸文本，注入 `convert_status: ok|partial|failed` + `lost_content` + `convert_note`，让 Agent 直读成色。写入点收敛在 sidecar 落盘处，不触碰 notes 的 5-writer 约束。

**P2 白名单扩容**（0.25d）：`.pptx/.eml/.msg` 加入 `_CONVERTIBLE_SUFFIXES`（markitdown[all] 已装对应转换器，实测确认）；`.html` 不加——已在 `_TEXT_SUFFIXES` 直读通道，加了只产生冗余 sidecar。需同步 `registry.py:1763` 工具描述。

**P3 citation 反查**（1d）：新增 `_find_citing_pages` grep `[^src:name]`，两个触发点——`retract_source(remove_refs)` 清理前快照统计、overwrite 顶替旧版时——返回 `affected_pages` 提示宿主复核。只提供受影响面事实，不自动重写（LLM 外置，重写权在宿主）。

**正交性核对**（写方案前已查证）：P3 与新鲜度机制不重叠——后者是 `stale_after` 时间性复核，P3 是源变更事件性传播；与 index_freshness（索引-磁盘一致性）也无关。

合计约 2.25 人日，建议 P2 立即做，P0/P1/P3 随 OKF v0.2 backlog 排期。
user: OKF v0.2 backlog  是什么
assistant: 我在 docs/ 里见过这个文件，读一下确认内容。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\OKF v0.2 改进 Backlog（CodeWiki-Plus）.md"}]
assistant: [tool: search_file · *OKF*]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\OKF v0.2 改进 Backlog（CodeWiki-Plus）.md"}]
assistant: 文件名含特殊字符，先列目录拿准确文件名。

[tool: list_dir · {"target_directory": "d:\\repos\\CodeWiki-Plus\\docs"}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\OKF v0.2 改进 Backlog（CodeWiki-Plus）.md"}]
assistant: 文件名被截断了，用命令拿完整文件名。

[tool: execute_command · cd d:\repos\CodeWiki-Plus; Get-ChildItem docs -Filter "OKF*" | Select-Object -ExpandProperty FullName]
assistant: 文件名本身就是截断的（创建时被截断）。直接读它。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\OKF v0.2 改进 Backlog（CodeWiki-P....md"}]
