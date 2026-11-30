---
type: pitfall
title: 宿主未暴露 CodeWiki MCP 时用 Python stdio 客户端直连
tags:
- clientsession
- codewiki
- pitfall
- stdioserverparameters
aliases:
- MCP 接线
- stdio 客户端
- 宿主未暴露
- codewiki server 直连
metadata:
  date: 2026-11-29
  confidence_level: strong
  severity: medium
  root_cause: 宿主 IDE 的 MCP 目录未注册 codewiki server，list_tools 里找不到 CodeWiki 工具，但仓库本身自带官方
    server 入口。
  reason: 本会话一手踩坑，grilling Q14 裁决沉淀，待确认
  verification:
    reviewed_by: human:wanderingbug
status: stable
author: wanderingbug
generated:
  by: codewiki/5.16.8
  at: 2026-11-29 11:51:36+00:00
stale_after: '2027-05-28'
verified:
- by: human:wanderingbug
  at: '2026-11-29T11:53:43Z'
---

## 现象

宿主 MCP 目录不暴露 CodeWiki 工具时，无法直接调用 analyze_repo/write_doc_file 等。

## 回退路径（本会话实测可用）

用 mcp Python 客户端直连官方 stdio server：

```python
params = StdioServerParameters(
    command="uv",
    args=["run", "--no-sync", "--no-config", "--project", ".", "python", "-m", "codewiki.mcp.server"],
    cwd=str(REPO),
    env={"CODEWIKI_LANG": "zh", "CODEWIKI_USER": "<花名>"},
)
async with stdio_client(params) as (read, write):
    async with ClientSession(read, write) as session:
        await session.initialize()
        await session.call_tool("ingest_note", {...})
```

要点：
- 命令必须用 `uv run python -m codewiki.mcp.server` 形式（本机 uv trampoline 对 `uv run pytest` 类脚本入口有 canonicalize 问题）。
- `--no-sync --no-config` 避免环境副作用；cwd 必须是仓库根。
- CODEWIKI_USER 设花名，避免遥测以 git 真名署名。
- 参考实现：/tmp/codewiki_write_pages.py（会话临时脚本，模式可复用）。

## 边界

这是回退通道，不是产品接线方式；正式使用仍应在宿主注册 MCP server。

