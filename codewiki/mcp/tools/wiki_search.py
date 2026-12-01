"""BM25 search engine for CodeWiki docs + notes.

When an active session with a SQLite cache is available, search uses the
SQLite token index for efficient token-level pre-filtering.  Falls back to
the legacy JSON file index otherwise.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import threading
import time
from pathlib import Path
from typing import Dict, Optional

from codewiki.src.retrieval import (
    bm25_score,
    build_indexable_text as _build_indexable_text,
    tokenize as _tokenize,
    extract_snippet as _extract_snippet,
    load_ontology as _load_ontology,
    expand_with_ontology as _expand_with_ontology,
    doc_authority as _doc_authority,
    compute_usage_heat,
    usage_context as _usage_context,
)
from codewiki.mcp.tools.injection_budget import estimate_tokens

logger = logging.getLogger(__name__)

_SEARCH_INDEX_FILENAME = "search_index.json"
_NOTES_DIR = "notes"
_SYSTEM_FILES = {"index.md", "log.md", "overview.md"}
_build_lock = threading.Lock()


# ---------------------------------------------------------------------------
# SearchIndex: the interface both retrieval adapters satisfy. The seam lives
# here — wiki_search.search is its single owner; callers (handlers, distill
# dedup, by_file) never pick an adapter themselves. Two adapters justify the
# seam: AnalysisCache (SQLite) in prod/sessions, the legacy JSON index as
# the file-based fallback. (Architecture review 2026-09, candidate #2.)
# ---------------------------------------------------------------------------

from typing import List as _List, Protocol as _Protocol, runtime_checkable as _rc


@_rc
class SearchIndex(_Protocol):
    """Interface of a retrieval adapter behind the wiki_search seam."""

    def build(self, output_dir) -> dict: ...

    def search(
        self,
        query: str,
        *,
        scope: str = "",
        include_notes: bool = True,
        max_results: int = 10,
        score_threshold: float = 0.1,
        output_dir=None,
        type_filter=None,
        hop: int = 0,
        decay: float = 0.5,
        expand_terms=None,
        apply_authority: bool = True,
        apply_usage: bool = True,
        chars_per_token=None,
    ) -> _List[dict]: ...

    def update_file(self, output_dir, filepath) -> None: ...


def _ensure_index(output_dir: Path, session=None) -> None:
    """The single freshness gate for every retrieval through this seam.

    R-05: build only when no usable index exists; otherwise let the cheap
    three-tier freshness check decide (stale -> transparent rebuild, fresh
    -> reuse). Previously duplicated at both query_wiki handler call sites;
    now owned here so every caller — handler, distill dedup recall, by_file
    pre-check — gets freshness for free. Throttled to one inventory scan
    per output_dir per 60s by index_freshness.ensure_fresh.
    """
    try:
        from codewiki.mcp.tools.index_freshness import ensure_fresh, has_search_index

        if has_search_index(output_dir):
            ensure_fresh(output_dir, session=session)
        else:
            build_full_index(output_dir, session=session)
    except Exception as e:
        logger.debug("freshness gate skipped: %s", e)


def _resolve_db_path(output_dir: Path) -> Optional[Path]:
    """Resolve analysis_cache.db path from project.json or standard layout.

    project.json entries may be relative (T1b: portable across machines —
    cache_db is repo-root-relative, output_dir is repo-relative) or absolute
    (legacy). Relative cache_db resolves against the output_dir's parent
    (i.e. the repo root for the standard <repo>/repowiki layout). A missing
    absolute path falls through to the standard layout, never errors.
    """
    from codewiki.mcp.cache import _CACHE_DIR, _DB_FILENAME
    from codewiki.src.config import meta_resolve, PROJECT_FILENAME

    od = Path(output_dir).resolve()
    # 1. project.json (authoritative)
    try:
        pj = Path(meta_resolve(od, PROJECT_FILENAME))
        if pj.exists():
            info = json.loads(pj.read_text(encoding="utf-8"))
            candidate = info.get("cache_db")
            if candidate:
                cand = Path(candidate)
                if not cand.is_absolute():
                    # relative → resolve against the repo root (= output_dir.parent
                    # for the standard layout; falls back to output_dir itself)
                    cand = od.parent / cand
                if cand.exists():
                    return cand
    except Exception:
        pass
    # 2. Standard layout fallback
    candidate = od.parent / _CACHE_DIR / _DB_FILENAME
    return candidate if candidate.exists() else None


def _open_standalone_cache(output_dir: Path, *, readonly: bool = False):
    """Try to open analysis_cache.db without an active session.

    Uses _resolve_db_path to find the DB, verifies search tables have data.
    Returns an AnalysisCache instance or None.
    """
    from codewiki.mcp.cache import AnalysisCache

    db_path = _resolve_db_path(output_dir)
    if db_path is None:
        return None
    try:
        repo_path = db_path.parent.parent  # .codewiki/analysis_cache.db → repo root
        cache = AnalysisCache(repo_path, db_path=db_path)
        # Verify search tables have data
        r = cache.conn.execute("SELECT value FROM search_stats WHERE key='total_docs'").fetchone()
        if not r or int(r["value"]) == 0:
            cache.close()
            return None
        return cache
    except Exception:
        return None


# ---- Legacy JSON index ----


class _IndexData:
    def __init__(self):
        self.version = 1
        self.total_docs = 0
        self.avg_doc_len = 0.0
        self.doc_freq: Dict[str, int] = {}
        self.docs: Dict[str, Dict] = {}
        self.built_at: float = 0.0  # T1a: build timestamp for mtime-sampling freshness

    def to_dict(self):
        return {
            "version": self.version,
            "total_docs": self.total_docs,
            "avg_doc_len": round(self.avg_doc_len, 2),
            "doc_freq": self.doc_freq,
            "docs": self.docs,
            "built_at": self.built_at or time.time(),
        }

    @classmethod
    def from_dict(cls, d):
        i = cls()
        i.version = d.get("version", 1)
        i.total_docs = d.get("total_docs", 0)
        i.avg_doc_len = d.get("avg_doc_len", 0.0)
        i.doc_freq = d.get("doc_freq", {})
        i.docs = d.get("docs", {})
        i.built_at = float(d.get("built_at") or 0.0)
        return i

    def _recompute(self):
        self.total_docs = len(self.docs)
        tl = sum(d.get("doc_len", 0) for d in self.docs.values())
        self.avg_doc_len = tl / self.total_docs if self.total_docs else 0.0
        df = {}
        for di in self.docs.values():
            for t in di.get("term_freq", {}):
                df[t] = df.get(t, 0) + 1
        self.doc_freq = df

    def upsert(self, fk, title, source, content, *, batch=False):
        tokens = _tokenize(_build_indexable_text(content))
        if not tokens:
            return
        tf = {}
        for t in tokens:
            tf[t] = tf.get(t, 0) + 1
        self.docs[fk] = {
            "title": title,
            "source": source,
            "doc_len": len(tokens),
            "term_freq": tf,
            "authority": _doc_authority(fk, source, content),
        }
        if not batch:
            self._recompute()

    def finalize(self):
        self._recompute()

    def remove(self, fk):
        if fk in self.docs:
            del self.docs[fk]
            self._recompute()
            return True
        return False


def _index_path(od):
    """Search index lives in .meta/ to keep output_dir root clean."""
    from codewiki.src.config import META_DIR

    meta_path = Path(od) / META_DIR / _SEARCH_INDEX_FILENAME
    root_path = Path(od) / _SEARCH_INDEX_FILENAME
    # Prefer .meta/, fallback to root for backward compat (read-only)
    if meta_path.exists() or not root_path.exists():
        return meta_path
    return root_path


def _load_index(od):
    p = _index_path(od)
    if not p.exists():
        return _IndexData()
    try:
        return _IndexData.from_dict(json.loads(p.read_text(encoding="utf-8")))
    except Exception:
        logger.warning("Failed to load search index")
        return _IndexData()


def _save_index(od, idx):
    from codewiki.src.store import atomic_write

    p = _index_path(od)
    try:
        atomic_write(p, json.dumps(idx.to_dict(), ensure_ascii=False))
    except Exception as e:
        logger.warning("Failed to save search index: %s", e)


def _read_doc(fp: Path):
    try:
        ct = fp.read_text(encoding="utf-8", errors="replace")
        if "<!-- crosslinks" in ct:
            ct = ct.split("<!-- crosslinks")[0]
        return ct
    except OSError:
        return ""


def _read_note(fp: Path):
    try:
        return fp.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _extract_fm(ct, key):
    """Extract one top-level frontmatter value (title etc.).

    Thin delegation to the frontmatter module's reader — json-encoded
    scalars decode properly instead of the old quote-stripping heuristic.
    """
    from codewiki.src.frontmatter import parse_frontmatter

    fm, _ = parse_frontmatter(ct)
    v = fm.get(key)
    return v if isinstance(v, str) and v else (str(v) if v else None)


# Strip markdown links from H1 titles: "[JwtUtil](../src/JwtUtil.java)" -> "JwtUtil"
_MD_LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")


def _extract_title(ct):
    for line in ct.splitlines()[:30]:
        s = line.strip()
        if s.startswith("# "):
            title = _MD_LINK_RE.sub(lambda m: m.group(1), s[2:]).strip()
            return title or None
    return None


def _cache_serves_output_dir(session, output_dir: Path) -> bool:
    """True when the session's shared cache DB is the one *output_dir* maps to.

    Cross-repo pollution guard: a session cache is bound to its repo root DB
    (``<repo>/.codewiki/analysis_cache.db``). Routing an output_dir that maps
    to a DIFFERENT DB through that cache would rebuild/update the repo index
    with the foreign wiki's content (a smoke/harness run pointing output_dir
    at a temp directory does exactly that). Callers fall through to the
    standalone path when this returns False — there the DB is resolved from
    the output_dir itself, so the repo cache is never touched.
    """
    cache = getattr(session, "cache", None)
    if cache is None:
        return False
    expected = _resolve_db_path(output_dir)
    if expected is None:
        return False
    try:
        return Path(cache.db_path).resolve() == Path(expected).resolve()
    except (ValueError, OSError):
        return False


# ---- Public API ----


def build_full_index(output_dir, session=None):
    """Build BM25 search index. Uses SQLite cache if session is available.

    The SQLite build is guarded by ``_build_lock`` so concurrent callers (e.g.
    parallel evidence collectors) cannot race on the same db file — one full
    rebuild wins, the rest see the fresh index on their next freshness check.
    """
    od = Path(output_dir)
    if not od.is_dir():
        return {"docs_indexed": 0, "notes_indexed": 0, "total_tokens": 0}

    with _build_lock:
        # Try SQLite cache first (active session owning this output_dir)
        if session is not None and _cache_serves_output_dir(session, od):
            try:
                return session.cache.build_search_index(od)
            except Exception as e:
                logger.warning("SQLite search index failed: %s", e)

        # Try standalone SQLite (no active session, DB exists on disk)
        if session is None:
            db_path = _resolve_db_path(od)
            if db_path is not None:
                try:
                    from codewiki.mcp.cache import AnalysisCache

                    cache = AnalysisCache(db_path.parent.parent, db_path=db_path)
                    result = cache.build_search_index(od)
                    cache.close()
                    return result
                except Exception as e:
                    logger.warning("Standalone SQLite index build failed: %s", e)

    # Legacy JSON fallback
    with _build_lock:
        idx = _IndexData()
        dc = nc = sc = skc = 0

        # Scan wiki/ subdirectories recursively
        from codewiki.src.config import WIKI_DIR, WIKI_SYSTEM_FILES

        wiki_dir = od / WIKI_DIR
        if wiki_dir.is_dir():
            for md in sorted(wiki_dir.rglob("*.md")):
                if not md.is_file():
                    continue
                if md.name in WIKI_SYSTEM_FILES:
                    continue
                ct = _read_doc(md)
                if not ct.strip():
                    continue
                title = _extract_title(ct) or md.stem.replace("_", " ").title()
                try:
                    fk = str(md.relative_to(od)).replace("\\", "/")
                except ValueError:
                    fk = md.name
                idx.upsert(fk, title, "doc", ct, batch=True)
                dc += 1

        # Also scan root-level .md files (for repos without wiki/ dir)
        for md in sorted(od.iterdir()):
            if not md.is_file() or md.suffix != ".md":
                continue
            if md.name in _SYSTEM_FILES:
                continue
            ct = _read_doc(md)
            if not ct.strip():
                continue
            title = _extract_title(ct) or md.stem.replace("_", " ").title()
            idx.upsert(md.name, title, "doc", ct, batch=True)
            dc += 1

        # Scan notes/
        nd = od / _NOTES_DIR
        if nd.is_dir():
            for nf in sorted(nd.iterdir()):
                if not nf.is_file() or nf.suffix != ".md":
                    continue
                ct = _read_note(nf)
                if not ct.strip():
                    continue
                title = _extract_fm(ct, "title") or nf.stem
                idx.upsert(f"{_NOTES_DIR}/{nf.name}", title, "note", ct, batch=True)
                nc += 1

        # skill-creator (issue #24): draft-zone skill pages (skills/<name>/
        # SKILL.md), source="skill". Recall-side isolation is enforced at the
        # search entry point (T5, issue #28) — the index itself carries them.
        from codewiki.src.config import SKILLS_DIR

        sk_dir = od / SKILLS_DIR
        if sk_dir.is_dir():
            for sf in sorted(sk_dir.rglob("SKILL.md")):
                if not sf.is_file():
                    continue
                try:
                    ct = sf.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                if not ct.strip():
                    continue
                title = _extract_fm(ct, "name") or sf.parent.name
                fk = str(sf.relative_to(od)).replace("\\", "/")
                idx.upsert(fk, title, "skill", ct, batch=True)
                skc += 1

        # Scan raw/sources/
        raw_dir = od / "raw" / "sources"
        if raw_dir.is_dir():
            for sf in sorted(raw_dir.iterdir()):
                if not sf.is_file():
                    continue
                if sf.suffix not in (".md", ".txt", ".rst"):
                    continue
                try:
                    ct = sf.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                if not ct.strip():
                    continue
                title = sf.stem.replace("_", " ").replace("-", " ").title()
                idx.upsert(f"raw/sources/{sf.name}", title, "source", ct, batch=True)
                sc += 1

        idx.finalize()
        idx.built_at = time.time()  # T1a: freshness mtime baseline
        _save_index(od, idx)
    return {
        "docs_indexed": dc,
        "notes_indexed": nc,
        "sources_indexed": sc,
        "skills_indexed": skc,
        "total_docs": idx.total_docs,
        "avg_doc_len": round(idx.avg_doc_len, 1),
        "vocabulary_size": len(idx.doc_freq),
    }


def update_file(output_dir, filepath, session=None):
    """Incrementally update search index for a single file."""
    od = Path(output_dir)
    fp = Path(filepath)
    if session is not None and _cache_serves_output_dir(session, od):
        try:
            session.cache.update_search_doc(od, fp)
            return
        except Exception as e:
            logger.warning("SQLite search update failed: %s", e)
    # Try standalone SQLite
    if session is None:
        db_path = _resolve_db_path(od)
        if db_path is not None:
            try:
                from codewiki.mcp.cache import AnalysisCache

                cache = AnalysisCache(db_path.parent.parent, db_path=db_path)
                cache.update_search_doc(od, fp)
                cache.close()
                return
            except Exception as e:
                logger.warning("Standalone SQLite update failed: %s", e)
    # Legacy fallback
    try:
        fk = str(fp.resolve().relative_to(od.resolve()))
    except ValueError:
        fk = fp.name
    fk = fk.replace("\\", "/")  # doc_key must match build_full_index's forward-slash shape
    with _build_lock:
        idx = _load_index(od)
        ap = od / fk
        if not ap.exists():
            idx.remove(fk)
            _save_index(od, idx)
            return
        if fk.startswith(f"{_NOTES_DIR}/"):
            ct = _read_note(ap)
            title = _extract_fm(ct, "title") or ap.stem
            src = "note"
        else:
            ct = _read_doc(ap)
            title = _extract_title(ct) or ap.stem.replace("_", " ").title()
            src = "doc"
        if ct.strip():
            idx.upsert(fk, title, src, ct)
        else:
            idx.remove(fk)
        # JSON adapter's own freshness baseline: a content upsert advances
        # built_at so tier-3 mtime sampling in ensure_fresh doesn't flag
        # this file as stale on the next query. (The SQLite adapter keeps
        # its equivalent inside AnalysisCache.update_search_doc — each
        # adapter owns its baseline; the invariant lives behind the seam.)
        # Deletes above (ap not exists) intentionally skip this.
        idx.built_at = time.time()
        _save_index(od, idx)


def remove_file(output_dir, filepath):
    od = Path(output_dir)
    fp = Path(filepath)
    try:
        fk = str(fp.resolve().relative_to(od.resolve()))
    except ValueError:
        fk = fp.name
    fk = fk.replace("\\", "/")  # doc_key must match build_full_index's forward-slash shape
    # SQLite standalone first (mirror of update_file); a delete is not a
    # content update so search_stats.index_built_at is intentionally NOT
    # refreshed — an external pull that added files moments earlier must not
    # be masked.
    try:
        db_path = _resolve_db_path(od)
        if db_path is not None:
            from codewiki.mcp.cache import AnalysisCache

            c = AnalysisCache(db_path.parent.parent, db_path=db_path)
            try:
                c.conn.execute("DELETE FROM search_index WHERE doc_key=?", (fk,))
                c.conn.execute("DELETE FROM search_token_index WHERE doc_key=?", (fk,))
                c.conn.commit()
            finally:
                c.close()
            return
    except Exception as e:
        logger.debug("SQLite search doc removal failed: %s", e)
    # Legacy fallback
    with _build_lock:
        idx = _load_index(od)
        if idx.remove(fk):
            _save_index(od, idx)


def _resolve_retrieval_cost(output_dir) -> Optional[int]:
    """P0-1: resolve chars_per_token for est_tokens, or None when disabled.

    Loaded once per search() call; the divisor is threaded down to the
    SQLite paths and used directly in the JSON fallback path.
    """
    try:
        from codewiki.mcp.tools.page_router import load_schema
        from codewiki.mcp.tools.injection_budget import load_retrieval_cost

        rc = load_retrieval_cost(load_schema(str(output_dir)))
        if rc.get("enabled"):
            return int(rc.get("chars_per_token") or 4)
    except Exception as e:  # config unavailable — feature silently off
        logger.debug("retrieval_cost config skipped: %s", e)
    return None


def _apply_candidate_filter(candidate_filter, file_key) -> bool:
    """执行调用方提供的候选谓词，异常时 fail-open 保留候选。

    分页谓词需要从磁盘读取 frontmatter；瞬时读取错误不能静默丢弃知识，因此失败时保留候选。
    """
    if candidate_filter is None:
        return True
    try:
        return bool(candidate_filter(file_key))
    except Exception as e:  # pragma: no cover - defensive
        logger.warning("candidate_filter failed for %s (fail-open keep): %s", file_key, e)
        return True


def _empty_page_meta(query_tokens=None, chars_per_token=None):
    return {
        "total_matched": 0,
        "total_exact": True,
        "truncated": False,
        "query_tokens": query_tokens or [],
        "chars_per_token": chars_per_token,
    }


def hydrate_candidates(
    output_dir,
    candidates,
    *,
    query_tokens=None,
    chars_per_token=None,
    related_loader=None,
):
    """把轻量页候选水合为完整结果条目。

    候选仅携带评分元数据；按非分页路径相同方式为选中文件读取一次摘要与 token 估算，
    因此分页不会引入超过当前页返回内容的额外 I/O。
    """
    od = Path(output_dir)
    qts = query_tokens or []
    out = []
    for cand in candidates:
        fk = cand["file"]
        snippet = ""
        raw_len = 0
        fpath = od / fk
        if fpath.exists():
            try:
                raw = fpath.read_text(encoding="utf-8", errors="replace")
                snippet = _extract_snippet(raw, qts)[:300]
                raw_len = len(raw)
            except OSError:
                pass
        score = cand.get("score")
        if score is None:
            score = cand.get("relevance_score") or 0.0
        entry = {
            "file": fk,
            "title": cand.get("title") or fk,
            "source": cand.get("source") or "doc",
            "snippet": snippet,
            "relevance_score": round(float(score), 4),
            "authority": round(float(cand.get("authority") or 1.0), 2),
            "matched_tokens": cand.get("matched_tokens", []),
            "usage": cand.get("usage") or {"hit_count": 0, "last_hit": None, "adopted_count": 0},
        }
        if chars_per_token and raw_len:
            entry["est_tokens"] = estimate_tokens(raw_len, chars_per_token)
        if cand.get("group"):
            if cand.get("hop") is not None:
                entry["hop"] = cand["hop"]
            if cand.get("via") is not None:
                entry["via"] = cand["via"]
        if related_loader is not None:
            try:
                related = related_loader(fk)
            except Exception as e:  # pragma: no cover - defensive
                logger.debug("related_loader failed for %s: %s", fk, e)
                related = None
            if related:
                entry["related"] = related
        out.append(entry)
    return out


def _index_built_at(od, session=None):
    """尽力获取索引构建时间，用于游标指纹。"""
    try:
        if session is not None and _cache_serves_output_dir(session, od):
            row = session.cache.conn.execute(
                "SELECT value FROM search_stats WHERE key='index_built_at'"
            ).fetchone()
            if row is not None:
                return str(row["value"])
    except Exception as e:
        logger.debug("session built_at lookup failed: %s", e)
    standalone = None
    try:
        standalone = _open_standalone_cache(od, readonly=True)
        if standalone is not None:
            row = standalone.conn.execute(
                "SELECT value FROM search_stats WHERE key='index_built_at'"
            ).fetchone()
            if row is not None:
                return str(row["value"])
    except Exception as e:
        logger.debug("standalone built_at lookup failed: %s", e)
    finally:
        if standalone is not None:
            try:
                standalone.close()
            except Exception:
                pass
    try:
        idx = _load_index(od)
        return str(getattr(idx, "built_at", 0.0) or 0.0)
    except Exception as e:
        logger.debug("json built_at lookup failed: %s", e)
    return "0.0"


def search_index_fingerprint(output_dir, *, session=None, args=None) -> str:
    """计算索引代次与归一化查询/过滤参数的指纹。

    游标内嵌该指纹；索引重建或查询/过滤组合变化后，旧游标必须失效，不能静默翻页新候选集。
    """
    od = Path(output_dir)
    payload = json.dumps(
        {"built_at": _index_built_at(od, session=session), "args": args or {}},
        ensure_ascii=False,
        sort_keys=True,
        default=str,
    )
    return "fp1-" + hashlib.sha1(payload.encode("utf-8")).hexdigest()[:16]


def search(
    output_dir,
    query,
    *,
    scope=None,
    include_notes=True,
    max_results=10,
    score_threshold=0.1,
    expand_terms=None,
    session=None,
    type_filter=None,
    hop=0,
    decay=0.5,
    apply_authority=True,
    apply_usage=True,
    chars_per_token=None,
    page_mode=False,
    candidate_filter=None,
    candidate_limit=None,
):
    """BM25 search. Uses SQLite cache if session available.

    ``apply_authority=False`` / ``apply_usage=False`` exempt a call from the
    respective weighting — used by similarity-oriented consumers (e.g.
    distill dedup recall) where review status or retrieval popularity must
    not influence duplicate detection.  Result entries still carry the
    ``authority`` / ``usage`` fields for transparency.

    ``chars_per_token`` (P0-1): when an int, every entry gains
    ``est_tokens`` = ceil(len(full_text) / chars_per_token) — the estimated
    cost of expanding that result in full. None (default) resolves the
    ``conventions.retrieval_cost`` config once; disabled → None → legacy
    entries without the field.

    ``page_mode=True`` 时返回 ``(candidates, meta)``：候选仅含轻量元数据，
    按直接命中（group 0）、跳数扩展（group 1）分组，组内按分数降序、文件升序排列，
    供调用方用 keyset 游标无损分页。``candidate_filter`` 在截断前执行；
    ``candidate_limit`` 限制候选数，超限时 meta 报告 total_matched/total_exact/truncated。
    """
    od = Path(output_dir)
    max_results = min(20, max(1, max_results))
    if chars_per_token is None:
        chars_per_token = _resolve_retrieval_cost(od)
    elif int(chars_per_token) <= 0:
        chars_per_token = None  # explicit 0 = force off (legacy, no est_tokens)

    # T1a freshness gate — THE single call site for every retrieval through
    # this seam (session and sessionless alike; an active session's rebuild
    # reuses its shared AnalysisCache connection). See _ensure_index.
    _ensure_index(od, session=session)

    # Try SQLite cache first (active session owning this output_dir)
    if session is not None and _cache_serves_output_dir(session, od):
        try:
            return session.cache.search(
                query,
                scope=scope or "",
                include_notes=include_notes,
                max_results=max_results,
                score_threshold=score_threshold,
                output_dir=od,
                type_filter=type_filter,
                hop=hop,
                decay=decay,
                expand_terms=expand_terms,
                apply_authority=apply_authority,
                apply_usage=apply_usage,
                chars_per_token=chars_per_token,
                page_mode=page_mode,
                candidate_filter=candidate_filter,
                candidate_limit=candidate_limit,
            )
        except Exception as e:
            logger.warning("SQLite search failed: %s", e)

    # Try standalone SQLite (no active session, DB persisted on disk)
    _standalone = None
    if session is None:
        _standalone = _open_standalone_cache(od, readonly=True)
        if _standalone is not None:
            try:
                results = _standalone.search(
                    query,
                    scope=scope or "",
                    include_notes=include_notes,
                    max_results=max_results,
                    score_threshold=score_threshold,
                    output_dir=od,
                    type_filter=type_filter,
                    hop=hop,
                    decay=decay,
                    expand_terms=expand_terms,
                    apply_authority=apply_authority,
                    apply_usage=apply_usage,
                    chars_per_token=chars_per_token,
                    page_mode=page_mode,
                    candidate_filter=candidate_filter,
                    candidate_limit=candidate_limit,
                )
                _standalone.close()
                return results
            except Exception as e:
                logger.warning("Standalone SQLite search failed: %s", e)
                _standalone.close()

    # Legacy JSON fallback
    qts = _tokenize(query)
    if expand_terms:
        for t in expand_terms:
            for tt in _tokenize(t):
                if tt not in qts:
                    qts.append(tt)
    ontology = _load_ontology(od)
    if ontology:
        qts = _expand_with_ontology(qts, ontology)
    if not qts:
        return ([], _empty_page_meta(qts, chars_per_token)) if page_mode else []
    idx = _load_index(od)
    if idx.total_docs == 0:
        return ([], _empty_page_meta(qts, chars_per_token)) if page_mode else []
    # Usage-signal context (U1): shared helpers from cache.py so the JSON and
    # SQLite paths apply identical heat semantics.  Always loaded (results
    # expose a `usage` field); heat only multiplies when enabled + not exempt.
    usage_cfg, usage_map, heat_on = _usage_context(od, apply_usage)
    scored = []
    n = idx.total_docs
    avg_dl = idx.avg_doc_len or 1.0
    for fk, di in idx.docs.items():
        if scope:
            scope_norm = scope.lower().replace(" ", "_").rstrip("/")
            path_lower = fk.lower().replace("\\", "/")
            stem = Path(fk).stem.lower().replace("_", " ")
            if (
                stem != scope_norm.replace("_", " ")
                and not path_lower.startswith(scope_norm + "/")
                and f"/{scope_norm}/" not in f"/{path_lower}"
            ):
                continue
        if not include_notes and di.get("source") == "note":
            continue
        # skill-creator T5 (issue #28, ADR-0004): recall isolation — draft
        # skills are indexed but never recalled (behaviour instructions are
        # consumed via IDE trigger, not query_wiki). Mirrors cache.py search.
        if di.get("source") == "skill":
            continue
        tfm = di.get("term_freq", {})
        dl = di.get("doc_len", 1)
        tf_batch = {qt: tfm[qt] for qt in qts if qt in tfm}
        if tf_batch:
            # Single canonical scoring formula (retrieval kernel) — the
            # inline copy that used to live here migrated to bm25_score.
            s = bm25_score(tf_batch, dl, idx.doc_freq, n, avg_dl)
        else:
            s = 0.0
        # Authority weighting: multiply AFTER BM25, BEFORE the title floor.
        auth = float(di.get("authority") or 1.0) if apply_authority else 1.0
        s *= auth
        # Usage-signal heat (U1): multiply exactly where authority does —
        # AFTER BM25, BEFORE the title floor.
        u_hits, u_last, u_adopted = usage_map.get(fk, (0, None, 0))
        heat = (
            compute_usage_heat(u_hits, u_last, usage_cfg, adopted_count=u_adopted)
            if heat_on
            else 1.0
        )
        s *= heat
        # Developer notes are short; BM25 scores are naturally low and would be
        # filtered out by the generic threshold even when the title matches the
        # query. Treat any title-token match on a note as relevant so distilled
        # notes stay discoverable via query_wiki.
        if di.get("source") == "note":
            title_tokens = set(_tokenize(di.get("title", "")))
            if title_tokens & set(qts) and s > 0:
                s = max(s, score_threshold)
        if s >= score_threshold:
            scored.append((s, fk, auth))
    # 确定性全序（分数降序、文件升序）是无损分页的前提，同时保证非分页路径可复现。
    scored.sort(key=lambda x: (-x[0], x[1]))
    if page_mode:
        cands = []
        for s, fk, auth in scored:
            if not _apply_candidate_filter(candidate_filter, fk):
                continue
            di = idx.docs.get(fk, {})
            u_hits, u_last, u_adopted = usage_map.get(fk, (0, None, 0))
            cands.append(
                {
                    "file": fk,
                    "title": di.get("title", fk),
                    "source": di.get("source", "doc"),
                    "score": s,
                    "authority": auth,
                    "matched_tokens": _matched_for_doc(di.get("term_freq", {}), qts),
                    "usage": {
                        "hit_count": u_hits,
                        "last_hit": u_last,
                        "adopted_count": u_adopted,
                    },
                    "group": 0,
                }
            )
        truncated = candidate_limit is not None and len(cands) > candidate_limit
        if truncated:
            cands = cands[:candidate_limit]
        meta = _empty_page_meta(qts, chars_per_token)
        meta.update(
            {
                "total_matched": len(cands),
                "total_exact": not truncated,
                "truncated": truncated,
            }
        )
        return cands, meta
    scored = scored[:max_results]
    out = []
    for s, fk, auth in scored:
        u_hits, u_last, u_adopted = usage_map.get(fk, (0, None, 0))
        # P0-1: est_tokens — the full text is already read for the snippet,
        # so the length costs nothing extra. Only when the feature is on.
        _est_tokens = None
        if chars_per_token and (od / fk).exists():
            try:
                _est_tokens = estimate_tokens(
                    len((od / fk).read_text(encoding="utf-8", errors="replace")),
                    chars_per_token,
                )
            except OSError:
                _est_tokens = None
        entry = {
            "file": fk,
            "title": idx.docs.get(fk, {}).get("title", fk),
            "source": idx.docs.get(fk, {}).get("source", "doc"),
            "snippet": (
                _extract_snippet((od / fk).read_text(encoding="utf-8", errors="replace"), qts)
                if (od / fk).exists()
                else ""
            )[:300],
            "relevance_score": round(s, 4),
            "authority": round(auth, 2),
            "matched_tokens": _matched_for_doc(idx.docs.get(fk, {}).get("term_freq", {}), qts),
            "usage": {"hit_count": u_hits, "last_hit": u_last, "adopted_count": u_adopted},
        }
        if _est_tokens is not None:
            entry["est_tokens"] = _est_tokens
        out.append(entry)
    return out


def _matched_for_doc(tfm, qts):
    """T1 (检索透明化): tokens from the query that actually occur in this doc."""
    return [qt for qt in qts if qt in tfm]


def query_coverage(output_dir, query, expand_terms=None, session=None):
    """T1 (检索透明化): corpus-level coverage of the query tokens.

    Returns {"tokens": [...], "matched": [...], "missing": [...]} where
    ``missing`` lists query tokens that do NOT occur in ANY indexed document
    (df == 0). Expanded terms (expand_terms / ontology) are annotated with a
    trailing "(expanded)" marker in ``tokens``. Consumers should treat a
    result whose key distinguishing terms are all in ``missing`` as
    topically-adjacent rather than an answer.
    """
    od = Path(output_dir)
    base_qts = _tokenize(query)
    expanded = []
    if expand_terms:
        for t in expand_terms:
            for tt in _tokenize(t):
                if tt not in base_qts:
                    expanded.append(tt)
    ontology = _load_ontology(od)
    onto_extra = []
    if ontology:
        for qt in list(base_qts) + expanded:
            for tt in _expand_with_ontology([qt], ontology):
                if tt not in base_qts and tt not in expanded and tt not in onto_extra:
                    onto_extra.append(tt)

    def _df_json(tok):
        idx = _load_index(od)
        return idx.doc_freq.get(tok, 0)

    def _df_sqlite(tok, conn):
        row = conn.execute(
            "SELECT COUNT(*) AS c FROM search_token_index WHERE token=?", (tok,)
        ).fetchone()
        return int(row["c"]) if row else 0

    conn = None
    _standalone = None
    if session is not None and _cache_serves_output_dir(session, od):
        try:
            conn = session.cache.conn
        except Exception:
            conn = None
    if conn is None:
        # _open_standalone_cache returns an AnalysisCache wrapper, not a raw
        # connection — unwrap .conn for the df queries below.
        _standalone = _open_standalone_cache(od, readonly=True)
        if _standalone is not None:
            try:
                conn = _standalone.conn
            except Exception:
                conn = None

    matched, missing = [], []
    try:
        for tok in base_qts:
            df = _df_sqlite(tok, conn) if conn is not None else _df_json(tok)
            (matched if df > 0 else missing).append(tok)
        for tok in expanded + onto_extra:
            df = _df_sqlite(tok, conn) if conn is not None else _df_json(tok)
            (matched if df > 0 else missing).append(tok + " (expanded)")
    finally:
        if _standalone is not None:
            try:
                _standalone.close()
            except Exception:
                pass
    return {"tokens": base_qts, "matched": matched, "missing": missing}
