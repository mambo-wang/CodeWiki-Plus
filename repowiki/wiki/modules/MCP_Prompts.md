---
metadata:
  code_fingerprint: sha256:dd0ef33d1fdd60695014ad7f9dcd0761d95ede69bc67e417432e803fc802f38b
  resource: codewiki/mcp/prompts.py
type: Module
title: MCP Prompts 双通道工作流与文档模板渲染
description: 统一注册 23 条 kebab-case 工作流和 snake_case 文档模板，为 MCP prompts 协议与 get_prompt 工具提供同源渲染、schema 注入和大文件侧通道。
tags: [mcp-prompts, workflow, prompt-template, schema, okf, localization]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z }
status: stable
stale_after: 2027-02-28
sources:
  - { id: prompts, resource: "repo://codewiki/mcp/prompts.py", title: "工作流注册、渲染与 MCP 协议入口" }
  - { id: prompt-server, resource: "repo://codewiki/mcp/tools/prompt_server.py", title: "模板目录、schema 注入与工具通道" }
  - { id: i18n, resource: "repo://codewiki/mcp/i18n.py", title: "目录标题与描述国际化" }
  - { id: resources, resource: "repo://codewiki/mcp/resources.py", title: "prompts catalog 资源" }
aliases: ["MCP_Prompts"]
---

# MCP Prompts

MCP Prompts 将“Agent 应如何执行任务”固化为两类可检索文本：工作流 prompt 描述跨工具步骤，模板 prompt 填充模块、页面或代码分析变量。两类内容共用工作流真源，但通过 MCP `prompts/get` 和 `get_prompt` 工具两个通道暴露，兼容只提供 tools 的宿主。

## Architecture Overview

```mermaid
flowchart TD
    Protocol[MCP prompts/list] --> Registry[_PROMPT_REGISTRY]
    ProtocolGet[MCP prompts/get] --> Renderer[render_workflow_prompt]
    Tool[get_prompt 工具] --> Exact{精确模板名?}
    Exact -->|是| Catalog[_PROMPT_CATALOG]
    Exact -->|否| Workflow[_render_workflow_through_tool]
    Workflow --> Renderer
    Registry --> I18N[i18n 目录]
    Renderer --> Builder[_WORKFLOW_PROMPTS 函数]
    Builder --> Text[工作流 Markdown]
    Catalog --> Params[_workflow_params 与 variables]
    Params --> Schema[读取 schema.yaml]
    Schema --> Resolve[_resolve_prompt]
    Resolve --> Hint[可选 CodeGraph/CBM 提示]
    Hint --> Size{UTF8 大于 4096?}
    Size -->|是且有工作区| File[写 prompt_type.txt]
    Size -->|否| Inline[返回 content]
    File --> Result[JSON file 与 content_length]
    Inline --> Result
    Text --> ToolResult[JSON workflow content]
```

模板名优先精确匹配。`code_analysis`、`impact_review`、`architecture_review` 同时存在于两套命名体系中，连字符工作流不会被错误归一为下划线模板。

## Component Responsibilities

| 组件 | 职责 |
|---|---|
| `_PROMPT_REGISTRY` | 23 条工作流的名称、参数、required 与 auto 标记 |
| `_WORKFLOW_PROMPTS` | 工作流名到构建函数的唯一映射（显式 dict，替代动态 getattr） |
| `render_workflow_prompt` | 渲染工作流，并容忍 kebab-case/camelCase 互换 |
| `workflow_prompt_names` | 按注册顺序返回全部工作流名 |
| `_task_management_wiring_steps` | 生成任务管理接线步骤正文（CLI 优先 + 手动兜底 + AGENTS.md 标记块 + 模拟验证） |
| `prompt_catalog` / `register` | 为协议 list/get 和 catalog resource 提供本地化元数据 |
| `_PROMPT_CATALOG` | snake_case 模板名到描述、用法和渲染类型的映射 |
| `_build_schema_constraints` | 提取必填章节、Mermaid、行数、OKF 与页面路由约束 |
| `_workflow_params` | 合并嵌套 `arguments`/`variables` 与平铺参数，嵌套优先 |
| `handle_get_prompt` | 工具通道分发、路径推导、schema 注入、大 prompt 落盘 |
| `_resolve_doc_type_hint` | 根据调用方 instructions 与 schema 的 doc_types 选择页面类型 |
| `_ENHANCEMENT_HINTS` | 为选定模板追加可选外部图工具提示 |

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `handle_get_prompt` | 6 | 3 | 双家族分发、schema 注入与 4KB 侧通道 |
| `_build_schema_constraints` | 3 | 2 | 项目约定必须进入生成提示 |
| `_workflow_params` | 3 | 2 | 平铺与嵌套参数不得静默丢失 |
| `_resolve_doc_type_hint` | 2 | 1 | 调用方显式约束优先 |
| `_WORKFLOW_PROMPTS` | 3 | 2 | 工作流真源唯一，名称归一需谨慎 |
| `prompt_catalog` | 2 | 1 | 本地化缺失必须可见 |

## Prompt Families

### 工作流家族

工作流覆盖 23 个入口：

