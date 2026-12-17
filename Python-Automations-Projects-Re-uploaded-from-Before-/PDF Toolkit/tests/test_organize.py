import io

import pytest
from pypdf import PdfReader

from core import organize
from core.extract import extract_text
from core.validators import ValidationError


def reader_of(data: bytes):
    return PdfReader(io.BytesIO(data))


def test_rotate_all_pages(blank_pdf):
    result = organize.rotate_pdf(blank_pdf(3), 90)
    reader = reader_of(result)
    assert [page.rotation for page in reader.pages] == [90, 90, 90]


def test_rotate_selected_pages(blank_pdf):
    result = organize.rotate_pdf(blank_pdf(3), 180, "1,3")
    reader = reader_of(result)
    assert [page.rotation for page in reader.pages] == [180, 0, 180]


def test_rotate_rejects_non_right_angle(blank_pdf):
    with pytest.raises(ValidationError):
        organize.rotate_pdf(blank_pdf(2), 45)


def test_delete_pages(blank_pdf):
    result = organize.delete_pages(blank_pdf(4), "2, 4")
    assert len(reader_of(result).pages) == 2


def test_delete_cannot_remove_all_pages(blank_pdf):
    with pytest.raises(ValidationError):
        organize.delete_pages(blank_pdf(2), "1-2")


def test_reorder_pages(text_pdf):
    source = text_pdf(("Alpha", "Beta", "Gamma"))
    result = organize.reorder_pages(source, "3,1,2")
    reader = reader_of(result)
    pages = [page.extract_text() for page in reader.pages]
    assert "Gamma" in pages[0]
    assert "Alpha" in pages[1]
    assert "Beta" in pages[2]


@pytest.mark.parametrize("spec", ["1,2", "1,1,2", "1,2,3,4"])
def test_reorder_requires_full_permutation(blank_pdf, spec):
    with pytest.raises(ValidationError):
        organize.reorder_pages(blank_pdf(3), spec)
