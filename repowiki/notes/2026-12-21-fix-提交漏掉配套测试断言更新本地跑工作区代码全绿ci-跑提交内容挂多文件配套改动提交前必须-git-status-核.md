---
type: lesson
title: "fix 提交漏掉配套测试断言更新：本地跑工作区代码全绿、CI 跑提交内容挂——多文件配套改动提交前必须 git status 核对"
tags: ["lesson"]
metadata:
  date: 2026-12-21
  confidence_level: weak
  task_id: 发版本
  source_session: "f782d4b0d9f84b92ba3752a8608e7fb5"
  related_modules: ["tests", "source_ingest"]
  severity: medium
  source_ref: "conversations/conv-发布-5.17.5版本-@command-windows-python-release.md"
  scene: "发布流程 CI 闸门"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.5, at: 2026-12-21T11:14:19Z }
stale_after: 2027-06-19
origin: conversation

---

## 现象

v5.17.5 发布 PR 的第二次 CI 失败：`test_source_convert.py::test_convertible_suffixes` 断言旧格式集。本地过、CI 挂。

## 根因

P0-P3 文档导入诚实性增强的 fix 提交（dbd06b7）只 add 了 `codewiki/mcp/registry.py`、`codewiki/mcp/tools/source_ingest.py`、`tests/test_source_honesty.py` 三个文件，而 `tests/test_source_convert.py` 中配合 pptx/msg 扩展的断言更新留在工作区没进提交。本地测试跑的是工作区代码（含未提交改动）所以绿；CI checkout 的是提交内容，断言旧格式集失败。

## 修复

补提交 d66f0b2（`fix(tests): sync test_convertible_suffixes with pptx/msg`）后 CI 全绿。

## Rationale

本地测试绿验证的是「工作区状态」，CI 验证的是「提交状态」——存在未提交改动时两者并不等价。多文件配套改动（源码 + 多个测试文件）提交前必须 `git status --short` 核对相关文件是否全部纳入。与《发版时 tag 区间无新提交：发布内容可能在未提交的工作区改动里，提交只 add 具体文件》互补：那条讲发现未提交的发布内容，本条讲「只 add 具体文件」的反面坑——漏 add 配套文件。
