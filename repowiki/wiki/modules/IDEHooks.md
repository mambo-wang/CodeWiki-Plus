---
metadata:
  code_fingerprint: sha256:dd0ef33d1fdd60695014ad7f9dcd0761d95ede69bc67e417432e803fc802f38b
  resource: codewiki/mcp/_ide_hook.py
type: Module
title: IDEHooks
description: 在 IDE 生命周期边界提供同步任务关联注入、只读技能提示与脱离式会话采集，并以 fail-open 和有限读取保护宿主。
tags: [ide, hooks, session-start, session-end, capture, fail-open, skill-hint]
generated: {by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z}
status: stable
stale_after: 2027-02-28
sources:
  - repo://codewiki/mcp/_ide_hook.py
  - repo://codewiki/hooks/task_session_start.py
  - repo://codewiki/hooks/capture_session_end.py
  - repo://codewiki/src/tool_digest.py
  - repo://codewiki/src/skill_match.py
  - repo://codewiki/mcp/tools/capture_conversation.py
  - repo://codewiki/mcp/tools/task_manager.py
  - repo://.trae/hooks/task_session_start.py
  - repo://.trae/hooks/capture_session_end.py
aliases: ["IDEHooks"]
---
# IDEHooks

## Architecture Overview

IDEHooks 是 IDE 与 CodeWiki 记忆管线之间的进程边界。它不把 IDE 退出或用户提交提示词变成阻塞调用，而是按事件类型选择同步注入或脱离式采集：

- **SessionStart**：同步、stdlib-only，读取任务与知识概况，把任务关联、待蒸馏积压、Team Doctrine 等指引写入 `hookSpecificOutput.additionalContext`。
- **UserPromptSubmit**：同步只读，匹配尚未安装的 draft 技能并注入软提示，同时提醒存在活动任务时进行主动沉淀。
- **SessionEnd**：轻量 wrapper 解析 stdin、创建临时事件文件，启动 detached 子进程；子进程读取 transcript，归一化为 turns，再调用 capture 工具写入 raw。

```mermaid
flowchart LR
    A[IDE事件] --> B{事件类型}
    B -->|SessionStart| C[task_session_start]
    C --> D[任务与绑定恢复]
    C --> E[积压与friction提示]
    C --> F[doctrine与知识概览]
    D --> G[additionalContext]
    E --> G
    F --> G
    B -->|UserPromptSubmit| H[_ide_hook]
    H --> I[draft技能匹配]
    I --> J[additionalContext]
    B -->|SessionEnd| K[capture_session_end]
    K --> L[临时事件JSON]
    L --> M[detached子进程]
    M --> N[transcript归一化]
    N --> O[handle_capture_conversation]
    O --> P[(repowiki raw)]
    M --> Q[清理临时文件]
```

wrapper 返回的 “capture started” 只表示子进程已启动，不表示 raw 已落盘。真正证据是 `repowiki/raw/` 中的文件；诊断信息写 stderr 与 `.meta/hook_capture.log`，因为 detached 子进程的 stdout/stderr 通常被重定向到 `DEVNULL`。

## Component Responsibilities

### `codewiki/hooks/task_session_start.py::main`

同步 SessionStart 入口，不导入 `codewiki` 包，只使用标准库。输出固定为：

```json
{
  "continue": true,
  "hookSpecificOutput": {
    "hookEventName": "SessionStart",
    "additionalContext": "..."
  }
}
```

`additionalContext` 才会进入 Agent 上下文；`systemMessage` 面向用户，不能替代 Agent 指引。主函数始终返回 0，读取失败通过降级文本体现，不阻断会话开始。

### `codewiki/hooks/task_session_start.py::_load_active_tasks`

优先读取 `repowiki/tasks/.index.json` 中 `status=active` 的任务；索引缺失或损坏时扫描 `tasks/*/task.md` 的 frontmatter。任务按最近活动时间倒序排列。全部失败时返回空列表，后续流程仍可提供新建与跳过选项。

### `codewiki/hooks/task_session_start.py::_load_session_task`

恢复当前会话已有的任务决策，优先级为 live/consumed 绑定、当前事件 transcript、raw 历史索引。session ID 含路径分隔符、`.` 或 `..` 时直接拒绝作为文件名使用。

transcript 恢复只承认成功的工具结果：

- 任务选择工具的同步回答可形成决策。
- 异步工具仅发布问题不算回答。
- 首个“跳过”是终态。
- 绑定失败不是终态，后续重试可以成功。
- 只有 `set_session_task` 成功且任务 ID 有效时才返回绑定。

transcript 读取有上限：单文件 8 MiB、单消息 1 MiB、最多 20,000 个 entry。超限按不可用处理，不拿截断内容猜任务。

### `codewiki/hooks/task_session_start.py::_build_message`

