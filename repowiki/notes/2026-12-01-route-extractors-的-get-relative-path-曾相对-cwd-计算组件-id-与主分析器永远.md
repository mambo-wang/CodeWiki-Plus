---
type: pitfall
title: route_extractors 的 _get_relative_path 曾相对 CWD 计算，组件 ID 与主分析器永远对不上（任何 OS）
tags:
- pitfall
metadata:
  date: 2026-12-01
  confidence_level: weak
  task_id: 产品维护
  source_session: 7b837f9639c748b7a18f7a03e0dfdb5d
  related_modules:
  - dependency-analyzer
  - route-extractors
  severity: high
  source_ref: conversations/conv-@command-improve-codebase-architecture.md
  scene: 架构深化-路径seam
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.0
  at: 2026-12-01 01:43:22+00:00
stale_after: '2027-05-30'
origin: conversation
verified:
- by: human:iamwangbao-163-com
  at: '2026-12-01T02:12:40Z'
---

## Root cause

`codewiki/src/be/dependency_analyzer/analyzers/route_extractors/` 下 5 份 `_get_relative_path` 实现调用 `os.path.relpath(file_path)` **不传第二参数（base）**，即相对进程 CWD 计算；而主分析器相对 repo_path 计算。两者产出的组件 ID 在**任何操作系统、任何环境下都对不上**——这不是 Windows 特有问题，比架构扫描报告初判的「Windows 路径兼容」更严重。这解释了跨服务分析中路由边悬空的现象。

## 正确做法

已在路径 seam 迁移中修复：extractor 签名新增 `repo_path: str` 关键字参数（`extract_python_routes(file_path, content, repo_name, repo_path)`），内部改用 `repo_relative_path(file_path, repo_path)`。5 个 extractor（python_routes/js_routes/java_routes/go_routes/mq_patterns）+ `RouteExtractor` 类型别名 + `_RouteVisitor` 构造函数 + 调用点 `call_graph_analyzer.py`（传入 `base_dir`）全部同步更新。

## Rationale

`os.path.relpath` 单参数形式是隐蔽 bug 源：单测里 CWD 恰好等于 repo_path 时测试通过，换目录运行即坏。值得持久化是因为未来新增 extractor 时若再抄旧版本会复活该 bug——seam 收敛后抄错面已消除。

## Recovery

若发现跨服务分析路由边悬空，优先核对 extractor 是否走 `repo_relative_path()`，而非怀疑图构建逻辑。
