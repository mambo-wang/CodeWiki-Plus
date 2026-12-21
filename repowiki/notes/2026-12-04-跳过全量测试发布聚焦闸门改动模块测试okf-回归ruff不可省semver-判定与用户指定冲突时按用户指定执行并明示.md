---
type: lesson
title: 跳过全量测试发布：聚焦闸门（改动模块测试+okf 回归+ruff）不可省，semver 判定与用户指定冲突时按用户指定执行并明示
tags:
- github
- lesson
metadata:
  date: 2026-12-04
  confidence_level: strong
  task_id: 发版本
  source_session: c5e5cd8d56f845edae5292356fa3ab90
  related_modules:
  - release-workflow
  - okf_regression
  source_ref: conversations/conv-@command-windows-python-release-发布5.17.2版本.md
  scene: 发布流程闸门
  verification:
    commit_ref: 3f89d174
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.3
  at: 2026-12-04 13:48:45+00:00
stale_after: '2027-06-02'
origin: conversation
verified:
- by: codewiki/5.17.3
  at: '2026-12-04T14:03:55Z'
source_conversations: ['conversations/conv-@command-windows-python-release-发布5.17.4版本.md']

---

## Background

v5.17.3 发布时用户明确指定「跳过全量测试」。tag 区间 v5.17.2..HEAD 共 4 个提交，其中 b5b46fae 是 feat（reject_note 软删除 + 新增 retire_note 工具，MCP 层变更）——按 semver 本应 minor bump，但按用户指定 patch 执行 5.17.3。

## Decision

1. 全量测试可跳过，但**聚焦闸门不可省**：改动模块的 MCP 层测试（`uv run python -m pytest tests/test_confidence_lifecycle.py`，13 passed）+ MCP handler 契约（`uv run python tests/okf_regression_test.py`，128 通过）+ ruff check/format；
2. semver 判定与用户指定冲突时，按用户指定执行并在发布内容判定中明示（「按 semver 本应 minor，但按用户指定 patch 执行」）；
3. 本地跳过全量的风险由 CI 兜底：GitHub Actions test job 在 PR 上仍会跑全量测试，CI 绿后才合并。

## Rationale

跳过全量测试省的是本地约 11 分钟等待，不是省验证本身——改动面聚焦测试 + 契约回归 + CI 全量三层仍全在。semver 是默认判定规则，用户指令优先但须留痕，避免事后无法追溯为何 feat 走了 patch。

## ruff format --check 与 check 分离：发布闸门必须双跑；uv publish TLS 干扰是间歇性的

> 合并自蒸馏候选：ruff format --check 与 check 分离：发布闸门必须双跑；uv publish TLS 干扰是间歇性的

## 补充：ruff format --check 与 check 分离，闸门必须双跑（2026-12-05 v5.17.4）

发布闸门执行时 `ruff check` 全过但 `ruff format --check` 失败——tag 区间的 feat 提交带入了 4 个未格式化文件。feat 提交者本地未必跑 format，发布前须对 `git diff --name-only <last_tag>..HEAD -- "*.py"` 列出的全部 py 文件**同时**跑 check 与 format --check；发现格式问题后 `ruff format <files>` 修复、单独提 style 提交再继续。

## 补充：uv publish TLS 干扰是间歇性的

v5.17.4 发布时 **uv publish 直传成功，TLS 未被干扰**——此前「本机网络对 upload.pypi.org 的 TLS 握手可能被干扰」是间歇性问题，「先试 uv publish、失败再 curl.exe 直传」的策略依然正确，不必默认走直传。

本次发布事实：全量 2096 passed / 13 skipped（10:30）；PR #55 CI 绿合并（merge commit `b8b67cfc`）；Release id 469233936；三点同源核实 tag v5.17.4 = origin/main = `b8b67cfc`，PyPI latest=5.17.4。
