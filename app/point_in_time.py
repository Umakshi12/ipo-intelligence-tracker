from __future__ import annotations

from datetime import date, datetime, timezone
from statistics import mean, median
from typing import Any

from sqlalchemy.orm import Session

from app.models import IPO, Observation

# Only pre-listing metrics used by the current API/import schema are eligible.
# GMP is deliberately excluded. Keep these names aligned with CSV/API metrics.
FEATURE_METRICS = {
    "qib_subscription",
    "nii_subscription",
    "retail_subscription",
    "revenue",
    "pat",
    "ebitda",
    "total_assets",
    "borrowings",
    "net_worth",
    "revenue_growth_pct",
    "pat_margin_pct",
    "debt_to_equity",
    "pe_premium_vs_peers_pct",
}


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10])
    except (TypeError, ValueError):
        return None


def _parse_timestamp(value: str | None):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        # A naive timestamp has no defensible timezone and cannot establish
        # when the information became public.
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            return None
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


def build_point_in_time_dataset(db: Session) -> dict[str, Any]:
    """Build a leakage-conscious dataset using only data knowable by issue open."""
    ipos = db.query(IPO).filter(
        IPO.issue_price > 0,
        IPO.issue_open_date.is_not(None),
        IPO.listing_date.is_not(None),
        IPO.listing_price.is_not(None),
    ).all()
    records = []
    excluded = {"invalid_dates_or_outcome": 0, "no_eligible_features": 0}

    for ipo in ipos:
        cutoff_date = _parse_date(ipo.issue_open_date)
        listing_date = _parse_date(ipo.listing_date)
        if not cutoff_date or not listing_date or listing_date < cutoff_date:
            excluded["invalid_dates_or_outcome"] += 1
            continue
        cutoff = datetime.combine(cutoff_date, datetime.min.time(), tzinfo=timezone.utc)
        observations = db.query(Observation).filter(
            Observation.ipo_id == ipo.id,
            Observation.metric.in_(FEATURE_METRICS),
            Observation.verification_status.in_(("official", "licensed", "user_entered")),
        ).all()
        features: dict[str, float] = {}
        provenance = []
        eligible = []
        for obs in observations:
            published = _parse_timestamp(obs.published_at)
            retrieved = obs.retrieved_at
            if retrieved.tzinfo is None:
                retrieved = retrieved.replace(tzinfo=timezone.utc)
            else:
                retrieved = retrieved.astimezone(timezone.utc)
            # Missing or timezone-free publication time is not point-in-time evidence.
            if not published or published > cutoff or retrieved > cutoff or retrieved < published:
                continue
            eligible.append((published, retrieved, obs.id, obs))
        # Deterministic tie-break: latest publication, then retrieval, then observation ID.
        selected = {}
        for published, retrieved, obs_id, obs in sorted(eligible, key=lambda item: (item[0], item[1], item[2])):
            selected[obs.metric] = (published, retrieved, obs)
        for metric, (published, retrieved, obs) in sorted(selected.items()):
            features[metric] = float(obs.value)
            provenance.append({
                "observation_id": obs.id,
                "metric": obs.metric,
                "source_name": obs.source_name,
                "source_url": obs.source_url,
                "published_at": published.isoformat(),
                "retrieved_at": retrieved.isoformat(),
                "verification_status": obs.verification_status,
            })
        if not features:
            excluded["no_eligible_features"] += 1
            continue
        records.append({
            "ipo_id": ipo.id,
            "company_name": ipo.company_name,
            "issue_open_date": cutoff_date.isoformat(),
            "listing_date": listing_date.isoformat(),
            "issue_price": float(ipo.issue_price),
            "features": features,
            "feature_provenance": provenance,
            "listing_return_pct": round((float(ipo.listing_price) / float(ipo.issue_price) - 1) * 100, 4),
        })

    records.sort(key=lambda row: (row["issue_open_date"], row["ipo_id"]))
    return {
        "as_of_rule": "Only timezone-aware observations published_at AND retrieved_at on/before issue_open_date are eligible.",
        "feature_allowlist": sorted(FEATURE_METRICS),
        "excluded_gmp": True,
        "record_count": len(records),
        "excluded": excluded,
        "records": records,
    }


def run_chronological_backtest(db: Session, train_fraction: float = 0.7) -> dict[str, Any]:
    """Evaluate a train-period median-return baseline on a later chronological holdout."""
    if not 0.5 <= train_fraction < 0.9:
        raise ValueError("train_fraction must be between 0.5 and 0.9")
    dataset = build_point_in_time_dataset(db)
    rows = dataset["records"]
    if len(rows) < 5:
        return {
            "status": "insufficient_data",
            "sample_size": len(rows),
            "minimum_required": 5,
            "message": "Add at least five IPOs with listing outcomes and timestamped, pre-issue-open observations.",
            "dataset_exclusions": dataset["excluded"],
        }
    split = int(len(rows) * train_fraction)
    split = min(max(split, 2), len(rows) - 1)
    train, test = rows[:split], rows[split:]
    train_returns = [row["listing_return_pct"] for row in train]
    prediction = median(train_returns)
    actual = [row["listing_return_pct"] for row in test]
    mae = mean(abs(value - prediction) for value in actual)
    direction = mean((value >= 0) == (prediction >= 0) for value in actual) * 100
    return {
        "status": "evaluated",
        "method": "chronological_holdout_train_median_baseline",
        "train_size": len(train),
        "test_size": len(test),
        "train_date_range": [train[0]["issue_open_date"], train[-1]["issue_open_date"]],
        "test_date_range": [test[0]["issue_open_date"], test[-1]["issue_open_date"]],
        "baseline_prediction_pct": round(prediction, 4),
        "test_mae_percentage_points": round(mae, 4),
        "test_directional_accuracy_pct": round(direction, 2),
        "test_actual_returns_pct": [round(value, 4) for value in actual],
        "warning": "A small historical sample and simple baseline are not evidence of predictive edge. This is not an ML model or investment advice.",
        "dataset_exclusions": dataset["excluded"],
    }
