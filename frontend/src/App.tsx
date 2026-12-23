import { useState } from "react";
import DocumentWorkspace from "./DocumentWorkspace";

const API = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

type Result = {
  company_name: string; score: number; signal: string;
  estimated_return_range_pct: number[]; illustrative_price_range: number[];
  actual_gmp: null; limitations: string[];
};

export default function App() {
  const [form, setForm] = useState({
    company_name: "Sample IPO", issue_price: 100, qib_subscription: 1,
    nii_subscription: 1, retail_subscription: 1, revenue_growth_pct: 0,
    pat_margin_pct: 0, debt_to_equity: 0, pe_premium_vs_peers_pct: 0,
    market_sentiment: 0,
  });
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  function change<K extends keyof typeof form>(key: K, value: string) {
    setForm(current => ({
      ...current,
      [key]: (key === "company_name" ? value : Number(value)),
    } as typeof form));
  }
  async function estimate(e: React.FormEvent) {
    e.preventDefault(); setBusy(true); setError(""); setResult(null);
    try {
      const response = await fetch(`${API}/api/v1/estimate`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });
      if (!response.ok) throw new Error(`API returned HTTP ${response.status}`);
      setResult(await response.json());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reach the API. Start FastAPI and try again.");
    } finally { setBusy(false); }
  }

  const fields: {key: keyof typeof form; label: string; step?: string; hint?: string}[] = [
    {key:"issue_price",label:"Issue price (₹)",step:"0.01"},
    {key:"qib_subscription",label:"QIB subscription (×)",step:"0.1"},
    {key:"nii_subscription",label:"NII subscription (×)",step:"0.1"},
    {key:"retail_subscription",label:"Retail subscription (×)",step:"0.1"},
    {key:"revenue_growth_pct",label:"Revenue growth (%)",step:"0.1"},
    {key:"pat_margin_pct",label:"PAT margin (%)",step:"0.1"},
    {key:"debt_to_equity",label:"Debt / equity",step:"0.01"},
    {key:"pe_premium_vs_peers_pct",label:"P/E premium vs peers (%)",step:"0.1"},
  ];

  return <main className="shell">
    <header className="topbar"><div className="brand-mark">IPO<span>IQ</span></div><div className="top-note">INDIAN PRIMARY MARKET RESEARCH</div></header>
    <section className="hero">
      <div className="eyebrow">RESEARCH WORKSPACE / V0.1</div>
      <h1>Understand the IPO.<br/><em>Not just the hype.</em></h1>
      <p>Bring subscription, fundamentals and valuation into one transparent research workflow.</p>
      <div className="notice"><strong>Important:</strong> This tool does not show or calculate actual GMP. It produces an experimental model scenario from the inputs you provide.</div>
    </section>
    <section className="workspace">
      <form className="panel form-panel" onSubmit={estimate}>
        <div className="section-head"><div><div className="eyebrow">01 / INPUTS</div><h2>IPO snapshot</h2></div><span className="tag">MANUAL INPUT</span></div>
        <label className="wide">Company / IPO name<input value={form.company_name} onChange={e=>change("company_name",e.target.value)} required /></label>
        <div className="field-grid">{fields.map(f=><label key={f.key}>{f.label}<input type="number" step={f.step} value={form[f.key]} onChange={e=>change(f.key,e.target.value)} required /></label>)}</div>
        <label>Market sentiment<select value={form.market_sentiment} onChange={e=>change("market_sentiment",e.target.value)}><option value={-2}>Very weak</option><option value={-1}>Weak</option><option value={0}>Neutral</option><option value={1}>Strong</option><option value={2}>Very strong</option></select></label>
        <button disabled={busy}>{busy ? "Calculating…" : "Generate research scenario"} <span>↗</span></button>
        {error && <p className="error">{error}</p>}
        <p className="micro">Use exchange-published subscription figures and values extracted from the issuer's offer document. Keep source notes separately.</p>
      </form>
      <aside className="panel result-panel">
        <div className="eyebrow">02 / OUTPUT</div><h2>Scenario analysis</h2>
        {!result ? <div className="empty"><div className="empty-icon">↗</div><h3>Your analysis will appear here</h3><p>Enter the IPO inputs and generate a scenario. No data is fetched or invented automatically in this prototype.</p></div> :
          <><div className="signal"><span>MODEL SIGNAL</span><strong>{result.signal}</strong><small>Score {result.score}</small></div>
          <div className="range"><span>Illustrative listing price range</span><strong>₹{result.illustrative_price_range[0].toLocaleString("en-IN")} – ₹{result.illustrative_price_range[1].toLocaleString("en-IN")}</strong><small>{result.estimated_return_range_pct[0]}% to {result.estimated_return_range_pct[1]}% scenario return</small></div>
          <div className="gmp-note"><b>Actual GMP</b><strong>Not provided</strong><p>Actual GMP cannot be inferred from these inputs.</p></div>
          <ul className="limitations">{result.limitations.map(x=><li key={x}>{x}</li>)}</ul></>}
      </aside>
    </section>
    <DocumentWorkspace />
    <footer>IPO INTELLIGENCE TRACKER <span>EDUCATIONAL RESEARCH TOOL · NOT INVESTMENT ADVICE</span></footer>
  </main>;
}