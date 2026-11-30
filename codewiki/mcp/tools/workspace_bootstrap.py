"""MCP tools: init_workspace / add_workspace_repo — multi-repo harness scaffolding.

A "harness workspace" is a repo that hosts business repos as independent git
clones in subdirectories (excluded via .gitignore, not submodules) and only
carries product-level knowledge: workspace conventions, product repowiki and
the repo-map navigation.

- ``init_workspace`` turns an existing empty directory into such a workspace:
  bootstrap clone scripts, .gitignore, repo-map skeleton, workspace
  conventions section in AGENTS.md, and the standard product-level repowiki
  (reusing ``init_wiki``'s directory/template logic).  The FIRST init
  requires an explicit knowledge-layout decision: with no persisted layout
  config and no ``layout`` argument the tool writes nothing and returns
  ``status="needs_layout_decision"`` so the calling agent asks the user
  first.  The chosen layout is persisted to
  ``<output_dir>/.meta/workspace.json`` for BOTH layouts.  Re-runs detect
  the traces of a previous init (bootstrap scripts with parseable
  registration tables, .gitignore, repowiki skeleton) and short-circuit to
  clone-only adoption — fetching just the missing business-repo clones
  instead of walking the full skeleton flow again (backfilling the layout
  config when a legacy workspace lacks it).

- ``add_workspace_repo`` registers one more business repo, transactionally
  updating four files: bootstrap.sh table, bootstrap.ps1 table, .gitignore
  and repo-map.md — then clones the repo by default.

Registration tables in the bootstrap scripts are the single source of truth;
entries are located by natural syntax anchors (``declare -A repos=(`` /
``$repos = [ordered]@{``) so hand-built workspaces can be adopted as-is.
"""

from __future__ import annotations

import datetime
import json
import logging
import os
import re
import subprocess
from pathlib import Path

from codewiki.mcp import i18n as _i18n
from codewiki.mcp.tools.workspace_layout import (
    LAYOUT_CENTRALIZED,
    LAYOUT_COLOCATED,
    VALID_LAYOUTS,
    read_layout,
    read_layout_value,
)
from codewiki.utils.workspace_setup import WorkspaceSetupError, read_setup_config

logger = logging.getLogger(__name__)

_TEMPLATE_DIR = Path(__file__).resolve().parents[2] / "templates" / "workspace"

# Syntax anchors for the registration tables inside bootstrap scripts.
# Templates and hand-built workspaces share these exact skeleton lines —
# do not change them without updating both the templates and these regexes.
_SH_TABLE_RE = re.compile(r"(?ms)^(declare -A repos=\(\n)(.*?)(^\)[ \t]*$)")
_PS_TABLE_RE = re.compile(r"(?ms)^(\$repos = \[ordered\]@\{\n)(.*?)(^\}[ \t]*$)")

_SH_ENTRY_LINE_RE = re.compile(r'^\s*\["([^"]+)"\]\s*=\s*"([^"]*)"')
_PS_ENTRY_LINE_RE = re.compile(r'^\s*"([^"]+)"\s*=\s*"([^"]*)"')

# Directory names double as shell/PowerShell table keys and gitignore
# patterns — restrict to characters that need no quoting anywhere.
_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")
_SENSITIVE_QUERY_KEYS = {
    "token",
    "access_token",
    "private_token",
    "api_key",
    "apikey",
    "api-key",
    "access_key",
    "access-key",
    "auth_token",
    "refresh_token",
    "client_secret",
    "private_key",
    "password",
    "passwd",
    "secret",
    "credential",
    "credentials",
    "authorization",
}

_REPO_MAP_NEW_REPO_COMMENT = "<!-- 新增业务仓模板："

# Per-repo git clone timeout (seconds) for the init_workspace auto-clone —
# same default as add_workspace_repo's clone_timeout.
_INIT_CLONE_TIMEOUT = 600


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def _err(message: str) -> str:
    return json.dumps({"error": message}, ensure_ascii=False)


def _setup_mode_error(workspace_p: Path) -> str | None:
    try:
        setup = read_setup_config(workspace_p, strict=True)
    except WorkspaceSetupError as exc:
        return str(exc)
    if setup and setup.get("mode") == "single":
        return "workspace is fixed to 'single' mode; refusing to initialize or register a multi-repo workspace in place"
    return None


def _read_text(path: Path) -> str:
    # utf-8-sig strips any UTF-8 BOM so rewrites never double it (files
    # without a BOM read identically).  Normalize CRLF so the table regexes
    # (anchored on \n) work everywhere.
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def _write_text(path: Path, text: str) -> None:
    # bootstrap.ps1 must carry a UTF-8 BOM: Windows PowerShell 5.1 decodes
    # BOM-less scripts as ANSI (GBK on zh-CN Windows), mangling the Chinese
    # text until the script no longer parses.  bootstrap.sh stays BOM-less —
    # a BOM would break its shebang.
    encoding = "utf-8-sig" if path.suffix == ".ps1" else "utf-8"
    path.write_text(text, encoding=encoding, newline="\n")


_UTF8_BOM = b"\xef\xbb\xbf"


def _ensure_ps1_bom(ps_path: Path) -> bool:
    """Prepend a UTF-8 BOM to a bootstrap.ps1 written before the BOM fix.

    Byte-level on purpose: the content (including its line endings) stays
    bit-identical, only the marker is added.  Returns True when repaired.
    """
    data = ps_path.read_bytes()
    if data.startswith(_UTF8_BOM):
        return False
    ps_path.write_bytes(_UTF8_BOM + data)
    return True


def _render_template(name: str, **variables: str) -> str:
    text = (_TEMPLATE_DIR / name).read_text(encoding="utf-8")
    for key, value in variables.items():
        text = text.replace("{{" + key + "}}", value)
    leftover = re.findall(r"\{\{[A-Z_]+\}\}", text)
    if leftover:
        raise ValueError(f"template {name} has unsubstituted placeholders: {leftover}")
    return text


def _validate_repo_args(workspace_p: Path, name: str, url: str) -> str | None:
    """Return an error message, or None when the repo entry is acceptable."""
    if not workspace_p.exists():
        return f"workspace_path does not exist: {workspace_p}"
    if not workspace_p.is_dir():
        return f"workspace_path is not a directory: {workspace_p}"
    if (
        not url
        or any(ord(char) < 32 for char in url)
        or any(char in url for char in ('"', "$", "`"))
    ):
        return (
            "illegal repo url: must be non-empty and free of quotes/control chars/shell expansion"
        )
    if "://" in url:
        from urllib.parse import parse_qsl, urlsplit

        try:
            parts = urlsplit(url)
        except ValueError:
            return "illegal repo url: malformed URL"
        if parts.password is not None or (
            parts.scheme in {"http", "https"} and parts.username is not None
        ):
            return "repo url must not embed credentials; configure SSH agent or Git credential helper instead"
        if any(
            key.lower() in _SENSITIVE_QUERY_KEYS
            for key, _ in parse_qsl(parts.query, keep_blank_values=True)
        ):
            return "repo url must not embed tokens; configure SSH agent or Git credential helper instead"
    if not name or not _NAME_RE.match(name) or name in (".", ".."):
        return f"illegal repo directory name {name!r}: only letters, digits, '.', '_' and '-' are allowed"
    return None


