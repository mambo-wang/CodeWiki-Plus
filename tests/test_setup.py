"""Tests for the `setup` CLI command（三段式一键装机，2026-10-20 设计定案）。"""

import json
import os
import shutil
from pathlib import Path

import pytest
import yaml  # type: ignore[import-untyped]
from click.testing import CliRunner

from codewiki.cli.commands.setup import setup
from codewiki.cli.utils.skill_sync import _STATIC_SKILL_NAMES
from codewiki.mcp import i18n
from codewiki.mcp.prompts import _PROMPT_REGISTRY
from codewiki.mcp.tools import workspace_bootstrap as wb
from codewiki.utils.workspace_setup import workspace_config_path

SKILL_COUNT = len(_PROMPT_REGISTRY) + len(_STATIC_SKILL_NAMES)

# README 手工配置口径的 server 配置块（_build_server_config 无 lang 形态；
# 解释器按平台快照，对齐 hooks 的 python/python3 平台口径）
EXPECTED_SERVER = {
    "command": "python" if os.name == "nt" else "python3",
    "args": ["-m", "codewiki.mcp.server"],
    "maxOutputLength": 500000,
    "timeout": 36000000,
    "disabled": False,
}


@pytest.fixture(autouse=True)
def _fix_lang(monkeypatch):
    """固定语言：屏蔽 init_lang 的环境重读，测试用显式参数控制。"""
    monkeypatch.setattr(i18n, "init_lang", lambda: None)
    yield
    i18n.set_lang("zh")


def _read_mcp_json(repo):
    return json.loads((repo / ".mcp.json").read_text(encoding="utf-8"))


def _write_project_schema(repo: Path, data: dict) -> Path:
    path = repo / "repowiki" / "schema.yaml"
    path.parent.mkdir(parents=True)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return path


def _section_titles(value) -> list[str]:
    return [item if isinstance(item, str) else item["title"] for item in value]


# ---------------------------------------------------------------------------
# 三段全跑（无 IDE 目录：hook 段 SKIP 不算失败）
# ---------------------------------------------------------------------------


def test_setup_fresh_repo_no_ide(tmp_path):
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "SKIP: no IDE config dir detected" in result.output

    # .mcp.json 创建，无 env 块（未传 --lang）
    server = _read_mcp_json(tmp_path)["mcpServers"]["codewiki"]
    assert server == EXPECTED_SERVER

    # skill 段兜底写 .trae/skills/，含静态资产 codewiki-setup
    skills_dir = tmp_path / ".trae" / "skills"
    dirs = {d.name for d in skills_dir.iterdir() if d.is_dir()}
    assert len(dirs) == SKILL_COUNT
    assert "codewiki-setup" in dirs
    assert "codewiki-init-wiki" in dirs


def test_setup_nonexistent_repo_path_fails_fast(tmp_path):
    target = tmp_path / "typo-path"
    result = CliRunner().invoke(setup, ["--repo-path", str(target)])
    assert result.exit_code != 0
    assert "不存在" in result.output
    assert not target.exists()


def test_setup_lang_en_injects_env_and_english_skills(tmp_path):
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path), "--lang", "en"])
    assert result.exit_code == 0, result.output

    server = _read_mcp_json(tmp_path)["mcpServers"]["codewiki"]
    assert server["env"] == {"CODEWIKI_LANG": "en"}

    content = (tmp_path / ".trae" / "skills" / "codewiki-setup" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "pip install --upgrade codewiki-plus" in content
    assert "一键" not in content


def test_setup_lang_zh_no_env_but_chinese_skills(tmp_path):
    """--lang 显式传 zh：env 注入 CODEWIKI_LANG=zh；不传才没有 env 块。"""
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path), "--lang", "zh"])
    assert result.exit_code == 0, result.output
    server = _read_mcp_json(tmp_path)["mcpServers"]["codewiki"]
    assert server["env"] == {"CODEWIKI_LANG": "zh"}


# ---------------------------------------------------------------------------
# .mcp.json 合并语义
# ---------------------------------------------------------------------------


