"""Password-protect (encrypt) or unlock (decrypt) PDFs."""

from __future__ import annotations

from pypdf import PdfWriter

from .validators import ValidationError, open_pdf, writer_to_bytes

ALGORITHMS = {
    "AES-256": "AES-256 (strongest, recommended)",
    "AES-128": "AES-128 (strong, wide compatibility)",
    "RC4-128": "RC4-128 (legacy compatibility)",
}


def encrypt_pdf(
    data: bytes,
    user_password: str,
    owner_password: str | None = None,
    algorithm: str = "AES-256",
    password: str | None = None,
) -> bytes:
    """Encrypt a PDF so it can only be opened with ``user_password``."""
    if not user_password:
        raise ValidationError("Enter a password to protect the PDF.")
    if algorithm not in ALGORITHMS:
        raise ValidationError(f"Unsupported encryption algorithm: {algorithm}")

    reader = open_pdf(data, password)
    writer = PdfWriter()
    writer.append(reader)
    writer.encrypt(
        user_password=user_password,
        owner_password=owner_password or user_password,
        algorithm=algorithm,
    )
    return writer_to_bytes(writer)


def decrypt_pdf(
    data: bytes,
    password: str,
    name: str = "file.pdf",
) -> bytes:
    """Remove encryption from a PDF using its password."""
    reader = open_pdf(data, password, name)
    writer = PdfWriter()
    writer.append(reader)
    return writer_to_bytes(writer)
