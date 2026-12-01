"""Tests for the multi-IDE hook wiring (codewiki/cli/utils/ide_config.py
+ codewiki/cli/commands/install_hooks.py).

Covered:
  - detect_ide_dirs: scans the repo root for .codebuddy/.qoder/.claude;
  - merge_settings_json: deep merge keeps unrelated config, dedups by command;
  - install_for_ide end-to-end: copies hook scripts + distill-worker.md,
    merges settings.json, upserts the AGENTS.md task-memory section;
  - CLI: default auto-detect mode vs. --ide explicit mode;
  - idempotency: running the wiring twice does not duplicate registrations.
"""

import json
import os
import re
from pathlib import Path

import pytest
from click.testing import CliRunner

import codewiki
from codewiki.cli.commands.install_hooks import install_hooks
from codewiki.cli.utils.ide_config import (
    AGENT_FILE,
    END_HOOK_CMD,
    HOOK_FILES,
    IDE_SPECS,
    PROMPT_HOOK_CMD,
    START_HOOK_CMD,
    _trae_hook_commands,
    detect_ide_dirs,
    install_for_ide,
    merge_settings_json,
    unwire_hook_registration,
)
from codewiki.mcp.prompts import (
    _ACTIVE_SETTLE_END,
    _ACTIVE_SETTLE_START,
    _TASK_MEMORY_AGENTS_END,
    _TASK_MEMORY_AGENTS_START,
)

HOOK_SOURCES = {
    "capture_session_end.py": "import json\n\nprint('ok')\n",
    "task_session_start.py": "import os\n\nprint('ok')\n",
}
AGENT_SOURCE = "---\nname: distill-worker\nmcpServers:\n  - codewiki\n---\nworker\n"
AGENT_SOURCE_CLAUDE = (
    "---\nname: distill-worker\n"
    "tools: Read, Write, mcp__codewiki__distill_conversation\n---\nworker\n"
)


@pytest.fixture
def fake_pkg(tmp_path, monkeypatch):
    """A fake codewiki package directory with hook/agent source copies."""
    pkg = tmp_path / "pkg"
    (pkg / "hooks").mkdir(parents=True)
    (pkg / "agents").mkdir(parents=True)
    for name, content in HOOK_SOURCES.items():
        (pkg / "hooks" / name).write_text(content, encoding="utf-8")
    (pkg / "agents" / AGENT_FILE).write_text(AGENT_SOURCE, encoding="utf-8")
    (pkg / "agents" / "distill-worker.claude.md").write_text(AGENT_SOURCE_CLAUDE, encoding="utf-8")
    monkeypatch.setattr("codewiki.cli.utils.ide_config._resolve_pkg_sources", lambda: pkg)
    return pkg


def _write_settings(repo: Path, ide_dir: str, data: dict) -> None:
    (repo / ide_dir).mkdir(parents=True, exist_ok=True)
    (repo / ide_dir / "settings.json").write_text(
        json.dumps(data, ensure_ascii=False), encoding="utf-8"
    )


# ---------------------------------------------------------------------------
# detect_ide_dirs
# ---------------------------------------------------------------------------


def test_detect_finds_only_existing_dirs(tmp_path):
    (tmp_path / ".qoder").mkdir()
    assert detect_ide_dirs(str(tmp_path)) == ["qoder"]


def test_detect_finds_multiple_dirs(tmp_path):
    (tmp_path / ".codebuddy").mkdir()
    (tmp_path / ".claude").mkdir()
    assert detect_ide_dirs(str(tmp_path)) == ["codebuddy", "claude-code"]


def test_detect_finds_gemini_dir(tmp_path):
    (tmp_path / ".gemini").mkdir()
    assert detect_ide_dirs(str(tmp_path)) == ["gemini-cli"]


def test_detect_none(tmp_path):
    assert detect_ide_dirs(str(tmp_path)) == []


# ---------------------------------------------------------------------------
# merge_settings_json
# ---------------------------------------------------------------------------


def test_merge_keeps_unrelated_config():
    existing = {
        "telemetry": {"enabled": True},
        "hooks": {"Stop": [{"matcher": "always", "hooks": []}]},
    }
    merged = merge_settings_json(existing, "start-cmd", "end-cmd")
    assert merged["telemetry"] == {"enabled": True}
    assert "Stop" in merged["hooks"]
    start = merged["hooks"]["SessionStart"]
    assert start[0]["matcher"] == "startup"
    assert start[0]["hooks"][0]["command"] == "start-cmd"
    assert start[0]["hooks"][0]["timeout"] == 15
    end = merged["hooks"]["SessionEnd"]
    assert end[0]["matcher"] == "other"
    assert end[0]["hooks"][0]["command"] == "end-cmd"
    assert end[0]["hooks"][0]["timeout"] == 30
    prompt = merged["hooks"]["UserPromptSubmit"]
    assert prompt[0]["matcher"] == ""
    assert prompt[0]["hooks"][0]["command"] == PROMPT_HOOK_CMD
    assert prompt[0]["hooks"][0]["timeout"] == 10


