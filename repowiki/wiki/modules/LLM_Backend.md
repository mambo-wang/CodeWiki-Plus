---
type: Module
title: LLM_Backend
description: 文档生成后端，编排依赖图消费、LLM 模块聚类、逐模块 Agent、父子页面汇总、模型回退、文件编辑和 Mermaid 校验。
metadata:
  resource: codewiki/src/be/
tags:
- llm
- pydantic-ai
- agent
- clustering
- documentation-generation
- mermaid
generated:
  by: codewiki/5.16.8
  at: 2026-11-29 03:10:00+00:00
status: stable
stale_after: 2027-02-28
sources:
- id: repo://codewiki/src/be/documentation_generator.py
  resource: repo://codewiki/src/be/documentation_generator.py
  title: 文档生成编排与降级状态
  last_modified: '2026-10-26'
  content_hash: sha256:a6ed8ba452b73e8cdf23a2623e457088a74712f08431ee71d2dc26794580b20a
- id: repo://codewiki/src/be/backend.py
  resource: repo://codewiki/src/be/backend.py
  title: LLMBackend 抽象与页面级跳过
  last_modified: '2026-10-26'
  content_hash: sha256:ed3343cb7ad39583713c2c83aa328f012022216d1ce50dd1e53c88cdf0c39c97
- id: repo://codewiki/src/be/pydantic_ai_backend.py
  resource: repo://codewiki/src/be/pydantic_ai_backend.py
  title: Pydantic AI Agent 后端
  last_modified: '2026-10-26'
  content_hash: sha256:95759018837155a790c7ddbfbfd60e91212b087d51da36a330b0ce42c1db7318
- id: repo://codewiki/src/be/llm_services.py
  resource: repo://codewiki/src/be/llm_services.py
  title: 模型工厂与 provider 调用适配
  last_modified: '2026-08-18'
  content_hash: sha256:59950e9abd90304338221aabcb551e3330ce1806f6e0207c6d6591e3a96f2b99
- id: repo://codewiki/src/be/cluster_modules.py
  resource: repo://codewiki/src/be/cluster_modules.py
  title: 递归模块聚类与树覆盖检查
  last_modified: '2026-10-26'
  content_hash: sha256:d1526d87e07ae213760ac6cb9fb6bda7c8442e7dec598dd47112daa9376972e6
- id: repo://codewiki/src/be/prompt_template.py
  resource: repo://codewiki/src/be/prompt_template.py
  title: 系统提示词、代码路由和用户提示词
  last_modified: '2026-11-28'
  content_hash: sha256:a8bb154c9ffd68a877a7d020e2ff9f37039605071e7b552bc0eb805cc7a9c300
- id: repo://codewiki/src/be/agent_tools/str_replace_editor.py
  resource: repo://codewiki/src/be/agent_tools/str_replace_editor.py
  title: Agent 文件查看和文档编辑工具
  last_modified: '2026-08-18'
  content_hash: sha256:f71361bcebd8cb246312b30c6bb8181e7bb0e9ef7dba3e6c1ba3f4bdba6775d3
- id: repo://codewiki/src/be/agent_tools/generate_sub_module_documentations.py
  resource: repo://codewiki/src/be/agent_tools/generate_sub_module_documentations.py
  title: 子模块文档生成工具
  last_modified: '2026-08-27'
  content_hash: sha256:514a5821c1e53e02050d0cfaca99c35b24ac9da1de3e6721f752f3e2ded18661
- id: repo://codewiki/src/be/utils.py
  resource: repo://codewiki/src/be/utils.py
  title: Token 计数、复杂度和 Mermaid 校验
  last_modified: '2026-11-26'
  content_hash: sha256:e9c225fd72d1494a97542b14e622bbea12f24e0757930201dfdebbe48e9616be
---

# LLM_Backend

`LLM_Backend` 把依赖分析输出变成模块树和 Markdown 页面。主流程先判断组件代码是否超过模块 token 阈值，超过时调用 LLM 递归聚类；随后按叶子到父节点的顺序运行模块 Agent 或单次补全，生成模块页、父模块页和仓库总览，并在结束时写元数据。

