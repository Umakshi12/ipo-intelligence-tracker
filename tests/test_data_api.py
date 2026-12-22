from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_ipo_and_record_source_observation():
    created = client.post("/api/v1/ipos", json={"company_name":"Test Research IPO","issue_price":120})
    assert created.status_code == 200
    ipo_id = created.json()["id"]
    observation = client.post(f"/api/v1/ipos/{ipo_id}/observations", json={
        "metric":"qib_subscription","value":4.2,"unit":"x",
        "source_name":"Test fixture","verification_status":"user_entered"
    })
    assert observation.status_code == 200
    rows = client.get(f"/api/v1/ipos/{ipo_id}/observations")
    assert rows.status_code == 200
    assert rows.json()[0]["verification_status"] == "user_entered"

def test_csv_import_requires_core_columns():
    response = client.post("/api/v1/import/csv",
        data={"source_name":"Test CSV"},
        files={"file":("bad.csv","name,price\nDemo,100","text/csv")})
    assert response.status_code == 422

def test_backtest_empty_or_valid_shape():
    response = client.get("/api/v1/backtest/summary")
    assert response.status_code == 200
    assert "sample_size" in response.json()