def test_merge_none_existing():
    merged = merge_settings_json(None, "start-cmd", "end-cmd")
    assert set(merged["hooks"]) == {"SessionStart", "SessionEnd", "UserPromptSubmit"}


def test_merge_is_idempotent():
    once = merge_settings_json(None, "start-cmd", "end-cmd")
    twice = merge_settings_json(once, "start-cmd", "end-cmd")
    assert once == twice
    # Re-running must not grow the registrations.
    assert len(twice["hooks"]["SessionStart"]) == 1
    assert len(twice["hooks"]["SessionEnd"]) == 1
    assert len(twice["hooks"]["UserPromptSubmit"]) == 1


def test_merge_reuses_managed_hook_in_later_matcher_group():
    existing = {
        "hooks": {
            "SessionStart": [
                {"matcher": "startup", "hooks": [{"command": "other-cmd", "timeout": 5}]},
                {
                    "matcher": "startup",
                    "hooks": [{"type": "command", "command": "start-cmd", "timeout": 15}],
                },
            ]
        }
    }
    merged = merge_settings_json(existing, "start-cmd", "end-cmd", force=False)
    start = merged["hooks"]["SessionStart"]
    assert len(start) == 2
    assert (
        sum(hook.get("command") == "start-cmd" for entry in start for hook in entry["hooks"]) == 1
    )
    assert merge_settings_json(merged, "start-cmd", "end-cmd", force=False) == merged


def test_merge_dedups_same_command_with_different_timeout():
    existing = {
        "hooks": {
            "SessionStart": [
                {
                    "matcher": "startup",
                    "hooks": [{"type": "command", "command": "start-cmd", "timeout": 99}],
                }
            ]
        }
    }
    merged = merge_settings_json(existing, "start-cmd", "end-cmd")
    assert len(merged["hooks"]["SessionStart"]) == 1
    # Existing timeout preserved; no duplicate entry added.
    assert merged["hooks"]["SessionStart"][0]["hooks"][0]["timeout"] == 99


def test_merge_registers_user_prompt_submit():
    merged = merge_settings_json(None, "start-cmd", "end-cmd")
    up = merged["hooks"]["UserPromptSubmit"]
    assert len(up) == 1
    assert up[0]["matcher"] == ""  # empty matcher = every prompt runs the matcher
    assert up[0]["hooks"] == [{"type": "command", "command": PROMPT_HOOK_CMD, "timeout": 10}]


def test_merge_keeps_existing_user_prompt_matchers():
    # User-owned UserPromptSubmit rules (any matcher) are kept untouched next to
    # CodeWiki's empty-matcher registration.
    existing = {
        "hooks": {
            "UserPromptSubmit": [
                {
                    "matcher": "startup",
                    "hooks": [{"type": "command", "command": "my-own-hook", "timeout": 5}],
                }
            ]
        }
    }
    merged = merge_settings_json(existing, "start-cmd", "end-cmd")
    up = merged["hooks"]["UserPromptSubmit"]
    assert len(up) == 2
    assert [e["matcher"] for e in up] == ["startup", ""]
    own = next(e for e in up if e["matcher"] == "startup")
    assert own["hooks"] == [{"type": "command", "command": "my-own-hook", "timeout": 5}]


# Legacy entries (absolute / backslash paths, or $*_PROJECT_DIR placeholders)
# must be migrated in place to the project-relative form instead of being
# duplicated when install-hooks is re-run after a path-format change.

# 期望值由常量派生：解释器口径按平台解析（Windows `python`、mac/Linux
# `python3`），这些断言要钉的是「迁移/生成后落到项目相对路径命令」这一行为。
NEW_START = START_HOOK_CMD.format(ide_dir=".qoder")
NEW_END = END_HOOK_CMD.format(ide_dir=".qoder")


@pytest.mark.parametrize(
    "legacy_start",
    [
        'python "D:/repos/proj/.qoder/hooks/task_session_start.py"',
        'python "D:\\repos\\proj\\.qoder\\hooks\\task_session_start.py"',
        'python "$CODEBUDDY_PROJECT_DIR/.qoder/hooks/task_session_start.py"',
        'python "$CLAUDE_PROJECT_DIR/.qoder/hooks/task_session_start.py"',
    ],
)
def test_merge_migrates_legacy_start_command_in_place(legacy_start):
    existing = {
        "hooks": {
            "SessionStart": [
                {
                    "matcher": "startup",
                    "hooks": [{"type": "command", "command": legacy_start, "timeout": 42}],
                }
            ]
        }
    }
    merged = merge_settings_json(existing, NEW_START, NEW_END)
    start = merged["hooks"]["SessionStart"]
    assert len(start) == 1
    assert len(start[0]["hooks"]) == 1
    assert start[0]["hooks"][0]["command"] == NEW_START
    assert start[0]["hooks"][0]["timeout"] == 42  # original timeout preserved


