---
type: lesson
title: GitHub 搜 openviking 查无此项目：真身是 volcengine/OpenViking，先查本仓既有调研再下结论
tags:
- github
- lesson
- openviking
- tencentcloud
metadata:
  date: 2026-12-20
  confidence_level: weak
  source_session: ba50a367cc714dfbbf504860f212b323
  severity: medium
  source_ref: conversations/conv-https-github.com-KKKKhazix-khazix-skills-安装该项目涉及的技能-dfba05.md
  scene: 竞品调研
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.4
  at: 2026-12-20 11:00:28+00:00
stale_after: '2027-06-18'
origin: conversation
verified:
- by: human:wangbao
  at: '2026-12-20T11:11:57Z'
---

## Background

做「编码经验沉淀/任务记忆」竞品调研时，按记忆中的名字 openviking 在 GitHub 搜索（多种拼法、org 猜测、PyPI/npm）全部查无此项目，一度准备在报告中写「查无此项目」。

## 结论

openviking 真身是 volcengine/OpenViking（火山引擎，AGPLv3「AI Agent 上下文数据库」）——项目名记对了但 org 归属记错，按错误 org 搜就是 404。且本仓 docs/OpenViking-调研与借鉴分析.md 早在 2026-08 已做深度调研，docs/TencentDB-Agent-Memory-记忆提取机制分析.md 也在。

## 正确做法

外部搜索判「项目不存在」前，先搜本仓 docs/ 与 repowiki/ 既有调研资产；竞品名搜不到时，尝试大厂 org 前缀（volcengine/TencentCloud 等）拼全名验证。

## Rationale

「查无此项目」若基于单一搜索渠道会误判——本地知识库资产优先于外部搜索；本仓对主要竞品已有源码级调研沉淀，重复外部取证前先查本地是更优路径。
