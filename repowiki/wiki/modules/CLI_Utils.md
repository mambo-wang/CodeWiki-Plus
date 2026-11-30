---
type: Module
title: CLI_Utils
description: 提供 CLI 与 MCP 共用的校验、错误、文件系统、进度、日志、IDE 接线和自动升级基础设施。
metadata:
  resource: codewiki/cli/utils/
tags: [cli, utilities, validation, errors, ide-hooks, self-update]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z }
status: stable
stale_after: 2027-02-28
sources:
  - { id: errors, resource: "repo://codewiki/cli/utils/errors.py", title: CLI 异常与退出码 }
  - { id: api_errors, resource: "repo://codewiki/cli/utils/api_errors.py", title: API 错误分类 }
  - { id: fs, resource: "repo://codewiki/cli/utils/fs.py", title: 原子文件系统工具 }
  - { id: validation, resource: "repo://codewiki/cli/utils/validation.py", title: 输入校验与语言探测 }
  - { id: repo_validator, resource: "repo://codewiki/cli/utils/repo_validator.py", title: 仓库与 Git 校验 }
  - { id: progress, resource: "repo://codewiki/cli/utils/progress.py", title: 阶段与模块进度 }
  - { id: logging, resource: "repo://codewiki/cli/utils/logging.py", title: CLI 日志 }
  - { id: ide_config, resource: "repo://codewiki/cli/utils/ide_config.py", title: IDE hook 与 prompt 接线 }
  - { id: instructions, resource: "repo://codewiki/cli/utils/instructions.py", title: 生成后操作指引 }
  - { id: self_update, resource: "repo://codewiki/utils/self_update.py", title: 无感自动升级 }
---

# CLI_Utils

## Architecture Overview

工具层按调用关系分为四组：命令边界使用错误、日志和校验；生成流程使用文件系统与进度；装机与 hook 命令使用 IDE 配置合并；CLI/MCP 启动入口调用自升级。`self_update.py` 位于 `codewiki/utils` 而非 `cli/utils`，但模块树将其归入本叶子模块，因为它是 CLI 启动链的运行时工具。

```mermaid
flowchart TD
    A[CLI commands] --> B[errors]
    A --> C[validation]
    A --> D[CLILogger]
    A --> E[ProgressTracker]
    A --> F[ide_config]
    G[CLIDocumentationGenerator] --> E
    G --> B
    F --> H[safe_write]
    F --> I[hook_registry]
    F --> J[mcp.prompts]
    C --> K[repo_validator]
    K --> B
    L[CLI main] --> M[maybe_self_update]
    N[MCP main] --> M
    M --> O{eligible 且到期}
    O -->|是| P[detached updater]
    P --> Q[PyPI 与 pip]
    M --> R[health check]
```

## Component Responsibilities

| 组件 | 作用 | 不负责 |
|---|---|---|
| `errors.py` | 领域异常、退出码、统一错误输出 | 不自动把异常转换为进程退出，除 `error_with_suggestion` |
| `APIErrorHandler` / `wrap_api_call` | 按错误文本分类并生成 APIError | 不重试、不识别结构化 SDK 异常类型 |
| `fs.py` | 原子写、读取包装、目录与清理工具 | 不提供跨进程锁；`safe_write` 不是并发写入协调器 |
| `validation.py` | URL、key、模型、路径、语言与模型档次校验 | 不做网络请求，不执行 include/exclude 匹配 |
| `repo_validator.py` | 仓库代码探测、输出可写性、Git 信息 | 不构建依赖图，不检查输出目录是否在仓库内 |
| `ProgressTracker` / `ModuleProgressBar` | 阶段权重、耗时、ETA、模块进度 | 不驱动实际生成阶段，不写任务状态 |
| `CLILogger` | 彩色控制台消息与 verbose 门控 | 不配置文件日志、不传播 Python logging handler |
| `ide_config.py` | IDE 注册表、hook 合并/摘除、AGENTS.md 标记块 | 不执行 hook，不管理任务记忆内容 |
| `instructions.py` | 生成结果统计与后续 Git/Pages 指引 | 不执行打印出的命令 |
| `self_update.py` | 版本查询、资格判定、锁、后台/前台升级、健康检查 | 不修改仓库源码，不保证升级成功 |

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `ide_config.merge_settings_json` | 7 | 4 | 保留用户配置、历史命令迁移、TRAE 差异 |
| `ide_config.install_for_ide` | 6 | 3 | 强制拷 hook、agent best-effort、双档位 |
| `self_update.run_foreground_upgrade` | 5 | 3 | semver 闸门、原生依赖模式与前台 pip |
| `self_update.maybe_self_update` | 5 | 2 | 启动低阻塞、每日检查、健康自检 |
| `validation.detect_supported_languages` | 4 | 2 | 扩展名探测与排除目录，不含 Go/Rust |
| `repo_validator.validate_repository` | 3 | 2 | 依赖语言探测结果，错误文案超出实际集合 |
| `APIErrorHandler.handle_api_error` | 3 | 2 | 文本分类，fail_fast 参数不改变转换 |
| `fs.safe_write` | 3 | 2 | 固定 tmp 后缀与替换，非并发安全 |
| `ProgressTracker.get_overall_progress` | 2 | 1 | 静态权重累计，非真实工作量估算 |

