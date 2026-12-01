# 多仓 Harness 工作区：管理模型与 CodeWiki 工具支持

> 适用版本：CodeWiki-Plus v5.5.0+（`init_workspace` / `add_workspace_repo` / `remove_workspace_repo`）
> 状态：按当前 setup、bootstrap 模板与 MCP registry 实现同步

## 1. 背景与问题

当一个产品线由多个相互关联的代码仓库组成（例如：工具链本体仓 + 配套 WebApp 仓 + 文档仓 + 未来更多业务仓）时，常见的组织方式各有利弊：

| 方式 | 问题 |
|------|------|
| 全部塞进一个"大仓"（monorepo） | 仓库越来越大、权限难隔离、各业务提交互相牵连 |
| 各自独立仓库、互不关联 | 缺少一个"产品级"的入口来承载跨仓约定、产品知识、一键初始化 |
| 在某个业务仓里放"公共约定" | 该业务仓被污染：上游同步冲突、提交历史混杂、其他仓无法独立复用 |

CodeWiki 的多仓 **Harness 工作区**模型正是针对这些问题：**用独立的一个 harness 主仓库承载产品级资产，业务代码仓以独立 git clone 挂在其子目录下，git 层面完全隔离，不是 submodule。**

### 1.1 候选方案盘点：为什么选独立 clone 工作区

除上表三种组织方式外，多仓管理还有几个常见候选。它们的落选不是能力问题，而是与本项目四个核心诉求不匹配：harness 不入业务仓、提交不打架、分支松耦合（各仓自由选主线/个人分支，harness 仓固定不频繁变动）、跨仓知识分层检索。逐一盘点：

**git submodule（业务仓作为 harness 仓的子模块）**

submodule 在父仓里只存两样东西：指向子仓某个 commit 的 gitlink 指针和 `.gitmodules` 配置。它擅长的是**钉快照**，不是**活跃开发**：子仓永远 detached HEAD 在某个历史 commit 上，日常改动要先切分支、提交后先 push 子仓再回父仓 bump 指针，顺序错了父仓就引用一个远端不存在的 SHA；父仓钉住的版本天然滞后于子仓分支前进。

- 落选根因：submodule 的本质是"父仓把子仓钉死在某个版本"，与"分支松耦合"诉求**直接相反**——它带来的只有指针负担，换不来任何本场景需要的东西（我们不需要版本组合快照）。
- 适合的场景：**发布版本组合锁定**（如 v2.3 = 前端A@abc123 + 后端B@def456 的一组可复现 commit）、引用第三方依赖库的特定版本。即"钉住"本身就是需求的场合。

**Google repo / meta / gitslave 等多仓批量工具**

`repo` 为 AOSP/Gerrit 生态而生，核心价值是 `repo sync` 批量同步、`repo start` 跨仓开同名分支、manifest.xml 版本组合管理、大规模 onboarding 标准化（新人一条命令拉齐全部仓库）。`meta`（npm 生态）、`gitslave`（主从传播）是轻量等价物。

- 落选根因：一是评审闭环断裂——`repo upload` 走 Gerrit，不认 GitHub PR，引入 repo 后"批量 git 操作"变顺但最后一公里仍要逐仓 `gh pr create`，体验只顺了一半；二是它解决的问题（几十人并行、批量分支操作一致性强制）在 10 人规模收益低于工具链迁移与培训成本；三是"各仓分支互不感知"恰恰是本模型的诉求，与批量工具"同进同退"的设计取向相反。
- 适合的场景：大团队（几十人以上）、**跨仓需求占比高**（一个月内超过三成的需求横跨多仓）、使用 Gerrit 评审流、需要 manifest 精确复现任意历史组合的合规场景。

**朴素脚本工作区（N 个普通 clone + 批量脚本）**

一个产品根目录下放各仓的普通 clone，配一个几十行的批量 status/pull/checkout/push 脚本。零依赖、零学习成本、出问题都是普通 git 问题。

