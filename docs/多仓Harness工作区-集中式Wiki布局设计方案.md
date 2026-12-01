# 多仓 Harness 工作区：集中式 Wiki 布局设计方案

> 适用版本：CodeWiki-Plus v5.6.0+（setup intent 与 `centralized` / `colocated` 布局）
> 状态：按当前 setup、bootstrap 模板与 MCP registry 实现同步
> 关联文档：《多仓Harness工作区-管理模型与MCP工具》（下称《管理模型》）

## 1. 背景与动机

v5.5.0 确立了多仓 Harness 工作区模型：一个独立的 harness 主仓库承载产品级资产，业务代码仓以独立 git clone 挂在其子目录下。早期形态要求**每个业务仓各自维护自己的 `repowiki/`，与代码同仓演进**；当前实现同时支持这种 `colocated` 布局与集中式布局。

然而不同产品线对知识组织的诉求并不一致：

- 有些团队更看重**统一、可集中检索的知识库**，而非同仓演进——他们希望产品级与全部业务仓知识落在同一个可检索库里，一跳直达；
- 关联业务仓共享同一套领域词汇，**同名实体在各仓含义一致**，按仓切片反而把词汇表撕碎；
- 同仓演进带来的提交归属、上游同步成本，并非每个团队都愿意承担。

因此本方案引入**第二种布局模式——集中式（`centralized`）**：所有知识（产品级 + 各业务仓）统一落入 harness 的 `repowiki/`，业务仓目录内不再新建 `repowiki/`；已有仓内知识不自动删除或迁移。首次经 `codewiki-setup` 技能接入时先显式选择 `single` / `multi` 并持久化 setup intent；多仓布局由 setup 默认值或用户选择确定。直接首次调用 MCP `init_workspace` 时仍须显式传 `layout`，此后登记、建仓、分析、检索、写入全部按模式自动路由。

本方案**不改变**《管理模型》的三大结构性机制（git 隔离、提交纪律、分支松耦合），只改变知识产物的落点。

## 2. 两种布局模式总览

| 维度 | `colocated`（同仓布局） | `centralized`（集中式布局） |
|------|---------------------------|--------------------------|
| Wiki 落点 | 各业务仓自己的 `repowiki/` | 全部汇入 harness 的 `repowiki/` |
| 业务仓目录 | 可含自身 `repowiki/` | 只保留代码，不新建仓内 `repowiki/`；已有目录不自动删除 |
| 检索跳数 | 两跳（产品级 → 仓库级） | 一跳（整个 `repowiki/`，可按 `repo=` 过滤） |
| 提交归属 | wiki 随业务仓提交 | wiki 随 harness 仓提交 |
| 运行时数据 | 各仓 `repowiki/` 内 | 工作区根共享（见 §8） |
| 移除业务仓 | 取消登记，业务仓目录与自身知识均保留 | 取消登记并清理集中知识/分析引用，本地代码目录保留 |
| 新建工作区 | setup 可用 `--layout colocated` 显式选择 | `setup --mode multi` 的默认布局 |
| 存量无配置多仓 | setup/bootstrap 检测完整痕迹后补记并接管 | 不自动迁移为集中式 |

**选择机制**：`codewiki setup --mode multi` 面向新工作区默认 `centralized`；检测到完整 bootstrap/repowiki 痕迹但无布局配置的存量工作区时补记 `colocated`，不迁移。直接首次调用 MCP `init_workspace` 且不传 `layout` 时返回 `needs_layout_decision`，不写盘；经 setup 调用时布局已持久化，不触发该门禁。两种入口都拒绝原地切换已保存布局。

## 3. 集中模式的文件结构

