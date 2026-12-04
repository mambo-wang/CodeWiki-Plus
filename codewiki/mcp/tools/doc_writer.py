"""MCP tools: write_doc_file + edit_doc_file.

These tools create and edit markdown documentation files in the output
directory, with automatic Mermaid diagram validation after every write.
"""

from __future__ import annotations

import json
import logging
import os
import re
from datetime import UTC
from pathlib import Path
from typing import Any

from codewiki.mcp.session import SessionState, SessionStore
from codewiki.mcp.tools.file_param import read_param
from codewiki.mcp.tools.page_router import (
    compute_depth,
    compute_link_path,
    load_schema,
    resolve_doc_path,
)
from codewiki.src.frontmatter import is_okf_standard_key

logger = logging.getLogger(__name__)

# Max edit history entries per file (prevent unbounded memory growth)
_MAX_HISTORY_PER_FILE = 20

# Pattern for inline source-reference annotations: [^src:<name>:<start>-<end>].
# A single line number (e.g. [^src:name:59]) is also accepted as a one-line range.
_SOURCE_REF_PATTERN = re.compile(r"\[\^src:([^:\]]+):(\d+(?:-\d+)?)\]")

# Pattern for simple wikilinks: [[target]] or [[target|display]]
_WIKILINK_RE = re.compile(r"\[\[([^\]|]+?)(?:\|([^\]]+?))?\]\]")


def _convert_wikilinks_to_md(content: str, output_dir: Path, current_file: Path) -> str:
    """Convert [[wikilink]] and [[wikilink|display]] to standard markdown links.

    Scans the wiki directory for all .md pages, builds a title→path map,
    then replaces each [[target]] with [target](relative-path.md).
    Unresolved wikilinks are left unchanged so the agent can fix them.
    """
    from codewiki.src.config import WIKI_DIR, WIKI_SYSTEM_FILES

    od = output_dir.resolve()
    wiki_dir = od / WIKI_DIR
    current_resolved = current_file.resolve()

    # Build title → relative-path mapping from existing wiki pages
    title_to_rel: dict[str, str] = {}
    if wiki_dir.is_dir():
        for md in wiki_dir.rglob("*.md"):
            if not md.is_file() or md.name in WIKI_SYSTEM_FILES:
                continue
            rel = md.relative_to(od).as_posix()
            # Index by filename stem
            title_to_rel[md.stem.lower()] = rel
            # Also index by title from frontmatter if available
            try:
                text = md.read_text(encoding="utf-8", errors="replace")
                for line in text.splitlines():
                    line = line.strip()
                    if line.startswith("title:"):
                        title = line.split(":", 1)[1].strip().strip("\"'")
                        if title:
                            title_to_rel[title.lower()] = rel
                            title_to_rel[title.lower().replace(" ", "-")] = rel
                        break
            except OSError:
                pass

    def _replace_wikilink(m: re.Match) -> str:
        target = m.group(1).strip()
        display = m.group(2) if m.group(2) else target
        key = target.lower().replace(".md", "")
        rel_path = title_to_rel.get(key)
        if rel_path is None:
            # Try slugified match
            slug = re.sub(r"[\s_]+", "-", key).strip("-")
            rel_path = title_to_rel.get(slug)
        if rel_path is None:
            return m.group(0)  # Leave unresolved wikilinks as-is
        # Compute relative path from current file's directory to target
        target_abs = od / rel_path
        try:
            from_current = os.path.relpath(str(target_abs), str(current_resolved.parent)).replace(
                "\\", "/"
            )
        except ValueError:
            from_current = rel_path
        return f"[{display}]({from_current})"

    return _WIKILINK_RE.sub(_replace_wikilink, content)


def _extract_source_refs(content: str) -> tuple[list[str], list[str]]:
    """Extract source-file references from document body.

    Scans for ``[^src:<name>:<start>-<end>]`` annotations and returns a
    ``(source_refs, chunk_refs)`` tuple where *source_refs* is the sorted
    unique set of source names and *chunk_refs* is the list of
    ``<name>:<range>`` strings (in order of appearance).
    """
    source_refs: set[str] = set()
    chunk_refs: list[str] = []
    for match in _SOURCE_REF_PATTERN.finditer(content):
        source_name, line_range = match.groups()
        source_refs.add(source_name)
        chunk_refs.append(f"{source_name}:{line_range}")
    return sorted(source_refs), chunk_refs


def _resync_source_refs(content: str) -> str:
    """Re-parse ``[^src:...]`` refs from body and sync frontmatter fields.

    Rewrites (or inserts) the ``source_refs`` and ``chunk_refs`` rows inside
    an existing YAML frontmatter block so they always reflect the current
    body.  The rows are folded under ``metadata:`` (OKF v0.2 producer-private
    convention), so an edit can never resurrect top-level private keys.
    Returns *content* unchanged when there is no frontmatter block.
    """
    if not content.startswith("---"):
        return content
    # Locate the closing delimiter of the frontmatter block
    lines = content.split("\n")
    close_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            close_idx = i
            break
    if close_idx is None:
        return content

    body = "\n".join(lines[close_idx + 1 :])
    source_refs, chunk_refs = _extract_source_refs(body)

    # Drop any existing source_refs/chunk_refs rows, whether they sit at the
    # top level (legacy files) or folded under metadata: (OKF v0.2).  They are
    # always re-emitted folded so an edit cannot resurrect top-level private
    # keys during a later regeneration.
    fm_lines = [
        ln
        for ln in lines[1:close_idx]
        if not ln.lstrip().startswith("source_refs:") and not ln.lstrip().startswith("chunk_refs:")
    ]
    ref_rows: list[str] = []
    if source_refs:
        ref_rows.append(f"  source_refs: {json.dumps(source_refs, ensure_ascii=False)}")
    if chunk_refs:
        ref_rows.append(f"  chunk_refs: {json.dumps(chunk_refs, ensure_ascii=False)}")
    if ref_rows:
        meta_idx = None
        for _i, _ln in enumerate(fm_lines):
            if _ln.rstrip() == "metadata:":
                meta_idx = _i
                break
        if meta_idx is not None:
            insert = meta_idx + 1
            while insert < len(fm_lines) and fm_lines[insert].startswith(("  ", "\t")):
                insert += 1
            fm_lines = fm_lines[:insert] + ref_rows + fm_lines[insert:]
        else:
            fm_lines.append("metadata:")
            fm_lines.extend(ref_rows)

    rebuilt = ["---"] + fm_lines + ["---"] + lines[close_idx + 1 :]
    return "\n".join(rebuilt)


def _split_frontmatter(content: str) -> tuple:
    """Split *content* into ``(frontmatter_block, body)``.

    The frontmatter block keeps its ``---`` delimiters.  Documents without a
    leading frontmatter return ``("", content)``.  Used by edit operations so
    that a sentence echoed inside ``description:`` does not block editing the
    same sentence in the body.
    """
    if content.startswith("---"):
        lines = content.split("\n")
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                return "\n".join(lines[: i + 1]), "\n".join(lines[i + 1 :])
    return "", content


def _find_doc_by_basename(
    output_dir: str, filename: str, *, search_root: Path | None = None
) -> Path | None:
    """Locate one existing wiki document, refusing symlink escapes.

    ``search_root`` confines centralized module fallback to the writing repo's
    partition. Explicit paths do not use this fallback: a missing query path
    must not silently redirect to a same-stem module (or vice versa).
    """
    base = filename.rsplit("/", 1)[-1]
    if not base.endswith(".md"):
        base += ".md"
    wiki_dir = Path(output_dir) / "wiki"
    root = search_root if search_root is not None else wiki_dir
    if not root.is_dir():
        return None
    for md_file in sorted(root.rglob("*.md")):
        if md_file.name != base or not md_file.is_file():
            continue
        if not _is_within(md_file, wiki_dir):
            raise ValueError("document symlink escapes output directory")
        return md_file
    return None


def _is_within(path: Path, base: Path) -> bool:
    """Return True if *path* resolves to somewhere inside *base*."""
    try:
        path.resolve().relative_to(base.resolve())
        return True
    except ValueError:
        return False


def _safe_doc_path(
    output_dir: str,
    filename: str,
    page_type: str = "module",
) -> Path | None:
    """Resolve *filename* within *output_dir* using the page type routing table.

    Routes the file to the correct wiki subdirectory based on *page_type*
    (e.g. ``wiki/entities/`` for ``page_type="entity"``).  Guards against
    directory traversal.  Returns ``None`` if the path escapes output_dir.
    """
    schema = load_schema(output_dir)
    try:
        return resolve_doc_path(filename, page_type, output_dir, schema)
    except ValueError:
        return None


def _document_quality_warnings(
    output_dir: str | Path,
    doc_path: Path,
    page_type: str,
    source_char_count: int | None = None,
) -> list[dict[str, Any]]:
    """检查最终落盘内容，返回深度与页内退化告警而不阻塞或回滚写入。"""
    from codewiki.src.doc_depth import documentation_depth_settings, inspect_document
    from codewiki.src.page_degeneration import inspect_page_degeneration, page_degeneration_settings

    try:
        content = doc_path.read_text(encoding="utf-8")
        schema = load_schema(output_dir)
        warnings: list[dict[str, Any]] = []
        depth_enabled, severity = documentation_depth_settings(schema)
        if depth_enabled:
            warnings.extend(inspect_document(content, schema, page_type=page_type))
            for warning in warnings:
                warning["severity"] = severity
        try:
            deg_enabled, deg_severity, _ = page_degeneration_settings(schema)
            if deg_enabled:
                for warning in inspect_page_degeneration(
                    content, schema, source_char_count=source_char_count
                ):
                    warning["check"] = "page_degeneration"
                    warning["severity"] = deg_severity
                    warnings.append(warning)
        except Exception:
            logger.debug("页内退化自检跳过 %s", doc_path, exc_info=True)
        return warnings
    except (OSError, UnicodeError):
        logger.debug("深度自检跳过无法读取的页面 %s", doc_path, exc_info=True)
        return []