# ---------------------------------------------------------------------------
# Bootstrap script table editing
# ---------------------------------------------------------------------------


def _parse_entries(body: str, is_sh: bool) -> dict:
    line_re = _SH_ENTRY_LINE_RE if is_sh else _PS_ENTRY_LINE_RE
    entries: dict = {}
    for line in body.splitlines():
        m = line_re.match(line)
        if m:
            entries[m.group(1)] = m.group(2)
    return entries


def read_registration_table_names(workspace_p: Path) -> set[str]:
    """Directory names registered in the workspace's bootstrap table.

    Public seam for workspace_layout's membership check: bootstrap.sh is
    the single source of truth for registration (transactionally kept in
    sync with bootstrap.ps1).  Missing script or table yields an empty set.
    """
    try:
        text = _read_text(workspace_p / "bootstrap.sh")
    except OSError:
        return set()
    m = _SH_TABLE_RE.search(text)
    if not m:
        return set()
    return set(_parse_entries(m.group(2), True))


def _load_tables(workspace_p: Path) -> tuple[dict | None, str | None]:
    """Parse both bootstrap registration tables.  Returns (info, error)."""
    sh_path = workspace_p / "bootstrap.sh"
    ps_path = workspace_p / "bootstrap.ps1"
    missing = [p.name for p in (sh_path, ps_path) if not p.exists()]
    if missing:
        return None, (
            f"workspace appears uninitialized ({', '.join(missing)} missing). "
            f"Run init_workspace first. workspace={workspace_p}"
        )
    sh_text = _read_text(sh_path)
    ps_text = _read_text(ps_path)
    sh_m = _SH_TABLE_RE.search(sh_text)
    if not sh_m:
        return None, (
            "cannot locate the registration table in bootstrap.sh — expected a "
            "`declare -A repos=( ... )` block. Restore the skeleton lines or "
            "re-run init_workspace in a fresh directory."
        )
    ps_m = _PS_TABLE_RE.search(ps_text)
    if not ps_m:
        return None, (
            "cannot locate the registration table in bootstrap.ps1 — expected a "
            "`$repos = [ordered]@{ ... }` block. Restore the skeleton lines or "
            "re-run init_workspace in a fresh directory."
        )
    return (
        {
            "sh_path": sh_path,
            "ps_path": ps_path,
            "sh_text": sh_text,
            "ps_text": ps_text,
            "sh_entries": _parse_entries(sh_m.group(2), True),
            "ps_entries": _parse_entries(ps_m.group(2), False),
        },
        None,
    )


def _check_conflicts(info: dict, repos: list[tuple[str, str]]) -> str | None:
    """Hard-error when a directory name is registered with a different URL."""
    for name, url in repos:
        for source, entries in (
            ("bootstrap.sh", info["sh_entries"]),
            ("bootstrap.ps1", info["ps_entries"]),
        ):
            existing = entries.get(name)
            if existing is not None and existing != url:
                return (
                    f"directory name {name!r} is already registered in {source} with a "
                    f"different URL ({redact_git_url(existing)}). Not overwriting automatically — "
                    "reconcile the entry manually."
                )
    return None


def _insert_entry(text: str, table_re: re.Pattern, entry_line: str) -> str:
    m = table_re.search(text)
    head, body, tail = m.group(1), m.group(2), m.group(3)
    if body and not body.endswith("\n"):
        body += "\n"
    return text[: m.start()] + head + body + entry_line + "\n" + tail + text[m.end() :]


def _apply_registration(info: dict, repos: list[tuple[str, str]]) -> dict:
    """Insert every missing entry into both bootstrap scripts.

    Callers must have run ``_check_conflicts`` first.  Returns per-script
    action lists: each repo maps to ``registered`` or ``already_registered``.
    """
    sh_actions: dict = {}
    ps_actions: dict = {}
    sh_text, ps_text = info["sh_text"], info["ps_text"]
    for name, url in repos:
        if info["sh_entries"].get(name) == url:
            sh_actions[name] = "already_registered"
        else:
            sh_text = _insert_entry(sh_text, _SH_TABLE_RE, f'    ["{name}"]="{url}"')
            sh_actions[name] = "registered"
        if info["ps_entries"].get(name) == url:
            ps_actions[name] = "already_registered"
        else:
            ps_text = _insert_entry(ps_text, _PS_TABLE_RE, f'    "{name}" = "{url}"')
            ps_actions[name] = "registered"
    if any(a == "registered" for a in sh_actions.values()):
        _write_text(info["sh_path"], sh_text)
    if any(a == "registered" for a in ps_actions.values()):
        _write_text(info["ps_path"], ps_text)
    return {"bootstrap_sh": sh_actions, "bootstrap_ps1": ps_actions}


# ---------------------------------------------------------------------------
# .gitignore / repo-map editing
# ---------------------------------------------------------------------------


def _ensure_gitignore(workspace_p: Path, repo_names: list[str]) -> dict:
    path = workspace_p / ".gitignore"
    needed = [f"/{n}/" for n in repo_names]
    if not path.exists():
        repo_lines = "\n".join(f"/{n}/" for n in repo_names)
        _write_text(path, _render_template("gitignore.tpl", REPO_IGNORE_LINES=repo_lines))
        return {"status": "created", "added": needed}
    text = _read_text(path)
    existing = {line.strip() for line in text.splitlines()}
    missing = [line for line in needed if line not in existing]
    if missing:
        if text and not text.endswith("\n"):
            text += "\n"
        text += "\n".join(missing) + "\n"
        _write_text(path, text)
    return {"status": "updated" if missing else "up_to_date", "added": missing}


def _nav_row(name: str, layout: str = LAYOUT_COLOCATED) -> str:
    if layout == LAYOUT_CENTRALIZED:
        return (
            f"| {name} | `{name}/` | <!-- TODO: 填写职责 --> | "
            f"`repowiki/wiki/modules/{name}/` | <!-- TODO --> |"
        )
    return f"| {name} | `{name}/` | <!-- TODO: 填写职责 --> | `{name}/repowiki` | <!-- TODO --> |"


def _repo_map_section(name: str, layout: str = LAYOUT_COLOCATED) -> str:
    if layout == LAYOUT_CENTRALIZED:
        return (
            f"## {name}（`{name}/`）\n"
            "\n"
            "**业务概述**\n"
            "\n"
            "<!-- TODO: 补充业务概述 -->\n"
            "\n"
            "**知识分区**\n"
            "\n"
            f"`repowiki/wiki/modules/{name}/`（业务仓为纯代码目录，无仓内知识库）\n"
            "\n"
            "**检索方式**\n"
            "\n"
            "```\n"
            f'query_wiki(query=<问题>, repo="{name}")\n'
            "```\n"
        )
    return (
        f"## {name}（`{name}/`）\n"
        "\n"
        "**业务概述**\n"
        "\n"
        "<!-- TODO: 补充业务概述 -->\n"
        "\n"
        "**检索方式**\n"
        "\n"
        "```\n"
        f"query_wiki(query=<问题>, repo_path=<harness根>/{name})\n"
        "```\n"
    )


