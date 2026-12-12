"""PDF -> lines with layout hints (font size, bold), using PyMuPDF.

Headers and footers that repeat on most pages (insurer name, UIN, page numbers) are
removed here so they never end up inside a clause chunk.
"""

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pymupdf


@dataclass
class Line:
    text: str
    page: int  # 1-based
    size: float
    bold: bool
    y0: float
    y1: float


_PAGE_NUM = re.compile(r"^(page\s*)?\d+(\s*(of|/)\s*\d+)?$", re.I)


def _norm_for_repeat(text: str) -> str:
    """Normalise a line for header/footer detection (digits vary: 'Page 3 of 20')."""
    return re.sub(r"\d+", "#", text.strip().lower())


def extract_lines(pdf_path: str | Path) -> list[Line]:
    lines: list[Line] = []
    with pymupdf.open(pdf_path) as doc:
        for page_index, page in enumerate(doc):
            page_lines: list[Line] = []
            for block in page.get_text("dict")["blocks"]:
                for raw in block.get("lines", []):
                    spans = [s for s in raw["spans"] if s["text"].strip()]
                    if not spans:
                        continue
                    text = " ".join(s["text"].strip() for s in spans)
                    text = re.sub(r"\s+", " ", text).strip()
                    # PyMuPDF flag bit 16 = bold; also trust font names like "Arial-Bold".
                    bold = all(bool(s["flags"] & 16) or "bold" in s["font"].lower() for s in spans)
                    size = max(s["size"] for s in spans)
                    page_lines.append(
                        Line(
                            text,
                            page_index + 1,
                            round(size, 1),
                            bold,
                            raw["bbox"][1],
                            raw["bbox"][3],
                        )
                    )
            page_lines.sort(key=lambda ln: (round(ln.y0), 0))
            lines.extend(page_lines)
    return _drop_headers_footers(lines)


def _drop_headers_footers(lines: list[Line], band: int = 3, min_share: float = 0.5) -> list[Line]:
    """Remove lines that sit in the top/bottom `band` lines of a page and repeat on at
    least `min_share` of pages, plus bare page numbers."""
    pages: dict[int, list[Line]] = {}
    for ln in lines:
        pages.setdefault(ln.page, []).append(ln)
    if len(pages) < 3:
        return [ln for ln in lines if not _PAGE_NUM.match(ln.text)]

    edge_counts: Counter[str] = Counter()
    for page_lines in pages.values():
        edges = page_lines[:band] + page_lines[-band:]
        edge_counts.update({_norm_for_repeat(ln.text) for ln in edges})

    repeated = {t for t, c in edge_counts.items() if c >= min_share * len(pages)}
    kept = []
    for page_lines in pages.values():
        edge_ids = {id(ln) for ln in page_lines[:band] + page_lines[-band:]}
        for ln in page_lines:
            if _PAGE_NUM.match(ln.text):
                continue
            if id(ln) in edge_ids and _norm_for_repeat(ln.text) in repeated:
                continue
            kept.append(ln)
    return kept
