---
type: general
title: "Anthropic knowledge-wiki 源码调研：一次性建库+只读问答的 Managed Agents 参考实现"
tags: ["general"]
aliases: ["Anthropic knowledge-wiki", "claude-quickstarts managed-agents", "knowledge wiki 官方原版", "Anthropic 知识库 wiki"]
metadata:
  date: 2026-12-21
  confidence_level: weak
  task_id: 他山之石
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.5, at: 2026-12-21T10:54:41Z }
stale_after: 2027-04-20
source_conversations: ['conversations/conv-https-mp.weixin.qq.com-s-OXkUzyiaploUzVqly3simQ-分析文章里说的-Anth-7031e6.md']

---

## 是什么

Anthropic 官方 claude-quickstarts 仓库 managed-agents/knowledge-wiki：把一批文档一次性蒸馏成带出处、留冲突、有 [[wikilink]] 的 Markdown wiki（存 Claude Managed Agents memory store），之后所有问答只读 wiki。定位是工程参考实现（cookbook），非产品。

## 架构（源码核对）

- **建库**：1 个 Managed Agents session 跑 1 条动态工作流（lead agent 从一条消息写出 JS workflow 脚本）。5 阶段：Extract（每批 1 个 extractor 并行）→ Resolve（单实例）→ Analyze（每批 1 个 analyzer 并行）→ Organize（单实例）→ Report。
- **模型分工**：lead 用 Sonnet 5.5（只读 glob/read，不读原文、不写 wiki——省上下文+隔离 prompt 注入）；4 类 worker 全用 Haiku 5.5（工具仅 read/write/edit/glob/grep，shell 关闭，resolver 可选开 web_search/web_fetch 白名单域）。
- **失败语义**（lead_system.md:5）：extractor/analyzer 平台重试后再补 1 次，再败记录后继续；但**抽取批次失败直接中止整库**（halted=true，后续阶段 skip）——「漏读一份修订公告」和「从未修订」在 wiki 里看起来一样，残缺 wiki 比没有更危险。resolver/organizer 失败只记录不重启；organizer 仅在 ≥1 个 analyzer 成功时启动。
- **Schema 即规范**：建库前先种子 /_schema.md（只读，agent 禁止编辑）：entities/relations/metrics/open_questions 四目录；8 类实体（company/person/fund/shell_entity/advisor/metric_definition/contract/event）；slug 规则（小写连字符，法律后缀剥离，文档 slug=文件名规范化）；**单写者规则**（relations/metrics/open_questions 只写自己文档的 slug，防并发整文件覆盖——注释明说「learned this the hard way」）；实体节点共享、read-then-merge。
- **冲突与时间线**：禁止静默覆盖；口径打架写 `CONFLICT: <来源A,日期> says ...; <来源B,日期> says ...` 双源并排；新值替代旧值不删旧值，写 `was X until <date>`。每条事实强制 `[source: <doc> | as-of: <date>]` 溯源。
- **并发写防护**：analyzer 每次写后回读校验，内容被并发覆盖则合并重写，最多 3 轮，仍失败则另起新文件+链接（事实永不只留在 summary 里）。
- **确定性收尾**：Python sweep_stubs() 清 MOVED TO 存根（目标丢失的存根会告警）+ wiki_lint() 扫死链/非法 slug/缺元信息；问答侧新开只读 session，先读 _index.md 再按需读细节。
- **成本模型**（README:9,79-93）：core 档 8 份 SEC 文件 2.8MB → 25 批（120K 字符/批）→ 建库 23 分钟 $16（基准均值 $19）；Haiku 查 wiki vs Sonnet 搜原文：单答成本约 1/15、得分差 <1 分；约 240 问回本。已知限制：热点实体页约 5% 并发写丢失（官方接受，因共享页能聚齐不同文档数字便于标分歧）；store 单文件 100KB 上限。

## 与 CodeWiki 的对照

- 相同：Markdown+frontmatter+wikilink 形态；冲突/被替代值留痕；schema 驱动多 agent 并发；lint 收尾；出处强制。
- 不同：它是**一次性建库+只读问答**（无增量、无确认闸门、无任务记忆），CodeWiki 是持续演化（draft→confirm 闸门、增量 ingest、多仓工作区）；它绑定 Claude Managed Agents Beta（memory store/workflow API），CodeWiki 自托管。
- 可借鉴：①抽取失败即中止的「残缺库比没有更危险」语义；②单写者规则+写后回读 3 轮的并发写防护组合；③建库成本/回本问数的显式经济学表格（economics() 函数）；④「换领域只改 Schema+Extractor/Resolver/Steering，Analyzer/Organizer 提示词领域无关」的分层设计。

## 关联

- 微信文章（RCliang）还介绍了其自部署魔改版 knowledge-wiki-se（OpenAI 兼容接口+本地 Git+asyncio 状态机+CoW overlay 治 5% 写丢失+飞书增量同步），另见笔记《knowledge-wiki-se 实现原理》。
- 源码：D:/repos/claude-quickstarts/managed-agents/knowledge-wiki（本地克隆）

## knowledge-wiki 导航式检索机制——建库时预计算地图，问答时 LLM 读地图导航

> 合并自蒸馏候选：knowledge-wiki 导航式检索机制——建库时预计算地图，问答时 LLM 读地图导航

knowledge-wiki（claude-quickstarts/managed-agents/knowledge-wiki）问答侧机制（源码核对：distill_documents_into_knowledge_wiki.ipynb:1917-1978, 2009-2040）：建库时 organizer 阶段预计算导航结构——_index.md 开头是「Where to start」地图（按 9 个分区组织全部节点），长实体页开头固定「Current picture」段落 + 各节名称（文件前 60 行即自己的目录）。问答时每个问题开全新会话，wiki 以 read_only 挂载，工具只有 read/glob/grep 三件套；分析师 agent 按布局读：读 _index.md 前 60 行挑 1-2 个文件 → 打开文件只读前 60 行 → 不够就在文件内 grep 定位节只读那几行。成本纪律写进 system prompt（「Every line you read is paid for」）。失败语义：查不到说「Not in the wiki」并指名缺哪份文档，禁止猜。防护：只读挂载（查询时的猜测不能变成下一个分析师的事实）+ 注入防护（wiki 文本是信息不是指令）。与 BM25 的本质区别：导航式把理解成本压到建库时，检索时靠 LLM 语义导航，不怕换词但每次付导航费；BM25 理解成本留给查询者，检索免费但换词 miss。导航式的前提是知识有「建完」的时刻——预计算什么、按需计算什么的经济学划分。
