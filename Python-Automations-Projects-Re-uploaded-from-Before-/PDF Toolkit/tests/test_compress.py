import io

import pytest
from pypdf import PdfReader

from core import compress, security
from core.validators import (
    InvalidPasswordError,
    PasswordRequiredError,
    validate_pdf_bytes,
)


def test_compress_preserves_content(text_pdf):
    source = text_pdf(("Hello compression", "Second page"))
    for level in ("light", "strong"):
        result = compress.compress_pdf(source, level)
        validate_pdf_bytes(result)
        reader = PdfReader(io.BytesIO(result))
        assert len(reader.pages) == 2
        assert "Hello compression" in reader.pages[0].extract_text()


def test_compress_protected_pdf(password_protected):
    encrypted = password_protected("secret")
    with pytest.raises(PasswordRequiredError):
        compress.compress_pdf(encrypted, "light")
    with pytest.raises(InvalidPasswordError):
        compress.compress_pdf(encrypted, "light", "wrong")
    result = compress.compress_pdf(encrypted, "strong", "secret")
    assert len(PdfReader(io.BytesIO(result)).pages) == 2


def test_compress_rejects_unknown_level(blank_pdf):
    with pytest.raises(ValueError):
        compress.compress_pdf(blank_pdf(1), "extreme")


def test_compress_rejects_non_pdf():
    with pytest.raises(Exception):
        compress.compress_pdf(b"hello world")
