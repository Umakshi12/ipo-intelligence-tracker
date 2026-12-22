from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_source_registry_creates_pending_review_source():
    response = client.post("/api/v1/sources", json={
        "source_name": "Registry Fixture Source",
        "source_type": "issuer",
        "base_url": "https://example.com/investors",
        "terms_url": "https://example.com/terms",
        "access_method": "manual",
        "permitted_use": "Manual review and internal research only",
        "redistribution_allowed": False,
    })
    assert response.status_code == 201
    body = response.json()
    assert body["review_status"] == "pending_review"
    assert body["redistribution_allowed"] is False
    listed = client.get("/api/v1/sources")
    assert any(x["source_name"] == "Registry Fixture Source" for x in listed.json())


def test_source_registry_rejects_invalid_url_and_duplicate_name():
    payload = {
        "source_name": "Invalid Registry Fixture",
        "source_type": "exchange",
        "base_url": "javascript:alert(1)",
        "access_method": "documented_api",
        "permitted_use": "Pending terms review",
    }
    assert client.post("/api/v1/sources", json=payload).status_code == 422
    payload["base_url"] = "https://example.com/api"
    assert client.post("/api/v1/sources", json=payload).status_code == 201
    assert client.post("/api/v1/sources", json=payload).status_code == 422


def test_dataset_snapshot_is_retrievable_and_hash_is_stable_for_same_data():
    first = client.post("/api/v1/datasets/snapshots")
    second = client.post("/api/v1/datasets/snapshots")
    assert first.status_code == 201 and second.status_code == 201
    a, b = first.json(), second.json()
    assert a["snapshot_hash"] == b["snapshot_hash"]
    assert a["record_count"] >= 0
    detail = client.get(f"/api/v1/datasets/snapshots/{a['id']}")
    assert detail.status_code == 200
    assert detail.json()["dataset"]["record_count"] == a["record_count"]
    assert detail.json()["integrity_check"] == {"verified": True, "algorithm": "sha256"}


def test_rolling_backtest_validates_minimum_training_size():
    response = client.post("/api/v1/backtest/rolling?min_train_size=2")
    assert response.status_code == 422

def test_rolling_backtest_runs_with_archived_point_in_time_fixture_data():
    from datetime import datetime, timezone
    from app.database import SessionLocal
    from app.models import Observation

    for index in range(4):
        issue_date = f"2019-0{index + 1}-01"
        created = client.post("/api/v1/ipos", json={
            "company_name": f"Rolling Fixture IPO {index}",
            "issue_price": 100,
            "issue_open_date": issue_date,
            "listing_date": f"2019-0{index + 1}-10",
            "listing_price": 105 + index,
        })
        assert created.status_code == 200
        observation = client.post(f"/api/v1/ipos/{created.json()['id']}/observations", json={
            "metric": "revenue_growth_pct", "value": 10 + index,
            "source_name": "Archived fixture",
            "published_at": "2018-12-01T10:00:00+00:00",
            "verification_status": "user_entered",
        })
        assert observation.status_code == 200
        db = SessionLocal()
        try:
            row = db.get(Observation, observation.json()["id"])
            row.retrieved_at = datetime(2018, 12, 2, tzinfo=timezone.utc)
            db.commit()
        finally:
            db.close()

    response = client.post("/api/v1/backtest/rolling?min_train_size=3")
    assert response.status_code == 200
    assert response.json()["status"] == "evaluated"
    assert response.json()["test_count"] >= 1
    assert response.json()["snapshot_hash"]
    assert client.get("/api/v1/backtest/runs").status_code == 200
