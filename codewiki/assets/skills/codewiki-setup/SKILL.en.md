---
name: codewiki-setup
description: "Manually upgrade codewiki-plus, refresh skills, and idempotently configure a single-repo or multi-repo workspace (mode confirmation, hooks, MCP, skills, and business-repo registration)"
disable-model-invocation: true
---

# codewiki-setup

Install or upgrade `codewiki-plus` and finish single-repo or multi-repo workspace wiring. This skill does not generate Wiki content or call an LLM.

## 1. Confirm the workspace mode

1. Read `repowiki/.meta/workspace.json` in the target root.
2. Reuse a saved `setup.mode` without asking again. If the user's request conflicts with the saved mode or layout, stop instead of switching in place.
3. If the file or `setup.mode` is missing, use the host's structured question tool once to make the user explicitly choose `single` (the current repository) or `multi` (a multi-repo root workspace). Stop without a choice; never guess a default.
4. For `multi`, a new workspace defaults to `centralized`. An existing multi-repo workspace without layout configuration defaults to `colocated` and keeps its current layout without migration. Reuse any saved layout.
5. Stop on unreadable configuration or invalid fields, and report the path and reason.

## 2. Install or upgrade the package

```
pip install --upgrade codewiki-plus
```

If `pip` is unavailable, use `python -m pip install --upgrade codewiki-plus`. Stop on installation failure; do not run setup until it is fixed.

After upgrading the package, always continue with `codewiki setup` in the next step. Its skill stage refreshes skill snapshots from the new version into each agent directory. The `codewiki-*` skills under agent directories are generated artifacts and must not be maintained manually.

## 3. Run setup

Run from the target root and append only explicitly selected options:

```
codewiki setup --mode <single|multi> [--layout <centralized|colocated>] [--ide <host>] [--capture <on|off>] [--lang <zh|en>] [--repo <URL> --repo <URL> ...]
```

- Omit `--mode` when a mode is already saved; use `--layout` only for `multi`.
- Use `--repo` only for `multi`; repeat it to register and clone business repositories.
- If `codewiki` is not on PATH, use `python -m codewiki setup`.
- setup saves the mode and layout, wires hooks/session capture, creates or merges `.mcp.json`, and syncs skills. In `multi` mode it also initializes the root workspace and processes business repositories.

## 4. Flag semantics

- `--workspace-only`: for `multi` only; perform workspace initialization and business-repo registration/cloning, skipping hooks, `.mcp.json`, and skill sync.
- `--dry-run`: preview every plan without writing files, cloning, or initializing Git.
- `--update`: for `multi` only; run `git fetch origin` and `git merge --ff-only @{upstream}` only on clean, registered business repositories. Updates are off by default; setup never runs pull, reset, rebase, or branch switching.
- `--force`: overwrite only manually modified CodeWiki-managed content. It does not delete directories, reset Git, switch layouts, commit, or push. Add it only when the user explicitly accepts the overwrite.

## 5. Reruns and safety boundaries

- Keep reruns idempotent: complete only missing or failed steps. Preserve successful results, fix the reported cause, and rerun the same command without rolling back successes.
- After a new member pulls the multi-repo root, rerun `codewiki setup` or run `./bootstrap.sh` / `.\bootstrap.ps1` from the root to clone registered business repositories automatically.
- Never upgrade an ordinary non-empty single repository to `multi` in place; use an empty parent directory or a separate multi-repo root.
- Reuse an SSH agent or Git credential helper. Never store tokens/passwords in URLs, registration tables, or logs; redact user information and sensitive query parameters in logs.
- Deregistering a business repository removes only its registration and references; keep the local directory.
- Initialize or generate a Wiki only on a separate explicit request; setup never triggers it automatically.

This is a manual entry point (`disable-model-invocation: true`) invoked explicitly by the user. `codewiki-setup` itself is published and upgraded independently through the skill marketplace; package synchronization only refreshes the `codewiki-*` skill snapshots in each project.