- 定位：本模型的**底座就是它**。当团队小（单人或两三人）、无产品级知识沉淀需求时，纯脚本工作区已够用，不必引入 harness 仓。
- 升级路径：一旦出现"跨仓约定要有归属地""产品级知识要版本化共享""Agent 要有统一检索入口"这些诉求，就升级为本模型——harness 仓 ≈ 脚本工作区 + 产品级知识层 + Agent 约定层。升级是平滑叠加，不需要重构。

**子仓 Wiki 集中生成到 harness 仓 repowiki（集中式知识放置）**

早期草案曾以“违反 one .git = one repowiki”为由落选该变体；当前实现已把它作为受支持的
`centralized` 布局，与 `colocated` 并列。集中式不再追求“文档描述某一固定代码快照”，而是由
工作区统一承载产品级与业务仓知识：模块知识按仓分区，共享知识标注来源，分析/检索以登记成员
身份路由。代价是 Wiki 随 harness 仓而非业务仓提交，且跨仓产物必须显式区分来源；它适合要求
业务仓保持纯代码、统一检索与共享领域词汇的团队。存量同仓布局不会自动迁移，布局切换须人工进行。

**选型速查**：数两个数——上月跨仓需求占比、团队规模。联动开发不足一成或团队三五人，纯脚本工作区够用；占比超三成、团队十几人以上且用 Gerrit，考虑 repo；需要版本组合快照（发布锁定），submodule 补位；需要产品级知识分层与 Agent 检索入口，本模型。

## 2. 管理模型

### 2.1 结构

```
CodeWiki-Plus-Harness/          ← workspace root / harness 主仓库（独立 git）
├── repowiki/                   ← 产品级 Wiki：产品概述、仓库导航、跨仓分析产物
│   ├── .meta/workspace.json    ← setup intent + 知识布局
│   └── wiki/repo-map.md        ← 仓库导航页（登记表的派生视图）
├── AGENTS.md                   ← Agent 工作约定（按布局路由、提交纪律）
├── bootstrap.ps1 / .sh         ← 业务仓登记表与补克隆入口
├── README.md
├── codewiki-plus/              ← 业务仓 1（<workspace>/<repo>/，独立 clone）
├── webapp/                     ← 业务仓 2（独立 clone）
└── ...
```

`colocated` 下每个业务仓另有自己的 `repowiki/`；`centralized` 下不新建业务仓 repowiki，模块知识位于
工作区的 `repowiki/wiki/modules/<repo>/`，共享知识按来源标注；已有仓内知识不自动删除或迁移。两种布局都保持业务仓目录与
harness 的 Git 隔离。

关键特征：

- **目录上是父子，git 上是隔离**：每个业务仓带自己的 `.git`；harness 仓通过 `.gitignore` 显式排除所有业务仓目录，业务代码不会被 harness 仓追踪。
- **harness 仓只存“怎么干活”与产品级知识**：跨仓协作约定（AGENTS.md）、基础设施脚本（bootstrap）、产品级 repowiki；业务实现仍归各业务仓。
- **知识按布局路由**：`colocated` 先查 harness 的 `repowiki`，再下钻业务仓自己的 `repowiki`；`centralized` 直接查工作区唯一 `repowiki`，可用 `repo=<名称>` 限定适用于该仓的知识。

### 2.2 三个结构性机制

1. **git 隔离（`.gitignore` 红线）**：新增业务仓必须在 `.gitignore` 登记 `/<目录>/`，否则 `git add .` 会把业务仓作为 embedded repository（裸 gitlink）误提交。这是"提交不打架"的结构性保证，不依赖人的自觉。
2. **提交纪律**：业务代码只在业务仓内提交；harness 仓只提交 harness 资产。
3. **分支松耦合**：各业务仓自由选择主线或个人开发分支，harness 仓分支固定、互不感知、无需同步。

## 3. 独立 Harness 仓库的好处

