from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_csv_import_is_atomic_when_later_row_is_invalid():
    before = len(client.get("/api/v1/ipos").json())
    csv_body = (
        "company_name,issue_price,qib_subscription,published_at\n"
        "Atomic Fixture Good,100,2.5,2024-01-02T10:00:00+05:30\n"
        "Atomic Fixture Bad,not-a-number,3.0,2024-01-02T10:00:00+05:30\n"
    )
    response = client.post(
        "/api/v1/import/csv",
        data={"source_name": "Import hardening test"},
        files={"file": ("atomic.csv", csv_body, "text/csv")},
    )
    assert response.status_code == 422
    assert len(client.get("/api/v1/ipos").json()) == before


def test_csv_import_keeps_publication_time_and_marks_user_entered():
    csv_body = (
        "company_name,issue_price,qib_subscription,published_at\n"
        "Timestamp Fixture IPO,100,4.2,2024-01-02T10:00:00+05:30\n"
    )
    response = client.post(
        "/api/v1/import/csv",
        data={"source_name": "Issuer document", "source_url": "https://example.com/rhp.pdf"},
        files={"file": ("timestamp.csv", csv_body, "text/csv")},
    )
    assert response.status_code == 200
    ipo_id = response.json()["ipo_ids"][0]
    observations = client.get(f"/api/v1/ipos/{ipo_id}/observations").json()
    assert len(observations) == 1
    assert observations[0]["published_at"] == "2024-01-02T10:00:00+05:30"
    assert observations[0]["verification_status"] == "user_entered"
    # retrieved_at is assigned by the server at import time, never copied from CSV.
    assert observations[0]["retrieved_at"]


def test_csv_import_rejects_unknown_columns_and_timezone_free_timestamp():
    unknown = "company_name,issue_price,gmp\nUnknown Column IPO,100,25"
    response = client.post(
        "/api/v1/import/csv",
        data={"source_name": "Test"},
        files={"file": ("unknown.csv", unknown, "text/csv")},
    )
    assert response.status_code == 422

    no_timezone = (
        "company_name,issue_price,qib_subscription,published_at\n"
        "Bad Timestamp IPO,100,2.0,2024-01-02T10:00:00"
    )
    response = client.post(
        "/api/v1/import/csv",
        data={"source_name": "Test"},
        files={"file": ("bad-time.csv", no_timezone, "text/csv")},
    )
    assert response.status_code == 422
