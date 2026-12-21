---
type: Module
title: CLI_Commands
description: 定义 CodeWiki Click 命令入口，覆盖文档生成、配置、查询、IDE 接线、装机、技能同步、升级与数据迁移。
metadata:
  resource: codewiki/cli/commands/
tags: [cli, click, commands, generation, migration, ide-integration]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z }
status: stable
stale_after: 2027-02-28
sources:
  - { id: main, resource: "repo://codewiki/cli/main.py", title: CLI 根入口与命令注册 }
  - { id: generate, resource: "repo://codewiki/cli/commands/generate.py", title: generate 命令 }
  - { id: config, resource: "repo://codewiki/cli/commands/config.py", title: config 命令组 }
  - { id: setup, resource: "repo://codewiki/cli/commands/setup.py", title: setup 五段式装机 }
  - { id: agents_md, resource: "repo://codewiki/mcp/tools/agents_md.py", title: AGENTS.md 托管块写入 }
  - { id: install_hooks, resource: "repo://codewiki/cli/commands/install_hooks.py", title: install-hooks 命令 }
  - { id: query, resource: "repo://codewiki/cli/commands/query.py", title: query 命令 }
  - { id: sync_skills, resource: "repo://codewiki/cli/commands/sync_skills.py", title: sync-skills 命令 }
  - { id: sync_commands, resource: "repo://codewiki/cli/commands/sync_commands.py", title: sync-commands 命令 }
  - { id: backfill, resource: "repo://codewiki/cli/commands/backfill_note_authors.py", title: 笔记作者回填 }
  - { id: migrate_team, resource: "repo://codewiki/cli/commands/migrate_team_layout.py", title: 团队布局迁移 }
  - { id: upgrade, resource: "repo://codewiki/cli/commands/upgrade.py", title: upgrade 命令 }
---

# CLI_Commands

## Architecture Overview

`codewiki/cli/main.py` 用 Click 注册命令，`main()` 在进入 Click 前调用自动升级检查。命令分为三条链路：生成链路读取配置并调用 `CLIDocumentationGenerator`；知识链路复用 MCP handler；集成链路修改宿主配置或同步技能/命令薄壳。迁移命令只操作既有知识资产或 Git 索引。

```mermaid
flowchart TD
    A[console script] --> B[main]
    B --> C[maybe_self_update]
    B --> D[Click cli]
    D --> E[generate]
    D --> F[config]
    D --> G[query]
    D --> H[setup]
    D --> I[install-hooks]
    D --> J[sync-skills]
    D --> K[migrate 与 backfill]
    D --> L[upgrade]
    D --> M[mcp]
    E --> N[ConfigManager]
    E --> O[CLIDocumentationGenerator]
    G --> P[handle_query_wiki]
    H --> Q[install_for_ide]
    H --> R[write .mcp.json]
    H --> J
    I --> Q
    J --> S[_PROMPT_REGISTRY]
    L --> T[self_update]
    M --> U[codewiki.mcp.server.main]
```

已注册命令：`config`、`generate`、`install-hooks`、`migrate-team-layout`、`backfill-note-authors`、`query`、`setup`、`sync-skills`、`upgrade`、`mcp`，以及 Click 内置版本选项和自定义 `version`。`sync_commands.py` 定义了 `sync-commands`，但 `main.py` 未导入或注册它；不能把它视为当前根 CLI 的可用子命令。

## Component Responsibilities