## Business Constraints

### 错误与 API 异常

1. 领域退出码固定为配置 2、仓库 3、API 4、文件系统 5，通用错误为 1（confidence: 0.99）。
   > Evidence: `EXIT_CONFIG_ERROR = 2` 等常量及四个异常构造器 — Click 自身用法错误可能使用另一退出码，不应混用。
2. `handle_error` 只对未知异常在 verbose 时输出 traceback（confidence: 0.99）。
   > Evidence: `if isinstance(error, CodeWikiError): ... else: ... if verbose: traceback.format_exc()` — 领域异常不会自动打印堆栈。
3. API 分类按异常字符串匹配 `429/rate limit`、`401/authentication`、`timeout`、`network/connection`（confidence: 0.99）。
   > Evidence: 连续 `if/elif` 子串判断 — 文本含 `401` 的其他错误也可能被归类为认证失败。
4. `handle_api_error` 接收 `fail_fast` 但未在方法体使用；真正决定是否抛出的只有 `wrap_api_call`（confidence: 0.99）。
   > Evidence: 方法始终 `return APIError(message)`；wrapper 中 `if fail_fast: raise api_error` — 直接调用时无法通过该参数改为吞错。
5. `display_api_error` 固定声称“未保存部分结果”，与适配器失败时仍写元数据的行为不一致（confidence: 0.97）。
   > Evidence: `click.secho("Documentation generation stopped. No partial results saved.", ...)` 对比适配器 `finally` 写元数据 — 该提示只适用于其直接调用路径，不可泛化。

### 文件系统

1. `safe_write` 临时文件名固定为 `<目标>.<原后缀>.tmp`，同目标并发写会互相覆盖（confidence: 0.99）。
   > Evidence: `temp_path = path.with_suffix(path.suffix + ".tmp")` — 原子性仅针对单次替换，不提供唯一临时名或锁。
2. 写失败会尝试删除临时文件，清理失败可能遮蔽原异常（confidence: 0.94）。
   > Evidence: `except Exception as e: if temp_path.exists(): temp_path.unlink(); raise FileSystemError(...)` — unlink 自身未再被保护。
3. `ensure_directory` 的 mode 仅控制新建目录，且受 umask 影响；已存在目录不会修正权限（confidence: 0.99）。
   > Evidence: `path.mkdir(parents=True, exist_ok=True, mode=mode)` — 不能据此断言所有目录均为 0700。
4. `cleanup_directory` 默认保留点开头项，但会递归删除普通子目录（confidence: 0.99）。
   > Evidence: `if keep_hidden and item.name.startswith("."): continue`；`elif item.is_dir(): shutil.rmtree(item)` — 没有根路径保护或白名单。

### 校验与仓库探测

1. URL 默认只要求有 scheme 与 hostname，`require_https` 默认关闭（confidence: 0.99）。
   > Evidence: `def validate_url(url, require_https=False, allow_localhost=True)` — 不能把该函数理解为强制 HTTPS。
