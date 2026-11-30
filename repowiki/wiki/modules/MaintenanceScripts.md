---
metadata:
  code_fingerprint: sha256:dd0ef33d1fdd60695014ad7f9dcd0761d95ede69bc67e417432e803fc802f38b
  resource: scripts/
type: Module
title: MaintenanceScripts
description: 维护 repowiki 元数据schema、新鲜度、置信度、别名、组件列表和检索基线的幂等迁移与一次性脚本。
tags: [scripts, migration, okf, freshness, metadata, benchmark]
generated: { by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z }
status: stable
stale_after: 2027-02-28
sources:
  - { id: migrate_okf, resource: "repo://scripts/migrate_okf.py", title: OKF v0.2 迁移 }
  - { id: migrate_freshness, resource: "repo://scripts/migrate_freshness.py", title: 新鲜度回填 }
  - { id: migrate_confidence, resource: "repo://scripts/migrate_confidence.py", title: 置信度回填 }
  - { id: migrate_note_types, resource: "repo://scripts/migrate_note_types.py", title: note_types 权威表迁移 }
  - { id: backfill_aliases, resource: "repo://scripts/backfill_aliases.py", title: aliases 回填 }
  - { id: backfill_description, resource: "repo://scripts/backfill_description.py", title: description 回填入口 }
  - { id: strip_components, resource: "repo://scripts/strip_frontmatter_components.py", title: components 列表裁剪 }
  - { id: collect_baseline, resource: "repo://scripts/collect_retrieval_baseline.py", title: 检索基线采集 }
  - { id: strip_output_dir, resource: "repo://scripts/_strip_output_dir.py", title: MCP inputSchema 一次性清理 }
  - { id: bench_task_context, resource: "repo://scripts/_bench_get_task_context.py", title: get_task_context 性能探针 }
aliases: ["MaintenanceScripts"]
---

# MaintenanceScripts

## Architecture Overview

这些脚本不属于产品启动路径，用于既有知识资产升级、代码 schema 清理和性能取证。多数脚本按文件遍历并做幂等补丁，但写入原语不统一：有的用 `Path.write_text`，有的用临时文件替换，有的用项目锁与原子写。两个下划线脚本分别是一次性代码改写和临时性能探针，不应作为稳定运维接口。

```mermaid
flowchart TD
    A[migrate_okf] --> B[wiki notes raw sources]
    B --> C[YAML frontmatter]
    C --> D[type generated stale_after status]
    C --> E[可选 fold metadata]
    A --> F[wiki/index.md okf_version]
    G[migrate_freshness] --> H[notes]
    H --> I[verified 事件与 schema 窗口]
    I --> J[stale_after max 更新]
    K[migrate_confidence] --> L[notes scenarios doctrine]
    L --> M[metadata.confidence_level]
    N[migrate_note_types] --> O[schema.yaml conventions.note_types]
    P[backfill_aliases] --> Q[aliases title]
    R[backfill_description] --> S[doc_description.backfill_dir]
    T[strip_frontmatter_components] --> U[component_count]
    V[collect_retrieval_baseline] --> W[handle_query_wiki]
    W --> X[docs/retrieval-baseline.json]
    Y[_strip_output_dir] --> Z[codewiki/mcp/registry.py]
    AA[_bench_get_task_context] --> AB[task_manager 分解计时]
```

## Component Responsibilities

| 脚本 | 扫描或读取 | 修改或输出 | 幂等依据 |
|---|---|---|---|
| `migrate_okf.py` | `wiki/**/*.md`、`notes/**/*.md`、`raw/sources/**/*.md` 与根 index | frontmatter、status、可选 metadata 折叠 | 缺失键才补，旧 status 才映射 |
| `migrate_freshness.py` | `notes/*.md`、`schema.yaml` | `stale_after` | 取现值与候选值较大者 |
| `migrate_confidence.py` | notes、wiki/scenarios、wiki/doctrine | `metadata.confidence_level` | 已有置信度即跳过 |
| `migrate_note_types.py` | `schema.yaml` | `conventions.note_types` | 非空表已存在即 no-op |
| `backfill_aliases.py` | `wiki/**/*.md` | frontmatter `aliases` | 已有 aliases 键即跳过 |
| `backfill_description.py` | 目标 repowiki | description | 委托 `backfill_dir`，本脚本不实现规则 |
| `strip_frontmatter_components.py` | `repowiki/wiki/**/*.md` | `metadata.components` → `component_count` | 无 components flow list 即跳过 |
| `collect_retrieval_baseline.py` | 本仓真实 repowiki | JSON 基线文件 | 每次生成新时间戳与快照，不去重 |
| `_strip_output_dir.py` | `codewiki/mcp/registry.py` | 删除指定工具 output_dir schema | 无目标属性即无变更；默认 dry-run |
| `_bench_get_task_context.py` | 硬编码 Windows 路径与任务 ID | 控制台计时 | 无持久写入，但不可直接移植运行 |

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `migrate_okf.migrate_file` | 7 | 4 | 增量补丁、YAML 修复、私有键折叠与状态映射 |
| `migrate_freshness.migrate` | 5 | 3 | 活跃状态过滤、时间窗口、max 幂等 |
| `migrate_confidence._migrate_file` | 4 | 2 | 保留现有元数据，锁内原子写 |
| `strip_frontmatter_components.migrate_file` | 4 | 3 | 跨行列表计数、重复 count 清理、字节写回 |
| `collect_retrieval_baseline.main` | 3 | 2 | 固定十二查询、真实仓库、输出统计 |
| `_strip_output_dir.main` | 4 | 2 | 显式 apply、AST 校验、工具名集合 |
| `_bench_get_task_context` | 3 | 2 | 硬编码环境、私有函数依赖、计时无断言 |

