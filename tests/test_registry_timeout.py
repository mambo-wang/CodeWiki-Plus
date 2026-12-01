"""get_task_context 响应截止时间的回归测试。"""

import asyncio
import json
import threading
import time
from types import SimpleNamespace

from mcp.types import Tool, TextContent

from codewiki.mcp import registry as reg


def _install_tool(monkeypatch, name, mode, handler):
    tool = reg.ToolDef(
        schema=Tool(
            name=name,
            description="超时测试",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        handler_path=f"fakemodule:{name}",
        mode=mode,
        takes_store=False,
    )
    monkeypatch.setitem(reg.REGISTRY, name, tool)
    monkeypatch.setattr(
        reg.importlib,
        "import_module",
        lambda _path: SimpleNamespace(**{name: handler}),
    )


def _payload(result):
    assert isinstance(result, list) and isinstance(result[0], TextContent)
    return json.loads(result[0].text)


def test_only_get_task_context_async_times_out_without_cancelling(monkeypatch):
    completed = []

    async def slow(arguments):
        await asyncio.sleep(0.08)
        completed.append(True)
        return {"ok": True}

    _install_tool(monkeypatch, "get_task_context", "async", slow)
    monkeypatch.setattr(reg, "_GET_TASK_CONTEXT_TIMEOUT_SECONDS", 0.01)

    async def scenario():
        result = await reg.dispatch("get_task_context", {}, None)
        await asyncio.sleep(0.12)
        return result

    payload = _payload(asyncio.run(scenario()))

    assert payload["error_type"] == "timeout"
    assert payload["tool"] == "get_task_context"
    assert payload["timeout_seconds"] == 0.01
    assert completed == [True]


def test_get_task_context_thread_timeout_allows_work_to_finish(monkeypatch):
    completed = threading.Event()

    def slow(arguments):
        time.sleep(0.08)
        completed.set()
        return {"ok": True}

    _install_tool(monkeypatch, "get_task_context", "thread", slow)
    monkeypatch.setattr(reg, "_GET_TASK_CONTEXT_TIMEOUT_SECONDS", 0.01)

    payload = _payload(asyncio.run(reg.dispatch("get_task_context", {}, None)))

    assert payload["error_type"] == "timeout"
    assert completed.wait(1)


def test_other_async_tools_keep_waiting(monkeypatch):
    async def slow(arguments):
        await asyncio.sleep(0.02)
        return {"ok": True}

    _install_tool(monkeypatch, "query_wiki", "async", slow)
    monkeypatch.setattr(reg, "_GET_TASK_CONTEXT_TIMEOUT_SECONDS", 0.001)

    payload = _payload(asyncio.run(reg.dispatch("query_wiki", {}, None)))

    assert payload == {"ok": True}


def test_main_thread_mode_remains_exempt(monkeypatch):
    def immediate(arguments):
        return {"ok": True}

    _install_tool(monkeypatch, "get_task_context", "main_thread", immediate)
    monkeypatch.setattr(reg, "_GET_TASK_CONTEXT_TIMEOUT_SECONDS", 0.001)

    payload = _payload(asyncio.run(reg.dispatch("get_task_context", {}, None)))

    assert payload == {"ok": True}


def test_handler_timeout_error_is_not_misclassified(monkeypatch):
    async def fails(arguments):
        raise TimeoutError("handler timeout")

    _install_tool(monkeypatch, "get_task_context", "async", fails)
    monkeypatch.setattr(reg, "_GET_TASK_CONTEXT_TIMEOUT_SECONDS", 1.0)

    payload = _payload(asyncio.run(reg.dispatch("get_task_context", {}, None)))

    assert payload == {"error": "handler timeout"}


def test_registry_has_no_per_tool_timeout_and_keeps_output_dir_retired():
    assert "timeout_seconds" not in reg.ToolDef.__dataclass_fields__
    prompt_schema = reg.REGISTRY["get_prompt"].schema.inputSchema
    assert "output_dir" not in prompt_schema["properties"]
