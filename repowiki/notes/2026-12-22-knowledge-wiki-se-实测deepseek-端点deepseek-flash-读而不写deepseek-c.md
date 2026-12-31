---
type: lesson
title: "knowledge-wiki-se 实测（DeepSeek 端点）：deepseek-flash 读而不写、deepseek-chat 参数截断，--resume 跑通全流程"
tags: ["codewiki", "deepseek", "lesson"]
metadata:
  date: 2026-12-22
  confidence_level: weak
  task_id: 他山之石
  source_session: "ce55f927dc1b433d92b3523f94921c9d"
  related_modules: ["MCP_Tools_SourceIngest"]
  severity: medium
  source_ref: "conversations/conv-https-mp.weixin.qq.com-s-OXkUzyiaploUzVqly3simQ-分析文章里说的-Anth.md"
  scene: "竞品调研"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.5, at: 2026-12-22T04:19:30Z }
stale_after: 2027-06-20
origin: conversation

---

## Background

用 RCliang/knowledge-wiki-se（Anthropic knowledge-wiki 自托管改造版）在 DeepSeek 端点（base_url https://api.deepseek.com）实测导入中文 PDF（FDE 模式行业观察与实践，4.15MB），验证其与 CodeWiki-Plus 的文档导入差异。此前 2026-12-20 的笔记《knowledge-wiki-se 实现原理》是 read-code 口径，本条是实测口径，互补不重复。

## 实测结果

- **deepseek-flash 失败——读而不写**：extractor agent 反复 `list_dir`/`read_file` 共 51 轮，从未调用 `write_file`，跑满 40 步被截断，重试 1 次仍如此，按「跑满步数即失败」中止。这是模型能力问题，不是 knowledge-wiki-se 的 bug。
- **deepseek-chat 部分成功——参数截断**：batch-01 成功写文件；batch-02 连续 3 次「tool arguments unparseable: Unterminated string」——模型生成的 write_file 参数 JSON 因长 content 超 max_tokens 被截断。用 `--resume <run-id>` 从失败批次重试后完成。
- **最终产物合格**：31 个实体页 + 4 目录页 + Git 快照；frontmatter、aliases、行级出处齐全；问答验证通过（「80/95/99 规律」答对，带 `[source: fde-part1]` 出处）。

## 架构事实（实测确认）

knowledge-wiki-se 的 PDF 解析是 **pypdf 抽文本层 + pypdfium2 渲染扫描页 + vision 模型转写图片**，不依赖 Anthropic API——与原版 knowledge-wiki 的「PDF base64 后作为 document block 送 Anthropic Messages API 模型转写」（utilities.py normalize_pdf）路线不同。原版在本环境无 Anthropic 凭据时必然失败。

## 排查方法

- 构建日志经 PowerShell 重定向是 UTF-16 编码，直接读全是乱码，须重新解码分析；
- 判定乱码层级看**磁盘上的批次文件**（事实口径）而非日志层——批次文件中文完全正常（31027 个 CJK 字符）时，问题不在数据在别处。

## Rationale

值得持久化：两个模型坑（弱模型读而不写、长参数 JSON 截断）是 agent 循环实测才暴露的通用现象，换模型跑 agent 流水线时直接对照；PDF 解析路线差异是系列 15 对比文章「格式覆盖」行的实测补强。
