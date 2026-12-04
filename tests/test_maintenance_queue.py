"""Ticket 03 (maintenance queue) unit tests.

Covers:
- _build_maintenance_queue aggregation by page
- severity-sorted ordering (health score as internal signal)
- fix_action static mapping per check
- repo-level issues (no file) grouped under "<repo>"
"""

from __future__ import annotations

from codewiki.mcp.tools.wiki_lint import _build_maintenance_queue


def _issue(check="stale_refs", severity="error", file="wiki/modules/Auth.md", **extra):
    return {"check": check, "severity": severity, "file": file, **extra}


def test_queue_aggregates_issues_by_page():
    issues = [
        _issue(severity="error"),
        _issue(check="orphan_pages", severity="warning"),
        _issue(file="wiki/modules/Billing.md", severity="error"),
    ]

    queue = _build_maintenance_queue(issues)

    by_file = {e["file"]: e for e in queue}
    assert by_file["wiki/modules/Auth.md"]["issue_count"] == 2
    assert by_file["wiki/modules/Billing.md"]["issue_count"] == 1


def test_queue_sorts_by_health_score_ascending():
    # Auth: 2 errors → 80; Billing: 1 error → 90. Auth first.
    issues = [
        _issue(severity="error"),
        _issue(check="broken_links", severity="error"),
        _issue(file="wiki/modules/Billing.md", severity="error"),
    ]

    queue = _build_maintenance_queue(issues)

    assert [e["file"] for e in queue] == [
        "wiki/modules/Auth.md",
        "wiki/modules/Billing.md",
    ]
    assert queue[0]["health_score"] == 80
    assert queue[1]["health_score"] == 90


def test_queue_fix_actions_from_static_mapping():
    issues = [
        _issue(check="stale_refs", severity="error"),
        _issue(check="orphan_pages", severity="warning"),
    ]

    queue = _build_maintenance_queue(issues)

    actions = queue[0]["fix_actions"]
    assert any("broken reference" in a for a in actions)
    assert any("incoming link" in a for a in actions)


def test_queue_deduplicates_fix_actions_per_page():
    issues = [
        _issue(check="stale_refs", severity="error"),
        _issue(check="stale_refs", severity="error"),
    ]

    queue = _build_maintenance_queue(issues)

    assert queue[0]["fix_actions"] == [
        "Fix the broken reference (update target or remove), then re-run lint_wiki."
    ]


def test_queue_groups_repo_level_issues_under_repo_key():
    issues = [
        {"check": "cycles", "severity": "info", "message": "circular dependency"},
        _issue(severity="error"),
    ]

    queue = _build_maintenance_queue(issues)

    by_file = {e["file"]: e for e in queue}
    assert by_file["<repo>"]["issue_count"] == 1
    assert by_file["<repo>"]["by_severity"]["info"] == 1


def test_queue_health_score_floors_at_zero():
    issues = [_issue(severity="error") for _ in range(15)]

    queue = _build_maintenance_queue(issues)

    assert queue[0]["health_score"] == 0


def test_queue_empty_issues_returns_empty_list():
    assert _build_maintenance_queue([]) == []


def test_queue_unknown_check_gets_no_fix_action():
    issues = [_issue(check="mystery_check", severity="warning")]

    queue = _build_maintenance_queue(issues)

    assert queue[0]["fix_actions"] == []
