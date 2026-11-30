---
type: Module
title: DocVisualizer
description: 将包含 overview.md、模块树和 Markdown 页面的文档目录发布为只读 FastAPI 服务，处理页面渲染、导航数据加载和 Mermaid 代码块转换。
metadata:
  resource: codewiki/src/fe/
tags: [fastapi, markdown, mermaid, jinja2, documentation-server]
generated: {by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z}
status: stable
stale_after: 2027-02-28
sources:
  - id: repo://codewiki/src/fe/visualise_docs.py
    resource: repo://codewiki/src/fe/visualise_docs.py
    title: 文档服务入口与 Markdown 渲染
    last_modified: '2026-08-27'
    content_hash: sha256:0ceaea15f5c8fee4329f68c9d866a93511f8c1994bb8a76fe5061be93606908f
  - id: repo://codewiki/src/fe/template_utils.py
    resource: repo://codewiki/src/fe/template_utils.py
    title: 字符串模板与导航渲染工具
    last_modified: '2026-08-27'
    content_hash: sha256:b624ca701490a59bcc5609af5bbc2201890da47cf8ac5b604ea608f88e52329d
  - id: repo://codewiki/src/fe/templates.py
    resource: repo://codewiki/src/fe/templates.py
    title: 文档查看器 HTML 模板
    last_modified: '2026-08-27'
    content_hash: sha256:e9123e97c52504f3eb31ad2119e7d1b30c8c326a806f57a0f30a8b91e1c1296b
  - id: repo://codewiki/src/config.py
    resource: repo://codewiki/src/config.py
    title: 元数据路径解析契约
    last_modified: '2026-11-27'
    content_hash: sha256:2511e1786a5c49791e2b8ada576d714d4b56c2cf21745d11065e40cc3b943816
---

# DocVisualizer

`DocVisualizer` 接收一个本地文档目录，把根目录的 `overview.md` 和任意相对路径下的 `.md` 文件转换成 HTML，并在页面中注入模块树导航。它不执行仓库分析或 LLM 调用；文档内容由外部生成，当前进程只读取文件。

模块包含 13 个已登记组件，集中在 `visualise_docs.py` 与 `template_utils.py`。`WebApp.serve_generated_docs` 复用其中的 `markdown_to_html`、`get_file_title`，但不复用本模块的全局目录和路由。

## Architecture Overview

```mermaid
flowchart LR
    CLI[main CLI] --> Globals[DOCS_FOLDER 与 MODULE_TREE]
    ENV[DOCS_FOLDER 环境变量] --> Lazy[initialize_globals]
    Lazy --> Globals
    Globals --> Root[index route]
    Globals --> Doc[serve_doc route]
    Root --> Read[file_manager.load_text]
    Doc --> Guard[路径与扩展名校验]
    Guard --> Read
    Read --> MD[markdown_to_html]
    MD --> TPL[DOCS_VIEW_TEMPLATE]
    Tree[module_tree.json] --> Lazy
    TPL --> HTML[HTMLResponse]
```

- 配置层：`DOCS_FOLDER` 是全局字符串，`MODULE_TREE` 是全局字典；`initialize_globals()` 只在目录尚未设置时读取环境变量（`visualise_docs.py:38-53`）。
- 读取层：模块树通过 `meta_resolve()` 定位，优先 `.meta/module_tree.json`，回退旧布局的 `module_tree.json`（`visualise_docs.py:60-73`；`config.py:371-384`）。
- 渲染层：`MarkdownIt.render()` 生成 HTML，再用正则把 Mermaid `<pre><code>` 块替换为 `<div class="mermaid">`（`visualise_docs.py:76-99`）。
- 模板层：`StringTemplateLoader` 忽略 Jinja 模板名，`get_source()` 总是返回同一字符串；`render_template()` 每次调用新建环境（`template_utils.py:10-41`）。

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|-----------|-------------|-------|---------|
| serve_doc | 5 | 3 | 仅服务 Markdown，但前缀校验非目录边界校验 |
| main | 4 | 2 | 设置目录后以导入字符串启动 Uvicorn |
| load_module_tree | 3 | 2 | 元数据缺失或损坏时返回 None |
| index | 3 | 1 | overview 缺失返回 404 |
| markdown_to_html | 2 | 1 | Mermaid 转换依赖固定 HTML 结构 |
| get_file_title | 2 | 1 | 仅识别文件首行一级标题 |
| render_template | 2 | 1 | 每次渲染重建 Jinja 环境 |
| render_navigation | 2 | 1 | 导航仅展开一层子模块 |
| render_job_list | 2 | 1 | 仅完成任务且存在路径时显示链接 |

## Component Responsibilities

