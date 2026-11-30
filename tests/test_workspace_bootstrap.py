"""Tests for workspace_bootstrap: init_workspace / add_workspace_repo /
remove_workspace_repo MCP tools.

Direct handler invocation style (no MCP server round-trip), tmp_path based.
"""

from __future__ import annotations

import importlib
import json
import shutil
from pathlib import Path

import pytest

from codewiki.mcp.tools import workspace_bootstrap as wb
from codewiki.mcp.tools.agents_md import (
    _BEGIN_MARKER,
    _END_MARKER,
    _WORKSPACE_BEGIN_MARKER,
)

URL_A = "https://example.com/a.git"  # derived name: a
URL_B = "https://example.com/b.git"  # derived name: b
URL_C = "https://example.com/repo-c.git"  # derived name: repo-c


def _init(tmp_path, layout="colocated", **extra):
    # layout=None omits the argument entirely (decision-gate / adopt paths).
    args = {"workspace_path": str(tmp_path)}
    if layout is not None:
        args["layout"] = layout
    args.update(extra)
    return json.loads(wb.handle_init_workspace(args))


def _add(tmp_path, url, clone=False, **extra):
    args = {"workspace_path": str(tmp_path), "url": url, "clone": clone}
    args.update(extra)
    return json.loads(wb.handle_add_workspace_repo(args))


def _remove(tmp_path, name):
    return json.loads(
        wb.handle_remove_workspace_repo({"workspace_path": str(tmp_path), "name": name})
    )


def _read(path):
    return path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Name derivation from URL
# ---------------------------------------------------------------------------
class TestDeriveName:
    @pytest.mark.parametrize(
        "url,expected",
        [
            ("https://github.com/org/Repo-Name.git", "Repo-Name"),
            ("https://github.com/org/repo/", "repo"),
            ("git@github.com:org/repo.git", "repo"),
            ("ssh://git@host:2222/org/repo.git", "repo"),
            ("file:///path/to/local-repo", "local-repo"),
            ("D:/path/to/local-repo", "local-repo"),
        ],
    )
    def test_derives(self, url, expected):
        assert wb._derive_repo_name(url) == expected

    def test_invalid_derivations(self):
        assert wb._derive_repo_name("") == ""
        assert wb._derive_repo_name("https://example.com/.git") == ""


# ---------------------------------------------------------------------------
# 1. Fresh init
# ---------------------------------------------------------------------------
class TestFreshInit:
    def test_all_artifacts_created(self, tmp_path):
        res = _init(tmp_path)
        assert res["status"] == "ok"
        assert res["bootstrap_scripts"] == "created"
        assert res["name"] == tmp_path.name

        sh = _read(tmp_path / "bootstrap.sh")
        ps1 = _read(tmp_path / "bootstrap.ps1")
        assert "declare -A repos=(" in sh  # empty table still valid structure
        assert "$repos = [ordered]@{" in ps1
        assert 'exec "$py" -m codewiki setup --mode multi --workspace-only' in sh
        assert '"-m", "codewiki", "setup", "--mode", "multi", "--workspace-only"' in ps1
        assert '$codeWikiArgs += "--update"' in ps1
        assert '$codeWikiArgs += "--force"' in ps1

        gi = _read(tmp_path / ".gitignore")
        assert "/workspace-wiki/" not in gi  # analysis artifacts live in committed repowiki

        repo_map = _read(tmp_path / "repowiki" / "wiki" / "repo-map.md")
        assert "| 业务仓 |" in repo_map  # header only, no rows yet
        assert "用 add_workspace_repo(url=<克隆URL>) 添加" in repo_map

        agents = _read(tmp_path / "AGENTS.md")
        assert _WORKSPACE_BEGIN_MARKER in agents
        assert _BEGIN_MARKER in agents
        assert agents.index(_WORKSPACE_BEGIN_MARKER) < agents.index(_BEGIN_MARKER)

        assert (tmp_path / "repowiki" / "schema.yaml").exists()
        assert (tmp_path / "repowiki" / "wiki" / "modules").is_dir()
        assert (tmp_path / "README.md").exists()


