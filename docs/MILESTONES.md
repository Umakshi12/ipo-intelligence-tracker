# Milestones and Delivery Tracker

Status legend: **Done** = implemented and covered by tests where applicable; **Partial** = limited foundation only; **Blocked / pending review** = cannot be enabled until source rights or compliance are established; **Not started** = future work.

| ID | Milestone | Status | Evidence / exit criteria |
|---|---|---|---|
| M0 | Product scope, data provenance and GMP boundary | Done | README, DATA_POLICY; GMP is excluded from collection and display |
| M1 | FastAPI API and input validation | Done | app/main.py, Pydantic schemas |
| M2 | Transparent heuristic baseline | Partial | app/scoring.py; experimental and not validated |
| M3 | React + Vite dashboard foundation | Done | frontend/src |
| M4 | Backend tests and CI configuration | Partial | tests/ and workflow exist; latest remote run must be checked before claiming green |
| M5 | IPO persistence, observations and CSV import | Partial | SQLAlchemy models; CSV importer validates all rows before a single atomic transaction, supports timezone-aware published_at, and always server-stamps retrieved_at; migrations remain |
| M6 | RHP/DRHP PDF extraction | Partial | page text, SHA-256, basic candidate lines and human-review flags; no OCR, table extraction or review UI |
| M7 | Official NSE/BSE source adapters | Blocked / pending review | Official source links identified; permitted automated access, terms and redistribution rights must be confirmed before adapter implementation |
| M8 | Historical dataset and point-in-time backtesting | Partial | dataset API enforces publication and retrieval cutoffs, feature allowlist, provenance and chronological median-baseline holdout; immutable dataset versions, rolling tests and trained model remain |
| M9 | Watchlists, saved research and alerts | Not started | authenticated workflows, notification preferences and tests |
| M10 | Production deployment, security and monitoring | Not started | migrations, auth, rate limits, observability, backups and runbook |

## Current delivery note

The PDF extractor is a review assistant, not an autonomous financial-statement parser. It never writes detected numbers into observations. The point-in-time dataset is intentionally conservative: data loaded retrospectively without trustworthy historical retrieval timestamps is excluded. The chronological benchmark is a baseline only, not a trained model. No live exchange feed is connected. The application does not source, estimate, publish or distribute GMP.
