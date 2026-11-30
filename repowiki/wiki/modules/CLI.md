---
type: Module
title: CLI
description: CodeWiki 的命令行入口层，负责解析用户命令、加载配置、调用后端文档生成、展示进度并产出可选的 GitHub Pages 可视化页面。
metadata:
  resource: codewiki/cli/
tags: [cli, click, configuration, documentation-generation, github-pages]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:11:15Z }
status: stable
stale_after: 2027-02-28
---

# CLI

## 模块职责

`CLI` 是 CodeWiki 面向终端用户的入口层。它使用 Click 注册 `config`、`generate`、`mcp`、`version` 等命令，把命令行参数转换为后端 `DocumentationGenerator` 可消费的配置，并在生成过程中展示进度、错误和最终产物摘要。

当前模块树为其分配了 5 个叶子模块，共覆盖 254 个组件、37 个源码文件。CLI 层不实现代码分析算法，而是承担命令解析、配置持久化、Git 操作、后端适配和横切工具调用。

## 子模块架构

| 子模块 | 组件数 | 文件数 | 职责 |
| --- | ---: | ---: | --- |
| [CLI_Adapter](CLI_Adapter.md) | 7 | 1 | 封装 `DocumentationGenerator`，注入 CLI 配置、创建任务对象并本地推进阶段进度 |
| [CLI_Commands](CLI_Commands.md) | 55 | 11 | `config`、`generate`、`mcp` 等命令解析与流程编排 |
| [CLI_Config](CLI_Config.md) | 54 | 5 | 配置与密钥管理、Git 分支与提交、HTML 生成、任务数据模型 |
| [CLI_Utils](CLI_Utils.md) | 100 | 10 | 进度显示、错误模型、仓库校验、文件系统安全写入、日志与后处理提示 |
| [MaintenanceScripts](MaintenanceScripts.md) | 38 | 10 | 安装、钩子、技能同步、发布与维护脚本 |

```mermaid
graph TD
    U[终端用户] --> MAIN[codewiki/cli/main.py]
    MAIN --> CFGCMD[[CLI_Commands: config]]
    MAIN --> GENCMD[[CLI_Commands: generate]]
    MAIN --> MCPCMD[[CLI_Commands: mcp]]
    MAIN --> VER[version]

    CFGCMD --> CFGMGR[[CLI_Config: ConfigManager]]
    CFGCMD --> UTILV[[CLI_Utils: validation / errors]]

    GENCMD --> CFGMGR
    GENCMD --> REPOVAL[[CLI_Utils: repo_validator]]
    GENCMD --> GIT[[CLI_Config: GitManager]]
    GENCMD --> ADP[CLI_Adapter](CLI_Adapter.md)
    GENCMD --> INSTR[[CLI_Utils: instructions]]

    ADP --> BE[[LLM_Backend: DocumentationGenerator]]
    ADP --> PROGRESS[[CLI_Utils: ProgressTracker]]
    ADP --> JOB[[CLI_Config: DocumentationJob]]
    ADP --> HTML[[CLI_Config: HTMLGenerator]]

    CFGMGR --> FS[[CLI_Utils: fs]]
    HTML --> OUT[docs/ 或 GitHub Pages 产物]
    MCPCMD --> MCP[MCP_Server](MCP_Server.md)
```

## 组件职责

### CLI_Commands

命令层是用户交互的主入口。`config` 子命令管理 API Key、模型与 Agent 指令；`generate` 子命令负责仓库校验、配置合并、可选 Git 分支、后端调用和结果展示；`mcp` 子命令切换到 MCP 服务器模式。

`generate` 会把运行时选项与持久化配置合并为统一的 `Configuration` 和 `AgentInstructions`，再交给适配层。命令层还负责把后端异常映射为用户可理解的错误文本和退出码。

### CLI_Config

`ConfigManager` 优先使用系统密钥环保存凭据，在密钥环不可用时回退到权限受限的配置文件。`CODEWIKI_NO_KEYRING=1` 可强制使用文件模式。

