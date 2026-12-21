---
type: pitfall
title: "评测任务卡设计三坑：mutation 不改行为、请求泄漏路径、output-root 相对解析嵌套"
tags: ["pitfall"]
metadata:
  date: 2026-12-12
  confidence_level: weak
  source_session: "58f39efb-b99e-8f90-acd1-f29e7cb9f145"
  related_modules: ["eval-scaffold"]
  severity: medium
  source_ref: "conversations/conv-在-D-repos-CodeWiki-Plus-仓库中搭建一套量化评估-codewiki-MCP-作用的实验脚手架。只新.md"
  scene: "评测与实验设计"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.4, at: 2026-12-12T11:27:57Z }
stale_after: 2027-06-10
origin: conversation

---

## 踩坑 1：mutation 必须真正改变行为

fix 类任务用缺陷注入制造待修复目标。第一版 mutation 改了外层 `total_entries > _COMPACTION_KEEP` 为 `>=`——在阈值为 40、KEEP 为 20 时 `40 > 20` 与 `40 >= 20` 行为完全相同，注入无效。

**修正**：改判分边界本身——`> _COMPACTION_THRESHOLD_COUNT` 改为 `>=`，使 40 条目错误触发压缩，测试才能红。

**教训**：设计 mutation 后必须验证「注入后目标测试变红、revert 后变绿」，不能只看 diff 觉得改了就行。

## 踩坑 2：执行器请求不得泄露仓库路径

request JSON 初版包含 `harness_root` 与 `repo_root`，把 eval 脚手架与原仓路径暴露给被测 agent——定位类任务可从路径猜答案。

**修正**：两个字段全部移除，执行器从 `Path(__file__).resolve().parents[1]` 自行推导 harness 根。

## 踩坑 3：--output-root 相对解析产生嵌套目录

`--output-root eval/runs-smoke` 相对 `eval/` 解析，生成了 `eval/eval/runs-smoke`，判分跑在了错误路径上。

**教训**：CLI 相对路径参数先确认解析基准（cwd 还是脚本目录），Windows 下尤甚。

## 其他

- mypy 对 Any 重的 dict 需显式标注（`pair: Dict[str, Any]`）与局部变量承接 Optional；yaml 无 stub 用 `# type: ignore[import-untyped]`。
- 隐藏检查不是文件系统沙箱：要更强隔离可把 `output_root` 移出仓库。
