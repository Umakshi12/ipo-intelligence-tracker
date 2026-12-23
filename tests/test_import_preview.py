from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_csv_preview_is_read_only_and_reports_hash_and_duplicates():
    before = len(client.get("/api/v1/ipos").json())
    csv_body = (
        "company_name,issue_price,symbol,issue_open_date,qib_subscription\n"
        "Preview Fixture IPO,100,PREVIEWFIX,2025-01-10,2.5\n"
        "Preview Fixture IPO Duplicate,101,PREVIEWFIX,2025-01-10,3.0\n"
    )
    response = client.post(
        "/api/v1/import/csv/preview",
        data={"source_name": "Preview test"},
        files={"file": ("preview.csv", csv_body, "text/csv")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["valid"] is True
    assert payload["dry_run"] is True
    assert payload["writes_performed"] is False
    assert payload["row_count"] == 2
    assert payload["observation_count"] == 2
    assert len(payload["sha256"]) == 64
    assert len(payload["duplicate_candidates_within_file"]) == 2
    assert len(client.get("/api/v1/ipos").json()) == before


def test_csv_preview_rejects_invalid_values_without_writing():
    before = len(client.get("/api/v1/ipos").json())
    csv_body = "company_name,issue_price\nPreview Invalid IPO,not-a-number\n"
    response = client.post(
        "/api/v1/import/csv/preview",
        data={"source_name": "Preview test"},
        files={"file": ("invalid.csv", csv_body, "text/csv")},
    )
    assert response.status_code == 422
    assert len(client.get("/api/v1/ipos").json()) == before
