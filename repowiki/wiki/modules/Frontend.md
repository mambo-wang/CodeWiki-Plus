---
type: Module
title: Frontend
description: CodeWiki 的文档可视化与 Web 提交入口，包含 Markdown/Mermaid 文档服务器和基于 FastAPI 的 GitHub 仓库生成界面。
metadata:
  resource: codewiki/src/fe/
tags: [frontend, fastapi, markdown, mermaid, documentation-viewer]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:11:15Z }
status: stable
stale_after: 2027-02-28
---

# Frontend

## 模块职责

`Frontend` 提供两类 Web 能力：一类是把已生成的 Markdown 文档转换为可浏览页面，另一类是接收 GitHub 仓库提交并通过后台任务生成文档。两者都使用 Python FastAPI，不依赖独立的前端构建链。

当前模块树为其分配了 2 个叶子模块，共覆盖 62 个组件、9 个源码文件。`DocVisualizer` 关注文档读取、Markdown 渲染和导航；`WebApp` 关注表单、任务队列、缓存与生成结果访问。

## 子模块架构

| 子模块 | 组件数 | 文件数 | 职责 |
| --- | ---: | ---: | --- |
| [DocVisualizer](DocVisualizer.md) | 13 | 2 | 文档服务器、Markdown 转 HTML、Mermaid 块处理、模块树导航与路径安全 |
| [WebApp](WebApp.md) | 49 | 7 | GitHub 仓库提交、后台任务、缓存、任务状态 API 与生成文档访问 |

```mermaid
graph TD
    U[浏览器用户] --> WA[[WebApp: FastAPI 应用]]
    WA --> ROUTES[[WebApp: WebRoutes]]
    ROUTES --> GP[GitHubRepoProcessor]
    ROUTES --> BW[BackgroundWorker]
    ROUTES --> CM[CacheManager]
    BW --> LLM[LLM_Backend](LLM_Backend.md)
    BW --> OUT[(生成文档目录)]
    CM --> OUT

    U --> DV[[DocVisualizer: FastAPI 应用]]
    DV --> MD[MarkdownIt]
    MD --> MERMAID[Mermaid div 转换]
    DV --> TREE[module_tree.json]
    DV --> DOCS[(Markdown 文档)]
    DV --> HTML[HTMLResponse]
```

## 组件职责

### DocVisualizer

`visualise_docs.py` 创建独立的 FastAPI 应用，通过 `DOCS_FOLDER` 环境变量或启动参数定位文档目录。根路径读取 `overview.md`，通配路径读取单个 Markdown 文件，并把 `module_tree.json` 作为导航上下文注入模板。

Markdown 由 `MarkdownIt` 渲染；渲染后的 Mermaid 代码块会被转换为 `<div class="mermaid">`，交给浏览器端 Mermaid 运行时绘制。文件访问只允许 `.md`，路径会先解析为绝对路径，再用字符串前缀与文档根目录比较；该检查无法严格排除同名前缀的兄弟目录，不应视为完备的安全边界。

### WebApp

`web_app.py` 创建面向仓库生成的 FastAPI 应用，注册首页 GET/POST、任务状态 API、文档查看跳转和静态文档访问路由。`WebRoutes` 校验 GitHub URL、规范化仓库地址、生成任务 ID，并决定复用缓存还是加入后台队列。

`BackgroundWorker` 管理任务状态与执行，`CacheManager` 按仓库 URL 缓存生成结果，`GitHubRepoProcessor` 负责 URL 校验、克隆和仓库信息提取。任务完成后，`/docs/{job_id}` 重定向到 `/static-docs/{job_id}/`。

## 跨模块数据流

```mermaid
sequenceDiagram
    participant U as 浏览器
    participant R as WebRoutes
    participant C as CacheManager
    participant W as BackgroundWorker
    participant B as LLM_Backend
    participant D as 文档目录

    U->>R: POST /（repo_url, commit_id）
    R->>R: 校验并规范化 GitHub URL
    R->>C: 查询缓存
    alt 命中缓存
        C-->>R: docs_path
        R-->>U: 已完成状态
    else 未命中
        R->>W: add_job
        W->>B: 生成文档
        B-->>W: 生成结果
        W->>D: 写入文档
        W->>C: 更新缓存
    end
    U->>R: GET /docs/{job_id}
    R-->>U: 302 到 static-docs
    U->>R: GET /static-docs/{job_id}/overview.md
    R-->>U: HTML 文档页面
```

## 设计约束

- **文档根目录是访问边界，但当前校验不完备**：Markdown 访问先解析绝对路径，再执行扩展名与字符串前缀检查；同名前缀兄弟目录仍可能通过，不能宣称可拒绝所有目录穿越。
- **只渲染 Markdown**：`DocVisualizer` 仅服务 `.md` 文件，静态资源与 Mermaid 运行时由模板单独加载。
- **任务 ID 由仓库规范化结果派生**：同一仓库必须得到稳定任务 ID，避免重复排队和缓存键分裂。
- **失败重试需要冷却窗口**：最近失败的任务在配置时间内不能重复提交，防止后台 worker 被反复打满。
- **缓存命中仍需可见任务状态**：即使文档来自缓存，也要构造完成态任务，使用户界面和 API 行为一致。
- **Web 生成与文档查看解耦**：`WebApp` 负责生产文档，`DocVisualizer` 只消费文档目录，两者可通过文件系统组合部署。

## 相关模块

- [DocVisualizer](DocVisualizer.md)：Markdown/Mermaid 文档服务器。
- [WebApp](WebApp.md)：GitHub 仓库提交与任务管理 Web 应用。
- [LLM_Backend](LLM_Backend.md)：后台文档生成引擎。
- [CLI_Config](CLI_Config.md)：CLI 的 HTML 生成能力与前端静态产物相关。
- [SharedConfig](SharedConfig.md)：路径、模型和输出目录配置。
