"""MCP tools: save_module_tree + get_processing_order.

The IDE agent decides how to group components into modules (clustering)
using its own LLM.  These tools persist that decision and compute the
leaf-first processing order for documentation generation.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path as _Path
from typing import Any

from codewiki.mcp.session import SessionState, SessionStore
from codewiki.mcp.tools import job_state
from codewiki.mcp.tools.file_param import read_json_param
from codewiki.mcp.tools.workspace_result import resolve_session
from codewiki.mcp.workspace import SessionWorkspace
from codewiki.src.config import (
    FIRST_MODULE_TREE_FILENAME,
    MODULE_TREE_FILENAME,
    MODULE_SUMMARIES_FILENAME,
    meta_join,
)

logger = logging.getLogger(__name__)

# Dependency-summary injection budget (ticket 02): per-module cap and total
# cap in characters (~4 chars/token). Excess dependencies are truncated in
# processing-order position (near dependencies first).
_MODULE_SUMMARY_CHAR_CAP = 800
_MODULE_SUMMARY_TOTAL_CHAR_CAP = 6000


def _load_module_summaries(output_dir: str | _Path) -> dict[str, str]:
    """Read persisted module summaries (module name → summary text).

    Missing file or malformed JSON degrades to an empty mapping — summary
    injection is best-effort by design (ticket 02: missing → crosslinks-only).
    """
    path = meta_join(str(output_dir), MODULE_SUMMARIES_FILENAME)
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return {str(k): str(v) for k, v in data.items() if isinstance(v, str)}
    except (OSError, ValueError):
        pass
    return {}


def _build_dependency_summaries(
    module_tree: dict[str, Any],
    summaries: dict[str, str],
    components: dict[str, Any] | None = None,
) -> dict[str, list[dict[str, str]]]:
    """Map each module to the persisted summaries of its dependencies.

    Dependency edges come from the same source as crosslink injection
    (``_inject_crosslinks`` in doc_writer.py): component-level ``depends_on``
    aggregated to module level via the tree's component→module ownership.
    ``components`` is the session's component registry (id → node with
    ``depends_on``); when absent the result is empty (degrade gracefully).
    """
    result: dict[str, list[dict[str, str]]] = {}
    if not summaries or not components:
        return result

    # Inverted index: component id → module name (same walk as crosslinks).
    # Ownership is unique per save_module_tree contract; when a component is
    # listed by both a parent and its child, the parent wins (first-walk
    # setdefault) — matching the tree's top-down display semantics.
    comp_to_module: dict[str, str] = {}

    def _index(tree: dict[str, Any]) -> dict[str, list[str]]:
        """Return module name → its component ids (flat across children)."""
        ownership: dict[str, list[str]] = {}
        for name, info in tree.items():
            ids = info.get("components", [])
            if isinstance(ids, list):
                ownership[name] = [str(c) for c in ids]
                for cid in ownership[name]:
                    comp_to_module.setdefault(cid, name)
            children = info.get("children", {})
            if isinstance(children, dict) and children:
                for cname, cids in _index(children).items():
                    ownership.setdefault(cname, cids)
                    for cid in cids:
                        comp_to_module.setdefault(cid, cname)
        return ownership

    ownership = _index(module_tree)

    # Summary keys come from doc filenames (Path.stem, e.g. "MCP_Tools_Knowledge");
    # module names may contain spaces. Normalize both sides for lookup.
    def _norm(name: str) -> str:
        return name.lower().replace(" ", "_")

    norm_summaries = {_norm(k): v for k, v in summaries.items()}

    for module_name, comp_ids in ownership.items():
        deps: set[str] = set()
        for cid in comp_ids:
            node = components.get(cid)
            if node is None:
                continue
            for dep_id in getattr(node, "depends_on", None) or ():
                dep_mod = comp_to_module.get(str(dep_id))
                if dep_mod and dep_mod != module_name:
                    deps.add(dep_mod)
        injected = []
        total_chars = 0
        for dep in sorted(deps):
            text = norm_summaries.get(_norm(dep))
            if not text:
                continue
            if len(text) > _MODULE_SUMMARY_CHAR_CAP:
                text = text[:_MODULE_SUMMARY_CHAR_CAP] + "…"
            # Check BEFORE appending so the total cap is never exceeded.
            if total_chars + len(text) > _MODULE_SUMMARY_TOTAL_CHAR_CAP:
                break
            injected.append({"module": dep, "summary": text})
            total_chars += len(text)
        if injected:
            result[module_name] = injected
    return result


def _get_processing_order(
    module_tree: dict[str, Any], parent_path: list[str] | None = None
) -> list[dict[str, Any]]:
    """Compute leaf-first processing order from a module tree.

    Returns a list of dicts with module path, name, leaf status, and
    component/children info.
    """
    order: list[dict[str, Any]] = []

    def _collect(tree: dict[str, Any], path: list[str]) -> None:
        for module_name, module_info in tree.items():
            current_path = path + [module_name]
            children = module_info.get("children", {})
            has_children = isinstance(children, dict) and len(children) > 0

            if has_children:
                _collect(children, current_path)
                order.append(
                    {
                        "module": module_name,
                        "path": current_path,
                        "is_leaf": False,
                        "children": list(children.keys()),
                        "components": module_info.get("components", []),
                    }
                )
            else:
                order.append(
                    {
                        "module": module_name,
                        "path": current_path,
                        "is_leaf": True,
                        "components": module_info.get("components", []),
                    }
                )

    _collect(module_tree, parent_path if parent_path is not None else [])
    return order


def _collect_component_ids(module_tree: dict[str, Any]) -> set:
    """Return the set of all component ids referenced across the module tree.

    Walks every module (and nested ``children``) and collects the entries of
    each module's ``components`` list.
    """
    ids: set = set()

    def _walk(tree: dict[str, Any]) -> None:
        for module_info in tree.values():
            ids.update(module_info.get("components", []) or [])
            children = module_info.get("children", {})
            if isinstance(children, dict) and children:
                _walk(children)

    _walk(module_tree)
    return ids


def _validate_module_tree(
    module_tree: dict[str, Any],
    known_ids: set,
) -> tuple[list[str], list[str]]:
    """Check the tree's component ids against the analysis component index.

    Returns ``(unmatched_ids, leftover_ids)``:
      * ``unmatched_ids``: ids referenced by the tree that do not exist in the
        index (typos / drift) -- they would be silently omitted from docs.
      * ``leftover_ids``: ids that exist in the index but are not assigned to
        any module (a coverage gap -- they get no module doc).

    Ported from upstream FSoft-AI4Code/CodeWiki (PR by LiberiFatali).
    """
    assigned = _collect_component_ids(module_tree)
    normalized_known: dict[str, list[str]] = {}
    for component_id in known_ids:
        normalized_known.setdefault(str(component_id).replace("\\", "/"), []).append(component_id)
    assigned_known: set = set()
    unmatched: list[str] = []
    for raw_id in assigned:
        if raw_id in known_ids:
            assigned_known.add(raw_id)
            continue
        matches = normalized_known.get(str(raw_id).replace("\\", "/"), [])
        if len(matches) == 1:
            assigned_known.add(matches[0])
        else:
            unmatched.append(raw_id)
    leftover = sorted(known_ids - assigned_known)
    return sorted(unmatched), leftover


def _clustering_validation_info(
    module_tree: dict[str, Any],
    *,
    session: SessionState | None,
    workspace: SessionWorkspace | None,
    repo_path: str | None,
    output_dir: str,
) -> tuple[dict[str, Any] | None, str]:
    """Run B5 as an observe-only diagnostic; never alter the submitted tree."""
    if session is None or not repo_path:
        return None, ""
    diagnostic: dict[str, Any]
    try:
        from codewiki.mcp.tools.clustering_validator import (
            load_clustering_validation_config,
            measure_scope_file_tokens,
            validate_clustering,
        )
        from codewiki.mcp.tools.page_router import load_schema

        config = load_clustering_validation_config(load_schema(output_dir, strict=True))
        if not config["enabled"]:
            diagnostic = {"mode": "observe", "status": "disabled", "enabled": False}
            if workspace is not None:
                workspace.write_json("clustering_validation.json", diagnostic)
            return diagnostic, ""
        counts, unmeasured = measure_scope_file_tokens(
            repo_path,
            session.components,
            config["chars_per_token"],
            cache=session.clustering_file_cache,
        )
        diagnostic = validate_clustering(
            module_tree,
            session.components,
            counts,
            unmeasured_files=unmeasured,
            config=config,
        )
        if workspace is not None:
            workspace.write_json("clustering_validation.json", diagnostic)
    except Exception as exc:
        # The tree is already persisted. Diagnostics must not turn a successful
        # save into a failure because schema/config/cache/workspace data is bad.
        logger.warning("clustering validation unavailable: %s", exc)
        diagnostic = {"mode": "observe", "status": "unavailable", "error": str(exc)}
        if workspace is not None:
            try:
                workspace.write_json("clustering_validation.json", diagnostic)
            except Exception:
                logger.warning("clustering diagnostic persistence failed", exc_info=True)
    if diagnostic.get("status") == "issues":
        summary = diagnostic["summary"]
        warning = (
            f"Clustering validation found {summary['issue_count']} issue(s): "
            f"{summary['micro_page_count']} micro page(s), "
            f"{summary['oversized_leaf_count']} oversized leaf(s), "
            f"{summary['split_file_count']} split file(s), "
            f"{summary['uncovered_file_count']} uncovered file(s). "
            "Review clustering_validation and re-save a corrected tree before generation."
        )
        return diagnostic, warning
    if diagnostic.get("status") == "unavailable":
        return diagnostic, f"Clustering validation unavailable: {diagnostic['error']}"
    return diagnostic, ""


def _change_plan_info(
    repo_path: str | None,
    output_dir: str,
    previous_tree: dict[str, Any] | None,
    module_tree: dict[str, Any],
    job_before: dict[str, Any] | None,
) -> dict[str, Any] | None:
    """Build/refresh ``.meta/change_plan.json`` and apply its deletions.

    Skipped for a first tree (no previous one ⇒ rebuild, no plan). While an
    existing plan belongs to the same job, the tree did not change **and** the
    analysis basis still matches, it is replayed as-is: rebuilding would diff a
    tree against itself and erase the statuses (and the failed/skipped
    operators a resume still has to run). The basis gate is what stops a stale
    plan from silently swallowing changes the tree alone cannot show (S1).
    Never raises — a missing plan must not block generation.
    """
    if not repo_path:
        return None
    try:
        from codewiki.mcp.tools import basis as basis_mod
        from codewiki.mcp.tools import change_plan as plan_mod
        from codewiki.mcp.tools.page_manifest import compute_code_fingerprint, load_manifest
        from codewiki.mcp.tools.workspace_layout import routing_for_write

        existing = plan_mod.load_plan(repo_path, output_dir)
        module_repo = routing_for_write(output_dir, repo_path)
        same_tree = previous_tree is not None and previous_tree == module_tree

        # Sample the plan basis **before** deciding whether to replay, and use
        # the same changed-file list for both the gate and the rebuilt plan —
        # otherwise the gate would compare against a different input than the
        # plan it guards (S1, gap 1).
        changed = plan_mod.changed_files_since(repo_path, output_dir)
        changed_list = changed or []
        code_fp = compute_code_fingerprint(_Path(output_dir))
        schema_fp = basis_mod.compute_schema_fingerprint(output_dir)
        base_commit = plan_mod.base_commit_for(repo_path, output_dir)
        current_fp = basis_mod.plan_fingerprint(
            base_commit=base_commit,
            code_fingerprint=code_fp,
            schema_fingerprint=schema_fp,
            changed_files=changed_list,
        )
        previous_fp = ((existing or {}).get("basis") or {}).get("fingerprint")
        same_basis = bool(previous_fp) and previous_fp == current_fp

        if (
            existing is not None
            and job_before is not None
            and existing.get("job_id") == job_before.get("job_id")
            and same_tree
            and same_basis
        ):
            # A resumed attempt may have been killed mid-delete; re-running the
            # deterministic deletions is free, and the summary must reflect them.
            plan_mod.execute_deletions(repo_path, output_dir)
            return plan_mod.plan_summary(plan_mod.load_plan(repo_path, output_dir) or existing)
        if not previous_tree:
            return None

        plan = plan_mod.build_plan(
            previous_tree=previous_tree,
            module_tree=module_tree,
            page_manifest=load_manifest(_Path(output_dir)),
            changed_files=changed_list,
            stale_pages=plan_mod.detect_drift_pages(output_dir, changed_list),
            base_commit=base_commit,
            surface="mcp",
            job_id=(job_before or {}).get("job_id"),
            module_repo=module_repo,
            code_fingerprint=code_fp,
            schema_fingerprint=schema_fp,
            previous_basis_fingerprint=previous_fp,
        )
        _, plan = plan_mod.write_plan(repo_path, output_dir, plan)
        deleted = plan_mod.execute_deletions(repo_path, output_dir)
        info = plan_mod.plan_summary(plan_mod.load_plan(repo_path, output_dir) or plan)
        if info is None:
            return None
        info["plan_file"] = str(plan_mod.plan_path(repo_path, output_dir))
        if deleted:
            info["deleted_pages"] = deleted
        return info
    except Exception:
        logger.warning("change plan build failed (non-fatal)", exc_info=True)
        return None


def _save_and_compute_order(
    output_dir: str,
    module_tree: dict[str, Any],
    *,
    session: SessionState | None = None,
    workspace: SessionWorkspace | None = None,
    repo_path: str | None = None,
    repair_plan: dict[str, Any] | None = None,
) -> str:
    """Persist a module tree and compute the leaf-first processing order.

    Shared by ``handle_save_module_tree``.
    """
    # Save both immutable snapshot and mutable working copy. Centralized
    # member repos keep their tree in the per-repo namespaced dir (same
    # namespace as the analysis cache); everything else stays put.
    if repo_path:
        from codewiki.mcp.cache import analysis_meta_dir

        meta_dir = _Path(analysis_meta_dir(_Path(repo_path), _Path(output_dir)))
    else:
        meta_dir = _Path(meta_join(output_dir, ""))
    first_path = meta_dir / FIRST_MODULE_TREE_FILENAME
    working_path = meta_dir / MODULE_TREE_FILENAME

    os.makedirs(meta_dir, exist_ok=True)

    # Read the tree this save is replacing (ADR-0020 decision 3): the change
    # plan diffs it against the new one. Read *before* the overwrite below.
    previous_tree: dict[str, Any] | None = None
    try:
        if working_path.is_file():
            loaded = json.loads(working_path.read_text(encoding="utf-8"))
            previous_tree = loaded if isinstance(loaded, dict) else None
    except Exception:
        logger.warning("previous module_tree.json unreadable; plan falls back to rebuild")

    with open(first_path, "w", encoding="utf-8") as f:
        json.dump(module_tree, f, indent=2, ensure_ascii=False)
    with open(working_path, "w", encoding="utf-8") as f:
        json.dump(module_tree, f, indent=2, ensure_ascii=False)

    # Cache in session if available
    if session is not None:
        session.module_tree = module_tree

    # Resolve the workspace once: explicit arg first, then the session's.
    ws = workspace
    if ws is None and session is not None and session.workspace is not None:
        ws = session.workspace

    # Validate the tree against the analysis component index so orphaned /
    # stale ids surface loudly instead of being silently dropped from docs.
    validation = None
    warning = ""
    if session is not None:
        known_ids = set(session.components.keys())
        unmatched_ids, leftover_ids = _validate_module_tree(module_tree, known_ids)
        validation = {
            "unmatched_ids": unmatched_ids,
            "unmatched_count": len(unmatched_ids),
            "leftover_component_ids": leftover_ids,
            "leftover_component_count": len(leftover_ids),
        }
        if ws is not None:
            ws.write_json("module_tree_validation.json", validation)
        if unmatched_ids or leftover_ids:
            warnings: list[str] = []
            if unmatched_ids:
                warnings.append(
                    f"{len(unmatched_ids)} component id(s) in the module tree do not "
                    f"exist in the analysis index and will be omitted from docs: "
                    f"{unmatched_ids}"
                )
            if leftover_ids:
                warnings.append(
                    f"{len(leftover_ids)} indexed component(s) are assigned to no "
                    f"module and will receive no documentation: {leftover_ids}"
                )
            warning = " ".join(warnings)
            logger.warning("save_module_tree: %s", warning)

    clustering_validation, clustering_warning = _clustering_validation_info(
        module_tree,
        session=session,
        workspace=ws,
        repo_path=repo_path,
        output_dir=output_dir,
    )
    if clustering_warning:
        warning = f"{warning} {clustering_warning}".strip()
        logger.warning("save_module_tree: %s", clustering_warning)

    # Compute processing order and write to workspace file
    order = _get_processing_order(module_tree)
    order_file = None
    if ws is not None:
        order_path = ws.write_json("processing_order.json", order)
        order_file = str(order_path)

    # Count total components assigned and total modules (recursively)
    total_assigned = 0
    total_modules = 0

    def _count(tree):
        nonlocal total_assigned, total_modules
        for m in tree.values():
            total_modules += 1
            total_assigned += len(m.get("components", []))
            _count(m.get("children", {}))

    _count(module_tree)

    # Generation job ledger (ADR-0020): record the planned page set. Read the
    # job before touching it — the change-plan step needs the job id this save
    # belongs to (a plan is replayed, never rebuilt, while the tree and job are
    # unchanged).
    job_before = job_state.load_job(repo_path, output_dir) if repo_path else None

    plan_info = _change_plan_info(repo_path, output_dir, previous_tree, module_tree, job_before)

    # The tree this save just wrote is part of the analysis basis (the code
    # fingerprint hashes module_tree.json + symbol_map.json). Re-sample it now
    # so the next attempt does not read this job's own write as external drift.
    if repo_path:
        job_state.refresh_basis(repo_path, output_dir)

    if plan_info is not None:
        # The plan decides what this attempt owes: a plan-driven update must
        # only owe the pages it asked for, otherwise every untouched module
        # page would read as missing and close the job ``degraded``. Pages
        # already written under this job stay in the planned set so the
        # counters remain coherent across a resume.
        already = ((job_before or {}).get("pages") or {}).get("written_keys") or []
        owed = sorted(set(plan_info.get("pending_pages") or []) | set(already))
        if owed:
            job_state.record_planned(repo_path, output_dir, owed)
        else:
            job_state.set_phase(repo_path, output_dir, "planned")
    else:
        job_state.record_planned(
            repo_path,
            output_dir,
            [entry["module"] for entry in order] + ["overview"],
        )

    # Publish gate (S2-B, ADR-0021): snapshot the pre-attempt image of every
    # page this attempt owes, so close_session can roll back the ones that fail
    # the gate. The snapshot must be taken here — after the planned set is known
    # and before any page is rewritten. Only the MCP path has a job; a legacy
    # CLI run has no job and therefore no gate.
    publish_snapshot = None
    if repo_path:
        try:
            from codewiki.mcp.tools import publish_gate
            from codewiki.mcp.tools.change_plan import resolve_page_keys

            job_now = job_state.load_job(repo_path, output_dir)
            job_id = str((job_now or {}).get("job_id") or "")
            stems = ((job_now or {}).get("pages") or {}).get("planned_keys") or []
            if job_id and stems:
                owed_keys = resolve_page_keys(repo_path, output_dir, stems, fallback=True)
                snapshot = publish_gate.snapshot_owed_pages(
                    repo_path, output_dir, owed_keys, job_id=job_id
                )
                if snapshot.get("enabled"):
                    publish_snapshot = {
                        "pages": snapshot.get("entries", 0),
                        "new": len(snapshot.get("created") or []),
                    }
        except Exception:
            logger.debug("publish snapshot hook skipped (non-fatal)", exc_info=True)

    result: dict[str, Any] = {
        "status": "saved",
        "module_count": total_modules,
        "total_components_assigned": total_assigned,
        "tree_path": str(working_path),
        "first_tree_path": str(first_path),
        "processing_order_file": order_file,
        "hint": (
            "Read the processing_order.json file for the leaf-first generation order. "
            "Process leaf modules first (is_leaf=true), then parent modules. "
            "For each leaf module: get_prompt('system_leaf') + read_code_components + write_doc_file. "
            "For each parent module: get_prompt('overview_module') + write_doc_file."
        ),
    }
    if validation is not None:
        result["validation"] = validation
    if clustering_validation is not None:
        result["clustering_validation"] = clustering_validation
    if repair_plan is not None:
        result["tree_repair"] = repair_plan
    if publish_snapshot is not None:
        result["publish_snapshot"] = publish_snapshot
    if warning:
        result["warning"] = warning
    if plan_info is not None:
        result["change_plan"] = plan_info
        basis_reason = plan_info.get("basis_reason")
        if basis_reason == "basis_changed":
            # The replay was refused because the analysis basis moved. Saying
            # "skip page generation" here would close the job on a stale wiki.
            result["hint"] += (
                " 分析基准已变化（basis_changed）：旧计划未被重放。若 basis_changed"
                " 含 schema_fingerprint，文档约定已改，既有页面可能不符合新约定，"
                "请复核后再关闭会话。"
            )
        elif plan_info.get("pending_pages"):
            result["hint"] += (
                " A change_plan is present: regenerate only its pending_pages"
                " (deletions were already applied); every other page is up to date."
            )
        else:
            result["hint"] += (
                " The change_plan has no pending pages: skip page generation and"
                " call close_session."
            )
    return json.dumps(result, indent=2, ensure_ascii=False)


def handle_save_module_tree(
    arguments: dict[str, Any],
    store: SessionStore,
) -> str:
    """Persist the IDE agent's clustering result as the module tree."""
    repo_path = arguments.get("repo_path")
    if not repo_path:
        return json.dumps({"error": "repo_path is required."})
    rp = (
        str(_Path(repo_path).expanduser().resolve())
        if _Path(repo_path).is_absolute()
        else str((_Path.cwd() / repo_path).expanduser().resolve())
    )

    # Try to reuse active session for workspace/caching, fall back to standalone
    session = resolve_session(arguments, store)

    # output_dir is a pure function of repo_path under the active layout; a
    # caller-supplied output_dir is ignored on the write path (retired param).
    from codewiki.mcp.tools.store_bridge import resolve_output_dir

    output_dir = str(resolve_output_dir(session, arguments))

    workspace = (
        session.workspace if session is not None else SessionWorkspace(_Path(rp), "standalone")
    )

    module_tree = read_json_param(arguments, "module_tree")
    if module_tree is None:
        return json.dumps(
            {"error": "module_tree or module_tree_file is required."}, ensure_ascii=False
        )
    repair_mode = str(arguments.get("repair_mode") or "observe").strip().lower()
    if repair_mode not in {"observe", "apply"}:
        return json.dumps(
            {"error": "repair_mode must be 'observe' or 'apply'."}, ensure_ascii=False
        )
    repair_plan = None
    component_changes = session.component_changes if session is not None else None
    if repair_mode == "apply" and session is None:
        return json.dumps(
            {"error": "repair_mode='apply' requires an active analyze_repo session."},
            ensure_ascii=False,
        )
    if repair_mode == "apply" and component_changes is None:
        return json.dumps(
            {
                "error": "repair_mode='apply' requires a fresh analyze_repo session with a component diff."
            },
            ensure_ascii=False,
        )
    if session is not None:
        from codewiki.mcp.tools.tree_repair import repair_module_tree

        try:
            repair_plan = repair_module_tree(
                module_tree,
                session.components,
                component_changes=component_changes
                if component_changes is not None
                else {"added": [], "deleted": [], "renamed": []},
                tracked_component_ids=session.leaf_nodes,
                apply=repair_mode == "apply",
            )
        except (TypeError, ValueError) as exc:
            return json.dumps({"error": f"invalid module_tree: {exc}"}, ensure_ascii=False)
        if repair_mode == "apply":
            module_tree = repair_plan["repaired_tree"]
    return _save_and_compute_order(
        output_dir,
        module_tree,
        session=session,
        workspace=workspace,
        repo_path=rp,
        repair_plan=repair_plan,
    )


