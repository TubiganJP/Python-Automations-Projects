"""Streamlit UI for the local PDF Toolkit.

Run with:  streamlit run app.py
or double-click run.bat.
"""

from __future__ import annotations

import io
import zipfile

import streamlit as st

from core import (
    compress,
    convert,
    extract,
    merge,
    organize,
    security,
    split,
    watermark,
)
from core.validators import (
    MAX_FILE_SIZE_MB,
    PDFToolkitError,
    ValidationError,
)

st.set_page_config(page_title="PDF Toolkit", page_icon="📄", layout="wide")


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def human_size(num: float) -> str:
    num = float(num)
    if num < 1024:
        return f"{int(num)} B"
    for unit in ("KB", "MB", "GB", "TB"):
        num /= 1024
        if num < 1024:
            return f"{num:.1f} {unit}"
    return f"{num:.1f} PB"


def make_zip(files: list[tuple[str, bytes]]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in files:
            archive.writestr(name, data)
    return buffer.getvalue()


def show_error(exc: Exception) -> None:
    if isinstance(exc, PDFToolkitError):
        st.error(str(exc))
    else:
        st.error(f"Something went wrong: {exc}")


def download_pdf(label: str, data: bytes, filename: str, key: str) -> None:
    st.download_button(
        label,
        data=data,
        file_name=filename,
        mime="application/pdf",
        key=key,
        on_click="ignore",
    )


def preview_pdf(data: bytes, filename: str, key: str, height: int = 460) -> None:
    """Show a generated PDF in the UI before the user downloads it."""
    st.caption(f"Preview — {filename} ({human_size(len(data))})")
    if hasattr(st, "pdf"):
        st.pdf(data, height=height, key=key)
        return
    # Fallback for older Streamlit versions: render the first page as an image.
    try:
        first_page = convert.pdf_to_images(
            data, dpi=90, image_format="PNG", name=filename
        )[0]
        st.image(first_page[1], caption=f"{filename} — page 1 preview")
    except Exception:
        st.info("Preview is not available in this environment.")


st.title("📄 PDF Toolkit")
st.caption(
    f"All processing happens locally on your computer — nothing is uploaded to "
    f"the internet. Maximum file size: {MAX_FILE_SIZE_MB} MB."
)

(
    merge_tab,
    split_tab,
    organize_tab,
    compress_tab,
    convert_tab,
    security_tab,
    watermark_tab,
    extract_tab,
) = st.tabs(
    [
        "🔗 Merge",
        "✂️ Split",
        "🗂️ Organize",
        "🗜️ Compress",
        "🔄 Convert",
        "🔐 Security",
        "💧 Watermark",
        "📝 Extract",
    ]
)


# --------------------------------------------------------------------------- #
# 1. Merge
# --------------------------------------------------------------------------- #
with merge_tab:
    st.subheader("Merge PDFs")
    merge_files = st.file_uploader(
        "Select two or more PDF files",
        type=["pdf"],
        accept_multiple_files=True,
        key="merge_files",
    )
    merge_pw = st.text_input(
        "Password (only if the files are protected)",
        type="password",
        key="merge_pw",
    )
    if merge_files:
        total_size = sum(len(f.getvalue()) for f in merge_files)
        st.caption(
            "Order: " + "  →  ".join(f.name for f in merge_files)
            + f"   ·   Total: {human_size(total_size)}"
        )
        if st.button("Merge PDFs", type="primary", key="merge_btn"):
            try:
                result = merge.merge_pdfs(
                    [(f.name, f.getvalue()) for f in merge_files],
                    merge_pw or None,
                )
                st.success(
                    f"Merged {len(merge_files)} files into one PDF "
                    f"({human_size(len(result))})."
                )
                preview_pdf(result, "merged.pdf", "merge_preview")
                download_pdf("Download merged PDF", result, "merged.pdf", "merge_dl")
            except Exception as exc:
                show_error(exc)


# --------------------------------------------------------------------------- #
# 2. Split
# --------------------------------------------------------------------------- #
with split_tab:
    st.subheader("Split PDF")
    split_file = st.file_uploader("Select a PDF", type=["pdf"], key="split_file")
    split_pw = st.text_input(
        "Password (if protected)", type="password", key="split_pw"
    )
    split_mode = st.radio(
        "Split mode",
        ["Custom page ranges", "Every N pages"],
        horizontal=True,
        key="split_mode",
    )
    split_ranges = None
    split_chunk = None
    if split_mode == "Custom page ranges":
        split_ranges = st.text_input(
            "Page ranges",
            placeholder="e.g. 1-3, 5, 7-9",
            key="split_ranges",
            help="Separate groups with commas. Each group becomes its own PDF. "
            "A trailing dash (7-) means through the last page.",
        )
    else:
        split_chunk = st.number_input(
            "Pages per file", min_value=1, value=1, step=1, key="split_chunk"
        )

    if split_file and st.button("Split PDF", type="primary", key="split_btn"):
        try:
            if split_mode == "Custom page ranges":
                outputs = split.split_pdf(
                    split_file.getvalue(), split_ranges or "", split_pw or None
                )
            else:
                outputs = split.split_every(
                    split_file.getvalue(), int(split_chunk), split_pw or None
                )
            st.success(f"Created {len(outputs)} file(s).")
            if len(outputs) == 1:
                preview_pdf(outputs[0][1], outputs[0][0], "split_preview_single")
                download_pdf(
                    f"Download {outputs[0][0]}",
                    outputs[0][1],
                    outputs[0][0],
                    "split_dl_single",
                )
            else:
                for index, (name, data) in enumerate(outputs):
                    with st.expander(
                        f"{name} ({human_size(len(data))})",
                        expanded=index == 0,
                    ):
                        preview_pdf(data, name, f"split_preview_{index}")
                        download_pdf(
                            f"Download {name}", data, name, f"split_dl_{index}"
                        )
                st.download_button(
                    "Download all as ZIP",
                    data=make_zip(outputs),
                    file_name="split_pdfs.zip",
                    mime="application/zip",
                    key="split_dl_zip",
                    on_click="ignore",
                )
        except Exception as exc:
            show_error(exc)


# --------------------------------------------------------------------------- #
# 3. Organize
# --------------------------------------------------------------------------- #
with organize_tab:
    st.subheader("Organize Pages")
    org_file = st.file_uploader("Select a PDF", type=["pdf"], key="org_file")
    org_pw = st.text_input(
        "Password (if protected)", type="password", key="org_pw"
    )
    org_op = st.selectbox(
        "Operation",
        ["Rotate pages", "Delete pages", "Reorder pages"],
        key="org_op",
    )

    org_angle = None
    org_pages = None
    org_order = None
    if org_op == "Rotate pages":
        angle_label = st.selectbox(
            "Rotation",
            [
                "90° clockwise",
                "180°",
                "270° clockwise (90° counter-clockwise)",
            ],
            key="org_angle_label",
        )
        org_angle = {
            "90° clockwise": 90,
            "180°": 180,
            "270° clockwise (90° counter-clockwise)": 270,
        }[angle_label]
        org_pages = st.text_input(
            "Pages to rotate",
            value="all",
            key="org_rot_pages",
            help="Use 'all' or a list such as 1,3-5.",
        )
    elif org_op == "Delete pages":
        org_pages = st.text_input(
            "Pages to delete",
            placeholder="e.g. 2, 5-7",
            key="org_del_pages",
        )
    else:
        org_order = st.text_input(
            "New page order",
            placeholder="e.g. 3,1,2 for a 3-page PDF",
            key="org_order",
            help="List every page exactly once, in the order you want.",
        )

    if org_file and st.button("Apply changes", type="primary", key="org_btn"):
        try:
            source = org_file.getvalue()
            if org_op == "Rotate pages":
                page_arg = org_pages or "all"
                result = organize.rotate_pdf(
                    source,
                    org_angle,
                    None if page_arg.strip().lower() == "all" else page_arg,
                    org_pw or None,
                )
            elif org_op == "Delete pages":
                result = organize.delete_pages(
                    source, org_pages or "", org_pw or None
                )
            else:
                result = organize.reorder_pages(
                    source, org_order or "", org_pw or None
                )
            st.success("Done.")
            preview_pdf(result, "organized.pdf", "org_preview")
            download_pdf("Download updated PDF", result, "organized.pdf", "org_dl")
        except Exception as exc:
            show_error(exc)


# --------------------------------------------------------------------------- #
# 4. Compress
# --------------------------------------------------------------------------- #
with compress_tab:
    st.subheader("Compress PDF")
    st.caption(
        "Lossless optimization only — text stays selectable and quality is "
        "not degraded. PDFs that are already optimized may not shrink further."
    )
    comp_file = st.file_uploader("Select a PDF", type=["pdf"], key="comp_file")
    comp_pw = st.text_input(
        "Password (if protected)", type="password", key="comp_pw"
    )
    comp_label = st.selectbox(
        "Compression level",
        list(compress.PRESETS.values()),
        key="comp_level",
    )
    comp_level = next(
        key for key, value in compress.PRESETS.items() if value == comp_label
    )

    if comp_file and st.button("Compress PDF", type="primary", key="comp_btn"):
        try:
            source = comp_file.getvalue()
            result = compress.compress_pdf(source, comp_level, comp_pw or None)
            before, after = len(source), len(result)
            saved = before - after
            col_a, col_b, col_c = st.columns(3)
            col_a.metric("Before", human_size(before))
            col_b.metric("After", human_size(after))
            col_c.metric(
                "Saved",
                human_size(saved) if saved > 0 else "0 B",
                f"{saved / before * 100:.1f}%" if before else None,
            )
            if saved <= 0:
                st.info("This PDF is already well optimized; keeping the original is fine.")
            preview_pdf(result, "compressed.pdf", "comp_preview")
            download_pdf("Download compressed PDF", result, "compressed.pdf", "comp_dl")
        except Exception as exc:
            show_error(exc)


# --------------------------------------------------------------------------- #
# 5. Convert
# --------------------------------------------------------------------------- #
with convert_tab:
    st.subheader("Convert")
    conv_mode = st.radio(
        "Direction",
        ["Images → PDF", "PDF → Images"],
        horizontal=True,
        key="conv_mode",
    )

    if conv_mode == "Images → PDF":
        conv_images = st.file_uploader(
            "Select images (JPG, PNG, BMP, WebP, TIFF)",
            type=["png", "jpg", "jpeg", "bmp", "webp", "tif", "tiff"],
            accept_multiple_files=True,
            key="conv_images",
        )
        if conv_images:
            st.caption(
                f"{len(conv_images)} image(s) → one PDF, in the order listed above."
            )
        if st.button("Create PDF from images", type="primary", key="conv_img_btn"):
            try:
                if not conv_images:
                    raise ValidationError("Upload at least one image.")
                result = convert.images_to_pdf(
                    [(f.name, f.getvalue()) for f in conv_images]
                )
                st.success(f"Created a PDF with {len(conv_images)} page(s).")
                preview_pdf(result, "images.pdf", "conv_img_preview")
                download_pdf("Download PDF", result, "images.pdf", "conv_img_dl")
            except Exception as exc:
                show_error(exc)
    else:
        conv_pdf = st.file_uploader(
            "Select a PDF", type=["pdf"], key="conv_pdf_file"
        )
        conv_pw = st.text_input(
            "Password (if protected)", type="password", key="conv_pw"
        )
        col_dpi, col_fmt, col_q = st.columns(3)
        conv_dpi = col_dpi.slider(
            "Resolution (DPI)", 72, 300, 150, 6, key="conv_dpi"
        )
        conv_fmt = col_fmt.selectbox(
            "Image format", ["PNG", "JPEG"], key="conv_fmt"
        )
        conv_quality = col_q.slider(
            "JPEG quality", 50, 95, 90, 5, key="conv_quality",
            disabled=conv_fmt != "JPEG",
        )

        if conv_pdf and st.button(
            "Convert PDF to images", type="primary", key="conv_pdf_btn"
        ):
            try:
                outputs = convert.pdf_to_images(
                    conv_pdf.getvalue(),
                    password=conv_pw or None,
                    dpi=int(conv_dpi),
                    image_format=conv_fmt,
                    quality=int(conv_quality),
                    name=conv_pdf.name,
                )
                st.success(f"Rendered {len(outputs)} page(s).")
                image_mime = "image/png" if conv_fmt == "PNG" else "image/jpeg"
                st.caption("Preview — click a download button under any image to save it.")
                columns = st.columns(3)
                for index, (name, data) in enumerate(outputs):
                    with columns[index % 3]:
                        st.image(data, caption=name, use_container_width=True)
                        st.download_button(
                            f"Download {name}",
                            data=data,
                            file_name=name,
                            mime=image_mime,
                            key=f"conv_pdf_single_{index}",
                            on_click="ignore",
                        )
                st.download_button(
                    "Download all pages as ZIP",
                    data=make_zip(outputs),
                    file_name="pdf_pages.zip",
                    mime="application/zip",
                    key="conv_pdf_dl",
                    on_click="ignore",
                )
            except Exception as exc:
                show_error(exc)


# --------------------------------------------------------------------------- #
# 6. Security
# --------------------------------------------------------------------------- #
with security_tab:
    st.subheader("Security")
    sec_mode = st.radio(
        "Action",
        ["Protect (add password)", "Unlock (remove password)"],
        horizontal=True,
        key="sec_mode",
    )

    if sec_mode == "Protect (add password)":
        sec_file = st.file_uploader(
            "Select a PDF to protect", type=["pdf"], key="sec_protect_file"
        )
        sec_current_pw = st.text_input(
            "Current password (leave empty if not protected yet)",
            type="password",
            key="sec_current_pw",
        )
        col_pw, col_confirm = st.columns(2)
        sec_new_pw = col_pw.text_input(
            "New password", type="password", key="sec_new_pw"
        )
        sec_confirm_pw = col_confirm.text_input(
            "Confirm new password", type="password", key="sec_confirm_pw"
        )
        sec_algo = st.selectbox(
            "Encryption",
            list(security.ALGORITHMS.keys()),
            format_func=lambda key: security.ALGORITHMS[key],
            key="sec_algo",
        )

        if st.button("Protect PDF", type="primary", key="sec_protect_btn"):
            try:
                if not sec_file:
                    raise ValidationError("Select a PDF first.")
                if not sec_new_pw:
                    raise ValidationError("Enter a new password.")
                if sec_new_pw != sec_confirm_pw:
                    raise ValidationError("The new passwords do not match.")
                result = security.encrypt_pdf(
                    sec_file.getvalue(),
                    sec_new_pw,
                    algorithm=sec_algo,
                    password=sec_current_pw or None,
                )
                st.success("PDF encrypted. Keep the password safe — it cannot be recovered.")
                st.info(
                    "The protected PDF cannot be previewed without its password. "
                    "Download it and open it with the password you set."
                )
                download_pdf("Download protected PDF", result, "protected.pdf", "sec_protect_dl")
            except Exception as exc:
                show_error(exc)
    else:
        sec_file = st.file_uploader(
            "Select an encrypted PDF", type=["pdf"], key="sec_unlock_file"
        )
        sec_unlock_pw = st.text_input(
            "Password", type="password", key="sec_unlock_pw"
        )
        if st.button("Unlock PDF", type="primary", key="sec_unlock_btn"):
            try:
                if not sec_file:
                    raise ValidationError("Select a PDF first.")
                result = security.decrypt_pdf(
                    sec_file.getvalue(),
                    sec_unlock_pw or "",
                    sec_file.name,
                )
                st.success("Password removed from the PDF.")
                preview_pdf(result, "unlocked.pdf", "sec_unlock_preview")
                download_pdf("Download unlocked PDF", result, "unlocked.pdf", "sec_unlock_dl")
            except Exception as exc:
                show_error(exc)


# --------------------------------------------------------------------------- #
# 7. Watermark & page numbers
# --------------------------------------------------------------------------- #
with watermark_tab:
    st.subheader("Watermark & Page Numbers")
    wm_mode = st.radio(
        "Type",
        ["Text watermark", "Page numbers"],
        horizontal=True,
        key="wm_mode",
    )

    if wm_mode == "Text watermark":
        wm_file = st.file_uploader("Select a PDF", type=["pdf"], key="wm_file")
        wm_pw = st.text_input(
            "Password (if protected)", type="password", key="wm_pw"
        )
        wm_text = st.text_input(
            "Watermark text", value="CONFIDENTIAL", key="wm_text"
        )
        col_op, col_font, col_angle = st.columns(3)
        wm_opacity = col_op.slider(
            "Opacity", 0.05, 1.0, 0.20, 0.05, key="wm_opacity"
        )
        wm_font = col_font.slider("Font size", 12, 120, 48, 2, key="wm_font")
        wm_angle = col_angle.slider("Angle", -90, 90, 45, 5, key="wm_angle")
        wm_color = st.color_picker("Color", "#808080", key="wm_color")

        if wm_file and st.button(
            "Add watermark", type="primary", key="wm_btn"
        ):
            try:
                result = watermark.add_watermark(
                    wm_file.getvalue(),
                    wm_text,
                    password=wm_pw or None,
                    opacity=float(wm_opacity),
                    font_size=float(wm_font),
                    angle=float(wm_angle),
                    color=wm_color,
                )
                st.success("Watermark added.")
                preview_pdf(result, "watermarked.pdf", "wm_preview")
                download_pdf("Download watermarked PDF", result, "watermarked.pdf", "wm_dl")
            except Exception as exc:
                show_error(exc)
    else:
        wm_num_file = st.file_uploader(
            "Select a PDF", type=["pdf"], key="wm_num_file"
        )
        wm_num_pw = st.text_input(
            "Password (if protected)", type="password", key="wm_num_pw"
        )
        col_start, col_pos, col_size = st.columns(3)
        wm_num_start = col_start.number_input(
            "Start at", min_value=1, value=1, step=1, key="wm_num_start"
        )
        wm_num_pos = col_pos.selectbox(
            "Position",
            list(watermark.PAGE_NUMBER_POSITIONS.keys()),
            format_func=lambda key: watermark.PAGE_NUMBER_POSITIONS[key],
            key="wm_num_pos",
        )
        wm_num_font = col_size.slider(
            "Font size", 8, 30, 11, 1, key="wm_num_font"
        )
        wm_num_skip = st.checkbox("Skip the first page", key="wm_num_skip")

        if wm_num_file and st.button(
            "Add page numbers", type="primary", key="wm_num_btn"
        ):
            try:
                result = watermark.add_page_numbers(
                    wm_num_file.getvalue(),
                    password=wm_num_pw or None,
                    start=int(wm_num_start),
                    position=wm_num_pos,
                    font_size=float(wm_num_font),
                    skip_first=wm_num_skip,
                )
                st.success("Page numbers added.")
                preview_pdf(result, "numbered.pdf", "wm_num_preview")
                download_pdf("Download numbered PDF", result, "numbered.pdf", "wm_num_dl")
            except Exception as exc:
                show_error(exc)


# --------------------------------------------------------------------------- #
# 8. Extract text & metadata
# --------------------------------------------------------------------------- #
with extract_tab:
    st.subheader("Extract & Metadata")
    ext_mode = st.radio(
        "What to do",
        ["Extract text", "View / edit metadata"],
        horizontal=True,
        key="ext_mode",
    )

    if ext_mode == "Extract text":
        ext_file = st.file_uploader(
            "Select a PDF", type=["pdf"], key="ext_text_file"
        )
        ext_pw = st.text_input(
            "Password (if protected)", type="password", key="ext_text_pw"
        )
        if ext_file and st.button(
            "Extract text", type="primary", key="ext_text_btn"
        ):
            try:
                text = extract.extract_text(ext_file.getvalue(), ext_pw or None)
                content = [
                    line.strip()
                    for line in text.splitlines()
                    if line.strip() and not line.strip().startswith("--- Page")
                ]
                if not content:
                    st.info(
                        "No selectable text was found. The PDF is probably "
                        "scanned images, which would need OCR."
                    )
                st.text_area(
                    "Extracted text", value=text, height=320, key="ext_text_output"
                )
                st.download_button(
                    "Download as .txt",
                    data=text.encode("utf-8"),
                    file_name="extracted_text.txt",
                    mime="text/plain",
                    key="ext_text_dl",
                    on_click="ignore",
                )
            except Exception as exc:
                show_error(exc)
    else:
        ext_meta_file = st.file_uploader(
            "Select a PDF", type=["pdf"], key="ext_meta_file"
        )
        ext_meta_pw = st.text_input(
            "Password (if protected)", type="password", key="ext_meta_pw"
        )
        if st.button("Load metadata", key="ext_meta_load"):
            try:
                if not ext_meta_file:
                    raise ValidationError("Select a PDF first.")
                info = extract.get_info(
                    ext_meta_file.getvalue(), ext_meta_pw or None
                )
                st.session_state["meta_pages"] = info["pages"]
                st.session_state["meta_size"] = info["size"]
                st.session_state["meta_file_name"] = ext_meta_file.name
                for field in extract.STANDARD_METADATA_FIELDS:
                    st.session_state[f"meta_{field.lower()}"] = info["metadata"].get(
                        field, ""
                    )
                st.session_state["meta_loaded"] = True
            except Exception as exc:
                st.session_state["meta_loaded"] = False
                show_error(exc)

        if st.session_state.get("meta_loaded"):
            st.caption(
                f"{st.session_state['meta_file_name']}  ·  "
                f"{st.session_state['meta_pages']} page(s)  ·  "
                f"{human_size(st.session_state['meta_size'])}"
            )
            new_metadata: dict[str, str] = {}
            for field in extract.STANDARD_METADATA_FIELDS:
                new_metadata[f"/{field}"] = st.text_input(
                    field, key=f"meta_{field.lower()}"
                )
            if st.button("Save metadata", type="primary", key="ext_meta_save"):
                try:
                    if not ext_meta_file:
                        raise ValidationError("Select the PDF again before saving.")
                    result = extract.set_metadata(
                        ext_meta_file.getvalue(),
                        new_metadata,
                        ext_meta_pw or None,
                    )
                    st.success("Metadata updated.")
                    preview_pdf(result, "metadata_updated.pdf", "ext_meta_preview")
                    download_pdf(
                        "Download updated PDF",
                        result,
                        "metadata_updated.pdf",
                        "ext_meta_dl",
                    )
                except Exception as exc:
                    show_error(exc)

st.divider()
st.caption(
    "PDF Toolkit runs entirely on your machine using Streamlit, pypdf, "
    "pikepdf, pypdfium2, Pillow, and reportlab."
)
