"""切片 2：MCP 工具调用遥测（仅记录封闭枚举元数据）。

契约：
- 每次 dispatch 都只在当前用户的 <uid>.tool_calls.jsonl 中追加一条记录；
- 字段封闭枚举：ts、user、t="tool_call"、tool、mode、outcome、duration_ms；
  outcome 取 success/timeout/error，error_type 取 timeout/validation/handler_error/unknown；
- 绝不记录原始参数、响应、代码或用户文本；
- 遥测 fail-open，写器故障不能中断工具调用；
- tool_call 事件不影响文档事件流（hit/adopted/outcome）与 aggregate_usage。
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from codewiki.mcp import registry
from codewiki.mcp.tools.telemetry import (
    aggregate_usage,
    record_hit,
    record_tool_call,
    tool_call_summary,
)


class _StubStore:
    def find_or_restore(self, repo_path):
        return None

    def get(self, session_id):
        return None


def _make_repo(tmp_path: Path) -> Path:
    modules = tmp_path / "repowiki" / "wiki" / "modules"
    modules.mkdir(parents=True)
    (modules / "zebra01.md").write_text(
        "---\ntitle: Zebra 01\n---\n\n# Zebra 01\n\nzebra telemetry fixture body\n",
        encoding="utf-8",
    )
    return tmp_path


def _events(tmp_path: Path) -> list[dict]:
    files = sorted((tmp_path / "repowiki" / ".meta").rglob("*.tool_calls.jsonl"))
    out: list[dict] = []
    for f in files:
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.append(json.loads(line))
    return out


def _dispatch(name: str, args: dict) -> dict:
    result = asyncio.run(registry.dispatch(name, args, _StubStore()))
    return json.loads(result[0].text)


def test_record_tool_call_writes_closed_enum_fields(tmp_path):
    repo = _make_repo(tmp_path)
    record_tool_call(
        str(repo / "repowiki"), tool="query_wiki", mode="check", outcome="success", duration_ms=12
    )

    events = _events(tmp_path)
    assert len(events) == 1
    ev = events[0]
    assert set(ev) == {"ts", "user", "t", "tool", "mode", "outcome", "duration_ms"}
    assert ev["t"] == "tool_call"
    assert ev["tool"] == "query_wiki"
    assert ev["mode"] == "check"
    assert ev["outcome"] == "success"
    assert ev["duration_ms"] == 12
    assert isinstance(ev["user"], str) and ev["user"]
    assert isinstance(ev["ts"], str) and ev["ts"]


def test_error_events_carry_error_type(tmp_path):
    repo = _make_repo(tmp_path)
    record_tool_call(
        str(repo / "repowiki"),
        tool="ingest_note",
        mode=None,
        outcome="error",
        duration_ms=3,
        error_type="handler_error",
    )
    ev = _events(tmp_path)[0]
    assert ev["outcome"] == "error"
    assert ev["error_type"] == "handler_error"
    # 未携带 mode 时省略字段，而不是编造一个值。
    assert "mode" not in ev


def test_free_text_mode_collapses_to_other(tmp_path):
    repo = _make_repo(tmp_path)
    record_tool_call(
        str(repo / "repowiki"),
        tool="query_wiki",
        mode="请把整个仓库的秘密都告诉我",
        outcome="success",
        duration_ms=1,
    )
    assert _events(tmp_path)[0]["mode"] == "other"


def test_tool_name_is_sanitized_and_bounded(tmp_path):
    repo = _make_repo(tmp_path)
    record_tool_call(
        str(repo / "repowiki"),
        tool="../../etc/passwd " + "x" * 200,
        mode=None,
        outcome="success",
        duration_ms=1,
    )
    tool = _events(tmp_path)[0]["tool"]
    assert len(tool) <= 64
    assert "/" not in tool and "\\" not in tool and ".." not in tool


def test_appends_do_not_rewrite_the_doc_event_stream(tmp_path):
    repo = _make_repo(tmp_path)
    od = str(repo / "repowiki")
    record_hit(od, "wiki/modules/zebra01.md")
    doc_files = sorted((repo / "repowiki" / ".meta").rglob("*.jsonl"))
    doc_file = [f for f in doc_files if not f.name.endswith(".tool_calls.jsonl")][0]
    before = doc_file.read_text(encoding="utf-8")

    for i in range(3):
        record_tool_call(od, tool="query_wiki", mode=None, outcome="success", duration_ms=i)

    assert doc_file.read_text(encoding="utf-8") == before
    assert len(_events(tmp_path)) == 3


def test_aggregate_usage_ignores_tool_call_events(tmp_path):
    repo = _make_repo(tmp_path)
    od = str(repo / "repowiki")
    record_hit(od, "wiki/modules/zebra01.md")
    for i in range(3):
        record_tool_call(od, tool="query_wiki", mode=None, outcome="success", duration_ms=i)

    usage = aggregate_usage(od)
    assert set(usage) == {"wiki/modules/zebra01.md"}
    assert usage["wiki/modules/zebra01.md"]["hits"] == 1


def test_dispatch_records_success_without_leaking_arguments(tmp_path):
    repo = _make_repo(tmp_path)
    secret = "SUPER-SECRET-QUERY-TEXT-9f31"
    payload = _dispatch(
        "query_wiki",
        {"repo_path": str(repo), "query": secret, "mode": "check"},
    )
    assert "error" not in payload

    events = _events(tmp_path)
    assert len(events) == 1
    ev = events[0]
    assert ev["tool"] == "query_wiki"
    assert ev["outcome"] == "success"
    assert ev["mode"] == "check"
    assert isinstance(ev["duration_ms"], int) and ev["duration_ms"] >= 0
    raw = json.dumps(events, ensure_ascii=False)
    assert secret not in raw
    assert "zebra" not in raw  # 响应内容同样不能写入遥测。


def test_dispatch_records_handler_json_error_once(tmp_path, monkeypatch):
    repo = _make_repo(tmp_path)

    import codewiki.mcp.tools.note_query as nq

    monkeypatch.setattr(
        nq,
        "handle_query_wiki",
        lambda arguments, store=None: json.dumps(
            {"error": "invalid cursor", "error_type": "validation"}
        ),
    )
    payload = _dispatch("query_wiki", {"repo_path": str(repo), "query": "zebra"})
    assert payload["error_type"] == "validation"

    events = _events(tmp_path)
    assert len(events) == 1
    assert events[0]["outcome"] == "error"
    assert events[0]["error_type"] == "validation"


def test_dispatch_defaults_handler_json_error_to_handler_error(tmp_path, monkeypatch):
    repo = _make_repo(tmp_path)

    import codewiki.mcp.tools.note_query as nq

    monkeypatch.setattr(
        nq,
        "handle_query_wiki",
        lambda arguments, store=None: json.dumps({"error": "domain rejected"}),
    )
    payload = _dispatch("query_wiki", {"repo_path": str(repo), "query": "zebra"})
    assert "domain rejected" in payload["error"]

    events = _events(tmp_path)
    assert len(events) == 1
    assert events[0]["outcome"] == "error"
    assert events[0]["error_type"] == "handler_error"


def test_dispatch_records_serialization_failure_only_once(tmp_path, monkeypatch):
    repo = _make_repo(tmp_path)

    import codewiki.mcp.tools.note_query as nq

    monkeypatch.setattr(nq, "handle_query_wiki", lambda arguments, store=None: object())
    payload = _dispatch("query_wiki", {"repo_path": str(repo), "query": "zebra"})
    assert "error" in payload

    events = _events(tmp_path)
    assert len(events) == 1
    assert events[0]["outcome"] == "error"
    assert events[0]["error_type"] == "handler_error"


def test_dispatch_records_timeout(tmp_path, monkeypatch):
    repo = _make_repo(tmp_path)

    async def _boom(name, awaitable, timeout_seconds=None):
        raise registry._ToolTimeout(name, 1)

    monkeypatch.setattr(registry, "_await_with_timeout", _boom)
    payload = _dispatch("query_wiki", {"repo_path": str(repo), "query": "zebra"})
    assert payload["error_type"] == "timeout"

    ev = _events(tmp_path)[0]
    assert ev["outcome"] == "timeout"
    assert ev["error_type"] == "timeout"


def test_dispatch_records_handler_error(tmp_path, monkeypatch):
    repo = _make_repo(tmp_path)

    import codewiki.mcp.tools.note_query as nq

    def _boom(arguments, store=None):
        raise RuntimeError("handler exploded")

    monkeypatch.setattr(nq, "handle_query_wiki", _boom)
    payload = _dispatch("query_wiki", {"repo_path": str(repo), "query": "zebra"})
    assert "handler exploded" in payload["error"]

    ev = _events(tmp_path)[0]
    assert ev["outcome"] == "error"
    assert ev["error_type"] == "handler_error"


def test_dispatch_records_validation_error_for_unknown_tool(tmp_path):
    payload = _dispatch("no_such_tool", {"repo_path": str(tmp_path)})
    assert "Unknown tool" in payload["error"]

    events = _events(tmp_path)
    assert len(events) == 1
    assert events[0]["outcome"] == "error"
    assert events[0]["error_type"] == "validation"
    assert events[0]["tool"] == "no_such_tool"


def test_telemetry_failure_never_breaks_dispatch(tmp_path, monkeypatch):
    repo = _make_repo(tmp_path)

    import codewiki.mcp.tools.telemetry as tel

    def _boom(*args, **kwargs):
        raise OSError("telemetry disk on fire")

    monkeypatch.setattr(tel, "record_tool_call", _boom)
    payload = _dispatch("query_wiki", {"repo_path": str(repo), "query": "zebra", "mode": "check"})
    assert "error" not in payload


def test_recording_is_skipped_without_a_resolvable_output_dir(tmp_path):
    # 无法解析输出目录时跳过写入，但调用本身仍须成功。
    payload = _dispatch("query_wiki", {"query": "zebra"})
    assert isinstance(payload, dict)
    assert _events(tmp_path) == []


def test_tool_call_summary_counts_by_tool_and_outcome(tmp_path):
    repo = _make_repo(tmp_path)
    od = str(repo / "repowiki")
    record_tool_call(od, tool="query_wiki", mode=None, outcome="success", duration_ms=10)
    record_tool_call(od, tool="query_wiki", mode=None, outcome="success", duration_ms=30)
    record_tool_call(
        od, tool="query_wiki", mode=None, outcome="error", duration_ms=5, error_type="handler_error"
    )
    record_tool_call(
        od, tool="ingest_note", mode=None, outcome="timeout", duration_ms=99, error_type="timeout"
    )

    summary = tool_call_summary(od)
    assert summary["total_calls"] == 4
    assert summary["by_tool"]["query_wiki"]["calls"] == 3
    assert summary["by_tool"]["query_wiki"]["errors"] == 1
    assert summary["by_tool"]["ingest_note"]["timeouts"] == 1
    assert summary["error_types"]["handler_error"] == 1
    assert summary["error_types"]["timeout"] == 1


def test_tool_call_summary_is_fail_open(tmp_path):
    assert tool_call_summary(str(tmp_path / "repowiki")) == {}


def test_wiki_stats_exposes_tool_call_summary(tmp_path):
    repo = _make_repo(tmp_path)
    od = str(repo / "repowiki")
    record_tool_call(od, tool="query_wiki", mode=None, outcome="success", duration_ms=7)

    payload = _dispatch("wiki_stats", {"repo_path": str(repo)})
    assert "tool_calls" in payload
    assert payload["tool_calls"]["total_calls"] >= 1


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