def test_merge_keeps_unrelated_commands_while_migrating():
    existing = {
        "hooks": {
            "SessionEnd": [
                {
                    "matcher": "other",
                    "hooks": [
                        {"type": "command", "command": "my-other-tool --on-exit", "timeout": 5},
                        {
                            "type": "command",
                            "command": 'python "D:/repos/proj/.qoder/hooks/capture_session_end.py"',
                            "timeout": 30,
                        },
                    ],
                }
            ]
        }
    }
    merged = merge_settings_json(existing, NEW_START, NEW_END)
    inner = merged["hooks"]["SessionEnd"][0]["hooks"]
    assert len(inner) == 2  # no duplicate appended
    commands = [h["command"] for h in inner]
    assert "my-other-tool --on-exit" in commands  # unrelated entry untouched
    assert NEW_END in commands


def test_install_migrates_existing_absolute_path_entries(tmp_path, fake_pkg):
    (tmp_path / ".qoder").mkdir()
    _write_settings(
        tmp_path,
        ".qoder",
        {
            "hooks": {
                "SessionStart": [
                    {
                        "matcher": "startup",
                        "hooks": [
                            {
                                "type": "command",
                                "command": 'python "D:/repos/proj/.qoder/hooks/task_session_start.py"',
                                "timeout": 15,
                            }
                        ],
                    }
                ]
            }
        },
    )
    result = install_for_ide(str(tmp_path), "qoder")
    assert result["settings_changed"] is True
    settings = json.loads((tmp_path / ".qoder" / "settings.json").read_text(encoding="utf-8"))
    start = settings["hooks"]["SessionStart"][0]["hooks"]
    assert len(start) == 1
    assert start[0]["command"] == NEW_START
    # Re-running is idempotent on the migrated form.
    second = install_for_ide(str(tmp_path), "qoder")
    assert second["settings_changed"] is False


# ---------------------------------------------------------------------------
# install_for_ide (end-to-end)
# ---------------------------------------------------------------------------


def test_install_for_ide_copies_and_wires(tmp_path, fake_pkg):
    result = install_for_ide(str(tmp_path), "qoder")

    hooks_dir = tmp_path / ".qoder" / "hooks"
    for name in HOOK_FILES:
        assert (hooks_dir / name).is_file(), f"missing {name}"
    agents_file = tmp_path / ".qoder" / "agents" / AGENT_FILE
    assert agents_file.is_file()

    settings = json.loads((tmp_path / ".qoder" / "settings.json").read_text(encoding="utf-8"))
    start = settings["hooks"]["SessionStart"][0]["hooks"][0]["command"]
    end = settings["hooks"]["SessionEnd"][0]["hooks"][0]["command"]
    assert start == NEW_START
    assert end == NEW_END

    agents_md = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert _TASK_MEMORY_AGENTS_START in agents_md
    assert _TASK_MEMORY_AGENTS_END in agents_md

    assert result["ide"] == "qoder"
    assert result["settings_written"] is True
    assert result["settings_changed"] is True
    assert result["agents_changed"] is True
    assert len(result["copied"]) == len(HOOK_FILES) + 1  # 2 hooks + distill-worker


def test_install_keeps_existing_settings_and_is_idempotent(tmp_path, fake_pkg):
    _write_settings(
        tmp_path,
        ".codebuddy",
        {"telemetry": {"enabled": True}, "hooks": {}},
    )
    first = install_for_ide(str(tmp_path), "codebuddy")
    assert first["settings_changed"] is True
    assert first["agents_changed"] is True

    second = install_for_ide(str(tmp_path), "codebuddy")
    assert second["settings_changed"] is False
    assert second["agents_changed"] is False

    settings = json.loads((tmp_path / ".codebuddy" / "settings.json").read_text(encoding="utf-8"))
    assert settings["telemetry"] == {"enabled": True}  # unrelated config kept
    assert len(settings["hooks"]["SessionStart"]) == 1
    assert len(settings["hooks"]["SessionEnd"]) == 1
    assert len(settings["hooks"]["UserPromptSubmit"]) == 1
    prompt_cmd = settings["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"]
    assert prompt_cmd == PROMPT_HOOK_CMD

    # AGENTS.md must contain exactly one task-memory section.
    agents_md = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert agents_md.count(_TASK_MEMORY_AGENTS_START) == 1