```
CodeWiki-Plus-Harness/              ← harness 主仓库（独立 git）
├── repowiki/                        ← 唯一知识库，随 harness 仓提交
│   ├── .meta/
│   │   ├── workspace.json           ← setup intent + 知识布局（不含仓清单）
│   │   └── task_bindings/           ← 会话-任务绑定（现状，位置不变）
│   ├── schema.yaml                  ← 文档约定（结构同现状，见 §12.7）
│   ├── overview.md                  ← 工作区总览 + 跨服务拓扑（analyze_workspace 产出）
│   ├── wiki/
│   │   ├── index.md
│   │   ├── repo-map.md              ← 仓库导航页（一跳检索入口）
│   │   ├── modules/                 ← ★ 唯一按仓分区
│   │   │   ├── codewiki-plus/
│   │   │   ├── webapp/
│   │   │   └── .../
│   │   ├── sources/                 ← 共享池，frontmatter repo: 标来源
│   │   ├── entities/                ← 共享池，frontmatter repos: 标来源
│   │   ├── concepts/                ← 共享池
│   │   ├── comparisons/             ← 共享池
│   │   └── queries/                 ← 共享池
│   ├── notes/                       ← 共享笔记池，frontmatter repo: 可选
│   ├── tasks/                       ← 共享运行时（见 §8）
│   ├── raw/                         ← 共享运行时
│   └── conversations/               ← 共享运行时
├── AGENTS.md                        ← 工作区约定（集中模式变体，见 §7、§12.3）
├── bootstrap.ps1 / .sh              ← 登记表仍是唯一仓清单事实源（不变）
├── .gitignore
├── codewiki-plus/                   ← 业务仓 1（<workspace>/<repo>/，独立 clone）
├── webapp/                          ← 业务仓 2（独立 clone）
└── ...
```

**切线规则（一句话）**：

> 只有 `modules` 按仓分区；其余所有页型（`sources`/`entities`/`concepts`/`notes`/`comparisons`/`queries`）一律进共享池，用 frontmatter `repo:`/`repos:` 标注来源。

**为什么这样切**：`modules` 是唯一"锚定代码结构"的页型——一页对应一段仓内目录树，天然必须按仓隔离。其余页型都是"命名对象/经验知识"，在关联业务仓共享领域词汇的前提下（同名实体含义一致），它们属于产品线级共享层，按仓切片只会制造重复与割裂。

### 3.1 为什么 sources 也进共享池而非分区

`sources`（代码引用页）虽锚定文件路径，但其价值在"这份引用说明了什么"，而非路径本身。两个仓都有 `src/config.py` 的同名冲突，靠**来源标注 + 页名规范**（页名携带仓前缀或由 `repo:` 字段消歧）解决，不必上升为目录隔离。这与 entities 的处理完全一致，换来切线规则的极简。

### 3.2 平铺分区，不设 `repos/` 中间层

早期草案曾用 `repowiki/repos/<仓名>/wiki/modules/` 的"仓包"结构。当前方案采用 `repowiki/wiki/modules/<仓名>/` 的平铺分区，理由：

- 集中模式下真正需要按仓隔离的只有 `modules`，为单一页型单开一层 `repos/<仓名>/wiki/` 属于"wiki 里再套 wiki"，冗余；
- 平铺后整棵树只有一个 `wiki/`，共享层与隔离层同处一套命名空间，心智模型最简单；
- `wiki/modules/<仓名>/` 中仓名位于 `modules/` 之下，不会与 `wiki/` 根下的 `entities`、`notes` 等兄弟目录冲突。

代价：移除业务仓时不再有单一"仓包"可整体搬走，需删 `wiki/modules/<仓名>/` 一个分区目录 + 清理共享池中带 `repo: <仓名>` 的来源标（见 §6、§11）；本地 `<workspace>/<仓名>/` 代码目录始终保留。

## 4. 配置与持久化

**`repowiki/.meta/workspace.json`** 同时承载 setup intent 与知识布局。经 CLI setup 初始化的多仓工作区示例：

```json
{
  "wiki_layout": "centralized",
  "setup": {
    "version": 1,
    "mode": "multi",
    "ide": null,
    "lang": null,
    "capture": "on"
  }
}
```

直接调用 MCP `init_workspace` 初始化时只写布局记录，不替调用方决定 `single` / `multi` setup intent。

设计约束：

- **仓清单不进此文件**。`repos` 登记表继续以 `bootstrap.sh`/`bootstrap.ps1` 脚本内的表为唯一事实源（《管理模型》现状），本方案不动登记表结构、不动其正则锚点。
- **布局是工作区级单一选择**（见 §14 决策 Q2），没有逐仓覆盖字段；`setup.mode` 是工作区模式，与 `wiki_layout` 是不同维度。
- **落点选 `.meta/`**：该目录已是工作区级机器状态的落点（`task_bindings/`、`analyze_workspace` 跨仓产物），随 harness 仓提交；不用 `.codewiki/`（那是分析缓存与大结果侧通道，不入提交），也不用 `schema.yaml`（其语义是文档格式约定，不宜混入结构配置）。

