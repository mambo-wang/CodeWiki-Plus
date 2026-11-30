---
type: Module
title: WebApp
description: 基于 FastAPI 的 GitHub 仓库文档生成入口，提供表单提交、单线程后台队列、任务状态持久化、生成结果缓存和 Markdown 文档展示。
metadata:
  resource: codewiki/src/fe/
tags: [fastapi, github, background-worker, queue, cache, documentation]
generated: {by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z}
status: stable
stale_after: 2027-02-28
sources:
  - id: repo://codewiki/src/fe/web_app.py
    resource: repo://codewiki/src/fe/web_app.py
    title: FastAPI 装配与服务入口
    last_modified: '2026-08-27'
    content_hash: sha256:ce9960f714f48f4b53aa92790cf02aca3eb07545d53620ab9436667feca191c9
  - id: repo://codewiki/src/fe/routes.py
    resource: repo://codewiki/src/fe/routes.py
    title: 提交、任务查询和文档展示路由
    last_modified: '2026-08-27'
    content_hash: sha256:af9aa8c771f6dd4af43daea692dcec1b28a4b1ea3d599029904ce6003842aadf
  - id: repo://codewiki/src/fe/background_worker.py
    resource: repo://codewiki/src/fe/background_worker.py
    title: 后台任务循环与生成编排
    last_modified: '2026-08-27'
    content_hash: sha256:bde5a2cdcd736080a5051c30ead25cba4e9b4b3b7a24fa0cd417f7949277ae51
  - id: repo://codewiki/src/fe/cache_manager.py
    resource: repo://codewiki/src/fe/cache_manager.py
    title: 文档缓存索引与过期策略
    last_modified: '2026-08-27'
    content_hash: sha256:bae04544e8cc485a44c6e309453c1c3b6961c4bb3386f215107f2dd60f3ba0c2
  - id: repo://codewiki/src/fe/github_processor.py
    resource: repo://codewiki/src/fe/github_processor.py
    title: GitHub URL 解析与 Git 克隆
    last_modified: '2026-11-26'
    content_hash: sha256:a2c3874a15954a6b7a0a856afba11ca3a888fffbdbc2f7ee9f2277863a07a6d9
  - id: repo://codewiki/src/fe/models.py
    resource: repo://codewiki/src/fe/models.py
    title: 任务状态与缓存条目模型
    last_modified: '2026-08-27'
    content_hash: sha256:589b5c58c4db610d2012e6f0f6af2cfa4f69f0b175ab5685a941d824f5972062
  - id: repo://codewiki/src/fe/config.py
    resource: repo://codewiki/src/fe/config.py
    title: Web 默认路径和队列参数
    last_modified: '2026-08-27'
    content_hash: sha256:f8ff28801e020310229a46e4453c96f47d3f5f5b241094a43cabfa575e675b42
---

# WebApp

`WebApp` 把 GitHub 仓库 URL 提交转换为文档生成任务：先规范化 URL、以 owner/repo 生成固定 job ID、检查内存任务和磁盘缓存，再进入容量为 100 的单线程队列。后台 worker 克隆仓库、调用 `DocumentationGenerator`、登记缓存并更新任务状态；前端通过状态 API 和 HTML 路由读取结果。

模块包含 49 个已登记组件，核心实现位于 `fe/web_app.py`、`routes.py`、`background_worker.py`、`cache_manager.py`、`github_processor.py`。任务与缓存均为进程内对象加 JSON 文件，不依赖数据库或消息中间件。

## Architecture Overview

```mermaid
flowchart LR
    Form[浏览器表单] --> Post[POST root]
    Post --> Validate[GitHub URL 校验与规范化]
    Validate --> Existing[任务状态检查]
    Existing --> Cache[CacheManager]
    Existing --> Queue[Queue maxsize 100]
    Cache --> Hit[构造 completed 任务]
    Queue --> Worker[BackgroundWorker 单线程]
    Worker --> Clone[GitHubRepoProcessor]
    Clone --> Gen[DocumentationGenerator]
    Gen --> Docs[output/docs/jobid-docs]
    Docs --> Cache
    Worker --> Jobs[jobs.json]
    API[GET api job] --> Jobs
    View[GET static-docs] --> Docs
    View --> Render[markdown_to_html]
```

