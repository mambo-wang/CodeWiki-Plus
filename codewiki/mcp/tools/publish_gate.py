"""发布闸门 + 回滚日志（S2-B，ADR-0021）。

生成尝试把页面直接写进正式 wiki——B 方案刻意**不做**生成期间的读隔离
（见 ADR-0021 决策 7）。它换回来的是三件事：

* 每轮尝试在计划点（``save_module_tree`` 之后）拍一次快照，记录本轮欠下的每个页面
  的「尝试前镜像」；
* ``close_session`` 最开头跑一道客观校验闸门；
* 回滚**只碰**未通过闸门的页面，合格页保留新内容。

全程 fail-open：日志缺失/损坏都等于「没有闸门」，绝不让生成失败。日志落在
``<meta>/publish/<job_id>/``，属本机运行态（gitignore，永不暂存）。

边界（ADR-0021 后果）：回滚恢复的是「尝试前镜像」——尝试前的手改被保住，尝试
期间的手改会被覆盖；计划外写入与 shared-pool 页不在快照范围；没有 job 的运行
（legacy CLI）完全没有闸门。

配置走 ``schema.yaml`` 的 ``conventions.publish``：``mode`` 三态
``off`` / ``observe`` / ``enforce``（默认 ``enforce``；``min_page_bytes`` 默认 200）。
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

logger = logging.getLogger(__name__)

PUBLISH_DIRNAME = "publish"
JOURNAL_FILENAME = "journal.json"
BACKUP_DIRNAME = "backup"
SCHEMA_VERSION = 1

DEFAULT_MODE = "enforce"
DEFAULT_MIN_PAGE_BYTES = 200
MAX_ISSUES = 20
_HASH_PREFIX = "sha256:"

# 必需 frontmatter 键——每张生成页都带的两个。
_REQUIRED_FRONTMATTER_KEYS = ("type", "title")

# 进程内串行化快照读改写；跨进程的读改写走 store.locked。
_LOCK = threading.RLock()


# --------------------------------------------------------------------------- #
# 路径与日志读写
# --------------------------------------------------------------------------- #


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _meta_dir(repo_path: str | Path | None, output_dir: str | Path) -> Path:
    """与 job 账本同一个分析状态目录（集中式布局下自动落到对应位置）。"""
    if repo_path:
        try:
            from codewiki.mcp.cache import analysis_meta_dir

            return Path(analysis_meta_dir(Path(repo_path), Path(output_dir)))
        except Exception:  # pragma: no cover - 布局解析失败绝不能弄坏闸门
            logger.debug("analysis_meta_dir failed; falling back to .meta", exc_info=True)
    return Path(output_dir) / ".meta"


def journal_dir(repo_path: str | Path | None, output_dir: str | Path, job_id: str) -> Path:
    """``<meta>/publish/<job_id>/``——一次生成尝试一个目录。"""
    return _meta_dir(repo_path, output_dir) / PUBLISH_DIRNAME / str(job_id)


def journal_path(repo_path: str | Path | None, output_dir: str | Path, job_id: str) -> Path:
    return journal_dir(repo_path, output_dir, job_id) / JOURNAL_FILENAME


def _normalize_key(page_key: str) -> str:
    return str(page_key or "").replace("\\", "/").strip().lstrip("./")


def _is_overview_key(page_key: str) -> bool:
    """是否仓库总览页——路由后的 ``wiki/overview.md`` 或旧布局的都算。"""
    from codewiki.src.config import OVERVIEW_FILENAME

    return Path(_normalize_key(page_key)).name == OVERVIEW_FILENAME


def _target_path(output_dir: str | Path, page_key: str) -> Path | None:
    """页面绝对路径；键越出知识库根目录时返回 None。"""
    od = Path(output_dir).resolve()
    key = _normalize_key(page_key)
    if not key:
        return None
    candidate = (od / key).resolve()
    try:
        candidate.relative_to(od)
    except ValueError:
        return None
    return candidate


def _read_journal(path: Path) -> dict[str, Any] | None:
    """解析后的日志；缺失或损坏返回 None（两者都表示「没有闸门」）。"""
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        logger.warning("publish journal unreadable: %s", path, exc_info=True)
        return None
    if not isinstance(data, dict):
        logger.warning("publish journal malformed: %s", path)
        return None
    entries = data.get("entries")
    if not isinstance(entries, list):
        data["entries"] = []
    return data


def _write_journal(path: Path, journal: dict[str, Any]) -> None:
    from codewiki.src.store import atomic_write, locked

    with locked(path):
        atomic_write(path, json.dumps(journal, ensure_ascii=False, indent=2))


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    """逐字节原子替换（镜像必须原样往返，可能不是 UTF-8 文本）。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / f"{path.name}.tmp.{os.getpid()}.{threading.get_ident()}"
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    finally:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass


