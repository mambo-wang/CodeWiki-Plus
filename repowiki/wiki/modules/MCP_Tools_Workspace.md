---
type: Module
title: MCP Tools Workspace 多仓布局、初始化与 Agent 集成
description: 发现并解析 colocated/centralized 工作区，管理 bootstrap 注册表、repo-map、provenance、AGENTS.md、hook、CBM、HTML 导出和旧版生成入口。
metadata:
  resource: codewiki/mcp/tools/
tags: [mcp, workspace, centralized, colocated, provenance, bootstrap, agents-md, hooks, cbm, html-export]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z }
status: stable
stale_after: 2027-02-28
sources:
  - { id: workspace-layout, resource: "repo://codewiki/mcp/tools/workspace_layout.py", title: "工作区发现、写路由与 provenance" }
  - { id: workspace-bootstrap, resource: "repo://codewiki/mcp/tools/workspace_bootstrap.py", title: "工作区初始化与业务仓注册移除" }
  - { id: init-wiki, resource: "repo://codewiki/mcp/tools/init_wiki.py", title: "单仓与中心化 Wiki 树初始化" }
  - { id: agents-md, resource: "repo://codewiki/mcp/tools/agents_md.py", title: "AGENTS.md 标记块 upsert" }
  - { id: team-layout, resource: "repo://codewiki/mcp/tools/team_layout.py", title: "Git 派生物忽略与取消跟踪" }
  - { id: hook-registry, resource: "repo://codewiki/mcp/tools/hook_registry.py", title: "多 Agent hook 家族注册表" }
  - { id: cbm-integration, resource: "repo://codewiki/mcp/tools/cbm_integration.py", title: "CBM 图能力委托与回退" }
  - { id: html-export, resource: "repo://codewiki/mcp/tools/html_export.py", title: "单文件 Wiki HTML 导出" }
  - { id: legacy-tools, resource: "repo://codewiki/mcp/tools/legacy_tools.py", title: "旧版文档生成与模块树读取" }
---

# MCP Tools Workspace

本模块决定“哪个仓库的知识写到哪里”，并维护多仓工作区的外围契约。中心化布局把业务仓代码与共享 Wiki 分离；colocated 布局保留每仓独立 `repowiki/`。工作区初始化、业务仓注册、共享页 provenance、Agent 指令注入和派生物治理都在这一层完成。布局解析是纯函数，bootstrap 与 HTML/CBM 是带副作用的适配层。

## Architecture Overview

```mermaid
flowchart TD
    Repo[repo_path] --> Discover[向上寻找 repowiki/.meta/workspace.json]
    Discover --> Found{找到 config}
    Found -->|否| Local[repo/repowiki colocated]
    Found -->|是| Layout[读取 wiki_layout]
    Layout --> Member{首级目录在 bootstrap 注册表}
    Member -->|否| Local
    Member -->|是| Kind{layout}
    Kind -->|colocated| Local
    Kind -->|centralized| Central[workspace/repowiki]
    Central --> Partition[wiki/modules repo 分区]
    Central --> Shared[共享池 pages 与 metadata provenance]
    Write[write or query] --> Route[default_output_dir routing_for_write]
    Route --> Local
    Route --> Central
    Init[init_workspace] --> Gate{首次且无 layout}
    Gate -->|是| Ask[needs_layout_decision 不写文件]
    Gate -->|否| Mode{初始化痕迹完整}
    Mode -->|是| Adopt[clone-only adoption]
    Mode -->|否| Full[创建 skeleton 与注册表]
    Adopt --> Clone[同步缺失 clone]
    Full --> Clone
    Clone --> Agents[AGENTS.md 与 repo-map]
    Add[add_workspace_repo] --> Register[四个 artifacts 先注册]
    Register --> Clone
    Remove[remove_workspace_repo] --> Clean[注册 repo-map provenance 与缓存]
    Clean --> Delete[仅删除普通 clone 目录]
    Hooks[hooks.yaml] --> Registry[agent family wiring]
    CBM[CBM MCP] --> Fallback[成功合并 失败返回 None]
    Close[close_session] --> HTML[wiki-export.html]
```

唯一工作区发现信号是 `<dir>/repowiki/.meta/workspace.json`（`codewiki/mcp/tools/workspace_layout.py:10`）。bootstrap 注册表不是发现信号，而是 membership 判定输入。因此一个随意创建的 `repowiki/` 目录或 bootstrap 脚本不会把普通仓库自动变成中心化成员。

