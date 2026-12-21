"""MCP tools: ingest_source + retract_source — third-party document management.

ingest_source: Import third-party documents (PDF, MD, DOCX, HTML) into the
raw/sources/ directory and register them in source_registry.json.

retract_source: Remove a previously imported source document and clean up
references (flag_stale or remove_refs mode).
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from codewiki.mcp.session import SessionState, SessionStore

logger = logging.getLogger(__name__)


def _load_registry(output_dir: Path) -> Dict[str, Any]:
    """Load source_registry.json from output_dir/.meta/. Falls back to root for compat."""
    from codewiki.src.config import SOURCE_REGISTRY_FILENAME, META_DIR

    # Prefer .meta/ location, fallback to root (backward compat)
    meta_path = output_dir / META_DIR / SOURCE_REGISTRY_FILENAME
    root_path = output_dir / SOURCE_REGISTRY_FILENAME
    reg_path = meta_path if meta_path.exists() else root_path
    if not reg_path.exists():
        return {"sources": {}, "version": 1}
    try:
        data = json.loads(reg_path.read_text(encoding="utf-8"))
        return (
            data if isinstance(data, dict) and "sources" in data else {"sources": {}, "version": 1}
        )
    except (json.JSONDecodeError, OSError):
        return {"sources": {}, "version": 1}


def _save_registry(output_dir: Path, registry: Dict[str, Any]) -> None:
    """Persist source_registry.json to output_dir/.meta/."""
    from codewiki.src.config import SOURCE_REGISTRY_FILENAME, META_DIR

    meta_dir = output_dir / META_DIR
    meta_dir.mkdir(parents=True, exist_ok=True)
    from codewiki.src.store import locked_write

    reg_path = meta_dir / SOURCE_REGISTRY_FILENAME
    locked_write(reg_path, json.dumps(registry, indent=2, ensure_ascii=False))


def _retire_registered_file(output_dir: Path, registry: Dict[str, Any], name: str) -> None:
    """Move the previously registered raw file for *name* into .trash/.

    Called from ingest_source after the caller confirmed an overwrite
    (``overwrite=true``): the old document is retired so the new file can take
    over the canonical ``raw/sources/<name>`` path.  Deleting directly is
    avoided — files go to .trash/ for recoverability, mirroring
    retract_source's remove_refs mode.
    """
    info = registry.get("sources", {}).get(name)
    if not isinstance(info, dict):
        return
    rel = info.get("path")
    if not rel:
        return
    old_abs = output_dir / rel
    if not old_abs.exists():
        return
    try:
        trash_dir = output_dir / ".trash"
        trash_dir.mkdir(parents=True, exist_ok=True)
        dest = trash_dir / old_abs.name
        if dest.exists():
            dest = trash_dir / f"{old_abs.stem}_{int(datetime.now().timestamp())}{old_abs.suffix}"
        shutil.move(str(old_abs), str(dest))
        logger.info("Overwrite confirmed: retired %s -> %s", old_abs, dest)
    except OSError as e:
        logger.warning("Failed to retire old source file %s: %s", old_abs, e)


def _resolve_output_dir(session: Optional[SessionState], arguments: Dict) -> Path:
    """Resolve the output directory — delegates to the shared store bridge."""
    from codewiki.mcp.tools.store_bridge import resolve_output_dir

    return resolve_output_dir(session, arguments)


def _okf_source_entry(output_dir: Path, name: str, info: Dict[str, Any]) -> Dict[str, Any]:
    """Map a source_registry.json entry to an OKF v0.2 ``sources`` item (§5.1)."""
    entry: Dict[str, Any] = {"id": name}
    rel_path = info.get("path", "")
    if rel_path:
        entry["resource"] = rel_path.replace("\\", "/")
    elif info.get("original_path"):
        entry["resource"] = info["original_path"]
    if info.get("description"):
        entry["title"] = info["description"]
    imported_at = info.get("imported_at", "")
    if imported_at:
        entry["last_modified"] = imported_at[:10]  # YYYY-MM-DD
    return entry


def _rmw_page(page_path: Path, transform) -> bool:
    """Read-modify-write a page under the sidecar lock (Phase 2 §5.3).

    *transform(text)* returns the new text or None to abort (no change).
    The read AND the write both happen inside the lock — a read outside it
    could silently drop a concurrent writer's change.
    Returns True when the file was written.
    """
    from codewiki.src.store import locked_rmw

    try:
        return locked_rmw(page_path, transform) is not None
    except OSError as e:
        logger.debug("locked page rewrite skipped for %s: %s", page_path, e)
        return False


def _merge_okf_sources_entry(page_path: Path, entry: Dict[str, Any]) -> None:
    """Merge one OKF ``sources`` entry into a page's frontmatter (idempotent).

    Uses a YAML round-trip so list-of-mapping values stay well-formed.
    Existing entries with the same ``id`` are left untouched.
    """

    def _merge(content: str):
        if not content.startswith("---"):
            return None  # pages without frontmatter are handled elsewhere
        end = content.find("---", 3)
        if end < 0:
            return None
        try:
            import yaml

            data = yaml.safe_load(content[3:end])
            if not isinstance(data, dict):
                return None
            sources = data.get("sources")
            if isinstance(sources, dict):
                sources = [sources]
            if not isinstance(sources, list):
                sources = []
            if any(isinstance(s, dict) and s.get("id") == entry.get("id") for s in sources):
                return None  # already present
            sources.append(entry)
            data["sources"] = sources
            new_fm = yaml.safe_dump(
                data, allow_unicode=True, sort_keys=False, default_flow_style=False
            )
            return f"---\n{new_fm}---{content[end + 3 :]}"
        except Exception as e:
            logger.debug("OKF sources merge skipped for %s: %s", page_path, e)
            return None

    _rmw_page(page_path, _merge)


def _ensure_source_frontmatter(
    dest_path: Path, name: str, description: str, output_dir: Optional[Path] = None
) -> None:
    """Ensure an ingested raw/sources markdown file carries OKF frontmatter.

    OKF v0.2 §11 conformance applies to every non-reserved .md in the
    bundle, including raw/sources/.  Only .md files are affected; binary
    formats are outside the spec's scope.

    ``stale_after`` / ``tags`` fall back to the bundle's schema.yaml
    conventions when *output_dir* is provided.
    """
    if dest_path.suffix.lower() != ".md":
        return
    try:
        content = dest_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return
    if content.startswith("---"):
        return  # keep whatever the source document already declares
    from codewiki.src.frontmatter import inject_okf_frontmatter

    fm = inject_okf_frontmatter(
        content,
        type_="Source",
        title=name,
        output_dir=output_dir,
        description=description or name,
        status="stable",
    )
    from codewiki.src.store import locked_write

    try:
        locked_write(dest_path, fm)
    except OSError as e:
        logger.warning("Failed to add OKF frontmatter to %s: %s", dest_path, e)


def _inject_source_refs(output_dir: Path, related_pages: List[str], source_name: str) -> None:
    """Inject source_ref into the YAML frontmatter of related wiki pages.

    For each page in *related_pages*, resolves the file path relative to
    *output_dir* and adds ``source_ref: "<source_name>"`` to its frontmatter.
    If the page already has a ``source_refs`` list, appends to it instead.
    Pages that cannot be found or read are silently skipped.

    OKF v0.2: additionally merges a ``sources`` entry (§5.1) into the page
    frontmatter so provenance is readable by any OKF consumer.
    """
    registry = _load_registry(output_dir)
    info = registry.get("sources", {}).get(source_name, {})
    okf_entry = _okf_source_entry(output_dir, source_name, info) if info else {"id": source_name}

    for page_ref in related_pages:
        # Resolve page path: try as-is relative to output_dir, then in wiki/
        page_path = output_dir / page_ref
        if not page_path.exists():
            page_path = output_dir / "wiki" / page_ref
        if not page_path.exists():
            logger.debug("Related page not found, skipping source_ref injection: %s", page_ref)
            continue

        source_ref_line = f'source_ref: "{source_name}"'

        def _inject(content: str):
            if content.startswith("---"):
                # Has existing frontmatter — find the closing delimiter
                end_idx = content.find("---", 3)
                if end_idx < 0:
                    return None
                frontmatter = content[3:end_idx]
                rest = content[end_idx:]  # includes closing "---" and body

                # Check if source_refs list already exists
                if "source_refs:" in frontmatter:
                    # Append to existing source_refs list (YAML list item)
                    # Find the source_refs line and insert after its block
                    lines = frontmatter.split("\n")
                    insert_idx = None
                    for i, line in enumerate(lines):
                        if line.strip().startswith("source_refs:"):
                            # Find end of the list (next non-indented, non-list line)
                            insert_idx = i + 1
                            while insert_idx < len(lines) and (
                                lines[insert_idx].startswith("  ")
                                or lines[insert_idx].strip().startswith("- ")
                            ):
                                insert_idx += 1
                            break
                    if insert_idx is not None:
                        # Avoid duplicate
                        if (
                            f'- "{source_name}"' not in frontmatter
                            and f"- {source_name}" not in frontmatter
                        ):
                            lines.insert(insert_idx, f'  - "{source_name}"')
                            frontmatter = "\n".join(lines)
                else:
                    # Add source_ref field to frontmatter
                    frontmatter = frontmatter.rstrip("\n") + f"\n{source_ref_line}\n"

                new_content = "---" + frontmatter + rest
            else:
                # No frontmatter — create one
                new_content = f"---\n{source_ref_line}\n---\n\n" + content

            return new_content if new_content != content else None

        # Phase 2 §5.3: read + inject under the sidecar lock
        _rmw_page(page_path, _inject)

        # OKF v0.2 §5.1: dual-write the `sources` frontmatter entry
        _merge_okf_sources_entry(page_path, okf_entry)


# Text formats whose body can be fingerprinted for version-sibling detection.
# Binary formats (pdf/docx) have no text extractor yet — they skip the gate.
_TEXT_SUFFIXES = {".md", ".markdown", ".html", ".htm", ".txt", ".rst"}
_HTML_TAG_RE = re.compile(r"<[^>]+>")

# Binary formats markitdown can convert to a Markdown sidecar (ADR-0018).
# The sidecar is the readable projection: fingerprinting, [^src:...] line-range
# citations and the extraction workflow all anchor on it, never on raw bytes.
# Keep in sync with the official tool description (registry.py) — only formats
# we promise in the docs belong here. .pptx/.msg verified against the
# installed markitdown's converter registry (PptxConverter / OutlookMsgConverter).
_CONVERTIBLE_SUFFIXES = {".pdf", ".docx", ".xlsx", ".pptx", ".msg"}
_CONVERTED_SUFFIX = ".converted.md"

# P0 scan detection: a PDF whose extracted text averages fewer characters per
# page than this threshold is flagged as a probable scan (text layer missing).
# Normal prose PDFs run 500-1500 chars/page; 40 only catches near-image-only
# files, keeping the false-positive rate negligible.
_MIN_PDF_CHARS_PER_PAGE = 40


def _pdf_page_count(src: Path) -> int:
    """Page count of a PDF via pypdf; 0 when unreadable (fail-open)."""
    try:
        from pypdf import PdfReader  # type: ignore[import-not-found]

        return len(PdfReader(str(src)).pages)
    except Exception:  # noqa: BLE001 — detection must never block the import
        return 0


def _plain_text(path: Path) -> Optional[str]:
    """UTF-8 text of *path* if it is a text document, else None (HTML tags stripped).

    Binary sources fall back to their converted Markdown sidecar when one
    exists (ADR-0018) — that keeps the version-sibling gate working for
    pdf/docx without touching the fingerprint logic.
    """
    suffix = path.suffix.lower()
    if suffix not in _TEXT_SUFFIXES:
        if suffix in _CONVERTIBLE_SUFFIXES:
            sidecar = path.with_name(path.stem + _CONVERTED_SUFFIX)
            if sidecar.exists():
                try:
                    return sidecar.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError):
                    return None
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    if suffix in (".html", ".htm"):
        text = _HTML_TAG_RE.sub(" ", text)
    return text


def _convert_to_markdown(src: Path, name: str) -> Tuple[Dict[str, Any], Optional[str]]:
    """Convert a binary source to Markdown text via markitdown (ADR-0018).

    Pure in-memory conversion — the sidecar is persisted by the caller only
    after all version gates pass. Fail-open by design: any failure (missing
    dependency, empty output, converter exception) is recorded structurally
    and the import proceeds unchanged. Returns ``(registry_fields,
    converted_text)``; ``derived_text`` is filled in by the caller at persist
    time.

    For PDFs the result also carries scan detection fields (P0): ``pages``,
    ``chars_per_page`` and ``scan_suspected``. A PDF whose extracted text
    averages fewer than ``_MIN_PDF_CHARS_PER_PAGE`` characters per page is
    flagged as a probable scan — the caller gates the import on user
    confirmation (``allow_scan``) instead of silently storing a near-empty
    sidecar.
    """
    result: Dict[str, Any] = {"derived_text": None, "convert_error": None}
    if src.suffix.lower() not in _CONVERTIBLE_SUFFIXES:
        return result, None
    try:
        from markitdown import MarkItDown
    except ImportError:
        logger.info(
            "markitdown not installed — skipping conversion for %s "
            "(pip install codewiki-plus[convert])",
            src.name,
        )
        result["convert_error"] = "dependency_missing"
        return result, None
    try:
        md = MarkItDown()
        converted = md.convert(str(src))
        text = (converted.text_content or "").strip()
        if not text:
            result["convert_error"] = "empty_output"
            # Option B (2026-12-21 decision): keep fail-open, but a PDF with a
            # fully empty text layer is the classic scanned-document case the
            # P0 scan gate was designed for — surface it instead of staying
            # silent. Non-PDFs keep the plain empty_output error.
            if src.suffix.lower() == ".pdf":
                result["convert_hint"] = (
                    "PDF text layer is empty — likely a scanned document. "
                    "Imported as-is (fail-open); consider OCR before relying "
                    "on this source."
                )
            return result, None
        # P0 scan detection — only for PDFs, only when page count is readable.
        if src.suffix.lower() == ".pdf":
            pages = _pdf_page_count(src)
            if pages:
                chars_per_page = len(text) / pages
                result["pages"] = pages
                result["chars_per_page"] = round(chars_per_page, 1)
                result["scan_suspected"] = chars_per_page < _MIN_PDF_CHARS_PER_PAGE
        return result, text
    except Exception as e:  # noqa: BLE001 — fail-open: converter bugs must not block import
        logger.warning("markitdown conversion failed for %s: %s", src.name, e)
        result["convert_error"] = "converter_exception"
        return result, None


def _frontmatter_dict(text: str) -> Dict[str, Any]:
    """Parse the YAML frontmatter block of a text document."""
    if not text.startswith("---"):
        return {}
    end = text.find("---", 3)
    if end < 0:
        return {}
    try:
        import yaml

        data = yaml.safe_load(text[3:end])
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _body_without_frontmatter(text: str) -> str:
    """Strip a leading YAML frontmatter block (headings/fields are not prose)."""
    if text.startswith("---"):
        end = text.find("---", 3)
        if end > 0:
            text = text[end + 3 :]
    return text


def _declared_supersedes(text: str) -> Optional[str]:
    """The ``supersedes`` source id declared in the document frontmatter, if any.

    The author stating "this document replaces X" is the strongest signal of
    all — declared intent beats any fingerprint inference.
    """
    fm = _frontmatter_dict(text)
    declared = fm.get("supersedes")
    return declared.strip() if isinstance(declared, str) and declared.strip() else None


def _registered_fingerprint(output_dir: Path, info: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Similarity fingerprint of a registered entry, backfilled from its raw file
    when the entry predates fingerprinting."""
    fp = info.get("similarity")
    if isinstance(fp, dict) and fp.get("sketch"):
        return fp
    rel = info.get("path")
    if not rel:
        return None
    text = _plain_text(output_dir / rel)
    if text is None:
        return None
    from codewiki.src import doc_similarity

    fp = doc_similarity.compute_fingerprint(_body_without_frontmatter(text))
    # Backfill so the next comparison is purely in-memory; the entry is part of
    # the registry dict, so it is persisted on the next _save_registry.
    info["similarity"] = fp
    return fp


