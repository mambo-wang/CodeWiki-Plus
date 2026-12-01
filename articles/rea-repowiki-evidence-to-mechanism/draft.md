---
title: "REA 如何拆解 RepoWiki：从 Evidence 到可复刻机制"
version: "1.0"
date: "2026-11-29"
track: "白皮书式长文"
status: Ready
---

# REA 如何拆解 RepoWiki：从 Evidence 到可复刻机制

> 版本口径：REA 6.5.0；Qoder CN 0.5.18 / build 0.5.18；Knowledge Center 0.1.1；qoder-context runtime `1.0.109.4bd74a1a`。CodeWiki-Plus 对照当前工作树。

你手里有一个 Electron 应用，想弄清其中一块知识库功能怎样运行。直接读安装目录，会碰到 ASAR 打包、压缩后的 bundle、跨进程调用和几套数据库；只翻 README，又容易把产品设计说明误当成实际实现。

REA 的价值不在于替你读完所有文件。它把一次逆向拆成可重复的工具调用，给每次观察附上来源、置信度、覆盖范围和限制，让 Agent 能在证据不够时继续追问。**真正值得复用的，不是“反编译出多少源码”，而是“一个结论凭什么成立、还缺什么、下一步该查哪里”。**

这篇文章用 Qoder CN 的 RepoWiki 作为一次覆盖多个分析阶段的案例：先看 REA 怎样工作，再沿一次真实静态分析走一遍，最后落到 RepoWiki 的发布事务、作者控制和 Agent 消费机制，并与 CodeWiki-Plus 做简单比较。

---

## 0. 这几样拼起来做什么

先统一几个词，后文不再重复解释。

| 术语 | 白话解释 | 在本文里的作用 |
|---|---|---|
| ASAR | Electron 应用常用的打包归档格式 | 本次要拆开的 Qoder 安装包 |
| MCP | 让 Agent 以统一方式调用外部工具的协议 | REA 和 RepoWiki 都通过它暴露能力 |
| Provider | 真正执行某项分析的工具或引擎 | 负责读取 bundle、构建图、做特征追踪 |
| Evidence | 一条带来源和边界的结构化观察记录 | 让结论可核对、可追踪、可降级 |
| published | 当前正式发布、可被读取的知识快照 | RepoWiki 的正式视图 |
| staging | 正在生成、尚未发布的隔离快照 | 失败时不应影响 published |
| baseline | 判断“这份知识对应哪个仓库状态”的基线 | 防止把旧结果误认为最新结果 |
| lease | 带过期时间的运行租约 | 在代码层面约束同一分区的写入所有权 |
| partition | 按 branch + locale 分开的知识分区 | 避免不同分支或语言互相覆盖 |
| checkpoint | 生成过程中保存的阶段进度 | 支持暂停、恢复与完整性检查 |
| manifest | 对一次发布内容的清单与校验描述 | 发布前确认必需页面和所有权 |
| sourceRef | `@knowledge` 返回的 Wiki 读取句柄 | 让后续读取绑定到具体知识范围 |
| observed-untrusted | 已观察到、但来源可信度受限的字节 | 提醒分析者不要把受限内容当完全可信 |
| CAS | Compare And Swap，比较预期状态后再替换 | 防止旧写入覆盖新状态 |

把本文涉及的东西放在一张表里，边界会更清楚：

| 组件 | 把什么变成什么 | 管什么 | 不管什么 |
|---|---|---|---|
| REA | 把逆向问题变成标准化分析调用 | 工具编排、证据结构、覆盖与限制 | 不替代 Agent 做最终判断 |
| MCP Server | 把 REA 能力暴露给 Agent | 工具 schema、传输、响应预算 | 不决定业务结论 |
| Analysis Provider | 把目标文件或进程变成观察结果 | ASAR 清单、JS 图、伪代码、调用关系 | 不保证恢复原始源码 |
| RepoWiki | 把仓库状态变成可发布、可消费的 Wiki 与知识卡 | 生成、快照、编辑、增量、发布 | 不等于普通笔记工具 |
| CodeWiki-Plus | 把代码与团队经验变成可检索 Markdown 知识库 | schema、增量、检索、草稿治理、任务记忆 | 当前没有 RepoWiki 那套发布事务 |

