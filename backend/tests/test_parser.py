import io

import pymupdf
import pytest
from docx import Document

from app.services.parser import UnsupportedFileType, _clean, parse_cv

CV_TEXT = "Ayşe Yılmaz\nPython geliştirici, 5 yıl deneyim.\nİstanbul Teknik Üniversitesi"


def make_pdf(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_textbox(pymupdf.Rect(50, 50, 550, 750), text, fontname="helv", fontsize=11)
    return doc.tobytes()


def make_docx() -> bytes:
    doc = Document()
    doc.add_paragraph("Mehmet Demir")
    doc.add_paragraph("Backend geliştirici")
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = "Python"
    table.rows[0].cells[1].text = "5 yıl"
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_pdf_text_is_extracted():
    result = parse_cv(make_pdf("Python developer with five years of backend experience. " * 3), "cv.pdf")
    assert "Python developer" in result.text
    assert result.page_count == 1
    assert result.needs_ocr is False


def test_image_only_pdf_is_flagged_for_ocr():
    doc = pymupdf.open()
    doc.new_page()  # içinde hiç metin yok, taranmış CV gibi
    result = parse_cv(doc.tobytes(), "scan.pdf")
    assert result.needs_ocr is True


def test_docx_paragraphs_and_tables_in_order():
    result = parse_cv(make_docx(), "cv.docx")
    assert result.text.splitlines() == ["Mehmet Demir", "Backend geliştirici", "Python | 5 yıl"]


def test_extension_is_case_insensitive():
    assert "Mehmet" in parse_cv(make_docx(), "CV.DOCX").text


def test_unsupported_type_raises():
    with pytest.raises(UnsupportedFileType):
        parse_cv(b"x", "cv.txt")


def test_clean_removes_nul_bytes_and_extra_blank_lines():
    assert _clean("Python\x00 Dev\n\n\n\n\nSon  ") == "Python Dev\n\nSon"