# ---------------------------------------------------------------------------
# bootstrap.ps1 UTF-8 BOM (PowerShell 5.1 misdetects BOM-less files as GBK)
# ---------------------------------------------------------------------------
class TestPs1Bom:
    def test_fresh_init_writes_bom(self, tmp_path):
        _init(tmp_path)
        assert (tmp_path / "bootstrap.ps1").read_bytes().startswith(wb._UTF8_BOM)
        assert not (tmp_path / "bootstrap.sh").read_bytes().startswith(wb._UTF8_BOM)

    def test_add_repo_keeps_bom(self, tmp_path):
        _init(tmp_path)
        _add(tmp_path, URL_A)
        assert (tmp_path / "bootstrap.ps1").read_bytes().startswith(wb._UTF8_BOM)
        assert not (tmp_path / "bootstrap.sh").read_bytes().startswith(wb._UTF8_BOM)

    def test_rerun_repairs_missing_bom(self, tmp_path):
        _init(tmp_path)
        ps_path = tmp_path / "bootstrap.ps1"
        original = ps_path.read_bytes()
        ps_path.write_bytes(original[len(wb._UTF8_BOM) :])  # simulate pre-fix file

        res = _init(tmp_path)
        assert res["mode"] == "clone-only"
        assert res["bootstrap_ps1_bom"].startswith("repaired")
        assert ps_path.read_bytes() == original  # content untouched, BOM restored

        res = _init(tmp_path)  # idempotent
        assert "bootstrap_ps1_bom" not in res


# ---------------------------------------------------------------------------
# 2/3. Idempotency and refresh semantics
# ---------------------------------------------------------------------------
class TestIdempotency:
    def test_rerun_with_traces_is_clone_only(self, tmp_path):
        _init(tmp_path)
        agents_path = tmp_path / "AGENTS.md"
        customized = _read(agents_path).replace("## 分支策略", "## 分支策略（团队定制版）")
        agents_path.write_text(customized, encoding="utf-8")
        sh_before = (tmp_path / "bootstrap.sh").read_bytes()

        res = _init(tmp_path)
        assert res["status"] == "ok"
        assert res["mode"] == "clone-only"
        # skeleton untouched; tool-maintained blocks are content-aware
        # refreshed (in-block customizations clobbered, outside kept)
        assert "团队定制版" not in _read(agents_path)
        assert res["agents_md_conventions"] == "refreshed"
        assert (tmp_path / "bootstrap.sh").read_bytes() == sh_before

    def test_full_flow_rerun_refreshes_conventions_block(self, tmp_path):
        _init(tmp_path)
        agents_path = tmp_path / "AGENTS.md"
        customized = (
            _read(agents_path).replace("## 分支策略", "## 分支策略（团队定制版）")
            + "\n用户自己追加的尾部内容\n"
        )
        agents_path.write_text(customized, encoding="utf-8")
        shutil.rmtree(tmp_path / "repowiki")  # break the skeleton trace -> full flow

        res = _init(tmp_path)
        assert res["status"] == "ok"
        assert res["mode"] == "full"
        assert res["agents_md_conventions"] == "refreshed"
        new_text = _read(agents_path)
        assert "团队定制版" not in new_text  # in-block edits clobbered
        assert "用户自己追加的尾部内容" in new_text  # outside block kept
        assert (tmp_path / "repowiki" / "schema.yaml").exists()  # skeleton repaired

    def test_rerun_preserves_other_artifacts(self, tmp_path):
        _init(tmp_path)

        schema_path = tmp_path / "repowiki" / "schema.yaml"
        schema_path.write_text("purpose: customized\n", encoding="utf-8")
        sh_before = (tmp_path / "bootstrap.sh").read_bytes()

        res = _init(tmp_path)
        assert res["status"] == "ok"
        assert res["mode"] == "clone-only"
        assert _read(schema_path) == "purpose: customized\n"
        assert (tmp_path / "bootstrap.sh").read_bytes() == sh_before


