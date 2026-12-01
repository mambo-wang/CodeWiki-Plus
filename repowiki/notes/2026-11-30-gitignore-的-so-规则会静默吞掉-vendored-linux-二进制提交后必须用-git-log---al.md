---
type: pitfall
title: .gitignore 的 *.so 规则会静默吞掉 vendored Linux 二进制：提交后必须用 git log --all 验证资产真的入库
tags:
- pitfall
metadata:
  date: 2026-11-30
  confidence_level: weak
  task_id: 他山之石
  source_session: c52f36152f364b0f9c4c6d03f6d62790
  related_modules:
  - dependency_analyzer
  - vendor
  severity: medium
  source_ref: conversations/conv-@command-open-code-review-delegate-拉取最新代码并review最近一次提交-6b25d2.md
  scene: vendored 资产管理/发版前验收
status: stable
author: iamwangbao-163-com
generated:
  by: codewiki/5.17.0
  at: 2026-11-30 12:28:55+00:00
stale_after: '2027-05-30'
origin: conversation
verified:
- by: human:iamwangbao-163-com
  at: '2026-12-01T02:11:42Z'
---

## Background

vendored Lean grammar（`codewiki/src/be/dependency_analyzer/analyzers/_vendor/lean/`）的 provenance.json 声称 6 平台资产，但实测仓库里只有 4 个（macos×2 + windows×2），Linux 两个平台的 `libtree_sitter_lean.so` 从未进过 git 历史——`.gitignore:10` 的 `*.so` 规则在提交 `fae7731e` 时静默吞掉了它们。这是升级阻断问题：Linux 用户升级后 Lean 分析直接报「缺少当前平台资产」。本机是 Windows 无法生成 Linux `.so`。

## 正确做法

1. **验证资产真的入库**：`git log --all --oneline -- "*libtree_sitter_lean.so"` 确认从未提交；`git check-ignore -v <path>` 定位忽略规则来源。本地文件存在 ≠ 已提交。
2. **补齐**：按 provenance.json 记录的来源（`xberg-io/tree-sitter-language-pack v1.14.3` GitHub release）下载 `parsers-linux-x86_64.tar.zst` / `parsers-linux-aarch64.tar.zst`（asset 按打包命名而非按语言命名，需拉 release 的 asset 列表找），解压提取 Lean 的 `.so`，**sha256 与 provenance.json 记录逐字节校验一致**后落位。
3. **修规则**：给 `.gitignore` 加白名单例外（如 `!codewiki/src/be/dependency_analyzer/analyzers/_vendor/**/*.so`），`git check-ignore` 复验后 `git add`。

## Rationale

`.gitignore` 通配规则对 vendored 二进制的静默排除不会报任何错，provenance 清单与实际入库内容脱钩；「提交后用 git ls-files / git log 验证」是唯一可靠闸门，适用于一切 vendored 资产（grammar 二进制、wheel、模型文件）。
