---
type: decision
title: 仓库相对路径统一收敛到 repo_paths.py 的 repo_relative_path()，六项接口决策已定
tags:
- codewiki
- decision
metadata:
  date: 2026-12-01
  confidence_level: weak
  task_id: 产品维护
  source_session: 7b837f9639c748b7a18f7a03e0dfdb5d
  related_modules:
  - dependency-analyzer
  - call-graph-analyzer
  severity: high
  source_ref: conversations/conv-@command-improve-codebase-architecture.md
  scene: 架构深化-路径seam
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.0
  at: 2026-12-01 01:43:14+00:00
stale_after: '2027-12-01'
origin: conversation
verified:
- by: human:iamwangbao-163-com
  at: '2026-12-01T02:12:05Z'
---

## Background

CodeWiki-Plus 的 dependency_analyzer 中曾有 29 处 `os.path.relpath` 各自实现路径归一化，行为不一致（有的 `.replace(os.sep, "/")`，有的没有；有的 realpath，有的不），导致 Windows 路径 bug 连修 3 次（c28172da 修 6 个分析器、bf88ab04 补 python）仍复发。

## Decision

新建 `codewiki/src/be/dependency_analyzer/utils/repo_paths.py`，`repo_relative_path()` 成为仓库相对路径的唯一计算入口（seam）。16 个分析器 + 5 个 route extractor 全部迁移，一次全改不分批。六项接口决策（用户已确认「按推荐」）：

1. **统一 realpath**：对齐 BUG-21 修复意图，symlink 仓库下组件 ID 稳定，成本每文件一次可忽略。
2. **route extractor 签名加 `repo_path: str`**（放 `repo_name` 后，关键字参数）：修复「相对 CWD」bug 必须显式传参，不做全局/上下文隐式获取（「显式优于缓存」）。extractor 是内部模块，影响面 = 1 个调用点 + 5 个实现 + 测试。
3. **fallback 分支也 posix 化**：`repo_path` 为空或 ValueError（Windows 跨盘符）时返回的绝对路径同样统一正斜杠——组件 ID 的消费者（wiki 文档、缓存 key、跨服务对齐）不关心来源分支。
4. **一次全改 29 处**：替换是纯机械操作（每处 3-5 行变 1 行），分批会让两个版本共存更久、扩大「新增分析器抄错版本」的风险面。
5. **测试策略**：seam 行为矩阵单测（posix 归一化、realpath、跨盘符 ValueError fallback、空 repo_path）+ 现有分析器回归即可，不做黄金快照（维护成本高，现有测试已覆盖组件 ID 格式断言）。
6. **seam 只承诺一件事**：只提供 `repo_relative_path()`，不提供模块路径入口——点分隔模块路径的后处理（去哪些扩展名、分隔规则）各语言不同，强行统一会把语言差异塞进 seam 变成浅模块。

## 对既有笔记的修订

本决策修订 `notes/2026-11-28-测试断言写死-posix-分隔符在-windows-必失败产品-strrelative-path-是既有行为修测试不修产.md` 中「任何新分析器的路径构造点都必须归一化」的机制指引：组件 ID 的 posix 契约不变，但实现方式从「每个分析器自己 `.replace(os.sep, "/")`」改为「统一调用 `repo_relative_path()`」，新增分析器不再手写归一化。该笔记关于 `file_tree.path` 保留原生分隔符的判定不受影响。

## Rationale

同一 bug 连修 3 次是 seam 缺失的典型信号；单点收敛后新增分析器不再需要「抄对路径逻辑」。验证：新增 `tests/test_dependency_paths.py` 8 项行为矩阵 7 passed 1 skipped（skip 为单盘符环境无法测跨盘符，正常），分析器回归 336 passed。

## 验证结果

okf 契约测试 127/127 通过（此前基线 120/6），ruff 干净。
