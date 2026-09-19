"use client";
import { useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const RES = {
  Pass: { c: "#059669", bg: "#ecfdf5", border: "#a7f3d0", label: "Pass" },
  Partial: { c: "#d97706", bg: "#fffbeb", border: "#fde68a", label: "Partial" },
  Fail: { c: "#dc2626", bg: "#fef2f2", border: "#fecaca", label: "Fail" },
  "N/A": { c: "#64748b", bg: "#f1f5f9", border: "#cbd5e1", label: "N/A" },
};

function IconLock({ size = 20, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
      <path d="M7 11V7a5 5 0 0 1 10 0v4" />
    </svg>
  );
}

function IconCpu({ size = 20, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="4" y="4" width="16" height="16" rx="2" />
      <rect x="9" y="9" width="6" height="6" />
      <line x1="9" y1="1" x2="9" y2="4" />
      <line x1="15" y1="1" x2="15" y2="4" />
      <line x1="9" y1="20" x2="9" y2="23" />
      <line x1="15" y1="20" x2="15" y2="23" />
      <line x1="20" y1="9" x2="23" y2="9" />
      <line x1="20" y1="14" x2="23" y2="14" />
      <line x1="1" y1="9" x2="4" y2="9" />
      <line x1="1" y1="14" x2="4" y2="14" />
    </svg>
  );
}

function IconSliders({ size = 20, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <line x1="4" y1="21" x2="4" y2="14" />
      <line x1="4" y1="10" x2="4" y2="3" />
      <line x1="12" y1="21" x2="12" y2="12" />
      <line x1="12" y1="8" x2="12" y2="3" />
      <line x1="20" y1="21" x2="20" y2="16" />
      <line x1="20" y1="12" x2="20" y2="3" />
      <line x1="1" y1="14" x2="7" y2="14" />
      <line x1="9" y1="8" x2="15" y2="8" />
      <line x1="17" y1="16" x2="23" y2="16" />
    </svg>
  );
}

function IconUserCheck({ size = 20, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
      <circle cx="8.5" cy="7" r="4" />
      <polyline points="17 11 19 13 23 9" />
    </svg>
  );
}

function IconGlobe({ size = 20, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="10" />
      <line x1="2" y1="12" x2="22" y2="12" />
      <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" />
    </svg>
  );
}

function IconLandmark({ size = 20, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <line x1="3" y1="22" x2="21" y2="22" />
      <line x1="6" y1="18" x2="6" y2="11" />
      <line x1="10" y1="18" x2="10" y2="11" />
      <line x1="14" y1="18" x2="14" y2="11" />
      <line x1="18" y1="18" x2="18" y2="11" />
      <polygon points="12 2 20 7 4 7" />
    </svg>
  );
}

function IconCheck({ size = 14, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="20 6 9 17 4 12" />
    </svg>
  );
}

function IconDownload({ size = 18, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
      <polyline points="7 10 12 15 17 10" />
      <line x1="12" y1="15" x2="12" y2="3" />
    </svg>
  );
}

function IconMessageSquare({ size = 18, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
    </svg>
  );
}

function daysToEnforcement() {
  const d = Math.ceil((new Date("2027-05-13") - new Date()) / 86400000);
  return d > 0 ? d : 0;
}

export default function Home() {
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [scanStep, setScanStep] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [email, setEmail] = useState("");
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState("");
  const [consent, setConsent] = useState(false);

  async function emailReport(e) {
    e?.preventDefault();
    if (!email.trim() || !consent) return;
    setSending(true);
    setSent("");
    try {
      const r = await fetch(`${API}/api/scan/email`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url, email, consent: true }),
      });
      const data = await r.json();
      if (!r.ok) {
        setSent(data.detail || "Couldn't send report — please try again.");
        return;
      }
      const d = data.delivery || {};
      if (d.emailed) setSent("Report sent! Check your inbox for the PDF.");
      else if (d.error) setSent("Report created, but email delivery failed: " + d.error);
      else setSent("Report generated and saved on the server. (Email delivery is in dev fallback mode.)");
    } catch {
      setSent("Unable to reach the server.");
    } finally {
      setSending(false);
    }
  }

  async function runScan(e) {
    e?.preventDefault();
    if (!url.trim()) return;
    setBusy(true);
    setError("");
    setResult(null);

    // Simulated scanning progress updates
    setScanStep("Connecting to website and checking SSRF guards...");
    const t1 = setTimeout(() => setScanStep("Fetching public HTML and discovering legal subpages..."), 900);
    const t2 = setTimeout(() => setScanStep("Extracting privacy, AI disclosure & regulatory signals..."), 1800);

    try {
      const r = await fetch(`${API}/api/scan`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });
      const data = await r.json();
      if (data.error) setError(data.error);
      else setResult(data);
    } catch {
      setError("Couldn't reach the scanner API. Please ensure the backend is running on port 8000.");
    } finally {
      clearTimeout(t1);
      clearTimeout(t2);
      setBusy(false);
      setScanStep("");
    }
  }

  const riskColor = (r) => (r === "LOW" ? "#059669" : r === "MEDIUM" ? "#d97706" : "#dc2626");
  const riskBg = (r) => (r === "LOW" ? "#ecfdf5" : r === "MEDIUM" ? "#fffbeb" : "#fef2f2");

  return (
    <div className="animate-fade-in" style={{ maxWidth: 1040, margin: "0 auto" }}>
      {/* Urgency Pill Ticker */}
      <div style={{ textAlign: "center", marginTop: 12 }}>
        <div className="urgency-pill">
          <span className="urgency-pulse"></span>
          <span suppressHydrationWarning>
            <b>DPDP Act Enforcement:</b> 13 May 2027 — <b>{daysToEnforcement()} days remaining</b> for Indian fiduciaries
          </span>
        </div>
      </div>

      {/* Hero Section */}
      <section id="scan" className="hero-banner">
        <h1 className="hero-title">
          Autonomous <span className="gradient-text">AI Governance</span> & Signal Scanner
        </h1>
        <p className="hero-subtitle">
          Free outside-in scan of your public site for privacy disclosures, AI transparency, cookie consent,
          and sector regulatory signals. Then run deep multi-agent assessments for Education, Healthcare, and Finance.
        </p>

        {/* Scan Input Form */}
        <form onSubmit={runScan} className="scan-form">
          <div style={{ display: "flex", alignItems: "center", paddingLeft: 12, color: "#94a3b8" }}>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="12" cy="12" r="10" />
              <line x1="2" y1="12" x2="22" y2="12" />
              <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" />
            </svg>
          </div>
          <input
            className="scan-input"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="example.com or https://yourorganization.edu.in"
            disabled={busy}
          />
          <button type="submit" disabled={busy || !url.trim()} className="scan-btn">
            {busy ? "Scanning..." : "Scan My Site →"}
          </button>
        </form>

        <div style={{ display: "flex", justifyContent: "center", gap: 24, fontSize: "0.82rem", color: "#64748b", marginTop: 14, flexWrap: "wrap" }}>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
            <IconCheck size={14} color="#059669" />
            <span>Instant heuristic scan</span>
          </span>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
            <IconCheck size={14} color="#059669" />
            <span>No account required</span>
          </span>
          <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
            <IconCheck size={14} color="#059669" />
            <span>Zero tracking cookies</span>
          </span>
        </div>

        {error && (
          <div style={{
            maxWidth: 580, margin: "16px auto 0", padding: "10px 16px",
            background: "#fef2f2", border: "1px solid #fecaca", borderRadius: 8,
            color: "#dc2626", fontSize: "0.88rem"
          }}>
            {error}
          </div>
        )}
      </section>

      {/* Animated Radar Scanning State */}
      {busy && (
        <div className="card radar-container animate-fade-in" style={{ margin: "24px auto", maxWidth: 640 }}>
          <div className="radar-sweep"></div>
          <h3 style={{ fontSize: "1.1rem", marginBottom: 6 }}>Auditing Public Surface Signals</h3>
          <p style={{ fontSize: "0.9rem", color: "#64748b" }}>{scanStep}</p>
        </div>
      )}

      {/* Results Dashboard Card */}
      {result && (
        <section className="card animate-slide-up" style={{ margin: "28px 0", padding: 28 }}>
          <div style={{ display: "flex", gap: 28, flexWrap: "wrap", alignItems: "center", borderBottom: "1px solid var(--border-subtle)", paddingBottom: 24, marginBottom: 24 }}>
            {/* Conic Gauge */}
            <div style={{
              width: 104, height: 104, borderRadius: "50%", flexShrink: 0,
              background: `conic-gradient(${riskColor(result.risk)} ${result.score * 3.6}deg, #e2e8f0 0deg)`,
              display: "flex", alignItems: "center", justifyContent: "center",
              boxShadow: `0 0 20px ${riskColor(result.risk)}33`
            }}>
              <div style={{
                width: 82, height: 82, borderRadius: "50%", background: "#fff",
                display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center"
              }}>
                <span style={{ fontWeight: 800, fontSize: "1.6rem", lineHeight: 1, color: "#0f172a" }}>{result.score}</span>
                <span style={{ fontSize: "0.68rem", color: "#64748b", textTransform: "uppercase", fontWeight: 600 }}>/ 100</span>
              </div>
            </div>

            <div style={{ flex: 1, minWidth: 260 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 12, flexWrap: "wrap", marginBottom: 6 }}>
                <span style={{ fontWeight: 800, fontSize: "1.2rem", color: "#0f172a" }}>{result.domain}</span>
                <span style={{
                  background: riskBg(result.risk), color: riskColor(result.risk),
                  fontSize: "0.76rem", fontWeight: 800, padding: "4px 12px",
                  borderRadius: 20, border: `1px solid ${riskColor(result.risk)}44`,
                  letterSpacing: "0.04em"
                }}>
                  {result.risk} GOVERNANCE RISK
                </span>
              </div>

              <p style={{ fontSize: "0.88rem", color: "#475569", margin: "4px 0 10px" }}>
                Sector hint: <b>{result.sector}</b> · Jurisdiction: <b>{result.jurisdiction}</b> · Scanned: <b>{result.pages_scanned} page(s)</b>
              </p>

              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                {result.frameworks.map((f) => (
                  <a key={f.url} href={f.url} target="_blank" rel="noopener noreferrer" className="citation-chip">
                    {f.label} ↗
                  </a>
                ))}
              </div>
            </div>
          </div>

          <h3 style={{ fontSize: "1.05rem", marginBottom: 14 }}>Surface Signals Breakdown</h3>
          <div style={{ display: "grid", gap: 10 }}>
            {result.controls.map((c) => {
              const s = RES[c.result] || RES["N/A"];
              return (
                <div key={c.key} style={{
                  display: "grid", gridTemplateColumns: "84px 1fr", gap: 16,
                  padding: "12px 14px", borderRadius: 8, background: "#f8fafc",
                  border: "1px solid var(--border-subtle)", alignItems: "center"
                }}>
                  <span style={{
                    color: s.c, background: s.bg, border: `1px solid ${s.border}`,
                    fontSize: "0.75rem", fontWeight: 800, padding: "4px 0",
                    borderRadius: 6, textAlign: "center", textTransform: "uppercase"
                  }}>
                    {s.label}
                  </span>
                  <div>
                    <div style={{ fontSize: "0.9rem", fontWeight: 600, color: "#1e293b" }}>
                      {c.label} <span style={{ fontSize: "0.78rem", color: "#64748b", fontWeight: 400 }}>· {c.framework}</span>
                    </div>
                    <div style={{ fontSize: "0.82rem", color: "#64748b", marginTop: 2 }}>{c.detail}</div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Email PDF Section */}
          <div style={{
            marginTop: 24, background: "linear-gradient(135deg, #eff6ff 0%, #f5f3ff 100%)",
            border: "1px solid #dbeafe", borderRadius: 12, padding: "20px 24px"
          }}>
            <h4 style={{ margin: "0 0 6px", fontSize: "0.98rem", color: "#1e3a8a", fontWeight: 700, display: "inline-flex", alignItems: "center", gap: 8 }}>
              <IconDownload size={18} color="#2563eb" />
              <span>Download Auditor-Ready PDF Report</span>
            </h4>
            <p style={{ fontSize: "0.85rem", color: "#475569", marginBottom: 14 }}>
              Receive an official branded breakdown with remediation recommendations directly in your inbox.
            </p>
            <form onSubmit={emailReport} style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="officer@yourcompany.com"
                style={{ flex: "1 1 260px", background: "#fff" }}
              />
              <button type="submit" disabled={sending || !email.trim() || !consent} className="btn-gradient">
                {sending ? "Generating PDF..." : "Email PDF Report"}
              </button>
              <label style={{ flex: "1 1 100%", fontSize: "0.82rem", color: "#475569", display: "flex", gap: 8, alignItems: "center", marginTop: 6 }}>
                <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} required />
                <span>I consent to receiving this scan summary via email per the <a href="/privacy" style={{ color: "var(--brand-primary)" }}>Privacy Notice</a>.</span>
              </label>
            </form>
            {sent && <p style={{ marginTop: 10, fontSize: "0.85rem", color: "#059669", fontWeight: 600 }}>{sent}</p>}
          </div>

          <div style={{ marginTop: 18, textAlign: "center" }}>
            <a href="/assess" className="btn-gradient" style={{ display: "inline-flex", textDecoration: "none", padding: "12px 28px", borderRadius: 10 }}>
              Launch Full Self-Assessment Wizard →
            </a>
          </div>
        </section>
      )}

      {/* Bento Grid: What We Check */}
      <section style={{ padding: "40px 0 20px" }}>
        <h2 style={{ textAlign: "center", marginBottom: 8 }}>What the Autonomous Scanner Checks</h2>
        <p style={{ textAlign: "center", color: "#64748b", fontSize: "0.95rem", marginBottom: 32 }}>
          Heuristic and agentic verification across 6 core regulatory surface dimensions
        </p>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 18 }}>
          {[
            {
              title: "Privacy Policy & Data Rights",
              desc: "Presence of mandatory DPDP / GDPR consent disclosures and data principal grievance redressal contacts.",
              icon: <IconLock size={20} color="#2563eb" />,
              colorClass: "blue",
            },
            {
              title: "AI Transparency & Disclosures",
              desc: "Whether public visitors are notified of artificial intelligence models, automated profiling, or decision agents.",
              icon: <IconCpu size={20} color="#059669" />,
              colorClass: "emerald",
            },
            {
              title: "Cookie Consent & CMP",
              desc: "Active opt-in cookie banners and consent management platforms preventing unlawful client-side tracking.",
              icon: <IconSliders size={20} color="#d97706" />,
              colorClass: "amber",
            },
            {
              title: "Grievance Officer / DPO",
              desc: "Mandatory statutory compliance contact details published for data complaints and regulatory inquiries.",
              icon: <IconUserCheck size={20} color="#4f46e5" />,
              colorClass: "indigo",
            },
            {
              title: "Jurisdiction & Cross-Border Signals",
              desc: "Detection of Indian DPDP, EU GDPR, or US regulatory anchors inferred from domain and public text.",
              icon: <IconGlobe size={20} color="#e11d48" />,
              colorClass: "ruby",
            },
            {
              title: "Sectoral Regulator Mandates",
              desc: "Higher education disclosures (UGC/AICTE), clinical SaMD notices (CDSCO), and financial licensing hints.",
              icon: <IconLandmark size={20} color="#2563eb" />,
              colorClass: "blue",
            },
          ].map((cat) => (
            <div key={cat.title} className="card elevated-hover" style={{ padding: 22, display: "flex", flexDirection: "column", gap: 12 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                <div className={`category-icon-box ${cat.colorClass}`}>
                  {cat.icon}
                </div>
                <h3 style={{ fontSize: "0.98rem", color: "#0f172a", margin: 0, fontWeight: 700 }}>{cat.title}</h3>
              </div>
              <p style={{ fontSize: "0.85rem", color: "#64748b", lineHeight: 1.6, margin: 0 }}>{cat.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* 3-Step Workflow Section */}
      <section id="how" style={{ padding: "40px 0 20px" }}>
        <h2 style={{ textAlign: "center", marginBottom: 8 }}>The 3-Step Governance Lifecycle</h2>
        <p style={{ textAlign: "center", color: "#64748b", fontSize: "0.95rem", marginBottom: 32 }}>
          From top-of-funnel surface verification to comprehensive audit-grade proof
        </p>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 20 }}>
          {[
            ["Step 1", "Surface Scan", "Instant heuristic audit of public HTML. Flags visible compliance gaps and privacy risks in 60 seconds with no signup."],
            ["Step 2", "Sector Assessment", "Tailored questionnaire across 30 modules and 239 controls for Education, Healthcare, or Finance with Pass/Fail gates."],
            ["Step 3", "Actionable Roadmap", "Executive dashboard with ISO/IEC 42001 coverage, gate statuses, and a 0–12 month remediation roadmap."],
          ].map(([step, title, text]) => (
            <div key={step} className="card" style={{ background: "#ffffff", padding: 26, position: "relative" }}>
              <div style={{
                position: "absolute", top: 16, right: 16, fontSize: "0.72rem",
                fontWeight: 800, color: "var(--brand-primary)", background: "var(--brand-primary-subtle)",
                padding: "3px 10px", borderRadius: 20
              }}>
                {step}
              </div>
              <h3 style={{ fontSize: "1.1rem", marginBottom: 8, marginTop: 4 }}>{title}</h3>
              <p style={{ fontSize: "0.88rem", color: "#64748b", lineHeight: 1.6 }}>{text}</p>
            </div>
          ))}
        </div>
      </section>

      {/* CTA Box */}
      <section style={{
        marginTop: 40, padding: "40px 32px", borderRadius: 16,
        background: "var(--brand-gradient)", color: "#fff", textAlign: "center",
        boxShadow: "var(--shadow-glow)"
      }}>
        <h2 style={{ color: "#fff", fontSize: "1.8rem", marginBottom: 10 }}>Ready to Certify Your AI Posture?</h2>
        <p style={{ color: "#e0e7ff", maxWidth: 600, margin: "0 auto 24px", fontSize: "1rem" }}>
          Experience our interactive Governance Copilot or run a complete sector-tailored readiness assessment.
        </p>
        <div style={{ display: "flex", gap: 14, justifyContent: "center", flexWrap: "wrap" }}>
          <a href="/assess" style={{
            background: "#fff", color: "#1e3a8a", fontWeight: 700, padding: "12px 24px",
            borderRadius: 8, textDecoration: "none", fontSize: "0.95rem"
          }}>
            Start Assessment Wizard
          </a>
          <a href="/chat" style={{
            background: "rgba(255, 255, 255, 0.15)", color: "#fff", border: "1px solid rgba(255, 255, 255, 0.4)",
            fontWeight: 600, padding: "12px 24px", borderRadius: 8, textDecoration: "none", fontSize: "0.95rem",
            display: "inline-flex", alignItems: "center", gap: 8
          }}>
            <IconMessageSquare size={16} />
            <span>Open AI Copilot Chat</span>
          </a>
        </div>
      </section>
    </div>
  );
}