def _ensure_repo_map_entry(
    text: str, name: str, layout: str = LAYOUT_COLOCATED
) -> tuple[str, dict]:
    """Add the nav-table row and detail section for one repo to repo-map text."""
    result = {"nav_row": "skipped", "section": "skipped"}
    dir_cell = f"`{name}/`"
    lines = text.split("\n")

    row_exists = any(line.startswith("|") and dir_cell in line for line in lines)
    section_exists = any(line.startswith("## ") and dir_cell in line for line in lines)

    if not row_exists:
        insert_at = None
        for i, line in enumerate(lines):
            stripped = line.replace("|", "").strip()
            if line.startswith("|") and stripped and set(stripped) <= set("-:"):
                insert_at = i + 1
                break
        if insert_at is not None:
            lines.insert(insert_at, _nav_row(name, layout))
            result["nav_row"] = "added"
        else:
            result["nav_row"] = "warning: navigation table not found; section only"

    if not section_exists:
        text = "\n".join(lines)
        section = _repo_map_section(name, layout)
        idx = text.find(_REPO_MAP_NEW_REPO_COMMENT)
        if idx != -1:
            text = text[:idx] + section + "\n" + text[idx:]
        else:
            if not text.endswith("\n"):
                text += "\n"
            text = text + "\n" + section
        result["section"] = "added"
    else:
        text = "\n".join(lines)

    return text, result


# ---------------------------------------------------------------------------
# Cloning
# ---------------------------------------------------------------------------


def _normalize_git_url(url: str) -> str:
    value = url.strip().rstrip("/")
    if value.endswith(".git"):
        value = value[:-4]
    return value


def _git_result(repo: Path, *args: str, timeout: int = 600) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        stdin=subprocess.DEVNULL,
        text=True,
        timeout=timeout,
    )


def redact_git_url(url: str) -> str:
    from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

    try:
        parts = urlsplit(url)
    except ValueError:
        return "<redacted>"
    netloc = parts.netloc
    if "@" in netloc:
        netloc = "***@" + netloc.rsplit("@", 1)[1]
    query = urlencode(
        [
            (
                key,
                "***" if key.lower() in _SENSITIVE_QUERY_KEYS else value,
            )
            for key, value in parse_qsl(parts.query, keep_blank_values=True)
        ]
    )
    return urlunsplit((parts.scheme, netloc, parts.path, query, parts.fragment))


def _safe_git_detail(detail: str, *urls: str) -> str:
    for url in urls:
        if url:
            detail = detail.replace(url, redact_git_url(url))
    detail = re.sub(r"(https?://)[^/\s@]+@", r"\1***@", detail)
    return re.sub(
        r"([?&](?:token|access_token|password|passwd|secret)=)[^&\s]+",
        r"\1***",
        detail,
        flags=re.IGNORECASE,
    )


def _update_existing_repo(dest: Path, timeout: int, registered_url: str) -> dict:
    try:
        status = _git_result(dest, "status", "--porcelain", timeout=timeout)
        if status.returncode != 0:
            return {
                "status": "error",
                "detail": _safe_git_detail(
                    status.stderr.strip() or "git status failed", registered_url
                ),
            }
        if status.stdout.strip():
            return {"status": "error", "detail": "working tree is not clean; refusing to update"}
        fetched = _git_result(dest, "fetch", "origin", timeout=timeout)
        if fetched.returncode != 0:
            return {
                "status": "error",
                "detail": _safe_git_detail(
                    fetched.stderr.strip() or "git fetch failed", registered_url
                ),
            }
        merged = _git_result(dest, "merge", "--ff-only", "@{upstream}", timeout=timeout)
        if merged.returncode != 0:
            return {
                "status": "error",
                "detail": _safe_git_detail(
                    merged.stderr.strip() or "not a fast-forward update; refusing to rebase/reset",
                    registered_url,
                ),
            }
        return {"status": "updated", "detail": "fast-forwarded to upstream"}
    except FileNotFoundError:
        return {"status": "error", "detail": "git executable not found in PATH"}
    except subprocess.TimeoutExpired:
        return {"status": "error", "detail": f"git update timed out after {timeout}s"}


def _clone_repo(
    workspace_p: Path,
    name: str,
    url: str,
    timeout: int,
    *,
    update: bool = False,
) -> dict:
    dest = workspace_p / name
    if (dest / ".git").exists():
        try:
            origin = _git_result(dest, "remote", "get-url", "origin")
        except FileNotFoundError:
            return {"status": "error", "detail": "git executable not found in PATH"}
        except subprocess.TimeoutExpired:
            return {"status": "error", "detail": "git origin lookup timed out"}
        if origin.returncode != 0:
            return {
                "status": "error",
                "detail": _safe_git_detail(origin.stderr.strip() or "missing origin remote", url),
            }
        actual = origin.stdout.strip()
        if _normalize_git_url(actual) != _normalize_git_url(url):
            return {
                "status": "error",
                "detail": (
                    f"origin mismatch: registered {redact_git_url(url)!r}, "
                    f"existing {redact_git_url(actual)!r}"
                ),
            }
        if not update:
            return {"status": "skipped", "detail": "already cloned; origin matched"}
        return _update_existing_repo(dest, timeout, url)
    if dest.exists():
        return {
            "status": "error",
            "detail": f"directory {dest} exists but is not a git repository; check manually",
        }
    try:
        import os

        _kw: dict = {
            "capture_output": True,
            "stdin": subprocess.DEVNULL,
            "text": True,
            "timeout": timeout,
        }
        if os.name == "nt":
            # Console-less parent (IDE-spawned MCP server): without this
            # flag every git child allocates a flashing console window.
            _kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        proc = subprocess.run(
            ["git", "clone", url, str(dest)],
            cwd=str(workspace_p),
            **_kw,
        )
    except FileNotFoundError:
        return {"status": "error", "detail": "git executable not found in PATH"}
    except subprocess.TimeoutExpired:
        return {"status": "error", "detail": f"git clone timed out after {timeout}s"}
    if proc.returncode == 0:
        return {"status": "ok", "detail": f"cloned into {dest}"}
    stderr_tail = (proc.stderr or proc.stdout or "").strip()[-500:]
    return {"status": "error", "detail": _safe_git_detail(stderr_tail, url)}


# ---------------------------------------------------------------------------
# Init-trace detection (clone-only adoption on re-runs)
# ---------------------------------------------------------------------------


def _detect_init_traces(workspace_p: Path, output_dir_p: Path) -> dict:
    """Which artifacts of a previous workspace init are already present.

    All four traces together mean the workspace IS initialized: a re-run of
    ``init_workspace`` may short-circuit to clone-only adoption (fetch the
    missing business-repo clones) instead of walking the full skeleton flow
    again — no artifact regeneration; the tool-maintained AGENTS.md blocks
    are still content-aware refreshed.  Hand-built workspaces count too:
    the registration-table anchors are shared with the templates.
    """
    traces = {
        "bootstrap_scripts": (workspace_p / "bootstrap.sh").exists()
        and (workspace_p / "bootstrap.ps1").exists(),
        "registration_tables": False,
        "gitignore": (workspace_p / ".gitignore").exists(),
        "repowiki_skeleton": (output_dir_p / "wiki").is_dir()
        and (output_dir_p / "schema.yaml").exists(),
    }
    if traces["bootstrap_scripts"]:
        _, err = _load_tables(workspace_p)
        traces["registration_tables"] = err is None
    return traces


