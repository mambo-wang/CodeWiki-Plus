"""文档导入诚实性增强（P0-P3）的行为测试。

覆盖：
- P0 扫描件 PDF 检测：低文本/页 → scan_suspected 确认闸门，allow_scan 放行
- P1 sidecar 溯源 frontmatter：convert_status / lost_content / convert_note
- P2 白名单扩容：pptx/msg 走转换通道
- P3 citation 反查：retract remove_refs 与 overwrite 顶替返回 affected_pages
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from codewiki.mcp.session import SessionStore
from codewiki.mcp.tools.source_ingest import (
    _CONVERTIBLE_SUFFIXES,
    handle_ingest_source,
    handle_retract_source,
)


class _Store(SessionStore):
    pass


def _call(fn, **kw) -> dict:
    return json.loads(fn(kw, _Store()))


def _ingest(tmp_path: Path, src: Path, name: str, **extra) -> dict:
    args = {"repo_path": str(tmp_path), "source_ref": str(src), "name": name}
    args.update(extra)
    return _call(handle_ingest_source, **args)


def _registry(tmp_path: Path) -> dict:
    reg = tmp_path / "repowiki" / ".meta" / "source_registry.json"
    return json.loads(reg.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- #
# 测试桩：可控的 markitdown 假模块 + pypdf 页数
# --------------------------------------------------------------------------- #


class _FakeConverted:
    def __init__(self, text: str):
        self.text_content = text


class _FakeMarkItDown:
    """按后缀返回预设文本；页数由 monkeypatch pypdf 控制。"""

    def __init__(self, *a, **kw):
        pass

    def convert(self, path: str) -> _FakeConverted:
        p = Path(path)
        if p.suffix == ".pdf":
            return _FakeConverted(self.pdf_text)
        if p.suffix == ".docx":
            return _FakeConverted(self.docx_text)
        if p.suffix == ".pptx":
            return _FakeConverted("# 幻灯片标题\n\n幻灯片正文内容。\n")
        if p.suffix == ".msg":
            return _FakeConverted("# 邮件主题\n\n邮件正文。\n")
        raise RuntimeError("boom")

    pdf_text = "# 转换标题\n\n这是从 PDF 转换出的正文内容。\n"
    docx_text = "# docx 标题\n\ndocx 正文内容。\n"

    pdf_text = "# 转换标题\n\n这是从 PDF 转换出的正文内容。\n"


def _fake_markitdown_module(pdf_text: str = "# 转换标题\n\n这是从 PDF 转换出的正文内容。\n"):
    import types

    class _MD(_FakeMarkItDown):
        pass

    _MD.pdf_text = pdf_text
    mod = types.ModuleType("markitdown")
    mod.MarkItDown = _MD
    return mod


def _fake_markitdown_empty_module(docx_text: str = ""):
    import types

    class _MD(_FakeMarkItDown):
        pass

    _MD.pdf_text = ""
    _MD.docx_text = docx_text
    mod = types.ModuleType("markitdown")
    mod.MarkItDown = _MD
    return mod


def _fake_pypdf_pages(pages: int):
    import types

    class _Reader:
        def __init__(self, path: str):
            self.pages = list(range(pages))

    mod = types.ModuleType("pypdf")
    mod.PdfReader = _Reader
    return mod


# --------------------------------------------------------------------------- #
# P0 扫描件 PDF 闸门
# --------------------------------------------------------------------------- #


def test_scan_suspected_gate_blocks_import(tmp_path, monkeypatch):
    """低文本/页的 PDF → scan_suspected，不落盘，要求用户确认。"""
    monkeypatch.setitem(sys.modules, "markitdown", _fake_markitdown_module("短文本"))
    monkeypatch.setitem(sys.modules, "pypdf", _fake_pypdf_pages(10))

    src = tmp_path / "scan.pdf"
    src.write_bytes(b"%PDF-1.4 scanned")
    r = _ingest(tmp_path, src, "scan-doc")
    assert r["status"] == "scan_suspected"
    assert r["requires_user_confirmation"] is True
    assert r["pages"] == 10
    assert r["chars_per_page"] < 40
    # 不落盘：registry 未创建或无该条目
    reg_path = tmp_path / "repowiki" / ".meta" / "source_registry.json"
    if reg_path.exists():
        assert "scan-doc" not in _registry(tmp_path)["sources"]
    raw_dir = tmp_path / "repowiki" / "raw" / "sources"
    assert not raw_dir.exists() or not list(raw_dir.glob("scan-doc*"))


def test_scan_suspected_allow_scan_proceeds(tmp_path, monkeypatch):
    """allow_scan=True：放行导入，sidecar 标记 partial / text_layer。"""
    monkeypatch.setitem(sys.modules, "markitdown", _fake_markitdown_module("短文本"))
    monkeypatch.setitem(sys.modules, "pypdf", _fake_pypdf_pages(10))

    src = tmp_path / "scan.pdf"
    src.write_bytes(b"%PDF-1.4 scanned")
    r = _ingest(tmp_path, src, "scan-doc", allow_scan=True)
    assert r["status"] == "ingested"

    sidecar = tmp_path / "repowiki" / "raw" / "sources" / "scan-doc.converted.md"
    assert sidecar.exists()
    text = sidecar.read_text(encoding="utf-8")
    assert text.startswith("---")
    assert 'convert_status: "partial"' in text
    assert "text_layer" in text


def test_normal_pdf_no_gate(tmp_path, monkeypatch):
    """正常文本量 PDF：不触发闸门。"""
    monkeypatch.setitem(sys.modules, "markitdown", _fake_markitdown_module("正文内容" * 200))
    monkeypatch.setitem(sys.modules, "pypdf", _fake_pypdf_pages(2))

    src = tmp_path / "normal.pdf"
    src.write_bytes(b"%PDF-1.4 normal")
    r = _ingest(tmp_path, src, "normal-doc")
    assert r["status"] == "ingested"
    sidecar = tmp_path / "repowiki" / "raw" / "sources" / "normal-doc.converted.md"
    text = sidecar.read_text(encoding="utf-8")
    assert 'convert_status: "ok"' in text


def test_scan_gate_skipped_when_pypdf_unavailable(tmp_path, monkeypatch):
    """pypdf 不可用 → 跳过检测（fail-open），导入照常。"""
    monkeypatch.setitem(sys.modules, "markitdown", _fake_markitdown_module("短文本"))

    import builtins

    real_import = builtins.__import__

    def _block_pypdf(name, *a, **kw):
        if name == "pypdf":
            raise ImportError("no pypdf")
        return real_import(name, *a, **kw)

    monkeypatch.setattr(builtins, "__import__", _block_pypdf)

    src = tmp_path / "scan.pdf"
    src.write_bytes(b"%PDF-1.4 scanned")
    r = _ingest(tmp_path, src, "scan-doc")
    assert r["status"] == "ingested"


def test_empty_output_pdf_gets_scan_hint(tmp_path, monkeypatch):
    """空文本层 PDF（empty_output）→ fail-open 导入 + convert_hint 提示（方案 B）。"""
    monkeypatch.setitem(sys.modules, "markitdown", _fake_markitdown_module(""))

    src = tmp_path / "empty.pdf"
    src.write_bytes(b"%PDF-1.4 scanned-no-text-layer")
    r = _ingest(tmp_path, src, "empty-doc")
    assert r["status"] == "ingested"
    assert r["convert_error"] == "empty_output"
    assert "scanned document" in r["convert_hint"]


def test_empty_output_non_pdf_no_hint(tmp_path, monkeypatch):
    """非 PDF 空输出 → 保持原 empty_output 行为，无提示语。"""
    monkeypatch.setitem(sys.modules, "markitdown", _fake_markitdown_empty_module())

    src = tmp_path / "empty.docx"
    src.write_bytes(b"PK fake docx")
    r = _ingest(tmp_path, src, "empty-docx")
    assert r["status"] == "ingested"
    assert r["convert_error"] == "empty_output"
    assert not r["convert_hint"]


# --------------------------------------------------------------------------- #
# P1 sidecar frontmatter
# --------------------------------------------------------------------------- #


def test_sidecar_frontmatter_ok(tmp_path, monkeypatch):
    """正常转换：sidecar 带 OKF frontmatter，convert_status=ok。"""
    monkeypatch.setitem(sys.modules, "markitdown", _fake_markitdown_module())
    src = tmp_path / "spec.pdf"
    src.write_bytes(b"%PDF-1.4 fake")
    r = _ingest(tmp_path, src, "spec")
    assert r["status"] == "ingested"

    sidecar = tmp_path / "repowiki" / "raw" / "sources" / "spec.converted.md"
    text = sidecar.read_text(encoding="utf-8")
    assert text.startswith("---")
    assert "type: Source" in text
    assert 'convert_status: "ok"' in text
    assert 'convert_tool: "markitdown"' in text
    # 正文保留
    assert "转换标题" in text


def test_sidecar_frontmatter_pptx_lost_content(tmp_path, monkeypatch):
    """pptx 转换：lost_content 含 images/layout。"""
    monkeypatch.setitem(sys.modules, "markitdown", _fake_markitdown_module())
    src = tmp_path / "deck.pptx"
    src.write_bytes(b"PK fake pptx")
    r = _ingest(tmp_path, src, "deck")
    assert r["status"] == "ingested"

    sidecar = tmp_path / "repowiki" / "raw" / "sources" / "deck.converted.md"
    text = sidecar.read_text(encoding="utf-8")
    assert 'convert_status: "ok"' in text
    assert "images" in text and "layout" in text


# --------------------------------------------------------------------------- #
# P2 白名单
# --------------------------------------------------------------------------- #


def test_pptx_goes_through_convert_channel(tmp_path, monkeypatch):
    """.pptx 走转换通道生成 sidecar。"""
    monkeypatch.setitem(sys.modules, "markitdown", _fake_markitdown_module())
    src = tmp_path / "deck.pptx"
    src.write_bytes(b"PK fake pptx")
    r = _ingest(tmp_path, src, "deck")
    assert r["status"] == "ingested"
    assert r["derived_text"] == "raw/sources/deck.converted.md"
    assert (tmp_path / "repowiki" / "raw" / "sources" / "deck.converted.md").exists()


def test_msg_goes_through_convert_channel(tmp_path, monkeypatch):
    """.msg 走转换通道生成 sidecar。"""
    monkeypatch.setitem(sys.modules, "markitdown", _fake_markitdown_module())
    src = tmp_path / "mail.msg"
    src.write_bytes(b"PK fake msg")
    r = _ingest(tmp_path, src, "mail")
    assert r["status"] == "ingested"
    assert r["derived_text"] == "raw/sources/mail.converted.md"


def test_html_stays_text_channel(tmp_path):
    """.html 仍走文本直读通道，无 sidecar。"""
    src = tmp_path / "page.html"
    src.write_text("<html><body><h1>标题</h1><p>正文</p></body></html>", encoding="utf-8")
    r = _ingest(tmp_path, src, "page")
    assert r["status"] == "ingested"
    assert r["derived_text"] is None
    assert not (tmp_path / "repowiki" / "raw" / "sources" / "page.converted.md").exists()


def test_convertible_suffixes_p2():
    """P2 扩容后白名单口径。"""
    assert _CONVERTIBLE_SUFFIXES == {".pdf", ".docx", ".xlsx", ".pptx", ".msg"}


# --------------------------------------------------------------------------- #
# P3 citation 反查
# --------------------------------------------------------------------------- #


def _make_citing_page(tmp_path: Path, page_rel: str, source_name: str):
    page = tmp_path / "repowiki" / page_rel
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(
        f"# 页面标题\n\n基于文档的论断 [^src:{source_name}]。\n",
        encoding="utf-8",
    )


def test_retract_remove_refs_reports_affected_pages(tmp_path, monkeypatch):
    """retract remove_refs：返回体含引用该源的页面清单。"""
    monkeypatch.setitem(sys.modules, "markitdown", _fake_markitdown_module())
    src = tmp_path / "spec.pdf"
    src.write_bytes(b"%PDF-1.4 fake")
    r = _ingest(tmp_path, src, "doc-a")
    assert r["status"] == "ingested"

    _make_citing_page(tmp_path, "wiki/modules/xxx.md", "doc-a")

    rr = _call(
        handle_retract_source,
        repo_path=str(tmp_path),
        name="doc-a",
        mode="remove_refs",
    )
    assert rr["status"] == "retracted"
    pages = rr["affected_pages"]
    assert any(p["page"] == "wiki/modules/xxx.md" for p in pages)
    hit = next(p for p in pages if p["page"] == "wiki/modules/xxx.md")
    assert hit["citations"] >= 1
    assert "doc-a" in hit["sample"]
    assert rr["affected_pages_note"]


def test_retract_flag_stale_no_affected_pages_field_noise(tmp_path, monkeypatch):
    """flag_stale：affected_pages 为空列表，note 为空串。"""
    monkeypatch.setitem(sys.modules, "markitdown", _fake_markitdown_module())
    src = tmp_path / "spec.pdf"
    src.write_bytes(b"%PDF-1.4 fake")
    r = _ingest(tmp_path, src, "doc-a")
    assert r["status"] == "ingested"

    rr = _call(
        handle_retract_source,
        repo_path=str(tmp_path),
        name="doc-a",
        mode="flag_stale",
    )
    assert rr["status"] == "retracted"
    assert rr["affected_pages"] == []
    assert rr["affected_pages_note"] == ""


def test_overwrite_reports_affected_pages(tmp_path):
    """overwrite 顶替旧版：返回体含引用旧版的页面。"""
    src = tmp_path / "spec.md"
    src.write_text("# v1\n\n第一版内容。\n", encoding="utf-8")
    r = _ingest(tmp_path, src, "doc-a")
    assert r["status"] == "ingested"

    _make_citing_page(tmp_path, "wiki/modules/yyy.md", "doc-a")

    src2 = tmp_path / "spec-v2.md"
    src2.write_text("# v2\n\n第二版完全不同的内容，避免触发版本门。\n", encoding="utf-8")
    r2 = _ingest(tmp_path, src2, "doc-a", overwrite=True)
    assert r2["status"] == "ingested"
    pages = r2["affected_pages"]
    assert any(p["page"] == "wiki/modules/yyy.md" for p in pages)


def test_no_citations_empty_affected_pages(tmp_path):
    """无 citation 命中：affected_pages 为空。"""
    src = tmp_path / "spec.md"
    src.write_text("# v1\n\n第一版内容。\n", encoding="utf-8")
    r = _ingest(tmp_path, src, "doc-a")
    assert r["status"] == "ingested"

    src2 = tmp_path / "spec-v2.md"
    src2.write_text("# v2\n\n第二版完全不同的内容，避免触发版本门。\n", encoding="utf-8")
    r2 = _ingest(tmp_path, src2, "doc-a", overwrite=True)
    assert r2["status"] == "ingested"
    assert r2["affected_pages"] == []
