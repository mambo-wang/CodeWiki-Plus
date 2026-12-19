"""MCP tool: close_session — close and clean up an analysis session.

On close the server automatically:
1. Rebuilds wiki index.md and log.md
2. Builds the BM25 search index + wikilink graph (enables query_wiki)
3. Injects wiki usage instructions into the target project's AGENTS.md
4. Cleans up workspace files on disk
5. Writes generation metadata (git commit baseline) for incremental updates
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import TYPE_CHECKING

from mcp.types import Tool

if TYPE_CHECKING:
    from codewiki.mcp.session import SessionStore

logger = logging.getLogger(__name__)


# ------------------------------------------------------------------
# Tool schema
# ------------------------------------------------------------------

TOOLS = [
    Tool(
        name="close_session",
        description=(
            "Close and clean up an analysis session to free memory. "
            "IMPORTANT: This is the final step of any wiki generation workflow. On close, "
            "the server automatically: 1) rebuilds wiki index.md and log.md, "
            "2) builds the BM25 search index + wikilink graph (enables query_wiki), "
            "3) optionally injects wiki usage instructions into the target project's AGENTS.md "
            "(enable with update_agents_md=true), "
            "4) cleans up workspace files on disk. "
            "Always call this after finishing documentation work to ensure search indexes "
            "are up-to-date. "
            "The response includes a 'draft_pending' field when generated documents are "
            "still status: draft — in that case proactively ask the user whether to promote "
            "them to stable, and if approved call batch_set_status(status='stable'). "
            "If the session was already closed, a normal call returns status='already_closed' "
            "without rebuilding; pass force=true to force a full rebuild anyway."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "repo_path": {
                    "type": "string",
                    "description": "Repository path. Output directory is derived from it (repo_path/repowiki).",
                },
                "force": {
                    "type": "boolean",
                    "description": (
                        "Optional, default false. When true, always perform the full rebuild "
                        "(metadata.json, indexes, reading guide) even if the session was already "
                        "closed. When false and the session is already closed, the call returns "
                        "status='already_closed' and does nothing."
                    ),
                },
                "update_agents_md": {
                    "type": "boolean",
                    "description": (
                        "Optional, default false. When true, inject/update the CodeWiki section in "
                        "the target project's root AGENTS.md. When false, skip the AGENTS.md "
                        "modification entirely. The response reports the outcome via "
                        "'agents_md_updated'."
                    ),
                },
            },
            "required": ["repo_path"],
        },
    ),
]


# ------------------------------------------------------------------
# Private helpers
# ------------------------------------------------------------------


def _resolve_path(raw: str) -> str:
    """Resolve a path: if relative, join with cwd; always return absolute."""
    p = raw.strip()
    if not p or p in (".", "./"):
        return os.getcwd()
    if os.path.isabs(p):
        return os.path.normpath(p)
    return os.path.normpath(os.path.join(os.getcwd(), p))


def _write_generation_metadata_from_disk(output_dir: str, repo_path: str) -> None:
    """Write ``metadata.json`` with git commit baseline for incremental updates."""
    _write_metadata_json(output_dir, repo_path, None)


def _write_metadata_json(output_dir: str, repo_path: str, commit_id: str | None) -> None:
    """Core metadata writing shared by both paths.

    Records the current git commit and timestamp so that
    ``_detect_changes`` can diff against this baseline on the next
    ``analyze_repo`` call, enabling incremental updates.
    """
    try:
        # Baseline on the commit analyze_repo saw, NOT the current HEAD
        if not commit_id:
            from codewiki.cli.utils.repo_validator import get_git_commit_hash

            commit_id = get_git_commit_hash(repo_path) or None

        from datetime import datetime

        metadata = {
            "generation_info": {
                "commit_id": commit_id,
                "timestamp": datetime.now().isoformat(),
            },
        }
        # ADR-0020: metadata.json stays the outward summary and points back at
        # the job ledger instead of copying its counters.
        try:
            from codewiki.mcp.tools import job_state

            job = job_state.load_job(repo_path, output_dir)
            if job and job.get("job_id"):
                metadata["job_id"] = job["job_id"]
        except Exception:
            logger.debug("job_id pointer skipped", exc_info=True)
        from codewiki.mcp.cache import analysis_meta_dir

        meta_dir = analysis_meta_dir(repo_path, output_dir)
        meta_dir.mkdir(parents=True, exist_ok=True)
        from codewiki.src.store import atomic_write

        atomic_write(meta_dir / "metadata.json", json.dumps(metadata, indent=2, ensure_ascii=False))
    except Exception as e:
        logger.warning("Failed to write metadata.json: %s", e)


# ------------------------------------------------------------------
# Handler
# ------------------------------------------------------------------


def _run_publish_gate(repo_path: str, output_dir: str) -> dict | None:
    """Publish gate + rollback for this attempt (S2-B, ADR-0021).

    Deliberately runs **before** every derived artifact (index.md, BM25 index,
    reading guide, HTML export, AGENTS.md) so nothing downstream is rebuilt
    from a page the gate is about to roll back. Fail-open: any failure means
    "no gate", never a failed close.
    """
    try:
        from codewiki.mcp.tools import change_plan, job_state, publish_gate

        job = job_state.load_job(repo_path, output_dir)
        if not job or job.get("phase") in job_state.TERMINAL_PHASES:
            return None
        stems = ((job.get("pages") or {}).get("planned_keys") or []) or []
        if not stems:
            return None
        owed_keys = change_plan.resolve_page_keys(repo_path, output_dir, stems, fallback=True)
        return publish_gate.publish_or_rollback(repo_path, output_dir, job=job, owed_keys=owed_keys)
    except Exception:
        logger.debug("publish gate skipped (non-fatal)", exc_info=True)
        return None


def handle_close_session(arguments: dict, store: "SessionStore") -> str:
    """Close and clean up an analysis session, returning a JSON status string."""
    repo_path = arguments.get("repo_path")
    if not repo_path:
        return json.dumps({"error": "repo_path is required."})

    force = bool(arguments.get("force", False))
    update_agents_md = bool(arguments.get("update_agents_md", False))

    rp = _resolve_path(repo_path)

    # Distinguish a first close from a repeated close. A live in-memory session
    # means the workflow is still open; once close_session runs it removes the
    # session from the store, so a second call finds no active session. We check
    # find_active (not find_or_restore) because the latter would silently
    # resurrect a session from the SQLite cache and hide the repeated call.
    already_closed = store.find_active(rp) is None
    if already_closed and not force:
        return json.dumps(
            {
                "status": "already_closed",
                "hint": "Session was already closed. Use force=true to rebuild metadata.",
            }
        )

    # Try to find active session for caching (optional); when force=true on an
    # already-closed session this restores it from cache so the rebuild can run.
    session = store.find_or_restore(rp)

    # Resolve output_dir: a pure function of repo_path under the active layout;
    # a caller-supplied output_dir is ignored on the write path (retired param).
    from codewiki.mcp.tools.store_bridge import resolve_output_dir

    output_dir = str(resolve_output_dir(session, arguments))

    # Publish gate (S2-B): validate the pages this attempt owes and roll back
    # the ones that fail, before anything downstream is rebuilt from them.
    publish_info = _run_publish_gate(rp, output_dir)

    # Determine if docs were written
    docs_generated = False
    from codewiki.mcp.cache import resolve_analysis_meta_file

    if resolve_analysis_meta_file(rp, output_dir, "metadata.json").exists():
        docs_generated = True
    elif session is not None and session.docs_written > 0:
        docs_generated = True

    if docs_generated:
        _write_generation_metadata_from_disk(output_dir, rp)
    else:
        logger.info("No docs written; skipping metadata.json baseline update")

    # Rebuild wiki index.md, log.md
    try:
        from codewiki.mcp.tools.wiki_index import rebuild_index, append_log

        append_log(output_dir, "close_session", "会话关闭")
        rebuild_index(output_dir)
    except Exception:
        pass

    # Build final BM25 search index
    try:
        from codewiki.mcp.tools.wiki_search import build_full_index

        build_full_index(output_dir, session=session)
    except Exception:
        pass

    # Auto-generate reading guide (PageRank) + optional HTML export
    if docs_generated and session is not None and session.components:
        try:
            from codewiki.mcp.tools.reading_guide import generate_reading_guide

            generate_reading_guide(
                session.components,
                session.module_tree or None,
                output_dir,
            )
        except Exception:
            logger.debug("Failed to generate reading guide", exc_info=True)

        # HTML export is opt-in via schema.yaml → export.html: true
        try:
            import yaml
            from codewiki.src.config import SCHEMA_FILENAME

            schema_path = Path(output_dir) / SCHEMA_FILENAME
            html_enabled = False
            if schema_path.exists():
                schema = yaml.safe_load(schema_path.read_text(encoding="utf-8")) or {}
                html_enabled = schema.get("export", {}).get("html", False)
            if html_enabled:
                from codewiki.mcp.tools.html_export import generate_html_export

                generate_html_export(output_dir)
        except Exception:
            logger.debug("Failed to generate HTML export", exc_info=True)

    # Inject AGENTS.md (opt-in via update_agents_md=true)
    agents_md_updated = False
    agents_md_diff = None
    if docs_generated and update_agents_md:
        try:
            from codewiki.mcp.tools.agents_md import write_agents_md

            # Load the persisted module tree so the module listing survives
            # re-injection (passing None would render an empty listing).
            module_tree = None
            try:
                mt_path = resolve_analysis_meta_file(Path(rp), Path(output_dir), "module_tree.json")
                if mt_path.exists():
                    module_tree = json.loads(mt_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                logger.debug("module_tree.json unreadable; AGENTS.md listing may be empty")

            agents_md_path = Path(rp) / "AGENTS.md"
            # Read before
            before_lines = 0
            if agents_md_path.exists():
                before_lines = len(agents_md_path.read_text(encoding="utf-8").splitlines())
            write_agents_md(repo_path=rp, output_dir=output_dir, module_tree=module_tree)
            agents_md_updated = True
            # Read after and compute diff
            after_lines = 0
            if agents_md_path.exists():
                after_lines = len(agents_md_path.read_text(encoding="utf-8").splitlines())
            delta = after_lines - before_lines
            if delta >= 0:
                agents_md_diff = f"+{delta} lines"
            else:
                agents_md_diff = f"{delta} lines"
        except Exception:
            logger.debug("Failed to update AGENTS.md", exc_info=True)

    # Clean up workspace files
    from codewiki.mcp.workspace import SessionWorkspace

    ws = SessionWorkspace(Path(rp), "cleanup")
    ws.cleanup()

    # Remove session from store if exists
    if session is not None:
        store.remove(session.session_id)

    # Count documents still in draft so the agent can offer a batch promotion
    # to the user (batch_set_status tool).
    draft_docs = _scan_draft_docs(output_dir)

    # Generation job ledger (ADR-0020): close the job — ``done`` when every
    # planned page reached disk, ``degraded`` otherwise. Best-effort.
    from codewiki.mcp.tools import change_plan, job_state

    # Change plan (ADR-0020 #3): settle operators this run never executed
    # *before* closing, so a half-executed plan reports ``degraded`` instead of
    # a silent success. Per-operator history stays in change_plan.json.
    plan_info = None
    try:
        pending_job = job_state.load_job(rp, output_dir)
        plan_info = change_plan.finalize_plan(
            rp, output_dir, missing_pages=job_state.missing_pages(pending_job)
        )
    except Exception:
        logger.debug("change plan finalize skipped", exc_info=True)
    incomplete_ops = int((plan_info or {}).get("failed") or 0) + int(
        (plan_info or {}).get("skipped") or 0
    )

    job = job_state.finish_job(rp, output_dir, incomplete_ops=incomplete_ops)

    resp = {
        "status": "closed",
        "output_dir": output_dir,
        "agents_md_updated": agents_md_updated,
        "agents_md_diff": agents_md_diff,
    }
    if job is not None:
        resp["job"] = job_state.job_summary(job)
    if publish_info:
        resp["publish"] = publish_info
    if plan_info and plan_info.get("total"):
        resp["change_plan"] = plan_info
        if incomplete_ops:
            resp["change_plan"]["hint"] = (
                "Some plan operators were not executed. Failed = the page is still "
                "missing (filled by a partial resume); skipped = closed without "
                "touching it. The job is degraded until the plan is fully replayed."
            )
    # Phase 4 second slice (design review 2026-09-02, anchor A):
    # close_session is a natural batch boundary — auto-push the knowledge
    # tree when enabled. Best-effort, never blocks.
    try:
        from codewiki.src.git_sync import auto_push

        _push = auto_push(output_dir, "close_session")
        if _push:
            resp["git_sync"] = _push
    except Exception as e:
        logger.debug("auto_push skipped: %s", e)

    if draft_docs:
        resp["draft_pending"] = {
            "count": len(draft_docs),
            "files": draft_docs,
            "hint": (
                f"{len(draft_docs)} generated document(s) are still status: draft. "
                "Ask the user whether to promote them all to stable; if the user agrees, "
                "call batch_set_status(status='stable', scope='all', by='human:<username>')."
            ),
        }
    return json.dumps(resp, ensure_ascii=False, indent=2)


def _scan_draft_docs(output_dir: str) -> list[str]:
    """Return relative paths of wiki pages + notes whose status is draft."""
    from codewiki.src.config import WIKI_DIR, NOTES_DIR, WIKI_SYSTEM_FILES

    draft: list[str] = []
    base = Path(output_dir)
    for sub, exclude_system in ((WIKI_DIR, True), (NOTES_DIR, False)):
        d = base / sub
        if not d.exists():
            continue
        for p in sorted(d.rglob("*.md")):
            if exclude_system and p.name in WIKI_SYSTEM_FILES:
                continue
            try:
                text = p.read_text(encoding="utf-8")
                if not text.startswith("---"):
                    continue
                end = text.find("---", 3)
                if end < 0:
                    continue
                import yaml

                data = yaml.safe_load(text[3:end])
                if isinstance(data, dict):
                    st = str(data.get("status", "draft") or "draft").strip().lower()
                    if st in ("draft", "pending"):
                        draft.append(str(p.relative_to(base)))
            except Exception:
                continue
    return draft
