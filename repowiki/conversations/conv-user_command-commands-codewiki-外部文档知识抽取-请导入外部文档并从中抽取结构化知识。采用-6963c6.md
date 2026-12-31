---
type: Conversation
title: "conversation 20261222T121731Z"
status: distilled
stale_after: 2027-03-22
generated: { by: codewiki/5.17.5, at: 2026-12-22T12:17:31Z }
captured_at: "2026-12-22T12:17:31Z"
content_hash: "sha256:252891029242ac1e24819f6f9831b32e365baef3449f9e7ff7d14f51d30548da"
friction_score: 5
friction_signals: "correction=0,interrupt=0,repeat=0,user_turns=4"
keep_raw: false
link_to: ""
source_session: "434ebc1ebc9c4d18bc29f6b5ff4560c0"
turn_count: 40
---

# Conversation Transcript

user: <user_command>
--- commands: codewiki/外部文档知识抽取--- 
 请导入外部文档并从中抽取结构化知识。采用「骨架提取 → 去重检查 → 证据校验 → 页面撰写」两阶段流程，按以下步骤执行：

## 步骤 1: 导入文档
调用 ingest_source(repo_path="d:\repos\CodeWiki-Plus\、", source_ref="D:\repos\knowledge-wiki-se-test\knowledge-wiki-se-main\examples\demo_workspace\data_room\docs 下面的三个文件")
- 文档会被复制到 d:\repos\CodeWiki-Plus\、/repowiki/raw/sources/ 并注册到 source_registry.json
- 此步骤直接传入 repo_path，无需 session

## 步骤 2: 骨架提取（Pass 0 — 只识别，不撰写）
1. 通读源文档 "D:\repos\knowledge-wiki-se-test\knowledge-wiki-se-main\examples\demo_workspace\data_room\docs 下面的三个文件"（使用 Read 工具直接读取原始文件，无需 view_repo_file），标记关键实体和抽象概念
2. 调用 get_prompt(prompt_type="extraction_scan", variables={"granularity": "exhaustive"}) 获取识别规则和粒度指引
3. 按模板输出 JSON 骨架：每项只含 title/type/summary/aliases/source_ref/target_page
- **本阶段禁止撰写页面正文**
- 每项必须携带 `[^src:docs 下面的三个文件:<line_range>]` 行范围引用，指向源文档中实质性讨论该项的位置

## 步骤 3: 去重检查（语义去重）
对每个骨架项：
1. 调用 query_wiki(repo_path="d:\repos\CodeWiki-Plus\、", query="<title 及 aliases>") 搜索已有相似页面
2. 调用 get_prompt(prompt_type="extraction_dedup") 获取去重判定规则
3. 按规则将每项三分类：**create**（新建页面）/ **merge**（合并进已有页面）/ **drop**（丢弃）
- 核心原则：**related ≠ same**——相关不等于相同，拿不准就不合并

## 步骤 4: 证据校验
重读源文档（带行号），逐项校验存活的骨架项：
- source_ref 行范围内必须**实质性讨论**该项（独立段落、≥2 句或列表要点展开），而非顺带提及
- 一次性提及按当前 granularity 处理：focused/standard 直接丢弃；exhaustive 可保留但页面中须注明仅为提及
- 无法给出真实引用的项应丢弃——**无引用不成立**

## 步骤 5: 撰写知识页面
1. 源文档摘要: write_doc_file(repo_path="d:\repos\CodeWiki-Plus\、", filename="docs 下面的三个文件.md", page_type="source", content=...)
   - 调用 get_prompt(prompt_type="source_summary") 获取模板
2. 实体页面（action=create）: write_doc_file(repo_path="d:\repos\CodeWiki-Plus\、", filename="<实体名>.md", page_type="entity", content=...)
   - 调用 get_prompt(prompt_type="entity_page") 获取模板（含编译器写作纪律）
