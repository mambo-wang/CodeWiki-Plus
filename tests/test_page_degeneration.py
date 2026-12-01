"""页内退化检查的确定性回归测试。"""

import asyncio
import json
from pathlib import Path

import pytest
import yaml

from codewiki.mcp.session import SessionStore
from codewiki.mcp.tools.doc_writer import handle_edit_doc_file, handle_write_doc_file
from codewiki.mcp.tools.page_router import invalidate_schema_cache
from codewiki.mcp.tools.wiki_lint import _ALL_CHECKS, _check_page_degeneration, handle_lint_wiki
from codewiki.src.page_degeneration import inspect_page_degeneration


_PARAGRAPH = (
    "The parser validates incoming tokens before constructing the syntax tree. "
    "It preserves source locations and reports malformed input with a stable error code."
)


def _issues(content: str, schema=None, source_char_count=None):
    return inspect_page_degeneration(content, schema, source_char_count=source_char_count)


def _write_schema(output_dir: Path, schema: dict) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "schema.yaml").write_text(yaml.safe_dump(schema), encoding="utf-8")
    invalidate_schema_cache(output_dir)


def test_repeated_paragraph_reports_location_and_ratio():
    content = "# Parser\n\n" + "\n\n".join([_PARAGRAPH] * 3)

    issues = _issues(content)

    assert len(issues) == 1
    issue = issues[0]
    assert issue["kind"] == "repeated_paragraph"
    assert issue["severity"] == "warning"
    assert issue["line"] == 5
    assert issue["occurrences"] == 3
    assert issue["repeated_chars"] >= 200
    assert issue["ratio"] >= 0.05


def test_repeated_long_sentences_are_reported():
    sentence = (
        "The renderer receives a validated syntax tree and emits a layout with stable "
        "coordinates for every visible node in the graph."
    )
    content = "# Renderer\n\n" + " ".join([sentence] * 4)

    issues = _issues(content)

    assert [issue["kind"] for issue in issues] == ["repeated_sentence"]
    assert issues[0]["occurrences"] == 4
    assert issues[0]["repeated_chars"] >= 200


def test_repeated_short_lines_are_reported():
    line = "重复的短行不断出现并且没有新增事实"
    content = "# Loop\n\n" + "\n".join([line] * 24)

    issues = _issues(content)

    assert [issue["kind"] for issue in issues] == ["repeated_short_line"]
    assert issues[0]["occurrences"] == 24
    assert issues[0]["repeated_chars"] >= 200


def test_unpunctuated_loop_is_reported():
    content = "# Loop\n\n" + "重复的词组不断生成" * 300

    issues = _issues(content)

    assert [issue["kind"] for issue in issues] == ["looping_text"]
    assert issues[0]["repeated_chars"] >= 512


def test_punctuated_repetition_is_not_reported_as_unpunctuated_loop():
    content = "# Loop\n\n" + "重复的词组，不断生成。" * 300

    issues = _issues(content)

    assert not any(issue["kind"] == "looping_text" for issue in issues)


def test_frontmatter_code_tables_and_headings_are_ignored():
    repeated = "This repeated sentence is long enough to look like prose but appears only in ignored Markdown structures."
    content = (
        "---\n"
        f"description: {repeated}\n"
        f"summary: {repeated}\n"
        "---\n\n"
        f"# {repeated}\n\n"
        f"## {repeated}\n\n"
        "```text\n"
        f"{repeated}\n"
        f"{repeated}\n"
        f"{repeated}\n"
        "```\n\n"
        f"| {repeated} | {repeated} |\n"
        f"| {repeated} | {repeated} |\n\n"
        "The actual body describes one unique parser boundary and its validated failure mode."
    )

    assert _issues(content) == []


def test_legitimate_enumeration_does_not_report():
    lines = [
        f"- supported option number {index:02d} remains independently configurable"
        for index in range(30)
    ]
    content = "# Options\n\n" + "\n".join(lines)

    assert _issues(content) == []


