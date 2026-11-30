---
type: pitfall
title: GitHub commits API 对 12 位短 SHA 可能 404，核验提交须用完整 SHA 或按文件路径反查
tags:
- pitfall
- weknora
metadata:
  date: 2026-11-30
  confidence_level: weak
  task_id: 他山之石
  source_session: 09dc1c7f-2712-8d1a-a27f-f6d19df6605e
  related_modules:
  - mcp
  severity: medium
  source_ref: conversations/conv-看看以前借鉴过的项目，有什么新增功能值得我们借鉴吗.md
  scene: 竞品/借鉴项目增量调研中核验子代理汇报的提交
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.16.8
  at: 2026-11-29 23:53:25+00:00
stale_after: '2027-05-29'
origin: conversation
verified:
- by: codewiki/5.16.8
  at: '2026-11-30T01:52:28Z'
---

## Background
2026-11 借鉴项目增量复检中，用 `gh api repos/<owner>/<repo>/commits/<sha>` 核验调研子代理汇报的提交时，多个 12 位短 SHA（如 WeKnora `9a076d37f106`、claude-mem `622961f654bc` 与 `9d38cd727af2`、teamai-cli `a5a7ab9`）返回 404 Not Found——即使对应提交确实存在（源码 tarball 与提交列表均已确认）。

## 正确做法
- 改用完整 40 位 SHA 调 commits API（如 WeKnora 完整 SHA `9a076d37f106f93fc000c54fe60bc3d04f8c70b9`、teamai-cli `a5a7ab9de21e3b0751fddc9cc87c576d42ece43a`、claude-mem work-state `9d38cd727af2e84f0f19a05908ec4ddfebfde6a0`）；
- 或用 `gh api 'repos/<owner>/<repo>/commits?path=<文件路径>&per_page=N'` 按改动文件路径反查权威 SHA，再做核验。

## Root cause
对话中实测：短 SHA 前缀在该 API 端点上不稳定地 404/422，而完整 SHA 与按路径反查均成功；未深究 GitHub 侧原因。

## Rationale
短 SHA 404 容易被误判为「子代理幻觉了 SHA」，导致错误否定真实存在的提交、浪费核验回合；调研报告的引用链接也应使用完整 SHA 的 commit URL。
