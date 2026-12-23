import { useState } from "react";

const API = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

type Candidate = {
  metric: string;
  raw_line: string;
  numeric_candidates: string[];
  page: number;
  line_number: number;
  extraction_method: string;
  review_status: string;
};
type Extraction = {
  page_count: number;
  pages_with_text: number;
  ocr_requested: boolean;
  ocr_pages_processed: number;
  ocr_skipped_pages: number[];
  extraction_method: string;
  verification_status: string;
  financial_candidates: Candidate[];
};
type SourceDocument = {
  id: number;
  file_name: string;
  content_sha256: string;
  file_bytes: number;
  source_name: string;
  source_url?: string | null;
  uploaded_at: string;
  verification_status: string;
};

export default function DocumentWorkspace() {
  const [file, setFile] = useState<File | null>(null);
  const [sourceName, setSourceName] = useState("User supplied issuer filing");
  const [sourceUrl, setSourceUrl] = useState("");
  const [enableOcr, setEnableOcr] = useState(false);
  const [extraction, setExtraction] = useState<Extraction | null>(null);
  const [documents, setDocuments] = useState<SourceDocument[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [reviewer, setReviewer] = useState("Local reviewer");
  const [outcome, setOutcome] = useState("needs_follow_up");
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function request(path: string, init?: RequestInit) {
    const response = await fetch(`${API}${path}`, init);
    const body = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(body.detail ?? `API returned HTTP ${response.status}`);
    return body;
  }

  async function refreshDocuments() {
    const rows = await request("/api/v1/source-documents") as SourceDocument[];
    setDocuments(rows);
    if (selectedId && !rows.some(row => row.id === selectedId)) setSelectedId(null);
  }

  async function extract() {
    if (!file) { setError("Choose a PDF first."); return; }
    setBusy(true); setError(""); setMessage(""); setExtraction(null);
    try {
      const data = new FormData();
      data.append("file", file);
      if (sourceUrl.trim()) data.append("source_url", sourceUrl.trim());
      data.append("enable_ocr", String(enableOcr));
      const result = await request("/api/v1/documents/extract", { method: "POST", body: data }) as Extraction;
      setExtraction(result);
      setMessage("Extraction finished. Candidate values are unverified and have not been saved as IPO observations.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not extract this PDF.");
    } finally { setBusy(false); }
  }

  async function archive() {
    if (!file) { setError("Choose a PDF first."); return; }
    setBusy(true); setError(""); setMessage("");
    try {
      const data = new FormData();
      data.append("file", file);
      data.append("source_name", sourceName);
      if (sourceUrl.trim()) data.append("source_url", sourceUrl.trim());
      const result = await request("/api/v1/source-documents", { method: "POST", body: data });
      setSelectedId(result.id);
      setMessage(`Archived document #${result.id}. SHA-256 fingerprint recorded.`);
      await refreshDocuments();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not archive this PDF.");
    } finally { setBusy(false); }
  }

  async function addReview() {
    if (!selectedId || notes.trim().length < 5) {
      setError("Select an archived document and enter at least five characters of review notes.");
      return;
    }
    setBusy(true); setError(""); setMessage("");
    try {
      await request(`/api/v1/source-documents/${selectedId}/reviews`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reviewer_label: reviewer, outcome, notes }),
      });
      setMessage("Review event added. This does not verify or promote any IPO observation.");
      setNotes("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save the review event.");
    } finally { setBusy(false); }
  }

  return <section className="document-workspace">
    <div className="document-heading">
      <div><div className="eyebrow">03 / SOURCE EVIDENCE</div><h2>Offer document workspace</h2>
        <p>Extract candidate figures, preserve the source PDF and record review notes with page references.</p></div>
      <button className="secondary-button" type="button" onClick={() => refreshDocuments().catch(e => setError(String(e)))}>Refresh archive</button>
    </div>
    <div className="review-warning"><strong>Review-only prototype.</strong> Reviewer labels are self-asserted, not authenticated. OCR and extracted numbers can be wrong. Nothing here automatically changes an observation's verification status.</div>
    <div className="document-grid">
      <div className="document-card">
        <div className="eyebrow">01 / UPLOAD</div>
        <label>Offer document PDF<input type="file" accept="application/pdf,.pdf" onChange={e => { setFile(e.target.files?.[0] ?? null); setExtraction(null); }} /></label>
        <label>Source label<input value={sourceName} onChange={e => setSourceName(e.target.value)} /></label>
        <label>Source URL (optional)<input value={sourceUrl} onChange={e => setSourceUrl(e.target.value)} placeholder="https://…" /></label>
        <label className="check-line"><input type="checkbox" checked={enableOcr} onChange={e => setEnableOcr(e.target.checked)} /> Enable OCR for scanned pages (up to 20 pages)</label>
        <div className="button-row">
          <button type="button" disabled={busy || !file} onClick={extract}>{busy ? "Working…" : "Extract candidates"}</button>
          <button type="button" className="secondary-button" disabled={busy || !file} onClick={archive}>Archive PDF</button>
        </div>
        <p className="micro">OCR is optional and requires Tesseract installed on the backend host. Extraction and archiving are separate actions.</p>
      </div>
      <div className="document-card">
        <div className="eyebrow">02 / EXTRACTION RESULT</div>
        {!extraction ? <div className="document-empty">Run extraction to inspect page-referenced candidate figures.</div> : <>
          <div className="document-stats">
            <span><b>{extraction.page_count}</b> pages</span>
            <span><b>{extraction.pages_with_text}</b> pages with text</span>
            <span><b>{extraction.ocr_pages_processed}</b> OCR pages</span>
          </div>
          <p className="micro">Method: {extraction.extraction_method} · Status: {extraction.verification_status}</p>
          {extraction.ocr_skipped_pages.length > 0 && <p className="error">OCR page limit reached. Skipped pages: {extraction.ocr_skipped_pages.join(", ")}</p>}
          {extraction.financial_candidates.length === 0 ? <div className="document-empty">No candidate lines found. Review the original PDF manually.</div> :
            <div className="candidate-list">{extraction.financial_candidates.map((item, index) =>
              <article className="candidate" key={index}>
                <div><strong>{item.metric.split("_").join(" ")}</strong><span>Page {item.page} · line {item.line_number}</span></div>
                <p>{item.raw_line}</p>
                <small>Numbers: {item.numeric_candidates.join(", ")} · {item.extraction_method} · {item.review_status}</small>
              </article>
            )}</div>}
        </>}
      </div>
    </div>
    <div className="document-card archive-card">
      <div className="document-heading compact">
        <div><div className="eyebrow">03 / ARCHIVE & REVIEW LOG</div><h3>Archived source documents</h3></div>
        <button className="secondary-button" type="button" onClick={() => refreshDocuments().catch(e => setError(String(e)))}>Load documents</button>
      </div>
      {documents.length === 0 ? <p className="document-empty">No documents loaded yet. Archive a PDF, then load the archive.</p> :
        <div className="archive-list">{documents.map(doc =>
          <button type="button" className={selectedId === doc.id ? "archive-item selected" : "archive-item"} key={doc.id} onClick={() => setSelectedId(doc.id)}>
            <strong>#{doc.id} · {doc.file_name}</strong>
            <span>{doc.source_name} · {Math.ceil(doc.file_bytes / 1024)} KB · {doc.verification_status}</span>
            <small>SHA-256: {doc.content_sha256.slice(0, 20)}…</small>
          </button>
        )}</div>}
      <div className="review-form">
        <h3>Append a document review event</h3>
        <p className="micro">Selected document: {selectedId ? `#${selectedId}` : "none"}</p>
        <div className="review-fields">
          <label>Reviewer label<input value={reviewer} onChange={e => setReviewer(e.target.value)} /></label>
          <label>Review outcome<select value={outcome} onChange={e => setOutcome(e.target.value)}>
            <option value="needs_follow_up">Needs follow-up</option>
            <option value="accepted_as_evidence">Accepted as evidence</option>
            <option value="rejected_as_evidence">Rejected as evidence</option>
          </select></label>
        </div>
        <label>Review notes<textarea value={notes} onChange={e => setNotes(e.target.value)} rows={3} placeholder="Record the document identity, version, page and evidence context…" /></label>
        <button type="button" disabled={busy || !selectedId} onClick={addReview}>Add review event</button>
      </div>
    </div>
    {message && <p className="success-message">{message}</p>}
    {error && <p className="error">{error}</p>}
  </section>;
}
