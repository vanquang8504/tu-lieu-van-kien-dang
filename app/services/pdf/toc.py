"""Cắt trang mục lục từ PDF sách"""

from __future__ import annotations

import re
from pathlib import Path

import pymupdf

# Encoding PDF hay lỗi: "Môc lôc" / "Mục lục"
TOC_RE = re.compile(r"M[ôo].{0,2}c\s*l[ôo].{0,2}c|Mục lục|MỤC LỤC", re.I)


def _page_text(doc: pymupdf.Document, index: int) -> str:
    return doc[index].get_text("text") or ""


_END_MARKERS = re.compile(
    r"Ch[ịi]u\s*tr[áa]ch\s*nhi[ệe]m\s*xu[ấa]t\s*b[ảa]n|"
    r"ChÞu\s*tr¸ch\s*nhiÖm\s*xuÊt\s*b¶n|"  # TCVN3/encoding lỗi
    r"NHÀ\s*XUẤT\s*BẢN|"
    r"In\s+\d+\s+cuốn",
    re.I,
)


def _looks_like_toc_page(text: str) -> bool:
    if _END_MARKERS.search(text):
        return False
    if TOC_RE.search(text):
        return True
    # trang mục lục tiếp theo: nhiều dòng bắt đầu "- "
    return text.count("- ") >= 3


def find_toc_range(doc: pymupdf.Document) -> tuple[int, int] | None:
    """
    Tìm dải trang mục lục (0-based, inclusive).
    Ưu tiên quét ~40 trang cuối vì mục lục nằm cuối sách.
    """
    n = doc.page_count
    if n <= 0:
        return None

    window_start = max(0, n - 40)
    start: int | None = None
    for i in range(window_start, n):
        if TOC_RE.search(_page_text(doc, i)):
            start = i
            break

    if start is None:
        # fallback: quét cả sách
        for i in range(n):
            if TOC_RE.search(_page_text(doc, i)):
                start = i
                break

    if start is None:
        return None

    end = start
    for i in range(start + 1, n):
        if _looks_like_toc_page(_page_text(doc, i)):
            end = i
        else:
            break
    return start, end


def export_toc_pdf(src: Path, dst: Path | None = None) -> Path | None:
    """
    Cắt PDF chỉ còn trang mục lục.
    Trả về đường dẫn file mục lục, hoặc None nếu không tìm thấy.
    """
    src = Path(src)
    if not src.exists():
        return None
    dst = Path(dst) if dst else src.with_name(f"{src.stem} - Muc luc.pdf")

    doc = pymupdf.open(src)
    try:
        rng = find_toc_range(doc)
        if not rng:
            return None
        start, end = rng
        out = pymupdf.open()
        try:
            out.insert_pdf(doc, from_page=start, to_page=end)
            out.save(dst)
        finally:
            out.close()
    finally:
        doc.close()

    return dst.resolve()


def extract_books_toc(books: list[dict]) -> int:
    """
    Với mỗi book có _pdf_path, cắt mục lục → muc_luc (đường dẫn local).
    Trả về số file mục lục tạo được.
    """
    ok = 0
    for book in books:
        pdf_path = book.get("_pdf_path")
        if not pdf_path:
            book["muc_luc"] = ""
            continue
        src = Path(pdf_path)
        dst = src.with_name(f"{src.stem} - Muc luc.pdf")
        try:
            result = export_toc_pdf(src, dst)
            book["muc_luc"] = str(result) if result else ""
            if result:
                ok += 1
        except Exception as exc:
            book["muc_luc"] = f"Lỗi: {exc}"
    return ok