**读取约定（探测与回退规则）**：布局感知工具在推导知识目录或写入路由前，先向上探测工作区根并读取 `workspace.json`。探测必须遵守四条护栏，保证**单库场景与未登记目录零影响**：

1. **探测信号只认 `workspace.json`**：自 `repo_path` 向上只找 `repowiki/.meta/workspace.json`，到文件系统根即止；bootstrap 登记表**不作为**探测信号（无 workspace.json 的目录＝存量工作区或普通目录，保持现状路径），仅用于下述成员校验。
2. **命中后必须成员校验**：找到 `workspace.json` 后，还需确认当前仓目录名在该工作区的 bootstrap 登记表中；未登记（如用户手动 clone 进工作区目录的无关仓库）→ 视为非成员，走单库现状路径，**不被劫持**到集中路由。
3. **三态回退**：未找到 workspace.json（含单库场景）、找到但非成员、值为 `colocated` —— 一律走现状路径（`repo_path/repowiki`），不启用集中路由。
4. **探测结果进程内缓存**：每个路径的布局解析结果在进程内复用，避免深嵌套单仓目录重复向上遍历。

## 5. 模式命名与参数

`init_workspace` 公开参数：

| 参数 | 必填 | 默认 | 说明 |
|------|------|------|------|
| `layout` | 直接首次初始化必传 | — | 知识布局模式：`colocated`（wiki 与代码同仓）｜`centralized`（wiki 集中到父仓）。重跑可省略并沿用已保存布局；传冲突值报错 |

命名取 `colocated`/`centralized` 而非 `repo`/`hub`：这对词精确刻画了本质区别——**wiki 是与代码同处，还是集中于父仓**——且与"一跳/两跳"检索语义自然对应，自解释性强。直接 MCP 调用不设布局默认值，首次必须显式决策；CLI `setup --mode multi` 对新工作区默认 `centralized`，对完整痕迹且无配置的存量多仓默认 `colocated`。

## 6. 工具行为矩阵

`colocated` 列保持各仓自带 repowiki 的既有行为；下表列集中模式及两种布局共有的工作区管理契约。

| 工具 | 行为 |
|------|----------------------------|
| `codewiki setup --mode multi` | 首次选择后持久化 setup intent 与布局；新工作区默认 `centralized`，存量无配置默认 `colocated`。按登记表补克隆，重复执行幂等；成功步骤不回滚，失败可续跑 |
| `init_workspace` | 直接首次调用须显式 `layout`；建共享骨架与布局配置。重跑按痕迹选择 clone-only 接管或完整骨架修复；clone/update 失败返回 `partial` + `errors`，保留登记 |
| `add_workspace_repo` | 先同步 bootstrap.sh/ps1、.gitignore、repo-map，集中式另建 `wiki/modules/<名>/`，再克隆；clone/update 失败返回 `partial` + `errors` 且不回滚登记。已有克隆默认只校验 origin，`update=true` 仅对干净工作区快进更新 |
| `remove_workspace_repo` | 取消登记并清理集中式模块分区、共享池来源标及分析引用；始终保留本地 `<workspace>/<名>/` 业务仓目录 |
| `analyze_repo` / `write_doc_file` | `modules` → `wiki/modules/<名>/`；`sources`/`entities`/`concepts`/`notes` 等 → 共享池并打 `repo:`/`repos:` 标。须显式调用，setup/bootstrap 不自动执行；集中模式业务仓不调用仓级 `init_wiki` |
| `analyze_workspace` | 跨仓拓扑与工作区总览照做；集中模式按布局读取模块分区，`generate_repo_wikis` 控制是否顺带逐仓分析（§10） |
| `query_wiki` | 一跳检索整个 `repowiki/`；可用 `repo=<名>` 过滤，收敛到"适用于该仓的知识"＝该仓分区 + 带该仓标的共享项 + 全局项（§7.1） |
| `query_cross_service` | 仍读 `.meta/`，不变 |
| `ingest_note` / `write_doc_file` | 按页型路由：`module` → 仓分区，其余 → 共享池（带来源标） |
| `capture_conversation` / `distill_conversation` / `task_manager` | `repo_path` 经布局推导到工作区根，`tasks`/`raw`/`conversations` 共享（§8） |
| `lint_wiki` | 集中模式检查仓内 repowiki 泄漏与共享页来源标（§12.6） |