模块树包含 30 个已登记组件，覆盖 `DocumentationGenerator`、`LLMBackend`/`PydanticAIBackend`、模型服务、提示词、聚类、三个 Agent 工具及 Mermaid 校验。它不实现源码解析；上游组件、叶节点和路由由 `DependencyGraphBuilder` 提供。`cache.py` 的缓存组件（`AnalysisCache` 等）归属 [MCP_Cache](./MCP_Cache.md)，不在本模块——历史上曾误归此处，2026-12-01 归属修复后移出。

## Architecture Overview

```mermaid
flowchart TD
    CLI[CLI 或 WebApp] --> Run[DocumentationGenerator.run]
    Run --> Graph[DependencyGraphBuilder]
    Graph --> Leaves[components 与 leaf_nodes]
    Leaves --> Gap[first_module_tree 覆盖检查]
    Gap --> Cluster[cluster_modules]
    Cluster --> Tree[.meta/module_tree.json]
    Tree --> Order[叶子优先处理顺序]
    Order --> Leaf[PydanticAIBackend.run_module_agent]
    Order --> Parent[generate_parent_module_docs]
    Leaf --> Agent[Pydantic AI Agent]
    Agent --> Read[read_code_components]
    Agent --> Edit[str_replace_editor]
    Agent --> Sub[generate_sub_module_documentation]
    Edit --> Mermaid[validate_mermaid_diagrams]
    Parent --> Complete[backend.complete]
    Complete --> LLM[call_llm]
    Leaf --> Pages[模块 Markdown]
    Parent --> Pages
    Pages --> Overview[overview.md]
    Run --> Meta[metadata.json]
```

- **编排层**：`DocumentationGenerator` 掌握目录、模块树、处理顺序、失败聚合和 ledger 镜像（`documentation_generator.py:48-513`）。
- **后端适配层**：`LLMBackend` 定义同步 `complete()` 与异步 `run_module_agent()`；`get_backend()` 当前始终返回 `PydanticAIBackend`（`backend.py:37-66`）。
- **模型层**：`call_llm()` 按 provider 分流；`create_fallback_models()` 为主 Agent 构建 `FallbackModel(main, fallback)`（`llm_services.py:104-126,134-271`）。
- **工具层**：Agent 通过 `CodeWikiDeps` 共享组件表、模块树、仓库路径、文档路径和深度；工具集按模块复杂度变化（`pydantic_ai_backend.py:79-112`）。

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|-----------|-------------|-------|---------|
| cluster_modules | 6 | 4 | 超阈值才聚类，eval 解析模型输出 |
| [DocumentationGenerator](../../../codewiki/src/be/documentation_generator.py).generate_module_documentation | 6 | 4 | 叶子优先，失败聚合，静默缺页不报错 |
| [PydanticAIBackend](../../../codewiki/src/be/pydantic_ai_backend.py).run_module_agent | 5 | 3 | 页面级跳过，工具按文件数选择 |
| str_replace_editor | 5 | 4 | 仓库只读，docs 路径无根目录约束 |
| [DocumentationGenerator](../../../codewiki/src/be/documentation_generator.py).run | 5 | 3 | 覆盖检查复用树，失败仍写元数据 |
| [DocumentationGenerator](../../../codewiki/src/be/documentation_generator.py).generate_parent_module_docs | 4 | 2 | 单次补全，兼容裸 Markdown |
| call_llm | 5 | 3 | provider 分流，token 参数重试一次 |
| generate_sub_module_documentation | 4 | 3 | 递归受深度和 token 阈值约束 |
| format_user_prompt | 4 | 2 | 代码路由与一跳签名上下文 |
| validate_mermaid_diagrams | 4 | 3 | 区分有效、无效和校验不可用 |

## Component Responsibilities