| 组件 | 输入 | 输出与副作用 |
|------|------|--------------|
| `StringTemplateLoader` | 模板字符串 | 为 Jinja 提供无文件系统依赖的加载源 |
| `render_template` | 模板、上下文字典 | 返回渲染后的 HTML；不缓存编译结果 |
| `render_navigation` | 模块树、当前页文件名 | 返回分区与子模块链接 HTML；空树返回空串 |
| `render_job_list` | 任务对象列表 | 返回仓库、状态、进度和查看链接；空列表返回空串 |
| `initialize_globals` | 进程环境 | 首次设置全局文档目录并加载模块树 |
| `load_module_tree` | `Path` 文档目录 | 返回字典或 `None`；失败只打印，不抛给路由 |
| `markdown_to_html` | Markdown 字符串 | 返回 HTML，并把 Mermaid 块包装成 div |
| `get_file_title` | Markdown 路径 | 返回一级标题或文件名派生标题 |
| `index` | `GET /` | 返回 `overview.md` 的 HTML |
| `serve_doc` | `GET /{filename:path}` | 返回指定 Markdown 文件的 HTML |
| `main` | CLI 参数 | 校验目录、设置全局变量与环境变量、启动 Uvicorn |

### 路由与配置契约

`main()` 要求 `--docs-folder`，默认监听 `127.0.0.1:8000`，`--debug` 同时启用 reload 和 debug 日志。目录不存在或不是目录时以状态码 1 退出；`overview.md` 缺失只打印警告（`visualise_docs.py:205-247`）。启动调用使用导入字符串 `"visualise_docs:app"`，不是包路径 `"codewiki.src.fe.visualise_docs:app"`（`visualise_docs.py:268-274`）。

`index()` 与 `serve_doc()` 都先调用 `initialize_globals()`。因此存在两种初始化方式：CLI 主动设置全局变量，或部署进程仅提供 `DOCS_FOLDER` 环境变量。若目录环境变量为空或路径不存在，请求返回 500（`visualise_docs.py:119-125,156-162`）。

### Business Constraints

#### `serve_doc`

- 非 `.md` 请求直接返回 404，不尝试读取文件 (confidence: 0.99)
  > Evidence: `if not filename.endswith(".md"): raise HTTPException(status_code=404, ...)` — 扩展名是路由层硬性准入条件（`visualise_docs.py:164-166`）。
- 解析后的文件必须位于文档目录内，否则返回 403 (confidence: 0.95)
  > Evidence: `file_path = file_path.resolve()` 后执行 `if not str(file_path).startswith(str(docs_folder_resolved))` — 代码试图阻止目录穿越（`visualise_docs.py:170-177`）。
- 文件不存在返回 404；读取或渲染异常返回 500 (confidence: 0.98)
  > Evidence: `if not file_path.exists(): raise HTTPException(status_code=404, ...)` 与外层 `except Exception` 的 500 分支 — 错误阶段决定状态码（`visualise_docs.py:179-198`）。
- 路径校验使用字符串前缀而不是 `Path.is_relative_to()`，因此并非严格的目录边界比较 (confidence: 0.97)
  > Evidence: `str(file_path).startswith(str(docs_folder_resolved))` — 同名前缀的兄弟目录也可能通过（`visualise_docs.py:174`）。
- [candidate] 不应在文档目录的同名前缀 sibling 下放置敏感 Markdown (confidence: 0.45)
  > No direct containment enforcement beyond the prefix check; requires security review.

#### `main`

- `--docs-folder` 必须存在且为目录 (confidence: 1.0)
  > Evidence: `if not docs_folder.exists(): sys.exit(1)` 与 `if not docs_folder.is_dir(): sys.exit(1)` — 启动前终止无效配置（`visualise_docs.py:229-237`）。
- CLI 必须把绝对目录写回 `DOCS_FOLDER`，以支持 Uvicorn reload 子进程 (confidence: 0.95)
  > Evidence: `DOCS_FOLDER = str(docs_folder.resolve())` 后执行 `os.environ["DOCS_FOLDER"] = DOCS_FOLDER` — 环境变量是 reload 场景的配置传递通道（`visualise_docs.py:244-252`）。
- `overview.md` 不是启动必需文件 (confidence: 0.99)
  > Evidence: 缺失时仅 `print(f"Warning: overview.md not found ...")`，没有 `sys.exit`（`visualise_docs.py:239-242`）。
- [candidate] 启动器需要让 `visualise_docs` 顶层模块可导入 (confidence: 0.55)
  > Evidence: Uvicorn receives `"visualise_docs:app"`; exact deployment PYTHONPATH is not enforced in this file.

#### `load_module_tree`

- 模块树缺失返回 `None`，页面仍可渲染但没有导航数据 (confidence: 0.99)
  > Evidence: `if not tree_file.exists(): ... return None` — 缺失不是致命错误（`visualise_docs.py:64-67`）。
- JSON 损坏被捕获并返回 `None` (confidence: 0.99)
  > Evidence: `except Exception as e: print(...); return None` — 调用方不会收到解析异常（`visualise_docs.py:69-73`）。
- 新布局路径优先于旧布局 (confidence: 1.0)
  > Evidence: `meta_resolve()` 先检查 `.meta/` 路径，再检查旧路径（`config.py:371-384`）。

#### `markdown_to_html`

- Mermaid 转换只匹配由当前 MarkdownIt 输出产生的 `<pre><code class="language-mermaid">...</code></pre>` 结构 (confidence: 0.96)
  > Evidence: 固定正则 `r'<pre><code class="language-mermaid">(.*?)</code></pre>'` — 属性顺序或额外 class 变化会破坏匹配（`visualise_docs.py:85-97`）。
