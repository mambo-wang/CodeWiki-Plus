---
type: Module
title: SharedConfig
description: 共享配置与基础设施工具，集中定义生成参数、知识库布局、元数据路径、用户身份、确定性文档相似度和 UTF-8 文件 I/O。
metadata:
  resource: codewiki/src/
tags:
- configuration
- identity
- metadata
- document-similarity
- file-io
- okf
generated:
  by: codewiki/5.16.8
  at: 2026-11-29 03:10:00+00:00
status: stable
stale_after: 2027-02-28
sources:
- id: repo://codewiki/src/config.py
  resource: repo://codewiki/src/config.py
  title: 配置、布局常量、身份解析和元数据路径
  last_modified: '2026-11-27'
  content_hash: sha256:68fbfae3b72927040b50f53519f46d882b7bf987dede2e869b425aaced56e7c0
- id: repo://codewiki/src/doc_similarity.py
  resource: repo://codewiki/src/doc_similarity.py
  title: 无 LLM 的文档指纹与相似度分类
  last_modified: '2026-09-23'
  content_hash: sha256:b5da713aa57631a1bbb62ab4e42bf31292529a6893e9e03fcd641f0540fcae63
- id: repo://codewiki/src/utils.py
  resource: repo://codewiki/src/utils.py
  title: FileManager JSON 与文本读写
  last_modified: '2026-08-27'
  content_hash: sha256:60ce1e9a7a11953eed3ff7db96a246b176b0f6ce7d75966b451e0686192ce784
---

# SharedConfig

`SharedConfig` 提供跨 CLI、WebApp、MCP 和文档后端共用的一组约定：`Config` 描述一次生成任务；目录常量描述 repowiki 布局；`meta_resolve()` 兼容新旧元数据位置；`resolve_user_id()` 为任务记忆和遥测选择命名空间；`doc_similarity` 判断导入文档是否像已有文档的修订版；`FileManager` 提供最小 JSON/文本 I/O。

模块树包含 48 个已登记组件，集中于 `codewiki/src/config.py`、`doc_similarity.py` 和 `utils.py`。这里不发起 LLM 请求，也不实现并发锁、数据库或 Git 写操作。

## Architecture Overview

```mermaid
flowchart LR
    Args[CLI Namespace] --> FromArgs[Config.from_args]
    MCP[MCP 参数] --> FromCLI[Config.from_cli]
    FromArgs --> Cfg[Config]
    FromCLI --> Cfg
    Cfg --> Prompt[get_prompt_addition]
    Cfg --> Gen[DocumentationGenerator]
    Base[文档输出目录] --> Meta[meta_join / meta_resolve]
    Meta --> Files[.meta JSON 与旧布局回退]
    Env[CODEWIKI_USER] --> UID[resolve_user_id]
    Pin[.meta/user_id] --> UID
    Git[git config] --> UID
    Cache[机器缓存] --> UID
    Login[OS login] --> UID
    UID --> NS[遥测与任务记忆命名空间]
    Text[Markdown] --> FP[compute_fingerprint]
    FP --> Sim[similarity / classify]
    Sim --> Ingest[ingest_source 兄弟文档检测]
    FM[FileManager] --> Files
```