def test_install_updates_existing_agents_section(tmp_path, fake_pkg):
    agents_md = tmp_path / "AGENTS.md"
    agents_md.write_text(
        "prefix\n\n"
        + _TASK_MEMORY_AGENTS_START
        + "\nstale block\n"
        + _TASK_MEMORY_AGENTS_END
        + "\n\nsuffix\n",
        encoding="utf-8",
    )
    install_for_ide(str(tmp_path), "claude-code")
    text = agents_md.read_text(encoding="utf-8")
    # Prefix untouched, stale block replaced.
    assert text.startswith("prefix\n\n")
    assert "stale block" not in text
    assert text.count(_TASK_MEMORY_AGENTS_START) == 1
    # ADR-0014: the ACTIVE-SETTLE protocol block is always rendered and
    # appended at the end of the file (after the user's suffix content).
    assert "suffix" in text
    assert _ACTIVE_SETTLE_START in text
    assert text.rstrip().endswith(_ACTIVE_SETTLE_END.strip())


def test_unknown_ide_raises(tmp_path):
    with pytest.raises(Exception) as exc:
        install_for_ide(str(tmp_path), "cursor")
    assert "Unknown IDE" in str(exc.value)


# ---------------------------------------------------------------------------
# distill-worker 变体：宿主 subagent frontmatter schema 不同，claude 家族
# 拿到 CodeBuddy 专属格式会解析出空工具集、subagent 不可用——必须按 IDE 发变体。
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("ide", ["qoder", "claude-code", "gemini-cli"])
def test_install_claude_family_gets_claude_agent_variant(tmp_path, fake_pkg, ide):
    install_for_ide(str(tmp_path), ide)
    spec_dir = {
        "qoder": ".qoder",
        "claude-code": ".claude",
        "gemini-cli": ".gemini",
    }[ide]
    installed = (tmp_path / spec_dir / "agents" / AGENT_FILE).read_text(encoding="utf-8")
    assert installed == AGENT_SOURCE_CLAUDE
    assert "toolsMCP" not in installed  # CodeBuddy-only field must not leak


def test_install_codebuddy_keeps_default_agent_variant(tmp_path, fake_pkg):
    install_for_ide(str(tmp_path), "codebuddy")
    installed = (tmp_path / ".codebuddy" / "agents" / AGENT_FILE).read_text(encoding="utf-8")
    assert installed == AGENT_SOURCE
    assert "mcpServers:" in installed
    assert "toolsMCP" not in installed  # 非官方字段，静默无效


# ---------------------------------------------------------------------------
# 打包源变体守门：install-hooks 对 agent 定义是**强制覆盖拷贝**，所以只修
# `.codebuddy/agents/` 下的已装副本，下次接线就会被旧 schema 覆盖回去
# （2026-09-11 的那次修复正是这样丢的）。守门必须盯住随包发布的源变体。
# ---------------------------------------------------------------------------


def test_packaged_codebuddy_variant_grants_mcp_without_tools_whitelist():
    """CodeBuddy 变体必须用 `mcpServers` 授权 MCP，且不得出现 `tools:` 白名单。

    regression：该变体曾写 `tools: ReadFile` + `toolsMCP: codewiki`——`tools:`
    是白名单，把 MCP 工具全部挡掉；`toolsMCP` 又非官方字段。worker 因此
    「0 tool uses、空转、只回一句话」，连 `distill_conversation(mode="prepare")`
    都没调起来，补蒸馏整条链路静默失效。
    """
    variant = Path(codewiki.__file__).resolve().parent / "agents" / AGENT_FILE
    frontmatter = variant.read_text(encoding="utf-8").split("---")[1]

    assert "mcpServers:" in frontmatter
    assert "codewiki" in frontmatter
    assert "toolsMCP" not in frontmatter, "toolsMCP 非官方字段，静默无效"
    assert not re.search(r"^tools:", frontmatter, re.M), "tools: 白名单会挡掉全部 MCP 工具"


def test_install_agent_variant_missing_falls_back_to_default(tmp_path, fake_pkg):
    (fake_pkg / "agents" / "distill-worker.claude.md").unlink()
    install_for_ide(str(tmp_path), "qoder")
    installed = (tmp_path / ".qoder" / "agents" / AGENT_FILE).read_text(encoding="utf-8")
    assert installed == AGENT_SOURCE  # degraded but still wired


# ---------------------------------------------------------------------------
# TRAE wiring（hooks.json 家族：顶层 version 字段、Stop 替代 SessionEnd、
# 不写 matcher —— 依据 docs.trae.cn 官方 Hook 规范，2026-09 真机核验；
# 命令为平台快照单解释器——TRAE Windows 的 PowerShell 5.1 把 `||` 当解析期
# 错误，claude 家族的双解释器兜底在 TRAE 上整条不执行，2026-10-13 本仓实证）
# ---------------------------------------------------------------------------