## Component Responsibilities

| 组件 | 直接职责 |
|---|---|
| `workspace_layout.find_workspace_root` | 向上发现 workspace config，停止在仓库边界 |
| `workspace_layout.resolve_workspace` | 结合 config 与注册表判定 root、layout、member |
| `workspace_layout.default_output_dir` | 中心化 member 路由到 workspace corpus，其余保持 repo/repowiki |
| `workspace_layout.is_foreign_output_dir` | 识别并忽略调用方的外部 output_dir 覆盖 |
| `workspace_layout.routing_for_write` | 仅对中心化 corpus 返回注册 repo 分区名 |
| `workspace_layout.merge_provenance` | 合并或显式替换 repo/repos，并写入 metadata |
| `workspace_bootstrap.handle_init_workspace` | 首次布局决策、完整初始化与 clone-only adoption |
| `workspace_bootstrap.handle_add_workspace_repo` | 更新 bootstrap、gitignore、repo-map、AGENTS，再默认 clone |
| `workspace_bootstrap.handle_remove_workspace_repo` | 注销 repo、清理知识与分析缓存、删除普通 clone |
| `init_wiki.handle_init_wiki` | 创建 Wiki 目录和模板，集中布局下跳过业务仓注入 |
| `agents_md._upsert_marked_section` | 只替换 marker 块，保留外部内容并避免无变化写入 |
| `team_layout.ensure_gitignore_entries` | 幂等追加派生物忽略块 |
| `team_layout.untrack_files` | 用 git rm --cached 取消跟踪，保留工作树文件 |
| `hook_registry.load_registry` | 按 mtime 缓存 hooks.yaml，按 family 适配 Agent |
| `cbm_integration.*` | 有界委托 CBM，失败返回 None 交由本地回退 |
| `html_export.generate_html_export` | 生成内嵌页面、搜索和 Mermaid CDN 的单文件 HTML |
| `legacy_tools.handle_generate_docs` | 依赖本地 LLM 配置的旧版一次性生成入口 |
| `legacy_tools.handle_get_module_tree` | 通过 analysis metadata resolver 读取模块树摘要 |

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `handle_remove_workspace_repo` | 7 | 6 | 注册先清理、共享知识保留、symlink 跳过与不可逆删除 |
| `handle_init_workspace` | 7 | 5 | 首次布局闸门、两种重入模式与 clone 失败降级 |
| `handle_add_workspace_repo` | 6 | 4 | 四 artifact 先注册、URL 校验与 clone 不回滚 |
| `resolve_workspace` / `routing_for_write` | 6 | 4 | config 加 membership 双判定与 corpus 精确匹配 |
| `merge_provenance` | 5 | 3 | 默认并集、显式替换、metadata 折叠与 canonical line |
| `handle_init_wiki` | 5 | 3 | 输出目录纯函数、模板跳过与中心化业务仓清洁 |
| `_upsert_marked_section` | 4 | 2 | marker 边界、内容相同不写与外部内容保留 |
| `ensure_gitignore_entries` / `untrack_files` | 4 | 3 | 幂等忽略、15 秒 Git 上限与只取消跟踪 |
| `hook_registry` | 4 | 3 | mtime 缓存、三级解析与只检测不创建 |
| `cbm_integration` | 4 | 3 | 超时、depth 上限与 None 回退 |
| `generate_html_export` | 3 | 2 | 轻量 Markdown、CDN 依赖与失败返回 None |
| `handle_generate_docs` | 4 | 2 | 配置与 API key 门槛、布局推导输出 |

## Layout Resolution and Write Routing

`resolve_workspace(repo_path)` 先 resolve 输入路径并按进程路径缓存。向上发现 config 后，读取 `wiki_layout`，取 repo 相对 workspace 的首级目录名，再检查它是否出现在 bootstrap 注册表中。只有 `layout=centralized` 且 member 为真时才返回 centralized resolution。

三态回退保持兼容：

| 情况 | 输出目录 | 说明 |
|---|---|---|
| 无 workspace config | `<repo>/repowiki` | 单仓或未知目录 |
| 有 config 但目录未注册 | `<repo>/repowiki` | 不因位于 workspace 下就强制中心化 |
| colocated member | `<repo>/repowiki` | 每仓独立知识库 |
| centralized member | `<workspace>/repowiki` | 单一共享语料 |

