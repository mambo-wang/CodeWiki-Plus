---
type: Module
title: AnalyzerUtils
description: 语言分析器与调用图共用的基础工具，覆盖 grammar 预检、路径规范化、安全读取、忽略模式、外部符号过滤与日志配置。
metadata:
  resource: codewiki/src/be/dependency_analyzer/utils/
tags: [utilities, security, tree-sitter, routing, external-symbols, logging]
generated: {by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z}
status: stable
stale_after: 2027-02-28
sources:
  - {id: grammars, resource: "repo://codewiki/src/be/dependency_analyzer/utils/grammars.py", title: Grammar registry and preflight, last_modified: null}
  - {id: security, resource: "repo://codewiki/src/be/dependency_analyzer/utils/security.py", title: Safe file access, last_modified: null}
  - {id: paths, resource: "repo://codewiki/src/be/dependency_analyzer/utils/path_canonicalizer.py", title: Route path canonicalization, last_modified: null}
  - {id: repo-paths, resource: "repo://codewiki/src/be/dependency_analyzer/utils/repo_paths.py", title: Repo-relative path seam, last_modified: null}
  - {id: patterns, resource: "repo://codewiki/src/be/dependency_analyzer/utils/patterns.py", title: File patterns and graph heuristics, last_modified: null}
  - {id: external, resource: "repo://codewiki/src/be/dependency_analyzer/utils/external_symbols.py", title: External symbol classification, last_modified: null}
  - {id: logging, resource: "repo://codewiki/src/be/dependency_analyzer/utils/logging_config.py", title: Logging configuration, last_modified: null}
---

# AnalyzerUtils

`AnalyzerUtils` 提供跨语言分析器依赖的低层规则。它不拥有分析状态，但决定哪些文件会被读取、哪些符号会被视为外部、哪些路由能够匹配，以及 tree-sitter grammar 是否在逐文件解析前可用。这里的错误通常直接影响整个分析的完整性，而不只是单个节点的展示。

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `safe_open_text` | 4 | 2 | 拒绝符号链接并限制单文件读取大小 |
| `repo_relative_path` | 4 | 1 | 组件 ID 路径的唯一计算入口（posix 归一化） |
| `canonicalize_path` | 4 | 2 | 统一动态路由段的表示 |
| `ensure_grammars` | 3 | 2 | 在零节点结果前暴露 grammar 缺失 |
| `is_external_symbol` | 4 | 3 | 分层过滤外部符号，避免简单名误杀 |
| `is_macro_name` | 3 | 1 | 仅在项目符号解析失败后过滤宏 |
| `DEFAULT_IGNORE_PATTERNS` | 3 | 2 | 排除依赖、产物、测试与敏感文件 |
| `setup_logging` / `setup_module_logging` | 3 | 2 | 统一输出并控制 handler 与传播 |

## Architecture Overview

```mermaid
flowchart TD
    FileTree[RepoAnalyzer file_tree] --> Patterns[include and exclude patterns]
    Patterns --> Files[candidate files]
    Files --> Safe[safe_open_text]
    Safe --> Minified[is_likely_minified]
    Minified --> Grammar[ensure_grammars]
    Grammar --> Analyzer[LanguageAnalyzers]
    Analyzer --> Symbols[raw symbols and calls]
    Symbols --> External[is_external_symbol]
    External --> Graph[CallGraphAnalyzer resolution]
    Routes[raw route paths] --> Canonical[canonicalize_path]
    Canonical --> Key[make_route_key]
    Logs[analysis logs] --> Formatter[ColoredFormatter]
```

文件过滤、读取安全和 grammar 预检发生在语言分析之前；外部符号过滤发生在跨文件调用解析之后；路径规范化只服务于路由键，不负责判断两个路由是否业务等价。

### `utils/repo_paths.py`（路径归一化 seam）

- `repo_relative_path(file_path, repo_path)` 是组件 ID 路径部分的**唯一计算入口**：统一 `os.path.realpath` 解析符号链接（BUG-21 契约）+ `os.path.relpath` + posix 归一化（Windows 反斜杠 → 正斜杠）。
- 行为契约：`repo_path` 为空 → 返回 posix 化的文件路径本身；跨盘符等 `ValueError` → fallback 返回 posix 化的文件绝对路径。
- 所有语言分析器与 route extractor 的组件 ID 必须经由此函数计算，禁止各自调用 `os.path.relpath`——route extractor 的签名因此统一携带 `repo_path` 参数（组件 ID 与主分析器对齐，跨服务路由边不再悬空）。

