---
type: pitfall
title: "batch_ingest 对 source 类 item 注入 output_dir 无效——resolve_output_dir 只认 repo_path"
tags: ["pitfall"]
metadata:
  date: 2026-12-22
  confidence_level: weak
  task_id: 他山之石
  source_session: "ce55f927dc1b433d92b3523f94921c9d"
  severity: medium
  source_ref: "conversations/conv-https-mp.weixin.qq.com-s-OXkUzyiaploUzVqly3simQ-分析文章里说的-Anth-7031e6.md"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.5, at: 2026-12-22T12:39:01Z }
stale_after: 2027-06-20
origin: conversation

---

batch_ingest（codewiki/mcp/tools/batch_ingest.py:71-74）给每个 item 注入 output_dir，但 store_bridge 的 resolve_output_dir 只认 session 或 repo_path，output_dir 是 retired 参数被直接忽略（「retired parameter is ignored」）。结果：source 类 item 不显式传 repo_path 时全部失败（8 份 SEC 文件首次 batch_ingest 全失败，报告显示 repo_path 缺失）。绕过：每个 item 显式传 repo_path。这是 batch_ingest 与 store_bridge 之间的契约断裂，属本仓 bug 待修——修复方向是 batch_ingest 注入 repo_path 而非 output_dir，或 resolve_output_dir 认 output_dir。与 2026-11-30 OKF 笔记第 5 案（get_prompt 不认显式 output_dir）同属「定位函数不认显式参数」类缺陷，违反 Doctrine「显式优于缓存」。
