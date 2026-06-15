"""OCR routing 'brain' — operates on bytes so it can be driven by the Graph API.

Routes: image / scanned PDF / mixed PDF / born-digital / Word-with-images.
Word stays Word: its embedded-image text is OCR'd and appended in place.
"""
import io
import logging
import os
import tempfile
import zipfile

import fitz  # PyMuPDF
import ocrmypdf

import docx_ocr
from config import Config

log = logging.getLogger("ocr-core")

SCANNED = "scanned"
MIXED = "mixed"
BORN_DIGITAL = "born_digital"
IMAGE = "image"

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp", ".gif"}
DOCX_EXTS = {".docx", ".doc"}


def _ext(name: str) -> str:
    return os.path.splitext(name)[1].lower()


def is_image(name: str) -> bool:
    return _ext(name) in IMAGE_EXTS


def is_word(name: str) -> bool:
    return _ext(name) in DOCX_EXTS


def docx_has_images(data: bytes) -> bool:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            return any(n.startswith("word/media/") for n in z.namelist())
    except Exception:  # noqa: BLE001
        return False


def classify_pdf(pdf_bytes: bytes) -> str:
    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception as e:  # noqa: BLE001
        log.warning("Not a parseable PDF (%s); treating as scanned.", e)
        return SCANNED
    total_chars = 0
    has_image = False
    for page in doc:
        total_chars += len(page.get_text("text").strip())
        if page.get_images():
            has_image = True
    doc.close()
    has_text = total_chars >= Config.TEXT_LAYER_MIN
    if has_image:
        return MIXED if has_text else SCANNED
    return BORN_DIGITAL if has_text else SCANNED


def _ocr_kwargs(route: str, sidecar: str) -> dict:
    base = dict(language=Config.OCR_LANGUAGES, sidecar=sidecar, progress_bar=False)
    if route == MIXED:
        base["redo_ocr"] = True
    elif route == IMAGE:
        base.update(image_dpi=Config.IMAGE_DPI, deskew=True, rotate_pages=True)
    else:  # SCANNED
        base.update(skip_text=True, deskew=True, rotate_pages=True)
    return base


def run_ocr(data: bytes, route: str, suffix: str) -> tuple[bytes, str]:
    with tempfile.TemporaryDirectory() as tmp:
        in_path = os.path.join(tmp, "input" + (suffix or ".pdf"))
        out_path = os.path.join(tmp, "output.pdf")
        sidecar = os.path.join(tmp, "text.txt")
        with open(in_path, "wb") as f:
            f.write(data)
        ocrmypdf.ocr(in_path, out_path, **_ocr_kwargs(route, sidecar))
        with open(out_path, "rb") as f:
            pdf_out = f.read()
        text = ""
        if os.path.exists(sidecar):
            with open(sidecar, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
    return pdf_out, text


def _no_text(text: str) -> bool:
    return len((text or "").strip()) < Config.NO_TEXT_MIN_CHARS


def process_document(data: bytes, file_name: str) -> dict:
    """action: skip | no_text | replace_docx | replace | sibling"""
    ext = _ext(file_name)
    stem = os.path.splitext(file_name)[0]

    # ---- Word: keep .docx, OCR embedded images, append text in place ----
    if is_word(file_name):
        if not docx_has_images(data):
            return {"action": "skip", "reason": "word-no-images", "route": None}
        new_docx, text = docx_ocr.ocr_images_in_docx(data)
        if _no_text(text):
            return {"action": "no_text", "route": "word", "text": text}
        return {"action": "replace_docx", "route": "word", "docx": new_docx, "text": text}

    # ---- Image -> new searchable PDF ----
    if is_image(file_name):
        out_pdf, text = run_ocr(data, IMAGE, ext)
        if _no_text(text):
            return {"action": "no_text", "route": IMAGE, "text": text}
        return {"action": "sibling", "route": IMAGE, "pdf": out_pdf,
                "text": text, "out_name": stem + ".pdf"}

    # ---- PDF ----
    route = classify_pdf(data)
    if route == BORN_DIGITAL:
        return {"action": "skip", "reason": "born-digital", "route": route}
    out_pdf, text = run_ocr(data, route, ext or ".pdf")
    if route == SCANNED and _no_text(text):
        return {"action": "no_text", "route": route, "text": text}
    return {"action": "replace", "route": route, "pdf": out_pdf, "text": text}