def _adopt_initialized_workspace(
    workspace_p: Path,
    output_dir_p: Path,
    layout_arg: str,
    results: dict,
    *,
    force: bool = True,
) -> tuple[dict | None, str | None]:
    """Clone-only adoption branch for re-runs on an initialized workspace.

    Every init trace is present, so no skeleton artifact is regenerated:
    the layout is adopted (persisted config; colocated when absent), a
    missing layout config is backfilled (legacy workspaces initialized
    before the config became unconditional), missing .gitignore exclusions
    are repaired, and the caller proceeds straight to cloning un-cloned
    registered repos.  Returns (registration info, error).
    """
    config_path = output_dir_p / ".meta" / "workspace.json"
    layout = (read_layout_value(config_path) if config_path.exists() else None) or LAYOUT_COLOCATED
    if layout_arg and layout_arg != layout:
        return None, (
            f"workspace already initialized with layout {layout!r}; refusing "
            "to change the layout in place — switching layouts is a manual "
            "migration (design doc §13)."
        )
    info, err = _load_tables(workspace_p)
    if err:  # trace detection already validated the tables; guard anyway
        return None, err
    if _ensure_ps1_bom(info["ps_path"]):
        results["bootstrap_ps1_bom"] = "repaired (was written without a BOM)"

    results["mode"] = "clone-only"
    results["mode_reason"] = (
        "init traces complete (bootstrap scripts with registration table, "
        ".gitignore, repowiki skeleton): skeleton regeneration skipped, only "
        "missing business-repo clones are fetched"
    )
    results["layout"] = layout
    if config_path.exists():
        results["workspace_config"] = f"kept (already {layout}): {config_path}"
    else:
        # Backfill: workspaces initialized before the layout config became
        # unconditional carry no workspace.json — write the adopted layout
        # so the workspace is explicitly discoverable from now on.
        config_path.parent.mkdir(parents=True, exist_ok=True)
        _write_text(
            config_path,
            json.dumps({"wiki_layout": layout}, ensure_ascii=False) + "\n",
        )
        results["workspace_config"] = f"backfilled (adopted {layout}): {config_path}"
    # Registered repos must stay excluded from the harness git — repair any
    # missing /name/ line (no-op when every exclusion is already present).
    results["gitignore"] = _ensure_gitignore(workspace_p, sorted(info["sh_entries"]))

    # ── AGENTS.md tool-maintained blocks: content-aware upsert ──────────
    # The conventions block and the CodeWiki usage block are tool-maintained
    # marker blocks (customizations live outside the markers and survive).
    # Refreshing them here lets legacy workspaces upgrade their AGENTS.md
    # blocks on a re-run instead of being frozen at the version they were
    # initialized with; content-identical upserts write nothing.
    from codewiki.mcp.tools.agents_md import (
        ManagedContentConflict,
        write_agents_md,
        write_workspace_conventions,
    )

    try:
        results["agents_md_conventions"] = write_workspace_conventions(
            workspace_path=str(workspace_p),
            layout=layout,
            force=force,
        )
    except ManagedContentConflict as exc:
        return None, str(exc)
    except Exception as e:  # must not block workspace adoption
        results["agents_md_conventions"] = f"WARNING: {e}"
        logger.warning("Failed to write workspace conventions block: %s", e)
    try:
        write_agents_md(
            repo_path=str(workspace_p),
            output_dir=str(output_dir_p),
            module_tree=None,
            force=force,
        )
        results["agents_md_codewiki_block"] = str(workspace_p / "AGENTS.md")
    except ManagedContentConflict as exc:
        return None, str(exc)
    except Exception as e:  # must not block workspace adoption
        results["agents_md_codewiki_block"] = f"WARNING: {e}"
        logger.warning("Failed to write CodeWiki block in workspace AGENTS.md: %s", e)

    return info, None


def _run_full_skeleton_flow(
    workspace_p: Path,
    output_dir_p: Path,
    layout_arg: str,
    results: dict,
    *,
    force: bool = True,
) -> tuple[dict | None, str | None]:
    """Full initialization/sync flow: layout resolution + skeleton repair.

    Creates every missing artifact, force-refreshes the AGENTS.md
    conventions block and returns (registration info, error).
    """
    results["mode"] = "full"

    # ── Layout: adopt the persisted value on re-runs ───────────────────
    # First init honors the layout argument (the handler's decision gate
    # makes it explicit for MCP callers); re-runs read it back from
    # .meta/workspace.json so a no-arg re-run never fights the original
    # decision. Switching layouts stays a hard error. The config is written
    # for BOTH layouts so every initialized workspace carries an explicit,
    # auditable layout record (absent config = legacy pre-config init).
    config_path = output_dir_p / ".meta" / "workspace.json"
    if config_path.exists():
        layout = read_layout_value(config_path) or LAYOUT_COLOCATED
        if layout_arg and layout_arg != layout:
            return None, (
                f"workspace config already exists with layout {layout!r} "
                f"({config_path}); refusing to change the layout in place — "
                "switching layouts is a manual migration (design doc §13)."
            )
        results["layout"] = layout
        results["workspace_config"] = f"kept (already {layout}): {config_path}"
    else:
        layout = layout_arg or LAYOUT_COLOCATED
        results["layout"] = layout
        # output_dir is a pure function of workspace_path (<workspace>/repowiki)
        # — a caller-supplied custom directory is retired, so the layout config
        # stays anchored at <workspace>/repowiki/.meta/workspace.json by construction.
        config_path.parent.mkdir(parents=True, exist_ok=True)
        _write_text(
            config_path,
            json.dumps({"wiki_layout": layout}, ensure_ascii=False) + "\n",
        )
        results["workspace_config"] = str(config_path)

    # ── Bootstrap scripts (registration table; add via add_workspace_repo) ──
    sh_path = workspace_p / "bootstrap.sh"
    ps_path = workspace_p / "bootstrap.ps1"
    sh_exists, ps_exists = sh_path.exists(), ps_path.exists()
    if sh_exists != ps_exists:
        return None, (
            f"only one bootstrap script exists ({sh_path.name if sh_exists else ps_path.name}); "
            "remove the stray file or restore its pair, then re-run"
        )
    if not sh_exists:
        _write_text(sh_path, _render_template("bootstrap.sh.tpl", REPO_TABLE_SH=""))
        _write_text(ps_path, _render_template("bootstrap.ps1.tpl", REPO_TABLE_PS=""))
        results["bootstrap_scripts"] = "created"
    else:
        results["bootstrap_scripts"] = "kept (already present)"
    info, err = _load_tables(workspace_p)
    if err:
        return None, err
    if results["bootstrap_scripts"] != "created" and _ensure_ps1_bom(info["ps_path"]):
        results["bootstrap_ps1_bom"] = "repaired (was written without a BOM)"

    # ── .gitignore ───────────────────────────────────────────────────────
    results["gitignore"] = _ensure_gitignore(workspace_p, [])

    # ── repo-map.md (user content wins once it exists) ───────────────────
    repo_map_path = output_dir_p / "wiki" / "repo-map.md"
    if repo_map_path.exists():
        results["repo_map"] = f"kept (already present): {repo_map_path}"
    else:
        repo_map_path.parent.mkdir(parents=True, exist_ok=True)
        _write_text(
            repo_map_path,
            _render_template(
                "repo-map.md.tpl",
                DATE=datetime.date.today().isoformat(),
                NAV_TABLE_ROWS="",
                REPO_SECTIONS="<!-- 尚无登记的业务仓：用 add_workspace_repo(url=<克隆URL>) 添加 -->",
            ),
        )
        results["repo_map"] = str(repo_map_path)

    # ── README skeleton ──────────────────────────────────────────────────
    readme_path = workspace_p / "README.md"
    if not readme_path.exists():
        _write_text(
            readme_path,
            _render_template("readme.md.tpl", WORKSPACE_NAME=workspace_p.name),
        )
        results["readme"] = str(readme_path)
    else:
        results["readme"] = "kept"

    # ── Product-level repowiki + AGENTS.md ───────────────────────────────
    from codewiki.mcp.tools.init_wiki import initialize_wiki_tree

    tree = initialize_wiki_tree(workspace_p, output_dir_p, overwrite_schema=False)
    results["repowiki_tree"] = tree

    from codewiki.mcp.tools.agents_md import (
        ManagedContentConflict,
        write_agents_md,
        write_workspace_conventions,
    )

    # Conventions block first so it reads before the CodeWiki usage block.
    try:
        results["agents_md_conventions"] = write_workspace_conventions(
            workspace_path=str(workspace_p),
            layout=layout,
            force=force,
        )
    except ManagedContentConflict as exc:
        return None, str(exc)
    except Exception as e:  # must not block workspace scaffolding
        results["agents_md_conventions"] = f"WARNING: {e}"
        logger.warning("Failed to write workspace conventions block: %s", e)
    try:
        write_agents_md(
            repo_path=str(workspace_p),
            output_dir=str(output_dir_p),
            module_tree=None,
            force=force,
        )
        results["agents_md_codewiki_block"] = str(workspace_p / "AGENTS.md")
    except ManagedContentConflict as exc:
        return None, str(exc)
    except Exception as e:  # must not block workspace scaffolding
        results["agents_md_codewiki_block"] = f"WARNING: {e}"
        logger.warning("Failed to write CodeWiki block in workspace AGENTS.md: %s", e)

    return info, None


