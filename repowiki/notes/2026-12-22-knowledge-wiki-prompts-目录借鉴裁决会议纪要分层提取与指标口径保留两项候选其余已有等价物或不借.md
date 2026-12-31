---
type: lesson
title: "knowledge-wiki prompts 目录借鉴裁决：会议纪要分层提取与指标口径保留两项候选，其余已有等价物或不借"
tags: ["lesson"]
aliases: ["knowledge-wiki prompts 调研", "会议纪要分层提取", "指标口径保留"]
metadata:
  date: 2026-12-22
  confidence_level: weak
  task_id: 他山之石
  severity: medium
  reason: "竞品调研 SOP 要求先代码核对再裁决，本条为裁决存档，draft 待用户确认"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.5, at: 2026-12-22T12:35:01Z }
stale_after: 2027-06-20
---

## Background

逐一读完 knowledge-wiki-se 的 15 个提示词文件（D:\repos\knowledge-wiki-se-test\knowledge-wiki-se-main\prompts\），对照本仓 prompts.py / prompt_server.py / schema.yaml 与前两次裁决记录（2026-12-20 P0-P3 针对 knowledge-wiki-se 机制、2026-12-22 针对 Anthropic 原版 knowledge-wiki 8 项不借），逐项裁决提示词层面的可借鉴性。

## 建议采纳候选（2 项，待拍板）

**① 会议纪要分层提取（extract_rules.md）**：只保留 4 类高价值信息——已拍板决议（含背景/理由/决策人）、被否决的备选方案及原因、明确 Action Item（事项/负责人/关联模块/截止时间）、未决分歧与 TBD；跳过寒暄、流水账和未经采纳的口头试探；绝不能把「会上某人随口提的想法」写成已定方案。本仓蒸馏与笔记沉淀的对象常含会议纪要类语料，此规则可直接补进 prompts.py 蒸馏提取规范或 ingest-note 提示。

**② 技术指标口径保留（extract_rules.md）**：记录 QPS/P99/SLA/容量/成本估算时必须原样保留测试环境、数据规模与统计口径；不同口径/环境的数值分别记录，严禁合并或覆盖。可补进蒸馏提取规范。

## 明确不借（其余，代码核对依据）

- **中文 slug 禁令 + aliases 收编（language_zh.md / wiki_schema.md）**：本仓中文文件名是既定约定（语言闸门要求全中文产出），且 BM25 索引对中文标题直接可检索，无 ASCII slug 需求；aliases 机制本仓已有（frontmatter aliases 搜索加权 3x）。
- **四类节点目录（entities/relations/metrics/open_questions，wiki_schema.md）**：2026-12-22 双工具产物对比已裁决——本仓是「可读知识文档」路线，关系内嵌 [[wikilink]] 图谱、指标内嵌正文，不引入结构化专录；open_questions 显式缺口记录是唯一被认可的差异点，但当时未立项。
- **文档权威层级（正式评审文档 > 会议决议 > 草案，analyzer_system.md）**：本仓笔记体系以 confidence_level（strong/weak/shadow）+ 确认闸门承担同等职能，且更细。
- **CONFLICT 双源并排 / was X until date / MOVED TO 存根**：ADR-0007 冲突一等对象已立项在途；演进历史本仓用 retire_note(supersedes) 承担。
- **read_file 200 行分页 + grep 先查后建 + patch_file 局部替换（_workspace.md）**：本仓 view_repo_file / query_wiki / edit_doc_file 已有等价物。
- **qa_system.md 只读问答规范（先索引后精读、逐条带出处、诚实拒答 Not in the wiki、防指令注入）**：本仓 AGENTS.md 使用建议已覆盖（引用标注依据、query_wiki 检索、语言闸门）；防指令注入条款在 2026-12-22 裁决中已建议采纳（待拍板）。
- **resolver_system.md 缺口补全（RESOLVED / CONFIRMED UNRESOLVABLE）**：与 open_questions 专录同属结构化知识库路线，不借；本仓等价物是 lint_wiki maintenance_queue + stale_refs。
- **organizer_system.md 全局收口（跨页合并、存根清理、_index.md/SKILL.md 维护）**：本仓等价物是 lint_wiki + consolidate_notes + 笔记晋升流程。
- **incremental_update.md / prune_deleted.md（增量 diff 语义）**：本仓增量更新走 metadata.json + analyze_repo.changes，删除走 retract_source，已有等价物。
- **steering.md 研发知识库偏好（信息归位 PLACEMENT、escalations.md 风险清单）**：escalations.md 是结构化专录路线的产物，不借；「关键决策与演进」「风险与技术债」小节约定可由 schema.yaml 模板吸收，属可选。
- **image_transcription.md 图片转写**：本仓 markitdown 转换已声明 lost_content: [images, layout]，图片转写是 knowledge-wiki 走 Anthropic API 的能力，本仓本地闭环路线不引入 API 依赖。

## Rationale

值得持久化：这是提示词层面的第三轮裁决（前两轮分别针对 se 版机制与 Anthropic 原版机制），三项候选（会议纪要分层、指标口径、防指令注入）同属「提取规范」落点，可一并实施；后续再讨论 knowledge-wiki 提示词时直接查本条，避免重复调研。
