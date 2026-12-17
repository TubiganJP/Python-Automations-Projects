"""Add text watermarks and page numbers using reportlab overlays."""

from __future__ import annotations

import io

from pypdf import PdfReader, PdfWriter
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

from .validators import ValidationError, open_pdf, writer_to_bytes


def _parse_color(value: str) -> tuple[float, float, float]:
    cleaned = (value or "").strip().lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(ch * 2 for ch in cleaned)
    if len(cleaned) != 6:
        raise ValidationError("Color must be a hex value such as #808080.")
    try:
        return tuple(int(cleaned[i : i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]
    except ValueError as exc:
        raise ValidationError("Color must be a hex value such as #808080.") from exc


def _finish_overlay(c: canvas.Canvas, buffer: io.BytesIO) -> bytes:
    c.showPage()
    c.save()
    return buffer.getvalue()


def add_watermark(
    data: bytes,
    text: str,
    password: str | None = None,
    opacity: float = 0.2,
    font_size: float = 48,
    angle: float = 45,
    color: str = "#808080",
) -> bytes:
    """Stamp diagonal (or straight) text across every page."""
    text = (text or "").strip()
    if not text:
        raise ValidationError("Enter watermark text.")
    if not 0 < opacity <= 1:
        raise ValidationError("Opacity must be between 0 and 1.")
    if not 6 <= font_size <= 300:
        raise ValidationError("Font size must be between 6 and 300.")
    red, green, blue = _parse_color(color)

    reader = open_pdf(data, password)
    writer = PdfWriter()

    for page in reader.pages:
        width = float(page.mediabox.width)
        height = float(page.mediabox.height)

        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=(width, height))
        c.saveState()
        c.setFillColorRGB(red, green, blue)
        if hasattr(c, "setFillAlpha"):
            c.setFillAlpha(opacity)
        size = float(font_size)
        straight = abs(angle) % 180 == 0
        max_width = width * (0.85 if straight else 0.7)
        text_width = stringWidth(text, "Helvetica-Bold", size)
        if text_width > max_width and text_width > 0:
            size *= max_width / text_width
        c.setFont("Helvetica-Bold", size)
        c.translate(width / 2, height / 2)
        c.rotate(angle)
        c.drawCentredString(0, 0, text)
        c.restoreState()

        overlay = PdfReader(io.BytesIO(_finish_overlay(c, buffer))).pages[0]
        writer.add_page(page)
        writer.pages[-1].merge_page(overlay)

    return writer_to_bytes(writer)


PAGE_NUMBER_POSITIONS = {
    "bottom-center": "Bottom center",
    "bottom-right": "Bottom right",
    "top-center": "Top center",
    "top-right": "Top right",
}


def add_page_numbers(
    data: bytes,
    password: str | None = None,
    start: int = 1,
    position: str = "bottom-center",
    font_size: float = 11,
    skip_first: bool = False,
) -> bytes:
    """Stamp sequential page numbers on each page."""
    if position not in PAGE_NUMBER_POSITIONS:
        raise ValidationError(f"Unknown page number position: {position}")
    if not 6 <= font_size <= 72:
        raise ValidationError("Font size must be between 6 and 72.")

    reader = open_pdf(data, password)
    writer = PdfWriter()
    margin = 28.0

    for index, page in enumerate(reader.pages):
        width = float(page.mediabox.width)
        height = float(page.mediabox.height)
        if skip_first and index == 0:
            writer.add_page(page)
            continue

        label = str(start + index - (1 if skip_first else 0))
        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=(width, height))
        c.saveState()
        c.setFillColorRGB(0.35, 0.35, 0.35)
        c.setFont("Helvetica", float(font_size))
        if position.startswith("bottom"):
            y = margin
        else:
            y = height - margin - font_size
        if position.endswith("center"):
            c.drawCentredString(width / 2, y, label)
        else:
            c.drawRightString(width - margin, y, label)
        c.restoreState()

        overlay = PdfReader(io.BytesIO(_finish_overlay(c, buffer))).pages[0]
        writer.add_page(page)
        writer.pages[-1].merge_page(overlay)

    return writer_to_bytes(writer)
