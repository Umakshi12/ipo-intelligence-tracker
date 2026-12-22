from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.models import Observation

client = TestClient(app)


def test_point_in_time_dataset_excludes_late_published_observations():
    ipo = client.post("/api/v1/ipos", json={
        "company_name": "PIT Fixture IPO",
        "issue_price": 100,
        "issue_open_date": "2024-01-10",
        "listing_date": "2024-01-20",
        "listing_price": 112,
    })
    assert ipo.status_code == 200
    ipo_id = ipo.json()["id"]

    early = client.post(f"/api/v1/ipos/{ipo_id}/observations", json={
        "metric": "revenue_growth_pct", "value": 18,
        "source_name": "Historical filing", "source_url": "https://example.com/filing",
        "published_at": "2024-01-05T09:00:00+00:00",
        "verification_status": "user_entered",
    })
    late = client.post(f"/api/v1/ipos/{ipo_id}/observations", json={
        "metric": "qib_subscription", "value": 25,
        "source_name": "Later subscription snapshot",
        "published_at": "2024-01-12T09:00:00+00:00",
        "verification_status": "user_entered",
    })
    assert early.status_code == 200 and late.status_code == 200

    # Simulate a properly archived historical retrieval timestamp. A record imported
    # today without this evidence must not be backdated into a historical feature set.
    db = SessionLocal()
    try:
        row = db.get(Observation, early.json()["id"])
        row.retrieved_at = datetime(2024, 1, 6, tzinfo=timezone.utc)
        db.commit()
    finally:
        db.close()

    response = client.get("/api/v1/dataset/point-in-time")
    assert response.status_code == 200
    record = next(x for x in response.json()["records"] if x["ipo_id"] == ipo_id)
    assert record["features"] == {"revenue_growth_pct": 18.0}
    assert "qib_subscription" not in record["features"]
    assert record["listing_return_pct"] == 12.0


def test_point_in_time_backtest_reports_insufficient_data_honestly():
    response = client.get("/api/v1/backtest/point-in-time")
    assert response.status_code == 200
    assert response.json()["status"] in {"insufficient_data", "evaluated"}