def test_growth_requires_known_positive_source_length():
    content = "# Large\n\n" + "".join(chr(0x4E00 + index) for index in range(17000))

    assert not any(issue["kind"] == "abnormal_growth" for issue in _issues(content))
    assert not any(
        issue["kind"] == "abnormal_growth" for issue in _issues(content, source_char_count=0)
    )

    issues = _issues(content, source_char_count=1000)

    growth = [issue for issue in issues if issue["kind"] == "abnormal_growth"]
    assert len(growth) == 1
    assert growth[0]["source_chars"] == 1000
    assert growth[0]["output_chars"] > 16000
    assert not any(
        issue["kind"] == "abnormal_growth" for issue in _issues(content, source_char_count=10000)
    )


def test_check_can_be_disabled_and_severity_configured():
    content = "\n\n".join([_PARAGRAPH] * 3)
    schema = {"lint": {"page_degeneration": {"enabled": False, "severity": "error"}}}

    assert _issues(content, schema) == []

    schema["lint"]["page_degeneration"]["enabled"] = True
    issues = _issues(content, schema)
    assert issues
    assert {issue["severity"] for issue in issues} == {"error"}


def test_custom_repetition_threshold_is_respected():
    paragraph = "A short but meaningful paragraph with enough detail to repeat twice."
    content = "\n\n".join([paragraph, paragraph])
    schema = {
        "lint": {
            "page_degeneration": {
                "min_repeated_chars": 40,
                "paragraph_repeat_ratio": 0.1,
            }
        }
    }

    issues = _issues(content, schema)

    assert [issue["kind"] for issue in issues] == ["repeated_paragraph"]


def test_lint_handler_dispatches_page_degeneration(tmp_path: Path):
    output_dir = tmp_path / "repowiki"
    modules = output_dir / "wiki" / "modules"
    modules.mkdir(parents=True)
    (modules / "Loop.md").write_text("# Loop\n\n" + "\n\n".join([_PARAGRAPH] * 3), encoding="utf-8")

    result = json.loads(
        handle_lint_wiki(
            {"repo_path": str(tmp_path), "checks": ["page_degeneration"]},
            SessionStore(),
        )
    )

    assert "page_degeneration" in _ALL_CHECKS
    assert result["checks_run"] == ["page_degeneration"]
    assert result["total_issues"] == 1
    issue = result["issues"][0]
    assert issue["check"] == "page_degeneration"
    assert issue["file"] == "wiki/modules/Loop.md"
    assert issue["kind"] == "repeated_paragraph"


def test_lint_respects_custom_directory_and_disable_config(tmp_path: Path):
    output_dir = tmp_path / "repowiki"
    custom = output_dir / "custom-pages"
    custom.mkdir(parents=True)
    (custom / "Loop.md").write_text("# Loop\n\n" + "\n\n".join([_PARAGRAPH] * 3), encoding="utf-8")
    _write_schema(
        output_dir,
        {
            "page_types": {"module": {"directory": "custom-pages"}},
            "lint": {"page_degeneration": {"enabled": True, "severity": "info"}},
        },
    )

    issues = _check_page_degeneration(output_dir)
    assert len(issues) == 1
    assert issues[0]["file"] == "custom-pages/Loop.md"
    assert issues[0]["severity"] == "info"

    _write_schema(output_dir, {"lint": {"page_degeneration": {"enabled": False}}})
    assert _check_page_degeneration(output_dir) == []