已有克隆默认不拉取；`--update` / `update=true` 仅对干净工作区执行 `git fetch origin` 与 `git merge --ff-only @{upstream}`，不 reset/rebase。`--force` 只覆盖被修改的托管 AGENTS/MCP/hook/skill 内容，不删目录、不重置 Git、不切换布局、不 commit/push。URL 不得携带凭据，返回与 Git 错误日志对敏感字段脱敏；认证交给 SSH agent 或 Git credential helper。

## 7. 检索路由

- **`colocated`**：两跳，完全同《管理模型》现状——第一跳查父仓 `repowiki`，命中后下钻业务仓 `repowiki`。
- **`centralized`**：**一跳**。`query_wiki` 直接检索工作区唯一 `repowiki/`，覆盖产品级 + 全部业务仓；传 `repo=<名>` 时收敛到"**适用于该仓的知识**"——`wiki/modules/<名>/` + 带该仓标的共享项 + 全局项（§7.1）。`repo-map.md` 仍是导航页，但角色从"第二跳入口"变为"仓清单与分区索引"。

**`repo_path` 与 `repo=` 的分工（二者不冗余）**：`repo_path` 是**目录级定位**——经 `default_output_dir` 布局推导后指向检索的 corpus（colocated：`<业务仓>/repowiki` 即该仓全部知识；centralized：工作区唯一 `repowiki/`）。corpus 是单一路径，无法单独覆盖"该仓 modules + 适用于该仓的共享池知识"（分散在不同目录）。`repo=` 补的正是这个缺口（集中模式）：按**仓身份**聚合 `wiki/modules/<名>/` 与适用于该仓的共享池页——frontmatter `repo:`/`repos:` 含 `<名>`，**或无范围标的全局页**（§7.1）。这恰是 `colocated` 模式"下钻某仓 `repowiki/` 拿全部知识"在集中模式下的等价物——集中模式把一仓的适用知识拆进了"分区 + 共享池"多处，单靠目录定位聚不拢。因此：定位整个 corpus 用 `repo_path`（集中模式即全库一跳）；要"适用于该仓的全部"用 `repo=`。

> **收敛更新（output_dir 退役）**：早期设计稿以显式 `output_dir` 作为目录级定位参数；收敛后**所有工具（含只读检索）不再暴露 `output_dir`**，输出目录一律由 `repo_path` 经 `default_output_dir` 布局推导（普通单仓 → `repo根/repowiki`，centralized 成员 → 工作区根 `repowiki`），跨仓显式寻址改用 `repo_path=<业务仓目录>` + `repo=` 过滤。本节按 `output_dir` 叙述的部分仅作设计史参考，不代表当前契约。

### 7.1 范围模型：改某个仓时该查什么

共享池知识的范围用 frontmatter 表达，共三种：

| frontmatter | 范围 | 例 |
|-------------|------|-----|
| 无 `repo:`/`repos:` | 产品线全局，对所有仓生效 | "全线统一用 ruff 做单一格式化器" |
| `repo: X` | 仅适用于仓 X | "codewiki-plus 必须 `uv sync --frozen`" |
| `repos: [a, b]` | 适用于指定多仓 | 两仓间接口约定 |

**修改仓 X 时，检索范围既不是"只查该仓"也不是"查所有"，而是"适用于 X"**：

- "只查该仓"会漏掉全局约定——产品线级编码规范对每个仓都生效；
- "查所有"会混入他仓无关内容——`webapp` 的单仓约定与修改 `codewiki-plus` 无关。

因此 `repo=X` 返回：`wiki/modules/X/` + frontmatter `repo:`/`repos:` **包含** `X` 的共享池页 + **所有无范围标的全局页**。典型场景即仓 X 的编码规范与架构决策：单仓规范打 `repo: X` 入库、按需命中；产品线规范不打标、自动随每个 `repo=` 查询带入。

### 7.2 AGENTS.md 与共享池：规范与决策的两个载体

编码规范、架构决策有两个载体，分工互补：

- **AGENTS.md 管"始终生效"**：harness 的 AGENTS.md 承载产品线约定，业务仓的 AGENTS.md 承载仓内约定，在对应目录工作时**自动加载进上下文**，无需查询。集中模式下仅移除业务仓 AGENTS.md 内的 CodeWiki 引用块，仓自身的约定内容保留；已有仓内 repowiki 不自动删除。
- **共享池管"可查可溯"**：`decision`/`note` 类沉淀供按需深挖（"当初为什么选 ruff？""这个坑的来龙去脉？"），并享有采纳统计与新鲜度机制。