## Component Responsibilities

### `utils/grammars.py`

- `get_language(name)` 使用 `lru_cache` 返回 tree-sitter Language 对象。
- `get_parser(name)` 为每次调用创建独立 `Parser`，避免多个分析线程共享 parser 状态。
- `ensure_grammars(names)` 在仓库级循环前加载请求的 grammar；Vue 同时要求 JavaScript 与 TypeScript。
- Lean 通过 `load_lean_language()` 使用离线加载路径，不依赖在线下载。
- `GrammarUnavailableError` 携带安装、Python ABI 与离线资产的修复提示。

### `utils/security.py`

- `assert_safe_path()` 校验目标没有符号链接，且规范化后仍位于给定根目录内。
- `safe_open_text()` 使用安全打开、`fstat` 文件大小检查和 UTF-8 替换解码读取文本。
- `MAX_FILE_SIZE = 2 * 1024 * 1024` 是文本读取硬上限。
- `is_likely_minified()` 用行长、换行密度和最长行识别疑似压缩代码。

### `utils/path_canonicalizer.py`

- `canonicalize_path()` 去掉 query、fragment 和尾斜杠，把 Spring、Express、Flask 等动态段归一为 `{}`。
- 以动态变量开头的路径会丢弃前置 base-URL 占位段，使 `/${BASE}/users/{id}` 与 `/users/{}` 可共享键。
- `make_route_key()` 生成 `__route__METHOD__canonical_path`。
- `make_mq_route_key()` 生成 `__mq__broker_lower__topic`。

### `utils/patterns.py`

- `DEFAULT_IGNORE_PATTERNS` 与 `DEFAULT_INCLUDE_PATTERNS` 定义仓库扫描的默认范围。
- `CODE_EXTENSIONS` 把扩展名映射为语言名，供调用图提取代码文件。
- `is_entry_point()`、`find_fallback_entry_points()`、`find_fallback_connectivity_files()` 为缺少明确入口的仓库提供启发式候选。
- `is_high_connectivity()`、`find_critical_functions()` 用度数阈值识别图中的关键节点。

### `utils/external_symbols.py`

- `is_external_symbol()` 按语言和符号形态分层判断，避免把 Java 包限定调用一律当外部符号。
- `is_macro_name()` 识别全大写宏形态，作为项目符号解析失败后的兜底过滤。
- `normalize_symbol()` 去掉命名空间、参数、指针/引用和数组后缀，供简单名比较。
- 全局对象、内建方法、标准库根与 C/C++ 标准符号集合由常量维护。

### `utils/logging_config.py`

- `ColoredFormatter` 输出时间、级别和消息；异常时追加 traceback。
- `setup_logging()` 重置 root handler，只保留输出到 stdout 的 handler。
- `setup_module_logging()` 重置指定模块 handler 并关闭向上传播，避免重复日志。

## 工具输入输出速查

| 入口 | 输入 | 输出或副作用 |
|---|---|---|
| `ensure_grammars()` | 语言名迭代器 | 无返回值；失败抛 `GrammarUnavailableError`。 |
| `get_parser()` | grammar 名 | 新建且未共享的 `Parser`。 |
| `safe_open_text()` | 根目录、相对路径 | 至多 2 MiB 的 UTF-8 文本。 |
| `assert_safe_path()` | 根目录、相对路径 | 无返回值；不安全时抛异常。 |
| `is_likely_minified()` | 源码文本 | 启发式布尔值。 |
| `canonicalize_path()` | 原始 URL path | 规范化 path。 |
| `make_route_key()` | HTTP method、path | HTTP 路由键。 |
| `make_mq_route_key()` | broker、topic | MQ 路由键。 |
| `is_external_symbol()` | 符号名、语言及上下文 | 是否视为外部符号。 |
| `setup_logging()` | 日志级别 | 重置 root logger 与 stdout handler。 |

## 关键约束与异常

### 安全读取与最小化文件过滤

