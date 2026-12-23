# IPO Intelligence Tracker

A research dashboard for Indian IPOs that separates **sourced exchange/company data** from **experimental listing-outcome scenarios**.

> **This project does not calculate, collect or publish actual Grey Market Premium (GMP).** GMP is an unofficial and unverified grey-market quote. Exchange subscription data and company fundamentals cannot reveal it. The product deliberately excludes GMP collection and display.

## Current implementation

- FastAPI backend with IPO records, source-labelled observations, CSV import and descriptive listing-outcome summary.
- SQLite persistence by default, configurable with `DATABASE_URL`.
- React + Vite manual-input scenario dashboard.
- Experimental hand-weighted heuristic, explicitly not a trained or validated ML model.
- RHP/DRHP PDF text extraction plus opt-in, bounded Tesseract OCR for scanned pages, with page/line-level candidate provenance. Persistent source-document archive stores original PDF bytes, SHA-256, source metadata and retrieval timestamp; evidence can be linked to observations with page references and append-only review notes.
- Read-only historical dataset quality report at `GET /api/v1/dataset/quality`, including duplicate issuer groups, missing-field rates and observation provenance completeness.
- Point-in-time dataset endpoint with an explicit feature allowlist, timezone-aware publication/retrieval cutoff checks, retrieval-after-publication chronology validation and per-feature provenance.
- Chronological holdout and expanding-window walk-forward benchmarks using a training-period median-return baseline; not an ML model.
- Source governance registry that records terms, access method and pending-review status without enabling scraping.
- Immutable-in-app dataset snapshots with canonical JSON and SHA-256 content hashes, plus stored backtest manifests.
- Backend tests and GitHub Actions CI configuration.

## Repository structure

```
app/                    FastAPI API, persistence, extraction, scoring and backtesting
frontend/               React + Vite dashboard
docs/                   Product, architecture, data and model documentation
tests/                  Backend tests
data/templates/         CSV import template
.github/workflows/      CI
```

## Run locally

Requirements: Python 3.11+ and Node.js 20+.

### Backend
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```
API: http://127.0.0.1:8000  
Swagger: http://127.0.0.1:8000/docs

### Frontend
In a second terminal:
```bash
cd frontend
npm install
npm run dev
```
Open the Vite URL shown in the terminal (normally http://localhost:5173).

## Data management

- IPO records and observations are stored in SQLite by default.
- CSV import template: `data/templates/ipo_import_template.csv`.
- Read-only CSV dry-run preview at `POST /api/v1/import/csv/preview`, with SHA-256, row/observation counts and duplicate candidates before commit.
- Transactional CSV import audit manifests with file hash, source details, server import time and created IPO/observation IDs (`GET /api/v1/import/batches`).
- CSV import validates the whole file before one atomic transaction, supports timezone-aware `published_at`, and always server-stamps `retrieved_at`. Preview first with `POST /api/v1/import/csv/preview`; see [Data Import Guide](docs/DATA_IMPORT.md).
- PDF offer-document extraction: [RHP / DRHP Extraction Guide](docs/RHP_EXTRACTION.md).
- Official source review and adapter rules: [Source Adapter Plan](docs/SOURCE_ADAPTERS.md).

## RHP / DRHP extraction and archive

Archive a user-supplied PDF using `POST /api/v1/source-documents` with multipart fields `file`, `source_name` and optional `source_url`. Original bytes are retained in the database (15 MB maximum), with SHA-256 and upload metadata. Retrieve metadata and evidence links with `GET /api/v1/source-documents/{id}`, or download the original from `/api/v1/source-documents/{id}/content`. Link evidence to an observation using `POST /api/v1/source-documents/{document_id}/observations/{observation_id}` and append a review event using `POST /api/v1/source-documents/{document_id}/reviews`. Reviewer labels are currently self-asserted, not authenticated. A hash proves byte integrity only, not publisher authenticity.

The dashboard now includes a source-document workspace to extract candidates, archive PDFs, browse archived files and append evidence-review events. The separate `POST /api/v1/documents/extract` endpoint extracts embedded PDF text page by page and can optionally OCR scanned pages by setting multipart `enable_ocr=true`. OCR is off by default, limited to 20 pages per request and requires the Tesseract system executable in addition to the Python dependencies. Financial candidates include page, line and extraction-method provenance but remain **unverified**. This is not table reconstruction: a reviewer must confirm metric, period, statement basis, units and signs. Review labels in the current UI are self-asserted; authentication and authorization are not implemented. See the [RHP / DRHP Extraction Guide](docs/RHP_EXTRACTION.md) for setup and limits.

## Point-in-time dataset and backtest

- `GET /api/v1/dataset/quality` reports duplicate IPO identity groups, missing IPO fields and observation provenance gaps without modifying data.
- `GET /api/v1/dataset/point-in-time` builds eligible historical feature rows with provenance.
- `GET /api/v1/backtest/point-in-time?train_fraction=0.7` evaluates a chronological holdout against a training-period median-return baseline.
- `POST /api/v1/datasets/snapshots` creates a versioned dataset snapshot; list and retrieve snapshots with `GET /api/v1/datasets/snapshots` and `GET /api/v1/datasets/snapshots/{id}`.
- `POST /api/v1/backtest/rolling?min_train_size=3` runs an expanding-window walk-forward baseline; `GET /api/v1/backtest/runs` lists stored run manifests.
- `POST /api/v1/sources` registers a candidate data source; all new entries remain `pending_review`. `GET /api/v1/sources` lists the registry.
- Features are admitted only when both timezone-aware publication and retrieval timestamps are on/before the IPO issue-open cutoff. Late, ambiguous or un-timestamped observations are excluded.
- Feature names are aligned with the CSV/API import schema. The baseline is not a trained model and may return `insufficient_data`.

See [Point-in-Time Backtest Guide](docs/POINT_IN_TIME_BACKTEST.md).

## Data sources and compliance

Preferred sources are official NSE/BSE publications, issuer offer documents, registrar publications and licensed data providers whose terms permit the intended use. No undocumented endpoint scraping, access-control evasion, private-group scraping or unlicensed redistribution is implemented.

See [Data Policy](docs/DATA_POLICY.md).

## Model status

The baseline is a hand-weighted heuristic, **not a trained or validated machine-learning model**. It is not suitable as a standalone basis for investment decisions. A credible model requires a larger versioned historical dataset, point-in-time features and repeated chronological holdout validation.

See [Model Specification](docs/MODEL.md) and [Validation Plan](docs/VALIDATION.md).

## Database migrations

The API no longer creates tables implicitly at startup. Run `alembic upgrade head` after configuring `DATABASE_URL` and before starting the API. The initial baseline safely creates missing tables for both new databases and legacy databases previously initialized with SQLAlchemy `create_all()`. It does not automatically repair column-level schema drift. Back up existing databases before migrating. See [Database Migration Guide](docs/DATABASE_MIGRATIONS.md).

## Development status

See [Milestones](docs/MILESTONES.md). Automated exchange ingestion remains blocked pending source-rights review. Table-aware financial extraction, authenticated reviewer permissions, future reviewed schema revisions and production migration operations, trained feature models, external hash anchoring, watchlists/alerts and production deployment remain incomplete.

## Disclaimer

Educational and research software only. Not investment advice, not a solicitation, and not a source of actual GMP. IPO investments involve risk, including loss of capital.
