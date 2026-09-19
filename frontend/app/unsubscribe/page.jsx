"use client";
import { useEffect, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function UnsubscribePage() {
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [status, setStatus] = useState("idle");
  const [msg, setMsg] = useState("");

  async function run(em, tok) {
    setStatus("working");
    setMsg("");
    try {
      const qs = new URLSearchParams({ email: em, token: tok });
      const r = await fetch(`${API}/api/unsubscribe?${qs.toString()}`);
      if (r.ok) {
        setStatus("ok");
        setMsg(`${em} will no longer receive scan emails. Stored lead records for this address have been deleted.`);
      } else {
        setStatus("err");
        setMsg("This unsubscribe link is invalid or has expired. Use the link in the email we sent.");
      }
    } catch {
      setStatus("err");
      setMsg("Could not reach the server.");
    }
  }

  useEffect(() => {
    const q = new URLSearchParams(window.location.search);
    const em = q.get("email") || "";
    const tok = q.get("token") || "";
    setEmail(em);
    setToken(tok);
    if (em && tok) run(em, tok);
  }, []);

  function onSubmit(e) {
    e.preventDefault();
    if (!email.trim()) return;
    if (!token.trim()) {
      setStatus("err");
      setMsg("A signed token is required, so we cannot unsubscribe from an email address alone. Please use the unsubscribe link in the scan email.");
      return;
    }
    run(email.trim(), token.trim());
  }

  return (
    <div className="card legalpage">
      <h1>Unsubscribe</h1>
      <p>Scan-report emails include a signed unsubscribe link. Open that link, or paste the email and token from it below.</p>
      {status === "working" && <p>Updating your preference…</p>}
      {status === "ok" && <p className="statusok">{msg}</p>}
      {status === "err" && <p className="statuserr">{msg}</p>}
      <form onSubmit={onSubmit}>
        <label>Email</label>
        <input type="text" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@company.com" />
        <label>Token from the email link</label>
        <input type="text" value={token} onChange={(e) => setToken(e.target.value)} placeholder="required — use the email link" />
        <button type="submit" disabled={status === "working" || !email.trim()}>Unsubscribe</button>
      </form>
      <p className="gatenote">Pasting an email without the token will not work. The token stops anyone from unsubscribing someone else.</p>
      <p className="pagefoot"><a href="/privacy">Privacy</a> · <a href="/">Home</a></p>
    </div>
  );
}