`default_output_dir()` 在 centralized member 下返回 workspace corpus，其余返回 repo/repowiki（`codewiki/mcp/tools/workspace_layout.py:150-160`）。`is_foreign_output_dir()` 比较调用方 output_dir 与推导值；不同则返回外部路径，调用方应忽略并警告，不能借此把知识写到任意目录。

`routing_for_write()` 只有同时满足“centralized member”和“output_dir 正是 workspace repowiki”才返回 repo 分区名（`codewiki/mcp/tools/workspace_layout.py:208-231`）。显式自定义目标保留旧路由，避免布局规则污染外部导出或测试目录。

### Business Constraints

- 工作区发现只能依赖 workspace.json，不能依赖 bootstrap 脚本存在。 (confidence: 0.99)
  > Evidence: 模块 docstring 明确 `Discovery signal is <dir>/repowiki/.meta/workspace.json only` — `codewiki/mcp/tools/workspace_layout.py:10`。
- 未注册目录即使位于 workspace 下也不得中心化路由。 (confidence: 0.98)
  > Evidence: `member = first is not None and first in read_registration_table_names(root)` — `codewiki/mcp/tools/workspace_layout.py:138`。
- 写路径必须忽略外部 output_dir 覆盖。 (confidence: 0.98)
  > Evidence: `is_foreign_output_dir` docstring 明确 output_dir 是 repo_path 的纯函数 — `codewiki/mcp/tools/workspace_layout.py:168-173`。
- 只有 output_dir 精确等于 corpus 时才写 repo 分区。 (confidence: 0.96)
  > Evidence: `if Path(output_dir).resolve() != expected: return None` — `codewiki/mcp/tools/workspace_layout.py:226-227`。
- [candidate] 长生命周期进程应在注册表变化时主动清除解析缓存。 (confidence: 0.5)
  > Evidence: `_cache` 按 repo path 缓存且提供 `clear_cache()`，但未见生产调用方自动监听注册表；需确认进程内一致性策略。

## Provenance and Shared Pool

共享池页面允许不同 repo 更新正文，但来源不能最后一次写入覆盖。`merge_provenance` 默认计算 `old ∪ new ∪ writing_repo`，显式 `scope="global"` 清空来源，显式 repo list 精确替换。

canonical 形式是单来源 `repo: "<n>"`、多来源 `repos: [...]`、global 无行。所有 provenance 必须写在 frontmatter 的 `metadata:` 下；顶层 `repo:` 会触发 OKF conformance lint。`parse_scope_arg` 接受 list、单 repo 名、逗号分隔字符串和 global/product/product-line/全局别名，拒绝空 list。

`read_provenance` 兼容顶层与 metadata 的 `repo`/`repos`，读取 scalar 或 JSON list。移除业务仓时，共享页执行 provenance scrub；若剩余来源为空，则写成 global/orphan，交给 lint 和人工决定，不自动删除知识。

### Business Constraints

- 默认 provenance 只能增长，不能因共享页覆盖而缩小。 (confidence: 0.98)
  > Evidence: `union = read_provenance(old_content) | read_provenance(new_content)`，再并入 writing repo — `codewiki/mcp/tools/workspace_layout.py:335-338`。
- 显式 global 必须移除所有 repo 来源。 (confidence: 0.97)
  > Evidence: `if explicit_scope == "global": ordered = []` — `codewiki/mcp/tools/workspace_layout.py:330-331`。
- provenance 必须放在 metadata 下。 (confidence: 0.99)
  > Evidence: docstring 说明顶层 repo 会触发 `okf_conformance` — `codewiki/mcp/tools/workspace_layout.py:324-328`。
- 共享页来源移除不得自动删除页面。 (confidence: 0.96)
  > Evidence: `_cleanup_centralized_knowledge` 对共享页 scrub provenance，唯一来源页变 global/orphan — `codewiki/mcp/tools/workspace_bootstrap.py:1031-1088`。

## Workspace Initialization

harness workspace 承载独立 git clones，不是 submodules。bootstrap 注册表是 membership 单源，`bootstrap.sh` 与 `bootstrap.ps1` 同步维护。repo 名只允许字母数字、`.`、`_`、`-`，拒绝 `.`、`..`；URL 拒绝引号和换行，避免脚本注入与表格损坏。PowerShell 脚本使用 UTF-8 BOM 以兼容 Windows PowerShell 5.1，shell 脚本不能带 BOM。

