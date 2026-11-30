---
type: lesson
title: Mac 环境竞品增量调研改用 gh api tarball，且本仓等价核对必须基于当前工作树
tags:
- lesson
metadata:
  date: 2026-11-30
  confidence_level: weak
  task_id: 他山之石
  source_session: 09dc1c7f-2712-8d1a-a27f-f6d19df6605e
  related_modules:
  - mcp
  severity: medium
  source_ref: conversations/conv-看看以前借鉴过的项目，有什么新增功能值得我们借鉴吗.md
  scene: 他山之石任务：借鉴项目增量复检的外部源码获取与本仓缺口判定
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.16.8
  at: 2026-11-29 23:53:32+00:00
stale_after: '2027-05-29'
origin: conversation
verified:
- by: codewiki/5.16.8
  at: '2026-11-30T01:52:33Z'
---

## Background
既有增量调研流程（见 `wiki/scenarios/竞品调研与借鉴方法.md` 第 6 步）写的是「统一克隆到 D:\repos → git log 取增量」，这是 Windows 时代的方法。2026-11 在 Mac 上复检时：`D:\repos` 路径不存在；尝试 `git -c url."git@ssh.github.com:443/".insteadOf=... clone --filter=blob:none` 直连克隆失败（Host key verification failed）。

## 正确做法
- 外部源码获取：用 `gh api` 下载当前源码 tarball 到 `/tmp/<调研目录>/`（本轮为 `/tmp/codewiki-research-20261129/`），提交增量用 commits API 完整分页（`--paginate`）统计，不再依赖本地克隆；
- 本仓等价核对：判定「本仓是否已有等价实现」必须核对**当前工作树**（含未提交的并行会话改动），不能只看已提交代码。本轮 `codewiki/mcp/tools/wiki_lint.py` 的 `repetitive_content` 跨页重复检查与 `codewiki/src/doc_depth.py` 都是未提交的新增文件，只看提交历史会把 WeKnora 质量闸门误判为完全未覆盖的缺口（实际只有页内循环/异常膨胀部分是真缺口）。

## Rationale
调研的两大失真源——外部源码拿不到、本仓现状看旧了——都会直接产出不成立的借鉴建议；本条补齐场景块中已过时的 Windows 克隆流程。
