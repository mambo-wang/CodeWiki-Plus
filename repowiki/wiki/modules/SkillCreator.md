---
metadata:
  code_fingerprint: sha256:dd0ef33d1fdd60695014ad7f9dcd0761d95ede69bc67e417432e803fc802f38b
  resource: codewiki/mcp/tools/skill_creator.py
type: Module
title: SkillCreator
description: 将已确认的场景与经验笔记单向编译为草稿区技能，并通过独立 install 与 retire 管理效果区副本、溯源与容量边界。
tags: [skill, compilation, provenance, draft, install, governance]
generated: {by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z}
status: stable
stale_after: 2027-02-28
sources:
  - repo://codewiki/mcp/tools/skill_creator.py
  - repo://codewiki/src/skill_match.py
  - repo://codewiki/src/frontmatter.py
  - repo://codewiki/src/store.py
  - repo://codewiki/src/config.py
aliases: ["SkillCreator"]
---
# SkillCreator

## Architecture Overview

SkillCreator 是“知识到可执行指令”的单向编译器，不是通用 Agent，也不会自行调用模型。宿主 Agent 先通过 prepare 获取候选材料与写作约束，阅读后通过 submit 提交结构化技能报告；工具负责严格校验、草稿落盘、双向溯源与容量治理。

最重要的架构边界是 **draft zone 与 effect zone 分离**：

- draft zone 为 `repowiki/skills/<name>/SKILL.md`，保存完整管理元数据、来源与修订历史。
- effect zone 为仓库根 `.codebuddy/skills/<name>/SKILL.md`，只保存宿主需要的 name、description 与正文。
- submit 只产生 draft；install 才把内容复制到 effect zone；retire 先移除效果副本，再把草稿标记为 deprecated。

```mermaid
flowchart LR
    A[已确认场景] --> C[prepare候选]
    B[stable或confirmed经验笔记] --> C
    C --> D[宿主Agent阅读]
    D --> E[submit结构化报告]
    E --> F[逐条与批量校验]
    F --> G[(draft区SKILL.md)]
    G --> H[metadata.source_refs]
    F --> I[素材metadata.compiled_into]
    G --> J[install]
    J --> K[(effect区SKILL.md)]
    J --> L[installed_at与hash]
    K --> M[IDE下次扫描发现]
    G --> N[retire]
    N --> K
    N --> O[status deprecated]
    G --> P[skill_match提示]
    P --> Q[UserPromptSubmit]
```

模块还包含一个只读匹配器 `skill_match.py`。它把用户 prompt 与尚未安装的 draft 技能做 token containment 匹配，只返回名称、描述、路径与分数，不返回技能正文。匹配结果只是 `additionalContext` 软提示，不会自动编译、安装或执行技能。

## Component Responsibilities

### `codewiki/mcp/tools/skill_creator.py::handle_skill_creator`

统一入口，支持四种 mode：

| mode | 副作用 | 主要结果 |
| --- | --- | --- |
| `prepare` | 无 | 候选材料、已有技能索引、容量、冲突预检、写作系统提示 |
| `submit` | 写 draft 与来源背链 | 创建或更新草稿，重建索引 |
| `install` | 写 effect 与 draft 安装元数据 | 效果副本生效，draft 状态变 stable |
| `retire` | 删 effect，更新 draft 状态 | 撤销技能但保留审计正文 |

prepare 默认最多取 60 条候选，读取上限可配置为 1–200；候选类型可限定为 scenarios、notes、issues。材料按 mtime 从新到旧排序，已经被任何技能 `source_refs` 吸收的路径会被排除。返回的 `available` 是截断前总数，`truncated` 明确提示是否还有未展示材料（`codewiki/mcp/tools/skill_creator.py:264-310`）。

### `codewiki/mcp/tools/skill_creator.py::_candidate_notes`

