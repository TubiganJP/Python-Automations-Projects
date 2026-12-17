"""Validation and PDF opening helpers shared by every tool."""

from __future__ import annotations

import io

from pypdf import PdfReader, PdfWriter

MAX_FILE_SIZE_MB = 100
MAX_FILE_SIZE = MAX_FILE_SIZE_MB * 1024 * 1024


class PDFToolkitError(Exception):
    """Base error for user-facing problems."""


class ValidationError(PDFToolkitError):
    """Input is missing, malformed, or not supported."""


class CorruptPDFError(PDFToolkitError):
    """The file is not a readable PDF."""


class PasswordRequiredError(PDFToolkitError):
    """The PDF is encrypted and no password was supplied."""


class InvalidPasswordError(PDFToolkitError):
    """The supplied password could not unlock the PDF."""


def validate_pdf_bytes(data: bytes, name: str = "file") -> None:
    if not data:
        raise ValidationError(f"'{name}' is empty.")
    if len(data) > MAX_FILE_SIZE:
        raise ValidationError(
            f"'{name}' is {len(data) / (1024 * 1024):.1f} MB, which exceeds "
            f"the {MAX_FILE_SIZE_MB} MB limit."
        )
    if not data.lstrip()[:5].startswith(b"%PDF-"):
        raise ValidationError(f"'{name}' does not look like a PDF file.")


def open_pdf(
    data: bytes,
    password: str | None = None,
    name: str = "file",
) -> PdfReader:
    """Validate, open, and decrypt (when needed) a PDF in memory."""
    validate_pdf_bytes(data, name)

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            if not password:
                raise PasswordRequiredError(
                    f"'{name}' is password-protected. Enter the PDF password "
                    "or unlock it first with the Security tab."
                )
            try:
                result = reader.decrypt(password)
            except Exception as exc:
                raise InvalidPasswordError(
                    f"Could not unlock '{name}': incorrect password."
                ) from exc
            if not result:
                raise InvalidPasswordError(
                    f"Could not unlock '{name}': incorrect password."
                )

        # Touching the pages triggers parsing, so corrupt files fail early.
        if len(reader.pages) == 0:
            raise CorruptPDFError(f"'{name}' contains no pages.")
        return reader
    except PDFToolkitError:
        raise
    except Exception as exc:
        raise CorruptPDFError(f"'{name}' could not be read as a PDF: {exc}") from exc


def writer_to_bytes(writer: PdfWriter) -> bytes:
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def to_decrypted_bytes(
    data: bytes,
    password: str | None = None,
    name: str = "file",
) -> bytes:
    """Return plain PDF bytes, decrypting with ``password`` when needed."""
    validate_pdf_bytes(data, name)
    reader = PdfReader(io.BytesIO(data))
    if not reader.is_encrypted:
        return data

    reader = open_pdf(data, password, name)
    writer = PdfWriter()
    writer.append_pages_from_reader(reader)
    return writer_to_bytes(writer)
