---
type: Architecture
title: CodeWiki-Plus 架构总览
description: CodeWiki-Plus 是一个由 AI IDE 驱动的代码仓库文档生成与知识管理工具，通过 MCP 服务提供代码分析、结构化 Wiki 生成、知识沉淀、检索、蒸馏和任务记忆能力。
metadata:
  resource: .
tags: [architecture, mcp, codewiki, knowledge-management, llm-wiki]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:11:15Z }
status: stable
stale_after: 2027-02-28
---

# CodeWiki-Plus 架构总览

## 仓库定位

CodeWiki-Plus 用 AI IDE 中的 Agent 驱动代码文档生成：先用 Tree-sitter 等解析器把仓库转换为组件、调用关系、路由和依赖图，再由 Agent 按模块树生成结构化 Markdown；生成结果进入 OKF 格式的 LLM Wiki，并继续参与知识检索、笔记摄取、对话蒸馏、任务记忆和技能编译。

仓库同时提供三种使用面：

- **MCP 服务**：IDE Agent 通过 stdio 调用 53 个工具，完成分析、写文档、查知识、管任务和跑质检。
- **命令行**：终端用户通过 Click 命令配置模型、生成文档、创建 Git 分支和输出静态页面。
- **Web 应用**：FastAPI 界面接收 GitHub 仓库，后台生成文档并提供浏览页面。

本次模块树覆盖 2702 个组件、205 个含组件源码文件，形成 6 个顶级模块、32 个文档模块，其中 28 个为叶子模块。组件覆盖率为 100%。

## 顶层架构

```mermaid
graph TD
    DEV[开发者 / IDE Agent] --> MCP[MCP_Server](modules/MCP_Server.md)
    DEV --> CLI[CLI](modules/CLI.md)
    DEV --> WEB[[Frontend: WebApp]]

    CLI --> BE[LLM_Backend](modules/LLM_Backend.md)
    WEB --> BE
    MCP --> BE

    BE --> DA[DependencyAnalyzer](modules/DependencyAnalyzer.md)
    DA --> CACHE[MCP_Cache](modules/MCP_Cache.md)
    MCP --> CACHE

    BE --> WIKI[(OKF LLM Wiki)]
    MCP --> KS[KnowledgeStore](modules/KnowledgeStore.md)
    KS --> WIKI
    KS --> TASK[(任务记忆 / raw 对话)]
    MCP --> SKILL[SkillCreator](modules/SkillCreator.md)
    SKILL --> SKILLS[(技能草稿)]

    WEB --> VIEWER[[Frontend: DocVisualizer]]
    VIEWER --> WIKI

    SC[SharedConfig](modules/SharedConfig.md) -. 配置 .-> MCP
    SC -. 配置 .-> CLI
    SC -. 配置 .-> BE
    SC -. 配置 .-> DA
```

## 顶级模块

| 模块 | 类型 | 组件数 | 文件数 | 核心职责 |
| --- | --- | ---: | ---: | --- |
| [DependencyAnalyzer](modules/DependencyAnalyzer.md) | 父模块 | 964 | 49 | 多语言代码分析、调用图、路由、服务探测、跨服务匹配、拓扑排序 |
| [CLI](modules/CLI.md) | 父模块 | 254 | 37 | 命令解析、配置与密钥、Git 操作、后端适配、进度与静态页面生成 |
| [Frontend](modules/Frontend.md) | 父模块 | 62 | 9 | Markdown/Mermaid 文档浏览与 GitHub 仓库生成 Web 应用 |
| [MCP_Server](modules/MCP_Server.md) | 父模块 | 1274 | 94 | MCP 协议、工具注册、分析/文档/知识/质量/工作区能力 |
| [LLM_Backend](modules/LLM_Backend.md) | 叶子 | 100 | 13 | 模型调用、文档生成、模块聚类与生成流程编排 |
| [SharedConfig](modules/SharedConfig.md) | 叶子 | 48 | 3 | 仓库、模型、路径、语言与输出目录配置 |

## 模块分组

### DependencyAnalyzer

