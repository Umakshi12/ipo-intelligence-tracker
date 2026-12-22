# Point-in-Time Dataset and Backtesting

## Endpoints

- `GET /api/v1/dataset/point-in-time`: emits eligible IPO feature rows and provenance.
- `GET /api/v1/backtest/point-in-time?train_fraction=0.7`: chronological holdout evaluation of a train-period median-return baseline.

## Prediction cutoff

The current cutoff is the IPO issue-open date at 00:00 UTC. A feature observation is eligible only if:

1. its metric is on the explicit allowlist in `app/point_in_time.py`;
2. its verification status is `official`, `licensed` or `user_entered` (unverified observations are excluded);
3. it has a parseable `published_at` timestamp no later than the cutoff; and
4. its `retrieved_at` timestamp is also no later than the cutoff.

Requiring both timestamps prevents a file uploaded today from being silently treated as information available before an IPO opened. For historical reconstruction, retain source archives and their actual publication/retrieval timestamps. Do not fabricate or backdate them. User-entered historical data is still user-entered and requires independent review.

## Outcomes and split

The label is listing return from issue price to listing price. Records are sorted by issue-open date; the earliest portion is the training period and the later portion is the holdout. The baseline predicts the median listing return in the training period. Metrics include holdout mean absolute error and directional accuracy.

This is a simple benchmark, not a trained ML model. It is intentionally conservative and may return `insufficient_data` until at least five complete, timestamped IPO records exist. A useful research model needs a much larger representative sample, point-in-time subscription snapshots, reviewed financial metrics, issuer/sector context, delisted/withdrawn cases and multiple rolling chronological tests.

## Known limitations

- Current cutoff is issue-open date, not a configurable issue-close or intraday timestamp.
- This implementation does not yet persist immutable dataset versions or model-run manifests.
- No feature imputation, model fitting, calibration or confidence intervals are implemented.
- The current source-observation API defaults retrieval time to now. Historical records without trustworthy archived retrieval timestamps are correctly excluded.
- GMP and grey-market proxies are excluded.
- The backtest is sensitive to small samples and changing IPO market regimes. Do not interpret it as evidence of investable predictive edge.

## Test

Run `pytest`. The leakage test demonstrates that an observation published after the issue-open cutoff is excluded even if it exists in the database.