1. 大于 2 MiB 的文件在读取阶段被拒绝，不能依赖操作系统默认缓冲一次读完（confidence: 0.99）。
   > Evidence: `if stat_info.st_size > MAX_FILE_SIZE: raise ValueError(...)` — 检查发生在文本读取前。
2. 打开时优先使用 `O_NOFOLLOW`，文件描述符获取后再次用 `fstat` 检查实际文件大小（confidence: 0.98）。
   > Evidence: 条件构造 `os.O_NOFOLLOW`；`stat_info = os.fstat(file_descriptor)`。
3. 文本解码使用 `errors="replace"`，非法 UTF-8 不会中止分析，但会改变源码字符（confidence: 0.98）。
   > Evidence: `os.fdopen(file_descriptor, "r", encoding="utf-8", errors="replace")`。
4. 小于 4096 字符的文件不进入最小化判断，避免短文件被误判（confidence: 0.99）。
   > Evidence: `if len(content) < 4096: return False`。
5. 最小化判断使用三个独立信号：平均行长大于 300、超过 10 KB 且换行密度低于 1/500、少于 20 行且最长行超过 5000（confidence: 0.99）。
   > Evidence: `if avg_line_length > 300`、`elif len(content) > 10 * 1024 and newline_count / len(content) < 1 / 500`、`elif line_count < 20 and max_line_length > 5000`。

风险：`assert_safe_path()` 与 `safe_open_text()` 是分析器主动调用的防线；直接读取文件的其他调用方不会自动获得这些约束。

### Grammar 预检

1. 预检映射只覆盖 JavaScript、TypeScript、Rust、Ruby、Go、Scala、Dart、Zig、Lean；其他语言不会因未在映射中而被提前报错（confidence: 0.99）。
   > Evidence: `_GRAMMAR_MODULES` 仅含上述九个模块；未知名称直接 `return`。
2. Java、C#、PHP、C、C++ 等分析器直接导入各自 tree-sitter 模块，其可用性不由本映射统一保证（confidence: 0.97）。
   > Evidence: 语言分析器中的 `from tree_sitter_java import Language as JavaLanguage` 等导入独立存在。
3. Vue 的 grammar 可用性等价于 JavaScript 加 TypeScript 同时可用（confidence: 0.98）。
   > Evidence: `elif name == "vue": get_language("javascript"); get_language("typescript")`。
4. 每个 parser 都是新对象，缓存 Language 不等于缓存可变的 Parser（confidence: 0.99）。
   > Evidence: `get_language()` 使用 `lru_cache`；`get_parser()` 内部执行 `Parser(Language(...))` 后返回。

### 路径规范化与路由键

1. 花括号、尖括号和冒号参数都归一为 `{}`，路径段数在规范化后保持不变（confidence: 0.99）。
   > Evidence: 连续替换 `{...}`、`<...>`、`:...`，没有删除动态段。
2. query 与 fragment 在参数替换前移除，查询字符串不能进入路由键（confidence: 0.98）。
   > Evidence: `path = path.split("?", 1)[0].split("#", 1)[0]`。
3. 根路径 `/` 被保留，其他路径的尾斜杠被移除（confidence: 0.99）。
   > Evidence: `return "/" if path == "/" else path.rstrip("/")`。
4. MQ 路由键会小写 broker，但 topic 保持原样；大小写敏感 broker/topic 的语义差异需要提取方保证（confidence: 0.95）。
   > Evidence: `return f"__mq__{broker.lower()}__{topic}"`。

### 外部符号过滤

1. `java.`、`javax.`、`jdk.`、`sun.` 与 `std::` 在项目包推断之前就被判定为全局外部符号（confidence: 0.99）。
   > Evidence: `if name.startswith(("java.", "javax.", "jdk.", "sun.", "std::")): return True`。
2. Java/C# 点分名称不能仅因含点就判为外部，必须结合项目 package/namespace origin（confidence: 0.98）。
   > Evidence: 注释明确要求“是否外部必须由项目 package/namespace origin 判断”，代码保留 dotted 名称给解析器。
3. Python 标准库判断使用 `sys.stdlib_module_names`，而不是手写不完整根名清单（confidence: 0.98）。
   > Evidence: `root = name.split(".", 1)[0]` 后判断 `root in sys.stdlib_module_names`。