`DependencyAnalyzer` 按“编排 → 解析 → 建模 → 构图 → 排序”分层，包含 6 个叶子模块：

- [AnalysisPipeline](modules/AnalysisPipeline.md)：仓库输入、调用图分析、服务探测和拓扑可视化。
- [AnalyzerModels](modules/AnalyzerModels.md)：组件、调用、路由和跨服务数据契约。
- [AnalyzerUtils](modules/AnalyzerUtils.md)：符号归一、路径规范化和安全读取。
- [GraphAndSort](modules/GraphAndSort.md)：依赖图、环检测和叶优先顺序。
- [LanguageAnalyzers](modules/LanguageAnalyzers.md)：多语言 Tree-sitter/原生解析器。
- [RouteExtractors](modules/RouteExtractors.md)：HTTP 与消息队列路由提取。

### CLI

`CLI` 包含 5 个叶子模块：

- [CLI_Adapter](modules/CLI_Adapter.md)：CLI 到后端生成引擎的桥接。
- [CLI_Commands](modules/CLI_Commands.md)：`config`、`generate`、`mcp` 等命令。
- [CLI_Config](modules/CLI_Config.md)：配置、密钥环、Git、HTML 和任务模型。
- [CLI_Utils](modules/CLI_Utils.md)：进度、错误、校验、日志和文件系统。
- [MaintenanceScripts](modules/MaintenanceScripts.md)：安装、钩子、技能同步和发布维护。

### Frontend

`Frontend` 包含 2 个叶子模块：

- [DocVisualizer](modules/DocVisualizer.md)：Markdown 转 HTML、Mermaid 渲染和模块树导航。
- [WebApp](modules/WebApp.md)：仓库提交、后台任务、缓存和文档访问。

### MCP_Server

`MCP_Server` 包含 13 个叶子模块：

- [MCP_Core](modules/MCP_Core.md)、[MCP_Cache](modules/MCP_Cache.md)、[MCP_Prompts](modules/MCP_Prompts.md)：协议骨架、缓存和工作流模板。
- [MCP_Tools_Analysis](modules/MCP_Tools_Analysis.md)、[MCP_Tools_Dependency](modules/MCP_Tools_Dependency.md)：仓库分析与依赖查询。
- [MCP_Tools_DocWriter](modules/MCP_Tools_DocWriter.md)、[MCP_Tools_Quality](modules/MCP_Tools_Quality.md)：文档写入、编辑、质检和索引。
- [MCP_Tools_Knowledge](modules/MCP_Tools_Knowledge.md)、[MCP_Tools_Workspace](modules/MCP_Tools_Workspace.md)：知识管理、任务关联和任务记忆。
- [KnowledgeStore](modules/KnowledgeStore.md)：统一知识存储门面。
- [ConversationMemory](modules/ConversationMemory.md)：会话采集、raw 暂存、蒸馏和草稿确认。
- [SkillCreator](modules/SkillCreator.md)：从已确认知识编译技能草稿。
- [IDEHooks](modules/IDEHooks.md)：IDE 会话事件采集与宿主适配。

## 端到端数据流

```mermaid
sequenceDiagram
    participant IDE as IDE Agent
    participant MCP as MCP_Server
    participant DA as DependencyAnalyzer
    participant LLM as LLM_Backend / Agent
    participant WIKI as OKF Wiki
    participant KS as KnowledgeStore

    IDE->>MCP: analyze_repo(repo_path)
    MCP->>DA: 解析仓库并检测变更
    DA-->>MCP: 组件、依赖、路由、处理顺序
    MCP-->>IDE: 结果摘要 + 工作区文件路径
    IDE->>MCP: save_module_tree(module_tree)
    MCP->>MCP: 校验唯一归属并生成 change_plan
    IDE->>MCP: get_prompt / read_code_components
    IDE->>LLM: 按叶优先顺序生成模块文档
    IDE->>MCP: write_doc_file(content_file)
    MCP->>WIKI: OKF 校验、Mermaid 校验、写回
    IDE->>MCP: close_session(repo_path)
    MCP->>KS: 重建 BM25 与 wikilink 索引
    IDE->>MCP: query_wiki / lint_wiki
```