- **配置层**：`Config` 是 dataclass，保存仓库路径、输出目录、LLM/provider 参数、token 阈值、最大深度和 Agent 指令（`config.py:421-446`）。
- **布局层**：常量覆盖 `.meta`、`wiki/`、`notes/`、`raw/`、`conversations/`、`tasks/`、`skills/` 和 `conflicts/`，并定义 `MODULE_SUMMARIES_FILENAME = "module_summaries.json"`（ticket 02 依赖摘要持久化，`config.py:17`）（`config.py:7-120`）。
- **身份层**：按环境变量、仓库 pin、Git email/name、机器缓存、OS login、local 的顺序解析用户 ID（`config.py:301-353`）。
- **相似度层**：正文 3-gram 的 bottom-k Jaccard 决定主要分数，标题骨架最多增加 0.1（`doc_similarity.py:107-173`）。
- **I/O 层**：`FileManager` 直接使用 `open()` 和 `json.dump()`，没有原子替换、锁或 fsync（`utils.py:11-45`）。

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|-----------|-------------|-------|---------|
| resolve_user_id | 7 | 4 | 七级身份优先级，仅 Git 结果落 pin |
| [Config](../../../codewiki/src/config.py).from_cli | 5 | 2 | 显式 provider 参数与临时图目录 |
| [Config](../../../codewiki/src/config.py).from_args | 4 | 2 | 仅消费 repo_path，其余取常量 |
| [Config](../../../codewiki/src/config.py).get_prompt_addition | 4 | 2 | 文档类型、重点模块和自定义指令 |
| doc_similarity.similarity | 4 | 2 | 正文主导，骨架有限加权 |
| compute_fingerprint | 4 | 2 | 3-gram、bottom-k 与标题骨架 |
| meta_resolve | 3 | 1 | 新布局优先，旧布局回退 |
| [FileManager](../../../codewiki/src/utils.py).save_json | 3 | 2 | 自动建目录但非原子写 |
| [FileManager](../../../codewiki/src/utils.py).save_text | 2 | 2 | 不建目录且直接覆盖 |
| _WikiSystemFiles.__contains__ | 2 | 1 | 集合成员或月度日志 shard |

## Component Responsibilities

| 组件 | 关键职责 |
|------|----------|
| `Config` | 保存生成配置；暴露 include/exclude/focus/doc_type/custom 指令属性 |
| `Config.from_args` | 从旧 CLI Namespace 构造默认 Web/API 风格配置 |
| `Config.from_cli` | 从显式参数构造 CLI 配置，支持 provider、token 和 Agent 指令 |
| `Config.get_prompt_addition` | 把文档类型、focus_modules 和 custom_instructions 转为提示词片段 |
| `meta_join` | 无条件返回 `<base>/.meta/<filename>` |
| `meta_resolve` | 读取时优先新布局，回退旧布局，默认写新布局 |
| `resolve_user_id` | 返回 `(uid, source)`，并按来源决定是否持久化 |
| `actor_id` | 从包版本生成 OKF actor，例如 `codewiki/<version>` |
| `_WikiSystemFiles` | 在普通文件集合之外匹配 `log-YYYY-MM.md` |
| `compute_fingerprint` | 生成正文 sketch、标题列表和字符/shingle 计数 |
| `similarity` / `classify` | 计算 0–1 相似度并映射 high/low/none |
| `FileManager` | 创建目录、读写 UTF-8 JSON 和文本 |

## Configuration Contracts

### `Config.from_args`

只读取 `args.repo_path`。仓库名经 `isalnum()` 白名单处理，其他字符替换为 `_`，然后构造：

- `output_dir = "output"`
- `dependency_graph_dir = "output/dependency_graphs"`
- `docs_dir = "output/docs/<sanitized_repo_name>-docs"`
- `max_depth = 3`
- LLM URL、API key、主模型、聚类模型和回退模型全部来自模块导入时读取的环境变量常量

证据：`config.py:514-531`。环境常量在模块加载时求值，默认主模型为 `claude-sonnet-4`，回退模型为 `glm-4p5`，base URL 为 `http://0.0.0.0:4000/`（`config.py:411-418`）。因此进程启动后修改环境变量不会改变这些已绑定常量。

### `Config.from_cli`

显式接收 `repo_path/output_dir/llm_base_url/llm_api_key/main_model/cluster_model`，以及 provider、AWS/Azure、token、深度和 Agent 指令。与 `from_args()` 不同：

- `output_dir` 字段被设为 `<output_dir>/temp`，用于依赖图等临时产物；
- `docs_dir` 直接设为调用方传入的 `output_dir`；
- `fallback_model`、provider 和 token 阈值由参数决定。

证据：`config.py:533-599`。该方法不调用 `os.path.abspath()`，传入相对路径会保持相对语义。

### 默认阈值与提示词

默认 `max_tokens=32768`、`max_token_per_module=36369`、`max_token_per_leaf_module=16000`、`max_depth=3`（`config.py:387-394,441-444`）。`get_prompt_addition()` 仅把 `doc_type`、`focus_modules` 和 `custom_instructions` 拼成提示词；`include_patterns` 与 `exclude_patterns` 作为属性暴露，但不会进入这个方法生成的文本（`config.py:448-512`）。