| 命令或组件 | 作用 | 写入副作用 |
|---|---|---|
| `main` / `cli` | 自动升级检查、Click 分发、顶层中断与未知异常处理 | 可能派生升级子进程 |
| `generate_command` | 校验配置和仓库，处理更新、分支、运行时参数，执行生成 | 输出目录、Git 分支、生成文档 |
| `config_group` / `config_set/show/validate/agent` | 持久设置、脱敏展示、连通性校验、默认指令 | `~/.codewiki` 配置和凭据 |
| `query_command` | 将 `query_wiki` 结果投影为定界文本 | 检索统计由 handler 决定；check 模式不记统计 |
| `setup` | 依次执行 schema 同步、hooks、`.mcp.json`、skills、AGENTS.md 五段 | 宿主配置、MCP 配置、技能目录、schema.yaml、AGENTS.md |
| `install_hooks` | 自动或显式 IDE 接线，支持只读状态与采集开关 | hook 脚本、settings/hooks、AGENTS.md |
| `sync_skills` / `sync_repo` | 编译 registry 与静态技能，覆盖并清理旧生成物 | `<ide>/skills/codewiki-*` |
| `sync_commands` | 把 registry 编译为命令薄壳 | `<ide>/commands/codewiki/*.md`；未挂载 |
| `backfill_note_authors_command` | 从 Git 创建提交或显式默认值补作者 | notes frontmatter |
| `migrate_team_layout_command` | 取消跟踪可重建文件并补 `.gitignore` | Git 索引与 `.gitignore` |
| `upgrade_command` | 查询版本或前台安装 | 当前 Python 环境包文件 |

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `generate_command` | 8 | 5 | 配置、仓库、增量更新、分支与运行时覆盖交织 |
| `config_validate` | 5 | 3 | 五步校验，默认真实调用模型列表 API |
| `config_set` | 4 | 2 | 输入预校验与正整数下限 |
| `setup` | 5 | 3 | 五段独立失败，不回滚，dry-run 行为不对称 |
| `install_hooks` | 6 | 3 | 显式目录安全闸门与已移除参数硬失败 |
| `sync_skills.sync_repo` | 4 | 3 | 全量覆盖并 prune 前缀目录 |
| `sync_commands` | 4 | 2 | 排除 codebuddy，空目标兜底 trae |
| `query_command` | 4 | 2 | 参数限幅、handler 复用、错误退出码 |
| `backfill_note_authors._run` | 4 | 2 | 作者优先级明确，未知来源不猜测 |
| `migrate_team_layout._run` | 4 | 2 | 输出目录必须在仓库内，不提交不删盘 |

## Business Constraints

### `generate_command`

1. 配置不存在或 `is_configured()` 为假时停止，不能进入生成（confidence: 0.99）。
   > Evidence: `raise ConfigurationError("Configuration not found or invalid...")` 与 `if not config_manager.is_configured(): raise ...` — 缺 API key 同样阻断。
2. `--update` 且 HEAD 未变时直接成功退出，不调用生成器（confidence: 0.99）。
   > Evidence: `if changed_files is not None and len(changed_files) == 0: ... sys.exit(EXIT_SUCCESS)` — “无变化”依赖 `metadata.json` 中 `generation_info.commit_id`。
3. 无法确定变更集时 `_detect_changed_files` 返回 `None`，命令继续全量生成而非报错（confidence: 0.99）。
   > Evidence: 缺元数据、无 commit、Git 访问失败、diff 失败均 `return None` — 增量失败会退化为全量。
4. `--create-branch` 要求 Git 仓库且工作区干净；命令在适配器创建前自行检查一次（confidence: 0.99）。
   > Evidence: `if not is_git_repository(repo_path): ...`；`check_clean_working_directory()` 失败抛 `RepositoryError` — [GitManager](../../../codewiki/cli/git_manager.py) 内还有第二道检查。
5. 非 update 模式覆盖已有 Markdown 输出前会交互确认，默认值为是（confidence: 0.99）。
   > Evidence: `click.confirm(f"{output_dir} already contains documentation. Overwrite?", default=True)` — 自动化管道需注意该提示。
6. 运行时指令与持久指令按字段合并，运行时非空字段优先（confidence: 0.99）。
   > Evidence: 五处 `runtime_instructions.X or config.agent_instructions.X` — 不能用运行时空字符串清空持久值。
