---
type: pitfall
title: "测试断言写死 POSIX 分隔符在 Windows 必失败：产品 str(relative_path) 是既有行为，修测试不修产品"
tags: ["pitfall"]
metadata:
  date: 2026-11-28
  confidence_level: weak
  scene: "跨平台测试兼容"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.16.8, at: 2026-11-28T00:09:22Z }
stale_after: 2027-05-27
source_conversations: ['conversations/conv-@command-open-code-review-delegate-拉取最新代码并review最近一次提交-6b25d2.md']

---

## Background
新增测试 test_repository_tree_keeps_only_declared_nested_checkouts（tests/test_runtime_boundaries.py）在 Windows 上必失败：断言 paths == {"app.py", "vendor/declared/sentinel.py"}，但产品 file_tree.path 用 str(relative_path) 生成（repo_analyzer.py，提交前就如此），Windows 下产出 vendor\declared\sentinel.py。实测 23 通过 / 1 失败，差异仅分隔符。

## 正确做法
- 测试侧归一化：paths.add(node["path"].replace("\\", "/"))，保持产品原有路径格式不变；
- 不要顺手改产品：file_tree.path 的原生分隔符行为早于本提交存在，下游消费方未枚举，改产品路径格式风险不可控；
- 判定依据：这是测试的平台兼容缺陷而非产品回归——CI（ubuntu）绿但 Windows 全量测试变红，而 AGENTS.md 的交付门槛要求本机 Windows 全量绿。

## Rationale
「断言写死 POSIX 分隔符 vs 产品输出原生分隔符」是 Windows 开发环境的反复踩坑点；修复方向（改测试不改产品）依赖「行为先于提交存在」的考古判断，记录下来避免下次同类失败时误判为产品回归去改产品。

## Root cause
str(Path) 在 Windows 返回反斜杠；测试作者在 POSIX 心智下写死了正斜杠期望值。

## 组件 ID 是跨平台契约：新分析器 _relative_path 必须做 os.sep 归一化，Windows 反斜杠会污染下游 ownership/tree_repair

> 合并自蒸馏候选：组件 ID 是跨平台契约：新分析器 _relative_path 必须做 os.sep 归一化，Windows 反斜杠会污染下游 ownership/tree_repair

## Background

2026-11-28 对最近三天大合入（`0ac60816..6e9ada99`，88 文件 +23082/-503）跑 Windows 全量测试，第一批就发现 10 个失败（Rust 4 + Vue 6）：测试期望 `src/a.rs::a.Config`（正斜杠），实际产出 `src\a.rs::a.Config`（反斜杠）。

## Root cause

新增分析器中 Rust/Vue/Zig/Lean 四个的 `_relative_path()` 用 `os.path.relpath` 后缺 `.replace(os.sep, "/")` 归一化（Go/Ruby/Scala/Dart 都有）；Vue 复用 JS/TS 解析 script，`javascript.py:92` 与 `typescript.py` 的 relpath 同样未归一化，共 6 处。另外 `ast_parser.py` 的 `_file_to_module_path` 只替换 `os.path.sep`（Windows 下是 `\`），但测试传入正斜杠路径 `src/main.zig`，产出 `src/main` 而非 `src.main`——两种分隔符都要替换。

## 正确做法

1. 组件 ID（`<相对路径>::<符号名>`）是跨平台契约，任何新分析器的路径构造点都必须归一化为正斜杠；
2. 反斜杠 ID 的下游症状是 `ownership`/`tree_repair` 端到端用例 KeyError（`src\api.py::helper` 找不到）——遇到这类 KeyError 先查 ID 分隔符；
3. `analysis.py` 的 `reference_index_file`/`artifact_facts` 路径输出点同样要归一化（`endswith("repowiki/.meta/...")` 断言在反斜杠路径上必失败）。

## 与 file_tree.path 的分界（避免误判）

本条与上文「修测试不修产品」的分界：`file_tree.path` 保留原生分隔符是既有行为（下游消费方未枚举，改产品风险不可控，测试侧归一化）；而**组件 ID 是跨平台契约**，产品侧必须归一化为正斜杠——两类输出的判定方向相反，判定依据是「该输出是否有跨平台消费契约」。

## Rationale

上游合入方在类 Unix 环境跑测试全绿（1911 passed），Windows 全红——路径分隔符是跨平台项目最易漏的契约点；单点归一化规则散落在各分析器里，新增分析器没有强制检查，记录判定方法比记录修复本身更可复用。