生成任务关联与知识飞轮指引，包含：

1. 已有绑定时直接拉取任务上下文；历史跳过时不重复弹框。
2. 未绑定时要求宿主使用原生结构化提问工具，而不是输出纯文本让用户回复。
3. 根据宿主差异约束选项数量与追问方式。
4. 统计 pending raw，并指令主 Agent 委托异步 worker 补蒸馏。
5. 注入最新高摩擦提示、Team Doctrine 与知识库概览。

宿主分档规则：

| 宿主识别 | 工具 | 选项策略 |
| --- | --- | --- |
| `.qoder` / `.trae` | `AskUserQuestion` | 单题最多 4 个 options；最近 3 个任务加跳过，有空位时加新建；其余任务写正文，由“其他”承接 |
| CodeBuddy 系 | `ask_followup_question` | 一框列全所有活动任务，加新建与跳过 |

Qoder 缺少新建名称时只能在正文追问，不能二次弹框；CodeBuddy 仅在用户选择“新建”但未给名称时允许第二次要名字。异步子代理不阻塞主 Agent 回答，pending raw 不设条数上限，失败也不在 hook 内重试。

### `codewiki/hooks/task_session_start.py::_count_pending_raws` 与 `_latest_friction_hint`

pending 统计优先读 `raw/.index.json`，索引缺失时轻量扫描 `conv-*.md` frontmatter；状态为 `distilled` 的条目不计数，索引中已消失的文件被忽略。

摩擦提示按 mtime 扫描最新 5 个 raw，找到最新 pending 采集；分数达到 20 时建议优先补蒸馏。最新 pending 会话平静则返回空提示，不让更旧的高摩擦会话持续打扰。

### `codewiki/hooks/task_session_start.py::_load_doctrine` 与 `_load_knowledge_overview`

doctrine 来自 `repowiki/wiki/doctrine.md`，上限 20,000 字节，注入前剥离 frontmatter。知识概览统计笔记数并只列最新 3 个文件名，同时提示 `by_file` 与主题检索入口。文件缺失、超限或读取失败都返回空字符串。

### `codewiki/hooks/capture_session_end.py::main`

这是复制到用户项目 `.codebuddy/hooks/` 的 wrapper 源副本，只注册 SessionEnd。它从 stdin 读取事件，按以下顺序解析仓库：

1. `CODEBUDDY_PROJECT_DIR`
2. `QODER_PROJECT_DIR`
3. `GEMINI_PROJECT_DIR`
4. `TRAE_PROJECT_DIR`
5. `CLAUDE_PROJECT_DIR`
6. 事件 `cwd`
7. wrapper 自身仓库位置

只有磁盘存在的候选目录才会被采用。包可导入性依次检查已安装 `codewiki`、当前源码 checkout、`CODEWIKI_HOME`；都不可用时返回可操作的 skipped 提示。

### `codewiki/hooks/capture_session_end.py::_read_event`

stdin 以 `utf-8-sig` 宽松解码，并继续剥离残留 BOM。空输入、非 JSON、非对象与空对象都返回明确 skipped 原因，不能伪装成 “capture started”。交互式 TTY 调用同样按无事件处理。

### `codewiki/hooks/capture_session_end.py` 的 detached 启动

将完整事件写入临时 JSON，再启动：

```text
python -m codewiki.mcp._ide_hook --enable --repo-path <repo> --conversation <tmp>
```

POSIX 使用 `start_new_session=True`，Windows 使用 `DETACHED_PROCESS`，stdout/stderr 均指向 `DEVNULL`。临时文件路径通过 `CODEWIKI_HOOK_EVENT_FILE` 交给子进程，由子进程清理；wrapper 先返回，不能自行删除。

### `codewiki/mcp/_ide_hook.py::_load_event` 与 `_load_transcript`

事件可来自 `--conversation` 文件或 stdin，均容忍 BOM。transcript 支持：

- 裸 turn 列表。
- 内联 event 对象。
- transcript 文件路径。
- JSONL。
- CodeBuddy `index.json` 与 `messages/<id>.json` 组合。

