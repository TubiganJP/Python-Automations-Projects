# PDF Toolkit

A local, browser-based PDF toolbox with **8 tools** and a simple UI.
Everything runs on your own computer — files are processed in memory and are
never uploaded anywhere.

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![UI](https://img.shields.io/badge/UI-Streamlit-ff4b4b)
![Tests](https://img.shields.io/badge/tests-pytest-green)

## Features

| Tool | What it does |
|---|---|
| **Merge** | Combine two or more PDFs into one (files are merged in the order selected). |
| **Split** | Split by custom page ranges (`1-3, 5, 7-`) or into fixed chunks (every N pages). Multiple outputs download as a ZIP. |
| **Organize** | Rotate pages (all or selected), delete pages, or reorder pages using a simple order list like `3,1,2`. |
| **Compress** | Lossless optimization with two levels (Light / Strong). Shows before/after size and bytes saved. Text stays selectable. |
| **Convert** | Images → PDF (PNG, JPG, BMP, WebP, TIFF, transparency handled) and PDF → images (PNG/JPEG, adjustable DPI). |
| **Security** | Password-protect a PDF (AES-256, AES-128, or RC4-128) and unlock password-protected PDFs. |
| **Watermark & Page Numbers** | Add a diagonal text watermark (opacity, size, angle, color) or sequential page numbers (start value, position, skip first page). |
| **Extract** | Extract selectable text from a PDF and view/edit document metadata (Title, Author, Subject, Keywords, Creator, Producer). |

Every generated file is shown in a **preview before you download it** — PDFs
open in an embedded viewer, converted pages appear in an image gallery with
per-page download buttons, and split outputs each get their own preview and
download button.

## Quick start (Windows)

1. Make sure Python 3.10 or newer is installed.
2. Double-click **`run.bat`**.

The script creates a local virtual environment, installs the dependencies the
first time, and opens the app in your default browser at
`http://localhost:8501`.

If you cloned the whole repository, first open
`Python-Automations-Projects-Re-uploaded-from-Before-/PDF Toolkit`.

### Manual start

```powershell
cd "PDF Toolkit"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

To stop the app, press `Ctrl+C` in the terminal or close the window.

## Project structure

```text
PDF Toolkit/
├── app.py                  # Streamlit UI (tabs only; no PDF logic)
├── core/                   # Pure Python, UI-independent modules
│   ├── merge.py            # Merge PDFs
│   ├── split.py            # Split by ranges / chunks
│   ├── organize.py         # Rotate, delete, reorder pages
│   ├── compress.py         # Lossless compression (pikepdf)
│   ├── convert.py          # Images ↔ PDF
│   ├── security.py         # Encrypt / decrypt
│   ├── watermark.py        # Watermarks and page numbers
│   ├── extract.py          # Text extraction and metadata
│   ├── pagespec.py         # Page range / order parsing
│   └── validators.py       # File checks, password handling, errors
├── tests/                  # pytest suite (includes UI render test)
├── run.bat                 # One-click launcher for Windows
├── requirements.txt        # Runtime dependencies
├── requirements-dev.txt    # Runtime + pytest
└── README.md
```

All PDF logic lives in `core/` with no Streamlit imports, so it can be reused
from a CLI, a different UI, or a web deployment later.

## Limits & notes

- Maximum file size: **100 MB** per file.
- **Compression is lossless** (stream/object recompression). Scanned-image PDFs
  that are already compressed may not shrink further; the app tells you when
  the original is already optimal.
- Text extraction only works on PDFs with a text layer. Scanned documents need
  OCR, which is not included.
- Encrypted PDFs cannot be recovered without their password.
- Supported on Windows (run.bat). On macOS/Linux use the manual start commands.

## Running the tests

```powershell
pip install -r requirements-dev.txt
pytest -q
```

## Tech stack

- **UI:** [Streamlit](https://streamlit.io/) (open source)
- **PDF:** [pypdf](https://pypdf.readthedocs.io/), [pikepdf](https://pikepdf.readthedocs.io/), [pypdfium2](https://github.com/pypdfium2-team/pypdfium2)
- **Images & overlays:** [Pillow](https://python-pillow.org/), [reportlab](https://www.reportlab.com/)
- **Encryption:** [cryptography](https://cryptography.io/)

Everything is free and open source — no paid services or API keys.

## Future: free deployment options

No deployment is configured yet; the app is local-only. When ready, these are
all free paths from this same codebase:

- **Streamlit Community Cloud** — connect the GitHub repo, set `app.py` as the
  entry point; auto-deploys on every push (free tier, public apps, ~1 GB RAM).
- **Hugging Face Spaces** — create a Space with the Streamlit SDK and push the
  same files (free CPU tier).
- **Docker / self-host** — add a small `Dockerfile` (e.g.
  `python:3.12-slim`, `pip install -r requirements.txt`,
  `streamlit run app.py --server.address 0.0.0.0`) and run on any free/cheap
  host.
- **GitHub Pages (client-side only)** — would require rewriting the UI in
  JavaScript (pdf-lib / pdf.js) since Pages is static hosting; more work, but
  files would never leave the browser.

For Streamlit Cloud, keeping `app.py` and `requirements.txt` at the root of
the deployed repo (a standalone repo for this project) is the simplest setup.