3. 概念页面（action=create）: write_doc_file(repo_path="d:\repos\CodeWiki-Plus\、", filename="<概念名>.md", page_type="concept", content=...)
   - 调用 get_prompt(prompt_type="concept_page") 获取模板（含编译器写作纪律）
4. action=merge 的项: 先用 view_repo_file 读取已有页面，再用 edit_doc_file 追加新事实
   - 新事实必须附 `[^src:docs 下面的三个文件:<line_range>]` 引用；补充 aliases；不得覆盖或删除已有内容

## 步骤 6: 构建知识图谱并验证
- 页面间使用 [[wikilink]] 互相引用（如 [[认证服务]]、[[OAuth2]]）
- build_search_index 会自动解析 wikilink 为图谱边
- 调用 query_wiki(repo_path="d:\repos\CodeWiki-Plus\、", query="<实体/概念名>") 验证新页面可被检索
- 之后可通过 query_wiki(repo_path="d:\repos\CodeWiki-Plus\、", query, hop=1) 进行多跳关联搜索

## 写作纪律（所有页面通用）
- **编译器模式**：事实性陈述直接引用源文档原句并标注 `[^src:docs 下面的三个文件:<a-b>]`，可轻排序、去重、连接，但不得为风格改写或扩写
- **禁止修辞填充**："旨在帮助…"、"该平台致力于…"、"具有重要意义"等套话不得出现，除非源文档原文如此
- **范围纪律**：页面每个陈述必须关于页面标题本身；与标题不符的材料（即使相关）应拒绝采纳
- 使用 frontmatter_extra 添加 aliases（搜索加权 3x）和 source_refs

## 注意事项
- 整个流程直接使用 repo_path（自动推导 output_dir），无需 analyze_repo
- write_doc_file 直接传 repo_path 参数
- ingest_source 只负责存储，不会自动生成 entity/concept 页面
- 每个页面应包含：定义、关键属性、与其他实体的关系、来源引用--- commands end ---
 
</user_command>

