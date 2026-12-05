"""CV dosyasından düz metin çıkarma (PDF: PyMuPDF, DOCX: python-docx)."""
import io
import re
from dataclasses import dataclass
from pathlib import Path

import pymupdf  # PyMuPDF
from docx import Document

SUPPORTED_EXTENSIONS = {".pdf", ".docx"}
# Sayfa başına bu kadar karakterden azsa PDF büyük ihtimalle taranmış görseldir.
MIN_CHARS_PER_PAGE = 50


class UnsupportedFileType(ValueError):
    pass


@dataclass
class ParseResult:
    text: str
    needs_ocr: bool = False
    page_count: int | None = None


def _clean(text: str) -> str:
    text = text.replace("\x00", "")  # PostgreSQL text alanı NUL karakteri kabul etmez
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _parse_pdf(data: bytes) -> ParseResult:
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        pages = [page.get_text("text", sort=True) for page in doc]
        page_count = len(doc)
    text = _clean("\n\n".join(pages))
    needs_ocr = page_count == 0 or len(text) < MIN_CHARS_PER_PAGE * page_count
    return ParseResult(text=text, needs_ocr=needs_ocr, page_count=page_count)


def _parse_docx(data: bytes) -> ParseResult:
    doc = Document(io.BytesIO(data))
    lines: list[str] = []
    # iter_inner_content: paragraflar ve tablolar belgedeki gerçek sırasıyla gelir.
    for block in doc.iter_inner_content():
        if hasattr(block, "rows"):  # tablo
            for row in block.rows:
                cells: list[str] = []
                for cell in row.cells:
                    value = cell.text.strip()
                    if value and value not in cells:  # birleştirilmiş hücreler tekrar eder
                        cells.append(value)
                if cells:
                    lines.append(" | ".join(cells))
        else:
            lines.append(block.text)
    return ParseResult(text=_clean("\n".join(lines)))


def parse_cv(data: bytes, filename: str) -> ParseResult:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return _parse_pdf(data)
    if ext == ".docx":
        return _parse_docx(data)
    raise UnsupportedFileType(f"Desteklenmeyen dosya türü: {ext or 'uzantısız'}")
