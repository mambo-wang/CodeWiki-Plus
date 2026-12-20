"""发布闸门 + 回滚日志（S2-B / ADR-0021）—— PG1..PG12、PG16、PG17。

覆盖 ``codewiki.mcp.tools.publish_gate`` 的契约：一次尝试只取一次镜像（首个镜像
胜出）、闸门只回滚未通过的页面、通过即清理日志、无日志/坏日志一律 fail-open，
以及备份文件永不进 git 暂存区。

页面正文一律写成 ≥200 字节的"像样"内容——闸门的 ``page_too_small`` 是硬拦截，
测试用真实阈值而不是把阈值调低来迁就夹具。
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from codewiki.mcp.tools import job_state as js
from codewiki.mcp.tools import publish_gate as pg
from codewiki.mcp.tools.page_manifest import load_manifest, save_manifest, upsert_page
from codewiki.src import git_sync
from codewiki.src.git_sync import auto_stage

FRONTMATTER = "---\ntype: module\ntitle: Auth\n---\n\n"
# 约 360 字节正文：稳稳高于 conventions.publish.min_page_bytes（200）。
BODY = "## Responsibilities\n\n" + (
    "The auth module validates tokens and issues sessions for callers. " * 6
)
TINY_BODY = "stub\n"

# 同一段重复三次：repeated_chars >= 200 且占比 >= 0.05，
# 正好是 page_degeneration 标记为 repeated_paragraph 的形态。
REPEATED = "The gateway retries the upstream call with exponential backoff and jitter. " * 3


@pytest.fixture
def wiki(tmp_path: Path) -> tuple[Path, Path]:
    """``(repo, output_dir)``：带可发现的 ``.meta/``，且没有 schema.yaml。"""
    repo = tmp_path / "repo"
    out = repo / "repowiki"
    (out / ".meta").mkdir(parents=True)
    return repo, out


def _write_page(out: Path, key: str, *, body: str = BODY, frontmatter: bool = True) -> Path:
    path = out / key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text((FRONTMATTER if frontmatter else "") + body, encoding="utf-8")
    return path


def _write_schema(out: Path, data: dict) -> None:
    import yaml

    from codewiki.mcp.tools.page_router import invalidate_schema_cache

    (out / "schema.yaml").write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    # load_schema 按 output_dir 缓存；测试中途写入的 schema 必须生效。
    invalidate_schema_cache(out)


def _job(repo: Path, out: Path, planned: list[str]) -> dict:
    job = js.start_job(repo, out)
    assert job is not None
    js.record_planned(repo, out, planned)
    return job


# --- snapshot ---------------------------------------------------------------


def test_snapshot_keeps_the_first_image_per_job_and_page(wiki):
    """PG1：幂等——重跑同一 job 时首个镜像胜出。"""
    repo, out = wiki
    page = _write_page(out, "wiki/modules/Auth.md")
    before = page.read_text(encoding="utf-8")
    job = _job(repo, out, ["Auth"])

    first = pg.snapshot_owed_pages(repo, out, ["wiki/modules/Auth.md"], job_id=job["job_id"])
    assert first["enabled"] is True
    assert first["recorded"] == ["wiki/modules/Auth.md"]

    # 本轮尝试改写了页面；第二次快照绝不能把它拍成基线。
    page.write_text(FRONTMATTER + "rewritten by the attempt\n", encoding="utf-8")
    second = pg.snapshot_owed_pages(repo, out, ["wiki/modules/Auth.md"], job_id=job["job_id"])

    assert second["recorded"] == []
    assert second["skipped"] == ["wiki/modules/Auth.md"]
    journal = json.loads(pg.journal_path(repo, out, job["job_id"]).read_text(encoding="utf-8"))
    assert len(journal["entries"]) == 1
    entry = journal["entries"][0]
    backup = pg.journal_dir(repo, out, job["job_id"]) / entry["backup"]
    assert backup.read_text(encoding="utf-8") == before


def test_snapshot_distinguishes_overwrite_from_create(wiki):
    """PG2：已存在 → overwrite + 字节镜像；不存在 → create + 无备份。"""
    repo, out = wiki
    _write_page(out, "wiki/modules/Auth.md")
    job = _job(repo, out, ["Auth", "New"])

    pg.snapshot_owed_pages(
        repo, out, ["wiki/modules/Auth.md", "wiki/modules/New.md"], job_id=job["job_id"]
    )

    journal = json.loads(pg.journal_path(repo, out, job["job_id"]).read_text(encoding="utf-8"))
    actions = {e["page_key"]: e for e in journal["entries"]}
    assert actions["wiki/modules/Auth.md"]["action"] == "overwrite"
    assert actions["wiki/modules/Auth.md"]["pre_bytes"] > 0
    assert actions["wiki/modules/New.md"]["action"] == "create"
    assert actions["wiki/modules/New.md"]["backup"] is None


# --- validation -------------------------------------------------------------


def test_validate_pages_blocks_missing_small_and_broken_frontmatter(wiki):
    """PG3：缺页 / 正文过短 / frontmatter 不可用都是硬拦截。"""
    _repo, out = wiki
    _write_page(out, "wiki/modules/Small.md", body=TINY_BODY)
    _write_page(out, "wiki/modules/NoFm.md", frontmatter=False)

    issues = pg.validate_pages(
        out, ["wiki/modules/Small.md", "wiki/modules/NoFm.md", "wiki/modules/Gone.md"]
    )
    codes = {(i["page_key"], i["code"]) for i in issues}

    assert ("wiki/modules/Gone.md", "page_missing") in codes
    assert ("wiki/modules/Small.md", "page_too_small") in codes
    assert ("wiki/modules/NoFm.md", "frontmatter_invalid") in codes
    assert {i["severity"] for i in issues if i["code"] != "depth_warning"} == {"block"}


def test_depth_findings_never_block(wiki):
    """PG4：深度告警是提示级——闸门不得因此回滚。"""
    _repo, out = wiki
    _write_page(out, "wiki/modules/Auth.md")

    issues = pg.validate_pages(out, ["wiki/modules/Auth.md"])

    assert "depth_warning" in {i["code"] for i in issues}
    assert all(i["severity"] == "advisory" for i in issues)


def test_degeneration_blocks_only_when_configured_as_error(wiki):
    """PG5：默认 warning 级别不产生拦截；severity: error 才拦。"""
    _repo, out = wiki
    _write_page(out, "wiki/modules/Auth.md", body="\n\n".join([REPEATED] * 3))

    default_issues = pg.validate_pages(out, ["wiki/modules/Auth.md"])
    assert "page_degenerated" not in {i["code"] for i in default_issues}

    _write_schema(out, {"lint": {"page_degeneration": {"enabled": True, "severity": "error"}}})
    strict_issues = pg.validate_pages(out, ["wiki/modules/Auth.md"])
    degenerated = [i for i in strict_issues if i["code"] == "page_degenerated"]
    assert degenerated and degenerated[0]["severity"] == "block"


# --- publish / rollback -----------------------------------------------------


def test_clean_attempt_clears_the_journal(wiki):
    """PG6：全部通过 → 不回滚，日志目录被清掉。"""
    repo, out = wiki
    _write_page(out, "wiki/modules/Auth.md")
    job = _job(repo, out, ["Auth"])
    pg.snapshot_owed_pages(repo, out, ["wiki/modules/Auth.md"], job_id=job["job_id"])

    report = pg.publish_or_rollback(
        repo, out, job=js.load_job(repo, out), owed_keys=["wiki/modules/Auth.md"]
    )

    assert report is not None
    assert report["blocked"] == 0
    assert report["rolled_back"] == 0
    assert not pg.journal_dir(repo, out, job["job_id"]).exists()


def test_rollback_restores_only_the_failed_pages(wiki):
    """PG7：只回滚未通过的页面，通过的保留新内容；台账撤销 written。"""
    repo, out = wiki
    auth = _write_page(out, "wiki/modules/Auth.md")
    core = _write_page(out, "wiki/modules/Core.md")
    auth_before = auth.read_text(encoding="utf-8")
    job = _job(repo, out, ["Auth", "Core"])
    pg.snapshot_owed_pages(
        repo, out, ["wiki/modules/Auth.md", "wiki/modules/Core.md"], job_id=job["job_id"]
    )

    auth.write_text(FRONTMATTER + TINY_BODY, encoding="utf-8")
    core.write_text(FRONTMATTER + BODY.replace("validates", "verifies"), encoding="utf-8")
    for stem in ("Auth", "Core"):
        js.mark_page_written(
            repo, out, f"{stem}.md", page_type="module", page_key=f"wiki/modules/{stem}.md"
        )

    report = pg.publish_or_rollback(
        repo,
        out,
        job=js.load_job(repo, out),
        owed_keys=["wiki/modules/Auth.md", "wiki/modules/Core.md"],
    )

    assert report["mode"] == "enforce"
    assert report["blocked"] == 1
    assert report["rolled_back"] == 1
    assert auth.read_text(encoding="utf-8") == auth_before
    assert "verifies" in core.read_text(encoding="utf-8")

    after = js.load_job(repo, out)
    assert js.missing_pages(after) == ["Auth"]
    assert [e["code"] for e in after["degraded"]] == ["page_too_small"]
    assert not pg.journal_dir(repo, out, job["job_id"]).exists()


def test_rollback_deletes_a_failed_new_page_and_its_manifest_entry(wiki):
    """PG8：本次新建且未通过的页面被删除，manifest 条目一并撤销。"""
    repo, out = wiki
    job = _job(repo, out, ["New"])
    pg.snapshot_owed_pages(repo, out, ["wiki/modules/New.md"], job_id=job["job_id"])

    page = _write_page(out, "wiki/modules/New.md", body=TINY_BODY)
    manifest = load_manifest(out)
    upsert_page(manifest, "wiki/modules/New.md", {"files": ["a.py"], "components": []})
    save_manifest(out, manifest)
    js.mark_page_written(repo, out, "New.md", page_type="module", page_key="wiki/modules/New.md")

    report = pg.publish_or_rollback(
        repo, out, job=js.load_job(repo, out), owed_keys=["wiki/modules/New.md"]
    )

    assert report["rolled_back"] == 1
    assert not page.exists()
    assert "wiki/modules/New.md" not in load_manifest(out)["pages"]
    assert js.missing_pages(js.load_job(repo, out)) == ["New"]


def test_observe_mode_reports_without_rolling_back(wiki):
    """PG9：mode=observe 只报告——不回滚、不写 degraded；日志与镜像照样清掉。"""
    repo, out = wiki
    _write_schema(out, {"conventions": {"publish": {"mode": "observe"}}})
    page = _write_page(out, "wiki/modules/Auth.md")
    job = _job(repo, out, ["Auth"])
    pg.snapshot_owed_pages(repo, out, ["wiki/modules/Auth.md"], job_id=job["job_id"])

    page.write_text(FRONTMATTER + TINY_BODY, encoding="utf-8")
    broken = page.read_text(encoding="utf-8")

    report = pg.publish_or_rollback(
        repo, out, job=js.load_job(repo, out), owed_keys=["wiki/modules/Auth.md"]
    )

    assert report["mode"] == "observe"
    assert report["blocked"] == 1
    assert report["rolled_back"] == 0
    assert page.read_text(encoding="utf-8") == broken
    assert not pg.journal_path(repo, out, job["job_id"]).exists()
    assert js.load_job(repo, out)["degraded"] == []


def test_min_page_bytes_is_configurable(wiki):
    """阈值来自 conventions.publish.min_page_bytes，而不是写死的常量。"""
    _repo, out = wiki
    _write_schema(out, {"conventions": {"publish": {"min_page_bytes": 0}}})
    _write_page(out, "wiki/modules/Small.md", body=TINY_BODY)

    issues = pg.validate_pages(out, ["wiki/modules/Small.md"])

    assert "page_too_small" not in {i["code"] for i in issues}


def test_unreadable_page_blocks_as_page_unreadable(wiki):
    """PG16：页面不是合法 UTF-8 时记 page_unreadable 阻断项，而不是崩溃。"""
    _repo, out = wiki
    page = _write_page(out, "wiki/modules/Broken.md")
    page.write_bytes(b"\xff\xfe\x00 not utf-8")

    issues = pg.validate_pages(out, ["wiki/modules/Broken.md"])

    assert [(i["page_key"], i["code"], i["severity"]) for i in issues] == [
        ("wiki/modules/Broken.md", "page_unreadable", "block")
    ]


def test_mode_off_disables_the_gate_and_the_snapshot(wiki):
    """PG17：mode=off 三态之一——不建快照、闸门返回 None（视同没跑）。"""
    repo, out = wiki
    _write_schema(out, {"conventions": {"publish": {"mode": "off"}}})
    page = _write_page(out, "wiki/modules/Auth.md", body=TINY_BODY)
    job = _job(repo, out, ["Auth"])

    snap = pg.snapshot_owed_pages(repo, out, ["wiki/modules/Auth.md"], job_id=job["job_id"])
    assert snap["enabled"] is False
    assert not pg.journal_dir(repo, out, job["job_id"]).exists()

    assert (
        pg.publish_or_rollback(
            repo, out, job=js.load_job(repo, out), owed_keys=["wiki/modules/Auth.md"]
        )
        is None
    )
    assert page.read_text(encoding="utf-8").endswith(TINY_BODY)


def test_mode_off_cleans_a_leftover_journal(wiki):
    """PG17 补：先按 enforce 建快照，再把 mode 改成 off——闸门返回 None 并清掉存量日志。"""
    repo, out = wiki
    page = _write_page(out, "wiki/modules/Auth.md", body=TINY_BODY)
    job = _job(repo, out, ["Auth"])
    snap = pg.snapshot_owed_pages(repo, out, ["wiki/modules/Auth.md"], job_id=job["job_id"])
    assert snap["enabled"] is True
    assert pg.journal_path(repo, out, job["job_id"]).is_file()

    _write_schema(out, {"conventions": {"publish": {"mode": "off"}}})

    assert (
        pg.publish_or_rollback(
            repo, out, job=js.load_job(repo, out), owed_keys=["wiki/modules/Auth.md"]
        )
        is None
    )
    assert not pg.journal_dir(repo, out, job["job_id"]).exists()
    assert page.read_text(encoding="utf-8").endswith(TINY_BODY)


# --- fail-open --------------------------------------------------------------


def test_no_journal_means_no_gate(wiki):
    """PG10：没有日志就没有闸门——调用方拿到的必须是 None。"""
    repo, out = wiki
    job = _job(repo, out, ["Auth"])

    assert pg.publish_or_rollback(repo, out, job=job, owed_keys=["wiki/modules/Auth.md"]) is None


def test_corrupt_journal_fails_open(wiki):
    """PG11：日志损坏不得阻断关闭流程，也不得动页面。"""
    repo, out = wiki
    page = _write_page(out, "wiki/modules/Auth.md", body=TINY_BODY)
    job = _job(repo, out, ["Auth"])
    jpath = pg.journal_path(repo, out, job["job_id"])
    jpath.parent.mkdir(parents=True, exist_ok=True)
    jpath.write_text("{not json", encoding="utf-8")

    assert (
        pg.publish_or_rollback(
            repo, out, job=js.load_job(repo, out), owed_keys=["wiki/modules/Auth.md"]
        )
        is None
    )
    assert page.is_file()
    assert js.load_job(repo, out)["degraded"] == []


# --- staging ----------------------------------------------------------------


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


def _staged(repo: Path) -> list[str]:
    out = _git(repo, "diff", "--cached", "--name-only").stdout
    return [line for line in out.splitlines() if line.strip()]


def test_journal_backups_are_never_staged(tmp_path):
    """PG12：镜像与页面逐字节相同，绝不能进暂存区（即使 .gitignore 落后）。"""
    repo = tmp_path / "repo"
    out = repo / "repowiki"
    backup_dir = out / ".meta" / "publish" / "job1" / "backup" / "wiki" / "modules"
    backup_dir.mkdir(parents=True)
    _git(tmp_path, "init", "-q", str(repo))
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "test")
    backup = backup_dir / "Auth.md"
    backup.write_text("pre-attempt image", encoding="utf-8")

    git_sync._wiki_root_cache.clear()
    git_sync._stage_decisions.clear()
    auto_stage(backup, _force=True)

    assert _staged(repo) == []

    # 对照组：同一 wiki 根下的普通页面照常进暂存区。
    page = _write_page(out, "wiki/modules/Auth.md")
    auto_stage(page, _force=True)
    assert _staged(repo) == ["repowiki/wiki/modules/Auth.md"]