@command://codewiki/外部文档知识抽取
assistant: [tool: ask_followup_question · {"questions": "[{\"header\": \"任务关联\", \"multiSelect\": false, \"options\": [{\"description\": \"task_id=他山之石\", \"label\": \"他山…
user: <question>本次会话要关联哪个任务？（列表里没有想要的任务时，可直接在弹框的输入框里输入新任务名后回车）</question>
<answers>
跳过
</answers>
</question_item>
</questions>
</question_answer>
assistant: 收到，跳过任务关联，直接开始执行外部文档知识抽取流程。

先查看源文档目录，并获取所需 MCP 工具的参数说明：

[tool: list_dir · {"target_directory": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\examples\\demo_workspace\\data_room\\docs"}]

[tool: mcp_get_tool_description · {"toolRequests": "[[\"codewiki\", \"ingest_source\"], [\"codewiki\", \"get_prompt\"], [\"codewiki\", \"query_wiki\"], [\"code…
assistant: 用户选择跳过任务关联。现在开始执行外部文档知识抽取流程。

**步骤 1：导入三个源文档**，同时读取源文件内容并获取骨架提取规则：

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "ingest_source", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"source_ref\": …

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "ingest_source", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"source_ref\": …

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "ingest_source", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"source_ref\": …

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\examples\\demo_workspace\\data_room\\docs\\design-order-v2.txt"}]

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\examples\\demo_workspace\\data_room\\docs\\meeting-arch-2026-04-10.…

[tool: read_file · {"filePath": "D:\\repos\\knowledge-wiki-se-test\\knowledge-wiki-se-main\\examples\\demo_workspace\\data_room\\docs\\prd-order-v2.txt"}]

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "get_prompt", "arguments": "{\"prompt_type\": \"extraction_scan\", \"variables\": {\"granularity\…
assistant: 三个源文档已导入成功（`design-order-v2`、`meeting-arch-2026-04-10`、`prd-order-v2`，存于 `repowiki/raw/sources/`）。已通读全文，现输出 **Pass 0 骨架**（exhaustive 粒度，只识别不撰写）：

```json
{
  "items": [
    {"title": "订单核心服务（order-service / OMS）", "type": "entity",
     "summary": "交易中台团队维护的订单核心服务，v2 方案覆盖幂等下单接口、事件驱动支付状态推进、库存预占与热点缓存，压测基线 12,000 QPS / P99 85ms",
     "aliases": ["order-service", "OMS", "订单服务"],
     "source_ref": "[^src:design-order-v2:3-19] [^src:prd-order-v2:3-11] [^src:meeting-arch-2026-04-10:5-10]",
     "target_page": "wiki/entities/order-service.md"},
    {"title": "交易中台团队（trade-team）", "type": "entity",
     "summary": "order-service 的维护团队，Owner 为张伟",
     "aliases": ["trade-team"],
     "source_ref": "[^src:design-order-v2:5-6]",
     "target_page": "wiki/entities/trade-team.md"},
    {"title": "张伟", "type": "entity",
     "summary": "order-service 的 Owner，同时是 inventory-service 熔断降级方案的负责人",
     "aliases": [],
     "source_ref": "[^src:design-order-v2:6] [^src:meeting-arch-2026-04-10:9]",
     "target_page": "wiki/entities/张伟.md"},
    {"title": "payment-service（支付服务）", "type": "entity",
     "summary": "向上游发出 payment.succeeded 事件推进订单至 PAID；其回调重试次数在 PRD 与设计文档中存在分歧",
     "aliases": ["支付服务"],
     "source_ref": "[^src:design-order-v2:10,16] [^src:prd-order-v2:10] [^src:meeting-arch-2026-04-10:10]",
     "target_page": "wiki/entities/payment-service.md"},
    {"title": "inventory-service（库存服务）", "type": "entity",
     "summary": "提供库存预占接口的下游服务；扣减接口无降级开关，异常时直接阻塞主下单链路",
     "aliases": ["库存服务"],
     "source_ref": "[^src:design-order-v2:11] [^src:meeting-arch-2026-04-10:9]",
     "target_page": "wiki/entities/inventory-service.md"},
    {"title": "幂等键（idempotency_key）", "type": "concept",
     "summary": "下单接口必传的客户端幂等键（UUID，24h 幂等窗口），重复提交返回 ORD_409_DUPLICATE；PRD 将防重提交列为核心目标",
     "aliases": ["idempotency_key", "防重提交", "幂等"],
     "source_ref": "[^src:design-order-v2:9] [^src:prd-order-v2:6,11]",
     "target_page": "wiki/concepts/幂等键.md"},
    {"title": "订单超时关单", "type": "concept",
     "summary": "未支付订单自动关闭机制；PRD 定 30 分钟、设计文档定 15 分钟（900s），架构评审标记为待确认冲突",
     "aliases": ["自动关单", "延迟关单", "order.close_timeout_sec"],
     "source_ref": "[^src:design-order-v2:15] [^src:prd-order-v2:9] [^src:meeting-arch-2026-04-10:10]",
     "target_page": "wiki/concepts/订单超时关单.md"},
    {"title": "支付回调重试", "type": "concept",
     "summary": "支付回调 Webhook 重试策略；设计文档配置 max_retries=3，PRD 要求不少于 5 次且指数退避",
     "aliases": ["payment.webhook.max_retries", "webhook 重试"],
     "source_ref": "[^src:design-order-v2:16] [^src:prd-order-v2:10]",
     "target_page": "wiki/concepts/支付回调重试.md"},
    {"title": "订单热点缓存", "type": "concept",
     "summary": "order-service 热点缓存方案：初版 Redis 单机主从，架构评审决议升级为 Redis Cluster（16 分片），否决本地缓存方案",
     "aliases": ["热点缓存", "缓存升级"],
     "source_ref": "[^src:design-order-v2:14] [^src:meeting-arch-2026-04-10:6]",
     "target_page": "wiki/concepts/订单热点缓存.md"},
    {"title": "预占库存", "type": "concept",
     "summary": "下单时同步调用 inventory-service 预占库存，超时关单时释放；PRD 将库存准确扣减列为核心目标",
     "aliases": ["库存预占"],
     "source_ref": "[^src:design-order-v2:11] [^src:prd-order-v2:6,9]",
     "target_page": "wiki/concepts/预占库存.md"}
  ]
}
```

> 折叠说明（范围纪律）：`POST /api/v2/orders`、`ORD_409_DUPLICATE`、`PAID` 状态、压测基线并入 order-service 页；`payment.succeeded` 并入 payment-service 页；`Redis Cluster`/`本地缓存` 并入订单热点缓存页；`熔断降级` 并入 inventory-service 页；`指数退避` 并入支付回调重试页；`UUID`、`P99`、`Q2 压测` 为顺带提及不单独立页。

**步骤 3：去重检查**——并行检索已有相似页面，同时获取去重规则与三个页面模板：

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"query\": \"订单核心服务…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"query\": \"交易中台团队…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"query\": \"张伟\", …

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"query\": \"paymen…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"query\": \"invent…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"query\": \"幂等键 id…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"query\": \"订单超时关单…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"query\": \"支付回调重试…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"query\": \"订单热点缓存…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"query\": \"预占库存 库…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "get_prompt", "arguments": "{\"prompt_type\": \"extraction_dedup\"}"}]

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "get_prompt", "arguments": "{\"prompt_type\": \"source_summary\"}"}]

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "get_prompt", "arguments": "{\"prompt_type\": \"entity_page\"}"}]

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "get_prompt", "arguments": "{\"prompt_type\": \"concept_page\"}"}]
assistant: 前 3 项检索确认无已有页面；后 7 项因并发过载超时，分两批重试：

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"mode\": \"check\", \"query\": \"payment-service 支付服务\", \"repo_pat…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"mode\": \"check\", \"query\": \"inventory-service 库存服务\", \"repo_p…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"mode\": \"check\", \"query\": \"幂等键 idempotency_key 防重提交\", \"repo…
assistant: 并发仍超时，改为逐个串行重试：

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"mode\": \"check\", \"query\": \"payment-service 支付服务\", \"repo_pat…
assistant: 持续超时。先测试 MCP 服务器是否整体卡死（用轻量调用探测）：

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"mode\": \"check\", \"query\": \"订单\", \"repo_path\": \"d:\\\\repos…
assistant: MCP 服务正常，刚才是 14 路并发导致过载。继续分批完成剩余去重检查：

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"mode\": \"check\", \"query\": \"payment-service 支付服务\", \"repo_pat…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"mode\": \"check\", \"query\": \"inventory-service 库存服务\", \"repo_p…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"mode\": \"check\", \"query\": \"幂等键 idempotency_key 防重提交\", \"repo…
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"mode\": \"check\", \"query\": \"订单超时关单 自动关单 close_timeout\", \"rep…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"mode\": \"check\", \"query\": \"支付回调重试 webhook max_retries\", \"re…

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"mode\": \"check\", \"query\": \"订单热点缓存 Redis Cluster 缓存升级\", \"rep…
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"mode\": \"check\", \"query\": \"预占库存 库存预占 reserve\", \"repo_path\"…
assistant: MCP 服务恢复正常（此前是 14 路并发导致超时）。去重检查已全部完成——**所有命中仅为刚导入的 raw 源文件本身，知识库中无已有实体/概念页面**，按 `related ≠ same` 原则全部判定为 **create**。