def _fingerprint(data: bytes) -> str:
    return _HASH_PREFIX + hashlib.sha256(data).hexdigest()


# --------------------------------------------------------------------------- #
# 快照（一个钩子，在计划点）
# --------------------------------------------------------------------------- #


def _mode_from_schema(output_dir: str | Path) -> str:
    """读 ``conventions.publish.mode``；读不到按默认值处理（fail-open）。"""
    try:
        from codewiki.mcp.tools.page_router import load_schema

        return _publish_config(load_schema(output_dir))[0]
    except Exception:
        logger.debug("publish mode unreadable; using default", exc_info=True)
        return DEFAULT_MODE


def snapshot_owed_pages(
    repo_path: str | Path | None,
    output_dir: str | Path,
    page_keys: Iterable[str],
    *,
    job_id: str,
) -> dict[str, Any]:
    """记录本轮尝试欠下的每个页面的「尝试前镜像」。

    按 ``(job_id, page_key)`` 幂等：**首个镜像**才是正确的「尝试前」基准，
    续跑尝试绝不能把上一轮已经写坏的内容覆盖成基线。``mode=off`` 时整个快照
    不启用（直接返回 ``enabled=False``）。
    """
    result: dict[str, Any] = {"entries": 0, "recorded": [], "skipped": [], "enabled": False}
    if not job_id:
        return result
    if _mode_from_schema(output_dir) == "off":
        return result
    keys = [k for k in (_normalize_key(p) for p in page_keys) if k]
    if not keys:
        return result

    try:
        jdir = journal_dir(repo_path, output_dir, job_id)
        jpath = jdir / JOURNAL_FILENAME
        with _LOCK:
            journal = _read_journal(jpath) or {
                "schema_version": SCHEMA_VERSION,
                "job_id": str(job_id),
                "created_at": _now(),
                "entries": [],
            }
            entries = [e for e in journal.get("entries") or [] if isinstance(e, dict)]
            known = {str(e.get("page_key") or "") for e in entries}
            for key in keys:
                if key in known:
                    result["skipped"].append(key)
                    continue
                target = _target_path(output_dir, key)
                if target is None:
                    logger.warning("publish snapshot skipped escaping page key: %s", key)
                    result["skipped"].append(key)
                    continue
                if target.is_file():
                    try:
                        data = target.read_bytes()
                    except OSError:
                        logger.warning("publish snapshot could not read %s", target, exc_info=True)
                        result["skipped"].append(key)
                        continue
                    backup_rel = f"{BACKUP_DIRNAME}/{key}"
                    backup_path = jdir / backup_rel
                    _atomic_write_bytes(backup_path, data)
                    entries.append(
                        {
                            "page_key": key,
                            "action": "overwrite",
                            "backup": backup_rel,
                            "pre_bytes": len(data),
                            "pre_fingerprint": _fingerprint(data),
                        }
                    )
                else:
                    entries.append(
                        {
                            "page_key": key,
                            "action": "create",
                            "backup": None,
                            "pre_bytes": 0,
                            "pre_fingerprint": None,
                        }
                    )
                known.add(key)
                result["recorded"].append(key)
            journal["entries"] = entries
            _write_journal(jpath, journal)
            result["entries"] = len(entries)
            result["enabled"] = True
        _cleanup_stale_journals(repo_path, output_dir, keep_job_id=str(job_id))
    except Exception:
        logger.warning("publish snapshot failed (non-fatal)", exc_info=True)
    return result


def _cleanup_stale_journals(
    repo_path: str | Path | None, output_dir: str | Path, *, keep_job_id: str
) -> None:
    """清掉更早 job 留下的日志目录（尽力而为）。

    新 job（rebuild）会换 job_id、换新目录；上一轮被中断或失败而没走到
    ``cleanup_journal`` 的旧目录若不在这里清，镜像会随尝试次数无限堆积。
    """
    try:
        root = _meta_dir(repo_path, output_dir) / PUBLISH_DIRNAME
        if not root.is_dir():
            return
        for child in root.iterdir():
            if child.is_dir() and child.name != keep_job_id:
                shutil.rmtree(child, ignore_errors=True)
    except OSError:
        logger.debug("stale publish journal cleanup skipped", exc_info=True)


