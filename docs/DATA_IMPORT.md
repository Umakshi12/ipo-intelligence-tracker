# IPO Data Import Guide

## CSV import

The API accepts a CSV upload at `POST /api/v1/import/csv` as multipart form data:
- `file`: CSV file (maximum 2 MB)
- `source_name`: source label, e.g. "NSE issue data manually exported"
- `source_url`: optional URL or document reference

Required columns: `company_name`, `issue_price`.

Optional IPO fields: `symbol`, `issue_open_date`, `issue_close_date`, `listing_date`, `listing_price`.

Optional observations: `qib_subscription`, `nii_subscription`, `retail_subscription`, `revenue_growth_pct`, `pat_margin_pct`, `debt_to_equity`, `pe_premium_vs_peers_pct`.

A sample file is available at `data/templates/ipo_import_template.csv`. The sample row is fictional and must not be treated as market data.

All CSV-imported observations are marked `user_entered`. This status means the user supplied the data; it does not mean the application independently verified it.

## API examples

- `GET /api/v1/ipos`: list stored IPOs.
- `POST /api/v1/ipos`: create an IPO record.
- `GET /api/v1/ipos/{id}/observations`: view values and provenance.
- `POST /api/v1/ipos/{id}/observations`: add a sourced observation.
- `GET /api/v1/backtest/summary`: descriptive summary of stored issue/listing prices.

Use Swagger at `/docs` to try these endpoints.

## Source quality

For each imported file, retain the original downloaded document, retrieval date and relevant exchange/issuer page. Check provider terms before automated collection or redistribution. Do not enter estimated or unofficial grey-market values into official subscription fields.
