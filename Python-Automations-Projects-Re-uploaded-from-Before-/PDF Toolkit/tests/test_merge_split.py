import io

import pytest
from pypdf import PdfReader

from core import merge, split
from core.validators import ValidationError


def page_count(data: bytes) -> int:
    return len(PdfReader(io.BytesIO(data)).pages)


def test_merge_combines_pages(blank_pdf):
    result = merge.merge_pdfs([("a.pdf", blank_pdf(2)), ("b.pdf", blank_pdf(3))])
    assert page_count(result) == 5


def test_merge_requires_two_files(blank_pdf):
    with pytest.raises(ValidationError):
        merge.merge_pdfs([("a.pdf", blank_pdf(1))])


def test_merge_rejects_non_pdf():
    with pytest.raises(ValidationError):
        merge.merge_pdfs([("a.pdf", b"not a pdf"), ("b.pdf", b"%PDF-1.4")])


def test_split_by_custom_ranges(blank_pdf):
    outputs = split.split_pdf(blank_pdf(6), "1-2, 4, 5-")
    assert [page_count(data) for _, data in outputs] == [2, 1, 2]
    assert outputs[0][0] == "split_1_pages_1-2.pdf"
    assert outputs[1][0] == "split_2_page_4.pdf"


def test_split_every_n_pages(blank_pdf):
    outputs = split.split_every(blank_pdf(5), 2)
    assert [page_count(data) for _, data in outputs] == [2, 2, 1]


@pytest.mark.parametrize("spec", ["", "0", "9", "3-2", "abc", "1-10"])
def test_split_rejects_bad_ranges(blank_pdf, spec):
    with pytest.raises(ValidationError):
        split.split_pdf(blank_pdf(3), spec)


def test_split_every_rejects_zero_chunk(blank_pdf):
    with pytest.raises(ValidationError):
        split.split_every(blank_pdf(3), 0)