只接受 `status` 为 `stable` 或 `confirmed`、`type` 为 `procedure`、`pitfall`、`lesson`、`decision` 的笔记（`codewiki/mcp/tools/skill_creator.py:313-335`）。每个候选附带 `worth_compiling`、预览与 token 估算；评分异常只降级提示，不阻止候选出现。

任务记忆不在候选扫描路径中：notes 扫描 `repowiki/notes/`，scenarios 扫描场景目录，issues 只汇总每个技能的未结问题。因此任务进度不会因为“已确认”而被自动编译成通用技能。

### `codewiki/mcp/tools/skill_creator.py::_validate_entry`

submit 的严格条目校验器。校验项包括：

- `slugify(name) == name`，目录名必须与 slug 完全一致。
- action 只能是 `created` 或 `updated`。
- description 至少 10 字符，正文非空且 UTF-8 编码不超过 8192 字节。
- `source_refs` 必须是非空列表，路径必须存在于 output_dir 内。
- 在归一化之前拒绝 `../`、`/../` 与绝对路径，防止前缀清理把越界路径“修成”合法路径。
- description 与正文不得包含绝对路径或 `sk-...` 形态 secret。
- created 要求目标不存在；updated 要求目标已存在。

任一条目失败都不会进入写入阶段。批量提交还拒绝重名、同一批创建多个技能，以及橙色/红色容量下继续创建。

### `codewiki/mcp/tools/skill_creator.py::_create_skill_file` 与 `_update_skill_file`

创建时写入 `type: Skill`、`status: draft`、来源引用与初始 revision。更新时合并来源集合、追加 revision、刷新 stale 日期；非 deprecated 技能回到 draft，因为效果区副本此时已过时。已经 deprecated 的技能不会被 submit 复活，只能 retire 后重新创建。

### `codewiki/mcp/tools/skill_creator.py::_write_backlinks`

把技能相对路径追加到每份来源材料的 `metadata.compiled_into`。这与技能自身的 `metadata.source_refs` 构成双向溯源：既能从技能找到素材，也能从素材找到由它编译出的技能。

### `codewiki/mcp/tools/skill_creator.py::_mode_install`

把 draft 的正文复制到 effect zone，并剥离来源、修订等管理元数据。随后在 draft 上写入：

- `installed_at`
- `installed_to=.codebuddy/skills/<name>/`
- `installed_hash=sha256(name + "\x00" + description + "\x00" + body.strip())`
- `status=stable`

重复安装同一内容是幂等的。deprecated 草稿拒绝安装；效果文件写入与 draft 元数据更新是两个文件操作，不是跨文件事务。

### `codewiki/mcp/tools/skill_creator.py::_mode_retire`

要求提供 reason。先删除 effect 副本；删除失败则返回错误，不把 draft 标记为 retired。成功后把 draft 标记为 `deprecated`、追加 retirement revision、移除 `installed_*` 元数据，并保留完整正文供审计。

### `codewiki/src/skill_match.py::match_draft_skills`

仅扫描 `status=draft` 的技能。ASCII 词串与 CJK 字符 bigram 组成 token 集合；prompt 少于 8 个 token 时不匹配。分数为交集数除以较小集合大小，阈值 0.5，因此是 containment 而非对称 Jaccard，短描述也能命中较长 prompt。

### `codewiki/src/skill_match.py::score_skill_material` 与 `build_skill_hint`

材料评分以命令密度而非章节骨架作为过程性信号。命令命中阈值默认为 3；场景至少需要两条 `notes/` 来源；procedure 笔记自动视为过程性材料。`build_skill_hint` 只生成提示对象，不调用 SkillCreator，也不触发任何写入。

## Component Constraint Index