def test_setup_mcp_json_merge_preserves_others(tmp_path):
    existing = {
        "otherTopLevel": True,
        "mcpServers": {
            "other-server": {"command": "foo"},
            "codewiki": {"command": "stale", "args": ["old"]},
        },
    }
    original = json.dumps(existing)
    (tmp_path / ".mcp.json").write_text(original, encoding="utf-8")

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code != 0
    assert "--force" in result.output
    assert (tmp_path / ".mcp.json").read_text(encoding="utf-8") == original

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path), "--force"])
    assert result.exit_code == 0, result.output
    data = _read_mcp_json(tmp_path)
    assert data["otherTopLevel"] is True
    assert data["mcpServers"]["other-server"] == {"command": "foo"}
    assert data["mcpServers"]["codewiki"] == EXPECTED_SERVER


def test_setup_mcp_json_invalid_json_hard_fails(tmp_path):
    (tmp_path / ".mcp.json").write_text("{ not json", encoding="utf-8")
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code != 0
    assert "mcp" in result.output
    # 非法 JSON 不被改写
    assert (tmp_path / ".mcp.json").read_text(encoding="utf-8") == "{ not json"
    # skill 段不受 mcp 段失败影响，仍成功
    assert (tmp_path / ".trae" / "skills" / "codewiki-setup" / "SKILL.md").is_file()


def test_setup_schema_sync_adds_missing_but_preserves_legacy_sections(tmp_path):
    legacy = ["Architecture Overview", "Component Responsibilities", "Cross-References"]
    path = _write_project_schema(
        tmp_path,
        {
            "lint": {"high_impact_threshold": 7},
            "page_types": {"module": {"required_sections": legacy}},
        },
    )

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])

    assert result.exit_code == 0, result.output
    assert "[schema]" in result.output
    assert "[updated]" in result.output
    schema = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert schema["lint"]["high_impact_threshold"] == 7
    assert schema["lint"]["documentation_depth"]["enabled"] is True
    assert schema["lint"]["page_degeneration"]["enabled"] is True
    assert _section_titles(schema["page_types"]["module"]["required_sections"]) == legacy


def test_setup_upgrade_schema_flag_replaces_known_legacy_sections(tmp_path):
    legacy = ["Architecture Overview", "Component Responsibilities", "Cross-References"]
    path = _write_project_schema(
        tmp_path,
        {"page_types": {"module": {"required_sections": legacy}}},
    )

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path), "--upgrade-schema"])

    assert result.exit_code == 0, result.output
    schema = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert len(schema["page_types"]["module"]["required_sections"]) == 8


def test_setup_invalid_schema_fails_without_rewriting(tmp_path):
    path = tmp_path / "repowiki" / "schema.yaml"
    path.parent.mkdir()
    path.write_text("lint: [unterminated", encoding="utf-8")

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])

    assert result.exit_code != 0
    assert "schema" in result.output
    assert path.read_text(encoding="utf-8") == "lint: [unterminated"


# ---------------------------------------------------------------------------
# dry-run：.mcp.json 不写盘，hook/skill 段只打计划
# ---------------------------------------------------------------------------


def test_setup_dry_run_writes_nothing(tmp_path):
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path), "--dry-run"])
    assert result.exit_code == 0, result.output
    assert "[plan] install-hooks" in result.output
    assert "preview" in result.output
    assert not (tmp_path / ".mcp.json").exists()
    assert not (tmp_path / ".trae").exists()


# ---------------------------------------------------------------------------
# --ide 显式指定
# ---------------------------------------------------------------------------


def test_setup_explicit_ide_wires_hooks_and_skills(tmp_path):
    (tmp_path / ".trae").mkdir()
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path), "--ide", "trae"])
    assert result.exit_code == 0, result.output
    assert "[wired] trae" in result.output
    # hook 段真接线：hooks.json 落盘
    assert (tmp_path / ".trae" / "hooks.json").is_file()
    # skill 段只写 .trae
    assert (tmp_path / ".trae" / "skills" / "codewiki-setup" / "SKILL.md").is_file()


def test_setup_explicit_ide_creates_missing_dir(tmp_path):
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path), "--ide", "trae"])
    assert result.exit_code == 0, result.output
    assert "[wired] trae" in result.output
    assert (tmp_path / ".trae" / "hooks.json").is_file()
    assert (tmp_path / ".mcp.json").is_file()
    assert (tmp_path / ".trae" / "skills" / "codewiki-setup" / "SKILL.md").is_file()


def test_setup_capture_off_passthrough(tmp_path):
    (tmp_path / ".trae").mkdir()
    result = CliRunner().invoke(
        setup, ["--repo-path", str(tmp_path), "--ide", "trae", "--capture", "off"]
    )
    assert result.exit_code == 0, result.output
    hooks_json = (tmp_path / ".trae" / "hooks.json").read_text(encoding="utf-8")
    assert "capture_session_end" not in hooks_json


