---
type: decision
title: 文档导入诚实性增强 P0-P3 借鉴裁决：扫描件 PDF 闸门、sidecar 溯源、白名单扩容、citation 反查（修正既有报告证伪结论）
tags:
- decision
metadata:
  date: 2026-12-20
  confidence_level: weak
  task_id: 他山之石
  source_session: eb5b46ecbba34a92b4e0e1e6c651ac72
  related_modules:
  - source_ingest
  severity: medium
  source_ref: conversations/conv-https-github.com-RCliang-knowledge-wiki-se-调研这个项目的实现原理和工作流程，.md
  scene: 竞品调研/文档导入
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.4
  at: 2026-12-20 11:04:07+00:00
stale_after: '2027-12-20'
origin: conversation
verified:
- by: human:wangbao
  at: '2026-12-20T11:11:43Z'
---

## Background

针对「文档导入功能是否可参考 knowledge-wiki-se 优化」做专项对比。发现既有调研报告（docs/knowledge-wiki-se-调研报告-2026-12.md，2026-12-08）把「多格式文档预处理」证伪的理由（「我们分析代码仓库，不消费 Office 语料」）与 source_ingest.py 实际支持 PDF/DOCX/XLSX 导入矛盾——该条已在报告中原地修正并补充第 5 节专项对比。这是「竞品借鉴票实施前先代码核对」（notes/2026-12-05-竞品借鉴票实施前先代码核对真实案例复评lite-模式与跨模块传播两票被证伪.md）原则的又一实证：报告结论与代码事实冲突时以代码为准。

## 代码核对事实（实测确认）

- markitdown[all] 已装 pptx/eml/html 等转换器，但 source_ingest.py 的 _CONVERTIBLE_SUFFIXES = {".pdf", ".docx", ".xlsx"} 只放行 3 种
- markitdown 只读 PDF 文本层：扫描件得到空文本仍报「导入成功」，convert_error 只躺 registry，Agent 无感知
- xxx.converted.md sidecar 目前是裸文本无 frontmatter，Agent 分不清「原文如此」与「转换丢失」
- .html 已走 _TEXT_SUFFIXES 直读通道，加白名单只会产生冗余 sidecar

## Decision（四项借鉴，设计方案落盘 docs/文档导入诚实性增强设计方案-P0至P3四项.md）

- P0 扫描件 PDF 闸门（0.5d）：40 字/页判据（pypdf 读页数，markitdown 既有依赖零新增），命中返回 status: scan_suspected + requires_user_confirmation，仿 version-sibling 门交互——不落盘、由宿主问询，用户确认后以 allow_scan=True 放行
- P1 sidecar 溯源 frontmatter（0.5d）：注入 convert_status: ok|partial|failed + lost_content + convert_note，让 Agent 直读成色；写入点收敛在 sidecar 落盘处，不触碰 notes 的 5-writer 约束
- P2 白名单扩容（0.25d）：.pptx/.eml/.msg 加入 _CONVERTIBLE_SUFFIXES；需同步 registry.py:1763 工具描述
- P3 citation 反查（1d）：新增 _find_citing_pages grep [^src:name]，两个触发点——retract_source(remove_refs) 清理前快照统计、overwrite 顶替旧版时——返回 affected_pages 提示宿主复核；只提供受影响面事实，不自动重写（LLM 外置，重写权在宿主）

不借鉴：视觉模型图片转写（与 LLM 外置架构冲突，P0 已覆盖主要风险）、token 分批打包（为内置 LLM 设计）。

## 正交性核对（写方案前已查证）

P3 与新鲜度机制不重叠——新鲜度是 stale_after 时间性复核，P3 是源变更事件性传播；与 index_freshness（索引-磁盘一致性）也无关。

## Rationale

四项均针对「导入成功≠内容可信」的诚实性缺口，P0/P1 纯本地零依赖，合计约 2.25 人日。排期建议（P2 立即做，P0/P1/P3 随 OKF v0.2 backlog）为方案内建议，backlog 采纳状态待确认。
