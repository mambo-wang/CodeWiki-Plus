"""Sync project ``schema.yaml`` with installation defaults.

The sync has two deliberately separate modes:

* default: add only keys that are missing from the existing schema;
* ``upgrade_known_defaults``: additionally replace section lists that still
  exactly match the legacy shipped defaults.

Existing values that do not match a known legacy default are always treated as
user customization and preserved.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from datetime import datetime
from io import StringIO
from pathlib import Path
from typing import Any

from codewiki.src.config import SCHEMA_FILENAME

LEGACY_SECTION_TITLES = (
    "Architecture Overview",
    "Component Responsibilities",
    "Cross-References",
)

_REQUIRED_SECTION_PATHS = (
    ("required_sections",),
    ("page_types", "module", "required_sections"),
)

# Mirror ``generate_schema``'s project-owned fields. Internal defaults such as
# ``code_routing`` stay in memory and are not written into schema.yaml.
_SYNC_KEYS = (
    "purpose",
    "doc_types",
    "conventions",
    "required_sections",
    "documentation_dimensions",
    "update_policy",
    "lint",
    "export",
    "page_types",
    "extraction_granularity",
    "wiki_link_syntax",
)


@dataclass
class SchemaSyncResult:
    """Outcome of one ``schema.yaml`` synchronization."""

    path: Path
    status: str
    added: list[str] = field(default_factory=list)
    upgraded: list[str] = field(default_factory=list)
    preserved: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def changed(self) -> bool:
        return bool(self.added or self.upgraded)


def _section_titles(value: Any) -> tuple[str, ...] | None:
    if not isinstance(value, list):
        return None
    titles: list[str] = []
    for item in value:
        if isinstance(item, str):
            title = item.strip()
        elif isinstance(item, dict):
            title = str(item.get("title", "")).strip()
        else:
            return None
        if title:
            titles.append(title)
    return tuple(titles)


def _defaults() -> dict[str, Any]:
    from codewiki.mcp.tools.schema_generator import _DEFAULT_EXPORT, _get_defaults

    values = _get_defaults()
    values["export"] = copy.deepcopy(_DEFAULT_EXPORT)
    return {key: copy.deepcopy(values[key]) for key in _SYNC_KEYS if key in values}


def _add_missing(
    target: dict[str, Any],
    defaults: dict[str, Any],
    *,
    prefix: str,
    added: list[str],
    warnings: list[str],
) -> None:
    for key, value in defaults.items():
        path = f"{prefix}.{key}" if prefix else key
        if key not in target:
            target[key] = copy.deepcopy(value)
            added.append(path)
            continue
        current = target[key]
        if isinstance(current, dict) and isinstance(value, dict):
            _add_missing(
                current,
                value,
                prefix=path,
                added=added,
                warnings=warnings,
            )
        elif current is None:
            warnings.append(f"{path}: null value preserved")


def _lookup(schema: dict[str, Any], path: tuple[str, ...]) -> Any:
    current: Any = schema
    for part in path:
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def _assign(schema: dict[str, Any], path: tuple[str, ...], value: Any) -> None:
    current: Any = schema
    for part in path[:-1]:
        current = current[part]
    current[path[-1]] = value


def _sync_required_sections(
    schema: dict[str, Any],
    defaults: dict[str, Any],
    *,
    upgrade_known_defaults: bool,
    upgraded: list[str],
    preserved: list[str],
) -> None:
    for path in _REQUIRED_SECTION_PATHS:
        current = _lookup(schema, path)
        if current is None:
            continue
        default_value = _lookup(defaults, path)
        if default_value is None:
            continue
        if _section_titles(current) != LEGACY_SECTION_TITLES:
            continue
        dotted = ".".join(path)
        if not upgrade_known_defaults:
            preserved.append(f"{dotted} (legacy default; pass --upgrade-schema)")
            continue
        _assign(schema, path, copy.deepcopy(default_value))
        upgraded.append(dotted)


def _write_schema(path: Path, schema: dict[str, Any]) -> None:
    from ruamel.yaml import YAML

    from codewiki.src.store import atomic_write

    yaml = YAML()
    yaml.preserve_quotes = True
    yaml.explicit_start = True
    buffer = StringIO()
    yaml.dump(schema, buffer)
    atomic_write(path, buffer.getvalue())


def sync_schema_defaults(
    output_dir: str | Path,
    *,
    upgrade_known_defaults: bool = False,
    dry_run: bool = False,
) -> SchemaSyncResult:
    """Merge installation defaults into an existing project ``schema.yaml``.

    Missing keys are added recursively. Known legacy section lists are only
    upgraded when ``upgrade_known_defaults`` is true; every other existing
    value is preserved.
    """
    from ruamel.yaml import YAML

    path = Path(output_dir) / SCHEMA_FILENAME
    result = SchemaSyncResult(path=path, status="missing")
    if not path.is_file():
        return result

    yaml = YAML()
    yaml.preserve_quotes = True
    try:
        schema = yaml.load(path)
    except Exception as exc:
        result.status = "invalid"
        result.warnings.append(f"cannot parse schema.yaml: {exc}")
        return result
    if not isinstance(schema, dict):
        result.status = "invalid"
        result.warnings.append("schema.yaml top level is not a mapping")
        return result

    defaults = _defaults()
    _add_missing(
        schema,
        defaults,
        prefix="",
        added=result.added,
        warnings=result.warnings,
    )
    _sync_required_sections(
        schema,
        defaults,
        upgrade_known_defaults=upgrade_known_defaults,
        upgraded=result.upgraded,
        preserved=result.preserved,
    )

    if not result.changed:
        result.status = "unchanged"
        return result
    if dry_run:
        result.status = "preview"
        return result

    schema["generated_at"] = datetime.now().isoformat()
    _write_schema(path, schema)
    result.status = "updated"
    return result
