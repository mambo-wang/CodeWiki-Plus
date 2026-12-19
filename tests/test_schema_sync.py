from __future__ import annotations

from pathlib import Path

import yaml  # type: ignore[import-untyped]

from codewiki.mcp.tools.schema_sync import sync_schema_defaults

LEGACY = [
    "Architecture Overview",
    "Component Responsibilities",
    "Cross-References",
]
NEW_SECTION_COUNT = 8


def _write_schema(tmp_path: Path, data: dict) -> Path:
    path = tmp_path / "repowiki" / "schema.yaml"
    path.parent.mkdir(parents=True)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return path


def _read_schema(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def _titles(value) -> list[str]:
    return [item if isinstance(item, str) else item["title"] for item in value]


def test_sync_adds_missing_keys_and_preserves_existing_values(tmp_path):
    path = _write_schema(
        tmp_path,
        {
            "lint": {"high_impact_threshold": 7},
            "page_types": {"module": {"required_sections": LEGACY}},
            "custom_top_level": {"keep": True},
        },
    )

    result = sync_schema_defaults(path.parent)

    assert result.status == "updated"
    assert "lint.documentation_depth" in result.added
    assert "lint.page_degeneration" in result.added
    assert "code_routing" not in result.added
    assert (
        "page_types.module.required_sections (legacy default; pass --upgrade-schema)"
        in result.preserved
    )

    schema = _read_schema(path)
    assert schema["lint"]["high_impact_threshold"] == 7
    assert schema["lint"]["documentation_depth"]["enabled"] is True
    assert schema["lint"]["page_degeneration"]["enabled"] is True
    assert _titles(schema["page_types"]["module"]["required_sections"]) == LEGACY
    assert schema["custom_top_level"] == {"keep": True}


def test_sync_upgrade_schema_replaces_only_known_legacy_sections(tmp_path):
    path = _write_schema(
        tmp_path,
        {
            "required_sections": LEGACY,
            "page_types": {"module": {"required_sections": LEGACY}},
        },
    )

    result = sync_schema_defaults(path.parent, upgrade_known_defaults=True)

    assert result.status == "updated"
    assert "required_sections" in result.upgraded
    assert "page_types.module.required_sections" in result.upgraded
    schema = _read_schema(path)
    assert len(schema["required_sections"]) == NEW_SECTION_COUNT
    assert len(schema["page_types"]["module"]["required_sections"]) == NEW_SECTION_COUNT


def test_sync_never_upgrades_custom_sections(tmp_path):
    custom = ["My Positioning", "My Architecture"]
    path = _write_schema(tmp_path, {"page_types": {"module": {"required_sections": custom}}})

    result = sync_schema_defaults(path.parent, upgrade_known_defaults=True)

    schema = _read_schema(path)
    assert _titles(schema["page_types"]["module"]["required_sections"]) == custom
    assert "page_types.module.required_sections" not in result.upgraded


def test_sync_dry_run_reports_preview_without_writing(tmp_path):
    path = _write_schema(tmp_path, {"lint": {"high_impact_threshold": 7}})
    before = path.read_bytes()

    result = sync_schema_defaults(path.parent, dry_run=True)

    assert result.status == "preview"
    assert result.added
    assert path.read_bytes() == before


def test_sync_is_idempotent(tmp_path):
    path = _write_schema(tmp_path, {"lint": {"high_impact_threshold": 7}})
    first = sync_schema_defaults(path.parent)
    assert first.status == "updated"
    after_first = path.read_bytes()

    second = sync_schema_defaults(path.parent)

    assert second.status == "unchanged"
    assert not second.changed
    assert path.read_bytes() == after_first


def test_sync_missing_and_invalid_schema_are_non_destructive(tmp_path):
    missing = sync_schema_defaults(tmp_path / "repowiki")
    assert missing.status == "missing"

    path = tmp_path / "repowiki" / "schema.yaml"
    path.parent.mkdir()
    path.write_text("lint: [unterminated", encoding="utf-8")
    before = path.read_bytes()

    invalid = sync_schema_defaults(path.parent)

    assert invalid.status == "invalid"
    assert invalid.warnings
    assert path.read_bytes() == before


def test_sync_fills_publish_conventions_without_leaking_internal_defaults(tmp_path):
    """S2-B：`codewiki setup` 补齐 conventions.publish，内部默认值不外泄。"""
    path = _write_schema(tmp_path, {"conventions": {"module_naming": "snake_case"}})

    result = sync_schema_defaults(path.parent)

    assert result.status == "updated"
    assert "conventions.publish" in result.added
    schema = _read_schema(path)
    assert schema["conventions"]["publish"] == {"mode": "enforce", "min_page_bytes": 200}
    # Existing values are user customization and must survive.
    assert schema["conventions"]["module_naming"] == "snake_case"
    assert "code_routing" not in schema
