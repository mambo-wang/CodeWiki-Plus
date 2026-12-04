---
type: pitfall
title: "合并冲突解决：merge-tree 只报文本冲突，自动合并仍可能产生 YAML 重复键"
tags: ["pitfall"]
metadata:
  date: 2026-12-02
  confidence_level: strong
  severity: medium
  root_cause: "git 文本级三方合并不感知 YAML 语义，两侧语义相同但文本略异的插入被静默合并为重复键，其中一份缩进错误导致解析失败"
  reason: "多步合并操作中发现的可复用教训，先落草稿待用户确认"
  verification: {"commit_ref": "fd4719a1"}
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.3, at: 2026-12-02T05:07:52Z }
stale_after: 2027-05-31
---

## 场景
合并 feat 分支到 develop 时，`git merge-tree --write-tree` 只报告了 `repowiki/schema.yaml` 一处冲突，但实际自动合并还产生了第二类问题：**重复键**。两分支各自独立添加了相同的 `lint.documentation_depth` / `lint.page_degeneration` 配置块，git 因两侧改动文本不完全一致（注释空行差异）而自动合并成功，结果文件里同一键出现两份，其中一份还游离在 `lint:` 块外（缩进错误），YAML 直接解析失败。

## 根因
merge-tree 的冲突检测基于文本行级差异，不感知 YAML 语义。两侧「语义相同、文本略异」的插入会被静默合并成重复内容，既不报冲突也不产生标记。

## 防御
1. 合并涉及 YAML/JSON 等结构化配置文件后，**必须跑解析验证**（本次用 `uv run python -c "import yaml; yaml.safe_load(...)"` 验证键结构），不能只看 `git status` 无 UU 就认为干净。
2. 对自动合并的文件也要 `git diff --check` + 通读 diff，重点看同键名是否出现两次。
3. 冲突解决策略：顶层 `required_sections` 取 feature 侧新 8 章节配置（本次提交的目的就是升级章节骨架）；`total_components`/`generated_at` 取 develop 侧更新的自动产物（3570 > 2702，时间更新）。

## 验证
合并后跑 `tests/test_schema_sync.py` + `tests/test_setup.py`（40 passed）、ruff check/format、mypy 全绿；`uv run python -m codewiki.cli.main setup --help` 确认 `--upgrade-schema` 选项生效。
