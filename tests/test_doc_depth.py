"""通用文档深度契约、写后自检与 lint 的回归测试。"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest
import yaml

from codewiki.mcp.session import SessionStore
from codewiki.mcp.tools.doc_writer import handle_edit_doc_file, handle_write_doc_file
from codewiki.mcp.tools.wiki_lint import _check_documentation_depth, handle_lint_wiki
from codewiki.src.doc_depth import (
    DEFAULT_LEAF_SECTIONS,
    _blank_fenced_blocks,
    documentation_depth_settings,
    effective_required_sections,
    inspect_document,
    render_depth_contract,
    resolve_required_sections,
)


def _valid_page() -> str:
    return "\n".join(
        [
            "---",
            "type: Module",
            "title: Parser",
            "---",
            "",
            "# Parser",
            "",
            "## Positioning and Boundaries",
            "Parses source text and does not execute it.",
            "",
            "## Component Responsibilities",
            "Parser.parse builds the syntax tree.",
            "",
            "## Architecture and Data Flow",
            "Input text flows through the lexer into the parser.",
            "",
            "## Key Call Chains",
            "Parser.parse calls Lexer.scan at src/parser.py:10-20.",
            "",
            "## Detailed Implementation",
            "Parser.parse advances the cursor in src/parser.py:10-20.",
            "",
            "## Constraints and Failure Modes",
            "Parser.parse raises ParseError for malformed input at src/parser.py:21-25.",
            "",
            "## Testing and Validation",
            "tests/test_parser.py::test_parse_valid covers successful parsing.",
            "",
            "## Dependencies and Known Limitations",
            "Depends on the lexer and supports UTF-8 input only.",
        ]
    )


def test_schema_templates_and_generator_defaults_are_deep():
    from codewiki.mcp.tools.schema_generator import _get_defaults

    template_dir = Path(__file__).resolve().parents[1] / "codewiki" / "templates"
    for name in ("schema.yaml", "schema.en.yaml"):
        schema = yaml.safe_load((template_dir / name).read_text(encoding="utf-8"))
        titles = schema["page_types"]["module"]["required_sections"]
        assert titles == [section.title for section in DEFAULT_LEAF_SECTIONS]
        assert schema["lint"]["documentation_depth"] == {
            "enabled": True,
            "severity": "warning",
        }

    defaults = _get_defaults()
    default_sections = defaults["page_types"]["module"]["required_sections"]
    default_titles = [
        item["title"] if isinstance(item, dict) else item for item in default_sections
    ]
    assert default_titles == [section.title for section in DEFAULT_LEAF_SECTIONS]
    assert defaults["lint"]["documentation_depth"]["severity"] == "warning"


def test_legacy_prompt_formatters_accept_depth_contract():
    from codewiki.src.be.prompt_template import format_leaf_system_prompt, format_system_prompt

    assert "Documentation depth contract" in format_system_prompt("Demo")
    assert "Documentation depth contract" in format_leaf_system_prompt("Demo")


def test_default_contract_has_eight_sections_and_evidence_rules():
    sections = effective_required_sections(None)

    assert [section.key for section in sections] == [
        section.key for section in DEFAULT_LEAF_SECTIONS
    ]
    contract = render_depth_contract()
    assert "not line count" in contract
    assert "repo://" not in contract  # 契约不绑定具体仓库路径
    assert "source path + symbol + line range" in contract
    assert "[candidate]" in contract


def test_schema_precedence_and_explicit_empty_list():
    schema = {
        "required_sections": ["Legacy"],
        "page_types": {"module": {"required_sections": ["Project Depth"]}},
    }
    assert [section.title for section in resolve_required_sections(schema)] == ["Project Depth"]
    assert [
        section.title for section in resolve_required_sections({"required_sections": ["Legacy"]})
    ] == ["Legacy"]
    assert resolve_required_sections({"page_types": {"module": {"required_sections": []}}}) == []
    assert effective_required_sections({"required_sections": []}) == []


def test_scalar_schema_falls_back_to_builtin_defaults(tmp_path: Path):
    from codewiki.mcp.tools.page_router import invalidate_schema_cache, load_schema

    output_dir = tmp_path / "repowiki"
    output_dir.mkdir()
    (output_dir / "schema.yaml").write_text("scalar-schema\n", encoding="utf-8")
    invalidate_schema_cache(output_dir)

    assert load_schema(output_dir) == {}
    with pytest.raises(ValueError, match="Schema root must be a mapping"):
        load_schema(output_dir, strict=True)
    assert documentation_depth_settings("scalar-schema") == (True, "warning")
    assert effective_required_sections("scalar-schema") == list(DEFAULT_LEAF_SECTIONS)


def test_inspect_document_accepts_complete_page():
    assert inspect_document(_valid_page()) == []


def test_inspect_document_reports_missing_and_empty_sections():
    content = (
        "---\ntype: Module\n---\n\n## Detailed Implementation\n\n## Testing and Validation\n\n"
    )

    issues = inspect_document(content)

    messages = [issue["message"] for issue in issues]
    assert any("Missing required section: Positioning and Boundaries" in msg for msg in messages)
    assert any("Required section is empty: Detailed Implementation" in msg for msg in messages)
    assert any("Required section is empty: Testing and Validation" in msg for msg in messages)


def test_inspect_document_requires_source_and_test_evidence():
    content = (
        _valid_page()
        .replace(
            "Parser.parse calls Lexer.scan at src/parser.py:10-20.",
            "Parser.parse calls Lexer.scan.",
        )
        .replace(
            "tests/test_parser.py::test_parse_valid covers successful parsing.",
            "Parsing is fully validated.",
        )
    )

    messages = [issue["message"] for issue in inspect_document(content)]

    assert any("lacks a source line range" in msg for msg in messages)
    assert any("without test evidence" in msg for msg in messages)


def test_inspect_document_accepts_explicit_evidence_gaps():
    content = (
        _valid_page()
        .replace(
            "Parser.parse calls Lexer.scan at src/parser.py:10-20.",
            "Parser.parse calls Lexer.scan; line numbers unavailable.",
        )
        .replace(
            "tests/test_parser.py::test_parse_valid covers successful parsing.",
            "This path is not covered by tests.",
        )
    )

    assert inspect_document(content) == []


def test_inspect_document_supports_chinese_aliases_and_custom_sections():
    schema = {
        "page_types": {
            "module": {"required_sections": ["模块定位", "详细实现", "测试与验证", "项目特有章节"]}
        }
    }
    content = (
        "## 模块定位\n\n职责明确。\n\n"
        "## 详细实现\n\n调用入口 Demo.run 见 src/a.py:1-2。\n\n"
        "## 测试与验证\n\ntests/test_a.py::test_a 覆盖。\n\n"
        "## 项目特有章节\n\n包含项目事实。\n"
    )

    assert inspect_document(content, schema) == []


def test_inspect_document_ignores_fenced_headings():
    content = _valid_page().replace(
        "## Positioning and Boundaries\nParses source text and does not execute it.",
        "## Positioning and Boundaries\nParses source text and does not execute it.\n\n"
        "```markdown\n## Testing and Validation\n```",
    )

    assert inspect_document(content) == []


def test_fenced_blocks_require_matching_fence_type():
    visible = _blank_fenced_blocks("```markdown\n## Hidden\n~~~\n## Still Hidden\n")

    assert "## Hidden" not in visible
    assert "## Still Hidden" not in visible


def test_inspect_document_treats_subheading_only_section_as_empty():
    content = _valid_page().replace(
        "## Positioning and Boundaries\nParses source text and does not execute it.",
        "## Positioning and Boundaries\n### Child\n",
    )

    messages = [issue["message"] for issue in inspect_document(content)]

    assert any("Required section is empty: Positioning and Boundaries" in msg for msg in messages)


def test_inspect_document_requires_symbol_with_source_range():
    content = _valid_page().replace(
        "Parser.parse calls Lexer.scan at src/parser.py:10-20.",
        "See e.g. src/parser.py:10-20.",
    )

    messages = [issue["message"] for issue in inspect_document(content)]

    assert any("without a symbol" in msg for msg in messages)


def test_inspect_document_skips_section_names_for_other_languages():
    content = "---\ntype: Module\nlanguage: fr\n---\n\n## Contexte\n\nContenu réel."

    assert inspect_document(content) == []


def test_depth_lint_uses_custom_directory_and_can_be_disabled(tmp_path: Path):
    output_dir = tmp_path / "repowiki"
    module_dir = output_dir / "custom-modules"
    module_dir.mkdir(parents=True)
    (module_dir / "Thin.md").write_text("# Thin\n\n## Overview\n\nShort.", encoding="utf-8")
    schema = {
        "page_types": {"module": {"directory": "custom-modules"}},
        "lint": {"documentation_depth": {"enabled": True, "severity": "warning"}},
    }
    (output_dir / "schema.yaml").write_text(yaml.safe_dump(schema), encoding="utf-8")

    issues = _check_documentation_depth(output_dir)
    assert issues
    assert all(issue["file"] == "custom-modules/Thin.md" for issue in issues)
    assert all(issue["check"] == "documentation_depth" for issue in issues)

    schema["lint"]["documentation_depth"]["enabled"] = False
    (output_dir / "schema.yaml").write_text(yaml.safe_dump(schema), encoding="utf-8")
    from codewiki.mcp.tools.page_router import invalidate_schema_cache

    invalidate_schema_cache(output_dir)
    assert _check_documentation_depth(output_dir) == []


def test_depth_lint_handler_dispatch(tmp_path: Path):
    modules = tmp_path / "repowiki" / "wiki" / "modules"
    modules.mkdir(parents=True)
    (modules / "Thin.md").write_text("# Thin\n", encoding="utf-8")

    result = json.loads(
        handle_lint_wiki(
            {"repo_path": str(tmp_path), "checks": ["documentation_depth"]},
            SessionStore(),
        )
    )

    assert result["checks_run"] == ["documentation_depth"]
    assert result["total_issues"] == len(DEFAULT_LEAF_SECTIONS)
    assert {issue["check"] for issue in result["issues"]} == {"documentation_depth"}


def test_write_edit_and_undo_return_non_blocking_depth_warnings(tmp_path: Path):
    store = SessionStore()
    created = json.loads(
        asyncio.run(
            handle_write_doc_file(
                {"repo_path": str(tmp_path), "filename": "Thin.md", "content": "# Thin\n"},
                store,
            )
        )
    )
    assert created["status"] == "created"
    assert created["depth_warnings"]

    edited = json.loads(
        asyncio.run(
            handle_edit_doc_file(
                {
                    "repo_path": str(tmp_path),
                    "filename": "Thin.md",
                    "command": "str_replace",
                    "old_string": "# Thin",
                    "new_string": "# Thin\n\nBody.",
                },
                store,
            )
        )
    )
    assert edited["status"] == "edited"
    assert edited["depth_warnings"]

    undone = json.loads(
        asyncio.run(
            handle_edit_doc_file(
                {"repo_path": str(tmp_path), "filename": "Thin.md", "command": "undo"},
                store,
            )
        )
    )
    assert undone["status"] == "undone"
    assert undone["depth_warnings"]

    output_dir = tmp_path / "repowiki"
    from codewiki.mcp.tools.page_router import invalidate_schema_cache

    schema = {"lint": {"documentation_depth": {"enabled": False, "severity": "error"}}}
    (output_dir / "schema.yaml").write_text(yaml.safe_dump(schema), encoding="utf-8")
    invalidate_schema_cache(output_dir)
    disabled = json.loads(
        asyncio.run(
            handle_write_doc_file(
                {
                    "repo_path": str(tmp_path),
                    "filename": "Disabled.md",
                    "content": "# Disabled\n",
                },
                store,
            )
        )
    )
    assert disabled["status"] == "created"
    assert "depth_warnings" not in disabled

    schema["lint"]["documentation_depth"]["enabled"] = True
    (output_dir / "schema.yaml").write_text(yaml.safe_dump(schema), encoding="utf-8")
    invalidate_schema_cache(output_dir)
    configured = json.loads(
        asyncio.run(
            handle_write_doc_file(
                {
                    "repo_path": str(tmp_path),
                    "filename": "Configured.md",
                    "content": "# Configured\n",
                },
                store,
            )
        )
    )
    assert configured["depth_warnings"]
    assert {warning["severity"] for warning in configured["depth_warnings"]} == {"error"}


def test_legacy_root_agent_loads_project_depth_contract(tmp_path: Path, monkeypatch):
    from codewiki.src.be import pydantic_ai_backend
    from codewiki.src.config import Config

    repo = tmp_path / "repo"
    repo.mkdir()
    docs = tmp_path / "repowiki"
    (docs / ".meta").mkdir(parents=True)
    (docs / ".meta" / "module_tree.json").write_text("{}", encoding="utf-8")
    (docs / "schema.yaml").write_text(
        yaml.safe_dump(
            {"page_types": {"module": {"required_sections": ["项目专属章节"]}}},
            allow_unicode=True,
        ),
        encoding="utf-8",
    )
    captured = {}

    class FakeAgent:
        def __init__(self, *args, **kwargs):
            captured["system"] = kwargs["system_prompt"]

        async def run(self, prompt, **kwargs):
            captured["user"] = prompt

    monkeypatch.setattr(pydantic_ai_backend, "Agent", FakeAgent)
    config = Config(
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
    backend = object.__new__(pydantic_ai_backend.PydanticAIBackend)
    backend._config = config
    backend._custom_instructions = ""
    backend._fallback_models = None

    asyncio.run(backend.run_module_agent("Demo", {}, [], ["Demo"], str(docs)))

    assert "Positioning and Boundaries" in captured["system"]
    assert "项目专属章节" not in captured["system"]
    assert "项目专属章节" in captured["user"]
    assert "PROJECT_SCHEMA_CONSTRAINTS" in captured["user"]
