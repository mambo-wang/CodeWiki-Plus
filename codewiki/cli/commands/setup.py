"""Idempotent setup for single-repo and multi-repo CodeWiki workspaces."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any, Optional

import click

from codewiki.cli.utils.ide_config import IDE_SPECS, detect_ide_dirs, install_for_ide
from codewiki.cli.utils.skill_sync import SkillSyncError, SkillSyncOptions, sync_repo
from codewiki.mcp import i18n
from codewiki.mcp.tools.schema_sync import sync_schema_defaults
from codewiki.mcp.tools.workspace_bootstrap import (
    handle_add_workspace_repo,
    handle_init_workspace,
    redact_git_url,
)
from codewiki.mcp.tools.workspace_layout import default_output_dir
from codewiki.utils.workspace_setup import (
    WorkspaceSetupError,
    is_legacy_multi_workspace,
    load_workspace_config,
    persist_setup_config,
    read_setup_config,
    resolve_setup_mode,
)

_MCP_FILE = ".mcp.json"
_MCP_SERVER_KEY = "codewiki"


def _build_server_config(lang: Optional[str]) -> dict[str, Any]:
    """Build the MCP server configuration block."""
    server: dict[str, Any] = {
        "command": "python" if os.name == "nt" else "python3",
        "args": ["-m", "codewiki.mcp.server"],
        "maxOutputLength": 500000,
        "timeout": 36000000,
        "disabled": False,
    }
    if lang:
        server["env"] = {"CODEWIKI_LANG": lang}
    return server


def _write_mcp_json(
    repo_path: Path, lang: Optional[str], dry_run: bool, force: bool = False
) -> str:
    """Create or merge `.mcp.json` without overwriting user-managed content."""
    mcp_path = repo_path / _MCP_FILE
    data: dict[str, Any] = {}
    if mcp_path.is_file():
        try:
            data = json.loads(mcp_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise click.ClickException(
                f"{mcp_path} 已存在但不是合法 JSON（{e}）。请手工修复后重试——不替用户文件做修复。"
            ) from e
        if not isinstance(data, dict):
            raise click.ClickException(
                f"{mcp_path} 已存在但顶层不是 JSON object。请手工修复后重试。"
            )
    servers = data.setdefault("mcpServers", {})
    if not isinstance(servers, dict):
        raise click.ClickException(f"{mcp_path} 的 mcpServers 不是 JSON object。请手工修复后重试。")

    expected = _build_server_config(lang)
    existing = servers.get(_MCP_SERVER_KEY)
    if existing == expected:
        return "unchanged"
    if existing is not None and not force:
        raise click.ClickException(
            f"managed MCP block {_MCP_FILE}:mcpServers.{_MCP_SERVER_KEY} was modified; "
            "rerun with --force to replace it"
        )
    action = "updated" if existing is not None else "created"
    servers[_MCP_SERVER_KEY] = expected
    if dry_run:
        return f"preview ({action})"
    content = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if mcp_path.is_file() and mcp_path.read_text(encoding="utf-8") == content:
        return "unchanged"
    mcp_path.write_text(content, encoding="utf-8")
    return action


def _run_hook_segment(
    repo_path: Path,
    ide: Optional[str],
    capture: Optional[str],
    dry_run: bool,
    force: bool = False,
) -> None:
    """Wire hooks and session capture for the selected or detected IDE."""
    if dry_run:
        click.echo(f"  [plan] install-hooks(ide={ide or 'auto-detect'}, capture={capture or 'on'})")
        return
    capture_on = None if capture is None else capture.lower() == "on"
    if ide:
        target = ide.lower()
        spec = IDE_SPECS[target]
        if spec.get("dir"):
            (repo_path / str(spec["dir"])).mkdir(parents=True, exist_ok=True)
        targets = [target]
    else:
        targets = [
            name
            for name in detect_ide_dirs(str(repo_path))
            if not (
                name == "trae"
                and not (repo_path / ".trae" / "hooks.json").exists()
                and (repo_path / ".trae" / "skills").is_dir()
                and {p.name for p in (repo_path / ".trae").iterdir()} <= {"skills"}
            )
        ]
    if not targets:
        click.echo("  SKIP: no IDE config dir detected")
        return
    for name in targets:
        install_for_ide(str(repo_path), name, capture=capture_on, inject_file=None, force=force)
        click.echo(f"  [wired] {name}")


def _run_skill_segment(
    repo_path: Path,
    ide: Optional[str],
    lang: str,
    dry_run: bool,
    force: bool = False,
) -> None:
    """Sync generated skill snapshots without pruning user directories."""
    if ide and not IDE_SPECS[ide].get("dir"):
        click.echo(f"  SKIP: IDE {ide!r} 无仓库配置目录，不支持技能文件")
        return
    try:
        result = sync_repo(
            repo_path,
            SkillSyncOptions(lang=lang, ide=ide, dry_run=dry_run, force=force, prune=False),
        )
    except SkillSyncError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(f"  [skills] {result.skill_count} skills -> {result.host_count} host(s)")


def _run_agents_md_segment(repo: Path, *, dry_run: bool, force: bool) -> None:
    """Refresh the CodeWiki usage block in AGENTS.md when a wiki exists.

    Upgrade path: the block's prose lives in the i18n catalog and evolves with
    the package, but single-repo setup never rewrote it — workspaces were
    frozen at the version they were initialized with.  Re-render from the
    persisted module tree so upgrades pick up new prose; skip silently when
    the wiki has never been initialized (no module_tree.json → nothing to
    point at).  Multi-repo workspaces are refreshed by init_workspace instead.
    """
    from codewiki.mcp.tools.agents_md import ManagedContentConflict, write_agents_md
    from codewiki.mcp.tools.workspace_layout import default_output_dir

    output_dir = default_output_dir(repo)
    from codewiki.mcp.cache import resolve_analysis_meta_file

    mt_path = resolve_analysis_meta_file(repo, output_dir, "module_tree.json")
    if not mt_path.exists():
        return
    if dry_run:
        click.echo("  [plan] refresh AGENTS.md CodeWiki block")
        return
    try:
        module_tree = json.loads(mt_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        click.secho(
            f"  WARNING: module_tree.json unreadable, AGENTS.md block not refreshed ({exc})",
            fg="yellow",
        )
        return
    try:
        write_agents_md(
            repo_path=str(repo),
            output_dir=str(output_dir),
            module_tree=module_tree,
            force=force,
        )
    except ManagedContentConflict as exc:
        raise click.ClickException(
            f"{exc} — 该块由 CodeWiki 托管；如确认放弃手工改动请加 --force 覆盖"
        ) from exc
    click.echo(f"  [agents-md] CodeWiki block refreshed: {repo / 'AGENTS.md'}")


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=check,
    )


def _ensure_multi_root(repo: Path, *, dry_run: bool) -> None:
    """Create the workspace root repository without touching an existing project."""
    saved = read_setup_config(repo, strict=True)
    configured = bool(saved and saved.get("mode") == "multi")
    legacy = is_legacy_multi_workspace(repo)
    if configured or legacy:
        return
    entries = [p for p in repo.iterdir() if p.name != ".git"]
    if (repo / ".git").exists():
        if entries:
            raise click.ClickException(
                "multi-repo setup requires an empty workspace root or an existing multi-repo "
                f"workspace; {repo} already contains project files"
            )
        return
    if entries:
        raise click.ClickException(
            "multi-repo setup requires an empty workspace root; choose the parent directory "
            f"instead of {repo}"
        )
    if dry_run:
        click.echo(f"  [plan] git init {repo}")
        return
    try:
        _git(repo, "init")
    except FileNotFoundError as exc:
        raise click.ClickException("git executable not found in PATH") from exc
    except subprocess.CalledProcessError as exc:
        raise click.ClickException(f"git init failed: {exc.stderr or exc.stdout}") from exc
    click.echo(f"  [initialized] workspace git repository: {repo}")


def _workspace_handler(handler: Any, arguments: dict[str, Any]) -> dict[str, Any]:
    raw = handler(arguments)
    try:
        result = json.loads(raw)
    except (TypeError, ValueError) as exc:
        raise click.ClickException(f"workspace bootstrap returned invalid JSON: {raw}") from exc
    if not isinstance(result, dict):
        raise click.ClickException(f"workspace bootstrap returned invalid result: {raw}")
    if result.get("error"):
        raise click.ClickException(str(result["error"]))
    return result


def _report_workspace_result(result: dict[str, Any]) -> bool:
    status = result.get("status")
    if status == "ok":
        click.echo("  [ok] workspace bootstrap")
        return True
    for warning in result.get("warnings") or []:
        click.secho(f"  WARNING: {warning}", fg="yellow")
    for error in result.get("errors") or []:
        click.secho(f"  FAILED: {error}", fg="red")
    if status == "partial":
        click.secho("  [partial] workspace bootstrap completed with failures", fg="red")
    return False


def _run_workspace_stages(
    repo: Path,
    *,
    layout: str,
    repos: tuple[str, ...],
    update: bool,
    force: bool,
    dry_run: bool,
) -> list[str]:
    failures: list[str] = []
    if dry_run:
        click.echo(f"  [plan] init_workspace(layout={layout}, update={update})")
        for url in repos:
            click.echo(f"  [plan] add_workspace_repo(url={redact_git_url(url)}, clone=true)")
        return failures

    try:
        result = _workspace_handler(
            handle_init_workspace,
            {
                "workspace_path": str(repo),
                "layout": layout,
                "update": update,
                "force": force,
            },
        )
        if not _report_workspace_result(result):
            failures.append("workspace")
    except click.ClickException as exc:
        failures.append("workspace")
        click.secho(f"  FAILED: {exc}", fg="red")

    for url in repos:
        safe_url = redact_git_url(url)
        try:
            result = _workspace_handler(
                handle_add_workspace_repo,
                {
                    "workspace_path": str(repo),
                    "url": url,
                    "clone": True,
                    "update": update,
                },
            )
            if not _report_workspace_result(result):
                failures.append(f"repo:{safe_url}")
        except click.ClickException as exc:
            failures.append(f"repo:{safe_url}")
            click.secho(f"  FAILED: {safe_url}: {exc}", fg="red")
    return failures


@click.command(name="setup")
@click.option(
    "--mode",
    type=click.Choice(["single", "multi"], case_sensitive=False),
    default=None,
    help="工作区模式；首次选择后持久化，后续运行自动沿用",
)
@click.option(
    "--layout",
    type=click.Choice(["colocated", "centralized"], case_sensitive=False),
    default=None,
    help="多仓知识布局；新工作区默认 centralized，存量布局不可原地切换",
)
@click.option(
    "--repo",
    "repos",
    multiple=True,
    help="多仓模式下登记并克隆业务仓，可重复传入；后续也可用 add_workspace_repo 追加",
)
@click.option("--update", is_flag=True, help="显式快进更新已登记业务仓；默认只校验不拉取")
@click.option("--force", is_flag=True, help="允许覆盖被手工修改的 CodeWiki 托管内容")
@click.option(
    "--upgrade-schema",
    is_flag=True,
    help="显式把仍匹配历史默认值的 schema 章节升级为当前默认；默认只补缺失键",
)
@click.option("--workspace-only", is_flag=True, help="只执行多仓工作区初始化与业务仓克隆")
@click.option(
    "--ide",
    type=click.Choice(list(IDE_SPECS), case_sensitive=False),
    default=None,
    help="只接线指定宿主；默认自动检测仓库根 IDE 配置目录",
)
@click.option(
    "--capture",
    type=click.Choice(["on", "off"], case_sensitive=False),
    default=None,
    help="会话采集开关；默认沿用已保存选择，首次默认 on",
)
@click.option(
    "--lang",
    type=click.Choice(["zh", "en"]),
    default=None,
    help="技能与 MCP 语言；默认沿用已保存选择",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="预览全部计划，不写盘、不克隆、不初始化 Git",
)
@click.option("--repo-path", type=click.Path(), default=".", help="目标项目路径（默认当前目录）")
def setup(
    mode: Optional[str],
    layout: Optional[str],
    repos: tuple[str, ...],
    update: bool,
    force: bool,
    upgrade_schema: bool,
    workspace_only: bool,
    ide: Optional[str],
    capture: Optional[str],
    lang: Optional[str],
    dry_run: bool,
    repo_path: str,
) -> None:
    """幂等初始化单仓或多仓 CodeWiki 工作区。"""
    i18n.init_lang()
    if lang:
        i18n.set_lang(lang)
    current = i18n.lang()

    repo = Path(repo_path).resolve()
    if not repo.is_dir():
        raise click.UsageError(f"目标仓库路径不存在或不是目录：{repo}")
    if repos and mode == "single":
        raise click.UsageError("--repo 只能用于 multi 模式")

    try:
        selected_mode = resolve_setup_mode(repo, mode, strict=True)
        saved_setup = read_setup_config(repo, strict=True) or {}
        workspace_config = load_workspace_config(repo, strict=True)
        existing_layout = workspace_config.get("wiki_layout")
        if selected_mode == "single" and existing_layout is not None:
            raise WorkspaceSetupError(
                "cannot run single-repo setup in an existing multi-repo workspace"
            )
        default_layout = (
            "colocated"
            if existing_layout is None and is_legacy_multi_workspace(repo)
            else "centralized"
        )
        selected_layout = layout or existing_layout or default_layout
        if (
            selected_mode == "multi"
            and existing_layout is not None
            and selected_layout != existing_layout
        ):
            raise WorkspaceSetupError(
                f"workspace already uses layout {existing_layout!r}; refusing to switch to {selected_layout!r}"
            )
        if workspace_only and selected_mode != "multi":
            raise WorkspaceSetupError("--workspace-only 只能用于 multi 模式")
        if update and selected_mode != "multi":
            raise WorkspaceSetupError("--update 只能用于 multi 模式")
        if repos and selected_mode != "multi":
            raise WorkspaceSetupError("--repo 只能用于 multi 模式")
    except WorkspaceSetupError as exc:
        raise click.ClickException(str(exc)) from exc

    selected_ide = ide.lower() if ide else saved_setup.get("ide")
    selected_lang = lang or saved_setup.get("lang")
    skill_lang = selected_lang or current
    selected_capture = capture or saved_setup.get("capture") or "on"
    if selected_ide is not None and selected_ide not in IDE_SPECS:
        raise click.ClickException(f"invalid saved setup ide: {selected_ide!r}")
    if selected_lang is not None and selected_lang not in {"zh", "en"}:
        raise click.ClickException(f"invalid saved setup lang: {selected_lang!r}")
    if selected_capture not in {"on", "off"}:
        raise click.ClickException(f"invalid saved setup capture: {selected_capture!r}")

    click.echo()
    click.secho(
        f"Target: {repo} | mode={selected_mode}"
        + (f" | layout={selected_layout}" if selected_mode == "multi" else "")
        + (" | DRY-RUN" if dry_run else ""),
        fg="blue",
        bold=True,
    )

    if selected_mode == "multi":
        _ensure_multi_root(repo, dry_run=dry_run)

    try:
        config_changed = persist_setup_config(
            repo,
            mode=selected_mode,
            ide=selected_ide,
            lang=selected_lang,
            capture=selected_capture,
            layout=selected_layout if selected_mode == "multi" else None,
            dry_run=dry_run,
        )
    except WorkspaceSetupError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(
        f"  [{'preview' if dry_run else 'updated' if config_changed else 'unchanged'}] setup config"
    )

    failures: list[str] = []
    if selected_mode == "multi":
        failures.extend(
            _run_workspace_stages(
                repo,
                layout=selected_layout,
                repos=repos,
                update=update,
                force=force,
                dry_run=dry_run,
            )
        )

    if not workspace_only:
        click.secho("\n[schema]", fg="blue")
        try:
            schema_result = sync_schema_defaults(
                default_output_dir(repo),
                upgrade_known_defaults=upgrade_schema,
                dry_run=dry_run,
            )
            if schema_result.status == "missing":
                click.echo(f"  [skip] {schema_result.path} (run analyze_repo to create it)")
            elif schema_result.status == "invalid":
                failures.append("schema")
                detail = (
                    schema_result.warnings[0] if schema_result.warnings else "invalid schema.yaml"
                )
                click.secho(f"  FAILED: {schema_result.path}: {detail}", fg="red")
            else:
                counts = []
                if schema_result.added:
                    counts.append(f"+{len(schema_result.added)} missing")
                if schema_result.upgraded:
                    counts.append(f"^{len(schema_result.upgraded)} upgraded")
                suffix = f" ({', '.join(counts)})" if counts else ""
                click.echo(f"  [{schema_result.status}] {schema_result.path}{suffix}")
                for item in schema_result.preserved:
                    click.echo(f"    preserved: {item}")
                for warning in schema_result.warnings:
                    click.echo(f"    warning: {warning}")
        except Exception as exc:
            failures.append("schema")
            click.secho(f"  FAILED: {exc}", fg="red")

        click.secho("\n[hooks & capture]", fg="blue")
        try:
            _run_hook_segment(repo, selected_ide, selected_capture, dry_run, force=force)
        except Exception as exc:
            failures.append("hooks")
            click.secho(f"  FAILED: {exc}", fg="red")

        click.secho("\n[.mcp.json]", fg="blue")
        try:
            result = _write_mcp_json(repo, selected_lang, dry_run, force=force)
            click.echo(f"  [{result}] {repo / _MCP_FILE} (mcpServers.{_MCP_SERVER_KEY})")
        except Exception as exc:
            failures.append("mcp")
            click.secho(f"  FAILED: {exc}", fg="red")

        click.secho("\n[skills]", fg="blue")
        try:
            _run_skill_segment(repo, selected_ide, skill_lang, dry_run, force=force)
        except Exception as exc:
            failures.append("skills")
            click.secho(f"  FAILED: {exc}", fg="red")

        click.secho("\n[agents-md]", fg="blue")
        try:
            _run_agents_md_segment(repo, dry_run=dry_run, force=force)
        except Exception as exc:
            failures.append("agents-md")
            click.secho(f"  FAILED: {exc}", fg="red")

    click.echo()
    if failures:
        raise click.ClickException(f"setup 部分失败：{', '.join(failures)}（已成功的步骤不回滚）")
    if dry_run:
        click.secho("Dry run complete - no files written.", fg="yellow")
    else:
        click.secho(f"OK: {selected_mode}-repo setup complete.", fg="green")