| 组件 | 关键职责 |
|------|----------|
| `DocumentationGenerator` | 构建依赖图、复用或聚类模块树、生成页面和元数据、聚合失败 |
| `ModuleGenerationError` | 保存 `(module_path, error)` 列表，在所有模块尝试后终止成功路径 |
| `LLMBackend` | 抽象单次文本补全和模块 Agent 两种调用形状 |
| `PydanticAIBackend` | 创建 Agent、注入依赖和工具、保存 Agent 修改后的模块树 |
| `CompatibleOpenAIModel` | 在 Pydantic 校验前修复代理返回的 `choices[].index=None` |
| `call_llm` | 为 OpenAI-compatible、Azure、Anthropic、Bedrock 执行单次补全 |
| `cluster_modules` | 按 token 阈值递归分组叶组件，并过滤无效组件 ID |
| `prompt_template` | 构造系统/用户/聚类/总览提示词，按代码路由缩减样板代码，注入深度契约与依赖摘要 |
| `read_code_components` | 从预加载组件表返回指定 ID 的源码，未知 ID 返回文本提示 |
| `str_replace_editor` | 查看仓库文件；在 docs 工作区创建、替换、插入和撤销 Markdown |
| `generate_sub_module_documentation` | 把复杂模块拆成子模块并顺序运行子 Agent |
| `validate_mermaid_diagrams` | 校验 Mermaid 语法，区分解析错误和渲染服务不可用 |
| `doc_depth.load_depth_prompt_contracts` | 从 docs 目录加载深度契约与项目约束，注入所有系统/用户提示词（`doc_depth.py`，87900c7） |

## Key Data Flow

```mermaid
sequenceDiagram
    participant C as 调用方
    participant G as DocumentationGenerator
    participant B as LLMBackend
    participant A as Pydantic AI Agent
    participant T as 文档编辑工具
    participant L as LLM Provider
    C->>G: run()
    G->>G: build_dependency_graph()
    G->>G: 检查 first_module_tree 覆盖 gap
    opt 树缺失或存在覆盖缺口
        G->>B: complete(cluster_prompt, cluster_model)
        B->>L: 聚类请求
        L-->>B: GROUPED_COMPONENTS
        B-->>G: 递归模块树
    end
    loop 叶子后父节点
        alt 叶子模块
        G->>B: run_module_agent(...)
        B->>A: system_prompt + user_prompt + deps
        A->>T: create/str_replace/insert
        T->>T: Mermaid 校验
        A-->>B: 工具调用结果
        B->>B: 保存 deps.module_tree
    else 父模块或仓库
        G->>B: complete(overview_prompt)
        B->>L: 单次补全
        L-->>G: OVERVIEW 或裸 Markdown
    end
    end
    G->>G: 写 metadata.json
    opt 存在模块失败
        G-->>C: 抛 ModuleGenerationError
    end
```

### 聚类契约

`cluster_modules()` 输入为叶组件 ID、组件表、`Config` 和可选 `completer`。代码按文件排序后拼接组件 ID；带源码版本用于 token 计数，不带源码版本用于聚类提示词（`cluster_modules.py:17-54,76-103`）。

- 输入 token 数 `<= max_token_per_module` 时返回 `{}`，表示整个仓库或当前模块不需要拆分（`cluster_modules.py:91-99`）。
- 响应必须包含 `<GROUPED_COMPONENTS>...</GROUPED_COMPONENTS>`，内容用 `eval()` 解析；结果必须是 dict 且顶层模块数大于 1，否则返回 `{}`（`cluster_modules.py:115-154`）。
- 每个模块的 `components` 会过滤不在组件表中的 ID；随后递归聚类，并把返回值写入 `children`（`cluster_modules.py:172-198`）。
- `module_tree_coverage_gap()` 只报告“叶节点未出现在任何模块”的差集，不检测重复分配、错误父子关系或已删除节点（`cluster_modules.py:201-223`）。

### 页面生成契约

`get_processing_order()` 深度优先遍历 `first_module_tree.json`：先递归 children，再追加父节点，因此顺序为叶子、父节点、仓库（`documentation_generator.py:145-169`）。生成阶段每处理一个模块都会重新加载 `.meta/module_tree.json`，以接收子 Agent 对树的修改（`documentation_generator.py:261-269`）。

叶子模块调用 `run_module_agent()`；非叶子调用 `generate_parent_module_docs()`。模块异常被记录后继续后续模块和仓库总览，最后若存在失败则把 ledger 标记为 degraded 并抛 `ModuleGenerationError`（`documentation_generator.py:256-313,343-345`）。`run()` 在 `finally` 中写 `metadata.json`，所以部分页面在失败后仍可检查（`documentation_generator.py:502-505`）。

