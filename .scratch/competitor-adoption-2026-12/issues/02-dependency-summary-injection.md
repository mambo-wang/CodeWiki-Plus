---
id: 02
title: 依赖摘要注入：模块文档生成时引用依赖模块的已生成摘要
status: implemented
claimed: 2026-12-03
resolved: 2026-12-03
implemented: 2026-12-04
created: 2026-12-03
map: competitor-adoption-2026-12
---

## Implementation（2026-12-04 完成）

- `codewiki/src/config.py`：`MODULE_SUMMARIES_FILENAME = "module_summaries.json"`
- `codewiki/mcp/tools/module_tree.py`：`_load_module_summaries`（缺失/损坏降级空表）+ `_build_dependency_summaries`（组件 depends_on + 模块树归属聚合，单模块 800 / 总 6000 字符预算，名称规范化 lower+空格转下划线）；`get_processing_order` 返回加 `dependency_summaries` 字段
- `codewiki/mcp/tools/doc_writer.py`：`write_doc_file` 加 `summary` 参数（仅 module 页生效），`_save_module_summary` 原子落盘 best-effort
- `codewiki/mcp/registry.py`：write_doc_file schema 加 summary 参数
- `codewiki/src/be/prompt_template.py`：LEAF_SYSTEM_PROMPT WORKFLOW 加 summary 产出指引；USER_PROMPT 加 DEPENDENCY_SUMMARIES 注入块；`format_user_prompt` 加参数 + `_format_dependency_summaries` 渲染
- `codewiki/mcp/tools/prompt_server.py`：get_prompt("user") 分支透传 dependency_summaries
- 测试：`tests/test_dependency_summary_injection.py` 14 项（round-trip、降级、预算截断、名称规范化、children 遍历、自依赖排除）

## Problem

模块文档生成是宿主 LLM 驱动（工具返回 prompt、宿主执行），按 processing_order 串行处理。现状是父模块拿子模块 docs，但兄弟/跨分支模块间没有摘要共享——写 A 模块文档时看不到它依赖的 B 模块已生成的摘要，跨模块 API 的描述口径不一致。

## Context

- 处理顺序：`codewiki/src/be/documentation_generator.py` 的 `get_processing_order`（拓扑排序）
- 竞品参照：AutoDocs `ingestion/src/ai_analysis/parallel_summaries.py:49-82`（SCC 缩点 + 拓扑分层 + 依赖摘要注入）
- 相关既有能力：`get_processing_order` MCP 工具已存在（返回模块处理顺序）

## Approach（2026-12-03 定案）

五问裁决（用户确认"按推荐"）：

1. **摘要来源 = 管线产物**：`generate_module_documentation` 产出契约加 summary 字段（2-3 句 API 语义摘要），落盘 `.meta/module_summaries.json`。不从文档第一段提取（漂移风险），不依赖文档被手改。
2. **注入协议 = 工具内组装 + 缺失降级**：`generate_module_documentation` 组装 prompt 时读 `.meta/module_summaries.json`，命中依赖模块则内联其摘要（带预算截断），未命中则降级为仅 crosslinks（现状）。渐进增强、零破坏。
3. **token 预算 = 双限**：单模块摘要 ≤200 token，总预算 ≤1500 token；超出时按 processing_order 中依赖模块的拓扑距离排序截断（近依赖优先）。
4. **循环依赖 = 已生成部分注入**：串行处理下先生成的摘要自然可被后生成者引用，环内后生成者拿到先生成者摘要。复用缺失降级机制，零额外代码。
5. **生成契约 = 返回值加字段 + prompts 指引**：工具返回 prompt 时说明"生成文档后请提取 2-3 句 API 摘要填入 summary 字段"；`save_module_documentation` 接收 summary 字段并落盘 `.meta/module_summaries.json`。零额外往返、契约自描述。

## Out of scope

宿主导并行（05 票）；SCIP 符号绑定；摘要的手工编辑入口（先只做管线产物）。

## Acceptance

1. `generate_module_documentation` 的 prompt 内联依赖模块摘要（有预算控制），摘要缺失时降级为 crosslinks-only 且行为不变；
2. `.meta/module_summaries.json` 随文档生成落盘，`save_module_documentation` 接收并持久化 summary 字段；
3. 循环依赖模块（同 SCC）先生成者摘要可被后生成者引用（fixture 验证）；
4. 既有测试全绿；生成质量对比有记录（改前/改后同一模块文档对比）。
