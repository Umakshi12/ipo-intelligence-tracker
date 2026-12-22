# IPO Intelligence Tracker

A research dashboard for Indian IPOs that separates **sourced exchange/company data** from **experimental listing-outcome scenarios**.

> **This project does not calculate, collect or publish actual Grey Market Premium (GMP).** GMP is an unofficial and unverified grey-market quote. Exchange subscription data and company fundamentals cannot reveal it. SEBI issued a GMP advisory on November 23, 2026 and a further advisory dated December 16, 2026. The product deliberately excludes GMP collection and display.

## Current implementation

- FastAPI backend with IPO records, source-labelled observations, CSV import and descriptive listing-outcome summary.
- SQLite persistence by default, configurable with `DATABASE_URL`.
- React + Vite manual-input scenario dashboard.
- Experimental hand-weighted heuristic, explicitly not a trained or validated ML model.
- RHP/DRHP PDF text extraction endpoint with page-level text, SHA-256 provenance and review-required financial candidates.
- Backend tests and GitHub Actions CI configuration.

## Repository structure

```
app/                    FastAPI API, persistence, extraction and scoring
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
- CSV/API instructions: [Data Import Guide](docs/DATA_IMPORT.md).
- PDF offer-document extraction: [RHP / DRHP Extraction Guide](docs/RHP_EXTRACTION.md).
- Official source review and adapter rules: [Source Adapter Plan](docs/SOURCE_ADAPTERS.md).
- Current historical summary is descriptive only. It is not a predictive backtest.

## RHP / DRHP extraction

Upload a PDF to `POST /api/v1/documents/extract` using multipart field `file` and optional `source_url`. The endpoint extracts embedded text page by page and highlights possible financial lines. Candidates remain **unverified** and **must be reviewed** for metric, reporting period, standalone/consolidated basis and units. Scanned PDFs need OCR/manual review; OCR is not yet implemented. Original PDF bytes are not retained.

## Data sources and compliance

Preferred sources are official NSE/BSE publications, issuer offer documents, registrar publications and licensed data providers whose terms permit the intended use. No undocumented endpoint scraping, access-control evasion, private-group scraping or unlicensed redistribution is implemented.

See [Data Policy](docs/DATA_POLICY.md).

## Model status

The baseline is a hand-weighted heuristic, **not a trained or validated machine-learning model**. It is not suitable as a standalone basis for investment decisions. A credible model requires a versioned historical dataset, point-in-time features and chronological holdout validation.

See [Model Specification](docs/MODEL.md) and [Validation Plan](docs/VALIDATION.md).

## Development status

See [Milestones](docs/MILESTONES.md). Official exchange ingestion, OCR/table-aware extraction, point-in-time historical backtesting, watchlists/alerts and production deployment remain incomplete.

## Disclaimer

Educational and research software only. Not investment advice, not a solicitation, and not a source of actual GMP. IPO investments involve risk, including loss of capital.