`handle_init_workspace` 首次初始化时，如果 skeleton 不完整、没有 layout config 且调用方未传 `layout`，返回 `needs_layout_decision`，并且不写任何文件（`codewiki/mcp/tools/workspace_bootstrap.py:732-752`）。调用方 Agent 必须把两种布局呈现给用户，再带选择重试。

重入分两种模式：

| 模式 | 判定 | 行为 |
|---|---|---|
| clone-only adoption | bootstrap 注册表、.gitignore、repowiki skeleton 等痕迹完整 | 只补缺失 clone、修复忽略项、回填 layout、内容感知刷新 AGENTS |
| full flow | 任一初始化痕迹缺失 | 创建缺失 artifact，采用已持久化 layout，刷新工具维护块并 clone |

两种布局都会持久化 `wiki_layout`。已初始化 workspace 拒绝原地切换 layout；legacy 无 config 的 adoption 默认 colocated 并回填。clone 失败只产生 warning，不回滚注册，因为 bootstrap 脚本可在网络恢复后重试。

### Business Constraints

- 首次初始化缺少布局选择时必须零写入。 (confidence: 0.99)
  > Evidence: `status="needs_layout_decision"` 与 `Nothing was written` — `codewiki/mcp/tools/workspace_bootstrap.py:733-747`。
- 已初始化 workspace 不得原地切换布局。 (confidence: 0.98)
  > Evidence: clone-only 与 full flow 均拒绝冲突 layout，要求 manual migration — `codewiki/mcp/tools/workspace_bootstrap.py:455-459,537-542`。
- clone 失败不得回滚注册。 (confidence: 0.97)
  > Evidence: `clone failed but registration is complete` — `codewiki/mcp/tools/workspace_bootstrap.py:919-923`。
- PowerShell 脚本必须带 BOM，shell 脚本必须不带 BOM。 (confidence: 0.98)
  > Evidence: 模块注释说明 BOM-less PS1 在 Windows PowerShell 5.1 被按 ANSI 解码，而 shell BOM 会破坏 shebang — `codewiki/mcp/tools/workspace_bootstrap.py:94-97`。
- repo 名与 URL 必须校验后才能写入脚本。 (confidence: 0.96)
  > Evidence: `_validate_repo_args` 拒绝 `.`/`..`、非法名字、引号和换行 — `codewiki/mcp/tools/workspace_bootstrap.py:128`。

## Add and Remove Workspace Repo

`handle_add_workspace_repo` 接收 `url`、可选 `name`、`clone=True`、`clone_timeout=600`。名字缺省时从 clone URL 推导。它先更新四个 artifact：bootstrap.sh、bootstrap.ps1、.gitignore、repo-map.md，然后默认 clone。centralized 下注册时创建 `repowiki/wiki/modules/<repo>/`，并移除业务仓 AGENTS.md 的 CodeWiki block，避免留下指向不存在本地 repowiki 的死链接。

`handle_remove_workspace_repo` 的清理顺序是：

1. 从 bootstrap 两个注册表删除 repo；
2. 删除 .gitignore 行、repo-map 导航行与章节；
3. centralized 下删除 modules partition；
4. 共享页 scrub provenance，不自动删除共享知识；
5. 清理 analyze_workspace 的 routes、links、infra、overview 缓存；
6. 最后删除普通 clone 目录。

目录删除使用 `dest.is_dir() and not dest.is_symlink()` 判定（`codewiki/mcp/tools/workspace_bootstrap.py:1286-1288`）。symlink 或非普通目录跳过。Windows 只读 pack 文件通过 `_rmtree_clear_readonly` 清除 readonly 后重试；仍失败则抛错，不能把半删除 clone 报告为 deleted。该操作不可逆。

### Business Constraints

- 添加 repo 必须先完成注册，再尝试 clone。 (confidence: 0.98)
  > Evidence: docstring 明确 registration written first，clone failure never rolls back — `codewiki/mcp/tools/workspace_bootstrap.py:848-849`。
- centralized 注册必须移除业务仓 CodeWiki 指令块。 (confidence: 0.97)
  > Evidence: centralized clone 成功后调用 `remove_codewiki_block` — `codewiki/mcp/tools/workspace_bootstrap.py:769-776`。
- 删除 clone 前必须完成注册与知识清理。 (confidence: 0.96)
  > Evidence: `Directory deletion happens after the registration is safely gone` — `codewiki/mcp/tools/workspace_bootstrap.py:1283`。