支持的文档类型为 api、architecture、user-guide、developer、business、design；未知类型退化为 `Focus on generating <type> documentation.`（`config.py:490-502`）。

## Business Constraints

### `resolve_user_id`

- 身份优先级固定为 env、pin、git-email、git-name、cache、login、local (confidence: 1.0)
  > Evidence: 函数按该顺序逐级返回或继续解析，并返回对应 source（`config.py:301-353`）。
- `CODEWIKI_USER` 覆盖仓库 pin 和 Git 配置 (confidence: 1.0)
  > Evidence: `env = os.getenv("CODEWIKI_USER", "").strip(); if env: return _sanitize_user_id(env), "env"`（`config.py:322-324`）。
- 只有 git-email 或 git-name 来源会写机器缓存和仓库 pin (confidence: 1.0)
  > Evidence: `if source in ("git-email", "git-name"): _write_user_id_cache(uid); _write_user_id_pin(output_dir, uid)`（`config.py:347-352`）。
- Git 身份解析锚定到 `output_dir`，子进程超时为 2 秒 (confidence: 0.99)
  > Evidence: 有 lookup_dir 时使用 `git -C <dir> config`，`timeout=2`（`config.py:153-186`）。
- 用户 ID 仅保留字母、数字、下划线和连字符，并截断到 40 字符 (confidence: 1.0)
  > Evidence: `_USER_ID_UNSAFE_RE.sub("-", ...).strip("-")` 后返回 `safe[:40]`（`config.py:148-150,217-222`）。
- 仓库 pin 读取时会再次 sanitize，机器缓存读取不会 (confidence: 0.99)
  > Evidence: pin 返回 `_sanitize_user_id(raw)`；cache 分支直接 `uid, source = cached, "cache"`（`config.py:270-285,338-343`）。
- [candidate] 机器缓存应与 pin 一样在读取时 sanitize (confidence: 0.4)
  > Direct code shows asymmetric sanitization; impact depends on cache integrity and downstream path use.

### `Config.from_cli` 与 `Config.from_args`

- `from_args()` 不读取 Namespace 中除 repo_path 之外的字段 (confidence: 1.0)
  > Evidence: 方法体仅使用 `args.repo_path`，LLM 字段全部取模块常量（`config.py:514-531`）。
- `from_cli()` 将依赖图输出放在 docs 目录旁的 temp 子树 (confidence: 1.0)
  > Evidence: `base_output_dir = os.path.join(output_dir, "temp")`，`dependency_graph_dir` 基于该目录（`config.py:577-584`）。
- provider 默认值为 `openai-compatible` (confidence: 1.0)
  > Evidence: dataclass 默认值和 `from_cli()` 参数默认值均为此字符串（`config.py:437,543`）。

### `doc_similarity`

- 正文使用字符 3-gram，而不是按空格分词 (confidence: 1.0)
  > Evidence: `_SHINGLE_N = 3` 且 `_shingles()` 生成连续字符切片（`doc_similarity.py:38,77-91`）。
- 单个文档最多保留 8000 个 shingle 和 128 个 bottom-k 哈希 (confidence: 1.0)
  > Evidence: `_MAX_SHINGLES = 8000`、`_SKETCH_K = 128`（`doc_similarity.py:39-42`）。
- 标题和 fenced code 不进入正文指纹 (confidence: 1.0)
  > Evidence: `_normalize()` 先 `_strip_fences()`，再用 `_HEADING_RE.sub(" ", ...)` 移除标题（`doc_similarity.py:71-74`）。
- 骨架加分要求 skeleton 至少 0.5 且 body 至少 0.15，最多加 0.1 (confidence: 1.0)
  > Evidence: `boost = 0.1 * skeleton if skeleton >= 0.5 and body >= 0.15 else 0.0`（`doc_similarity.py:168-173`）。
