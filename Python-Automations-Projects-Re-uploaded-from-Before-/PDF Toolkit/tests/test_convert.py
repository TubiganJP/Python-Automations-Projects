import io

import pytest
from PIL import Image
from pypdf import PdfReader

from core import convert
from core.validators import ValidationError


def png_bytes(mode="RGB", size=(64, 48), color=(200, 30, 30)) -> bytes:
    buffer = io.BytesIO()
    image = Image.new(mode, size, color)
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_images_to_pdf_makes_one_page_per_image():
    result = convert.images_to_pdf(
        [("one.png", png_bytes()), ("two.png", png_bytes(color=(20, 100, 200)))]
    )
    reader = PdfReader(io.BytesIO(result))
    assert len(reader.pages) == 2


def test_images_to_pdf_flattens_transparency():
    result = convert.images_to_pdf([("alpha.png", png_bytes("RGBA", color=(255, 0, 0, 128)))])
    assert len(PdfReader(io.BytesIO(result)).pages) == 1


def test_images_to_pdf_rejects_invalid_image():
    with pytest.raises(ValidationError):
        convert.images_to_pdf([("bad.png", b"not an image")])
    with pytest.raises(ValidationError):
        convert.images_to_pdf([])


@pytest.mark.parametrize("fmt", ["PNG", "JPEG"])
def test_pdf_to_images(text_pdf, fmt):
    outputs = convert.pdf_to_images(text_pdf(("One", "Two", "Three")), image_format=fmt)
    assert len(outputs) == 3
    extension = "png" if fmt == "PNG" else "jpg"
    assert outputs[0][0].endswith(extension)
    image = Image.open(io.BytesIO(outputs[0][1]))
    assert image.width > 0 and image.height > 0


def test_pdf_to_images_rejects_bad_dpi(text_pdf):
    with pytest.raises(ValidationError):
        convert.pdf_to_images(text_pdf(), dpi=10)
