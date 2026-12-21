---
type: workaround
title: hv-analysis 技能在 Windows 出 PDF 被 WeasyPrint 缺 Pango 阻塞：按预案降级 HTML
tags:
- weasyprint
- workaround
metadata:
  date: 2026-12-20
  confidence_level: weak
  source_session: ba50a367cc714dfbbf504860f212b323
  related_modules:
  - MCP_Tools_Analysis
  severity: medium
  source_ref: conversations/conv-https-github.com-KKKKhazix-khazix-skills-安装该项目涉及的技能-dfba05.md
  scene: hv-analysis 技能报告生成
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.4
  at: 2026-12-20 11:00:20+00:00
stale_after: '2027-02-03'
origin: conversation
verified:
- by: human:wangbao
  at: '2026-12-20T11:11:52Z'
---

## Background

用 hv-analysis 技能（~/.agents/skills/hv-analysis）生成横纵分析调研报告后，按技能流程用其脚本把 Markdown 转 PDF。Windows 下 WeasyPrint 依赖的 Pango（libgobject）系统库缺失，import 失败，PDF 转换被卡住。

## Workaround

按技能自带预案降级出 HTML：只依赖 markdown 包（技能 venv 内已装），生成后用浏览器预览验证渲染正常，交付 MD + HTML 双格式，并在交付说明如实标注 PDF 缺失原因。本次实测 MD 33KB / HTML 39KB，尾部完整。

## Recovery

必须出 PDF 时：装 GTK 运行时（Pango/cairo）后重跑同一脚本，或在 WSL/Linux 环境执行。

## Rationale

WeasyPrint 的原生依赖（Pango 等）在 Windows 无系统级安装、pip 装不上，属环境问题而非代码问题；降级 HTML 零成本且可验证，报告核心价值在内容不在载体格式。
