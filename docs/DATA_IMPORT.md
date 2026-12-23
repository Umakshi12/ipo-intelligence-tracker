# IPO Data Import Guide

## CSV import

The API accepts a CSV upload at `POST /api/v1/import/csv` as multipart form data:
- `file`: CSV file (maximum 2 MB and 5,000 data rows)
- `source_name`: non-empty source label, e.g. issuer filing or exchange publication
- `source_url`: optional URL or document reference

Required columns: `company_name`, `issue_price`.

Optional IPO fields: `symbol`, `issue_open_date`, `issue_close_date`, `listing_date`, `listing_price`.

Optional observation fields: `qib_subscription`, `nii_subscription`, `retail_subscription`, `revenue_growth_pct`, `pat_margin_pct`, `debt_to_equity`, `pe_premium_vs_peers_pct`, `revenue`, `pat`, `ebitda`, `total_assets`, `borrowings`, `net_worth`.

Optional `published_at` is an ISO-8601 timestamp with timezone, for example `2024-01-02T10:00:00+05:30`. It is applied to observations in that CSV row. The server always assigns `retrieved_at` at import time. The importer never accepts a user-supplied retrieval timestamp, so uploading an old spreadsheet today does not falsely make it point-in-time eligible.

A sample file is available at `data/templates/ipo_import_template.csv`. The sample row is fictional and must not be treated as market data.

## Read-only import preview

Before committing an upload, call `POST /api/v1/import/csv/preview` with the same multipart fields (`file`, `source_name`, optional `source_url`) as the import endpoint. The preview validates the complete CSV and returns:

- SHA-256 of the exact UTF-8 CSV content and file byte count.
- IPO row count and count of non-empty observation cells.
- Duplicate identity candidates inside the file and possible matches against existing IPO records. Identity uses normalized symbol plus issue-open date when a symbol exists, otherwise normalized company name plus issue-open date.
- `dry_run: true` and `writes_performed: false` as explicit no-write indicators.

The preview does not reserve records, mutate the database, verify source accuracy or guarantee the later import will succeed if the database changes. Duplicate candidates are warnings only. Review them against primary evidence; the preview never merges or discards records. SHA-256 identifies the uploaded bytes but does not prove who published them or when.

## Validation and transaction behavior

- The full file is validated before any database writes.
- All rows are committed in one transaction. If a row fails validation or a database write fails, the transaction is rolled back.
- Unknown columns, invalid numbers, non-finite values, invalid ISO dates, and timezone-free publication timestamps are rejected.
- Imported observations are marked `user_entered`, not `official` or `licensed`.
- Import is capped at 5,000 rows and 2 MB.

## Import audit trail

Every successful CSV import now writes an `import_batches` manifest in the same database transaction as the IPO and observation records. The manifest stores the original filename, SHA-256 of the exact uploaded bytes, byte count, source label and URL, server import timestamp, row and observation counts, verification status, and the exact created IPO/observation IDs. If the import transaction fails, the manifest rolls back with it.

- `GET /api/v1/import/batches`: list the latest 100 import manifests.
- `GET /api/v1/import/batches/{batch_id}`: retrieve a manifest including the created record IDs.

The hash is an integrity fingerprint, not proof of publisher identity, publication date or authenticity. The manifest does not retain the original file bytes; preserve the original source file in controlled storage. The manifest table is created by the Alembic baseline migration. Run `alembic upgrade head` against the same `DATABASE_URL` used by the API before starting the service; see [Database Migration Guide](DATABASE_MIGRATIONS.md).

## Historical dataset quality report

Call `GET /api/v1/dataset/quality` to inspect the stored dataset without changing it. The report groups possible duplicate IPO identities (normalized symbol where available, otherwise normalized company name plus issue-open date), counts missing IPO fields, summarizes observation verification statuses and reports missing source/publication metadata. Duplicate groups are review candidates, not automatic merge instructions. Resolve them against issuer/exchange evidence before changing records. The report does not infer missing values and does not treat user-entered values as official.

## Point-in-time implications

The point-in-time dataset requires both `published_at` and server-recorded `retrieved_at` to be no later than the issue-open cutoff. A retrospective upload therefore will normally be excluded, even if the publication timestamp is old. To reconstruct historical availability, use genuinely archived source snapshots and a separately reviewed process that can substantiate when the archive was retrieved. Do not fabricate or backdate retrieval timestamps.

## API examples

- `POST /api/v1/import/csv/preview`: validate and inspect a CSV without database writes.
- `GET /api/v1/ipos`: list stored IPOs.
- `POST /api/v1/ipos`: create an IPO record.
- `GET /api/v1/ipos/{id}/observations`: view values and provenance.
- `POST /api/v1/ipos/{id}/observations`: add a sourced observation.
- `GET /api/v1/backtest/summary`: descriptive summary of stored issue/listing prices.
- `GET /api/v1/dataset/point-in-time`: inspect eligible historical feature rows.
- `GET /api/v1/backtest/point-in-time`: run chronological baseline evaluation.

Use Swagger at `/docs` to try these endpoints.

## Source quality

For each imported file, retain the original downloaded document, retrieval date and relevant exchange/issuer page. Check provider terms before automated collection or redistribution. Do not enter estimated or unofficial grey-market values into official subscription or financial fields.