4. 全大写宏过滤只在项目符号解析失败后使用；项目存在真实宏定义时不能提前丢弃（confidence: 0.99）。
   > Evidence: 函数注释写明 `Call only after project-symbol resolution fails`。
5. `is_macro_name()` 排除 `TRUE`、`FALSE`、`NULL`、`EOF`、`EXIT_SUCCESS`、`EXIT_FAILURE`，避免把常量值当宏噪声（confidence: 0.98）。
   > Evidence: 显式 `_NON_MACRO_CAPS` 集合判断。

### 文件范围与图启发式

- 默认忽略模式包含依赖目录、构建产物、测试、examples、密钥/证书、`.env.*` 与 `.caveman-tmp`（confidence: 0.98）。
  > Evidence: `DEFAULT_IGNORE_PATTERNS` 列表直接列出这些路径片段。
- `CODE_EXTENSIONS` 包含 `.swift`，但 `AnalysisService._SUPPORTED_LANGUAGES` 不包含 `swift`；提取与执行支持并不完全同步（confidence: 0.99）。
  > Evidence: patterns 中 `".swift": "swift"`；支持语言集合止于 `vue`。
- `.h` 默认映射为 C，但 `CallGraphAnalyzer` 会在分派前根据内容与仓库组成覆盖该选择（confidence: 0.99）。
  > Evidence: `CODE_EXTENSIONS[".h"] = "c"`；`_route_contextual_headers()` 会写回 `language="cpp"`。
- fallback 入口最多返回 5 个，fallback 连通性文件最多返回 10 个（confidence: 0.99）。
  > Evidence: 两个函数默认参数 `top=5`、`top=10`。
- 叶子候选排除空 ID 和含 `error`、`exception`、`failed`、`invalid` 的名称，属于启发式清洗而非类型语义（confidence: 0.95）。
  > Evidence: `dependency_graphs_builder.py` 在 `get_leaf_nodes()` 后按这些子串过滤。

## 数据流与接口契约

`RepoAnalyzer` 先产生文件树，`CallGraphAnalyzer.extract_code_files()` 再按 `CODE_EXTENSIONS` 过滤。支持语言集合与扩展名集合并非同一来源，因此可能出现“文件被提取但不被分析”或“扩展名未登记但可被显式分析”的边界。

`ensure_grammars()` 是 fail-fast 检查，不是沙箱：它只验证已知模块能否构造 Language。真正的解析错误、语法错误和单文件资源问题仍由语言分析器处理。

外部符号过滤必须晚于项目索引建立。提前调用会把同包类、项目命名空间或同文件方法误判为外部；调用图解析器因此先尝试精确/限定名解析，再对剩余符号调用本工具。

## Cross-References

- [AnalysisPipeline](./AnalysisPipeline.md)：调用文件提取、安全读取、grammar 预检和外部符号过滤。
- [LanguageAnalyzers](./LanguageAnalyzers.md)：直接使用 parser、grammar 与外部符号常量。
- [GraphAndSort](./GraphAndSort.md)：消费文件模式和叶子候选规则。
- [RouteExtractors](./RouteExtractors.md)：使用路径规范化与路由键函数。
- 模型边界参见 [AnalyzerModels](./AnalyzerModels.md)。

## Source Coverage and Regression Checklist

本页把源码覆盖与回归检查合并为一张维护清单。更新对应模块时，先确认 `resource` 与 `sources` 列出的文件仍存在，再逐项核对组件归属、公开接口和副作用；只有源码事实发生变化时才更新正文与约束置信度。

| Source ID | 源码资源 | 回归核对重点 |
| --- | --- | --- |
| `grammars` | `repo://codewiki/src/be/dependency_analyzer/utils/grammars.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `security` | `repo://codewiki/src/be/dependency_analyzer/utils/security.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `paths` | `repo://codewiki/src/be/dependency_analyzer/utils/path_canonicalizer.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `patterns` | `repo://codewiki/src/be/dependency_analyzer/utils/patterns.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `external` | `repo://codewiki/src/be/dependency_analyzer/utils/external_symbols.py` | 组件、约束、接口与副作用是否仍与实现一致 |
| `logging` | `repo://codewiki/src/be/dependency_analyzer/utils/logging_config.py` | 组件、约束、接口与副作用是否仍与实现一致 |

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
