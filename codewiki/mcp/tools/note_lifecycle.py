"""Note lifecycle tools (split from knowledge_loop.py, 2026-09 #1).

confirm_note / reject_note / retire_note / batch_set_status: status
transitions, doc inventory iteration, and the aggregation hint.

Semantics split (2026-12): reject_note soft-deletes the file into .trash/
(review rejection — a rejected draft is not knowledge); retire_note keeps
the file on disk marked deprecated (absorbed/superseded/outdated — the
provenance chain must survive).
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List

from codewiki.mcp.session import SessionStore
from codewiki.mcp.tools.note_writer import (
    _apply_status_to_file,
    _norm_status,
    _okf_actor,
    _resolve_within,  # noqa: F401 — re-export: knowledge_loop imports it from here
    _update_note_status,
)

logger = logging.getLogger(__name__)


def _maybe_attach_aggregation_hint(result_json: str, output_dir: Path, count: int) -> str:
    """P2 (§4.5.2): after a successful confirmation, bump the aggregation
    counters and attach a proactive ``aggregation_hint`` when a threshold is
    crossed. Best-effort — any failure returns the original response so the
    confirmation itself is never affected. The hint only REMINDS: the host
    agent must ask the user before running consolidate_notes.
    """
    try:
        data = json.loads(result_json)
    except (json.JSONDecodeError, TypeError):
        return result_json
    if not isinstance(data, dict) or "error" in data:
        return result_json
    try:
        from codewiki.mcp.tools import aggregation_state as agg

        state = agg.record_confirmations(output_dir, count)
        hint = agg.build_aggregation_hint(output_dir, state)
        if hint is not None:
            data["aggregation_hint"] = hint
            return json.dumps(data, indent=2, ensure_ascii=False)
    except Exception as e:  # counters must never break confirmations
        logger.debug("aggregation hint skipped: %s", e)
    return result_json


def handle_confirm_note(arguments: Dict[str, Any], store: SessionStore) -> str:
    """Confirm a draft note, promoting it to stable (verified) domain knowledge.

    OKF v0.2: appends a ``verified`` entry (``human:<id>`` when ``by`` is
    passed, else ``codewiki/<version>``) and renews ``stale_after``.
    P2: bumps aggregation counters and may attach ``aggregation_hint`` (§4.5.2).
    """
    from codewiki.mcp.tools.workspace_result import resolve_session

    session = resolve_session(arguments, store)
    rp = arguments.get("repo_path")
    if rp:
        # Prefer repo_path derivation over the restored session's cached
        # output_dir (layout-aware; keeps cross-repo confirms correct).
        # A caller-supplied output_dir is ignored on the write path.
        from codewiki.mcp.tools.workspace_layout import default_output_dir

        output_dir = default_output_dir(Path(rp).expanduser().resolve())
    elif session:
        output_dir = Path(session.output_dir).expanduser().resolve()
    else:
        return json.dumps({"error": "repo_path is required (or pass an active session)."})

    note_file = arguments.get("note_file", "")
    if not note_file:
        return json.dumps({"error": "note_file is required (relative path within notes/)."})

    # Phase5 T1: confidence dimension orthogonal to the OKF status. A plain
    # confirm writes confidence_level=weak (confirmed but no verification
    # evidence); an ``evidence`` object with any recognized non-empty member
    # (test_ref / commit_ref / reviewed_by) promotes straight to strong, with
    # the evidence recorded under metadata.verification. Unknown keys are
    # rejected (no self-minted strong via {"foo": "bar"}).
    evidence = arguments.get("evidence")
    verification = None
    confidence_level = "weak"
    if isinstance(evidence, dict):
        _known = ("test_ref", "commit_ref", "reviewed_by")
        verification = {
            k: str(v) for k, v in evidence.items() if k in _known and str(v or "").strip()
        }
        unknown = set(evidence) - set(_known)
        if unknown:
            return json.dumps(
                {
                    "error": (
                        f"evidence has unknown key(s) {sorted(unknown)}; "
                        "recognized: test_ref, commit_ref, reviewed_by."
                    )
                }
            )
        if verification:
            confidence_level = "strong"
    elif evidence:
        return json.dumps(
            {
                "error": (
                    "evidence must be an object with one of: test_ref, commit_ref, "
                    "reviewed_by (strings)."
                )
            }
        )
    extra_meta = {"confidence_level": confidence_level}
    if verification:
        extra_meta["verification"] = verification

    result_json = _update_note_status(
        output_dir,
        note_file,
        "stable",
        verified_by=_okf_actor(arguments.get("by")),
        renew_stale_after=True,
        extra_meta=extra_meta,
    )
    result = _maybe_attach_aggregation_hint(result_json, output_dir, count=1)
    # Surface the confidence outcome so the caller sees what was written.
    try:
        parsed = json.loads(result)
        if isinstance(parsed, dict) and "error" not in parsed:
            parsed["confidence_level"] = confidence_level
            result = json.dumps(parsed, indent=2, ensure_ascii=False)
    except (json.JSONDecodeError, TypeError):
        pass
    return result


def handle_reject_note(arguments: Dict[str, Any], store: SessionStore) -> str:
    """Reject a candidate note: soft-delete the file into ``.trash/``.

    评审拒绝语义（区别于 :func:`handle_retire_note` 的退役语义）：被拒绝的
    草稿不是知识——文件移入 ``.trash/``（与 ``retract_source`` 同口径），
    搜索索引与 index.md 同步清理。删除前把 ``reject_reason`` 与
    ``confidence_level: shadow`` 写入副本 frontmatter 供审计回溯。
    """
    from codewiki.mcp.tools.workspace_result import resolve_session

    session = resolve_session(arguments, store)
    rp = arguments.get("repo_path")
    if rp:
        # Prefer repo_path derivation over the restored session's cached
        # output_dir (layout-aware; keeps cross-repo confirms correct).
        # A caller-supplied output_dir is ignored on the write path.
        from codewiki.mcp.tools.workspace_layout import default_output_dir

        output_dir = default_output_dir(Path(rp).expanduser().resolve())
    elif session:
        output_dir = Path(session.output_dir).expanduser().resolve()
    else:
        return json.dumps({"error": "repo_path is required (or pass an active session)."})

    note_file = arguments.get("note_file", "")
    if not note_file:
        return json.dumps({"error": "note_file is required (relative path within notes/)."})
    reason = arguments.get("reason", "")

    from codewiki.src.config import NOTES_DIR

    note_path = _resolve_within(output_dir, f"{NOTES_DIR}/{note_file}")
    if note_path is None or not note_path.exists():
        note_path = _resolve_within(output_dir, note_file)
    if note_path is None or not note_path.exists():
        return json.dumps({"error": f"Note not found: {note_file}"})

    # Stamp the rejection into the copy that goes to .trash/ (audit trail),
    # then move the file out of notes/ — a rejected draft is not knowledge.
    # Phase5 T1: rejection implies not-trusted → confidence drops to shadow.
    _apply_status_to_file(
        note_path,
        output_dir,
        "deprecated",
        reason,
        extra_meta={"confidence_level": "shadow"},
    )
    import shutil
    from datetime import datetime

    try:
        trash_dir = output_dir / ".trash"
        trash_dir.mkdir(parents=True, exist_ok=True)
        dest = trash_dir / note_path.name
        if dest.exists():
            dest = trash_dir / f"{note_path.stem}_{int(datetime.now().timestamp())}{note_path.suffix}"
        shutil.move(str(note_path), str(dest))
    except OSError as e:
        return json.dumps({"error": f"Failed to move note to .trash/: {e}"})

    # Keep the search index and index.md in sync with the removal.
    try:
        from codewiki.mcp.tools.wiki_search import remove_file

        remove_file(output_dir, note_path)
    except Exception as e:
        logger.warning("Search index removal failed (non-fatal): %s", e)
    try:
        from codewiki.mcp.tools.wiki_index import append_log, rebuild_index

        append_log(str(output_dir), "reject_note", f"拒绝并删除笔记: {note_file}")
        rebuild_index(str(output_dir))
    except Exception as e:
        logger.warning("Index rebuild failed (non-fatal): %s", e)

    return json.dumps(
        {
            "status": "deleted",
            "note_file": str(note_path.relative_to(output_dir)).replace("\\", "/"),
            "trash_file": str(dest.relative_to(output_dir)).replace("\\", "/"),
            "message": (
                "Note rejected and moved to .trash/ (soft-deleted, excluded "
                "from search). Use retire_note instead to keep a deprecated "
                "note on disk for provenance."
            ),
        },
        indent=2,
        ensure_ascii=False,
    )


def handle_retire_note(arguments: Dict[str, Any], store: SessionStore) -> str:
    """Retire a note (absorbed into a scene / superseded / outdated).

    退役语义（区别于 :func:`handle_reject_note` 的评审拒绝）：文件保留在
    ``notes/`` 并标记 ``deprecated``（``confidence_level: shadow``），从检索
    剔除但保留溯源链——场景块的 ``source_notes``、``consolidated_into``
    回链都指向它。吸收退役的 reason 约定为 ``consolidated into <标题>``。
    """
    from codewiki.mcp.tools.workspace_result import resolve_session

    session = resolve_session(arguments, store)
    rp = arguments.get("repo_path")
    if rp:
        from codewiki.mcp.tools.workspace_layout import default_output_dir

        output_dir = default_output_dir(Path(rp).expanduser().resolve())
    elif session:
        output_dir = Path(session.output_dir).expanduser().resolve()
    else:
        return json.dumps({"error": "repo_path is required (or pass an active session)."})

    note_file = arguments.get("note_file", "")
    if not note_file:
        return json.dumps({"error": "note_file is required (relative path within notes/)."})
    reason = arguments.get("reason", "")

    # Phase5 T1: a retired asset leaves the trusted pool — its confidence
    # drops to shadow in the same write (orthogonal dimensions, but
    # retirement implies not-trusted).
    return _update_note_status(
        output_dir,
        note_file,
        "deprecated",
        reason,
        extra_meta={"confidence_level": "shadow"},
    )


# ---------------------------------------------------------------------------
#  batch_set_status
# ---------------------------------------------------------------------------


def _iter_wiki_docs(output_dir: Path):
    """Yield wiki page files (excluding system files) under *output_dir*."""
    from codewiki.src.config import WIKI_DIR, WIKI_SYSTEM_FILES

    wiki_dir = Path(output_dir) / WIKI_DIR
    if not wiki_dir.exists():
        return
    for p in sorted(wiki_dir.rglob("*.md")):
        if p.name in WIKI_SYSTEM_FILES:
            continue
        yield p


def _iter_note_docs(output_dir: Path):
    """Yield note files under *output_dir*."""
    from codewiki.src.config import NOTES_DIR

    notes_dir = Path(output_dir) / NOTES_DIR
    if not notes_dir.exists():
        return
    yield from sorted(notes_dir.rglob("*.md"))


def _read_doc_status(path: Path) -> str:
    """Return the normalized OKF status of a markdown doc (default 'draft')."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return "draft"
    if not text.startswith("---"):
        return "draft"
    end = text.find("---", 3)
    if end < 0:
        return "draft"
    try:
        import yaml

        data = yaml.safe_load(text[3:end])
        if not isinstance(data, dict):
            return "draft"
        return _norm_status(data.get("status", "draft"))
    except Exception:
        return "draft"


