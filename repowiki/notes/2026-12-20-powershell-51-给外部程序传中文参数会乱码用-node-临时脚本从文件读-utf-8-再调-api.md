---
type: pitfall
title: PowerShell 5.1 给外部程序传中文参数会乱码：用 Node 临时脚本从文件读 UTF-8 再调 API
tags:
- pitfall
- powershell
metadata:
  date: 2026-12-20
  confidence_level: weak
  source_session: ba50a367cc714dfbbf504860f212b323
  severity: medium
  source_ref: conversations/conv-https-github.com-KKKKhazix-khazix-skills-安装该项目涉及的技能-dfba05.md
  scene: IMA 笔记推送
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.4
  at: 2026-12-20 11:00:09+00:00
stale_after: '2027-06-18'
origin: conversation
verified:
- by: human:wangbao
  at: '2026-12-20T11:11:48Z'
---

## Background

向 IMA 知识库推送中文 Markdown 笔记（docs/编码经验沉淀与任务记忆_横纵分析报告.md）时，若直接在 PowerShell 5.1 命令行把中文内容作为 body 参数传给 ima_api.cjs（[Node](../../codewiki/src/be/dependency_analyzer/models/core.py) 脚本，从 argv 读 body），中文会被 GBK 破坏。

## Root cause

Windows PowerShell 5.1 向外部程序传参走系统 ANSI 代码页（GBK），而 [Node](../../codewiki/src/be/dependency_analyzer/models/core.py) 按 UTF-8 解析 argv——中文在命令行边界被静默破坏，且表面「推送成功」。

## 正确做法

不让中文内容经过命令行：写临时 [Node](../../codewiki/src/be/dependency_analyzer/models/core.py) 包装脚本，用 fs.readFileSync(path, 'utf-8') 从文件读内容，require ima_api.cjs 直接调用其导出的 imaApi()，内容全程在 [Node](../../codewiki/src/be/dependency_analyzer/models/core.py) 进程内传递；文件路径作为 argv 传入可行。推送后回读验证无乱码，再清理临时脚本。本次实测：报告 14961 字符完整落库（IMA note_id 7537490386767506），Markdown 格式（content_format: 1）保留标题/表格/引用结构。

同族案例：notes/2026-11-26-windows-临时-python-脚本含中文经-temp-执行后输出乱码pr-正文被-gbk-破坏须用-u-转义纯-a.md 覆盖脚本文件内容边界（\u 转义纯 ASCII 源码）；本笔记覆盖 argv 传参边界（文件读取包装），两者互补。

## Rationale

中文/结构化文本经 shell 中间层会静默损坏——与 Team Doctrine「不把中文/结构化文本交给 shell 中间层：一律落文件或用精确 subprocess」一致，本笔记是该原则在 IMA 推送场景的实证。
