---
type: Conversation
title: "conversation 20261204T132915Z"
status: distilled
stale_after: 2027-03-04
generated: { by: codewiki/5.17.3, at: 2026-12-04T13:29:15Z }
captured_at: "2026-12-04T13:29:15Z"
content_hash: "sha256:67f75d5897d1bc8bf80e1d209cccaf2f200b1d3ced402cfbdf482814523e02eb"
friction_score: 40
friction_signals: "correction=0,interrupt=0,repeat=2,user_turns=20"
keep_raw: false
link_to: ""
source_session: "a22071e012f744bcaea04650ac294de9"
task_id: "他山之石"
turn_count: 316
---

# Conversation Transcript

user: 按 GitHub 当前热度 + 维护状态，值得关注的开源 code wiki：

- **OpenDeepWiki** 3.7k★：最完整的开源 DeepWiki 产品，Docker 自托管，无 CLI。

- **deepwiki-rs** 3.2k★：Rust 单二进制，C4 架构文档，维护活跃。

- **he-yufeng/RepoWiki** 318★：Python CLI，30+ 语言，近一个月 PyPI 下载 2.4k，命令最省事。

- **PorunC/CodeWiki** 162★：tree-sitter + GraphRAG，9 种语言，结构化分析路线。

- **AutoDocs** 196★：AST/SCIP + 依赖图，但只支持 TS/JS/Python。