## Business Constraints

### `migrate_okf`

1. 扫描范围排除 `wiki` 中任意层级的 `index.md` 与 `log.md`，再单独处理 bundle 根 `wiki/index.md`（confidence: 0.99）。
   > Evidence: `RESERVED = {"index.md", "log.md"}`；`if p.name not in RESERVED`；末尾 `index_path = wiki_dir / "index.md"` — 嵌套 index 与 log 不会作为普通文档迁移。
2. 文档类型按路径推断：overview 为 Architecture，modules/entities/concepts/sources/comparisons/queries 映射对应类型，notes 为 Note，其他默认 Concept（confidence: 0.99）。
   > Evidence: `infer_type` 的 `path.name == "overview.md"`、`DIR_TYPE_MAP` 与末尾 `return "Concept"` — 类型不是从正文语义推断。
3. 已有 `generated` 与 `stale_after` 永不覆盖；缺失时分别写当前 UTC 时间与当前日期加 `stale_days`（confidence: 0.99）。
   > Evidence: `if "generated" not in data`、`if "stale_after" not in data` — 默认窗口 90 天。
4. 旧状态映射为 candidate→draft、confirmed→stable、rejected/superseded→deprecated（confidence: 0.99）。
   > Evidence: `STATUS_MAP` 字典与补丁路径中的替换 — 其他状态值原样保留。
5. 无 frontmatter 的文档新增最小块；有起始分隔线但无法解析或未闭合的文件跳过（confidence: 0.99）。
   > Evidence: `if data is None and end_idx is None and not content.startswith("---")` 创建；下一分支 `SKIPPED: unparseable frontmatter` — 不会盲目覆盖损坏元数据。
6. 修复非法 YAML 转义只处理单行 `key: "value"`，通过把非法反斜杠加倍恢复可解析性（confidence: 0.99）。
   > Evidence: `repair_double_quoted_escapes` 的正则与 `_VALID_ESCAPE.sub(r"\\\\", ...)` — 多行或复杂标量不在修复范围。
7. `--fold-private` 仅把非 OKF 标准顶层键折入 metadata，未识别键按排序后 JSON 单行值写出（confidence: 0.99）。
   > Evidence: `_OKF_STANDARD` 白名单、`folded = [k for k in data if k not in _OKF_STANDARD ...]`、`json.dumps(meta[k], ...)` — 标准键集合是脚本内硬编码，不是读取外部规范。

### `migrate_freshness`

1. 只处理 status 为 `stable` 或 `confirmed` 的 notes，其他状态计入跳过（confidence: 0.99）。
   > Evidence: `_ACTIVE_STATUSES = {"stable", "confirmed"}`；`if status not in _ACTIVE_STATUSES: stats["skipped_status"] += 1` — draft/deprecated 不续期。
2. 无 verified 事件的笔记保持 stale_after 原值；若已过期只进入 `still_due` 报告（confidence: 0.99）。
   > Evidence: `if verified_at is None: ... stats["no_verified"] += 1; ... return/continue` 路径不写文件 — 不用迁移日期猜测验证时间。
3. 新到期日取当前值与“最后验证日 + 类型窗口”的较大者，因此重复执行不缩短新鲜度（confidence: 0.99）。
   > Evidence: `new_due = candidate if current is None or candidate > current else current` — max 语义明确。
4. 窗口读取顺序为 `by_type[type]` → `default_window_days` → legacy `default_stale_days` → 90（confidence: 0.99）。
   > Evidence: `load_freshness_config` 的两次 `_int` 回退与 `window_for` — 类型键统一 strip/lower。
5. 写入时对整个 frontmatter 做 `yaml.safe_dump(sort_keys=False)`，不保留原注释与引号风格（confidence: 0.99）。
   > Evidence: `new_fm = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, default_flow_style=False)` — 与 ruamel 迁移的注释保留策略不同。