- 分数不低于 0.50 为 high，不低于 0.25 为 low，否则 none (confidence: 1.0)
  > Evidence: `SIMILAR_HIGH = 0.50`、`SIMILAR_LOW = 0.25` 与 `classify()` 分支（`doc_similarity.py:35-36,190-196`）。

### `FileManager`

- `save_json()` 自动创建父目录，`save_text()` 不创建父目录 (confidence: 1.0)
  > Evidence: 前者调用 `os.makedirs(os.path.dirname(filepath), exist_ok=True)`；后者直接 `open(filepath, "w")`（`utils.py:19-24,35-39`）。
- 文件不存在时 `load_json()` 返回 `None`，其他读取错误直接抛出 (confidence: 0.99)
  > Evidence: 仅在 `not os.path.exists(filepath)` 时返回 None，随后无异常捕获（`utils.py:26-33`）。
- JSON 写入不是原子替换，也没有锁 (confidence: 1.0)
  > Evidence: 直接以 `"w"` 打开目标文件后 `json.dump()`；函数内无临时文件、替换或锁调用（`utils.py:19-24`）。

## Layout and Path Contracts

### 元数据路径

`meta_join(base, filename)` 永远返回 `<base>/.meta/<filename>`；`meta_resolve()` 用于读取兼容，按以下顺序选择：

1. `<base>/.meta/<filename>` 存在则使用；
2. 否则 `<base>/<filename>` 存在则使用旧布局；
3. 都不存在时返回新布局路径，便于写入。

证据：`config.py:366-384`。该函数只判断存在性，不验证文件类型或内容。

### 页面目录映射

`PAGE_TYPE_DIRS` 把 module/entity/concept/source/comparison/query/scenario 映射到 `wiki/` 下的对应子目录（`config.py:72-84`）。`skills` 不在此映射中：草稿技能位于 repowiki 根的 `skills/`，生效技能位于仓库根 `.codebuddy/skills/`（`config.py:86-95`）。

`WIKI_SYSTEM_FILES` 默认包含 `index.md`、`log.md`、`overview.md`、`schema.yaml`；其自定义 `__contains__()` 还匹配所有 `log-\d{4}-\d{2}.md` 月度日志（`config.py:105-120`）。

`TEAM_LAYOUT_REBUILDABLE_FILES` 列出不应提交的派生或运行时文件，包括 wiki index、`.meta` 树/索引/job/change_plan、reference_index、artifact_facts、用户 pin、任务绑定、锁、distill jobs 和 `.meta/publish/`（S2-B 回滚日志与尝试前镜像，机器本地运行态，`config.py:73`）（`config.py:47-76`）。该列表本身只声明分类，不执行删除或 Git ignore。

## Identity Resolution Detail

```mermaid
flowchart TD
    Start[resolve_user_id] --> Env{CODEWIKI_USER 非空}
    Env -->|是| EU[返回 sanitize env]
    Env -->|否| Pin{仓库 pin 存在}
    Pin -->|是| PU[返回 sanitize pin]
    Pin -->|否| Email{git email 可读}
    Email -->|是| GE[git-email 并持久化]
    Email -->|否| Name{git name 可读}
    Name -->|是| GN[git-name 并持久化]
    Name -->|否| Cache{机器缓存存在}
    Cache -->|是| CU[返回 cache 原值]
    Cache -->|否| Login{os.getlogin 可用}
    Login -->|是| LU[返回 sanitize login]
    Login -->|否| Local[返回 local]
```

Git email 优先于 Git name，因为代码注释将 email 视为跨成员更唯一的命名空间（`config.py:197-206`）。Git 结果优先于机器缓存，避免把过去降级渠道的 login 推断永久固化（`config.py:301-320`）。

`_git_user_name()` 和 `_git_user_email()` 按 lookup_dir 缓存结果；环境变量和仓库 pin 每次调用都重新读取，因此修改 `CODEWIKI_USER` 或重新 pin 会立即影响后续解析，而同一进程内的 Git 配置缓存不会主动失效（`config.py:141-146,189-206`）。

## Similarity Data Contract

`compute_fingerprint(text)` 返回：

