---
type: Module
title: RouteExtractors
description: 从 Python、Java、JavaScript/TypeScript 与 Go 源码提取 HTTP 客户端/服务端路由，并从多语言源码识别 Kafka、RabbitMQ、RocketMQ 与 Celery 消息端点。
metadata:
  resource: codewiki/src/be/dependency_analyzer/route_extractors/
tags: [routing, http, mq, fastapi, spring, express, gin, static-analysis]
generated: {by: codewiki/5.16.8, at: 2026-11-29T03:10:00Z}
status: stable
stale_after: 2027-02-28
sources:
  - {id: registry, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/route_extractors/__init__.py", title: Extractor registry, last_modified: null}
  - {id: python, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/route_extractors/python_routes.py", title: Python route extractor, last_modified: null}
  - {id: java, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/route_extractors/java_routes.py", title: Java route extractor, last_modified: null}
  - {id: js, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/route_extractors/js_routes.py", title: JavaScript and TypeScript route extractor, last_modified: null}
  - {id: go, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/route_extractors/go_routes.py", title: Go route extractor, last_modified: null}
  - {id: mq, resource: "repo://codewiki/src/be/dependency_analyzer/analyzers/route_extractors/mq_patterns.py", title: MQ route patterns, last_modified: null}
---

# RouteExtractors

`RouteExtractors` 把源码中的 HTTP/MQ 端点转换为 `RouteNode`。HTTP 提取按扩展名注册，MQ 提取跨语言执行。Python 使用标准库 AST；Java、JS/TS、Go 使用正则启发式。它们适合提取直接写出的路由与客户端调用，不提供完整框架语义、动态路由求值或类型推导。

## Component Constraint Index

| Component | Constraints | Risks | Summary |
|---|---:|---:|---|
| `get_extractor` | 3 | 1 | 按扩展名延迟选择提取器 |
| `extract_python_routes` | 5 | 4 | AST 装饰器、HTTP client 与 URL 规范化 |
| `extract_java_routes` | 5 | 4 | 正则识别 Spring/JAX-RS/RestTemplate/WebClient |
| `extract_js_routes` / `extract_ts_routes` | 5 | 4 | Express/Nest 与常见 HTTP client |
| `extract_go_routes` | 4 | 3 | Gin/Chi/Echo/net-http 与客户端调用 |
| `extract_mq_routes` | 4 | 3 | 十组 broker 模式与 role 约定 |
| `CallGraphAnalyzer._extract_routes` | 3 | 2 | 每文件 HTTP + 全语言 MQ 的组合入口 |

## Architecture Overview

```mermaid
flowchart TD
    Files[analyzed source files] --> Lang{extension}
    Lang -->|py| Python[Python AST extractor]
    Lang -->|java| Java[Java regex extractor]
    Lang -->|js jsx mjs ts tsx| JS[JS and TS regex extractor]
    Lang -->|go| Go[Go regex extractor]
    Lang -->|other| None[no HTTP extractor]
    Python --> Routes[RouteNode list]
    Java --> Routes
    JS --> Routes
    Go --> Routes
    Files --> MQ[extract_mq_routes]
    MQ --> Routes
    Routes --> Matcher[CrossServiceMatcher]
    Routes --> Topology[WorkspaceTopology]
```

注册表只决定 HTTP 提取器；MQ 模式没有扩展名门槛，因此 `.vue`、`.kt`、`.php` 等没有 HTTP 提取器的文件仍可能产出 MQ `RouteNode`。

## Component Responsibilities

### 注册表：`__init__.py`

- `RouteExtractor` 类型别名是 `Callable[[str, str, str, str], List[RouteNode]]`，参数为文件路径、源码、仓库名、仓库根路径。
- `_lazy_register()` 首次调用时注册 `.py`、`.java`、`.js/.jsx/.mjs`、`.ts/.tsx`、`.go`。
- `get_extractor()` 对未知扩展名返回 `None`，调用方必须允许“无 HTTP 提取器”。
- 所有 extractor 的组件 ID 路径部分统一经 `utils/repo_paths.py::repo_relative_path(file_path, repo_path)` 计算（2026-12-01 修复：此前相对 CWD 计算，组件 ID 与主分析器永远对不上，跨服务路由边悬空）。

### Python：`python_routes.py`

- 服务端：FastAPI 的 get/post/put/delete/patch/head/options 装饰器；Flask `@route` 与 methods 列表。
- 客户端：模块级 requests/httpx/aiohttp 调用，以及 httpx Client/AsyncClient、requests Session、aiohttp ClientSession 实例。
- URL 去 scheme/host，相对路径补 `/`；f-string 动态表达式替换为 `{}`。
- `SyntaxError` 返回空列表，不抛出到仓库分析。
- 文件包含 Django `path/re_path/url` 的辅助代码，但没有实际 `visit_Call` 提取分支，不能视为可用 Django 路由支持。

### Java：`java_routes.py`

- Spring MVC 方法注解与 `@RequestMapping`，支持类级前缀拼接。
- JAX-RS 方法注解与类/方法 `@Path` 拼接。
- RestTemplate 的 getForObject/getForEntity/postForObject/postForEntity/put/delete/exchange。
- WebClient 的 get/post/put/delete 与后续 uri 字符串。
- Feign 方法目前是 no-op，因为 Spring 注解已由统一路径处理。
- 实现是正则启发式，不是 tree-sitter；类名、方法名和 receiver 通过回溯上下文估计。

### JavaScript/TypeScript：`js_routes.py`

- Express/Koa 的 `obj.METHOD("path")`，排除 axios/got/ky/fetch/window/document 及常见 client 名称。
- NestJS `@Get/@Post/...` 与 `@Controller` 前缀。
- axios、fetch、got/ky/node-fetch 客户端调用。
- fetch 默认 GET，并在后续有限字符窗口内查找 method 字段。
- 客户端路径长度小于 2 时跳过；component_id 使用 `<rel>::<enclosing_function_or_path>`。

### Go：`go_routes.py`

- Gin `METHOD`，其中 ANY 归为 GET。
- Chi/Echo/mux 的 HandleFunc/Handle，默认 GET。
- net/http HandleFunc/Handle，默认 GET。
- 客户端 http.Get/Post/PostForm/Do/Head 与 NewRequest，Do 默认 GET。
- 所属函数通过 `func` 正则回溯估计。

### MQ：`mq_patterns.py`

十组正则模式覆盖：

- Kafka Java producer/consumer。
- RabbitMQ producer/consumer。
- RocketMQ producer/consumer。
- Celery producer/consumer。
- Python Kafka producer。
- Go Kafka producer。

producer 标为 `RouteRole.CLIENT`，consumer 标为 `RouteRole.SERVER`。路由键由 broker 与 topic 生成，`extra` 保存两者。Celery `@app.task` 没有显式 name 时，用 enclosing function 名作为 topic。

## 关键约束与异常

### 注册与调用边界

1. HTTP 提取器按小写扩展名选择，未注册扩展名不会产生 HTTP 路由（confidence: 0.99）。
   > Evidence: `extractor = _EXTRACTORS.get(ext.lower())`；未知分支返回 `None`。
2. 提取器注册是延迟的，导入注册表本身不会导入所有语言模块（confidence: 0.99）。
   > Evidence: `_lazy_register()` 在 `get_extractor()` 内首次调用。
3. 每个文件先执行 HTTP 提取，再无条件执行 MQ 提取；两者是并列来源而非互斥分支（confidence: 0.99）。
   > Evidence: `_extract_routes()` 中 `routes.extend(extractor(...))` 后调用 `extract_mq_routes(...)`。
4. 单文件路由提取异常只记录 debug，不中止仓库分析（confidence: 0.98）。
   > Evidence: `except Exception as e: logger.debug(...)` 包裹 HTTP 与 MQ 提取。

### Python HTTP

1. FastAPI 只识别七个明确列出的方法装饰器；未列出的装饰器不会自动成为 HTTP server route（confidence: 0.99）。
   > Evidence: `_HTTP_DECORATORS`/方法集合列出 get、post、put、delete、patch、head、options。
2. Flask `methods` 列表只取第一个合法方法，默认 GET；同一 path 的多个 method 不会被拆成多条 [RouteNode](../../../codewiki/src/be/dependency_analyzer/models/cross_service.py)（confidence: 0.98）。
   > Evidence: 装饰器关键字解析后使用 `methods[0] if methods else "GET"`。
3. 已知 HTTP client 变量会进入后续调用解析；仅看模块级函数名不足以覆盖 session/client 场景（confidence: 0.98）。
   > Evidence: visitor 分别跟踪 httpx Client/AsyncClient、requests Session、aiohttp ClientSession 赋值。
4. f-string 的动态表达式被替换为 `{}`，静态片段保留（confidence: 0.98）。
   > Evidence: `_resolve_fstring_path()` 遍历 `FormattedValue` 并追加 `{}`。
5. URL 去 scheme/host 后，相对路径补前导 `/`；路由键面向路径而非完整网络地址（confidence: 0.98）。
   > Evidence: `urlparse` 后取 path，并在不以 `/` 开头时拼接 `/`。

### Java HTTP

1. Spring 类级 `@RequestMapping` 前缀会与方法路径拼接（confidence: 0.98）。
   > Evidence: `_extract_spring_routes()` 先收集 class mapping，再组合 method mapping。
2. JAX-RS 的类级与方法级 `@Path` 会拼接为一个路径（confidence: 0.98）。
   > Evidence: 两个 `@Path` 捕获结果统一 `join_paths()`。
3. `RestTemplate.exchange()` 未真正解析 `HttpMethod` 参数，默认按 GET 记录（confidence: 0.99）。
   > Evidence: exchange 分支只取 URL 参数，`method="GET"` 被显式传入。
4. put/delete 通过 receiver 名称排除 Map，并要求 HTTP client 名称，属于命名启发式（confidence: 0.95）。
   > Evidence: 分支包含 `_looks_like_http_client()` 与 map receiver 排除。
5. 所有框架与客户端识别都基于正则，不保证跨行、注解参数顺序或复杂表达式语义正确（confidence: 0.97）。
   > Evidence: 文件没有 tree-sitter parser，主要入口为 `re.finditer()` 与 `re.search()`。

### JS/TS HTTP

1. Express 风格调用会排除常见 HTTP client 与浏览器全局对象，避免把 `axios.get()` 当服务端路由（confidence: 0.98）。
   > Evidence: `_CLIENT_NAMES`、`_NON_ROUTER_NAMES` 与 receiver 检查。
2. 中间件 `use` 被跳过，不生成 HTTP method route（confidence: 0.99）。
   > Evidence: `if method == "use": continue`。
3. `_EXPRESS_METHODS` 虽包含 `all`，实际正则未包含 `all`，该分支不可达（confidence: 0.99）。
   > Evidence: 方法集合含 `"all"`，但路由正则只列 get/post/put/delete/patch/options/head。
4. fetch 默认 GET，只在后续 200 字符内查找 method 字段，窗口外配置会丢失（confidence: 0.98）。
   > Evidence: `window = content[end:end + 200]`。
5. NestJS Controller 前缀与路由装饰器路径统一规范化，组件 ID 仍使用文件相对路径和上下文名（confidence: 0.96）。
   > Evidence: `_route_node()` 统一构造 component_id，Nest 分支先拼接 controller prefix。

### Go 与 MQ

1. Gin ANY 被归一为 GET，而不是保留为独立通配方法（confidence: 0.99）。
   > Evidence: `if method == "ANY": method = "GET"`。
2. HandleFunc/Handle 与 net/http 注册默认 GET，即使真实框架允许任意方法（confidence: 0.98）。
   > Evidence: 相关分支构造 [RouteNode](../../../codewiki/src/be/dependency_analyzer/models/cross_service.py) 时固定 `method="GET"`。
3. `http.Do` 未从 request 对象推断方法，默认 GET（confidence: 0.99）。
   > Evidence: Do 分支直接使用默认 method。
4. MQ 的 producer 是 CLIENT、consumer 是 SERVER；方向由消息角色决定，不由源码文件位置决定（confidence: 0.99）。
   > Evidence: producer 分支写 `RouteRole.CLIENT`，consumer 分支写 `RouteRole.SERVER`。
5. MQ 键只包含 broker 与 topic，不包含队列消费组、分区或实例名（confidence: 0.98）。
   > Evidence: `route_key=make_mq_route_key(broker, topic)`。

## 数据流与接口契约

提取器的统一输出是 `RouteNode` 列表。每个节点至少包含：

- `route_key`：HTTP 为 `__route__METHOD__canonical_path`，MQ 为 `__mq__broker_lower__topic`。
- `protocol`、`role`：HTTP server/client 与 MQ producer/consumer 的方向语义。
- `path` 或 MQ topic 对应的原始/规范化信息。
- `component_id`、`repo_name`、`file_path`、可选行号与 framework。
- `extra`：提取器特定数据，例如 broker/topic 或 client kind。

`CrossServiceMatcher` 后续按协议消费这些字段。HTTP 依赖规范化 route_key 和路径段；MQ 依赖精确 route_key。提取器不负责跨仓库匹配，也不验证目标服务是否真实存在。

## 边界与已知缺口

- Python Django 只有辅助代码，没有实际路由收集；Django 项目不能据此获得完整端点列表。
- Java、JS/TS、Go 是正则分析，变量重命名、多行表达式、动态拼接和框架封装可能漏报或误报。
- Java `exchange` 与 Go `Do` 的默认 GET 不等于真实 HTTP 方法。
- JS `all` 路由当前不会被正则识别。
- 不解析运行时配置、环境变量、网关规则、反向代理或 OpenAPI 文件。
- 模板/宏/注解生成的隐式路由不在静态模式覆盖范围内。

## Cross-References

- [AnalysisPipeline](./AnalysisPipeline.md)：调用路由提取并把结果暴露给工作区匹配。
- [AnalyzerModels](./AnalyzerModels.md)：`RouteProtocol`、`RouteRole`、`RouteNode` 与 `WorkspaceTopology`。
- [AnalyzerUtils](./AnalyzerUtils.md)：`canonicalize_path()` 与 HTTP/MQ route key。
- [LanguageAnalyzers](./LanguageAnalyzers.md)：提供源码文本与文件级语言分派。
- 跨仓库匹配与服务流图参见仓库内 `repowiki/wiki/modules/DependencyAnalyzer.md`。