CodeBuddy 索引只包含元数据时，最多等待约 10 秒让消息文件落盘：初始 0.1 秒，指数退避至 1.6 秒，最多 8 次。扩展失败时不把元数据当作对话轮次返回。Windows 长路径使用 `\\?\` 前缀处理。

### `codewiki/mcp/_ide_hook.py::_handle_user_prompt`

UserPromptSubmit 的纯只读路径：提取 prompt，定位 draft 技能目录，调用 `match_draft_skills` 与 `build_skill_hint`；若仓库存在 active task，再注入 active-settle 提醒。输出只有 `hookSpecificOutput.additionalContext`，不采集、不编译、不安装、不写文件。

### `codewiki/mcp/_ide_hook.py::main`

总入口。必须先显式 `--enable` 或设置 `CODEWIKI_TEAM_MEMORY_HOOK=1`，否则诊断写 stderr 并返回 0。UserPromptSubmit 在 capture 逻辑之前分派；其他事件在没有可用 conversation/turns 时只记录诊断，不再把 SessionEnd、Stop、PreCompact 的空 envelope 写入 raw。

有可用 turns 时，CLI 参数覆盖事件同名字段，构造 `source_session_id` 后调用 `handle_capture_conversation`。缺少 repo path 返回 2；capture 异常被捕获并返回 0，避免让 IDE 退出流程失败。

### `.trae/hooks/` 副本

`.trae/hooks/task_session_start.py` 与 `.trae/hooks/capture_session_end.py` 分别和包内源文件逐字节一致。修改行为时应以包内源为维护点，并同步分发副本；两者不是独立实现。

## Component Constraint Index

| 组件 | 业务约束 | 代码证据 | 理由 | 置信度 |
| --- | --- | --- | --- | --- |
| `_ide_hook.main` | 未显式启用不得采集 | `codewiki/mcp/_ide_hook.py:648-658` | Hook 是 opt-in，不能静默读取用户会话 | 0.99 |
| `capture_session_end` | started 不等于 landed | `codewiki/hooks/capture_session_end.py:53-59` | detached 成功只证明进程启动 | 0.99 |
| `capture_session_end` | 无可用 stdin 必须返回 skipped | `capture_session_end.py:170-188` | 防止错误配置被成功文案掩盖 | 0.98 |
| `capture_session_end` | 临时事件文件由子进程清理 | `capture_session_end.py:190-234` | wrapper 先返回，提前删除会破坏子进程读取 | 0.98 |
| `_ide_hook.main` | capture 异常必须返回 0 | `codewiki/mcp/_ide_hook.py:738-743` | 不得因知识采集阻断 IDE | 0.98 |
| `_ide_hook.main` | 无 turns 的结束事件不得落 envelope | `codewiki/mcp/_ide_hook.py:680-709` | 空 envelope 会形成永远无法蒸馏的 raw 噪声 | 0.97 |
| `_handle_user_prompt` | UserPromptSubmit 只读且只返回提示 | `_ide_hook.py:563-611` | 提示事件不能扩张为写入或行为授权 | 0.98 |
| `task_session_start` | 主入口不得因读取失败而失败 | `codewiki/hooks/task_session_start.py:1330-1353` | SessionStart 是宿主关键路径 | 0.97 |
| `_load_session_task` | session ID 不得直接作为不安全文件名 | `task_session_start.py:788-794` | 防止路径穿越与特殊目录 | 0.97 |
| `_load_transcript_task` | 仅成功工具结果可证明绑定 | `task_session_start.py:677-785` | 发布问题或绑定失败都不是用户决策 | 0.96 |
| transcript 读取 | 超限内容不得用于猜测任务 | `task_session_start.py:200-204`、`:233-252` | 同步 hook 必须有界，截断证据不可靠 | 0.95 |
| `_build_message` | Qoder/Trae 选项硬上限为 4 | `task_session_start.py:850-865`、`:1167-1220` | 超出宿主 schema 会导致弹框调用失败 | 0.96 |
| `_build_message` | CodeBuddy 必须一框列全 | `task_session_start.py:1132-1165` | 多框是明确反对的交互行为 | 0.94 |
| `_build_message` | 补蒸馏必须异步且不设积压条数上限 | `task_session_start.py:1246-1305` | 避免主 Agent 阻塞与旧 raw 永久饥饿 | 0.94 |
| `_load_doctrine` | doctrine 超过 20 KiB 不注入 | `task_session_start.py:1010-1044` | 控制每次会话开始的固定上下文成本 | 0.93 |
| `_load_transcript` | CodeBuddy 消息扩展失败不得返回元数据轮次 | `codewiki/mcp/_ide_hook.py:200-294` | 索引元数据不是对话内容 | 0.94 |

[candidate] 若要求 detached capture 可靠送达，需要持久队列、确认文件与重试策略；当前契约只保证尽力采集，raw 文件才是落地证据。置信度 0.45。

## Key Data Flows and Interface Contracts

### SessionStart 任务恢复

```mermaid
sequenceDiagram
    participant I as IDE
    participant H as task_session_start
    participant T as tasks索引
    participant B as 绑定目录
    participant R as raw索引
    participant A as Agent
    I->>H: SessionStart事件JSON
    H->>T: 读取活动任务
    H->>B: 查找live或consumed绑定
    alt 无绑定记录
        H->>H: 有界读取当前transcript
        H->>R: 查找同会话raw归属
    end
    H-->>A: additionalContext任务关联指引
    A->>A: 使用宿主结构化工具选择任务
    A->>A: set_session_task后get_task_context
