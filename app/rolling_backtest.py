import json
from statistics import mean, median

from sqlalchemy.orm import Session

from app.dataset_versions import create_dataset_snapshot, get_snapshot
from app.models import BacktestRun


def run_rolling_backtest(db: Session, min_train_size: int = 3) -> dict:
    if not 3 <= min_train_size <= 50:
        raise ValueError("min_train_size must be between 3 and 50")

    snapshot_result = create_dataset_snapshot(db)
    snapshot = get_snapshot(db, snapshot_result["id"])
    dataset = json.loads(snapshot.payload_json)
    rows = dataset["records"]
    if len(rows) <= min_train_size:
        return {
            "status": "insufficient_data", "snapshot": snapshot_result,
            "sample_size": len(rows), "minimum_required": min_train_size + 1,
            "message": "Need at least min_train_size + 1 eligible IPOs for expanding-window evaluation.",
        }

    predictions = []
    for index in range(min_train_size, len(rows)):
        train = rows[:index]
        test = rows[index]
        prediction = median([float(row["listing_return_pct"]) for row in train])
        actual = float(test["listing_return_pct"])
        predictions.append({
            "ipo_id": test["ipo_id"], "issue_open_date": test["issue_open_date"],
            "predicted_return_pct": round(prediction, 4),
            "actual_return_pct": round(actual, 4),
            "absolute_error_pp": round(abs(actual - prediction), 4),
            "direction_correct": (actual >= 0) == (prediction >= 0),
            "training_size": len(train),
        })

    mae = mean(row["absolute_error_pp"] for row in predictions)
    accuracy = mean(row["direction_correct"] for row in predictions) * 100
    results = {
        "status": "evaluated",
        "method": "expanding_window_train_median_baseline",
        "snapshot_id": snapshot.id, "snapshot_hash": snapshot.snapshot_hash,
        "sample_size": len(rows), "min_train_size": min_train_size,
        "test_count": len(predictions),
        "test_mae_percentage_points": round(mae, 4),
        "test_directional_accuracy_pct": round(accuracy, 2),
        "predictions": predictions,
        "warning": "Baseline benchmark only. No feature model is trained; this is not evidence of predictive edge or investment advice.",
    }
    run = BacktestRun(
        snapshot_id=snapshot.id,
        method=results["method"],
        config_json=json.dumps({"min_train_size": min_train_size}, sort_keys=True),
        results_json=json.dumps(results, sort_keys=True),
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    results["run_id"] = run.id
    results["created_at"] = run.created_at.isoformat()
    return results