# ---------------------------------------------------------------------------
# MCP handlers
# ---------------------------------------------------------------------------


def handle_init_workspace(arguments: dict) -> str:
    """Initialize (or re-sync) a multi-repo harness workspace.

    First init requires an explicit knowledge-layout decision: when the
    skeleton is not complete, no layout config exists yet and ``layout`` is
    omitted, the tool writes NOTHING and returns
    ``status="needs_layout_decision"`` with the two options — the calling
    agent must present them to the user and re-invoke with
    ``layout=<choice>``.  The chosen layout is persisted to
    ``<output_dir>/.meta/workspace.json`` for BOTH layouts, so every
    initialized workspace carries an explicit layout record.

    Re-runs are zero-config and idempotent, with two modes:

    - **clone-only adoption** — every init trace is present (bootstrap.sh /
      bootstrap.ps1 with parseable registration tables, .gitignore, and the
      repowiki skeleton ``<output_dir>/wiki/`` + ``schema.yaml``): the
      workspace is considered initialized, so the re-run short-circuits.
      It git-clones registered business repos that are not yet cloned,
      repairs missing .gitignore exclusions and backfills a missing layout
      config (legacy workspaces), and content-aware refreshes the
      tool-maintained AGENTS.md blocks (conventions + CodeWiki usage;
      content outside the markers is untouched, identical content writes
      nothing).
    - **full flow** — any trace missing: the persisted layout is adopted,
      missing artifacts are created, the AGENTS.md conventions block is
      force-refreshed, and registered repos are cloned.

    In both modes clone/update failures return ``status="partial"`` with an
    ``errors`` list. Registration is retained so a later setup/bootstrap run
    can retry only the failed repositories.

    Advertised parameters (from arguments dict):
        layout: ``colocated`` | ``centralized`` — required on FIRST init
            (ask the user; without it the gate returns
            ``needs_layout_decision`` and writes nothing); on re-runs the
            persisted layout wins and a conflicting value is an error
            (clone-only adoption included).
        (output_dir is retired: it always derives to <workspace>/repowiki.)

    Tolerated but unadvertised:
        workspace_path: Workspace root (default: current working directory).
        with_readme: Ignored — the README skeleton is always created when
            missing (full flow only).

    Repo registration stays with add_workspace_repo; repos already present
    in the bootstrap registration table are cloned automatically.
    """
    workspace_path = (arguments.get("workspace_path") or "").strip()
    if not workspace_path:
        workspace_path = os.getcwd()
    workspace_p = Path(workspace_path).resolve()
    if not workspace_p.exists():
        return _err(f"workspace_path does not exist: {workspace_p}")
    if not workspace_p.is_dir():
        return _err(f"workspace_path is not a directory: {workspace_p}")
    mode_error = _setup_mode_error(workspace_p)
    if mode_error:
        return _err(mode_error)

    layout_arg = (arguments.get("layout") or "").strip()
    if layout_arg and layout_arg not in VALID_LAYOUTS:
        return _err(f"invalid layout {layout_arg!r}: expected one of {list(VALID_LAYOUTS)}")

    update = bool(arguments.get("update", False))
    force = bool(arguments.get("force", True))

    name = workspace_p.name
    output_dir_p = workspace_p / "repowiki"

    results: dict = {
        "workspace_path": str(workspace_p),
        "name": name,
        "output_dir": str(output_dir_p),
    }
    warnings: list[str] = []
    errors: list[str] = []

    # ── Mode dispatch: clone-only adoption vs. full skeleton flow ────────
    # A workspace whose init traces are all present (bootstrap scripts with
    # a parseable registration table, .gitignore, repowiki skeleton) is
    # already initialized — a re-run must NOT walk the full flow again (no
    # skeleton regeneration, no AGENTS.md rewrite), it only fetches the
    # missing business-repo clones.
    traces = _detect_init_traces(workspace_p, output_dir_p)
    adopt = all(traces.values())
    results["traces"] = traces

    # ── Layout decision gate (first init only) ───────────────────────────
    # A fresh init needs an explicit knowledge-layout decision.  MCP tools
    # cannot ask the user, so the tool writes NOTHING and hands the
    # question back to the calling agent.  Re-runs are exempt: the
    # persisted config (or the legacy no-config = colocated convention,
    # backfilled on adoption) already settles the layout.
    config_path = output_dir_p / ".meta" / "workspace.json"
    if not adopt and read_layout_value(config_path) is None and not layout_arg:
        return json.dumps(
            {
                "status": "needs_layout_decision",
                "workspace_path": str(workspace_p),
                "output_dir": str(output_dir_p),
                "traces": traces,
                "question": _i18n.t("tools.workspace_bootstrap.layout_question"),
                "options": {
                    LAYOUT_COLOCATED: _i18n.t("tools.workspace_bootstrap.layout_colocated"),
                    LAYOUT_CENTRALIZED: _i18n.t("tools.workspace_bootstrap.layout_centralized"),
                },
                "next_steps": (
                    "Nothing was written. Present the two layouts to the user, then "
                    "re-invoke init_workspace(layout=<choice>) with the user's answer."
                ),
            },
            ensure_ascii=False,
            indent=2,
        )

    if adopt:
        info, err = _adopt_initialized_workspace(
            workspace_p, output_dir_p, layout_arg, results, force=force
        )
    else:
        missing = sorted(k for k, v in traces.items() if not v)
        results["mode_reason"] = (
            f"missing init traces ({', '.join(missing)}): full initialization/sync flow"
        )
        info, err = _run_full_skeleton_flow(
            workspace_p, output_dir_p, layout_arg, results, force=force
        )
    if err:
        return _err(err)

    # ── Auto-clone registered repos (both modes sync missing clones) ──────
    clones: dict = {}
    for repo_name, url in info["sh_entries"].items():
        invalid = _validate_repo_args(workspace_p, repo_name, url)
        if invalid:
            clone_res = {"status": "error", "detail": invalid}
        else:
            clone_res = _clone_repo(workspace_p, repo_name, url, _INIT_CLONE_TIMEOUT, update=update)
        if results["layout"] == LAYOUT_CENTRALIZED and clone_res["status"] in {
            "ok",
            "skipped",
            "updated",
        }:
            # Business repos are pure code under centralized — strip any
            # in-repo CodeWiki block pointing at a repowiki that must not
            # exist there (same policy as add_workspace_repo).
            from codewiki.mcp.tools.agents_md import remove_codewiki_block

            clone_res["agents_md_codewiki_block"] = remove_codewiki_block(
                str(workspace_p / repo_name)
            )
        clones[repo_name] = clone_res
        if clone_res["status"] == "error":
            errors.append(f"{repo_name}: {clone_res['detail']}")
    results["clones"] = clones

    results["warnings"] = warnings
    results["errors"] = errors
    results["status"] = "partial" if errors else "ok"
    if adopt:
        next_steps = (
            "Workspace adopted (already initialized): skeleton left untouched, "
            "only missing business-repo clones were fetched. Register "
            "additional repos with add_workspace_repo(url=<clone URL>)."
        )
    elif results["layout"] == LAYOUT_CENTRALIZED:
        next_steps = (
            "Workspace initialized (centralized layout). Next: "
            "1) Register business repos with add_workspace_repo(url=<clone URL>); "
            "2) Run analyze_workspace(workspace_path=<workspace root>) for cross-repo "
            "analysis; 3) On POSIX run: chmod +x bootstrap.sh. "
            "Note: layout-aware knowledge routing (per-repo modules partitions, shared "
            "pools, one-hop query filters) lands with the follow-up tickets under "
            ".scratch/centralized-wiki-layout/issues/."
        )
    else:
        next_steps = (
            "Workspace initialized. Next: "
            "1) Register business repos with add_workspace_repo(url=<clone URL>); "
            "2) For each business repo run init_wiki / analyze_repo with "
            "repo_path=<workspace>/<repo> to build its repo-level wiki; "
            "3) Run analyze_workspace(workspace_path=<workspace root>) for cross-repo analysis; "
            "4) On POSIX run: chmod +x bootstrap.sh"
        )
    if clones:
        done = [n for n, r in clones.items() if r["status"] in ("ok", "skipped", "updated")]
        pending = [n for n, r in clones.items() if r["status"] == "error"]
        next_steps += f" Registered repos ready: {', '.join(done) or 'none'}."
        if pending:
            next_steps += f" Needs attention: {', '.join(pending)} (see errors)."
    results["next_steps"] = next_steps
    return json.dumps(results, ensure_ascii=False, indent=2)


