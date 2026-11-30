---
type: Module
title: KnowledgeStore
description: 以 Markdown 与 YAML frontmatter 为持久契约，提供原子写入、跨进程锁、raw 暂存、任务绑定消费、记忆检索与证据校验的文件系统知识库。
metadata:
  resource: codewiki/src/store.py
tags: [storage, persistence, markdown, frontmatter, locking, evidence, git-sync]
generated: {by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z}
status: stable
stale_after: 2027-02-28
sources:
  - repo://codewiki/src/store.py
  - repo://codewiki/src/locks.py
  - repo://codewiki/src/frontmatter.py
  - repo://codewiki/src/evidence.py
  - repo://codewiki/src/git_sync.py
  - repo://codewiki/src/secret_redact.py
  - repo://codewiki/src/tool_digest.py
  - repo://codewiki/mcp/tools/store_bridge.py
---
# [KnowledgeStore](../../../codewiki/src/store.py)

## Architecture Overview

[KnowledgeStore](../../../codewiki/src/store.py) 是 MCP 工具与磁盘知识资产之间的持久化边界。核心不是数据库，而是一组围绕 `repowiki/` 文件布局建立的契约：页面正文与 frontmatter 可长期保存，`.index.json` 只是可重建缓存，跨进程读改写必须经过 sidecar 锁，Git 同步只能作为尽力而为的附加行为。

```mermaid
flowchart LR
    A[MCP工具] --> B[store_bridge]
    B --> C[KnowledgeStore]
    C --> D[frontmatter编解码]
    C --> E[atomic_write]
    C --> F[sidecar_lock]
    C --> G[raw与任务绑定]
    C --> H[记忆条目检索]
    D --> I[(repowiki文件)]
    E --> I
    F --> I
    G --> I
    H --> I
    C --> J[git_sync]
    J --> K[(Git远端)]
```

职责分为四层：

1. **路径与输出根解析**：MCP 会话优先提供 `output_dir`，否则由 `repo_path` 推导默认输出目录；调用方直接覆盖输出目录的旧行为已被收敛。
2. **页面与条目持久化**：`Page` 封装正文与 frontmatter；`atomic_write` 负责替换；`locked_rmw` 将读取、修改、写入放进同一临界区。
3. **暂存与归属**：raw 会话在 `repowiki/raw/` 暂存，绑定凭证决定首次采集归属；同一源会话的待蒸馏采集可以 supersede 旧采集。
4. **检索与证据**：任务记忆采用条目级 BM25；知识证据使用 `repo://path#Lx-Ly` 加内容哈希校验漂移。

核心文件开头明确把布局定义为耐久契约：Markdown 加 YAML frontmatter 不得迁移或丢弃未知键，索引是缓存而目录扫描才是事实来源（`codewiki/src/store.py:13-25`）。因此新增字段必须兼容旧文件，不能依赖一次性全量迁移。

## Component Responsibilities

### `codewiki/src/store.py::KnowledgeStore`

提供页面、raw、绑定、任务记忆的统一门面。主要入口包括：

- `capture_raw`：归一化会话内容、计算内容哈希、解析任务归属、去重或 supersede、写入 pending raw。
- `list_pending_raw` / `mark_distilled` / `archive_raw`：维护原始暂存区到蒸馏归档的生命周期。
- `append_memories` / `supersede_memory` / `search_memories`：维护带稳定条目 ID 的任务记忆。
- `set_session_task` 与绑定凭证：把宿主会话映射到任务，并把一次性凭证归档为 consumed tombstone。

`Page.get` 先查顶层键，再查 `metadata` 下一级键（`codewiki/src/store.py:237-268`）。这保证 OKF 标准字段与私有元数据共存时，调用方无需知道字段被折叠到哪一层。

### `codewiki/src/store.py::atomic_write`

先写同目录临时文件，再调用 `os.replace`。临时名包含 PID 与线程 ID，避免同进程并发写临时文件互相覆盖（`codewiki/src/store.py:99-151`）。写入成功后可触发 `auto_stage`，但 Git 暂存失败不得让知识写入失败。

