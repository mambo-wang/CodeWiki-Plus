---
metadata:
  code_fingerprint: sha256:dd0ef33d1fdd60695014ad7f9dcd0761d95ede69bc67e417432e803fc802f38b
  resource: codewiki/mcp/tools/capture_conversation.py
type: Module
title: ConversationMemory
description: 将会话采集为 raw 暂存资产，经确定性蒸馏生成待确认经验笔记，并管理按用户分片的任务记忆、压缩与摩擦信号。
tags: [conversation, memory, distillation, task, bm25, raw, friction]
generated: {by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z}
status: stable
stale_after: 2027-02-28
sources:
  - repo://codewiki/mcp/tools/capture_conversation.py
  - repo://codewiki/mcp/tools/distill_conversation.py
  - repo://codewiki/mcp/tools/task_manager.py
  - repo://codewiki/mcp/tools/friction.py
  - repo://codewiki/mcp/tools/limits.py
  - repo://codewiki/mcp/tools/knowledge_loop.py
  - repo://codewiki/src/store.py
  - repo://codewiki/src/skill_match.py
aliases: ["ConversationMemory"]
---
# ConversationMemory

## Architecture Overview

ConversationMemory 包含两条目的不同、写入通道互斥的记忆链路：

- **会话经验链路**：capture 只做低成本、无 LLM 的 raw 暂存；distill 将模型或宿主 Agent 提取的结构化结果做校验、去重、优先级过滤，再生成 `status=draft` 的经验笔记。
- **任务进度链路**：`add_task_memory` 直接写任务范围内的进度知识，不经过经验笔记确认闸门。蒸馏不再解析 LLM 返回的 `memories`，也不写任务记忆。

```mermaid
flowchart LR
    A[IDE会话] --> B[capture_conversation]
    B --> C[清洗与脱敏]
    C --> D[friction评分]
    D --> E[(raw暂存区)]
    E --> F{蒸馏模式}
    F -->|ModeA| G[注入异步LLM]
    F -->|ModeB| H[环境变量LLM后台任务]
    F -->|ModeC| I[prepare与submit]
    G --> J[确定性后处理]
    H --> J
    I --> J
    J --> K[优先级与两阶段去重]
    K --> L[(draft经验笔记)]
    K --> M[raw删除或归档]
    N[主动沉淀] --> O[add_task_memory]
    O --> P[(按用户分片任务记忆)]
    P --> Q[get_task_context]
    Q --> R[hot与warm分层加载]
    P --> S[search_task_memories]
    L --> T[confirm_note]
    T --> U[(已确认经验笔记)]
```

capture 与 distill 的职责边界是确定性设计：前者不调用 LLM，后者不重新猜测原始对话。`capture_conversation` 只保留 user/assistant 角色，剥离用户消息中的 IDE 系统注入，执行脱敏与宽松 L0 过滤（`codewiki/mcp/tools/capture_conversation.py:250-275`）。更严格的知识价值判断留给蒸馏。

任务记忆采用 `tasks/<task_id>/memories/<user_id>.md`，兼容旧 `memories.md`；每个用户拥有独立文件，降低共享文件追加造成的 Git 冲突。热层是当前用户与 legacy 文件，温层只展示其他用户摘要和有限近期条目（`codewiki/mcp/tools/task_manager.py:350-442`）。

## Component Responsibilities

### `codewiki/mcp/tools/capture_conversation.py::handle_capture_conversation`

会话采集入口。输入可为 turn 列表或 `{"turns": [...]}`，输出状态包括 captured、superseded、duplicate 与错误。处理顺序为：

1. 校验 MCP 会话并解析输出目录。
2. 在首次写入路径执行尽力而为的 `session_ff_only`。
3. 提取可用 turn、计算 friction。
4. 调用 `KnowledgeStore.capture_raw` 完成哈希去重、归属与落盘。
5. 提取 `codewiki:referenced-docs` 采纳声明，写入按用户命名的遥测流。
6. 尽力而为执行 `auto_push`，把同步结果附带回包。

摩擦分只进入 frontmatter 和返回值，不参与是否采集的判断（`codewiki/mcp/tools/capture_conversation.py:373-389`）。采纳事件的 capture key 由 user ID 与 source session 或内容哈希组成，避免不同机器上的同会话 ID 互相覆盖（`codewiki/mcp/tools/capture_conversation.py:413-437`）。

### `codewiki/mcp/tools/distill_conversation.py::_process_llm_output`