- **装配层**：模块导入时创建 `CacheManager`、`BackgroundWorker`、`WebRoutes` 三个全局对象，并注册 5 个视图函数（`web_app.py:23-67`）。
- **路由层**：`WebRoutes` 负责 URL 规范化、重复提交判断、缓存命中、任务查询和文档展示（`routes.py:25-302`）。
- **执行层**：`BackgroundWorker` 用一个 daemon 线程串行消费 `Queue`，每次任务新建独立 asyncio event loop（`background_worker.py:37-43,156-167,227-233`）。
- **持久层**：`cache_index.json` 保存缓存路径，`jobs.json` 保存任务快照；二者都通过 `FileManager.save_json()` 直接写文件（`cache_manager.py:43-59`；`background_worker.py:132-154`）。

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|-----------|-------------|-------|---------|
| [BackgroundWorker](../../../codewiki/src/fe/background_worker.py)._process_job | 6 | 4 | 串行克隆生成，失败状态不落盘 |
| [WebRoutes](../../../codewiki/src/fe/routes.py).index_post | 6 | 4 | 规范化、冷却、缓存和入队交错判断 |
| [WebRoutes](../../../codewiki/src/fe/routes.py).serve_generated_docs | 5 | 3 | 可重建缓存任务，但文件路径无 containment |
| [BackgroundWorker](../../../codewiki/src/fe/background_worker.py).load_job_statuses | 4 | 2 | 仅恢复 completed，字段可能丢失 |
| [CacheManager](../../../codewiki/src/fe/cache_manager.py).get_cached_docs | 3 | 2 | 以 URL 哈希缓存，忽略 commit |
| [GitHubRepoProcessor](../../../codewiki/src/fe/github_processor.py).clone_repository | 4 | 2 | 指定提交时全量克隆并 checkout |
| [WebRoutes](../../../codewiki/src/fe/routes.py).cleanup_old_jobs | 3 | 2 | 只删内存终态，不持久化 |
| [BackgroundWorker](../../../codewiki/src/fe/background_worker.py)._reconstruct_jobs_from_cache | 3 | 2 | 从缓存反向补齐 completed 任务 |
| [WebRoutes](../../../codewiki/src/fe/routes.py).view_docs | 3 | 1 | 仅完成任务可跳转查看器 |
| [BackgroundWorker](../../../codewiki/src/fe/background_worker.py).add_job | 2 | 2 | 满队列时阻塞，状态先于入队更新 |

## Component Responsibilities

| 组件 | 关键职责 |
|------|----------|
| `WebAppConfig` | 定义缓存、临时目录、队列容量、缓存 365 天、终态清理 24000 小时、失败重试冷却 3 分钟、克隆超时 300 秒和深度 1 |
| `RepositorySubmission` | 以 Pydantic `HttpUrl` 表达仓库提交模型；实际表单路由直接接收 `str` |
| `JobStatus` | 保存 queued/processing/completed/failed 状态、时间戳、进度、文档路径、模型和提交 ID |
| `JobStatusResponse` | 将任务状态序列化为 API 响应，时间字段为 ISO 可解析 datetime |
| `CacheEntry` | 保存仓库 URL、16 位 URL 哈希、文档路径、创建时间和最后访问时间 |
| `GitHubRepoProcessor` | 校验主机与 owner/repo、生成标准 HTTPS clone URL、执行浅克隆或提交 checkout |
| `CacheManager` | 加载、保存和查询缓存索引；按创建时间过期 |
| `BackgroundWorker` | 管理内存状态、队列、JSON 快照、缓存恢复和文档生成生命周期 |
| `WebRoutes` | 处理表单、去重、缓存命中、状态 API、结果跳转和文档 HTML 渲染 |
| `main` | 创建目录、启动 worker、以 Uvicorn 运行 `fe.web_app:app` |

## Key Data Flow

