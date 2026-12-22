from app.document_extraction import extract_pdf_document

def test_rejects_non_pdf():
    try:
        extract_pdf_document("fake.pdf", b"not a pdf")
        assert False, "Expected invalid PDF error"
    except ValueError as exc:
        assert "signature" in str(exc)

def test_rejects_empty_pdf():
    try:
        extract_pdf_document("empty.pdf", b"")
        assert False, "Expected empty PDF error"
    except ValueError as exc:
        assert "empty" in str(exc)

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_pdf_endpoint_rejects_non_pdf_upload():
    response = client.post(
        "/api/v1/documents/extract",
        files={"file": ("offer.pdf", b"not a pdf", "application/pdf")},
    )
    assert response.status_code == 422
