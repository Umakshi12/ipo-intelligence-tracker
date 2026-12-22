from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def sample_payload():
    return {
        "company_name": "Example Industries",
        "issue_price": 100,
        "qib_subscription": 8,
        "nii_subscription": 5,
        "retail_subscription": 3,
        "revenue_growth_pct": 25,
        "pat_margin_pct": 12,
        "debt_to_equity": 0.4,
        "pe_premium_vs_peers_pct": 10,
        "market_sentiment": 1,
    }

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_estimate_is_explicitly_not_gmp():
    response = client.post("/api/v1/estimate", json=sample_payload())
    assert response.status_code == 200
    data = response.json()
    assert data["actual_gmp"] is None
    assert data["estimate_type"] == "experimental_heuristic_scenario"
    assert len(data["estimated_return_range_pct"]) == 2
    assert data["illustrative_price_range"][0] <= data["illustrative_price_range"][1]

def test_invalid_issue_price_rejected():
    payload = sample_payload()
    payload["issue_price"] = 0
    assert client.post("/api/v1/estimate", json=payload).status_code == 422

def test_unknown_fields_rejected():
    payload = sample_payload()
    payload["claimed_gmp"] = 50
    assert client.post("/api/v1/estimate", json=payload).status_code == 422