| 组件 | 业务约束 | 代码证据 | 理由 | 置信度 |
| --- | --- | --- | --- | --- |
| `handle_skill_creator` | submit 只写 draft，install 是独立显式动作 | `skill_creator.py:1113-1117` | 知识编译不能直接改变宿主行为 | 0.99 |
| `handle_skill_creator` | prepare 必须零副作用 | `skill_creator.py:887-951` | 候选探索与冲突预检不应修改知识资产 | 0.99 |
| `_validate_entry` | 来源路径必须在归一化前拒绝穿越 | `skill_creator.py:505-520` | 防止 `../../` 被前缀清理绕过 | 0.98 |
| `_validate_entry` | source_refs 必须真实存在 | `skill_creator.py:521-528` | 防止虚构溯源与空壳技能 | 0.98 |
| `handle_skill_creator` | 所有条目通过校验后才允许写入 | `skill_creator.py:984-1062` | 避免批量操作部分成功 | 0.98 |
| `handle_skill_creator` | 单批最多创建一个技能 | `skill_creator.py:1010-1022` | 抑制技能碎片化，默认优先更新 | 0.97 |
| `handle_skill_creator` | 橙色容量禁止创建，红色要求先合并或退役 | `skill_creator.py:1023-1047` | 控制宿主上下文与选择成本 | 0.97 |
| `_candidate_notes` | 仅 stable/confirmed 的四种经验类型可成为候选 | `skill_creator.py:327-335` | draft 或未确认材料不能进入编译 | 0.97 |
| `_mode_install` | effect 文件不得携带管理 frontmatter | `skill_creator.py:716-727` | 宿主会把整份文件读入上下文，管理字节浪费 token | 0.96 |
| `_mode_install` | 安装哈希必须覆盖 name、description 与正文 | `skill_creator.py:675-683` | 仅哈希整文件会因管理字段变化而永远不一致 | 0.96 |
| `_update_skill_file` | 更新非 deprecated 技能必须回到 draft | `skill_creator.py:648-650` | effect 副本已过时，需要重新提供提示与安装 | 0.96 |
| `_update_skill_file` | deprecated 技能不得被 submit 复活 | `skill_creator.py:648-650` | 退役是显式撤销，不能被普通更新绕过 | 0.95 |
| `_mode_retire` | 效果副本删除失败不得标记退役 | `skill_creator.py:822-840` | 否则宿主仍会暴露已标为退役的技能 | 0.95 |
| `_mode_retire` | 退役必须保留 draft 正文与原因 | `skill_creator.py:785-820` | 支持审计与人工恢复判断 | 0.94 |
| `_validate_entry` | 正文上限为 8 KiB，summary 上限 300 字符 | `skill_creator.py:67-75`、`:491-496` | 控制技能注入成本 | 0.93 |
| `skill_match` | 只有 draft 状态技能可被 prompt 匹配 | `codewiki/src/skill_match.py:130-185` | 已安装技能由宿主自己发现，避免重复注入 | 0.95 |
| `skill_match` | prompt 至少 8 token 且 containment 达 0.5 | `skill_match.py:38-51`、`:163-188` | 减少短 prompt 与稀疏 bigram 的误匹配 | 0.92 |
| `build_skill_hint` | 提示不得自动编译或安装 | `skill_match.py:237-293` | 软提示不能扩张为副作用授权 | 0.94 |

[candidate] 若未来要求 install 的两文件写入具备事务性，需要引入暂存目录、原子目录切换或回滚日志；当前源码没有跨文件回滚。置信度 0.4。

## Key Data Flows and Interface Contracts

### prepare 到 submit

```mermaid
sequenceDiagram
    participant A as 宿主Agent
    participant S as skill_creator
    participant K as 知识资产
    participant D as draft区
    A->>S: mode=prepare
    S->>K: 扫描未吸收场景与已确认笔记
    S->>D: 读取现有技能索引
    S-->>A: candidates、capacity、system_prompt
    A->>K: 阅读候选材料
    A->>S: mode=submit report.skills[]
    S->>S: 逐条校验与批量容量校验
    alt 存在校验错误
        S-->>A: errors且nothing written
    else 空报告
        S-->>A: no_action
    else 校验通过
        S->>D: 创建或更新SKILL.md
        S->>K: 写compiled_into背链
        S->>K: 尽力重建索引
        S-->>A: completed与processed
    end
```

