from io import BytesIO

import pytest
from pypdf import PdfWriter

import app.document_extraction as extraction
from app.document_extraction import extract_pdf_document


def valid_pdf_bytes():
    output = BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=300, height=300)
    writer.write(output)
    return output.getvalue()


def test_rejects_non_pdf():
    with pytest.raises(ValueError, match="signature"):
        extract_pdf_document("fake.pdf", b"not a pdf")


def test_rejects_empty_pdf():
    with pytest.raises(ValueError, match="empty"):
        extract_pdf_document("empty.pdf", b"")


def test_blank_pdf_is_reported_without_ocr():
    result = extract_pdf_document("blank.pdf", valid_pdf_bytes())
    assert result["extraction_method"] == "no_text_detected"
    assert result["ocr_requested"] is False
    assert result["pages_with_text"] == 0
    assert result["financial_candidates"] == []


def test_opt_in_ocr_extracts_candidates_with_page_and_line_provenance(monkeypatch):
    monkeypatch.setattr(
        extraction, "_ocr_page_text",
        lambda _content, _page: "Revenue from operations 1,234.50\\nProfit after tax 120",
    )
    result = extract_pdf_document("scan.pdf", valid_pdf_bytes(), enable_ocr=True)
    assert result["extraction_method"] == "tesseract_ocr"
    assert result["ocr_pages_processed"] == 1
    assert result["pages"][0]["text_source"] == "tesseract_ocr"
    revenue = result["financial_candidates"][0]
    assert revenue["metric"] == "revenue"
    assert revenue["page"] == 1
    assert revenue["line_number"] == 1
    assert revenue["extraction_method"] == "tesseract_ocr"
    assert revenue["review_status"] == "needs_human_verification"
    assert result["verification_status"] == "unverified"


def test_ocr_is_not_run_when_text_layer_exists(monkeypatch):
    class FakePage:
        def extract_text(self):
            return "Revenue from operations 1,234"

    class FakeReader:
        is_encrypted = False
        pages = [FakePage()]

    monkeypatch.setattr(extraction, "PdfReader", lambda *_args, **_kwargs: FakeReader())
    monkeypatch.setattr(
        extraction, "_ocr_page_text",
        lambda *_args: pytest.fail("OCR should not run on a page with text"),
    )
    result = extract_pdf_document("text.pdf", valid_pdf_bytes(), enable_ocr=True)
    assert result["ocr_pages_processed"] == 0
    assert result["extraction_method"] == "pypdf_text_layer_no_ocr"


def test_ocr_dependency_failure_is_explicit(monkeypatch):
    def unavailable(*_args):
        raise extraction.OCRUnavailableError("Tesseract OCR is not installed")
    monkeypatch.setattr(extraction, "_ocr_page_text", unavailable)
    with pytest.raises(extraction.OCRUnavailableError, match="Tesseract"):
        extract_pdf_document("scan.pdf", valid_pdf_bytes(), enable_ocr=True)


def test_api_reports_missing_ocr_runtime_as_service_unavailable(monkeypatch):
    from fastapi.testclient import TestClient
    import app.main as main_module

    def unavailable(*_args, **_kwargs):
        raise extraction.OCRUnavailableError("Tesseract OCR is not installed")

    monkeypatch.setattr(main_module, "extract_pdf_document", unavailable)
    client = TestClient(main_module.app)
    response = client.post(
        "/api/v1/documents/extract",
        data={"enable_ocr": "true"},
        files={"file": ("scan.pdf", valid_pdf_bytes(), "application/pdf")},
    )
    assert response.status_code == 503
    assert "Tesseract" in response.json()["detail"]