| 好处 | 说明 |
|------|------|
| **不污染业务代码仓** | `centralized` 不新建业务仓 repowiki；`colocated` 下业务仓只携带自己的 repowiki。两种布局都不把 harness 资产塞进业务仓 |
| **一对多管理多个关联业务仓** | 一个 harness 仓 = 一个产品线的统一入口；`bootstrap.sh/ps1` 按登记表补齐克隆；新增业务仓由工具同步登记与导航 |
| **产品级知识与仓库级知识分层** | 产品概述、跨仓协作约定放 harness；`colocated` 的模块知识放各业务仓 repowiki，`centralized` 的模块知识按仓分区进工作区 repowiki |
| **Agent 协作约定有归属地** | skill、rule、command、AGENTS.md 等“怎么干活”的资产属于产品线而非某个业务仓，放在 harness 仓可跨仓复用、随产品线统一演进 |
| **结构性防错** | `.gitignore` + 提交纪律防止误把业务 clone 当作 harness 资产提交，而不是靠事后提醒 |
| **跨仓分析有落点** | `analyze_workspace` 的工作区级总览与跨服务拓扑（overview.md + `.meta/`）直接写入 harness 的 `repowiki/`，与产品级知识同库、可被 `query_wiki`/`query_cross_service` 检索 |
| **新仓接入成本极低** | 接新业务仓 = 一次 `add_workspace_repo` 调用（登记 + 克隆）；集中式另建模块分区骨架 |

## 4. setup 与 MCP 工具

CodeWiki 通过 `codewiki setup` 提供可续跑的 CLI 入口，并通过三个 MCP 工具提供细粒度工作区操作。

### 4.1 `codewiki setup` — 首次选择与后续接管

首次经 `codewiki-setup` 技能接入时，先由用户明确选择 `single` 或 `multi`，再据此执行 setup；不要依赖省略 `--mode` 时的推断：

```bash
codewiki setup --mode single
codewiki setup --mode multi --repo https://github.com/org/repo.git
```

选择会作为 **setup intent** 持久化到 `<workspace>/repowiki/.meta/workspace.json` 的 `setup` 对象
（含 `version`、`mode`、`ide`、`lang`、`capture`）；多仓布局同时记录为顶层 `wiki_layout`。后续 setup
自动沿用已保存模式与布局，拒绝原地切换 `single/multi` 或 `colocated/centralized`。

- **新多仓工作区默认 `centralized`**：可用 `--layout colocated` 显式选择同仓布局。
- **存量无配置多仓默认 `colocated`**：检测到完整 bootstrap/repowiki 痕迹时补写配置并接管现状，不原地迁移知识。
- **目录形态固定为 `<workspace>/<repo>/`**：multi setup 只接受空工作区根或已有多仓工作区；空目录会初始化为 harness Git 仓库，业务仓仍是独立 clone，不是 submodule。
- **幂等且可续跑**：已成功的步骤不回滚；某一阶段失败后保留产物与登记，修复问题后重跑同一命令即可。CLI 最终报告部分失败及失败阶段。
- **登记表是业务仓事实源**：`bootstrap.sh` 的 `declare -A repos=(...)` 为权威读取入口，`bootstrap.ps1` 的 `$repos = [ordered]@{...}` 同步维护；`.gitignore` 与 `repo-map.md` 是派生视图，`workspace.json` 不保存仓清单。
- **新成员补克隆**：新成员拉取 harness 根仓后运行 `codewiki setup --mode multi`，或执行 `bash bootstrap.sh` / `powershell -ExecutionPolicy Bypass -File .\bootstrap.ps1`，都会按登记表自动补齐缺失克隆。bootstrap 脚本内部调用 `setup --mode multi --workspace-only`。
- **默认不更新已有克隆**：只读取并校验 `origin` 与登记 URL（忽略末尾 `/` 与 `.git` 差异）；`--update` 仅对干净工作区执行 `git fetch origin` 和 `git merge --ff-only @{upstream}`，非快进或工作区不干净即失败，不 reset/rebase。
- **`--force` 边界**：只覆盖被手工修改的 CodeWiki 托管 AGENTS/MCP/hook/skill 内容；不删除目录、不重置 Git、不切换布局、不 commit、不 push。CLI setup 默认 `force=false`；`init_workspace` MCP 工具默认 `force=true`，两者语义不同。
- **安全与副边界**：不提供 token 配置项，也不应把 token 写入登记表；含密码或 `token/access_token/password/passwd/secret` 查询参数的 URL 会被拒绝，返回与 Git 错误日志对 userinfo 和敏感查询参数脱敏。认证交给 SSH agent 或 Git credential helper。setup/bootstrap 不自动执行代码分析或生成 Wiki，只创建骨架、导航与知识分区；`init_wiki`、`analyze_repo`、`analyze_workspace` 须显式调用。