submit 的 report 契约为：

```json
{
  "skills": [
    {
      "name": "example-skill",
      "action": "created",
      "description": "当需要执行某过程时使用的触发条件与动作",
      "body": "技能正文",
      "source_refs": ["notes/example.md"],
      "summary": "可选摘要",
      "revision_note": "可选修订原因"
    }
  ]
}
```

空 `skills` 是合法轮次，返回 `no_action`，表示材料不值得编译，而不是调用失败。JSON 字符串形式的 report 会先被解析；结构错误直接返回错误。

### 状态机

```mermaid
stateDiagram-v2
    [*] --> Draft: created
    Draft --> Draft: updated
    Draft --> Stable: install
    Stable --> Draft: updated
    Draft --> Deprecated: retire
    Stable --> Deprecated: retire
    Deprecated --> Deprecated: updated保持deprecated
```

状态变化有两个重要非对称性：

1. install 后再次 update 会回到 draft，提示宿主“效果区副本已过时”。
2. deprecated 是终态；update 不会复活它，必须重新创建。

### 安装与漂移检测

effect 内容只由 draft 的 name、description 与正文决定。`installed_hash` 对这些字段做规范化哈希，管理 frontmatter 不参与。这样来源、修订或安装时间变化不会误报正文漂移；正文或触发描述变化则会产生不同哈希。

返回值中的 `hash` 是规范化内容哈希，`digest` 是 effect 文件完整文本的前 12 位 SHA-256。两者用途不同，不应互相替代。

### 匹配与注入

UserPromptSubmit 读取 draft 区，对 prompt 和每个 draft 的 name、description 做 token 匹配。返回最高分候选，但不返回 body。这样提示只告诉 Agent “存在一个可能适用的草稿技能”，由 Agent 读取文件并决定是否使用；安装仍走显式流程。

## Boundaries and Exceptions

1. **无内嵌模型调用**：SkillCreator 不直接请求 LLM，技能正文由宿主 Agent 提供。
2. **单向编译**：技能更新不反向修改来源笔记；只添加 `compiled_into` 背链。
3. **任务记忆不参与**：候选来自场景与已确认经验笔记，不扫描任务记忆文件。
4. **submit 不是 install**：草稿进入可检索元数据层，但不会自动成为宿主效果。
5. **install 非事务**：effect 写入成功后 draft 元数据更新仍可能失败。
6. **retire 顺序固定**：先删 effect，再标记 draft；中途失败可能留下 stable/draft 与缺失 effect 的不一致。
7. **索引 best-effort**：索引重建失败不撤销技能写入，lint 或查询可能延迟看到新草稿。
8. **匹配不是语义检索**：token containment 不理解同义改写，分数只用于提示。
9. **评分不是过滤器**：`worth_compiling` 为 false 的已确认笔记仍出现在候选中，由 Agent 判断。
10. **容量按 live 技能计数**：创建受 9 条橙色线与 12 条红色线约束，更新与退役用于先释放空间。
11. **敏感扫描有限**：实现拒绝绝对路径与特定 secret 形态，不构成完整 DLP 保证。

## Cross-References

- [ConversationMemory](ConversationMemory.md)：生成 draft 经验笔记，但任务记忆不进入技能编译。
- [KnowledgeStore](KnowledgeStore.md)：提供 frontmatter、原子写入、锁与页面布局。
- [IDEHooks](IDEHooks.md)：UserPromptSubmit 消费 draft 技能匹配提示。
- [技能提取与注入资产治理](../scenarios/技能提取与注入资产治理.md)：两区模型与提示策略背景。
- [对话蒸馏管线与 raw 暂存区](../scenarios/对话蒸馏管线与raw暂存区.md)：已确认经验笔记的上游来源。
