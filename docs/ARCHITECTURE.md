# Architecture

## Current system

The prototype contains a React + Vite browser client and FastAPI API. IPO metadata and observations use SQLAlchemy with SQLite by default. CSV import stores user-entered values with provenance. The PDF extraction endpoint processes uploaded offer documents in memory and returns page-level text and review-required candidates.

```text
Researcher
  |-- React dashboard --> FastAPI API --> experimental scenario (not GMP)
  |                         |--> SQLAlchemy / SQLite IPO records
  |                         |--> CSV import (user-entered provenance)
  |                         |--> PDF text extraction (unverified candidates)
  |                         '--> descriptive listing outcome summary
```

## Current boundaries

- No automated NSE/BSE feed is connected.
- No GMP collection, estimation or display.
- PDF extraction is text-layer only; no OCR, table-aware parsing or human review UI.
- No point-in-time historical dataset or predictive model backtest.
- No user accounts, scheduled jobs or notifications.

## Planned target architecture

1. Source adapters for documented official exchange publications, issuer filings, registrar data and licensed vendors.
2. Normalization layer with canonical IPO, subscription, financial-period and listing-event schemas.
3. Provenance store with source URL/provider, retrieval and publication timestamps, units, licence and verification state.
4. Human review queue for extracted financial values and document versioning.
5. Feature pipeline with point-in-time snapshots to prevent look-ahead leakage.
6. Research engine with baselines, model registry, chronological backtests and calibrated intervals.
7. API and UI for watchlists, source drill-down, estimate history and alerts.

## Design principles

- Provenance first: every value must be traceable to a source.
- No false precision: missing values remain missing.
- Separate facts from estimates.
- Point-in-time correctness for all historical training and testing.
- Secure, rate-limited integrations that respect provider terms.