`--dry-run` 只预览，不写配置、不初始化 Git、不克隆；`--workspace-only` 仅执行多仓初始化与业务仓克隆。

### 4.2 `init_workspace` — 初始化（或重新同步）工作区

把**当前目录**初始化（或重新同步）为多仓 harness 工作区。若 `workspace.json` 已固定 `setup.mode=single`，工具拒绝原地升级并返回错误。直接调用 MCP 工具时，**首次初始化必须先显式选择知识布局**：不传 `layout` 且尚无已持久化的布局配置时，工具**不写任何产物**，返回 `status="needs_layout_decision"` 与两个选项（`colocated`/`centralized`）——调用方 Agent 应把差异讲给用户、征询后带 `layout` 重新调用。经 CLI setup 调用时，布局已由 setup 默认值或用户选择写入，不触发该问询。

**重跑幂等**，按初始化痕迹分两种模式（返回的 `mode` / `mode_reason` / `traces` 字段标明）：

- **痕迹齐备 → clone-only 接管**：`bootstrap.sh` / `bootstrap.ps1`（登记表可解析）+ `.gitignore` + `repowiki/` 骨架（`wiki/` + `schema.yaml`）都在，就视为工作区已初始化。重跑不重建骨架，补齐缺失克隆、`.gitignore` 排除行与布局配置，并内容感知刷新 AGENTS.md 的托管约定块和 CodeWiki 使用块；块外自定义内容保留，内容相同不写盘。
- **骨架有缺失 → 完整同步修复**：沿用已保存布局、补齐缺失产物、按 `force` 刷新托管 AGENTS 块，并补克隆。bootstrap 脚本、repo-map、README、schema 只补缺不覆盖。

| 参数 | 必填 | 默认 | 说明 |
|------|------|------|------|
| `layout` | 直接首次初始化必传 | — | `colocated`（各业务仓自带 repowiki，两跳检索）或 `centralized`（知识集中于工作区 repowiki，一跳检索）。重跑可省略；传冲突值报错 |
| `update` | 否 | `false` | 校验已有克隆的 origin 后，仅对干净工作区快进更新 |
| `force` | 否 | `true` | 允许覆盖被手工修改的托管 AGENTS.md 块；不删目录、不重置 Git、不切换布局 |

`workspace_path` 是 handler 支持但 registry 未公开的兼容参数，省略时使用当前目录；知识输出目录固定为 `<workspace>/repowiki`。

**产物**：`bootstrap.sh` / `bootstrap.ps1` 登记表、`.gitignore`、`repowiki/.meta/workspace.json`、`repowiki/wiki/repo-map.md`、AGENTS.md 托管块与产品级 repowiki 骨架。经 setup 初始化时，`workspace.json` 同时含 setup intent 与 `wiki_layout`；直接 MCP 初始化只写布局记录。

登记表中已登记但未克隆的业务仓会自动逐个 `git clone`（单仓超时 600s）。clone/update 失败返回 `status="partial"` 与 `errors`，保留登记，后续重跑 setup 或 bootstrap 只补失败项；已成功克隆不回滚。

### 4.3 `add_workspace_repo` — 登记并克隆业务仓

只需传克隆 URL，**目录名自动取仓库名**（URL 最后一段，去 `.git` 后缀，兼容 SSH 式 `git@host:org/repo.git`）：

