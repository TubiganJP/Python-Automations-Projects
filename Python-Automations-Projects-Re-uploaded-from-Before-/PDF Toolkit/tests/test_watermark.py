import io

import pytest
from pypdf import PdfReader

from core import security, watermark
from core.validators import ValidationError


def reader_of(data: bytes):
    return PdfReader(io.BytesIO(data))


def test_watermark_preserves_pages_and_adds_text(text_pdf):
    result = watermark.add_watermark(text_pdf(("Body A", "Body B")), "CONFIDENTIAL")
    reader = reader_of(result)
    assert len(reader.pages) == 2
    extracted = reader.pages[0].extract_text()
    assert "CONFIDENTIAL" in extracted
    assert "Body A" in extracted


def test_watermark_validation(blank_pdf):
    with pytest.raises(ValidationError):
        watermark.add_watermark(blank_pdf(1), "   ")
    with pytest.raises(ValidationError):
        watermark.add_watermark(blank_pdf(1), "X", opacity=0)
    with pytest.raises(ValidationError):
        watermark.add_watermark(blank_pdf(1), "X", color="not-a-color")


def test_watermark_on_protected_pdf(blank_pdf):
    encrypted = security.encrypt_pdf(blank_pdf(2), "secret")
    result = watermark.add_watermark(encrypted, "DRAFT", password="secret")
    assert len(reader_of(result).pages) == 2


@pytest.mark.parametrize("position", list(watermark.PAGE_NUMBER_POSITIONS))
def test_page_numbers(text_pdf, position):
    result = watermark.add_page_numbers(text_pdf(("A", "B", "C")), position=position)
    reader = reader_of(result)
    assert len(reader.pages) == 3
    assert "1" in reader.pages[0].extract_text()
    assert "3" in reader.pages[2].extract_text()


def test_page_numbers_skip_first(text_pdf):
    result = watermark.add_page_numbers(text_pdf(("A", "B", "C")), skip_first=True, start=5)
    reader = reader_of(result)
    assert "5" not in reader.pages[0].extract_text()
    assert "5" in reader.pages[1].extract_text()
    assert "6" in reader.pages[2].extract_text()


def test_page_numbers_bad_position(blank_pdf):
    with pytest.raises(ValidationError):
        watermark.add_page_numbers(blank_pdf(1), position="middle")