因此改仓 X 时，规范本身已在上下文（两级 AGENTS.md 自动加载），`query_wiki(repo=X)` 用于捞更深的决策依据与历史脉络。

**AGENTS.md 约定块变体**：`write_workspace_conventions` 按 `layout` 生成对应文本——集中模式下，知识写入路由表、检索指引改写为一跳 + 平铺路径；`add_workspace_repo` 还会移除业务仓 `AGENTS.md` 内的 CodeWiki 引用块，避免指向未维护的仓内 repowiki。块外自定义内容保留。

## 8. 运行时数据：工作区级共享

`tasks/`（任务记忆）、`raw/`（对话蒸馏原料）、`conversations/`（蒸馏归档）、`.meta/task_bindings/`（会话绑定）在集中模式下一律落在 **`repowiki/` 根**，**不按仓分片**。

**理由**：任务与会话天然是工作区尺度的——一个任务完全可能横跨两个业务仓，一条对话也可能同时涉及多仓。按仓分片会制造"这条对话算哪个仓"这类没有好答案的问题。

**实现成本极低**：现有代码中这些路径全部是"`output_dir` 根 + 固定相对常量"（`src/config.py`），相对结构硬编码但根可配。因此只需把运行时工具的 `output_dir` 路由到工作区根，整套数据自动跟随，路径常量一行不改。

## 9. 共享实体池的写入与冲突策略

`entities` 进共享池后，分析仓 A 后由 Agent 调用 `write_doc_file` 产出 `Task.md`、之后仓 B 也产出 `Task.md` 时的策略：

- **直写共享池，后写覆盖**；
- frontmatter `repos: [a, b]` **累积**来源（覆盖正文，但来源只增不减）；
- 风险：薄的再分析覆盖厚的旧版本——由 freshness 机制暴露（`stale_after` + 新鲜度检查），不做写入时拦截。

不选两段式晋升（分析产物先落暂存区、确认后晋升）：那会给每个实体加一道人工闸，吃掉集中模式的自动化红利。也不选"集中模式不自动产实体"：那等于放弃实体层自动化。

## 10. `analyze_workspace` 与 `generate_repo_wikis`

集中模式下 `analyze_workspace` 新增参数：

| 参数 | 必填 | 默认 | 说明 |
|------|------|------|------|
| `generate_repo_wikis` | 否 | `false` | 是否顺带为各业务仓生成代码 wiki（即逐仓跑 `analyze_repo`，落 `wiki/modules/<名>/`） |

语义：跨服务拓扑分析（`overview.md` + `.meta/`）**总是执行**；各仓 `modules` 生成是重活，**默认不顺手做**。`init-workspace` 只负责初始化、登记与补克隆，不自动分析或生成 Wiki；用户显式要求生成后，再由分析工作流选择逐仓 `analyze_repo` 或 `generate_repo_wikis=true`。`colocated` 模式下该参数被忽略、行为不变（各仓 wiki 本就各自独立生成）。

### 10.1 逐仓并行生成（推荐 subagent 编排）

集中模式下逐仓 `modules` 生成天然适合并行：`wiki/modules/<仓名>/` 按仓分区、目录互不相交，不同仓写入**零冲突**。因此推荐 **Agent 层 subagent 并行编排**——分析工作流为每个业务仓 spawn 一个 subagent、各自调用 `analyze_repo`，取代 `analyze_workspace(generate_repo_wikis=true)` 的单调用串行循环。`generate_repo_wikis` 保留为小工作区或非 Agent CLI 场景的便捷入口。

并发安全性（已核对代码）：

| 资源 | 并行安全性 | 依据 / 处理 |
|------|-----------|-------------|
| 各仓 `wiki/modules/<仓名>/` | ✅ 天然安全 | 目录互不相交，各 subagent 各写各的 |
| `.codewiki/analysis_cache.db` | ✅ 安全 | 已启用 WAL + `synchronous=NORMAL`，容忍多进程读写 |
| 共享池 `entities`/`sources`/`concepts`/`notes` | ✅ 有锁保护 | 两仓可能产同名页；frontmatter `repo:`/`repos:` 累积是读改写，由跨平台文件锁串行化 |