## Business Constraints

### `cluster_modules`

- 只有输入代码 token 超过 `max_token_per_module` 才调用聚类 LLM (confidence: 1.0)
  > Evidence: `if input_tokens <= threshold: ... return {}` — 小仓库直接进入整仓文档模式（`cluster_modules.py:91-99`）。
- 聚类标签缺失、解析失败、非 dict 或仅一个顶层模块都降级为 `{}` (confidence: 1.0)
  > Evidence: 四个分支分别返回空 dict，不抛出解析异常（`cluster_modules.py:116-154`）。
- 模型返回的 Python 字面量由 `eval()` 执行 (confidence: 1.0)
  > Evidence: `module_tree = eval(response_content)` — 没有 AST 白名单或安全字面量解析（`cluster_modules.py:126-133`）。
- 无效子组件 ID 被过滤并打印警告 (confidence: 0.99)
  > Evidence: `if node in components: valid_sub_leaf_nodes.append(node)` — 不保留模型幻觉 ID（`cluster_modules.py:175-183`）。
- [candidate] 聚类响应必须来自受信任模型通道，或应替换为安全解析器 (confidence: 0.45)
  > Direct evidence confirms eval; trust boundary and exploitability require security review.

### `PydanticAIBackend.run_module_agent`

- 跳过粒度是当前模块页面，`overview.md` 不能替代模块页 (confidence: 1.0)
  > Evidence: `module_page_present(working_dir, module_name)` 仅检查 `{module_name}.md`（`backend.py:26-34`；`pydantic_ai_backend.py:70-77`）。
- 核心组件跨超过一个文件时视为复杂模块 (confidence: 1.0)
  > Evidence: `is_complex_module()` 对不同 `file_path` 去重后返回 `len(files) > 1`（`utils.py:38-46`）。
- 复杂模块获得子模块生成工具，叶子模块只有读取和编辑工具 (confidence: 1.0)
  > Evidence: complex 的 tools 列表含三个工具，else 列表仅含两个（`pydantic_ai_backend.py:79-98`）。
- Agent 正常返回后保存其修改过的模块树 (confidence: 0.99)
  > Evidence: `await agent.run(...)` 后执行 `file_manager.save_json(deps.module_tree, module_tree_path)`（`pydantic_ai_backend.py:114-125`）。
- Agent 未写页面但未抛异常时，本方法仍正常返回 (confidence: 0.99)
  > Evidence: 返回前没有检查 `{module_name}.md` 是否存在；编排层 `_mark_page_written()` 也仅做存在性判断（`pydantic_ai_backend.py:124-129`；`documentation_generator.py:85-106`）。

### `str_replace_editor`

- `working_dir="repo"` 只允许 `view` (confidence: 1.0)
  > Evidence: `if command != "view" and working_dir == "repo": return "The view command is the only allowed command..."`（`str_replace_editor.py:849-851`）。
- `create` 不覆盖已存在文件 (confidence: 1.0)
  > Evidence: `if path.exists() and command == "create": ... return False`（`str_replace_editor.py:500-504`）。
- `str_replace` 要求旧字符串在文件中恰好出现一次 (confidence: 1.0)
  > Evidence: `occurrences == 0` 和 `occurrences > 1` 均拒绝替换（`str_replace_editor.py:616-629`）。
- 编辑历史保存在 Agent registry 的 JSON 字符串中 (confidence: 0.99)
  > Evidence: `_file_history` 从 `REGISTRY["file_history"]` 反序列化，setter 再序列化（`str_replace_editor.py:432-438`）。
- docs 工作区通过 `Path(base) / path` 拼接，未校验结果仍位于 base 内 (confidence: 1.0)
  > Evidence: `absolute_path = str(Path(ctx.deps.absolute_docs_path) / path)`；`validate_path()` 只检查绝对性、存在性和类型（`str_replace_editor.py:483-511,843-847`）。
- [candidate] 不可信 Agent 输入需要路径 containment 和允许目录白名单 (confidence: 0.45)
  > No containment check exists in the wrapper; exploitability depends on Agent input trust.

### `DocumentationGenerator.generate_module_documentation`

