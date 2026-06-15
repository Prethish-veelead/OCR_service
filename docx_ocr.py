"""Make a Word document's embedded-image text searchable WITHOUT leaving .docx.

Opens the original file, OCRs each embedded image, appends the extracted text as
a small 'Searchable text (OCR)' section, and returns the modified .docx bytes.
The original layout is preserved (no lossy PDF round-trip).
"""
import io
import logging
import zipfile

import pytesseract
from docx import Document
from docx.shared import Pt
from PIL import Image

from config import Config

log = logging.getLogger("docx-ocr")


def _prep(img: "Image.Image") -> "Image.Image":
    """Light preprocessing to help Tesseract: grayscale + upscale small images."""
    img = img.convert("L")
    w, h = img.size
    if max(w, h) < 1500:          # upscale small images so small text is legible
        img = img.resize((w * 2, h * 2), Image.LANCZOS)
    return img


def ocr_images_in_docx(data: bytes) -> tuple[bytes, str]:
    """Return (modified_docx_bytes, combined_extracted_text)."""
    texts = []
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for name in z.namelist():
            if not name.startswith("word/media/"):
                continue
            try:
                img = Image.open(io.BytesIO(z.read(name)))
                t = pytesseract.image_to_string(_prep(img), lang=Config.OCR_LANGUAGES).strip()
                if t:
                    texts.append(t)
            except Exception as e:  # noqa: BLE001
                log.warning("OCR failed for %s: %s", name, e)

    combined = "\n\n".join(texts).strip()

    doc = Document(io.BytesIO(data))
    if combined:
        doc.add_paragraph()  # spacer
        heading = doc.add_paragraph("Searchable text (OCR)")
        if heading.runs:
            heading.runs[0].bold = True
        body = doc.add_paragraph(combined)
        for r in body.runs:
            r.font.size = Pt(8)

    out = io.BytesIO()
    doc.save(out)
    return out.getvalue(), combined
