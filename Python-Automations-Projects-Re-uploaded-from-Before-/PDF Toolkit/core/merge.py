"""Merge multiple PDF files into one."""

from __future__ import annotations

from pypdf import PdfWriter

from .validators import ValidationError, open_pdf, writer_to_bytes


def merge_pdfs(
    pdfs: list[tuple[str, bytes]],
    password: str | None = None,
) -> bytes:
    if len(pdfs) < 2:
        raise ValidationError("Select at least two PDF files to merge.")

    writer = PdfWriter()
    for name, data in pdfs:
        reader = open_pdf(data, password, name)
        writer.append(reader)

    return writer_to_bytes(writer)
