"""Shared pytest fixtures for MCP tool tests.

``analyzed_repo`` builds a small temp git repo (a.py → b.py → c.py plus a
tests/ dir) and runs the real analyze_repo pipeline into a fresh
:class:`SessionStore`, returning ``(tmp_path, store)``.
"""

from __future__ import annotations

import json

import git
import pytest

from codewiki.mcp import i18n
from codewiki.mcp.session import SessionStore
from codewiki.mcp.tools.analysis import handle_analyze_repo


@pytest.fixture(autouse=True)
def _pin_language_zh(monkeypatch):
    """Pin the process language to ``zh`` for every test.

    i18n resolution falls back to the OS locale (zh* -> zh, anything else
    -> en), so locale-sensitive assertions (e.g. log shard headers) pass on
    a Chinese Windows dev box but fail on an English-locale CI runner.
    Pinning makes test outcomes locale-independent.
    """
    monkeypatch.setenv("CODEWIKI_LANG", "zh")
    original = i18n.lang()
    i18n.set_lang("zh")
    yield
    i18n.set_lang(original)


PY_A = '''"""module a"""\ndef func_a():\n    return 1\n'''

PY_B = '''"""module b"""\nimport a\n\ndef func_b():\n    return a.func_a()\n\ndef func_other():\n    return 42\n'''

PY_C = '''"""module c"""\nimport b\n\ndef func_c():\n    return b.func_b()\n'''

PY_C_TEST = '''"""tests for c"""\nimport c\n\ndef test_func_c():\n    assert c.func_c() == 1\n'''


def page_body(title: str) -> str:
    """够格的页面正文——足以通过发布闸门的最小篇幅（ADR-0021）。

    ``close_session`` 会跑发布闸门：正文低于 ``conventions.publish.min_page_bytes``
    （200 字节）的页面会被回滚、job 落 ``degraded``。端到端夹具用桩正文会掩盖
    本来要验证的账本/计划行为，所以统一用这份达标正文。
    """
    return (
        f"# {title}\n\n"
        "## Positioning and Boundaries\n\n"
        f"The {title} page owns one slice of the pipeline and exposes a small, stable "
        "surface to its callers; it never reaches into sibling modules and keeps no "
        "state outside the wiki output directory.\n\n"
        "## Component Responsibilities\n\n"
        "Every component is documented with its entry points, the data it reads and "
        "the failure modes it must tolerate, so a reader can change it safely.\n"
    )


@pytest.fixture()
def analyzed_repo(tmp_path):
    """A temp git repo with a.py/b.py/c.py analyzed into a CodeWiki session."""
    (tmp_path / "a.py").write_text(PY_A, encoding="utf-8")
    (tmp_path / "b.py").write_text(PY_B, encoding="utf-8")
    (tmp_path / "c.py").write_text(PY_C, encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_c.py").write_text(PY_C_TEST, encoding="utf-8")

    repo = git.Repo.init(str(tmp_path))
    repo.git.config("user.name", "test")
    repo.git.config("user.email", "test@example.com")
    # NOTE: index.add(".") is broken on GitPython 3.1.50 Windows — it walks
    # into .git/ and stages paths like "./a.py" (prefix). Add explicit paths.
    repo.index.add(["a.py", "b.py", "c.py", "tests/test_c.py"])
    repo.index.commit("initial")

    store = SessionStore()
    resp = json.loads(
        handle_analyze_repo(
            {
                "repo_path": str(tmp_path),
                "incremental": False,
            },
            store,
        )
    )
    assert "error" not in resp, resp
    return tmp_path, store