2. API key 会先 strip，默认最短 10 字符；模型名只做非空与 strip（confidence: 0.99）。
   > Evidence: `if len(api_key) < min_length: ...`；`validate_model_name` 仅两个判断 — 不验证 key 归属或模型是否存在。
3. 语言探测的实际扩展名表不含 Go 的 `.go` 与 Rust 的 `.rs`（confidence: 0.99）。
   > Evidence: `language_extensions` 列出 15 种语言，无 Go/Rust 项 — 根 CLI 帮助与仓库错误文案仍声称支持 Go/Rust，存在文档漂移。
4. 排除目录按路径段精确匹配，`*.egg-info` 被当作普通字符串，不能匹配 `foo.egg-info`（confidence: 0.99）。
   > Evidence: `any(excluded_dir in parts for excluded_dir in excluded_dirs)` — 通配符不会展开。
5. `validate_repository` 仅要求至少一种已探测语言，不设置“足够文件数”的最小阈值（confidence: 0.99）。
   > Evidence: `if not languages: raise RepositoryError(...)` — docstring 的 sufficient files 没有对应实现。
6. `count_code_files` 不排除 `.git`、`node_modules` 等目录，和语言探测计数口径不同（confidence: 0.99）。
   > Evidence: `for ext in SUPPORTED_EXTENSIONS: count += len(list(repo_path.rglob(f"*{ext}")))` — 两个计数不可直接比较。
7. `validate_output_directory` 只检查已存在路径是否为目录，不执行可写检查（confidence: 0.99）。
   > Evidence: 方法内仅 `is_dir()` 判断；真正的 `os.access` 在 `repo_validator.check_writable_output` — 命名容易误导。

### 日志、进度与指引

1. `CLILogger.debug` 是唯一受 verbose 控制的输出方法，其余 info/success/warning/error 始终输出（confidence: 0.99）。
   > Evidence: `if self.verbose:` 仅出现在 `debug` 内 — verbose 不是全局日志级别。
2. 进度总百分比使用固定阶段权重，即使跳过 HTML 也不会重新归一化（confidence: 0.99）。
   > Evidence: `STAGE_WEIGHTS = {1:0.40, 2:0.20, 3:0.30, 4:0.05, 5:0.05}`，完成阶段按编号求和 — 阶段 1–3 全完成时只有 90%。
3. `_finalize_job` 没有调用 `start_stage(5, ...)`，第五阶段不会出现在实际 CLI 阶段输出中（confidence: 0.99）。
   > Evidence: 适配器 `_finalize_job` 只检查元数据；本模块只提供阶段定义 — 权重表不代表每阶段都被驱动。
4. ETA 是 `elapsed / progress - elapsed`，progress 为 0 时返回 None（confidence: 0.99）。
   > Evidence: `if progress <= 0.0: return None` — 非线性工作负载下仅为线性外推。
5. 生成后指引中的提交命令固定为 `git add docs/`、`git push origin main`，不随 `--output` 或实际分支变化（confidence: 0.99）。
   > Evidence: 非分支路径直接 `click.secho("   git add docs/", ...)` 与 `"   git push origin main"` — 自定义输出需用户自行调整。

### IDE 接线

1. `IDE_SPECS` 六个宿主中只有 codebuddy/qoder/claude-code/gemini-cli/trae 有目录并参与自动检测；qwenwork 仅显式启用（confidence: 0.99）。
   > Evidence: `detect_ide_dirs` 要求 `spec.get("dir")`，qwenwork 的 `dir` 为 None — 自动检测不会选中 prompt 档。
2. hook 命令使用项目相对路径；claude 家族用 `python3 ... || python ...`，TRAE 用安装机平台单解释器（confidence: 0.99）。
   > Evidence: `START_HOOK_CMD` 与 `_trae_hook_commands` 的不同模板 — TRAE Windows PowerShell 5.1 不支持该 `||` 回退。
3. 合并配置保留所有非 CodeWiki 键，按相对脚本后缀识别旧绝对路径/反斜杠命令并原地迁移（confidence: 0.99）。
   > Evidence: `merged = copy.deepcopy(existing)`；`ours_script = bool(suffix) and old.endswith(suffix); h["command"] = command` — 去重口径依赖带引号相对 `.py` 后缀。
