from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.models import Observation

client = TestClient(app)


def _archive_retrieval(observation_ids, retrieved_at="2024-01-06T00:00:00+00:00"):
    db = SessionLocal()
    try:
        for observation_id in observation_ids:
            row = db.get(Observation, observation_id)
            row.retrieved_at = datetime.fromisoformat(retrieved_at)
        db.commit()
    finally:
        db.close()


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
    _archive_retrieval([early.json()["id"]])

    response = client.get("/api/v1/dataset/point-in-time")
    assert response.status_code == 200
    record = next(x for x in response.json()["records"] if x["ipo_id"] == ipo_id)
    assert record["features"] == {"revenue_growth_pct": 18.0}
    assert "qib_subscription" not in record["features"]
    assert record["listing_return_pct"] == 12.0


def test_point_in_time_accepts_import_schema_metric_names_and_rejects_naive_time():
    ipo = client.post("/api/v1/ipos", json={
        "company_name": "Metric Alias Fixture IPO",
        "issue_price": 100,
        "issue_open_date": "2024-02-10",
        "listing_date": "2024-02-20",
        "listing_price": 108,
    })
    ipo_id = ipo.json()["id"]
    debt = client.post(f"/api/v1/ipos/{ipo_id}/observations", json={
        "metric": "debt_to_equity", "value": 0.4,
        "source_name": "Reviewed balance sheet",
        "published_at": "2024-02-01T09:00:00+05:30",
        "verification_status": "user_entered",
    })
    pe = client.post(f"/api/v1/ipos/{ipo_id}/observations", json={
        "metric": "pe_premium_vs_peers_pct", "value": 12,
        "source_name": "Peer valuation worksheet",
        "published_at": "2024-02-02T09:00:00+05:30",
        "verification_status": "user_entered",
    })
    naive = client.post(f"/api/v1/ipos/{ipo_id}/observations", json={
        "metric": "revenue_growth_pct", "value": 30,
        "source_name": "Timestamp without timezone",
        "published_at": "2024-02-03T09:00:00",
        "verification_status": "user_entered",
    })
    assert debt.status_code == pe.status_code == naive.status_code == 200
    _archive_retrieval(
        [debt.json()["id"], pe.json()["id"], naive.json()["id"]],
        retrieved_at="2024-02-04T00:00:00+00:00",
    )

    response = client.get("/api/v1/dataset/point-in-time")
    record = next(x for x in response.json()["records"] if x["ipo_id"] == ipo_id)
    assert record["features"] == {
        "debt_to_equity": 0.4,
        "pe_premium_vs_peers_pct": 12.0,
    }
    assert "revenue_growth_pct" not in record["features"]


def test_point_in_time_backtest_reports_insufficient_data_honestly():
    response = client.get("/api/v1/backtest/point-in-time")
    assert response.status_code == 200
    assert response.json()["status"] in {"insufficient_data", "evaluated"}


def test_point_in_time_excludes_retrieval_before_publication():
    ipo = client.post("/api/v1/ipos", json={
        "company_name": "Impossible Chronology Fixture IPO",
        "issue_price": 100,
        "issue_open_date": "2024-03-10",
        "listing_date": "2024-03-20",
        "listing_price": 105,
    })
    assert ipo.status_code == 200
    ipo_id = ipo.json()["id"]
    observation = client.post(f"/api/v1/ipos/{ipo_id}/observations", json={
        "metric": "revenue_growth_pct", "value": 21,
        "source_name": "Chronology fixture",
        "published_at": "2024-03-05T09:00:00+00:00",
        "verification_status": "user_entered",
    })
    assert observation.status_code == 200
    _archive_retrieval(
        [observation.json()["id"]],
        retrieved_at="2024-03-04T09:00:00+00:00",
    )

    response = client.get("/api/v1/dataset/point-in-time")
    assert response.status_code == 200
    assert all(row["ipo_id"] != ipo_id for row in response.json()["records"])