| 字段 | 内容 |
|------|------|
| `sketch` | 16 位十六进制字符串组成的最小小写哈希列表 |
| `headings` | 按文档顺序提取的标题，最多 50 个，每个最多 80 字符 |
| `char_count` | 去除标题、代码围栏和噪声字符后的长度 |
| `shingle_count` | 实际用于指纹的 shingle 数量 |

`body_similarity()` 对两个 sketch 做集合并集/交集估计；任一 sketch 为空时并集为 0，函数返回 0.0（`doc_similarity.py:123-147`）。`skeleton_similarity()` 对标题去空白、转小写后计算 Jaccard（`doc_similarity.py:133-154`）。

`shared_headings()` 返回两份指纹中共同出现的标题，默认最多 8 个，供调用方解释分类依据（`doc_similarity.py:176-187`）。整个模块没有 I/O 或 LLM 调用，分类结果由调用方决定后续交互。

## File I/O and Side Effects

- `FileManager.save_json()` 使用 `indent=4`、`ensure_ascii=False`，保留中文并产生格式化 JSON（`utils.py:19-24`）。
- `save_text()` 和 `load_text()` 固定 UTF-8；文本保存不追加换行（`utils.py:35-45`）。
- `ensure_directory()` 等价于 `os.makedirs(path, exist_ok=True)`，路径为空字符串会失败（`utils.py:14-17`）。
- 身份解析可能产生两类副作用：写用户主目录缓存，以及写 `<output_dir>/.meta/user_id`；两者失败均被吞掉，不影响本次返回身份（`config.py:241-248,288-298`）。
- 本模块没有仓库写操作封装；调用方负责决定何时保存配置、页面或元数据。

## Boundaries and Exceptions

- **进程生命周期**：环境 LLM 常量和 Git 身份缓存主要在模块加载或首次查询时确定；不是动态配置中心。
- **相对路径**：`Config.from_args/from_cli` 和 `meta_*` 不强制绝对化，最终路径语义依赖调用进程 CWD。
- **身份不是认证**：代码注释明确将 user ID 定义为命名空间，不是鉴权机制（`config.py:317-320`）。
- **缓存完整性**：机器缓存读取不做 sanitize，与仓库 pin 的处理不同；该差异应作为后续加固点复核。
- **相似度边界**：大文档会均匀抽样 shingle；极短文档、空文档和模板文档的分数都依赖骨架加权规则，分类只表示相似度，不自动判定重复。
- **并发边界**：[FileManager](../../../codewiki/src/utils.py) 无锁；多个进程同时保存同一 JSON 可能交错写入或损坏。身份缓存和 pin 也是直接覆盖写。
- **兼容边界**：`meta_resolve()` 只解决文件位置兼容，不迁移旧数据；`WIKI_SYSTEM_FILES` 只影响使用该集合的扫描器。

## Build and Validation Notes

- 配置与相似度模块仅依赖标准库；项目运行仍要求 Python 3.12+（`pyproject.toml:10`）。
- `tests/test_team_telemetry.py` 覆盖环境变量优先级、repo pin、Git 优先于缓存、hostile pin sanitize 和降级渠道继承等身份契约。
- CI 对变更 Python 文件执行 Ruff 与格式检查；mypy 为当前非阻塞项（`.github/workflows/ci.yml:66-101`）。
- `doc_similarity.py` 没有外部服务或网络依赖，适合作为导入源重复检测的确定性组件。

## Cross-References

- [LLM_Backend](LLM_Backend.md)：消费 `Config` 的模型、token、深度和提示词配置，并通过 `meta_resolve()` 读写模块树与元数据。
- [WebApp](WebApp.md)：通过 `Config.from_args()` 为后台任务构造配置，使用 `FileManager` 持久化任务与缓存。
- [DocVisualizer](DocVisualizer.md)：使用 `meta_resolve()` 查找模块树，并使用 `FileManager` 读取 Markdown/JSON。
- [CLI_Adapter](CLI_Adapter.md)：使用 `Config.from_cli()` 注入 provider、模型和 Agent 指令。
- [KnowledgeStore](KnowledgeStore.md)：消费身份、布局常量与 OKF actor 约定，负责知识页面的高级存储操作。
