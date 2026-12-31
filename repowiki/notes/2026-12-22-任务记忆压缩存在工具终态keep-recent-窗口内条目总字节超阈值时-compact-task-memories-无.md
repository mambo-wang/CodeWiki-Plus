---
type: lesson
title: "任务记忆压缩存在工具终态：keep_recent 窗口内条目总字节超阈值时 compact_task_memories 无能为力"
tags: ["lesson"]
metadata:
  date: 2026-12-22
  confidence_level: weak
  task_id: 他山之石
  source_session: "ce55f927dc1b433d92b3523f94921c9d"
  related_modules: ["Task_Memory"]
  severity: medium
  source_ref: "conversations/conv-https-mp.weixin.qq.com-s-OXkUzyiaploUzVqly3simQ-分析文章里说的-Anth.md"
  scene: "任务记忆维护"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.5, at: 2026-12-22T04:19:38Z }
stale_after: 2027-06-20
origin: conversation
source_conversations: ['conversations/conv-D-repos-knowledge-wiki-se-test-knowledge-wiki-se-main-prompt.md']

---

## Background

「他山之石」任务记忆分片 `repowiki/tasks/他山之石/memories/iamwangbao-163-com.md` 经两轮异步压缩后仍报 compaction_due=red：分片 25344 字节，超 24KB（24576 字节）阈值约 768 字节。

## 终态判断（重要）

- 两轮压缩后再次 `compact_task_memories(mode="prepare")` 返回 compaction_needed=false——20 条全在 keep_recent=20 窗口内，无超出窗口的可压条目；
- **keep 窗口是硬下限**，工具不会压缩最近 20 条；窗口内条目本身总字节超阈值时，compact_task_memories 对此无能为力；
- 这是**终态而非未完成**：后续会话的 compaction_due=red 信号会持续出现，不应再派第三轮压缩 worker。

## 消红路径（三选一，需用户决策）

1. 不动：等旧条目自然滚出 keep 窗口后可再压（超幅仅约 3% 时推荐）；
2. 人工精简 keep 窗口内冗长条目（一次性删减即可达标）；
3. 调高 `limits.py` 的 24KB 字节阈值（改代码，影响所有任务分片）。

## 与既有压缩坑的关系

与《2026-10-10-无时间戳记忆条目在压缩中永不可达…》是**不同的失效模式**：那条讲无日期死重因 entry_sort_key 排序永不可达（根治靠改 _split_compaction 候选队列）；本条讲 keep 窗口内**正常条目**总字节超阈值的终态——即使那条的根治落地，本条场景依然无解（窗口内条目就是不可压）。

## Rationale

值得持久化：避免后续会话见到 red 信号就反复派压缩 worker 空转——先跑 prepare 确认 compaction_needed=false 即可判定终态。

## 任务记忆红色告警须先 prepare 鉴别根因：窗口外残余条目可压，compaction_needed=false 才坐实终态

> 合并自蒸馏候选：任务记忆红色告警须先 prepare 鉴别根因：窗口外残余条目可压，compaction_needed=false 才坐实终态

## Background

「他山之石」任务记忆触发红色压缩告警（40 条/24576 B 阈值越线）。第一轮压缩 worker 完成（压缩 4 条、保留 20 条）后聚合口径仍报红，主 Agent 对照草稿笔记《2026-12-22-任务记忆压缩存在工具终态keep-recent-窗口内条目总字节超阈值时-compact-task-memories-无.md》怀疑是「keep 窗口内字节超限」的工具终态，派第二轮 worker 验证：要么压掉残余条目，要么以 compaction_needed=false 坐实终态。

## 实际经过（第二轮鉴别出真实根因）

- 第二轮 `compact_task_memories(mode="prepare")` 返回 compaction_needed=true，窗口外恰有 1 条可压条目——第一轮压缩后新增的记忆条目（2026-12-22 10:33 系列15配图）把最旧一条挤出了 keep_recent=20 窗口；
- submit 压掉该条后（compressed=1, kept=20），再跑 prepare 复核返回 compaction_needed=false（entries_total=20，窗口外无条目）——终态坐实；
- 结论：第一轮红色告警的根因是**窗口外残余 1 条**，不是工具终态失效。

## 正确做法（红色告警鉴别流程）

压缩后仍报红 ≠ 终态。按序执行：
1. 先跑 `compact_task_memories(mode="prepare")` 看窗口外是否有条目；
2. 有 → 继续 submit 压掉（新增条目会把最旧条目挤出 keep 窗口、使其变为可压，这是正常机制不是异常）；
3. 无且 compaction_needed=false → 才是真正终态（即本笔记上文描述的「keep 窗口内条目总字节超阈值」场景）。

## 对既有结论的修正

上文「终态判断」的适用判定须收紧：红色告警持续出现时**不能直接判定为终态**，必须经 prepare 鉴别——本案例第一轮压缩后的红色就是窗口外残余条目，压掉即消。另注意统计口径：worker 报的条数是分片口径（本案例 24→20），聚合 memories_total 须一手复核（本案例 41→38），与《2026-11-30-子代理汇报的统计数字必须用一手接口复核任务记忆压缩的分片数不等于-memories-total》一致。

## Rationale

值得持久化：避免后续会话见红色告警就误判终态而留下可压积压，或反之对真终态反复派压缩 worker 空转；「新增条目挤出窗口使其可压」是 compact_task_memories 的非显然机制，鉴别流程依赖它。
