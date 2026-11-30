---
type: Module
title: MCP_Server
description: CodeWiki 的 Model Context Protocol 服务端，通过 stdio 向 IDE Agent 暴露代码分析、文档写入、知识检索、任务记忆、技能生成和质量检查等工具。
metadata:
  resource: codewiki/mcp/
tags: [mcp, stdio, ide-agent, knowledge-management, tool-registry]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:11:15Z }
status: stable
stale_after: 2027-02-28
---

# MCP_Server

## 模块职责

`MCP_Server` 是 CodeWiki 与 IDE Agent 之间的协议层。它基于 MCP stdio 传输启动，在初始化握手时公布服务器说明，在 `list_tools` 中返回工具 schema，在 `call_tool` 中把调用路由到对应 handler。当前版本提供 53 个工具，覆盖零 LLM 配置的 IDE 驱动文档流程和需要模型配置的遗留生成流程。

当前模块树为其分配了 13 个叶子模块，共覆盖 1274 个组件、94 个源码文件。除服务器骨架、缓存和 Prompt 外，工具层按分析、依赖、文档、知识、质量、工作区划分；知识存储、对话记忆、技能生成和 IDE 钩子作为独立能力模块接入。

## 子模块架构

| 子模块 | 组件数 | 文件数 | 职责 |
| --- | ---: | ---: | --- |
| [MCP_Core](MCP_Core.md) | 73 | 7 | stdio 服务器、工具注册与分发、Prompt/资源注册、会话与生命周期诊断 |
| [MCP_Cache](MCP_Cache.md) | 71 | 1 | SQLite 分析缓存、组件元数据与懒加载存储 |
| [MCP_Prompts](MCP_Prompts.md) | 38 | 2 | 工作流 Prompt 模板与本地化文本 |
| [MCP_Tools_Analysis](MCP_Tools_Analysis.md) | 136 | 9 | `analyze_repo`、`analyze_workspace`、增量分析与证据读取 |
| [MCP_Tools_Dependency](MCP_Tools_Dependency.md) | 17 | 6 | 组件、依赖、跨服务和影响面查询 |
| [MCP_Tools_DocWriter](MCP_Tools_DocWriter.md) | 151 | 11 | `write_doc_file`、`edit_doc_file`、`save_module_tree`、schema 与处理顺序 |
| [MCP_Tools_Knowledge](MCP_Tools_Knowledge.md) | 160 | 14 | `query_wiki`、`ingest_note`、`ingest_source`、知识确认与 AGENTS.md 生成 |
| [MCP_Tools_Quality](MCP_Tools_Quality.md) | 152 | 16 | `lint_wiki`、问题标注、搜索、索引重建与证据戳 |
| [MCP_Tools_Workspace](MCP_Tools_Workspace.md) | 87 | 9 | 工作区引导、任务关联、任务记忆与对话采集 |
| [KnowledgeStore](KnowledgeStore.md) | 137 | 8 | 统一知识存储门面，连接 Wiki、笔记、任务与记忆 |
| [ConversationMemory](ConversationMemory.md) | 96 | 4 | 会话采集、raw 暂存、蒸馏提交与草稿确认 |
| [SkillCreator](SkillCreator.md) | 31 | 2 | 从已确认知识编译技能草稿 |
| [IDEHooks](IDEHooks.md) | 125 | 5 | IDE 钩子安装、会话事件采集与宿主适配 |

