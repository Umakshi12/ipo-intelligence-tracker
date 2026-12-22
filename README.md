# IPO Intelligence Tracker

A research dashboard for Indian IPOs that separates **verified exchange/company data** from **model-estimated listing scenarios**.

> **This project does not calculate or publish actual Grey Market Premium (GMP).** GMP is an unofficial grey-market quote. NSE/BSE subscription data and company fundamentals cannot reveal the price of an unobserved grey-market transaction. The application never labels a model output as GMP.

## Product goals

- Bring IPO issue details, subscription data and issuer fundamentals into one research workflow.
- Show source, timestamp and verification status for every imported data point.
- Produce a transparent, experimental listing-outcome scenario only when sufficient inputs exist.
- Backtest estimates against actual listing outcomes before making predictive-performance claims.

## Current implementation

- FastAPI backend with health and IPO-estimate endpoints.
- Transparent baseline scoring model, explicitly marked **experimental / unvalidated**.
- React + Vite frontend scaffold.
- Pydantic input validation and API tests.
- GitHub Actions CI for backend tests and frontend build.
- Architecture, data policy, model limitations and milestone documentation.

## Repository structure

```
app/                    FastAPI application and model
frontend/               React + Vite dashboard
docs/                   Product, architecture, data and model documentation
tests/                  Backend tests
.github/workflows/      CI
```

## Run locally

### Requirements
- Python 3.11+
- Node.js 20+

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

- SQLite persistence is enabled by default.
- IPO records and source-labelled observations are available through the API.
- CSV import template: `data/templates/ipo_import_template.csv`.
- Import instructions and endpoint details: [Data Import Guide](docs/DATA_IMPORT.md).
- Historical endpoint currently provides descriptive issue-to-listing outcomes only; it is not predictive backtesting.

## Data sources and compliance

Use official NSE/BSE issue and subscription publications, issuer RHP/DRHP documents, registrar notices, and market-data providers whose licences permit the intended use. Record source URL, retrieval time, period, units and verification status. Do not bypass access controls, scrape private groups, or redistribute data contrary to provider terms or applicable rules.

See [Data Policy](docs/DATA_POLICY.md).

## Model status

The baseline is a hand-weighted heuristic, **not a trained or validated machine-learning model**. It is useful for demonstrating a reproducible research workflow, not for forecasting returns. No estimate should be relied on as the sole basis for an investment decision.

See [Model Specification](docs/MODEL.md) and [Validation Plan](docs/VALIDATION.md).

## Development status

See [Milestones](docs/MILESTONES.md). The initial commit is a working foundation, not a claim that automated exchange ingestion, a historical dataset, model backtesting or production deployment are complete.

## Disclaimer

Educational and research software only. Not investment advice, not a solicitation, and not a source of actual GMP. IPO investments involve risk, including loss of capital.