每个 subagent 通常各持一个独立 stdio MCP server 实例，故并发边界落在**共享文件系统**，由 WAL + 文件锁兜住。通用锁已抽到 `codewiki/src/locks.py::file_lock`；共享池写入另经 `codewiki/src/store.py::locked` 与原子替换，来源合并复用 `workspace_layout.merge_provenance`（见 §12.8）。

## 11. 典型使用流程（集中模式）

```text
1. 首次经 codewiki-setup 技能显式选择 single/multi；多仓执行：
   codewiki setup --mode multi --repo <业务仓URL>
   # 新工作区默认 centralized；--layout colocated 可显式选择同仓布局
   # setup intent 与布局写入 repowiki/.meta/workspace.json
2. 新成员拉取 harness 根仓后运行 codewiki setup --mode multi，
   或 bootstrap.sh/ps1，按登记表自动补齐 <workspace>/<repo>/ 克隆
   # 已有克隆默认只校验 origin；需要时显式 --update，仅快进干净工作区
3. 后续新增业务仓：add_workspace_repo(url=...)
   # 先登记与建模块分区，再克隆；失败保留登记，可续跑
4. 仅在用户显式要求时生成知识：
   - analyze_workspace(workspace_path=<workspace>) → 跨仓总览与 .meta/
   - 集中模式逐仓 modules：analyze_repo(repo_path=<workspace>/<repo>)
     或 analyze_workspace(generate_repo_wikis=true)
   - setup/bootstrap/add_workspace_repo 不自动分析或生成 Wiki
5. 日常检索：
   - query_wiki(...)                                # 一跳，覆盖产品级+全部仓
   - query_wiki(repo="codewiki-plus")               # 适用于该仓的知识（该仓标 ∪ 全局）
   - query_cross_service(...)                       # 跨服务调用（不变）
6. 移除业务仓 remove_workspace_repo(name=...)
   # 清登记、集中知识来源与分析引用；保留 <workspace>/<repo>/ 本地目录
```

## 12. 实现落点与约束

以下路径均相对仓库根目录；行号会随演进漂移，以函数与模块职责为准。

**12.1 setup 意图与布局配置**
- `codewiki/cli/commands/setup.py::setup` — 解析并校验 `single` / `multi` 与布局，先持久化配置，再依次执行工作区、hooks、MCP、skills 阶段；失败累计为部分失败，不回滚成功步骤。
- `codewiki/utils/workspace_setup.py` — 读写 `repowiki/.meta/workspace.json`，校验版本/模式/布局，识别完整 bootstrap/repowiki 痕迹的存量工作区，并拒绝原地切换已保存模式或布局。

**12.2 bootstrap 登记表与工作区工具**
- `codewiki/mcp/tools/workspace_bootstrap.py` — 以自然语法锚点维护两张登记表；实现首次布局门禁、clone-only 接管、完整骨架修复、登记后克隆、origin 校验、干净工作区快进更新、部分失败返回，以及取消登记后的知识/分析引用清理。
- `codewiki/templates/workspace/bootstrap.sh.tpl` / `bootstrap.ps1.tpl` — 生成登记表与补克隆入口，最终调用 `setup --mode multi --workspace-only`；新成员拉取根仓后可直接运行。
- `codewiki/mcp/registry.py` — 公开 `init_workspace` 的 `layout` / `update` / `force`，`add_workspace_repo` 的 `workspace_path` / `url` / `clone` / `clone_timeout` / `update`，以及 `remove_workspace_repo` 的 `workspace_path` / `name`。`init_workspace` 的 `workspace_path` 仅是 handler 兼容参数，未在公开 schema 中声明。

**12.3 AGENTS.md 约定块**
- `codewiki/mcp/tools/agents_md.py::write_workspace_conventions` — 按布局选择约定模板，以标记块内容感知刷新；块外自定义内容保留，冲突内容是否覆盖由 `force` 控制。

**12.4 布局发现与知识路由（核心）**
- `codewiki/mcp/tools/workspace_layout.py` — 统一实现向上探测、成员校验、三态回退、进程内缓存、`default_output_dir` 与 `routing_for_write`。探测只认 `repowiki/.meta/workspace.json`；登记表仅作成员校验，不作探测信号。
- 分析、检索、笔记、文档写入、会话采集与任务管理调用同一路由 seam；集中成员路由到工作区根 `repowiki`，模块页进入 `wiki/modules/<名>/`，共享页累积来源标。

