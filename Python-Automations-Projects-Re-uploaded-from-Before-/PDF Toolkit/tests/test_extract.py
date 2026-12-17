import io

from pypdf import PdfReader

from core import extract, security


def test_extract_text_includes_all_pages(text_pdf):
    text = extract.extract_text(text_pdf(("First words", "Second words")))
    assert "First words" in text
    assert "Second words" in text
    assert "--- Page 1 ---" in text
    assert "--- Page 2 ---" in text


def test_extract_text_from_protected_pdf(text_pdf):
    encrypted = security.encrypt_pdf(text_pdf(("Hidden words",)), "pw")
    text = extract.extract_text(encrypted, "pw")
    assert "Hidden words" in text


def test_get_info(text_pdf):
    info = extract.get_info(text_pdf(("A", "B", "C")))
    assert info["pages"] == 3
    assert info["size"] > 0
    assert isinstance(info["metadata"], dict)


def test_set_and_get_metadata(text_pdf):
    source = text_pdf(("Body",))
    updated = extract.set_metadata(
        source,
        {
            "/Title": "My Report",
            "/Author": "Jane Doe",
            "/Subject": "Testing",
            "/Keywords": "pdf, test",
        },
    )
    metadata = extract.get_metadata(updated)
    assert metadata["Title"] == "My Report"
    assert metadata["Author"] == "Jane Doe"
    assert metadata["Keywords"] == "pdf, test"
    # Content is untouched.
    assert "Body" in PdfReader(io.BytesIO(updated)).pages[0].extract_text()


def test_empty_metadata_value_removes_field(text_pdf):
    source = extract.set_metadata(text_pdf(), {"/Title": "Old", "/Author": "Someone"})
    updated = extract.set_metadata(source, {"/Title": "", "/Author": "New Name"})
    metadata = extract.get_metadata(updated)
    assert "Title" not in metadata
    assert metadata["Author"] == "New Name"


def test_set_metadata_on_protected_pdf(text_pdf):
    encrypted = security.encrypt_pdf(text_pdf(), "pw")
    updated = extract.set_metadata(encrypted, {"/Title": "Unlocked update"}, password="pw")
    assert extract.get_metadata(updated)["Title"] == "Unlocked update"