- symlink 不得被 rmtree 跟随删除。 (confidence: 0.99)
  > Evidence: `if dest.is_dir() and not dest.is_symlink():` — `codewiki/mcp/tools/workspace_bootstrap.py:1286`。
- 删除失败必须显式报错，不能报告成功。 (confidence: 0.95)
  > Evidence: `_rmtree_clear_readonly` 重试失败后让 rmtree 抛错 — `codewiki/mcp/tools/workspace_bootstrap.py:958-963`。

## Wiki Initialization and AGENTS.md

`handle_init_wiki` 创建 `wiki/modules`、`entities`、`concepts`、`sources`、`comparisons`、`queries` 和 `notes`，复制 schema、ontology、review checklist。已存在的模板默认跳过，保护用户定制；`overwrite_schema=False` 是默认值。

输出目录由 `default_output_dir(repo_path)` 推导，调用方覆盖被忽略（`codewiki/mcp/tools/init_wiki.py:185-189`）。centralized member 确保 modules partition，但跳过业务仓 .gitignore 修改和 AGENTS.md CodeWiki block 注入，因为 workspace corpus 与 workspace AGENTS.md 已治理路由。

AGENTS.md 使用两套独立 marker：CodeWiki usage 与 workspace conventions。`_upsert_marked_section` 找到 marker 时只替换块内内容，无 marker 时追加到文件尾；块外用户内容始终保留。内容相同不写（返回 `unchanged`），避免 mtime churn。`force=False` 时检测到托管块被手工修改会抛 `ManagedContentConflict`，要求显式 `--force` 才覆盖——托管块冲突是显式决策，不是静默覆盖。`write_agents_md` 不再静默吞异常：I/O 或模板失败会抛出，由不得阻断的调用方（session cleanup、workspace adoption）自行 try/except。模块列表受 injection budget 限制，超限折叠为指针。`remove_codewiki_block()` 失败只记录，不阻断 centralized 注册。

### Business Constraints

- 已存在 schema、ontology、checklist 默认不得覆盖。 (confidence: 0.98)
  > Evidence: `overwrite_schema=False`，目标存在时返回 already exists/skipped — `codewiki/mcp/tools/init_wiki.py:60-128`。
- centralized 业务仓不得重新注入本地 Wiki 指令。 (confidence: 0.98)
  > Evidence: `_centralized` 下 gitignore 与 AGENTS.md 写入均 skipped — `codewiki/mcp/tools/init_wiki.py:238-268`。
- AGENTS.md 相同内容不得重复写盘。 (confidence: 0.97)
  > Evidence: `Content-identical upserts write nothing (no mtime churn)` — `codewiki/mcp/tools/agents_md.py:43`。
- 工具维护块之外的内容必须保留。 (confidence: 0.98)
  > Evidence: marker upsert 只替换 delimited block — `codewiki/mcp/tools/agents_md.py:35-40`。
- 托管块被手工修改后必须要求显式 force，不得静默覆盖。 (confidence: 0.96)
  > Evidence: `force=False` 时内容不同抛 `ManagedContentConflict` — 手工修改是用户意图，覆盖需显式授权。

## Git Derivative Governance

可重建派生物不应进入 Git。`team_layout.find_repo_root` 从起点向上找 `.git`，不依赖 Git 命令，因此 bare subtree checkout 也可用。`ensure_gitignore_entries` 幂等追加带 marker 的忽略块，只添加缺失行。`untrack_files` 使用 `git rm --cached --`，只取消跟踪，不删除工作树文件。

所有 Git 子命令经 `run_git_bounded`，硬超时 15 秒（`codewiki/mcp/tools/team_layout.py:35,61`）。失败降级为 nothing found/nothing done，不让本地 Git 操作无限阻塞初始化或迁移。

### Business Constraints

- 派生物治理只能取消跟踪，不能删除工作树文件。 (confidence: 0.99)
  > Evidence: `untrack_files` 使用 `git rm --cached` — `codewiki/mcp/tools/team_layout.py:139-140`。
- Git 操作必须有硬超时。 (confidence: 0.97)
  > Evidence: `_GIT_TIMEOUT = 15` 并委托 `run_git_bounded` — `codewiki/mcp/tools/team_layout.py:35,54-61`。
- .gitignore 追加必须幂等。 (confidence: 0.97)
  > Evidence: 只写 missing lines，并用 marker block 包裹 — `codewiki/mcp/tools/team_layout.py:105-132`。