- 单个模块失败不阻止其他模块和仓库总览 (confidence: 1.0)
  > Evidence: 每个模块的 except 仅追加 failures，循环继续（`documentation_generator.py:294-302`）。
- 有失败时全部尝试结束后才抛 `ModuleGenerationError` (confidence: 1.0)
  > Evidence: `if failures: ... raise ModuleGenerationError(failures)` 位于循环和 overview 之后（`documentation_generator.py:343-345`）。
- 已存在的父页面只跳过该页面，不跳过其他模块 (confidence: 1.0)
  > Evidence: `parent_docs_path` 存在时直接返回 module_tree（`documentation_generator.py:369-375`）。
- 静默缺页不会被计入 failures (confidence: 0.98)
  > Evidence: `_mark_page_written()` 不存在时直接 return，调用方仍将模块加入 `processed_modules`（`documentation_generator.py:85-106,291-292`）。
- 总览响应没有 `<OVERVIEW>` 包装时使用原始 Markdown (confidence: 0.99)
  > Evidence: else 分支记录 warning 并执行 `parent_content = parent_docs.strip()`（`documentation_generator.py:411-418`）。

### `call_llm`

- provider 为 anthropic 或 bedrock 时走 LiteLLM，azure-openai 走 AzureOpenAI，其余走 OpenAI-compatible (confidence: 1.0)
  > Evidence: 三个顺序分支分别调用 `_call_llm_via_litellm`、`_call_llm_via_azure` 和默认 client（`llm_services.py:155-165`）。
- OpenAI-compatible 的 token 参数被拒绝为 unsupported 时，仅重试一次另一个参数 (confidence: 1.0)
  > Evidence: `except BadRequestError` 中判断 `_is_unsupported_token_param_error()` 后用 `fallback_key` 再调用一次（`llm_services.py:166-196`）。
- Anthropic/Bedrock 模型名分别补 `anthropic/`、`bedrock/` 前缀 (confidence: 0.99)
  > Evidence: `_get_litellm_model_name()` 对未前缀化名称添加 provider 前缀（`llm_services.py:51-62`）。
- 模块 Agent 的 FallbackModel 始终由 `OpenAIProvider` 构建，不按 provider 切换为 Azure/Anthropic/Bedrock 模型类 (confidence: 1.0)
  > Evidence: `create_main_model()` 与 `create_fallback_model()` 都传入 `OpenAIProvider(...)`（`llm_services.py:104-126`）。
- Azure 单次调用固定使用 `max_tokens`，没有 token 参数兼容重试 (confidence: 0.99)
  > Evidence: `_call_llm_via_azure()` 直接传入 `max_tokens=config.max_tokens`（`llm_services.py:245-271`）。

## Prompt and Tool Contracts

`CodeWikiDeps` 是唯一 Agent 上下文对象，字段包括仓库/文档绝对路径、registry、组件表、当前模块路径和名称、模块树、深度、`Config` 和自定义指令（`agent_tools/deps.py:6-18`）。

`format_user_prompt()` 按文件分组核心组件，并根据 `classify_component()` 的结果决定提示词内容：

- 文件内组件全部归类为 boilerplate 时，只列组件名和前 15 个参数，不附完整源码（`prompt_template.py:657-665`）。
- business/infra 文件附完整源码；未知扩展名使用空代码块语言标记（`prompt_template.py:666-676`）。
- 额外注入最多 15 个一跳依赖组件的签名，完整源码需调用 `read_code_components`（`prompt_template.py:678-712`）。
- `classify_component()` 按 boilerplate、infra、business 顺序匹配后缀、路径关键词和源码前 2000 字符的注解；未命中默认 business（`prompt_template.py:479-509`）。
- ticket 02：`dependency_summaries` 参数把依赖模块的 API 摘要渲染为 `<DEPENDENCY_SUMMARIES>` 注入块，空值降级为提示文本（`prompt_template.py:547-567,725`）；`project_constraints` 参数把项目 schema 约束渲染为 `<PROJECT_SCHEMA_CONSTRAINTS>` 注入块（`prompt_template.py:714-719,724`）。

