# Milestones and Delivery Tracker

Status legend: **Done** = implemented and covered by tests where applicable; **Partial** = limited foundation only; **Blocked / pending review** = cannot be enabled until source rights or compliance are established; **Not started** = future work.

| ID | Milestone | Status | Evidence / exit criteria |
|---|---|---|---|
| M0 | Product scope, data provenance and GMP boundary | Done | README, DATA_POLICY; GMP is excluded from collection and display |
| M1 | FastAPI API and input validation | Done | app/main.py, Pydantic schemas |
| M2 | Transparent heuristic baseline | Partial | app/scoring.py; experimental and not validated |
| M3 | React + Vite dashboard foundation | Done | frontend/src |
| M4 | Backend tests and CI configuration | Done | GitHub Actions run #146 succeeded on commit b273d98; backend tests, Alembic initialization and frontend production build passed after OCR and document-workspace changes. |
| M5 | IPO persistence, observations and CSV import | Partial | SQLAlchemy models; atomic validated CSV import, server-stamped observation provenance, read-only CSV preview, transactional import manifests with file SHA-256/source metadata/created record IDs; persistent source PDF archive and evidence links; Alembic baseline and explicit upgrade workflow added; column-drift repair and future reviewed revisions remain |
| M6 | RHP/DRHP PDF extraction | Partial | embedded-text extraction plus opt-in Tesseract OCR for up to 20 scanned pages/request; page/line/extraction-method provenance on unverified financial candidates; original PDF archive with SHA-256, metadata, download, observation-page evidence links and append-only review events; table reconstruction, annotated-corpus validation and authenticated reviewer identity/authorization remain; a local review UI is available but labels are self-asserted |
| M7 | Source governance and exchange adapters | Partial / blocked for automation | Source registry and pending-review workflow implemented; automated NSE/BSE adapters remain blocked pending documented access and rights |
| M8 | Historical dataset and point-in-time backtesting | Partial | point-in-time dataset, schema-aligned feature allowlist, timezone-aware publication/retrieval cutoff with retrieval-after-publication validation, read-only quality report for duplicate IPO identities and missing fields, immutable-in-app snapshots with SHA-256 integrity checks, fixed holdout and expanding-window median baseline; trained feature model, external hash anchoring and representative source dataset remain |
| M9 | Watchlists, saved research and alerts | Not started | authenticated workflows, notification preferences and tests |
| M10 | Production deployment, security and monitoring | Not started | future migration revisions, auth, rate limits, observability, backups and runbook |

## Remaining work at a glance

Four of eleven milestone groups are complete (M0, M1, M3 and M4); five are partial (M2, M5, M6, M7 and M8); two have not started (M9 and M10). The remaining work is substantial: production-grade source governance and data ingestion, migrations/authentication, table-aware financial extraction, representative historical data, validated modelling, reviewer and watchlist workflows, deployment and operations.

## Current delivery note

Source PDFs are retained in the application database with a 15 MB upload cap. The dashboard includes a local source-document workspace for extraction, archive browsing and append-only review events. Review events store a caller-supplied reviewer label and therefore are not authenticated approvals. Evidence links and review notes do not automatically promote observations to verified status. The API no longer creates tables implicitly at startup. Alembic baseline migrations now initialize fresh and legacy databases; column-level schema drift still needs explicit review and repair migrations.

The PDF extractor is a review assistant, not an autonomous financial-statement parser. OCR is opt-in and requires the Tesseract system executable; it is capped at 20 scanned pages per request. Candidates include page/line/method provenance but may contain OCR errors and are never written into observations. Source registration does not approve automated access or redistribution. The point-in-time dataset excludes data without trustworthy timezone-aware publication and retrieval timestamps. Snapshot hashes provide reproducibility checks but are not externally tamper-proof. Rolling evaluation is a median baseline only, not a trained model. No live exchange feed is connected. The application does not source, estimate, publish or distribute GMP.