def _title_from_filename(name: str) -> str:
    """Derive a human-readable title from a filename stem.

    If the name is already CamelCase (starts with uppercase and has internal
    uppercase letters), keep it as-is to preserve names like TestEntityPage.
    Only apply title-casing to snake_case or kebab-case names.
    """
    # Strip extension if present
    name = name.replace(".md", "")
    # Detect CamelCase: starts with uppercase and has at least one internal uppercase
    if name[0:1].isupper() and any(c.isupper() for c in name[1:]):
        return name
    # For snake_case or kebab-case, convert to title case
    return name.replace("_", " ").replace("-", " ").title()


# ---------------------------------------------------------------------
# OKF v0.2 helpers
# ---------------------------------------------------------------------

# page_type → OKF `type` value (shared by build and patch paths)
_OKF_TYPE_MAP = {
    "module": "Module",
    "entity": "Entity",
    "concept": "Concept",
    "source": "Source",
    "comparison": "Comparison",
    "query": "Query",
}


def _okf_stale_date(schema: dict | None, ref_date=None) -> str:
    """Return ``today + default_stale_days`` as ``YYYY-MM-DD`` (OKF §5.5).

    Reads ``conventions.default_stale_days`` from *schema* (default 90,
    aligned with the lint stale_notes policy).
    """
    from datetime import datetime, timedelta

    days = 90
    try:
        days = int((schema or {}).get("conventions", {}).get("default_stale_days", 90))
    except (TypeError, ValueError):
        pass
    base = ref_date or datetime.now(UTC)
    return (base + timedelta(days=days)).strftime("%Y-%m-%d")


def _okf_generated_line() -> str:
    """Build the OKF v0.2 §5.2 ``generated: {by, at}`` frontmatter line."""
    from datetime import datetime

    now_iso = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        from codewiki.src.config import actor_id

        actor = actor_id()
    except Exception:
        actor = "codewiki"
    return f"generated: {{ by: {actor}, at: {now_iso} }}"


def _okf_patch_defaults(
    filename: str,
    page_type: str = "module",
    user_title: str | None = None,
    user_description: str | None = None,
    schema: dict | None = None,
) -> list:
    """Ordered ``(key, formatted_line)`` defaults used to patch existing frontmatter.

    Only genuinely missing keys are applied (see _patch_existing_frontmatter).
    """
    import json as _json

    doc_type = _OKF_TYPE_MAP.get(page_type, page_type.capitalize())
    lines = [("type", f"type: {doc_type}")]
    title = user_title or _title_from_filename(filename)
    lines.append(("title", f"title: {_json.dumps(title, ensure_ascii=False)}"))
    # Default alias keeps the doc discoverable by its slug (mirrors the
    # _build_okf_frontmatter path).  Applied only when `aliases` is missing
    # from existing frontmatter, so hand-written aliases are never clobbered.
    lines.append(
        ("aliases", f"aliases: [{_json.dumps(filename.replace('.md', ''), ensure_ascii=False)}]")
    )
    if user_description:
        lines.append(
            ("description", f"description: {_json.dumps(user_description, ensure_ascii=False)}")
        )
    lines.append(("generated", _okf_generated_line()))
    # OKF v0.2 lifecycle: code-generated wiki pages are stable knowledge by
    # default (applied only when the key is missing from existing frontmatter).
    lines.append(("status", "status: stable"))
    lines.append(("stale_after", f"stale_after: {_okf_stale_date(schema)}"))
    return lines


def _patch_existing_frontmatter(
    content: str,
    filename: str,
    page_type: str = "module",
    user_title: str | None = None,
    user_description: str | None = None,
    schema: dict | None = None,
) -> str:
    """Patch an existing YAML frontmatter block with missing OKF keys.

    OKF v0.2 §11 requires every concept document to carry parseable
    frontmatter with a non-empty ``type``.  Agent-provided frontmatter
    often omits it, so we add missing keys instead of skipping the file.

    Additive only: existing keys are never overridden or reordered, and
    unparseable frontmatter is returned untouched.
    """
    if not content.startswith("---"):
        return content
    lines = content.split("\n")
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return content  # malformed frontmatter; leave untouched

    fm_text = "\n".join(lines[1:end])
    try:
        import yaml

        data = yaml.safe_load(fm_text)
        if not isinstance(data, dict):
            return content
    except Exception:
        return content  # unparseable; leave untouched

    additions = [
        line
        for key, line in _okf_patch_defaults(
            filename,
            page_type,
            user_title,
            user_description,
            schema,
        )
        if key not in data
    ]
    if not additions:
        return content

    head = "\n".join(lines[:end]).rstrip("\n")
    tail = "\n".join(lines[end:])  # starts with the closing '---'
    return head + "\n" + "\n".join(additions) + "\n" + tail


def _okf_sources_block(output_dir, source_refs: list) -> list:
    """Build OKF v0.2 ``sources:`` frontmatter lines (SPEC §5.1).

    Maps *source_refs* that exist in source_registry.json to
    ``{id, resource, title, last_modified}`` entries.  Returns [] when
    nothing matches (the field is optional in OKF).
    """
    if not source_refs:
        return []
    try:
        from codewiki.mcp.tools.source_ingest import _load_registry, _okf_source_entry

        registry = _load_registry(Path(output_dir)).get("sources", {})
    except Exception:
        return []
    entries = []
    for name in source_refs:
        info = registry.get(name)
        if isinstance(info, dict) and info.get("status") != "retracted":
            entries.append(_okf_source_entry(Path(output_dir), name, info))
    if not entries:
        return []
    import json as _json

    lines = ["sources:"]
    for e in entries:
        lines.append(f"  - id: {e['id']}")
        for key in ("resource", "title", "last_modified"):
            if key in e:
                val = _json.dumps(e[key], ensure_ascii=False) if key == "title" else e[key]
                lines.append(f"    {key}: {val}")
    return lines