def test_install_trae_writes_hooks_json(tmp_path, fake_pkg):
    result = install_for_ide(str(tmp_path), "trae")

    hooks_file = tmp_path / ".trae" / "hooks.json"
    assert hooks_file.is_file()
    data = json.loads(hooks_file.read_text(encoding="utf-8"))
    # TRAE hooks.json 顶层要求 version 字段（schema 版本，当前仅支持 1）。
    assert data["version"] == 1
    # TRAE 无 SessionEnd 事件——Stop 替代；无 SessionStart/SessionEnd 混入。
    assert set(data["hooks"]) == {"SessionStart", "Stop", "UserPromptSubmit"}
    trae_start, trae_end, trae_prompt = _trae_hook_commands(".trae")
    start = data["hooks"]["SessionStart"][0]
    assert "matcher" not in start  # matcher 对这三个事件无效，不写
    assert start["hooks"][0]["command"] == trae_start
    assert start["hooks"][0]["timeout"] == 15
    stop = data["hooks"]["Stop"][0]
    assert "matcher" not in stop
    assert stop["hooks"][0]["command"] == trae_end
    assert stop["hooks"][0]["timeout"] == 30
    prompt = data["hooks"]["UserPromptSubmit"][0]
    assert prompt["hooks"][0]["command"] == trae_prompt
    # hook 脚本物理拷贝 + claude 家族 subagent 变体。
    assert (tmp_path / ".trae" / "hooks" / "capture_session_end.py").is_file()
    assert (tmp_path / ".trae" / "hooks" / "task_session_start.py").is_file()
    installed = (tmp_path / ".trae" / "agents" / AGENT_FILE).read_text(encoding="utf-8")
    assert installed == AGENT_SOURCE_CLAUDE
    assert result["settings_written"] is True


def test_install_trae_idempotent_and_keeps_unrelated(tmp_path, fake_pkg):
    (tmp_path / ".trae").mkdir()
    (tmp_path / ".trae" / "hooks.json").write_text(
        json.dumps(
            {"version": 1, "hooks": {"PreToolUse": [{"matcher": "RunCommand", "hooks": []}]}},
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    first = install_for_ide(str(tmp_path), "trae")
    second = install_for_ide(str(tmp_path), "trae")
    assert first["settings_changed"] is True
    assert second["settings_changed"] is False

    data = json.loads((tmp_path / ".trae" / "hooks.json").read_text(encoding="utf-8"))
    # 用户的无关 hook（PreToolUse + matcher）原样保留。
    assert data["hooks"]["PreToolUse"] == [{"matcher": "RunCommand", "hooks": []}]
    # 幂等：每个事件只有一个注册条目。
    assert len(data["hooks"]["SessionStart"]) == 1
    assert len(data["hooks"]["Stop"]) == 1
    assert len(data["hooks"]["UserPromptSubmit"]) == 1


def test_install_trae_reuses_matcher_entry_without_duplication(tmp_path, fake_pkg):
    # 用户手抄了 claude 格式条目（带 matcher）进 hooks.json：接线必须复用
    # 该条目，而不是追加第二个条目导致 IDE 双重触发同一命令。
    (tmp_path / ".trae").mkdir()
    (tmp_path / ".trae" / "hooks.json").write_text(
        json.dumps(
            {
                "version": 1,
                "hooks": {
                    "SessionStart": [
                        {
                            "matcher": "startup",
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": 'python ".trae/hooks/task_session_start.py"',
                                    "timeout": 15,
                                }
                            ],
                        }
                    ]
                },
            }
        ),
        encoding="utf-8",
    )
    install_for_ide(str(tmp_path), "trae")
    data = json.loads((tmp_path / ".trae" / "hooks.json").read_text(encoding="utf-8"))
    starts = data["hooks"]["SessionStart"]
    assert len(starts) == 1  # 未追加第二个条目
    assert len(starts[0]["hooks"]) == 1  # 条目内命令无重复


def test_trae_hook_commands_single_interpreter_no_shell_fallback(monkeypatch):
    """TRAE 家族命令必须是单解释器平台快照：PowerShell 5.1 把 `||` 当解析期
    错误（整条命令不执行，2026-10-13 本仓 .trae/hooks.json 实证），claude 家族
    的 `python3 X || python X` 兜底在 TRAE 上会静默全灭。Windows 快照 `python`、
    POSIX 快照 `python3`；首 token 为裸解释器名，保持随仓共享可移植。
    """
    for os_name, expected_py in (("nt", "python"), ("posix", "python3")):
        monkeypatch.setattr(os, "name", os_name)
        for cmd in _trae_hook_commands(".trae"):
            assert "||" not in cmd, cmd
            head = cmd.split()[0]
            assert head == expected_py, cmd
            assert "/" not in head and "\\" not in head and ":" not in head, cmd