深度契约注入（87900c7）：`SYSTEM_PROMPT` 与 `LEAF_SYSTEM_PROMPT` 均含 `<DOCUMENT_DEPTH_CONTRACT>{depth_contract}</DOCUMENT_DEPTH_CONTRACT>` 槽位（`prompt_template.py:13-15,118-120`）；`format_system_prompt()`/`format_leaf_system_prompt()` 接受可选 `depth_contract`，未传入时回退 `render_depth_contract()`（`prompt_template.py:786-811,814-840`）。`REPO_OVERVIEW_PROMPT`/`MODULE_OVERVIEW_PROMPT` 同样含 `{depth_contract}` 槽位（`prompt_template.py:232,252`），由 `generate_parent_module_docs()` 用 `render_overview_depth_contract()` 填充（`documentation_generator.py:386-401`）。`PydanticAIBackend.run_module_agent` 与子模块工具在创建 Agent 前调用 `load_depth_prompt_contracts()` 获取 `(depth_contract, project_constraints)` 二元组（`pydantic_ai_backend.py:80`；`generate_sub_module_documentations.py:41`）。

子模块工具把 specs 写入当前节点的 `children`，再逐个运行子 Agent。只有“跨文件复杂 + 当前深度小于 max_depth + 代码 token 达到 leaf 阈值”同时成立，子 Agent 才获得继续拆分子模块的工具（`generate_sub_module_documentations.py:33-78`）。路径和深度在成功返回后恢复；源码没有用 `try/finally` 包裹子 Agent 调用。

## Mermaid Validation Boundary

编辑工具对 Markdown 的非 view 操作追加 `validate_mermaid_diagrams()` 结果（`str_replace_editor.py:865-867`）。校验器先提取所有 Mermaid 块，再逐块返回 valid、invalid 或 unavailable：

- `click` 指令直接判为 invalid（`utils.py:389-396`）。
- Python 3.12+ 主动跳过 PythonMonkey，避免其 SpiderMonkey 退出崩溃（`utils.py:265-287`）。
- 远程 mermaid-py 校验超时 15 秒后，后续图跳过远程校验（`utils.py:404-414`）。
- HTTP 400/422 且响应含 parse/lexical/syntax 错误时判 invalid；其他 HTTP 错误判 unavailable（`utils.py:328-333`）。
- `auto_fix_mermaid_blocks()` 是独立机械修复函数；当前 Agent 编辑工具只校验，不自动调用修复（`utils.py:134-226`；`str_replace_editor.py:865-867`）。

## Failure and Persistence Semantics

- **模块树**：聚类结果先写 `first_module_tree.json`，再复制到 `module_tree.json`；Agent 和子模块工具修改后者（`documentation_generator.py:483-485`）。
- **元数据**：记录生成时间、主模型、generator_version `5.2.1`、repo_path、commit_id、组件/叶节点统计和页面列表（`documentation_generator.py:108-143`）。该版本字段是硬编码，不等于当前包版本 5.16.8。
- **Ledger**：只有 MCP 路径已创建 job ledger 时，`_ledger_phase()`、`_record_degraded()`、`_mark_page_written()` 才生效；普通 CLI 不创建 ledger（`documentation_generator.py:57-106`）。
- **恢复**：模块页存在时跳过 Agent，父页存在时跳过单次补全；没有按 commit 或源码指纹校验页面新鲜度。
- **部分成功**：失败模块和总览错误都进入 failures；已写页面和 metadata 保留，最终以 degraded 状态暴露失败。

## Cross-References

- [DependencyAnalyzer](DependencyAnalyzer.md)：提供 `components`、`leaf_nodes` 和路由数据，是 `DocumentationGenerator.run()` 的上游。
- [SharedConfig](SharedConfig.md)：提供 `Config`、`.meta` 路径规则、文件 I/O、token 阈值和用户身份。
- [WebApp](WebApp.md)：后台 worker 是本编排器调用方之一，负责 Git 克隆、缓存和任务状态。
- [CLI_Adapter](CLI_Adapter.md)：CLI 的 `CLIDocumentationGenerator` 也构造并运行本编排器。
- [DocVisualizer](DocVisualizer.md)：读取本模块生成的 Markdown 与模块树，负责独立只读展示。
