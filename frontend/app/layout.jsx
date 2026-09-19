import "./globals.css";

export const metadata = {
  title: "AIGovern — Multi-sector AI Governance",
  description: "Free public-site signal scan of visible HTML, plus a full self-assessment across education, healthcare and finance. Decision-support, not a compliance product.",
};

const navLink = { color: "#e8ecf5", textDecoration: "none", fontSize: 14, opacity: 0.92 };

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>
        <header style={{
          display: "flex", alignItems: "center", gap: 24, padding: "0 24px", height: 58,
          background: "#1f3864", color: "#fff", position: "sticky", top: 0, zIndex: 50,
        }}>
          <a href="/" style={{ color: "#fff", textDecoration: "none", fontWeight: 700, fontSize: 18, letterSpacing: "-0.01em" }}>
            AIGovern
          </a>
          <nav style={{ display: "flex", gap: 20, marginLeft: 8 }}>
            <a href="/" style={navLink}>Free Scan</a>
            <a href="/assess" style={navLink}>Assessment</a>
            <a href="/chat" style={navLink}>💬 AI Copilot</a>
            <a href="/#how" style={navLink}>How it works</a>
            <a href="/privacy" style={navLink}>Privacy</a>
          </nav>
          <a href="/#scan" style={{
            marginLeft: "auto", background: "#fff", color: "#1f3864", fontWeight: 600,
            fontSize: 14, padding: "8px 16px", borderRadius: 8, textDecoration: "none",
          }}>Scan my site</a>
        </header>
        <main>{children}</main>
      </body>
    </html>
  );
}