### `codewiki/src/store.py::locked` 与 `locked_rmw`

`locked` 在最近的 `.meta/locks/` 下创建稳定 sidecar；没有 `.meta` 祖先时退回同目录 `<name>.lck`（`codewiki/src/store.py:153-235`）。Unix 保留锁文件以避免释放后删除造成 inode 竞争；Windows 为纯 sidecar 尽力删除锁文件。

### `codewiki/src/locks.py::file_lock`

在同一路径上叠加进程内 `threading.Lock` 与操作系统文件锁。Unix 使用 `fcntl.flock`，Windows 使用 `msvcrt.locking`；操作系统锁失败时退化为仅线程锁（`codewiki/src/locks.py:1-164`）。这不是跨进程强保证的替代品，而是宿主环境异常时的降级策略。

### `codewiki/src/frontmatter.py::inject_okf_frontmatter`

OKF frontmatter 的唯一生成与解析入口。标准字段置于顶层，私有字段折叠到 `metadata`；默认过期天数为 90，默认标签为 `codewiki` 与 `auto-generated`。解析器容忍手工编辑，单个不可读值不会导致整页读取失败。

### `codewiki/src/evidence.py::make_entry` 与 `verify_entry`

证据 URI 形如 `repo://relative/path#L10-L20`，同时记录拥有仓库与 `sha256:` 内容哈希。校验结果区分 `ok`、`stale`、`missing` 与 `unresolvable`。哈希漂移只提示复核，不会自动改写页面。

### `codewiki/src/git_sync.py::auto_stage` / `auto_push` / `session_ff_only`

提供写后暂存、可选推送与拉取会话前同步。命令有 15 秒超时，推送最多重试 5 次；`auto_push` 默认关闭，启用后默认 `auto_stage` 让位以避免重复流程。同步结果只影响返回体中的提示，不改变持久化主流程的成功事实。

### `codewiki/src/secret_redact.py::redact_secrets`

在内容进入 Git 可见存储之前执行写侧脱敏，覆盖常见厂商令牌、私钥头以及变量名明确声明为 secret 的环境赋值。它故意不做熵启发式；纯函数失败时返回原文，避免采集链路被脱敏器自身打断（`codewiki/src/secret_redact.py:1-112`）。

### `codewiki/src/tool_digest.py::digest_blocks`

把异构 content blocks 压成可检索文本：thinking 与系统噪声丢弃，工具调用压缩保留，工具结果主要保留错误与少量成功尾部。它是 capture 侧的有损压缩，不承诺日后可完整回放原始工具输出。

### `codewiki/mcp/tools/store_bridge.py::get_store`

MCP 层构造 store 的统一桥。优先使用活动会话的 `output_dir`，否则从 `repo_path` 取工作区布局默认值；两者都缺失时抛出 `ValueError`（`codewiki/mcp/tools/store_bridge.py:1-100`）。若调用方传入不同的旧 `output_dir`，实现只告警并忽略。

## Component Constraint Index

按约束强度与故障影响从高到低排序；每行给出一条业务关键约束。置信度表示源码证据直接程度，不表示运行环境中的实测覆盖率。