```mermaid
sequenceDiagram
    participant B as 浏览器
    participant R as WebRoutes
    participant W as BackgroundWorker
    participant C as CacheManager
    participant G as Git
    participant D as DocumentationGenerator
    B->>R: POST / repo_url commit_id
    R->>R: strip、校验、normalize、计算 job_id
    R->>W: get_job_status(job_id)
    alt queued 或 processing
        R-->>B: 返回已在处理错误
    else failed 且创建时间在 3 分钟内
        R-->>B: 返回稍后重试错误
    else 无有效终态任务
        R->>C: get_cached_docs(normalized_url)
        alt 缓存路径存在
            R->>W: 写入 completed 内存任务
            R-->>B: 返回缓存命中页面
        else 未命中
            R->>W: add_job(job_id, queued)
            R-->>B: 返回入队页面
        end
    end
    W->>W: processing、started_at、main_model
    W->>C: 再次检查缓存
    alt 缓存命中
        W->>W: completed 并保存 jobs.json
    else 需要生成
        W->>G: clone，可选 checkout commit_id
        W->>D: Config.from_args + DocumentationGenerator.run()
        D-->>W: 文档写入 config.docs_dir
        W->>C: add_to_cache(repo_url, docs_path)
        W->>W: completed 并保存 jobs.json
    end
    W->>W: finally 删除临时仓库目录
```

### 状态机

```mermaid
stateDiagram-v2
    [*] --> queued: add_job 或缓存命中构造任务
    queued --> processing: worker 取出任务
    processing --> completed: 缓存命中或生成成功
    processing --> failed: 克隆、配置、生成或缓存异常
    completed --> [*]: 查看文档
    failed --> queued: 冷却结束后重新提交
```

`JobStatus.status` 的类型注释列出四个状态，但没有枚举校验；赋值点只使用这四个字面量（`models.py:34-48`；`background_worker.py:176-255`）。失败状态在当前进程中可立即被查询，但异常分支没有调用 `save_job_statuses()`。

## Interface Contracts

### HTTP 路由

| 方法 | 路径 | 输入 | 成功输出 |
|------|------|------|----------|
| GET | `/` | 无 | 提交表单 HTML，最多展示最近 100 个任务 |
| POST | `/` | Form `repo_url` 必填，`commit_id` 默认空 | 入队、缓存命中或错误消息 HTML |
| GET | `/api/job/{job_id}` | 路径 job ID | `JobStatusResponse` JSON |
| GET | `/docs/{job_id}` | 路径 job ID | 302 跳转 `/static-docs/{job_id}/` |
| GET | `/static-docs/{job_id}/` | job ID | 默认渲染 `overview.md` |
| GET | `/static-docs/{job_id}/{filename:path}` | job ID、相对文件名 | Markdown 转 HTML |

证据：路由注册见 `web_app.py:36-67`。`index_get()` 的注释写“last 10”，实际切片为 `[:100]`；`index_post()` 不限制返回列表数量（`routes.py:37-39,137-139`）。

### 提交与标识

- `repo_url` 和 `commit_id` 会先 `strip()`；空 URL 返回表单错误，不进入队列（`routes.py:61-69`）。
- 有效主机仅接受 `github.com` 或 `www.github.com`，路径前两段必须非空；额外路径段被允许（`github_processor.py:17-31`）。
- `get_repo_info()` 去掉仓库名末尾 `.git`，统一生成 `https://github.com/{owner}/{repo}.git`（`github_processor.py:34-52`）。
- `_normalize_github_url()` 生成不含 `.git` 的标准 URL；正常路径保留 owner/repo 的大小写（`routes.py:272-280`）。
- job ID 仅把 `full_name` 中的 `/` 替换为 `--`，没有哈希或长度限制（`routes.py:282-288`）。

## Business Constraints

### `WebRoutes.index_post`

- queued 或 processing 的同一 job ID 不允许重复入队 (confidence: 1.0)
  > Evidence: `if existing_job.status in ["queued", "processing"]: ... message_type = "error"` — 以仓库派生 ID 做进程内去重（`routes.py:82-97`）。
- failed 任务在创建后 3 分钟内不允许重试 (confidence: 0.99)
  > Evidence: `recent_cutoff = datetime.now() - timedelta(minutes=...RETRY_COOLDOWN_MINUTES)` 且 `existing_job.created_at > recent_cutoff` — 冷却基于创建时间而非失败完成时间（`routes.py:80,85-96`）。