**步骤 4 证据校验**（基于已读的带行号原文）：
- 10 项中 9 项在源文档行范围内有实质性讨论（独立小节/列表要点）✓
- `交易中台团队（trade-team）` 仅在 design-order-v2:5-6 被提及一次 → exhaustive 粒度可保留，页面须注明仅为提及 ✓

**步骤 5：撰写页面**。第一批——3 个源文档摘要页 + order-service 实体页：

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "write_doc_file", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"filename\": \…

[tool: mcp_call_tool · {"arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"filename\": \"prd-order-v"}]
assistant: 第一个源摘要页已创建。继续写 `prd-order-v2` 源摘要页：

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "write_doc_file", "arguments": "{\"content\": \"## Summary\\n\\n《订单核心服务重构 PRD v2》：核心目标为支持大促峰值 12,…
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "write_doc_file", "arguments": "{\"content\": \"## Summary\\n\\n《交易链路架构评审会议纪要（2026-04-10）》：会议拍板订单…
assistant: 3 个源摘要页完成。现在写实体页面（第一批：order-service、trade-team、张伟）：

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "write_doc_file", "arguments": "{\"content\": \"## Overview\\n\\n订单核心服务（order-service / OMS），由交易中…
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "write_doc_file", "arguments": "{\"content\": \"## Overview\\n\\n交易中台团队（trade-team），负责维护订单核心服务（or…
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "write_doc_file", "arguments": "{\"content\": \"## Overview\\n\\n张伟，订单核心服务（order-service / OMS）的 …
assistant: -

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "write_doc_file", "arguments": "{\"content\": \"## Overview\\n\\npayment-service（支付服务），向上游发出 `pay…
assistant: -

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "write_doc_file", "arguments": "{\"content\": \"## Overview\\n\\ninventory-service（库存服务），提供库存预占接口…
assistant: 5 个实体页全部完成。现在写概念页面（第一批：幂等键、订单超时关单）：

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "write_doc_file", "arguments": "{\"content\": \"## Definition\\n\\n幂等键（`idempotency_key`）是订单创建接口的…
assistant: -

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "write_doc_file", "arguments": "{\"content\": \"## Definition\\n\\n订单超时关单：用户下单后若未在规定时间内完成支付，系统自动关…
assistant: -

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "write_doc_file", "arguments": "{\"content\": \"## Definition\\n\\n支付回调重试：支付回调 Webhook 的重试策略。设计文档…
assistant: -

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "write_doc_file", "arguments": "{\"content\": \"## Definition\\n\\n订单热点缓存：order-service 的热点数据缓存方案…
assistant: -

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "write_doc_file", "arguments": "{\"content\": \"## Definition\\n\\n预占库存：下单时由 [[订单核心服务（order-servi…
assistant: 13 个页面全部写入完成。**步骤 6：构建索引并验证**——先获取 `close_session` 参数说明：

