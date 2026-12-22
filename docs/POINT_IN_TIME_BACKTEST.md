# Point-in-Time Dataset, Snapshots and Backtesting

## Endpoints

- `GET /api/v1/dataset/point-in-time`: builds eligible feature rows with provenance.
- `GET /api/v1/backtest/point-in-time?train_fraction=0.7`: chronological holdout against a training-period median-return baseline.
- `POST /api/v1/datasets/snapshots`: stores an immutable JSON snapshot and SHA-256 content hash.
- `GET /api/v1/datasets/snapshots`: lists the latest 100 snapshot manifests.
- `GET /api/v1/datasets/snapshots/{id}`: retrieves the exact stored dataset payload.
- `POST /api/v1/backtest/rolling?min_train_size=3`: runs an expanding-window median baseline against a new snapshot.
- `GET /api/v1/backtest/runs`: lists stored backtest manifests and results.

## Prediction cutoff

The current cutoff is the IPO issue-open date at 00:00 UTC. A feature observation is eligible only if its metric is allowlisted, its verification status is `official`, `licensed` or `user_entered`, it has a parseable `published_at` no later than cutoff, and its server-recorded `retrieved_at` is also no later than cutoff. Unverified observations and records without publication timestamps are excluded.

Requiring both timestamps prevents a file uploaded today from being silently treated as information available before an IPO opened. Do not fabricate or backdate retrieval timestamps. The selected observation for each metric is deterministic: latest publication timestamp, then latest retrieval timestamp, then highest observation ID.

## Dataset versioning

A snapshot serializes the point-in-time dataset with canonical JSON ordering and stores a SHA-256 digest, schema version, row count and creation timestamp. Snapshots are append-only through the API: there is no update or delete route. Re-running an unchanged dataset yields the same content hash, while each snapshot retains its own ID and creation time. This is an application-level immutable record, not tamper-proof storage; production deployment should add database permissions, backups and external hash anchoring.

## Expanding-window evaluation

The rolling baseline starts with `min_train_size` historical IPOs (default 3). For each subsequent IPO in chronological order, it predicts the median listing return of all earlier rows, then records that IPO's actual return and absolute error. The test outputs per-IPO predictions, training size, MAE and directional accuracy. This is a walk-forward benchmark, not a trained feature model. It requires at least `min_train_size + 1` eligible records.

The earlier fixed chronological holdout endpoint remains available for comparison. Neither benchmark establishes predictive edge. Small samples, selection bias, changing IPO regimes and survivorship bias can make metrics misleading.

## Source acquisition workflow

Register candidate sources in the source registry, preserve terms and permitted-use notes, and keep them pending review. Only documented APIs, official downloads, manual review or licensed feeds should be considered. No scraper or live NSE/BSE adapter is enabled by this milestone. Obtain and document access and redistribution rights before automating.

## Known limitations

- Cutoff is issue-open date at 00:00 UTC, not a configurable intraday time.
- Dataset snapshots are stored in the application database; they are not cryptographically anchored externally.
- The rolling baseline uses historical outcomes only and does not train on the feature matrix.
- No feature imputation, model fitting, calibration or confidence intervals are implemented.
- The current observation API assigns retrieval time at entry. Retrospective imports without archived retrieval evidence remain excluded.
- GMP and grey-market proxies are excluded.

## Test

Run `pytest`. Tests cover late-observation exclusion, source registry pending-review behavior, deterministic snapshot hashes, snapshot retrieval and rolling-backtest parameter validation.