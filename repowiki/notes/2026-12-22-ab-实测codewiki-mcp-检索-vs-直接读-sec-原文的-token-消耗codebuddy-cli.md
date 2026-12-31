---
type: lesson
title: "A/B 实测：codewiki MCP 检索 vs 直接读 SEC 原文的 token 消耗（CodeBuddy CLI）"
tags: ["codebuddy", "lesson"]
aliases: ["MCP token 对比", "query_wiki 成本", "知识库检索 token 效率", "A/B 测评 token"]
metadata:
  date: 2026-12-22
  confidence_level: weak
  related_modules: ["codewiki.mcp.tools"]
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.5, at: 2026-12-22T10:54:25Z }
stale_after: 2027-06-20
---

## 场景

用 CodeBuddy CLI 2.191.3 对同一语料（Squarespace/Permira 收购案，9 份 SEC 原文 txt 含 1.3MB defm14a）回答同样两个问题，对比「挂 codewiki MCP 用 query_wiki 检索 repowiki 知识库」与「无 MCP 直接读原文」的 token 消耗。

## 实验方法

- `codebuddy -p -y --output-format stream-json --mcp-config <cfg> --strict-mcp-config --no-session-persistence`，4 组并行
- A 组挂 codewiki MCP（stdio，`.venv/Scripts/python.exe -m codewiki.mcp.server`）；B 组空 MCP 配置
- usage 口径：stream-json 的 `usage.input_tokens` 为每轮总输入（含 cache_read），累加即会话总输入
- 驱动脚本与原始数据：`.scratch/ab-test/`（run_ab.py、summary.json、4 组 stream-json 日志）

## 结果

总输入/输出（累计）：
- 价格题（跨文档关联）：A=333,278/2,197（6 次工具）vs B=587,646/7,780（15 次工具）
- Centerview 题（单点事实）：A=306,211/1,544 vs B=346,903/4,147

刨除系统提示词基线（~33.86K/轮 × 轮次，CLI 系统提示词随前缀每轮重发）：
- 价格题：A 净输入 96,216 vs B 282,906 → **MCP 省 66%**
- Centerview 题：A 69,037 vs B 75,999 → **MCP 省 9%**

## 结论

1. 跨文档关联查询是 MCP 知识库收益最大的场景：价格演变链分散在 3 份 8-K + 1 份代理声明，B 组 Glob/Grep/Read 15 次工具调用才拼齐；A 组一次 query_wiki 命中 Permira 实体页拿到全部报价节点。
2. 单点事实查询收益收窄至个位数（grep 直接命中单点），但输出侧仍省 63%（读原文需要更多核对性叙述，CLI 思考文本计入 output）。
3. B 组净输入大头是 cache_read（价格题 190K/283K）：大文件内容驻留上下文逐轮重发，即使有 prompt cache，读原文成本仍随轮次线性增长。
4. ~34K/轮的系统提示词基线两组对等，总输入口径会把 MCP 优势从 66% 稀释到 43%——评估检索方案时应刨基线再比。

## 踩坑

- `ima_api.cjs` CLI 不支持 `@file` 传 body，Windows PowerShell 下中文 body 直接传命令行会 GBK 乱码——须写临时 JSON 文件（UTF-8 字节写入）后用 `node -e` require 其导出的 `imaApi` 函数调用。
- B 组「15 轮」实为 15 次工具调用（含并行），usage-bearing 轮次 A1=7、A2=7、B1=9、B2=8。
