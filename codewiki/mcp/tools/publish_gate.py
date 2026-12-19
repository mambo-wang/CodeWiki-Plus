"""Publish gate + rollback journal (S2-B, ADR-0021).

A generation attempt writes pages straight into the live wiki — B方案 deliberately
does **not** isolate readers (see ADR-0021 决策 7). What it does give back:

* one snapshot per attempt, taken when the plan is built, of every page this
  attempt owes (its pre-attempt image);
* one objective gate at ``close_session``, before the plan and job are settled;
* a rollback that touches **only** the pages that failed the gate — qualified
  pages keep their new content.

Everything here is fail-open: a missing/corrupt journal means "no gate", never
"generation breaks". The journal lives under ``<meta>/publish/<job_id>/`` and is
machine-local runtime state (git-ignored, never staged).

Boundaries (ADR-0021 后果): rollback restores the pre-attempt image, so edits
made *before* the attempt survive while edits made *during* it are overwritten;
unplanned writes and shared-pool pages are outside the snapshot; a run without a
job (legacy CLI) has no gate at all.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

logger = logging.getLogger(__name__)

PUBLISH_DIRNAME = "publish"
JOURNAL_FILENAME = "journal.json"
BACKUP_DIRNAME = "backup"
SCHEMA_VERSION = 1

DEFAULT_MODE = "enforce"
DEFAULT_MIN_PAGE_BYTES = 200
MAX_ISSUES = 20
_HASH_PREFIX = "sha256:"

# Required OKF frontmatter keys — the two every generated page carries.
_REQUIRED_FRONTMATTER_KEYS = ("type", "title")

_LOCK = threading.RLock()


# --------------------------------------------------------------------------- #
# Paths and journal IO
# --------------------------------------------------------------------------- #


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _meta_dir(repo_path: str | Path | None, output_dir: str | Path) -> Path:
    """Same analysis-state dir the job ledger uses (centralized layout aware)."""
    if repo_path:
        try:
            from codewiki.mcp.cache import analysis_meta_dir

            return Path(analysis_meta_dir(Path(repo_path), Path(output_dir)))
        except Exception:  # pragma: no cover - layout must never break the gate
            logger.debug("analysis_meta_dir failed; falling back to .meta", exc_info=True)
    return Path(output_dir) / ".meta"


def journal_dir(repo_path: str | Path | None, output_dir: str | Path, job_id: str) -> Path:
    """``<meta>/publish/<job_id>/`` — one directory per generation attempt."""
    return _meta_dir(repo_path, output_dir) / PUBLISH_DIRNAME / str(job_id)


def journal_path(repo_path: str | Path | None, output_dir: str | Path, job_id: str) -> Path:
    return journal_dir(repo_path, output_dir, job_id) / JOURNAL_FILENAME


def _normalize_key(page_key: str) -> str:
    return str(page_key or "").replace("\\", "/").strip().lstrip("./")


def _is_overview_key(page_key: str) -> bool:
    """True for the repository overview, whether routed (``wiki/overview.md``) or legacy."""
    from codewiki.src.config import OVERVIEW_FILENAME

    return Path(_normalize_key(page_key)).name == OVERVIEW_FILENAME


def _target_path(output_dir: str | Path, page_key: str) -> Path | None:
    """Absolute page path, or None when the key escapes the wiki root."""
    od = Path(output_dir).resolve()
    key = _normalize_key(page_key)
    if not key:
        return None
    candidate = (od / key).resolve()
    try:
        candidate.relative_to(od)
    except ValueError:
        return None
    return candidate


def _read_journal(path: Path) -> dict[str, Any] | None:
    """Parsed journal, or None when missing/corrupt (both mean "no gate")."""
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        logger.warning("publish journal unreadable: %s", path, exc_info=True)
        return None
    if not isinstance(data, dict):
        logger.warning("publish journal malformed: %s", path)
        return None
    entries = data.get("entries")
    if not isinstance(entries, list):
        data["entries"] = []
    return data


def _write_journal(path: Path, journal: dict[str, Any]) -> None:
    from codewiki.src.store import atomic_write, locked

    with locked(path):
        atomic_write(path, json.dumps(journal, ensure_ascii=False, indent=2))


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    """Byte-exact atomic replace (backups must round-trip arbitrary encodings)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / f"{path.name}.tmp.{os.getpid()}.{threading.get_ident()}"
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    finally:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass


