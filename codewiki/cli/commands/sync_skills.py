"""`codewiki sync-skills` command adapter."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import click

from codewiki.cli.utils.skill_sync import SkillSyncError, SkillSyncOptions, sync_repo
from codewiki.mcp import i18n


@click.command(name="sync-skills")
@click.option(
    "--lang",
    type=click.Choice(["zh", "en"]),
    default=None,
    help="技能文件语言（frontmatter description + 正文全部内容，中英双态）；默认按 i18n 解析（config.lang > CODEWIKI_LANG > OS locale > zh）",
)
@click.option(
    "--ide",
    type=str,
    default=None,
    help="显式指定宿主 IDE（如 qoder/trae/codebuddy）；默认枚举仓库根 IDE 配置目录",
)
@click.option("--dry-run", is_flag=True, help="只预览目标与技能清单（含 prune），不写盘")
@click.argument("repo", required=False, default=".")
def sync_skills(lang: Optional[str], ide: Optional[str], dry_run: bool, repo: str) -> None:
    """把全部工作流提示词编译为宿主技能文件（技能薄壳，ADR-0019）。"""
    i18n.init_lang()
    if lang:
        i18n.set_lang(lang)
    current = i18n.lang()

    repo_path = Path(repo).resolve()
    click.echo()
    click.secho(f"Target repo: {repo_path}", fg="blue", bold=True)

    try:
        result = sync_repo(
            repo_path,
            SkillSyncOptions(lang=current, ide=ide, dry_run=dry_run),
        )
    except SkillSyncError as exc:
        raise click.ClickException(str(exc)) from exc

    suffix = " | DRY-RUN" if dry_run else ""
    click.echo(
        f"Language: {current} | Skills: {result.skill_count} | "
        f"Targets: {', '.join(host.host for host in result.hosts)}{suffix}"
    )
    for host in result.hosts:
        click.echo(f"[{host.host}] -> {host.target_dir}/")
        for dir_name in host.pruned:
            click.echo(f"  [prune{'preview' if dry_run else 'd'}] {dir_name}/")
        if dry_run:
            for dir_name in host.planned:
                click.echo(f"  [preview] {dir_name}/SKILL.md")
            continue
        for dir_name in host.written:
            click.echo(f"  [written] {dir_name}/SKILL.md")
        for dir_name in host.unchanged:
            click.echo(f"  [unchanged] {dir_name}/SKILL.md")

    click.echo()
    if dry_run:
        click.secho("Dry run complete - no files written.", fg="yellow")
    else:
        click.secho(
            f"OK: {result.skill_count} skill stubs synced to {result.host_count} host(s).",
            fg="green",
        )