`GitManager` 处理文档分支创建、提交和推送相关流程；`HTMLGenerator` 读取模块树和元数据生成静态索引页；`Configuration`、`DocumentationJob` 和 `AgentInstructions` 是 CLI 与后端之间的数据模型。

### CLI_Adapter

`CLIDocumentationGenerator` 是 CLI 与后端生成引擎之间的桥接点。它把 CLI 配置转换为后端 `Config.from_cli(...)`，设置日志上下文，调用依赖分析、模块聚类和文档生成三个阶段，并通过 `ProgressTracker` 上报进度。

适配层隔离了 Click 命令对象与后端引擎，使后端不需要感知终端 UI、命令行参数或退出码。

### CLI_Utils

工具层提供统一的 `CodeWikiError` 层级和退出码映射，覆盖配置、仓库、API 和文件系统错误。`repo_validator` 校验仓库路径与语言可识别性，`fs` 负责安全写入与删除，`progress` 提供阶段权重和 ETA，`instructions` 生成后续操作提示。

### MaintenanceScripts

维护脚本覆盖安装、IDE 钩子、技能同步、版本发布和仓库清理等操作。它们不是 `codewiki generate` 的运行时必经路径，但构成开发者维护 CLI 安装与发布链路的入口。

## 跨模块数据流

```mermaid
sequenceDiagram
    participant U as 用户
    participant CMD as CLI_Commands.generate
    participant CFG as CLI_Config.ConfigManager
    participant UT as CLI_Utils
    participant ADP as CLI_Adapter
    participant BE as LLM_Backend
    participant OUT as 输出目录

    U->>CMD: codewiki generate --create-branch
    CMD->>CFG: load / is_configured / get_api_key
    CFG-->>CMD: Configuration + 凭据
    CMD->>UT: validate_repository
    UT-->>CMD: 仓库路径与语言
    CMD->>CFG: GitManager.create_documentation_branch
    CMD->>ADP: 构造 CLIDocumentationGenerator
    ADP->>BE: Config.from_cli + 后端生成
    ADP->>ADP: 本地创建 DocumentationJob 并推进 ProgressTracker
    BE-->>ADP: 生成结果 / 异常
    ADP->>CFG: HTMLGenerator.generate（可选）
    ADP-->>CMD: 文件列表与统计
    CMD->>UT: display_post_generation_instructions
    CMD-->>U: 完成摘要
```

## 设计约束

- **CLI 与后端单向依赖**：命令层依赖适配层，适配层依赖后端；后端不得导入 Click 命令对象。
- **凭据不明文落日志**：API Key 从密钥环或受限文件读取，命令输出与进度日志不能暴露密钥。
- **运行时配置覆盖持久配置**：命令行选项优先于配置文件，合并结果必须一次性传给后端，避免后端重新读取不同来源。
- **Git 操作必须显式触发**：只有用户传入 `--create-branch` 等选项时才修改分支或提交，普通生成不能改变仓库 Git 状态。
- **错误必须映射为稳定退出码**：配置、仓库、API 和文件系统错误分别处理，不能统一吞为成功。
- **维护脚本与运行时命令分离**：安装、钩子和发布脚本可以调用 CLI 能力，但不应被导入生成主流程。

## 相关模块

- [CLI_Adapter](CLI_Adapter.md)：后端生成引擎的 CLI 桥接层。
- [CLI_Commands](CLI_Commands.md)：命令解析与流程编排。
- [CLI_Config](CLI_Config.md)：配置、密钥环、Git、HTML 与任务模型。
- [CLI_Utils](CLI_Utils.md)：进度、错误、校验、日志和文件系统工具。
- [MaintenanceScripts](MaintenanceScripts.md)：安装、钩子、技能同步与发布维护入口。
- [LLM_Backend](LLM_Backend.md)：CLI 触发的文档生成引擎。
- [DependencyAnalyzer](DependencyAnalyzer.md)：后端依赖分析实现。
- [Frontend](Frontend.md)：CLI 生成静态文档的可视化消费方。
- [MCP_Server](MCP_Server.md)：`codewiki mcp` 启动的服务端。
- [SharedConfig](SharedConfig.md)：CLI 与后端共享的配置语义。