```

恢复来源决定下一步动作：`binding` 可直接拉取上下文；`transcript` 或 `history` 需要先重新 `set_session_task` 恢复绑定；`skipped` 不弹框、不拉任务上下文，除非用户明确要求关联。

### SessionEnd 脱离式采集

```mermaid
sequenceDiagram
    participant I as IDE
    participant W as capture wrapper
    participant C as _ide_hook子进程
    participant T as transcript
    participant M as capture_conversation
    participant R as repowiki
    I->>W: SessionEnd stdin JSON
    W->>W: BOM容错解析与仓库解析
    W->>W: 写临时事件文件
    W->>C: Popen detached
    W-->>I: continue=true, capture started
    C->>T: 读取并展开transcript
    C->>C: 提取turns与content blocks
    C->>M: handle_capture_conversation
    M->>R: 脱敏、评分、写pending raw
    C->>C: 清理临时事件文件
```

wrapper 的同步返回不包含最终 capture 状态。排查“没有采集”时应依次检查 wrapper 是否 skipped、子进程是否启动、transcript 是否可读、`.meta/hook_capture.log` 是否有错误，以及 raw 目录是否出现新文件。

### UserPromptSubmit 只读提示

事件字段 `prompt`、`user_prompt`、`message`、`text`、`input` 按顺序取第一个非空字符串。仓库路径优先 CLI，再取事件 `repo_path` 或 `cwd`。技能目录依次尝试 `repowiki/skills` 与 `skills`。

注入内容来自 draft 技能的 name 与 description，不包含正文。活动任务提醒与技能提示可以同时出现，用换行连接。任何匹配异常都只写 stderr 并返回 0。

### Hook 输出契约

- 正常无操作：stdout 可为空，诊断写 stderr。
- SessionStart：`continue=true` 加 `hookSpecificOutput.additionalContext`。
- UserPromptSubmit：`hookSpecificOutput.hookEventName=UserPromptSubmit` 加 `additionalContext`。
- wrapper：`continue=true` 加面向用户的 `systemMessage`。
- 非 JSON 的 stdout 文本可能污染注入通道，因此禁用与诊断消息必须走 stderr。

## Boundaries and Exceptions

1. **Fail-open 不是成功保证**：返回 0 只表示不阻断 IDE，知识写入仍可能失败。
2. **SessionStart 同步但有界**：任务、绑定、raw 与 doctrine 读取都必须限制成本；不可用时应降级。
3. **SessionEnd 异步且无声**：子进程标准输出被丢弃，诊断依赖日志与 raw 结果。
4. **wrapper 不蒸馏**：它只启动 capture；模型提取与确认是后续独立流程。
5. **transcript 形状会变化**：解析器对异常结构 fail-open，但可能只得到部分证据或完全不可用。
6. **空事件不是知识**：没有 turns 的 Stop/PreCompact/SessionEnd 不再产生 envelope raw。
7. **UserPromptSubmit 不写盘**：匹配与提醒都不能被当作安装或采集授权。
8. **绑定恢复不跨会话猜测**：只使用当前绑定、当前 transcript 与同 source session 的 raw 历史。
9. **代码与注入文案存在历史措辞债务**：`task_session_start.py:1110` 仍残留“先阻塞补蒸馏”，而同函数 `:1241-1242` 明确要求异步、不阻塞回答；运行代码不会自动执行蒸馏，应以异步 backlog 指引理解当前流程。
10. **副本需要同步**：包内与 `.trae` 文件当前一致，但未来改动必须同时维护。
11. **长路径与 BOM 是兼容措施，不是内容保证**：它们解决宿主编码与 Windows 路径问题，不修复错误或缺失的 transcript。
12. **friction 与 doctrine 都是提示**：前者改变优先级建议，后者提供做事方式，都不能替代显式用户授权。

## Cross-References

- [ConversationMemory](ConversationMemory.md)：SessionEnd 采集的上游落盘逻辑与后续蒸馏。
- [SkillCreator](SkillCreator.md)：UserPromptSubmit 所匹配的 draft 技能生成与管理。
- [KnowledgeStore](KnowledgeStore.md)：raw 去重、绑定凭证与原子写入的底层契约。
- [IDE Hook 采集链路方法](../scenarios/IDE-Hook采集链路方法.md)：宿主事件与 transcript 兼容背景；空 envelope 与多事件采集描述已过时。
- [任务记忆系统设计方法](../scenarios/任务记忆系统设计方法.md)：任务关联与补蒸馏的历史设计。
- [对话蒸馏管线与 raw 暂存区](../scenarios/对话蒸馏管线与raw暂存区.md)：hook 采集后的 Mode C 处理流程。