| 参数 | 必填 | 默认 | 说明 |
|------|------|------|------|
| `workspace_path` | 否 | 当前目录 | 工作区根目录 |
| `url` | 是 | — | 业务仓 git 克隆 URL；不得嵌入凭据 |
| `clone` | 否 | `true` | 登记后立即克隆 |
| `clone_timeout` | 否 | 600 | 克隆超时（秒） |
| `update` | 否 | `false` | 已有克隆通过 origin 校验后，仅在工作区干净时快进更新 |

预检通过后同步维护：

1. `bootstrap.sh` 与 `bootstrap.ps1` 登记表（业务仓事实源）
2. `.gitignore` 增加 `/<name>/`
3. `repowiki/wiki/repo-map.md` 增加导航行 + 小节骨架
4. `centralized` 下创建 `repowiki/wiki/modules/<name>/` 分区骨架

然后执行 `git clone`。**clone/update 失败返回 `status="partial"` 与 `errors`，不回滚已写登记**；修复后重跑即可。同名同 URL 重复登记是空操作；同名不同 URL 报错且不改动任何文件。已有克隆默认只校验 origin，`update=true` 才执行干净工作区的快进更新。

### 4.4 `remove_workspace_repo` — 取消登记并清理引用

按**子目录名**（登记时的目录名）移除：

| 参数 | 必填 | 默认 | 说明 |
|------|------|------|------|
| `workspace_path` | 否 | 当前目录 | 工作区根目录 |
| `name` | 是 | — | 业务仓子目录名 |

清理 bootstrap 两张登记表、`.gitignore` 的 `/<name>/`、repo-map 导航行与小节，并按布局清理知识与分析引用：

- **集中模式知识清理**：删除该仓的 `wiki/modules/<name>/` 分区；共享池页面按来源标逐页处理——多来源页只移除该仓来源标，唯一来源页保留内容但解除标注，成为孤儿由 `lint_wiki` 的 layout_violations 报告、交人工裁决（工具不静默删知识）。
- **分析产物清理**：过滤 `repowiki/.meta/` 下的 `workspace_routes.json`、`cross_service_links.json`、`infra_services.json`，并同步清理生成的 `overview.md`，避免 `query_cross_service` 返回幽灵路由。

**本地业务仓目录 `<workspace>/<name>/` 始终保留**，其中可能有未提交工作；是否删除由仓主手工决定。未登记的 name 返回错误，不影响其他业务仓。同仓布局下业务仓自己的 repowiki 也随本地目录保留，不做迁移或删除。

### 4.5 配套工作流 Prompt

| Prompt | 场景 |
|--------|------|
| `init-workspace` | 初始化或重跑同步工作区 → 按登记表补克隆 → 逐个登记业务仓；分析/生成 Wiki 须另行显式执行 |
| `add-workspace-repo` | 按 URL 登记 + 克隆业务仓 → 校验登记、导航与克隆结果 |
| `remove-workspace-repo` | 取消登记、清理知识/分析引用，保留本地业务仓目录 |

## 5. 典型使用流程

```text
1. 新建一个空目录（或空 git 仓库）作为 workspace root
2. 首次经 codewiki-setup 技能确认 single/multi；多仓执行：
   codewiki setup --mode multi --repo <业务仓URL>
   # 新工作区默认 centralized；--layout colocated 可显式选择同仓布局
3. 新成员拉取 harness 根仓后执行 codewiki setup --mode multi，
   或运行 bootstrap.sh/ps1，按登记表自动补齐 <workspace>/<repo>/ 克隆
4. 需要新增业务仓时调用 add_workspace_repo(url=...)
5. 只有用户显式要求时才生成知识：
   - centralized：analyze_repo(repo_path=<workspace>/<repo>) → wiki/modules/<repo>/
     analyze_workspace(workspace_path=<workspace>) → 跨仓总览与 .meta/
   - colocated：各仓 init_wiki / analyze_repo → <repo>/repowiki/
     analyze_workspace(workspace_path=<workspace>) → 产品级跨仓总览
6. 日常检索：
   - query_wiki(repo_path=<workspace>)                   # 产品级；centralized 为全库
   - query_wiki(repo_path=<workspace>/<repo>)           # colocated 下钻；centralized 按成员路由
   - query_wiki(repo_path=<workspace>, repo=<repo>)     # centralized 适用于该仓的知识
   - query_cross_service(workspace_path=<workspace>)
7. 取消业务仓登记：remove_workspace_repo(name=...)
   # 清理登记、知识与分析引用；保留 <workspace>/<repo>/ 本地目录
8. 需要更新已有克隆时显式传 --update；工作区不干净或非快进即拒绝更新
```