**12.5 分析与检索**
- `codewiki/mcp/tools/workspace_analyzer.py::handle_analyze_workspace` — 输出工作区总览与 `.meta/` 跨仓产物；集中模式默认只做拓扑，`generate_repo_wikis=true` 才顺带逐仓分析，同仓布局保持逐仓分析行为。
- `codewiki/mcp/tools/wiki_search.py` / `knowledge_loop.py` — 集中语料支持可选 `repo=` 范围过滤，返回该仓模块分区、带该仓来源标的共享页与全局页。

**12.6 Lint**
- `codewiki/mcp/tools/wiki_lint.py::_check_layout_violations` — 仅在集中语料生效：登记业务仓目录出现 `repowiki/` 时告警；共享页缺少 `repo:` / `repos:` 时给出信息级提示，由作者确认是否为全局知识。

**12.7 Schema**
- `codewiki/templates/schema.yaml` — `page_types` 保持目录级、布局无关（`module → wiki/modules`）；仓分区由路由层负责，schema 不承载布局配置。

**12.8 并发保障与取消登记清理**
- `codewiki/src/locks.py::file_lock` — 跨平台独占文件锁；`codewiki/src/store.py::locked` / `atomic_write` 为共享页读改写与原子替换提供串行化。
- `codewiki/mcp/tools/doc_writer.py` 与 `workspace_layout.merge_provenance` — 集中共享页写入合并来源标；`workspace_bootstrap._cleanup_centralized_knowledge` 在取消登记时逐页清理该仓来源，唯一来源页保留内容并转为无标，交 lint 与人工裁决。
- `codewiki/mcp/cache.py` — 分析缓存启用 WAL；模块分区目录互不相交，逐仓并行不争抢同一模块路径。

## 13. 兼容性与迁移

- **单库与未登记目录保持现状**：不经过 `init_workspace` 的独立仓库探测不到 `workspace.json`，仍走 `repo_path/repowiki`；即使位于某工作区目录下，未通过 bootstrap 成员校验也不会被集中路由劫持。`init_wiki` 无布局参数、`schema.yaml` 不变、`repo=` 可选、布局 lint 仅集中语料生效。
- **新多仓默认 `centralized`，存量无配置默认 `colocated`**：CLI setup 只对完整 bootstrap/repowiki 痕迹的存量工作区补记 `colocated`；直接首次 MCP 调用仍须显式 `layout`。已保存布局不因重跑或补克隆而改变。
- **不提供原地迁移工具**：没有 `migrate_workspace_layout`，setup 与 MCP 工具都拒绝切换已保存布局。确需搬迁时应在备份齐全的前提下另做受控迁移，核对页面引用、采纳计数、任务绑定与运行时路径后再更新配置；本工具链不自动执行这些动作。
- **存量业务仓已有 `repowiki/` 的情况**：接管为 `colocated` 时原样保留；即使在集中模式接手已有目录，也不会自动删除或迁移仓内知识，需仓主另行决定。

## 14. 关键决策记录

