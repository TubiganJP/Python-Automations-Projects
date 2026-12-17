"""Rotate, delete, and reorder PDF pages."""

from __future__ import annotations

from pypdf import PdfWriter

from .pagespec import parse_new_order, parse_page_indices
from .validators import ValidationError, open_pdf, writer_to_bytes


def rotate_pdf(
    data: bytes,
    angle: int,
    pages: str | None = None,
    password: str | None = None,
) -> bytes:
    """Rotate all pages (``pages is None``) or selected 1-based pages by angle."""
    if angle % 90 != 0:
        raise ValidationError("Rotation angle must be a multiple of 90 degrees.")

    reader = open_pdf(data, password)
    total = len(reader.pages)
    selected = (
        set(range(total))
        if pages is None or pages.strip().lower() == "all"
        else set(parse_page_indices(pages, total))
    )

    writer = PdfWriter()
    for index, page in enumerate(reader.pages):
        writer.add_page(page)
        if index in selected:
            writer.pages[-1].rotate(angle % 360)

    return writer_to_bytes(writer)


def delete_pages(
    data: bytes,
    pages: str,
    password: str | None = None,
) -> bytes:
    """Remove the given 1-based pages (e.g. ``"2, 5-7"``)."""
    reader = open_pdf(data, password)
    total = len(reader.pages)
    to_delete = set(parse_page_indices(pages, total))

    if len(to_delete) >= total:
        raise ValidationError("Cannot delete every page of the PDF.")

    writer = PdfWriter()
    for index, page in enumerate(reader.pages):
        if index not in to_delete:
            writer.add_page(page)

    return writer_to_bytes(writer)


def reorder_pages(
    data: bytes,
    order_spec: str,
    password: str | None = None,
) -> bytes:
    """Rearrange pages; spec must list every page exactly once (e.g. ``"3,1,2"``)."""
    reader = open_pdf(data, password)
    order = parse_new_order(order_spec, len(reader.pages))

    writer = PdfWriter()
    for index in order:
        writer.add_page(reader.pages[index])

    return writer_to_bytes(writer)