def handle_batch_set_status(arguments: Dict[str, Any], store: SessionStore) -> str:
    """Batch-promote wiki pages and/or notes from draft to stable (OKF v0.2).

    Scans the output directory and rewrites the frontmatter ``status`` field
    of every matching document, appending a ``verified`` event and renewing
    ``stale_after`` exactly like :func:`handle_confirm_note`.  Use this after
    a user confirms a batch of generated pages.
    """
    from codewiki.mcp.tools.workspace_result import resolve_session

    session = resolve_session(arguments, store)
    rp = arguments.get("repo_path")
    if rp:
        from codewiki.mcp.tools.workspace_layout import default_output_dir

        output_dir = default_output_dir(Path(rp).expanduser().resolve())
    elif session:
        output_dir = Path(session.output_dir).expanduser().resolve()
    else:
        return json.dumps({"error": "repo_path is required (or pass an active session)."})

    target = arguments.get("status", "stable") or "stable"
    scope = (arguments.get("scope", "all") or "all").lower()  # all | wiki | notes
    only_draft = bool(arguments.get("only_draft", True))
    dry_run = bool(arguments.get("dry_run", False))
    by = _okf_actor(arguments.get("by"))
    renew = bool(arguments.get("renew_stale_after", True))

    if target not in ("stable", "deprecated"):
        return json.dumps(
            {
                "error": f"Unsupported target status: {target}. Use 'stable' or 'deprecated'.",
            },
            ensure_ascii=False,
        )

    # Collect candidate files per scope
    candidates: List[Path] = []
    if scope in ("all", "wiki"):
        candidates.extend(_iter_wiki_docs(output_dir))
    if scope in ("all", "notes"):
        candidates.extend(_iter_note_docs(output_dir))
    if not candidates:
        return json.dumps(
            {
                "scope": scope,
                "scanned": 0,
                "updated": [],
                "skipped": [],
                "message": "No documents found.",
            },
            ensure_ascii=False,
        )

    updated: List[Dict[str, str]] = []
    skipped: List[Dict[str, str]] = []
    errors: List[Dict[str, str]] = []

    for path in candidates:
        current = _read_doc_status(path)
        rel = str(path.relative_to(output_dir))
        if only_draft and current != "draft":
            skipped.append({"file": rel, "from": current, "reason": "not draft"})
            continue
        if current == target:
            skipped.append({"file": rel, "from": current, "reason": "already target"})
            continue
        if dry_run:
            updated.append({"file": rel, "from": current, "to": target, "dry_run": True})
            continue
        result = json.loads(
            _apply_status_to_file(
                path,
                output_dir,
                target,
                verified_by=by,
                renew_stale_after=(renew and target == "stable"),
            )
        )
        if "error" in result:
            errors.append({"file": rel, "error": result["error"]})
        else:
            updated.append({"file": result["doc_file"], "from": current, "to": target})

    summary = {
        "target": target,
        "scope": scope,
        "dry_run": dry_run,
        "scanned": len(candidates),
        "updated": len([u for u in updated if not u.get("dry_run")]),
        "previewed": len([u for u in updated if u.get("dry_run")]),
        "skipped": len(skipped),
        "errors": len(errors),
        "verified_by": by,
        "renewed_stale_after": renew and target == "stable",
    }
    msg = (
        "Dry run preview — nothing written. "
        if dry_run
        else f"Batch-completed: {summary['updated']} document(s) promoted to {target}."
    )
    if errors:
        msg += f" {len(errors)} error(s) encountered."
    result_json = json.dumps(
        {
            **summary,
            "updated": updated,
            "skipped": skipped,
            "errors": errors,
            "message": msg,
        },
        indent=2,
        ensure_ascii=False,
    )
    # P2 (§4.5.2): batch confirmations drive the same aggregation counters.
    n_promoted = summary["updated"]
    if target == "stable" and not dry_run and n_promoted > 0:
        result_json = _maybe_attach_aggregation_hint(result_json, output_dir, count=n_promoted)
    return result_json


# ---------------------------------------------------------------------------
#  query_wiki
# ---------------------------------------------------------------------------