def handle_get_processing_order(
    arguments: dict[str, Any],
    store: SessionStore,
) -> str:
    """Write the leaf-first processing order to a workspace file and return its path."""
    repo_path = arguments.get("repo_path")
    if not repo_path:
        return json.dumps({"error": "repo_path is required."})
    rp = (
        str(_Path(repo_path).expanduser().resolve())
        if _Path(repo_path).is_absolute()
        else str((_Path.cwd() / repo_path).expanduser().resolve())
    )

    session = resolve_session(arguments, store)
    from codewiki.mcp.tools.workspace_layout import default_output_dir

    output_dir = (
        session.output_dir
        if session is not None and session.output_dir
        else str(default_output_dir(_Path(rp).expanduser().resolve()))
    )
    workspace = (
        session.workspace if session is not None else SessionWorkspace(_Path(rp), "standalone")
    )

    # Try session cache first, then disk
    module_tree = session.module_tree if session is not None else {}
    if not module_tree:
        from codewiki.mcp.cache import resolve_analysis_meta_file

        tree_path = resolve_analysis_meta_file(_Path(rp), _Path(output_dir), MODULE_TREE_FILENAME)
        if os.path.exists(tree_path):
            with open(tree_path, encoding="utf-8") as f:
                module_tree = json.load(f)
            if session is not None:
                session.module_tree = module_tree
        else:
            return json.dumps({"error": "Module tree not found. Call save_module_tree first."})

    order = _get_processing_order(module_tree)

    # Dependency-summary injection (ticket 02): attach persisted per-module
    # summaries so the host can reference dependency API semantics when
    # writing each module's documentation. Missing summaries → empty map
    # (degrades to crosslinks-only, no behavior change).
    dependency_summaries = _build_dependency_summaries(
        module_tree,
        _load_module_summaries(output_dir),
        components=getattr(session, "components", None),
    )

    # Write to workspace file
    order_file = None
    if workspace is not None:
        order_path = workspace.write_json("processing_order.json", order)
        order_file = str(order_path)

    # Count all modules recursively
    def _count_modules(tree: dict[str, Any]) -> int:
        count = 0
        for info in tree.values():
            count += 1
            children = info.get("children", {})
            if isinstance(children, dict):
                count += _count_modules(children)
        return count

    result = {
        "module_count": _count_modules(module_tree),
        "processing_order_file": order_file,
        "dependency_summaries": dependency_summaries,
        "hint": "Read the processing_order.json file for the full leaf-first order.",
    }
    return json.dumps(result, indent=2, ensure_ascii=False)
