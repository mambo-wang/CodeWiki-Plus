---
type: pitfall
title: P0 扫描件闸门未覆盖 empty_output：空文本层 PDF 绕过闸门静默导入，A/B 处置待决策
tags:
- pitfall
metadata:
  date: 2026-12-21
  confidence_level: weak
  task_id: 他山之石
  source_session: eb5b46ecbba34a92b4e0e1e6c651ac72
  related_modules:
  - source_ingest
  severity: medium
  source_ref: conversations/conv-https-github.com-RCliang-knowledge-wiki-se-调研这个项目的实现原理和工作流程，-6f4e07.md
  scene: 文档导入诚实性增强实施后评审
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.4
  at: 2026-12-21 06:55:19+00:00
stale_after: '2027-06-19'
origin: conversation
verified:
- by: human:iamwangbao-163-com
  at: '2026-12-21T08:12:19Z'
source_conversations: ['conversations/conv-发布-5.17.5版本-@command-windows-python-release.md']

---

## Background

文档导入诚实性增强 P0（扫描件 PDF 闸门）实施并通过首轮 code review 三项修复后，用 open-code-review-delegate（OCR）对本地变更做第二轮评审，发现一个 Medium 级覆盖缺口。

## 问题

`source_ingest.py` 的扫描件闸门只拦截「文本量低但非空」的 PDF（`_MIN_PDF_CHARS_PER_PAGE = 40` 判据）。文本层**完全为空**的扫描件走 `convert_error="empty_output"` 提前返回路径（`source_ingest.py:372-374` 一带），不触发闸门，仍然静默导入且无 sidecar——而这正是设计方案 5.1 节动机所描述的场景（「扫描件得到空文本，convert_error=empty_output 仅记 registry 字段，导入静默成功」）。

## 处置选项（截至该轮评审结束尚未定案，由用户决策）

- **方案 A**：empty_output 的 PDF 也走 scan gate（`pages` 可读时）——完整覆盖设计动机，但改变既有 fail-open 行为，`test_source_convert.py` 有对应既有测试须同步修改；且空文本 PDF 也可能是损坏文件而非扫描件。
- **方案 B**：保持现状，返回体在 `convert_error=empty_output` 时附加提示语——轻量，不拦导入。

## Rationale

这是已实施代码的已知覆盖缺口 + 未决决策，后续接手修复或再评审的人需要完整上下文；A/B 的权衡（fail-open 行为变更成本 vs 提示语轻量兜底）是同类「检测闸门覆盖边界」问题的可复用分析框架。与既有裁决笔记（`notes/2026-12-20-文档导入诚实性增强-p0-p3-借鉴裁决….md`，讲设计决策）互补不重复：本笔记讲实施后发现的覆盖缺口。

## 关联

实施与修复上下文见 `notes/2026-12-21-p0-p3-文档导入诚实性增强实施落地两处偏离原裁决p1-复用-inject-okf-frontmatterp2-只加.md`（P0 判据、allow_scan 同意令牌机制均在其中）。

## empty_output 扫描件缺口处置已决策选 B：保持 fail-open 仅附加 convert_hint 提示语

> 合并自蒸馏候选：empty_output 扫描件缺口处置已决策选 B：保持 fail-open 仅附加 convert_hint 提示语

## 决策落定（2026-12-21，v5.17.5 发布会话）：选 B

上文「处置选项」遗留的 A/B 决策已由用户定案：**方案 B**——保持 fail-open 现状，仅给 `empty_output` 路径附加提示语，不改既有行为。方案 A（empty_output 的 PDF 也走 scan gate）被否决：虽覆盖完整，但要改既有 fail-open 行为并同步改 `test_source_convert.py` 既有测试，且空文本 PDF 也可能是损坏文件而非扫描件。

### 实施（提交 ccd79f6，位于 v5.17.5 tag 之后，属下一版本内容）

- `codewiki/mcp/tools/source_ingest.py` 的 `_convert_to_markdown` empty_output 分支在 PDF 时于返回体附加 `convert_hint`——提示可能是扫描件、已按 fail-open 导入、依赖此源前建议先 OCR；非 PDF 保持原行为。
- `tests/test_source_honesty.py` 新增 2 用例（PDF 带 hint / 非 PDF 无 hint），聚焦测试 25 passed，ruff 全过。

### Rationale

B 方案零行为变更，提示语即可满足「导入方知情」诉求，风险最小。本笔记标题中的「A/B 处置待决策」状态已终结，评审时可更新标题为已决策。