- 缓存命中时直接构造 completed 任务，不调用 LLM (confidence: 1.0)
  > Evidence: `JobStatus(... status="completed", docs_path=cached_docs, progress="Retrieved from cache")` — 缓存路径存在即跳过队列（`routes.py:99-115`）。
- job 状态会先写入内存，再执行可能阻塞的队列 `put()` (confidence: 0.99)
  > Evidence: `self.job_status[job_id] = job` 后调用 `self.processing_queue.put(job_id)` — 满队列时请求可能等待，但状态已可见（`background_worker.py:49-52`）。
- [candidate] 同一仓库不同 commit 应视为不同缓存键 (confidence: 0.4)
  > No direct code evidence; current cache key is derived only from normalized repo URL.

### `BackgroundWorker._process_job`

- 单个 worker 线程串行处理任务 (confidence: 1.0)
  > Evidence: `threading.Thread(target=self._worker_loop, daemon=True)` 与循环内同步 `_process_job(job_id)` — 没有并发任务执行池（`background_worker.py:37-43,156-167`）。
- 指定 `commit_id` 时使用全量克隆，否则使用 `--depth 1` (confidence: 1.0)
  > Evidence: `if commit_id: ["git", "clone", ...]` 与 else 分支 `["git", "clone", "--depth", str(CLONE_DEPTH), ...]` — 提交 checkout 需要完整历史（`github_processor.py:61-104`）。
- 生成目录固定为相对 CWD 的 `output/docs/{job_id}-docs` (confidence: 1.0)
  > Evidence: `config.docs_dir = os.path.join("output", "docs", f"{job_id}-docs")` — 覆盖 `Config.from_args()` 的默认目录（`background_worker.py:217-220`）。
- 每个任务创建并关闭新的 asyncio event loop (confidence: 0.99)
  > Evidence: `loop = asyncio.new_event_loop()`、`loop.run_until_complete(...)`、`loop.close()` — 后台线程不共享请求事件循环（`background_worker.py:227-233`）。
- 异常只更新内存 failed 状态，没有保存 `jobs.json` (confidence: 0.98)
  > Evidence: except 分支赋值 `status/error_message/progress` 后直接 print；保存调用仅位于缓存命中和成功分支（`background_worker.py:250-257,193-194,245-246`）。
- 临时仓库在 finally 中通过 `rm -rf` 删除 (confidence: 1.0)
  > Evidence: `subprocess.run(["rm", "-rf", temp_repo_dir], check=True)` — 清理依赖 Unix rm 命令（`background_worker.py:259-265`）。

### `CacheManager.get_cached_docs`

- 缓存键是规范化 URL 的 SHA-256 前 16 个十六进制字符 (confidence: 1.0)
  > Evidence: `hashlib.sha256(repo_url.encode()).hexdigest()[:16]` — 缓存不包含 commit ID（`cache_manager.py:61-63`）。
- 创建时间超过 365 天即过期并删除索引 (confidence: 1.0)
  > Evidence: `datetime.now() - entry.created_at < timedelta(days=self.cache_expiry_days)`，否则 `remove_from_cache()`（`cache_manager.py:69-80`）。
- 命中只更新最后访问时间，不移动或验证文档目录 (confidence: 0.99)
  > Evidence: 更新 `entry.last_accessed` 后直接 `return entry.docs_path`；调用方另行检查 `Path.exists()`（`cache_manager.py:73-77`；`routes.py:100-101`）。

### `WebRoutes.serve_generated_docs`

- 无内存任务时允许从 job ID 反推仓库 URL 并恢复缓存任务 (confidence: 0.99)
  > Evidence: `_job_id_to_repo_full_name()`、`get_cached_docs(potential_repo_url)` 后重建 completed `JobStatus`（`routes.py:189-213`）。
- 恢复缓存任务后立即持久化 `jobs.json` (confidence: 1.0)
  > Evidence: `self.background_worker.job_status[job_id] = job` 后调用 `save_job_statuses()`（`routes.py:212-213`）。
- 展示路径由 `docs_path / filename` 直接拼接，没有 `resolve()` 或目录边界检查 (confidence: 1.0)
  > Evidence: `file_path = docs_path / filename` 后仅检查 exists 并读取（`routes.py:240-246`）。
- [candidate] 生成文档查看器需要额外的路径 containment 才能安全暴露到不可信网络 (confidence: 0.45)
  > No direct containment check exists in this route; requires deployment threat-model confirmation.

