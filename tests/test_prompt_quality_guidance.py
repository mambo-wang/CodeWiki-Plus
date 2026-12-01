"""提示词分层、行数约束移除与生成工作流的回归测试。"""

import json
from pathlib import Path

import yaml

from codewiki.mcp.prompts import _prompt_generate_wiki, _prompt_init_wiki
from codewiki.mcp.tools.prompt_server import _build_schema_constraints, handle_get_prompt
from codewiki.mcp.session import SessionStore
from codewiki.src.doc_depth import render_depth_contract


def test_schema_constraints_drop_line_floor_and_keep_project_sections(tmp_path: Path):
    (tmp_path / "schema.yaml").write_text(
        yaml.safe_dump(
            {
                "conventions": {
                    "min_leaf_doc_lines": 200,
                    "max_overview_doc_lines": 1000,
                    "okf_frontmatter": True,
                },
                "required_sections": ["Architecture Overview"],
            },
            allow_unicode=True,
        ),
        encoding="utf-8",
    )

    text = _build_schema_constraints(str(tmp_path))

    assert "min 200 lines" not in text
    assert "max 1000 lines" in text
    assert "Architecture Overview" in text
    assert "not line count" in render_depth_contract()


def test_schema_constraints_without_schema_are_empty(tmp_path: Path):
    assert _build_schema_constraints(str(tmp_path)) == ""


def test_init_wiki_prompt_does_not_recommend_minimum_line_count():
    text = _prompt_init_wiki({"repo_path": "."})

    assert "最小行数" not in text
    assert "overview 行数上限" in text


def test_prompt_separates_generic_contract_and_project_schema(tmp_path: Path):
    output_dir = tmp_path / "repowiki"
    output_dir.mkdir()
    (output_dir / "schema.yaml").write_text(
        yaml.safe_dump(
            {
                "page_types": {"module": {"required_sections": ["项目章节"]}},
                "doc_types": {"default": "custom", "types": {"custom": {"module": "项目提示"}}},
            },
            allow_unicode=True,
        ),
        encoding="utf-8",
    )
    variables = {"module_name": "Demo", "custom_instructions": "调用方覆盖"}

    def _content(prompt_type: str) -> str:
        result = json.loads(
            handle_get_prompt(
                {"prompt_type": prompt_type, "repo_path": str(tmp_path), "variables": variables},
                SessionStore(),
            )
        )
        return result.get("content") or Path(result["file"]).read_text(encoding="utf-8")

    system = _content("system_leaf")
    user = _content("user")

    assert "Documentation depth contract" in system
    assert "custom_instructions override project schema constraints" in system
    assert "Positioning and Boundaries" in system
    assert "项目章节" not in system
    assert "调用方覆盖" in system
    assert "PROJECT_SCHEMA_CONSTRAINTS" in user
    assert "项目章节" in user
    assert "调用方覆盖" not in user
    assert "项目提示" not in user  # 调用方 custom_instructions 优先于 doc_type hint


def test_generate_wiki_prompt_loads_system_contract_without_line_floor():
    text = _prompt_generate_wiki({"repo_path": "."})

    assert 'prompt_type="system_leaf"' in text
    assert 'prompt_type="user"' in text
    assert "200-500 行" not in text
    assert "不设行数下限" in text
    assert "每个叶模块至少 1 个 Mermaid 图" not in text