蒸馏的确定性收敛点。输入是已经生成的 LLM JSON 文本，执行解析、字段校验、优先级门、两阶段去重、草稿笔记写入、raw 生命周期处理与索引重建。

- LLM JSON 解析失败返回 `parse_failed`，raw 保持 pending 并记录 `parse_error`，不能当作无知识删除。
- 新笔记以 `status="draft"` 写入，`source_ref` 指向 raw，并保留任务、来源会话与场景元数据。
- 强重复可 suppress 或只合并来源；弱冲突在 Mode C 中保留 raw，等待带 `dedup_action` 的再次提交。
- 蒸馏固定返回 `memories_written=0` 与 `memories_skipped_reason="channel_exclusive"`。

### `codewiki/mcp/tools/distill_conversation.py::handle_distill_conversation`

支持三种调用模式：

| 模式 | LLM 来源 | 适用边界 |
| --- | --- | --- |
| A | 调用方注入异步 `llm(prompt, system)` | MCP 进程可控制模型调用 |
| B | 后台守护线程从 `MAIN_MODEL`、`LLM_BASE_URL`、`LLM_API_KEY` 构造 | 无交互批处理，状态落 `repowiki/distill-jobs.json` |
| C | 宿主 Agent 自己完成模型推理，通过 prepare/submit 交接 | 主 Agent 有上下文与冲突裁决能力 |

Mode C prepare 返回原始文件路径、元数据、默认 1500 字符预览、相关笔记与系统提示，且 `skip_memories=True`。submit 同时接受内联结果与 `distilled_file` 文件侧通道；同键时内联值优先。成功解析后临时结果文件被删除，提交缺失结果时 raw 不动。

### `codewiki/mcp/tools/task_manager.py::handle_add_task_memory`

任务进度记忆唯一写入入口。校验任务存在、身份分片、近重复与 supersede 引用后追加条目。非 supersede 写入与最近 10 条 live 条目及压缩摘要比较，`difflib` 比率大于 0.85 时拒绝；supersede 预期与旧条目相似，因此跳过该检查（`codewiki/mcp/tools/task_manager.py:731-820`、`:858-872`）。

追加与 retirement marker 是两步操作：先 dry-run 校验旧引用，再追加新条目，最后标记旧条目。标记失败时返回 `ok=true` 与 `supersede_error`，调用方必须视为部分完成。

### `codewiki/mcp/tools/task_manager.py::handle_get_task_context`

任务上下文聚合入口，默认最多返回 20 条热层记忆，同时携带任务描述、总数、截断状态、压缩级别、相关经验笔记、pending raw 与聚合计数。相关笔记排除 `confidence_level=shadow`，pending raw 列表最多展示 10 条。

当热层达到压缩条件时，响应给出异步压缩委派指令，而不是让主 Agent 把全部原文重新读入上下文。

### `codewiki/mcp/tools/task_manager.py::handle_compact_task_memories`

采用 prepare/submit：prepare 给出待压缩与保留窗口，submit 接收调用方生成的摘要。压缩域严格限制为当前用户文件加 legacy；先归档原件，再重写当前用户文件，最后删除已并入的 legacy 文件。其他用户文件既不读取压缩，也不被重写。

### `codewiki/mcp/tools/task_manager.py::handle_search_task_memories`

委托 `KnowledgeStore.search_memories` 做条目级 BM25。默认搜索当前用户 live、legacy 与 archive；`include_others=true` 才纳入其他用户。结果标注是否来自压缩归档，避免把历史摘要误认为当前 live 条目。

### `codewiki/mcp/tools/friction.py::score_friction`

低成本摩擦评分器。公式为纠正 ×20、打断 ×20、重复 ×15，再加最多 10 分的规模奖励；用户轮数小于 4 时硬门归零；分数达到 20 给出 `suggest_distill`。它只提供优先级提示，不自动触发蒸馏或跳过确认。

### `codewiki/mcp/tools/limits.py`

集中定义任务记忆阈值：40 条或 24 KiB 触发压缩判断，压缩保留窗口 20 条，摘要最多 4096 字符，单压缩窗口软写入上限 5 条；黄/橙级别分别为阈值的 0.75 与 0.875。

## Component Constraint Index