def _build_okf_frontmatter(
    session: SessionState,
    filename: str,
    content: str,
    page_type: str = "module",
    frontmatter_extra: dict | None = None,
    user_title: str | None = None,
    user_description: str | None = None,
    user_tags: list | None = None,
) -> str | None:
    """Build OKF-compliant YAML frontmatter from session metadata.

    Returns the frontmatter string (including --- delimiters) or None if
    the content already has frontmatter.

    *page_type* controls the ``type`` field:
      module → Module, entity → Entity, concept → Concept,
      source → Source, comparison → Comparison, query → Query.

    *frontmatter_extra* keys (aliases, category, origin, severity, etc.)
    are merged into the frontmatter.
    """
    # Skip if content already has frontmatter
    if content.startswith("---"):
        return None

    mod_name = _title_from_filename(filename)
    if user_title:
        mod_name = user_title
    repo_name = Path(session.repo_path).name if session.repo_path else "unknown"

    # Determine type from page_type (capitalised)
    _TYPE_MAP = {
        "module": "Module",
        "entity": "Entity",
        "concept": "Concept",
        "source": "Source",
        "comparison": "Comparison",
        "query": "Query",
    }
    doc_type = _TYPE_MAP.get(page_type, page_type.capitalize())

    # Extract description from first paragraph of content
    description = ""
    lines = content.strip().split("\n")
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            continue
        if line.startswith("```"):
            continue
        if line.startswith("---"):
            continue
        description = line[:200]
        # BUG-16: strip dangling punctuation after truncation
        if len(line) > 200:
            description = description.rstrip("，,、。；;：: ")
            description += "…"
        break
    if user_description:
        description = user_description

    # Get source files from module tree (only for module type)
    source_files: list[str] = []
    if page_type == "module":
        module_tree = session.module_tree or {}
        target_mod = filename.replace(".md", "").lower().replace(" ", "_")

        def _find_sources(tree: dict, target: str) -> list[str]:
            for name, info in tree.items():
                if name.lower().replace(" ", "_") == target:
                    components = info.get("components", [])
                    files = set()
                    for comp_id in components:
                        if "::" in comp_id:
                            files.add(comp_id.split("::")[0])
                    return sorted(files)[:5]
                children = info.get("children", {})
                if isinstance(children, dict):
                    found = _find_sources(children, target)
                    if found:
                        return found
            return []

        source_files = _find_sources(module_tree, target_mod)

    # Build resource URI
    if source_files:
        resource = f"file://{source_files[0]}"
        if len(source_files) > 1:
            resource += f" (+{len(source_files) - 1} more)"
    else:
        resource = f"repo://{repo_name}"

    # Build tags from module name and schema
    tags = [repo_name]
    if doc_type == "Module":
        tags.append(filename.replace(".md", "").lower().replace(" ", "_"))

    # Try to read additional tags from schema.yaml
    schema = load_schema(session.output_dir)
    if schema.get("conventions", {}).get("okf_tags"):
        tags.extend(schema["conventions"]["okf_tags"])

    # User-provided tags take priority over auto-generated
    if user_tags:
        tags = list(user_tags)

    # Build frontmatter lines
    fm_parts = [
        "---",
        f"type: {doc_type}",
        f"title: {mod_name}",
        f'description: "{description}"' if description else f"description: {mod_name}",
        f"tags: [{', '.join(tags)}]",
    ]

    # Roadmap 1.4: record code version for freshness tracking
    # OKF P2: `resource` / `generated_from` are producer-private extensions —
    # folded under `metadata:` to keep the top level OKF-standard-only.
    _gen_from = ""
    if session.repo_path:
        try:
            import os
            import subprocess

            _kw: dict = {
                "capture_output": True,
                "stdin": subprocess.DEVNULL,
                "text": True,
                "timeout": 5,
            }
            if os.name == "nt":
                # Console-less parent (IDE-spawned MCP server): without this
                # flag every git child allocates a flashing console window.
                _kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            _sha = subprocess.run(
                ["git", "rev-parse", "--short", "HEAD"],
                cwd=session.repo_path,
                **_kw,
            ).stdout.strip()
            if _sha:
                _gen_from = _sha
        except Exception:
            pass
    if not _gen_from:
        from datetime import datetime

        _gen_from = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    # OKF v0.2 §5.2: `generated: {by, at}` with actor convention (§7).
    from datetime import datetime as _dt

    _now_iso = _dt.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        from codewiki.src.config import actor_id as _actor_id

        _actor = _actor_id()
    except Exception:
        _actor = "codewiki"
    fm_parts.append(f"generated: {{ by: {_actor}, at: {_now_iso} }}")

    # OKF v0.2 §5.5: absolute staleness date (default_stale_days from schema)
    fm_parts.append(f"stale_after: {_okf_stale_date(schema)}")

    # Merge frontmatter_extra
    extra = frontmatter_extra or {}
    # Default alias keeps the doc discoverable by its slug, so the linter's
    # missing_aliases check stays quiet for generated docs.
    aliases = extra.get("aliases")
    if not aliases:
        aliases = [filename.replace(".md", "")]
    aliases_str = ", ".join(f'"{a}"' for a in aliases)
    fm_parts.append(f"aliases: [{aliases_str}]")
    # OKF v0.2 lifecycle: code-generated wiki pages are stable knowledge by
    # default — an explicit `status` in frontmatter_extra overrides this.
    fm_parts.append(f"status: {extra.get('status') or 'stable'}")
    # Type-specific fields from extra:
    #  - OKF v0.2 standard keys (status/tags/description/...) stay at the
    #    top level — the only fields the spec allows there.
    #  - Everything else is producer-private (related_modules,
    #    severity, origin, category, ...) and folds under `metadata:` so a
    #    later full regeneration cannot resurrect it at the top level.
    #  - `components` (full component-id lists) is dropped entirely: no code
    #    consumer reads it (retrieval/lint/reading-guide all resolve
    #    components via module_tree + SQLite index) and large modules blow
    #    up the frontmatter by several KB of context noise. `component_count`
    #    survives as the compact summary.
    _private_extra = {}
    for key, val in extra.items():
        # description/tags/aliases are produced from dedicated parameters
        # above — skip so no duplicate top-level rows are emitted.
        if not val or key in ("aliases", "description", "tags", "status"):
            continue
        if key == "components":
            # Never persist full component-id lists; rewrite to a count.
            if isinstance(val, (list, tuple, set)):
                _private_extra["component_count"] = len(val)
            continue
        if is_okf_standard_key(key):
            fm_parts.append(f"{key}: {json.dumps(val, ensure_ascii=False)}")
        else:
            _private_extra[key] = val
    _private_extra["resource"] = resource
    _private_extra["generated_from"] = _gen_from

    # Auto-extract source references from body ([^src:name:start-end] and
    # OKF v0.2 bare footnotes [^name] keyed to registered source ids)
    source_refs, chunk_refs = _extract_source_refs(content)
    try:
        from codewiki.mcp.tools.source_ingest import _load_registry

        _registry = _load_registry(Path(session.output_dir)).get("sources", {})
    except Exception:
        _registry = {}
    if _registry:
        _bare_labels = set(re.findall(r"\[\^([A-Za-z0-9_\-\.]+)\]", content))
        _matched = _bare_labels & set(_registry)
        if _matched:
            source_refs = sorted(set(source_refs) | _matched)
    if source_refs:
        _private_extra["source_refs"] = source_refs
    if chunk_refs:
        _private_extra["chunk_refs"] = chunk_refs
    if _private_extra:
        fm_parts.append("metadata:")
        for _k in sorted(_private_extra):
            fm_parts.append(f"  {_k}: {json.dumps(_private_extra[_k], ensure_ascii=False)}")

    # OKF v0.2 §5.1: `sources` frontmatter family from source_registry.json
    fm_parts.extend(_okf_sources_block(session.output_dir, source_refs))

    fm_parts.append("---")
    fm_parts.append("")
    return "\n".join(fm_parts)


def _inject_frontmatter(
    session: SessionState,
    filename: str,
    content: str,
    page_type: str = "module",
    frontmatter_extra: dict | None = None,
    user_title: str | None = None,
    user_description: str | None = None,
    user_tags: list | None = None,
) -> str:
    """Prepend OKF frontmatter to content if not already present and enabled in schema."""
    schema = load_schema(session.output_dir)
    if not schema.get("conventions", {}).get("okf_frontmatter", True):
        return content

    # OKF P0: content already has frontmatter → patch missing OKF keys
    # (agents often hand-write frontmatter without `type`; OKF §11 requires it).
    if content.startswith("---"):
        return _patch_existing_frontmatter(
            content,
            filename,
            page_type=page_type,
            user_title=user_title,
            user_description=user_description,
            schema=schema,
        )

    frontmatter = _build_okf_frontmatter(
        session,
        filename,
        content,
        page_type=page_type,
        frontmatter_extra=frontmatter_extra,
        user_title=user_title,
        user_description=user_description,
        user_tags=user_tags,
    )
    if frontmatter:
        return frontmatter + content
    return content


def _ensure_parent_dirs(path: Path) -> None:
    """Create parent directories if they don't exist."""
    path.parent.mkdir(parents=True, exist_ok=True)


async def _validate_mermaid(file_path: str, relative_path: str) -> str:
    """Run Mermaid validation and return the result string."""
    try:
        from codewiki.src.be.utils import validate_mermaid_diagrams

        return await validate_mermaid_diagrams(file_path, relative_path)
    except Exception as e:
        return f"Mermaid validation skipped: {e}"


def _has_mermaid_syntax_errors(result: str) -> bool:
    return "mermaid syntax errors found in file:" in result.lower()


def _auto_fix_mermaid(content: str) -> tuple[str, list[str]]:
    """Apply mechanical auto-fixes to Mermaid blocks in *content*.

    Returns (fixed_content, fixes_list).  When *fixes_list* is empty the
    content is returned unchanged.
    """
    try:
        from codewiki.src.be.utils import auto_fix_mermaid_blocks

        return auto_fix_mermaid_blocks(content)
    except Exception:
        return content, []


def _locked_transform(doc_path: Path, fn) -> None:
    """read -> fn(text) -> atomic write, all under the sidecar lock.

    Team-layout Phase 2 (§5.3): the standard shape for every
    read-modify-write on a wiki page (wikilink injection, source-ref resync,
    ...).  Writes only when fn returns changed text; never raises on I/O
    (best-effort, same contract as the bare writes it replaces).
    """
    from codewiki.src.store import atomic_write, locked

    try:
        with locked(doc_path):
            text = doc_path.read_text(encoding="utf-8")
            new = fn(text)
            if new is None or new == text:
                return
            atomic_write(doc_path, new)
    except Exception:
        pass


def _stamp_metadata_field(text: str, key: str, value: str) -> str | None:
    """Set ``metadata.<key> = value`` in a page's frontmatter (Phase 3 D15).

    Returns the new text, or None when unchanged.  Preserves the existing
    metadata block line-by-line; creates one when absent.  Used with
    ``_locked_transform`` so the stamp is a locked read-modify-write.

    The new line is inserted INSIDE the ``metadata:`` block (after its last
    child line), never appended to the end of the frontmatter — the block
    is typically followed by top-level keys (title/status/stale_after), and
    a dangling indented line there breaks YAML parsing of the whole page.
    """
    import re

    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end < 0:
        return None
    block = text[3:end]
    new_value = f"{key}: {value}"
    lines = block.split("\n")

    # Existing key inside the metadata block → replace in place.
    for i, ln in enumerate(lines):
        m = re.match(rf"^  ({re.escape(key)}):.*$", ln)
        if m:
            lines[i] = f"  {new_value}"
            new_block = "\n".join(lines)
            if new_block == block:
                return None
            return "---" + new_block + text[end:]

    # metadata: block exists → insert after its last child line (the last
    # line starting with two spaces following the ``metadata:`` header).
    for i, ln in enumerate(lines):
        if re.match(r"^metadata:\s*$", ln):
            j = i + 1
            while j < len(lines) and (lines[j].startswith("  ") or lines[j].strip() == ""):
                j += 1
            # walk back over trailing blank lines inside the block
            while j > i + 1 and lines[j - 1].strip() == "":
                j -= 1
            lines.insert(j, f"  {new_value}")
            return "---" + "\n".join(lines) + text[end:]

    # No metadata block → create one right after the opening line.
    lines.insert(0, "metadata:")
    lines.insert(1, f"  {new_value}")
    return "---" + "\n".join(lines) + text[end:]


