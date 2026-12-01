---
type: Scenario
title: 对话蒸馏管线与raw暂存区
description: 蒸馏三模式汇聚点、distilled_file 侧通道、L0 链接优先零索引、Mode C 实操与冲突裁决、标题 Jaccard 盲区
tags:
- CodeWiki-Plus
generated:
  by: codewiki/5.17.1
  at: '2026-12-01T00:00:00+00:00'
stale_after: '2027-03-01'
aliases:
- 对话蒸馏管线与raw暂存区
status: stable
metadata:
  summary: 补入中文标题 Jaccard 盲区、子集降级区间、noop 处置、合并语义、confirm 实名、session 溯源、采集脱敏收口
  heat: 7
  confidence_level: weak
  source_notes:
  - notes/2026-09-05-蒸馏-subagent-自报的笔记状态不可信需用-get-task-context-的-related-notes-状态.md
  - notes/2026-09-07-mode-c-补蒸馏实操教训submit-空转先重试弱冲突多为误报按-store-裁决重提必须带完整正文.md
  - notes/2026-08-19-l0-对话归档采用链接优先零索引设计.md
  - notes/2026-08-25-mcp-参数长度受限时蒸馏-submit-走文件侧通道python-脚本直接调-handle-distill-conve.md
  - notes/2026-08-25-蒸馏时无知识密度的对话也提交空结果否则-raw-无法归档清理.md
  - notes/2026-09-07-tool-digest-两级消化机制tool-use-保留一行tool-result-仅留疑似错误前提是-content.md
  - notes/2026-09-10-capture-conversation-落盘前先-digest-blocks历史成功步骤永久丢失不可重放.md
  - notes/2026-09-10-编辑类工具调用须整块丢弃tier-1b且仅丢结果行会让结果块丢失工具归属.md
  - notes/2026-09-10-知识管线三类静默降级开放命名空间用白名单候选按文件名排序被截断schema-与-handler-契约不同步.md
  - notes/2026-09-18-中文标题按空白切分整题单-token标题-jaccard-恒为-0-从未进过弱冲突带.md
  - notes/2026-09-18-子集标题降级规则真子集即降级会被反例证伪0608-才是歧义简写区间.md
  - notes/2026-09-19-蒸馏-submit-返回-noopraw-被并行流程抢先处理时的正确处置.md
  - notes/2026-09-18-笔记合并语义update-替换正文会把-stable-笔记降回-draft-需重新确认merge-追加章节保持-stab.md
  - notes/2026-09-19-confirm-note-必须用实际落盘文件名中文长标题截断会导致文件名不匹配报错.md
  - notes/2026-09-18-蒸馏笔记-sessionid-溯源链补全note-session-task-三级可查ingest-note-新增-sou.md
  - notes/2026-09-11-对话采集会把密钥写进随代码版本化的-repowiki脱敏收口在-tool-digestdigest-blocks-与-c.md
---
## 工作场景
`distill_conversation` 蒸馏管线与 `repowiki/raw/` 暂存区生命周期，含委托 subagent 补蒸馏的结果验收。适用于改蒸馏逻辑、排查 raw 去向、宿主 agent 执行 Mode C 批量蒸馏、对话归档与溯源设计。

## 适用条件
给蒸馏产物加逻辑、写 raw 相关测试、Mode C 多文件蒸馏、验收 subagent 蒸馏结果、处理笔记冲突与确认。