def cleanup_journal(repo_path: str | Path | None, output_dir: str | Path, job_id: str) -> None:
    """删除一个 job 的日志与镜像（绝不抛异常）。"""
    if not job_id:
        return
    try:
        shutil.rmtree(journal_dir(repo_path, output_dir, job_id), ignore_errors=True)
    except OSError:  # pragma: no cover - rmtree 已吞掉大多数错误
        logger.debug("publish journal cleanup failed", exc_info=True)


# --------------------------------------------------------------------------- #
# 校验
# --------------------------------------------------------------------------- #


def _publish_config(schema: dict[str, Any] | None) -> tuple[str, int]:
    """从 ``conventions.publish`` 读 ``(mode, min_page_bytes)``，缺省值兜底。

    ``mode`` 三态：``off``（不启用闸门）/ ``observe``（只报告）/ ``enforce``
    （拦截并回滚）。未知取值回落到默认 ``enforce``。
    """
    mode = DEFAULT_MODE
    min_bytes = DEFAULT_MIN_PAGE_BYTES
    conventions = (schema or {}).get("conventions") if isinstance(schema, dict) else None
    publish = conventions.get("publish") if isinstance(conventions, dict) else None
    if not isinstance(publish, dict):
        return mode, min_bytes
    raw_mode = str(publish.get("mode") or "").strip().lower()
    if raw_mode in ("off", "observe", "enforce"):
        mode = raw_mode
    raw_min = publish.get("min_page_bytes")
    if isinstance(raw_min, int) and not isinstance(raw_min, bool) and raw_min >= 0:
        min_bytes = raw_min
    return mode, min_bytes


def _issue(page_key: str, code: str, severity: str, detail: str) -> dict[str, Any]:
    return {"page_key": page_key, "code": code, "severity": severity, "detail": detail}


def _frontmatter_error(text: str) -> tuple[str | None, str]:
    """``(错误信息, 正文)``——等价于 ``doc_writer`` 的校验，另加必需键检查。

    ``doc_writer._frontmatter_error`` 是 ``_inject_evidence`` 里的闭包，无法
    import，所以这里把同一套规则重述一遍。
    """
    from codewiki.src.frontmatter import find_frontmatter_end

    def _body(end: int) -> str:
        tail = text[end:]
        newline = tail.find("\n")
        return tail[newline + 1 :] if newline >= 0 else ""

    if not text.startswith("---"):
        return "缺少 frontmatter", text
    try:
        end = find_frontmatter_end(text)
    except ValueError:
        return "frontmatter 缺少闭合 fence", text
    if end < 0:
        return "frontmatter 缺少闭合 fence", text
    try:
        import yaml  # type: ignore[import-untyped]

        data = yaml.safe_load(text[3:end])
    except Exception as exc:  # YAMLError 等
        return f"frontmatter 不是可解析的 YAML：{exc}", _body(end)
    if not isinstance(data, dict):
        return "frontmatter 必须是 YAML mapping", _body(end)
    missing = [k for k in _REQUIRED_FRONTMATTER_KEYS if not str(data.get(k) or "").strip()]
    if missing:
        return f"frontmatter 缺少必需键：{', '.join(missing)}", _body(end)
    return None, _body(end)