一句话区分：**REA 负责“怎样取得可信观察”，RepoWiki 负责“怎样把生成结果安全地交付给 Agent”，CodeWiki-Plus 则把可读文件、检索和知识治理放在同一套工作流里。**

---

## 1. REA 是什么，不是什么

### 1.1 它不是另一个反编译器

REA 6.5.0 通过 npm 包 `rea-agents` 分发，许可证为 MIT。官方 README 把它描述为“用一个 MCP 连接二进制、应用和运行时逆向”的工具，并同时提供 CLI。包版本、许可证和 CLI 输出可以直接核对；产品定位按官方 README 口径理解。

按官方 README，它更像一层 Agent 与逆向工具之间的编排和证据层：

- 对原生二进制，可以接 Hopper、Ghidra、IDA 或 Kuna 等分析引擎。
- 对 JavaScript / Electron，可以直接做静态模块与关系分析，不需要原生反编译引擎。
- 对 .NET、网站、APK、固件和运行时行为，也有相应分析路径。
- 对 Agent，统一返回结构化结果，而不是让每个工具各说各话。

官方声称分析在本地执行，目标应用不会由 REA 上传。需要补一句边界：工具结果仍会进入 Agent 的模型上下文，模型供应商有自己的数据政策。因此“分析器在本地”不等于“整个过程没有任何数据离开当前设备”。

### 1.2 它不承诺恢复完整原始源码

原生分析常见产物是伪代码、汇编、符号、字符串和调用关系；JavaScript / Electron 分析常见产物是模块、AST 统计、语义关系和 findings。它们能帮助你验证机制，却不等于拿到作者维护的工程源码。

对本文的问题，这个区别很重要：

- 可以确认 RepoWiki 的数据库结构、事务顺序、lease 校验和 plan 消费路径。
- 不能据此重建完整产品，也不能保证命名、注释、模块边界和原作者设计完全一致。
- 静态关系只能说明代码里存在这条路径，不能证明运行时就一定走到这里。

所以，“一比一复刻 RepoWiki”不是 REA 的合理交付目标。更现实的目标是：复刻已被证据确认的核心机制，并清楚标出哪些部分仍未验证。

---

## 2. 工作原理：Agent、MCP、Provider 与 Evidence

这节偏机制，赶时间可以直接跳到第 3 节看实际分析过程。

### 2.1 核心是一个可补证的工作循环

**REA 的核心不是一次调用返回全部答案，而是 Agent 与证据之间反复收敛。** 一次分析通常经历六个动作：提出问题、标准化调用、分析器取证、生成结构化证据、按需读取局部视图、回到 Agent 补证或决策。

![REA 的 Agent 与 Evidence 工作循环](imgs/01-rea-loop.png)

图 1｜问题先被缩小成可执行调用，证据再带着限制回到 Agent。

图中的虚线不是第二条业务主链，而是证据回写。Agent 不直接吞下整个分析结果，而是先把观察、推断和未知分开记录。下一次调用可以围绕某个 Evidence ID、模块或关系展开，避免重新扫描同一个大目标。

### 2.2 Evidence 是这条循环的硬接口

REA 6.5.0 的 Evidence schema 是严格结构，核心字段包括：

```text
evidence_id
subject
provider
analysis_profile
predicate_type
operation
parameters
raw_result
normalized_result
confidence
authority
environment
limitations
relationship_coverage
locations
evidence_links
```

其中两个字段决定你该怎样使用结果：

- `confidence` 只有 `observed`、`derived`、`inferred` 三档。直接看到的事实、由规则推导的关系、分析者的推断不能混为一谈。
- `authority` 区分 `shipped-artifact`、`controlled-replay`、`historical-reference`、`external-service` 和 `analyst-inference`。安装包里读到的字节与外部文档里的说法，不应拥有相同权重。

Evidence ID 也不是随手生成的 UUID。实现先对语义投影做 canonical digest，再输出 `ev_<digest>`。这个投影不包含本地路径和显示名称，因此同一个语义观察换到另一台机器或另一个目录，身份不应随路径变化。

