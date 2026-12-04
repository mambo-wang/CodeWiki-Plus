"""Ticket 02 (dependency-summary injection) unit tests.

Covers:
- write_doc_file(summary=...) persists to .meta/module_summaries.json
- get_processing_order returns dependency_summaries built from component
  depends_on edges + module-tree ownership
- budget truncation (per-module cap, total cap)
- graceful degradation (missing file, malformed JSON, no components)
"""

from __future__ import annotations

import json
from pathlib import Path

from codewiki.mcp.tools.doc_writer import _save_module_summary
from codewiki.mcp.tools.module_tree import (
    _build_dependency_summaries,
    _load_module_summaries,
    _MODULE_SUMMARY_CHAR_CAP,
    _MODULE_SUMMARY_TOTAL_CHAR_CAP,
)
from codewiki.src.config import MODULE_SUMMARIES_FILENAME, meta_join


# --------------------------------------------------------------------------- #
# _save_module_summary / _load_module_summaries round-trip
# --------------------------------------------------------------------------- #


def test_save_then_load_round_trips(tmp_path: Path):
    key = _save_module_summary(tmp_path, "Auth.md", "Handles auth tokens.")

    assert key == "Auth"
    loaded = _load_module_summaries(tmp_path)
    assert loaded == {"Auth": "Handles auth tokens."}


def test_save_overwrites_existing_key(tmp_path: Path):
    _save_module_summary(tmp_path, "Auth.md", "old")
    _save_module_summary(tmp_path, "Auth.md", "new")

    assert _load_module_summaries(tmp_path) == {"Auth": "new"}


def test_save_keeps_other_keys(tmp_path: Path):
    _save_module_summary(tmp_path, "Auth.md", "auth summary")
    _save_module_summary(tmp_path, "Billing.md", "billing summary")

    loaded = _load_module_summaries(tmp_path)
    assert loaded == {"Auth": "auth summary", "Billing": "billing summary"}


def test_load_missing_file_returns_empty(tmp_path: Path):
    assert _load_module_summaries(tmp_path) == {}


def test_load_malformed_json_returns_empty(tmp_path: Path):
    path = Path(meta_join(str(tmp_path), MODULE_SUMMARIES_FILENAME))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json", encoding="utf-8")

    assert _load_module_summaries(tmp_path) == {}


def test_load_non_dict_json_returns_empty(tmp_path: Path):
    path = Path(meta_join(str(tmp_path), MODULE_SUMMARIES_FILENAME))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(["a", "b"]), encoding="utf-8")

    assert _load_module_summaries(tmp_path) == {}


# --------------------------------------------------------------------------- #
# _build_dependency_summaries
# --------------------------------------------------------------------------- #


class _FakeComponent:
    def __init__(self, depends_on: set[str] | None = None):
        self.depends_on = depends_on or set()


def _tree(**modules: list[str]) -> dict:
    return {name: {"components": ids} for name, ids in modules.items()}


def test_build_injects_summary_for_direct_dependency():
    tree = _tree(
        App=["app.py::main"],
        Auth=["auth.py::login"],
    )
    components = {
        "app.py::main": _FakeComponent(depends_on={"auth.py::login"}),
        "auth.py::login": _FakeComponent(),
    }
    summaries = {"Auth": "Handles auth tokens."}

    result = _build_dependency_summaries(tree, summaries, components)

    assert result == {
        "App": [{"module": "Auth", "summary": "Handles auth tokens."}]
    }


def test_build_skips_dependency_without_summary():
    tree = _tree(App=["app.py::main"], Auth=["auth.py::login"])
    components = {
        "app.py::main": _FakeComponent(depends_on={"auth.py::login"}),
    }
    summaries = {}  # Auth has no persisted summary yet

    result = _build_dependency_summaries(tree, summaries, components)

    assert result == {}


def test_build_truncates_long_summary_to_char_cap():
    tree = _tree(App=["app.py::main"], Auth=["auth.py::login"])
    components = {
        "app.py::main": _FakeComponent(depends_on={"auth.py::login"}),
    }
    long_summary = "x" * (_MODULE_SUMMARY_CHAR_CAP + 100)
    summaries = {"Auth": long_summary}

    result = _build_dependency_summaries(tree, summaries, components)

    injected = result["App"][0]["summary"]
    assert len(injected) == _MODULE_SUMMARY_CHAR_CAP + 1  # cap + ellipsis
    assert injected.endswith("…")


def test_build_respects_total_char_cap():
    # 10 dependencies × 800-char summaries = 8000 chars > 6000 total cap.
    dep_ids = {f"m{i}.py::f" for i in range(10)}
    tree = _tree(App=["app.py::main"])
    components = {
        "app.py::main": _FakeComponent(depends_on=dep_ids),
    }
    summaries = {f"M{i}": str(i) * 800 for i in range(10)}
    for i in range(10):
        tree[f"M{i}"] = {"components": [f"m{i}.py::f"]}

    result = _build_dependency_summaries(tree, summaries, components)

    injected = result["App"]
    total = sum(len(e["summary"]) for e in injected)
    assert total <= _MODULE_SUMMARY_TOTAL_CHAR_CAP + _MODULE_SUMMARY_CHAR_CAP
    assert len(injected) < 10  # total cap stops injection before all ten fit


def test_build_normalizes_space_and_case_in_module_names():
    tree = _tree(
        App=["app.py::main"],
        **{"Auth Service": ["auth.py::login"]},
    )
    components = {
        "app.py::main": _FakeComponent(depends_on={"auth.py::login"}),
    }
    # Summary key comes from doc filename stem: "auth_service"
    summaries = {"auth_service": "Handles auth tokens."}

    result = _build_dependency_summaries(tree, summaries, components)

    assert result == {
        "App": [{"module": "Auth Service", "summary": "Handles auth tokens."}]
    }


def test_build_without_components_returns_empty():
    tree = _tree(App=["app.py::main"], Auth=["auth.py::login"])
    summaries = {"Auth": "Handles auth tokens."}

    assert _build_dependency_summaries(tree, summaries, None) == {}
    assert _build_dependency_summaries(tree, summaries, {}) == {}


def test_build_walks_children_modules():
    tree = {
        "Core": {
            "components": ["core.py::x"],
            "children": {
                "Auth": {"components": ["auth.py::login"]},
            },
        },
        "App": {"components": ["app.py::main"]},
    }
    components = {
        "app.py::main": _FakeComponent(depends_on={"auth.py::login"}),
    }
    summaries = {"Auth": "Handles auth tokens."}

    result = _build_dependency_summaries(tree, summaries, components)

    assert result == {
        "App": [{"module": "Auth", "summary": "Handles auth tokens."}]
    }


def test_build_excludes_self_dependency():
    tree = _tree(App=["app.py::main", "app.py::helper"])
    components = {
        "app.py::main": _FakeComponent(depends_on={"app.py::helper"}),
    }
    summaries = {"App": "self summary"}

    result = _build_dependency_summaries(tree, summaries, components)

    assert result == {}