# ---------------------------------------------------------------------------
# Persistent mode/layout intent and multi-repo setup
# ---------------------------------------------------------------------------


def _read_setup(repo: Path) -> dict:
    return json.loads(workspace_config_path(repo).read_text(encoding="utf-8"))["setup"]


def test_setup_mode_is_persisted_and_cannot_switch(tmp_path):
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path), "--workspace-only"])
    assert result.exit_code != 0  # workspace-only is multi-only

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert _read_setup(tmp_path)["mode"] == "single"

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path), "--mode", "multi"])
    assert result.exit_code != 0
    assert "refusing to switch" in result.output
    assert _read_setup(tmp_path)["mode"] == "single"


def test_multi_setup_defaults_to_centralized_and_is_idempotent(tmp_path):
    args = ["--repo-path", str(tmp_path), "--mode", "multi", "--workspace-only"]
    result = CliRunner().invoke(setup, args)
    assert result.exit_code == 0, result.output
    config = json.loads(workspace_config_path(tmp_path).read_text(encoding="utf-8"))
    assert config["wiki_layout"] == "centralized"
    assert config["setup"]["mode"] == "multi"
    assert (tmp_path / ".git").is_dir()
    assert not (tmp_path / ".mcp.json").exists()
    assert not (tmp_path / ".trae").exists()

    tracked = [
        workspace_config_path(tmp_path),
        tmp_path / "bootstrap.sh",
        tmp_path / "bootstrap.ps1",
        tmp_path / ".gitignore",
        tmp_path / "AGENTS.md",
    ]
    before = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in tracked}
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path), "--workspace-only"])
    assert result.exit_code == 0, result.output
    assert _read_setup(tmp_path)["mode"] == "multi"
    for path, (content, mtime) in before.items():
        assert path.read_bytes() == content
        assert path.stat().st_mtime_ns == mtime


def test_legacy_multi_without_config_keeps_colocated_layout(tmp_path):
    assert (
        json.loads(
            wb.handle_init_workspace({"workspace_path": str(tmp_path), "layout": "colocated"})
        )["status"]
        == "ok"
    )
    workspace_config_path(tmp_path).unlink()

    result = CliRunner().invoke(
        setup, ["--repo-path", str(tmp_path), "--mode", "multi", "--workspace-only"]
    )
    assert result.exit_code == 0, result.output
    config = json.loads(workspace_config_path(tmp_path).read_text(encoding="utf-8"))
    assert config["wiki_layout"] == "colocated"
    assert config["setup"]["mode"] == "multi"


def test_multi_setup_refuses_nonempty_single_repo(tmp_path):
    (tmp_path / "README.md").write_text("existing project\n", encoding="utf-8")
    result = CliRunner().invoke(
        setup, ["--repo-path", str(tmp_path), "--mode", "multi", "--workspace-only"]
    )
    assert result.exit_code != 0
    assert "empty workspace root" in result.output
    assert not workspace_config_path(tmp_path).exists()
    assert not (tmp_path / "bootstrap.sh").exists()


def test_multi_setup_refuses_layout_switch(tmp_path):
    result = CliRunner().invoke(
        setup,
        [
            "--repo-path",
            str(tmp_path),
            "--mode",
            "multi",
            "--layout",
            "colocated",
            "--workspace-only",
        ],
    )
    assert result.exit_code == 0, result.output
    result = CliRunner().invoke(
        setup,
        [
            "--repo-path",
            str(tmp_path),
            "--mode",
            "multi",
            "--layout",
            "centralized",
            "--workspace-only",
        ],
    )
    assert result.exit_code != 0
    assert "refusing to switch" in result.output