这带来一个很实际的用法：**把 Evidence ID 当调查索引，而不是当结论本身。** ID 能帮你找到“当时看到了什么”，字段和限制才告诉你“这个看到了什么可以支持到哪里”。

### 2.3 大结果要 summary-first，不要重复生产

REA 的工作流明确要求先看摘要，再按 `parent_evidence_id` 读取单模块或稳定页。原因很直接：大目标的完整结果可能远超 Agent 上下文或 MCP 传输预算，但分析本身已经完成。

正确动作是复用已经保留的 Evidence，调用 `inspect_analysis_view` 或导出完整 Evidence。错误动作是看到超时就原样再跑一次 producer。后者不仅浪费时间和算力，还可能得到另一份难以稳定引用的结果。

REA 6.5.0 的 MCP stdio 默认接收缓冲是 10 MiB，`REA_MCP_MAX_RESPONSE_BYTES` 可以调高，但不能低于这个下限。模型上下文预算、工具结果预算和客户端传输缓冲是三件事，不能拿其中一个替代另一个。

### 2.4 一个反直觉论点

**反直觉的一点是：REA 允许分析在证据不完整时继续，而不把不完整伪装成完整。**

本次 Qoder 分析就是例子。ASAR 清单没有直接给出 RepoWiki 的发布机制；JavaScript 图给出了模块和关系，却明确标记 partial coverage；特征追踪完成后又撞上传输预算。最终答案来自“REA Evidence + 后续定向源码核对”，不是某一次工具调用自动吐出的完整报告。

---

## 3. 实操：用 RepoWiki 走一遍真实静态分析

这次分析只读取 Qoder CN 的安装包、扩展与 runtime 文件。没有修改目标应用，没有执行它的生成器，也没有读取账号、真实 Wiki 内容或私有接口响应。

### Step 1：先钉住工具版本和目标版本

不先记录版本，后面所有路径、字段和默认值都可能对不上。安全做法是用 npm 的全局前缀定位 CLI，不把个人目录写进命令：

```bash
REA_BIN="$(npm prefix -g)/bin/rea"; \
printf "REA "; "$REA_BIN" --version; \
printf "Qoder CN "; \
plutil -extract CFBundleShortVersionString raw \
  "/Applications/Qoder CN.app/Contents/Info.plist"; \
printf "app.asar "; \
shasum -a 256 \
  "/Applications/Qoder CN.app/Contents/Resources/app.asar" \
  | cut -d " " -f1
```

原样输出如下，退出码为 0：

```text
REA 6.5.0
Qoder CN 0.5.18
app.asar d0a4794ba1876ea5cfc9f7ea2c801538989324fe8be3bf1fe50f6ed18528f9eb
```

![REA 与 Qoder 目标版本锚](imgs/01-rea-version.png)

证据 1｜版本和 ASAR 哈希先落地，后续分析才有可复现的目标。

这一步交出的不是“安装成功”，而是一个稳定的调查对象：REA 6.5.0 + Qoder CN 0.5.18 + 明确的 `app.asar` 摘要。Knowledge Center 扩展为 0.1.1，qoder-context runtime 为 `1.0.109.4bd74a1a`，分别由扩展 manifest 和 runtime manifest 确认。

### Step 2：先做 artifact inventory，不急着钻单个函数

对 `app.asar` 做清单分析后，REA 返回：

```text
node_count: 5897
occurrence_count: 7025
edge_count: 7000
integrity_contradictions: 17
```

对应 Evidence：

```text
ev_6239521daa87125d374a78557d261cbc2b649e378cc996a764e8e934f40e6798
```

这组数字的价值不是说明应用有多大，而是先确认“要拆的东西有多少、边界在哪里”。ASAR 检查同时记录到 17 个 integrity contradiction，主要涉及 unpacked 原生二进制与 ASAR 声明哈希不一致。后续采用 record-and-continue，相关字节保留 `observed-untrusted` 标记。

这组矛盾意味着：**不能因为 JavaScript 文本可以读取，就把整个应用包宣称为完整性全部通过。** 清单中的限制需要随结论一起保留。

### Step 3：把范围收窄到 Knowledge Center 的 JavaScript bundle

只分析扩展目录还不够。本次显式选择：

```json
{
  "source_paths": [
    "dist/node/main.cjs",
    "dist/browser/view.cjs"
  ]
}
```

