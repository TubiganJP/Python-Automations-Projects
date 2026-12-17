"""Convert between images and PDF."""

from __future__ import annotations

import io

import pypdfium2 as pdfium
from PIL import Image, ImageOps

from .validators import PDFToolkitError, ValidationError, to_decrypted_bytes

IMAGE_FORMATS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff"}


def images_to_pdf(images: list[tuple[str, bytes]]) -> bytes:
    """Combine images (in the given order) into a single multi-page PDF."""
    if not images:
        raise ValidationError("Upload at least one image.")

    pages: list[Image.Image] = []
    for name, data in images:
        if not data:
            raise ValidationError(f"'{name}' is empty.")
        try:
            with Image.open(io.BytesIO(data)) as source:
                source.load()
                image = ImageOps.exif_transpose(source)
                image.load()
        except Exception as exc:
            raise ValidationError(f"'{name}' is not a valid image file.") from exc

        # PDF has no alpha channel: flatten transparency onto white.
        if image.mode in ("RGBA", "LA", "P"):
            rgba = image.convert("RGBA")
            background = Image.new("RGB", rgba.size, (255, 255, 255))
            background.paste(rgba, mask=rgba.split()[-1])
            image = background
        elif image.mode != "RGB":
            image = image.convert("RGB")

        pages.append(image.copy())

    output = io.BytesIO()
    try:
        pages[0].save(
            output,
            format="PDF",
            save_all=True,
            append_images=pages[1:],
            resolution=96.0,
        )
    finally:
        for page in pages:
            page.close()

    return output.getvalue()


def pdf_to_images(
    data: bytes,
    password: str | None = None,
    dpi: int = 150,
    image_format: str = "PNG",
    quality: int = 90,
    name: str = "file.pdf",
) -> list[tuple[str, bytes]]:
    """Render each PDF page to an image."""
    image_format = image_format.upper()
    if image_format not in ("PNG", "JPEG"):
        raise ValidationError("Image format must be PNG or JPEG.")
    if not 36 <= dpi <= 600:
        raise ValidationError("DPI must be between 36 and 600.")

    plain = to_decrypted_bytes(data, password, name)

    try:
        document = pdfium.PdfDocument(plain)
    except pdfium.PdfiumError as exc:
        raise PDFToolkitError(f"Could not render the PDF: {exc}") from exc

    extension = "png" if image_format == "PNG" else "jpg"
    results: list[tuple[str, bytes]] = []
    try:
        scale = dpi / 72.0
        for index in range(len(document)):
            page = document[index]
            bitmap = page.render(scale=scale)
            image = bitmap.to_pil()
            buffer = io.BytesIO()
            try:
                if image_format == "JPEG":
                    image.convert("RGB").save(buffer, format="JPEG", quality=quality)
                else:
                    image.save(buffer, format="PNG")
            finally:
                image.close()
                bitmap.close()
                page.close()
            results.append((f"page_{index + 1:03d}.{extension}", buffer.getvalue()))
    finally:
        document.close()

    return results
