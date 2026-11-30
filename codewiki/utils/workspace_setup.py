"""Persistent setup intent for single-repo and multi-repo workspaces."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

CONFIG_RELPARTS = ("repowiki", ".meta", "workspace.json")
SETUP_CONFIG_VERSION = 1
VALID_SETUP_MODES = ("single", "multi")
VALID_LAYOUTS = ("colocated", "centralized")


class WorkspaceSetupError(ValueError):
    pass


def workspace_config_path(root: str | Path) -> Path:
    return Path(root).joinpath(*CONFIG_RELPARTS)


def load_workspace_config(root: str | Path, *, strict: bool = False) -> dict[str, Any]:
    path = workspace_config_path(root)
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        if strict:
            raise WorkspaceSetupError(f"cannot read workspace config {path}: {exc}") from exc
        return {}
    if not isinstance(data, dict):
        if strict:
            raise WorkspaceSetupError(f"workspace config {path} must be a JSON object")
        return {}
    return data


def read_setup_config(root: str | Path, *, strict: bool = False) -> dict[str, Any] | None:
    data = load_workspace_config(root, strict=strict)
    setup = data.get("setup")
    if setup is None:
        return None
    if not isinstance(setup, dict):
        if strict:
            raise WorkspaceSetupError(
                f"workspace config setup field must be an object: {workspace_config_path(root)}"
            )
        return None
    version = setup.get("version")
    if version is not None and (not isinstance(version, int) or version < 1):
        if strict:
            raise WorkspaceSetupError(
                f"invalid setup config version in {workspace_config_path(root)}: {version!r}"
            )
        return None
    if strict and isinstance(version, int) and version > SETUP_CONFIG_VERSION:
        raise WorkspaceSetupError(
            f"setup config version {version} is newer than supported version {SETUP_CONFIG_VERSION}; "
            "upgrade CodeWiki or restore a compatible config"
        )
    mode = setup.get("mode")
    if mode is not None and mode not in VALID_SETUP_MODES:
        if strict:
            raise WorkspaceSetupError(
                f"invalid setup mode in {workspace_config_path(root)}: {mode!r}"
            )
        return None
    return setup


def is_legacy_multi_workspace(root: str | Path) -> bool:
    root_p = Path(root)
    return (
        (root_p / "bootstrap.sh").is_file()
        and (root_p / "bootstrap.ps1").is_file()
        and (root_p / ".gitignore").is_file()
        and (root_p / "repowiki" / "wiki").is_dir()
        and (root_p / "repowiki" / "schema.yaml").is_file()
    )


def resolve_setup_mode(
    root: str | Path, requested: str | None = None, *, strict: bool = False
) -> str:
    setup = read_setup_config(root, strict=strict)
    current = setup.get("mode") if setup else None
    if requested and requested not in VALID_SETUP_MODES:
        raise WorkspaceSetupError(
            f"invalid setup mode {requested!r}; expected one of {VALID_SETUP_MODES}"
        )
    if current and requested and current != requested:
        raise WorkspaceSetupError(
            f"workspace is already configured for {current!r} mode; refusing to switch to {requested!r} in place"
        )
    if isinstance(current, str) and current:
        return current
    if requested:
        return requested
    if is_legacy_multi_workspace(root):
        return "multi"
    return "single"


def persist_setup_config(
    root: str | Path,
    *,
    mode: str,
    ide: str | None,
    lang: str | None,
    capture: str | None,
    layout: str | None = None,
    dry_run: bool = False,
) -> bool:
    if mode not in VALID_SETUP_MODES:
        raise WorkspaceSetupError(f"invalid setup mode {mode!r}")
    if layout is not None and layout not in VALID_LAYOUTS:
        raise WorkspaceSetupError(f"invalid workspace layout {layout!r}")

    root_p = Path(root)
    data = load_workspace_config(root_p, strict=True)
    previous_setup = data.get("setup")
    if previous_setup is not None and not isinstance(previous_setup, dict):
        raise WorkspaceSetupError(
            f"workspace config setup field must be an object: {workspace_config_path(root_p)}"
        )
    if isinstance(previous_setup, dict):
        previous_version = previous_setup.get("version")
        if isinstance(previous_version, int) and previous_version > SETUP_CONFIG_VERSION:
            raise WorkspaceSetupError(
                f"setup config version {previous_version} is newer than supported version {SETUP_CONFIG_VERSION}"
            )

    if mode == "multi":
        existing_layout = data.get("wiki_layout")
        selected_layout = layout or existing_layout or "centralized"
        if existing_layout is not None and existing_layout != selected_layout:
            raise WorkspaceSetupError(
                f"workspace already uses layout {existing_layout!r}; refusing to switch to {selected_layout!r}"
            )
        data["wiki_layout"] = selected_layout
    elif "wiki_layout" in data:
        raise WorkspaceSetupError(
            "cannot persist single-repo setup intent in an existing multi-repo workspace"
        )

    setup = dict(previous_setup) if isinstance(previous_setup, dict) else {}
    setup.update(
        {
            "version": SETUP_CONFIG_VERSION,
            "mode": mode,
            "ide": ide,
            "lang": lang,
            "capture": capture,
        }
    )
    data["setup"] = setup
    path = workspace_config_path(root_p)
    content = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if path.is_file() and path.read_text(encoding="utf-8") == content:
        return False
    if dry_run:
        return True
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_text(content, encoding="utf-8")
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()
    return True