| 组件 | 业务约束 | 代码证据 | 理由 | 置信度 |
| --- | --- | --- | --- | --- |
| `KnowledgeStore` | `.index.json` 只能是缓存，目录与 frontmatter 才是事实源 | `codewiki/src/store.py:17`：“directory scans are the truth” | 缓存丢失或损坏后必须可恢复，不能造成知识丢失 | 0.98 |
| `KnowledgeStore` | 不迁移、不丢弃 frontmatter 未知键 | `codewiki/src/store.py:13-16` | 文件是长期契约，手工与旧版本字段必须共存 | 0.98 |
| `locked_rmw` | 读改写必须处于同一 sidecar 锁内 | `codewiki/src/store.py:212-235` | 分开执行会丢失并发更新 | 0.97 |
| `atomic_write` | 替换失败时不得留下半页目标文件 | `codewiki/src/store.py:99-151` | 页面读取器必须看到旧版或新版完整内容 | 0.96 |
| `capture_raw` | 归属解析必须先于内容哈希与去重 | `codewiki/src/store.py:794-920` | task_id 是哈希输入，后置会导致错误任务下的重复采集 | 0.96 |
| `capture_raw` | 同源会话 pending raw 可被新采集 supersede | `codewiki/src/store.py:818-873` | 一个会话的重复结束事件不应无限堆积暂存副本 | 0.95 |
| `capture_raw` | 只有来源确为 `binding` 时才消费凭证 | `codewiki/src/store.py:953-961` | 参数显式指定任务不应误消耗会话绑定 | 0.95 |
| `file_lock` | Unix 释放时不得删除稳定 sidecar | `codewiki/src/locks.py:1-164` | 删除锁文件会让另一进程锁到不同 inode | 0.95 |
| `Page` | 字段读取须兼容顶层与 `metadata` 两种位置 | `codewiki/src/store.py:237-268` | OKF 注入与历史手工文件使用不同布局 | 0.94 |
| `evidence` | 行号与内容哈希共同锚定证据，且漂移仅提示 | `codewiki/src/evidence.py:1-119` | 行号会移动，哈希可识别内容变化；自动改写会掩盖漂移 | 0.94 |
| `git_sync` | Git 同步失败不能把成功写入改成工具失败 | `codewiki/src/git_sync.py:1-600` | 远端不可达是常态，本地耐久性优先 | 0.93 |
| `secret_redact` | 脱敏必须发生在写入与 Git 暂存之前 | `codewiki/src/secret_redact.py:1-112` | 事后清理无法阻止 secret 已进入对象库 | 0.92 |
| `store_bridge` | 输出根由会话或仓库推导，忽略旧式调用方覆盖 | `codewiki/mcp/tools/store_bridge.py:1-100` | 防止工具把知识写到非当前工作区 | 0.90 |
| `frontmatter` | 解析单个坏值不得使整页不可读 | `codewiki/src/frontmatter.py:1-616` | 页面允许人工编辑，需要容忍局部损坏 | 0.90 |
| `tool_digest` | capture 压缩是有损的，不能当完整回放源 | `codewiki/src/tool_digest.py:1-338` | 噪声与成功工具输出已被主动丢弃 | 0.90 |
| `search_memories` | superseded 条目不进入 BM25 评分 | `codewiki/src/store.py:1360-1478` | 过期结论不应继续主导召回 | 0.90 |
| `locked` | 无 `.meta` 祖先时使用目标旁 `.lck` | `codewiki/src/store.py:153-191` | 非标准目录仍需要跨进程序列化 | 0.86 |
| `new_entry_id` | 短 ID 碰撞后扩大随机空间 | `codewiki/src/store.py:361-390` | 保持引用简短，同时避免静默覆盖 | 0.84 |

[candidate] 若未来要求“任意宿主上 OS 锁失败也保持跨进程互斥”，需要引入数据库或独立锁服务；当前源码明确允许退化为线程锁，不能把强跨进程保证视为现有契约。置信度 0.4。

## Key Data Flows and Interface Contracts

### Raw 采集与归属

```mermaid
sequenceDiagram
    participant C as Capture调用方
    participant S as KnowledgeStore
    participant B as 绑定凭证
    participant R as raw目录
    C->>S: capture_raw(turns, source_session_id, task_id?)
    S->>B: 读取live或consumed绑定
    S->>S: 解析最终task_id
    S->>S: 对turns/link_to/task_id计算哈希
    S->>R: 查询同哈希或同源pending
    alt 完全重复
        S-->>C: duplicate
    else 同源待蒸馏
        S->>R: 旧采集标记superseded
        S->>R: 写入新pending并继承task_id
        S-->>C: superseded
    else 新采集
        S->>R: 写入pending frontmatter
        opt 归属来自binding
            S->>B: 凭证移入consumed
        end
        S-->>C: captured
    end
```