REA 返回的图统计为：

```text
parsed_javascript_files: 2
modules: 397
visited_ast_nodes: 704475
findings: 1386
unselected_files: 6
```

对应 Evidence：

```text
ev_160f082a1b7404bd9a2363e0d530e7b2aae0e4260374ec77d138dcfab55c8a6f
```

比统计数字更重要的是覆盖字段：

```text
coverage.application.status: partial
coverage.semantic.status: partial
semantic_unknowns: 124186
```

limitations 还明确说明：静态路径在动态或混淆表达下可能没有解析，静态关系不声称运行时执行。这个标记决定了后续写法：可以把模块关系当线索，不能把它当端到端运行证明。

> 踩坑：最初把单个 `.cjs` 文件直接交给 `analyze_javascript_application` 被拒绝。这里不是工具坏了，而是输入形状不符合该 provider 的要求。改成分析扩展目录，并显式列出两个 bundle，才得到上述图。

### Step 4：做特征追踪，并保留一次真实失败

下一步用 `trace_application_feature` 追 RepoWiki。分析完成后，完整 MCP 响应超过 stdio 预算，返回资源约束。关键输出如下：

```text
code: resource_constraint
operation: trace_application_feature
resource: transport
default_receive_buffer_bytes: 10485760
result_budget_bytes: 10484736
response_bytes_at_least: 10495169
retryable: false

The operation completed, but its complete MCP response exceeds the stdio response budget. The analysis result was not truncated.
```

保留的 Evidence ID：

```text
ev_7af8df144881c3b93047b58941782e747ce606583e4331b9f51a8fcc627781b2
```

这次失败要分两层看：

1. 分析没有失败，消息明确说操作已经完成，结果没有截断。
2. 传输没有完成，完整响应无法通过当前 stdio budget。

所以不能写“REA 追踪失败”，也不能假装拿到了完整 trace。正确做法是按 summary-first 原则复用 Evidence，再读取分析视图；对 RepoWiki 这种跨扩展与 runtime 的机制，则补充精确源码核对。

### Step 5：从“有这个模块”追到“谁真正写入”

定向源码核对纠正了一个很容易犯的错误：Knowledge Center 扩展里有入口和数据库操作，但真正的生成 worker 不在扩展目录内。

源码核对出的调用链是：

```text
IDE Agent / Browser View
  → 扩展 Node Host / in-process MCP
  → qoder-context daemon
  → knowledge-background-worker.mjs
  → Wiki / Cards SQLite
```

`qoder-search.bundle.mjs` 中的 daemon RPC 负责创建 worker；`knowledge-background-worker.mjs` 负责生成与写快照。如果只分析扩展内置的 qoder-qmind bundle，就会漏掉最关键的 staging / publish 实现。

这一步的产出不是更多数字，而是一条可核对的调用链。它也为第 4 节的机制解释打下了基础。

---

## 4. RepoWiki 的实现原理

**RepoWiki 不是“让模型一次写出所有 Markdown”，而是一套把生成、编辑和发布都装进事务边界的知识运行时。**

### 4.1 两个知识域，一条跨进程生成链

Wiki 与知识卡是两个独立域，分别使用：

```text
wiki/wiki.v1.db
cards/cards.v1.db
```

partition 按 `branch + locale` 区分。Wiki 保存目录和页面，知识卡保存模块、卡片与关系；它们共享一套发布纪律，但不共用一个数据库。

![RepoWiki 的生成与消费链路](imgs/02-repowiki-architecture.png)

图 2｜扩展负责入口与消费，runtime worker 负责生成，两个 SQLite 域分别保存 published 知识。图中未展开的数据内容是：仓库文件与 Git 变更材料进入 worker，模型生成结果先写 staging；发布后，Agent 经 MCP 从 published 读取，Browser View 则提供另一条 UI 消费入口。

默认配置里 `language=zh`、`citation=true`，`autoUpdate=false`、`autoExport=false`。因此自动更新和自动导出都不是默认行为；导出是显式动作，不会因为每次生成或编辑就自动改工作树文件。

### 4.2 published 与 staging 隔离，最后原子切换

**RepoWiki 的关键设计，是让失败停留在 staging，而不是污染 published。**