## Hook Registry and CBM Fallback

`hook_registry` 读取 `codewiki/hooks.yaml`，按 mtime 缓存；损坏 YAML 返回空或部分 registry，不让消费者崩溃。agent 按 family 适配：claude、cursor、codex、trae、prompt。`prompt` family 用于没有 shell hook 的宿主，只注入 AGENTS.md。主动沉淀已固定启用（ADR-0014），`active_settle_of` 与支持矩阵中的主动沉淀列已移除。

- wiring 解析顺序：agent → family → 默认 `hook`。
- inject_file 解析顺序：agent → family → 默认 `AGENTS.md`。
- `family_event()` 为逻辑事件选择首个候选物理事件。
- `detect_project_agents()` 只检测已有 config_dir，不创建目录。

CBM 可用时委托 `trace_path`、`get_architecture`、`detect_changes`、`search_graph`。project key 将路径分隔符替换为 `-`。trace depth 最大 5，trace/detect 超时 30 秒，architecture 60 秒，search 15 秒。不可用、异常或超时返回 None，由本地 fallback。合并结果按 client_repo、server_repo、route_key 去重，并标 `source=cbm`。

### Business Constraints

- Agent 检测不得创建配置目录。 (confidence: 0.99)
  > Evidence: `detect_project_agents` 只检查 `(repo / config_dir).is_dir()` — `codewiki/mcp/tools/hook_registry.py:148-166`。
- wiring 必须允许 agent 覆盖 family 默认值。 (confidence: 0.97)
  > Evidence: 解析顺序 agent > family > 默认 hook — `codewiki/mcp/tools/hook_registry.py:124-134`。
- CBM 不可用必须返回 None，而不是伪造空成功。 (confidence: 0.98)
  > Evidence: 所有 CBM public functions 在 unavailable/failure 时返回 None — `codewiki/mcp/tools/cbm_integration.py:13-15`。
- CBM trace depth 不得超过 5。 (confidence: 0.97)
  > Evidence: `"depth": min(depth, 5)` — `codewiki/mcp/tools/cbm_integration.py:67`。

## HTML Export and Legacy Tools

`close_session` 可自动调用 `generate_html_export`，但它不是独立 MCP tool。导出文件为 `wiki-export.html`，内嵌 Wiki 页面、侧栏、客户端搜索和 Mermaid CDN。Markdown 转换仅支持标题、代码块、粗体、链接和列表，是轻量实现，不是完整 CommonMark 渲染器。无页面或异常返回 None。

`handle_generate_docs` 是旧版入口，需要先执行 `codewiki config set` 并配置 API key，然后走完整 `DocumentationGenerator` 一次性生成。输出目录同样由布局推导。`handle_get_module_tree` 通过 `resolve_analysis_meta_file()` 读取模块树以支持中心化 namespaced metadata，只返回树摘要与路径，不返回完整树。

### Business Constraints

- HTML 导出失败不得阻断 close_session。 (confidence: 0.95)
  > Evidence: 无页面或异常返回 None，由调用方决定是否忽略 — HTML 是可选派生物。
- 旧版生成入口必须有显式 LLM 配置。 (confidence: 0.98)
  > Evidence: `_load_config` 在未配置时抛错，API key 缺失返回错误 — `codewiki/mcp/tools/legacy_tools.py:83-114`。
- get_module_tree 只返回摘要，不传输完整模块树。 (confidence: 0.96)
  > Evidence: handler 构建缩进摘要并返回路径 — 避免大响应。

## Cross-References

- 写路径、页面路由和 output_dir 纯函数消费见 [MCP_Tools_DocWriter](./MCP_Tools_DocWriter.md)；本模块提供其布局与 provenance 原语。
- repo filter、共享页检索和 provenance 语义见 [MCP_Tools_Knowledge](./MCP_Tools_Knowledge.md)；查询范围必须遵循本模块 membership 规则。
- AGENTS.md 注入预算、layout lint 与派生物检查见 [MCP_Tools_Quality](./MCP_Tools_Quality.md)。
- 多仓 analyze_workspace、组件图和模块树见 [MCP_Tools_Analysis](./MCP_Tools_Analysis.md)；移除 repo 时本模块清理其 routes/links/infra/overview 缓存。
- 工作区初始化与 Agent 接线提示见 [MCP_Prompts](./MCP_Prompts.md)；首次布局决策必须交还用户，不能由工具静默选择。
