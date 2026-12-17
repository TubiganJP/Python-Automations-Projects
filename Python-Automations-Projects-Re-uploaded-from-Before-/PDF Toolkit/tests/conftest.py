import io

import pytest
from pypdf import PdfWriter
from reportlab.pdfgen import canvas


@pytest.fixture
def blank_pdf():
    """Factory: blank_pdf(num_pages) -> PDF bytes."""

    def _make(pages: int = 3) -> bytes:
        writer = PdfWriter()
        for _ in range(pages):
            writer.add_blank_page(width=595, height=842)
        buffer = io.BytesIO()
        writer.write(buffer)
        return buffer.getvalue()

    return _make


@pytest.fixture
def password_protected(text_pdf):
    """Factory returning encrypted PDF bytes with the requested user password."""
    from core import security

    def _make(password: str = "secret", algorithm: str = "AES-256") -> bytes:
        return security.encrypt_pdf(
            text_pdf(("Secret one", "Secret two")), password, algorithm=algorithm
        )

    return _make


@pytest.fixture
def text_pdf():
    """Factory: text_pdf(pages_tuple) -> PDF bytes with extractable text."""

    def _make(pages=("Page one", "Page two", "Page three")) -> bytes:
        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=(595, 842))
        for text in pages:
            c.drawString(72, 750, text)
            c.showPage()
        c.save()
        return buffer.getvalue()

    return _make
