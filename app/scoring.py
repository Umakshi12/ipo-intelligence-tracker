from __future__ import annotations
from app.schemas import IPOEstimateRequest, IPOEstimateResponse

def _clip(value: float, low: float = -1.0, high: float = 1.0) -> float:
    return max(low, min(high, value))

def _subscription_score(value: float) -> float:
    # Log scaling limits domination by extreme subscription multiples.
    import math
    return _clip((math.log1p(value) / math.log1p(20)) * 2 - 1)

def estimate_listing_scenario(x: IPOEstimateRequest) -> IPOEstimateResponse:
    """Return a transparent heuristic scenario. This is not a fitted prediction model."""
    qib = _subscription_score(x.qib_subscription)
    nii = _subscription_score(x.nii_subscription)
    retail = _subscription_score(x.retail_subscription)
    growth = _clip(x.revenue_growth_pct / 40)
    margin = _clip(x.pat_margin_pct / 20)
    leverage = _clip(1 - x.debt_to_equity / 2)
    relative_valuation = _clip(-x.pe_premium_vs_peers_pct / 50)
    sentiment = x.market_sentiment / 2

    score = (
        0.25 * qib + 0.10 * nii + 0.05 * retail + 0.15 * growth
        + 0.10 * margin + 0.10 * leverage + 0.15 * relative_valuation
        + 0.10 * sentiment
    )
    midpoint = _clip(score * 22, -20, 35)
    low, high = max(-30.0, midpoint - 8), min(45.0, midpoint + 8)
    return IPOEstimateResponse(
        company_name=x.company_name,
        model_version="heuristic-v0.1",
        score=round(score, 4),
        signal="Positive" if score > 0.20 else "Negative" if score < -0.20 else "Mixed / neutral",
        estimated_return_range_pct=[round(low, 1), round(high, 1)],
        illustrative_price_range=[
            round(x.issue_price * (1 + low / 100), 2),
            round(x.issue_price * (1 + high / 100), 2),
        ],
        limitations=[
            "This is a hand-weighted heuristic, not a trained or validated ML model.",
            "It is not actual GMP and does not observe grey-market transactions or quotes.",
            "The scenario range is illustrative and has no calibrated statistical coverage.",
            "Input quality, changing market conditions and omitted factors can materially alter outcomes.",
            "Do not use this output as the sole basis for an investment decision.",
        ],
    )
