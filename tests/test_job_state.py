"""Generation job ledger (ADR-0020 decision 1-2) — ``.meta/job.json``.

Covers: create/resume/rebuild tiers, planned/written counters, the degraded
vs done split, fail-open reads on corrupt ledgers, and atomic writes.
"""

from __future__ import annotations

import json

from codewiki.mcp.tools import job_state as js


def _paths(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    output = tmp_path / "repowiki"
    output.mkdir()
    return repo, output


def _page_body(title: str) -> str:
    """A realistic page body — long enough to clear the publish gate.

    ``close_session`` runs the publish gate (ADR-0021), which blocks any page
    whose body is under ``conventions.publish.min_page_bytes`` (200 bytes). A
    stub body would roll the page back and close the job ``degraded``, hiding
    what the ledger wiring test is actually about.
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


def test_start_job_creates_ledger(tmp_path):
    repo, output = _paths(tmp_path)
    job = js.start_job(repo, output, base_commit="abc123")

    assert job is not None
    assert job["phase"] == "analyzing"
    assert job["attempt"] == 1
    assert job["resume"] == "rebuild"
    assert job["base_commit"] == "abc123"
    assert job["job_id"]

    on_disk = js.job_path(repo, output)
    assert on_disk.is_file()
    assert json.loads(on_disk.read_text(encoding="utf-8"))["job_id"] == job["job_id"]


def test_resume_partial_bumps_attempt_and_keeps_identity(tmp_path):
    repo, output = _paths(tmp_path)
    first = js.start_job(repo, output, base_commit="abc123")
    js.record_planned(repo, output, ["a", "b", "c"])
    js.mark_page_written(repo, output, "a.md")

    second = js.start_job(repo, output, base_commit="abc123")

    assert second is not None
    assert second["job_id"] == first["job_id"]
    assert second["attempt"] == 2
    assert second["resume"] == "partial"
    assert second["phase"] == "analyzing"
    assert js.missing_pages(second) == ["b", "c"]


def test_resumed_complete_job_is_persisted(tmp_path):
    repo, output = _paths(tmp_path)
    js.start_job(repo, output, base_commit="abc123")
    js.record_planned(repo, output, ["a"])
    js.mark_page_written(repo, output, "a.md")

    second = js.start_job(repo, output, base_commit="abc123")

    assert second is not None
    assert second["resume"] == "persisted"
    assert js.missing_pages(second) == []


def test_moved_baseline_forces_rebuild(tmp_path):
    repo, output = _paths(tmp_path)
    first = js.start_job(repo, output, base_commit="abc123")
    js.record_planned(repo, output, ["a"])

    second = js.start_job(repo, output, base_commit="def456")

    assert second is not None
    assert second["job_id"] != first["job_id"]
    assert second["resume"] == "rebuild"
    assert second["attempt"] == 1
    assert second["base_commit"] == "def456"


def test_planned_and_written_counters(tmp_path):
    repo, output = _paths(tmp_path)
    js.start_job(repo, output)
    job = js.record_planned(repo, output, ["b", "a", "a"])

    assert job is not None
    assert job["phase"] == "planned"
    assert job["pages"]["planned"] == 2
    assert job["pages"]["planned_keys"] == ["a", "b"]
    assert job["pages"]["missing"] == ["a", "b"]

    job = js.mark_page_written(repo, output, "a.md")
    assert job is not None
    assert job["phase"] == "generating"
    assert job["pages"]["written"] == 1
    assert job["pages"]["missing"] == ["b"]

    # Re-writing the same page is idempotent for module pages.
    job = js.mark_page_written(repo, output, "a.md")
    assert job is not None
    assert job["pages"]["written"] == 1

    job = js.mark_page_written(repo, output, "overview.md", page_type="overview")
    assert job is not None
    assert job["pages"]["other_written"] == 1
    assert job["pages"]["written"] == 1


def test_planned_key_counts_regardless_of_page_type(tmp_path):
    repo, output = _paths(tmp_path)
    js.start_job(repo, output)
    js.record_planned(repo, output, ["overview", "a"])
    js.mark_page_written(repo, output, "a.md")

    job = js.mark_page_written(repo, output, "overview.md", page_type="overview")

    assert job is not None
    assert job["pages"]["written"] == 2
    assert js.missing_pages(job) == []


def test_default_module_type_settles_canonical_overview_write(tmp_path):
    repo, output = _paths(tmp_path)
    js.start_job(repo, output)
    js.record_planned(repo, output, ["overview"])

    job = js.mark_page_written(
        repo,
        output,
        "overview.md",
        page_key="wiki/overview.md",
    )

    assert job is not None
    assert job["pages"]["written"] == 1
    assert job["pages"]["other_written"] == 0
    assert js.missing_pages(job) == []


def test_same_stem_query_does_not_settle_planned_module(tmp_path):
    repo, output = _paths(tmp_path)
    js.start_job(repo, output)
    js.record_planned(repo, output, ["Core"])

    job = js.mark_page_written(
        repo,
        output,
        "Core.md",
        page_type="query",
        page_key="wiki/queries/Core.md",
    )

    assert job is not None
    assert job["pages"]["written"] == 0
    assert job["pages"]["other_written"] == 1
    assert js.missing_pages(job) == ["Core"]


def test_other_partition_module_does_not_settle_current_planned_module(tmp_path):
    repo, output = _paths(tmp_path)
    js.start_job(repo, output)
    js.record_planned(repo, output, ["Core"])

    job = js.mark_page_written(
        repo,
        output,
        "Core.md",
        page_type="module",
        page_key="wiki/modules/b/Core.md",
        module_repo="a",
    )

    assert job is not None
    assert job["pages"]["written"] == 0
    assert job["pages"]["other_written"] == 1
    assert js.missing_pages(job) == ["Core"]


def test_finish_done_when_nothing_missing(tmp_path):
    repo, output = _paths(tmp_path)
    js.start_job(repo, output)
    js.record_planned(repo, output, ["a"])
    js.mark_page_written(repo, output, "a.md")

    job = js.finish_job(repo, output)

    assert job is not None
    assert job["phase"] == "done"
    assert job["finished_at"]
    summary = js.job_summary(job)
    assert summary is not None
    assert summary["pages"]["missing"] == 0


def test_degraded_is_resumable_and_closes_as_done(tmp_path):
    repo, output = _paths(tmp_path)
    js.start_job(repo, output)
    js.record_planned(repo, output, ["a", "b"])
    js.mark_page_written(repo, output, "a.md")

    job = js.finish_job(repo, output)
    assert job is not None
    assert job["phase"] == "degraded"
    assert js.missing_pages(job) == ["b"]

    # A resumed attempt refills the lost page and closes as ``done``.
    resumed = js.start_job(repo, output)
    assert resumed is not None
    assert resumed["resume"] == "partial"
    js.mark_page_written(repo, output, "b.md")
    job = js.finish_job(repo, output)

    assert job is not None
    assert job["phase"] == "done"


def test_degraded_history_does_not_block_done_after_resume(tmp_path):
    repo, output = _paths(tmp_path)
    js.start_job(repo, output)
    js.record_degraded(repo, output, stage="module", code="module_failed")

    resumed = js.start_job(repo, output)
    closed = js.finish_job(repo, output)

    assert resumed is not None
    assert resumed["resume"] == "persisted"
    assert closed is not None
    assert closed["phase"] == "done"
    assert [entry["code"] for entry in closed["degraded"]] == ["module_failed"]


def test_done_rejects_later_page_writes(tmp_path):
    repo, output = _paths(tmp_path)
    js.start_job(repo, output)
    js.record_planned(repo, output, ["a"])
    js.mark_page_written(repo, output, "a.md")
    js.finish_job(repo, output)

    job = js.mark_page_written(repo, output, "late.md")

    assert job is not None
    assert job["phase"] == "done"
    assert job["pages"]["written"] == 1


def test_failed_is_final(tmp_path):
    repo, output = _paths(tmp_path)
    js.start_job(repo, output)
    js.set_phase(repo, output, "failed")

    assert js.finish_job(repo, output) is None or js.load_job(repo, output)["phase"] == "failed"
    job = js.set_phase(repo, output, "generating")
    assert job is not None
    assert job["phase"] == "failed"


def test_degraded_record_and_summary(tmp_path):
    repo, output = _paths(tmp_path)
    js.start_job(repo, output)
    job = js.record_degraded(repo, output, stage="relation", code="relation_skipped", detail="x")

    assert job is not None
    assert job["degraded"][0]["code"] == "relation_skipped"
    assert js.job_summary(job)["degraded_count"] == 1


def test_unknown_phase_is_ignored(tmp_path):
    repo, output = _paths(tmp_path)
    js.start_job(repo, output)

    job = js.set_phase(repo, output, "sorting")

    assert job is not None
    assert job["phase"] == "analyzing"


def test_corrupt_ledger_is_fail_open(tmp_path):
    repo, output = _paths(tmp_path)
    path = js.job_path(repo, output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json", encoding="utf-8")

    assert js.load_job(repo, output) is None
    assert js.missing_pages(js.load_job(repo, output)) == []

    job = js.start_job(repo, output, base_commit="abc")
    assert job is not None
    assert job["resume"] == "rebuild"
    assert json.loads(path.read_text(encoding="utf-8"))["job_id"] == job["job_id"]


def test_updates_without_a_job_are_noops(tmp_path):
    repo, output = _paths(tmp_path)

    assert js.set_phase(repo, output, "planned") is None
    assert js.record_planned(repo, output, ["a"]) is None
    assert js.mark_page_written(repo, output, "a.md") is None
    assert js.finish_job(repo, output) is None
    assert not js.job_path(repo, output).exists()


def test_write_leaves_no_tmp_files(tmp_path):
    repo, output = _paths(tmp_path)
    js.start_job(repo, output)
    js.record_planned(repo, output, ["a"])

    leftovers = list(js.job_path(repo, output).parent.glob("job.json.*"))
    assert leftovers == []


def test_job_summary_exposes_missing_pages_but_not_full_key_lists(tmp_path):
    repo, output = _paths(tmp_path)
    js.start_job(repo, output)
    js.record_planned(repo, output, ["a", "b"])
    js.mark_page_written(repo, output, "a.md")

    summary = js.job_summary(js.load_job(repo, output))
    assert summary is not None
    assert set(summary["pages"]) == {"planned", "written", "other_written", "missing"}
    # Missing pages are the actionable resume input; planned/written stay on disk.
    assert summary["missing_pages"] == ["b"]
    assert "planned_keys" not in summary
    assert "written_keys" not in summary
    assert js.job_summary(None) is None


def test_ledger_is_wired_through_analyze_plan_write_close(analyzed_repo):
    """End-to-end: analyze_repo → save_module_tree → write_doc_file → close."""
    import asyncio

    from codewiki.mcp.tools.close_session import handle_close_session
    from codewiki.mcp.tools.doc_writer import handle_write_doc_file
    from codewiki.mcp.tools.module_tree import handle_save_module_tree

    repo, store = analyzed_repo
    output = repo / "repowiki"

    job = js.load_job(repo, output)
    assert job is not None
    assert job["phase"] == "analyzed"
    assert job["artifacts"]["module_tree"].endswith("module_tree.json")

    saved = json.loads(
        handle_save_module_tree(
            {
                "repo_path": str(repo),
                "module_tree": {"core": {"components": ["a.py::func_a"]}},
            },
            store,
        )
    )
    assert saved["status"] == "saved", saved

    job = js.load_job(repo, output)
    assert job is not None
    assert job["phase"] == "planned"
    assert js.missing_pages(job) == ["core", "overview"]
    # The response view handed to the host agent carries the same keys, so a
    # partial resume has something to work from.
    assert js.job_summary(job)["missing_pages"] == ["core", "overview"]

    for filename, page_type in (("core.md", "module"), ("overview.md", "overview")):
        written = json.loads(
            asyncio.run(
                handle_write_doc_file(
                    {
                        "repo_path": str(repo),
                        "filename": filename,
                        "page_type": page_type,
                        "content": _page_body(filename[:-3]),
                    },
                    store,
                )
            )
        )
        assert written.get("status") == "created", written

    job = js.load_job(repo, output)
    assert job is not None
    assert js.missing_pages(job) == []

    closed = json.loads(handle_close_session({"repo_path": str(repo)}, store))
    assert closed["status"] == "closed", closed
    assert closed["job"]["phase"] == "done"
    assert closed["job"]["pages"] == {"planned": 2, "written": 2, "other_written": 0, "missing": 0}
    assert closed["job"]["missing_pages"] == []
    # The publish gate ran and found nothing to roll back.
    assert closed["publish"]["blocked"] == 0
    assert closed["publish"]["validated"] == 2

    metadata = json.loads((output / ".meta" / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["job_id"] == closed["job"]["job_id"]


def test_close_reports_missing_pages_as_degraded(analyzed_repo):
    """Closing with planned-but-unwritten pages must not claim success."""
    from codewiki.mcp.tools.close_session import handle_close_session
    from codewiki.mcp.tools.module_tree import handle_save_module_tree

    repo, store = analyzed_repo

    handle_save_module_tree(
        {"repo_path": str(repo), "module_tree": {"core": {"components": ["a.py::func_a"]}}},
        store,
    )

    closed = json.loads(handle_close_session({"repo_path": str(repo)}, store))
    assert closed["status"] == "closed", closed
    assert closed["job"]["phase"] == "degraded"
    assert closed["job"]["pages"]["missing"] == 2


def test_no_changes_run_closes_the_ledger(analyzed_repo, monkeypatch):
    """The no_changes early return must not leave a job stuck in analyzing."""
    from codewiki.mcp.cache import AnalysisCache
    from codewiki.mcp.tools.analysis import handle_analyze_repo

    repo, store = analyzed_repo
    output = repo / "repowiki"

    # The tmp repo's repowiki/ is untracked, so a real detect_changes would
    # report doc churn; pin the no_changes branch directly.
    monkeypatch.setattr(AnalysisCache, "is_fresh", lambda self: True)
    monkeypatch.setattr(
        AnalysisCache,
        "detect_changes",
        lambda self: {"no_changes": True, "changed_files": [], "method": "git"},
    )

    resp = json.loads(handle_analyze_repo({"repo_path": str(repo)}, store))

    assert resp["changes"]["no_changes"] is True, resp.get("changes")
    assert resp["job"]["phase"] == "done"
    assert js.load_job(repo, output)["phase"] == "done"


# --- S1: analysis basis (resume_reason / basis_changed) ---------------------


def _basis(**overrides) -> dict:
    parts = {
        "base_commit": "abc123",
        "code_fingerprint": "sha256:code-1",
        "schema_fingerprint": "sha256:schema-1",
    }
    parts.update(overrides)
    return {**parts, "fingerprint": "sha256:" + json.dumps(parts, sort_keys=True)[:8]}


def test_code_fingerprint_drift_forces_rebuild(tmp_path):
    repo, output = _paths(tmp_path)
    first = js.start_job(repo, output, base_commit="abc123", basis=_basis())
    js.record_planned(repo, output, ["a", "b"])

    second = js.start_job(
        repo, output, base_commit="abc123", basis=_basis(code_fingerprint="sha256:code-2")
    )

    assert second is not None
    assert second["resume"] == "rebuild"
    assert second["resume_reason"] == "basis_changed"
    assert second["basis_changed"] == ["code_fingerprint"]
    assert second["job_id"] != first["job_id"]
    assert second["attempt"] == 1


def test_schema_only_drift_keeps_tier_and_reports(tmp_path):
    repo, output = _paths(tmp_path)
    first = js.start_job(repo, output, base_commit="abc123", basis=_basis())
    js.record_planned(repo, output, ["a", "b"])
    js.mark_page_written(repo, output, "a.md")

    second = js.start_job(
        repo, output, base_commit="abc123", basis=_basis(schema_fingerprint="sha256:schema-2")
    )

    assert second is not None
    # 约定变更不推翻档位：rebuild 会清空 written_keys，等于逼一次全量重生成。
    assert second["resume"] == "partial"
    assert second["job_id"] == first["job_id"]
    assert second["basis_changed"] == ["schema_fingerprint"]
    assert second["resume_reason"] == "missing_pages"


def test_legacy_job_without_basis_is_not_rebuilt(tmp_path):
    repo, output = _paths(tmp_path)
    first = js.start_job(repo, output, base_commit="abc123")
    js.record_planned(repo, output, ["a"])
    # 模拟升级前落盘的账本：没有 basis 字段。
    path = js.job_path(repo, output)
    legacy = json.loads(path.read_text(encoding="utf-8"))
    legacy.pop("basis", None)
    legacy.pop("resume_reason", None)
    legacy.pop("basis_changed", None)
    path.write_text(json.dumps(legacy), encoding="utf-8")

    second = js.start_job(repo, output, base_commit="abc123", basis=_basis())

    assert second is not None
    assert second["job_id"] == first["job_id"]
    assert second["resume"] == "partial"
    assert second["basis_changed"] == []
    assert second["basis"]["code_fingerprint"] == "sha256:code-1"


def test_resume_refreshes_basis_and_clears_flag(tmp_path):
    repo, output = _paths(tmp_path)
    js.start_job(repo, output, base_commit="abc123", basis=_basis())
    js.record_planned(repo, output, ["a"])

    drifted = js.start_job(
        repo, output, base_commit="abc123", basis=_basis(schema_fingerprint="sha256:schema-2")
    )
    assert drifted["basis_changed"] == ["schema_fingerprint"]

    again = js.start_job(
        repo, output, base_commit="abc123", basis=_basis(schema_fingerprint="sha256:schema-2")
    )
    # 漂移只报一次：账本已采纳新基准，下一次尝试不再重复告警。
    assert again["basis_changed"] == []
    assert again["basis"]["schema_fingerprint"] == "sha256:schema-2"


def test_job_summary_hides_fingerprints(tmp_path):
    repo, output = _paths(tmp_path)
    job = js.start_job(
        repo, output, base_commit="abc123", basis=_basis(code_fingerprint="sha256:code-2")
    )

    summary = js.job_summary(job)

    assert summary["resume_reason"] == "no_job"
    assert summary["basis_changed"] == []
    blob = json.dumps(summary, ensure_ascii=False)
    assert "sha256:" not in blob


def test_decide_resume_old_signature_still_works(tmp_path):
    repo, output = _paths(tmp_path)
    js.start_job(repo, output, base_commit="abc123")
    job = js.load_job(repo, output)

    assert js.decide_resume(None, "abc123") == "rebuild"
    assert js.decide_resume(job, "abc123") == "persisted"
    assert js.decide_resume(job, "def456") == "rebuild"