def test_multi_dry_run_writes_nothing_and_redacts_urls(tmp_path):
    result = CliRunner().invoke(
        setup,
        [
            "--repo-path",
            str(tmp_path),
            "--mode",
            "multi",
            "--workspace-only",
            "--dry-run",
            "--repo",
            "https://user:secret@example.com/org/repo.git?token=abc",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "user:secret" not in result.output
    assert "token=abc" not in result.output
    assert "***" in result.output
    assert list(tmp_path.iterdir()) == []


def test_new_workspace_member_setup_clones_registered_repos(tmp_path, monkeypatch):
    calls = []

    def fake_clone(workspace, name, url, timeout, *, update=False):
        calls.append((name, url, update))
        return {"status": "ok", "detail": "cloned"}

    monkeypatch.setattr(wb, "_clone_repo", fake_clone)
    result = CliRunner().invoke(
        setup,
        [
            "--repo-path",
            str(tmp_path),
            "--mode",
            "multi",
            "--workspace-only",
            "--repo",
            "https://example.com/org/repo.git",
        ],
    )
    assert result.exit_code == 0, result.output

    teammate = tmp_path.parent / f"{tmp_path.name}-teammate"
    shutil.copytree(tmp_path, teammate, ignore=shutil.ignore_patterns(".git"))
    calls.clear()
    result = CliRunner().invoke(setup, ["--repo-path", str(teammate), "--workspace-only"])
    assert result.exit_code == 0, result.output
    assert calls == [("repo", "https://example.com/org/repo.git", False)]


def test_failed_clone_can_be_retried_without_reregistering(tmp_path, monkeypatch):
    attempts = []

    def flaky_clone(workspace, name, url, timeout, *, update=False):
        attempts.append(name)
        if len(attempts) == 1:
            return {"status": "error", "detail": "network unavailable"}
        return {"status": "ok", "detail": "cloned"}

    monkeypatch.setattr(wb, "_clone_repo", flaky_clone)
    result = CliRunner().invoke(
        setup,
        [
            "--repo-path",
            str(tmp_path),
            "--mode",
            "multi",
            "--workspace-only",
            "--repo",
            "https://example.com/org/repo.git",
        ],
    )
    assert result.exit_code != 0
    assert "network unavailable" in result.output
    assert '["repo"]="https://example.com/org/repo.git"' in (tmp_path / "bootstrap.sh").read_text(
        encoding="utf-8"
    )

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path), "--workspace-only"])
    assert result.exit_code == 0, result.output
    assert attempts == ["repo", "repo"]


def test_setup_preserves_unknown_config_fields(tmp_path):
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code == 0, result.output
    path = workspace_config_path(tmp_path)
    config = json.loads(path.read_text(encoding="utf-8"))
    config["team_policy"] = {"owner": "platform"}
    config["setup"]["future_hint"] = "preserve"
    path.write_text(json.dumps(config), encoding="utf-8")

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code == 0, result.output
    updated = json.loads(path.read_text(encoding="utf-8"))
    assert updated["team_policy"] == {"owner": "platform"}
    assert updated["setup"]["future_hint"] == "preserve"


@pytest.mark.parametrize(
    "field,value",
    [("ide", "unknown-host"), ("lang", "fr"), ("capture", "maybe")],
)
def test_setup_rejects_invalid_saved_preferences(tmp_path, field, value):
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code == 0, result.output
    path = workspace_config_path(tmp_path)
    config = json.loads(path.read_text(encoding="utf-8"))
    config["setup"][field] = value
    path.write_text(json.dumps(config), encoding="utf-8")
    before = path.read_bytes()

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code != 0
    assert f"invalid saved setup {field}" in result.output
    assert path.read_bytes() == before


def test_multi_setup_agents_conflict_requires_force(tmp_path):
    result = CliRunner().invoke(
        setup, ["--repo-path", str(tmp_path), "--mode", "multi", "--workspace-only"]
    )
    assert result.exit_code == 0, result.output
    agents_path = tmp_path / "AGENTS.md"
    agents_path.write_text(
        agents_path.read_text(encoding="utf-8").replace("## 分支策略", "## 团队自定义分支策略"),
        encoding="utf-8",
    )
    modified = agents_path.read_bytes()

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path), "--workspace-only"])
    assert result.exit_code != 0
    assert "managed block" in result.output
    assert agents_path.read_bytes() == modified

    result = CliRunner().invoke(
        setup, ["--repo-path", str(tmp_path), "--workspace-only", "--force"]
    )
    assert result.exit_code == 0, result.output
    assert "团队自定义分支策略" not in agents_path.read_text(encoding="utf-8")


def test_direct_workspace_tools_refuse_fixed_single_mode(tmp_path):
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code == 0, result.output

    initialized = json.loads(
        wb.handle_init_workspace({"workspace_path": str(tmp_path), "layout": "centralized"})
    )
    assert "single" in initialized["error"]
    registered = json.loads(
        wb.handle_add_workspace_repo(
            {"workspace_path": str(tmp_path), "url": "https://example.com/org/repo.git"}
        )
    )
    assert "single" in registered["error"]
    assert not (tmp_path / "bootstrap.sh").exists()
    assert _read_setup(tmp_path)["mode"] == "single"