```mermaid
graph TD
    AGENT[IDE Agent] -->|stdio JSON-RPC| SERVER[server.py]
    SERVER --> REG[registry.py]
    REG --> CORE[MCP_Core](MCP_Core.md)
    REG --> CACHE[MCP_Cache](MCP_Cache.md)
    REG --> PROMPTS[MCP_Prompts](MCP_Prompts.md)
    REG --> ANALYSIS[MCP_Tools_Analysis](MCP_Tools_Analysis.md)
    REG --> DEP[MCP_Tools_Dependency](MCP_Tools_Dependency.md)
    REG --> WRITER[MCP_Tools_DocWriter](MCP_Tools_DocWriter.md)
    REG --> KNOW[MCP_Tools_Knowledge](MCP_Tools_Knowledge.md)
    REG --> QUALITY[MCP_Tools_Quality](MCP_Tools_Quality.md)
    REG --> WORKSPACE[MCP_Tools_Workspace](MCP_Tools_Workspace.md)

    ANALYSIS --> DEPAN[DependencyAnalyzer](DependencyAnalyzer.md)
    DEP --> CACHE
    WRITER --> STORE[KnowledgeStore](KnowledgeStore.md)
    KNOW --> STORE
    QUALITY --> STORE
    WORKSPACE --> STORE
    WORKSPACE --> CONV[ConversationMemory](ConversationMemory.md)
    KNOW --> CONV
    STORE --> SKILL[SkillCreator](SkillCreator.md)
    CORE --> HOOKS[IDEHooks](IDEHooks.md)
    WRITER --> LLM[LLM_Backend](LLM_Backend.md)
    ANALYSIS --> CONFIG[SharedConfig](SharedConfig.md)
```

## 组件职责

### MCP_Core

`server.py` 只保留协议骨架：创建 MCP `Server` 实例、注册 `list_tools` 与 `call_tool`、加载 Prompt 和资源注册函数，并通过 `main()` 启动 stdio 服务。工具 schema 和分发规则集中在 `registry.py`，具体实现位于 `tools/`。

生命周期诊断在 `__main__` 入口启用，包括 `faulthandler`、信号处理和 atexit 记录。诊断日志写入 `CODEWIKI_SERVER_LOG` 或 `~/.codewiki/server-lifecycle.log`，用于区分正常 EOF、信号退出、未捕获异常和进程静默死亡。

### MCP_Cache

`AnalysisCache` 使用 SQLite 保存组件索引、文件指纹和分析元数据，`LazyComponentStore` 按需加载大型组件数据，`ComponentMeta` 描述缓存条目。缓存让 `analyze_repo` 可以跳过未变化文件，并让依赖查询避免重复解析仓库。

### MCP_Prompts

Prompt 模块为常见工作流提供模板，包括 Wiki 生成、知识检索、质量检查、任务管理和蒸馏等。模板通过 MCP Prompt 接口暴露，文本支持中英文本地化。

### MCP_Tools_Analysis

分析工具负责仓库和工作区解析、文件变更检测、组件增量更新、分析结果落盘和代码证据读取。`analyze_repo` 会综合 Git 变更、文件指纹和 SQLite 缓存判断是否需要重解析，并生成组件新增、删除、重命名和过期文档证据。

### MCP_Tools_Dependency

依赖工具把分析结果转换为可查询视图，包括组件列表、依赖关系、跨服务拓扑和影响面分析。它们主要读取分析会话或缓存，不重复执行完整仓库分析。

### MCP_Tools_DocWriter

文档工具负责 Markdown 写入、局部编辑、撤销、模块树保存、schema 生成和处理顺序查询。`write_doc_file` 会根据文件名和 `page_type` 路由到 Wiki 目录，校验 OKF frontmatter 与 Mermaid，并通过 write guard 限制越界写入。

### MCP_Tools_Knowledge

知识工具覆盖 Wiki 搜索、笔记摄取、外部源码摄取、冲突检测、确认/驳回和 AGENTS.md 生成。知识写入遵循显式确认闸门：新笔记先进入草稿，确认后才进入全局检索语料。

### MCP_Tools_Quality

质量工具运行 `lint_wiki`，检查过期引用、证据漂移、OKF 一致性、孤立页面、循环引用和覆盖度等；同时提供问题标注、全文搜索、索引重建和证据戳更新能力。

### MCP_Tools_Workspace

工作区工具处理多仓库布局、项目引导、任务关联、任务记忆和会话绑定。它们显式接收 `repo_path`，避免依赖进程内 session 缓存推断仓库归属。

### KnowledgeStore

`KnowledgeStore` 是统一知识存储门面，向上提供查询、摄取、确认、任务记忆和蒸馏等动词式接口，向下连接 Wiki 文件、SQLite 索引、任务目录和记忆文件。它让工具 handler 不必直接理解所有存储布局。

### ConversationMemory