[tool: mcp_get_tool_description · {"toolRequests": "[[\"codewiki\", \"close_session\"]]"}]
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "close_session", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"force\": true}…
assistant: close_session 已执行（索引重建完成）。返回中提到有 76 条待确认草稿笔记，但那是本仓库历史积压，与本次抽取无关，不动它们。

现在验证新页面可被检索：

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"mode\": \"check\", \"query\": \"订单核心服务 order-service\", \"repo_pat…
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"mode\": \"check\", \"query\": \"订单超时关单 15分钟 30分钟\", \"repo_path\":…
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"hop\": 1, \"query\": \"幂等键 idempotency_key\", \"repo_path\": \"d:\…
assistant: 验证通过——新页面可被 BM25 检索命中，且 wikilink 图谱边已建立（`related` 字段显示 order-service ↔ 各概念页的双向边）。写入工作记忆后总结：
assistant: 外部文档知识抽取流程已全部完成。总结如下：

## 执行结果

**步骤 1 — 导入**：3 个源文档已入库 `repowiki/raw/sources/` 并注册 source_registry：`design-order-v2`、`meeting-arch-2026-04-10`、`prd-order-v2`。

**步骤 2 — 骨架提取**（exhaustive）：识别 10 项——5 实体 + 5 概念，每项带行范围引用。

**步骤 3 — 去重**：10 项逐一 `query_wiki` 检索，知识库无已有同主题页面（命中仅为刚导入的 raw 源本身），按 `related ≠ same` 全部判定 **create**，无 merge/drop。