def _fingerprint(data: bytes) -> str:
    return _HASH_PREFIX + hashlib.sha256(data).hexdigest()


# --------------------------------------------------------------------------- #
# Snapshot (one hook, at plan time)
# --------------------------------------------------------------------------- #


def snapshot_owed_pages(
    repo_path: str | Path | None,
    output_dir: str | Path,
    page_keys: Iterable[str],
    *,
    job_id: str,
) -> dict[str, Any]:
    """Record the pre-attempt image of every page this attempt owes.

    Idempotent per ``(job_id, page_key)``: the FIRST image is the correct
    "before the attempt" baseline, so a resumed attempt must never overwrite it
    with content an earlier attempt already damaged.
    """
    result: dict[str, Any] = {"entries": 0, "created": [], "skipped": [], "enabled": False}
    if not job_id:
        return result
    keys = [k for k in (_normalize_key(p) for p in page_keys) if k]
    if not keys:
        return result

    try:
        jdir = journal_dir(repo_path, output_dir, job_id)
        jpath = jdir / JOURNAL_FILENAME
        with _LOCK:
            journal = _read_journal(jpath) or {
                "schema_version": SCHEMA_VERSION,
                "job_id": str(job_id),
                "created_at": _now(),
                "entries": [],
            }
            entries = [e for e in journal.get("entries") or [] if isinstance(e, dict)]
            known = {str(e.get("page_key") or "") for e in entries}
            for key in keys:
                if key in known:
                    result["skipped"].append(key)
                    continue
                target = _target_path(output_dir, key)
                if target is None:
                    logger.warning("publish snapshot skipped escaping page key: %s", key)
                    result["skipped"].append(key)
                    continue
                if target.is_file():
                    try:
                        data = target.read_bytes()
                    except OSError:
                        logger.warning("publish snapshot could not read %s", target, exc_info=True)
                        result["skipped"].append(key)
                        continue
                    backup_rel = f"{BACKUP_DIRNAME}/{key}"
                    backup_path = jdir / backup_rel
                    _atomic_write_bytes(backup_path, data)
                    entries.append(
                        {
                            "page_key": key,
                            "action": "overwrite",
                            "backup": backup_rel,
                            "pre_bytes": len(data),
                            "pre_fingerprint": _fingerprint(data),
                        }
                    )
                else:
                    entries.append(
                        {
                            "page_key": key,
                            "action": "create",
                            "backup": None,
                            "pre_bytes": 0,
                            "pre_fingerprint": None,
                        }
                    )
                known.add(key)
                result["created"].append(key)
            journal["entries"] = entries
            _write_journal(jpath, journal)
            result["entries"] = len(entries)
            result["enabled"] = True
        _cleanup_stale_journals(repo_path, output_dir, keep_job_id=str(job_id))
    except Exception:
        logger.warning("publish snapshot failed (non-fatal)", exc_info=True)
    return result


def _cleanup_stale_journals(
    repo_path: str | Path | None, output_dir: str | Path, *, keep_job_id: str
) -> None:
    """Drop journal directories left by earlier jobs (best-effort)."""
    try:
        root = _meta_dir(repo_path, output_dir) / PUBLISH_DIRNAME
        if not root.is_dir():
            return
        for child in root.iterdir():
            if child.is_dir() and child.name != keep_job_id:
                shutil.rmtree(child, ignore_errors=True)
    except OSError:
        logger.debug("stale publish journal cleanup skipped", exc_info=True)


def cleanup_journal(repo_path: str | Path | None, output_dir: str | Path, job_id: str) -> None:
    """Remove one job's journal + backups (never raises)."""
    if not job_id:
        return
    try:
        shutil.rmtree(journal_dir(repo_path, output_dir, job_id), ignore_errors=True)
    except OSError:  # pragma: no cover - rmtree already ignores most errors
        logger.debug("publish journal cleanup failed", exc_info=True)


