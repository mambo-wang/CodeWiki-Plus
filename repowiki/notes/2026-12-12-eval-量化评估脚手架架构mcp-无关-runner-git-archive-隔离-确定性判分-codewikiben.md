---
type: decision
title: "eval/ 量化评估脚手架架构：MCP 无关 runner + git archive 隔离 + 确定性判分 + CodeWikiBench 对齐"
tags: ["codewikibench", "decision"]
metadata:
  date: 2026-12-12
  confidence_level: weak
  source_session: "58f39efb-b99e-8f90-acd1-f29e7cb9f145"
  related_modules: ["eval-scaffold", "mcp-tools"]
  severity: medium
  source_ref: "conversations/conv-在-D-repos-CodeWiki-Plus-仓库中搭建一套量化评估-codewiki-MCP-作用的实验脚手架。只新.md"
  scene: "评测与实验设计"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.4, at: 2026-12-12T11:27:48Z }
stale_after: 2027-12-12
origin: conversation

---

## Background

为量化评估「挂载 codewiki MCP vs 未挂载」对任务完成度的影响，在 `eval/` 独立目录搭建了 A/B 对比实验脚手架（不修改仓库源码），并对齐 CodeWikiBench 的任务分类与评分维度。

## Decision（架构设计）

- **MCP 无关的 runner**：分组（groups）是任意执行器命令，脚本只负责调度、记录、分组，不假设能自行开关 MCP——MCP 开关由外部 agent 客户端控制。
- **隔离用 `git archive` 快照**：从源仓导出时排除 `eval/` 与 `.qoder/`，防止隐藏答案（任务卡验收标准）与 MCP 配置泄漏到被测会话。
- **确定性判分**：定位类比对标准答案路径；修复类执行任务卡指定的测试命令 + 回归检查；新增类跑隐藏检查脚本；可选外接 LLM judge 钩子。评分用加权 rubric（0-1 与 0-100），带 `pass_threshold`。
- **任务卡四分类**（对齐 CodeWikiBench）：locate（定位文件）/ understand（理解机制，关键词组判分）/ fix（修复注入缺陷）/ add（新增 API）。8 条示例任务卡全部基于本仓真实代码（registry、BM25、task-memory 分层、compaction 阈值、secret redaction、truncate_middle、list_note_types）。
- **缺陷注入用精确替换**：`eval/checks/mutations.py` 定义 old/new 精确锚点（要求唯一匹配），apply/revert 可逆，不触碰原始源码。
- **统计分析**：按 (task_id, repeat) 配对算 treatment/baseline 差值，percentile bootstrap 95% CI，W/T/L；产出 summary.json/md、pairs.csv、per_task.csv。

## 验证

Demo 验证：A 组（正确答案）8 任务全过 100 分，B 组（错误答案）19.79 分 0% 成功，配对差 +80.21，CI [+70.84, +91.67]。明确标注这是占位执行器的演示数据，不是真实证据。

## 位置

`eval/` 目录：`run_batch.py`（调度）、`judge.py`（判分）、`analyze.py`（统计）、`tasks/*.yaml`（任务卡）、`checks/`（隐藏检查与 mutations）、`executors/placeholder.py`（演示执行器）、`config.example.yaml`、`README.md`。
