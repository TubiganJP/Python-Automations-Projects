"""Lossless PDF compression using pikepdf (qpdf)."""

from __future__ import annotations

import io

import pikepdf

from .validators import (
    CorruptPDFError,
    InvalidPasswordError,
    PasswordRequiredError,
    validate_pdf_bytes,
)

PRESETS = {
    "light": "Light (lossless cleanup)",
    "strong": "Strong (recompress streams + object streams)",
}


def compress_pdf(
    data: bytes,
    level: str = "light",
    password: str | None = None,
) -> bytes:
    if level not in PRESETS:
        raise ValueError(f"Unknown compression level: {level}")
    validate_pdf_bytes(data)

    try:
        pdf = pikepdf.open(io.BytesIO(data), password=password or "")
    except pikepdf.PasswordError as exc:
        if password:
            raise InvalidPasswordError(
                "Could not open the PDF: incorrect password."
            ) from exc
        raise PasswordRequiredError(
            "This PDF is password-protected. Enter the PDF password or unlock "
            "it first with the Security tab."
        ) from exc
    except pikepdf.PdfError as exc:
        raise CorruptPDFError(f"Could not read the PDF: {exc}") from exc

    output = io.BytesIO()
    try:
        if level == "strong":
            pdf.save(
                output,
                compress_streams=True,
                recompress_flate=True,
                object_stream_mode=pikepdf.ObjectStreamMode.generate,
                stream_decode_level=pikepdf.StreamDecodeLevel.all,
            )
        else:
            pdf.save(
                output,
                compress_streams=True,
                object_stream_mode=pikepdf.ObjectStreamMode.generate,
            )
    finally:
        pdf.close()

    return output.getvalue()
