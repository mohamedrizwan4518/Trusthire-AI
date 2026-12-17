import io
import logging
from typing import Tuple

from PIL import Image
import numpy as np

from backend.config import get_settings

logger = logging.getLogger(__name__)

_rapid_ocr_instance = None


def _get_rapid_ocr():
    global _rapid_ocr_instance
    if _rapid_ocr_instance is None:
        from rapidocr_onnxruntime import RapidOCR

        _rapid_ocr_instance = RapidOCR()
    return _rapid_ocr_instance


def ocr_image_bytes(image_bytes: bytes) -> Tuple[str, str]:
    """Run OCR on PNG/JPEG image bytes using RapidOCR with optional pytesseract fallback.

    Returns (extracted_text, engine_used).
    """
    settings = get_settings()
    engine_pref = settings.OCR_ENGINE.lower()

    if engine_pref in ("auto", "rapidocr"):
        try:
            ocr = _get_rapid_ocr()
            img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
            result, _ = ocr(np.array(img))
            if result:
                lines = [item[1] for item in result if len(item) >= 2 and item[1]]
                return "\n".join(lines), "rapidocr"
            return "", "rapidocr"
        except Exception as exc:
            logger.warning("RapidOCR failed, trying pytesseract fallback: %s", exc)

    try:
        import pytesseract

        img = Image.open(io.BytesIO(image_bytes))
        text = pytesseract.image_to_string(img)
        return text.strip(), "pytesseract"
    except Exception as exc:
        logger.warning("All OCR engines unavailable or failed: %s", exc)
        return "", "unavailable"