# ---------------------------------------------------------------------------
# 4. Invalid workspace_path
# ---------------------------------------------------------------------------
class TestInvalidWorkspace:
    def test_nonexistent_path(self, tmp_path):
        res = json.loads(wb.handle_init_workspace({"workspace_path": str(tmp_path / "nope")}))
        assert "error" in res
        assert not (tmp_path / "nope").exists()

    def test_path_is_file(self, tmp_path):
        f = tmp_path / "afile"
        f.write_text("x", encoding="utf-8")
        res = json.loads(wb.handle_init_workspace({"workspace_path": str(f)}))
        assert "error" in res

    def test_workspace_path_defaults_to_cwd(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        res = json.loads(wb.handle_init_workspace({"layout": "colocated"}))
        assert res["status"] == "ok"
        assert res["workspace_path"] == str(tmp_path)
        assert (tmp_path / "bootstrap.sh").exists()
        assert (tmp_path / "AGENTS.md").exists()


# ---------------------------------------------------------------------------
# 5/6/7. add_workspace_repo flows
# ---------------------------------------------------------------------------
class TestAddRepo:
    def test_full_flow(self, tmp_path):
        _init(tmp_path)
        gi_path = tmp_path / ".gitignore"
        gi_path.write_text(_read(gi_path) + "\n# 用户自定义规则\n*.secret\n", encoding="utf-8")

        res = _add(tmp_path, URL_C)
        assert res["status"] == "ok"
        assert res["name"] == "repo-c"
        assert res["bootstrap_sh"] == "registered"
        assert res["bootstrap_ps1"] == "registered"

        assert '["repo-c"]="https://example.com/repo-c.git"' in _read(tmp_path / "bootstrap.sh")
        assert '"repo-c" = "https://example.com/repo-c.git"' in _read(tmp_path / "bootstrap.ps1")

        gi = _read(gi_path)
        assert "/repo-c/" in gi
        assert "*.secret" in gi  # user rules preserved

        repo_map = _read(tmp_path / "repowiki" / "wiki" / "repo-map.md")
        assert "| repo-c | `repo-c/`" in repo_map
        assert "## repo-c（`repo-c/`）" in repo_map

    def test_duplicate_same_url_is_noop(self, tmp_path):
        _init(tmp_path)
        first = _add(tmp_path, URL_A)
        assert first["bootstrap_sh"] == "registered"

        sh_before = (tmp_path / "bootstrap.sh").read_bytes()
        ps_before = (tmp_path / "bootstrap.ps1").read_bytes()
        gi_before = (tmp_path / ".gitignore").read_bytes()
        map_before = (tmp_path / "repowiki" / "wiki" / "repo-map.md").read_bytes()

        res = _add(tmp_path, URL_A)
        assert res["status"] == "ok"
        assert res["bootstrap_sh"] == "already_registered"
        assert res["bootstrap_ps1"] == "already_registered"
        assert (tmp_path / "bootstrap.sh").read_bytes() == sh_before
        assert (tmp_path / "bootstrap.ps1").read_bytes() == ps_before
        assert (tmp_path / ".gitignore").read_bytes() == gi_before
        assert (tmp_path / "repowiki" / "wiki" / "repo-map.md").read_bytes() == map_before

    def test_conflicting_url_writes_nothing(self, tmp_path):
        _init(tmp_path)
        _add(tmp_path, URL_A)  # registers name "a"
        snapshots = {
            p: p.read_bytes()
            for p in (
                tmp_path / "bootstrap.sh",
                tmp_path / "bootstrap.ps1",
                tmp_path / ".gitignore",
                tmp_path / "repowiki" / "wiki" / "repo-map.md",
            )
        }
        # same derived name "a" but a different URL -> hard error, no writes
        res = _add(tmp_path, "https://evil.example/a.git")
        assert "error" in res
        for p, before in snapshots.items():
            assert p.read_bytes() == before

    def test_uninitialized_workspace(self, tmp_path):
        res = _add(tmp_path, URL_C)
        assert "error" in res
        assert "init_workspace" in res["error"]

    def test_broken_sh_table(self, tmp_path):
        _init(tmp_path)
        sh_path = tmp_path / "bootstrap.sh"
        sh_path.write_text(
            _read(sh_path).replace("declare -A repos=(", "repos=("), encoding="utf-8"
        )
        res = _add(tmp_path, URL_C)
        assert "error" in res
        assert "bootstrap.sh" in res["error"]

    def test_broken_ps_table(self, tmp_path):
        _init(tmp_path)
        ps_path = tmp_path / "bootstrap.ps1"
        ps_path.write_text(
            _read(ps_path).replace("$repos = [ordered]@{", "$repos = @{"),
            encoding="utf-8",
        )
        res = _add(tmp_path, URL_C)
        assert "error" in res
        assert "bootstrap.ps1" in res["error"]

    @pytest.mark.parametrize(
        "url",
        [
            "",  # empty url -> empty derived name
            'https://example.com/"x".git',  # quote in url
            "https://example.com/bad name.git",  # derived name contains a space
            "https://example.com/.git",  # derived name is empty
        ],
    )
    def test_invalid_inputs(self, tmp_path, url):
        _init(tmp_path)
        res = _add(tmp_path, url)
        assert "error" in res


# ---------------------------------------------------------------------------
# 8. remove_workspace_repo flows
# ---------------------------------------------------------------------------
class TestRemoveRepo:
    def test_remove_keeps_directory(self, tmp_path):
        _init(tmp_path)
        _add(tmp_path, URL_A)
        clone_dir = tmp_path / "a"
        clone_dir.mkdir()
        (clone_dir / "README.md").write_text("clone", encoding="utf-8")

        res = _remove(tmp_path, "a")
        assert res["status"] == "ok"
        assert res["bootstrap_sh"] == "removed"
        assert res["bootstrap_ps1"] == "removed"
        assert res["gitignore"]["status"] == "removed"
        assert res["repo_map"]["nav_row"] == "removed"
        assert res["repo_map"]["section"] == "removed"
        assert res["directory"] == "kept"

        assert '["a"]="https://example.com/a.git"' not in _read(tmp_path / "bootstrap.sh")
        assert '"a" = "https://example.com/a.git"' not in _read(tmp_path / "bootstrap.ps1")
        assert "/a/" not in _read(tmp_path / ".gitignore")
        repo_map = _read(tmp_path / "repowiki" / "wiki" / "repo-map.md")
        assert "| a | `a/`" not in repo_map
        assert "## a（`a/`）" not in repo_map
        assert clone_dir.exists()  # deregistration never deletes local work

    def test_remove_absent_directory_ok(self, tmp_path):
        _init(tmp_path)
        _add(tmp_path, URL_A)
        # never cloned — removal must still succeed
        res = _remove(tmp_path, "a")
        assert res["status"] == "ok"
        assert res["directory"] == "not present"
        assert not (tmp_path / "a").exists()

    def test_remove_not_registered_is_safe_error(self, tmp_path):
        _init(tmp_path)
        res = _remove(tmp_path, "ghost")
        assert "error" in res
        assert "not registered" in res["error"]

    def test_remove_uninitialized(self, tmp_path):
        res = _remove(tmp_path, "ghost")
        assert "error" in res
        assert "init_workspace" in res["error"]

    def test_remove_keeps_other_repos(self, tmp_path):
        _init(tmp_path)
        _add(tmp_path, URL_A)
        _add(tmp_path, URL_B)

        res = _remove(tmp_path, "a")
        assert res["status"] == "ok"

        assert '["b"]="https://example.com/b.git"' in _read(tmp_path / "bootstrap.sh")
        assert '"b" = "https://example.com/b.git"' in _read(tmp_path / "bootstrap.ps1")
        assert "/b/" in _read(tmp_path / ".gitignore")
        repo_map = _read(tmp_path / "repowiki" / "wiki" / "repo-map.md")
        assert "## b（`b/`）" in repo_map
        assert "## a（`a/`）" not in repo_map

    def test_remove_broken_table(self, tmp_path):
        _init(tmp_path)
        _add(tmp_path, URL_A)
        sh_path = tmp_path / "bootstrap.sh"
        sh_path.write_text(
            _read(sh_path).replace("declare -A repos=(", "repos=("), encoding="utf-8"
        )
        res = _remove(tmp_path, "a")
        assert "error" in res
        assert "bootstrap.sh" in res["error"]


# ---------------------------------------------------------------------------
# 9. Clone behavior (monkeypatched subprocess)
# ---------------------------------------------------------------------------
class _FakeProc:
    def __init__(self, returncode, stderr="", stdout=""):
        self.returncode = returncode
        self.stderr = stderr
        self.stdout = stdout


class TestClone:
    def test_clone_success(self, tmp_path, monkeypatch):
        _init(tmp_path)
        calls = []
        monkeypatch.setattr(
            wb.subprocess,
            "run",
            lambda cmd, **kw: (calls.append(cmd), _FakeProc(0))[1],
        )
        res = _add(tmp_path, URL_C, clone=True)
        assert res["clone"]["status"] == "ok"
        assert calls and calls[0][:2] == ["git", "clone"]

    def test_clone_failure_keeps_registration(self, tmp_path, monkeypatch):
        _init(tmp_path)
        monkeypatch.setattr(
            wb.subprocess, "run", lambda cmd, **kw: _FakeProc(128, "fatal: ssl error")
        )
        res = _add(tmp_path, URL_C, clone=True)
        assert res["status"] == "partial"
        assert res["clone"]["status"] == "error"
        assert "ssl error" in res["clone"]["detail"]
        assert res["errors"]
        assert res["warnings"]
        assert '["repo-c"]' in _read(tmp_path / "bootstrap.sh")  # registration kept

    def test_existing_git_dir_skipped(self, tmp_path, monkeypatch):
        _init(tmp_path)
        dest = tmp_path / "repo-c" / ".git"
        dest.mkdir(parents=True)

        monkeypatch.setattr(
            wb.subprocess, "run", lambda cmd, **kw: _FakeProc(0, stdout=URL_C + "\n")
        )
        res = _add(tmp_path, URL_C, clone=True)
        assert res["clone"]["status"] == "skipped"

    def test_non_git_dir_errors(self, tmp_path, monkeypatch):
        _init(tmp_path)
        (tmp_path / "repo-c").mkdir()
        monkeypatch.setattr(wb.subprocess, "run", lambda cmd, **kw: _FakeProc(0))
        res = _add(tmp_path, URL_C, clone=True)
        assert res["status"] == "partial"
        assert res["clone"]["status"] == "error"

    def test_origin_mismatch_errors_without_clone(self, tmp_path, monkeypatch):
        _init(tmp_path)
        (tmp_path / "repo-c" / ".git").mkdir(parents=True)
        calls = []

        def fake_run(cmd, **kw):
            calls.append(cmd)
            return _FakeProc(0, stdout="https://example.com/other.git\n")

        monkeypatch.setattr(wb.subprocess, "run", fake_run)
        res = _add(tmp_path, URL_C, clone=True)
        assert res["status"] == "partial"
        assert res["clone"]["status"] == "error"
        assert "origin mismatch" in res["clone"]["detail"]
        assert calls == [["git", "remote", "get-url", "origin"]]

    def test_update_checks_origin_then_fast_forwards(self, tmp_path, monkeypatch):
        _init(tmp_path)
        (tmp_path / "repo-c" / ".git").mkdir(parents=True)
        calls = []

        def fake_run(cmd, **kw):
            calls.append(cmd)
            if cmd[1:4] == ["remote", "get-url", "origin"]:
                return _FakeProc(0, stdout=URL_C + "\n")
            return _FakeProc(0)

        monkeypatch.setattr(wb.subprocess, "run", fake_run)
        res = _add(tmp_path, URL_C, clone=True, update=True)
        assert res["clone"]["status"] == "updated"
        assert calls == [
            ["git", "remote", "get-url", "origin"],
            ["git", "status", "--porcelain"],
            ["git", "fetch", "origin"],
            ["git", "merge", "--ff-only", "@{upstream}"],
        ]

    def test_update_refuses_dirty_tree_before_fetch(self, tmp_path, monkeypatch):
        _init(tmp_path)
        (tmp_path / "repo-c" / ".git").mkdir(parents=True)
        calls = []

        def fake_run(cmd, **kw):
            calls.append(cmd)
            if cmd[1:4] == ["remote", "get-url", "origin"]:
                return _FakeProc(0, stdout=URL_C + "\n")
            return _FakeProc(0, stdout=" M README.md\n")

        monkeypatch.setattr(wb.subprocess, "run", fake_run)
        res = _add(tmp_path, URL_C, clone=True, update=True)
        assert res["clone"]["status"] == "error"
        assert "not clean" in res["clone"]["detail"]
        assert ["git", "fetch", "origin"] not in calls

    @pytest.mark.parametrize(
        "failed_command", [["git", "fetch", "origin"], ["git", "merge", "--ff-only", "@{upstream}"]]
    )
    def test_update_failure_never_resets_or_rebases(self, tmp_path, monkeypatch, failed_command):
        _init(tmp_path)
        (tmp_path / "repo-c" / ".git").mkdir(parents=True)
        calls = []

        def fake_run(cmd, **kw):
            calls.append(cmd)
            if cmd[1:4] == ["remote", "get-url", "origin"]:
                return _FakeProc(0, stdout=URL_C + "\n")
            if cmd == failed_command:
                return _FakeProc(1, "update failed")
            return _FakeProc(0)

        monkeypatch.setattr(wb.subprocess, "run", fake_run)
        res = _add(tmp_path, URL_C, clone=True, update=True)
        assert res["clone"]["status"] == "error"
        assert not any(cmd[1] in {"reset", "rebase", "checkout", "pull"} for cmd in calls)

    @pytest.mark.parametrize(
        "url",
        [
            "https://user:secret@example.com/repo.git",
            "https://token@example.com/repo.git",
            "https://example.com/repo.git?token=secret",
            "ssh://git:secret@example.com/repo.git",
            "https://example.com/repo.git?private_token=secret",
            "https://example.com/repo.git?api_key=secret",
            "https://example.com/repo$(touch-pwned).git",
        ],
    )
    def test_credential_or_shell_urls_are_rejected_without_echo(self, tmp_path, url):
        _init(tmp_path)
        res = _add(tmp_path, url)
        assert "error" in res
        assert "secret" not in res["error"]
        assert "touch-pwned" not in res["error"]

    @pytest.mark.parametrize("key", ["private_token", "api_key", "authorization"])
    def test_redact_git_url_masks_extended_credentials(self, key):
        from urllib.parse import parse_qs, urlsplit

        redacted = wb.redact_git_url(f"https://example.com/repo.git?{key}=secret&ref=main")
        assert "secret" not in redacted
        query = parse_qs(urlsplit(redacted).query)
        assert query[key] == ["***"]
        assert query["ref"] == ["main"]

    def test_clone_error_redacts_credentials(self, tmp_path, monkeypatch):
        _init(tmp_path)
        monkeypatch.setattr(
            wb.subprocess,
            "run",
            lambda cmd, **kw: _FakeProc(
                128, "fatal: https://user:secret@example.com/repo.git?token=abc"
            ),
        )
        res = wb._clone_repo(tmp_path, "repo", "https://example.com/repo.git", 10)
        assert res["status"] == "error"
        assert "user:secret" not in res["detail"]
        assert "token=abc" not in res["detail"]


# ---------------------------------------------------------------------------
# 10. init_workspace re-sync auto-clone
# ---------------------------------------------------------------------------
class TestInitAutoClone:
    def test_rerun_clones_registered_repo(self, tmp_path, monkeypatch):
        _init(tmp_path)
        _add(tmp_path, URL_C, clone=False)  # registered, not cloned
        calls = []
        monkeypatch.setattr(
            wb.subprocess,
            "run",
            lambda cmd, **kw: (calls.append(cmd), _FakeProc(0))[1],
        )
        res = _init(tmp_path)  # re-run must auto-clone
        assert res["status"] == "ok"
        assert res["mode"] == "clone-only"
        assert res["clones"]["repo-c"]["status"] == "ok"
        assert calls and calls[0][:2] == ["git", "clone"]
        assert calls[0][3] == str(tmp_path / "repo-c")

    def test_rerun_skips_already_cloned(self, tmp_path, monkeypatch):
        _init(tmp_path)
        _add(tmp_path, URL_C, clone=False)
        (tmp_path / "repo-c" / ".git").mkdir(parents=True)  # already cloned
        monkeypatch.setattr(
            wb.subprocess, "run", lambda cmd, **kw: _FakeProc(0, stdout=URL_C + "\n")
        )
        res = _init(tmp_path)
        assert res["clones"]["repo-c"]["status"] == "skipped"

    def test_clone_failure_is_partial(self, tmp_path, monkeypatch):
        _init(tmp_path)
        _add(tmp_path, URL_C, clone=False)
        monkeypatch.setattr(
            wb.subprocess, "run", lambda cmd, **kw: _FakeProc(128, "fatal: network")
        )
        res = _init(tmp_path)
        assert res["status"] == "partial"
        assert res["clones"]["repo-c"]["status"] == "error"
        assert any("repo-c" in error for error in res["errors"])

    def test_empty_table_clones_nothing(self, tmp_path):
        res = _init(tmp_path)
        assert res["clones"] == {}

    def test_centralized_clone_strips_codewiki_block(self, tmp_path, monkeypatch):
        _init(tmp_path, layout="centralized")
        _add(tmp_path, URL_C, clone=False)

        def fake_clone(cmd, **kw):
            dest = Path(cmd[3])
            dest.mkdir(parents=True, exist_ok=True)
            (dest / "AGENTS.md").write_text(
                f"own content\n{_BEGIN_MARKER}\nwiki usage\n{_END_MARKER}\ntail\n",
                encoding="utf-8",
            )
            return _FakeProc(0)

        monkeypatch.setattr(wb.subprocess, "run", fake_clone)
        res = _init(tmp_path, layout=None)
        assert res["clones"]["repo-c"]["status"] == "ok"
        cloned_agents = _read(tmp_path / "repo-c" / "AGENTS.md")
        assert _BEGIN_MARKER not in cloned_agents  # block stripped
        assert "own content" in cloned_agents

    def test_centralized_updated_clone_strips_codewiki_block(self, tmp_path, monkeypatch):
        _init(tmp_path, layout="centralized")
        _add(tmp_path, URL_C, clone=False)

        def fake_clone(workspace, name, url, timeout, *, update=False):
            dest = Path(workspace) / name
            dest.mkdir(parents=True, exist_ok=True)
            (dest / "AGENTS.md").write_text(
                f"own content\n{_BEGIN_MARKER}\nwiki usage\n{_END_MARKER}\ntail\n",
                encoding="utf-8",
            )
            return {"status": "updated", "detail": "fast-forwarded"}

        monkeypatch.setattr(wb, "_clone_repo", fake_clone)
        res = _init(tmp_path, layout=None, update=True)
        assert res["clones"]["repo-c"]["status"] == "updated"
        cloned_agents = _read(tmp_path / "repo-c" / "AGENTS.md")
        assert _BEGIN_MARKER not in cloned_agents
        assert "own content" in cloned_agents
        assert "tail" in cloned_agents

    def test_agents_conflict_requires_explicit_force(self, tmp_path):
        _init(tmp_path)
        agents_path = tmp_path / "AGENTS.md"
        agents_path.write_text(
            _read(agents_path).replace("## 分支策略", "## 手工修改"), encoding="utf-8"
        )
        modified = agents_path.read_bytes()

        res = _init(tmp_path, force=False)
        assert "error" in res
        assert "managed block" in res["error"]
        assert agents_path.read_bytes() == modified

        res = _init(tmp_path, force=True)
        assert res["status"] == "ok"
        assert "手工修改" not in _read(agents_path)


# ---------------------------------------------------------------------------
# 10b. Clone-only adoption (init traces present -> no full-flow re-run)
# ---------------------------------------------------------------------------
class TestAdoptShortCircuit:
    def test_clone_only_fetches_missing_clones(self, tmp_path, monkeypatch):
        _init(tmp_path)
        _add(tmp_path, URL_C, clone=False)
        agents_before = (tmp_path / "AGENTS.md").read_bytes()
        repo_map_before = (tmp_path / "repowiki" / "wiki" / "repo-map.md").read_bytes()
        calls = []
        monkeypatch.setattr(
            wb.subprocess,
            "run",
            lambda cmd, **kw: (calls.append(cmd), _FakeProc(0))[1],
        )

        res = _init(tmp_path)
        assert res["status"] == "ok"
        assert res["mode"] == "clone-only"
        assert res["clones"]["repo-c"]["status"] == "ok"
        assert calls and calls[0][:2] == ["git", "clone"]
        # skeleton untouched; AGENTS.md tool-maintained blocks refreshed
        # (content-identical upserts write nothing, so bytes equal here)
        assert (tmp_path / "AGENTS.md").read_bytes() == agents_before
        assert (tmp_path / "repowiki" / "wiki" / "repo-map.md").read_bytes() == repo_map_before

    def test_missing_gitignore_line_repaired(self, tmp_path):
        _init(tmp_path)
        _add(tmp_path, URL_C, clone=False)
        gi_path = tmp_path / ".gitignore"
        gi_path.write_text(
            "\n".join(line for line in _read(gi_path).splitlines() if line != "/repo-c/") + "\n",
            encoding="utf-8",
        )

        res = _init(tmp_path)
        assert res["mode"] == "clone-only"
        assert res["gitignore"]["added"] == ["/repo-c/"]
        assert "/repo-c/" in _read(gi_path)

    def test_clone_only_refreshes_stale_agents_blocks(self, tmp_path):
        # Legacy workspace: AGENTS.md blocks written by an older version get
        # upgraded to the current template on a clone-only re-run.
        _init(tmp_path)
        agents_path = tmp_path / "AGENTS.md"
        stale = _read(agents_path).replace("## 分支策略", "## 分支策略（旧版遗留）")
        agents_path.write_text(stale, encoding="utf-8")

        res = _init(tmp_path)
        assert res["mode"] == "clone-only"
        assert res["agents_md_conventions"] == "refreshed"
        assert "旧版遗留" not in _read(agents_path)  # in-block edit clobbered
        assert "agents_md_codewiki_block" in res

    def test_clone_only_survives_agents_md_write_failure(self, tmp_path, monkeypatch):
        # AGENTS.md locked/read-only must degrade to WARNING, not fail adoption.
        _init(tmp_path)
        from codewiki.mcp.tools import agents_md as am

        def _boom(*args, **kwargs):
            raise OSError("disk full")

        monkeypatch.setattr(am, "write_workspace_conventions", _boom)
        monkeypatch.setattr(am, "write_agents_md", _boom)

        res = _init(tmp_path)
        assert res["status"] == "ok"
        assert res["mode"] == "clone-only"
        assert res["agents_md_conventions"].startswith("WARNING:")
        assert res["agents_md_codewiki_block"].startswith("WARNING:")

    def test_missing_skeleton_falls_back_to_full(self, tmp_path):
        _init(tmp_path)
        shutil.rmtree(tmp_path / "repowiki")

        res = _init(tmp_path)
        assert res["mode"] == "full"
        assert (tmp_path / "repowiki" / "wiki").is_dir()
        assert (tmp_path / "repowiki" / "schema.yaml").exists()

    def test_missing_gitignore_falls_back_to_full(self, tmp_path):
        _init(tmp_path)
        (tmp_path / ".gitignore").unlink()

        res = _init(tmp_path)
        assert res["mode"] == "full"
        assert (tmp_path / ".gitignore").exists()

    def test_layout_conflict_refused_with_persisted_config(self, tmp_path):
        _init(tmp_path, layout="centralized")
        res = _init(tmp_path, layout="colocated")
        assert "error" in res
        assert "layout" in res["error"]

    def test_adopted_colocated_refuses_centralized_arg(self, tmp_path):
        _init(tmp_path)  # colocated -> workspace.json persisted with colocated
        config = tmp_path / "repowiki" / ".meta" / "workspace.json"
        assert json.loads(_read(config)) == {"wiki_layout": "colocated"}
        res = _init(tmp_path, layout="centralized")
        assert "error" in res
        assert "layout" in res["error"]


# ---------------------------------------------------------------------------
# 10c. Layout decision gate + unconditional layout config
# ---------------------------------------------------------------------------
class TestLayoutDecisionGate:
    def test_first_init_without_layout_writes_nothing(self, tmp_path):
        res = _init(tmp_path, layout=None)
        assert res["status"] == "needs_layout_decision"
        assert set(res["options"]) == {"colocated", "centralized"}
        assert "layout" in res["question"]
        # Nothing was written — the decision belongs to the user.
        assert not (tmp_path / "bootstrap.sh").exists()
        assert not (tmp_path / ".gitignore").exists()
        assert not (tmp_path / "repowiki").exists()
        assert not (tmp_path / "AGENTS.md").exists()

    def test_first_init_with_layout_proceeds(self, tmp_path):
        res = _init(tmp_path, layout="colocated")
        assert res["status"] == "ok"
        assert (tmp_path / "bootstrap.sh").exists()

    def test_rerun_without_layout_is_exempt(self, tmp_path):
        _init(tmp_path, layout="centralized")
        res = _init(tmp_path, layout=None)  # persisted layout wins, no gate
        assert res["status"] == "ok"
        assert res["layout"] == "centralized"

    def test_colocated_init_persists_config(self, tmp_path):
        res = _init(tmp_path)  # helper default: colocated
        assert res["status"] == "ok"
        config = tmp_path / "repowiki" / ".meta" / "workspace.json"
        assert json.loads(_read(config)) == {"wiki_layout": "colocated"}

    def test_adoption_backfills_missing_config(self, tmp_path):
        _init(tmp_path)  # colocated
        config = tmp_path / "repowiki" / ".meta" / "workspace.json"
        config.unlink()  # simulate a legacy pre-config workspace

        res = _init(tmp_path, layout=None)
        assert res["status"] == "ok"
        assert res["mode"] == "clone-only"
        assert res["workspace_config"].startswith("backfilled")
        assert json.loads(_read(config)) == {"wiki_layout": "colocated"}


# ---------------------------------------------------------------------------
# 11. Hand-built workspace adoption
# ---------------------------------------------------------------------------
class TestHandBuiltAdoption:
    def test_adopt_reference_style_scripts(self, tmp_path):
        # Replicate the hand-built harness style (no tool header comments)
        (tmp_path / "bootstrap.sh").write_text(
            '#!/usr/bin/env bash\nset -euo pipefail\nroot="$(cd "$(dirname "$0")" && pwd)"\n'
            'declare -A repos=(\n    ["old-repo"]="https://example.com/old.git"\n)\n'
            'for name in "${!repos[@]}"; do :; done\n',
            encoding="utf-8",
        )
        (tmp_path / "bootstrap.ps1").write_text(
            '$ErrorActionPreference = "Stop"\n$root = $PSScriptRoot\n'
            '$repos = [ordered]@{\n    "old-repo" = "https://example.com/old.git"\n}\n'
            "foreach ($name in $repos.Keys) { }\n",
            encoding="utf-8",
        )
        (tmp_path / ".gitignore").write_text("/old-repo/\n", encoding="utf-8")
        wiki_dir = tmp_path / "repowiki" / "wiki"
        wiki_dir.mkdir(parents=True)
        (wiki_dir / "repo-map.md").write_text(
            "# 仓库导航\n\n| 业务仓 | 目录 |\n|-------|------|\n| old-repo | `old-repo/` |\n",
            encoding="utf-8",
        )

        res = _add(tmp_path, "https://example.com/new-repo.git")
        assert res["status"] == "ok"
        assert res["name"] == "new-repo"
        sh = _read(tmp_path / "bootstrap.sh")
        assert '["old-repo"]="https://example.com/old.git"' in sh
        assert '["new-repo"]="https://example.com/new-repo.git"' in sh
        assert "/new-repo/" in _read(tmp_path / ".gitignore")
        assert "## new-repo（`new-repo/`）" in _read(wiki_dir / "repo-map.md")


# ---------------------------------------------------------------------------
# 11. Registry wiring smoke test
# ---------------------------------------------------------------------------
class TestRegistryWiring:
    def test_tools_registered(self):
        from codewiki.mcp import registry

        for tool_name in (
            "init_workspace",
            "add_workspace_repo",
            "remove_workspace_repo",
        ):
            assert tool_name in registry.REGISTRY
            tool_def = registry.REGISTRY[tool_name]
            assert tool_def.mode == "thread"
            assert tool_def.takes_store is False
            module_name, func_name = tool_def.handler_path.rsplit(":", 1)
            module = importlib.import_module(module_name)
            assert callable(getattr(module, func_name))

    def test_init_workspace_schema_is_minimal(self):
        from codewiki.mcp import registry

        tool_def = registry.REGISTRY["init_workspace"]
        props = tool_def.schema.inputSchema["properties"]
        assert tool_def.schema.inputSchema["required"] == []
        assert set(props) == {"layout", "update", "force"}
        assert props["layout"]["enum"] == ["colocated", "centralized"]
        assert "output_dir" not in props
        assert "workspace_path" not in props
        assert "with_readme" not in props
        assert "repos" not in props
        assert "name" not in props
        assert "clone_repos" not in props

    def test_add_and_remove_schemas(self):
        from codewiki.mcp import registry

        add_def = registry.REGISTRY["add_workspace_repo"]
        add_props = add_def.schema.inputSchema["properties"]
        assert add_def.schema.inputSchema["required"] == ["url"]
        assert "name" not in add_props

        rm_def = registry.REGISTRY["remove_workspace_repo"]
        rm_props = rm_def.schema.inputSchema["properties"]
        assert rm_def.schema.inputSchema["required"] == ["name"]
        assert "url" not in rm_props
        assert "delete_dir" not in rm_props