## 架构决策

### MCP 是主要控制面

代码分析和文档生成不需要在服务端配置 LLM。MCP 服务提供确定性能力，IDE Agent 负责阅读组件、调用模型和撰写文档。只有遗留的 `generate_docs` 等黑盒工具需要 CodeWiki LLM 配置。

### 组件 ID 与模块归属必须稳定

组件 ID 采用 `file_path::name`。模块树保存时要求每个组件只有一个 owner，避免同一组件被多个文档重复覆盖。路径使用仓库相对路径和正斜杠，保证跨平台一致。

### 大结果通过文件侧信道传递

组件索引、源码包和处理顺序可能超过 stdio JSON-RPC 的舒适负载。MCP 把这些结果写入 `.codewiki/workspace/`，通道只返回文件路径和摘要，Agent 再按需读取。

### 知识写入必须经过确认闸门

`ingest_note` 和对话蒸馏产生草稿，`confirm_note` 后才进入全局检索语料。任务记忆属于任务进度记录，可直写；通用经验笔记必须保留人工确认边界。

### 文档写入与会话收尾

`write_doc_file` 落盘后会重建目录索引并增量更新 BM25，因此新文档不必等待 `close_session` 才能检索。全部文档写入后仍应调用 `close_session`，清理工作区并全量重建 BM25 与 wikilink 图，完成会话收尾和索引一致性检查。

## 构建与运行入口

| 入口 | 命令或位置 | 用途 |
| --- | --- | --- |
| MCP stdio | `uv run python -m codewiki.mcp.server` | 启动 IDE 工具服务 |
| CLI | `uv run python -m codewiki.cli.main` | 命令行配置与文档生成 |
| 文档服务器 | `codewiki/src/fe/visualise_docs.py` | 浏览已生成 Markdown |
| Web 应用 | `codewiki/src/fe/web_app.py` | GitHub 仓库生成界面 |
| Python 测试 | `uv run python -m pytest -q` | 全量测试 |
| MCP 契约回归 | `uv run python tests/okf_regression_test.py` | 直接执行 handler 契约断言 |
| Lint | `uv run python -m ruff check <files>` | Python 静态检查 |

## 部署形态

CodeWiki-Plus 主要以本地进程运行在开发者机器或 CI Runner 中。MCP 服务器由 IDE 配置中的 stdio 命令启动；CLI 直接访问本地仓库和 `~/.codewiki` 配置；Web 应用可绑定本地或远程端口，但生成任务和缓存仍落在运行进程可写的目录中。

仓库包含容器相关配置，但核心 MCP 工作流不要求常驻容器。对于远程部署，需要显式配置仓库挂载、缓存目录、模型凭据和端口；不能假设 IDE 的 stdio 子进程与 Web 进程共享同一工作区。

## 质量与验证

- 组件分析通过 SQLite 缓存和文件指纹支持增量更新。
- `write_doc_file` 校验 OKF frontmatter、Mermaid 语法和页面路由，并通过 write guard 限制计划外写入。
- `lint_wiki` 检查过期引用、证据漂移、OKF 一致性、孤立页面、循环引用和文档覆盖度。
- `close_session` 清理工作区并全量重建 BM25/wikilink 索引；`write_doc_file` 已在写入时增量更新检索索引。
- 本次模块树统计覆盖 2702/2702 个组件；聚类校验仍提示 1 个 micro page 和 13 个 oversized leaf，属于文档粒度预警，不表示组件遗漏。

## 相关文档

- [文档索引](index.md)
- [文档约定](../schema.yaml)
- [团队记忆融合](team-memory-fusion.md)
- [DependencyAnalyzer](modules/DependencyAnalyzer.md)、[CLI](modules/CLI.md)、[Frontend](modules/Frontend.md)、[MCP_Server](modules/MCP_Server.md)、[LLM_Backend](modules/LLM_Backend.md)、[SharedConfig](modules/SharedConfig.md)
