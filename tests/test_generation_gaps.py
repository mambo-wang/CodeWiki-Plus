"""P1-2 of ADR-0020: two generation holes.

1. ``overview.md`` used to short-circuit every module agent. The skip unit is
   now the page: a missing ``<module>.md`` is regenerated even when the
   repository overview already exists.
2. A module exception used to be swallowed with ``continue`` and the run still
   exited 0. Failures are now aggregated into :class:`ModuleGenerationError`
   after every module has had its attempt, and mirrored into an existing job
   ledger as ``degraded``.

The legacy pipeline never *creates* the ledger (MCP owns it), so these tests
also pin down that a plain run with no job leaves no ``job.json`` behind.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from codewiki.mcp.tools import job_state as js
from codewiki.src.be.backend import LLMBackend, module_page_present
from codewiki.src.be.documentation_generator import (
    DocumentationGenerator,
    ModuleGenerationError,
)
from codewiki.src.config import Config


def _paths(tmp_path: Path) -> tuple[Path, Path]:
    repo = tmp_path / "repo"
    repo.mkdir()
    docs = tmp_path / "repowiki"
    (docs / ".meta").mkdir(parents=True)
    return repo, docs


def _config(tmp_path: Path, repo: Path, docs: Path) -> Config:
    return Config(
        repo_path=str(repo),
        output_dir=str(docs),
        dependency_graph_dir=str(tmp_path / "deps"),
        docs_dir=str(docs),
        max_depth=3,
        llm_base_url="http://localhost:1",
        llm_api_key="test",
        main_model="test-model",
        cluster_model="test-model",
    )


def _seed_trees(docs: Path, tree: dict) -> None:
    for name in ("module_tree.json", "first_module_tree.json"):
        (docs / ".meta" / name).write_text(json.dumps(tree), encoding="utf-8")


class FakeBackend(LLMBackend):
    """Records agent calls; can fail named modules or write nothing at all."""

    def __init__(self, failing: tuple[str, ...] = (), write_pages: bool = True):
        self.failing = set(failing)
        self.write_pages = write_pages
        self.calls: list[tuple[tuple[str, ...], str]] = []
        self.completions = 0

    def complete(self, prompt: str, *, model=None, temperature: float = 0.0) -> str:
        self.completions += 1
        return "<OVERVIEW>\n# Repository overview\n</OVERVIEW>"

    async def run_module_agent(
        self,
        module_name: str,
        components: dict,
        core_component_ids: list,
        module_path: list,
        working_dir: str,
    ) -> dict:
        self.calls.append((tuple(module_path), module_name))
        if module_name in self.failing:
            raise RuntimeError(f"boom:{module_name}")
        if self.write_pages:
            Path(working_dir, f"{module_name}.md").write_text(
                f"# {module_name}\n", encoding="utf-8"
            )
        return {}


def _leaf(name: str) -> dict:
    return {"components": [f"{name.lower()}.py"], "children": {}}


# --- hole 1: the skip unit is the page, not the run -------------------------


def test_module_page_present_ignores_overview(tmp_path):
    _, docs = _paths(tmp_path)
    (docs / "overview.md").write_text("# overview", encoding="utf-8")

    assert module_page_present(str(docs), "Auth") is False

    (docs / "Auth.md").write_text("# Auth", encoding="utf-8")
    assert module_page_present(str(docs), "Auth") is True


def test_missing_module_page_is_regenerated_when_overview_exists(tmp_path):
    repo, docs = _paths(tmp_path)
    (docs / "overview.md").write_text("# overview", encoding="utf-8")
    _seed_trees(docs, {"Auth": _leaf("Auth")})

    fake = FakeBackend()
    generator = DocumentationGenerator(_config(tmp_path, repo, docs), backend=fake)
    asyncio.run(generator.generate_module_documentation({}, ["auth.py"]))

    assert fake.calls == [(("Auth",), "Auth")]
    assert (docs / "Auth.md").is_file()
    # overview.md itself is still skipped: page-level, not run-level.
    assert fake.completions == 0


def test_parent_page_is_generated_when_overview_exists(tmp_path):
    repo, docs = _paths(tmp_path)
    (docs / "overview.md").write_text("# overview", encoding="utf-8")
    tree = {
        "Core": {
            "components": ["core.py"],
            "children": {"Leaf": _leaf("Leaf")},
        }
    }
    _seed_trees(docs, tree)

    fake = FakeBackend()
    generator = DocumentationGenerator(_config(tmp_path, repo, docs), backend=fake)
    asyncio.run(generator.generate_module_documentation({}, ["leaf.py"]))

    # Leaf page from the agent, parent page from a completion — neither is
    # blocked by the existing overview.
    assert (docs / "Leaf.md").is_file()
    assert (docs / "Core.md").is_file()
    assert fake.completions == 1


# --- hole 2: module failures surface ---------------------------------------


def test_failed_module_raises_after_the_rest_run(tmp_path):
    repo, docs = _paths(tmp_path)
    _seed_trees(docs, {"A": _leaf("A"), "B": _leaf("B")})

    fake = FakeBackend(failing=("B",))
    generator = DocumentationGenerator(_config(tmp_path, repo, docs), backend=fake)

    with pytest.raises(ModuleGenerationError) as excinfo:
        asyncio.run(generator.generate_module_documentation({}, []))

    assert excinfo.value.failures == [("B", "boom:B")]
    assert [name for _, name in fake.calls] == ["A", "B"]
    # Partial output survives, and the overview still gets generated.
    assert (docs / "A.md").is_file()
    assert (docs / "overview.md").is_file()


def test_run_writes_metadata_before_propagating_failure(tmp_path, monkeypatch):
    repo, docs = _paths(tmp_path)
    _seed_trees(docs, {"A": _leaf("A"), "B": _leaf("B")})

    generator = DocumentationGenerator(
        _config(tmp_path, repo, docs), backend=FakeBackend(failing=("B",))
    )
    monkeypatch.setattr(
        generator.graph_builder, "build_dependency_graph", lambda *a, **kw: ({}, [], [])
    )

    with pytest.raises(ModuleGenerationError):
        asyncio.run(generator.run())

    assert (docs / ".meta" / "metadata.json").is_file()


def test_plain_run_does_not_create_a_ledger(tmp_path):
    repo, docs = _paths(tmp_path)
    _seed_trees(docs, {"A": _leaf("A")})

    generator = DocumentationGenerator(_config(tmp_path, repo, docs), backend=FakeBackend())
    asyncio.run(generator.generate_module_documentation({}, []))

    assert js.job_path(repo, docs).exists() is False


# --- ledger mirroring (only when a job already exists) ---------------------


def test_failure_marks_existing_job_degraded(tmp_path):
    repo, docs = _paths(tmp_path)
    js.start_job(repo, docs, base_commit=None)
    js.record_planned(repo, docs, ["A", "B", "overview"])
    _seed_trees(docs, {"A": _leaf("A"), "B": _leaf("B")})

    generator = DocumentationGenerator(
        _config(tmp_path, repo, docs), backend=FakeBackend(failing=("B",))
    )
    with pytest.raises(ModuleGenerationError):
        asyncio.run(generator.generate_module_documentation({}, []))

    job = js.load_job(repo, docs)
    assert job is not None
    assert job["phase"] == "degraded"
    assert [entry["code"] for entry in job["degraded"]] == ["module_failed"]
    assert "B" in job["degraded"][0]["detail"]
    # A was written, overview was written, B stayed missing.
    assert js.missing_pages(job) == ["B"]


def test_silent_agent_keeps_page_missing_in_ledger(tmp_path):
    repo, docs = _paths(tmp_path)
    js.start_job(repo, docs, base_commit=None)
    js.record_planned(repo, docs, ["A", "overview"])
    _seed_trees(docs, {"A": _leaf("A")})

    generator = DocumentationGenerator(
        _config(tmp_path, repo, docs), backend=FakeBackend(write_pages=False)
    )
    asyncio.run(generator.generate_module_documentation({}, []))

    job = js.load_job(repo, docs)
    assert job is not None
    assert js.missing_pages(job) == ["A"]
    assert job["phase"] == "generating"


# --- backends no longer early-return on overview ---------------------------


def test_pydantic_backend_runs_agent_despite_overview(tmp_path, monkeypatch):
    from codewiki.src.be import pydantic_ai_backend

    repo, docs = _paths(tmp_path)
    (docs / "overview.md").write_text("# overview", encoding="utf-8")
    (docs / ".meta" / "module_tree.json").write_text("{}", encoding="utf-8")

    class MarkerError(RuntimeError):
        pass

    class FakeAgent:
        def __init__(self, *args, **kwargs):
            pass

        async def run(self, *args, **kwargs):
            raise MarkerError("agent ran")

    monkeypatch.setattr(pydantic_ai_backend, "Agent", FakeAgent)

    cfg = _config(tmp_path, repo, docs)
    backend = object.__new__(pydantic_ai_backend.PydanticAIBackend)
    backend._config = cfg
    backend._custom_instructions = ""
    backend._fallback_models = None  # FakeAgent ignores the model handle

    with pytest.raises(MarkerError):
        asyncio.run(backend.run_module_agent("Auth", {}, [], ["Auth"], str(docs)))


# --- S1: analysis basis must not be silently absorbed ----------------------


_S1_TREE = {
    "core": {"components": ["a.py::func_a"], "children": {}},
    "mid": {"components": ["b.py::func_b"], "children": {}},
}


def _save_tree(repo: Path, store, tree: dict) -> dict:
    from codewiki.mcp.tools.module_tree import handle_save_module_tree

    return json.loads(handle_save_module_tree({"repo_path": str(repo), "module_tree": tree}, store))


def test_uncommitted_second_edit_is_not_silently_replayed(analyzed_repo):
    """端到端复现缺口 1：中断后第二次未提交改动必须重排计划，而不是重放旧计划。"""
    from codewiki.mcp.tools.analysis import handle_analyze_repo

    repo, store = analyzed_repo

    _save_tree(repo, store, _S1_TREE)  # first tree: no plan
    planned = _save_tree(repo, store, _S1_TREE)
    assert "change_plan" in planned, planned

    # 上一次尝试没有关闭会话（模拟中断），随后出现第二次未提交改动。
    (repo / "b.py").write_text(
        '"""module b"""\nimport a\n\ndef func_b():\n    return a.func_a() + 1\n',
        encoding="utf-8",
    )
    resp = json.loads(handle_analyze_repo({"repo_path": str(repo)}, store))
    assert "error" not in resp, resp

    replayed = _save_tree(repo, store, _S1_TREE)  # 同一棵树
    assert replayed["change_plan"]["basis_reason"] == "basis_changed", replayed["change_plan"]
    assert "mid" in replayed["change_plan"]["pending_pages"]


def test_schema_edit_visible_on_no_changes_path(analyzed_repo, monkeypatch):
    """缺口 3：只改约定时，no_changes 分支不得静默。"""
    from codewiki.mcp.cache import AnalysisCache
    from codewiki.mcp.tools.analysis import handle_analyze_repo

    repo, store = analyzed_repo
    output = repo / "repowiki"
    schema = output / "schema.yaml"
    assert schema.is_file(), "analyze_repo should have generated schema.yaml"

    monkeypatch.setattr(AnalysisCache, "is_fresh", lambda self: True)
    monkeypatch.setattr(
        AnalysisCache,
        "detect_changes",
        lambda self: {"no_changes": True, "changed_files": [], "method": "git"},
    )

    schema.write_text(
        schema.read_text(encoding="utf-8").replace("version: 1", "version: 2", 1),
        encoding="utf-8",
    )

    resp = json.loads(handle_analyze_repo({"repo_path": str(repo)}, store))

    assert resp["changes"]["no_changes"] is True
    assert resp["basis_changed"] == ["schema_fingerprint"], resp
    assert "分析基准已变化" in resp["hint"]
    assert resp["job"]["phase"] == "done"  # 仍然不触发全量重生成（D9）


def test_hint_does_not_say_skip_when_basis_changed(analyzed_repo):
    repo, store = analyzed_repo
    output = repo / "repowiki"

    _save_tree(repo, store, _S1_TREE)
    planned = _save_tree(repo, store, _S1_TREE)
    assert planned["change_plan"]["pending_pages"] == []

    schema = output / "schema.yaml"
    schema.write_text(
        schema.read_text(encoding="utf-8").replace("version: 1", "version: 2", 1),
        encoding="utf-8",
    )

    replayed = _save_tree(repo, store, _S1_TREE)
    assert replayed["change_plan"]["basis_reason"] == "basis_changed"
    assert replayed["change_plan"]["pending_pages"] == []
    assert "skip page generation" not in replayed["hint"]
    assert "分析基准已变化" in replayed["hint"]


# --- S2-B: publish gate + rollback journal ---------------------------------


def test_close_rolls_back_a_page_that_fails_the_gate(analyzed_repo):
    """PG13：端到端——本次新建的页面未过闸门时必须回滚，job 记为 degraded。"""
    from codewiki.mcp.tools import publish_gate
    from codewiki.mcp.tools.close_session import handle_close_session
    from codewiki.mcp.tools.doc_writer import handle_write_doc_file

    repo, store = analyzed_repo
    output = repo / "repowiki"

    _save_tree(repo, store, {"core": {"components": ["a.py::func_a"], "children": {}}})

    written = json.loads(
        asyncio.run(
            handle_write_doc_file(
                {
                    "repo_path": str(repo),
                    "filename": "core.md",
                    "page_type": "module",
                    "content": "# core\n\nstub\n",
                },
                store,
            )
        )
    )
    assert written.get("status") == "created", written
    page = output / "wiki" / "modules" / "core.md"
    assert page.is_file()

    closed = json.loads(handle_close_session({"repo_path": str(repo)}, store))

    assert closed["publish"]["mode"] == "enforce"
    # core is a stub (too small) and overview never reached disk — both block.
    assert closed["publish"]["blocked"] == 2
    assert closed["publish"]["rolled_back"] == 1
    assert not page.exists()  # created by this attempt → rolled back to "absent"
    assert closed["job"]["phase"] == "degraded"
    # The rolled-back page re-enters missing; overview was never written.
    assert closed["job"]["missing_pages"] == ["core", "overview"]
    assert "publish" in {e["stage"] for e in js.load_job(repo, output)["degraded"]}
    # The journal is consumed by the gate.
    job_id = closed["job"]["job_id"]
    assert not publish_gate.journal_path(repo, output, job_id).exists()