def test_merge_trae_migrates_shell_fallback_commands_in_place():
    """TRAE 历史 `python3 ... || python ...` 注册（PS5.1 下整条不执行的毒命令）
    在重跑接线时按相对脚本后缀 / `-m` 尾部特征原地迁移为平台快照单解释器命令，
    保留原 timeout，不产生重复条目。
    """
    start_cmd, end_cmd, prompt_cmd = _trae_hook_commands(".trae")
    spec = IDE_SPECS["trae"]
    existing = {
        "version": 1,
        "hooks": {
            "SessionStart": [
                {
                    "hooks": [
                        {
                            "type": "command",
                            "command": 'python3 ".trae/hooks/task_session_start.py" || python ".trae/hooks/task_session_start.py"',
                            "timeout": 42,
                        }
                    ]
                }
            ],
            "UserPromptSubmit": [
                {
                    "hooks": [
                        {
                            "type": "command",
                            "command": "python3 -m codewiki.mcp._ide_hook --enable || python -m codewiki.mcp._ide_hook --enable",
                            "timeout": 7,
                        }
                    ]
                }
            ],
        },
    }
    merged = merge_settings_json(existing, start_cmd, end_cmd, spec=spec, prompt_cmd=prompt_cmd)
    start = merged["hooks"]["SessionStart"]
    assert len(start) == 1 and len(start[0]["hooks"]) == 1
    assert start[0]["hooks"][0]["command"] == start_cmd
    assert start[0]["hooks"][0]["timeout"] == 42  # 原 timeout 保留
    up = merged["hooks"]["UserPromptSubmit"]
    assert len(up) == 1 and len(up[0]["hooks"]) == 1
    assert up[0]["hooks"][0]["command"] == prompt_cmd
    assert up[0]["hooks"][0]["timeout"] == 7
    # 幂等：再合并一次不新增条目
    again = merge_settings_json(merged, start_cmd, end_cmd, spec=spec, prompt_cmd=prompt_cmd)
    assert len(again["hooks"]["SessionStart"][0]["hooks"]) == 1
    assert len(again["hooks"]["UserPromptSubmit"][0]["hooks"]) == 1


def test_detect_finds_trae_dir(tmp_path):
    (tmp_path / ".trae").mkdir()
    assert detect_ide_dirs(str(tmp_path)) == ["trae"]


def test_cli_ide_trae_flag(tmp_path, fake_pkg):
    (tmp_path / ".trae").mkdir()
    runner = CliRunner()
    result = runner.invoke(install_hooks, ["--repo-path", str(tmp_path), "--ide", "trae"])
    assert result.exit_code == 0, result.output
    assert (tmp_path / ".trae" / "hooks.json").is_file()


# ---------------------------------------------------------------------------
# CLI (Click)
# ---------------------------------------------------------------------------


