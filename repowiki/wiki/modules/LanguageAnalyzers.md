---
type: Module
title: LanguageAnalyzers
description: 面向 C、C++、C#、Dart、Go、Java、JavaScript、Kotlin、Lean、PHP、Python、Ruby、Rust、Scala、TypeScript、Vue 与 Zig 的静态分析器集合。
metadata:
  resource: codewiki/src/be/dependency_analyzer/analyzers/
tags: [static-analysis, tree-sitter, ast, multi-language, call-graph, scope-resolution]
generated: {by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z}
status: stable
stale_after: 2027-02-28
sources:
  - {id: registry, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/registry.py", title: Language analyzer registry, last_modified: null}
  - {id: python, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/python.py", title: PythonASTAnalyzer, last_modified: null}
  - {id: c, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/c.py", title: TreeSitterCAnalyzer, last_modified: null}
  - {id: cpp, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/cpp.py", title: TreeSitterCppAnalyzer, last_modified: null}
  - {id: javascript, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/javascript.py", title: TreeSitterJSAnalyzer, last_modified: null}
  - {id: typescript, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/typescript.py", title: TreeSitterTSAnalyzer, last_modified: null}
  - {id: go, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/go.py", title: TreeSitterGoAnalyzer, last_modified: null}
  - {id: dart, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/dart.py", title: TreeSitterDartAnalyzer, last_modified: null}
  - {id: rust, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/rust.py", title: TreeSitterRustAnalyzer, last_modified: null}
  - {id: ruby, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/ruby.py", title: TreeSitterRubyAnalyzer, last_modified: null}
  - {id: lean, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/lean.py", title: Lean header and reference analyzer, last_modified: null}
  - {id: java, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/java.py", title: TreeSitterJavaAnalyzer, last_modified: null}
  - {id: kotlin, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/kotlin.py", title: TreeSitterKotlinAnalyzer, last_modified: null}
  - {id: csharp, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/csharp.py", title: TreeSitterCSharpAnalyzer, last_modified: null}
  - {id: php, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/php.py", title: TreeSitterPHPAnalyzer, last_modified: null}
  - {id: scala, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/scala.py", title: TreeSitterScalaAnalyzer, last_modified: null}
  - {id: zig, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/zig.py", title: TreeSitterZigAnalyzer, last_modified: null}
  - {id: vue, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/vue.py", title: Vue SFC analyzer, last_modified: null}
---

# LanguageAnalyzers

`LanguageAnalyzers` 把单文件源码转换为 `Node`、`CallRelationship` 和语言专用缓存。它不是统一 AST 的封装：Python 使用标准库 `ast`，C/C++/Java/Go/Rust/Dart/Zig 等使用各自 tree-sitter grammar，Lean 使用 header scanner 加 tree-sitter 引用扫描，Vue 则先切分 SFC 再复用 JS/TS 分析器。各分析器共享组件 ID、调用边和解析状态契约，但语法覆盖与保守程度不同。

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `registry.get_language_analyzer` | 3 | 1 | 语言 → 工厂注册表，新增语言零改分发 |
| `registry.AnalyzerContext` | 4 | 2 | 跨文件状态显式载体（Python/Go/Lean/Rust） |
| `repo_relative_path` | 4 | 1 | 组件 ID 路径唯一入口（posix 归一化） |
| `PythonASTAnalyzer` | 5 | 3 | 类/函数组件与 receiver/import 解析 |
| `TreeSitterCAnalyzer` | 4 | 2 | C 声明器与跨文件 unresolved 调用 |
| `TreeSitterCppAnalyzer` | 4 | 3 | 多类组件与归一化重解析 |
| `TreeSitterDartAnalyzer` / `DartScopeIndex` | 5 | 4 | visible scope、私有名与原始引用复核 |
| `GoPackageIndex` | 4 | 2 | go.mod/replace/GOPATH 与唯一候选 |
| `LeanNameResolver` | 5 | 3 | import/open/export 作用域与最长前缀 |
| `TreeSitterRubyAnalyzer` | 4 | 3 | 保守词法 receiver 与动态派发边界 |
| `TreeSitterScalaAnalyzer` | 3 | 2 | package 身份与唯一索引 |
| `TreeSitterZigAnalyzer` | 4 | 2 | 仅可验证声明成边 |
| `VueSfcAnalyzer` | 4 | 3 | 等长掩码、相对导入与模板标识符 |
| JS/TS analyzers | 3 | 2 | 声明过滤与表达式级调用 |
| Java/C#/PHP analyzers | 4 | 3 | 包/命名空间解析及已知盲区 |

## Architecture Overview

```mermaid
flowchart TD
    Source[safe source text] --> Dispatch[CallGraphAnalyzer dispatch]
    Dispatch --> Registry[registry.get_language_analyzer]
    Registry -->|factory| Py[Python ast visitor]
    Registry --> TS[tree-sitter analyzers]
    Registry --> Lean[Lean header scanner plus references]
    Registry --> Vue[Vue SFC block scanner]
    Vue --> JS[JavaScript or TypeScript analyzer]
    TS --> Raw[raw nodes edges and imports]
    Py --> Raw
    Lean --> Raw
    JS --> Raw
    Raw --> Global[CallGraphAnalyzer indexes]
    Global --> Go[Go package and interface resolution]
    Global --> Scala[Scala package resolution]
    Global --> Dart[Dart visible scope and cache validation]
    Global --> Rust[Rust impl base backfill]
    Raw --> Routes[route extraction]
    Go --> Final[resolved graph]
    Scala --> Final
    Dart --> Final
    Rust --> Final
```

单文件分析器负责语法局部事实；包级、文件级和可见域问题由调用图层或辅助索引收口。这样，单个文件即使不知道另一个文件的声明，也可以保留可解析引用。

### 注册表：`registry.py`

- `get_language_analyzer(language)` 返回 `(file_path, content, repo_dir, ctx) -> (functions, relationships)` 工厂；未注册语言返回 `None`，`CallGraphAnalyzer` 静默跳过。
- `AnalyzerContext` dataclass 显式承载跨文件状态：`python_project_modules`/`python_external_import_roots`、`go_visible`、`lean_files/scopes/aliases/private/protected`、`rust_impls`。语言特有副作用（Go 可见域、Lean 文件域、Python 外部 import 根）由各工厂写回 ctx，不藏在闭包里。
- 新增语言支持 = 在 `_REGISTRY` 注册一行工厂，`CallGraphAnalyzer` 分发逻辑零改动（2026-12-01 重构：17 分支 elif 链与 17 个样板方法收敛为 `_analyze_with()` 单入口）。
- 所有分析器的组件 ID 路径部分统一经 `utils/repo_paths.py::repo_relative_path()` 计算（realpath + posix 归一化），禁止各自调用 `os.path.relpath`。

## Component Responsibilities

### Python：`python.py`

`PythonASTAnalyzer` 继承 `ast.NodeVisitor`，提取顶层函数、类、类方法以及构造器。嵌套在函数内的类和函数不成为组件，但调用仍归因到外层组件。它维护 import origin、当前类、模块路径、变量类型和继承关系，对 `self`/`cls`、`super()`、同类方法、typed variable 和 import 符号分别解析。每个 `ast.Call` 最多产生一条关系；未知 receiver 的核心对象方法直接丢弃，其他未知调用保留为裸名未解析边。`SyntaxError` 只记录警告并返回空局部结果。

### C 与 C++：`c.py`、`c_declarators.py`、`cpp.py`

C 分析器使用 `tree_sitter_c`，只输出 `function` 与 `struct` 组件；`typedef struct` 优先使用 typedef 名。全局变量进入 `top_level_nodes` 供关系分析，但不作为 `Node` 输出。函数调用先写为 unresolved，等待调用图层跨文件解析；全局变量引用可形成 resolved 边。

`c_declarators.py` 专门处理 pointer、reference、括号和 attribute 包裹的声明器，避免只按第一个 identifier 取错函数名或变量名。

C++ 分析器输出 `class`、`struct`、`method`、`function`、`variable`、`type_alias`、`namespace`，方法 ID 使用 `<path>::<Class>.<method>`。原始 parse 错误较多时，会尝试剥离全大写 specifier 或独立宏后重解析；只有错误数确实下降才采用归一化树，且归一化保持行数不变。

### JavaScript 与 TypeScript：`javascript.py`、`typescript.py`

JS 分析器覆盖函数声明、generator、类/interface、类方法、箭头函数、CommonJS exports 和箭头函数字段。parser 初始化失败时跳过文件；关系按 `(caller, callee, call_line)` 去重。

TS 分析器额外处理 abstract class、type alias、enum、ambient/declare、module 与 export 声明，并过滤函数体内声明，只保留顶层或允许位置的组件。类构造依赖也会被提取。两者仍是表达式级启发式分析，不进行完整类型推导。

### Go：`go.py`、`go_package.py`

Go 分析器跳过 `_test.go` 与 vendor，输出 struct、interface、type、function、method。包外引用编码为 `<package_dir>/*.go::<name>`。`go_package.py` 解析 `go.mod` 与本地 `replace`；没有 `go.mod` 时只接受能映射到现有仓库目录的 GOPATH 风格 import。

`GoPackageIndex` 按目录和名称/方法建索引，仅唯一候选可解析。`link_go_interfaces()` 使用方法集合判断具体类型是否实现接口，并回填 `base_classes` 与 resolved 关系。

### Dart：`dart.py`、`dart_imports.py`、`dart_flutter.py`

Dart 同时输出粗粒度 `component_type` 和细粒度 `node_type`/`display_name`，使 mixin、extension、enum、widget 等身份不会破坏下游 class/interface/struct 筛选。`analyze_dart_file()` 把原始引用写入 `metadata["dart_raw_dependencies"]`。

`DartScopeIndex` 根据全部 library 指令建立 visible scope，限制私有名下划线，使用字段类型解析 `receiver.field.method`。增量合并时，缓存边必须通过原始引用重新验证，不能因为目标名仍存在就复活旧边。

`dart_flutter.py` 只根据直接父类型和同文件继承链识别 Flutter、Riverpod、Bloc、GoRouter 相关身份，不建立跨文件框架类型系统。

### Lean：`lean.py`、`lean_grammar.py`、`lean_resolution.py`

Lean 的结构来自 header scanner，引用来自 tree-sitter。原因是 grammar 对 `#eval`、`¬`、`←`、`do`、用户 notation 和 `end` 嵌套支持不足。scanner 会遮罩注释、字符串和字符，再识别 def/theorem/lemma/abbrev/instance/structure/class/inductive/axiom/opaque，以及 namespace、section、mutual、open、export。

`LeanNameResolver` 处理 import/source 顺序、scoped/select/hiding/renaming open、export 位置可见性、private/protected。名称采用最长常量前缀解析，歧义保持 unresolved；import cycle 不会中止解析。它不进行类型推导、外部声明展开或 notation 展开。grammar 通过离线路径加载。

### Rust：`rust.py`

Rust 分析器提取 struct、union、enum、trait、自由函数及 impl/trait 方法。映射为 struct→struct、union→struct、enum→class、trait→interface。外部根主要是 std/core/alloc，并有 primitive type 与调用噪声过滤。跨文件 trait impl 的 base class 由调用图层 `_resolve_rust_impl_bases()` 回填。

### Ruby：`ruby.py`

Ruby 是保守 tree-sitter 适配。身份格式为 `Namespace::Type#instance_method` 或 `Namespace::Type.singleton_method`。receiver 只按调用点之前、同一词法执行路径的 `Const.new` 赋值推断；条件分支和未知赋值不推断。动态派发与属性宏不生成组件或边。递归上限为 100，隐式调用使用 `ruby:implicit:` 前缀。

### Scala：`scala.py`

Scala 中 package 是声明身份，不一定等于目录。本地 ID 保持 `<relative_path>::<logical_name>`，跨文件引用使用 package-scoped reference。`ScalaPackageIndex` 按 `(package, logical_name)` 唯一解析，避免按尾名跨包误绑。调用图层在新增声明使旧边歧义时会丢弃旧缓存边。

### Zig：`zig.py`

Zig 只允许仓库内可验证声明形成边；未知 receiver 不降级为裸方法名。外部 import、test 块和缓存目录不进入组件图。grammar 或 parser 错误显式失败。由于文件级 import/open/export 会改变可见域，增量分析时 Zig 文件变化会触发该语言全量重解析。

### Vue：`vue.py`

Vue 使用确定性的顶层 SFC 块扫描。template/script 等块被等长掩码后传给 JS 或 TS analyzer，从而保持原始 `.vue` 行号。模板只提取组件标签、指令和插值中的已知标识符。只解析相对路径与 `@/` 别名；不跟随 mixins、extends、全局 `Vue.component`，其他 bundler 别名和包导入不成边。

### Java、Kotlin、C#、PHP

Java 构造 package_name、import_map 和 wildcard_imports，支持显式 import、通配导入和同包解析。Kotlin 是 tree-sitter 薄适配，不应按 Java 的完整 import 语义推断其能力。

C# 从 Java analyzer 移植，方法是一等组件，使用 namespace-qualified 身份，并由 using、alias、static using 驱动解析。已知限制包括 partial class 跨文件产生同名 qualified node、裸引用保持 unresolved、top-level statements 调用不归因，以及跨文件 global using 可见性未完整处理。

PHP 的 `NamespaceResolver` 处理 namespace、use 和 alias，提取 class/interface/trait/enum/function/method。关系覆盖 use、extends、implements、new 和 static call；模板文件跳过。

## 关键约束与异常

### Python

1. 测试函数以裸名 `_test_` 开头时被排除；带类限定或正常 `test_` 前缀的函数不受该规则影响（confidence: 0.98）。
   > Evidence: 组件收集条件检查 `node.name.startswith("_test_")`。
2. 函数内嵌套声明不单独成组件，调用归因到外层组件（confidence: 0.98）。
   > Evidence: visitor 用 `function_depth` 控制嵌套函数/类处理。
3. 每个 Call 最多生成一条关系，避免同一表达式被多个解析策略重复计数（confidence: 0.98）。
   > Evidence: 分支解析成功后统一进入单一关系追加路径。
4. `SyntaxError` 不向仓库级传播；坏文件产生警告和空局部结果（confidence: 0.99）。
   > Evidence: `except SyntaxError as e: logger.warning(...); return nodes, relationships, ...`。

### C/C++

1. C 只输出 function/struct，全局变量不是最终 [Node](../../../codewiki/src/be/dependency_analyzer/models/core.py)（confidence: 0.99）。
   > Evidence: 全局变量写入 `top_level_nodes`，组件追加仅发生在 function/struct 分支。
2. typedef struct 优先采用 typedef 名，否则退回结构体 tag 名（confidence: 0.98）。
   > Evidence: `typedef_name = ...; struct_name = typedef_name or tag_name`。
3. C++ 方法身份包含类名，不能只用裸方法名作为组件 ID（confidence: 0.99）。
   > Evidence: `component_id = f"{file_path}::{class_name}.{method_name}"`。
4. 归一化解析只有在错误数更少时采用，防止为消除 parse error 而破坏合法全大写类型（confidence: 0.99）。
   > Evidence: `if normalized_error_count < original_error_count: root_node = normalized_root`。
5. 声明器解析要穿透多层 pointer/reference/parenthesized/attribute 包装（confidence: 0.96）。
   > Evidence: `_unwrap_declarator()` 循环处理 `pointer_declarator`、`reference_declarator`、`parenthesized_declarator`、`attributed_declarator`。

### Go

1. 测试文件与 vendor 不进入 Go 分析结果（confidence: 0.99）。
   > Evidence: 入口提前检查 `file_path.endswith("_test.go")` 和 `"/vendor/"`。
2. 无 `go.mod` 时，只有 import 路径能映射到仓库现有目录才接受（confidence: 0.99）。
   > Evidence: GOPATH fallback 中执行 `candidate_dir = repo_root / import_path` 并检查 `is_dir()`。
3. 包索引只接受唯一候选；重名不会按尾名任选一个（confidence: 0.99）。
   > Evidence: `if len(matches) == 1: return matches[0]`。
4. 接口实现依赖方法集合匹配，不是仅凭类型名或 embed 文本（confidence: 0.96）。
   > Evidence: `link_go_interfaces()` 比较 concrete type 的 method sets。

### Dart 与增量缓存

1. `dart_raw_dependencies` 是旧缓存是否可复用的必要条件（confidence: 0.99）。
   > Evidence: `cached_edge_is_valid()` 首先检查该 metadata 键，缺少时返回 `False`。
2. 缓存边复核必须重新解析原始引用，不能只检查目标节点是否存在（confidence: 0.99）。
   > Evidence: `_parse_cached_dependency()` 重新读取 raw dependency 的 target、receiver 和 call kind。
3. 下划线私有名只在当前 library 内可见（confidence: 0.99）。
   > Evidence: `_is_private()` 与 visible-scope 过滤共同限制私有声明。
4. receiver 字段类型可参与三级调用解析，例如 `repo.service.find()`（confidence: 0.95）。
   > Evidence: [DartScopeIndex](../../../codewiki/src/be/dependency_analyzer/analyzers/dart_imports.py) 建立 field type 映射并按 receiver 链下降。
5. Flutter 相关识别只沿直接父类型与同文件继承链，不承诺跨库框架语义（confidence: 0.96）。
   > Evidence: `dart_flutter.py` 的继承遍历仅使用当前解析上下文。

### Lean

1. 结构扫描与引用扫描分离，避免 grammar 对合法 Lean 语法失败时丢失全部结构（confidence: 0.99）。
   > Evidence: header scanner 独立识别声明，tree-sitter 只用于引用。
2. import 解析必须尊重 source 文件顺序，前向引用不能默认可见（confidence: 0.97）。
   > Evidence: resolver 按 import/source 顺序建立可见性。
3. open 的 scoped/select/hiding/renaming 会改变名称绑定，不能当普通 import 处理（confidence: 0.98）。
   > Evidence: `LeanNameResolver` 分别解析这些 open 形态。
4. 名称歧义保持 unresolved，不按最后一个声明覆盖（confidence: 0.99）。
   > Evidence: 最长前缀匹配后检查候选集合，多个候选时不返回绑定。
5. import cycle 只记录问题，不中止整个名称解析（confidence: 0.98）。
   > Evidence: 循环检测分支记录日志后继续处理其他文件。

### Ruby、Scala、Zig 与 Vue

1. Ruby 只接受调用点前、同一词法执行路径的 receiver 赋值（confidence: 0.99）。
   > Evidence: `_resolve_const_new_receiver()` 在执行路径上前向查找赋值。
2. Ruby 限定调用失败后不得降级为裸方法名，否则会跨类误绑（confidence: 0.99）。
   > Evidence: resolver 对 `.`/`#` 调用返回受限结果，只有 implicit 前缀走裸名回退。
3. Scala 跨文件引用必须携带 package 身份，目录不能代替 package（confidence: 0.98）。
   > Evidence: 包级引用编码与 `ScalaPackageIndex` 均以 package 为键。
4. Zig 未知 receiver 保持 unresolved，不猜测方法属于哪个类型（confidence: 0.99）。
   > Evidence: receiver 无法解析时直接返回，不生成裸 callee。
5. Vue 模板与脚本通过等长掩码保持原始行号（confidence: 0.99）。
   > Evidence: 每个非目标块替换为等长空白，再调用 JS/TS analyzer。
6. Vue 只解析相对路径与 `@/` 别名；mixin、extends 和全局注册不在当前依赖模型内（confidence: 0.98）。
   > Evidence: import 路径过滤和模板标识符收集均有明确允许列表。

## 数据流与失败边界

语言分析器返回三类信息：组件节点、局部调用关系、语言专用上下文。组件通常带 `language`、`component_id`、`qualified_name` 和源码位置；调用关系在局部阶段可能 unresolved，由 `CallGraphAnalyzer` 建立跨文件索引后解析。

异常策略并不统一：Python 语法错误可降级为空结果，Ruby/Zig 对 grammar 或 parser 失败更显式，Lean 在调用图层会被提升为仓库级失败。调用方不能假设“任何单文件错误都只会少一个节点”。

增量分析只对具备有效上下文的语言安全。Dart 需要原始引用复核，Zig 因文件级可见域变化全量重解析，Lean 由调用图层采用保守全量策略，Scala 在索引歧义时丢弃旧边。缓存节省的是解析工作，不保证旧关系继续有效。

## Cross-References

- [AnalysisPipeline](./AnalysisPipeline.md)：语言分派、超时、缓存合并与跨文件解析。
- [AnalyzerModels](./AnalyzerModels.md)：节点、关系和 metadata 契约。
- [AnalyzerUtils](./AnalyzerUtils.md)：grammar、安全读取与外部符号过滤。
- [GraphAndSort](./GraphAndSort.md)：把解析结果转换为依赖图和拓扑数据。
- [RouteExtractors](./RouteExtractors.md)：从分析后的源码提取 HTTP/MQ 路由。
