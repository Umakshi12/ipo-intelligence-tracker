# Model Validation Plan

A credible listing-outcome estimator needs a point-in-time historical dataset.

## Dataset requirements

One row per IPO with:
- issue price and issue dates
- subscription snapshots with timestamps (not only final subscription)
- RHP-derived financial metrics and financial periods
- valuation and peer metrics calculated as of the issue date
- market/sector conditions available at prediction time
- actual listing price and listing date as the outcome
- source provenance for every feature and outcome

## Leakage prevention

- Freeze each feature at a defined prediction cutoff (for example, issue close).
- Never use listing-day or post-listing values as model inputs.
- Split train/validation/test chronologically, not randomly.
- Keep IPOs from the same issuer group together where leakage is possible.
- Record delisted, withdrawn and postponed issues; do not silently exclude difficult cases.

## Baselines and metrics

Compare against:
1. zero-return baseline;
2. historical median listing return;
3. simple regularized regression;
4. candidate tree-based models only after sufficient data exists.

Report MAE, median absolute error, directional accuracy, calibration/coverage of prediction intervals and performance by year, sector, issue size and market regime.

## Acceptance gates

- Minimum dataset size and coverage agreed before training.
- No unresolved critical leakage or provenance issues.
- Performance beats simple baselines on a held-out chronological test.
- Interval coverage is measured and calibrated.
- Results are reproducible from versioned data and code.
- Model card and limitations are published before deployment.
