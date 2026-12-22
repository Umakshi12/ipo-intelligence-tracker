# Model Validation Plan

A credible listing-outcome estimator needs a point-in-time historical dataset and repeatable chronological evaluation.

## Dataset requirements

One row per IPO with:
- issue price and issue dates;
- timestamped subscription snapshots, not only final subscription;
- reviewed RHP-derived financial metrics and reporting periods;
- valuation and peer metrics calculated as of the prediction cutoff;
- market/sector conditions available at prediction time;
- actual listing price and listing date as outcomes;
- source provenance, publication time and retrieval time for every feature and outcome.

## Implemented leakage controls

The current dataset endpoint uses issue-open date at 00:00 UTC as the cutoff. A feature must be allowlisted and both `published_at` and `retrieved_at` must be no later than that cutoff. Unverified observations and records without publication timestamps are excluded. GMP is not an eligible feature.

See [Point-in-Time Backtest](POINT_IN_TIME_BACKTEST.md) for exact behavior and API endpoints.

## Remaining leakage and data-quality work

- Make the cutoff configurable (issue open, issue close or another pre-registered prediction time).
- Persist immutable dataset versions and a model-run manifest.
- Add entity resolution, duplicate detection and issuer-group controls.
- Include withdrawn, postponed and delisted issues rather than conditioning only on successful listings.
- Preserve archived source snapshots and licence metadata.
- Validate units, financial periods, standalone/consolidated basis and corporate actions.

## Baselines and metrics

The current implementation evaluates a training-period median-return baseline on a later chronological holdout and reports MAE and directional accuracy. Future candidates:
1. zero-return baseline;
2. regularized regression;
3. tree-based models only after adequate coverage.

Report MAE, median absolute error, directional accuracy, interval coverage/calibration and performance by year, sector, issue size and market regime.

## Acceptance gates

- Sufficient representative sample and coverage agreed before training.
- No unresolved critical leakage or provenance issues.
- Performance beats simple baselines on repeated held-out chronological tests.
- Prediction intervals are calibrated on data not used for fitting.
- Results are reproducible from immutable data and code versions.
- Model card and limitations are published before deployment.