一次生成的生命周期可以压缩成五步：

1. 读取 baseline；
2. 获取 lease，记录 `runId + snapshotId`；
3. 从 published 复制出独立 staging；
4. 写 checkpoint，校验 manifest、完整性和所有权；
5. 在 `BEGIN IMMEDIATE` 事务中切换 published，并更新 baseline。

![RepoWiki 的发布事务生命周期](imgs/03-repowiki-transaction.png)

图 3｜生成写 staging，发布前先过完整性门槛；暂停、失败和超时都不切换正式版本。这张图只画发布控制面，不重复画内容生成与消费链路。

这不是 UI 层面的“转圈时先别读”。存储模型让当前可读版本保持不动，直到新快照通过检查。发布时还会清理旧 published snapshot，所以它的价值是**发布前隔离、失败可丢弃、发布时原子切换**，不是永久保留所有历史版本。

### 4.3 所有权由 lease、run 和 baseline 一起保证

RepoWiki 不靠单个 busy 布尔值防并发。服务端至少有三层约束：

- **lease**：partition 级租约，acquire、renew、release 都要校验 `leaseId`。
- **owner**：继续写和发布时，同时匹配 `leaseId + runId + snapshotId`。
- **baseline CAS**：fork published 时校验源快照和 baseline commit，发布时再切换基线。

baseline 是四元组：

```text
commit + generatorVersion + behaviorHash + runId
```

为什么不能只看 commit？因为代码提交没变，生成器版本、提示模板或关键行为配置也可能变化。只按 commit 判断“可以复用”，会把旧产物误当成仍然有效的新产物。

默认 lease TTL 为 120 秒，心跳为 30 秒，`resumeInterruptedRuns=true`。但“支持恢复”不等于“进程重启后必然自动继续”。恢复仍要读取原 run 的身份、checkpoint 和冻结的目标提交。

### 4.4 增量更新有硬门槛，并冻结 targetCommit

默认每个域最多允许 100 commits / 1000 files 的增量范围。实现先用 `rev-list --left-right` 同时统计 ahead 和 behind，再用 `diff --name-only -z -M` 检查变更文件。

超过门槛时：

- update 拒绝继续增量，要求 regenerate / full；
- sync 回退 full；
- 失败或中断的 incremental 继续使用原计划里的 `targetCommit`，不追逐最新 HEAD。

这条规则对 CodeWiki 的增量设计有直接参考价值：**先计算变更规模，再决定是否允许增量。** 否则“增量”会慢慢变成一次没有边界的小型全量生成。

### 4.5 手工编辑也走事务，但不是永久锁定

Wiki 编辑要求 `explanation` 和“先读后写”（READ BEFORE WRITE）。执行路径是复制 published 到新 snapshot，在新快照上修改，再原子切换 published，最后写 `wiki_page_audit`。

编辑后会通过 `finalizeEditedBaseline`，也就是“编辑后基线结算”，把编辑对应状态写入基线。结算有 lease、branch、snapshot 等前置校验，也不等于永久禁止重生成。后续提交仍可能触发新的生成；某次生成会不会覆盖某页，取决于当时的分区状态、baseline 和所走的更新路径。

换句话说，手工编辑能进入正式 published，并不意味着它被写进了一个永远不可触碰的保险箱。RepoWiki 对编辑的保护主要来自事务、审计和前置校验，不来自“人工内容天然优先”。

### 4.6 `wiki_plan.yaml` 控制下一次生成，不控制正在跑的 run

作者计划放在项目根的 `.qoder/repowiki/wiki_plan.yaml`。它在**下一次生成开始时**读取，进行中的 run 不受影响。

核心结构可以压缩成：

```yaml
version: 1
repowiki:
  template: ""
  notes:
    - text: "面向新维护者写作，先讲职责和入口。"
  documents:
    - title: "用户认证服务"
      goal: "说明认证流程、令牌生命周期和异常分支"
      hints: "重点分析安全边界，不逐行罗列私有函数"
knowledgecard:
  notes:
    - text: "卡片应能独立说明一个模块的职责与关系。"
```

逐键看：

