---
type: decision
title: "高频 append-only 遥测不要与读改写文档事件共用文件，入口须封闭枚举并 fail-open"
tags: ["decision"]
metadata:
  date: 2026-11-30
  confidence_level: weak
  related_modules: ["telemetry", "registry", "wiki_stats"]
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.16.8, at: 2026-11-30T02:08:40Z }
stale_after: 2027-11-30
---

## 结论
MCP 调用遥测落地为每用户独立 `<uid>.tool_calls.jsonl`（目录沿用 telemetry/telemetry-local 模式），不要并进现有文档事件流。

1. **文件分离是成本决策，不只是分类**。`record_hit` 对文档事件文件做整文件 read-modify-write（为同一天同文档合并 `n`），调用遥测是高频 append-only。若混在同一文件，每次命中都会重写全部调用历史，锁竞争与 I/O 都随调用量膨胀。独立文件 + 同 sidecar lock 追加后，文档事件文件大小保持不变。`aggregate_usage` 先检查 `doc` 字段，`tool_call` 无 `doc` 被天然忽略，检索权重不受影响。
2. **入口只允许封闭元数据**。事件字段为 `ts,user,t,tool,mode,outcome,duration_ms`，非成功再加 `error_type`；`outcome` 与 `error_type` 都按闭枚举校验。工具名做字符白名单与长度截断；`mode` 仅接受已知模式集合，任意自由文本折叠为 `"other"`；原始参数、响应、查询、代码、错误消息绝不落盘。
3. **fail-open 双层**。写入器自己吞异常并 debug 日志，调用方再包一层 try/except；遥测磁盘满、目录不可写都不能改变工具返回。统计读取同样 fail-open：坏行跳过、缺目录返回空摘要。
4. **成功与失败都要记**。`dispatch` 的成功、`_ToolTimeout`、通用异常三个出口各记一次；未知工具/非法执行模式归 `validation`，参数型异常归 `validation`，其余归 `handler_error`。输出目录只从显式 `output_dir` 或布局感知的 `repo_path` 推导，归属不明就跳过，不能猜。

## 验收
用临时 fixture 跑真实 `dispatch`：成功事件字段集合精确、秘密 query 不出现在 jsonl、超时/异常各记一次、`aggregate_usage` 只含原文档命中、遥测写故障时工具仍正常返回。