def _derive_repo_name(url: str) -> str:
    """Derive the workspace directory name from a git clone URL.

    Uses the last path segment (e.g. ``.../org/repo.git`` → ``repo``),
    handling trailing slashes, ``.git`` suffixes and SSH-style URLs
    (``git@host:org/repo.git``).  The result must still pass ``_NAME_RE``.
    """
    u = url.strip().rstrip("/")
    if "://" in u:
        from urllib.parse import urlsplit

        try:
            u = urlsplit(u).path
        except ValueError:
            return ""
    elif (
        ":" in u
        and "/" in u
        and not u.startswith(("http://", "https://", "file://", "ssh://", "git://"))
    ):
        u = u.rsplit(":", 1)[1]  # git@host:org/repo → org/repo
    base = u.rsplit("/", 1)[-1]
    if base.endswith(".git"):
        base = base[:-4]
    return base.strip()


def handle_add_workspace_repo(arguments: dict) -> str:
    """Register a business repo into an initialized workspace.

    The directory name is derived from the repository URL (last path
    segment, ``.git`` stripped).  Transactionally updates bootstrap.sh,
    bootstrap.ps1, .gitignore and repo-map.md, then clones the repo by
    default.  Registration is written first; a clone failure never rolls it
    back.

    Parameters (from arguments dict):
        workspace_path: Workspace root (default: cwd).
        url: Git clone URL (required).
        clone: Clone immediately after registration (default: true).
        clone_timeout: Seconds for the git clone (default: 600).
        update: Fast-forward an existing clone after origin validation
            (default: false). Requires a clean working tree.
    """
    workspace_path = (arguments.get("workspace_path") or "").strip()
    url = (arguments.get("url") or "").strip()
    clone = bool(arguments.get("clone", True))
    update = bool(arguments.get("update", False))
    try:
        clone_timeout = int(arguments.get("clone_timeout", 600))
    except (TypeError, ValueError):
        return _err("clone_timeout must be an integer (seconds)")

    if not workspace_path:
        workspace_path = os.getcwd()
    workspace_p = Path(workspace_path).resolve()

    name = _derive_repo_name(url)

    err = _validate_repo_args(workspace_p, name, url)
    if err:
        return _err(err)
    mode_error = _setup_mode_error(workspace_p)
    if mode_error:
        return _err(mode_error)

    info, err = _load_tables(workspace_p)
    if err:
        return _err(err)
    conflict = _check_conflicts(info, [(name, url)])
    if conflict:
        return _err(conflict)

    # All preflight checks passed — write the four artifacts.
    actions = _apply_registration(info, [(name, url)])
    layout = read_layout(workspace_p)
    results: dict = {
        "workspace_path": str(workspace_p),
        "name": name,
        "url": redact_git_url(url),
        "layout": layout,
        "bootstrap_sh": actions["bootstrap_sh"][name],
        "bootstrap_ps1": actions["bootstrap_ps1"][name],
        "gitignore": _ensure_gitignore(workspace_p, [name]),
    }

    # Centralized layout: business repos are pure code — scaffold the repo's
    # modules partition in the workspace repowiki instead of any in-repo wiki.
    if layout == LAYOUT_CENTRALIZED:
        partition = workspace_p / "repowiki" / "wiki" / "modules" / name
        if partition.exists():
            results["modules_partition"] = f"kept (already present): {partition}"
        else:
            partition.mkdir(parents=True, exist_ok=True)
            (partition / ".gitkeep").write_text("", encoding="utf-8")
            results["modules_partition"] = str(partition)

    repo_map_path = workspace_p / "repowiki" / "wiki" / "repo-map.md"
    if repo_map_path.exists():
        text = _read_text(repo_map_path)
        new_text, rm_status = _ensure_repo_map_entry(text, name, layout)
        if new_text != text:
            _write_text(repo_map_path, new_text)
        results["repo_map"] = rm_status
    else:
        results["repo_map"] = "skipped (repowiki/wiki/repo-map.md not found)"

    errors: list[str] = []
    if clone:
        results["clone"] = _clone_repo(workspace_p, name, url, clone_timeout, update=update)
        if results["clone"]["status"] == "error":
            errors.append(f"{name}: {results['clone']['detail']}")
            results["warnings"] = [
                "clone/update failed but registration is complete — fix the reported "
                "problem, then re-run codewiki setup --mode multi or ./bootstrap.sh"
            ]
    results["errors"] = errors

    # Centralized layout: the cloned repo's AGENTS.md may carry a CodeWiki
    # usage block pointing at an in-repo repowiki that no longer exists.
    if layout == LAYOUT_CENTRALIZED and (
        not clone or results.get("clone", {}).get("status") in {"ok", "skipped", "updated"}
    ):
        repo_dir = workspace_p / name
        if repo_dir.is_dir():
            from codewiki.mcp.tools.agents_md import remove_codewiki_block

            results["agents_md_codewiki_block"] = remove_codewiki_block(str(repo_dir))
        else:
            results["agents_md_codewiki_block"] = "skipped (repo directory not present)"

    results["status"] = "partial" if errors else "ok"
    if layout == LAYOUT_CENTRALIZED:
        results["next_steps"] = (
            f"Repo {name!r} registered (centralized layout; no in-repo repowiki). "
            f"Knowledge partition scaffolded at repowiki/wiki/modules/{name}/. "
            "Next: run analyze_repo for this repo to populate the workspace "
            f"knowledge base, then fill its 业务概述 section in repo-map.md."
        )
    else:
        results["next_steps"] = (
            f"Repo {name!r} registered. Next: run init_wiki / analyze_repo with "
            f"repo_path=<workspace>/{name}, then fill its 业务概述 section in "
            "repowiki/wiki/repo-map.md. On POSIX run: chmod +x bootstrap.sh"
        )
    return json.dumps(results, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# Removal primitives
# ---------------------------------------------------------------------------


def _remove_entry_from_table(
    text: str, table_re: re.Pattern, line_re: re.Pattern
) -> tuple[str, bool]:
    """Remove the first line matching ``line_re`` from the table body."""
    m = table_re.search(text)
    if not m:
        return text, False
    head, body, tail = m.group(1), m.group(2), m.group(3)
    removed = False
    kept: list[str] = []
    for ln in body.split("\n"):
        if not removed and line_re.match(ln):
            removed = True
        else:
            kept.append(ln)
    if not removed:
        return text, False
    return text[: m.start()] + head + "\n".join(kept) + tail + text[m.end() :], True


def _remove_gitignore_line(workspace_p: Path, name: str) -> dict:
    path = workspace_p / ".gitignore"
    if not path.exists():
        return {"status": "skipped", "detail": ".gitignore not found"}
    target = f"/{name}/"
    lines = _read_text(path).split("\n")
    kept = [ln for ln in lines if ln.strip() != target]
    if len(kept) != len(lines):
        _write_text(path, "\n".join(kept))
        return {"status": "removed"}
    return {"status": "not_found"}


def _remove_repo_map_entry(text: str, name: str) -> tuple[str, dict]:
    """Remove the nav-table row and detail section for one repo from repo-map text."""
    result = {"nav_row": "not_found", "section": "not_found"}
    dir_cell = f"`{name}/`"
    lines = text.split("\n")

    kept = [ln for ln in lines if not (ln.startswith("|") and dir_cell in ln)]
    result["nav_row"] = "removed" if len(kept) != len(lines) else "not_found"
    lines = kept

    heading = f"## {name}（`{name}/`）"
    start = None
    for i, ln in enumerate(lines):
        if ln.startswith(heading):
            start = i
            break
    if start is not None:
        end = len(lines)
        for j in range(start + 1, len(lines)):
            if lines[j].startswith("## ") or lines[j].startswith(_REPO_MAP_NEW_REPO_COMMENT):
                end = j
                break
        del lines[start:end]
        result["section"] = "removed"

    new_text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
    return new_text, result


def _cleanup_centralized_knowledge(workspace_p: Path, name: str) -> dict:
    """Remove a deregistered repo's knowledge from a centralized workspace.

    Ticket 10. Two phases:

    1. Delete the repo's modules partition ``wiki/modules/<name>/`` (tracked
       by the harness git — recoverable via version control).
    2. Scrub the repo from shared-pool provenance, page by page under a file
       lock: pages with several sources lose just this one; pages whose ONLY
       source was the repo keep their content but are untagged — they become
       global/orphans that ``lint_wiki``'s layout_violations check surfaces
       for a human decision (knowledge is never auto-deleted).
    """
    import shutil

    from codewiki.src.locks import file_lock
    from codewiki.mcp.tools.workspace_layout import merge_provenance, read_provenance

    result: dict = {"modules_partition": "not_present", "pages_updated": 0, "pages_orphaned": 0}

    partition = workspace_p / "repowiki" / "wiki" / "modules" / name
    if partition.exists():
        shutil.rmtree(partition, ignore_errors=True)
        result["modules_partition"] = "deleted"

    shared_dirs = [
        workspace_p / "repowiki" / "wiki" / "entities",
        workspace_p / "repowiki" / "wiki" / "concepts",
        workspace_p / "repowiki" / "wiki" / "sources",
        workspace_p / "repowiki" / "wiki" / "comparisons",
        workspace_p / "repowiki" / "wiki" / "queries",
        workspace_p / "repowiki" / "notes",
    ]
    for d in shared_dirs:
        if not d.is_dir():
            continue
        for page in sorted(d.glob("*.md")):
            try:
                with file_lock(page) as f:
                    text = f.read()
                prov = read_provenance(text)
                if name not in prov:
                    continue
                remaining = sorted(p for p in prov if p != name)
                scope = remaining if remaining else "global"
                new_text = merge_provenance(text, None, None, explicit_scope=scope)
                if new_text == text:
                    continue
                with file_lock(page) as f:
                    f.seek(0)
                    f.write(new_text)
                    f.truncate()
                if remaining:
                    result["pages_updated"] += 1
                else:
                    result["pages_orphaned"] += 1
            except OSError as e:
                logger.warning("provenance cleanup of %s failed: %s", page, e)

    return result


def _read_json(path: Path):
    try:
        return json.loads(_read_text(path))
    except (OSError, json.JSONDecodeError):
        return None


def _cleanup_analysis_artifacts(workspace_p: Path, name: str) -> dict:
    """Scrub a deregistered repo from ``analyze_workspace`` artifacts.

    ``analyze_workspace`` persists cross-service topology under
    ``<workspace>/repowiki/.meta/`` (legacy: ``workspace-wiki/.meta/``) and
    renders a generated ``repowiki/overview.md``.  These are re-derivable
    caches, not knowledge — removal filters the repo out deterministically
    instead of waiting for a re-analysis (``query_cross_service`` reads the
    .meta files directly and would keep returning ghost routes):

    - ``workspace_routes.json``: drop routes whose ``repo_name`` is the repo.
    - ``cross_service_links.json``: drop links touching the repo on either
      side (``client_repo`` / ``server_repo``).
    - ``infra_services.json``: drop services whose ``source_path`` lives
      inside the repo.  Entries without ``source_path`` (pre-attribution
      caches) are kept — attribution is unknown, so they stay.
    - ``overview.md``: drop the repo's Services row, its Service Overviews
      bullet, and Infrastructure rows for the dropped services.

    Missing files or unparseable JSON are skipped, never fatal.
    """
    result: dict = {"routes_removed": 0, "links_removed": 0, "infra_removed": []}

    meta_dirs = [workspace_p / "repowiki" / ".meta"]
    legacy_meta = workspace_p / "workspace-wiki" / ".meta"
    if legacy_meta.is_dir():
        meta_dirs.append(legacy_meta)

    for meta_dir in meta_dirs:
        routes_path = meta_dir / "workspace_routes.json"
        routes = _read_json(routes_path) if routes_path.exists() else None
        if isinstance(routes, list):
            kept = [r for r in routes if not (isinstance(r, dict) and r.get("repo_name") == name)]
            dropped = len(routes) - len(kept)
            if dropped:
                _write_text(routes_path, json.dumps(kept, ensure_ascii=False, indent=2))
            result["routes_removed"] += dropped

        links_path = meta_dir / "cross_service_links.json"
        links = _read_json(links_path) if links_path.exists() else None
        if isinstance(links, list):
            kept = [
                link
                for link in links
                if not (
                    isinstance(link, dict)
                    and (link.get("client_repo") == name or link.get("server_repo") == name)
                )
            ]
            dropped = len(links) - len(kept)
            if dropped:
                _write_text(links_path, json.dumps(kept, ensure_ascii=False, indent=2))
            result["links_removed"] += dropped

        infra_path = meta_dir / "infra_services.json"
        infra = _read_json(infra_path) if infra_path.exists() else None
        if isinstance(infra, dict):
            prefix = name + "/"
            dropped_names = [
                svc_name
                for svc_name, svc in infra.items()
                if isinstance(svc, dict)
                and svc.get("source_path", "").replace("\\", "/").startswith(prefix)
            ]
            if dropped_names:
                kept_infra = {k: v for k, v in infra.items() if k not in dropped_names}
                _write_text(infra_path, json.dumps(kept_infra, ensure_ascii=False, indent=2))
                result["infra_removed"].extend(dropped_names)

    result["overview"] = _remove_repo_from_overview(
        workspace_p / "repowiki" / "overview.md", name, result["infra_removed"]
    )
    return result


def _remove_repo_from_overview(overview_path: Path, name: str, infra_removed: list) -> dict:
    """Strip one repo's rows from the generated workspace overview.md.

    Patterns mirror the generator in ``workspace_analyzer._generate_overview``:
    ``| <name> |`` Services row, ``- [<name>](...)`` / ``- <name> —`` Service
    Overviews bullet, and ``| <svc> |`` Infrastructure rows for services that
    were attributed to the repo.
    """
    if not overview_path.exists():
        return "skipped (overview.md not found)"
    status = {"services_row": "not_found", "overviews_bullet": "not_found", "infra_rows": 0}
    text = _read_text(overview_path)
    lines = text.split("\n")

    kept = [ln for ln in lines if not ln.startswith(f"| {name} |")]
    status["services_row"] = "removed" if len(kept) != len(lines) else "not_found"
    lines = kept

    kept = [
        ln for ln in lines if not (ln.startswith(f"- [{name}](") or ln.startswith(f"- {name} — "))
    ]
    status["overviews_bullet"] = "removed" if len(kept) != len(lines) else "not_found"
    lines = kept

    if infra_removed:
        before = len(lines)
        lines = [
            ln for ln in lines if not any(ln.startswith(f"| {svc} |") for svc in infra_removed)
        ]
        status["infra_rows"] = before - len(lines)

    new_text = "\n".join(lines)
    if new_text != text:
        _write_text(overview_path, new_text)
    return status


def handle_remove_workspace_repo(arguments: dict) -> str:
    """Deregister a business repo from an initialized workspace.

    Removes the entry from bootstrap.sh / bootstrap.ps1, the ``/<name>/``
    line from .gitignore and the nav row + section from repo-map.md, scrubs
    the repo from analyze_workspace's persisted artifacts (.meta topology +
    generated overview.md), and keeps the local clone directory untouched.

    Parameters (from arguments dict):
        workspace_path: Workspace root (default: cwd).
        name: Registered subdirectory name of the business repo (required).
    """
    workspace_path = (arguments.get("workspace_path") or "").strip()
    name = (arguments.get("name") or "").strip()

    if not workspace_path:
        workspace_path = os.getcwd()
    workspace_p = Path(workspace_path).resolve()

    if not workspace_p.exists():
        return _err(f"workspace_path does not exist: {workspace_p}")
    if not workspace_p.is_dir():
        return _err(f"workspace_path is not a directory: {workspace_p}")
    if not name or not _NAME_RE.match(name) or name in (".", ".."):
        return _err(
            f"illegal repo directory name {name!r}: only letters, digits, '.', '_' and '-' are allowed"
        )

    info, err = _load_tables(workspace_p)
    if err:
        return _err(err)
    if name not in info["sh_entries"] and name not in info["ps_entries"]:
        return _err(f"repo {name!r} is not registered in this workspace; nothing to remove")

    results: dict = {"workspace_path": str(workspace_p), "name": name}

    sh_line = re.compile(rf'^\s*\["{re.escape(name)}"\]\s*=\s*"[^"]*"\s*$')
    ps_line = re.compile(rf'^\s*"{re.escape(name)}"\s*=\s*"[^"]*"\s*$')

    sh_text, sh_removed = _remove_entry_from_table(info["sh_text"], _SH_TABLE_RE, sh_line)
    if sh_removed:
        _write_text(info["sh_path"], sh_text)
    ps_text, ps_removed = _remove_entry_from_table(info["ps_text"], _PS_TABLE_RE, ps_line)
    if ps_removed:
        _write_text(info["ps_path"], ps_text)
    results["bootstrap_sh"] = "removed" if sh_removed else "not_found"
    results["bootstrap_ps1"] = "removed" if ps_removed else "not_found"

    results["gitignore"] = _remove_gitignore_line(workspace_p, name)

    repo_map_path = workspace_p / "repowiki" / "wiki" / "repo-map.md"
    if repo_map_path.exists():
        text = _read_text(repo_map_path)
        new_text, rm_status = _remove_repo_map_entry(text, name)
        if new_text != text:
            _write_text(repo_map_path, new_text)
        results["repo_map"] = rm_status
    else:
        results["repo_map"] = "skipped (repowiki/wiki/repo-map.md not found)"

    # Centralized layout (ticket 10): also clean the workspace knowledge base —
    # the repo's modules partition and its shared-pool provenance. Colocated
    # workspaces have no shared knowledge to clean.
    if read_layout(workspace_p) == LAYOUT_CENTRALIZED:
        results["knowledge_cleanup"] = _cleanup_centralized_knowledge(workspace_p, name)

    # analyze_workspace artifacts (.meta topology + generated overview) are
    # workspace-level, re-derivable caches under either layout — filter the
    # repo out so query_cross_service stops returning ghost routes for it.
    results["analysis_cleanup"] = _cleanup_analysis_artifacts(workspace_p, name)

    # Deregistration never deletes the local business-repo directory. The
    # clone may contain uncommitted work and must be removed explicitly by its owner.
    dest = workspace_p / name
    results["directory"] = "kept" if dest.exists() else "not present"

    results["status"] = "ok"
    results["next_steps"] = (
        f"Repo {name!r} deregistered. The local directory <workspace>/{name} was kept. "
        "Review it before removing it manually; verify the harness changes with git status."
    )
    return json.dumps(results, ensure_ascii=False, indent=2)