**步骤 4 — 证据校验**：9 项有实质性讨论；`交易中台团队（trade-team）` 仅单次提及，按 exhaustive 规则保留并在页面注明。

**步骤 5 — 撰写 13 个页面**（编译器模式，全部带 `[^src:<name>:<line>]` 引用）：

| 类型 | 页面 |
|---|---|
| source ×3 | `design-order-v2`、`prd-order-v2`、`meeting-arch-2026-04-10` |
| entity ×5 | `order-service`、`trade-team`、`张伟`、`payment-service`、`inventory-service` |
| concept ×5 | `幂等键（idempotency_key）`、`订单超时关单`、`支付回调重试`、`订单热点缓存`、`预占库存` |

**步骤 6 — 索引与验证**：`close_session` 已重建 BM25 索引 + wikilink 图谱；检索验证通过（如「订单超时关单 15分钟 30分钟」命中概念页 top1），图谱边已生效（order-service ↔ 各概念页双向关联）。

**抽取中发现的文档间冲突**（已如实记录在相关页面）：
- 关单时间：PRD 30 分钟 vs 设计文档 15 分钟（900s）——架构评审列为待确认项
- 支付回调重试：PRD ≥5 次指数退避 vs 设计文档 max_retries=3

另注：过程中 codewiki MCP 并发过载曾导致批量调用超时，降至 ≤3 路并发后恢复稳定。
user: entity里面的metadata.category是如何取值的
assistant: 我来查一下代码中 entity 页面 `metadata.category` 的处理逻辑：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\src\frontmatter.py]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\doc_writer.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\doc_writer.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\doc_writer.py]
assistant: 再确认一下 `category` 是否有枚举校验：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki]
assistant: 查完了代码，结论如下：

## `metadata.category` 的取值机制

**没有硬编码枚举校验，是自由字段**，取值来源分三层：

### 1. 模板建议值（来自 `entity_page` prompt）

`codewiki/mcp/tools/prompt_server.py:1027` 的 entity 页模板建议：

```yaml
category: <class|interface|enum|data_model|service>
```

即 5 个建议值：`class`、`interface`、`enum`、`data_model`、`service`。但这只是**模板指引**，代码不校验。

### 2. 实际写入路径（`frontmatter_extra` 透传）

`write_doc_file` 的 `frontmatter_extra` 参数里传什么就写什么：

```1404:1418:codewiki/mcp/tools/doc_writer.py
    # Merge frontmatter_extra: OKF v0.2 standard keys stay at the top level;
    # everything else is producer-private (components, related_modules,
    # category, severity, ...) and folds under `metadata:` so a later full
    # regeneration cannot resurrect it at the top level.
    _metadata_lines: list[str] = []
    if frontmatter_extra:
        for key, value in frontmatter_extra.items():
            ...
            if is_okf_standard_key(key):
                fm_lines.append(f"{key}: {json.dumps(value, ensure_ascii=False)}")
            else:
                _metadata_lines.append(f"  {key}: {json.dumps(value, ensure_ascii=False)}")
```

`category` 在 `PRIVATE_FRONTMATTER_KEYS` 中（`codewiki/src/frontmatter.py:53`），不属于 OKF v0.2 标准键，所以被折叠到 `metadata:` 下——这就是你在 entity 页面看到 `metadata.category` 而不是顶层 `category` 的原因。

### 3. 本次抽取页面的实际取值

我刚才写的 5 个 entity 页用了：`service`（order-service / payment-service / inventory-service，符合模板建议）、`org`（trade-team）、`person`（张伟）——后两个超出模板建议范围但被接受，因为无校验。

**总结**：`category` 是约定俗成的自由字段，模板建议 `class|interface|enum|data_model|service`，但调用方可以传任意字符串，写入时统一折叠到 `metadata.category`。
user: 有必要跟knowledge-wiki一样约定entity类型枚举吗？
