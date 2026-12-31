---
type: pitfall
title: "uv run pytest 脚本入口不把 CWD 放进 sys.path：from tests.conftest import 解析到 site-packages 的 rogue tests 包，本地 python -m pytest 绿掩盖 CI 失败"
tags: ["importerror", "pitfall"]
metadata:
  date: 2026-12-21
  confidence_level: weak
  task_id: 发版本
  source_session: "f782d4b0d9f84b92ba3752a8608e7fb5"
  related_modules: ["ci", "tests"]
  severity: medium
  source_ref: "conversations/conv-发布-5.17.5版本-@command-windows-python-release.md"
  scene: "发布流程 CI 闸门"
status: draft
author: iamwangbao-163-com
generated: { by: codewiki/5.17.5, at: 2026-12-21T11:14:10Z }
stale_after: 2027-06-19
origin: conversation

---

## 现象

v5.17.5 发布时 PR CI 的 Test job 报 `ImportError: cannot import name 'PY_B' from 'tests.conftest'`，且 traceback 路径是 `site-packages/tests/conftest.py`——CI 上 import 到了安装包里的旧 tests，不是仓库的 `tests/conftest.py`。本地全量测试却全绿。

## 根因

- CI（`.github/workflows/ci.yml`）用的是 `uv run pytest`（脚本入口），CWD 不进 sys.path，`from tests.conftest import PY_B`（tests/test_change_plan.py、tests/test_job_state.py、tests/test_watch.py 三处）解析到某依赖（uv.lock 中的 winloop）装进 site-packages 的顶层 `tests` 包。
- 本地绿是因为 `uv run python -m pytest` 把 CWD 放进 sys.path，仓库 `tests/` 命名空间包优先。

## 修复

ci.yml 测试命令改为与本地一致的 `uv run python -m pytest`（提交 8e2ae22），收集错误消失。

## Rationale

本地与 CI 的测试调用方式不一致时，「本地全量绿」不能作为 CI 会绿的证据；`python -m` 与脚本入口的 sys.path 语义差异是隐蔽的系统性风险。AGENTS.md 已约定命令统一用 `uv run python -m <pkg>` 形式，CI 也必须遵守同一约定。

## 排查要点

CI ImportError 指向 site-packages 路径时，先查 `.venv/Lib/site-packages/tests` 是否存在 rogue 顶层包；遍历 `*.dist-info` 目录的 RECORD 文件可定位来源依赖。