# --------------------------------------------------------------------------- #
# Validation
# --------------------------------------------------------------------------- #


def _publish_config(schema: dict[str, Any] | None) -> tuple[str, int]:
    """``(mode, min_page_bytes)`` from ``conventions.publish`` with defaults."""
    mode = DEFAULT_MODE
    min_bytes = DEFAULT_MIN_PAGE_BYTES
    conventions = (schema or {}).get("conventions") if isinstance(schema, dict) else None
    publish = conventions.get("publish") if isinstance(conventions, dict) else None
    if not isinstance(publish, dict):
        return mode, min_bytes
    raw_mode = str(publish.get("mode") or "").strip().lower()
    if raw_mode in ("enforce", "observe"):
        mode = raw_mode
    raw_min = publish.get("min_page_bytes")
    if isinstance(raw_min, int) and not isinstance(raw_min, bool) and raw_min >= 0:
        min_bytes = raw_min
    return mode, min_bytes


def _issue(page_key: str, code: str, severity: str, detail: str) -> dict[str, Any]:
    return {"page_key": page_key, "code": code, "severity": severity, "detail": detail}


def _frontmatter_error(text: str) -> tuple[str | None, str]:
    """``(error, body)`` — mirrors ``doc_writer``'s check plus required keys.

    ``doc_writer._frontmatter_error`` is a closure inside ``_inject_evidence``
    and cannot be imported, so the same rules are restated here.
    """
    from codewiki.src.frontmatter import find_frontmatter_end

    def _body(end: int) -> str:
        tail = text[end:]
        newline = tail.find("\n")
        return tail[newline + 1 :] if newline >= 0 else ""

    if not text.startswith("---"):
        return "缺少 frontmatter", text
    try:
        end = find_frontmatter_end(text)
    except ValueError:
        return "frontmatter 缺少闭合 fence", text
    if end < 0:
        return "frontmatter 缺少闭合 fence", text
    try:
        import yaml  # type: ignore[import-untyped]

        data = yaml.safe_load(text[3:end])
    except Exception as exc:  # YAMLError and friends
        return f"frontmatter 不是可解析的 YAML：{exc}", _body(end)
    if not isinstance(data, dict):
        return "frontmatter 必须是 YAML mapping", _body(end)
    missing = [k for k in _REQUIRED_FRONTMATTER_KEYS if not str(data.get(k) or "").strip()]
    if missing:
        return f"frontmatter 缺少必需键：{', '.join(missing)}", _body(end)
    return None, _body(end)


