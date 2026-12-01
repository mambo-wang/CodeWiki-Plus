---
type: pitfall
title: safe_write 的 os.replace 在 Windows 遇杀软/索引器短暂锁文件报 WinError 5：加 PermissionError
  短重试
tags:
- permissionerror
- pitfall
- winerror
metadata:
  date: 2026-11-30
  confidence_level: weak
  task_id: 他山之石
  source_session: c52f36152f364b0f9c4c6d03f6d62790
  related_modules:
  - fs
  - cli
  severity: medium
  source_ref: conversations/conv-@command-open-code-review-delegate-拉取最新代码并review最近一次提交-6b25d2.md
  scene: Windows 兼容
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.0
  at: 2026-11-30 12:29:16+00:00
stale_after: '2027-05-30'
origin: conversation
verified:
- by: human:iamwangbao-163-com
  at: '2026-12-01T02:11:47Z'
---

## Background

全量测试最后一例失败：`test_active_settle_block.py::test_rendered_block_documents_criteria_and_fallback`——`AGENTS.md.tmp -> AGENTS.md` 的 `os.replace` 报 WinError 5（拒绝访问）。`install_for_ide` 内部多次写 AGENTS.md，前一次写入的句柄可能被杀软/索引器短暂持有。

## 正确做法

`codewiki/cli/utils/fs.py` 的 `safe_write` 原子写（temp + `os.replace`）外层加 PermissionError 短重试循环（捕获后短暂 sleep 重试，超限才抛出）；注意补 `import time`。

## Rationale

Windows 上杀毒软件/搜索索引器会瞬时锁定刚写入的文件，`os.replace` 对被锁目标直接抛 PermissionError；这是 Windows 文件系统语义差异，重试是标准缓解手段。与既有「safe_write 重试循环（fs.py:57-111）Windows 文件锁重试路径」同源，本条记录的是原子替换目标文件被锁的这一面。