setup/bootstrap 与 `add_workspace_repo` 都不会自动分析代码或生成 Wiki；第 5 步是独立、显式的动作。

## 6. 与既有能力的协同

- **`init_wiki`**：用于单仓或 `colocated` 业务仓的 Wiki 初始化；`init_workspace` 复用它创建工作区产品级骨架。`centralized` 业务仓不建仓内 repowiki，代码知识由 `analyze_repo` 路由到 `wiki/modules/<repo>/`。
- **`analyze_workspace`**：输出目录统一为 `<workspace>/repowiki`，工作区总览与 `.meta/` 跨仓产物直接落入产品级 repowiki。是否生成逐仓 Wiki 由其显式参数/工作流决定，不由 setup/bootstrap 顺带触发。
- **`query_cross_service`**：从 `<workspace>/repowiki/.meta/` 读取跨仓匹配结果（兼容旧的 `workspace-wiki/.meta/`）。
- **`query_wiki`**：按布局路由；`colocated` 是产品级 → 仓库级两跳，`centralized` 是工作区唯一知识库一跳检索。

## 7. 存量手工工作区接管

此前手工搭建的 harness（如手工 `bootstrap.sh/ps1`、`.gitignore`、repo-map、AGENTS.md）可直接被工具接管：工具以自然语法锚点定位登记表（`declare -A repos=(` / `$repos = [ordered]@{`），无需哨兵注释或迁移。无 `workspace.json` 的存量多仓按 `colocated` 接管并补写布局配置，不移动各仓已有 repowiki；`add_workspace_repo` 可继续补全/接管登记。

## 8. FAQ

- **harness 仓和 submodule 有什么区别？** submodule 把子仓指针纳入父仓 Git 历史；本模型业务仓完全独立，父仓通过 `.gitignore` 排除目录，子仓分支/历史/提交与父仓互不影响。
- **为什么不让 `init_workspace` 一次性登记所有仓库？** 职责分离：`init_workspace` 建骨架并补克隆登记表中已有成员，新登记统一走 `add_workspace_repo`；CLI `setup --repo` 只是按顺序调用同一登记入口。
- **业务仓目录名怎么来的？** 从克隆 URL 最后一段推导（`https://github.com/org/CodeWiki-Plus.git` → `CodeWiki-Plus`）；只允许字母、数字、`.`、`_`、`-`。
- **已有克隆会自动 pull 吗？** 不会。默认只校验 origin；`--update` 仅对干净工作区执行 `fetch origin` + `merge --ff-only @{upstream}`。
- **失败会回滚吗？** 不会。成功步骤与已写登记全部保留；clone/update 失败返回 `partial` 与 `errors`（CLI 报告部分失败），修复后续跑。
- **`--force` 会删仓或改 Git 状态吗？** 不会。它只覆盖被修改的托管 AGENTS/MCP/hook/skill 内容，不删目录、不 reset/rebase、不切换布局、不 commit/push。
- **移除业务仓会丢本地代码吗？** 不会。`remove_workspace_repo` 只取消登记并清理知识/分析引用，始终保留本地业务仓目录；是否删除由仓主手工决定。
- **setup 会顺带生成 Wiki 吗？** 不会。只创建产品级骨架、导航与知识分区，不执行代码分析或生成模块文档；工作区骨架内部复用 `initialize_wiki_tree`，业务仓的 `init_wiki` / `analyze_repo` / `analyze_workspace` 仍须按用途显式调用。
- **跨仓分析产物会不会污染 repowiki？** `overview.md` 与 `.meta/` 是工作区级资产；`centralized` 下与业务仓知识同库，`colocated` 下与各仓自己的 repowiki 分离，均随 harness 仓提交。
