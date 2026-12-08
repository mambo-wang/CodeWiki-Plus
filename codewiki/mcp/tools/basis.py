"""分析基准指纹（S1）—— 续跑档位与计划重放的共同判据。

两个指纹、两道闸门：``job.basis`` 在 ``analyze_repo`` 开头（任何分析产物被
改写之前）采样，管**续跑档位**；``plan.basis`` 在 ``save_module_tree`` 内
（新树落盘之后）采样，管**计划重放**。

排除 ``page_manifest`` 与 ``.meta/module_summaries.json``：它们在执行过程中
持续变化，纳入会自我失效。

全部 fail-open：任何读失败 / 解析失败都退化为可比较的稳定值或 ``None``，
绝不抛异常。调用方拿到 ``None`` 时按「无法比较」处理，不阻断生成。
"""

from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path
from typing import Any, Iterable, Mapping

logger = logging.getLogger(__name__)

_HASH_PREFIX = "sha256:"

# 分析基准三元组。``page_manifest`` 与 ``module_summaries.json`` 刻意不在其中：
# 二者由生成过程本身改写，纳入会让每次正常更新都判成基准漂移。
BASIS_COMPONENTS = ("base_commit", "code_fingerprint", "schema_fingerprint")

# 计划基准是四元组（多一个 changed_files 摘要），键名与 job 基准不同，
# 因此不复用 BASIS_COMPONENTS。
PLAN_COMPONENTS = ("base_commit", "code_fingerprint", "schema_fingerprint", "changed_files_digest")


def _sha256(text: str) -> str:
    return _HASH_PREFIX + hashlib.sha256(text.encode("utf-8")).hexdigest()


def _canonical(data: Any) -> str:
    """Key-order / formatting independent JSON text.

    ``default=str`` is required: YAML yields ``date`` / ``datetime`` and other
    non-JSON-native types, which must not break the fingerprint.
    """
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def compute_schema_fingerprint(output_dir: str | Path) -> str | None:
    """Semantic fingerprint of ``<output_dir>/schema.yaml``.

    Reads the file directly on purpose: :func:`page_router.load_schema` keeps a
    process-level cache, which would hide an on-disk change made by another
    process (or by ``codewiki setup --sync-schema``) in the same process.

    Missing file → ``None``. Unparseable YAML (or a non-dict root) degrades to
    a raw-byte hash: still stable and comparable, and "corrupt → repaired"
    reads as drift.
    """
    try:
        from codewiki.src.config import SCHEMA_FILENAME

        path = Path(output_dir) / SCHEMA_FILENAME
        if not path.is_file():
            return None
        raw = path.read_bytes()
    except Exception:
        logger.warning("schema fingerprint read failed (non-fatal)", exc_info=True)
        return None

    try:
        import yaml

        data = yaml.safe_load(raw.decode("utf-8"))
    except Exception:
        logger.warning("schema.yaml unparseable; falling back to raw-byte fingerprint")
        return _sha256(raw.decode("utf-8", errors="replace"))

    if not isinstance(data, dict):
        return _sha256(raw.decode("utf-8", errors="replace"))
    return _sha256(_canonical(data))


def current_basis(repo_path: str | Path | None, output_dir: str | Path) -> dict[str, Any]:
    """Sample the analysis basis from what is on disk **right now**.

    Always returns all four keys; a component that cannot be computed is
    ``None`` (never an omitted key), so callers can tell "missing" from
    "not sampled".
    """
    base_commit: str | None = None
    code_fingerprint: str | None = None
    try:
        from codewiki.mcp.tools.page_manifest import compute_code_fingerprint, current_git_head

        if repo_path:
            base_commit = current_git_head(str(repo_path))
        code_fingerprint = compute_code_fingerprint(Path(output_dir))
    except Exception:
        logger.warning("basis sampling failed for base_commit/code_fingerprint", exc_info=True)

    schema_fingerprint = compute_schema_fingerprint(output_dir)
    parts = {
        "base_commit": base_commit,
        "code_fingerprint": code_fingerprint,
        "schema_fingerprint": schema_fingerprint,
    }
    return {**parts, "fingerprint": fingerprint_parts(parts)}


def fingerprint_parts(parts: Mapping[str, Any]) -> str:
    """Canonical hash of the basis components.

    ``None`` participates in the serialization (written as ``null``), so
    "component missing" and "component present" stay distinguishable.
    """
    payload = {key: parts.get(key) for key in BASIS_COMPONENTS}
    return _sha256(_canonical(payload))


def changed_files_digest(files: Iterable[str]) -> str:
    """Order-independent digest of a changed-file list. Never ``None``.

    An empty list still gets a deterministic value — the hash of the empty
    string — so "no changed files" is a comparable state, not "unknown".
    """
    normalized = sorted({str(f).replace("\\", "/").strip() for f in files if str(f).strip()})
    return _sha256("\n".join(normalized))


def plan_fingerprint(
    *,
    base_commit: str | None,
    code_fingerprint: str | None,
    schema_fingerprint: str | None,
    changed_files: Iterable[str],
) -> str:
    """Basis of the plan itself — four components, see :data:`PLAN_COMPONENTS`."""
    parts = {
        "base_commit": base_commit,
        "code_fingerprint": code_fingerprint,
        "schema_fingerprint": schema_fingerprint,
        "changed_files_digest": changed_files_digest(changed_files),
    }
    return _sha256(_canonical({key: parts.get(key) for key in PLAN_COMPONENTS}))


def diff_basis(old: Mapping[str, Any] | None, new: Mapping[str, Any] | None) -> list[str]:
    """Component names that differ between two sampled bases.

    Either side missing (or lacking ``fingerprint``) → ``[]``: unknown is not
    drift, so a legacy ledger never forces a rebuild (D5).
    """
    if not isinstance(old, Mapping) or not isinstance(new, Mapping):
        return []
    if not old.get("fingerprint") or not new.get("fingerprint"):
        return []
    return [key for key in BASIS_COMPONENTS if old.get(key) != new.get(key)]
