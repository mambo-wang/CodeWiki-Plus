<p align="center">
  <img src="img/logo-banner.png" alt="CodeWiki-Plus" width="700" />
</p>

<h1 align="center">CodeWiki-Plus</h1>

<p align="center">
  <strong>用 AI IDE 驱动的代码仓库文档生成与知识管理工具</strong><br>
  <strong>AI IDE-Driven Code Documentation Generator & Knowledge Engine</strong>
</p>

<p align="center">
  <a href="https://pypi.org/project/codewiki-plus/"><img alt="PyPI" src="https://img.shields.io/pypi/v/codewiki-plus?style=flat-square&label=PyPI" /></a>
  <a href="https://python.org/"><img alt="Python version" src="https://img.shields.io/badge/python-3.12+-blue?style=flat-square" /></a>
  <a href="./LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-green.svg?style=flat-square" /></a>
</p>

<p align="center">
  <a href="https://star-history.com/#mambo-wang/CodeWiki-Plus&Date">
    <img alt="Star History Chart" src="https://api.star-history.com/svg?repos=mambo-wang/CodeWiki-Plus&type=Date" />
  </a>
</p>

<p align="center">
  <a href="#zh"><strong>中文</strong></a> | <a href="#en"><strong>English</strong></a>
</p>

---

<a id="zh"></a>

## 中文

### 专栏文章

「WanderingBug」公众号发布的本项目系列技术专栏，欢迎阅读：

