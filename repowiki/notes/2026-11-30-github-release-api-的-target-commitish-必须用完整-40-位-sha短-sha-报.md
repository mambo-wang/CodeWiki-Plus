---
type: pitfall
title: GitHub Release API 的 target_commitish 必须用完整 40 位 sha，短 sha 报 422
tags:
- github
- pitfall
metadata:
  date: 2026-11-30
  confidence_level: shadow
  task_id: 发版本
  source_session: c7bd239c0ed249e291ec4ae18b68ce02
  related_modules:
  - codewiki
  severity: medium
  source_ref: conversations/conv-@command-windows-python-release-发布5.17.0版本.md
  scene: 发版本
  verification:
    commit_ref: 748bc3404a992f1ee617dad1df38a7480e5f0e2f
  consolidated_into:
  - wiki/scenarios/发布与依赖治理方法.md
status: deprecated
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.0
  at: 2026-11-30 11:44:02+00:00
stale_after: '2027-05-29'
origin: conversation
verified:
- by: codewiki/5.17.0
  at: '2026-11-30T12:13:23Z'
reject_reason: consolidated into 发布与依赖治理方法
---

## Background

在 codewiki-plus v5.17.0 发布流程中，通过 GitHub REST API 创建 Release（`POST /repos/{owner}/{repo}/releases`）时，`target_commitish` 传短 sha（如 `bf855f02`）直接返回 **422 错误**（提示 tag_name is not a valid tag）。

## 正确做法

先 `git rev-parse origin/main` 取**完整 40 位 sha**，再作为 `target_commitish` 传入，Release 创建成功（v5.17.0，id 461319311），tag 由远端自动打上，无需本地打 tag。

## Rationale

短 sha 在本地 git 命令中可用，但 GitHub API 的 `target_commitish` 校验不接受缩写形式；这是发布流程中容易踩的静默差异，值得持久化避免下次重试浪费时间。与 `notes/2026-11-26-本机无-gh-cli-时用-python-git-credential-fill-调-github-rest-api-完.md`（端到端流程）及 `notes/2026-10-29-github-merge-api-响应的-merge-commit-sha-可能为-none打-tag-前应从-pr-a.md`（merge sha 为 None 的坑）互补，本条定 target_commitish 的格式校验坑。

## Recovery

遇到 422 时，用 `git rev-parse <branch>` 取完整 sha 重试同一脚本即可，无需改其他参数。