def _best_sibling(
    output_dir: Path,
    registry: Dict[str, Any],
    fingerprint: Dict[str, Any],
    skip_name: Optional[str] = None,
) -> tuple:
    """Closest registered source by body similarity, with human-readable evidence.

    Returns ``(name, score, shared_headings, backfilled)`` — score 0.0 when
    nothing matches. ``backfilled`` is True when at least one entry's
    fingerprint had to be recomputed from disk (caller should persist).
    """
    from codewiki.src import doc_similarity

    best = (None, 0.0, [], False)
    for existing_name, info in registry.get("sources", {}).items():
        if not isinstance(info, dict) or info.get("status") == "retracted":
            continue
        if existing_name == skip_name:
            continue
        had_fp = isinstance(info.get("similarity"), dict) and bool(info["similarity"].get("sketch"))
        fp = _registered_fingerprint(output_dir, info)
        if fp is None:
            continue
        if not had_fp:
            # Recomputed from disk — mark so the caller persists all backfills
            # (even when this entry does not become the best match).
            best = (best[0], best[1], best[2], True)
        score = doc_similarity.similarity(fingerprint, fp)
        if score > best[1]:
            best = (
                existing_name,
                score,
                doc_similarity.shared_headings(fingerprint, fp),
                best[3],
            )
    return best


