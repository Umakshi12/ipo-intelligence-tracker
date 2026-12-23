from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_dataset_quality_report_detects_duplicates_and_missing_fields():
    first = client.post("/api/v1/ipos", json={
        "company_name": "Quality Report Fixture",
        "symbol": "QRFIX",
        "issue_price": 100,
        "issue_open_date": "2024-04-01",
    })
    second = client.post("/api/v1/ipos", json={
        "company_name": "Quality Report Fixture Duplicate",
        "symbol": "qrfIX",
        "issue_price": 110,
        "issue_open_date": "2024-04-02",
    })
    assert first.status_code == second.status_code == 200

    response = client.get("/api/v1/dataset/quality")
    assert response.status_code == 200
    report = response.json()
    assert report["mutates_data"] is False
    group = next(
        item for item in report["duplicate_ipo_groups"]
        if set(item["ipo_ids"]) == {first.json()["id"], second.json()["id"]}
    )
    assert group["count"] == 2
    assert report["missing_ipo_fields"]["listing_price"]["count"] >= 2
    assert "GMP" in report["gmp_policy"]