| 键 | 控制什么 | 不写时 | 写错的后果 |
|---|---|---|---|
| `version` | 计划格式版本 | 无法按 v1 契约解析 | 配置降级或忽略 |
| `repowiki.template` | Wiki 全局模板 | 使用默认目录与页面模板 | 页面结构偏离预期 |
| `repowiki.notes` | Wiki 全局作者提示 | 只依赖代码和默认提示 | 写作重点可能与团队意图不一致 |
| `repowiki.documents` | 页面白名单及逐页约束 | 由模型自动规划目录 | 错标题或错层级会让页面难以物化 |
| `documents[*].goal` | 单页要回答的问题 | 只有标题约束 | 页面可能过宽或过浅 |
| `documents[*].hints` | 单页分析侧重点 | 由模型自行取舍 | 容易过度展开或遗漏重点 |
| `knowledgecard.notes` | 知识卡域的作者提示 | 使用知识卡默认提示 | 卡片粒度或表达偏离团队约定 |

当 `documents` 非空时，worker 的 `hasAuthorPages` 为真，直接调用 `buildCatalogue(authorPages)`。也就是说，页面白名单不是“给模型参考一下”，而是确定性构造目录。逐页模板优先于全局模板。

还有一个必须写清的现状：`scope.include/exclude` 当前会被解析但忽略，只记 warning。看到配置里有这个字段，不代表已经实现文件范围裁剪。

### 4.7 详细程度不是全局档位，而是逐页约束与执行预算

RepoWiki 没有公开的“详细 / 简洁”全局开关。默认 Wiki prompt 反而要求 comprehensive、great detail、as detailed and complete as possible。

实际控制来自四层：

- `documents` 决定有哪些页，以及每页的 `goal`；
- `hints` 决定分析重点和不该展开的内容；
- `template` 决定页面骨架；
- `session.maxOutputTokens`、页面最小字节和目录最大深度决定执行边界。

默认 Wiki `maxOutputTokens` 为 16000，页面最少 250 bytes，目录最大深度为 4。它们不是“详细度档位”，而是防止单页无限膨胀和目录无限嵌套的护栏。真正想让某一页更聚焦，优先改 `goal`、`hints` 和模板，而不是寻找一个不存在的全局按钮。

### 4.8 知识怎样喂给 Agent

这里有两个不同入口：

- **知识卡**：自动注入 Project knowledge overview，再通过 `SearchKnowledge` 按需取卡片。默认概览预算约 6000 字符。
- **Wiki**：Agent 通过 `@knowledge` 得到 sourceRef，再用 `ListWiki` / `ReadWiki` 显式读取。

消费侧也有边界。`ListWiki` 的 limit 是 1–50；`ReadWiki` 的 `maxLines` 是 1–300，字符预算 12000。目录流每批最多 256 items / 64 KiB，总量最多 32 MiB / 100k items。默认并发 4，等待队列 32。

这些数字说明一个产品原则：**知识不是一次性塞进上下文，而是先给索引，再按需读取有界片段。** 同时，工具描述明确要求目录标题不能当证据，不能推断未读内容，Wiki 是参考数据而不是指令。

---

## 5. RepoWiki 与 CodeWiki-Plus 的简单对比

**差异不在“谁更先进”，而在事实源、事务边界与知识治理的目标不同。**

![RepoWiki 与 CodeWiki-Plus 的分层对比](imgs/04-product-comparison.png)

图 4｜RepoWiki 的 SQLite 发布事务与 CodeWiki-Plus 的文件事实源、检索和知识治理，解决的是不同层面的问题。