7. token 与深度参数仅 `None` 表示未覆盖，显式 0 会穿透到后端（confidence: 0.99）。
   > Evidence: `max_tokens if max_tokens is not None else config.max_tokens` — generate 没有 `config set` 的正整数检查。
8. 中断退出码为 130，领域异常沿用各自退出码（confidence: 0.99）。
   > Evidence: `except KeyboardInterrupt: ... sys.exit(130)`；`ConfigurationError/RepositoryError/APIError` 分别使用 `e.exit_code`。

### 增量失效 `_invalidate_affected_modules`

1. 组件路径与变更文件按双向子串匹配，命中模块及其所有祖先，并额外删除 `overview.md`（confidence: 0.99）。
   > Evidence: `changed_file in comp or comp in changed_file`；`for parent in parent_names: modules_to_invalidate.add(parent)`；`add("overview")` — 不是结构化路径相等匹配，可能误失效。
2. 删除目标是 `<output_dir>/<模块名>.md`，不按嵌套 children 路径拼目录（confidence: 0.99）。
   > Evidence: `doc_path = output_dir / f"{mod_name}.md"` — 与当前平铺文档布局相关，布局变化需同步调整。

### `config_set`、`config_show`、`config_validate`

1. 四项 token/深度参数必须为正整数，检查位于命令层（confidence: 0.99）。
   > Evidence: `if max_tokens < 1: raise ConfigurationError("max_tokens must be a positive integer")`，其余三项同构。
2. `config validate` 默认执行真实 API 请求，只有 `--quick` 跳过（confidence: 0.99）。
   > Evidence: `if not quick: ... client.models.list()` — validate 不是纯离线格式检查。
3. Azure 判定同时看 provider 与 URL；Anthropic 判定只看 URL 域名（confidence: 0.99）。
   > Evidence: `provider == "azure-openai" or ".openai.azure.com" in base_url_lower`；`elif "api.anthropic.com" in base_url_lower` — 自定义代理的 SDK 路径可能不同。
4. 非 verbose 的 API key 成功消息固定声称存于 keychain，即使实际已降级（confidence: 0.96）。
   > Evidence: `click.secho("✓ API key present (stored in keychain)", fg="green")` 无存储条件分支 — 展示文案不能作为存储事实。
5. JSON show 输出把降级存储标为 `encrypted_file`，而实现写的是明文 JSON（confidence: 0.99）。
   > Evidence: `"api_key_storage": "keychain" if manager.keyring_available else "encrypted_file"` 对比 `_save_api_key_to_file` 的 `json.dumps(data)` — 文案与实现不一致。

### `setup`

1. 五段分别捕获异常，全部尝试后汇总失败；已成功段不回滚（confidence: 0.99）。
   > Evidence: 五个独立 `try/except` 累加 `failures`，末尾 `raise click.ClickException(...)` — 失败退出由 Click 处理。
2. dry-run 只真正拦截 `.mcp.json` 写盘，hook/skill 仅打印计划（confidence: 0.99）。
   > Evidence: `_run_hook_segment` 在 dry-run 时直接 return；`_write_mcp_json` 在写盘前 return `preview`；skill 调用 `sync_repo(..., dry_run)` — 三段都无写入，但实现粒度不同。
3. 既有 `.mcp.json` 非法、顶层非对象或 `mcpServers` 非对象都硬失败，不自动修复（confidence: 0.99）。
   > Evidence: 三处 `raise click.ClickException(...)` — 保留其他顶层键和 server，仅覆盖 `mcpServers.codewiki`。
4. 显式 `--ide` 的 hook 段不创建缺失配置目录（confidence: 0.99）。
   > Evidence: `if spec.get("dir") and not (repo_path / str(spec["dir"])).is_dir(): raise ...` — 与 install-hooks 的 `--create-dir` 行为不同。