def validate_pages(
    output_dir: str | Path,
    page_keys: Iterable[str],
    *,
    schema: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Objective gate over *page_keys*; returns ``[{page_key, code, severity, detail}]``.

    Blocking codes: ``page_missing`` / ``page_unreadable`` / ``frontmatter_invalid``
    / ``page_too_small`` / ``page_degenerated`` (only when the degeneration
    inspector reports ``severity: error``). Depth findings are advisory only —
    the depth inspector itself only ever warns.
    """
    od = Path(output_dir)
    if schema is None:
        try:
            from codewiki.mcp.tools.page_router import load_schema

            schema = load_schema(od)
        except Exception:
            schema = {}
    _mode, min_bytes = _publish_config(schema)

    issues: list[dict[str, Any]] = []
    for raw_key in page_keys:
        key = _normalize_key(raw_key)
        if not key:
            continue
        target = _target_path(od, key)
        if target is None:
            issues.append(_issue(key, "page_missing", "block", "页面键越出知识库根目录"))
            continue
        if not target.is_file():
            issues.append(_issue(key, "page_missing", "block", "页面不存在或不是文件"))
            continue
        try:
            content = target.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            issues.append(_issue(key, "page_unreadable", "block", f"页面无法按 UTF-8 读取：{exc}"))
            continue

        error, body = _frontmatter_error(content)
        if error:
            issues.append(_issue(key, "frontmatter_invalid", "block", error))

        body_bytes = len(body.encode("utf-8", errors="replace"))
        if body_bytes < min_bytes:
            issues.append(
                _issue(
                    key,
                    "page_too_small",
                    "block",
                    f"正文 {body_bytes} 字节，低于阈值 {min_bytes}",
                )
            )

        try:
            from codewiki.src.page_degeneration import inspect_page_degeneration

            for item in inspect_page_degeneration(content, schema) or []:
                if str(item.get("severity")) == "error":
                    issues.append(
                        _issue(
                            key,
                            "page_degenerated",
                            "block",
                            str(item.get("message") or item.get("kind") or "页内退化"),
                        )
                    )
        except Exception:
            logger.debug("page degeneration check skipped for %s", key, exc_info=True)

        page_type = "overview" if _is_overview_key(key) else "module"
        if page_type == "module":
            try:
                from codewiki.src.doc_depth import inspect_document

                warnings = inspect_document(content, schema, page_type="module") or []
            except Exception:
                warnings = []
            if warnings:
                first = str(warnings[0].get("message") or "").strip()
                issues.append(
                    _issue(
                        key,
                        "depth_warning",
                        "advisory",
                        f"{len(warnings)} 条深度告警：{first}",
                    )
                )
    return issues


# --------------------------------------------------------------------------- #
# Publish / rollback
# --------------------------------------------------------------------------- #


def _page_type_for(key: str) -> str:
    return "overview" if _is_overview_key(key) else "module"


def _stem_for(key: str) -> str:
    return Path(_normalize_key(key)).stem


def _drop_manifest_page(output_dir: str | Path, page_key: str) -> None:
    try:
        from codewiki.mcp.tools.page_manifest import load_manifest, remove_page, save_manifest

        manifest = load_manifest(Path(output_dir))
        remove_page(manifest, page_key)
        save_manifest(Path(output_dir), manifest)
    except Exception:
        logger.warning("page_manifest rollback cleanup failed (non-fatal)", exc_info=True)


def _refresh_manifest_page(
    output_dir: str | Path, repo_path: str | Path | None, page_key: str, target: Path
) -> None:
    """Re-stamp the manifest entry for a page whose content was restored."""
    try:
        from codewiki.mcp.tools.page_manifest import upsert_page_manifest
        from codewiki.mcp.tools.workspace_layout import routing_for_write

        partition = routing_for_write(Path(output_dir), repo_path)
        upsert_page_manifest(
            Path(output_dir),
            target,
            session=None,
            filename=target.name,
            page_type=_page_type_for(page_key),
            repo_name=partition or (Path(repo_path).name if repo_path else None),
            repo_path=str(repo_path) if repo_path else None,
        )
    except Exception:
        logger.warning("page_manifest refresh after rollback failed (non-fatal)", exc_info=True)


def _stage_removal(target: Path) -> None:
    """Keep the index ghost-free after a rolled-back create (best-effort)."""
    try:
        from codewiki.src.git_sync import auto_stage

        auto_stage(target, removed=True)
    except Exception:
        logger.debug("staging removal skipped", exc_info=True)


def publish_or_rollback(
    repo_path: str | Path | None,
    output_dir: str | Path,
    *,
    job: dict[str, Any] | None,
    owed_keys: list[str],
) -> dict[str, Any] | None:
    """Validate this job's pages; roll back the failures; return the report.

    ``None`` means "no gate ran" (no job id, no journal, or an unreadable
    journal) — callers must then leave the response untouched.
    """
    job_id = str((job or {}).get("job_id") or "")
    if not job_id:
        return None
    jdir = journal_dir(repo_path, output_dir, job_id)
    journal = _read_journal(jdir / JOURNAL_FILENAME)
    if journal is None:
        return None

    try:
        from codewiki.mcp.tools.page_router import load_schema

        schema = load_schema(output_dir)
    except Exception:
        schema = {}
    mode, _min_bytes = _publish_config(schema)

    keys = [k for k in dict.fromkeys(_normalize_key(p) for p in owed_keys) if k]
    if not keys:
        return None
    issues = validate_pages(output_dir, keys, schema=schema)
    # One page may carry several blocking findings; the gate acts per page.
    blocked_by_page: dict[str, list[dict[str, Any]]] = {}
    for issue in issues:
        if issue["severity"] == "block":
            blocked_by_page.setdefault(issue["page_key"], []).append(issue)
    blocked_keys = [k for k in keys if k in blocked_by_page]
    report: dict[str, Any] = {
        "mode": mode,
        "validated": len(keys),
        "blocked": len(blocked_keys),
        "rolled_back": 0,
        "kept": len(keys) - len(blocked_keys),
        "issues": issues[:MAX_ISSUES],
    }

    if not blocked_keys:
        if mode == "enforce":
            cleanup_journal(repo_path, output_dir, job_id)
        if issues:
            report["hint"] = "发布闸门通过，仅有提示级告警。"
        return report

    if mode == "observe":
        report["hint"] = (
            "conventions.publish.mode=observe：只报告不回滚。"
            f"{len(blocked_keys)} 个页面未通过发布校验。"
        )
        return report

    entries = {
        str(e.get("page_key") or ""): e for e in journal.get("entries") or [] if isinstance(e, dict)
    }
    from codewiki.mcp.tools import job_state

    rolled_back = 0
    revoked: list[str] = []
    for key in blocked_keys:
        code = str(blocked_by_page[key][0].get("code") or "publish_blocked")
        entry = entries.get(key)
        target = _target_path(output_dir, key)
        if entry is None or target is None:
            job_state.record_degraded(
                repo_path,
                output_dir,
                stage="publish",
                code=code,
                detail=f"{key}（无尝试前镜像，未回滚）",
            )
            continue
        if str(entry.get("action")) == "overwrite":
            backup_rel = str(entry.get("backup") or "")
            backup_path = (jdir / backup_rel).resolve() if backup_rel else None
            if backup_path is None or not backup_path.is_file():
                job_state.record_degraded(
                    repo_path,
                    output_dir,
                    stage="publish",
                    code=code,
                    detail=f"{key}（备份缺失，未回滚）",
                )
                continue
            try:
                _atomic_write_bytes(target, backup_path.read_bytes())
            except OSError:
                logger.warning("publish rollback write failed: %s", target, exc_info=True)
                job_state.record_degraded(
                    repo_path,
                    output_dir,
                    stage="publish",
                    code=code,
                    detail=f"{key}（回滚写入失败）",
                )
                continue
            _refresh_manifest_page(output_dir, repo_path, key, target)
        else:
            existed = target.is_file()
            try:
                if existed:
                    target.unlink()
                    _stage_removal(target)
            except OSError:
                logger.warning("publish rollback delete failed: %s", target, exc_info=True)
                job_state.record_degraded(
                    repo_path,
                    output_dir,
                    stage="publish",
                    code=code,
                    detail=f"{key}（回滚删除失败）",
                )
                continue
            _drop_manifest_page(output_dir, key)
            if not existed:
                # Never reached disk: its pre-attempt state (absent) is already
                # in place, so there is nothing to undo — only the ledger needs
                # correcting (below).
                revoked.append(key)
                job_state.record_degraded(
                    repo_path, output_dir, stage="publish", code=code, detail=key
                )
                continue
        revoked.append(key)
        rolled_back += 1
        job_state.record_degraded(repo_path, output_dir, stage="publish", code=code, detail=key)

    if revoked:
        # The attempt did not deliver these pages: without revoking them the
        # ledger would still claim them written and close the job ``done``.
        job_state.revoke_written(repo_path, output_dir, [_stem_for(k) for k in revoked])

    cleanup_journal(repo_path, output_dir, job_id)
    report["rolled_back"] = rolled_back
    report["hint"] = (
        f"{len(blocked_keys)} 个页面未通过发布校验，{rolled_back} 个已回滚到本次尝试前的内容；"
        "其余页面本就未落盘或无法回滚（见 issues）。job 处于 degraded，补齐后可续跑。"
    )
    return report