- 初始化：`init-wiki`、`init-workspace`、`add-workspace-repo`、`remove-workspace-repo`
- 生成与更新：`generate-wiki`、`incremental-update`
- 分析：`code-analysis`、`impact-review`、`change-review`、`architecture-review`
- 工作区：`workspace-analysis`、`cross-service-trace`
- 知识：`search-wiki`、`quality-check`、`extract-knowledge`、`ingest-note`、`retract-source`
- 知识飞轮：`team-memory-hook`、`distill-conversations`、`task-workflow`、`consolidate-knowledge`、`skill-creator`、`promote-note`

`generate-wiki` 规定 analyze → cluster/save tree → 处理顺序 → 文档 → overview → lint → `close_session`；最后一步用于清理工作区并全量重建检索索引。单次 `write_doc_file` 已重建目录索引并增量更新 BM25，因此会话关闭不是新文档首次可检索的必要条件。`incremental-update` 将 artifact facts、owner 候选、树修复和变更计划纳入受控写入流程。

`init-wiki` 的 schema 定制指引新增 `page_types.module.required_sections`（模块深度骨架权威配置，显式空列表关闭结构要求但证据与反凑字数规则仍生效）与 `lint.documentation_depth`（写后自检与 lint 深度告警，默认 warning 不阻塞）两个键的说明。`generate-wiki` 的逐模块撰写步骤改为：先取 `system_leaf` 通用深度契约（含子模块的父模块改用 `system_complex`），再取 `user` 模板叠加项目 schema 约束；篇幅由可追溯事实密度决定，不设行数下限；Mermaid 图仅在多步骤流程、状态转换或三个以上组件交互时需要，不为凑篇幅增加样板、重复结论或空章节。

`extract-knowledge` 规定 source ingest、骨架扫描、语义去重、证据核验、页面写入、图/搜索验证的顺序。`retract-source` 区分 `flag_stale` 与 `remove_refs`，后者移动到 `.trash` 并清理 frontmatter 引用；正文脚注与派生页面需要另行清理。

### 模板家族

`_PROMPT_CATALOG` 包含聚类、仓库/模块/工作区总览、叶模块与复杂模块 system prompt、用户 prompt、代码/影响/架构评审，以及 entity、concept、source、comparison、query 页面模板和分类、抽取、反思、整合模板。

模板通过 `variables` 占位符填充。`custom_instructions` 与 schema 约束拼接，调用方已有内容不会被 schema 覆盖。输出目录存在时，还注入 `doc_types` 和 `extraction_granularity`。

## Interface Contracts

### MCP 协议通道

`register(server)` 注册 `list_prompts` 与 `get_prompt`。列表结构来自 `_PROMPT_REGISTRY`，标题、描述和参数说明在调用时经 i18n 解析。协议 `get_prompt(name, arguments)` 直接调用工作流渲染器。

### `get_prompt` 工具通道

请求名取 `prompt_type` 或 `name`。缺少名称时返回两个可用列表；未知名称同样返回列表以便纠偏。

工作流工具响应形如：

```json
{
  "prompt_type": "task-workflow",
  "workflow": true,
  "content": "..."
}
```

工作流渲染异常被转换为 `{"error": "Failed to render workflow prompt: ...", "detail": "..."}`，不向宿主抛栈。

模板响应通常包含 `prompt_type`、`description`、`usage_hint`、`content`。当 `repo_path` 存在时，输出目录由当前布局推导，并尝试查找/恢复 session；无 session 时创建轻量 `SessionWorkspace` 以支持大文件写入。仅传 `session_id` 时从活跃会话取输出目录，但仍需工作区对象存在才会落盘。

内容按 UTF-8 字节数判断，超过 4096 字节且工作区可用时写 `prompt_<type>.txt`，响应改为 `file`、`content_length` 和提示；否则内联返回。工作流通道当前直接返回 content，不套用模板的 4KB 落盘逻辑。

## Data and Control Flow

1. 宿主调用工具或 MCP prompt 协议。
2. 工具通道先检查精确模板名；未命中才尝试工作流及名称变体。
3. 工作流路径合并参数并调用对应 builder。
4. 模板路径解析 `repo_path`/`session_id`，确定输出目录和工作区。
5. 从 `schema.yaml` 构造约束文本，追加到 `custom_instructions`。
6. 注入 schema 页面类型与抽取粒度，调用 `_resolve_prompt`。
7. 追加可选 CodeGraph/CBM 增强提示。
8. 按字节阈值决定内联或写文件。

## Business Constraints

### `handle_get_prompt`

- 模板精确名必须先于工作流名称归一（confidence: 0.98）
  > Evidence: `if requested not in _PROMPT_CATALOG:` 后才进入工作流渲染 — 避免 `code-analysis` 被误映射为 `code_analysis` 模板。
- 大于 4096 UTF-8 字节的模板必须优先写工作区文件（confidence: 0.95）
  > Evidence: `len(content.encode("utf-8")) > _FILE_THRESHOLD` — 控制 stdio 通道负载。
