from __future__ import annotations

import hashlib
import io
import re
from pypdf import PdfReader

MAX_PDF_BYTES = 15_000_000
MAX_PAGES = 500

# Candidate values are intentionally not written into financial observations.
# A reviewer must confirm metric, period, unit, and source context first.
LABELS = {
    "revenue": ("revenue", "revenue from operations", "total income"),
    "profit_after_tax": ("profit for the year", "profit after tax", "profit/(loss) for the year"),
    "ebitda": ("ebitda", "earnings before interest, tax, depreciation"),
    "total_assets": ("total assets",),
    "borrowings": ("total borrowings", "borrowings"),
    "net_worth": ("net worth", "total equity"),
}
NUMBER = re.compile(r"(?<![A-Za-z])(?:₹|Rs\.?\s*)?([0-9]{1,3}(?:,[0-9]{2,3})*(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?)")

def extract_pdf_document(filename: str, content: bytes, source_url: str | None = None) -> dict:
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
        for index, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            pages.append({"page": index, "text": text})
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"Could not read PDF: {exc}") from exc

    candidates = []
    for page in pages:
        for line in page["text"].splitlines():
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
                            "review_status": "needs_human_verification",
                        })
                    break

    return {
        "filename": filename[:255],
        "sha256": hashlib.sha256(content).hexdigest(),
        "source_url": source_url,
        "page_count": len(pages),
        "pages_with_text": sum(1 for p in pages if p["text"].strip()),
        "pages": pages,
        "financial_candidates": candidates,
        "extraction_method": "pypdf_text_layer_no_ocr",
        "verification_status": "unverified",
        "warning": "Extracted text and numeric candidates are not verified financial facts. Confirm the exact statement, reporting period, unit, and page before adding an observation. Scanned/image-only pages require OCR or manual review.",
    }
