"""Extract text and read/edit PDF metadata."""

from __future__ import annotations

from pypdf import PdfWriter

from .validators import open_pdf, writer_to_bytes

STANDARD_METADATA_FIELDS = ["Title", "Author", "Subject", "Keywords", "Creator", "Producer"]


def extract_text(data: bytes, password: str | None = None) -> str:
    """Return the text of every page, separated by page headers."""
    reader = open_pdf(data, password)
    parts: list[str] = []
    for index, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        parts.append(f"--- Page {index} ---\n{text}")
    return "\n\n".join(parts) + "\n"


def get_metadata(data: bytes, password: str | None = None) -> dict[str, str]:
    """Return metadata with leading slashes stripped (e.g. ``Title``)."""
    reader = open_pdf(data, password)
    raw = reader.metadata or {}
    result: dict[str, str] = {}
    for key, value in raw.items():
        clean_key = str(key).lstrip("/")
        result[clean_key] = "" if value is None else str(value)
    return result


def get_info(data: bytes, password: str | None = None) -> dict:
    """Return page count, file size, and metadata for display."""
    reader = open_pdf(data, password)
    return {
        "pages": len(reader.pages),
        "size": len(data),
        "metadata": get_metadata(data, password),
    }


def set_metadata(
    data: bytes,
    metadata: dict[str, str],
    password: str | None = None,
) -> bytes:
    """Update metadata fields. Empty values remove the field."""
    reader = open_pdf(data, password)
    writer = PdfWriter()
    writer.append(reader)

    existing: dict[str, str] = {}
    for key, value in (reader.metadata or {}).items():
        clean_key = str(key)
        if not clean_key.startswith("/"):
            clean_key = "/" + clean_key
        existing[clean_key] = "" if value is None else str(value)

    for key, value in metadata.items():
        clean_key = key if key.startswith("/") else "/" + key
        text = "" if value is None else str(value).strip()
        if text:
            existing[clean_key] = text
        else:
            existing.pop(clean_key, None)

    writer.add_metadata(existing)
    return writer_to_bytes(writer)