返回中的 `kind` 至少区分 `captured`、`duplicate`、`superseded`；调用方不得把 `duplicate` 当写入失败。pending raw 带 90 天 `stale_after`，但该日期不是自动删除计时器，是否删除由蒸馏与保留策略决定。

### 原子写入与锁

- `atomic_write` 只保证单文件替换原子性，不保证多文件事务。
- `locked_write` 适合“先锁后整文件写”。
- `locked_rmw` 适合索引、任务记录等读改写；必须把 transform 放在锁内执行。
- Git 暂存发生在持久化之后，不能用于判断页面是否已经写入。

### 记忆条目与 supersede

条目标题为 `### YYYY-MM-DD HH:MM [#a3f2]`，ID 为四位 base36，连续碰撞后扩展到八位。supersede 在旧标题下插入 `> [superseded YYYY-MM-DD by #id]`，保留正文供审计。稳定 ID 引用优先；历史 ordinal 引用只作为兼容路径，纯 legacy 条目不能被 supersede。

`supersede_memory(dry_run=True)` 只验证目标与状态，不追加新条目。已经 supersede 的条目不接受二次 supersede。追加后写 retirement marker 是一个两步操作，调用方若看到 marker 失败提示，必须把该状态视为部分完成，而不是静默重试。

### 检索边界

`search_memories` 在单个任务的小型内存语料上做 BM25，默认搜索当前用户的 live、legacy 与 archive 条目；`include_others=True` 才纳入其他用户。它不耦合全局 Wiki 搜索索引，因此“Wiki 搜不到某条任务记忆”不必然表示文件丢失。

### 证据校验

`make_entry` 的 `repo` 参数用于集中式工作区定位真正的拥有仓库。缺少该信息时，相对路径可能在不同仓库中解析到不同文件，于是得到 `unresolvable`。校验是阅读辅助：stale 需要人工复核，不是自动更新触发器。

## Boundaries and Exceptions

1. **单文件原子，不是多文件事务**：raw 写入、绑定归档、索引更新可能分别失败；索引写入失败通常不撤销已完成的页面事实。
2. **线程锁降级**：OS 文件锁不可用时只保留线程锁，跨进程并发风险由宿主承担。
3. **Windows 替换竞争**：`atomic_write` 对 sharing violation 做有限重试；持续占用仍会抛出异常。
4. **Git 是旁路**：远端拒绝、网络超时、非快进拉取都不应被解释为本地知识未保存。
5. **raw 索引非权威**：索引缺失、损坏或条目状态落后时，应通过目录扫描与 frontmatter 重建。
6. **绑定 tombstone 仍有效**：凭证被消费不代表任务归属失效；consumed 文件继续支持后续采集和会话恢复。
7. **脱敏不是 DLP 全集**：实现只识别既定令牌形状与变量名，不保证捕获所有 secret 或敏感业务数据。
8. **压缩不可逆**：工具成功输出与 thinking 的细节不会因更换 digest 算法而恢复。

## Cross-References

- [ConversationMemory](ConversationMemory.md)：raw 暂存、蒸馏归档与任务记忆的主要调用方。
- [SkillCreator](SkillCreator.md)：消费已确认页面与 frontmatter 元数据，不直接依赖原始 raw。
- [IDEHooks](IDEHooks.md)：通过采集工具最终进入本模块的写入路径。
- [对话蒸馏管线与 raw 暂存区](../scenarios/对话蒸馏管线与raw暂存区.md)：理解 raw 到 conversations 的生命周期。
- [任务记忆系统设计方法](../scenarios/任务记忆系统设计方法.md)：历史设计背景；冲突处以当前源码为准。
- [技能提取与注入资产治理](../scenarios/技能提取与注入资产治理.md)：技能 draft 与 effect 两区治理。
- [IDE Hook 采集链路方法](../scenarios/IDE-Hook采集链路方法.md)：宿主事件与 transcript 接入背景。