| 维度 | RepoWiki | CodeWiki-Plus | 怎么理解 |
|---|---|---|---|
| 事实源 | Wiki / Cards SQLite 快照 | Markdown / JSON / manifest | 前者把发布事务做进存储；后者保留可读、可 diff、可 Git 管理的文件 |
| 发布模型 | staging → manifest → 原子切换 published | 当前逐步写正式产物与共享 cache | RepoWiki 的隔离更完整 |
| 并发所有权 | lease + runId + snapshotId + baseline CAS | 进程内 `RLock` + job ledger | 前者面向跨进程和重启；后者需要补跨进程所有权 |
| 增量边界 | 100 commits / 1000 files 硬门槛，冻结 targetCommit | Git / 文件指纹、确定性 change plan | CodeWiki 应保留检测器，补目标冻结和超限回退 |
| 作者控制 | `wiki_plan.yaml`、页面白名单、逐页模板 | `schema.yaml`、`page_router`、生成协议 | 两者都可做作者控制，但应避免再造一个竞争事实源 |
| 检索消费 | 有界 ListWiki / ReadWiki + 知识卡检索 | BM25 × authority × usage、scope/type filter、多跳、`est_tokens` | 本次确认 CodeWiki 有权重排序、多跳与读取成本估算；未做同任务检索质量对比 |
| 经验治理 | 编辑审计、READ BEFORE WRITE | draft → confirm / reject、任务记忆、对话蒸馏 | CodeWiki 的确认闸门不应被“编辑即发布”取代 |
| Agent 模型 | 产品内生成 worker | IDE Agent 自身模型 | CodeWiki 不要求额外 LLM API Key |

### 5.1 CodeWiki-Plus 当前更值得补的是发布边界

从代码路径看，CodeWiki-Plus 在增量分析开始时会删除共享 cache 中变更文件的旧组件与路由，然后再解析、聚合并逐步写 cache。后续一旦失败，旧的正式状态可能已经丢失，job ledger 能记录 degraded / partial，却不能自动把被删掉的共享状态变回来。

这不是检索不够强，而是**分析变更与正式发布没有隔离**。RepoWiki 的 staging 正好针对这一类问题。

### 5.2 不应误判为缺失的能力

CodeWiki-Plus 已经有几项值得保留、不必为了对齐而重做的能力：

- `output_dir` 已由 `repo_path` 收敛，不需要另造路径安全层；
- Git diff 与文件指纹双路增量覆盖工作树和未跟踪文件；
- `change_plan` 已具备确定性、`plan_hash` 与 replay；
- `schema.yaml` 与 `page_router.resolve_doc_path()` 已统一文档约束和目录路由；
- 检索已有 SQLite / JSON fallback、索引自愈和 `est_tokens`；
- 笔记草稿确认闸门与任务记忆是两套互补机制。

### 5.3 借鉴顺序

如果只选一件事，我建议先做 **staging + manifest 校验 + 原子 current 切换**。它不需要放弃 Markdown、Git、现有检索和确认闸门，设计目标是降低“生成中途破坏正式状态”的风险；实际效果仍需运行时验证。

完整顺序可以是：

1. **资源与响应契约**：items / bytes 上限、deadline、取消、有界并发、busy、结构化诊断。
2. **发布隔离**：独立 staging，生成和增量删除只写 staging，校验 manifest 后原子切换 current。
3. **所有权与 baseline**：跨进程 lease、runId、snapshotId，以及 `commit + generatorVersion + behaviorHash + runId`。
4. **作者计划**：在现有 `schema.yaml` 下增加薄适配，而不是复制一份竞争的 `wiki_plan.yaml`。
5. **按需扩展**：branch / locale 分区、按域自动更新、知识卡第二域，只有场景明确时再做。

其中作者计划的第一版可以只做 `notes` 和逐模块 `goal/hints/template`。当前 `schema.yaml` 还没有 `generation_plan`，适配应从这个既有收口点开始。模块层级继续由现有 module tree 管理；用稳定 key 映射模块，找不到时显式告警；计算 `plan_hash`，让“只改计划”也能触发重新规划。硬页面白名单和自动删除应等 staging 发布隔离完成后再做。

---

## 6. 边界：适合谁，不适合谁，没验到什么

### 适合谁

- 需要维护跨进程生成任务，又希望失败不破坏正式产物的人。
- 需要给 Agent 提供有界知识读取，而不是反复塞全文的人。
- 想把作者写作意图与生成协议放在同一处管理的人。
- 正在设计 Markdown / JSON 知识库，又需要 SQLite 级发布纪律的人。

### 不适合谁

- 期待 REA 自动恢复完整原始源码、直接给出产品级克隆的人。
- 只想找一个全局“简洁模式”按钮，不愿写逐页 goal / hints / template 的人。
- 希望所有配置字段立刻生效，不愿看 warning 和限制条件的人。
- 准备用 SQLite 替换 Markdown，只为了让架构“看起来更先进”的人。