4. `capture=False` 只移除 end hook，SessionStart 与 UserPromptSubmit 保留（confidence: 0.99）。
   > Evidence: `if not capture: _remove_capture_registration(hooks, end_cmd)`，后续 registrations 始终包含 start/prompt — 关闭采集不等于拆除全部接线。
5. TRAE 的 SessionEnd 映射为 Stop，三个事件都不写 matcher，顶层补 `version: 1`（confidence: 0.99）。
   > Evidence: `("Stop", None, end_cmd, 30)` 与 `merged.setdefault("version", 1)` — 该格式不能套用 claude 家族 settings schema。
6. hook 脚本缺失或拷贝后语法错误会失败；distill-worker 缺失是 best-effort，不阻塞（confidence: 0.99）。
   > Evidence: hook 源缺失 `raise IdeWiringError` 且 `ast.parse`；agent 分支仅 `if src.is_file(): shutil.copy2(...)` — 两类资产失败严重度不同。
7. AGENTS.md 只改标记区间，标记不完整时不会删除可疑内容（confidence: 0.99）。
   > Evidence: `_upsert_marker_block` 仅在 start/end 均存在且顺序正确时替换，否则追加；`_remove_marker_block` 边界不合法返回 False — 损坏标记需要人工处理。
8. hook 档即使配置内容相同也会调用 `safe_write`；返回的 `settings_changed` 只表示语义变化（confidence: 0.99）。
   > Evidence: `settings_changed = merged != existing` 后无条件 `safe_write(...)` — 不能用该布尔值推断文件 mtime 是否变化。

### 自动升级

1. 环境变量或 `config.json` 的 `autoupdate: false` 可关闭自动升级；editable/源码安装、pipx、uv tool、conda 均跳过（confidence: 0.99）。
   > Evidence: `_eligible()` 组合 `_autoupdate_disabled`、`_is_source_install`、`_managed_env` — 资格判定在启动主入口完成。
2. 自动与前台升级都只允许同 major 且版本更大的更新（confidence: 0.99）。
   > Evidence: `c < new and c[0] == new[0]` — major 更新不会自动安装。
3. 后台升级检查间隔为 24 小时，锁超时为 10 分钟；锁用 `O_CREAT|O_EXCL`，超时抢占（confidence: 0.99）。
   > Evidence: `CHECK_INTERVAL = 24 * 3600`、`LOCK_TIMEOUT = 10 * 60`、`os.open(..., O_CREAT | O_EXCL | O_WRONLY)` — 不是跨平台文件锁抽象。
4. tree-sitter 依赖约束变化或无法读取当前依赖时，后台子进程选择 wait-for-exit，否则 rename-aside（confidence: 0.99）。
   > Evidence: `native_changed = current_native is None or native_reqs(data["info"]) != current_native` — 未知依赖信息走保守路径。
5. 后台 PyPI 查询超时 3 秒，pip 超时 1800 秒，网络或解析失败静默退出（confidence: 0.99）。
   > Evidence: 子脚本 `urlopen(..., timeout=3)`、`subprocess.run(..., timeout=1800)`、`except Exception: sys.exit(0)` — fail-open 不等于记录失败状态。
6. 健康检查只在 `last_result == "upgraded"` 后运行；元数据版本与 import 版本不一致时强制重装，最后标记 checked（confidence: 0.99）。
   > Evidence: `_health_check_if_needed` 的状态判断、`--force-reinstall` 与 `finally: _write_state(... "checked")` — 自愈失败也会消费本次检查。
7. 前台升级计算原生依赖模式并打印，但函数体没有按模式 rename 或等待，直接执行 pip（confidence: 0.99）。
   > Evidence: `mode = ...; click.echo(...); ... subprocess.run([..., "pip", "install", "--upgrade", ...])` — 前台“模式”只是提示，不实现后台子进程的两种时序策略。

## 关键接口与边界

### `merge_settings_json` 输入输出

输入为既有字典或 `None`、start/end/prompt 命令、可选 IDE spec 与 capture 布尔值；返回深拷贝后的新字典，不直接写盘。调用方负责比较变化并原子写回。函数不校验既有 JSON 的 schema，只对 `hooks` 非字典时重置为新字典，因此某些结构损坏可能被覆盖而非报错。