def handle_ingest_source(
    arguments: Dict[str, Any],
    store: SessionStore,
) -> str:
    """Import a third-party document into the knowledge base.

    The source file is copied to raw/sources/<name> and registered in
    source_registry.json so query_wiki and lint_wiki can track it.
    """
    session_id = arguments.get("session_id")
    session = store.get(session_id) if session_id else None
    if session is None and session_id:
        return json.dumps({"error": f"Session {session_id} not found or expired."})

    try:
        output_dir = _resolve_output_dir(session, arguments)
    except ValueError as e:
        return json.dumps({"error": str(e)})

    # Validate inputs
    source_path = arguments.get("source_ref")
    if not source_path:
        return json.dumps({"error": "source_ref is required."})

    src = Path(source_path).expanduser().resolve()
    if not src.exists():
        return json.dumps({"error": f"Source file not found: {source_path}"})

    name = arguments.get("name", src.stem)
    source_type = arguments.get("source_type", src.suffix.lstrip(".").lower())
    description = arguments.get("description", "")
    version = arguments.get("version", "")
    related_pages = arguments.get("related_pages", [])

    # SHA-256 content fingerprint for deduplication
    try:
        content_hash = hashlib.sha256(src.read_bytes()).hexdigest()
    except OSError:
        content_hash = ""
    hash_key = f"sha256:{content_hash}" if content_hash else ""

    # Load the registry once — used for dedup, name-conflict detection and
    # overwrite bookkeeping below.
    registry = _load_registry(output_dir)

    # 1) Content-level dedup: identical content anywhere → duplicate.
    #    Mirrors the name-conflict guard below: the tool MUST NOT decide on the
    #    caller's behalf. It stores nothing, reports the clash and surfaces the
    #    paths the user can choose from; re-running with overwrite=true is the
    #    explicit "user agreed" signal.
    overwrite = bool(arguments.get("overwrite", False))
    duplicate_of: Optional[str] = None
    if content_hash:
        for existing_name, info in registry.get("sources", {}).items():
            if isinstance(info, dict) and info.get("content_hash") == hash_key:
                if info.get("status") != "retracted":
                    duplicate_of = existing_name
                    break

    if duplicate_of:
        dup_info = registry["sources"][duplicate_of]
        # A confirmed re-import is only meaningful when it targets the SAME
        # identifier. Overwriting under a *different* name would store a second
        # copy of byte-identical content and pollute retrieval with duplicates.
        if overwrite and duplicate_of != name:
            return json.dumps(
                {
                    "status": "error",
                    "name": name,
                    "duplicate_of": duplicate_of,
                    "message": (
                        f"Content is already registered as '{duplicate_of}'; refusing to "
                        f"store a second copy under '{name}'. Ask the user: reuse "
                        f"'{duplicate_of}' as-is, or retract_source('{duplicate_of}') "
                        "first and then import under the new name."
                    ),
                },
                indent=2,
                ensure_ascii=False,
            )
        if not overwrite:
            return json.dumps(
                {
                    "status": "duplicate",
                    "name": name,
                    "existing_name": duplicate_of,
                    "existing": {
                        "name": duplicate_of,
                        "path": dup_info.get("path", ""),
                        "original_path": dup_info.get("original_path", ""),
                        "imported_at": dup_info.get("imported_at", ""),
                        "description": dup_info.get("description", ""),
                        "content_hash": dup_info.get("content_hash", ""),
                    },
                    "content_hash": f"sha256:{content_hash[:16]}...",
                    "requires_user_confirmation": True,
                    "user_options": [
                        f"reuse (recommended): skip this import and work with the already "
                        f"registered source '{duplicate_of}' — the bytes are identical",
                        f"overwrite: only after the user agrees, re-run with "
                        f"overwrite=true and name='{duplicate_of}' to re-store the same "
                        "document under its canonical name (the old raw file moves to .trash)",
                        f"rename: only if the user wants a separate identifier — "
                        f"retract_source('{duplicate_of}') first, then import under a new name",
                    ],
                    "message": (
                        f"Content is byte-identical to existing source '{duplicate_of}' "
                        f"({dup_info.get('path') or dup_info.get('original_path')}, imported "
                        f"{dup_info.get('imported_at', 'unknown')}). Nothing was stored. "
                        "ASK THE USER which path to take before calling this tool again — "
                        "do not silently skip, rename or overwrite on your own."
                    ),
                },
                indent=2,
                ensure_ascii=False,
            )
        # Confirmed overwrite of the same identifier: retire the old raw file so
        # the fresh copy takes the canonical path (handled further below).
        _retire_registered_file(output_dir, registry, duplicate_of)

    # 2) Name-level conflict guard: the identifier is already registered to a
    #    *different* document. Never overwrite silently — surface the conflict
    #    and require explicit overwrite=true (user consent) before replacing.
    existing = registry.get("sources", {}).get(name)
    name_conflict = bool(
        isinstance(existing, dict)
        and existing.get("status") != "retracted"
        and existing.get("content_hash") != hash_key
    )
    if name_conflict and not overwrite:
        return json.dumps(
            {
                "status": "conflict",
                "name": name,
                "existing": {
                    "path": existing.get("path", ""),
                    "original_path": existing.get("original_path", ""),
                    "imported_at": existing.get("imported_at", ""),
                    "content_hash": existing.get("content_hash", ""),
                    "description": existing.get("description", ""),
                },
                "requires_user_confirmation": True,
                "user_options": [
                    "overwrite: only after the user agrees, re-run with overwrite=true to "
                    "replace the existing document (the old raw file moves to .trash)",
                    "rename: pass a different 'name' to keep both documents",
                    "cancel: drop this import and keep the existing source untouched",
                ],
                "message": (
                    f"Source name '{name}' is already registered to a different document "
                    f"({existing.get('path') or existing.get('original_path')}, imported "
                    f"{existing.get('imported_at', 'unknown')}). The new file was NOT stored. "
                    "ASK THE USER first — do not silently skip, rename or overwrite. After the "
                    "user confirms a replacement, re-run ingest_source with overwrite=true "
                    "(the existing raw file will be moved to .trash); otherwise pass a "
                    "different 'name' to keep both documents."
                ),
            },
            indent=2,
            ensure_ascii=False,
        )

    # 3) Document-evolution guards (after the byte-level duplicate and the
    #    name-level conflict checks above). Two signals, both *warnings only*:
    #    nothing is stored until the caller re-runs with allow_sibling=true —
    #    the explicit "user read the warning, import anyway" token.
    from codewiki.src import doc_similarity

    allow_sibling = bool(arguments.get("allow_sibling", False))
    # ADR-0018: binary sources get an in-memory markitdown conversion BEFORE the
    # version gates, so fingerprinting and remove_refs cleanup cover pdf/docx.
    # The converted text stays in memory here; the sidecar is written to disk
    # only after all gates pass (next to the stored raw file) — a blocked
    # import must not leave an orphan sidecar behind.
    convert_result: Dict[str, Any] = {"derived_text": None, "convert_error": None}
    converted_text: Optional[str] = None
    affected_pages: List[Dict[str, Any]] = []
    if src.suffix.lower() in _CONVERTIBLE_SUFFIXES:
        convert_result, converted_text = _convert_to_markdown(src, name)
        # P0 scan gate: a probable scanned PDF must not be silently imported
        # with a near-empty sidecar. Store nothing; surface the evidence and
        # let the user decide (allow_scan=true is the consent token).
        if convert_result.get("scan_suspected") and not arguments.get("allow_scan", False):
            return json.dumps(
                {
                    "status": "scan_suspected",
                    "name": name,
                    "pages": convert_result.get("pages"),
                    "chars_per_page": convert_result.get("chars_per_page"),
                    "requires_user_confirmation": True,
                    "user_options": [
                        "cancel (recommended): drop this import — the PDF has no "
                        "usable text layer; OCR it first and re-import the result",
                        "proceed_import: only after the user explicitly agrees to "
                        "import anyway — re-run with allow_scan=true; the sidecar "
                        "will be marked convert_status=partial / lost_content=[text_layer]",
                    ],
                    "message": (
                        f"This PDF looks like a scan: {convert_result.get('pages')} pages "
                        f"yielded only {len(converted_text or '')} characters "
                        f"({convert_result.get('chars_per_page')} chars/page, threshold "
                        f"{_MIN_PDF_CHARS_PER_PAGE}). The text layer is missing — the "
                        "converted sidecar cannot support knowledge extraction. Nothing "
                        "was stored. ASK THE USER whether to cancel (recommended) or "
                        "import anyway with allow_scan=true."
                    ),
                },
                indent=2,
                ensure_ascii=False,
            )
    source_text = _plain_text(src)
    if source_text is None and converted_text is not None:
        source_text = converted_text
    fingerprint: Optional[Dict[str, Any]] = None
    if source_text is not None:
        fingerprint = doc_similarity.compute_fingerprint(_body_without_frontmatter(source_text))
        if not allow_sibling:
            # 3a) Declared supersede: the document frontmatter says it replaces
            #     an already-registered source — the author's explicit intent.
            declared = _declared_supersedes(source_text)
            if declared and declared in registry.get("sources", {}):
                declared_info = registry["sources"][declared]
                if isinstance(declared_info, dict) and declared_info.get("status") != "retracted":
                    return json.dumps(
                        {
                            "status": "supersede_declared",
                            "name": name,
                            "supersedes": declared,
                            "existing": {
                                "path": declared_info.get("path", ""),
                                "original_path": declared_info.get("original_path", ""),
                                "imported_at": declared_info.get("imported_at", ""),
                                "description": declared_info.get("description", ""),
                            },
                            "requires_user_confirmation": True,
                            "user_options": [
                                f"supersede (recommended): after the user agrees, "
                                f"retract_source(name='{declared}', mode='remove_refs') to retire the "
                                "superseded document, then re-import under the intended stable name",
                                "keep_both: only if the user disagrees with the declaration, re-run "
                                "with allow_sibling=true",
                                "cancel: drop this import",
                            ],
                            "message": (
                                f"The document declares `supersedes: {declared}` in its frontmatter, "
                                f"but '{declared}' is already registered "
                                f"({declared_info.get('path') or declared_info.get('original_path')}, "
                                f"imported {declared_info.get('imported_at', 'unknown')}). Nothing was "
                                "stored. ASK THE USER whether to supersede the old source or keep "
                                "both as separate documents."
                            ),
                        },
                        indent=2,
                        ensure_ascii=False,
                    )
            # 3b) Version-sibling gate: the body fingerprint looks like an
            #     edited edition of an already-registered document under a
            #     different name (e.g. 设计文档-v1 -> 设计文档-v2).
            #     skip_name = the identifier being replaced by an overwrite.
            sibling_name, score, shared, backfilled = _best_sibling(
                output_dir, registry, fingerprint, skip_name=name if overwrite else None
            )
            if sibling_name and score >= doc_similarity.SIMILAR_LOW:
                if backfilled:
                    # Persist backfilled fingerprints even though we return early.
                    _save_registry(output_dir, registry)
                sib_info = registry["sources"][sibling_name]
                return json.dumps(
                    {
                        "status": "version_sibling",
                        "name": name,
                        "existing_name": sibling_name,
                        "similarity_score": score,
                        "confidence": doc_similarity.classify(score),
                        "shared_headings": shared,
                        "existing": {
                            "path": sib_info.get("path", ""),
                            "original_path": sib_info.get("original_path", ""),
                            "imported_at": sib_info.get("imported_at", ""),
                            "description": sib_info.get("description", ""),
                        },
                        "requires_user_confirmation": True,
                        "user_options": [
                            f"supersede (recommended): after the user agrees, "
                            f"retract_source(name='{sibling_name}', mode='remove_refs') to retire the "
                            "old edition, then re-import under a stable name without a version number",
                            "keep_both: only if the user confirms this is a genuinely separate "
                            "document, re-run with allow_sibling=true",
                            "cancel: drop this import",
                        ],
                        "message": (
                            f"Content resembles the already-registered source '{sibling_name}' "
                            f"(similarity {score:.2f}, {len(shared)} shared headings"
                            + (f": {', '.join(shared[:4])}" if shared else "")
                            + f"). This may be a revised edition imported under a new name "
                            f"({sib_info.get('path') or sib_info.get('original_path')}, imported "
                            f"{sib_info.get('imported_at', 'unknown')}). Nothing was stored. "
                            "ASK THE USER whether to supersede the old edition or keep both."
                        ),
                    },
                    indent=2,
                    ensure_ascii=False,
                )

    # Ensure raw/sources/ directory exists
    from codewiki.src.config import RAW_SOURCES_DIR

    raw_sources = output_dir / RAW_SOURCES_DIR
    raw_sources.mkdir(parents=True, exist_ok=True)
    # Ensure .meta/ exists for registry and search index
    (output_dir / ".meta").mkdir(parents=True, exist_ok=True)

    # Copy the source file
    dest_name = f"{name}{src.suffix}" if src.suffix else name
    dest_path = raw_sources / dest_name

    # Resolve file-level collisions:
    #  - overwrite=true on a name conflict: retire the previously registered raw
    #    file (move to .trash) so the new document takes the canonical name.
    #  - otherwise: an unregistered file already on disk is preserved and the
    #    new file is stored under a hash-suffixed name.
    if name_conflict and overwrite:
        # P3 citation lookback: pages citing the replaced edition were written
        # against the OLD content — surface them before the old file retires.
        affected_pages = _find_citing_pages(output_dir, name)
        _retire_registered_file(output_dir, registry, name)
    elif dest_path.exists():
        hash_suffix = src.stat().st_mtime_ns % 0xFFFFFF
        dest_name = f"{name}_{hash_suffix:06x}{src.suffix}"
        dest_path = raw_sources / dest_name

    try:
        shutil.copy2(str(src), str(dest_path))
    except OSError as e:
        return json.dumps({"error": f"Failed to copy source file: {e}"})

    # ADR-0018: persist the converted sidecar next to the raw file — all
    # version gates have passed by now, so the import is committed. The
    # sidecar name follows the final dest_name (hash-suffixed collisions
    # included) so it stays paired with its raw file.
    if converted_text is not None:
        final_sidecar = dest_path.with_name(dest_path.stem + _CONVERTED_SUFFIX)
        # P1 conversion transparency: the sidecar carries an OKF frontmatter
        # block stating how the text was produced and what was lost, so
        # downstream consumers can tell "the source says so" from "the
        # conversion dropped it". Fields fold into metadata: per OKF v0.2
        # namespace discipline (backlog item 2, option A).
        scan_allowed = bool(arguments.get("allow_scan", False))
        convert_status = (
            "partial" if scan_allowed and convert_result.get("scan_suspected") else "ok"
        )
        lost_content: List[str] = []
        if convert_status == "partial":
            lost_content = ["text_layer"]
        else:
            # All markitdown conversions are text-layer only: media and
            # layout never survive the projection.
            lost_content = ["images", "layout"]
        try:
            from codewiki.src.frontmatter import inject_okf_frontmatter

            sidecar_body = inject_okf_frontmatter(
                converted_text,
                type_="Source",
                title=f"{name} (converted)",
                output_dir=output_dir,
                status="stable",
                description=f"markitdown conversion of {dest_name}",
                metadata_extra={
                    "source_file": dest_name,
                    "convert_tool": "markitdown",
                    "convert_status": convert_status,
                    "lost_content": lost_content,
                    "convert_note": (
                        "text layer only; images and layout were not transcribed"
                        if src.suffix.lower() == ".pdf"
                        else "converted via markitdown; media and layout were not transcribed"
                    ),
                },
            )
            final_sidecar.write_text(sidecar_body, encoding="utf-8")
            convert_result["derived_text"] = f"raw/sources/{final_sidecar.name}"
        except OSError as e:
            logger.warning("Failed to write sidecar %s: %s", final_sidecar, e)
            convert_result["convert_error"] = "converter_exception"

    # OKF v0.2 §11: raw/sources/*.md are part of the bundle — ensure frontmatter
    _ensure_source_frontmatter(dest_path, name, description, output_dir)

    # Register in source_registry.json
    registry = _load_registry(output_dir)
    now = datetime.now().isoformat()
    registry["sources"][name] = {
        "path": str(dest_path.relative_to(output_dir)),
        "original_path": str(src),
        "source_type": source_type,
        "description": description,
        "version": version,
        "imported_at": now,
        "related_pages": related_pages,
        "status": "active",
        "content_hash": f"sha256:{content_hash}" if content_hash else "",
        "similarity": fingerprint,  # body sketch + headings; None when no text
        "derived_text": convert_result.get("derived_text"),
        "convert_error": convert_result.get("convert_error"),
    }
    _save_registry(output_dir, registry)

    # Write source_ref back to related pages' frontmatter so that
    # retract_source(mode=remove_refs) can find and clean them later.
    if related_pages:
        _inject_source_refs(output_dir, related_pages, name)

    # LLM Wiki: update log
    try:
        from codewiki.mcp.tools.wiki_index import append_log

        append_log(str(output_dir), "ingest_source", f"导入外部文档: {name} ({source_type})")
    except Exception:
        pass

    # Update search index for the new source
    try:
        from codewiki.mcp.tools.wiki_search import build_full_index

        build_full_index(output_dir, session=session)
    except Exception as e:
        logger.warning("Search index rebuild failed (non-fatal): %s", e)

    return json.dumps(
        {
            "status": "ingested",
            "name": name,
            "source_type": source_type,
            "stored_at": str(dest_path.relative_to(output_dir)),
            "description": description,
            "version": version,
            "derived_text": convert_result.get("derived_text"),
            "convert_error": convert_result.get("convert_error"),
            "convert_hint": convert_result.get("convert_hint"),
            "affected_pages": affected_pages,
            "affected_pages_note": (
                "Pages listed above cite the PREVIOUS edition of this source "
                "(replaced via overwrite). Their content may be stale — review "
                "and re-extract as needed."
                if affected_pages
                else ""
            ),
        },
        indent=2,
        ensure_ascii=False,
    )