def _save_history(output_dir: str, doc_path: Path, content: str) -> None:
    """Append *content* to edit history for *doc_path*, capped at _MAX_HISTORY_PER_FILE.

    History is persisted to ``output_dir/.meta/edit_history.json``.
    """
    from codewiki.src.config import meta_join

    history_path = Path(meta_join(output_dir, "edit_history.json"))
    # Team-layout Phase 2: history append is a JSON read-modify-write —
    # read AND write under the sidecar lock (a read outside it could drop
    # a concurrent edit's undo entry).
    from codewiki.src.store import atomic_write, locked

    with locked(history_path):
        history: dict = {}
        if history_path.exists():
            try:
                history = json.loads(history_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                pass
        key = str(doc_path)
        entry: list = history.setdefault(key, [])
        entry.append(content)
        if len(entry) > _MAX_HISTORY_PER_FILE:
            del entry[: len(entry) - _MAX_HISTORY_PER_FILE]
        history_path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(history_path, json.dumps(history, ensure_ascii=False))


def _inject_crosslinks(
    session: SessionState,
    filename: str,
    doc_path: Path,
) -> dict | None:
    """Append a crosslinks section to *doc_path* if auto_crosslink is enabled.

    Returns a summary dict if crosslinks were injected, None otherwise.
    """
    schema = load_schema(session.output_dir)
    if not schema.get("conventions", {}).get("auto_crosslink", False):
        return None

    module_tree = session.module_tree
    if not module_tree:
        return None

    # Derive module name from filename (e.g. "auth_module.md" -> "auth_module")
    mod_name = filename.replace(".md", "")

    # Find this module in module_tree and get its components
    module_components: list[str] = []

    def _find_components(tree: dict, target: str) -> list[str]:
        for name, info in tree.items():
            if name.lower().replace(" ", "_") == target.lower().replace(" ", "_"):
                return info.get("components", [])
            children = info.get("children", {})
            if isinstance(children, dict):
                found = _find_components(children, target)
                if found:
                    return found
        return []

    module_components = _find_components(module_tree, mod_name)
    if not module_components:
        return None

    # Compute module-level dependencies
    depends_on_modules: set[str] = set()
    depended_by_modules: set[str] = set()

    # Inverted index: component id -> module name (built once, O(components))
    comp_to_module: dict[str, str] = {}
    for name, info in module_tree.items():
        for cid in info.get("components", []):
            comp_to_module.setdefault(cid, name)
        children = info.get("children", {})
        if isinstance(children, dict):
            for cname, cinfo in children.items():
                for cid in cinfo.get("components", []):
                    comp_to_module.setdefault(cid, cname)

    def _comp_to_module(comp_id: str) -> str | None:
        return comp_to_module.get(comp_id)

    for comp_id in module_components:
        node = session.components.get(comp_id)
        if node is None:
            continue
        deps = getattr(node, "depends_on", None) or set()
        for dep_id in deps:
            dep_mod = _comp_to_module(dep_id)
            if dep_mod and dep_mod != mod_name:
                depends_on_modules.add(dep_mod)

    # Reverse: who depends on our components
    for comp_id, node in session.components.items():
        if comp_id in module_components:
            continue
        deps = getattr(node, "depends_on", None) or set()
        if deps & set(module_components):
            src_mod = _comp_to_module(comp_id)
            if src_mod and src_mod != mod_name:
                depended_by_modules.add(src_mod)

    if not depends_on_modules and not depended_by_modules:
        return None

    # Filter out modules whose doc page does not exist yet (BUG-4 fix)
    from codewiki.src.config import PAGE_TYPE_DIRS, WIKI_DIR

    od = Path(session.output_dir).resolve()
    modules_dir = od / WIKI_DIR / PAGE_TYPE_DIRS["module"]

    def _module_doc_exists(mod: str) -> bool:
        target = modules_dir / f"{mod.lower().replace(' ', '_')}.md"
        return target.is_file()

    depends_on_modules = {m for m in depends_on_modules if _module_doc_exists(m)}
    depended_by_modules = {m for m in depended_by_modules if _module_doc_exists(m)}

    if not depends_on_modules and not depended_by_modules:
        return None

    # Build crosslinks section
    lines = ["\n<!-- crosslinks (auto-generated) -->", "## Related Modules"]
    if depends_on_modules:
        links = ", ".join(
            f"[{m}]({compute_link_path(doc_path, m, session.output_dir)})"
            for m in sorted(depends_on_modules)
        )
        lines.append(f"- Depends on: {links}")
    if depended_by_modules:
        links = ", ".join(
            f"[{m}]({compute_link_path(doc_path, m, session.output_dir)})"
            for m in sorted(depended_by_modules)
        )
        lines.append(f"- Used by: {links}")

    crosslink_text = "\n".join(lines) + "\n"

    # Replace existing crosslinks block or append
    from codewiki.src.store import atomic_write, locked

    with locked(doc_path):
        content = doc_path.read_text(encoding="utf-8")
        marker = "<!-- crosslinks (auto-generated) -->"
        if marker in content:
            # Replace from marker to end of file
            idx = content.index(marker)
            content = content[:idx] + crosslink_text
        else:
            content = content.rstrip() + "\n\n" + crosslink_text

        atomic_write(doc_path, content)

    return {
        "depends_on": sorted(depends_on_modules),
        "depended_by": sorted(depended_by_modules),
        "injected": True,
    }


_MAX_AUTO_EVIDENCE = 8


def _inject_evidence(session: SessionState, filename: str, doc_path: Path) -> dict | None:
    """按 schema 的 auto_evidence 开关注入模块组件的源码证据。

    证据只用于审查，不改写正文。注入成功时返回统计摘要，未注入时返回
    None；frontmatter 校验失败时返回带可读原因的零注入摘要。
    """
    schema = load_schema(session.output_dir)
    if not schema.get("conventions", {}).get("auto_evidence", False):
        return None

    module_tree = session.module_tree or {}
    if not module_tree or not session.components:
        return None

    mod_name = filename.replace(".md", "")

    def _find_components(tree: dict, target: str) -> list:
        for name, info in tree.items():
            if name.lower().replace(" ", "_") == target.lower().replace(" ", "_"):
                return list(info.get("components", []) or [])
            children = info.get("children", {})
            if isinstance(children, dict):
                found = _find_components(children, target)
                if found:
                    return found
        return []

    module_components = _find_components(module_tree, mod_name)
    if not module_components:
        return None

    from codewiki.mcp.tools.evidence import append_evidence_block
    from codewiki.src.evidence import compute_file_hash, compute_region_hash, make_entry
    from codewiki.src.frontmatter import find_frontmatter_end

    import yaml

    def _frontmatter_error(text: str, stage: str) -> str | None:
        """返回 frontmatter 校验错误；校验通过时返回 None。"""
        if not text.startswith("---"):
            return f"{stage}缺少 frontmatter"
        try:
            end = find_frontmatter_end(text)
        except ValueError:
            return f"{stage} frontmatter 缺少闭合 fence"
        if end < 0:
            return f"{stage} frontmatter 缺少闭合 fence"
        try:
            data = yaml.safe_load(text[3:end])
        except yaml.YAMLError as exc:
            return f"{stage} frontmatter 不是可解析的 YAML：{exc}"
        if not isinstance(data, dict):
            return f"{stage} frontmatter 必须是 YAML mapping"
        return None

    repo_root = Path(session.repo_path).expanduser().resolve()
    entries = []
    for comp_id in sorted(module_components)[:_MAX_AUTO_EVIDENCE]:
        node = session.components.get(comp_id)
        if node is None:
            continue
        rel = (getattr(node, "relative_path", "") or "").replace("\\", "/")
        if not rel and "::" in comp_id:
            rel = comp_id.split("::", 1)[0].replace("\\", "/")
        if not rel:
            continue
        target = repo_root / rel
        if not target.is_file():
            continue
        start = int(getattr(node, "start_line", 0) or 0)
        end = int(getattr(node, "end_line", 0) or 0)
        try:
            if start > 0 and end >= start:
                content_hash = compute_region_hash(target, start, end)
            else:
                content_hash = compute_file_hash(target)
        except OSError:
            continue
        entries.append(make_entry(rel, start if start > 0 else 0, end, content_hash))

    if not entries:
        return None

    from codewiki.src.store import atomic_write, locked

    try:
        with locked(doc_path):
            content = doc_path.read_text(encoding="utf-8")
            error = _frontmatter_error(content, "原始文档")
            if error:
                return {"evidence_stamped": 0, "error": error}
            new_content = append_evidence_block(content, entries)
            if new_content == content:
                return None
            error = _frontmatter_error(new_content, "注入证据后的文档")
            if error:
                return {"evidence_stamped": 0, "error": error}
            atomic_write(doc_path, new_content)
    except OSError:
        return None
    return {"evidence_stamped": len(entries), "components": len(module_components)}


def _record_page_manifest(
    output_dir: str | Path,
    doc_path: Path,
    session: SessionState | None,
    filename: str,
    page_type: str,
    repo_path: str | None,
) -> None:
    """D2: record/refresh the page's baseline in page_manifest.json (best-effort).

    Called after a page reaches its final content (post evidence / symbol-link
    injection) so the recorded ``source_fingerprint`` reflects the on-disk
    ``sources`` block.  Never raises — a failed upsert must not fail the write.
    """
    partition_repo = None
    try:
        from codewiki.mcp.tools.workspace_layout import routing_for_write

        partition_repo = routing_for_write(Path(output_dir), repo_path)
    except Exception:
        logger.debug("page write partition lookup failed", exc_info=True)

    try:
        from codewiki.mcp.tools.page_manifest import upsert_page_manifest

        repo = partition_repo or (Path(repo_path).name if repo_path else None)
        upsert_page_manifest(
            Path(output_dir),
            doc_path,
            session=session,
            filename=filename,
            page_type=page_type,
            repo_name=repo,
            repo_path=repo_path,
        )
    except Exception:
        logger.warning("page_manifest upsert failed (non-fatal)", exc_info=True)

    # Generation job ledger (ADR-0020): one page reached final content.
    # Same choke point as the manifest so write/edit/undo stay consistent.
    try:
        page_key = Path(doc_path).resolve().relative_to(Path(output_dir).resolve()).as_posix()
    except (OSError, ValueError):
        page_key = None
    try:
        from codewiki.mcp.tools import job_state

        job_state.mark_page_written(
            repo_path,
            output_dir,
            filename,
            page_type=page_type,
            page_key=page_key,
            module_repo=partition_repo,
        )
    except Exception:
        logger.warning("job ledger page write failed (non-fatal)", exc_info=True)

    # Change plan (ADR-0020 #3): the page the plan asked for is now on disk —
    # settle the operator here rather than trusting the agent to report it.
    try:
        from codewiki.mcp.tools import change_plan

        change_plan.mark_op_done(
            repo_path,
            output_dir,
            filename,
            page_key=page_key,
            module_repo=partition_repo,
        )
    except Exception:
        logger.debug("change plan op mark skipped", exc_info=True)


def _save_module_summary(
    output_dir: str | Path, filename: str, summary: str
) -> str | None:
    """Ticket 02: persist a module's API summary to .meta/module_summaries.json.

    Keyed by the module page's basename without extension (e.g. ``CLI_Commands``),
    matching the module names used in the module tree. Best-effort: a failed
    save must not fail the document write. Returns the persisted key or None.
    """
    key = Path(filename).stem
    try:
        from codewiki.src.config import MODULE_SUMMARIES_FILENAME, meta_join
        from codewiki.src.store import atomic_write

        path = Path(meta_join(str(output_dir), MODULE_SUMMARIES_FILENAME))
        data: dict[str, str] = {}
        if path.exists():
            try:
                with open(path, encoding="utf-8") as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    data = {str(k): str(v) for k, v in loaded.items()}
            except (OSError, ValueError):
                logger.warning("module_summaries.json malformed; rewriting", exc_info=True)
        data[key] = summary
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        return key
    except Exception:
        logger.warning("module summary save failed (non-fatal)", exc_info=True)
        return None


def _collect_wiki_terms(output_dir: Path, exclude: Path | None = None) -> dict[str, str]:
    """Build a {term_lower: slug} map from existing wiki pages.

    Scans ``wiki/**/*.md`` frontmatter for ``slug``/``title``/``aliases`` so
    plain-text mentions can be turned into ``[[slug|display]]`` wiki-links.
    """
    terms: dict[str, str] = {}
    wiki_dir = output_dir / "wiki"
    if not wiki_dir.is_dir():
        return terms
    for md_file in wiki_dir.rglob("*.md"):
        if exclude is not None and md_file == exclude:
            continue
        try:
            text = md_file.read_text(encoding="utf-8")
        except OSError:
            continue
        if not text.startswith("---"):
            continue
        lines = text.split("\n")
        slug = md_file.stem
        title = None
        aliases: list[str] = []
        for ln in lines[1:]:
            if ln.strip() == "---":
                break
            if ln.startswith("slug:"):
                slug = ln.split(":", 1)[1].strip().strip('"')
            elif ln.startswith("title:"):
                title = ln.split(":", 1)[1].strip().strip('"')
            elif ln.startswith("aliases:"):
                raw = ln.split(":", 1)[1].strip().strip("[]")
                aliases = [a.strip().strip('"') for a in raw.split(",") if a.strip()]
        for term in filter(None, [title, *aliases]):
            if len(term) >= 3:  # avoid noisy tiny terms
                terms[term.lower()] = slug
    return terms


def _inject_wiki_links(content: str, terms: dict[str, str]) -> str:
    """Convert first plain-text mention of each known term into ``[[slug|term]]``.

    Skips fenced code blocks, existing links, and the frontmatter block.
    """
    if not terms:
        return content

    # Separate frontmatter so we never rewrite it
    prefix = ""
    body = content
    if content.startswith("---"):
        parts = content.split("\n")
        for i in range(1, len(parts)):
            if parts[i].strip() == "---":
                prefix = "\n".join(parts[: i + 1]) + "\n"
                body = "\n".join(parts[i + 1 :])
                break

    # Sort longer terms first to prefer specific matches
    sorted_terms = sorted(terms.items(), key=lambda kv: len(kv[0]), reverse=True)

    lines = body.split("\n")
    in_code = False
    linked: set[str] = set()
    for idx, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_code = not in_code
            continue
        if in_code or stripped.startswith("#"):
            continue
        for term_lower, slug in sorted_terms:
            if term_lower in linked:
                continue
            # Word-boundary, case-insensitive, not already inside [[ ]] or [ ]( )
            pattern = re.compile(
                rf"(?<!\[)(?<!\w)({re.escape(term_lower)})(?!\w)(?!\]\()(?![^\[]*\]\])",
                re.IGNORECASE,
            )
            m = pattern.search(line)
            if m:
                matched = m.group(1)
                line = line[: m.start()] + f"[[{slug}|{matched}]]" + line[m.end() :]
                lines[idx] = line
                linked.add(term_lower)
    return prefix + "\n".join(lines)


def _resolve_doc_path_safe(
    output_dir: Path, filename: str, page_type: str = "module", repo_name: str | None = None
) -> Path | None:
    """Resolve filename within output_dir using page type routing (sessionless version)."""
    try:
        return resolve_doc_path(
            filename, page_type, str(output_dir), load_schema(str(output_dir)), repo_name=repo_name
        )
    except ValueError:
        return None


def _inject_lightweight_frontmatter(
    filename: str,
    content: str,
    page_type: str = "module",
    frontmatter_extra: dict | None = None,
    user_title: str | None = None,
    user_description: str | None = None,
    user_tags: list | None = None,
    output_dir: str | None = None,
) -> str:
    """Inject minimal YAML frontmatter when no session is available."""
    # OKF P0: existing frontmatter → patch missing OKF keys (schema may be
    # unavailable in sessionless mode; defaults apply).
    if content.startswith("---"):
        return _patch_existing_frontmatter(
            content,
            filename,
            page_type=page_type,
            user_title=user_title,
            user_description=user_description,
            schema=None,
        )

    mod_name = _title_from_filename(filename)
    _TYPE_MAP = {
        "module": "Module",
        "entity": "Entity",
        "concept": "Concept",
        "source": "Source",
        "comparison": "Comparison",
        "query": "Query",
    }
    doc_type = _TYPE_MAP.get(page_type, page_type.capitalize())
    if user_title:
        mod_name = user_title

    # Extract description from first paragraph
    description = ""
    for line in content.strip().split("\n"):
        line = line.strip()
        if not line:
            continue
        if line.startswith("#") or line.startswith("```") or line.startswith("---"):
            continue
        description = line[:200]
        # BUG-16: strip dangling punctuation after truncation
        if len(line) > 200:
            description = description.rstrip("，,、。；;：: ")
            description += "…"
        break
    if user_description:
        description = user_description

    fm_lines = [
        "---",
        f'title: "{mod_name}"',
        f"type: {doc_type}",
        f'description: "{description}"' if description else f"description: {mod_name}",
    ]

    # OKF v0.2 §5.2/§5.5: trust + lifecycle fields
    fm_lines.append(_okf_generated_line())
    fm_lines.append(f"stale_after: {_okf_stale_date(None)}")

    # Default alias keeps the doc discoverable by its slug.
    aliases = (frontmatter_extra or {}).get("aliases")
    if not aliases:
        aliases = [filename.replace(".md", "")]
    fm_lines.append(f"aliases: [{', '.join(str(v) for v in aliases)}]")
    # OKF v0.2 lifecycle: code-generated wiki pages are stable knowledge by
    # default — an explicit `status` in frontmatter_extra overrides this.
    fm_lines.append(f"status: {(frontmatter_extra or {}).get('status') or 'stable'}")

    # User-provided tags
    if user_tags:
        fm_lines.append(f"tags: [{', '.join(str(t) for t in user_tags)}]")

    # Merge frontmatter_extra: OKF v0.2 standard keys stay at the top level;
    # everything else is producer-private (components, related_modules,
    # category, severity, ...) and folds under `metadata:` so a later full
    # regeneration cannot resurrect it at the top level.
    _metadata_lines: list[str] = []
    if frontmatter_extra:
        for key, value in frontmatter_extra.items():
            # description/tags/aliases are produced from dedicated parameters
            # above — skip so no duplicate top-level rows are emitted.
            if key in ("aliases", "description", "tags", "status") or value is None:
                continue
            if is_okf_standard_key(key):
                fm_lines.append(f"{key}: {json.dumps(value, ensure_ascii=False)}")
            else:
                _metadata_lines.append(f"  {key}: {json.dumps(value, ensure_ascii=False)}")

    # Auto-extract source references from body ([^src:name:lines] and OKF
    # v0.2 bare footnotes [^name] keyed to registered source ids).  Mirrors
    # the session-based _build_okf_frontmatter path so sessionless writes
    # keep the provenance pipeline intact.
    source_refs, chunk_refs = _extract_source_refs(content)
    if output_dir:
        try:
            from codewiki.mcp.tools.source_ingest import _load_registry

            _registry = _load_registry(Path(output_dir)).get("sources", {})
        except Exception:
            _registry = {}
        if _registry:
            _bare_labels = set(re.findall(r"\[\^([A-Za-z0-9_\-\.]+)\]", content))
            _matched = _bare_labels & set(_registry)
            if _matched:
                source_refs = sorted(set(source_refs) | _matched)
    if source_refs:
        _metadata_lines.append(f"  source_refs: {json.dumps(source_refs, ensure_ascii=False)}")
    if chunk_refs:
        _metadata_lines.append(f"  chunk_refs: {json.dumps(chunk_refs, ensure_ascii=False)}")
    if _metadata_lines:
        fm_lines.append("metadata:")
        fm_lines.extend(_metadata_lines)
    if output_dir:
        fm_lines.extend(_okf_sources_block(str(output_dir), source_refs))

    fm_lines.append("---")
    fm_lines.append("")
    return "\n".join(fm_lines) + content


def _guard_page_write(
    arguments: dict[str, Any],
    repo_path: str | None,
    output_dir: str | Path,
    doc_path: Path,
    filename: str,
    page_type: str,
    *,
    tool: str,
    module_repo: str | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    """Evaluate the plan gate after path safety, before any disk mutation."""
    from codewiki.mcp.tools import change_plan
    from codewiki.mcp.tools.write_guard import evaluate_page_write

    plan = change_plan.load_plan(repo_path, output_dir)
    try:
        decision = evaluate_page_write(
            plan,
            output_dir,
            doc_path=doc_path,
            filename=filename,
            page_type=page_type,
            mode=arguments.get("write_guard_mode") or "observe",
            target=arguments.get("target"),
            tool=tool,
            module_repo=module_repo,
        )
    except ValueError as exc:
        return None, json.dumps({"error": str(exc)}, ensure_ascii=False)

    if decision["outcome"] == "blocked":
        change_plan.record_unplanned_write(
            repo_path, output_dir, decision, tool=tool, filename=filename
        )
        return decision, json.dumps(
            {
                "error": "write_guard blocked this page: " + decision["reason"],
                "write_guard": decision,
            },
            ensure_ascii=False,
        )
    return decision, None


def _attach_write_guard(
    result: dict[str, Any],
    decision: dict[str, Any] | None,
    repo_path: str | None,
    output_dir: str | Path,
    *,
    tool: str,
    filename: str,
) -> None:
    """Attach the decision and audit only after the page actually landed."""
    if decision is None:
        return
    from codewiki.mcp.tools import change_plan

    change_plan.record_unplanned_write(
        repo_path, output_dir, decision, tool=tool, filename=filename
    )
    result["write_guard"] = decision
    if decision.get("warning"):
        result["warning"] = decision["warning"]


async def handle_write_doc_file(
    arguments: dict[str, Any],
    store: SessionStore,
) -> str:
    """Create a new documentation file in the output directory."""
    # Resolve output directory from output_dir or repo_path (schema contract)
    rp = arguments.get("repo_path")
    repo_path = None
    if rp:
        repo_path = (
            str(Path(rp).expanduser().resolve())
            if Path(rp).is_absolute()
            else str((Path.cwd() / rp).expanduser().resolve())
        )

    # Try to find/restore an active session (rich frontmatter, crosslinks, symbol links)
    from codewiki.mcp.tools.workspace_result import resolve_session

    session = resolve_session(arguments, store)

    # output_dir is a pure function of repo_path under the active layout; a
    # caller-supplied output_dir is ignored on the write path (retired param).
    from codewiki.mcp.tools.store_bridge import resolve_output_dir

    try:
        output_dir = resolve_output_dir(session, arguments)
    except ValueError as e:
        return json.dumps({"error": str(e)})

    if session and repo_path is None:
        repo_path = session.repo_path

    filename = arguments["filename"]
    page_type = arguments.get("page_type", "module")
    frontmatter_extra = arguments.get("frontmatter_extra") or None
    strict = bool(arguments.get("strict", False))
    # Dependency-summary injection (ticket 02): optional 2-3 sentence API
    # summary persisted to .meta/module_summaries.json for later modules'
    # generation context (consumed by get_processing_order).
    module_summary = arguments.get("summary")
    if module_summary is not None and not isinstance(module_summary, str):
        return json.dumps({"error": "summary must be a string."}, ensure_ascii=False)

    # Layout-aware write routing (ticket 04): under a centralized workspace,
    # module pages land in the wiki/modules/<repo>/ partition and shared-pool
    # pages carry provenance. None for colocated/single-repo → status quo.
    from codewiki.mcp.tools.workspace_layout import routing_for_write

    partition_repo = routing_for_write(output_dir, repo_path)
    shared_pool_write = bool(partition_repo and page_type != "module")
    # Explicit scope (ticket 06): "global" strips provenance, a list of repo
    # names sets it precisely, omitted → auto-stamp of the writing repo.
    # Applies to shared-pool pages only; module pages are always partitioned
    # under the repo they were written from.
    from codewiki.mcp.tools.workspace_layout import parse_scope_arg

    try:
        scope_arg = parse_scope_arg(arguments.get("scope"))
    except ValueError as e:
        return json.dumps({"error": f"invalid scope: {e}"}, ensure_ascii=False)
    if shared_pool_write:
        frontmatter_extra = dict(frontmatter_extra or {})
        if scope_arg is None:
            frontmatter_extra.setdefault("repo", partition_repo)
        elif isinstance(scope_arg, list):
            frontmatter_extra["repos"] = scope_arg
        # scope == "global": deliberately no provenance stamp

    # Resolve document path using page type routing
    doc_path = _resolve_doc_path_safe(
        output_dir, filename, page_type=page_type, repo_name=partition_repo
    )
    if doc_path is None:
        return json.dumps({"error": "Filename escapes output directory."})

    guard_decision, guard_error = _guard_page_write(
        arguments,
        repo_path,
        output_dir,
        doc_path,
        filename,
        page_type,
        tool="write_doc_file",
        module_repo=partition_repo,
    )
    if guard_error:
        return guard_error

    content = read_param(arguments, "content")
    if content is None:
        return json.dumps({"error": "content or content_file is required."}, ensure_ascii=False)

    _ensure_parent_dirs(doc_path)

    # Shared-pool pages under centralized layout: last write wins, provenance
    # accumulates (design doc §9 / D9). All other pages keep the
    # existing-file guard.
    if doc_path.exists() and not shared_pool_write:
        return json.dumps(
            {"error": f"File already exists: {filename}. Use edit_doc_file to modify it."}
        )

    # OKF: inject YAML frontmatter (only when session is available)
    user_title = arguments.get("title") or None
    user_description = arguments.get("description") or None
    user_tags = arguments.get("tags") or None
    if session:
        content = _inject_frontmatter(
            session,
            filename,
            content,
            page_type=page_type,
            frontmatter_extra=frontmatter_extra,
            user_title=user_title,
            user_description=user_description,
            user_tags=user_tags,
        )
    else:
        # Lightweight frontmatter for sessionless mode
        content = _inject_lightweight_frontmatter(
            filename,
            content,
            page_type=page_type,
            frontmatter_extra=frontmatter_extra,
            user_title=user_title,
            user_description=user_description,
            user_tags=user_tags,
            output_dir=str(output_dir) if output_dir else None,
        )

    # Auto-fix common Mermaid syntax errors before writing
    content, mermaid_fixes = _auto_fix_mermaid(content)

    # Team-layout Phase 3 (D15): code-state fingerprint soft advisory.
    # When OVERWRITING an existing page, compare the current code fingerprint
    # (module_tree+symbol_map content hash) with the one recorded on the old
    # page.  Drift means the page was written against a different code state
    # — surface that in the result for the conversation to relay.  This is a
    # SOFT advisory by design (D15): no force flag, no blocking; the hard
    # enforcement lives in lint's stale_pages/stale_evidence afterwards.
    stale_code_advisory = None
    new_code_fp = None
    try:
        from codewiki.mcp.tools.page_manifest import (
            compute_code_fingerprint,
            read_page_code_fingerprint,
        )

        new_code_fp = compute_code_fingerprint(output_dir)
        if doc_path.exists() and new_code_fp:
            old_fp = read_page_code_fingerprint(doc_path)
            if old_fp and old_fp != new_code_fp:
                from codewiki.mcp import i18n as _i18n

                stale_code_advisory = _i18n.t(
                    "tools.doc_writer.stale_code_advisory",
                    old_fp=old_fp[:19],
                    new_fp=new_code_fp[:19],
                )
    except Exception as e:
        logger.debug("code fingerprint advisory skipped: %s", e)

    if shared_pool_write:
        # Locked read-modify-write: concurrent writers of the same shared
        # page must not lose provenance (ticket 04).  Phase 2 §5.3: the
        # sidecar lock (not a target-file lock) so this path serialises
        # with every other writer of the page — a target-file lock and
        # atomic os.replace do not exclude each other on Windows.
        from codewiki.mcp.tools.workspace_layout import merge_provenance
        from codewiki.src.store import atomic_write, locked

        with locked(doc_path):
            old_text = doc_path.read_text(encoding="utf-8") if doc_path.exists() else ""
            merged = merge_provenance(
                content, old_text or None, partition_repo, explicit_scope=scope_arg
            )
            atomic_write(doc_path, merged)
    else:
        from codewiki.src.store import locked_write

        locked_write(doc_path, content)
    if session:
        session.docs_written += 1

    # LLM Wiki: convert [[wikilink]] to standard markdown links [text](path)
    _locked_transform(doc_path, lambda raw: _convert_wikilinks_to_md(raw, output_dir, doc_path))

    # Mermaid validation (on auto-fixed content)
    mermaid_result = await _validate_mermaid(str(doc_path), filename)

    # strict mode: block the write if Mermaid validation STILL has errors after auto-fix
    if strict and _has_mermaid_syntax_errors(mermaid_result):
        try:
            doc_path.unlink()
        except OSError:
            pass
        return json.dumps(
            {
                "error": "Mermaid validation failed in strict mode (even after auto-fix). File was not written.",
                "mermaid_warnings": mermaid_result,
                "mermaid_auto_fixes": mermaid_fixes,
            },
            ensure_ascii=False,
        )

    # LLM Wiki: wiki-link injection ([[slug|display]]) opt-in via schema.wiki_link_syntax
    try:
        schema = load_schema(str(output_dir))
        if schema.get("wiki_link_syntax", False):
            terms = _collect_wiki_terms(output_dir, exclude=doc_path)
            _locked_transform(doc_path, lambda raw: _inject_wiki_links(raw, terms))
    except Exception:
        pass

    # LLM Wiki: crosslink injection (opt-in via schema.yaml auto_crosslink)
    crosslink_info = None
    if session:
        crosslink_info = _inject_crosslinks(session, filename, doc_path)

    # P0 Option B: auto-stamp code evidence (opt-in via schema.yaml auto_evidence)
    evidence_info = None
    if session and repo_path:
        try:
            evidence_info = _inject_evidence(session, filename, doc_path)
        except Exception:
            logger.warning("evidence auto-stamp failed (non-fatal)", exc_info=True)

    # LLM Wiki: inject source-file links for CamelCase symbols (only with session)
    if session and repo_path:
        try:
            from codewiki.mcp.tools.knowledge_loop import _inject_symbol_links

            depth = compute_depth(doc_path, str(output_dir))
            try:
                extra = len(Path(output_dir).resolve().relative_to(Path(repo_path).resolve()).parts)
            except (ValueError, AttributeError):
                extra = 0

            def _sym_link(raw: str, _d=depth, _e=extra):
                return _inject_symbol_links(raw, output_dir, depth=_d + _e, session=session)

            _locked_transform(doc_path, _sym_link)
        except Exception:
            pass

    # D2: record/refresh page baseline after the page reached final content.
    _record_page_manifest(output_dir, doc_path, session, filename, page_type, repo_path)

    # Dependency-summary injection (ticket 02): persist the module's API
    # summary so later modules (and get_processing_order) can reference it.
    summary_saved = None
    if module_summary is not None and page_type == "module":
        summary_saved = _save_module_summary(output_dir, filename, module_summary)

    # Phase 3 (D15): stamp the code fingerprint onto the new page so the
    # NEXT overwrite can detect drift.  Best-effort; pages without local
    # analysis artifacts simply carry no fingerprint (skip-compare).
    if new_code_fp:
        try:
            _locked_transform(
                doc_path,
                lambda text: _stamp_metadata_field(text, "code_fingerprint", new_code_fp),
            )
        except Exception as e:
            logger.debug("code fingerprint stamp skipped: %s", e)

    result = {
        "status": "created",
        "path": str(doc_path),
        "filename": filename,
        "page_type": page_type,
        "lines": content.count("\n") + 1,
        "mermaid_validation": mermaid_result,
        "mermaid_auto_fixes": mermaid_fixes,
    }
    if summary_saved is not None:
        result["summary_saved"] = summary_saved
    _attach_write_guard(
        result,
        guard_decision,
        repo_path,
        output_dir,
        tool="write_doc_file",
        filename=filename,
    )
    # Phase 3 (D15) + Phase 4 first slice (D14): soft advisories — drift
    # information relayed into the conversation, never blocking.
    advisories = []
    if stale_code_advisory:
        advisories.append(stale_code_advisory)
    try:
        from codewiki.src.git_sync import sync_check

        _sync_advisory = sync_check(output_dir)
        if _sync_advisory:
            advisories.append(_sync_advisory)
    except Exception as e:
        logger.debug("sync_check advisory skipped: %s", e)
    if advisories:
        result["advisories"] = advisories
    # BUG-17: surface Mermaid warnings prominently in the response
    if _has_mermaid_syntax_errors(mermaid_result):
        result["mermaid_warnings"] = mermaid_result
    if crosslink_info:
        result["crosslinks"] = crosslink_info
    if evidence_info:
        result["evidence"] = evidence_info
    quality_warnings = _document_quality_warnings(
        output_dir, doc_path, page_type, source_char_count=arguments.get("source_char_count")
    )
    if quality_warnings:
        # 公开字段沿用 depth_warnings，避免破坏既有调用方；内容已覆盖深度与页内退化。
        result["depth_warnings"] = quality_warnings

    # LLM Wiki: update index.md and log.md
    try:
        from codewiki.mcp.tools.wiki_index import append_log, rebuild_index

        append_log(str(output_dir), "write_doc_file", f"创建 {filename}")
        rebuild_index(str(output_dir))
    except Exception as e:
        logger.warning("Index/log update failed (non-fatal): %s", e)

    # Update BM25 search index (SQLite-backed when session available)
    try:
        from codewiki.mcp.tools.wiki_search import update_file

        update_file(str(output_dir), doc_path, session=session)
    except Exception as e:
        logger.warning("Search index update failed (non-fatal): %s", e)

    # V7' (doc_update_notify): same reminder on creation — a brand-new module
    # page can still intersect existing notes' related_modules declarations.
    try:
        from codewiki.mcp.tools.doc_update_notify import reminder_payload

        _names = [Path(filename).stem] if page_type == "module" else []
        if _names:
            _rem = reminder_payload(output_dir, _names)
            if _rem:
                result["note_review_reminder"] = _rem
    except Exception as e:
        logger.debug("note review reminder skipped: %s", e)

    # Phase 4 second slice: write_doc_file writes a wiki page, so it is its
    # own push anchor when auto_push is enabled.  Suppressed inside batch
    # drivers (git_sync.defer_push).  Best-effort, never blocks.
    try:
        from codewiki.src.git_sync import auto_push

        _push = auto_push(output_dir, "write_doc_file")
        if _push:
            result["git_sync"] = _push
    except Exception as e:
        logger.debug("auto_push skipped: %s", e)
    return json.dumps(result, indent=2, ensure_ascii=False)


async def handle_edit_doc_file(
    arguments: dict[str, Any],
    store: SessionStore,
) -> str:
    """Edit an existing documentation file (str_replace, insert, or undo)."""
    # Resolve output directory from output_dir or repo_path
    rp = arguments.get("repo_path")
    repo_path = None
    if rp:
        repo_path = (
            str(Path(rp).expanduser().resolve())
            if Path(rp).is_absolute()
            else str((Path.cwd() / rp).expanduser().resolve())
        )

    # Try to find active session for caching purposes (optional)
    from codewiki.mcp.tools.workspace_result import resolve_session

    session = resolve_session(arguments, store)

    # output_dir is a pure function of repo_path under the active layout; a
    # caller-supplied output_dir is ignored on the write path (retired param).
    from codewiki.mcp.tools.store_bridge import resolve_output_dir

    try:
        output_dir = str(resolve_output_dir(session, arguments))
    except ValueError as e:
        return json.dumps({"error": str(e)})

    if session and repo_path is None:
        repo_path = session.repo_path

    filename = arguments["filename"]
    page_type = arguments.get("page_type", "module")
    from codewiki.mcp.tools.workspace_layout import routing_for_write

    partition_repo = routing_for_write(output_dir, repo_path)
    doc_path = _resolve_doc_path_safe(
        Path(output_dir),
        filename,
        page_type=page_type,
        repo_name=partition_repo,
    )
    if doc_path is None:
        return json.dumps({"error": "Filename escapes output directory."})

    # Tolerance: when a bare name's routed path does not exist, locate it by
    # basename. An explicit directory path is authoritative and must never be
    # redirected. Centralized module lookup stays inside the writing repo.
    explicit_path = "/" in filename or "\\" in filename
    if not doc_path.exists() and not explicit_path:
        search_root = None
        if partition_repo and page_type == "module":
            search_root = Path(output_dir) / "wiki" / "modules" / partition_repo
        try:
            located = _find_doc_by_basename(output_dir, filename, search_root=search_root)
        except ValueError:
            return json.dumps({"error": "Filename escapes output directory."})
        if located is not None:
            doc_path = located

    guard_decision, guard_error = _guard_page_write(
        arguments,
        repo_path,
        output_dir,
        doc_path,
        filename,
        page_type,
        tool="edit_doc_file",
        module_repo=partition_repo,
    )
    if guard_error:
        return guard_error

    command = arguments["command"]

    if command == "undo":
        # Undo via disk-based history.  Phase 2 §5.3: the read + pop + write
        # runs under the sidecar lock so a concurrent edit cannot interleave.
        from codewiki.src.config import meta_join
        from codewiki.src.store import atomic_write, locked

        history_path = Path(meta_join(output_dir, "edit_history.json"))
        with locked(history_path):
            history: dict = {}
            if history_path.exists():
                try:
                    history = json.loads(history_path.read_text(encoding="utf-8"))
                except (json.JSONDecodeError, OSError):
                    pass
            path_history: list = history.get(str(doc_path), [])
            if not path_history:
                return json.dumps({"error": f"No edit history found for {filename}."})
            old_content = path_history.pop()
            history[str(doc_path)] = path_history
            history_path.parent.mkdir(parents=True, exist_ok=True)
            atomic_write(history_path, json.dumps(history, ensure_ascii=False))

        # Defensive repair: fix frontmatter/body concatenation if the history
        # snapshot was saved from corrupted content (e.g. "---# Title" instead
        # of "---\n# Title").
        if old_content.startswith("---"):
            _lines = old_content.split("\n")
            for _i in range(1, len(_lines)):
                if _lines[_i].strip() == "---":
                    break  # Proper closing delimiter found, no repair needed
                if _lines[_i].startswith("---") and len(_lines[_i]) > 3:
                    # Corrupted: closing --- concatenated with body line
                    remainder = _lines[_i][3:]
                    _lines[_i] = "---"
                    _lines.insert(_i + 1, remainder)
                    old_content = "\n".join(_lines)
                    break

        from codewiki.src.store import locked_write

        locked_write(doc_path, old_content)

        # D2: refresh page baseline after undo reverted the content.
        _record_page_manifest(output_dir, doc_path, session, filename, page_type, repo_path)

        # Validate Mermaid after undo
        mermaid_result = await _validate_mermaid(str(doc_path), filename)

        # LLM Wiki: update log.md (undo changes file content)
        try:
            from codewiki.mcp.tools.wiki_index import append_log

            append_log(output_dir, "edit_doc_file", f"撤销 {filename}")
        except Exception:
            pass

        # Update BM25 search index after undo (SQLite-backed when session available)
        try:
            from codewiki.mcp.tools.wiki_search import update_file

            update_file(output_dir, doc_path, session=session)
        except Exception:
            pass

        result = {
            "status": "undone",
            "filename": filename,
            "mermaid_validation": mermaid_result,
        }
        _attach_write_guard(
            result,
            guard_decision,
            repo_path,
            output_dir,
            tool="edit_doc_file",
            filename=filename,
        )
        quality_warnings = _document_quality_warnings(
            output_dir, doc_path, page_type, source_char_count=arguments.get("source_char_count")
        )
        if quality_warnings:
            result["depth_warnings"] = quality_warnings
        return json.dumps(result, ensure_ascii=False)

    if not doc_path.exists():
        return json.dumps(
            {"error": f"File not found: {filename}. Use write_doc_file to create it."}
        )

    current_content = doc_path.read_text(encoding="utf-8")

    if command == "str_replace":
        old_string = read_param(arguments, "old_string")
        new_string = read_param(arguments, "new_string") or ""
        if old_string is None:
            return json.dumps({"error": "old_string is required for str_replace."})

        # Frontmatter (e.g. the auto-generated ``description:``) may echo a
        # sentence from the body; count occurrences against the body only so
        # editing the body is not blocked by its own frontmatter copy.
        fm, body = _split_frontmatter(current_content)
        occurrences = body.count(old_string)
        if occurrences == 0:
            # Fall back to a whole-document search (e.g. editing frontmatter).
            occurrences = current_content.count(old_string)
            if occurrences == 0:
                return json.dumps({"error": f"old_string not found in {filename}."})
            new_content = current_content.replace(old_string, new_string, 1)
        elif occurrences > 1:
            return json.dumps(
                {"error": f"old_string appears {occurrences} times in {filename}. Make it unique."}
            )
        else:
            new_content = fm + "\n" + body.replace(old_string, new_string, 1)
        # Calculate edit position BEFORE replacement so snippet shows the
        # actual edit location (find() on new_content may hit a wrong match
        # or fail entirely for deletions where new_string is empty).
        if occurrences == 1:
            edit_line = body.split(old_string)[0].count("\n")
        else:
            edit_line = current_content.split(old_string)[0].count("\n")
        # Save history only for edits that actually happen, so undo never
        # pops a no-op entry left behind by a failed/rejected command.
        _save_history(output_dir, doc_path, current_content)
        from codewiki.src.store import locked_write

        locked_write(doc_path, new_content)

        # Convert [[wikilink]] to markdown links
        _locked_transform(
            doc_path, lambda raw: _convert_wikilinks_to_md(raw, Path(output_dir), doc_path)
        )

        # Snippet around the edit (use pre-computed edit_line)
        fm_line_count = fm.count("\n") + 1 if fm else 0
        replacement_line = fm_line_count + edit_line
        lines = new_content.split("\n")
        start = max(0, replacement_line - 4)
        end = min(len(lines), start + max(new_string.count("\n"), 0) + 9)
        snippet = "\n".join(f"{i + 1:6}\t{lines[i]}" for i in range(start, end))

    elif command == "insert":
        insert_line = arguments.get("insert_line", 0)
        new_string = read_param(arguments, "new_string") or ""
        if not new_string:
            return json.dumps({"error": "new_string is required for insert."})

        lines = current_content.split("\n")
        insert_line = max(0, min(insert_line, len(lines)))

        # Guard: reject inserts that would corrupt YAML frontmatter
        if current_content.startswith("---"):
            fm_end = None
            for _fi in range(1, len(lines)):
                if lines[_fi].strip() == "---":
                    fm_end = _fi
                    break
            if fm_end is not None and insert_line <= fm_end:
                return json.dumps(
                    {
                        "error": f"insert_line falls within YAML frontmatter (lines 0-{fm_end}). "
                        f"Use insert_line >= {fm_end + 1} to insert into the body."
                    }
                )

        new_str_lines = new_string.split("\n")
        lines = lines[:insert_line] + new_str_lines + lines[insert_line:]
        new_content = "\n".join(lines)
        _save_history(output_dir, doc_path, current_content)
        from codewiki.src.store import locked_write

        locked_write(doc_path, new_content)

        # Convert [[wikilink]] to markdown links
        _locked_transform(
            doc_path, lambda raw: _convert_wikilinks_to_md(raw, Path(output_dir), doc_path)
        )

        start = max(0, insert_line - 4)
        end = min(len(lines), start + len(new_str_lines) + 8)
        snippet = "\n".join(f"{i + 1:6}\t{lines[i]}" for i in range(start, end))

    else:
        return json.dumps(
            {"error": f"Unknown command: {command}. Use str_replace, insert, or undo."}
        )

    if session is not None:
        session.docs_written += 1

    # LLM Wiki: re-parse source_refs/chunk_refs from body after edit
    _locked_transform(doc_path, _resync_source_refs)

    # Mermaid validation
    mermaid_result = await _validate_mermaid(str(doc_path), filename)

    # LLM Wiki: inject source-file links for CamelCase symbols
    try:
        from codewiki.mcp.tools.knowledge_loop import _inject_symbol_links

        depth = compute_depth(doc_path, output_dir)
        # symbol_map paths are relative to repo root; add extra levels to
        # escape output_dir (e.g. docs/) up to the repository root.
        extra = 0
        if repo_path:
            try:
                extra = len(Path(output_dir).resolve().relative_to(Path(repo_path).resolve()).parts)
            except (ValueError, AttributeError):
                pass

        def _sym_link(raw: str, _d=depth, _e=extra):
            return _inject_symbol_links(raw, Path(output_dir), depth=_d + _e, session=session)

        _locked_transform(doc_path, _sym_link)
    except Exception:
        pass

    # D2: refresh page baseline after the edit reached final content.
    _record_page_manifest(output_dir, doc_path, session, filename, page_type, repo_path)

    result = {
        "status": "edited",
        "command": command,
        "filename": filename,
        "snippet": snippet,
        "mermaid_validation": mermaid_result,
    }
    _attach_write_guard(
        result,
        guard_decision,
        repo_path,
        output_dir,
        tool="edit_doc_file",
        filename=filename,
    )
    # BUG-17: surface Mermaid warnings prominently in the response
    if _has_mermaid_syntax_errors(mermaid_result):
        result["mermaid_warnings"] = mermaid_result
    quality_warnings = _document_quality_warnings(
        output_dir, doc_path, page_type, source_char_count=arguments.get("source_char_count")
    )
    if quality_warnings:
        # 公开字段沿用 depth_warnings，避免破坏既有调用方；内容已覆盖深度与页内退化。
        result["depth_warnings"] = quality_warnings

    # LLM Wiki: update index.md and log.md
    try:
        from codewiki.mcp.tools.wiki_index import append_log, rebuild_index

        append_log(output_dir, "edit_doc_file", f"更新 {filename} ({command})")
        rebuild_index(output_dir)
    except Exception as e:
        logger.warning("Index/log update failed (non-fatal): %s", e)

    # Update BM25 search index (SQLite-backed when session available)
    try:
        from codewiki.mcp.tools.wiki_search import update_file

        update_file(output_dir, doc_path, session=session)
    except Exception as e:
        logger.warning("Search index update failed (non-fatal): %s", e)

    # V7' (doc_update_notify): the wiki page just changed — surface notes whose
    # related_modules reference this module so the agent can ask the user to
    # review them. Nudge only; never an automatic status change.
    try:
        from codewiki.mcp.tools.doc_update_notify import reminder_payload

        _names = [Path(filename).stem] if page_type == "module" else []
        if _names:
            _rem = reminder_payload(Path(output_dir), _names)
            if _rem:
                result["note_review_reminder"] = _rem
    except Exception as e:
        logger.debug("note review reminder skipped: %s", e)

    return json.dumps(result, indent=2, ensure_ascii=False)