- 未知名称必须返回可用模板与工作流列表（confidence: 0.93）
  > Evidence: 错误响应同时构造 `available_types` 和 `available_workflows` — 支持 Agent 自纠偏。
- schema 约束只能追加，不能覆盖调用方 instructions（confidence: 0.92）
  > Evidence: 已有 `custom_instructions` 时执行字符串拼接 — 保留用户特定写作要求。

### `_build_schema_constraints`

- 页面类型路由与 OKF 要求必须来自项目 schema（confidence: 0.94）
  > Evidence: 构建函数读取 required sections、Mermaid、doc_types、OKF 等字段 — 防止提示词与仓库文档规范漂移。
- 未找到 schema 时不能阻断普通模板渲染（confidence: 0.9）
  > Evidence: 调用方仅在获得非空约束时追加 — 无配置仓库仍可使用基础模板。

### `_workflow_params`

- 嵌套参数优先于平铺参数（confidence: 0.96）
  > Evidence: 先更新 `arguments`/`variables`，平铺项使用 `setdefault` — 命令薄壳的显式嵌套值具有最终优先级。
- `prompt_type` 作为标识符时，平铺 `name` 必须作为业务参数保留（confidence: 0.95）
  > Evidence: 该分支从 plumbing 集合移除 `name` — 保证 `remove-workspace-repo` 不丢失仓库名。

### `_resolve_doc_type_hint`

- 调用方自定义 instructions 抑制自动页面类型提示（confidence: 0.93）
  > Evidence: `_has_caller_ci` 为真时优先尊重调用方 — 防止 schema 默认值干扰显式任务。
- schema 定义的 doc_types 优先于硬编码 fallback（confidence: 0.92）
  > Evidence: 注入 `_doc_types` 后再解析 hint — 项目自定义页面类型可以生效。

### `render_workflow_prompt`

- 工作流名称解析需兼容下划线与连字符（confidence: 0.9）
  > Evidence: 未命中时替换 `_`/`-` 后重查 — 兼容 Agent 在两套命名间混用。
- 未注册工作流返回 `None`，不得构造空提示词（confidence: 0.94）
  > Evidence: handler 不存在时直接返回 `None` — 让调用方输出未知名称错误。

## Boundaries and Exceptions

- `_PROMPT_REGISTRY` 的 `auto` 是元数据标记，不在本模块执行 prompt；执行由宿主 Agent 完成。
- i18n 缺键会显示哨兵，工作流正文本身为中文，不随 locale 自动翻译。
- 大文件侧通道依赖工作区布局；集中式布局下文件仍落在对应仓库工作区，而非调用方任意目录。
- 外部 CodeGraph/CBM 提示使用条件语气，本模块不主动调用这些工具。
- `schema.yaml` 约束是生成指令，不构成运行时 schema 校验；实际页面合规由后续 lint 检查。

## Cross-References

- [MCP_Core](MCP_Core.md)：`server.register` 接入协议 prompt，`i18n` 提供本地化，`resources` 暴露 catalog。
- [MCP_Tools_Analysis](MCP_Tools_Analysis.md)：生成/增量工作流驱动该模块的分析、变更丰富和结果落盘。
- [MCP_Tools_Dependency](MCP_Tools_Dependency.md)：代码阅读、影响分析、跨服务追踪工作流消费其查询结果。
- [MCP_Cache](MCP_Cache.md)：提示词生成的 Markdown 随后进入搜索索引和链接图。

## Source Coverage and Regression Checklist

本页把源码覆盖与回归检查合并为一张维护清单。更新对应模块时，先确认 `resource` 与 `sources` 列出的文件仍存在，再逐项核对组件归属、公开接口和副作用；只有源码事实发生变化时才更新正文与约束置信度。

| Source ID | 源码资源 | 回归核对重点 |
| --- | --- | --- |
| `prompts` | `repo://codewiki/mcp/prompts.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `prompt-server` | `repo://codewiki/mcp/tools/prompt_server.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `i18n` | `repo://codewiki/mcp/i18n.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `resources` | `repo://codewiki/mcp/resources.py` | 组件、约束、接口与副作用是否仍与实现一致 |

建议按以下顺序复核：

1. 对照模块树确认本页组件仍只归属当前模块，没有新增孤儿或重复 owner。
2. 对照源码公开签名确认输入、输出、默认值和异常类型没有漂移。
3. 对照调用方确认文件写入、Git 操作、网络请求和进程退出等副作用仍被准确描述。
4. 对照失败路径确认部分成功、回滚、降级和重试语义没有被写成强保证。
5. 对照测试目录确认新增回归用例覆盖本页标记为高置信度的关键约束。
6. 重新运行 Mermaid 校验，确认架构图和时序图仍能渲染。
7. 重新运行 `lint_wiki`，优先处理本页的 stale refs、stale evidence 和 OKF 一致性问题。
8. 如果结论依赖未验证假设，应显式标记 `[candidate]`，不能通过提高置信度掩盖证据缺口。
9. 如果源码行为与页面命名不一致，应记录实际行为并说明限制，不按名称臆测设计意图。
10. 完成写回后调用 `close_session` 重建检索索引，并通过 `query_wiki` 验证本页可被检索。