- [CodeWiki-Plus 技术白皮书：代码文档+任务记忆+经验沉淀](https://mp.weixin.qq.com/s/VNJzc4k5RunhK1oV2ZwcKQ)（2026-10-23）
- [专栏开篇词：从代码文档到 AI 知识引擎](https://mp.weixin.qq.com/s/WpjiDAs62_81mytBWUsDQw)（2026-07-26）
- [第 2 篇：双层 Prompt 架构同时服务人和模型](https://mp.weixin.qq.com/s/1lNjR_SsrU5Fw2NKnkxnMA)（2026-08-01）
- [第 3 篇：零依赖检索设计](https://mp.weixin.qq.com/s/T7r-ojyWC-YOpM_U5BNbEw)（2026-08-06）
- [第 4 篇：知识写入方式全景](https://mp.weixin.qq.com/s/V90mghqB5wttKd25eXA-Pw)（2026-08-09）
- [第 5 篇：OKF 0.2 规范介绍和实战](https://mp.weixin.qq.com/s/Dt748cHQCa7mfz1PEvgS6g)（2026-08）
- [第 6 篇：借助 HOOKS 机制实现跨会话记忆和任务管理](https://mp.weixin.qq.com/s/flsqORauNo0Th1v8G4Ceng)（2026-08）
- [第 7 篇：记忆/经验分层提取——自生长的团队知识库](https://mp.weixin.qq.com/s/s253xe5LiUmgdfDo3XxAbg)（2026-08）
- [第 8 篇：四维代码评审——让踩过的坑自动变成 CHECKLIST](https://mp.weixin.qq.com/s/wH_mjG5IL-0qo_qDFpODuw)（2026-08）
- [第 9 篇：多仓Harness集中式管理方案](https://mp.weixin.qq.com/s/pA1CsLSAIqbeVqFV4-kVQQ)（2026-09）
- [第 10 篇：如何让AI写的Wiki可信——项目知识全生命周期管理](https://mp.weixin.qq.com/s/OdESdERtINqYTBkIIVFWlQ)（2026-09）
- [第 11 篇：从对话中提炼经验编译成技能——谷歌 WikiSkill 落地实践](https://mp.weixin.qq.com/s/jpGqKd_pU-aLp2c9CryzgA)（2026-09-09）
- [第 12 篇：本地知识库团队化改造](https://mp.weixin.qq.com/s/Ebsk6CoLN5Wj7ejwF3ytfQ)（2026-09-21）
- [第 13 篇：CodeWiki-Plus 全景回顾——一个自进化代码知识库的自我修养](https://mp.weixin.qq.com/s/Xy9ivQEVe7S2HNJU1cxCGQ)（2026-10）




### 这个项目是什么？

CodeWiki-Plus 是一个由 AI IDE（CodeBuddy、Qoder、Trae 等）自身模型驱动的仓库知识引擎：**无需配置任何大模型 API**，即可完成 Wiki 文档生成，并在此基础上提供检索、笔记、任务记忆、团队遥测等完整知识管理能力。

项目最初 fork 自 [FSoft-AI4Code/CodeWiki](https://github.com/FSoft-AI4Code/CodeWiki) 并在其工具链（Tree-sitter AST 解析、依赖图构建、拓扑排序、Mermaid 校验）基础上独立演进，现已发展为架构定位不同的独立项目——详见[致谢](#致谢)。

### 为什么要做这个改造？

原版 CodeWiki 是一个非常优秀的仓库级文档生成框架，它通过 Tree-sitter AST 解析、依赖图构建、拓扑排序等工具链实现高质量的代码文档生成。但它有一个使用门槛：**必须自行配置 LLM API**（申请 API Key、选择 provider、处理模型兼容性），且整个生成过程是黑盒的，用户无法中途干预。

实际上，CodeWiki 的核心工具链——AST 解析、依赖图、Mermaid 校验——完全不需要 LLM。真正需要 LLM 智能的 4 个环节（模块聚类、文档撰写、子模块递归、总览合成），恰好是 AI IDE 的 Agent 最擅长做的事情。

因此，我们将 CodeWiki 的 MCP Server 从"黑盒式一键生成"拆分为**54 个细粒度工具**，让它退化为纯工具链服务器。AI IDE 的 Agent 通过 MCP 协议调用这些工具，用自己的推理能力完成全部文档生成工作：

```
改造前：
  IDE → generate_docs(repo) → [CodeWiki 内部调用 LLM API] → 结果

改造后：
  IDE Agent → analyze_repo → read_code → (Agent 自己推理) → write_doc → overview
              ↑ 纯工具       ↑ 纯工具    ↑ IDE 自身模型      ↑ 纯工具
```

### 与上游 CodeWiki 的差异

| 能力维度 | 上游 CodeWiki | CodeWiki-Plus |
|----------|--------------|---------------|
| LLM 配置 | 必须自行配置 API Key | 零配置，IDE 自身模型驱动 |
| 生成模式 | 黑盒一键生成 | 54 个细粒度工具，Agent 全程可控 |
| 文档质量 | 通用描述 | Evidence-Based 断言（代码引用 + 置信度） |
| 生成效率 | 所有组件同等处理 | 代码路由分类，boilerplate 仅保留签名 |
| 上下文精度 | 模块内组件 | BFS 1-hop 调用图扩展 + 约束索引表 |
| 增量更新 | 文件级 Git diff | 方法级 content_hash 精确检测 |
| 知识管理 | 无 | 结构化 Wiki + 笔记飞轮 + 外部文档管理 |
| 知识可信度 | 无 | 置信分层（strong/weak/shadow）+ 冲突案卷 + 使用结果信号（outcome 遥测） |
| 任务记忆 | 无 | 跨会话任务上下文 + 任务记忆 + 条目级检索 + 自动压缩 |
| 搜索能力 | 无 | BM25 + wikilink 图谱多跳 + 渐进式阅读 |
| 跨服务分析 | 无 | Monorepo 子服务检测 + 跨服务调用追踪 |
| 质量保障 | 无 | 25 项 lint 检查 + health score + 问题追踪 |

### 前置条件

- **Python 3.12+**
- **Node.js**（用于 Mermaid 图表校验，不安装则图表校验会静默跳过）
- 一个支持 MCP 的 AI IDE（CodeBuddy、Cursor、Claude Desktop 等）

### 快速开始（以 CodeBuddy 为例）

整个过程只需 3 步，不需要任何 API Key。

> **免手工做法（推荐）**：[codewiki/assets/skills/codewiki-setup](codewiki/assets/skills/codewiki-setup) 是随 pip 包分发的「一键装机」技能入口（`SKILL.zh.md` / `SKILL.en.md`）。首次经该技能接入时，先要求用户显式选择 `single`（单仓）或 `multi`（多仓 harness），再把选择传给 `codewiki setup --mode ...`；CLI 不交互询问模式。技能负责安装/升级与接线，下面的手工步骤用于逐项控制或自定义配置。

**第 1 步：安装 CodeWiki-Plus**

```bash
pip install codewiki-plus
```

如果 `pip` 不在 PATH 中，改用：

```bash
python -m pip install --upgrade codewiki-plus
```

验证安装：

```bash
codewiki --version
```

如果命令行入口脚本未进入 PATH，改用：

```bash
python -m codewiki --version
```

> **开发者选项**：如需从源码开发（获取最新未发布改动），推荐使用 [uv](https://docs.astral.sh/uv/) 按 `uv.lock` 精确复现开发环境（`pyproject.toml:106` `tool.uv.default-groups = ["dev"]` 已包含 dev 工具）：
> ```bash
> git clone https://github.com/mambo-wang/CodeWiki-Plus.git
> cd CodeWiki-Plus
> uv sync --frozen              # 按 uv.lock 复现完整开发环境（含 dev 依赖，hatchling 构建）
> uv run codewiki --version     # 通过 uv 环境运行 CLI
> uv run pytest tests/ -q       # 运行测试（addopts 已移除 --cov，无需覆盖）
> # 需要覆盖率时：uv run pytest --cov=codewiki --cov-report=term-missing
> ```
> 没有 uv 时也可 `pip install -e .[dev]`，但依赖解析不受 `uv.lock` 锁定。

**第 2 步：配置 MCP Server**

> **一键接线（推荐）**：先明确 `single`/`multi`，再运行 `codewiki setup --mode single` 或 `codewiki setup --mode multi [--repo <URL>]`。setup 一次完成 hook 与会话采集接线、项目根 `.mcp.json` 创建/合并、`codewiki-*` 技能文件生成；多仓模式还初始化 harness 并按需克隆业务仓。首次选择作为 setup intent 持久化到 `repowiki/.meta/workspace.json`，后续自动沿用，拒绝原地切换模式或布局。
>
> 新多仓工作区默认 `centralized`（知识集中在 `<workspace>/repowiki`，业务仓为 `<workspace>/<repo>/` 独立 clone，不新建仓内 repowiki）；可用 `--layout colocated` 选择各仓自带 repowiki。存量无配置多仓默认 `colocated` 并补写配置，不原地迁移。`bootstrap.sh/ps1` 的登记表是业务仓事实源；新成员拉取根仓后运行 setup 或 bootstrap 会自动补克隆。重复执行幂等，成功步骤不回滚，失败可续跑；MCP init/add 的 clone/update 失败返回 `partial` + `errors` 并保留登记，CLI setup 报告部分失败。
>
> 已有克隆默认只校验 `origin`；`--update` 仅对干净工作区执行 `fetch origin` + `merge --ff-only @{upstream}`。`--force` 只覆盖被修改的托管 AGENTS/MCP/hook/skill 内容，不删目录、不重置 Git、不切换布局、不 commit/push。不在克隆 URL/登记配置中保存 token，日志脱敏；setup/bootstrap 不自动分析代码或生成 Wiki。`--lang zh|en` 设置技能与 MCP 语言，`--dry-run` 仅预览。生成的 MCP 解释器按平台选择（Windows `python`，macOS/Linux `python3`）。以下为手工等价步骤。

**命令行安装与初始化**

安装完成后，可直接用 CLI 完成首次接线：

```bash
# 当前项目作为单仓工作区
codewiki setup --mode single

# 指定项目目录（适合脚本或 CI 调用）
codewiki setup --repo-path /path/to/project --mode single

# 多仓工作区：初始化根目录并登记、克隆业务仓
codewiki setup --repo-path /path/to/workspace --mode multi \
  --repo https://github.com/org/repo-a.git \
  --repo https://github.com/org/repo-b.git

# 多仓工作区：只初始化，不登记业务仓
codewiki setup --repo-path /path/to/workspace --mode multi

# 只预览计划，不写盘、不克隆、不初始化 Git
codewiki setup --repo-path /path/to/workspace --mode multi --dry-run
```

如果 `codewiki` 命令不在 PATH 中，把上面的 `codewiki setup` 替换为 `python -m codewiki setup`。

- `--repo` 不是必填项，可重复传入；首次可以只初始化工作区，后续再通过 `codewiki setup --repo <URL>` 或 `add_workspace_repo` 追加登记。
- `--layout` 不是必填项；新多仓工作区默认 `centralized`，存量无配置多仓默认 `colocated`，已经保存过布局的工作区不能原地切换。
- setup 只负责安装后的工作区确认、hook/采集接线、`.mcp.json` 合并和技能快照刷新，不会自动分析代码或生成 Wiki。

在 CodeBuddy 的 MCP 设置中添加以下配置（通常在设置界面的"工具"或"MCP"板块）：

```json
    "codewiki": {
      "command": "python",
      "args": [
        "-m",
        "codewiki.mcp.server"
      ],
      "maxOutputLength": 500000,
      "timeout": 36000000,
      "disabled": false
    }
```

配置完成后，CodeBuddy 的 MCP 工具列表中应出现 `codewiki` 相关的 54 个工具。

#### 环境变量配置

CodeWiki-Plus 开箱即用，**默认无需设置任何环境变量**。少数偏好项与逃生门通过环境变量控制，但它们必须由 MCP Server 的**启动进程**读取——写在 `.bashrc` / 系统环境变量里对 MCP 进程不可见。**设置方式是在 MCP 配置 JSON 的 `mcpServers.<name>` 下加 `env` 块**（即上面的第 2 步配置里追加）：

```json
{
  "mcpServers": {
    "codewiki": {
      "command": "python",
      "args": [
        "-m",
        "codewiki.mcp.server"
      ],
      "maxOutputLength": 500000,
      "timeout": 36000000,
      "env": {
        "CODEWIKI_LANG": "en",
        "CODEWIKI_USER": "your-pseudonym"
      }
    }
  }
}
```

改完重启 MCP Server 生效。修改环境变量后，**必须重启 MCP Server**（进程只在启动时读取一次）。

**真正需要用户设置的只有 2 个（其余均有合理默认值）：**

| 变量 | 作用 | 取值 / 默认 | 何时设 |
|---|---|---|---|
| `CODEWIKI_LANG` | 切换 MCP 输出语言 | `zh`（默认）/ `en`；`~/.codewiki/config.json` 的 `lang` 字段优先级更高，会盖掉它 | 想用英文界面时 |
| `CODEWIKI_USER` | 遥测署名花名（避免用 git 真名） | 任意非空字符串；不设则按 `repowiki/.meta/user_id`（仓库本地身份钉，已 gitignore）→ `git -C <仓库> config user.email` → `user.name` → 机器缓存 → 系统登录名 依次解析 | 不想用真名署名时；换身份后删掉身份钉文件即可重新钉 |

**以下是有条件才设（条件不满足请勿动）：**

| 变量 | 作用 | 触发条件 |
|---|---|---|
| `CODEWIKI_HOME` | 指向源码 checkout 目录 | 未 `pip install codewiki`、且 hook 进程 cwd 不在 checkout 内时（IDE 以项目根为 cwd 运行通常已能命中，本仓无需设） |
| `CODEWIKI_NO_KEYRING` | 强制文件存凭据，跳过系统密钥环 | 无密钥环环境（CI / 容器 / headless Linux）；不设也会自动回退 `~/.codewiki/credentials.json` |
| `CODEWIKI_SERVER_LOG` | MCP Server 生命周期日志路径 | 排查 server 被强杀 / 掉线时；默认 `~/.codewiki/server-lifecycle.log` |
| `CODEWIKI_RAW_TOOL_DETAIL` | 采集是否保留成功工具结果 | **默认开**；设 `0/off/false/no/none` 会丢弃成功调用细节，导致后续无法编译出含完整步骤的技能——**除非排障否则别关** |
| `CODEWIKI_CBM_DISABLED` | 关闭 CBM 委派 | CBM 委派出问题时设 `1` |
| `CODEWIKI_TEAM_MEMORY_HOOK` | 对话采集总闸 | **正常接线无需设**——`codewiki install-hooks` 生成的命令已自带 `--enable`；仅手工调用 `python -m codewiki.mcp._ide_hook` 不传 `--enable` 时才需要 `=1` |

> 注意取值语义三套并存，勿套惯性：`CODEWIKI_TEAM_MEMORY_HOOK` 严格等于 `"1"`；`CODEWIKI_RAW_TOOL_DETAIL` 是反向黑名单（`0/off/false/no/none` 关）；`CODEWIKI_NO_KEYRING` / `CODEWIKI_CBM_DISABLED` 是正向集合（`1/true/yes` 开/关）。`CODEWIKI_HOOK_EVENT_FILE` 为 hook 内部传参，用户**不要**手动设置。

**第 3 步：在 Agent 模式中输入提示词**

打开 CodeBuddy 的 Agent 模式，用 CodeBuddy 打开你要生成文档的目标项目，然后输入：

```
帮我分析当前仓库并生成 Wiki 文档，输出到 repowiki 目录。请使用中文撰写文档。
```

Agent 会自动按照以下流程工作：

```
阶段 1: 调用 analyze_repo → 得到组件索引、叶节点列表
        （自动检测 monorepo 子服务，构建跨服务调用关系）
  ↓
阶段 2: 调用 get_prompt("cluster") 获取聚类规则
        调用 read_code_components 阅读源码
        自主推理，将组件分组为 3-8 个逻辑模块
        调用 save_module_tree 保存聚类结果
  ↓
阶段 3: 按叶优先顺序逐模块生成文档
        每个叶模块：read_code → 分析推理 → write_doc_file
        （prompt 自动注入 BFS 调用上下文 + 约束索引表 + 业务规则提取指令）
        每个父模块：读取子文档 → 合成总览 → write_doc_file
  ↓
阶段 4: 生成仓库总览 overview.md
  ↓
阶段 5: 调用 close_session 释放资源，构建搜索索引
```

### 升级

无论通过哪种方式接入（codewiki-setup 技能或手动安装），升级都是同一条命令路径：

```bash
pip install --upgrade codewiki-plus
codewiki setup
```

如果 `pip` 或 `codewiki` 不在 PATH 中，改用：

```bash
python -m pip install --upgrade codewiki-plus
python -m codewiki setup
```

重跑 `codewiki setup` 是幂等的：它会自动刷新 `codewiki-*` 技能快照、AGENTS.md 中由 CodeWiki 托管的标记块（任务记忆引导段与「CodeWiki LLM Wiki」使用段）以及 hook 接线，使这些内容与安装的包版本对齐。被手工修改过的托管内容会被拦下并提示——确认放弃手工改动请加 `--force` 覆盖。多仓工作区的 AGENTS.md 由 `init_workspace` 在 setup 的 multi 流程中刷新。

生成的文档结构：

```
repowiki/
├── wiki/                        # LLM Wiki 结构化知识库
│   ├── overview.md              #   仓库总览（从这里开始阅读）
│   ├── index.md                 #   自动生成的文档目录索引（按类型分区）
│   ├── log.md                   #   操作日志（记录每次写入/编辑）
│   ├── schema.yaml              #   项目文档规范（含 purpose 定位 + page_types 路由表 + 代码路由规则）
│   ├── doctrine.md              #   团队工作方式共识（L3，由共识笔记晋级）
│   ├── modules/                 #   模块文档（含组件约束索引表 + Evidence-Based 断言）
│   │   ├── module1.md
│   │   └── module2.md
│   ├── entities/                #   实体页面（类、接口、数据库表等）
│   ├── concepts/                #   概念页面（设计模式、业务概念等）
│   ├── scenarios/               #   L2 场景块（可复用工作方法归纳，带容量上限）
│   ├── sources/                 #   外部文档摘要（第三方文档导入）
│   ├── comparisons/             #   对比分析页面
│   └── queries/                 #   研究查询页面
├── conflicts/                   # 冲突案卷（两条笔记矛盾的声明与裁决，ADR-0007）
├── skills/                      # 技能草稿区（SKILL.md 编译产物，进索引进 lint、不生效）
├── raw/
│   ├── conversations/           #   采集的对话转录（暂存，蒸馏后清理）
│   └── sources/                 #   第三方文档原始文件
├── notes/                       # 开发知识笔记（draft → stable → deprecated 状态流转 + 置信分层）
│   ├── decision-xxx.md          #   架构决策记录
│   ├── pitfall-xxx.md           #   踩坑记录
│   ├── workaround-xxx.md        #   临时方案
│   └── ...
├── tasks/                       # 任务记忆（跨会话长线工作上下文）
│   ├── .index.json              #   任务索引
│   └── <task_id>/               #   task.md + memories/<user_id>.md（按用户分文件）+ memories-archive/
├── .meta/
│   ├── project.json             #   项目映射（repo_path/output_dir/cache_db 路径）
│   ├── symbol_map.json          #   符号→源文件映射（SQLite 主存储的 JSON 兼容副本）
│   ├── issues.json              #   质量问题追踪（health score 依据）
│   ├── source_registry.json     #   外部文档注册表
│   ├── cross_service_links.json #   跨服务调用拓扑（monorepo）
│   ├── overview_refs.json       #   overview 引用模块列表（精确 stale 判定）
│   ├── telemetry/               #   团队遥测（hit/adopted/outcome 事件流，per-user jsonl）
│   └── task_bindings/           #   会话 ↔ 任务绑定
├── module_tree.json             # 模块层级结构
├── first_module_tree.json       # 初始聚类结果
└── metadata.json                # 生成元数据
```

### MCP 工具速查

所有工具均不需要 LLM 配置，由 IDE Agent 通过 MCP 协议调用。MCP Server 内置 **instructions**（能力概览与工作流指南）、**23 个工作流 Prompt**（覆盖初始化、生成、增量、搜索、质检、跨服务、团队记忆融合、任务记忆等全流程）和 **6 个 Resource**（prompts/catalog、capabilities、page-types 3 个静态 + wiki catalog / module-tree / index-status 3 个模板）。

**代码分析与评审（10 个）：**

| 工具 | 用途 |
|------|------|
| `analyze_repo` | 分析仓库，构建依赖图，返回组件索引；支持 SHA256 增量 + 方法级 content_hash 精确检测；自动检测 monorepo 子服务 |
| `analyze_workspace` | 扫描多仓库工作区并生成跨服务总览；`colocated` 逐仓分析，`centralized` 默认只做拓扑/总览，`generate_repo_wikis=true` 才逐仓生成；默认增量：未变更仓跳过、变更仓返回受影响模块清单、新仓全量 |
| `list_components` | 组件索引查询，支持摘要模式和前缀过滤 |
| `list_dependencies` | 查询组件/模块依赖关系，支持分页、方向过滤、高影响力组件排名 |
| `read_code_components` | 根据组件 ID 读取源码 |
| `view_repo_file` | 查看仓库原始源文件内容，支持行范围截取 |
| `analyze_impact` | 修改影响范围评估（BFS 传递性遍历，模块级聚合，高风险组件识别） |
| `analyze_changes` | 变更检测：自上次生成以来的代码变更与受影响文档清单 |
| `review_changes` | 四维代码评审（按团队沉淀的评审检查清单） |
| `watch_repo` | 仓库变更监听 |

**文档生成管线（6 个）：**

| 工具 | 用途 |
|------|------|
| `write_doc_file` | 创建 .md 文档（自动 Mermaid 校验 + 交叉链接注入 + page_type 路由）；支持无 session 模式 |
| `edit_doc_file` | 编辑文档（替换/插入/撤销） |
| `save_module_tree` | 保存模块聚类结果 |
| `get_processing_order` | 获取叶优先的文档生成顺序 |
| `get_prompt` | 获取各阶段的提示词模板（含 23 种 prompt_type） |
| `close_session` | 关闭会话释放资源，构建 BM25 索引 + wikilink 图谱，写入生成元数据 |

**知识管理（14 个）：**

| 工具 | 用途 |
|------|------|
| `query_wiki` | BM25 全文搜索 + wikilink 图谱多跳扩展 + **渐进式阅读**（mode=overview/directory/detail）；返回 source_type 与 confidence 标注；默认过滤 shadow 资产（`include_shadow` 显式开启） |
| `ingest_note` | 将开发笔记归档到 notes/，支持 8 种类型 + aliases + source_ref；默认写入 draft 状态（置信 weak，检索带 [unconfirmed] 前缀） |
| `confirm_note` | 将 draft 笔记升级为 stable（写 verified 审核事件）；可带 evidence（test_ref/commit_ref/reviewed_by）升 strong 置信 |
| `reject_note` | 评审拒绝笔记：文件软删除移入 `repowiki/.trash/`（reject_reason 写入副本 frontmatter 供审计），搜索索引与 index.md 同步清理 |
| `retire_note` | 退役笔记（被场景块吸收/被取代/过时）：文件保留 notes/ 标记 deprecated + 置信降 shadow，从检索剔除但保留溯源链；吸收退役约定 reason='consolidated into <场景块标题>' |
| `batch_set_status` | 批量流转笔记状态（确认/否决多条笔记一次完成） |
| `stamp_evidence` | 为页面断言补盖证据戳（Evidence-Based 审计链） |
| `ingest_source` | 导入第三方文档到 `raw/sources/`，注册到 `source_registry.json` |
| `retract_source` | 撤回已导入的外部文档（flag_stale / remove_refs 两种模式） |
| `batch_ingest` | 批量导入：一次调用处理多个笔记/文档 |
| `init_wiki` | 初始化 Wiki 工作区目录结构与项目级 schema.yaml |
| `wiki_stats` | Wiki 知识库统计（检索热度、冷笔记、晋级候选、置信分布 strong 占比、outcome 成功率） |
| `skill_creator` | 把已确认知识（场景块 + stable pitfall/lesson/decision 笔记 + 技能 open issues）编译为 SKILL.md 行为指令草稿（`repowiki/skills/` 草稿区，两区制：进索引进 lint、不生效）。Mode C：prepare 零副作用返回候选素材/冲突预检（Jaccard>0.6）/容量预警（橙 9 只 UPDATE、红 12 先合并）/写作规范提示 → Agent 撰写 → submit 校验（失败报具体规则名）落盘、写双向溯源（source_refs ⇄ compiled_into）、追加 revisions、重建索引；空产出 no_action 合法；每批最多新建 1 份。install（用户确认后）：剥离管理元数据装入生效区 `.codebuddy/skills/<name>/`（幂等，写 installed_at/to/hash 供漂移检测）；retire：草稿标 deprecated + 生效区移除（正文保留审计，需 reason） |
| `report_outcome` | 使用结果信号（telemetry 第三事件，与 hit「看到」/ adopted「引用」并列）：任务收尾时报告用了某文档后事情成败（success/failure 二值 + 一句话 note），双挂 doc + task_id；聚合进 wiki_stats，失败用例反哺蒸馏提示 |

**知识治理（4 个）：**

| 工具 | 用途 |
|------|------|
| `consolidate_notes` | 把已确认笔记归纳为 L2 场景块（wiki/scenarios/，Mode C prepare/submit，带容量门控与处置审计） |
| `refresh_doctrine` | 从共识笔记刷新团队工作方式共识（L3 doctrine.md） |
| `flag_conflict` | 声明两条笔记矛盾（顶级 conflicts/ 案卷，手动声明幂等，ADR-0007） |
| `adjudicate_conflict` | 裁决冲突案卷（keep_a / keep_b / coexist / reject，败方复用 retire_note 退役原语） |

**质量保障（2 个）：**

| 工具 | 用途 |
|------|------|
| `lint_wiki` | 文档-代码一致性检查：**25 项检查**（含 unsupported_claims 无证据断言检测、low_adoption 低采纳检测、skill 技能页检查、open_conflicts 超期冲突） |
| `flag_issue` | 标记 Wiki 质量问题，驱动 health score 计算 |

**跨服务分析（1 个）：**

| 工具 | 用途 |
|------|------|
| `query_cross_service` | 查询跨服务调用关系（HTTP + MQ），支持 by_service / by_method / by_path / trace 过滤 |

**工作区管理（3 个）：**

| 工具 | 用途 |
|------|------|
| `init_workspace` | 初始化或重同步多仓 harness：生成 bootstrap 登记表、.gitignore、repo-map、托管 AGENTS 块与产品级 repowiki。直接首次调用须显式选 `layout`，否则返回 `needs_layout_decision` 且不写盘；setup 多仓新工作区默认 `centralized`，存量无配置默认 `colocated`。重跑幂等：痕迹齐备走 clone-only，补克隆/忽略项/配置并内容感知刷新托管 AGENTS 块；骨架缺失走完整修复。clone/update 失败返回 `partial` + `errors`，保留登记 |
| `add_workspace_repo` | 按克隆 URL 登记业务仓（目录名自动取仓库名）：同步 bootstrap.sh/ps1 事实源、.gitignore、repo-map，集中式另建模块分区，然后默认克隆。已有克隆默认只校验 origin；`update=true` 仅快进更新干净工作区。clone/update 失败返回 `partial` + `errors` 且不回滚登记；同名同 URL 幂等 |
| `remove_workspace_repo` | 取消 bootstrap 表、.gitignore、repo-map 登记，清理集中式知识分区/共享池来源标及跨仓分析引用；始终保留本地 `<workspace>/<repo>/` 目录，是否删除由仓主决定 |

**团队记忆融合（2 个）：**

| 工具 | 用途 |
|------|------|
| `capture_conversation` | 采集对话转录到 repowiki/raw/，仅落盘不蒸馏，支持 session 覆盖去重；顺手提取采纳声明（referenced-docs）写入遥测 |
| `distill_conversation` | 蒸馏 raw 对话为 Wiki 笔记 + 任务记忆：Mode C prepare → Agent 提取 → submit 入库（笔记 draft 待确认；任务记忆直写，ADR-0002）；prepare 携带 negative_examples（近期失败用例规避提示） |

**任务管理（10 个）：**

| 工具 | 用途 |
|------|------|
| `create_task` | 创建长线任务（task_id 由标题 slugify 生成，不可变、不允许重名） |
| `list_tasks` | 列出任务，支持 status 过滤（active / completed） |
| `get_task` | 查看单个任务详情 |
| `get_task_context` | 拉取任务描述 + 分层记忆（本人热层 + 他人摘要暖层）+ 关联笔记；返回 pending_raw_count 提示补蒸馏、compaction_due 提示压缩 |
| `set_session_task` | 将当前会话绑定到任务，后续采集/蒸馏自动携带 task_id |
| `add_task_memory` | 向任务追加进度记忆（按用户分文件直写，ADR-0002：可逆操作免确认） |
| `search_task_memories` | 任务记忆条目级检索（按关键词找回被截断/已压缩的旧条目，内存 BM25，archive 参与召回，默认只搜本人） |
| `compact_task_memories` | 压缩旧任务记忆为摘要（保留最近 20 条原文，原文进 memories-archive/ 可找回；两阶段 prepare/submit，Agent 顺手执行） |
| `complete_task` | 完成任务 |
| `delete_task` | 删除任务（级联删除任务目录与绑定，但不删已打 task_id 标签的笔记） |

> 另有 2 个遗留工具（`generate_docs`、`get_module_tree`）保留向后兼容，需先通过 `codewiki config set` 配置 LLM API。

### 文档生成质量增强

CodeWiki-Plus 在 Prompt 层和引擎层做了系统性优化，显著提升生成文档的精度和效率。

#### Evidence-Based 业务断言

生成模块文档时，Prompt 要求 LLM 对每条业务规则提供代码证据：

```markdown
### 业务规则

- **订单金额不可为负** [confidence: 0.95]
  > evidence: `OrderService.java:L142` — `if (amount < 0) throw new BizException(...)`
  > reason: 创建订单时强制校验金额非负
```

`lint_wiki` 新增 `unsupported_claims` 检查：当页面中超过 30% 的业务断言缺少 evidence 时报告警告，帮助识别潜在的 LLM 幻觉。

#### 组件约束索引表

每个模块文档自动生成结构化的约束索引表，方便 LLM 消费者快速定位：

```markdown
### Component Constraint Index

| Component | Type | Key Constraints | Dependencies |
|-----------|------|-----------------|--------------|
| OrderService | business | 金额校验、状态机流转 | PaymentClient, OrderRepo |
| OrderDTO | boilerplate | 字段映射 | — |
```

#### 代码路由分类

`analyze_repo` 阶段自动将组件分为三类，差异化处理：

| 分类 | 典型组件 | 处理方式 |
|------|----------|----------|
| `business` | Service, Controller, Job, Handler | 完整源码注入 LLM，生成详细文档 |
| `boilerplate` | DTO, VO, Entity, Config, Mapper | 仅注入签名 + 字段列表，模板化输出 |
| `infra` | Util, Helper, Factory, Interceptor | 摘要级描述 |

典型 Java/Spring 仓库可减少 30%+ 的 LLM token 消耗。用户可在 `schema.yaml` 的 `code_routing` 配置节自定义分类规则。

#### BFS 调用图上下文

文档生成 Prompt 中自动注入 1-hop 调用上下文（`<CALL_CONTEXT>` 块），为每个核心组件附带直接调用者/被调用者的签名摘要，帮助 LLM 理解跨模块关系：

```
<CALL_CONTEXT>
## Neighbors of OrderService.createOrder
- [caller] PaymentController.initiatePayment(PaymentRequest req)
- [callee] InventoryClient.deductStock(String skuId, int qty)
</CALL_CONTEXT>
```

### 增量更新

`analyze_repo` 内置三层增量优化：

**变更检测**：首次生成后再次调用时，自动比对上次生成状态：

- **Git 策略（优先）**：通过 `git diff` 比对当前 HEAD 与上次生成时的 commit，识别变更文件
- **SHA256 指纹策略（回退）**：通过文件内容哈希（前 64KB）+ mtime 双重检测变更

**方法级精确检测**：文件变更后，逐组件比较 `content_hash`（SHA256 前 16 位），只有真正变化的方法/类才被标记为 stale。`get_stale_components()` 返回 added / modified / deleted 三类变更列表，支持级联失效关联的 Wiki 页面。

**选择性重解析**：仅重新解析变更文件，未变更文件的组件直接从 SQLite 缓存加载合并。`skip_file_paths` 参数贯穿全链路（DependencyGraphBuilder → DependencyParser → AnalysisService → CallGraphAnalyzer）。

**Overview stale 精确判定**：通过解析 overview.md 中的链接提取引用模块列表（持久化到 `.meta/overview_refs.json`），只有当 overview 实际引用了受影响模块时才标记为 stale。

### Monorepo 跨服务分析

`analyze_repo` 自动检测 monorepo 中的子服务（5 阶段启发式：docker-compose → Dockerfile → 构建清单 → 约定目录 → Spring Boot），为每个子服务分配独立标签，在依赖图上运行 CrossServiceMatcher 识别 HTTP/MQ 跨服务调用关系。

```
检测流程：
  docker-compose.yml 服务定义
  → Dockerfile 构建目标
  → pom.xml / build.gradle / package.json 构建清单
  → src/main, app/, cmd/ 等约定目录
  → Spring Boot @SpringBootApplication 入口

输出：
  .meta/cross_service_links.json  — 跨服务调用拓扑
  query_cross_service 工具可按 service/method/path/trace 维度查询
```

### 知识飞轮

笔记系统遵循 OKF v0.2 的 draft → stable → deprecated 生命周期，并叠加**置信分层**（confidence_level：strong / weak / shadow，与状态正交），确保 LLM 自动沉淀的知识经过研发确认：

```
LLM 发现跨功能约束
  → ingest_note(status=draft, confidence=weak) 写入 notes/
  → query_wiki 返回时标注 [unconfirmed]
  → 研发确认：confirm_note → 升级为 stable，记录 verified 审核事件
      └ 带证据确认（test_ref/commit_ref/reviewed_by）→ 置信升 strong
  → 研发否决：reject_note → 文件软删除移入 .trash/（reject_reason 留档审计）
  → 研发退役：retire_note → 标记 deprecated、置信降 shadow，从检索剔除但保留溯源链
```

检索排序叠加置信权重（strong +0.10 / weak 0 / shadow −0.30）；`wiki_stats` 的 confidence 段监控 strong 占比（北极星指标 >60%）。使用侧还有第三环信号——**outcome 遥测**：任务收尾时 `report_outcome` 报告成败，失败用例自动进入蒸馏提示（negative_examples），让「用错的知识」在新知识提取时被规避。

旧版词汇（candidate/confirmed/rejected/superseded）在读取端自动归一化，存量笔记无需立即迁移。两条笔记矛盾时可 `flag_conflict` 立案（顶级 conflicts/ 案卷），`adjudicate_conflict` 裁决后败方自动降级。

### 团队记忆融合（Team Memory Fusion）

借鉴 Team-Agent-Memory 的"从对话中提取可检索经验"能力，融合进知识飞轮，让 Agent 与研发的日常对话也能沉淀为可检索的实践经验。

**核心工具：**

- `capture_conversation`：将对话转录采集到 `repowiki/raw/`（仅落盘、不蒸馏），支持 session 覆盖去重。可由 IDE 的 SessionEnd 事件自动触发（默认关闭，通过 `team-memory-hook` Prompt 启用）。
- `distill_conversation`：将 raw 对话蒸馏为结构化 Wiki 笔记（标题/类型/关联模块）。采用 Mode C 协议——`prepare` 取出 transcript+system prompt → Agent 自行提取 → `submit` 交回 `distilled` JSON，全程无状态、不自动发生。产出入库为 `status=draft`，需 `confirm_note` 确认才成正式知识。

**关键约束：**

- 自动采集 Hook 只落 raw，永不自动蒸馏；蒸馏须显式调用 `distill_conversation`。
- `repowiki/raw/` 是暂存区，不进 `query_wiki` 检索；蒸馏完成后由工具自动清理（除非 `keep_raw`）。
- 触发形态为 **both**：手动命令（主）+ IDE Hook（可选）。
- 自动采集/任务引导 Hook 接线支持 **CodeBuddy（`.codebuddy/`）、Qoder（`.qoder/`）、Claude Code（`.claude/`）、TRAE（`.trae/`，配置文件为 `hooks.json`）**；千问办公（QwenWork）无 shell hook 机制，走 **prompt 档**（只注入 AGENTS.md 引导段 + 主动沉淀协议块，用 `--ide qwenwork` 显式触发）。启用时运行 `codewiki install-hooks --repo-path <repo>` 自动检测项目根目录存在哪些 IDE 配置目录，检测到哪些就为哪些接线（拷贝 hook 脚本与 distill-worker subagent、幂等合并 settings.json/hooks.json、写入 AGENTS.md 引导段）；采集脚本对事件载荷做了通用化处理。配置中的命令路径一律用**项目相对形式**（如 `python ".codebuddy/hooks/task_session_start.py"`），不写机器相关绝对路径、也不用各宿主的 `$*_PROJECT_DIR` 占位符（实测展开不可靠）——文件随仓库共享，队友克隆到任意目录都能工作；历史遗留的绝对路径/占位符条目重跑 install-hooks 会原地迁移。显式 `--ide <name>` 默认要求该 IDE 配置目录已存在——仓库只为实际在用的工具接线；确需为尚未初始化的工具创建配置目录时，须显式加 `--create-dir`（防止 Agent 代跑命令时越权新建 `.qoder`/`.claude` 等目录）。

**隐私语义（T2 团队遥测）：** `query_wiki` 的检索命中与 `capture_conversation` 的采纳记录会以 `user_id`（优先 `CODEWIKI_USER` 环境变量，其次仓库本地身份钉 `repowiki/.meta/user_id`，再回退 `git config user.email` / `git config user.name` / 系统登录名）署名写入 `repowiki/.meta/telemetry/<user_id>.jsonl` 并随仓库共享——此前这是 gitignore 的本机私有数据。`user_id` 不做鉴权（信任模型与 confirm 闸门一致：能提交即团队可信成员），仅作命名空间；不愿以 git 真名署名的成员可用 `CODEWIKI_USER` 设置花名，或在 `schema.yaml` 中设 `conventions.telemetry.enabled: false` 退回纯本机模式（写入 `repowiki/.meta/telemetry-local/`，已 gitignore，聚合逻辑不变）。

**身份钉为什么存在：** 解析链的其余每一环都是**进程环境的函数**——`%APPDATA%`/`HOME` 决定机器缓存和 `git config` 读不读得到，读不到就落到 `os.getlogin()`。同一台机器上 IDE 服务态拉起的 MCP 进程与登录 shell 因此会解析出两个 `user_id`，把同一个人切成 `tasks/<id>/memories/` 下两个分片。克隆是唯一每个通道都必然共享的工件，所以每次由 `git -C <仓库> config user.email`（回退 `user.name`）验证过的身份都会写进 `repowiki/.meta/user_id`（已 gitignore、可重建），后续通道一律继承；机器缓存与登录名不允许写钉——缓存只是过去某次派生的记忆化，而那次派生本身可能就是退化通道的登录名兜底，把它钉到克隆上会把错误身份永久固化。`get_task_context` / `add_task_memory` 会回显 `user` 与 `user_source`（`env|pin|git-email|git-name|cache|login|local`），来源异常即可见；换身份 = 删这个文件。

### 任务记忆（Task Memory）

任务记忆解决"长线工作跨会话断片"的问题：一个任务往往持续数天、横跨多个会话，Agent 每次重启都要从零了解"上次做到哪了"。任务记忆与 Wiki 笔记互补——**Wiki 笔记沉淀跨任务的通用经验，任务记忆保存任务范围内的进度知识**（本次做了什么、下一步、待办）。

**工作流：**

```
会话开始：
  list_tasks(status="active") → 选择关联已有任务或新建
  → set_session_task 绑定会话（后续采集自动携带 task_id）
  → get_task_context 拉取任务描述 + 分层记忆 + 关联笔记
  → 若 pending_raw_count > 0：委托「蒸馏 worker」subagent 后台补蒸馏，不阻塞开始工作
  → 若 compaction_due：顺手 compact_task_memories 压缩旧记忆（原文进 archive，可逆）

会话过程中：
  distill_conversation 双轨产出：
    notes    → 通用知识笔记（走 confirm_note 评审）
    memories → 任务进度记忆（直写落盘，ADR-0002：可逆操作免确认闸门）
  → 需要找回旧条目时 search_task_memories（条目级检索，archive 可搜）
```

**存储结构：**

```
repowiki/
├── tasks/
│   ├── .index.json               # 任务索引
│   └── <task_id>/
│       ├── task.md               # 任务描述
│       ├── memories/<user_id>.md # 按用户分文件的任务记忆（追加式原子写，git 冲突隔离）
│       └── memories-archive/<user_id>.md  # 压缩后的原文（append-only，可找回）
└── .meta/
    └── task_bindings/            # 会话 ↔ 任务绑定
```

**关键约束：**

- task_id 由标题 slugify 生成且不可变；同名任务被拒绝；无重命名（删除后重建）。
- 任务记忆直写落盘（ADR-0002）——可逆操作（archive 兜底）不设确认闸门，与笔记评审闸门刻意区分：笔记是跨任务共享知识须评审，记忆是任务内进度事实。
- 记忆超阈值（40 条 / 24KB）自动压缩：get_task_context 携带 compaction_action 派发指令，由异步子代理跑 prepare→写摘要→submit，待压条目不进主 Agent 上下文，无需用户确认。
- 可选的 IDE SessionStart Hook（默认关闭）在会话开始时自动提示关联任务。

### 渐进式阅读协议

`query_wiki` 支持三种消费模式，让 Agent 按需逐层深入，避免一次性加载过多内容：

| mode | 返回内容 | 适用场景 |
|------|----------|----------|
| `overview` | 仓库级摘要（< 500 token） | Agent 初次接触项目，快速了解全貌 |
| `directory` | 按类型分区的页面目录（< 800 token） | 定位目标模块/实体 |
| `detail` | 指定页面完整内容 | 深入阅读特定文档 |
| 默认 | BM25 snippet 搜索结果 | 关键词检索 |

```
Agent 消费路径：
  query_wiki(mode=overview) → 了解项目
  → query_wiki(mode=directory) → 找到目标页面
  → query_wiki(query="xxx", expand=true) → 深入阅读
```

### 存储架构

CodeWiki-Plus 采用 **SQLite 主存储 + JSON 兼容副本** 的双层架构：

**SQLite（`{repo}/.codewiki/analysis_cache.db`）**：组件索引（含 content_hash）、文件指纹、依赖关系、BM25 搜索索引（token 级倒排）、符号映射（symbol_map）、路由表均存储在 SQLite 中，支持高效查询和增量更新。

**JSON 兼容副本（`output_dir/.meta/`）**：`symbol_map.json`、`module_tree.json` 等保留精简 JSON 副本，供外部工具直接读取。

**持久化项目映射（`.meta/project.json`）**：`analyze_repo` 执行后自动写入 `repo_path`、`output_dir`、`cache_db` 的绝对路径映射。这使得 `query_wiki`、`ingest_note` 等知识管理工具在**无活跃 session** 时也能通过 `project.json` 定位 SQLite 数据库，走 BM25 索引搜索。

```
搜索路径优先级：
  活跃 session.cache → .meta/project.json → cache_db → SQLite BM25
                     ↘ 回退：output_dir.parent/.codewiki/analysis_cache.db
                     ↘ 最终回退：.meta/search_index.json（全量遍历）
```

### LLM Wiki 知识系统

除了文档生成，CodeWiki-Plus 还内置了 LLM Wiki 知识管理能力，让生成出的 Wiki 持续演进为项目的活知识库。

#### 结构化知识库布局

所有 Wiki 内容按页面类型（page type）组织在 `wiki/` 子目录下，由 `page_router.py` 统一路由：

| 页面类型 | 目录 | 说明 |
|----------|------|------|
| `module` | `wiki/modules/` | 模块文档（含约束索引表 + Evidence-Based 断言） |
| `entity` | `wiki/entities/` | 实体页面：类、接口、数据库表、配置项等 |
| `concept` | `wiki/concepts/` | 概念页面：设计模式、业务概念、架构风格等 |
| `source` | `wiki/sources/` | 外部文档摘要：导入的第三方文档 |
| `comparison` | `wiki/comparisons/` | 对比分析：技术选型、方案比较等 |
| `query` | `wiki/queries/` | 研究查询：调研结论、问题排查记录等 |

`write_doc_file` 工具的 `page_type` 参数指定类型即可自动路由到正确目录。

#### schema.yaml 与配置

`schema.yaml` 是项目的文档"宪法"，包含项目定位（`purpose` 字段）、命名规范、必需章节、文档维度、lint 设置、**page_types 路由表**、以及 **code_routing 代码路由规则**。CodeWiki-Plus 安装目录下的 `schema.yaml` 是与语言无关的默认模板，首次 `analyze_repo` 时会读取它生成项目级 `schema.yaml`。

**自定义**：将安装目录的 `schema.yaml` 拷贝到项目的 output_dir（如 `repowiki/schema.yaml`）并修改，即可覆盖默认值；增量更新时自动合并保留自定义字段。

#### 交叉链接与别名

- **交叉链接注入**：`write_doc_file` 根据组件级依赖关系自动在文档末尾注入"相关模块"章节（Depends on / Used by），通过 `schema.yaml` 中的 `auto_crosslink` 开关控制
- **别名（aliases）**：文档 frontmatter 中可声明 `aliases` 列表，搜索时别名获得 **3× BM25 权重提升**
- **来源引用（source_refs）**：正文中使用 `[^src:name:line_range]` 标记第三方文档出处

#### 来源类型标注

`query_wiki` 搜索结果为每条结果标注 `source_type`，帮助 Agent 判断信息可信度：

| source_type | 含义 | 消费建议 |
|-------------|------|----------|
| `auto_generated` | 来自 wiki/ 目录，代码分析自动生成 | 可直接引用 |
| `developer_note` | 来自 notes/ 目录，人工/LLM 沉淀 | 检查时效性和确认状态 |
| `ingested_source` | 来自 ingest_source 导入的外部文档 | 注意版本时效 |

#### 外部文档管理

通过 `ingest_source` 和 `retract_source` 管理第三方文档（API 文档、设计规范、RFC 等）的完整生命周期：

```json
// 导入外部文档（必填 source_ref：源文件的绝对路径）
{ "name": "rfc-7519-jwt", "source_type": "rfc", "source_ref": "/path/to/rfc7519.txt",
  "description": "JWT 规范", "related_pages": ["auth-module"] }

// 撤回外部文档（两种模式，必填 name：ingest_source 注册的标识）
{ "name": "rfc-7519-jwt", "mode": "flag_stale" }    // 标记过期，保留文件
{ "name": "rfc-7519-jwt", "mode": "remove_refs" }   // 删除文件，清理所有引用
```

#### 文档健康检查

`lint_wiki` 提供 **25 项检查**（error 6 / warning 11 / info 8），覆盖结构完整性和内容质量：

| 检查项 | 等级 | 说明 |
|--------|------|------|
| `stale_refs` | error | 引用了已不存在的组件 |
| `broken_links` | error | 断链（wikilink 指向不存在的页面） |
| `okf_conformance` | error | OKF v0.2 合规审计：缺失 type/frontmatter、旧版状态词、verified 格式错误、stale_after 过期、缺 okf_version |
| `scenario_capacity` | error | L2 场景块数量达到/超过容量上限（error/warning 分级），需先 MERGE 腾位再新增 |
| `skill_sections` | error | 草稿区技能页缺失 schema 五段骨架（工作场景/适用条件/核心 SOP/判断逻辑/禁忌与反模式）——缺章节的指令资产不可执行 |
| `skill_lint` | error | 技能页完整兜底检查：name slug / description 触发语义 / frontmatter 完整 / 正文 ≤8KB / 敏感串 / revisions 审计链；素材过期联动 possibly_stale 与 install 后草稿漂移（warning）；容量红 12 / 橙 9 |
| `undocumented` | warning | 高影响力组件缺少文档 |
| `orphan_pages` | warning | 没有任何页面链接到的孤立页面 |
| `stale_sources` | warning | 引用了已撤回外部文档的页面 |
| `overview_stale` | warning | overview.md 引用了已变更的模块 |
| `unsupported_claims` | warning | 业务断言缺少代码证据（>30% 触发警告） |
| `stale_evidence` | warning | 证据戳引用的代码位置已漂移 |
| `stale_notes` | warning | 超过 90 天且 60 天内未被检索的已确认笔记 |
| `low_adoption` | warning | 高频召回（≥5 次）但零采纳的 stable 笔记——内容相关但不够 actionable，建议按「步骤/命令/预期结果」重写 |
| `layout_violations` | warning | 布局违规（文件未落在 page_types 路由的目录） |
| `team_layout_gitignore` | warning | 团队布局下知识树未被正确 gitignore/共享 |
| `open_conflicts` | warning | 冲突案卷超期未裁决（默认 14 天，schema.yaml `lint.open_conflict_max_age_days` 可调） |
| `cycles` | info | 模块间循环依赖 |
| `coverage` | info | 文档覆盖率不足 |
| `isolated_components` | info | 零依赖零被依赖的孤立组件 |
| `no_outlinks` | info | 没有链接到任何其他页面的死端页面 |
| `missing_aliases` | info | 实体页面缺少 aliases 声明 |
| `superseded_pages` | info | 标记为已取代（superseded/deprecated）的页面 |
| `note_clusters` | info | 同模块同类型笔记 ≥3 条，建议合并 |
| `scenario_orphan` | info | 无来源标注（metadata.source_notes）且长期未被检索的孤儿场景块，可能冗余或过时 |

`lint_wiki` 返回 **health_score**（0-100），计算方式为 `100 - Σ(error×10 + warning×3 + info×1)`。

#### OKF v0.2 兼容

生成的 Wiki 遵循谷歌 [Open Knowledge Format](https://github.com/GoogleCloudPlatform/knowledge-catalog) v0.2 规范，每个 Markdown 页面携带标准化 frontmatter：

- **type（必填）**：页面类型，如 `Module` / `Entity` / `Concept` / `Source`，由 `write_doc_file` 自动注入
- **generated**：`{ by: codewiki/5.2.0, at: <ISO-8601> }` 生产者溯源（actor 约定：`<tool>/<version>`、`human:<id>`、`process:<id>`）
- **status**：生命周期状态 `draft → stable → deprecated`，笔记默认 draft，经 `confirm_note` 确认后升级为 stable
- **stale_after**：知识保鲜期（默认 90 天，`schema.yaml` 的 `conventions.default_stale_days` 可调），过期由 lint 提示复核
- **verified**：`confirm_note` 追加 `{by, at}` 审核事件，支撑 machine-confirmed / human-reviewed 信任分级
- **sources**：引用外部文档时自动从 source_registry.json 生成 `{id, resource, title}` 列表
- `wiki/index.md` 声明 `okf_version: "0.2"` 并采用 §8 列表格式，`log.md` 采用 §9 按日期分组格式

存量旧版 Wiki 可用一次性迁移脚本升级：`python scripts/migrate_okf.py <repowiki目录>`（幂等、可 `--dry-run` 预览）。

#### 全文搜索

`query_wiki` 搜索能力：

- **BM25 排序** + jieba 中文分词
- **类型过滤**：`type_filter` 限定搜索范围（module/entity/concept/source/comparison/query）
- **作用域前缀**：`scope` 支持目录前缀（如 `wiki/entities`、`notes`）
- **权重增强**：aliases 3× boost、severity 2× boost
- **图谱多跳扩展**：`hop`（0-3）沿 wikilink 有向边 BFS 发现关联页面，`decay` 控制衰减
- **深度阅读**：`expand=true` 返回完整页面内容（≤ 3000 字符）
- **渐进模式**：`mode=overview/directory/detail` 分层消费
- **状态过滤**：默认跳过 deprecated/shadow 笔记（`include_shadow` 显式开启），draft 标注 [unconfirmed]

#### 提示词模板

`get_prompt` 支持 **23 种 prompt_type**：

| prompt_type | 用途 |
|-------------|------|
| `cluster` | 模块聚类规则 |
| `system_complex` / `system_leaf` | 文档生成系统指令（含 Evidence-Based + 约束索引表） |
| `user` | 用户 prompt 模板（含代码路由 + BFS 上下文） |
| `overview_module` / `overview_repo` / `overview_workspace` | 总览合成（模块/仓库/工作区） |
| `entity_page` / `concept_page` | 实体/概念页面生成 |
| `source_summary` | 外部文档摘要 |
| `comparison_page` / `query_page` | 对比分析 / 研究查询 |
| `taxonomy_plan` | Wiki 分类体系规划 |
| `extraction_scan` / `extraction_dedup` | 源码实体/概念候选提取 / 候选去重 |
| `code_analysis` | 代码结构分析工作流 |
| `impact_review` / `architecture_review` | 影响评估 / 架构审查 |
| `consolidate` | 笔记归纳为场景块 |
| `reflection` | 对话知识沉淀候选提取（四问过滤 + 路由表） |
| `wiki_query` / `wiki_ingest` / `wiki_lint_report` | 知识管理工作流 |

#### 工作流 Prompt

MCP Server 内置 **23 个工作流 Prompt**，在 AI IDE 中通过 Prompt 面板直接触发，Agent 自动编排多工具调用：

| Prompt 名称 | 面向场景 | 核心步骤 |
|-------------|----------|----------|
| `init-wiki` | 新项目初始化 Wiki 工作区 | init_wiki 创建目录 + schema.yaml → 自定义 purpose → 验证 AGENTS.md |
| `init-workspace` | 初始化多仓 harness 工作区 | 先确认 single/multi；多仓由 setup 或显式 layout 初始化 → 按登记表补克隆 → add_workspace_repo 登记；分析/生成 Wiki 须另行显式执行 |
| `add-workspace-repo` | 登记业务仓到工作区 | add_workspace_repo 同步 bootstrap 登记表/.gitignore/repo-map（集中式另建分区）→ git clone；失败保留登记，可续跑 |
| `remove-workspace-repo` | 取消业务仓登记 | remove_workspace_repo 清理登记、集中式知识与分析引用；保留本地业务仓目录 |
| `generate-wiki` | 完整文档生成流水线 | analyze_repo → 聚类 save_module_tree → 逐模块 write_doc → overview → lint → close_session |
| `code-analysis` | 仅分析代码结构，不生成文档 | analyze_repo → list_components → list_dependencies → 缓存到 SQLite |
| `incremental-update` | 代码变更后增量更新文档 | analyze_repo（增量检测）→ 识别 stale 组件 → 选择性重生成 → close_session |
| `workspace-analysis` | 多仓库工作区分析 | analyze_workspace → 逐仓库生成 Wiki → RouteNode 跨服务匹配 → Mermaid 拓扑图 |
| `cross-service-trace` | 跨服务调用链追踪 | query_cross_service → RouteNode 静态匹配 → trace_path 多跳语义追踪 → 架构诊断 |
| `impact-review` | 修改影响范围评估 | analyze_impact（BFS 传递性遍历）→ 模块级聚合 → 高风险组件识别 → 调用链路输出 |
| `change-review` | 变更代码评审 | analyze_changes → review_changes（四维清单）→ 评审报告 |
| `architecture-review` | 架构审查与热点分析 | 依赖图分析 → 核心层/服务层/应用层识别 → Top 5 热点 → 耦合风险 → 入口点 |
| `extract-knowledge` | 外部文档知识提取 | ingest_source 导入 → extraction_scan 候选提取 → 实体/概念页面生成 → wikilink 图谱 |
| `search-wiki` | 知识库搜索策略指引 | query_wiki（BM25）→ 图谱多跳扩展 → 渐进式阅读（overview → directory → detail） |
| `quality-check` | Wiki 质量全面检查 | lint_wiki（25 项检查）→ health_score → flag_issue 标记 → 修复建议 |
| `ingest-note` | 经验知识归档 | ingest_note（8 种类型）→ draft 状态 → confirm/reject 流转 → BM25 索引 |
| `promote-note` | 笔记晋级为正式 Wiki 页面 | 候选筛选（stable + 高采纳 + 够老）→ 生成目标页 → 回写 promoted_to |
| `retract-source` | 外部文档撤回 | retract_source（flag_stale / remove_refs）→ 引用清理 |
| `team-memory-hook` | 对话自动采集管理 | 检查状态 → 启用（注册 SessionEnd 事件）/ 关闭 → 验证 |
| `distill-conversations` | 对话蒸馏提取经验 | prepare 取 transcript → Agent 提取知识 → submit 去重入库 → confirm/reject 评审 |
| `task-workflow` | 任务记忆完整工作流 | 会话开始关联任务 → 补蒸馏 → get_task_context → 工作中沉淀 memories → 压缩/检索 |
| `consolidate-knowledge` | 笔记归纳为场景块 | consolidate_notes prepare → 归纳 → submit 处置审计 → 容量治理 |
| `skill-creator` | 知识编译为技能 | skill_creator prepare → 撰写 SKILL.md → submit → install（用户确认） |

### 使用场景示例

> 下面的示例都是自然语言提示词。接线完成后，同一件事也可以直接调用对应的 `codewiki-*` 技能（如 `/codewiki-generate-wiki`、`/codewiki-search-wiki`、`/codewiki-quality-check`）或 MCP 的 Prompt / 工具命令，不必先描述意图。

**场景 1：生成仓库文档**

```
帮我分析当前仓库并生成 Wiki 文档，输出到 repowiki 目录。请使用中文撰写文档。
```

**场景 2：增量更新**

```
代码有改动，帮我更新受影响的模块文档。
```

Agent 调用 `analyze_repo`，自动检测变更文件和 stale 组件，只重新生成受影响的模块。

**场景 3：搜索项目知识**

```
搜索项目中关于"订单状态机"的所有知识。
```

Agent 调用 `query_wiki(query="订单状态机", hop=1)`，返回相关文档 + 图谱关联页面。

**场景 4：沉淀开发经验**

```
记录一个踩坑：Redis 连接池在高并发下偶尔超时，根因是 maxTotal 设置过低。
```

Agent 调用 `ingest_note(note_type="pitfall", status="draft")`，写入笔记待确认（检索带 [unconfirmed] 前缀）。

**场景 5：确认/否决知识**

```
确认 notes/pitfall-redis-connection-pool.md 这条笔记。
```

Agent 调用 `confirm_note(note_file="pitfall-redis-connection-pool.md")`，升级为 stable 正式知识（可带 test_ref/commit_ref 证据升 strong 置信）。

**场景 6：导入外部文档**

```
把 docs/stripe-api-reference.md 导入 Wiki，关联支付模块。
```

**场景 7：检查文档健康度**

```
检查一下 Wiki 文档的健康状况。
```

Agent 调用 `lint_wiki`，返回 25 项诊断报告和 health_score。

**场景 8：跨服务调用分析**

```
分析这个 monorepo 里各服务之间的调用关系。
```

Agent 调用 `analyze_repo`（自动检测子服务）→ `query_cross_service(filter_type="all")`。

**场景 9：跨会话延续长线任务**

```
继续上次的"支付重构"任务。
```

Agent 调用 `list_tasks` 找到任务 → `set_session_task` 绑定会话 → `get_task_context` 恢复上下文（做了什么、下一步），若有未蒸馏对话委托「蒸馏 worker」subagent 后台补蒸馏（不阻塞），然后无缝继续工作。

### 支持的其他 AI IDE

除 CodeBuddy 外，任何支持 MCP stdio 协议的 AI IDE 均可使用：

**Cursor**：在 Settings → MCP 中添加相同的 Server 配置。

**Claude Desktop**：在 `~/Library/Application Support/Claude/claude_desktop_config.json`（macOS）中添加 MCP 配置。

**其他 IDE**：指定 `command: "codewiki"`, `args: ["mcp"]` 即可。

### 团队记忆 Hook 的智能体支持矩阵

对话采集 Hook（team-memory-hook）按家族归并支持多种智能体。下表**由注册表 `codewiki/hooks.yaml` 经 `hook_registry.support_matrix_markdown()` 生成**（单一事实来源是注册表——增减智能体/改档位请改 `hooks.yaml`，勿手改本表）：

| 智能体 | 家族 | 支持等级 | 档位 |
|--------|------|----------|------|
| `claude-code` | claude | 已验证 | hook |
| `codebuddy` | claude | 已验证 | hook |
| `qoder` | claude | 已验证 | hook |
| `qwenwork` | prompt | 已验证 | prompt |
| `trae` | trae | 已验证 | hook |
| `codex-cli` | codex | 理论支持 | hook |
| `cursor` | cursor | 理论支持 | hook |
| `gemini-cli` | claude | 理论支持 | hook |
| `kilocode` | claude | 理论支持 | hook |
| `opencode` | claude | 理论支持 | hook |
| `windsurf` | claude | 理论支持 | hook |

"已验证"指日常使用背书；"理论支持"指家族归并推导、未经真机验证——接线后请按 team-memory-hook prompt 的模拟事件步骤验证。不支持 hook 的运行时可用 `capture_conversation` MCP 工具手动采集。

**能力缺口说明**（家族层事实，与某仓库是否已接线无关）：
- **`trae`**：无 SessionEnd 事件、Stop 每轮触发但不携带 `transcript_path`，hook 采集无正文可落盘；但 **SessionStart / UserPromptSubmit 完整注入**（`hookSpecificOutput.additionalContext`）。主动沉淀固定启用（ADR-0014）：会话停顿点直写任务记忆/草稿笔记（下轮零延迟），对话捕获由 Agent 收尾轮 norm 兜底。
- **`cursor`**：家族归并推导（`verified: false`），接线后必须跑模拟事件验证；该家族 stop 事件不带 `transcript_path`，无正文可采、不落盘，采集降级。
- **`qwenwork`**：无 shell hook 机制，走 prompt 档 + 主动沉淀（固定启用），全靠注入文件自动加载 + Agent 中介执行。

**档位 × 采集开关 选择表**（决策树见 `docs/接线档位选择设计方案.md` §3.12，先用 `codewiki install-hooks --status` 看支持性与当前采集状态）：

| 档位（wiring） | capture | 产物 | 适用 | 任务记忆可见延迟 |
|---|---|---|---|---|
| `hook` | `on`（默认） | `<config_dir>/hooks/*.py` + settings 注册 + 注入引导段 + 协议块 | 采集完整宿主（codebuddy/qoder/claude-code）默认，现状批处理 | **0**（停顿点直写）+ 采集兜底 |
| `hook` | `off` | 同上，但无 SessionEnd（trae 为 Stop）采集注册 | 主动沉淀效果好、不再需要采集→蒸馏链路 | **0**（停顿点直写） |
| `prompt` | `on` | 仅注入文件（引导段 + 协议块） | 无 shell hook 宿主（qwenwork）或团队共享仓库不留脚本/settings | **0** |

主动沉淀（ADR-0014）固定启用：任务记忆唯一通道是 `add_task_memory` 直写，蒸馏固定只产经验笔记（`memories_skipped_reason=channel_exclusive`）。

选择入口：`codewiki install-hooks [--capture on|off] [--status]`。档位由 `hooks.yaml` 注册表自动判定——支持 SessionStart 的宿主走 hook 档，不支持的（qwenwork）走 prompt 档，无手动覆盖（`--mode` 已移除，传入即硬报错）。

**无 MCP 环境的检索**：`codewiki query "<关键词>"` CLI 命令输出 Agent 友好的定界文本块（与 query_wiki 同一引擎），配合 `codewiki/agents/wiki-recall.md` subagent 定义（拷入各工具的 agents 目录），任何能执行 shell 命令的 Agent 均可消费团队知识库。

### 原始 CLI 模式（仍然可用）

如果你更习惯命令行一键生成，原始的 CLI 方式完全不受影响。需要先配置 LLM API：

```bash
codewiki config set \
  --provider openai-compatible \
  --api-key YOUR_KEY \
  --base-url https://api.example.com \
  --main-model claude-sonnet-4 \
  --cluster-model claude-sonnet-4

codewiki generate
```

支持 OpenAI、Anthropic、Azure OpenAI、AWS Bedrock 等 API 模式（订阅模式的历史用法可参考[上游项目 README](https://github.com/FSoft-AI4Code/CodeWiki)）。

### 支持的语言

Python、Java、JavaScript、TypeScript、C、C++、C#、Kotlin、Go、PHP

### 致谢

CodeWiki-Plus 的核心工具链（Tree-sitter AST 解析、依赖图构建、拓扑排序、Mermaid 校验）源自 [FSoft-AI4Code/CodeWiki](https://github.com/FSoft-AI4Code/CodeWiki)，本项目在其基础上独立演进，感谢原作者团队的开拓性工作。以下开源项目的设计思路对我们产生了重要影响：

- [codebase-memory-mcp](https://github.com/nicobailon/codebase-memory-mcp) — SQLite 持久化缓存架构、跨会话复用、三层降级模式
- [nashsu/llm_wiki](https://github.com/nashsu/llm_wiki) — 结构化知识层设计、页面类型路由、交叉链接
- [Tencent/WeKnora](https://github.com/Tencent/WeKnora) — 外部文档管理、文档健康检查、自适应分块思路
- [TencentCloud/TencentDB-Agent-Memory](https://github.com/TencentCloud/TencentDB-Agent-Memory) — 团队记忆融合（从对话中提取可检索经验的蒸馏思路）
- [CodingHub](https://github.com/mambo-wang/CodingHub) — MCP Server 最佳实践（instructions / prompts / resources）

我们在上游基础上将 MCP Server 从黑盒模式拆分为 **54 个细粒度工具**，并新增结构化 Wiki、Evidence-Based 断言、代码路由分类、知识飞轮（OKF v0.2 + 置信分层 + 冲突治理 + 使用结果信号）、渐进式阅读、方法级增量检测、monorepo 跨服务分析、团队记忆融合（采集 → 蒸馏 → 归纳 → 技能编译）、任务记忆（条目级检索 + 自动压缩）等能力。

上游论文：[CodeWiki: Evaluating AI's Ability to Generate Holistic Documentation for Large-Scale Codebases](https://arxiv.org/abs/2510.24428)

```bibtex
@misc{hoang2025codewikievaluatingaisability,
      title={CodeWiki: Evaluating AI's Ability to Generate Holistic Documentation for Large-Scale Codebases},
      author={Anh Nguyen Hoang and Minh Le-Anh and Bach Le and Nghi D. Q. Bui},
      year={2025},
      eprint={2510.24428},
      archivePrefix={arXiv},
      primaryClass={cs.SE},
      url={https://arxiv.org/abs/2510.24428},
}
```

<p align="center">
  <img src="img/thankyou.png" alt="Thank You" width="700" />
</p>

---

<a id="en"></a>

## English

### What is this project?

CodeWiki-Plus is a repository knowledge engine driven entirely by the AI IDE's own model (CodeBuddy, Cursor, Claude Desktop, etc.) via MCP (Model Context Protocol): **zero LLM configuration** for Wiki generation, plus a full knowledge management engine on top — retrieval, notes, task memory, and team telemetry.

The project originated as a fork of [FSoft-AI4Code/CodeWiki](https://github.com/FSoft-AI4Code/CodeWiki) and has since evolved independently on top of its toolchain (Tree-sitter AST parsing, dependency graph construction, topological sort, Mermaid validation) into a standalone project with a different architectural focus — see [Acknowledgements](#acknowledgements).

### Why not just use the original?

The original CodeWiki is an excellent repository-level documentation framework. However, it requires users to configure their own LLM API (API key, provider, model selection), and the generation pipeline runs as a black box with no user intervention.

In practice, CodeWiki's core toolchain—Tree-sitter AST parsing, dependency graph construction, topological sorting, and Mermaid validation—does not need an LLM at all. The 4 stages that do require LLM intelligence (module clustering, document writing, sub-module recursion, and overview synthesis) are exactly what AI IDE Agents excel at.

We refactored CodeWiki's MCP Server from a "one-click black box" into **54 fine-grained tools**, turning it into a pure toolchain server. The AI IDE's Agent calls these tools via MCP and uses its own reasoning to complete all documentation work:

```
Before:
  IDE → generate_docs(repo) → [CodeWiki calls LLM API internally] → result

After:
  IDE Agent → analyze_repo → read_code → (Agent reasons) → write_doc → overview
              ↑ pure tool     ↑ pure tool  ↑ IDE's own model ↑ pure tool
```

### Differences from upstream CodeWiki

| Dimension | Upstream CodeWiki | CodeWiki-Plus |
|-----------|------------------|---------------|
| LLM config | Must configure API key | Zero-config, IDE model driven |
| Generation mode | Black-box one-click | 54 fine-grained tools, full Agent control |
| Doc quality | Generic descriptions | Evidence-Based assertions (code quotes + confidence) |
| Generation efficiency | All components equal | Code routing: boilerplate gets signature-only |
| Context precision | Intra-module components | BFS 1-hop call graph + constraint index table |
| Incremental update | File-level Git diff | Method-level content_hash detection |
| Knowledge management | None | Structured Wiki + note flywheel + external docs |
| Knowledge trust | None | Confidence levels (strong/weak/shadow) + conflict cases + outcome telemetry |
| Task memory | None | Cross-session task context + entry-level recall + auto-compaction |
| Search | None | BM25 + wikilink graph multi-hop + progressive reading |
| Cross-service | None | Monorepo sub-service detection + call tracing |
| Quality assurance | None | 25 lint checks + health score + issue tracking |

### Prerequisites

- **Python 3.12+**
- **Node.js** (for Mermaid diagram validation; without it, validation is silently skipped)
- An MCP-compatible AI IDE (CodeBuddy, Cursor, Claude Desktop, etc.)

### Quick Start (CodeBuddy Example)

3 steps, no API key needed.

> **Zero manual steps (recommended)**: [codewiki/assets/skills/codewiki-setup](codewiki/assets/skills/codewiki-setup) is the pip-bundled one-shot setup skill (`SKILL.zh.md` / `SKILL.en.md`). On first use, explicitly choose `single` (single repo) or `multi` (multi-repo harness), then pass that choice to `codewiki setup --mode ...`; the CLI itself does not prompt for a mode. The skill handles install/upgrade and wiring; use the manual steps below for per-item control or custom configuration.

**Step 1: Install CodeWiki-Plus**

```bash
pip install codewiki-plus
```

If `pip` is not on PATH, use:

```bash
python -m pip install --upgrade codewiki-plus
```

Verify:

```bash
codewiki --version
```

If the installed CLI entry point is not on PATH, use:

```bash
python -m codewiki --version
```

> **For developers** (latest unreleased changes) — [uv](https://docs.astral.sh/uv/) is recommended to reproduce the dev environment exactly as locked by `uv.lock` (`tool.uv.default-groups = ["dev"]` includes dev tools):
> ```bash
> git clone https://github.com/mambo-wang/CodeWiki-Plus.git
> cd CodeWiki-Plus
> uv sync --frozen              # reproduce the full dev environment from uv.lock (hatchling build)
> uv run codewiki --version     # run the CLI inside the uv-managed environment
> uv run pytest tests/ -q       # run tests (no --cov in addopts; no override needed)
> # with coverage: uv run pytest --cov=codewiki --cov-report=term-missing
> ```
> Without uv, `pip install -e .[dev]` still works, but dependency resolution is not locked by `uv.lock`.

**Step 2: Configure MCP Server**

> **One-shot wiring (recommended)**: explicitly choose `single` or `multi`, then run `codewiki setup --mode single` or `codewiki setup --mode multi [--repo <URL>]`. setup wires hooks + session capture, creates/merges the project-root `.mcp.json`, and generates the `codewiki-*` skill files; multi mode also initializes the harness and clones requested business repos. The first choice is persisted as setup intent in `repowiki/.meta/workspace.json` and reused on later runs; in-place mode/layout switches are rejected.
>
> New multi-repo workspaces default to `centralized` (knowledge under `<workspace>/repowiki`; independent business clones at `<workspace>/<repo>/`, with no new in-repo repowiki). Pass `--layout colocated` for per-repo repowikis. Existing multi-repo workspaces without config default to `colocated`, backfill the config, and are not migrated in place. The `bootstrap.sh/ps1` registration tables are the business-repo source of truth; after cloning the root repo, a new member runs setup or bootstrap to fill in missing clones. Re-runs are idempotent: successful steps are never rolled back and failures can be retried; MCP init/add clone/update failures return `partial` plus `errors` while keeping registrations, and CLI setup reports partial failure.
>
> Existing clones are origin-validated only by default; `--update` runs `fetch origin` + `merge --ff-only @{upstream}` only for clean working trees. `--force` overwrites only modified CodeWiki-managed AGENTS/MCP/hook/skill content; it never deletes directories, resets Git, switches layout, commits, or pushes. Do not store tokens in clone URLs or registration config, and logs redact sensitive URL fields. setup/bootstrap never analyze code or generate Wiki automatically. `--lang zh|en` sets skill/MCP language and `--dry-run` previews only. The generated MCP interpreter is platform-specific (`python` on Windows, `python3` on macOS/Linux). The steps below are the manual equivalent.

**CLI install and initialization**

After installation, complete first-time wiring from the command line:

```bash
# Wire the current project as a single-repo workspace
codewiki setup --mode single

# Target a specific project directory (useful for scripts or CI)
codewiki setup --repo-path /path/to/project --mode single

# Initialize a multi-repo workspace and register/clone business repos
codewiki setup --repo-path /path/to/workspace --mode multi \
  --repo https://github.com/org/repo-a.git \
  --repo https://github.com/org/repo-b.git

# Initialize a multi-repo workspace without registering business repos
codewiki setup --repo-path /path/to/workspace --mode multi

# Preview without writing files, cloning, or initializing Git
codewiki setup --repo-path /path/to/workspace --mode multi --dry-run
```

If `codewiki` is not on PATH, replace `codewiki setup` with `python -m codewiki setup`.

- `--repo` is optional and repeatable. The first run can initialize the workspace without any repo, and repos can be registered later with `codewiki setup --repo <URL>` or `add_workspace_repo`.
- `--layout` is optional. New multi-repo workspaces default to `centralized`; existing unconfigured multi-repo workspaces default to `colocated`; once a layout is saved, it cannot be switched in place.
- setup only confirms workspace mode, wires hooks/session capture, merges `.mcp.json`, and refreshes skill snapshots. It does not analyze code or generate Wiki content.

Add the following to your CodeBuddy MCP settings:

```json
{
  "mcpServers": {
    "codewiki": {
      "command": "python",
      "args": [
        "-m",
        "codewiki.mcp.server"
      ],
    }
  }
}
```

**Step 3: Prompt your AI Agent**

Open the target project in CodeBuddy, switch to Agent mode, and enter:

```
Analyze the current repository and generate Wiki documentation into the repowiki directory. Write docs in English.
```

The Agent follows a 5-stage pipeline:

```
Stage 1: Call analyze_repo → get component index, leaf nodes
         (auto-detects monorepo sub-services, builds cross-service topology)
Stage 2: Call get_prompt("cluster") for clustering rules
         Read source code, reason about grouping, call save_module_tree
Stage 3: Document each module leaf-first
         Leaf modules: read_code → reason → write_doc_file
         (prompt auto-injects BFS call context + constraint index + business rules extraction)
         Parent modules: read child docs → synthesize → write_doc_file
Stage 4: Generate repository overview (overview.md)
Stage 5: Call close_session to free resources, build search index
```

### Upgrade

Regardless of how you installed (codewiki-setup skill or manual), upgrading follows the same command path:

```bash
pip install --upgrade codewiki-plus
codewiki setup
```

If `pip` or `codewiki` is not on PATH, use:

```bash
python -m pip install --upgrade codewiki-plus
python -m codewiki setup
```

Re-running `codewiki setup` is idempotent: it refreshes the `codewiki-*` skill snapshots, the CodeWiki-managed marked blocks in AGENTS.md (task-memory guidance block and the "CodeWiki LLM Wiki" usage block), and hook wiring, keeping them aligned with the installed package version. Manually modified managed content is blocked with a hint — pass `--force` to overwrite if you accept losing your edits. For multi-repo workspaces, AGENTS.md is refreshed by `init_workspace` during setup's multi flow.

### MCP Tools

All tools require zero LLM config. The IDE Agent invokes them via MCP. The server includes built-in **instructions**, **23 Workflow Prompts** (covering init, generation, incremental update, search, quality check, cross-service analysis, team memory fusion, task memory), and **6 Resources** (3 static + 3 templates).

**Code Analysis & Review (10):**

| Tool | Purpose |
|------|---------|
| `analyze_repo` | Parse repo, build dependency graph; SHA256 incremental + method-level content_hash; monorepo sub-service detection |
| `analyze_workspace` | Scan a multi-repo workspace and generate the cross-service overview; colocated workspaces analyze each repo, while centralized defaults to topology/overview only unless `generate_repo_wikis=true`. Incremental by default: unchanged repos skipped, changed repos return an affected-modules list, new repos run full |
| `list_components` | Component index query with summary mode and prefix filtering |
| `list_dependencies` | Query dependencies with pagination, direction filtering, high-impact ranking |
| `read_code_components` | Read source code by component ID |
| `view_repo_file` | View raw source file content with optional line range |
| `analyze_impact` | Change impact assessment (BFS transitive traversal, module aggregation, high-risk identification) |
| `analyze_changes` | Change detection: code changes and affected docs since last generation |
| `review_changes` | Four-dimension code review against team-deposited checklists |
| `watch_repo` | Repository change watching |

**Documentation Pipeline (6):**

| Tool | Purpose |
|------|---------|
| `write_doc_file` | Create .md docs with Mermaid validation + crosslink injection + page_type routing; sessionless mode |
| `edit_doc_file` | Edit docs (str_replace / insert / undo) |
| `save_module_tree` | Persist module clustering results |
| `get_processing_order` | Get leaf-first documentation order |
| `get_prompt` | Retrieve prompt templates (23 prompt_types) |
| `close_session` | Close session, build BM25 index + wikilink graph, write metadata |

**Knowledge Management (14):**

| Tool | Purpose |
|------|---------|
| `query_wiki` | BM25 search + wikilink graph multi-hop + **progressive reading** (mode=overview/directory/detail); source_type and confidence annotation; shadow assets gated behind include_shadow |
| `ingest_note` | File structured notes (8 types) with aliases + source_ref; default draft status (weak confidence, [unconfirmed] prefix in search) |
| `confirm_note` | Promote draft note to stable (records a verified event); with evidence (test_ref/commit_ref/reviewed_by) promotes confidence to strong |
| `reject_note` | Reject a draft after review: soft-delete the file into `repowiki/.trash/` (reject_reason stamped into the trashed copy for audit); search index and index.md cleaned up |
| `retire_note` | Retire a note (absorbed into a scene block / superseded / outdated): keep the file in notes/ marked deprecated with shadow confidence, excluded from search but provenance preserved; absorption convention reason='consolidated into <scene title>' |
| `batch_set_status` | Batch transition note statuses (confirm/reject multiple at once) |
| `stamp_evidence` | Stamp evidence onto page assertions (Evidence-Based audit chain) |
| `ingest_source` | Import third-party docs into `raw/sources/` |
| `retract_source` | Retract imported docs (flag_stale / remove_refs) |
| `batch_ingest` | Batch import multiple notes/sources in one call |
| `init_wiki` | Initialize Wiki workspace directories and project-level schema.yaml |
| `wiki_stats` | Wiki statistics (retrieval heat, cold notes, promotion candidates, confidence distribution, outcome ratio) |
| `skill_creator` | Compile confirmed knowledge (scenario blocks + stable pitfall/lesson/decision notes + per-skill open issues) into SKILL.md behaviour-instruction drafts in `repowiki/skills/` (two-zone draft area: indexed and linted, never effective). Mode C: prepare (zero side effects) returns candidates, conflict pre-check (Jaccard > 0.6), capacity warning (orange >= 9 update-only, red >= 12 merge-first) and the writing system prompt → the agent writes → submit validates (failures name the exact rule), writes the draft, records bidirectional provenance (source_refs ⇄ compiled_into), appends revisions and rebuilds the index. Empty output (no_action) is legal; at most one new skill per batch. install (after user confirmation): strip management frontmatter into the effect zone `.codebuddy/skills/<name>/` (idempotent, stamps installed_at/to/hash for drift detection); retire: mark the draft deprecated + remove the effect copy (body kept for audit, reason required) |
| `report_outcome` | Usage outcome signal (third telemetry event after hit and adopted): report success/failure after actually using a doc (binary + one-line note), dual-anchored doc + task_id; feeds wiki_stats and distillation negative examples |

**Knowledge Governance (4):**

| Tool | Purpose |
|------|---------|
| `consolidate_notes` | Consolidate confirmed notes into L2 scenario blocks (wiki/scenarios/, Mode C prepare/submit, capacity gating + disposition audit) |
| `refresh_doctrine` | Refresh team working-conventions consensus (L3 doctrine.md) from consensus notes |
| `flag_conflict` | Declare two notes contradictory (top-level conflicts/ case file, manual idempotent declaration, ADR-0007) |
| `adjudicate_conflict` | Adjudicate a conflict case (keep_a / keep_b / coexist / reject, the losing side reuses the retire_note primitive) |

**Quality Assurance (2):**

| Tool | Purpose |
|------|---------|
| `lint_wiki` | Doc-code consistency: **25 checks** (incl. unsupported_claims evidence detection, low_adoption utility check, skill page checks, open_conflicts aging) |
| `flag_issue` | Flag quality issues, drives health score |

**Cross-Service Analysis (1):**

| Tool | Purpose |
|------|---------|
| `query_cross_service` | Query cross-service calls (HTTP + MQ), filter by service/method/path/trace |

**Workspace Management (3):**

| Tool | Purpose |
|------|---------|
| `init_workspace` | Initialize or re-sync a multi-repo harness: create bootstrap registration tables, .gitignore, repo-map, managed AGENTS blocks and the product-level repowiki. Direct first calls require an explicit `layout`; otherwise the tool returns `needs_layout_decision` without writing. New setup-created multi-repo workspaces default to `centralized`, while legacy workspaces without configuration adopt `colocated`. Re-runs are idempotent: complete traces use clone-only adoption to fill missing clones/ignore entries/config and content-aware AGENTS updates; missing skeletons trigger full repair. Clone/update failures return `partial` plus `errors` and retain registration |
| `add_workspace_repo` | Register a business repo by clone URL (name derived from the repo name): update bootstrap.sh/ps1 as the source of truth, .gitignore and repo-map; centralized mode also creates the module partition. Existing clones only have their origin checked by default; `update=true` fast-forwards clean worktrees only. Clone/update failures return `partial` plus `errors` without rolling back registration; same-name/same-URL registration is idempotent |
| `remove_workspace_repo` | Deregister a business repo by subdirectory name (bootstrap tables, .gitignore, repo-map.md), scrub the repo from analyze_workspace caches (.meta routes/links/infra and the generated overview), and remove centralized knowledge references; always keep the local business-repo directory so its owner can decide whether to delete it |

**Team Memory Fusion (2):**

| Tool | Purpose |
|------|---------|
| `capture_conversation` | Capture conversation transcripts to repowiki/raw/ (persistence only, no distillation); session-level supersede dedup; extracts adoption declarations into telemetry |
| `distill_conversation` | Distill raw conversations into Wiki notes + task memories: Mode C prepare → Agent extracts → submit (notes as draft pending confirmation; task memories direct-write per ADR-0002); prepare carries negative_examples from recent outcome failures |

**Task Management (10):**

| Tool | Purpose |
|------|---------|
| `create_task` | Create a long-running task (task_id slugified from title, immutable, no duplicates) |
| `list_tasks` | List tasks with status filtering (active / completed) |
| `get_task` | Inspect a single task |
| `get_task_context` | Fetch task description + layered memories (own hot layer + teammates' summaries) + related notes; reports pending_raw_count for catch-up distillation and compaction_due for memory compaction |
| `set_session_task` | Bind the current session to a task; subsequent captures/distillations carry task_id automatically |
| `add_task_memory` | Append a progress memory to the task (per-user file, direct write per ADR-0002: reversible operations skip the confirm gate) |
| `search_task_memories` | Entry-level keyword recall over one task's memories (in-memory BM25, archives searchable, defaults to own memories) |
| `compact_task_memories` | Compress old task memories into a summary (keeps the latest 20 entries verbatim; originals go to memories-archive/; two-phase prepare/submit, agent-run) |
| `complete_task` | Mark a task complete |
| `delete_task` | Delete a task (cascades task dir and bindings, but keeps tagged notes) |

> 2 legacy tools (`generate_docs`, `get_module_tree`) retained for backward compatibility.

### Documentation Quality Enhancements

#### Evidence-Based Assertions

Module documentation prompts require LLM to provide code evidence for each business rule:

```markdown
### Business Rules

- **Order amount must be non-negative** [confidence: 0.95]
  > evidence: `OrderService.java:L142` — `if (amount < 0) throw new BizException(...)`
  > reason: Enforced validation on order creation
```

`lint_wiki` includes `unsupported_claims` check: warns when >30% of business assertions lack evidence.

#### Code Routing

Components are classified into three categories for differentiated processing:

| Category | Typical Components | Treatment |
|----------|-------------------|-----------|
| `business` | Service, Controller, Job, Handler | Full source injected to LLM |
| `boilerplate` | DTO, VO, Entity, Config, Mapper | Signature + fields only, template output |
| `infra` | Util, Helper, Factory, Interceptor | Summary-level description |

Reduces LLM token consumption by 30%+ on typical Java/Spring repos. Customizable via `code_routing` in `schema.yaml`.

#### BFS Call Context

Prompts auto-inject 1-hop call context (`<CALL_CONTEXT>` block) with caller/callee signatures for each core component.

### Incremental Updates

Three layers of incremental optimization:

- **Git strategy (preferred)**: `git diff` against stored commit
- **SHA256 fingerprint (fallback)**: Content hash + mtime dual detection
- **Method-level detection**: Per-component `content_hash` comparison; only truly changed methods trigger re-generation. `get_stale_components()` returns added/modified/deleted lists for cascade wiki invalidation.

### Monorepo Cross-Service Analysis

`analyze_repo` auto-detects sub-services via 5-stage heuristics (docker-compose → Dockerfile → build manifests → convention dirs → Spring Boot), assigns independent labels, and runs CrossServiceMatcher for HTTP/MQ call relationships.

### Knowledge Flywheel

Notes follow the OKF v0.2 draft → stable → deprecated lifecycle, augmented with **confidence levels** (strong/weak/shadow, orthogonal to status):

```
LLM discovers cross-cutting constraint
  → ingest_note(status=draft, confidence=weak)
  → query_wiki annotates [unconfirmed]
  → Developer confirms: confirm_note → promoted to stable, records a verified event
      └ with evidence (test_ref/commit_ref/reviewed_by) → confidence promoted to strong
  → Developer rejects: reject_note → file soft-deleted into .trash/ (reject_reason kept for audit)
  → Developer retires: retire_note → marked deprecated, confidence drops to shadow, excluded from search (provenance preserved)
```

Retrieval ranking folds confidence weight (strong +0.10 / weak 0 / shadow −0.30); `wiki_stats` tracks the strong ratio as a north-star metric (>60%). A third usage signal closes the loop — **outcome telemetry**: `report_outcome` records whether using a doc led to success or failure at task wrap-up; recent failures feed distillation prompts (negative_examples) so the same misuse patterns are avoided when extracting new knowledge.

Contradictory notes can be filed as conflict cases (`flag_conflict` → top-level conflicts/) and adjudicated (`adjudicate_conflict`), with the losing side automatically demoted.

### Team Memory Fusion

Inspired by Team-Agent-Memory's "extract retrievable experience from conversations", this capability is fused into the Knowledge Flywheel so day-to-day dialog between the Agent and developers also becomes retrievable practical knowledge.

**Core tools:**

- `capture_conversation`: Capture conversation transcripts into `repowiki/raw/` (persistence only, no distillation); supports session-level supersede dedup. Can be triggered automatically by the IDE's SessionEnd event (off by default; enable via the `team-memory-hook` prompt).
- `distill_conversation`: Distill raw conversations into structured Wiki notes (title/type/related modules). Uses Mode C protocol — `prepare` returns transcript + system prompt → Agent extracts → `submit` returns the `distilled` JSON. Fully stateless, never runs automatically. Output is ingested as `status=draft` and requires `confirm_note` to become live knowledge.

**Key constraints:**

- The automatic capture hook only writes raw; it never distills. Distillation must be invoked explicitly via `distill_conversation`.
- `repowiki/raw/` is a staging area excluded from `query_wiki`; it is cleaned up after distillation automatically (unless `keep_raw`).
- Trigger form is **both**: manual command (primary) + IDE hook (optional).
- The capture / task-guidance hooks are wired for **CodeBuddy (`.codebuddy/`), Qoder (`.qoder/`) and Claude Code (`.claude/`)**. To enable, run `codewiki install-hooks --repo-path <repo>`: it auto-detects which IDE config dirs exist in the project root and wires each one found (copies the hook scripts and the distill-worker subagent, idempotently merges `settings.json` hook registrations, and upserts the AGENTS.md task-guidance section). The capture script parses generic event payloads. Hook command paths are emitted in a **portable per-IDE form** (CodeBuddy `$CODEBUDDY_PROJECT_DIR/...`, Qoder repo-relative, Claude Code `${CLAUDE_PROJECT_DIR}/...`) — never a machine-specific absolute path — so the committed `settings.json` works from any teammate's checkout location; pre-existing absolute-path entries are upgraded in place on re-run. Explicit `--ide <name>` requires that IDE's config dir to already exist — a repo is wired only for tools actually used in it; to deliberately create a not-yet-initialised config dir you must pass `--create-dir` (guards against agents conjuring `.qoder`/`.claude` dirs in repos that never used those tools).

**Privacy semantics (T2 team telemetry):** `query_wiki` retrieval hits and `capture_conversation` adoption records are written to `repowiki/.meta/telemetry/<user_id>.jsonl` (committed to the repo) under a `user_id` resolved from the `CODEWIKI_USER` env var, then the repo-local identity pin `repowiki/.meta/user_id`, then `git config user.email` / `git config user.name` / the OS login name — this data used to be a gitignored local file. The `user_id` is not an auth mechanism (trust model equals the confirm gate: anyone who can commit is a trusted teammate), it is a namespace only. Members who prefer not to sign telemetry with their git name can set a pseudonym via `CODEWIKI_USER`, or set `conventions.telemetry.enabled: false` in `schema.yaml` to fall back to local-only mode (written to `repowiki/.meta/telemetry-local/`, gitignored; aggregation is unchanged).

**Why the pin exists:** every other rung of that chain is a function of the *process* environment — `%APPDATA%`/`HOME` decide whether the machine cache and `git config` are readable at all, and when they are not the resolver drops to `os.getlogin()`. An MCP server spawned by the IDE therefore resolves a different `user_id` than a login shell on the same machine, splitting one person across two `tasks/<id>/memories/` shards. The clone is the one artifact every channel certainly shares, so every identity verified on the spot by `git -C <repo> config user.email` (falling back to `user.name`) is written to `repowiki/.meta/user_id` (gitignored, rebuildable) and later channels inherit it. Neither the machine cache nor the login name may pin: the cache only memoizes some past derivation, and that derivation may itself have been a degraded channel's login-name fallback, so pinning it would freeze the wrong identity onto the clone. `get_task_context` / `add_task_memory` echo `user` and `user_source` (`env|pin|git-email|git-name|cache|login|local`) so an unexpected source is visible; to change identity, delete the file.

### Task Memory

Task Memory solves the "cross-session amnesia" problem for long-running work: a task often spans days and multiple sessions, and the Agent normally restarts from zero. Task Memory complements Wiki notes — **Wiki notes capture cross-task general knowledge, while task memories hold task-scoped progress** (what was done, what's next, todos).

**Workflow:**

```
Session start:
  list_tasks(status="active") → pick an existing task or create one
  → set_session_task binds the session (captures carry task_id automatically)
  → get_task_context restores description + layered memories + related notes
  → if pending_raw_count > 0: catch-up distillation before working
  → if compaction_due: compact_task_memories (originals archived, reversible)

During the session:
  distill_conversation produces two tracks:
    notes    → general knowledge notes (confirm_note review)
    memories → task progress memories (direct write per ADR-0002: reversible, no confirm gate)
  → search_task_memories recalls old/truncated entries when needed (archives searchable)
```

**Storage layout:**

```
repowiki/
├── tasks/
│   ├── .index.json                     # task index
│   └── <task_id>/                      # task.md + memories/<user_id>.md + memories-archive/
└── .meta/
    └── task_bindings/                  # session ↔ task bindings
```

**Key constraints:**

- task_id is slugified from the title and immutable; duplicate titles are rejected; no rename (delete and recreate).
- Task memories are written directly (ADR-0002) — reversible operations (archive-backed) skip the confirm gate, deliberately distinct from the note review gate: notes are shared cross-task knowledge and need review, memories are task-scoped progress facts.
- Memories beyond the thresholds (40 entries / 24KB) are auto-compacted: get_task_context carries a compaction_action directive, and an async worker subagent runs prepare → writes the summary → submits, so the entries to compress never enter the main agent's context — no user confirmation needed.
- An optional IDE SessionStart hook (off by default) can prompt task association at session start.

### Progressive Reading Protocol

`query_wiki` supports three consumption modes:

| mode | Returns | Use case |
|------|---------|----------|
| `overview` | Repo-level summary (< 500 tokens) | First contact with project |
| `directory` | By-type page directory (< 800 tokens) | Locate target module/entity |
| `detail` | Full page content | Deep reading |
| default | BM25 snippet results | Keyword search |

### Workflow Prompts

The MCP server includes **23 built-in workflow prompts** that can be triggered from the AI IDE's prompt panel. The Agent automatically orchestrates multi-tool calls:

| Prompt | Scenario | Core Steps |
|--------|----------|------------|
| `init-wiki` | Initialize Wiki workspace for a new project | init_wiki (dirs + schema.yaml) → customize purpose → verify AGENTS.md |
| `init-workspace` | Initialize a multi-repo harness workspace | Confirm single/multi first; initialize multi mode via setup or an explicit layout → fill clones from the registration table → register with add_workspace_repo; analysis/Wiki generation requires a separate explicit request |
| `add-workspace-repo` | Register a business repo into a workspace | add_workspace_repo syncs bootstrap tables/.gitignore/repo-map (plus a centralized partition) → git clone; failures keep registration for retry |
| `remove-workspace-repo` | Deregister a business repo | remove_workspace_repo cleans registration, centralized knowledge, and analysis references while keeping the local business-repo directory |
| `generate-wiki` | Full documentation generation pipeline | analyze_repo → cluster → per-module write_doc → overview → lint → close_session |
| `code-analysis` | Analyze code structure only (no docs) | analyze_repo → list_components → list_dependencies → cache to SQLite |
| `incremental-update` | Update docs after code changes | analyze_repo (incremental) → detect stale → selective regeneration → close_session |
| `workspace-analysis` | Multi-repo workspace analysis | analyze_workspace → per-repo Wiki → RouteNode cross-service matching → Mermaid topology |
| `cross-service-trace` | Cross-service call chain tracing | query_cross_service → RouteNode matching → trace_path multi-hop → architecture diagnosis |
| `impact-review` | Change impact assessment | analyze_impact (BFS transitive) → module aggregation → high-risk identification → call paths |
| `change-review` | Change code review | analyze_changes → review_changes (four-dimension checklist) → review report |
| `architecture-review` | Architecture review & hotspot analysis | Dependency graph → layer identification → Top 5 hotspots → coupling risks → entry points |
| `extract-knowledge` | External document knowledge extraction | ingest_source → extraction_scan → entity/concept pages → wikilink graph |
| `search-wiki` | Knowledge base search strategy | query_wiki (BM25) → graph multi-hop expansion → progressive reading |
| `quality-check` | Comprehensive Wiki quality check | lint_wiki (25 checks) → health_score → flag_issue → fix suggestions |
| `ingest-note` | Experience knowledge archiving | ingest_note (8 types) → draft status → confirm/reject → BM25 index |
| `promote-note` | Promote a note into a formal wiki page | candidate filter (stable + highly adopted + old enough) → generate target page → stamp promoted_to |
| `retract-source` | Retract an external document | retract_source (flag_stale / remove_refs) → reference cleanup |
| `team-memory-hook` | Conversation capture hook management | Check status → enable (register SessionEnd event) / disable → verify |
| `distill-conversations` | Conversation distillation | prepare fetch transcripts → Agent extracts → submit ingest → confirm/reject review |
| `task-workflow` | Full task memory workflow | Associate task at session start → catch-up distillation → get_task_context → accumulate memories → compact/recall |
| `consolidate-knowledge` | Consolidate notes into scenario blocks | consolidate_notes prepare → consolidate → submit disposition audit → capacity governance |
| `skill-creator` | Compile knowledge into skills | skill_creator prepare → write SKILL.md → submit → install (user confirms) |

### Supported Languages

Python, Java, JavaScript, TypeScript, C, C++, C#, Kotlin, Go, PHP

### Acknowledgements

The core toolchain (Tree-sitter AST parsing, dependency graph, topological sort, Mermaid validation) originated from [FSoft-AI4Code/CodeWiki](https://github.com/FSoft-AI4Code/CodeWiki); CodeWiki-Plus has evolved independently on top of it — many thanks to the original authors. Influenced by:

- [codebase-memory-mcp](https://github.com/nicobailon/codebase-memory-mcp) — SQLite persistent cache, cross-session reuse
- [nashsu/llm_wiki](https://github.com/nashsu/llm_wiki) — Structured knowledge layer, page type routing
- [Tencent/WeKnora](https://github.com/Tencent/WeKnora) — External doc management, health checks
- [TencentCloud/TencentDB-Agent-Memory](https://github.com/TencentCloud/TencentDB-Agent-Memory) — Team memory fusion (distilling retrievable experience from conversations)
- [CodingHub](https://github.com/mambo-wang/CodingHub) — MCP Server best practices

Paper: [CodeWiki: Evaluating AI's Ability to Generate Holistic Documentation for Large-Scale Codebases](https://arxiv.org/abs/2510.24428)

---

## License

MIT

---

<p align="center">
  <img src="img/thankyou.png" alt="Thank You" width="700" />
</p>