- Mermaid 内容会先做 HTML entity 反转义 (confidence: 0.99)
  > Evidence: `mermaid_code = html.unescape(mermaid_code)` — 还原 Markdown 渲染时编码的字符（`visualise_docs.py:88-94`）。

## Key Data Flow

```mermaid
sequenceDiagram
    participant U as 浏览器
    participant F as FastAPI
    participant G as 全局配置
    participant R as FileManager
    participant M as MarkdownIt
    participant J as Jinja2
    U->>F: GET /Module.md
    F->>G: initialize_globals()
    G->>R: load_json(.meta/module_tree.json)
    F->>F: 校验 .md 与路径
    F->>R: load_text(Module.md)
    F->>M: render(markdown)
    M-->>F: HTML 与 Mermaid pre/code
    F->>F: 正则替换 Mermaid div
    F->>J: render(DOCS_VIEW_TEMPLATE, context)
    J-->>U: HTMLResponse
```

## Interface Contracts

### HTTP

| 方法 | 路径 | 成功响应 | 主要失败 |
|------|------|----------|----------|
| GET | `/` | `overview.md` HTML | 未配置 500；文件缺失 404；读取失败 500 |
| GET | `/{filename:path}` | 指定 `.md` HTML | 非 Markdown 404；越界 403；文件缺失 404；读取失败 500 |
| GET | `/static/...` | 当前工作目录下静态文件 | 由 `StaticFiles` 处理 |

`/static` 挂载目录是 `"."`，即服务进程的当前工作目录，而不是 `DOCS_FOLDER`（`visualise_docs.py:201-202`）。这意味着静态资源暴露范围取决于启动位置，和 Markdown 目录配置相互独立。

### 模板上下文

两个路由都传入 `title`、`content`、`navigation`、`current_page`。`content` 已经是 Markdown 转换后的 HTML；`navigation` 直接使用模块树字典（`visualise_docs.py:140-145,188-193`）。模板位于 `templates.py::DOCS_VIEW_TEMPLATE`，本模块不维护独立模板文件目录。

## Boundaries and Exceptions

- **只读边界**：没有创建、修改、删除 Markdown 的接口；所有业务响应来自磁盘读取。
- **进程状态边界**：目录和模块树保存在进程全局变量中；文件内容不会主动重新加载，模块树也不会在首次加载后自动刷新。源码没有 watcher 或 TTL（`visualise_docs.py:33-35,38-53`）。
- **导航边界**：`render_navigation()` 仅遍历顶层 section 和一层 children；更深层模块不会生成导航项（`template_utils.py:58-74`）。
- **路径边界**：字符串前缀检查不等价于路径组件边界；同名 sibling 目录是明确的校验缺口。
- **异常边界**：模块树解析失败降级为无导航；页面读取失败向客户端返回 500，并将异常文本放入 `detail`。
- **运行边界**：CLI 参数不改变 Markdown 渲染规则；`MarkdownIt()` 使用默认实例（`visualise_docs.py:56-57`）。

## Build and Deployment Notes

- Python 运行要求为 3.12+，FastAPI、Uvicorn、Jinja2、markdown-it-py 属于项目依赖（`pyproject.toml:10,26-69`）。
- 模块没有独立 Docker target；仓库默认容器启动的是 `codewiki/run_web_app.py`，不是 `visualise_docs.py`（`docker/Dockerfile:42-43`）。
- CI 对变更 Python 文件执行 Ruff 检查和格式检查，测试入口为 `tests/`；当前没有以 `DocVisualizer` 命名的专用测试文件（`.github/workflows/ci.yml:29-33,66-89`）。
- 源码未定义认证、权限过滤或上传接口；默认回环地址只能视为本地运行默认值，不能替代访问控制。

## Cross-References

- [WebApp](WebApp.md)：通过 `fe/routes.py` 复用 `markdown_to_html()` 与 `get_file_title()`，负责提交仓库和展示生成结果。
- [SharedConfig](SharedConfig.md)：`meta_resolve()` 提供 `.meta/` 优先、旧布局回退的路径规则；`file_manager` 提供 UTF-8 JSON/文本读写。
- [LLM_Backend](LLM_Backend.md)：生成 `overview.md`、模块 Markdown 与 `.meta/module_tree.json`，构成本模块的输入数据。
- 相关源码：`codewiki/src/fe/visualise_docs.py`、`codewiki/src/fe/template_utils.py`、`codewiki/src/fe/templates.py`。

## Source Coverage and Regression Checklist

本页把源码覆盖与回归检查合并为一张维护清单。更新对应模块时，先确认 `resource` 与 `sources` 列出的文件仍存在，再逐项核对组件归属、公开接口和副作用；只有源码事实发生变化时才更新正文与约束置信度。

| Source ID | 源码资源 | 回归核对重点 |
| --- | --- | --- |
| `resource` | `repo://codewiki/src/fe/` | 组件、约束、接口与副作用是否仍与实现一致 |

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