5. schema 段调用 `sync_schema_defaults`，`missing` 状态只提示跳过，`invalid` 计入失败；`--upgrade-schema` 只升级仍精确匹配历史 3 章节默认的列表（confidence: 0.99）。
   > Evidence: `schema_result.status == "missing"` 分支只 echo；`invalid` 分支 `failures.append("schema")`；升级语义见 [MCP_Tools_Dependency](MCP_Tools_Dependency.md) 的 Schema Default Sync Contract。
6. agents-md 段在无 `module_tree.json` 时静默跳过；块被手工改动时抛 `ManagedContentConflict`，需 `--force` 覆盖（confidence: 0.99）。
   > Evidence: `if not mt_path.exists(): return`；`except ManagedContentConflict` 转 `click.ClickException("...请加 --force 覆盖")` — 单仓 setup 现在会重渲染 AGENTS.md 托管块，多仓由 `init_workspace` 刷新。

### `install_hooks`

1. 隐藏的已移除参数 `--active-settle`、`--mode` 一旦传入立即报用法错误（confidence: 0.99）。
   > Evidence: 两个 `if ... is not None: raise click.UsageError(...)` — 不静默兼容旧脚本。
2. `--status` 为只读并退出 0；配置损坏在状态枚举中视为未接线（confidence: 0.99）。
   > Evidence: `_echo_status(...); sys.exit(0)`；`_iter_settings_commands` 捕获 `OSError/json.JSONDecodeError` — 不触发修复。
3. 显式 `--ide` 接线 hook 档宿主时默认要求目录已存在，只有 `--create-dir` 放行（confidence: 0.99）。
   > Evidence: `if spec.get("dir") and not create_dir and wiring_of(target) != "prompt": ... raise IdeWiringError` — 防止替用户凭空声明使用某 IDE。
4. 无 IDE 参数时 `--create-dir` 无意义并报错（confidence: 0.99）。
   > Evidence: `if create_dir: raise IdeWiringError("--create-dir only makes sense together with --ide")`。
5. `--capture off` 只关闭采集注册，不关闭任务关联、技能提示和主动沉淀（confidence: 0.99）。
   > Evidence: 参数说明与 `install_for_ide(capture=capture_on)` 一致；底层只摘除 end hook — 语义由适配工具执行。
6. 未检测到 IDE 时命令成功退出 0（confidence: 0.99）。
   > Evidence: 提示后 `sys.exit(0)` — 自动检测无目标不是失败。

### `sync_skills` 与 `sync_commands`

1. 技能渲染集合包含 registry 薄壳和静态 `codewiki-setup`，prune 以该全集为准（confidence: 0.99）。
   > Evidence: `results.extend(_render_static(lang))`；`keep = {dir_name for dir_name, _, _ in rendered}` — 静态资产不会被当旧技能删除。
2. prune 只删除非符号链接、名称以 `codewiki-` 开头的目录（confidence: 0.99）。
   > Evidence: `entry.is_dir() and not entry.is_symlink() and entry.name.startswith(_SKILL_PREFIX)` — 用户其他前缀技能不动，但用户自建同名前缀目录可能被删。
3. 技能目录名固定 `codewiki-<kebab-name>`，中文 frontmatter name 才本地化（confidence: 0.99）。
   > Evidence: `_render_all` 使用 `f"{_SKILL_PREFIX}{name}"`，`_localized_skill_name` 在 zh 时使用 title — prune 锚点不随语言变化。
4. registry 标 `auto` 的技能不写 `disable-model-invocation`，其余写 `true`（confidence: 0.99）。
   > Evidence: `if meta.get("auto"): invocation_line = "# model-invocable" else: ... true` — 文件是否可自动路由由 registry 决定。
5. 命令薄壳跳过 codebuddy，无其他目标时兜底 `.trae`；技能同步不跳过 codebuddy（confidence: 0.99）。
   > Evidence: `_resolve_targets` 分别实现 `ide != "codebuddy"` 与 `detect_ide_dirs(repo)` — 两条同步链路策略不同。