## Persistence and Recovery

`load_job_statuses()` 仅恢复 `status == "completed"` 的记录，queued、processing、failed 都不会在重启后继续执行或展示（`background_worker.py:62-89`）。恢复时显式构造 `job_id/repo_url/status/created_at/started_at/completed_at/error_message/progress/docs_path`，但序列化不包含 `main_model` 和 `commit_id`，因此这两个字段重启后为 `None`（`background_worker.py:75-89,138-150`）。

当 `jobs.json` 不存在时，`_reconstruct_jobs_from_cache()` 遍历缓存索引，从 `repo_url` 计算 job ID，构造 completed 任务并保存快照（`background_worker.py:96-127`）。若 `jobs.json` 存在但为空或缺项，不会从缓存补齐缺失项。

缓存清理只删除 `cache_index` 条目，不删除 `docs_path` 指向的目录（`cache_manager.py:99-119`）。`cleanup_expired_cache()` 已定义，但当前 `WebRoutes.index_get()` 中的清理调用被注释，提交入口调用的是任务清理而不是缓存过期清理（`routes.py:34-35`）。

## Boundaries and Exceptions

- **并发边界**：`job_status` 和 `cache_index` 都是普通 dict，路由与 worker 线程无锁访问；源码没有事务或版本号。
- **队列边界**：`Queue(maxsize=100)` 满时 `put()` 阻塞；`index_post()` 是 async 路由，同步阻塞会占用事件循环线程。
- **缓存一致性**：路由与 worker 各检查一次缓存；两次检查之间没有锁。缓存键不含 commit ID，同一 URL 的历史提交会命中同一结果。
- **恢复边界**：重启不恢复未完成任务；生成中的仓库不会自动重新入队。worker 的 `stop()` 只设置 `running=False`，不 `join()` 线程（`background_worker.py:45-47`）。
- **错误边界**：克隆失败、生成异常、缓存异常统一映射为任务 failed；错误详情通过 `str(e)` 暴露在状态 API 和页面中。
- **路径边界**：`serve_generated_docs()` 缺少独立服务器中的路径边界校验；`filename` 可包含 `..`，是否越界取决于 `Path.exists()` 与文件权限。
- **资源边界**：克隆超时为 300 秒，checkout 超时 30 秒；生成调用本身没有源码级超时（`github_processor.py:69,83,103`）。

## Build, CI and Deployment

- 启动脚本 `codewiki/run_web_app.py` 把 `codewiki/src` 插入 `sys.path` 后调用 `fe.web_app.main()`（`run_web_app.py:9-16`）。
- `main()` 默认监听 `127.0.0.1:8000`；`--reload` 与 `--debug` 分别控制自动重载和日志级别（`web_app.py:70-116`；`config.py:28-30`）。
- 容器默认命令为 `python codewiki/run_web_app.py --host 0.0.0.0 --port 8000`，镜像预建 `output/cache`、`output/temp`、`output/docs`、`output/dependency_graphs`（`docker/Dockerfile:28-43`）。
- Compose 将宿主 `../output` 挂载到 `/app/output`，并通过 `../.env` 注入环境变量；SSH 目录只读挂载以支持私有仓库（`docker/docker-compose.yml:10-23`）。
- CI 在 Ubuntu 安装锁定依赖后运行 `tests/`；Ruff 检查和格式检查只针对变更 Python 文件，mypy 当前非阻塞（`.github/workflows/ci.yml:22-33,66-101`）。

## Cross-References

- [LLM_Backend](LLM_Backend.md)：`BackgroundWorker._process_job()` 构造 `Config` 并调用 `DocumentationGenerator.run()`。
- [SharedConfig](SharedConfig.md)：`Config.from_args()` 提供默认生成配置，`file_manager` 承担 JSON 和文本 I/O。
- [DocVisualizer](DocVisualizer.md)：文档展示路由复用 `markdown_to_html()` 与 `get_file_title()`，但使用 WebApp 自己的 job/cache 状态。
- [DependencyAnalyzer](DependencyAnalyzer.md)：由 `DocumentationGenerator` 间接调用，为聚类和页面生成提供组件依赖图。