| 组件 | 业务约束 | 代码证据 | 理由 | 置信度 |
| --- | --- | --- | --- | --- |
| `capture_conversation` | capture 不调用 LLM，只做清洗、评分与暂存 | `codewiki/mcp/tools/capture_conversation.py:313-391` | 保持 IDE 退出与批量边界低延迟 | 0.98 |
| `capture_conversation` | friction 不得作为采集拦截条件 | `capture_conversation.py:373-376` | 评分是提示，不是内容审查 | 0.98 |
| `capture_conversation` | 写入 Git 可见目录前必须脱敏 | `capture_conversation.py:266-269` | 防止对话密钥随 raw 推送 | 0.98 |
| `distill_conversation` | 任务记忆唯一通道是主动沉淀，蒸馏不写 memories | `distill_conversation.py:1297-1300` | 避免自动提取噪声绕过任务边界 | 0.99 |
| `distill_conversation` | 新经验笔记必须保持 draft，等待确认 | `distill_conversation.py:1247-1256` | 进入共享检索语料前需要确认闸门 | 0.99 |
| `distill_conversation` | 解析失败不得删除 raw | `distill_conversation.py:1080-1097` | 可重试与可审计，不能把故障当无知识 | 0.98 |
| `distill_conversation` | 弱冲突未裁决时 raw 必须保持 pending | `distill_conversation.py:1213-1227`、`:1318` | 第二次 submit 仍需读取同一原始证据 | 0.98 |
| `distill_conversation` | `drop_raw` 是显式隐私退出，优先于归档 | `distill_conversation.py:1302-1330` | 用户要求不留存时必须删除 | 0.97 |
| `distill_conversation` | conversations 归档是链接层，不进入 BM25 索引 | `distill_conversation.py:1327-1332` | 原始对话体量不应污染知识召回 | 0.96 |
| `distill_conversation` | Mode C 一次只准备一个 transcript | `distill_conversation.py:1750-1870` | 控制主 Agent 上下文成本并要求即时提交 | 0.94 |
| `task_manager` | 非 supersede 的近重复写入必须拒绝 | `task_manager.py:752-820`、`:858-864` | 防止停顿点重复沉淀灌爆记忆 | 0.97 |
| `task_manager` | supersede 引用必须先验证再追加 | `task_manager.py:866-880` | 非法引用不能留下孤立新条目 | 0.97 |
| `task_manager` | 追加成功但 marker 失败必须显式报告 | `task_manager.py:882-897` | 两步操作存在真实部分完成状态 | 0.96 |
| `task_manager` | 压缩只能操作当前用户与 legacy | `task_manager.py:1242-1270` | 文件域与作者所有权不可越界 | 0.97 |
| `task_manager` | 热层注入必须过滤 superseded 条目 | `task_manager.py:361-389` | 过期结论不应进入当前上下文 | 0.95 |
| `task_manager` | 压缩前必须保留原始文件归档 | `task_manager.py:1348-1390` | 压缩是有损操作，需要可恢复证据 | 0.94 |
| `friction` | 少于 4 个用户轮次时分数强制为 0 | `codewiki/mcp/tools/friction.py:14`、`:156-160` | 短会话摩擦信号不具区分度 | 0.96 |
| `friction` | 规模奖励上限 10，不能单独达到阈值 20 | `codewiki/mcp/tools/friction.py:18-20`、`:62-67` | 长但顺利的会话不应被误判为高摩擦 | 0.95 |
| `skill_match` | 技能提示只能建议，不得自动编译或安装 | `codewiki/src/skill_match.py:237-293` | 模型提示词不能替代显式副作用授权 | 0.93 |

[candidate] 若要求后台 Mode B 在进程退出后继续运行，需要外部任务队列与持久 worker；当前实现明确是 daemon 线程，不能承诺跨进程存活。置信度 0.45。

## Key Data Flows and Interface Contracts

### 采集到蒸馏归档

```mermaid
sequenceDiagram
    participant H as IDE或调用方
    participant C as capture
    participant R as raw
    participant D as distill
    participant N as notes
    participant A as conversations
    H->>C: 提交turns与source_session_id
    C->>C: 剥离系统注入、脱敏、L0过滤
    C->>C: 计算friction
    C->>R: 哈希去重并写pending
    C-->>H: captured或superseded
    H->>D: prepare或直接蒸馏
    D->>R: 读取pending
    D->>D: 解析、优先级、去重、冲突裁决
    D->>N: 写draft经验笔记
    alt 解析失败
        D->>R: 记录parse_error并保持pending
    else 存在未裁决冲突
        D->>R: 保持pending等待再次submit
    else drop_raw
        D->>R: 删除
    else 有produced记录或keep_raw
        D->>A: 归档并重写source_ref
    else notes为空且未要求保留
        D->>R: 删除噪声暂存
    end
    D-->>H: notes、memories_written、raw处置结果
```

