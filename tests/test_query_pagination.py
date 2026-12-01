"""query_wiki 无损分页契约测试。

覆盖：稳定排序、过滤链前移、keyset cursor 往返、repo/task/status/shadow
过滤后的精确总数、cursor 失效 fail-open、legacy fallback 分页，以及候选
安全上限下的 lower-bound 总数。
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

import pytest

from codewiki.mcp.cache import AnalysisCache
from codewiki.mcp.tools import note_query, workspace_bootstrap as wb, workspace_layout as wl
from codewiki.mcp.tools.knowledge_loop import handle_query_wiki


class _StubStore:
    def find_or_restore(self, repo_path):
        return None

    def get(self, session_id):
        return None


@pytest.fixture(autouse=True)
def _clear_layout_cache():
    wl.clear_cache()
    yield
    wl.clear_cache()


def _query(root: Path, **kwargs):
    args = {"repo_path": str(root), **kwargs}
    return json.loads(handle_query_wiki(args, _StubStore()))


def _files(payload):
    return [Path(r["file"]).as_posix() for r in payload.get("results", [])]


def _write(repo: Path, rel: str, content: str) -> None:
    path = repo / "repowiki" / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _encode_cursor_payload(payload) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _make_docs(repo: Path, count: int = 5) -> None:
    for i in range(1, count + 1):
        _write(
            repo,
            f"wiki/modules/zebra{i:02d}.md",
            f"# Zebra {i:02d}\n\nzebra pagination fixture body\n",
        )


def _make_notes(repo: Path, statuses: list[str]) -> None:
    for i, status in enumerate(statuses, start=1):
        _write(
            repo,
            f"notes/2026-01-{i:02d}-zebra-note.md",
            (
                "---\n"
                f'title: "Zebra Note {i:02d}"\n'
                "type: lesson\n"
                f"status: {status}\n"
                "---\n\n"
                "zebra pagination fixture note\n"
            ),
        )


def _page_all(repo_root: Path, **kwargs) -> list[str]:
    seen: list[str] = []
    cursor = None
    for _ in range(10):
        args = dict(kwargs)
        if cursor:
            args["cursor"] = cursor
        payload = _query(repo_root, **args)
        seen.extend(_files(payload))
        if not payload.get("has_more"):
            assert "next_cursor" not in payload or payload.get("next_cursor") is None
            break
        cursor = payload["next_cursor"]
    else:
        pytest.fail("pagination did not terminate")
    return seen


class TestStableOrdering:
    def test_tied_results_are_ordered_by_file(self, tmp_path):
        _make_docs(tmp_path, 5)
        payload = _query(tmp_path, query="zebra", max_results=5)
        assert _files(payload) == [f"wiki/modules/zebra{i:02d}.md" for i in range(1, 6)]


class TestPaginationContract:
    def test_pages_are_lossless_and_backward_compatible(self, tmp_path):
        _make_docs(tmp_path, 5)
        first = _query(tmp_path, query="zebra", max_results=2)
        assert first["total_matched"] == 5
        assert first["total_exact"] is True
        assert first["has_more"] is True
        assert isinstance(first["next_cursor"], str)
        assert len(first["results"]) == 2

        seen = _page_all(tmp_path, query="zebra", max_results=2)
        assert seen == [f"wiki/modules/zebra{i:02d}.md" for i in range(1, 6)]
        assert len(set(seen)) == 5

        last = _query(tmp_path, query="zebra", max_results=20)
        assert last["has_more"] is False
        assert "next_cursor" not in last
        assert last["total_matched"] == 5

    def test_page_size_may_change_between_pages(self, tmp_path):
        _make_docs(tmp_path, 5)
        first = _query(tmp_path, query="zebra", max_results=1)
        second = _query(tmp_path, query="zebra", max_results=3, cursor=first["next_cursor"])
        assert _files(second) == [
            "wiki/modules/zebra02.md",
            "wiki/modules/zebra03.md",
            "wiki/modules/zebra04.md",
        ]
        assert second["has_more"] is True

    def test_stale_cursor_fails_open_to_first_page(self, tmp_path):
        _make_docs(tmp_path, 5)
        first = _query(tmp_path, query="zebra", max_results=2)
        stale = _query(
            tmp_path,
            query="zebra",
            max_results=2,
            scope="notes",
            cursor=first["next_cursor"],
        )
        assert stale.get("cursor_stale") is True
        assert _files(stale) == []

    def test_invalid_cursor_returns_error(self, tmp_path):
        _make_docs(tmp_path, 3)
        payload = _query(tmp_path, query="zebra", cursor="not-base64-json")
        assert "error" in payload

    @pytest.mark.parametrize(
        "payload",
        [
            {"v": 1, "fp": "x", "g": 0, "s": 1.0},
            {"v": 1, "fp": "x", "g": 0, "s": 1.0, "f": "a.md", "extra": True},
            {"v": True, "fp": "x", "g": 0, "s": 1.0, "f": "a.md"},
            {"v": 2, "fp": "x", "g": 0, "s": 1.0, "f": "a.md"},
            {"v": 1, "fp": None, "g": 0, "s": 1.0, "f": "a.md"},
            {"v": 1, "fp": "", "g": 0, "s": 1.0, "f": "a.md"},
            {"v": 1, "fp": "x", "g": True, "s": 1.0, "f": "a.md"},
            {"v": 1, "fp": "x", "g": -1, "s": 1.0, "f": "a.md"},
            {"v": 1, "fp": "x", "g": 0, "s": True, "f": "a.md"},
            {"v": 1, "fp": "x", "g": 0, "s": "1.0", "f": "a.md"},
            {"v": 1, "fp": "x", "g": 0, "s": float("nan"), "f": "a.md"},
            {"v": 1, "fp": "x", "g": 0, "s": float("inf"), "f": "a.md"},
            {"v": 1, "fp": "x", "g": 0, "s": 1.0, "f": 1},
        ],
    )
    def test_cursor_payload_is_strictly_validated(self, tmp_path, payload):
        _make_docs(tmp_path, 3)
        result = _query(tmp_path, query="zebra", cursor=_encode_cursor_payload(payload))
        assert "error" in result

    @pytest.mark.parametrize("cursor", ["@@@", "e30", _encode_cursor_payload([1, 2, 3])])
    def test_cursor_rejects_bad_encoding_and_non_object_json(self, tmp_path, cursor):
        _make_docs(tmp_path, 3)
        result = _query(tmp_path, query="zebra", cursor=cursor)
        assert "error" in result

    def test_fingerprint_normalizes_query_scope_and_expand_terms(self, tmp_path):
        _make_docs(tmp_path, 5)
        first = _query(
            tmp_path,
            query="zebra",
            scope="modules",
            expand_terms=["alpha", "beta"],
            max_results=2,
        )
        second = _query(
            tmp_path,
            query="  ZEBRA  ",
            scope=" modules ",
            expand_terms=[" beta ", "alpha"],
            max_results=2,
            cursor=first["next_cursor"],
        )
        assert "cursor_stale" not in second
        assert _files(second) == ["wiki/modules/zebra03.md", "wiki/modules/zebra04.md"]

    def test_fingerprint_normalizes_origin_filter(self, tmp_path):
        for index in range(1, 4):
            _write(
                tmp_path,
                f"notes/2026-04-{index:02d}-zebra-origin.md",
                (
                    "---\n"
                    f'title: "Zebra Origin {index}"\n'
                    "type: lesson\n"
                    "status: stable\n"
                    "origin: conversation\n"
                    "---\n\n"
                    "zebra origin pagination fixture\n"
                ),
            )
        first = _query(
            tmp_path,
            query="zebra",
            origin_filter="conversation",
            max_results=1,
        )
        second = _query(
            tmp_path,
            query="zebra",
            origin_filter=" CONVERSATION ",
            max_results=1,
            cursor=first["next_cursor"],
        )
        assert "cursor_stale" not in second
        assert len(second["results"]) == 1


class TestFiltersBeforePagination:
    def test_deprecated_notes_do_not_inflate_total(self, tmp_path):
        _make_notes(tmp_path, ["stable", "deprecated", "stable", "rejected", "stable"])
        payload = _query(tmp_path, query="zebra", max_results=2)
        assert payload["total_matched"] == 3
        seen = _page_all(tmp_path, query="zebra", max_results=2)
        assert len(seen) == 3
        assert all("2026-01-02" not in f and "2026-01-04" not in f for f in seen)

    def test_task_filter_total_is_exact(self, tmp_path):
        for i, task in enumerate(["t1", "t2", "t1", "t2", "t1"], start=1):
            _write(
                tmp_path,
                f"notes/2026-02-{i:02d}-zebra-task.md",
                (
                    "---\n"
                    f'title: "Zebra Task {i}"\n'
                    "type: lesson\n"
                    "status: stable\n"
                    f"task_id: {task}\n"
                    "---\n\n"
                    "zebra task pagination fixture\n"
                ),
            )
        payload = _query(tmp_path, query="zebra", task_id="t1", max_results=2)
        assert payload["total_matched"] == 3
        assert len(_page_all(tmp_path, query="zebra", task_id="t1", max_results=2)) == 3

    def test_shadow_filter_total_is_exact(self, tmp_path):
        for i, confidence in enumerate(["strong", "shadow", "weak"], start=1):
            _write(
                tmp_path,
                f"notes/2026-03-{i:02d}-zebra-shadow.md",
                (
                    "---\n"
                    f'title: "Zebra Shadow {i}"\n'
                    "type: lesson\n"
                    "status: stable\n"
                    f"confidence_level: {confidence}\n"
                    "---\n\n"
                    "zebra shadow pagination fixture\n"
                ),
            )
        payload = _query(tmp_path, query="zebra", max_results=2)
        assert payload["total_matched"] == 2
        assert len(_page_all(tmp_path, query="zebra", max_results=2)) == 2

    def test_repo_filter_total_is_exact(self, tmp_path):
        json.loads(
            wb.handle_init_workspace({"workspace_path": str(tmp_path), "layout": "centralized"})
        )
        for name in ("a", "b"):
            (tmp_path / name).mkdir(exist_ok=True)
            json.loads(
                wb.handle_add_workspace_repo(
                    {
                        "workspace_path": str(tmp_path),
                        "url": f"https://example.com/{name}.git",
                        "clone": False,
                    }
                )
            )
        for i in range(1, 4):
            _write(
                tmp_path,
                f"wiki/modules/a/zebra{i}.md",
                f"# Zebra A{i}\n\nzebra repo pagination fixture\n",
            )
            _write(
                tmp_path,
                f"wiki/modules/b/zebra{i}.md",
                f"# Zebra B{i}\n\nzebra repo pagination fixture\n",
            )
        payload = _query(tmp_path, query="zebra", repo="a", max_results=2)
        assert payload["repo_filter"] == "a"
        assert payload["total_matched"] == 3
        seen = _page_all(tmp_path, query="zebra", repo="a", max_results=2)
        assert seen == [f"wiki/modules/a/zebra{i}.md" for i in range(1, 4)]


class TestFallbackAndLimits:
    def test_keyset_comparison_uses_exact_score_order(self):
        cursor = {"g": 0, "s": 0.5, "f": "z.md"}
        assert note_query._is_after_cursor(
            {"group": 0, "score": 0.4999999995, "file": "a.md"}, cursor
        )
        assert not note_query._is_after_cursor(
            {"group": 0, "score": 0.5000000005, "file": "a.md"}, cursor
        )

    def test_hop_candidates_use_final_score_order_and_stable_seeds(self, tmp_path, monkeypatch):
        cache = AnalysisCache(tmp_path)
        files = [
            "wiki/modules/direct-a.md",
            "wiki/modules/direct-b.md",
            "wiki/modules/direct-c.md",
            "wiki/modules/hop-low-final.md",
            "wiki/modules/hop-high-final.md",
        ]
        authorities = [1.0, 1.0, 1.0, 0.1, 2.0]
        try:
            conn = cache.conn
            conn.execute("INSERT INTO search_stats VALUES ('total_docs', '5')")
            conn.execute("INSERT INTO search_stats VALUES ('avg_doc_len', '10')")
            for file, authority in zip(files, authorities):
                conn.execute(
                    "INSERT INTO search_index "
                    "(doc_key, title, source, doc_len, term_freq, authority) "
                    "VALUES (?, ?, 'doc', 10, '{}', ?)",
                    (file, file, authority),
                )
                if file.startswith("wiki/modules/direct-"):
                    conn.execute(
                        "INSERT INTO search_token_index (token, doc_key, tf) "
                        "VALUES ('zebra', ?, 1)",
                        (file,),
                    )
            conn.commit()

            seed_sets = []

            def _fake_expand(seed_docs, hop=1, decay=0.5):
                seed_sets.append(list(seed_docs))
                return [
                    {
                        "file": "wiki/modules/hop-low-final.md",
                        "score": 0.9,
                        "hop": 1,
                        "via": "direct-a.md",
                    },
                    {
                        "file": "wiki/modules/hop-high-final.md",
                        "score": 0.5,
                        "hop": 1,
                        "via": "direct-b.md",
                    },
                ]

            monkeypatch.setattr(cache, "graph_expand", _fake_expand)
            small, _ = cache.search(
                "zebra",
                max_results=1,
                score_threshold=0.0,
                hop=1,
                page_mode=True,
                candidate_limit=20,
            )
            large, _ = cache.search(
                "zebra",
                max_results=3,
                score_threshold=0.0,
                hop=1,
                page_mode=True,
                candidate_limit=20,
            )

            assert small == large
            assert seed_sets[0] == seed_sets[1]
            assert len(seed_sets[0]) == 3
            assert [item["file"] for item in small if item["group"] == 1] == [
                "wiki/modules/hop-high-final.md",
                "wiki/modules/hop-low-final.md",
            ]
        finally:
            cache.close()

    def test_legacy_keyword_fallback_paginates(self, tmp_path, monkeypatch):
        _make_docs(tmp_path, 5)

        def _boom(*args, **kwargs):
            raise RuntimeError("bm25 unavailable")

        monkeypatch.setattr("codewiki.mcp.tools.wiki_search.search", _boom)
        payload = _query(tmp_path, query="zebra", max_results=2)
        assert payload["search_method"] == "keyword_fallback"
        assert payload["total_matched"] == 5
        seen = _page_all(tmp_path, query="zebra", max_results=2)
        assert len(seen) == 5
        assert len(set(seen)) == 5

    def test_candidate_limit_reports_lower_bound(self, tmp_path, monkeypatch):
        _make_docs(tmp_path, 5)
        monkeypatch.setattr(note_query, "_MAX_PAGED_CANDIDATES", 3)
        payload = _query(tmp_path, query="zebra", max_results=3)
        assert payload["total_matched"] == 3
        assert payload["total_exact"] is False
        assert payload["truncated"] is True
        assert payload["has_more"] is False
