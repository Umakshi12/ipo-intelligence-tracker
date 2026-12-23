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

## Persistent source-document archive\n\nUpload an original PDF to `POST /api/v1/source-documents` with multipart fields `file`, `source_name`, and optional `source_url`. The endpoint stores the original bytes in the database (maximum 15 MB), computes SHA-256 over the exact uploaded bytes and records filename, size, source label, URL and server upload time. Use `GET /api/v1/source-documents` to list metadata, `GET /api/v1/source-documents/{id}` for detail/review/evidence links, and `GET /api/v1/source-documents/{id}/content` to retrieve the original bytes. The hash is an integrity fingerprint, not proof of publisher identity or authenticity.\n\nLink a document to an existing observation with `POST /api/v1/source-documents/{document_id}/observations/{observation_id}`. Include a page reference and optional reviewer note. Review events are appended through `POST /api/v1/source-documents/{document_id}/reviews`; allowed outcomes are `accepted_as_evidence`, `rejected_as_evidence`, and `needs_follow_up`. These events do not change the observation verification status. Reviewer labels are self-asserted because login, role checks and authorization are not yet implemented. Do not treat these review records as secure approvals.\n\nOriginal PDFs are stored as database binary data, not an external object store. Backups, retention/deletion policy, malware scanning, encryption-at-rest configuration and formal migrations remain deployment responsibilities. Upload only documents you are permitted to retain.\n\n## Known limitations

- Scanned PDFs and image-only pages return little or no text; OCR is not included.
- Tables may have broken reading order or merged columns.
- Multiple financial periods on one line may create multiple numeric candidates.
- A candidate is a review aid, not an extracted/verified financial fact.
- The extraction endpoint itself processes bytes in memory; use the separate source-document archive endpoint when retention is intended.

## Next production gates

Add OCR with explicit opt-in, table-aware extraction, document-version tracking, human review UI, structured audit logs, malware scanning, storage retention controls and tests against a manually annotated RHP corpus before production use.
