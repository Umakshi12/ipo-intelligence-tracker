from __future__ import annotations

import hashlib
import io
import re
from pypdf import PdfReader

MAX_PDF_BYTES = 15_000_000
MAX_PAGES = 500
MAX_OCR_PAGES = 20
MAX_PAGE_TEXT_CHARS = 20_000

LABELS = {
    "revenue": ("revenue", "revenue from operations", "total income"),
    "profit_after_tax": ("profit for the year", "profit after tax", "profit/(loss) for the year"),
    "ebitda": ("ebitda", "earnings before interest, tax, depreciation"),
    "total_assets": ("total assets",),
    "borrowings": ("total borrowings", "borrowings"),
    "net_worth": ("net worth", "total equity"),
}
NUMBER = re.compile(r"(?<![A-Za-z])(?:₹|Rs\.?\s*)?([0-9]{1,3}(?:,[0-9]{2,3})*(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?)")


class OCRUnavailableError(RuntimeError):
    """Raised when OCR was requested but its optional runtime is unavailable."""


def _ocr_page_text(content: bytes, page_index: int) -> str:
    """OCR one zero-based PDF page. Requires PyMuPDF, Pillow and Tesseract."""
    try:
        import fitz
        import pytesseract
        from PIL import Image
    except ImportError as exc:
        raise OCRUnavailableError(
            "OCR dependencies are unavailable. Install the optional OCR dependencies and Tesseract."
        ) from exc

    try:
        with fitz.open(stream=content, filetype="pdf") as document:
            page = document.load_page(page_index)
            pixmap = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
            image = Image.open(io.BytesIO(pixmap.tobytes("png")))
            return pytesseract.image_to_string(image, config="--psm 6", timeout=15)[:MAX_PAGE_TEXT_CHARS]
    except Exception as exc:
        if exc.__class__.__name__ in {"TesseractNotFoundError", "TesseractError", "RuntimeError"}:
            raise OCRUnavailableError(
                "Tesseract OCR is not installed or could not process this page. Install the Tesseract system package."
            ) from exc
        raise ValueError(f"OCR failed on PDF page {page_index + 1}: {exc}") from exc


def _financial_candidates(pages: list[dict]) -> list[dict]:
    candidates = []
    for page in pages:
        for line_number, line in enumerate(page["text"].splitlines(), start=1):
            normalized = " ".join(line.lower().split())
            for metric, aliases in LABELS.items():
                if any(alias in normalized for alias in aliases):
                    numbers = NUMBER.findall(line)
                    if numbers:
                        candidates.append({
                            "metric": metric,
                            "raw_line": line.strip()[:500],
                            "numeric_candidates": numbers[:6],
                            "page": page["page"],
                            "line_number": line_number,
                            "extraction_method": page["text_source"],
                            "review_status": "needs_human_verification",
                        })
                    break
    return candidates


def extract_pdf_document(
    filename: str,
    content: bytes,
    source_url: str | None = None,
    enable_ocr: bool = False,
) -> dict:
    if not content:
        raise ValueError("The uploaded PDF is empty")
    if len(content) > MAX_PDF_BYTES:
        raise ValueError("PDF must be 15 MB or smaller")
    if not content.startswith(b"%PDF-"):
        raise ValueError("The uploaded file does not have a valid PDF signature")
    try:
        reader = PdfReader(io.BytesIO(content), strict=True)
        if reader.is_encrypted:
            raise ValueError("Encrypted PDFs are not supported; upload an accessible PDF")
        if len(reader.pages) > MAX_PAGES:
            raise ValueError(f"PDF exceeds the {MAX_PAGES}-page processing limit")
        pages = []
        ocr_pages_used = 0
        ocr_skipped_pages = []
        for index, page in enumerate(reader.pages):
            text = (page.extract_text() or "")[:MAX_PAGE_TEXT_CHARS]
            has_text = bool(text.strip())
            text_source = "pypdf_text_layer" if has_text else "no_text_detected"
            if not has_text and enable_ocr:
                if ocr_pages_used >= MAX_OCR_PAGES:
                    ocr_skipped_pages.append(index + 1)
                else:
                    text = _ocr_page_text(content, index)
                    text_source = "tesseract_ocr" if text.strip() else "no_text_detected"
                    ocr_pages_used += 1
            pages.append({"page": index + 1, "text": text, "text_source": text_source})
    except (ValueError, OCRUnavailableError):
        raise
    except Exception as exc:
        raise ValueError(f"Could not read PDF: {exc}") from exc

    candidates = _financial_candidates(pages)
    methods = sorted({p["text_source"] for p in pages if p["text_source"] != "no_text_detected"})
    if not methods:
        method = "no_text_detected"
    elif methods == ["pypdf_text_layer"]:
        method = "pypdf_text_layer_no_ocr"
    elif methods == ["tesseract_ocr"]:
        method = "tesseract_ocr"
    else:
        method = "mixed_text_and_ocr"

    return {
        "filename": filename[:255],
        "sha256": hashlib.sha256(content).hexdigest(),
        "source_url": source_url,
        "page_count": len(pages),
        "pages_with_text": sum(1 for p in pages if p["text"].strip()),
        "ocr_requested": enable_ocr,
        "ocr_pages_processed": ocr_pages_used,
        "ocr_page_limit": MAX_OCR_PAGES,
        "ocr_skipped_pages": ocr_skipped_pages,
        "pages": pages,
        "financial_candidates": candidates,
        "extraction_method": method,
        "verification_status": "unverified",
        "warning": "Extracted text and numeric candidates are not verified financial facts. OCR may misread digits, signs, decimal points and table columns. Confirm the exact statement, reporting period, unit, and page before adding an observation. Candidates are never saved as observations automatically.",
    }