6. 命令薄壳全量覆盖但不清理旧文件；技能同步全量覆盖且 prune（confidence: 0.99）。
   > Evidence: `write_text(content)` 与 `_prune_stale_skills(...)` 的有无 — 从命令迁移到技能时旧 commands 需手工清理。

### `query_command`

1. `top` 限幅到 1–20，expand 字符预算限幅到 500–20000，非法值回退 3000（confidence: 0.99）。
   > Evidence: `max(1, min(20, top))`；`max(500, min(20000, int(expand)))`；`except ValueError: max_chars = 3000`。
2. 无 repowiki 目录退出 2；handler 异常或返回 error 退出 1（confidence: 0.99）。
   > Evidence: 三处显式 `sys.exit(2/1)` — 调用方可以区分目标缺失与检索失败。
3. 直接调用 `handle_query_wiki(arguments, SessionStore())`，没有第二套搜索实现（confidence: 0.99）。
   > Evidence: `raw = handle_query_wiki(arguments, SessionStore())` — 排序、scope、类型过滤语义与 MCP 共用。
4. 输出采用起止定界符，check 模式只打印相关性、分数和前列标题（confidence: 0.99）。
   > Evidence: `_render_result_block` 的 `mode == "check"` 分支 — 适合 Agent  shell 管道读取。

### 回填、迁移与升级

1. 作者优先级为显式 `--author` > Git 创建提交作者 > `--default`；无来源且无默认值则跳过（confidence: 0.99）。
   > Evidence: `_run` 中三个顺序分支；无来源进入 `skipped` — 不用当前 Git 用户猜测。
2. Git 作者查询刻意不用 `--follow`，超时 15 秒，取最后一条新增记录（confidence: 0.99）。
   > Evidence: `["git", "-C", ..., "log", "--diff-filter=A", "--format=%an", "--", note_rel]`；`stdout.strip().splitlines()[-1]` — 代码注释说明避免多文件历史误判。
3. 团队布局迁移不提交、不删盘；自定义输出目录必须位于仓库内（confidence: 0.99）。
   > Evidence: `output_dir.relative_to(repo_root.resolve())` 失败退出 2；底层调用 `untrack_files` 与 `ensure_gitignore_entries`。
4. `upgrade --check` 永不安装；无 `--check` 时把前台升级退出码直接作为命令退出码（confidence: 0.99）。
   > Evidence: `raise SystemExit(self_update.run_foreground_upgrade())` — major 更新由 self_update 提示手动安装。

## 关键接口与边界

- `parse_patterns` 在 `generate.py` 与 `config.py` 各有一份相同实现：按逗号切分、去空白、丢空项；没有通配符语义校验。
- `generate` 创建的 `GenerationOptions(...)` 未赋值给变量，也未传给适配器；它不驱动分支、Pages 或缓存行为。
- `config agent --clear` 用无参 `AgentInstructions()` 替换旧值，但该对象 `doc_type` 默认仍为 `design`；`is_empty()` 因默认 doc_type 而非空，清空结果仍会序列化 `doc_type: design`。
- `setup` 的 MCP 命令固定为 `python3 -m codewiki.mcp.server`（Windows 为 `python`），不会写当前虚拟环境绝对路径。
- 根 `main()` 捕获未处理异常后退出 1；领域异常若已由命令处理，不会再进入该兜底。

## Cross-References

- 生成编排：[`CLI_Adapter`](CLI_Adapter.md)。
- 配置、凭据、任务、Git 与 HTML：[`CLI_Config`](CLI_Config.md)。
- 日志、校验、IDE 配置工具与自升级：[`CLI_Utils`](CLI_Utils.md)。
- 独立迁移脚本：[`MaintenanceScripts`](MaintenanceScripts.md)。
- 查询实现：`repo://codewiki/mcp/tools/knowledge_loop.py`；接线注册表：`repo://codewiki/mcp/tools/hook_registry.py`。
