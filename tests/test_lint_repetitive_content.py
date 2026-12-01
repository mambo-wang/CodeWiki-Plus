"""测试 lint_wiki 的正文重复内容检查。"""

import json
from pathlib import Path

import pytest

from codewiki.mcp.tools.wiki_lint import _check_repetitive_content, handle_lint_wiki


_REPEATED_BODY = (
    "## Overview\n\n"
    "This module validates incoming requests before dispatching work to the service layer. "
    "It records the validation outcome, preserves the original request identifier, and returns "
    "a structured response to the caller. Errors are handled at the boundary so internal "
    "implementation details do not leak through the public interface.\n\n"
    "## Details\n\n"
    "The processing pipeline checks required fields, normalizes values, and applies the same "
    "ordering rules for every request. Tests cover valid input, malformed input, and dependency "
    "failures. The module keeps its helpers small and documents each boundary condition so "
    "future changes can be reviewed against the existing behavior.\n"
)


def _write_page(output_dir: Path, relative_path: str, title: str, body: str) -> None:
    path = output_dir / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# {title}\n\n{body}", encoding="utf-8")


def _write_repeated_pair(tmp_path: Path) -> Path:
    output_dir = tmp_path / "repowiki"
    _write_page(output_dir, "wiki/modules/Alpha.md", "Alpha", _REPEATED_BODY)
    _write_page(output_dir, "wiki/modules/Beta.md", "Beta", _REPEATED_BODY)
    return output_dir


def test_reports_high_body_similarity_with_shared_heading_evidence(tmp_path):
    output_dir = _write_repeated_pair(tmp_path)

    issues = _check_repetitive_content(output_dir)

    assert len(issues) == 1
    issue = issues[0]
    assert issue["check"] == "repetitive_content"
    assert issue["severity"] == "warning"
    assert issue["file"] == "wiki/modules/Alpha.md"
    assert issue["line"] == 1
    assert issue["similar_file"] == "wiki/modules/Beta.md"
    assert issue["similarity"] == 1.0
    assert f"{issue['similarity']:.4f}" in issue["message"]
    assert issue["shared_headings"] == ["Overview", "Details"]
    assert "合并重复段落" in issue["suggestion"]
    assert "无信息量的样板" in issue["suggestion"]


def test_shared_heading_skeleton_alone_does_not_report(tmp_path):
    output_dir = tmp_path / "repowiki"
    _write_page(
        output_dir,
        "wiki/modules/Parser.md",
        "Parser",
        "## Input\n\n"
        + ("The parser tokenizes source text and validates every delimiter. " * 6)
        + "\n## Output\n\n"
        + ("It emits a syntax tree with stable source locations. " * 6),
    )
    _write_page(
        output_dir,
        "wiki/modules/Renderer.md",
        "Renderer",
        "## Input\n\n"
        + ("The renderer receives layout coordinates from the graph engine. " * 6)
        + "\n## Output\n\n"
        + ("It paints vector shapes with accessible color contrast. " * 6),
    )

    assert _check_repetitive_content(output_dir) == []


@pytest.mark.parametrize(
    "derived_name", ["index.md", "log.md", "log-2026-11.md", "reading-guide.md"]
)
def test_derived_navigation_pages_do_not_report(tmp_path, derived_name):
    output_dir = tmp_path / "repowiki"
    _write_page(output_dir, "wiki/modules/Alpha.md", "Alpha", _REPEATED_BODY)
    _write_page(output_dir, f"wiki/{derived_name}", "Derived navigation", _REPEATED_BODY)

    assert _check_repetitive_content(output_dir) == []


def test_short_body_does_not_report_even_with_large_frontmatter(tmp_path):
    output_dir = tmp_path / "repowiki"
    modules = output_dir / "wiki" / "modules"
    modules.mkdir(parents=True)
    frontmatter = "---\ntype: Module\ndescription: " + "metadata " * 40 + "\n---\n\n"
    for name in ("Alpha", "Beta"):
        (modules / f"{name}.md").write_text(
            frontmatter + f"# {name}\n\n## Overview\n\nShort body.", encoding="utf-8"
        )

    assert _check_repetitive_content(output_dir) == []


def test_handler_runs_selected_repetitive_content_check(tmp_path):
    _write_repeated_pair(tmp_path)

    result = json.loads(
        handle_lint_wiki(
            {"repo_path": str(tmp_path), "checks": ["repetitive_content"]},
            None,
        )
    )

    assert result["checks_run"] == ["repetitive_content"]
    assert result["total_issues"] == 1
    assert result["issues"][0]["check"] == "repetitive_content"
    assert result["issues"][0]["similar_file"] == "wiki/modules/Beta.md"