def handle_retract_source(
    arguments: Dict[str, Any],
    store: SessionStore,
) -> str:
    """Remove a previously imported source document.

    Two modes:
      - flag_stale: Mark the source as retracted but keep the file (default).
        Pages referencing it will show stale_sources lint warnings.
      - remove_refs: Delete the file and attempt to clean source_refs from
        pages that reference this source.
    """
    session_id = arguments.get("session_id")
    session = store.get(session_id) if session_id else None
    if session is None and session_id:
        return json.dumps({"error": f"Session {session_id} not found or expired."})

    try:
        output_dir = _resolve_output_dir(session, arguments)
    except ValueError as e:
        return json.dumps({"error": str(e)})

    name = arguments.get("name")
    if not name:
        return json.dumps({"error": "name is required (the source identifier)."})

    mode = arguments.get("mode", "flag_stale")
    if mode not in ("flag_stale", "remove_refs"):
        return json.dumps({"error": f"Invalid mode '{mode}'. Use 'flag_stale' or 'remove_refs'."})

    dry_run = bool(arguments.get("dry_run", False))

    registry = _load_registry(output_dir)
    if name not in registry["sources"]:
        return json.dumps({"error": f"Source '{name}' not found in registry."})

    source_info = registry["sources"][name]
    source_rel_path = source_info.get("path", "")
    cleaned_refs = 0
    affected_pages: List[Dict[str, Any]] = []

    # dry_run: report what would happen without mutating anything
    if dry_run:
        would_clean = _count_source_refs(output_dir, name) if mode == "remove_refs" else 0
        return json.dumps(
            {
                "status": "dry_run",
                "name": name,
                "mode": mode,
                "would_move_to_trash": (mode == "remove_refs" and bool(source_rel_path)),
                "source_file": source_rel_path,
                "would_clean_refs": would_clean,
            },
            indent=2,
            ensure_ascii=False,
        )

    if mode == "remove_refs":
        # P3 citation lookback: snapshot which pages cite this source BEFORE
        # the cleanup strips the markers — the host needs the affected surface
        # to review pages that were written against the retired version.
        affected_pages = _find_citing_pages(output_dir, name)
        # Move the source file to .trash/ instead of permanent deletion
        source_abs = output_dir / source_rel_path
        if source_abs.exists():
            try:
                trash_dir = output_dir / ".trash"
                trash_dir.mkdir(parents=True, exist_ok=True)
                dest = trash_dir / source_abs.name
                if dest.exists():
                    dest = (
                        trash_dir
                        / f"{source_abs.stem}_{int(datetime.now().timestamp())}{source_abs.suffix}"
                    )
                shutil.move(str(source_abs), str(dest))
            except OSError as e:
                logger.warning("Failed to move source file to trash: %s", e)

        # ADR-0018: retire the converted sidecar together with the raw file.
        sidecar_rel = source_info.get("derived_text", "")
        if sidecar_rel:
            sidecar_abs = output_dir / sidecar_rel
            if sidecar_abs.exists():
                try:
                    trash_dir = output_dir / ".trash"
                    trash_dir.mkdir(parents=True, exist_ok=True)
                    dest = trash_dir / sidecar_abs.name
                    if dest.exists():
                        dest = (
                            trash_dir
                            / f"{sidecar_abs.stem}_{int(datetime.now().timestamp())}{sidecar_abs.suffix}"
                        )
                    shutil.move(str(sidecar_abs), str(dest))
                except OSError as e:
                    logger.warning("Failed to move sidecar to trash: %s", e)

        # Clean source_refs from wiki pages
        cleaned_refs = _clean_source_refs(output_dir, name)
    else:
        # flag_stale: just mark as retracted, keep the file
        pass

    # Update registry
    source_info["status"] = "retracted"
    source_info["retracted_at"] = datetime.now().isoformat()
    source_info["retract_mode"] = mode
    _save_registry(output_dir, registry)

    # LLM Wiki: update log
    try:
        from codewiki.mcp.tools.wiki_index import append_log

        append_log(str(output_dir), "retract_source", f"撤回外部文档: {name} (mode={mode})")
    except Exception:
        pass

    # Rebuild search index
    try:
        from codewiki.mcp.tools.wiki_search import build_full_index

        build_full_index(output_dir, session=session)
    except Exception:
        pass

    return json.dumps(
        {
            "status": "retracted",
            "name": name,
            "mode": mode,
            "cleaned_refs": cleaned_refs,
            "affected_pages": affected_pages,
            "affected_pages_note": (
                "Pages listed above were written against the retired version of this "
                "source. Review them and update or re-extract as needed — the tool "
                "does not rewrite page content."
                if affected_pages
                else ""
            ),
        },
        indent=2,
        ensure_ascii=False,
    )


