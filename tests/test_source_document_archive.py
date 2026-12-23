from io import BytesIO
from pypdf import PdfWriter
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def valid_pdf_bytes():
    output = BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=300, height=300)
    writer.write(output)
    return output.getvalue()


def test_source_document_archive_round_trip_and_review():
    pdf = valid_pdf_bytes()
    archived = client.post(
        "/api/v1/source-documents",
        data={"source_name": "User supplied issuer filing", "source_url": "https://example.com/rhp.pdf"},
        files={"file": ("offer-document.pdf", pdf, "application/pdf")},
    )
    assert archived.status_code == 201
    metadata = archived.json()
    assert metadata["verification_status"] == "unverified"
    assert metadata["file_bytes"] == len(pdf)
    assert len(metadata["content_sha256"]) == 64

    downloaded = client.get(metadata["download_url"])
    assert downloaded.status_code == 200
    assert downloaded.content == pdf
    assert downloaded.headers["x-content-sha256"] == metadata["content_sha256"]

    review = client.post(
        f"/api/v1/source-documents/{metadata['id']}/reviews",
        json={"reviewer_label": "Reviewer A", "outcome": "needs_follow_up",
              "notes": "Confirm issuer identity and document version against the official filing."},
    )
    assert review.status_code == 201
    assert "self-asserted" in review.json()["warning"]

    detail = client.get(f"/api/v1/source-documents/{metadata['id']}").json()
    assert len(detail["reviews"]) == 1
    assert detail["reviews"][0]["outcome"] == "needs_follow_up"


def test_source_document_can_be_linked_to_observation_with_page_reference():
    pdf = valid_pdf_bytes()
    archived = client.post(
        "/api/v1/source-documents",
        data={"source_name": "Issuer filing"},
        files={"file": ("linked.pdf", pdf, "application/pdf")},
    )
    doc_id = archived.json()["id"]
    ipo = client.post("/api/v1/ipos", json={"company_name": "Evidence Link IPO", "issue_price": 100})
    ipo_id = ipo.json()["id"]
    observation = client.post(
        f"/api/v1/ipos/{ipo_id}/observations",
        json={"metric": "revenue", "value": 125.0, "unit": "INR crore",
              "period": "FY2025", "source_name": "Issuer filing"},
    )
    assert observation.status_code == 200
    observation_id = observation.json()["id"]

    linked = client.post(
        f"/api/v1/source-documents/{doc_id}/observations/{observation_id}",
        json={"page_reference": "PDF page 142", "reviewer_note": "Consolidated statement, FY2025."},
    )
    assert linked.status_code == 201
    assert linked.json()["link_status"] == "evidence_linked"
    assert client.post(
        f"/api/v1/source-documents/{doc_id}/observations/{observation_id}",
        json={"page_reference": "PDF page 142"},
    ).status_code == 409


def test_source_document_rejects_invalid_upload_and_missing_document():
    bad = client.post(
        "/api/v1/source-documents",
        data={"source_name": "Test"},
        files={"file": ("bad.pdf", b"not a PDF", "application/pdf")},
    )
    assert bad.status_code == 422
    assert client.get("/api/v1/source-documents/99999999").status_code == 404
