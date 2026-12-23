# RHP / DRHP Document Extraction

## Current capability

The API accepts a PDF offer document and extracts embedded text page by page. An optional OCR path is available for scanned/image-only pages.

Endpoint: `POST /api/v1/documents/extract` (multipart form fields: `file`, optional `source_url`, optional boolean `enable_ocr`; OCR is off by default).

Limits:
- PDF upload: 15 MB maximum.
- PDF length: 500 pages maximum.
- OCR: opt-in, maximum 20 pages per request, only attempted on pages without an embedded text layer.
- Extracted page text is capped at 20,000 characters per page.

### Enable OCR

Install the Python dependencies from `requirements.txt`, then install the Tesseract OCR system executable separately.

Ubuntu/Debian:
```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr
```

macOS (Homebrew):
```bash
brew install tesseract
```

Windows: install the Tesseract OCR application and ensure its executable is available on `PATH`.

In Swagger (`/docs`), set `enable_ocr=true` on `POST /api/v1/documents/extract`. The API returns HTTP 503 with setup guidance if OCR is requested but the Python dependencies or Tesseract executable are unavailable. OCR is never silently enabled.

## Candidate provenance and mandatory review

The response identifies the extraction method per page (`pypdf_text_layer`, `tesseract_ocr`, or `no_text_detected`). Each financial candidate includes:
- candidate metric label;
- raw source line and numeric strings (not normalized financial values);
- PDF page number and line number;
- extraction method;
- `needs_human_verification` review status.

The supported labels are revenue, profit after tax, EBITDA, total assets, borrowings and net worth. This is a conservative line-matching aid, not table reconstruction. It does not reliably identify row/column headers, reporting periods, standalone vs consolidated statements, units or signs. OCR can misread digits, commas, decimal points and minus signs.

Every response is marked `unverified`. The extractor does not write candidate values into IPO observations. A reviewer must confirm:
- the correct company and document version (RHP vs DRHP, addenda/corrigenda);
- the exact financial statement, metric and row/column;
- reporting period and whether standalone or consolidated;
- units (₹, ₹ lakh, ₹ crore, thousands/millions) and sign;
- page number and surrounding context.

Only after review should a value be entered as a separately sourced observation. Preserve the source URL, retrieval time and document SHA-256 hash.

## Persistent source-document archive

Upload an original PDF to `POST /api/v1/source-documents` with multipart fields `file`, `source_name`, and optional `source_url`. The endpoint stores the original bytes in the database (maximum 15 MB), computes SHA-256 over the exact uploaded bytes and records filename, size, source label, URL and server upload time. Use `GET /api/v1/source-documents` to list metadata, `GET /api/v1/source-documents/{id}` for detail/review/evidence links, and `GET /api/v1/source-documents/{id}/content` to retrieve the original bytes. The hash is an integrity fingerprint, not proof of publisher identity or authenticity.

Link a document to an existing observation with `POST /api/v1/source-documents/{document_id}/observations/{observation_id}`. Include a page reference and optional reviewer note. Review events are appended through `POST /api/v1/source-documents/{document_id}/reviews`; allowed outcomes are `accepted_as_evidence`, `rejected_as_evidence`, and `needs_follow_up`. These events do not change the observation verification status. Reviewer labels are self-asserted because login, role checks and authorization are not yet implemented. Do not treat these review records as secure approvals.

Original PDFs are stored as database binary data, not an external object store. Backups, retention/deletion policy, malware scanning, encryption-at-rest configuration and formal migrations remain deployment responsibilities. Upload only documents you are permitted to retain.

## Known limitations

- OCR is opt-in and requires a separately installed Tesseract executable.
- OCR is bounded to 20 scanned pages per request; remaining scanned pages are listed in `ocr_skipped_pages`.
- No table structure reconstruction, financial statement schema mapping or automated unit normalization is implemented.
- Candidate matching can produce false positives or miss unusual labels and layouts.
- Scanned pages and OCR output require manual verification against the original page.
- The extraction endpoint processes PDF bytes in memory; use the separate source-document archive endpoint when retention is intended.

## Next production gates

Implement table-aware extraction with cell-level provenance, authenticated reviewer permissions and a review UI; test against a manually annotated RHP/DRHP corpus; add document-version tracking, malware scanning, storage retention controls and operational limits before production use.