## 核心 SOP
1. 给蒸馏产物加逻辑只改 `_process_llm_output` 一处：A/B/C 三模式都汇聚到这里。
2. raw 去向两条路径：`no_knowledge`（notes=[]）按设计直接删除；`keep_raw=true` 是唯一保留途径。
3. Mode C 多文件蒸馏纪律：逐文件读 → submit 落盘 → 立即触发上下文压缩 → 下一个文件。
4. **MCP 参数长度受限走 `distilled_file` 侧通道**：先把蒸馏 JSON 写入 `repowiki/raw/.distill-*.json`，submit 只传小路径。
5. 无知识密度的对话也提交空结果让工具走归档清理，否则 raw 一直滞留。
6. **L0 归档链接优先、零索引**：蒸馏成功搬家到 `repowiki/conversations/`，归档层不建 BM25 索引；命中时经 `metadata.source_ref` 按需回读。
7. **subagent 回报的落盘状态一律当线索**：用 `get_task_context` 的 `related_notes[].status` 或直接读 frontmatter 复核；draft 未 confirm 前只读参考，直接采信即构成静默确认。
8. **Mode C 实操**：submit 返回 `missing_result` 且 `notes_created=0` 先原样重试一次；`conflicts_pending` 多为 BM25 词面误报，逐条核对后 `dedup_action=store`，**重提必须带完整笔记正文**（否则草稿正文被裁决说明覆盖）。
9. **submit 返回 noop = raw 已被并行流程抢先处理**：不绕过强行提交（破坏归档一致性）；提取结果暂存后下轮再判。
10. **标题 Jaccard 对纯中文恒为 0**：`_title_tokens` 按空白切分，中文整题单 token——纯中文标题从未进过弱冲突带；子集降级区间定为 [0.6,0.8)（真子集即降级会被反例证伪）。
11. **笔记合并语义**：`dedup_action=update` 替换正文会把 stable 降回 draft 须重新确认；`merge` 追加章节保持 stable。
12. **confirm_note 必须用实际落盘文件名**：中文长标题经 slug 化/截断后不可人工预测，先 search_file 查实际名再确认。
13. **蒸馏笔记 sessionId 溯源链**：note → session → task 三级可查（ingest_note 的 source_session 参数）。
14. **蒸馏提取纪律（ADR-0012）**：每条 note 必带 rationale；NEVER compute——只记对话中明说的数字与结论。
15. **采集层信息丢失不可重放**：capture 落盘前先 digest_blocks，成功结果早已被丢弃——改 tool_digest 只对未来对话有效。
16. **编辑类工具调用整块丢弃（Tier 1b）**：replace_in_file 等进 `_LOW_SIGNAL_TOOL_NAMES`，调用行+结果行整块丢弃；仅丢结果行（Tier 2）会让结果块丢失工具归属。
17. **采集脱敏收口**：密钥可能被原样采进随代码版本化的 repowiki（uv publish 命令带 token 原文），脱敏统一收口在 tool_digest.digest_blocks 与 capture_conversation._extract_transcript 两条采集路径调用 stdlib-only 的 secret_redact。

## 判断逻辑
- 借鉴外部记忆管线：借分层不借 LLM、借模式不借 hook、借粒度不借无闸门。
- 归档不进索引 → 无全量重建成本与检索噪音；对话是低信噪比文档，混入默认检索会挤掉高价值结果。
- `dedup_action` 只解决与候选笔记的重复冲突，与 draft→confirm 确认闸门无关。

## 禁忌与反模式
- 不要把「宿主 agent 上下文撑满」当成「蒸馏 LLM 窗口问题」去解。
- 不要断言 `no_knowledge` 的 raw 被保留。
- submit **超时**后不盲目重试（不幂等，会重复写入与字节交错）；返回 `missing_result` 才是「未执行」可重试。
- 不要把 subagent 自报的「已入库/已生效」直接转述给用户。
- **distilled 内联形状必须是 `{conversation_id: {notes, memories}}`**：裸 `{notes}` + conversation_id 参数会报 missing_result 且不报参数错误（文件侧通道支持裸形状，内联不支持）。

## 关键事实依据
- `_distill_one` 每文件一次 LLM 调用，文件间不共享上下文。
- 基准：1000 条对话倒排查询 82ms，但全量重建成本线性增长。
- 实测：worker 报 3 条 `ingested`，实际 frontmatter 全为 `draft`。