### 置信度、note_types 与 aliases

1. notes 的 deprecated 映射 shadow，其余状态包括 draft 均映射 weak；scenarios 恒 weak，doctrine 恒 strong（confidence: 0.99）。
   > Evidence: `_confidence_for_note` 与 `main` 中三个 `_run` 调用 — draft 不被当成 shadow。
2. 已有 `metadata.confidence_level` 即跳过，已有 metadata 其他键保留（confidence: 0.99）。
   > Evidence: `if meta.get("confidence_level"): return "skipped"`；`meta = dict(meta); meta["confidence_level"] = level` — 空字符串不算已迁移。
3. 置信度写入使用 `locked(path)` 与 `atomic_write`，比直接 `write_text` 更接近运行时存储原语（confidence: 0.99）。
   > Evidence: `with locked(path): atomic_write(path, new_text)` — 但 dry-run 不获取锁、不写盘。
4. note_types 迁移用 ruamel round-trip，保留引号与注释；已有非空字典即 no-op（confidence: 0.99）。
   > Evidence: `yaml.preserve_quotes = True`；`if isinstance(conv.get("note_types"), dict) and conv["note_types"]: return 0` — 空表会被权威默认值填充。
5. aliases 回填只检查键是否存在，不校验列表内容；已有空 aliases 也不会补标题（confidence: 0.99）。
   > Evidence: `return isinstance(data, dict) and "aliases" in data` — 幂等条件是键存在性。
6. aliases 写入用同目录 `mkstemp` 与 `os.replace`，失败清理临时文件（confidence: 0.99）。
   > Evidence: `tempfile.mkstemp(dir=str(path.parent), ...)`；`except BaseException: os.unlink(tmp_path)` — 比固定 `.tmp` 后缀更适合并发。

### `strip_frontmatter_components`

1. 只识别缩进的 flow list `components: [...]`，可跨行，但不处理 block list（confidence: 0.99）。
   > Evidence: `_COMPONENTS_RE` 要求 `components:[ \t]*\[` 与闭合 `]` — YAML 其他等价写法不会被迁移。
2. ID 数按逗号分割并忽略空片段，不是 YAML 解析后的列表长度（confidence: 0.98）。
   > Evidence: `len([p for p in body.split(",") if p.strip().strip("'\"")])` — 含逗号的字符串元素可能被误计。
3. 计算值会覆盖已有 component_count，并清理 components 前行与紧随其后的重复 count（confidence: 0.99）。
   > Evidence: 两处 `re.sub(r"^\s*component_count:...")` 与 `replacement = count_line` — 以真实列表为权威。
4. 使用 `read_bytes/decode/write_bytes` 保留 CRLF 或混合换行（confidence: 0.99）。
   > Evidence: `raw = path.read_bytes(); text = raw.decode("utf-8"); path.write_bytes(new_text.encode("utf-8"))` — 不做通用文本换行转换。

### 基线与一次性脚本

1. 基线固定 12 个查询：4 个决策/经验、4 个 by_file 场景、4 个 check/expand 组合（confidence: 0.99）。
   > Evidence: `DECISION_QUERIES`、`BY_FILE_SCENARIOS`、`CHECK_EXPAND` 各 4 项 — 查询集是测量工具，不写入 repowiki。
2. by_file 场景当前只把 label 当查询词，没有真正按目标文件过滤（confidence: 0.99）。
   > Evidence: `q = label; run_query({"query": q})`，target 仅用于 label — 文件名不是检索参数。
3. 基线固定读取源码仓库的 `repowiki`，输出路径相对本仓解析；不是面向任意目标仓库的通用采集器（confidence: 0.99）。
   > Evidence: `OD = str(REPO / "repowiki")`；`out_path = REPO / opts.out` — 在别的仓库运行仍测本仓。
4. `_strip_output_dir` 默认 dry-run，只有 `--apply` 写 registry，且写前必须通过 `ast.parse`（confidence: 0.99）。
   > Evidence: `apply = "--apply" in sys.argv`；`ast.parse(new_text)`；`if apply: REGISTRY.write_text(...)` — 语法校验不是 schema 语义校验。
5. output_dir 删除范围由 31 个工具名的 `DELETE` 集合决定，只读工具不在集合内（confidence: 0.99）。
   > Evidence: `owner not in DELETE: continue` — 新增写路径工具需要人工维护该集合。
6. 性能探针硬编码 `d:/repos/CodeWiki-CN/repowiki` 与任务“产品维护”，依赖多个私有函数（confidence: 0.99）。
   > Evidence: 模块级 `output_dir`、`task_id` 赋值与 `tm._read_index` 等调用 — 脱离该环境无法直接作为回归测试。
