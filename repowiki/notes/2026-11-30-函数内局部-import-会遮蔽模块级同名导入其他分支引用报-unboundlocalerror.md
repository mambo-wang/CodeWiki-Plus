---
type: pitfall
title: 函数内局部 import 会遮蔽模块级同名导入：其他分支引用报 UnboundLocalError
tags:
- pitfall
- unboundlocalerror
metadata:
  date: 2026-11-30
  confidence_level: weak
  task_id: 他山之石
  source_session: c52f36152f364b0f9c4c6d03f6d62790
  related_modules:
  - prompt_server
  severity: medium
  source_ref: conversations/conv-@command-open-code-review-delegate-拉取最新代码并review最近一次提交-6b25d2.md
  scene: Python 热修复
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.0
  at: 2026-11-30 12:29:08+00:00
stale_after: '2027-05-30'
origin: conversation
verified:
- by: human:iamwangbao-163-com
  at: '2026-12-01T02:11:45Z'
---

## Background

修复 `prompt_server.py` 的 output_dir 定位缺陷时，在函数内某分支加了 `from pathlib import Path`（局部导入），而模块顶部第 13 行已有同名导入。结果 else 分支引用 `Path` 时报 UnboundLocalError——局部导入使 `Path` 成为函数级局部变量，整个函数所有分支共享这个局部命名。

## Root cause

Python 的名字作用域以函数为单位：函数内任何位置对名字的赋值（import 也是赋值）都会使该名字在整个函数内变为局部，其他分支在赋值语句之前引用即 UnboundLocalError，即使模块级已有同名全局。

## 正确做法

模块顶部已有导入时，函数内不要再加同名局部导入；发现 UnboundLocalError 且名字在模块级明明有导入时，先搜函数体内是否有局部 import/赋值遮蔽。

## Rationale

这是修复过程中真实引入又当场修掉的 bug（OKF 重跑暴露）；热修代码时顺手加局部 import 是高频动作，值得作为独立 pitfall 防复发。