对话记忆模块负责采集会话、写入 raw 暂存区、执行 prepare→submit 蒸馏、生成待确认草稿笔记，以及维护任务记忆。raw 文件是未蒸馏输入，草稿笔记在确认前只作为只读参考。

### SkillCreator

技能生成模块把已确认笔记和场景块编译为 `SKILL.md` 草稿，执行格式与来源校验，并保留双向溯源。生成的技能在确认和安装前不进入生效区。

### IDEHooks

IDE 钩子模块负责检测宿主、安装会话事件钩子、采集对话并触发任务关联或蒸馏提示。采集代码遵循 fail-open 原则：钩子失败不能阻断 IDE 主流程。

## 跨模块数据流

```mermaid
sequenceDiagram
    participant IDE as IDE Agent
    participant REG as registry.dispatch
    participant TOOL as 具体 Tool Handler
    participant CACHE as AnalysisCache
    participant DA as DependencyAnalyzer
    participant KS as KnowledgeStore
    participant OUT as 工具结果

    IDE->>REG: call_tool(name, arguments)
    REG->>TOOL: 校验参数并分发
    alt 分析类工具
        TOOL->>CACHE: 读取文件指纹与组件缓存
        TOOL->>DA: 解析新增或变化文件
        DA-->>TOOL: 组件与依赖
        TOOL->>CACHE: 更新缓存
    else 知识类工具
        TOOL->>KS: 查询或写入知识
        KS-->>TOOL: 文档、笔记或确认状态
    else 文档类工具
        TOOL->>KS: 校验并写入 Markdown
    end
    TOOL-->>REG: 结构化结果
    REG-->>IDE: TextContent / JSON
```

## 设计约束

- **工具契约集中在 registry**：新增工具必须同时提供 handler 和 schema，不能绕过 dispatch 校验直连实现。
- **路径显式传递**：所有仓库相关工具显式接收 `repo_path`，不得依赖 session 缓存猜测归属。
- **大结果落盘**：组件索引、源码包和处理顺序等大型结果写入工作区文件，MCP 通道只返回路径和摘要。
- **知识确认不可绕过**：`ingest_note` 生成草稿，`confirm_note` 才进入正式语料；蒸馏提交不能静默确认。
- **stdio 通道保持纯净**：生命周期日志写 stderr 或文件，不能混入 stdout 的 JSON-RPC 消息。
- **采集与注入 fail-open**：IDE 钩子、会话采集和自动提示失败时只记录并降级，不能使宿主非零退出。
- **写后更新与会话收尾分开**：`write_doc_file` 会重建目录索引并增量更新 BM25，新文档无需等待关闭会话；`close_session` 负责清理工作区并全量重建 BM25/wikilink 索引。

## 相关模块

- [MCP_Core](MCP_Core.md)：协议骨架、注册表、Prompt/资源与生命周期。
- [MCP_Cache](MCP_Cache.md)：SQLite 分析缓存与懒加载。
- [MCP_Prompts](MCP_Prompts.md)：工作流模板。
- [MCP_Tools_Analysis](MCP_Tools_Analysis.md)：仓库与工作区分析。
- [MCP_Tools_Dependency](MCP_Tools_Dependency.md)：组件、依赖、跨服务和影响面查询。
- [MCP_Tools_DocWriter](MCP_Tools_DocWriter.md)：文档写入、编辑、模块树和 schema。
- [MCP_Tools_Knowledge](MCP_Tools_Knowledge.md)：知识检索、摄取与确认。
- [MCP_Tools_Quality](MCP_Tools_Quality.md)：质量检查、搜索与索引重建。
- [MCP_Tools_Workspace](MCP_Tools_Workspace.md)：工作区、任务关联与任务记忆。
- [KnowledgeStore](KnowledgeStore.md)：统一知识存储门面。
- [ConversationMemory](ConversationMemory.md)：会话采集与蒸馏。
- [SkillCreator](SkillCreator.md)：技能草稿生成。
- [IDEHooks](IDEHooks.md)：IDE 钩子与宿主适配。
- [DependencyAnalyzer](DependencyAnalyzer.md)：后端代码分析引擎。
- [LLM_Backend](LLM_Backend.md)：模型调用与文档生成。
- [SharedConfig](SharedConfig.md)：仓库、模型和路径配置。
