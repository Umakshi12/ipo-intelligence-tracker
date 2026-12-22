# RHP / DRHP Document Extraction

## Current capability

The API accepts a PDF offer document and extracts its embedded text page by page. It also surfaces limited candidate lines for common financial labels (revenue, profit after tax, EBITDA, total assets, borrowings and net worth).

Endpoint: `POST /api/v1/documents/extract` (multipart form fields: `file`, optional `source_url`).

Limits: 15 MB, 500 pages, PDF text layer required for useful extraction. The prototype does not run OCR, interpret complex financial tables, or guarantee that a detected number belongs to the intended metric.

## Mandatory review

Every response is marked `unverified`; every candidate is marked `needs_human_verification`. The extractor does not write candidate values into IPO observations. A reviewer must confirm:
- the correct company and document version (RHP vs DRHP, addenda/corrigenda);
- the exact financial statement and metric;
- reporting period and whether standalone or consolidated;
- units (₹, ₹ lakh, ₹ crore, thousands/millions) and sign;
- page number and surrounding context.

Only after review should a value be entered as a separately sourced observation. Preserve the source URL, retrieval time and document SHA-256 hash. Do not silently convert ambiguous units.

## Known limitations

- Scanned PDFs and image-only pages return little or no text; OCR is not included.
- Tables may have broken reading order or merged columns.
- Multiple financial periods on one line may create multiple numeric candidates.
- A candidate is a review aid, not an extracted/verified financial fact.
- Uploaded PDF bytes are processed in memory; this endpoint does not retain the original PDF file.

## Next production gates

Add OCR with explicit opt-in, table-aware extraction, document-version tracking, human review UI, structured audit logs, malware scanning, storage retention controls and tests against a manually annotated RHP corpus before production use.
