"use client";
import { useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const RES = {
  Pass: { c: "#2e7d32", bg: "#e8f5e9", t: "Pass" },
  Partial: { c: "#b26a00", bg: "#fff4e0", t: "Partial" },
  Fail: { c: "#c62828", bg: "#fdecea", t: "Fail" },
  "N/A": { c: "#5a6472", bg: "#eef2f7", t: "N/A" },
};

function daysToEnforcement() {
  const d = Math.ceil((new Date("2027-05-13") - new Date()) / 86400000);
  return d > 0 ? d : 0;
}

export default function Home() {
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [email, setEmail] = useState("");
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState("");
  const [consent, setConsent] = useState(false);

  async function emailReport(e) {
    e?.preventDefault();
    if (!email.trim() || !consent) return;
    setSending(true); setSent("");
    try {
      const r = await fetch(`${API}/api/scan/email`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url, email, consent: true }),
      });
      const data = await r.json();
      if (!r.ok) { setSent(data.detail || "Couldn't send — try again."); return; }
      const d = data.delivery || {};
      if (d.emailed) setSent("Sent — check your inbox for the full PDF report.");
      else if (d.error) setSent("Report generated, but the email couldn't be sent: " + d.error);
      else setSent("Report generated and saved on the server. (Email delivery isn't configured yet.)");
    } catch {
      setSent("Couldn't reach the server.");
    } finally { setSending(false); }
  }

  async function runScan(e) {
    e?.preventDefault();
    if (!url.trim()) return;
    setBusy(true); setError(""); setResult(null);
    try {
      const r = await fetch(`${API}/api/scan`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });
      const data = await r.json();
      if (data.error) setError(data.error);
      else setResult(data);
    } catch {
      setError("Couldn't reach the scanner. Is the backend running?");
    } finally { setBusy(false); }
  }

  const riskColor = (r) => (r === "LOW" ? "#2e7d32" : r === "MEDIUM" ? "#b26a00" : "#c62828");

  return (
    <div style={{ maxWidth: 960, margin: "0 auto", padding: "0 20px 64px" }}>
      <div style={{ background: "#fff4e0", color: "#7a4f00", textAlign: "center", fontSize: 13,
        padding: "8px 12px", borderRadius: 8, margin: "18px 0" }}>
        ● DPDP enforcement begins 13 May 2027 — {daysToEnforcement()} days remaining
      </div>

      {/* Hero + scan */}
      <section id="scan" style={{ textAlign: "center", padding: "20px 0 8px" }}>
        <h1 style={{ fontSize: 40, lineHeight: 1.15, margin: "0 0 12px", color: "#1a2233" }}>
          What does your public site show about AI governance?
        </h1>
        <p style={{ fontSize: 17, color: "#5a6472", maxWidth: 620, margin: "0 auto 22px" }}>
          Free 2-minute outside-in scan of your public HTML for privacy-policy, AI-use, cookie-consent
          and (where we actually check them) sector-regulator surface signals. Not a compliance verdict.
          Then go deeper with the full self-assessment.
        </p>
        <form onSubmit={runScan} style={{ display: "flex", gap: 8, maxWidth: 560, margin: "0 auto",
          flexWrap: "wrap", justifyContent: "center" }}>
          <input value={url} onChange={(e) => setUrl(e.target.value)}
            placeholder="yourcompany.com"
            style={{ flex: "1 1 320px", padding: "12px 14px", fontSize: 15, border: "1px solid #cfd6e0",
              borderRadius: 9 }} />
          <button disabled={busy || !url.trim()} type="submit"
            style={{ padding: "12px 22px", fontSize: 15, fontWeight: 600, color: "#fff",
              background: busy ? "#8593ab" : "#1f3864", border: "none", borderRadius: 9,
              cursor: busy ? "default" : "pointer" }}>
            {busy ? "Scanning…" : "Scan my site"}
          </button>
        </form>
        <p style={{ fontSize: 12.5, color: "#8593ab", marginTop: 10 }}>
          ✓ No signup · ✓ Instant results · Instant scan stores nothing; emailing a PDF stores a lead
        </p>
        {error && <p style={{ color: "#c62828", fontSize: 14, marginTop: 8 }}>{error}</p>}
      </section>

      {/* Results */}
      {result && (
        <section style={{ background: "#fff", border: "1px solid #e2e7ee", borderRadius: 14,
          padding: 24, margin: "22px 0" }}>
          <div style={{ display: "flex", gap: 22, flexWrap: "wrap", alignItems: "center",
            borderBottom: "1px solid #eef2f7", paddingBottom: 18, marginBottom: 18 }}>
            <div style={{ width: 92, height: 92, borderRadius: "50%", flex: "none",
              background: `conic-gradient(${riskColor(result.risk)} ${result.score * 3.6}deg, #eef2f7 0deg)`,
              display: "flex", alignItems: "center", justifyContent: "center" }}>
              <div style={{ width: 70, height: 70, borderRadius: "50%", background: "#fff",
                display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 700,
                fontSize: 22, color: "#1a2233" }}>{result.score}</div>
            </div>
            <div style={{ flex: 1, minWidth: 220 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                <span style={{ fontWeight: 700, fontSize: 15 }}>{result.domain}</span>
                <span style={{ background: riskColor(result.risk), color: "#fff", fontSize: 12,
                  fontWeight: 700, padding: "3px 10px", borderRadius: 20 }}>{result.risk} RISK</span>
              </div>
              <p style={{ fontSize: 13, color: "#5a6472", margin: "6px 0 0" }}>
                Detected: <b>{result.sector}</b> · <b>{result.jurisdiction}</b> · {result.pages_scanned} page(s) scanned
              </p>
              <div style={{ marginTop: 8, display: "flex", gap: 6, flexWrap: "wrap" }}>
                {result.frameworks.map((f) => (
                  <a key={f.url} href={f.url} target="_blank" rel="noopener noreferrer"
                    style={{ fontSize: 11.5, color: "#1f3864", background: "#eef2f7",
                      padding: "3px 9px", borderRadius: 20, textDecoration: "none" }}>{f.label} ↗</a>
                ))}
              </div>
            </div>
          </div>

          <h3 style={{ fontSize: 15, margin: "0 0 10px" }}>Public HTML surface signals</h3>
          <div style={{ display: "grid", gap: 8 }}>
            {result.controls.map((c) => {
              const s = RES[c.result] || RES["N/A"];
              return (
                <div key={c.key} style={{ display: "grid", gridTemplateColumns: "78px 1fr",
                  gap: 12, alignItems: "start" }}>
                  <span style={{ color: s.c, background: s.bg, fontSize: 12, fontWeight: 700,
                    padding: "3px 0", borderRadius: 6, textAlign: "center" }}>{s.t}</span>
                  <div>
                    <div style={{ fontSize: 13.5, fontWeight: 600 }}>{c.label}
                      <span style={{ fontSize: 11, color: "#8593ab", fontWeight: 400 }}> · {c.framework}</span>
                    </div>
                    <div style={{ fontSize: 12.5, color: "#5a6472" }}>{c.detail}</div>
                  </div>
                </div>
              );
            })}
          </div>

          <div style={{ marginTop: 20, background: "#eef3fb", border: "1px solid #d7e2f4",
            borderRadius: 10, padding: "16px 18px" }}>
            <p style={{ margin: "0 0 10px", fontSize: 14, fontWeight: 600, color: "#1a2233" }}>
              📄 Email me the full PDF report
            </p>
            <form onSubmit={emailReport} style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
                style={{ flex: "1 1 260px", padding: "10px 12px", fontSize: 14,
                  border: "1px solid #cfd6e0", borderRadius: 8 }} />
              <button type="submit" disabled={sending || !email.trim() || !consent}
                style={{ padding: "10px 18px", fontSize: 14, fontWeight: 600, color: "#fff",
                  background: sending ? "#8593ab" : "#1f3864", border: "none", borderRadius: 8,
                  cursor: sending ? "default" : "pointer" }}>
                {sending ? "Sending…" : "Send PDF"}
              </button>
              <label style={{ flex: "1 1 100%", fontSize: 12.5, color: "#5a6472", display: "flex",
                gap: 8, alignItems: "flex-start", marginTop: 4 }}>
                <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)}
                  required style={{ marginTop: 3 }} />
                <span>I agree my email and scan URL may be stored to send this report, as described in the <a href="/privacy">Privacy notice</a>.</span>
              </label>
            </form>
            {sent && <p style={{ margin: "10px 0 0", fontSize: 13, color: "#2e7d32" }}>{sent}</p>}
            <p style={{ margin: "10px 0 0", fontSize: 12.5, color: "#5a6472" }}>
              The email includes your report and a link to the full pre-audit assessment.
            </p>
          </div>

          <div style={{ marginTop: 14, background: "#f7f9fc", borderRadius: 10, padding: "16px 18px" }}>
            <p style={{ margin: 0, fontSize: 14, color: "#1a2233" }}>
              This is a <b>surface scan</b> of publicly visible HTML — no JavaScript, no cookies,
              not a compliance verdict. It can't see internal AI practices
              (model validation, human oversight, board policy, bias testing).
            </p>
            <a href="/assess" style={{ display: "inline-block", marginTop: 12, background: "#1f3864",
              color: "#fff", fontWeight: 600, fontSize: 14, padding: "10px 20px", borderRadius: 9,
              textDecoration: "none" }}>Run the full governance assessment →</a>
          </div>
        </section>
      )}

      {/* What we check */}
      <section style={{ padding: "28px 0 8px" }}>
        <h2 style={{ fontSize: 24, textAlign: "center", margin: "0 0 20px", color: "#1a2233" }}>What the free scan checks</h2>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(220px,1fr))", gap: 14 }}>
          {[
            ["Privacy & data rights", "Whether a privacy policy and data-rights wording appear in public HTML."],
            ["AI-use disclosure", "Whether visitors are told AI or automated systems are in use (visible text only)."],
            ["Cookie consent", "Whether opt-in / opt-out wording or a known CMP name appears in the HTML."],
            ["Grievance officer / DPO", "A named contact for complaints and data requests, if published."],
            ["Jurisdiction hints", "India / EU / US inferred from TLD and page text. Unknown stays unknown — not a legal finding."],
            ["Sector regulator", "Education + India only: UGC/AICTE public-disclosure hints. RBI, SEBI and CDSCO are not checked."],
          ].map(([t, d]) => (
            <div key={t} style={{ background: "#fff", border: "1px solid #e2e7ee", borderRadius: 12, padding: "16px 18px" }}>
              <div style={{ fontWeight: 600, fontSize: 15, color: "#1f3864" }}>{t}</div>
              <div style={{ fontSize: 13.5, color: "#5a6472", marginTop: 4 }}>{d}</div>
            </div>
          ))}
        </div>
      </section>

      {/* How it works */}
      <section id="how" style={{ padding: "34px 0 8px" }}>
        <h2 style={{ fontSize: 24, textAlign: "center", margin: "0 0 20px", color: "#1a2233" }}>How it works</h2>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(240px,1fr))", gap: 14 }}>
          {[
            ["1 · Free scan", "Enter your URL. We fetch public HTML (no JavaScript, no cookies) and score visible surface signals — a heuristic, not a finding of the laws that apply to you. About two minutes, no signup."],
            ["2 · Full assessment", "Go deeper with the sector self-assessment: pass/fail gates and 0–4 maturity across governance, data, model risk, fairness and more, with ISO/IEC 42001 mapping."],
            ["3 · Report & roadmap", "Get a surface-signal score, pass/fail gates, ISO 42001 coverage mapping and a prioritised remediation roadmap. Decision-support, not legal advice."],
          ].map(([t, d]) => (
            <div key={t} style={{ background: "#f7f9fc", borderRadius: 12, padding: "18px 20px" }}>
              <div style={{ fontWeight: 700, fontSize: 15, color: "#1f3864", marginBottom: 6 }}>{t}</div>
              <div style={{ fontSize: 13.5, color: "#5a6472" }}>{d}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Sectors + CTA */}
      <section style={{ textAlign: "center", padding: "34px 0 8px" }}>
        <p style={{ fontSize: 13, color: "#8593ab", textTransform: "uppercase", letterSpacing: "0.1em", margin: "0 0 8px" }}>
          Tailored to your sector
        </p>
        <p style={{ fontSize: 18, color: "#1a2233", margin: "0 0 22px" }}>
          Education · Healthcare · Finance — with sub-sector-specific controls
        </p>
        <a href="/assess" style={{ background: "#1f3864", color: "#fff", fontWeight: 600, fontSize: 15,
          padding: "13px 26px", borderRadius: 10, textDecoration: "none" }}>Start the full assessment →</a>
      </section>

      <footer style={{ textAlign: "center", color: "#8593ab", fontSize: 12, marginTop: 40,
        borderTop: "1px solid #e2e7ee", paddingTop: 16 }}>
        AIGovern · Multi-sector AI governance · Decision-support tool, not legal advice.
        {" · "}<a href="/privacy" style={{ color: "#1f3864" }}>Privacy</a>
        {" · "}<a href="/unsubscribe" style={{ color: "#1f3864" }}>Unsubscribe</a>
      </footer>
    </div>
  );
}