def _body_ref_patterns(source_name: str):
    """Regexes for in-body references that retract must clean."""
    import re

    return (
        # Legacy annotation: [^src:name] / [^src:name:range]
        re.compile(rf"\[\^src:{re.escape(source_name)}(?::[^\]]*)?\]"),
        # OKF v0.2 per-claim attribution marker: [^name]
        re.compile(rf"\[\^{re.escape(source_name)}\]"),
    )


def _frontmatter_mentions(content: str, source_name: str) -> bool:
    """Whether the frontmatter references *source_name* in any OKF/legacy form.

    Checks ``source_ref`` (flat field), ``source_refs`` (list) and the OKF
    v0.2 ``sources`` entries (id match).  Parsing goes through YAML so any
    quoting style produced by frontmatter re-dumps is handled uniformly.
    """
    if not content.startswith("---"):
        return False
    end = content.find("---", 3)
    if end < 0:
        return False
    fm = content[3:end]
    try:
        import yaml

        data = yaml.safe_load(fm)
    except Exception:
        data = None
    if isinstance(data, dict):
        if str(data.get("source_ref", "")) == source_name:
            return True
        refs = data.get("source_refs")
        if isinstance(refs, list) and any(str(x) == source_name for x in refs):
            return True
        sources = data.get("sources")
        if isinstance(sources, dict):
            sources = [sources]
        if isinstance(sources, list) and any(
            isinstance(s, dict) and s.get("id") == source_name for s in sources
        ):
            return True
        return False
    # YAML parse failed → permissive textual fallback
    import re

    return bool(
        re.search(rf"^source_ref:\s*[\"']?{re.escape(source_name)}[\"']?\s*$", fm, re.MULTILINE)
    )


