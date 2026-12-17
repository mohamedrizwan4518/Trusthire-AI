from dataclasses import dataclass
import hashlib
import io
from pathlib import Path
from typing import Tuple

import docx
import fitz  # PyMuPDF

from backend.nlp.ocr_engine import ocr_image_bytes


class DocumentValidationError(Exception):
    """Raised when an uploaded document fails format, corruption, or content checks."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass
class ExtractedDocument:
    filename: str
    file_type: str
    file_size_bytes: int
    sha256_hash: str
    text: str
    page_count: int
    used_ocr: bool
    ocr_engine: str | None


ALLOWED_EXTENSIONS = {".pdf", ".docx"}


def compute_sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def extract_document_text(
    filename: str,
    content: bytes,
    max_size_bytes: int = 10 * 1024 * 1024,
) -> ExtractedDocument:
    """Validate and extract text from PDF (native + OCR for scanned pages) or DOCX."""
    if not filename:
        raise DocumentValidationError("Filename is required.", status_code=400)

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise DocumentValidationError(
            f"Unsupported file format '{ext}'. Allowed formats: PDF, DOCX.",
            status_code=400,
        )

    if not content or len(content) == 0:
        raise DocumentValidationError("Uploaded file is empty (0 bytes).", status_code=400)

    if len(content) > max_size_bytes:
        raise DocumentValidationError(
            f"File exceeds maximum allowed size ({max_size_bytes // (1024 * 1024)} MB).",
            status_code=413,
        )

    file_hash = compute_sha256(content)

    if ext == ".pdf":
        text, page_count, used_ocr, engine = _extract_pdf(content)
        file_type = "pdf"
    else:
        text, page_count = _extract_docx(content)
        used_ocr = False
        engine = None
        file_type = "docx"

    cleaned = "\n".join(line.rstrip() for line in text.splitlines()).strip()
    if not cleaned:
        raise DocumentValidationError(
            "No readable text could be extracted from the uploaded resume.",
            status_code=422,
        )

    return ExtractedDocument(
        filename=Path(filename).name,
        file_type=file_type,
        file_size_bytes=len(content),
        sha256_hash=file_hash,
        text=cleaned,
        page_count=page_count,
        used_ocr=used_ocr,
        ocr_engine=engine,
    )


def _extract_pdf(content: bytes) -> Tuple[str, int, bool, str | None]:
    if not content.lstrip().startswith(b"%PDF"):
        raise DocumentValidationError("Corrupted or invalid PDF file header.", status_code=400)

    try:
        doc = fitz.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise DocumentValidationError(f"Corrupted PDF document: {exc}", status_code=400) from exc

    if doc.page_count == 0:
        doc.close()
        raise DocumentValidationError("PDF contains zero pages.", status_code=422)

    page_texts: list[str] = []
    used_ocr = False
    ocr_engine: str | None = None

    try:
        for page in doc:
            native_text = (page.get_text("text") or "").strip()
            # Trigger OCR when a page appears scanned (minimal selectable text)
            if len(native_text) < 40:
                pix = page.get_pixmap(dpi=200)
                img_bytes = pix.tobytes("png")
                ocr_text, engine = ocr_image_bytes(img_bytes)
                if ocr_text.strip():
                    used_ocr = True
                    ocr_engine = engine
                    page_texts.append(ocr_text.strip())
                    continue
            if native_text:
                page_texts.append(native_text)
        page_count = doc.page_count
    finally:
        doc.close()

    return "\n\n".join(page_texts), page_count, used_ocr, ocr_engine


def _extract_docx(content: bytes) -> Tuple[str, int]:
    try:
        document = docx.Document(io.BytesIO(content))
    except Exception as exc:
        raise DocumentValidationError(f"Corrupted or invalid DOCX document: {exc}", status_code=400) from exc

    chunks: list[str] = []
    for para in document.paragraphs:
        if para.text and para.text.strip():
            chunks.append(para.text.strip())

    # Also capture table-based resume layouts
    for table in document.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text and cell.text.strip()]
            if row_cells:
                chunks.append(" | ".join(dict.fromkeys(row_cells)))

    return "\n".join(chunks), 1
