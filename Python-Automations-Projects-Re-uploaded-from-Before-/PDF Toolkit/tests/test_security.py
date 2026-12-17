import io

import pytest
from pypdf import PdfReader

from core import security
from core.validators import InvalidPasswordError, ValidationError


def test_encrypt_only_opens_with_password(password_protected):
    encrypted = password_protected("secret")
    reader = PdfReader(io.BytesIO(encrypted))
    assert reader.is_encrypted
    assert reader.decrypt("wrong") == 0
    assert reader.decrypt("secret")
    assert len(reader.pages) == 2


def test_decrypt_removes_password(password_protected):
    encrypted = password_protected("secret")
    unlocked = security.decrypt_pdf(encrypted, "secret")
    reader = PdfReader(io.BytesIO(unlocked))
    assert not reader.is_encrypted
    assert "Secret one" in reader.pages[0].extract_text()


def test_decrypt_wrong_password_raises(password_protected):
    encrypted = password_protected("secret")
    with pytest.raises(InvalidPasswordError):
        security.decrypt_pdf(encrypted, "nope")


def test_decrypt_unprotected_pdf_is_allowed(text_pdf):
    unlocked = security.decrypt_pdf(text_pdf(), "")
    assert len(PdfReader(io.BytesIO(unlocked)).pages) == 3


def test_encrypt_requires_password(blank_pdf):
    with pytest.raises(ValidationError):
        security.encrypt_pdf(blank_pdf(1), "")


def test_encrypt_rejects_unknown_algorithm(blank_pdf):
    with pytest.raises(ValidationError):
        security.encrypt_pdf(blank_pdf(1), "pw", algorithm="MAGIC")
