"""Render and synchronize CodeWiki skill snapshots without CLI coupling."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from codewiki.cli.utils.ide_config import IDE_SPECS, detect_ide_dirs
from codewiki.mcp import i18n
from codewiki.mcp.prompts import _PROMPT_REGISTRY

_SKILLS_SUBDIR = "skills"
_SKILL_PREFIX = "codewiki-"
_STATIC_SKILLS_DIR = Path(__file__).resolve().parents[2] / "assets" / "skills"
_STATIC_SKILL_NAMES: tuple[str, ...] = ("codewiki-setup",)

_SWITCH_ARGS = {"enable_task_management", "capture", "clone"}
_PATH_ARGS = {"repo_path", "workspace_path"}

_SKILL_TEMPLATE = """---
name: {skill_name}
description: {description_quoted}
{invocation_line}
---

# {title}

{description}

{call_hint}

```
get_prompt(name="{name}"{args_line})
```

{switch_block}{follow_hint}
{truth_hint}
{trigger_hint}
"""

_BODY_I18N: dict[str, dict[str, Any]] = {
    "zh": {
        "call_hint": "调用 MCP 获取完整工作流并按其执行：",
        "switch_head": "可选开关参数（默认值即上述调用；用户调用本技能时附带的相关意愿，先映射进 arguments 再调用 get_prompt，不要丢弃）：",
        "follow_hint": "返回的工作流包含分阶段指引，逐步照做即可。",
        "truth_hint": "不要凭记忆执行——模板真源在 `codewiki/mcp/prompts.py`，以 `get_prompt` 返回内容为准。",
        "manual_hint": "本技能是手动触发入口（disable-model-invocation: true），不占常驻上下文；由用户显式调用 /{skill_name} 触发。",
        "auto_hint": "本技能可由模型按需自动调用（无 disable-model-invocation），也可由用户显式调用 /{skill_name} 触发。",
        "switch_hints": {
            "enable_task_management": (
                "- enable_task_management：默认启用任务管理接线；"
                '用户明确表示不启用任务管理（如回答「否」/「不要」）时传 "false"'
            ),
            "capture": ('- capture：默认 on；用户明确要求关闭对话采集时传 "off"'),
            "clone": ('- clone：默认 true；用户明确要求只登记不克隆时传 "false"'),
        },
    },
    "en": {
        "call_hint": "Call MCP to fetch the full workflow and follow it:",
        "switch_head": "Optional switches (defaults as in the call above; any related intent the user expresses when invoking this skill must be mapped into arguments before calling get_prompt — do not drop it):",
        "follow_hint": "The returned workflow contains phased instructions — follow them step by step.",
        "truth_hint": "Do not run from memory — the source of truth is `codewiki/mcp/prompts.py`; defer to what `get_prompt` returns.",
        "manual_hint": "This is a manual entry point (disable-model-invocation: true): zero standing context, triggered only when the user explicitly invokes /{skill_name}.",
        "auto_hint": "This skill can be auto-invoked by the model on demand (no disable-model-invocation), or explicitly invoked as /{skill_name}.",
        "switch_hints": {
            "enable_task_management": (
                "- enable_task_management: task-management wiring is ON by default; "
                'pass "false" only when the user explicitly declines it (e.g. answers "no")'
            ),
            "capture": (
                '- capture: on by default; pass "off" only when the user '
                "explicitly asks to disable conversation capture"
            ),
            "clone": (
                '- clone: true by default; pass "false" only when the user '
                "explicitly wants registration without cloning"
            ),
        },
    },
}


class SkillSyncError(Exception):
    """Raised when skill synchronization cannot satisfy its contract."""


@dataclass(frozen=True)
class SkillSyncOptions:
    lang: str
    ide: Optional[str] = None
    dry_run: bool = False
    force: bool = True
    prune: bool = True


@dataclass(frozen=True)
class SkillSyncHostResult:
    host: str
    target_dir: Path
    written: tuple[str, ...]
    unchanged: tuple[str, ...]
    pruned: tuple[str, ...]
    planned: tuple[str, ...]


@dataclass(frozen=True)
class SkillSyncResult:
    skill_count: int
    hosts: tuple[SkillSyncHostResult, ...]

    @property
    def host_count(self) -> int:
        return len(self.hosts)


def _body(lang: str) -> dict[str, Any]:
    return _BODY_I18N.get(lang) or _BODY_I18N["zh"]


def _yaml_quote(value: str) -> str:
    flattened = " ".join(value.split())
    escaped = flattened.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _default_arguments(meta: dict) -> str:
    pairs = []
    for arg_name, _required in meta.get("args", []):
        if arg_name in _SWITCH_ARGS:
            continue
        value = "." if arg_name in _PATH_ARGS else f"<{arg_name}>"
        pairs.append(f'"{arg_name}": "{value}"')
    return "{" + ", ".join(pairs) + "}" if pairs else ""


def _switch_block(meta: dict, lang: str) -> str:
    body = _body(lang)
    hints_map = body["switch_hints"]
    hints = [
        hints_map[arg_name] for arg_name, _required in meta.get("args", []) if arg_name in hints_map
    ]
    if not hints:
        return ""
    return str(body["switch_head"]) + "\n" + "\n".join(hints) + "\n\n"


def _localized_skill_name(name: str, title: str, lang: str) -> str:
    if lang == "zh":
        return f"{_SKILL_PREFIX}{title}"
    return f"{_SKILL_PREFIX}{name}"


def _render_skill(name: str, title: str, description: str, lang: str) -> str:
    meta: dict = {"args": []}
    for entry in _PROMPT_REGISTRY:
        if entry["name"] == name:
            meta = entry
            break
    args_line = ""
    arguments = _default_arguments(meta)
    if arguments:
        args_line = f", arguments={arguments}"
    skill_name = _localized_skill_name(name, title, lang)
    body = _body(lang)
    if meta.get("auto"):
        invocation_line = "# model-invocable"
        hint = str(body["auto_hint"]).format(skill_name=skill_name)
    else:
        invocation_line = "disable-model-invocation: true"
        hint = str(body["manual_hint"]).format(skill_name=skill_name)
    return _SKILL_TEMPLATE.format(
        skill_name=skill_name,
        description_quoted=_yaml_quote(description),
        invocation_line=invocation_line,
        title=title,
        description=description,
        call_hint=body["call_hint"],
        name=name,
        args_line=args_line,
        switch_block=_switch_block(meta, lang),
        follow_hint=body["follow_hint"],
        truth_hint=body["truth_hint"],
        trigger_hint=hint,
    )


def host_skills_dir(repo: str, ide: str) -> Path:
    spec = IDE_SPECS.get(ide)
    if not spec or not spec.get("dir"):
        raise SkillSyncError(f"IDE {ide!r} 无仓库配置目录，不支持技能文件（如 qwenwork）")
    return Path(repo) / str(spec["dir"]) / _SKILLS_SUBDIR


def resolve_targets(repo: str, explicit_ide: Optional[str]) -> list[str]:
    if explicit_ide:
        if explicit_ide not in IDE_SPECS:
            raise SkillSyncError(f"未知 IDE {explicit_ide!r}。支持：{', '.join(sorted(IDE_SPECS))}")
        if not IDE_SPECS[explicit_ide].get("dir"):
            raise SkillSyncError(
                f"IDE {explicit_ide!r} 无仓库配置目录，不支持技能文件（如 qwenwork）"
            )
        return [explicit_ide]
    targets = detect_ide_dirs(repo)
    return targets or ["trae"]


def _render_static(lang: str) -> list[tuple[str, str, str]]:
    results = []
    for name in _STATIC_SKILL_NAMES:
        src = _STATIC_SKILLS_DIR / name / f"SKILL.{lang}.md"
        if not src.is_file():
            src = _STATIC_SKILLS_DIR / name / "SKILL.zh.md"
        results.append((name, name, src.read_text(encoding="utf-8")))
    return results


def render_all(lang: str) -> list[tuple[str, str, str]]:
    results = []
    for meta in _PROMPT_REGISTRY:
        name = meta["name"]
        title = i18n.t(f"prompts.{name}.title")
        description = i18n.t(f"prompts.{name}.description")
        content = _render_skill(name, title, description, lang)
        results.append((f"{_SKILL_PREFIX}{name}", name, content))
    results.extend(_render_static(lang))
    return results


def _prune_stale_skills(target_dir: Path, keep: set[str], dry_run: bool) -> list[str]:
    if not target_dir.is_dir():
        return []
    pruned = []
    for entry in sorted(target_dir.iterdir()):
        if (
            entry.is_dir()
            and not entry.is_symlink()
            and entry.name.startswith(_SKILL_PREFIX)
            and entry.name not in keep
        ):
            pruned.append(entry.name)
            if not dry_run:
                shutil.rmtree(entry)
    return pruned


def sync_repo(repo_path: Path, options: SkillSyncOptions) -> SkillSyncResult:
    if not repo_path.is_dir():
        raise SkillSyncError(f"目标仓库路径不存在或不是目录：{repo_path}")

    targets = resolve_targets(str(repo_path), options.ide)
    rendered = render_all(options.lang)
    keep = {dir_name for dir_name, _, _ in rendered}
    host_results = []

    for target in targets:
        target_dir = host_skills_dir(str(repo_path), target)
        pruned = _prune_stale_skills(target_dir, keep, options.dry_run) if options.prune else []
        if options.dry_run:
            host_results.append(
                SkillSyncHostResult(
                    host=target,
                    target_dir=target_dir,
                    written=(),
                    unchanged=(),
                    pruned=tuple(pruned),
                    planned=tuple(dir_name for dir_name, _, _ in rendered),
                )
            )
            continue

        written = []
        unchanged = []
        for dir_name, _, content in rendered:
            skill_dir = target_dir / dir_name
            skill_path = skill_dir / "SKILL.md"
            if skill_path.is_file() and skill_path.read_text(encoding="utf-8") == content:
                unchanged.append(dir_name)
                continue
            if skill_path.exists() and not options.force:
                raise SkillSyncError(
                    f"managed skill {skill_path} was modified; your changes will be "
                    "overwritten — back them up first if you want to keep them, "
                    "then rerun with --force to replace it"
                )
            skill_dir.mkdir(parents=True, exist_ok=True)
            skill_path.write_text(content, encoding="utf-8")
            written.append(dir_name)
        host_results.append(
            SkillSyncHostResult(
                host=target,
                target_dir=target_dir,
                written=tuple(written),
                unchanged=tuple(unchanged),
                pruned=tuple(pruned),
                planned=(),
            )
        )

    return SkillSyncResult(skill_count=len(rendered), hosts=tuple(host_results))