def test_cli_auto_detect_wires_found_ides(tmp_path, fake_pkg):
    (tmp_path / ".qoder").mkdir()
    (tmp_path / ".claude").mkdir()
    runner = CliRunner()
    result = runner.invoke(install_hooks, ["--repo-path", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert (tmp_path / ".qoder" / "settings.json").is_file()
    assert (tmp_path / ".claude" / "settings.json").is_file()
    assert "qoder" in result.output
    assert "claude-code" in result.output


def test_cli_ide_flag_wires_single_ide(tmp_path, fake_pkg):
    # Explicit --ide on an EXISTING dir wires only that IDE.
    (tmp_path / ".qoder").mkdir()
    runner = CliRunner()
    result = runner.invoke(install_hooks, ["--repo-path", str(tmp_path), "--ide", "qoder"])
    assert result.exit_code == 0, result.output
    assert (tmp_path / ".qoder" / "settings.json").is_file()
    assert not (tmp_path / ".codebuddy" / "settings.json").exists()


# ---------------------------------------------------------------------------
# --ide safety gate: explicit wiring must not conjure new IDE config dirs.
# Regression for the bug where an IDE agent ran `install-hooks --ide qoder`
# (and `--ide claude-code`) in a repo that only had .codebuddy, silently
# creating .qoder/ and .claude/ with full hook wiring the user never asked
# for. Auto-detect never creates dirs; now explicit --ide must not either,
# unless the user passes --create-dir.
# ---------------------------------------------------------------------------


def test_cli_ide_flag_missing_dir_refuses_without_create_dir(tmp_path, fake_pkg):
    (tmp_path / ".codebuddy").mkdir()
    runner = CliRunner()
    result = runner.invoke(install_hooks, ["--repo-path", str(tmp_path), "--ide", "qoder"])
    assert result.exit_code != 0
    # Refusal must leave the filesystem untouched: no .qoder conjured.
    assert not (tmp_path / ".qoder").exists()
    assert "--create-dir" in result.output


def test_cli_ide_flag_create_dir_wires_missing_dir(tmp_path, fake_pkg):
    runner = CliRunner()
    result = runner.invoke(
        install_hooks,
        ["--repo-path", str(tmp_path), "--ide", "qoder", "--create-dir"],
    )
    assert result.exit_code == 0, result.output
    assert (tmp_path / ".qoder" / "settings.json").is_file()
    assert (tmp_path / ".qoder" / "hooks" / "capture_session_end.py").is_file()
    assert (tmp_path / ".qoder" / "agents" / AGENT_FILE).is_file()


def test_cli_create_dir_requires_ide(tmp_path, fake_pkg):
    (tmp_path / ".codebuddy").mkdir()
    runner = CliRunner()
    result = runner.invoke(install_hooks, ["--repo-path", str(tmp_path), "--create-dir"])
    assert result.exit_code != 0
    assert "--ide" in result.output


def test_cli_no_ides_found_prints_hint(tmp_path):
    runner = CliRunner()
    result = runner.invoke(install_hooks, ["--repo-path", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert "No supported IDE config dir detected" in result.output
    assert "--ide" in result.output


def test_cli_repeat_run_idempotent(tmp_path, fake_pkg):
    (tmp_path / ".qoder").mkdir()
    runner = CliRunner()
    first = runner.invoke(install_hooks, ["--repo-path", str(tmp_path)])
    second = runner.invoke(install_hooks, ["--repo-path", str(tmp_path)])
    assert first.exit_code == 0
    assert second.exit_code == 0
    settings = json.loads((tmp_path / ".qoder" / "settings.json").read_text(encoding="utf-8"))
    assert len(settings["hooks"]["SessionStart"]) == 1
    assert len(settings["hooks"]["SessionEnd"]) == 1
    agents_md = (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert agents_md.count(_TASK_MEMORY_AGENTS_START) == 1


# ---------------------------------------------------------------------------
# QwenWork prompt wiring (no shell hooks; AGENTS.md protocol section only)
# ---------------------------------------------------------------------------


def test_detect_never_auto_detects_qwenwork(tmp_path):
    # QwenWork has no repo marker dir; auto-detection must skip it even if
    # every other IDE dir exists.
    for d in (".codebuddy", ".qoder", ".claude"):
        (tmp_path / d).mkdir(parents=True, exist_ok=True)
    detected = detect_ide_dirs(str(tmp_path))
    assert "qwenwork" not in detected
    assert set(detected) == {"codebuddy", "qoder", "claude-code"}


def test_install_qwenwork_writes_protocol_without_dirs(tmp_path):
    from codewiki.mcp.prompts import _ACTIVE_SETTLE_END, _ACTIVE_SETTLE_START

    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "AGENTS.md").write_text("# Project\n\nexisting content\n", encoding="utf-8")

    r = install_for_ide(str(repo), "qwenwork")
    assert r["wiring"] == "prompt"
    assert r["dir"] is None
    assert r["copied"] == []
    assert r["settings_written"] is False
    assert r["protocol_changed"] is True

    # No IDE dirs / scripts / settings created anywhere.
    assert not (repo / ".qwenwork").exists()
    assert not (repo / ".codebuddy").exists()

    text = (repo / "AGENTS.md").read_text(encoding="utf-8")
    # 主动沉淀协议块（CODEWIKI-ACTIVE-SETTLE）泛化取代旧 CODEWIKI-QWENWORK 块
    assert _ACTIVE_SETTLE_START in text and _ACTIVE_SETTLE_END in text
    assert 'source_session_id="qwenwork-' in text
    assert "capture_conversation" in text
    # Existing content and the shared task-memory section are both present.
    assert "existing content" in text
    assert _TASK_MEMORY_AGENTS_START in text


def test_install_qwenwork_idempotent(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "AGENTS.md").write_text("# Project\n", encoding="utf-8")

    r1 = install_for_ide(str(repo), "qwenwork")
    assert r1["protocol_changed"] is True
    text1 = (repo / "AGENTS.md").read_text(encoding="utf-8")

    r2 = install_for_ide(str(repo), "qwenwork")
    assert r2["protocol_changed"] is False
    assert r2["agents_changed"] is False
    text2 = (repo / "AGENTS.md").read_text(encoding="utf-8")
    assert text1 == text2  # no re-append, no duplication


def test_install_qwenwork_replaces_stale_protocol_without_touching_rest(tmp_path):
    from codewiki.mcp.prompts import _QWENWORK_CAPTURE_END, _QWENWORK_CAPTURE_START

    repo = tmp_path / "repo"
    repo.mkdir()
    stale = (
        "# Project\n\n"
        f"{_QWENWORK_CAPTURE_START}\nOLD PROTOCOL TEXT\n{_QWENWORK_CAPTURE_END}\n\n"
        "after-block content\n"
    )
    (repo / "AGENTS.md").write_text(stale, encoding="utf-8")

    r = install_for_ide(str(repo), "qwenwork")
    assert r["protocol_changed"] is True
    text = (repo / "AGENTS.md").read_text(encoding="utf-8")
    assert "OLD PROTOCOL TEXT" not in text
    assert "capture_conversation" in text
    assert "after-block content" in text  # block-external content untouched


def test_cli_ide_qwenwork_flag(tmp_path):
    from codewiki.mcp.prompts import _ACTIVE_SETTLE_START

    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "AGENTS.md").write_text("# Project\n", encoding="utf-8")

    runner = CliRunner()
    result = runner.invoke(install_hooks, ["--ide", "qwenwork", "--repo-path", str(repo)])
    assert result.exit_code == 0, result.output
    assert "prompt wiring" in result.output
    text = (repo / "AGENTS.md").read_text(encoding="utf-8")
    assert _ACTIVE_SETTLE_START in text


def test_cli_auto_detect_skips_qwenwork_hint(tmp_path):
    # Empty repo: auto-detect finds nothing; the hint mentions qwenwork is
    # explicit-only.
    repo = tmp_path / "repo"
    repo.mkdir()
    runner = CliRunner()
    result = runner.invoke(install_hooks, ["--repo-path", str(repo)])
    assert result.exit_code == 0
    assert "--ide qwenwork" in result.output


# ---------------------------------------------------------------------------


def test_claude_hook_commands_fall_back_across_interpreters():
    """claude 家族（含 Qoder）的命令仍为 `python3 X || python X` 双解释器回退：
    mac 只保证 python3、Windows 只保证 python，POSIX shell 语义下一次写死随仓
    共享可移植（2026-09-30 Qoder CN 实测定案）。脚本 fail-open 恒返回 0，故
    回退段不会二次执行。
    """
    for cmd in (
        START_HOOK_CMD.format(ide_dir=".qoder"),
        END_HOOK_CMD.format(ide_dir=".qoder"),
        PROMPT_HOOK_CMD,
    ):
        left, sep, right = cmd.partition("||")
        assert sep, cmd  # 必须含 || 回退
        # 首选 python3、兜底 python，两端都在
        assert left.strip().split()[0] == "python3", cmd
        assert right.strip().split()[0] == "python", cmd
        # 可移植：每段首 token 皆为裸解释器名，不含路径分隔符或盘符
        for side in (left, right):
            head = side.strip().split()[0]
            assert "/" not in head and "\\" not in head and ":" not in head, cmd


def test_merge_migrates_legacy_interpreter_prompt_cmd():
    """`python -m` → `python3 -m` 口径变更：原地迁移，不得同命令注册两份。

    两份会让 IDE 每次提交都触发两遍采集提示。绝对解释器路径的手工条目同样命中
    （按 `-m codewiki.mcp._ide_hook` 尾部特征，不看解释器）。
    """
    for legacy in (
        "python -m codewiki.mcp._ide_hook --enable",
        '"/usr/local/bin/python3" -m codewiki.mcp._ide_hook --enable',
    ):
        existing = {
            "hooks": {
                "UserPromptSubmit": [
                    {
                        "matcher": "",
                        "hooks": [{"type": "command", "command": legacy, "timeout": 10}],
                    }
                ]
            }
        }
        merged = merge_settings_json(existing, "start-cmd", "end-cmd")
        up = merged["hooks"]["UserPromptSubmit"]
        assert len(up) == 1
        assert up[0]["hooks"] == [{"type": "command", "command": PROMPT_HOOK_CMD, "timeout": 10}]
        # 再跑一次仍是一条（幂等）
        again = merge_settings_json(merged, "start-cmd", "end-cmd")
        assert again["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"] == PROMPT_HOOK_CMD


def test_unwire_removes_legacy_interpreter_prompt_cmd(tmp_path):
    (tmp_path / ".qoder").mkdir()
    settings_path = tmp_path / ".qoder" / "settings.json"
    settings_path.write_text(
        json.dumps(
            {
                "hooks": {
                    "UserPromptSubmit": [
                        {
                            "matcher": "",
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": "python -m codewiki.mcp._ide_hook --enable",
                                    "timeout": 10,
                                }
                            ],
                        }
                    ]
                }
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    assert unwire_hook_registration(str(tmp_path), "qoder") is True
    assert "hooks" not in json.loads(settings_path.read_text(encoding="utf-8"))
