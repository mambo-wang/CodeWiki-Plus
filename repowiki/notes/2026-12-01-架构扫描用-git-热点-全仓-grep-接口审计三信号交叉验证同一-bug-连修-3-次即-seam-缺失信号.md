---
type: lesson
title: 架构扫描用 git 热点 × 全仓 grep × 接口审计三信号交叉验证；同一 bug 连修 3 次即 seam 缺失信号
tags:
- lesson
metadata:
  date: 2026-12-01
  confidence_level: weak
  task_id: 产品维护
  source_session: 7b837f9639c748b7a18f7a03e0dfdb5d
  related_modules:
  - dependency-analyzer
  - mcp-tools
  severity: medium
  source_ref: conversations/conv-@command-improve-codebase-architecture.md
  scene: 架构深化-扫描方法
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.0
  at: 2026-12-01 01:43:56+00:00
stale_after: '2027-05-30'
origin: conversation
verified:
- by: human:iamwangbao-163-com
  at: '2026-12-01T02:12:02Z'
---

## 方法

improve-codebase-architecture 扫描的有效路径（本次实测产出 5 项深化机会并落地 4 项）：

1. **git 热点**：`git log --oneline -80 --name-only` 看最近提交集中在哪些模块——连续多个 fix 提交修同一类问题（如 Windows 路径归一化连修 3 次）是 seam 缺失的典型信号，优先级高于单次 bug。
2. **重复模式**：全仓 grep 同构代码（如 29 处 `os.path.relpath` 各自实现），统计行为不一致的变体数。
3. **接口审计**：看分发结构（elif 链、连续 if）与样板方法。

三信号交叉验证后再下结论，避免单信号误判（例如 `_resolve_output_dir` 五处定义看似重复，实为 store_bridge 薄转发的刻意兼容层，确认无需深化）。

## Rationale

单看代码重复会误伤刻意兼容层；单看 git 热点会漏掉低频高险区。交叉验证 + 「已确认无需深化」清单（明确排除项）让扫描结论可复核。

## 决策流程

扫描产出按严重度排序后，用 grill 模式逐项拷问接口决策（本次 6 问：realpath 统一、签名变更、fallback 范围、迁移节奏、测试策略、seam 边界），用户逐项拍板后再动手——避免实施中途返工。