def _count_source_refs(output_dir: Path, source_name: str) -> int:
    """Count how many wiki/notes files reference *source_name* (no mutation).

    Shares its detection semantics with :func:`_clean_source_refs` so the
    ``dry_run`` preview always matches what the real run cleans.
    """
    return len(_find_citing_pages(output_dir, source_name))


def _find_citing_pages(output_dir: Path, source_name: str) -> List[Dict[str, Any]]:
    """List wiki/notes pages that reference *source_name* (no mutation).

    P3 citation lookback: called before retract cleanup strips the markers,
    so the host gets the affected surface (page, citation count, sample) to
    review pages written against the retired version. Detection semantics
    are shared with :func:`_clean_source_refs` (body markers + frontmatter).
    """
    patterns = _body_ref_patterns(source_name)
    pages: List[Dict[str, Any]] = []
    for search_dir_name in ("wiki", "notes"):
        search_dir = output_dir / search_dir_name
        if not search_dir.is_dir():
            continue
        for md_file in search_dir.rglob("*.md"):
            try:
                content = md_file.read_text(encoding="utf-8")
            except OSError:
                continue
            hits = sum(len(p.findall(content)) for p in patterns)
            frontmatter_hit = _frontmatter_mentions(content, source_name)
            if hits or frontmatter_hit:
                sample_match = next((m for p in patterns for m in [p.search(content)] if m), None)
                sample = (
                    content[
                        sample_match.start() : min(sample_match.end() + 60, len(content))
                    ].splitlines()[0]
                    if sample_match
                    else ""
                )
                pages.append(
                    {
                        "page": str(md_file.relative_to(output_dir)).replace("\\", "/"),
                        "citations": hits if hits else 1,
                        "frontmatter_ref": frontmatter_hit,
                        "sample": sample[:120],
                    }
                )
    return pages