7. 性能探针只打印耗时与结果键，没有阈值断言或非零失败出口（confidence: 0.99）。
   > Evidence: `bench` 返回原结果，文件无 `sys.exit` 或 assert — 慢查询不会被脚本判为失败。

## 执行顺序与数据一致性

建议的升级顺序由依赖决定，而非脚本文件名决定：

1. 先运行 `migrate_okf.py` 建立可解析 frontmatter、type 与 lifecycle 词汇。
2. 再运行 `migrate_freshness.py`，使新鲜度逻辑能够读取标准 verified 事件。
3. 按需运行 `migrate_confidence.py`、`migrate_note_types.py`、`backfill_aliases.py` 和 `backfill_description.py`。
4. 最后运行 `strip_frontmatter_components.py` 缩减大模块元数据；它不依赖 component_count 的旧值。
5. `collect_retrieval_baseline.py` 应在检索行为变更前后各跑一次并比较 `response_chars`；它会写文件，不是 dry-run 工具。

共同边界：

- 除 `backfill_description.py` 外，脚本都不接受仓库外任意输出目录的统一参数；有的接收 repowiki 根，有的接收仓库根，调用前需核对 docstring。
- 单文件写失败的处理不一致：OKF、freshness、components 等可能中断整批；confidence 会累计 errors 并以 2 退出；bench 完全不写盘。
- “幂等”指重复执行不产生额外语义变化，不保证字节完全相同；YAML 重 dump、键排序和换行处理仍可能改变格式。
- 迁移脚本直接改知识资产，运行前应提交或备份；`--dry-run` 支持情况不统一，不能统一追加该参数。

## 退出码与失败语义

| 脚本 | 成功 | 参数或环境错误 | 部分文件失败 |
|---|---:|---:|---|
| `migrate_okf` | 0 | 缺 PyYAML 或 wiki 目录时 1 | 单文件异常通常直接中断 |
| `migrate_freshness` | 0 | 目录无效或缺 notes 时 2 | 解析失败计数后继续，不因此非零退出 |
| `migrate_confidence` | 0 | repowiki 不存在时 1 | 累计 errors，任一失败返回 2 |
| `migrate_note_types` | 0 | 文件/schema 结构不符返回 1 | YAML 解析异常直接向外传播 |
| `backfill_aliases` | 0 | 缺 PyYAML 或 wiki 目录返回 1 | 单文件读取或写入异常中断 |
| `strip_frontmatter_components` | 0 | 无显式目录校验 | 单文件异常打印后继续，最终仍返回 0 |
| `_strip_output_dir` | 0 | AST 校验失败返回 1 | 整文件替换，无逐工具回滚 |
| `collect_retrieval_baseline` | 正常结束 | 无显式错误映射 | handler 异常直接中断 |

退出码不统一意味着不能用一个通用包装器把“非零”解释为数据损坏。例如 freshness 的解析跳过和 components 的单文件错误都可能以 0 结束，必须结合 stdout 的 scanned/updated/ERROR 计数判断实际迁移覆盖度。

## Cross-References

- 运行时 frontmatter 与原子写实现：`repo://codewiki/src/frontmatter.py`、`repo://codewiki/src/store.py`。
- description 回填真源：`repo://codewiki/mcp/tools/doc_description.py`。
- note_types 权威定义：`repo://codewiki/mcp/tools/note_types.py`。
- 新鲜度运行时配置：`repo://codewiki/mcp/tools/knowledge_loop.py`。
- 相关命令侧迁移：[`CLI_Commands`](CLI_Commands.md)；配置与元数据模型：[`CLI_Config`](CLI_Config.md)。

## Source Coverage and Regression Checklist

本页把源码覆盖与回归检查合并为一张维护清单。更新对应模块时，先确认 `resource` 与 `sources` 列出的文件仍存在，再逐项核对组件归属、公开接口和副作用；只有源码事实发生变化时才更新正文与约束置信度。

| Source ID | 源码资源 | 回归核对重点 |
| --- | --- | --- |
| `migrate_okf` | `repo://scripts/migrate_okf.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `migrate_freshness` | `repo://scripts/migrate_freshness.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `migrate_confidence` | `repo://scripts/migrate_confidence.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `migrate_note_types` | `repo://scripts/migrate_note_types.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `backfill_aliases` | `repo://scripts/backfill_aliases.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `backfill_description` | `repo://scripts/backfill_description.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `strip_components` | `repo://scripts/strip_frontmatter_components.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `collect_baseline` | `repo://scripts/collect_retrieval_baseline.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `strip_output_dir` | `repo://scripts/_strip_output_dir.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `bench_task_context` | `repo://scripts/_bench_get_task_context.py` | 组件、约束、接口与副作用是否仍与实现一致 |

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