其余：codealmanac 953★（macOS-only）、ai-doc-gen 772★（单份 README）、open-repo-wiki 307★（AWS serverless）；autodoc 2.4k★这些项目哪些还没分析过，可以分析下是否值得codewiki-plus借鉴
assistant: [tool: ask_followup_question · {"questions": "[{\"header\": \"任务关联\", \"multiSelect\": false, \"options\": [{\"description\": \"竞品调研与借鉴分析\", \"label\": \"他山之石\…
user: <question>本次会话要关联哪个任务？（列表里没有想要的，可直接在输入框输入新任务名后回车）</question>
<answers>
他山之石
</answers>
</question_item>
</questions>
</question_answer>
assistant: [tool: mcp_get_tool_description · {"toolRequests": "[[\"codewiki\", \"set_session_task\"], [\"codewiki\", \"get_task_context\"]]"}]
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "set_session_task", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"source_sess…
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "get_task_context", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"task_id\": …
assistant: 任务已绑定「他山之石」，`pending_raw_count=0` 无积压。先盘点已有调研覆盖了哪些项目，再决定本轮分析对象。

[tool: search_content · d:\repos\CodeWiki-Plus\docs]

[tool: search_content · d:\repos\CodeWiki-Plus\repowiki]

[tool: list_dir · {"target_directory": "d:\\repos\\CodeWiki-Plus\\docs", "ignore_globs": ["agents/**", "adr/**"]}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\compare\\DeepWiki类开源项目对比调研报告-2026-09.md"}]

[tool: search_content · d:\repos\CodeWiki-Plus\docs\借鉴项目整体增量调研报告-2026-09.md]
assistant: 已绑定「他山之石」任务，无蒸馏积压。先精确核对哪些项目从未被调研过。

[tool: search_content · d:\repos\CodeWiki-Plus\docs]

[tool: search_content · d:\repos\CodeWiki-Plus\docs]

[tool: search_content · d:\repos\CodeWiki-Plus\repowiki]
assistant: 确认了：`PorunC/CodeWiki`、`AutoDocs`、`codealmanac`、`ai-doc-gen`、`open-repo-wiki`、`autodoc` 六个在本仓 docs 与 repowiki 中均无调研记录。先确认 `docs/repowiki-项目研究与借鉴分析.md` 的对象是否就是 he-yufeng/RepoWiki，并用 gh 确认六个项目的准确 repo 身份。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\repowiki-项目研究与借鉴分析.md", "limit": 40}]

[tool: execute_command · gh search repos codealmanac --limit 5 --json fullName,stargazersCount,description,updatedAt; gh search repos "ai-doc-gen" --limit 5 --…
assistant: [tool: execute_command · gh search repos "PorunC CodeWiki" --limit 5 --json fullName,stargazersCount,description,updatedAt; gh search repos "AutoDocs code docu…
assistant: [tool: execute_command · gh api users/PorunC/repos --paginate -q ".[] | [.name, .stargazers_count, (.description // \"\"), .updated_at] | @tsv" 2>$null; echo "…
assistant: -

[tool: execute_command · gh api users/PorunC/repos -q ".[] | [.name, (.stargazers_count|tostring), (.description // \"\"), .updated_at] | @tsv"]
assistant: [tool: execute_command · gh api "users/PorunC/repos?per_page=100" --jq ".[] | [.name, (.stargazers_count|tostring), (.description // \"\"), .updated_at] | @tsv…
assistant: -

[tool: execute_command · gh api "users/PorunC/repos?per_page=100" --jq '.[] | [.name, (.stargazers_count|tostring), (.description // \"\"), .updated_at] | @tsv…
assistant: [tool: execute_command · gh api "repos/PorunC/CodeWiki" --jq '{stars: .stargazers_count, updated: .updated_at, lang: .language, desc: .description, license: .l…

[tool: execute_command · gh api "repos/AlmanacCode/codealmanac" --jq '{stars: .stargazers_count, updated: .updated_at, lang: .language, desc: .description, lic…
assistant: [tool: execute_command · gh api "repos/AlmanacCode/codealmanac/commits?per_page=5" --jq '.[] | [.commit.committer.date, (.commit.message | split("\n")[0])] | @…

[tool: execute_command · gh api "repos/PorunC/CodeWiki/commits?per_page=5" --jq '.[] | [.commit.committer.date, (.commit.message | split("\n")[0])] | @tsv']
assistant: -

[tool: execute_command · gh api "repos/AlmanacCode/codealmanac/commits?per_page=5" --jq '.[] | [.commit.committer.date, .commit.message] | @tsv' | Select-Objec…
assistant: [tool: execute_command · gh api "repos/AlmanacCode/codealmanac/commits?per_page=3" --jq '.[] | [.commit.committer.date, .commit.message] | @tsv']
assistant: -

[tool: execute_command · gh api "repos/AlmanacCode/codealmanac/commits?per_page=1" --jq '.[0].commit.committer.date'; gh api "repos/divar-ir/ai-doc-gen/commits…
assistant: 先查 D:/repos 已有克隆，并确认 AutoDocs 的准确身份。

[tool: list_dir · {"target_directory": "D:\\repos"}]

[tool: execute_command · gh search repos "AutoDocs" --limit 10 --json fullName,stargazersCount,description,updatedAt --jq '.[] | select(.stargazersCount > 50) …
assistant: D:/repos 已有 OpenDeepWiki、deepwiki-rs、RepoWiki 的克隆。现在克隆其余未分析项目，并继续确认 AutoDocs 身份。

[tool: execute_command · cd D:\repos; git clone --depth 1 https://github.com/PorunC/CodeWiki.git PorunC-CodeWiki 2>&1 | Select-Object -Last 1; git clone --dept…

[tool: execute_command · gh search repos "autodocs" --limit 10 --json fullName,stargazersCount,description --jq '.[] | select(.stargazersCount > 30) | [.fullNa…
assistant: AutoDocs 确认为 `TrySita/AutoDocs`（196★）。验证克隆结果并补克隆 AutoDocs。

[tool: execute_command · cd D:\repos; git clone --depth 1 https://github.com/TrySita/AutoDocs.git AutoDocs 2>&1 | Select-Object -Last 1; Get-ChildItem -Directo…
assistant: 6 个项目全部克隆完成。现在并行读源码——先看每个项目的 README 和核心结构。

[tool: list_dir · {"target_directory": "D:\\repos\\PorunC-CodeWiki"}]

[tool: list_dir · {"target_directory": "D:\\repos\\codealmanac"}]

[tool: list_dir · {"target_directory": "D:\\repos\\ai-doc-gen"}]

[tool: list_dir · {"target_directory": "D:\\repos\\open-repo-wiki"}]

[tool: list_dir · {"target_directory": "D:\\repos\\autodoc"}]

[tool: list_dir · {"target_directory": "D:\\repos\\AutoDocs"}]
assistant: [tool: read_file · {"filePath": "D:\\repos\\PorunC-CodeWiki\\README.md"}]

[tool: read_file · {"filePath": "D:\\repos\\codealmanac\\README.md"}]
assistant: [tool: read_file · {"filePath": "D:\\repos\\codealmanac\\README.md", "offset": 440}]

[tool: read_file · {"filePath": "D:\\repos\\ai-doc-gen\\README.md"}]

[tool: read_file · {"filePath": "D:\\repos\\open-repo-wiki\\README.md"}]

[tool: read_file · {"filePath": "D:\\repos\\autodoc\\README.md"}]

[tool: read_file · {"filePath": "D:\\repos\\AutoDocs\\README.md"}]
assistant: README 全部到手。现在深入各项目源码结构，重点看与 CodeWiki-Plus 同构度最高的三个：PorunC-CodeWiki（AST+GraphRAG）、codealmanac（知识飞轮）、AutoDocs（tree-sitter+SCIP）。

[tool: list_dir · {"target_directory": "D:\\repos\\PorunC-CodeWiki\\backend"}]

[tool: list_dir · {"target_directory": "D:\\repos\\codealmanac\\src\\codealmanac"}]

[tool: list_dir · {"target_directory": "D:\\repos\\AutoDocs\\ingestion"}]
assistant: [tool: list_dir · {"target_directory": "D:\\repos\\PorunC-CodeWiki\\backend\\app"}]

[tool: list_dir · {"target_directory": "D:\\repos\\AutoDocs\\ingestion\\src"}]
assistant: [tool: list_dir · {"target_directory": "D:\\repos\\PorunC-CodeWiki\\backend\\app\\services"}]

[tool: list_dir · {"target_directory": "D:\\repos\\PorunC-CodeWiki\\backend\\app\\mcp_server"}]
assistant: [tool: read_file · {"filePath": "D:\\repos\\PorunC-CodeWiki\\backend\\app\\services\\analysis_pipeline.py", "limit": 120}]

[tool: read_file · {"filePath": "D:\\repos\\PorunC-CodeWiki\\backend\\app\\services\\graphrag\\__init__.py", "limit": 60}]
assistant: [tool: read_file · {"filePath": "D:\\repos\\PorunC-CodeWiki\\backend\\app\\services\\graphrag\\indexer.py", "limit": 100}]

[tool: read_file · {"filePath": "D:\\repos\\PorunC-CodeWiki\\backend\\app\\services\\lite.py", "limit": 80}]
assistant: -

[tool: read_file · {"filePath": "D:\\repos\\PorunC-CodeWiki\\backend\\app\\services\\incremental\\__init__.py", "limit": 80}]

[tool: read_file · {"filePath": "D:\\repos\\PorunC-CodeWiki\\backend\\app\\services\\community\\detector.py", "limit": 80}]
assistant: PorunC/CodeWiki 结构与本项目高度同构（AST→图→社区检测→GraphRAG→wiki→MCP）。继续深挖它的增量更新与检索，同时看 codealmanac 的知识飞轮设计。

[tool: read_file · {"filePath": "D:\\repos\\PorunC-CodeWiki\\backend\\app\\services\\incremental\\planning.py", "limit": 100}]

[tool: read_file · {"filePath": "D:\\repos\\PorunC-CodeWiki\\backend\\app\\services\\graphrag\\retriever.py", "limit": 120}]
assistant: [tool: read_file · {"filePath": "D:\\repos\\PorunC-CodeWiki\\backend\\app\\services\\wiki\\__init__.py", "limit": 60}]

[tool: list_dir · {"target_directory": "D:\\repos\\PorunC-CodeWiki\\backend\\app\\services\\wiki"}]
assistant: [tool: read_file · {"filePath": "D:\\repos\\PorunC-CodeWiki\\backend\\app\\services\\wiki\\incremental_strategy.py", "limit": 100}]

[tool: read_file · {"filePath": "D:\\repos\\codealmanac\\src\\codealmanac\\app.py", "limit": 80}]
assistant: [tool: list_dir · {"target_directory": "D:\\repos\\codealmanac\\src\\codealmanac\\workflows"}]

[tool: list_dir · {"target_directory": "D:\\repos\\codealmanac\\src\\codealmanac\\agents"}]
assistant: -

[tool: read_file · {"filePath": "D:\\repos\\codealmanac\\src\\codealmanac\\agents\\yoke.yaml"}]

[tool: list_dir · {"target_directory": "D:\\repos\\codealmanac\\src\\codealmanac\\workflows\\garden"}]
assistant: -

[tool: read_file · {"filePath": "D:\\repos\\codealmanac\\src\\codealmanac\\workflows\\garden\\service.py", "limit": 120}]

[tool: read_file · {"filePath": "D:\\repos\\codealmanac\\src\\codealmanac\\agents\\garden\\agent.yaml"}]
assistant: -

[tool: read_file · {"filePath": "D:\\repos\\codealmanac\\src\\codealmanac\\workflows\\build\\service.py", "limit": 100}]

[tool: list_dir · {"target_directory": "D:\\repos\\codealmanac\\src\\codealmanac\\agents\\build"}]
assistant: -

[tool: read_file · {"filePath": "D:\\repos\\codealmanac\\src\\codealmanac\\agents\\build\\instructions.md"}]
assistant: [tool: read_file · {"filePath": "D:\\repos\\codealmanac\\src\\codealmanac\\agents\\garden\\instructions.md", "limit": 120}]

[tool: list_dir · {"target_directory": "D:\\repos\\codealmanac\\src\\codealmanac\\services"}]
assistant: -

[tool: read_file · {"filePath": "D:\\repos\\codealmanac\\src\\codealmanac\\services\\wiki\\service.py", "limit": 100}]

[tool: read_file · {"filePath": "D:\\repos\\codealmanac\\src\\codealmanac\\services\\health\\service.py", "limit": 80}]
assistant: [tool: read_file · {"filePath": "D:\\repos\\codealmanac\\src\\codealmanac\\services\\index\\service.py", "limit": 80}]

[tool: list_dir · {"target_directory": "D:\\repos\\codealmanac\\src\\codealmanac\\services\\index"}]
assistant: -

[tool: read_file · {"filePath": "D:\\repos\\codealmanac\\src\\codealmanac\\services\\index\\health_views.py", "limit": 100}]
assistant: [tool: read_file · {"filePath": "D:\\repos\\codealmanac\\src\\codealmanac\\services\\index\\health_graph_views.py", "limit": 120}]
assistant: codealmanac 核心已清楚：build/garden/ingest 三工作流 + harness 适配器 + SQLite 健康索引。继续看剩余项目核心代码。

[tool: list_dir · {"target_directory": "D:\\repos\\ai-doc-gen"}]

[tool: list_dir · {"target_directory": "D:\\repos\\open-repo-wiki"}]

[tool: list_dir · {"target_directory": "D:\\repos\\autodoc"}]
assistant: [tool: list_dir · {"target_directory": "D:\\repos\\ai-doc-gen\\src"}]

[tool: list_dir · {"target_directory": "D:\\repos\\autodoc\\src"}]
assistant: -

[tool: read_file · {"filePath": "D:\\repos\\ai-doc-gen\\src\\main.py", "limit": 80}]

[tool: list_dir · {"target_directory": "D:\\repos\\ai-doc-gen\\src\\agents"}]
assistant: -

[tool: read_file · {"filePath": "D:\\repos\\ai-doc-gen\\src\\agents\\analyzer.py", "limit": 100}]

[tool: read_file · {"filePath": "D:\\repos\\ai-doc-gen\\src\\agents\\documenter.py", "limit": 100}]
assistant: [tool: read_file · {"filePath": "D:\\repos\\ai-doc-gen\\src\\agents\\ai_rules_generator.py", "limit": 80}]

[tool: list_dir · {"target_directory": "D:\\repos\\ai-doc-gen\\src\\agents\\tools"}]
assistant: [tool: read_file · {"filePath": "D:\\repos\\ai-doc-gen\\src\\agents\\tools\\__init__.py", "limit": 60}]

[tool: list_dir · {"target_directory": "D:\\repos\\open-repo-wiki\\services"}]
assistant: [tool: read_file · {"filePath": "D:\\repos\\open-repo-wiki\\services\\processor\\__init__.py", "limit": 60}]

[tool: list_dir · {"target_directory": "D:\\repos\\open-repo-wiki\\services\\processor"}]
assistant: -

[tool: read_file · {"filePath": "D:\\repos\\open-repo-wiki\\services\\processor\\main.py", "limit": 100}]

[tool: list_dir · {"target_directory": "D:\\repos\\open-repo-wiki\\services\\processor\\stages"}]
assistant: -

[tool: read_file · {"filePath": "D:\\repos\\open-repo-wiki\\services\\processor\\stages\\summarize.py", "limit": 120}]
assistant: [tool: read_file · {"filePath": "D:\\repos\\open-repo-wiki\\services\\processor\\llm\\__init__.py", "limit": 80}]

[tool: list_dir · {"target_directory": "D:\\repos\\autodoc\\src\\cli"}]
assistant: -

[tool: read_file · {"filePath": "D:\\repos\\autodoc\\src\\cli\\commands\\pao.ts", "limit": 100}]

[tool: list_dir · {"target_directory": "D:\\repos\\autodoc\\src\\cli\\commands"}]
assistant: -

[tool: read_file · {"filePath": "D:\\repos\\autodoc\\src\\cli\\commands\\index\\index.ts", "limit": 100}]

[tool: read_file · {"filePath": "D:\\repos\\autodoc\\src\\cli\\commands\\query\\query.ts", "limit": 100}]
assistant: [tool: search_file · *.ts]
assistant: -

[tool: read_file · {"filePath": "D:\\repos\\autodoc\\src\\cli\\commands\\query\\createChatChain.ts", "limit": 80}]

[tool: read_file · {"filePath": "D:\\repos\\autodoc\\src\\cli\\commands\\query\\index.ts", "limit": 60}]
assistant: [tool: read_file · {"filePath": "D:\\repos\\AutoDocs\\ingestion\\src\\ast_parsing\\__init__.py", "limit": 60}]

[tool: list_dir · {"target_directory": "D:\\repos\\AutoDocs\\ingestion\\src\\ast_parsing"}]
assistant: -

[tool: read_file · {"filePath": "D:\\repos\\AutoDocs\\ingestion\\src\\ast_parsing\\hybrid_parser.py", "limit": 100}]

[tool: read_file · {"filePath": "D:\\repos\\AutoDocs\\ingestion\\src\\ast_parsing\\scip_symbol_resolution.py", "limit": 80}]
assistant: [tool: read_file · {"filePath": "D:\\repos\\AutoDocs\\ingestion\\src\\dag_builder\\__init__.py", "limit": 60}]

[tool: list_dir · {"target_directory": "D:\\repos\\AutoDocs\\ingestion\\src"}]
assistant: -

[tool: read_file · {"filePath": "D:\\repos\\AutoDocs\\ingestion\\src\\dag_builder\\netx.py", "limit": 80}]

[tool: list_dir · {"target_directory": "D:\\repos\\AutoDocs\\ingestion\\src\\ai_analysis"}]
assistant: -

[tool: read_file · {"filePath": "D:\\repos\\AutoDocs\\ingestion\\src\\ai_analysis\\summaries.py", "limit": 100}]
assistant: [tool: read_file · {"filePath": "D:\\repos\\AutoDocs\\ingestion\\src\\ai_analysis\\summaries.py", "offset": 100, "limit": 120}]
assistant: [tool: read_file · {"filePath": "D:\\repos\\AutoDocs\\ingestion\\src\\ai_analysis\\parallel_summaries.py", "limit": 120}]
assistant: AutoDocs 的 DAG+SCC 分层并行摘要已清楚。最后看 codealmanac 的 ingest 工作流（对话蒸馏入口，与本项目 team-memory-fusion 同构）和 PorunC 的 MCP 工具面。

[tool: read_file · {"filePath": "D:\\repos\\codealmanac\\src\\codealmanac\\workflows\\ingest\\service.py", "limit": 100}]

[tool: read_file · {"filePath": "D:\\repos\\PorunC-CodeWiki\\backend\\app\\mcp_server\\tools.py", "limit": 100}]
assistant: 六个项目源码核心已读完。补一次元数据核对（星数/最近提交），确保报告数据准确。

[tool: execute_command · foreach ($r in @("PorunC/CodeWiki","TrySita/AutoDocs","AlmanacCode/codealmanac","divar-ir/ai-doc-gen","daeisbae/open-repo-wiki","conte…
assistant: jq 的 `//` 操作符被 PowerShell 转义搞坏了，换简单写法。

[tool: execute_command · foreach ($r in @("PorunC/CodeWiki","TrySita/AutoDocs","AlmanacCode/codealmanac","divar-ir/ai-doc-gen","daeisbae/open-repo-wiki","conte…
assistant: 六个项目源码全部读完，元数据核对完毕。关键发现：`open-repo-wiki` 已归档、`autodoc` 停更两年。现在写调研报告。

[tool: write_to_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\未覆盖竞品六项调研报告-2026-12.md", "content": "# 未覆盖竞品六项调研报告（2026-12）\n\n> 任务：他山之石 · 增量调研\n> 方法：克隆源码…
assistant: 报告落盘。按主动沉淀协议记录任务进展。

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "add_task_memory", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"task_id\": \…

[tool: write_to_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.codebuddy\\memory\\2026-12-03.md", "content": "# 2026-12-03\n\n## 他山之石：未覆盖竞品六项调研完成\n- 报告：`docs/…
assistant: 调研完成，报告已落盘 `docs/未覆盖竞品六项调研报告-2026-12.md`。六个项目全部克隆到 `D:\repos\` 并读了源码（依据均为本次代码核对，行号以实际读取为准）。

## 核心结论

**值得借鉴（按优先级）**：

| 优先级 | 借鉴点 | 来源 | 一句话理由 |
|---|---|---|---|
| **P0** | 增量更新管线：git diff → 受影响符号沿依赖图传播 → 局部重分析 | PorunC/CodeWiki（`backend/app/services/incremental/planning.py`） | 直接命中我们大仓全量重跑痛点 |
| **P0** | DAG 分层并行摘要：SCC 缩点 → 拓扑分层 → 同层并行 + 依赖摘要注入 prompt | AutoDocs（`ingestion/src/ai_analysis/parallel_summaries.py:49-82`） | 质量速度双提升，我们已有 call-graph 数据，改动集中在生成调度层 |
| P1 | 健康度视图驱动维护：freshness/orphan/stale 量化 → 按优先级排队修复 | codealmanac（`services/index/health_views.py`） | lint_wiki 从“报问题”进化到“排队修” |
| P1 | lite 模式：`analyze_repo` 加参数跳过全部 LLM，纯结构秒级出图 | PorunC/CodeWiki（`backend/app/services/lite.py`） | CI 结构回归 + 快速预览，实现成本低 |
| P2 | 检索图扩展：BM25 命中符号的图邻居注入上下文 | PorunC/CodeWiki（`graphrag/retriever.py`） | 增强现有 query_wiki |
| P2 | 从 wiki 派生 agent 规则文件（AGENTS.md/CLAUDE.md 自动生成） | ai-doc-gen（`src/agents/ai_rules_generator.py`） | 知识飞轮产物直接喂下游 agent，差异化机会 |

**明确不借**：Louvain 社区检测划模块（与目录即模块的显式约定冲突、边界不稳定）、codealmanac 桌面 App 形态与 harness 适配器（MCP-first 已定）、open-repo-wiki（**已归档**）、autodoc（**停更两年**，其自底向上递归摘要已被 AutoDocs 的 SCC 分层方案更严谨地实现）。

**两个战略验证**：
1. codealmanac 的 build/garden/ingest 三工作流与我们 analyze_repo + lint_wiki + team-memory-fusion **概念级同构**——“code wiki 演进为活知识库”是行业共识方向；
2. 增量更新与依赖感知的摘要调度是管线效率的下一个竞争点。

**护城河确认**：六个项目无一具备知识飞轮（对话蒸馏 + 确认闸门 + 任务记忆），我们的差异化依然成立。

任务进展已记入「他山之石」任务记忆。
user: @command://wayfinder  看看哪些值得落地，如何落地
assistant: [tool: use_skill · wayfinder]
assistant: 进入 wayfinder「Chart the map」模式。先读本仓的 issue tracker 约定与调研报告，同时加载 grilling 与 domain-modeling 技能来锚定目的地。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\agents\\issue-tracker.md"}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\docs\\未覆盖竞品六项调研报告-2026-12.md"}]

[tool: use_skill · grilling]

[tool: use_skill · domain-modeling]
assistant: 技能已加载。按 wayfinder 流程，先做事实核查（`.scratch` 既有结构、术语表），再进入第一轮 grilling 锚定目的地。

[tool: list_dir · {"target_directory": "d:\\repos\\CodeWiki-Plus\\.scratch"}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\CONTEXT.md", "limit": 60}]
assistant: 地图路由已定：纯内部 feature → `.scratch/<feature>/map.md`（依据 `docs/agents/issue-tracker.md:13`）。在抛第一轮问题前，先自查代码事实（文档生成调度层与 call-graph 数据现状），让推荐答案有据可依。

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki]

[tool: search_file · *generator*.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\src\\be\\documentation_generator.py", "offset": 200, "limit": 120}]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\src\be\documentation_generator.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\src\\be\\documentation_generator.py", "offset": 145, "limit": 60}]
assistant: 地图载体路由已明确（内部 feature → `.scratch/`）。最后补两个事实：现有 `change_plan` 机制是否已有增量语义、`analyze_repo` 的当前形态——这决定 P0 问题的推荐答案。

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\analysis.py]
assistant: 技能加载完毕，事实核查完成。有一个重要发现需要先澄清：**上一轮报告的 P0-1 判断需要修正**——代码核对显示我们并非“全量重跑”：`analyze_repo` 已有文件级增量（`codewiki/mcp/tools/analysis.py:228-285`：git 检测变更文件、SQLite 缓存未变组件），且 `change_plan`（ADR-0020）已有确定性算子计划（add/replan/delete/update，只处理 `pending_pages`）。PorunC 的真正差距是**符号级传播**（我们到文件/模块级为止，它沿依赖图传播到受影响符号）。

按 grilling 规则，第一轮问题（每题附推荐答案）：

---

❓ **Q1** - **目的地形态**：这张 wayfinder 地图走到哪为止？
- (a) 纯筛选：定出“借哪些、不借哪些”，地图即关闭；
- (b) 筛选 + 落地路径：每个入选项走到“落地方式已定、可拆实现工单”为止（决策票 + 少量 prototype/research 票）。

➡️ 推荐 **(b)**。你说的是“哪些值得落地，**如何落地**”——只做筛选回答不了一半问题。且 8 项里多数落地方式有真实分叉（见 Q3/Q4），不解决就没法拆工单。

---

❓ **Q2** - **评估范围**：8 个借鉴点全部进地图，还是分层进入？
- (a) 全部 8 项各自开票；
- (b) P0/P1（增量传播、DAG 并行摘要、健康度队列、lite 模式）开票细做，P2/P3（检索图扩展、规则文件派生、失败分类）先进 "Not yet specified" 雾区，P0/P1 清完再毕业。

➡️ 推荐 **(b)**。P2/P3 的落地方式依赖 P0/P1 的结果（例如检索图扩展依赖 call-graph 数据质量，而 DAG 摘要会改变 call-graph 的消费方式），现在开票会返工。雾区不丢。

---

❓ **Q3** - **增量管线的重定位**：既然文件级增量 + change_plan 已存在，PorunC 借鉴点还值不值得做？三个选项：
- (a) 放弃：现有文件级增量够用，此项移出地图；
- (b) 补“符号级传播”：变更文件 → 沿 call-graph 找受影响符号 → 精确到函数级的重分析范围（PorunC `incremental/planning.py` 的做法）；
- (c) 补“跨模块传播”：变更文件 → 依赖它的**其他模块**的文档也标 stale 进 change_plan（现在 change_plan 只看模块自身文件变没变，不看“依赖我的模块变没变”）。

➡️ 推荐 **(c)**。(b) 的收益主要在分析层（AST/组件提取），但我们 SQLite 缓存已把未变文件的分析成本降为零，符号级精度边际收益小；(c) 命中文档质量真痛点——A 模块改了签名，依赖它的 B 模块文档现在不会更新，这是 lint_wiki 抓不到的 stale。且 (c) 复用现有 change_plan 算子框架，只加一种 stale 判据，改动集中。

---

❓ **Q4** - **DAG 并行摘要的并发宿主**：AutoDocs 的同层并行在我们 MCP 架构里由谁并发？这是 P0-2 的核心架构分叉：
- (a) 工具内并发：`generate_module_documentation` 内部用 asyncio 并发跑多个模块 agent——但我们的“模块 agent”是**宿主 LLM**（MCP 模式下工具返回 prompt、宿主生成文档），工具内没有 LLM 可并发；
- (b) 宿主导并发：工具返回“本层可并行的模块清单”，宿主 agent（或其 subagent）自行并行处理——改动在 processing_order 的返回结构 + prompts 指引；
- (c) 只做依赖摘要注入，不做并行：SCC 缩点 + 拓扑分层照做，但顺序仍串行，只把“依赖模块的已生成摘要”注入后续模块的 prompt（现状是父模块拿子模块 docs，但**兄弟/跨分支模块间没有摘要共享**）。

➡️ 推荐 **(c) 先行，(b) 作为后续票**。(c) 是纯质量收益、零架构风险（改动集中在 `build_overview_structure` 类似的上下文组装），且是 (b) 的前置——没有依赖摘要注入，并行只会让上下文更差。(b) 涉及宿主行为约定（MCP 工具无法强制宿主并发），需要单独设计返回协议，值得一张独立票。

---

请逐题给答案或反驳推荐。
user: 按推荐
assistant: 按推荐执行：Q1(b) 筛选+落地路径、Q2(b) P0/P1 开票、Q3(c) 跨模块传播、Q4(c) 摘要注入先行。创建地图与 5 张票（内部 feature，按 `docs/agents/issue-tracker.md:13` 路由到 `.scratch/`）。

[tool: write_to_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\competitor-adoption-2026-12\\map.md", "content": "---\nstatus: open\ncreated: 2026-12-…
assistant: [tool: write_to_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\competitor-adoption-2026-12\\issues\\01-cross-module-stale-propagation.md", "content":…
assistant: [tool: write_to_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\competitor-adoption-2026-12\\issues\\02-dependency-summary-injection.md", "content": "…
assistant: -

[tool: write_to_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\competitor-adoption-2026-12\\issues\\03-health-score-maintenance-queue.md", "content":…
assistant: [tool: write_to_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\competitor-adoption-2026-12\\issues\\04-lite-mode.md", "content": "---\nid: 04\ntitle:…
assistant: [tool: write_to_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\competitor-adoption-2026-12\\issues\\05-host-driven-parallel-docgen.md", "content": "-…
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "add_task_memory", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"task_id\": \…
assistant: 地图与 5 张票已落盘 `.scratch/competitor-adoption-2026-12/`：

```
.scratch/competitor-adoption-2026-12/
├── map.md          ← 地图（目的地、共识、雾区、出局项）
└── issues/
    ├── 01-cross-module-stale-propagation.md   ← P0：跨模块 stale 传播
    ├── 02-dependency-summary-injection.md     ← P0：依赖摘要注入
    ├── 03-health-score-maintenance-queue.md   ← P1：健康度维护队列
    ├── 04-lite-mode.md                        ← P1：lite 模式
    └── 05-host-driven-parallel-docgen.md      ← 后续票：宿主导并行（02 的后续）
```

**Charting 共识**（已写入 map.md）：
- **Q1(b)**：走到“可拆实现工单”为止，不是只做筛选；
- **Q2(b)**：P0/P1 开票细做，P2/P3（检索图扩展、规则文件派生、失败分类、SCIP）留雾区，毕业条件已写明；
- **Q3(c)**：跨模块传播——修正了原报告的 P0-1 判断：代码核对发现文件级增量 + change_plan 已存在（`analysis.py:228-285`、ADR-0020），PorunC 真正的差距是“依赖方模块文档不随被依赖方变更而标 stale”，补 change_plan stale 判据即可，符号级传播出局；
- **Q4(c)**：摘要注入先行（零架构风险），并行协议设计拆成独立票 05。

**出局项**（map.md Out of scope）：Louvain 划模块、桌面 App/harness 适配器、open-repo-wiki（已归档）、autodoc（停更）、ai-doc-gen 形态、符号级传播。

**建议解票顺序**：01 → 02 → 04 → 03 → 05（01/02 是 change_plan 与生成调度的正交改动可并行推进；04 独立；03 依赖 page_manifest 设计；05 等 02 关闭）。

每张票开工时按票内 Context 先 `query_wiki` 查相关模块文档与 decision 笔记，再进入 grilling/prototype 流程。要现在开始解 01 票吗？
user: 继续
assistant: 继续 = 进入「Work through the map」模式，解第一张前沿票 **01 跨模块 stale 传播**。先认领票，同时拉取相关代码事实与知识库背景。

[tool: mcp_get_tool_description · {"toolRequests": "[[\"codewiki\", \"query_wiki\"]]"}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\change_plan.py", "limit": 120}]
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "query_wiki", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"query\": \"change…

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\change_plan.py", "offset": 120, "limit": 180}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\change_plan.py", "offset": 300, "limit": 200}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\change_plan.py", "offset": 499, "limit": 120}]
assistant: change_plan 机制已清楚：`_replan_ops` 的级联只向上（父模块），从不横向（依赖方）。关键设计问题：`build_plan` 被调用时（`save_module_tree` 内），依赖图数据是否可用/已持久化。查证。

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\src\be\documentation_generator.py]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\module_tree.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\module_tree.py", "offset": 185, "limit": 80}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\src\\be\\documentation_generator.py", "offset": 100, "limit": 100}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\src\\be\\dependency_analyzer.py", "limit": 80}]
assistant: [tool: search_file · dependency_analyzer.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki]
assistant: -

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\src\\be\\dependency_analyzer\\dependency_graphs_builder.py", "limit": 100}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\src\\be\\dependency_analyzer\\topo_sort.py", "limit": 80}]
assistant: **01 票代码事实核查完毕**。关键发现：

1. **依赖图数据已持久化**：`dependency_graph.json`（`dependency_graphs_builder.py:43-44`）落盘在 `.meta/` 下，`build_plan` 被调用时（`save_module_tree` 内）该文件已存在——跨模块传播的数据源现成。
2. **级联只向上不横向**：`_replan_ops`（`change_plan.py:330-384`）的 cascade 只沿 `_parent_keys` 向父模块传播（`change_plan.py:361-369`），依赖方模块（横向）从不标 stale。
3. **Tarjan SCC 已有实现**：`topo_sort.py:18-76` 的 `detect_cycles` 就是 02 票需要的 SCC 缩点原语，可直接复用。
4. **stale 判据已有先例**：`_replan_ops` 已有 `stale_page` reason（`change_plan reason="stale_page"`，`change_plan.py:351-353`），新增横向传播只是加一种 reason（如 `dependent_stale`）。

按 grilling 规则，01 票的设计分叉点逐一定案：

---

❓ **Q1** - **传播触发条件**：什么变更才触发横向传播？
- (a) 模块 M 的文件有任何变更 → 依赖 M 的模块全部标 stale；
- (b) 只有模块 M 的**公开接口**（导出符号）变更才传播——需要 tree-sitter 符号级 diff；
- (c) 折中：M 的文件变更 → 依赖方标 stale，但 reason 区分 `dependent_stale`（低优先级），宿主可按 reason 决定是否跳过。

➡️ 推荐 **(c)**。理由：(a) 会级联爆炸——本仓 2400 个组件、模块间依赖密集，任何文件变更都传播会让 pending_pages 失去信噪比；(b) 精度最高但引入符号 diff 前置依赖，且 Q3 裁决已把符号级传播出局（符号级 stale 判定与符号级传播是同一技术栈）；(c) 用 reason 字段把“直接变更”与“被牵连”区分开，宿主按 reason 排序执行（先 changed_files 后 dependent_stale），信噪比与实现成本平衡。且与既有 `stale_page` reason 机制同构，改动集中。

---

❓ **Q2** - **传播深度**：横向传播几跳？
- (a) 1 跳：M 变更 → 直接依赖 M 的模块标 stale，传递依赖不标；
- (b) 全传播：沿依赖图闭包传播到所有传递依赖方；
- (c) 1 跳 + 父级联：直接依赖方标 stale 后，这些模块的**父模块**也按既有 cascade 机制标 stale（父页面描述子模块集合，子被牵连则父也该刷新）。

➡️ 推荐 **(c)**。理由：(a) 丢信息——B 依赖 A、C 依赖 B，A 变更时 C 的文档若描述了 B 对 A 的用法也该刷新，但 1 跳抓不到；(b) 在依赖密集仓会爆炸（本仓 call-graph 边数大，闭包传播可能覆盖大半模块树）；(c) 复用既有父级联逻辑（`_parent_keys` + `setdefault(parent, {"reason": "cascade"})`），被牵连模块的父页面自动进 plan，语义与“父页面描述子模块集合”的既有设计一致。传递闭包不追，C 类二跳依赖靠 lint_wiki 的 stale 检查兜底。

---

❓ **Q3** - **依赖图数据源**：横向传播用哪个图？
- (a) `dependency_graph.json`（组件级，文件→组件→依赖边）；
- (b) 模块级聚合图：把组件级依赖按“组件属于哪个模块”聚合，得到模块→模块依赖边；
- (c) 不建新图，直接在 `_replan_ops` 里对每个变更模块查“哪些模块的组件依赖我的组件”。

➡️ 推荐 **(b)**。理由：(a) 组件级图粒度太细，直接在 plan 构建时做图遍历会把组件 ID 泄漏进 plan（plan 的 page/path 语义是模块级）；(c) 每次构建 plan 都要现场聚合，且聚合逻辑散在 `_replan_ops` 里违反单点收敛；(b) 在 `build_dependency_graph` 落盘时顺带产出模块级聚合图（新文件如 `module_dependency_graph.json`），`build_plan` 只消费聚合结果——纯函数、可测试、与既有 `.meta/` 产物对齐。模块归属用 `module_tree.json` 的组件→模块映射（`_tree_index` 已有 `files` 字段）。

---

❓ **Q4** - **执行语义**：`dependent_stale` 的模块页面重生成时，宿主拿什么上下文？
- (a) 与普通 replan 相同：模块自身源码 + 子模块 docs；
- (b) 额外注入“被依赖模块的变更摘要”：prompt 里说明“你依赖的模块 X 近期变更了这些文件”；
- (b') (b) + 变更文件列表（changed_files）注入。

➡️ 推荐 **(b')**。理由：纯 replan 不告诉宿主“为什么被牵连”，宿主会全量重写页面（浪费 token 且可能引入漂移）；注入被依赖模块的变更文件列表，宿主可聚焦“检查我对 X 的引用是否仍成立”，生成更准且省 token。实现上：`_new_op` 的 extra 字段加 `triggered_by: [模块名列表]` + `triggered_by_changed_files: [...]`，prompts.py 的 replan 指引同步说明。

---

❓ **Q5** - **测试与验收**：怎么证明传播正确？
- (a) 单元测试：构造小 fixture 仓（3 模块 A→B→C 依赖链），改 A 的文件，断言 plan 里 B 有 `dependent_stale`、C 无；
- (b) (a) + 本仓真实数据回放：用本仓 `dependency_graph.json` + 一次真实变更集回放，断言传播结果合理（无全树爆炸）；
- (c) 只做 (a)。

➡️ 推荐 **(b)**。理由：(a) 只证明逻辑对，不证明信噪比可接受——级联爆炸风险是本票最大隐患，必须用真实数据验证“改一个模块不会牵连半棵树”；(b) 的回放测试可做成 pytest fixture（读本仓 `.meta/` 数据，不依赖网络），断言传播覆盖率上限（如 ≤30% 模块数）。

---

请逐题确认或反驳。确认后我按定案更新 01 票（Approach 换成定案设计）并开始实现。
user: 按推荐
assistant: 01 票五问全部定案。按 wayfinder 流程记录决议、关闭票、更新地图。
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "add_task_memory", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"task_id\": \…
assistant: 01 票已关闭（设计定案，状态 done）。地图当前状态：

```
已关闭：01 跨模块 stale 传播（设计定案）
前沿：   02 依赖摘要注入 ← 下一张
         04 lite 模式（独立，可随时插队）
雾区：   03 健康度队列、05 宿主导并行（等 02）、P2/P3 各项
```

**01 票定案摘要**（详见 `issues/01-cross-module-stale-propagation.md`）：
- 触发：模块文件变更 → 直接依赖方标 `dependent_stale`（reason 区分制，不做符号 diff）；
- 深度：1 跳 + 父级联（复用既有 `_parent_keys` cascade），传递闭包不追；
- 数据：`build_dependency_graph` 顺带产出 `module_dependency_graph.json` 模块级聚合图，`build_plan` 只消费聚合图；
- 语义：op extra 注入 `triggered_by` + `triggered_by_changed_files`，宿主聚焦检查引用；
- 测试：A→B→C fixture 单测 + 本仓真实数据回放（传播覆盖率 ≤30% 断言防爆炸）。

继续解 **02 票（依赖摘要注入）**。先做代码事实核查——重点查 `get_processing_order` 的返回结构、模块文档 prompt 组装点、摘要的现有形态。

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\module_tree.py", "offset": 30, "limit": 120}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\doc_writer.py", "offset": 940, "limit": 80}]
assistant: **02 票代码事实核查完毕**。关键发现：

1. **模块文档生成入口**：`generate_module_documentation`（doc_writer.py），宿主 LLM 驱动——工具返回 prompt，宿主执行生成。
2. **依赖信息已有消费点**：`_inject_crosslinks`（doc_writer.py:940-1013）已在模块文档尾部注入 "Related Modules" 交叉链接（Depends on / Used by），数据来自 session.components 的 `depends_on`。
3. **处理顺序**：`_get_processing_order`（module_tree.py:30-68）是**纯树遍历 leaf-first**，与依赖图无关——不消费 `dependency_graph.json`，也没有分层结构。
4. **摘要形态**：模块文档是完整 Markdown 页面，无独立“摘要”字段。

按 grilling 规则，02 票设计分叉逐一定案：

---

❓ **Q1** - **摘要来源**：注入的“依赖摘要”从哪来？
- (a) 模块文档的开头段落（现有文档第一段）；
- (b) 文档生成时**顺带产出**独立摘要文件（如 `.meta/module_summaries.json`，每模块 2-3 句）；
- (c) 不做摘要，只注入依赖模块的**文档标题 + crosslinks 列表**（现状已有 crosslinks，只加“生成时可见”）。

➡️ 推荐 **(b)**。理由：(a) 依赖文档结构稳定（第一段可能是历史/概述而非 API 摘要），且文档被手改后第一段可能漂移；(c) 信息量太低，宿主写 A 模块文档时只知道“我依赖 B”，不知道 B 提供什么接口语义，注入目的（跨模块 API 口径一致）落空。(b) 在 `generate_module_documentation` 的产出契约里加一个 summary 字段（工具返回值 + prompts 指引宿主生成时顺带写），落 `.meta/module_summaries.json`，后续模块生成时工具读取注入——**摘要成为管线产物，不依赖文档被手改**。

---

❓ **Q2** - **注入时机与协议**：摘要怎么进宿主的生成上下文？
- (a) `generate_module_documentation` 返回的 prompt 里直接内联依赖摘要文本；
- (b) prompt 里给“依赖摘要文件路径 + 相关模块名”，宿主自己 read_file；
- (c) 工具内组装：prompt 内联摘要，但摘要缺失时（依赖模块还没生成）降级为仅 crosslinks。

➡️ 推荐 **(c)**。理由：(a) 在依赖模块未生成时（首轮全量、顺序靠前的模块）会拿不到摘要，硬依赖会阻塞；(b) 把读取成本转嫁宿主，多一轮工具往返，且宿主可能忘记读；(c) 工具内组装 + 缺失降级，宿主无感——有摘要注入摘要，没摘要退化为现状（crosslinks），**渐进增强、零破坏**。实现上：`generate_module_documentation` 组装 prompt 时读 `.meta/module_summaries.json`，命中依赖模块则内联其摘要（带 token 预算截断），未命中则跳过。

---

❓ **Q3** - **token 预算**：依赖摘要注入的预算怎么定？
- (a) 固定预算：每依赖模块摘要 ≤N token（如 200），总预算 ≤M（如 1500）；
- (b) 动态预算：按依赖数均分总预算；
- (c) 不设预算，信任摘要本身短小（2-3 句/模块）。

➡️ 推荐 **(a) 固定预算 + 总预算双限**。理由：(c) 在依赖多的模块（如核心工具模块被 10+ 模块依赖）会失控；(b) 均分导致每个摘要都被截断到不可用。(a) 单模块 200 token 足够容纳 2-3 句 API 语义摘要，总预算 1500 token（约 7-8 个模块）覆盖绝大多数模块的依赖面，超出总预算时按 processing_order 中依赖模块的**拓扑距离**排序截断（近依赖优先）。

---

❓ **Q4** - **循环依赖（同 SCC）处理**：
- (a) SCC 内互不注入（检测到环则跳过环内依赖的摘要注入）；
- (b) SCC 内允许注入已生成的部分（先生成的注入给后生成的）；
- (c) SCC 缩点后作为一个单元处理，单元间注入。

➡️ 推荐 **(b) 已生成部分注入**。理由：(a) 丢信息——环内模块 A、B 互依，A 先生成时 B 无摘要可注入（可接受），但 B 生成时 A 的摘要明明已有却不注入，白丢上下文；(c) 过度设计——SCC 单元化改变 plan 结构，超出本票范围。(b) 是自然语义：processing_order 串行处理，先生成的摘要自然可被后生成者引用，环内后生成者拿到先生成者摘要，**无需任何特殊处理**——摘要注入本来就是“有则注入无则降级”，环只是“部分无”的特例。复用 Q2(c) 的降级机制，零额外代码。

---

❓ **Q5** - **摘要的生成契约**：宿主怎么知道要顺带产出摘要？
- (a) `generate_module_documentation` 返回值加 `summary` 字段，prompts.py 指引同步更新（工具返回 prompt 时说明“生成文档后请提取 2-3 句 API 摘要填入 summary 字段”）；
- (b) 独立工具 `save_module_summary`，宿主生成文档后单独调用；
- (c) 工具自动从生成的文档提取（无 LLM 参与，取第一段）。

➡️ 推荐 **(a) 返回值加字段 + prompts 指引**。理由：(c) 回到 Q1(a) 的漂移问题；(b) 多一次工具往返且宿主可能忘记调用，摘要缺失率会高；(a) 与既有 MCP 工具契约模式一致（工具返回 prompt + 期望产出字段），宿主在生成文档的同一次 LLM 调用里顺带产出摘要，**零额外往返、契约自描述**。`save_module_documentation`（保存工具）接收 summary 字段并落盘 `.meta/module_summaries.json`。

---

请逐题确认或反驳。确认后我更新 02 票为定案设计并关闭，然后继续 04 票。
user: 按推荐
assistant: 02 票五问全部定案。记录决议、关闭票、更新地图。
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "add_task_memory", "arguments": "{\"repo_path\": \"d:\\\\repos\\\\CodeWiki-Plus\", \"task_id\": \…
assistant: 02 票已关闭。地图当前状态：

```
已关闭：01 跨模块 stale 传播、02 依赖摘要注入
前沿：   04 lite 模式 ← 下一张
         03 健康度队列（独立）
雾区：   05 宿主导并行（等 02 关闭 → 已满足，可毕业）
         P2/P3 各项
```

**02 票定案摘要**：
- 摘要是**管线产物**：`generate_module_documentation` 契约加 summary 字段，落 `.meta/module_summaries.json`，不依赖文档被手改；
- **工具内组装注入**：prompt 内联依赖摘要，缺失降级为 crosslinks-only（现状），渐进增强零破坏；
- **双限预算**：单模块 200 / 总 1500 token，近依赖优先截断；
- **循环依赖零特殊处理**：串行下先生成者摘要自然可被后生成者引用。

继续解 **04 票（lite 模式）**。先做代码事实核查——`analyze_repo` 的管线结构、LLM 调用点分布、`.meta/` 产物清单。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\analysis.py", "limit": 100}]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\analysis.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\analysis.py", "offset": 161, "limit": 130}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\analysis.py", "offset": 290, "limit": 160}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\analysis.py", "offset": 449, "limit": 120}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\analysis.py", "offset": 568, "limit": 80}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\analysis.py", "offset": 648, "limit": 80}]
assistant: **04 票代码事实核查完毕**。关键发现修正了票的原始假设：

1. **`analyze_repo` 本身已经无 LLM**（`analysis.py:4` docstring 明示 "no LLM needed"）——AST → 依赖图 → SQLite 全是确定性分析，LLM（宿主）只参与后续聚类与文档生成。所以 lite 模式的增量价值**不是**“跳过 LLM”（已经没有），而是**补上“不依赖宿主聚类的确定性模块树”**——现在模块树要等宿主 LLM 聚类（`save_module_tree`）才有，结构骨架在克隆后无法秒级完整预览。
2. **产物链**：`analyze_repo` 落 summary.json / schema.yaml / symbol_map.json / changes.json（workspace 机制），模块树不在其中。
3. **01 票的聚合图**（`module_dependency_graph.json`）需要组件→模块映射，而正式映射来自宿主聚类后的 `module_tree.json`——lite 的目录聚类树恰好能作为聚合图的早期数据源，两票有协同。

按 grilling 规则，04 票设计分叉逐一定案：

---

❓ **Q1** - **lite 的增量价值定位**：lite 模式到底加什么？
- (a) lite = 现状 analyze_repo + **确定性模块树**（目录聚类，纯函数）+ 模块级聚合图落盘 → 完整结构骨架（模块树 + 依赖图）秒级出，无需宿主聚类；
- (b) lite 只加 flag 跳过 enrichment（changes/schema/symbol_map 生成），更快但产物集合不变；
- (c) lite 是独立轻量入口，不走 session/workspace 机制，纯只读分析。

➡️ 推荐 **(a)**。理由：(b) 是伪优化——enrichment 都是秒级确定性步骤，跳过省不了多少时间还丢产物；(c) 破坏 session 锚点机制（lite 后宿主可能继续聚类流程）。(a) 命中真缺口：目录聚类与“目录即模块”的既有约定一致（map.md 已把 Louvain 出局），是确定性纯函数，且产出的 lite 树可作为 01 票聚合图的早期数据源——**两票共享同一聚合逻辑**（单点收敛）。

---

❓ **Q2** - **lite 树与正式模块树的关系**：
- (a) lite 树写独立文件 `module_tree.lite.json`，正式聚类后仍写 `module_tree.json`，两者并存；
- (b) lite 树直接写 `module_tree.json`，宿主聚类在其基础上修正；
- (c) lite 树只进返回值不落盘。

➡️ 推荐 **(a)**。理由：(b) 污染正式产物语义——change_plan 消费 `module_tree.json`，lite 树被当成正式树会触发错误的 plan 构建；(c) 丢掉 CI diff 能力（本票核心场景）。(a) 下 lite 树是宿主聚类的**起点参考**（prompts 指引可让宿主读 lite 树再修正，降低聚类成本），也是 CI diff 的稳定产物，与正式树语义隔离。

---

❓ **Q3** - **CI diff 契约**：lite 产物怎么保证可 diff？
- (a) 产物 JSON 直接 diff（本票保证 `sort_keys` + 相对路径 + 无时间戳字段，byte-stable）；
- (b) 本票顺带做一个显式 diff 工具/命令；
- (c) 只保证产物稳定，diff 方式留给 CI 消费方。

➡️ 推荐 **(c)，以 (a) 为实现手段**。理由：本票的责任边界是**产物 byte-stable**（sort_keys、相对路径、剥离时间戳/机器相关字段），这是硬约束必须做；但 diff 的具体消费方式（jq、python 脚本、阈值告警）是 CI 方的事，做 diff 工具就是过度设计——YAGNI。

---

❓ **Q4** - **lite 与 session 机制的关系**：
- (a) lite 复用完整 session/workspace 机制（现状不变，只是多落 lite 产物文件）；
- (b) lite 跳过 session 创建，纯函数式分析。

➡️ 推荐 **(a)**。理由：session 是后续工具（`list_components`、`save_module_tree`）的锚点，lite 分析后宿主大概率继续走聚类流程，保留 session 零破坏；(b) 省下的只是 session 创建的毫秒级成本，却断了后续工具链。

---

❓ **Q5** - **验收测试**：
- (a) 单测：`lite=True` 返回含 lite 产物路径，`module_tree.lite.json` 落盘且为目录聚类结果；
- (b) (a) + **稳定性测试**：同一仓两次 lite 运行产物 byte-identical；
- (c) 只测稳定性。

➡️ 推荐 **(b)**。理由：lite 的核心承诺是“可 diff”，byte-identical 是硬约束必须测（时间戳、绝对路径、dict 序列都会破坏它）；目录聚类正确性（fixture 仓断言模块划分）也要测。缺一不可。

---

请逐题确认或反驳。确认后我更新 04 票为定案并关闭，然后继续 03 票（健康度队列）。
user: lite的意义在哪里，没太明白
assistant: 问得好——这正是该在关票前拷问的。诚实回答：**代码核对之后，lite 的意义已经大幅缩水，我建议把 04 票关掉**。推理链如下：

## 原设想 vs 代码事实

**调研报告的设想**（来自 PorunC）：lite = 跳过 LLM 的纯结构分析，秒级出图。这在 PorunC 那里成立，因为它的完整管线**内置 LLM**（GraphRAG 索引、社区摘要、wiki 生成都在工具进程里跑 LLM），lite 跳过这些能省真金白银和几分钟等待。

**我们架构的代码事实**：`analyze_repo` 本来就无 LLM（`analysis.py:4` docstring 明示 "no LLM needed"）——AST → 依赖图 → SQLite 全是确定性分析，LLM 外置在宿主，只参与后续聚类与文档生成。**“跳过 LLM”在我们的架构下是空集**，我们的 `analyze_repo` 已经是 PorunC 意义上的 lite。

## 剩余价值逐项拷问

| 原设想的价值 | 核对后还剩多少 |
|---|---|
| 秒级结构分析 | **已经是现状**，lite 无增量 |
| CI 结构回归（diff 两次产物） | `analyze_repo` 现有产物（components、dependency_graph、leaf_nodes）**本来就是确定性、可 diff 的**——不需要新模式，CI 现在就能 diff SQLite/JSON 产物 |
| 快速预览 | 同上，无增量 |
| 确定性模块树（不等宿主聚类） | **唯一真缺口**：现在模块树要等宿主 LLM 聚类才有。但价值有限——宿主聚类是必经步骤，lite 树只是降低聚类成本的起点参考 |

## 我的建议

**关闭 04 票，标记“调研判定被代码核对推翻”**。理由：

1. 核心卖点（跳过 LLM）在我们架构下不成立——这是“借鉴调研先证伪”的又一案例（本仓 Doctrine SOP，与 teamai #336 friction_score 那次同款：调研时以为缺的能力，代码里早就有）；
2. CI diff 场景不需要 lite——现有产物已可 diff；
3. 唯一剩余价值“确定性目录树作为聚类起点”不值得单独立项：它天然是 **01 票的附属物**（01 票要做模块级聚合图 `module_dependency_graph.json`，目录聚类树恰好能提供“组件→模块”的早期映射），实现 01 时顺手可得，或者作为 prompts 指引的小改进（“宿主可参考 lite 树修正而非从零聚类”）。

按 wayfinder 流程，这属于“resolution 揭示票本身 mis-scoped”的情形：关闭 04 票，在 map 的 Out of scope 记一行，剩余价值转注到 01 票的 Approach 备注。

要按这个执行吗？还是你觉得“确定性模块树”值得保留为独立票？
user: 好的，关闭04
assistant: -

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "add_task_memory", "arguments": "{\"content\": \"04 票（lite 模式）关闭（dropped）：代码核对推翻票的前提——analyze_rep…
assistant: 04 票已关闭（dropped）。地图当前状态：

```
已关闭：01 跨模块 stale 传播（设计定案）
        02 依赖摘要注入（设计定案）
        04 lite 模式（dropped——前提被代码核对推翻）
前沿：   03 健康度队列 ← 下一张
         05 宿主导并行（02 已关，可毕业）
雾区：   P2/P3 各项
```

04 的关闭理由已记录在票的 Resolution 节与 map.md Out of scope，目录聚类树的剩余价值转注 01 票。

继续解 **03 票（健康度维护队列）**。先做代码事实核查——lint_wiki 的现有检查项结构、page_manifest 的字段、修复动作的现有形态。

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools]

[tool: search_file · *lint*]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\wiki_lint.py", "offset": 3077, "limit": 100}]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\wiki_lint.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\wiki_lint.py", "offset": 20, "limit": 80}]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\wiki_lint.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\wiki_lint.py", "offset": 3176, "limit": 60}]
assistant: **03 票代码事实核查完毕**。关键发现：

1. **健康度评分已存在**：`handle_lint_wiki` 已计算 0-100 health score（`wiki_lint.py:3223-3232`，error -10 / warning -3 / info -1），返回结构含 summary + by_severity。
2. **检查项已很全**（26 项）：stale_refs、orphan_pages、stale_sources、stale_evidence（content-hash 代码证据漂移）、low_adoption、documentation_depth 等——codealmanac 的 freshness/orphan/stale 三维**大体已有对应物**。
3. **真正缺的是“队列”**：lint 返回的是**平铺 issue 列表**（按 severity 排序），不是“按页面聚合、按健康度排序的修复队列”——宿主拿到 200 条 issue 仍要自己决定先修哪页、每页修什么。codealmanac garden 的核心是**页面级聚合 + 优先级排序 + 修复指引**。

按 grilling 规则，03 票设计分叉逐一定案：

---

❓ **Q1** - **交付形态**：修复队列以什么形态交付？
- (a) 扩展 lint_wiki 返回：加 `maintenance_queue` 字段（按页面聚合的修复队列，每页含健康分、问题清单、修复动作建议）；
- (b) 新建独立 MCP 工具 `get_maintenance_queue`：读 lint 结果 + page_manifest，专门产出队列；
- (c) 不做队列，只把现有 issue 列表按页面 group-by 排序（纯返回结构变化）。

➡️ 推荐 **(a)**。理由：(b) 新工具意味着 lint 要先跑一遍、队列工具再跑一遍（或缓存 lint 结果），多一次全量检查的成本与状态同步问题；(c) 丢掉了“修复动作建议”——队列的价值不只是排序，还有“这页该干什么”（replan / rebuild index / 补链接 / 归档）。(a) 在 lint_wiki 现有返回上加字段，一次调用全拿到，宿主消费最简单，且与既有 health_score 同源同算。

---

❓ **Q2** - **页面级评分模型**：每页的健康分怎么算？
- (a) 复用全局模型按页聚合：每页从 100 起扣（error -10 / warning -3 / info -1），页面分 = 100 - Σ扣分；
- (b) 按检查维度加权：freshness 类（stale_refs/stale_sources/stale_evidence）权重高于结构类（orphan/broken_links），体现“内容失真比结构瑕疵更伤”；
- (c) 不做页面分，只按“该页 error 数 > warning 数”字典序排序。

➡️ 推荐 **(a) 先行，(b) 作为后续调优**。理由：(b) 的权重需要真实使用数据校准，现在拍脑袋定权重是过早优化；(a) 与全局 health_score 完全同构（同一套扣分规则，只是聚合粒度从全局到页面），实现零新概念、结果可解释（“这页 62 分，因为 2 error 3 warning”），且未来升级 (b) 只改扣分表一处（单点收敛）。

---

❓ **Q3** - **修复动作建议**：队列里每页的“该干什么”从哪来？
- (a) 检查项静态映射：每个 check 预定义修复动作模板（stale_refs → “replan 该模块文档”；orphan_pages → “补入链或归档”；stale_evidence → “重新核对代码证据”），lint 时按页拼装；
- (b) LLM 生成：队列生成后让宿主 LLM 对每页生成修复建议；
- (c) 不做建议，只给问题清单。

➡️ 推荐 **(a)**。理由：(b) 把成本和不确定性转嫁给宿主，且静态映射已覆盖 90% 场景（每个 check 的修复动作是确定的——stale_refs 就是 replan，orphan 就是补链/归档，没有页面特异性）；(c) 回到现状痛点（宿主自己猜该干什么）。(a) 在 check 定义处加 `fix_action` 字段（与 `_CHECK_RUNNERS` 注册表同处），lint 时按页聚合拼装，**修复知识跟着检查定义走**（单点收敛）。

---

❓ **Q4** - **与 change_plan 的关系**：队列里的“replan 该模块文档”动作怎么落地？
- (a) 队列只给建议，宿主自行调 save_module_tree / generate_module_documentation；
- (b) 队列项带 change_plan 算子引用：页面 → 模块映射后直接给出可执行的 plan 算子（add/replan/delete/update），宿主一键执行；
- (c) lint_wiki 直接调 build_plan 生成算子。

➡️ 推荐 **(a)**。理由：(c) 让 lint 产生副作用（构建 plan 是写操作语义），违反 lint 只读契约；(b) 需要页面→模块的反向映射与 plan 算子序列化，复杂度陡增且宿主可能想先看队列再决定——**队列是决策支持，不是执行器**。(a) 保持 lint 只读，宿主看完队列自己决定调什么工具，与“工具做簿记、决策在调用方”的 Doctrine 一致。

---

❓ **Q5** - **验收测试**：
- (a) 单测：fixture wiki（几页含已知问题）断言队列按页面聚合、排序正确、fix_action 拼装正确；
- (b) (a) + 本仓真实 repowiki 回放：lint 本仓 wiki，断言队列非空、页面聚合无遗漏、健康分与 issue 数一致；
- (c) 只做 (b)。

➡️ 推荐 **(b)**。理由：与 01 票同款理由——单测证明逻辑对，真实回放证明信噪比与聚合完整性（本仓 repowiki 有 466 条笔记、200+ 页面，是现成的集成测试床）。

---

请逐题确认或反驳。确认后我更新 03 票为定案并关闭，然后处理 05 票毕业评估。
user: 按推荐
assistant: 03 票五问全部定案。记录决议、关闭票、更新地图。
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "add_task_memory", "arguments": "{\"content\": \"03 票（健康度维护队列）设计定案并关闭：①交付形态=扩展 lint_wiki 返回加 main…
assistant: 03 票已关闭。地图当前状态：

```
已关闭：01 跨模块 stale 传播（设计定案）
        02 依赖摘要注入（设计定案）
        03 健康度维护队列（设计定案）
        04 lite 模式（dropped）
前沿：   05 宿主导并行（02 已关，毕业条件满足）
雾区：   P2/P3 各项
```

**03 票定案摘要**：
- lint_wiki 返回加 `maintenance_queue` 字段：按页面聚合、健康分排序、每页附 fix_action 建议；
- 页面评分与全局 health_score 同构（同一套扣分规则按页聚合），可解释、零新概念；
- fix_action 是检查项静态映射（修复知识跟着检查定义走，单点收敛）；
- 队列只建议不执行——lint 保持只读契约，宿主自行决定调什么工具。

现在处理 **05 票（宿主导并行）毕业评估**。02 票已关闭，毕业条件满足。但按 wayfinder 流程，毕业 ≠ 直接开做，先做毕业评估：这张票值不值得现在解？

关键考量：
1. **02 票的摘要注入是 05 的前置**——已定案，但**尚未实现**。05 的协议设计依赖 02 落地后的实际效果（摘要注入是否已让串行生成质量足够好？并行的边际收益还剩多少？）；
2. **05 的核心风险**（票内已记录）：MCP 工具无法强制宿主并发，协议要考虑宿主不并行时的降级——这是纯设计工作，可以现在做，也可以等 01/02/03 实现后用真实数据校准；
3. **地图目的地回顾**（Q1(b)）：走到“落地方式已定、可拆实现工单”为止。05 的“落地方式已定”意味着协议设计定案，不是实现完成。

我的建议：**05 票现在做毕业评估的 grilling，但结论很可能是“降级回雾区，等 01/02 实现落地后再解”**——理由是它的设计输入（02 的实际效果数据）还不存在，现在设计协议是在没有反馈信号的情况下拍脑袋，违反“归因调优先实测再下结论”的 Doctrine。

要按这个思路对 05 做毕业 grilling（我会给出推荐答案），还是你想现在就把 05 的协议设计定案？
user: 按你推荐
assistant: 03 票已关闭。地图当前状态：

```
已关闭：01 跨模块 stale 传播（设计定案）
        02 依赖摘要注入（设计定案）
        03 健康度维护队列（设计定案）
        04 lite 模式（dropped）
前沿：   05 宿主导并行（02 已关，毕业条件满足）
雾区：   P2/P3 各项
```

**03 票定案摘要**：
- lint_wiki 返回加 `maintenance_queue` 字段：按页面聚合、健康分排序、每页附 fix_action 建议；
- 页面评分与全局 health_score 同构（同一套扣分规则按页聚合），可解释、零新概念；
- fix_action 是检查项静态映射（修复知识跟着检查定义走，单点收敛）；
- 队列只建议不执行——lint 保持只读契约，宿主自行决定调什么工具。

现在处理 **05 票（宿主导并行）毕业评估**。02 票已关闭，毕业条件满足。但按 wayfinder 流程，毕业 ≠ 直接开做，先做毕业评估：这张票值不值得现在解？

关键考量：
1. **02 票的摘要注入是 05 的前置**——已定案，但**尚未实现**。05 的协议设计依赖 02 落地后的实际效果（摘要注入是否已让串行生成质量足够好？并行的边际收益还剩多少？）；
2. **05 的核心风险**（票内已记录）：MCP 工具无法强制宿主并发，协议要考虑宿主不并行时的降级——这是纯设计工作，可以现在做，也可以等 01/02/03 实现后用真实数据校准；
3. **地图目的地回顾**（Q1(b)）：走到“落地方式已定、可拆实现工单”为止。05 的“落地方式已定”意味着协议设计定案，不是实现完成。

我的建议：**05 票现在做毕业评估的 grilling，但结论很可能是“降级回雾区，等 01/02 实现落地后再解”**——理由是它的设计输入（02 的实际效果数据）还不存在，现在设计协议是在没有反馈信号的情况下拍脑袋，违反“归因调优先实测再下结论”的 Doctrine。

要按这个思路对 05 做毕业 grilling（我会给出推荐答案），还是你想现在就把 05 的协议设计定案？
user: 好的，继续
assistant: 按既定推荐执行：05 票毕业评估 → 暂缓回雾区，随后收整地图。
assistant: -
assistant: [tool: read_lints · {"paths": "d:\\repos\\CodeWiki-Plus\\.scratch\\competitor-adoption-2026-12"}]
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "add_task_memory", "arguments": "{\"content\": \"05 票（宿主导并行）毕业评估后暂缓回雾区：02 落地前无实测数据支撑协议设计（违反「先实测再下…
assistant: 地图收整完毕，wayfinder 流程结束。最终状态：

```
✅ 已关闭（设计定案，可拆实现工单）：
   01 跨模块 stale 传播 — dependent_stale reason + 1跳+父级联 + 模块级聚合图
   02 依赖摘要注入 — .meta/module_summaries.json + 工具内组装 + 双限预算
   03 健康度维护队列 — lint_wiki 加 maintenance_queue 字段 + fix_action 静态映射

❌ 出局：
   04 lite 模式 — 前提被代码核对推翻（analyze_repo 本就无 LLM）
   Louvain 划模块、桌面 App/harness、open-repo-wiki、autodoc、ai-doc-gen 形态

⏸ 雾区（再入场条件已写明）：
   05 宿主导并行 — 等 01/02 实现落地后实测数据
   P2 检索图扩展、P2 规则文件派生、P3 失败分类、SCIP（观察项）
```

**地图产物**：`.scratch/competitor-adoption-2026-12/`（map.md + 5 张票，每张票含完整设计定案与验收标准）。

**下一步建议**：三张定案票已达到“可拆实现工单”状态，按 01 → 02 → 03 顺序进入实现（01 与 02 正交可并行推进）。每张票的 Approach 节就是实现规格，Acceptance 节就是验收清单。要开始实现 01 票吗？
user: 再评判一下要做的这几项特性，对于我们产品来说提升有多大，值不值得做
assistant: 好问题——关票不等于值得做，逐项拷问前先做一个真实案例核查：上一轮分页切片改了 `note_query.py`，`MCP_Tools_Knowledge.md` 也随之更新了。查一下这是“直接变更”（现有机制已覆盖）还是“跨模块牵连”（01 票的增量价值）。

[tool: search_content · d:\repos\CodeWiki-Plus\repowiki\.meta\first_module_tree.json]

[tool: execute_command · cd d:\repos\CodeWiki-Plus; git log --oneline -3 -- codewiki/mcp/tools/note_query.py; echo "---"; git log --oneline -2 -- repowiki/wiki…
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\repowiki\.meta\first_module_tree.json]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\repowiki\\.meta\\first_module_tree.json", "offset": 940, "limit": 40}]
assistant: **真实案例核查结果**：`note_query.py` 属于 `MCP_Tools_Knowledge` 模块（`first_module_tree.json:950-967`），上一轮分页切片改动直接命中该模块自身文件——**现有机制（模块自身文件变更 → 该模块文档标 stale）已覆盖**，01 票的增量价值（跨模块牵连）在这个案例里不成立。

这个案例很有代表性，现在逐项拷问三张定案票的真实价值：

---

## 逐项价值评判

### 01 跨模块 stale 传播 — 价值存疑，建议降级

**拷问**：什么场景下“模块 A 变更会牵连模块 B 的文档”？

- **接口契约变更**（B 调 A 的函数，A 改了签名）：B 的文档若描述了对 A 的调用，确实该刷新。但——
- **真实频率**：本仓 466 条笔记、200+ 页面，跨模块 API 演进是**低频事件**（本仓近期提交多为模块内改动，如分页切片只动 note_query.py 自身）；
- **兜底已存在**：lint_wiki 的 `stale_refs`（引用行号漂移）+ `stale_evidence`（content-hash 证据漂移）已能抓到“B 文档引用的 A 代码已变”——**事后兜底机制已覆盖大部分场景**，01 票只是把“事后发现”提前为“事前标记”；
- **成本**：模块级聚合图 + 传播逻辑 + 双测试，约 2-3 天实现 + 长期维护成本。

**判定**：低频场景 + 已有兜底 + 实现成本不低 → **建议降级到雾区**，等 lint_wiki 的 stale 检查实际报出“跨模块失真”案例（有真实痛点证据）再入场。这符合“先实测再下结论”。

---

### 02 依赖摘要注入 — **真价值，建议保留**

**拷问**：跨模块 API 口径不一致是真痛点吗？

- **是**。本仓 wiki 里 `MCP_Tools_Knowledge.md`、`MCP_Tools_Quality.md` 等模块文档描述同一批 MCP 工具的交互关系，生成时各自独立、互不知晓——**口径漂移是结构性问题**，不是低频事件；
- **每次全量生成都发生**：与 01 的“低频触发”不同，02 命中的是**每次文档生成的质量问题**（高频）；
- **成本可控**：摘要契约 + 注入逻辑 + 降级机制，约 2-3 天，且是 05（并行）的前置；
- **竞品验证**：AutoDocs 的 DAG 分层摘要注入是其核心设计，PorunC 也有类似机制——两个独立项目都做了，说明这是管线质量的公认短板。

**判定**：高频痛点 + 结构性问题 + 成本适中 → **保留，P0 不变**。

---

### 03 健康度维护队列 — **真价值，建议保留但砍一半**

**拷问**：宿主拿到 200 条 issue 自己排序，是真痛点吗？

- **是**。lint_wiki 现有返回是平铺 issue 列表，宿主（或人）要自己聚合“这页有几个问题、先修哪页”。codealmanac garden 的核心价值就是**把决策成本从消费者转移到工具**；
- **但砍掉“健康分”**：页面评分模型（100 起扣）是锦上添花——宿主真正需要的只是**按页面聚合 + 按严重度排序 + fix_action 建议**，健康分是中间产物，可以算但不必作为交付重点；
- **成本**：聚合逻辑 + fix_action 映射，约 1-2 天，改动集中在 lint_wiki 返回结构。

**判定**：真痛点 + 成本低 → **保留，但交付重点从“健康分”改为“页面聚合队列 + fix_action”**，健康分作为排序依据内部使用即可。

---

## 总评

| 票 | 原判 | 复评 | 核心依据 |
|---|---|---|--- note |
| 01 跨模块 stale 传播 | P0 | **降级雾区** | 低频场景 + lint_wiki stale 检查已兜底 + 无真实痛点案例 |
| 02 依赖摘要注入 | P0 | **保留 P0** | 高频（每次生成）+ 结构性口径漂移 + 双竞品验证 |
| 03 健康度队列 | P1 | **保留 P1，砍健康分交付** | 真痛点（决策成本转移）+ 成本低，健康分降为内部排序依据 |

**净结论**：三张票里只有 02 是无争议的真价值；03 值得做但交付瘦身；01 的价值假设（跨模块失真高频）被真实案例证伪，降级等证据。要按这个复评更新地图吗？
user: 好的，按你推荐做
assistant: 按复评结论执行：01 降级回雾区、03 交付瘦身、02 保持。逐个更新票与地图。
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\competitor-adoption-2026-12\\map.md"}]
assistant: [tool: read_lints · {"paths": "d:\\repos\\CodeWiki-Plus\\.scratch\\competitor-adoption-2026-12"}]
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "add_task_memory", "arguments": "{\"content\": \"特性价值复评（2026-12-04）：①01 跨模块 stale 传播降级回雾区——真实案例核查…
assistant: 复评已全部落盘。最终裁决：

```
✅ 可实施（设计定案 + 复评确认价值）：
   02 依赖摘要注入（P0）— 高频痛点，双竞品验证
   03 健康度维护队列（P1，瘦身版）— 页面聚合 + fix_action

⏸ 雾区（再入场条件明确）：
   01 跨模块 stale 传播 — 等 lint 报出真实跨模块失真案例
   05 宿主导并行 — 等 02 落地后实测数据
   P2 检索图扩展 / 规则文件派生、P3 失败分类、SCIP

❌ 出局：04 lite 模式（前提被代码核对推翻）+ 六项调研的明确不借项
```

**复评的核心修正**：01 票从 P0 降级是本次最有价值的发现——用真实案例（`note_query.py` 分页切片属模块内变更）证伪了“跨模块失真高频”的假设，避免了 2-3 天投入在低频场景上。这正是“调研判定必须过代码核对”的又一次实践（与 04 票同款：调研时以为缺的能力，代码里早就有或场景不成立）。

**净产出**：两张可直接实施的票（02、03），每张含完整设计定案与验收标准，实现顺序建议 02 → 03（02 是文档生成质量，03 是维护效率，互不依赖）。

要开始实现 02 票（依赖摘要注入）吗？
user: 好的，开始实现02  03
assistant: 开始实现。先探查 MCP 工具面：模块文档生成的 generate/save 工具入口与 prompts 指引位置。

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\registry.py]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\doc_writer.py]

[tool: search_file · *.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\doc_writer.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\doc_writer.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\doc_writer.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\registry.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\registry.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\module_tree.py", "offset": 432, "limit": 80}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\module_tree.py", "offset": 510, "limit": 80}]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\module_tree.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\module_tree.py", "offset": 60, "limit": 40}]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\doc_writer.py]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\doc_writer.py", "offset": 1488, "limit": 60}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\doc_writer.py", "offset": 1548, "limit": 120}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\doc_writer.py", "offset": 1668, "limit": 100}]
assistant: **02 票代码事实核查完毕**。关键发现：

1. **模块文档生成入口**：`write_doc_file(page_type="module")` 是模块文档的写入工具（无独立 generate 工具——宿主用 `get_processing_order` 拿顺序，然后逐模块调 `write_doc_file`）。
2. **摘要落盘点**：`write_doc_file` 的 frontmatter 注入（`_inject_frontmatter`）是 summary 字段的天然挂载点——`frontmatter_extra` 已支持任意键值。
3. **依赖信息**：`_inject_crosslinks`（doc_writer.py:882-1013）已从 session.components 的 `depends_on` 计算模块间依赖（Depends on / Used by），数据源现成。
4. **注入时机**：crosslinks 在文档**写入后**注入（尾部 Related Modules 节），摘要注入应在**写入前**进 prompt——但 prompt 是宿主组装的，工具无法直接改宿主 prompt。**修正设计**：摘要注入改为“工具返回值携带依赖摘要”——`write_doc_file` 返回值加 `dependency_summaries` 字段，宿主下一模块生成时参考。

等等——这有个架构问题：`write_doc_file` 是**写入**工具，宿主生成文档内容时还没调它。摘要注入的正确挂载点是**读取**侧：宿主生成模块 M 文档前，需要拿到 M 依赖的模块的摘要。现有工具 `read_code_components` / `get_processing_order` 是宿主生成前的信息来源。

**修正后的 02 票设计**（架构适配）：
- 摘要落盘：`write_doc_file` 接收 `summary` 参数（可选），落 `.meta/module_summaries.json`；
- 摘要注入：`get_processing_order` 返回值加 `dependency_summaries` 字段——宿主拉顺序时一并拿到“每模块的依赖摘要映射”，生成 M 文档时参考；
- prompts 指引更新：指引宿主生成模块文档时顺带产出 summary 并传给 write_doc_file。

这个修正保持了“工具做簿记、LLM 外置”的架构。现在实现。先看 `get_processing_order` 的返回结构与 prompts 指引。

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\prompt_server.py]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\module_tree.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\module_tree.py]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\prompt_server.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\cache.py]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\prompt_server.py]
assistant: -

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\src\\config.py", "limit": 40}]
assistant: 现在实现核心逻辑。先在 `module_tree.py` 加摘要读取与注入函数：

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\module_tree.py", "limit": 30}]
assistant: [tool: read_lints · {"paths": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\module_tree.py"}]
assistant: 现在把摘要注入挂到 `get_processing_order`，并给 `write_doc_file` 加 summary 参数。先看 `handle_get_processing_order` 的返回段与 `handle_write_doc_file` 的参数段：
assistant: 现在给 `write_doc_file` 加 summary 参数。先看参数解析段与写入后的挂载点：

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\doc_writer.py", "offset": 1520, "limit": 30}]
assistant: 现在在写入成功后落盘摘要。找写入成功后的挂载点（`_record_page_manifest` 附近）：
assistant: 现在写 `_save_module_summary` 辅助函数。放在 `_record_page_manifest` 定义附近：

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\doc_writer.py", "offset": 1122, "limit": 40}]
assistant: [tool: read_lints · {"paths": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\doc_writer.py"}]
assistant: 把 summary_saved 加进返回值，然后更新 registry 的 schema（write_doc_file 加 summary 参数、get_processing_order 描述更新）：
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\registry.py", "offset": 216, "limit": 50}]
assistant: 复评更新已全部落盘。验证地图最终状态并补记工作记忆。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.scratch\\competitor-adoption-2026-12\\map.md"}]

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.codebuddy\\memory\\2026-12-04.md"}]
assistant: [tool: write_to_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\.codebuddy\\memory\\2026-12-04.md", "content": "# 2026-12-04\n\n## 他山之石：特性价值复评 + 02/03 票实现\n\n- …
assistant: 复评已全部落盘。最终裁决：

```
✅ 可实施（设计定案 + 复评确认价值）：
   02 依赖摘要注入（P0）— 高频痛点，双竞品验证
   03 健康度维护队列（P1，瘦身版）— 页面聚合 + fix_action

⏸ 雾区（再入场条件明确）：
   01 跨模块 stale 传播 — 等 lint 报出真实跨模块失真案例
   05 宿主导并行 — 等 02 落地后实测数据
   P2 检索图扩展 / 规则文件派生、P3 失败分类、SCIP

❌ 出局：04 lite 模式（前提被代码核对推翻）+ 六项调研的明确不借项
```

**复评的核心修正**：01 票从 P0 降级是本次最有价值的发现——用真实案例（`note_query.py` 分页切片属模块内变更）证伪了“跨模块失真高频”的假设，避免了 2-3 天投入在低频场景上。这正是“调研判定必须过代码核对”的又一次实践（与 04 票同款：调研时以为缺的能力，代码里早就有或场景不成立）。

**净产出**：两张可直接实施的票（02、03），每张含完整设计定案与验收标准，实现顺序建议 02 → 03（02 是文档生成质量，03 是维护效率，互不依赖）。

要开始实现 02 票（依赖摘要注入）吗？
user: 继续
assistant: 继续 02 票实现。先修正一个设计缺陷：`_build_dependency_summaries` 里我假设模块树有 `depends_on` 字段——需要核对真实结构，依赖边应与 `_inject_crosslinks` 同源（session components）。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\doc_writer.py", "offset": 882, "limit": 65}]
assistant: 文件已被修改过，重新读取相关段落确认当前状态。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\doc_writer.py", "offset": 920, "limit": 80}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\doc_writer.py", "offset": 999, "limit": 30}]
assistant: 确认了：依赖边来自 `session.components` 的 `depends_on`（组件级），模块归属来自 `module_tree` 的 `components` 列表。我的 `_build_dependency_summaries` 用了不存在的 `depends_on` 字段——需要重写为与 `_inject_crosslinks` 同源。同时发现 `_inject_crosslinks` 的模块名匹配是 `filename.replace(".md", "")`，摘要的 key 应该用模块树里的规范名。

重写 `module_tree.py` 的摘要构建函数：
assistant: [tool: read_lints · {"paths": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\module_tree.py"}]
assistant: 现在把 `handle_get_processing_order` 里传入 components。先看该函数当前如何拿 session：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\module_tree.py]
assistant: [tool: read_lints · {"paths": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\module_tree.py"}]
assistant: 还有一个问题：`_save_module_summary` 用 `Path(filename).stem` 做 key，但 `_build_dependency_summaries` 用模块树里的模块名（如 `MCP_Tools_Knowledge`）。需要确认两者一致——模块文档文件名是 `MCP_Tools_Knowledge.md`，stem 就是 `MCP_Tools_Knowledge`，一致。但 crosslinks 里的匹配是 `mod_name.lower().replace(" ", "_")`，模块树名可能含空格。核对 `save_module_tree` 的模块名规范：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\module_tree.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\module_tree.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\module_tree.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\doc_writer.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\page_router.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\page_router.py", "offset": 271, "limit": 30}]
assistant: 确认了：模块文档文件名是 `to_module.lower().replace(' ', '_') + ".md"`。所以摘要 key（`Path(filename).stem`，如 `MCP_Tools_Knowledge`）与模块树名（`MCP_Tools_Knowledge`）一致——大小写敏感匹配没问题，但空格模块名会不一致（stem 无空格，树名可能含空格）。为稳妥，`_build_dependency_summaries` 匹配时做规范化对齐：
assistant: [tool: read_lints · {"paths": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\module_tree.py"}]
assistant: 02 票核心实现完成。现在跑聚焦测试验证，同时更新 prompts 指引（教宿主生成文档时顺带产出 summary）。

[tool: execute_command · cd d:\repos\CodeWiki-Plus; uv run python -m pytest tests/test_module_tree.py -q -p no:cacheprovider 2>&1 | Select-Object -Last 5]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\prompt_server.py]
assistant: [tool: search_file · test_*module*]
assistant: [tool: execute_command · cd d:\repos\CodeWiki-Plus; uv run python -m pytest tests/test_module_tree_validation.py -q -p no:cacheprovider 2>&1 | Select-Object -L…
assistant: 6 项测试通过。现在更新 prompts 指引（模块文档工作流教宿主顺带产出 summary），先看 858 行附近的模块文档工作流指引：

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\prompt_server.py", "offset": 840, "limit": 50}]
assistant: 找到 write_doc_file 的指引位置。现在找模块文档工作流的主指引（教宿主按 processing_order 逐模块生成的部分）：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\prompt_server.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\prompt_server.py]
assistant: -

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\prompt_server.py", "offset": 180, "limit": 80}]
assistant: prompts 是模板文件（.tpl）。找模板文件位置：

[tool: search_file · *.tpl]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\prompt_server.py]
assistant: -

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\prompt_server.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\prompt_server.py", "limit": 60}]
assistant: 模板在 `codewiki/src/be/prompt_template.py`。看 system prompt 模板里模块文档的产出契约段：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\src\be\prompt_template.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\src\be\prompt_template.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\src\be\prompt_template.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\src\\be\\prompt_template.py", "offset": 106, "limit": 60}]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\src\\be\\prompt_template.py", "offset": 165, "limit": 45}]
assistant: 找到产出契约位置。在 LEAF_SYSTEM_PROMPT 的 WORKFLOW 段加 summary 产出指引：
assistant: 继续 02 票收尾：更新 prompt 模板教宿主产出 summary。先确认 `prompt_template.py` 当前状态。

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\src\\be\\prompt_template.py", "offset": 183, "limit": 15}]
assistant: WORKFLOW 段已更新（上一轮已写入）。现在验证 `USER_PROMPT` 是否也需要注入依赖摘要的说明——看它是否提及 dependency_summaries：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\src\be\prompt_template.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\src\be\prompt_template.py]
assistant: USER_PROMPT 没提 dependency_summaries。宿主生成模块文档时通过 `get_processing_order` 拿到 `dependency_summaries`，需要指引它使用。在 USER_PROMPT 的 MODULE_TREE 注释后加一段：
assistant: [tool: read_lints · {"paths": "d:\\repos\\CodeWiki-Plus\\codewiki\\src\\be\\prompt_template.py"}]
assistant: USER_PROMPT 加了 `{dependency_summaries}` 占位符——所有 `.format()` 调用点必须传该变量否则 KeyError。找调用点：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki]
assistant: 两个调用点。先看 `prompt_template.py:688` 附近的函数签名，加 `dependency_summaries` 参数：

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\src\\be\\prompt_template.py", "offset": 640, "limit": 65}]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\src\be\prompt_template.py]
assistant: 现在写 `_format_dependency_summaries` 辅助函数（放在 format_user_prompt 前面）：
assistant: [tool: read_lints · {"paths": "d:\\repos\\CodeWiki-Plus\\codewiki\\src\\be\\prompt_template.py"}]
assistant: 现在修 `prompt_server.py:742` 的第二个调用点（get_prompt 的 "user" 分支）：

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\prompt_server.py", "offset": 736, "limit": 30}]
assistant: [tool: read_lints · {"paths": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\prompt_server.py"}]
assistant: `prompt_server.py` 需要导入 `_format_dependency_summaries`：
assistant: [tool: read_lints · {"paths": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\prompt_server.py"}]
assistant: 02 票代码全部落盘。跑聚焦测试 + 新功能的单元测试。先看有没有现成测试文件可挂载：

[tool: search_file · test_*doc_writer*]

[tool: search_file · test_*prompt*]
assistant: [tool: search_file · test_*doc_writer*]

[tool: search_file · test_*write_doc*]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\tests]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\tests\test_evidence.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\tests\test_change_plan.py]
assistant: 测试结构清楚了。为 02 票写单元测试——覆盖摘要落盘、读取注入、预算截断、降级：

[tool: write_to_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\tests\\test_dependency_summary_injection.py", "content": "\"\"\"Ticket 02 (dependency-summary in…
assistant: [tool: execute_command · cd d:\repos\CodeWiki-Plus; uv run python -m pytest tests/test_dependency_summary_injection.py -q -p no:cacheprovider 2>&1 | Select-Obj…
assistant: [tool: execute_command · cd d:\repos\CodeWiki-Plus; uv run python -m pytest tests/test_dependency_summary_injection.py -q -p no:cacheprovider --no-header -x 2>…
assistant: PowerShell 输出被 CLIXML 包装吞掉了。换 cmd 方式跑：

[tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -m pytest tests\test_dependency_summary_injection.py -q -p no:cacheprovider 2>&1…
assistant: [tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -m pytest tests\test_dependency_summary_injection.py -q -p no:cacheprovider > te…
assistant: 13 通过，1 失败——总预算断言失败。看 `_build_dependency_summaries` 的截断逻辑：4 个依赖各 700 字符，总预算 6000，4×700=2800 < 6000，所以全放行了。我的测试断言写错了（以为 700×4 会超 6000）。修正测试：
assistant: [tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -m pytest tests\test_dependency_summary_injection.py -q -p no:cacheprovider > te…
assistant: 还是 6 个全注入了。看逻辑：循环里 `if sum(...) >= TOTAL_CAP: break` 在 append 之后检查——6×800=4800 < 6000，所以永不触发。**总预算 6000 字符对 6 个 800 字符的摘要确实放得下**。我的测试场景设计错了，需要让摘要总量真正超预算：用 10 个依赖各 800 字符（8000 > 6000）：
assistant: [tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -m pytest tests\test_dependency_summary_injection.py -q -p no:cacheprovider > te…
assistant: 14 项全绿。跑相关既有测试确认无回归，然后实现 03 票。

[tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -m pytest tests\test_change_plan.py tests\test_module_tree_validation.py tests\t…
assistant: 一个失败：`test_update_with_a_new_top_level_module_plans_and_closes_done`。需要判断是否我的改动引入。看失败点：`closed["job"]["phase"] == "degraded"` 而非 `done`。查 close_session 的 degraded 判定逻辑，确认是否与 summary 改动相关：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\close_session.py]
assistant: degraded 判定与 change_plan 的 ops 状态相关，与 summary 改动无关。验证这是否是存量失败——用 git stash 我的改动重跑该测试：

[tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && git stash && uv run python -m pytest tests\test_change_plan.py::test_update_with_a_new_top_lev…
assistant: **stash 后通过**——是我的改动引入的回归。恢复改动并定位：

[tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && git stash pop"]
assistant: 改动已恢复。定位回归：测试里 `handle_write_doc_file` 调用后 `close_session` 报 degraded。我加的 `_save_module_summary` 只在 `summary` 参数存在时触发，测试没传 summary，不应影响。另一个嫌疑是 `handle_get_processing_order` 的 `dependency_summaries`——但测试没调它。看 `handle_write_doc_file` 我改的段落是否破坏了什么：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\doc_writer.py]
assistant: doc_writer 的改动看起来无害。嫌疑落在 `handle_get_processing_order`——测试流程里 `save_module_tree` 会调 `build_plan`，而我在 `handle_get_processing_order` 加了 `_load_module_summaries`。但测试没调 get_processing_order。再想——`save_module_tree` 内部会调 `handle_get_processing_order` 吗？查证：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\module_tree.py]
assistant: `save_module_tree` 不调 `handle_get_processing_order`。那 degraded 从哪来？看 `finalize_plan` 的 failed 判定——`missing_pages`。测试流程：save_module_tree → write core.md → write overview.md → close。plan 里有 overview 的 update_page 算子，测试写了 overview.md，应该 done。

嫌疑：`_record_page_manifest` 或 job ledger 状态。直接跑该测试看详细日志：

[tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -m pytest tests\test_change_plan.py::test_update_with_a_new_top_level_module_pla…
assistant: 日志没直接显示 degraded 原因。看 `finalize_plan` 与 `missing_pages` 的逻辑，以及 job ledger 里 overview 的状态：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\job_state.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\change_plan.py]
assistant: [tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\change_plan.py", "offset": 843, "limit": 60}]
assistant: 逻辑清楚了。测试里 plan 的 ops 是 `add_subtree: core` + `update_page: overview`。写入 core.md 和 overview.md 后 close，`mark_op_done` 应把两个 op 标 done。看 `mark_op_done` 如何被触发——`handle_write_doc_file` 里应该有调用：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\doc_writer.py]
assistant: `mark_op_done` 在 doc_writer 里被调用。看 1218 行上下文——它在哪个函数里、我的改动是否影响了调用顺序：

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\doc_writer.py", "offset": 1185, "limit": 50}]
assistant: **找到 bug 了**。我的 `_save_module_summary` 函数体被插进了 `_record_page_manifest` 函数中间——1185-1191 行是 `_save_module_summary` 的函数体，但它上面的 `def _save_module_summary(...)` 行不见了，导致这段代码成了 `_record_page_manifest` 的死代码，且 `_record_page_manifest` 的后半段（job ledger + mark_op_done 调用）被吞掉。

回看我之前的编辑：我把 `_save_module_summary` 追加在 `_record_page_manifest` 的 old_str 后面，但 old_str 只包含到 `logger.warning("page_manifest upsert failed...")` 为止——而 `_record_page_manifest` 实际还有后续代码（job ledger 段）。编辑后函数被截断。

看当前实际结构：

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\doc_writer.py", "offset": 1122, "limit": 70}]
assistant: **真相大白**：`_record_page_manifest`（1122-1158）完整存在，`_save_module_summary`（1161-1191）也完整。但 1193-1226 的 job ledger + mark_op_done 段落现在悬空在 `_save_module_summary` 之后——它们原本是 `_record_page_manifest` 的函数体后半段！我的插入把 `_record_page_manifest` 的后半段切断了，job ledger 调用成了 `_save_module_summary` 之后的孤立代码（缩进 4 空格，语法上属于……什么都不属于，但 Python 里它实际上还在 `_save_module_summary` 的 try/except 之后？不对——1193 行注释顶格，说明这段是模块级代码，会在 import 时执行！

等等，1193-1226 缩进是 4 空格（`    # Generation job ledger...`），且 1195 行 `    try:` 也是 4 空格。它们跟在 `_save_module_summary` 的 `return None`（1191）之后——`return` 之后的死代码，语法合法但永不执行。所以 `mark_page_written` 和 `mark_op_done` **从未被调用**，job ledger 永远不更新 → close 时 degraded。

修复：把 1193-1226 段移回 `_record_page_manifest` 函数体内。
assistant: [tool: read_lints · {"paths": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\doc_writer.py"}]
assistant: 修复完成。重跑失败测试 + 全部相关测试：

[tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -m pytest tests\test_change_plan.py tests\test_dependency_summary_injection.py t…
assistant: 52 项全绿。02 票实现完成。现在实现 **03 票（健康度维护队列）**。先看 lint_wiki 的返回结构：

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\wiki_lint.py", "offset": 3195, "limit": 75}]
assistant: 结构清楚。现在实现 maintenance_queue。先看 issue 的字段结构（page 字段名）与 check 定义处，确定 fix_action 映射挂载点：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\wiki_lint.py]
assistant: -

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\wiki_lint.py]
assistant: issue 结构清楚：`check`、`severity`、`file`、`message`、`suggestion`。现在实现 maintenance_queue：按 file 聚合、按严重度排序、fix_action 静态映射。在 wiki_lint.py 的 result 组装前插入：
assistant: 现在写 `_build_maintenance_queue` 函数。放在 `handle_lint_wiki` 前面：

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\wiki_lint.py", "offset": 3077, "limit": 40}]
assistant: [tool: read_lints · {"paths": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\wiki_lint.py"}]
assistant: 03 票核心实现完成。写单元测试：

[tool: write_to_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\tests\\test_maintenance_queue.py", "content": "\"\"\"Ticket 03 (maintenance queue) unit tests.\n…
assistant: [tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -m pytest tests\test_maintenance_queue.py -q -p no:cacheprovider > test_out.txt …
assistant: 8 项全绿。跑 lint_wiki 相关既有测试 + registry schema 校验：

[tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -m pytest tests\test_maintenance_queue.py tests\test_wiki_lint.py -q -p no:cache…
assistant: [tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && dir /b tests\test_wiki* & dir /b tests\test_lint*"]
assistant: [tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -m pytest tests\test_maintenance_queue.py tests\test_lint_fix.py tests\test_lint…
assistant: 27 项全绿。最后跑 ruff 检查所有改动文件，并验证 registry schema 的 JSON 合法性：

[tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -m ruff check codewiki\src\config.py codewiki\mcp\tools\module_tree.py codewiki\…
assistant: 一个 ruff 错误：未使用的 pytest 导入。修掉：
assistant: [tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -m ruff check codewiki\src\config.py codewiki\mcp\tools\module_tree.py codewiki\…
assistant: ruff 全过。registry 的导入名不对，查实际名称：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\registry.py]
assistant: [tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -c "import json; from codewiki.mcp.registry import REGISTRY; json.dumps({k: v fo…
assistant: ToolDef 是 dataclass，直接 dumps 不行。换验证方式——只验证 write_doc_file 的 schema JSON 可序列化：

[tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -c "import json; from codewiki.mcp.registry import REGISTRY; s = REGISTRY['write…
assistant: -

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\registry.py]
assistant: -

[tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -c "import json; from codewiki.mcp.registry import REGISTRY; s = REGISTRY['write…
assistant: This task has reached the 100-request limit and is paused. Reply "continue" to resume.
user: 继续
assistant: Tool 是 mcp.types.Tool 对象，访问 `inputSchema` 属性：

[tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -c "import json; from codewiki.mcp.registry import REGISTRY; s = REGISTRY['write…
assistant: schema 验证通过。最后跑一次全量相关测试确认整体无回归，然后收尾沉淀：

[tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -m pytest tests\test_dependency_summary_injection.py tests\test_maintenance_queu…
assistant: 87 项全绿（warnings 是 Windows 临时目录清理问题，与代码无关）。02/03 票实现完成。更新票状态与地图，收尾沉淀：
assistant: [tool: read_lints · {"paths": "d:\\repos\\CodeWiki-Plus\\.scratch\\competitor-adoption-2026-12"}]
assistant: [tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "add_task_memory", "arguments": "{\"content\": \"02/03 票实现完成（2026-12-04）：①02 依赖摘要注入——write_doc_fi…
assistant: 02/03 票实现完成，全部测试通过。总结：

## 实现交付

### 02 依赖摘要注入（P0）

| 文件 | 改动 |
|---|---|
| `codewiki/src/config.py` | `MODULE_SUMMARIES_FILENAME` 常量 |
| `codewiki/mcp/tools/module_tree.py` | `_load_module_summaries`（缺失/损坏降级空表）+ `_build_dependency_summaries`（组件 depends_on + 模块树归属聚合，单模块 800 / 总 6000 字符预算，名称规范化对齐）+ `get_processing_order` 返回加 `dependency_summaries` 字段 |
| `codewiki/mcp/tools/doc_writer.py` | `write_doc_file` 加 `summary` 参数（仅 module 页生效），`_save_module_summary` 原子落盘 best-effort |
| `codewiki/mcp/registry.py` | write_doc_file schema 加 summary 参数定义 |
| `codewiki/src/be/prompt_template.py` | LEAF_SYSTEM_PROMPT WORKFLOW 教宿主产出 summary；USER_PROMPT 加 DEPENDENCY_SUMMARIES 注入块；`format_user_prompt` 加参数 |
| `codewiki/mcp/tools/prompt_server.py` | get_prompt("user") 分支透传 dependency_summaries |

### 03 健康度维护队列（P1 瘦身版）

| 文件 | 改动 |
|---|---|
| `codewiki/mcp/tools/wiki_lint.py` | `_FIX_ACTION_TEMPLATES`（14 个 check 的修复动作静态映射）+ `_build_maintenance_queue`（按 file 聚合、健康分排序、fix_actions 去重、repo 级 issue 归 `<repo>`）+ `handle_lint_wiki` 返回加 `maintenance_queue` 字段 |

### 验证

- **新增单测 22 项**：`test_dependency_summary_injection.py`（14）+ `test_maintenance_queue.py`（8），全绿；
- **相关既有测试 87 项全绿**（change_plan、module_tree、lint 系列、prompt channel）；
- ruff 全过；write_doc_file schema 验证含 summary 参数。

### 实现中修复的回归

`_save_module_summary` 插入时截断了 `_record_page_manifest` 的 job ledger 段（`mark_page_written`/`mark_op_done` 成死代码）→ `close_session` 误报 degraded。已修复并验证——**教训：replace_in_file 插入函数时 old_str 必须完整包含插入点后续的函数体**。

两张票状态已更新为 implemented，地图与任务记忆已同步。下一步可选：跑一次全量测试（约 11 分钟）做最终确认，或直接提交这批改动。
user: @command://open-code-review-delegate
assistant: [tool: use_skill · open-code-review-delegate]
assistant: [tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && ocr delegate preview --format json > ocr_preview.json 2>&1 && type ocr_preview.json || type oc…
assistant: [tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && ocr delegate rule --format json codewiki/mcp/registry.py codewiki/mcp/tools/doc_writer.py code…
assistant: 规则已获取。现在拉取各文件的 diff 逐一审查。先拉 7 个代码文件的 diff：

[tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && git diff HEAD -- codewiki/src/config.py codewiki/mcp/registry.py codewiki/mcp/tools/prompt_ser…
assistant: [tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && git diff HEAD -- codewiki/mcp/tools/module_tree.py codewiki/mcp/tools/doc_writer.py > ocr_diff…
assistant: [tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && git diff HEAD -- codewiki/mcp/tools/wiki_lint.py codewiki/src/be/prompt_template.py > ocr_diff…
assistant: Diff 全部到手。现在做深度核查：`format_user_prompt` 的调用方（确认 dependency_summaries 的消费契约）、schema.yaml 大幅变更的性质、doc_writer 返回值字段：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki]

[tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && git diff HEAD --stat -- repowiki/schema.yaml && git diff HEAD -- repowiki/schema.yaml | Select…
assistant: [tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && git diff HEAD -- repowiki/schema.yaml | findstr /r "^[+-]" > ocr_schema.txt && type ocr_schema…
assistant: schema.yaml 是上一会话 analyze_repo 重生成的产物（会话开始前已 staged），非本次改动。现在核查 `handle_get_processing_order` 里 `session`/`output_dir` 变量是否在作用域内，以及 `session.components` 的类型：

[tool: read_file · {"filePath": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\module_tree.py", "offset": 595, "limit": 55}]
assistant: 核查通过：`session` 在作用域内。再核查两个潜在问题——`_build_dependency_summaries` 的 `components` 参数类型（session.components 是 dict 还是 list），以及 `getattr(node, "depends_on")` 的实际字段名：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\workspace_result.py]

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\doc_writer.py]
assistant: `getattr(node, "depends_on")` 与 crosslinks 同源，正确。最后核查 `session.components` 的类型（dict 还是 list）——这决定 `components.get(cid)` 是否成立：

[tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\workspace_result.py]
assistant: [tool: search_content · d:\repos\CodeWiki-Plus\codewiki\mcp\tools\doc_writer.py]
assistant: `session.components` 是 dict（`.get`/`.items()` 均成立），类型契约正确。所有核查完成，输出审查报告。

---

# OCR 审查报告（02/03 票实现）

**模式**：workspace · **审查范围**：12 个 reviewable 文件 · **覆盖**：12/12 reviewed（100%）

## 审查结论

### ✅ 通过项（7 个代码文件）

| 文件 | 结论 |
|---|---|
| `codewiki/src/config.py` | 常量 + 注释，无风险 |
| `codewiki/mcp/registry.py` | schema 定义正确，summary 参数可选、类型 string |
| `codewiki/mcp/tools/prompt_server.py` | 导入与透传正确，`variables.get(...) or {}` 空值降级安全 |
| `codewiki/mcp/tools/module_tree.py` | 依赖聚合与 crosslinks 同源（`getattr(node, "depends_on")`），`session.components` 是 dict 契约成立；预算截断逻辑正确 |
| `codewiki/mcp/tools/doc_writer.py` | `_save_module_summary` best-effort 不阻断写入；类型校验前置 |
| `codewiki/mcp/tools/wiki_lint.py` | `_build_maintenance_queue` 纯函数、只读契约保持 |
| `codewiki/src/be/prompt_template.py` | 模板占位符与 `.format()` 参数一一对应，无 KeyError 风险 |

### ⚠️ 发现的问题

**[medium] `module_tree.py` `_build_dependency_summaries` — 总预算检查在 append 之后**

```python
injected.append({"module": dep, "summary": text})
if sum(len(i["summary"]) for i in injected) >= _MODULE_SUMMARY_TOTAL_CHAR_CAP:
    break
```

先 append 再检查，最后一个元素可能超出总预算（最多超 800 字符）。且 `sum(...)` 在循环内每次重算 O(n²)。**建议**：改为 append 前检查 `current_total + len(text) > CAP` 则 break。影响小（预算是软约束），但既然定义了上限就该精确执行。

**[medium] `module_tree.py` — `_index` 递归对子模块归属的覆盖语义**

`comp_to_module.setdefault(cid, name)`：同一组件被父模块和子模块同时声明时，先遍历到的（父）胜出。与 crosslinks 的语义（`_inject_crosslinks` 用 `module_components` 精确匹配）不完全一致，但组件归属本就唯一（save_module_tree 保证），实际无冲突。**建议**：加一行注释说明该假设即可，不改代码。

**[low] `wiki_lint.py` `_build_maintenance_queue` — 排序稳定性**

`sorted(key=(health_score, -error_count))`：同分同 error 数的页面顺序依赖 dict 插入序（Python 3.7+ 稳定），可接受。但 `by_severity` 里未知 severity（如未来新增）会 KeyError——`entry["by_severity"][sev] = entry["by_severity"].get(sev, 0) + 1` 用了 `.get` 防御，但排序 key 只用 error，未知 severity 不影响排序。无实际问题。

**[low] `doc_writer.py` — `summary` 参数对非 module 页静默忽略**

`if module_summary is not None and page_type == "module"`：宿主对 concept/query 页误传 summary 会被静默丢弃。**建议**：返回值加个提示字段（如 `summary_ignored_reason`），或至少在文档注释里说明。非阻塞。

**[low] `prompt_template.py` `_format_dependency_summaries` — 空 entries 列表**

`dependency_summaries = {"ModuleA": []}`（有 key 但空列表）时，`lines` 为空，返回降级文案——正确。但 `for entry in entries` 若 entries 是 None 会 TypeError。调用方（`_build_dependency_summaries`）保证非 None，防御性可接受。

### 📄 数据文件（4 个，无代码风险）

- `repowiki/.meta/change_plan.json`、`first_module_tree.json`、`page_manifest.json`：上一会话 analyze_repo 重生成的产物，非本次改动；
- `repowiki/schema.yaml`：同上，480/480 是全文件重写（时间戳更新），内容实质未变。

## 汇总

| 指标 | 值 |
|---|---|
| total_files | 12 |
| reviewed_files | 12 |
| skipped_files | 0 |
| coverage_rate | 100% |
| Critical/High | 0 |
| Medium | 2 |
| Low | 3 |

**总评**：实现质量良好，架构契约（best-effort 降级、只读 lint、同源依赖数据）全部保持。两个 Medium 建议修复（预算检查时序 + 归属语义注释），三个 Low 可选。

要修复这两个 Medium 问题吗？
user: 修复
assistant: 修复两个 Medium 问题。先修预算检查时序（append 前检查 + O(n) 累计）：
assistant: [tool: read_lints · {"paths": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\module_tree.py"}]
assistant: 修第二个 Medium：`_index` 递归的归属语义注释：
assistant: [tool: read_lints · {"paths": "d:\\repos\\CodeWiki-Plus\\codewiki\\mcp\\tools\\module_tree.py"}]
assistant: 两个 Medium 修复完成。重跑 02 票测试验证（预算截断测试会验证新逻辑）：

[tool: execute_command · cmd /c "cd /d d:\repos\CodeWiki-Plus && uv run python -m pytest tests\test_dependency_summary_injection.py tests\test_maintenance_queu…
assistant: 22 项全绿。两个 Medium 修复完成：

1. **预算检查时序**：改为 append 前检查 `total_chars + len(text) > CAP` 则 break，总预算不再被超出（原实现最多超 800 字符），且 O(n²) 的循环内 `sum()` 改为 O(1) 累计；
2. **归属语义注释**：`_index` 的 `comp_to_module` 加注释说明"父模块先遍历胜出（first-walk setdefault），与树的自顶向下展示语义一致"。

三个 Low 按审查报告标注保持现状（非阻塞，防御性已足够）。

[tool: mcp_call_tool · {"serverName": "codewiki", "toolName": "add_task_memory", "arguments": "{\"content\": \"OCR 审查完成（12/12 文件覆盖）：0 Critical/High、2 Medium（已修…
assistant: 修复完成，审查闭环。最终状态：

## OCR 审查 + 修复总结

**审查**：12/12 文件覆盖，0 Critical/High，2 Medium，3 Low。

**已修复（2 Medium）**：
1. `module_tree.py` `_build_dependency_summaries`：总预算检查改为 **append 前判断**（`total_chars + len(text) > CAP` 则 break），6000 字符上限不再被超出，同时把循环内 O(n²) 的 `sum()` 改为 O(1) 累计；
2. `module_tree.py` `_index`：补归属语义注释（组件被父/子模块同时声明时父模块胜出，与树的自顶向下展示语义一致）。

**保持现状（3 Low，非阻塞）**：
- 排序稳定性（Python 3.7+ dict 序稳定，可接受）；
- 非 module 页传 summary 静默忽略（返回值有 `summary_saved` 可供宿主自查）；
- 空 entries 防御（调用方契约保证非 None）。

**验证**：22 项单测全绿（含预算截断边界测试）。

02/03 票的完整交付链已闭环：设计定案 → 实现 → 单测 → OCR 审查 → Medium 修复 → 回归验证。这批改动可以提交了——需要我起草 commit 吗？
user: 提交 推送