| # | 决策 | 取舍理由 |
|---|------|----------|
| D1 | 切线＝只有 `modules` 按仓分区，其余进共享池 | 关联业务仓共享领域词汇，同名实体同义；`modules` 是唯一锚定代码结构的页型 |
| D2 | 布局是工作区级单一选择，无逐仓覆盖 | 登记表本就无每仓元数据槽位；避免路由逻辑分叉，v1 改动面最小 |
| D3 | setup intent 与布局落盘 + 全工具自动路由 | 不落盘的"模式"只是口头约定，Agent 每次重猜、最易踩坑 |
| D4 | 集中＝一跳，同仓＝两跳 | 一跳是集中模式的核心红利；由 `layout` 决定，检索层无需人工判断 |
| D5 | 运行时数据进工作区根共享，不按仓分片 | 任务/会话天然是工作区尺度；路径为"根+固定常量"，路由一改即随 |
| D6 | 平铺 `wiki/modules/<仓名>/`，不设 `repos/` 中间层 | 只有 `modules` 需分区，不值得单开一层；单一 `wiki/` 命名空间最简 |
| D7 | `sources` 进共享池不分区 | 同名冲突靠来源标注+页名规范解决，换切线规则极简 |
| D8 | 配置落 `repowiki/.meta/workspace.json` | `.meta/` 已是工作区级机器状态落点且随仓提交；`.codewiki/` 是缓存、`schema.yaml` 是文档约定，均不宜 |
| D9 | 实体直写共享池、后写覆盖、`repos:` 累积来源 | 两段式晋升吃掉自动化红利；覆盖风险交给 freshness 暴露 |
| D10 | `generate_repo_wikis` 默认 `false`；setup/bootstrap 不自动分析或生成 Wiki | 逐仓 wiki 生成是重活，必须由用户显式要求；初始化与知识生成解耦 |
| D11 | 不提供迁移工具；新 `setup --mode multi` 默认 `centralized`，完整痕迹的存量无配置多仓默认 `colocated`，直接 MCP 首次须显式 `layout` | 迁移涉及采纳计数/绑定路径连续性；默认值分别服务新建与存量接管，直接 MCP 不替用户猜布局 |
| D12 | 逐仓 wiki 生成推荐 Agent 层 subagent 并行 | `modules` 按仓分区、目录不相交，天然并行安全；缓存已 WAL；仅共享池读改写需文件锁兜底 |
| D13 | `repo=` 语义＝"适用于该仓"（该仓标 ∪ 全局）；规范类知识由 AGENTS.md 与共享池分工承载 | 全局约定对每仓生效，改仓时漏全局即漏规范；AGENTS.md 自动加载管"始终生效"，共享池管"可查可溯"（§7.1、§7.2） |
| D14 | 取消登记不删除本地业务仓目录 | 目录中可能有未提交工作；工具只清理登记、知识与分析引用，删除代码由仓主决定 |
| D15 | clone/update 失败返回 `partial` + `errors` 并保留登记 | 网络或权限问题可修复后续跑；回滚成功步骤会放大损失，也会破坏新成员补克隆的幂等性 |

## 15. FAQ

- **集中模式是不是回到"大仓"了？** 不是。目录上仍是父子、git 上仍隔离（`.gitignore` 红线、提交纪律不变）；改变的只是知识产物落点。业务仓仍可独立跟随上游；集中模式不新建仓内 repowiki，但不会自动删除已有目录。
- **为什么不把 `entities` 也按仓分区？** 关联业务仓里同名实体含义一致，分区等于把产品线级词汇表撕成碎片；共享池 + `repos:` 来源标才是正确抽象层级。
- **同名 `src/config.py` 的 sources 冲突怎么办？** 页名携带仓前缀或由 `repo:` 字段消歧；检索按 `repo=` 过滤。不为个例冲突引入目录隔离。
- **集中模式下还能用 `query_cross_service` 吗？** 能，且不变——它读 `.meta/` 跨仓匹配产物，与布局无关。
- **`workspace.json` 丢了会怎样？** 只依赖布局配置的工具会回退到 `colocated` 现状路径；`setup --mode multi` 若识别到完整 bootstrap/repowiki 痕迹，会补记 `colocated` 并接管，不自动迁移。建议随仓提交、纳入 lint 检查。
- **为什么默认不顺手生成各仓 wiki？** setup/bootstrap 只负责初始化、登记与补克隆，不自动分析或生成 Wiki；`analyze_workspace` 的拓扑分析与逐仓深度生成也是两个成本量级的动作，集中模式默认仅执行前者，避免一次调用产生意外长耗时。
- **clone 失败或移除业务仓会怎样？** clone/update 失败返回 `partial` + `errors` 且保留登记，修复后重跑即可；`remove_workspace_repo` 只取消登记并清理知识/分析引用，始终保留本地 `<workspace>/<repo>/` 目录。
- **多个 subagent 并行建仓不会写坏共享池吗？** `modules` 按仓分区、目录不相交，天然无冲突；分析缓存已是 WAL。唯一需保护的是共享池同名页的 `repos:` 累积（读改写），用跨平台文件锁包住即可（§10.1、§12.8）。
- **`repo=X` 为什么会连带返回无标的全局项？** 产品线全局知识（跨仓编码规范、全局决策）对每个仓都生效，改仓 X 时漏掉全局项就等于漏掉约定。所以 `repo=X` 的语义是"适用于 X"＝带 X 标 ∪ 全局（§7.1），这正是"在 X 上干活"需要的范围。
- **单库（无工作区）会被向上探测误伤吗？** 不会。探测只认 `workspace.json`，单库找不到即回退现状路径；即便仓库恰好躺在某个工作区目录下但未登记，成员校验（§4 护栏 2）也会放它走单库路径，不会被劫持到集中路由。