def _strip_okf_sources_entry(md_file: Path, source_name: str) -> bool:
    """Remove the ``sources`` entry with id == source_name from frontmatter.

    Returns True when the file was modified.
    """
    from codewiki.src.store import locked_rmw

    def _strip(content: str):
        if not content.startswith("---") or "\nsources:" not in content[:2000]:
            return None
        end = content.find("---", 3)
        if end < 0:
            return None
        try:
            import yaml

            data = yaml.safe_load(content[3:end])
            if not isinstance(data, dict):
                return None
            sources = data.get("sources")
            if isinstance(sources, dict):
                sources = [sources]
            if not isinstance(sources, list):
                return None
            kept = [s for s in sources if not (isinstance(s, dict) and s.get("id") == source_name)]
            if len(kept) == len(sources):
                return None
            if kept:
                data["sources"] = kept
            else:
                data.pop("sources", None)
            new_fm = yaml.safe_dump(
                data, allow_unicode=True, sort_keys=False, default_flow_style=False
            )
            return f"---\n{new_fm}---{content[end + 3 :]}"
        except Exception:
            return None

    try:
        return locked_rmw(md_file, _strip) is not None
    except OSError:
        return False


def _strip_source_ref_fields(md_file: Path, source_name: str) -> bool:
    """Remove ``source_ref`` / ``source_refs`` entries naming *source_name*.

    Goes through a YAML round-trip so quoting differences introduced by
    frontmatter re-dumps (``source_ref: name`` vs ``source_ref: "name"``)
    are all handled uniformly.  Returns True when the file was modified.
    """
    from codewiki.src.store import locked_rmw

    def _strip(content: str):
        if not content.startswith("---"):
            return None
        end = content.find("---", 3)
        if end < 0:
            return None
        try:
            import yaml

            data = yaml.safe_load(content[3:end])
            if not isinstance(data, dict):
                return None
            changed = False
            if str(data.get("source_ref", "")) == source_name:
                data.pop("source_ref", None)
                changed = True
            refs = data.get("source_refs")
            if isinstance(refs, list):
                kept = [x for x in refs if str(x) != source_name]
                if len(kept) != len(refs):
                    changed = True
                    if kept:
                        data["source_refs"] = kept
                    else:
                        data.pop("source_refs", None)
            if not changed:
                return None
            new_fm = yaml.safe_dump(
                data, allow_unicode=True, sort_keys=False, default_flow_style=False
            )
            return f"---\n{new_fm}---{content[end + 3 :]}"
        except Exception:
            return None

    try:
        return locked_rmw(md_file, _strip) is not None
    except OSError:
        return False