def test_write_and_edit_return_non_blocking_page_warnings(tmp_path: Path):
    store = SessionStore()
    created = json.loads(
        asyncio.run(
            handle_write_doc_file(
                {
                    "repo_path": str(tmp_path),
                    "filename": "Loop.md",
                    "content": "# Loop\n\n" + "\n\n".join([_PARAGRAPH] * 3),
                    "source_char_count": 100,
                },
                store,
            )
        )
    )

    assert created["status"] == "created"
    warnings = [
        item for item in created["depth_warnings"] if item.get("check") == "page_degeneration"
    ]
    assert warnings
    assert warnings[0]["kind"] == "repeated_paragraph"

    edited = json.loads(
        asyncio.run(
            handle_edit_doc_file(
                {
                    "repo_path": str(tmp_path),
                    "filename": "Loop.md",
                    "command": "str_replace",
                    "old_string": "# Loop",
                    "new_string": "# Loop\n\n" + _PARAGRAPH,
                    "source_char_count": 100,
                },
                store,
            )
        )
    )

    assert edited["status"] == "edited"
    assert any(item.get("check") == "page_degeneration" for item in edited["depth_warnings"])

    undone = json.loads(
        asyncio.run(
            handle_edit_doc_file(
                {
                    "repo_path": str(tmp_path),
                    "filename": "Loop.md",
                    "command": "undo",
                    "source_char_count": 100,
                },
                store,
            )
        )
    )
    assert undone["status"] == "undone"
    assert any(item.get("check") == "page_degeneration" for item in undone["depth_warnings"])


def test_write_passes_known_source_length_to_growth_check(tmp_path: Path):
    content = "# Large\n\n" + "".join(chr(0x4E00 + index) for index in range(17000))
    store = SessionStore()

    result = json.loads(
        asyncio.run(
            handle_write_doc_file(
                {
                    "repo_path": str(tmp_path),
                    "filename": "Large.md",
                    "content": content,
                    "source_char_count": 1000,
                },
                store,
            )
        )
    )

    assert result["status"] == "created"
    growth = [
        item
        for item in result["depth_warnings"]
        if item.get("check") == "page_degeneration" and item.get("kind") == "abnormal_growth"
    ]
    assert len(growth) == 1
    assert growth[0]["source_chars"] == 1000


def test_write_page_warnings_respect_disable_config(tmp_path: Path):
    output_dir = tmp_path / "repowiki"
    _write_schema(output_dir, {"lint": {"page_degeneration": {"enabled": False}}})
    store = SessionStore()

    result = json.loads(
        asyncio.run(
            handle_write_doc_file(
                {
                    "repo_path": str(tmp_path),
                    "filename": "Loop.md",
                    "content": "# Loop\n\n" + "\n\n".join([_PARAGRAPH] * 3),
                },
                store,
            )
        )
    )

    assert result["status"] == "created"
    assert not any(
        item.get("check") == "page_degeneration" for item in result.get("depth_warnings", [])
    )


@pytest.mark.parametrize("tool_name", ["write_doc_file", "edit_doc_file"])
def test_write_tool_schemas_expose_source_char_count(tool_name):
    from codewiki.mcp.registry import REGISTRY

    schema = REGISTRY[tool_name].schema.inputSchema
    assert schema["properties"]["source_char_count"]["type"] == "integer"
    assert schema["properties"]["source_char_count"]["minimum"] == 1


def test_schema_defaults_and_templates_expose_page_degeneration():
    from codewiki.mcp.tools.schema_generator import _get_defaults

    expected = {
        "enabled": True,
        "severity": "warning",
        "min_repeated_chars": 200,
        "paragraph_repeat_ratio": 0.05,
        "sentence_repeat_ratio": 0.10,
        "short_line_repeat_ratio": 0.20,
        "short_line_min_occurrences": 9,
        "growth_min_chars": 16000,
        "growth_multiplier": 4,
    }
    templates = Path(__file__).resolve().parents[1] / "codewiki" / "templates"
    for name in ("schema.yaml", "schema.en.yaml"):
        schema = yaml.safe_load((templates / name).read_text(encoding="utf-8"))
        assert schema["lint"]["page_degeneration"] == expected
    assert _get_defaults()["lint"]["page_degeneration"] == expected
