# Milestones and Delivery Tracker

Status legend: **Done** = implemented in repository; **Partial** = scaffold or limited implementation; **Not started** = future work.

| ID | Milestone | Status | Evidence / exit criteria |
|---|---|---|---|
| M0 | Product scope, GMP boundary and compliance principles | Done | README, DATA_POLICY |
| M1 | Backend API and validation | Done | FastAPI routes, Pydantic schemas |
| M2 | Transparent heuristic baseline | Done | app/scoring.py, MODEL.md |
| M3 | Frontend dashboard foundation | Done | React + Vite application |
| M4 | Automated tests and CI | Done | tests/, .github/workflows/ci.yml |
| M5 | Official-source adapters | Not started | Source terms reviewed; provenance tests |
| M6 | IPO database and historical outcomes | Not started | Versioned, sourced dataset |
| M7 | Point-in-time backtesting and calibration | Not started | Chronological holdout metrics |
| M8 | Watchlists, saved research and alerts | Not started | Authenticated workflows and tests |
| M9 | Production deployment and monitoring | Not started | Security review, observability, runbook |

## Current delivery note

This initial delivery is a foundation. CI has been configured but its first GitHub Actions run must complete before the repository can claim a passing remote build. Automated data ingestion and validated predictions are explicitly not complete.