def _clean_source_refs(output_dir: Path, source_name: str) -> int:
    """Remove all references to *source_name* from wiki pages and notes.

    Cleans the legacy ``[^src:name:range]`` annotations, the OKF v0.2
    attribution forms (``[^name]`` footnote markers/definitions and
    ``sources`` frontmatter entries keyed by id) and the flat
    ``source_ref`` / ``source_refs`` frontmatter fields.

    Returns the number of files modified.
    """
    import re

    legacy_pat, okf_marker = _body_ref_patterns(source_name)
    okf_def = re.compile(rf"^\[\^{re.escape(source_name)}\]:.*$\n?", re.MULTILINE)
    cleaned = 0

    # Scan wiki/ subdirectories and notes/
    for search_dir_name in ("wiki", "notes"):
        search_dir = output_dir / search_dir_name
        if not search_dir.is_dir():
            continue
        for md_file in search_dir.rglob("*.md"):

            def _clean_body(content: str):
                new_content = okf_def.sub("", okf_marker.sub("", legacy_pat.sub("", content)))
                return new_content if new_content != content else None

            # Phase 2 §5.3: body cleanup read+write under the sidecar lock
            body_changed = _rmw_page(md_file, _clean_body)
            stripped_fields = _strip_source_ref_fields(md_file, source_name)
            stripped_sources = _strip_okf_sources_entry(md_file, source_name)
            if body_changed or stripped_fields or stripped_sources:
                cleaned += 1

    return cleaned
