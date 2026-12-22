# Architecture

## System context

The current prototype has a React browser client and a FastAPI JSON API. The browser submits manually entered research inputs; the API validates them and returns a deterministic, explicitly experimental scenario estimate.

```text
Researcher
   |
React + Vite dashboard
   | HTTPS / JSON
FastAPI API
   |
Pydantic validation
   |
Heuristic scoring module
   |
Scenario response (never labelled GMP)
```

## Current boundaries

- No automated NSE/BSE ingestion is implemented yet.
- No scraping of grey-market groups or restricted feeds.
- No user accounts, database, scheduled jobs or notifications yet.
- No trained model or historical backtest yet.

## Planned target architecture

1. Source adapters: exchange disclosures, issuer filings, registrar data and licensed vendors.
2. Normalization layer: canonical IPO, subscription, financial-period and listing-event schemas.
3. Provenance store: source URL/provider, retrieved-at timestamp, publication timestamp, units, licence and verification state.
4. Feature pipeline: point-in-time features to prevent look-ahead leakage.
5. Research engine: baselines, model registry, backtests and calibrated intervals.
6. API and UI: watchlists, source drill-down, estimate history and alerts.

## Design principles

- Provenance first: every value must be traceable to a source.
- No false precision: missing values remain missing; never silently invent data.
- Separate facts from estimates and third-party quotes.
- Point-in-time correctness for all historical training and testing.
- Secure, rate-limited integrations that respect provider terms.