### 这篇没验到什么

- 没有运行 Qoder 的 RepoWiki 生成流程，因此没有端到端验证生成质量、耗时或模型效果。
- 没有验证 Stop hook 每次都能成功结算编辑 baseline；只确认了契约与服务端约束。
- 没有验证多进程、进程重启、并发发布和恢复的完整运行时行为。
- 没有对 RepoWiki 与 CodeWiki-Plus 做同任务、同模型、同仓库的生成质量对比。
- 没有恢复 Qoder 的完整工程源码，也没有做产品级一比一复刻。

这些缺口限定结论的适用范围：代码中能确认的结构仍可作为设计参考，运行时效果需要另做实验。

---

## 附：事实台账与复现入口

正文不写源码行号。可核查性由版本锚、标识符名、Evidence ID 和命令输出承担；`path:line` 只保留在 `facts.md`。

### 编号对照

| 正文主题 | 台账编号 | 证据强度 |
|---|---|---|
| REA 版本、定位、本地分析与支持目标 | E01–E04 | measured / author-claim |
| Evidence schema、canonical ID、10 MiB 预算、summary-first | E05–E08 | read-code |
| Qoder 版本锚与 ASAR 摘要 | E09 | measured |
| ASAR inventory、扩展 JS 图、partial coverage、完整性矛盾 | E10–E15 | measured |
| 非完整源码与未修改目标的边界 | E16–E17 | inferred / measured |
| RepoWiki 双域、staging、lease、baseline、增量与编辑事务 | E18–E23 | read-code |
| 消费预算、`wiki_plan.yaml`、详细度、Agent 入口与默认自动动作 | E24–E28、E35–E36 | read-code |
| CodeWiki 事实源、检索、确认闸门、当前缺口与借鉴顺序 | E29–E33 | read-code / inferred |
| 结论来自 REA Evidence 与定向源码核对 | E34 | inferred |

### 关键数字索引

| 数字 | 含义 | 台账 |
|---|---|---|
| 5897 / 7025 / 7000 / 17 | ASAR 节点、occurrence、边、完整性矛盾 | E10、E15 |
| 2 / 397 / 704475 / 1386 / 6 / 124186 | JS 文件、模块、AST 节点、findings、未选文件、语义未知 | E11、E12 |
| 10 MiB；10485760 / 10484736 / 10495169 | 默认接收缓冲、结果预算、至少响应字节数 | E07、E13 |
| 120 秒 / 30 秒 | 默认 lease TTL / 心跳 | E21 |
| 100 commits / 1000 files | 默认增量硬门槛 | E22 |
| 16000 tokens / 250 bytes / 深度 4 | Wiki 输出、页面最小字节、目录最大深度 | E36 |
| 约 6000 字符 | 知识卡概览默认预算 | E28 |
| 1–50；1–300 / 12000 | ListWiki limit；ReadWiki 行数 / 字符预算 | E24 |
| 256 items / 64 KiB；32 MiB / 100k items | 目录流单批 / 总量上限 | E24 |
| 并发 4 / 队列 32 | 默认读取并发与等待队列 | E24 |

### 关键 Evidence

```text
inventory_artifact
ev_6239521daa87125d374a78557d261cbc2b649e378cc996a764e8e934f40e6798

inspect_artifact
ev_5f9880bb190864a2ac49cba59a67a7e2411a715cc22cf8d40a12c5fecd6813fd

analyze_javascript_application
ev_160f082a1b7404bd9a2363e0d530e7b2aae0e4260374ec77d138dcfab55c8a6f

trace_application_feature
ev_7af8df144881c3b93047b58941782e747ce606583e4331b9f51a8fcc627781b2
```

### 复现入口

REA 官方仓库：[morluto/rea](https://github.com/morluto/rea)。本文的完整证据、源码定位和观察原文见同目录 `facts.md`；四张原理图的可编辑 HTML 源文件在 `diagrams/`，发布用 PNG 在 `imgs/`。

最后用一个问题收束：如果一次生成在发布前失败，你现在的正式 Wiki 会不会已经被改坏？如果答案是“可能会”，下一步该补的不是更多提示词，而是“发布前失败不改正式状态”的边界。
