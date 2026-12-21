"""S1 分析基准指纹（``codewiki/mcp/tools/basis.py``）。

覆盖：schema 语义规范化（注释/键顺序/缩进不算漂移，语义改动必须算）、
绕过 ``load_schema`` 的进程缓存、``current_basis`` 对既有指纹函数的委托、
``changed_files_digest`` 的归一化与确定性，以及 ``diff_basis`` 的「未知不算漂移」。
"""

from __future__ import annotations

import json
from pathlib import Path

from codewiki.mcp.tools import basis
from codewiki.mcp.tools.page_manifest import compute_code_fingerprint


def _write_schema(output: Path, text: str) -> None:
    output.mkdir(parents=True, exist_ok=True)
    (output / "schema.yaml").write_text(text, encoding="utf-8")


SCHEMA_A = """# 顶层注释
version: 1
conventions:
  module_naming: snake_case
required_sections:
  - 概述
  - 职责
"""

SCHEMA_A_REORDERED = """required_sections:
  - 概述
  - 职责
conventions:
    module_naming: snake_case   # 行尾注释
version: 1
"""


def test_schema_fingerprint_ignores_comments_and_key_order(tmp_path):
    _write_schema(tmp_path, SCHEMA_A)
    first = basis.compute_schema_fingerprint(tmp_path)

    _write_schema(tmp_path, SCHEMA_A_REORDERED)
    second = basis.compute_schema_fingerprint(tmp_path)

    assert first is not None
    assert first == second


def test_schema_fingerprint_changes_on_semantic_edit(tmp_path):
    _write_schema(tmp_path, SCHEMA_A)
    before = basis.compute_schema_fingerprint(tmp_path)

    _write_schema(tmp_path, SCHEMA_A.replace("  - 职责\n", "  - 职责\n  - 依赖\n"))
    after = basis.compute_schema_fingerprint(tmp_path)

    assert before != after


def test_schema_fingerprint_missing_and_corrupt(tmp_path):
    assert basis.compute_schema_fingerprint(tmp_path) is None

    _write_schema(tmp_path, "version: [unclosed\n  bad: : :\n")
    corrupt = basis.compute_schema_fingerprint(tmp_path)
    assert corrupt is not None and corrupt.startswith("sha256:")

    _write_schema(tmp_path, SCHEMA_A)
    healthy = basis.compute_schema_fingerprint(tmp_path)

    # 损坏 → 修好 必须读作漂移，而不是「无法比较」。
    assert corrupt != healthy


def test_schema_fingerprint_bypasses_process_cache(tmp_path):
    from codewiki.mcp.tools import page_router

    _write_schema(tmp_path, SCHEMA_A)
    page_router.load_schema(tmp_path)  # 预热进程级缓存
    before = basis.compute_schema_fingerprint(tmp_path)

    _write_schema(tmp_path, SCHEMA_A.replace("  - 职责\n", "  - 依赖\n"))
    after = basis.compute_schema_fingerprint(tmp_path)

    assert before != after


def test_current_basis_delegates_code_fingerprint(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    output = tmp_path / "repowiki"
    meta = output / ".meta"
    meta.mkdir(parents=True)
    (meta / "module_tree.json").write_text(json.dumps({"A": {}}), encoding="utf-8")
    (meta / "symbol_map.json").write_text(json.dumps({"A": "a.py"}), encoding="utf-8")

    sampled = basis.current_basis(repo, output)

    assert set(sampled) == {"base_commit", "code_fingerprint", "schema_fingerprint", "fingerprint"}
    assert sampled["code_fingerprint"] == compute_code_fingerprint(output)
    assert sampled["fingerprint"].startswith("sha256:")

    (meta / "symbol_map.json").unlink()
    assert basis.current_basis(repo, output)["code_fingerprint"] is None


def test_changed_files_digest_normalizes_and_sorts():
    first = basis.changed_files_digest(["b.py", "a.py"])
    second = basis.changed_files_digest(["a.py", "b.py", " "])

    assert first == second
    assert basis.changed_files_digest(["a.py", "dir\\b.py"]) == basis.changed_files_digest(
        ["dir/b.py", "a.py"]
    )
    # 空列表是可比状态，不是 None。
    empty = basis.changed_files_digest([])
    assert empty.startswith("sha256:")
    assert empty == basis.changed_files_digest([])


def test_diff_basis_unknown_is_empty():
    new = {
        "base_commit": "a",
        "code_fingerprint": "b",
        "schema_fingerprint": "c",
        "fingerprint": "x",
    }

    assert basis.diff_basis(None, new) == []
    assert basis.diff_basis(new, None) == []
    assert basis.diff_basis({}, new) == []
    assert basis.diff_basis({"base_commit": "a"}, new) == []

    same = dict(new)
    assert basis.diff_basis(new, same) == []

    drifted = dict(new, schema_fingerprint="z")
    assert basis.diff_basis(new, drifted) == ["schema_fingerprint"]
