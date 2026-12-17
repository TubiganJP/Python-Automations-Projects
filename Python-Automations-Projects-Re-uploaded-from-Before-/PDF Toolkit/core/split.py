"""Split a PDF by custom ranges or into fixed-size chunks."""

from __future__ import annotations

from pypdf import PdfWriter

from .pagespec import parse_page_groups
from .validators import ValidationError, open_pdf, writer_to_bytes


def _label(pages: list[int]) -> str:
    if len(pages) == 1:
        return f"page_{pages[0] + 1}"
    return f"pages_{pages[0] + 1}-{pages[-1] + 1}"


def split_pdf(
    data: bytes,
    range_spec: str,
    password: str | None = None,
) -> list[tuple[str, bytes]]:
    """Split by spec such as ``"1-3, 5, 7-9"``; each group becomes a PDF."""
    reader = open_pdf(data, password)
    groups = parse_page_groups(range_spec, len(reader.pages))

    outputs: list[tuple[str, bytes]] = []
    for number, pages in enumerate(groups, start=1):
        writer = PdfWriter()
        for index in pages:
            writer.add_page(reader.pages[index])
        outputs.append((f"split_{number}_{_label(pages)}.pdf", writer_to_bytes(writer)))
    return outputs


def split_every(
    data: bytes,
    chunk_size: int,
    password: str | None = None,
) -> list[tuple[str, bytes]]:
    """Split into chunks of at most ``chunk_size`` pages."""
    if chunk_size < 1:
        raise ValidationError("Pages per file must be at least 1.")

    reader = open_pdf(data, password)
    total = len(reader.pages)

    outputs: list[tuple[str, bytes]] = []
    for number, start in enumerate(range(0, total, chunk_size), start=1):
        pages = list(range(start, min(start + chunk_size, total)))
        writer = PdfWriter()
        for index in pages:
            writer.add_page(reader.pages[index])
        outputs.append(
            (f"split_{number}_{_label(pages)}.pdf", writer_to_bytes(writer))
        )
    return outputs