def test_setup_rejects_newer_config_version(tmp_path):
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code == 0, result.output
    path = workspace_config_path(tmp_path)
    config = json.loads(path.read_text(encoding="utf-8"))
    config["setup"]["version"] = 999
    path.write_text(json.dumps(config), encoding="utf-8")

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code != 0
    assert "newer than supported version" in result.output


# ---------------------------------------------------------------------------
# Managed-content conflicts and no-mtime-churn reruns
# ---------------------------------------------------------------------------


def test_setup_rerun_without_ide_does_not_wire_fallback_skills_dir(tmp_path):
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code == 0, result.output
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "SKIP: no IDE config dir detected" in result.output
    assert not (tmp_path / ".trae" / "hooks.json").exists()

    paths = [path for path in tmp_path.rglob("*") if path.is_file()]
    before = {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in paths}
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code == 0, result.output
    for path, (content, mtime) in before.items():
        assert path.read_bytes() == content
        assert path.stat().st_mtime_ns == mtime


def test_setup_hook_conflict_requires_force(tmp_path):
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path), "--ide", "trae"])
    assert result.exit_code == 0, result.output
    hooks_path = tmp_path / ".trae" / "hooks.json"
    data = json.loads(hooks_path.read_text(encoding="utf-8"))
    data["hooks"]["SessionStart"][0]["hooks"][0]["timeout"] = 99
    hooks_path.write_text(json.dumps(data), encoding="utf-8")
    modified = hooks_path.read_bytes()

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code != 0
    assert "managed hook settings" in result.output
    assert hooks_path.read_bytes() == modified
    assert (tmp_path / ".mcp.json").is_file()

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path), "--force"])
    assert result.exit_code == 0, result.output


def test_setup_skill_conflict_requires_force(tmp_path):
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code == 0, result.output
    skill_path = tmp_path / ".trae" / "skills" / "codewiki-setup" / "SKILL.md"
    skill_path.write_text("user modified\n", encoding="utf-8")

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code != 0
    assert "managed skill" in result.output
    assert skill_path.read_text(encoding="utf-8") == "user modified\n"

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path), "--force"])
    assert result.exit_code == 0, result.output
    assert "pip install --upgrade codewiki-plus" in skill_path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# AGENTS.md CodeWiki-block refresh (upgrade path)
# ---------------------------------------------------------------------------


def _init_wiki_meta(repo: Path) -> None:
    """Simulate an initialized wiki: persist a module tree on disk."""
    meta_dir = repo / "repowiki" / ".meta"
    meta_dir.mkdir(parents=True, exist_ok=True)
    (meta_dir / "module_tree.json").write_text(json.dumps({"cli": {}, "mcp": {}}), encoding="utf-8")


def test_setup_agents_md_skipped_without_wiki(tmp_path):
    """No module_tree.json → nothing to point at, block not created."""
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert not (tmp_path / "AGENTS.md").exists()


def test_setup_agents_md_refreshed_with_wiki(tmp_path):
    """module_tree.json exists → CodeWiki block rendered with module listing."""
    _init_wiki_meta(tmp_path)
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "[agents-md] CodeWiki block refreshed" in result.output
    content = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert "<!-- CodeWiki LLM Wiki -->" in content
    assert "cli" in content  # module listing rendered from the persisted tree


def test_setup_agents_md_conflict_requires_force(tmp_path):
    """Manually modified managed block is blocked; --force overwrites."""
    _init_wiki_meta(tmp_path)
    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code == 0, result.output
    agents_path = tmp_path / "AGENTS.md"
    # Modify content INSIDE the markers (markers themselves must stay intact
    # for the conflict path to trigger; a modified marker falls back to append)
    agents_path.write_text(
        agents_path.read_text(encoding="utf-8").replace("repowiki", "hacked-wiki"),
        encoding="utf-8",
    )
    modified = agents_path.read_bytes()

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path)])
    assert result.exit_code != 0
    assert "managed block" in result.output
    assert agents_path.read_bytes() == modified

    result = CliRunner().invoke(setup, ["--repo-path", str(tmp_path), "--force"])
    assert result.exit_code == 0, result.output
    assert "hacked-wiki" not in agents_path.read_text(encoding="utf-8")