这里的 `produced` 是处理结果记录列表，不只是“新写入笔记数”；低优先级丢弃、重复抑制和跳过也会形成记录。因此只要产生过处理记录，raw 就可能进入归档，而不一定生成了新笔记。

### 蒸馏输入与输出契约

LLM 输出需可解析为笔记数组或约定对象；单条提取对象必须能明确对应唯一 `conversation_id`。每条笔记至少需要非空 title 与 content。允许的 `dedup_action` 为：

- `store`：确认为新知识，跳过去重并强制创建。
- `skip`：已有笔记更好，丢弃当前候选。
- `update`：同一事实的新版本，替换目标正文。
- `merge`：互补内容，作为新章节追加到目标。

未知 note_type 安全降级为 `general`；优先级小于 70 的候选被丢弃；70–89 映射 medium，90 及以上映射 high（`codewiki/mcp/tools/distill_conversation.py:1137-1150`、`:1257-1260`）。

### 去重阈值与两阶段策略

- 强重复标题 Jaccard 阈值：0.6。
- 弱标题冲突下界：0.35。
- 子集标题在 `[0.6, 0.8)` 属于歧义带；达到 0.8 视为近义重复。
- BM25 冲突提示阈值：2.5，召回候选 top-K 为 3。

Mode A/B 没有交互裁决者，弱冲突采用 `auto_suppress` 并报告候选；Mode C 默认 hold，不写入候选笔记，直到调用方提交明确动作。

### 任务记忆写入与分层读取

- 写入路径：身份解析 → 任务校验 → 近重复检查 → supersede dry-run → 分配稳定 ID → 追加 → 标记旧条目。
- 热层：当前用户完整摘要与最近 N 条 live 条目，默认 N=20；legacy 条目按时间合并。
- 温层：其他用户摘要与最近 2 条；每作者超过 2048 字符后退化为最多 60 字符提示行。
- 检索路径：默认当前用户 live + legacy + archive，不把 superseded 条目计入评分。

### 摩擦评分

纠正关键词每轮最多计一次；打断按标记计；重复只统计相邻归一化后相同的用户轮，并且一段连续重复只计一次。用户轮数达到 8 加 5 分，总轮数达到 20 再加 5 分。最终 verdict 只用于排优先级与提示，不能作为副作用授权。

## Boundaries and Exceptions

1. **raw 不是完整回放**：capture 已丢弃 thinking、系统注入和大量工具成功输出。
2. **draft 不等于知识生效**：蒸馏产物需要 `confirm_note` 才能进入已确认语料。
3. **任务记忆与经验笔记不互换**：任务进度写入不生成共享经验；蒸馏不会补齐任务进度。
4. **压缩有损但可审计**：原件先归档，摘要由调用方提供；模型生成质量不是本模块保证。
5. **删除是 best-effort**：`drop_raw` 的 unlink 遇到 OSError 会被吞掉，返回 `deleted_raw=false`，调用方不能口头宣称已删除。
6. **索引重建 best-effort**：重建失败不撤销已写笔记；查询可能暂时依赖后续重建。
7. **后台任务非持久队列**：Mode B 的守护线程随进程结束而终止。
8. **异步问答不是同步答案**：SessionStart 的 transcript 恢复逻辑只把成功工具结果视为绑定证据，异步发布问题本身不算用户选择。
9. **任务 ID 不随标题变化**：任务创建时由原始标题确定 ID，重名被拒绝，没有 rename 语义。
10. **共享笔记与用户分片不同**：其他用户任务记忆只以受控温层展示，完整检索需要显式 opt-in。

## Cross-References

- [KnowledgeStore](KnowledgeStore.md)：raw 去重、绑定消费、稳定条目 ID 与 BM25 检索的底层实现。
- [SkillCreator](SkillCreator.md)：从已确认经验中选择材料，任务记忆不进入技能编译候选。
- [IDEHooks](IDEHooks.md)：SessionStart 注入任务关联与待处理 raw 提示，SessionEnd 触发采集。
- [对话蒸馏管线与 raw 暂存区](../scenarios/对话蒸馏管线与raw暂存区.md)：模式与归档策略的场景说明。
- [任务记忆系统设计方法](../scenarios/任务记忆系统设计方法.md)：历史设计；蒸馏写任务记忆的旧描述已过时。
- [技能提取与注入资产治理](../scenarios/技能提取与注入资产治理.md)：经验笔记到技能的两区治理。