### `self_update` 的进程模型

`maybe_self_update()` 在父进程内完成健康检查、清理 `.old`、资格判断、锁获取和状态更新，然后把自包含子脚本写入 `~/.codewiki/autoupdate_child.py` 并 detached 启动。子进程不 import codewiki，避免版本混跑。后台与前台共用状态文件和锁文件，但前台不检查 `_eligible()`，显式命令可在自动升级被禁用的环境中请求安装。

## 使用与排障检查表

- 遇到退出码 2/3/4/5 时，先检查异常类型与命令边界，不要把 Click 的用法错误混入配置错误。
- 排查“没有 hook 触发”时，先确认 `install-hooks --status` 的 wired-on-disk 列，再检查宿主实际事件名与解释器；TRAE 的 Stop 不等价于完整 SessionEnd。
- 排查“重复 hook”时，检查旧绝对路径命令是否以同一相对 `.py` 后缀结尾；不带引号或自定义包装脚本可能绕过去重。
- 排查“配置丢失”时，区分 `merge_settings_json` 保留未知键与顶层结构损坏后的重建；后者不是无损修复。
- 排查“自动升级不生效”时，依次核对环境变量、源码安装标记、sys.prefix、last_check、锁文件和 last_result；任一项不满足都不会启动后台安装。
- 排查“升级后仍运行旧版本”时，确认进程是否已重启；安装成功不等于当前进程已重新加载模块。

## Cross-References

- 命令调用与错误出口：[`CLI_Commands`](CLI_Commands.md)。
- 适配器如何消费进度与异常：[`CLI_Adapter`](CLI_Adapter.md)。
- 配置与凭据存储：[`CLI_Config`](CLI_Config.md)。
- hook 注册事实源：`repo://codewiki/hooks.yaml`；解析器：`repo://codewiki/mcp/tools/hook_registry.py`。
- 协议文本真源：`repo://codewiki/mcp/prompts.py`；后台升级子脚本内嵌于 `repo://codewiki/utils/self_update.py`。

## Source Coverage and Regression Checklist

本页把源码覆盖与回归检查合并为一张维护清单。更新对应模块时，先确认 `resource` 与 `sources` 列出的文件仍存在，再逐项核对组件归属、公开接口和副作用；只有源码事实发生变化时才更新正文与约束置信度。

| Source ID | 源码资源 | 回归核对重点 |
| --- | --- | --- |
| `errors` | `repo://codewiki/cli/utils/errors.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `api_errors` | `repo://codewiki/cli/utils/api_errors.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `fs` | `repo://codewiki/cli/utils/fs.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `validation` | `repo://codewiki/cli/utils/validation.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `repo_validator` | `repo://codewiki/cli/utils/repo_validator.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `progress` | `repo://codewiki/cli/utils/progress.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `logging` | `repo://codewiki/cli/utils/logging.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `ide_config` | `repo://codewiki/cli/utils/ide_config.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `instructions` | `repo://codewiki/cli/utils/instructions.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `self_update` | `repo://codewiki/utils/self_update.py` | 组件、约束、接口与副作用是否仍与实现一致 |

建议按以下顺序复核：

1. 对照模块树确认本页组件仍只归属当前模块，没有新增孤儿或重复 owner。
2. 对照源码公开签名确认输入、输出、默认值和异常类型没有漂移。
3. 对照调用方确认文件写入、Git 操作、网络请求和进程退出等副作用仍被准确描述。
4. 对照失败路径确认部分成功、回滚、降级和重试语义没有被写成强保证。
5. 对照测试目录确认新增回归用例覆盖本页标记为高置信度的关键约束。
6. 重新运行 Mermaid 校验，确认架构图和时序图仍能渲染。
7. 重新运行 `lint_wiki`，优先处理本页的 stale refs、stale evidence 和 OKF 一致性问题。
8. 如果结论依赖未验证假设，应显式标记 `[candidate]`，不能通过提高置信度掩盖证据缺口。
9. 如果源码行为与页面命名不一致，应记录实际行为并说明限制，不按名称臆测设计意图。
10. 完成写回后调用 `close_session` 重建检索索引，并通过 `query_wiki` 验证本页可被检索。