def validate_pages(
    output_dir: str | Path,
    page_keys: Iterable[str],
    *,
    schema: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """对 *page_keys* 做客观校验，返回 ``[{page_key, code, severity, detail}]``。

    阻断码：``page_missing`` / ``page_unreadable`` / ``frontmatter_invalid`` /
    ``page_too_small`` / ``page_degenerated``（仅当退化检查报 ``severity: error``）。
    深度告警只做提示——深度检查器本身也只出 warning。
    """
    od = Path(output_dir)
    if schema is None:
        try:
            from codewiki.mcp.tools.page_router import load_schema

            schema = load_schema(od)
        except Exception:
            schema = {}
    _mode, min_bytes = _publish_config(schema)

    issues: list[dict[str, Any]] = []
    for raw_key in page_keys:
        key = _normalize_key(raw_key)
        if not key:
            continue
        target = _target_path(od, key)
        if target is None:
            issues.append(_issue(key, "page_missing", "block", "页面键越出知识库根目录"))
            continue
        if not target.is_file():
            issues.append(_issue(key, "page_missing", "block", "页面不存在或不是文件"))
            continue
        try:
            content = target.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            issues.append(_issue(key, "page_unreadable", "block", f"页面无法按 UTF-8 读取：{exc}"))
            continue

        error, body = _frontmatter_error(content)
        if error:
            issues.append(_issue(key, "frontmatter_invalid", "block", error))

        body_bytes = len(body.encode("utf-8", errors="replace"))
        if body_bytes < min_bytes:
            issues.append(
                _issue(
                    key,
                    "page_too_small",
                    "block",
                    f"正文 {body_bytes} 字节，低于阈值 {min_bytes}",
                )
            )

        try:
            from codewiki.src.page_degeneration import inspect_page_degeneration

            for item in inspect_page_degeneration(content, schema) or []:
                if str(item.get("severity")) == "error":
                    issues.append(
                        _issue(
                            key,
                            "page_degenerated",
                            "block",
                            str(item.get("message") or item.get("kind") or "页内退化"),
                        )
                    )
        except Exception:
            logger.debug("page degeneration check skipped for %s", key, exc_info=True)

        if _page_type_for(key) == "module":
            try:
                from codewiki.src.doc_depth import inspect_document

                warnings = inspect_document(content, schema, page_type="module") or []
            except Exception:
                warnings = []
            if warnings:
                first = str(warnings[0].get("message") or "").strip()
                issues.append(
                    _issue(
                        key,
                        "depth_warning",
                        "advisory",
                        f"{len(warnings)} 条深度告警：{first}",
                    )
                )
    return issues


# --------------------------------------------------------------------------- #
# 发布 / 回滚
# --------------------------------------------------------------------------- #


def _page_type_for(key: str) -> str:
    return "overview" if _is_overview_key(key) else "module"


def _stem_for(key: str) -> str:
    return Path(_normalize_key(key)).stem


def _drop_manifest_page(output_dir: str | Path, page_key: str) -> None:
    try:
        from codewiki.mcp.tools.page_manifest import load_manifest, remove_page, save_manifest

        manifest = load_manifest(Path(output_dir))
        remove_page(manifest, page_key)
        save_manifest(Path(output_dir), manifest)
    except Exception:
        logger.warning("page_manifest rollback cleanup failed (non-fatal)", exc_info=True)


def _refresh_manifest_page(
    output_dir: str | Path, repo_path: str | Path | None, page_key: str, target: Path
) -> None:
    """正文被回滚后重新登记 manifest 条目，让它反映回滚后的内容。"""
    try:
        from codewiki.mcp.tools.page_manifest import upsert_page_manifest
        from codewiki.mcp.tools.workspace_layout import routing_for_write

        partition = routing_for_write(Path(output_dir), repo_path)
        upsert_page_manifest(
            Path(output_dir),
            target,
            session=None,
            filename=target.name,
            page_type=_page_type_for(page_key),
            repo_name=partition or (Path(repo_path).name if repo_path else None),
            repo_path=str(repo_path) if repo_path else None,
        )
    except Exception:
        logger.warning("page_manifest refresh after rollback failed (non-fatal)", exc_info=True)


def _stage_removal(target: Path) -> None:
    """回滚删除新建页后，把删除也暂存掉，避免索引里留下幽灵条目（尽力而为）。"""
    try:
        from codewiki.src.git_sync import auto_stage

        auto_stage(target, removed=True)
    except Exception:
        logger.debug("staging removal skipped", exc_info=True)


def publish_or_rollback(
    repo_path: str | Path | None,
    output_dir: str | Path,
    *,
    job: dict[str, Any] | None,
    owed_keys: list[str],
) -> dict[str, Any] | None:
    """校验本轮 job 的页面；回滚未通过的；返回报告。

    返回 ``None`` 表示「闸门没跑」——没有 job_id、没有日志、日志损坏，或
    ``mode=off``；调用方据此保持响应不变。
    """
    job_id = str((job or {}).get("job_id") or "")
    if not job_id:
        return None
    jdir = journal_dir(repo_path, output_dir, job_id)
    journal = _read_journal(jdir / JOURNAL_FILENAME)
    if journal is None:
        return None

    try:
        from codewiki.mcp.tools.page_router import load_schema

        schema = load_schema(output_dir)
    except Exception:
        schema = {}
    mode, _min_bytes = _publish_config(schema)
    if mode == "off":
        cleanup_journal(repo_path, output_dir, job_id)
        return None

    keys = [k for k in dict.fromkeys(_normalize_key(p) for p in owed_keys) if k]
    if not keys:
        return None
    issues = validate_pages(output_dir, keys, schema=schema)
    # 一页可能同时命中多条阻断项；闸门按页处理、按页计数。
    blocked_by_page: dict[str, list[dict[str, Any]]] = {}
    for issue in issues:
        if issue["severity"] == "block":
            blocked_by_page.setdefault(issue["page_key"], []).append(issue)
    blocked_keys = [k for k in keys if k in blocked_by_page]
    report: dict[str, Any] = {
        "mode": mode,
        "validated": len(keys),
        "blocked": len(blocked_keys),
        "rolled_back": 0,
        "kept": len(keys) - len(blocked_keys),
        "issues": issues[:MAX_ISSUES],
    }

    if not blocked_keys:
        cleanup_journal(repo_path, output_dir, job_id)
        if issues:
            report["hint"] = "发布闸门通过，仅有提示级告警。"
        return report

    if mode == "observe":
        # 只报告：不回滚，也不留日志——本轮尝试到此结束，镜像没有用处了。
        cleanup_journal(repo_path, output_dir, job_id)
        report["hint"] = (
            "conventions.publish.mode=observe：只报告不回滚。"
            f"{len(blocked_keys)} 个页面未通过发布校验。"
        )
        return report

    entries = {
        str(e.get("page_key") or ""): e for e in journal.get("entries") or [] if isinstance(e, dict)
    }
    from codewiki.mcp.tools import job_state
    from codewiki.src.store import locked

    def note_degraded(code: str, detail: str) -> None:
        job_state.record_degraded(repo_path, output_dir, stage="publish", code=code, detail=detail)

    rolled_back = 0
    revoked_stems: list[str] = []
    # 跨进程串行化整段回滚（恢复/删除/清单刷新/台账撤销），与 store.locked 同一把锁。
    with locked(jdir / JOURNAL_FILENAME):
        for key in blocked_keys:
            code = str(blocked_by_page[key][0].get("code") or "publish_blocked")
            entry = entries.get(key)
            target = _target_path(output_dir, key)
            if entry is None or target is None:
                note_degraded(code, f"{key}（无尝试前镜像，未回滚）")
                continue
            if str(entry.get("action")) == "overwrite":
                backup_rel = str(entry.get("backup") or "")
                backup_path = (jdir / backup_rel).resolve() if backup_rel else None
                if backup_path is None or not backup_path.is_file():
                    note_degraded(code, f"{key}（备份缺失，未回滚）")
                    continue
                try:
                    _atomic_write_bytes(target, backup_path.read_bytes())
                except OSError:
                    logger.warning("publish rollback write failed: %s", target, exc_info=True)
                    note_degraded(code, f"{key}（回滚写入失败）")
                    continue
                _refresh_manifest_page(output_dir, repo_path, key, target)
            else:
                existed = target.is_file()
                try:
                    if existed:
                        target.unlink()
                        _stage_removal(target)
                except OSError:
                    logger.warning("publish rollback delete failed: %s", target, exc_info=True)
                    note_degraded(code, f"{key}（回滚删除失败）")
                    continue
                _drop_manifest_page(output_dir, key)
                if not existed:
                    # 从未落盘：尝试前状态（不存在）本来就在位，没什么可撤销的，
                    # 只需要纠正台账（下方统一 revoke）。
                    revoked_stems.append(_stem_for(key))
                    note_degraded(code, key)
                    continue
            revoked_stems.append(_stem_for(key))
            rolled_back += 1
            note_degraded(code, key)

        if revoked_stems:
            # 本轮尝试没有交付这些页面：不撤销的话账本仍会认为它们已写完，
            # job 会以 done 关闭，而 wiki 缺页。
            job_state.revoke_written(repo_path, output_dir, revoked_stems)

    # 锁外清理：日志目录里可能住着锁文件（无 .meta 祖先时的 sidecar 兜底），
    # 持锁时删它会让第三方对着新文件再拿一把「独占」锁。
    cleanup_journal(repo_path, output_dir, job_id)

    report["rolled_back"] = rolled_back
    report["hint"] = (
        f"{len(blocked_keys)} 个页面未通过发布校验，{rolled_back} 个已回滚到本次尝试前的内容；"
        "其余页面本就未落盘或无法回滚（见 issues）。job 处于 degraded，补齐后可续跑。"
    )
    return report
