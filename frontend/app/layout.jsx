import "./globals.css";

export const metadata = {
  title: "AIGovern — Autonomous AI Governance & Compliance SaaS",
  description: "Agentic AI Governance platform for Education, Healthcare, and Finance. Free public-site signal scan, deep sector self-assessment, and AI Governance Copilot.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <head>
        <meta name="viewport" content="width=device-width, initial-scale=1.0" />
      </head>
      <body>
        <header className="app-header">
          <a href="/" className="brand-logo">
            <div className="brand-icon">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
                <path d="m9 12 2 2 4-4"/>
              </svg>
            </div>
            <span>AIGovern</span>
            <span className="brand-badge">Agentic AI</span>
          </a>

          <nav className="nav-menu">
            <a href="/" className="nav-link">Free Scan</a>
            <a href="/assess" className="nav-link">Assessment</a>
            <a href="/chat" className="nav-link">AI Copilot</a>
            <a href="/#how" className="nav-link">How It Works</a>
            <a href="/privacy" className="nav-link">Privacy</a>
          </nav>

          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <a href="/chat" className="nav-link" style={{ fontSize: "0.84rem", color: "#cbd5e1" }}>
              Ask Copilot ↗
            </a>
            <a href="/#scan" className="header-cta">
              Scan Site
            </a>
          </div>
        </header>

        <main>{children}</main>

        <footer style={{
          background: "#0f172a",
          borderTop: "1px solid rgba(255, 255, 255, 0.08)",
          color: "#94a3b8",
          padding: "48px 24px 32px",
          marginTop: "60px",
          fontSize: "0.88rem"
        }}>
          <div style={{ maxWidth: 1100, margin: "0 auto", display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 32, paddingBottom: 36 }}>
            <div>
              <div style={{ display: "flex", alignItems: "center", gap: 10, color: "#fff", fontWeight: 700, fontSize: "1.1rem", marginBottom: 12 }}>
                <span style={{
                  width: 24, height: 24, borderRadius: 6, background: "var(--brand-gradient)",
                  display: "inline-flex", alignItems: "center", justifyContent: "center", color: "#fff"
                }}>
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
                    <path d="m9 12 2 2 4-4"/>
                  </svg>
                </span>
                AIGovern SaaS
              </div>
              <p style={{ fontSize: "0.82rem", color: "#64748b", lineHeight: 1.6 }}>
                Autonomous AI Governance platform tailored for Indian & global regulatory compliance in Education, Healthcare, and Finance.
              </p>
            </div>

            <div>
              <div style={{ color: "#fff", fontWeight: 600, marginBottom: 12, fontSize: "0.9rem" }}>Sectors</div>
              <div style={{ display: "flex", flexDirection: "column", gap: 8, fontSize: "0.82rem" }}>
                <span>Higher Education (UGC / AICTE)</span>
                <span>Healthcare & Diagnostics (CDSCO / ABDM)</span>
                <span>Banking & Fintech (RBI / SEBI / IRDAI)</span>
              </div>
            </div>

            <div>
              <div style={{ color: "#fff", fontWeight: 600, marginBottom: 12, fontSize: "0.9rem" }}>Frameworks</div>
              <div style={{ display: "flex", flexDirection: "column", gap: 8, fontSize: "0.82rem" }}>
                <span>DPDP Act 2023 & Rules 2025</span>
                <span>MeitY India AI Guidelines (7 Sutras)</span>
                <span>ISO/IEC 42001:2023 Standard</span>
                <span>NIST AI Risk Management Framework</span>
              </div>
            </div>

            <div>
              <div style={{ color: "#fff", fontWeight: 600, marginBottom: 12, fontSize: "0.9rem" }}>Platform</div>
              <div style={{ display: "flex", flexDirection: "column", gap: 8, fontSize: "0.82rem" }}>
                <a href="/assess" style={{ color: "#94a3b8", textDecoration: "none" }}>Self-Assessment Wizard</a>
                <a href="/chat" style={{ color: "#94a3b8", textDecoration: "none" }}>Governance Copilot Chat</a>
                <a href="/privacy" style={{ color: "#94a3b8", textDecoration: "none" }}>Privacy Notice</a>
                <a href="/unsubscribe" style={{ color: "#94a3b8", textDecoration: "none" }}>Email Preferences</a>
              </div>
            </div>
          </div>

          <div style={{
            maxWidth: 1100, margin: "0 auto", paddingTop: 24, borderTop: "1px solid rgba(255,255,255,0.06)",
            display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12, fontSize: "0.78rem"
          }}>
            <div>
              © 2026 AIGovern. Decision-support & pre-audit system. Not legal advice or certification guarantee.
            </div>
            <div style={{ display: "flex", gap: 16 }}>
              <a href="/privacy" style={{ color: "#94a3b8", textDecoration: "none" }}>Privacy</a>
              <a href="/unsubscribe" style={{ color: "#94a3b8", textDecoration: "none" }}>Unsubscribe</a>
            </div>
          </div>
        </footer>
      </body>
    </html>
  );
}
