"use client";
import { useState, useEffect, useRef } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const SECTORS = ["Education", "Healthcare", "Finance", "General"];
const SUGGESTIONS = [
  "Explain DPDP Act 2023 key requirements",
  "What AI governance controls apply to my sector?",
  "How to prepare for an RBI FREE-AI audit?",
  "What are the 7 Sutras of MeitY IndiaAI?",
];

function IconRobot({ size = 22, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="11" width="18" height="10" rx="2" />
      <circle cx="12" cy="5" r="2" />
      <path d="M12 7v4" />
      <line x1="8" y1="16" x2="8" y2="16" />
      <line x1="16" y1="16" x2="16" y2="16" />
    </svg>
  );
}

function IconBalance({ size = 18, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 3v18" />
      <path d="M6 8l6-3 6 3" />
      <path d="M6 8L3 14h6L6 8z" />
      <path d="M18 8l-3 6h6l-3-6z" />
      <circle cx="12" cy="21" r="1" />
    </svg>
  );
}

function IconMessageSquare({ size = 24, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
    </svg>
  );
}

function IconFileText({ size = 14, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
      <polyline points="14 2 14 8 20 8" />
      <line x1="16" y1="13" x2="8" y2="13" />
      <line x1="16" y1="17" x2="8" y2="17" />
      <polyline points="10 9 9 9 8 9" />
    </svg>
  );
}

function IconInfo({ size = 14, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="10" />
      <line x1="12" y1="16" x2="12" y2="12" />
      <line x1="12" y1="8" x2="12.01" y2="8" />
    </svg>
  );
}

export default function ChatPage() {
  const [mounted, setMounted] = useState(false);
  const [token, setToken] = useState(null);
  const [userName, setUserName] = useState(null);

  // Auth state
  const [authMode, setAuthMode] = useState("login");
  const [authForm, setAuthForm] = useState({ email: "", full_name: "", password: "" });
  const [authError, setAuthError] = useState("");
  const [regConsent, setRegConsent] = useState(false);
  const [busy, setBusy] = useState(false);

  // Chat state
  const [sector, setSector] = useState("General");
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [isThinking, setIsThinking] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const chatEndRef = useRef(null);

  useEffect(() => {
    const t = localStorage.getItem("token");
    const u = localStorage.getItem("userName");
    if (t) setToken(t);
    if (u) setUserName(u);
    setMounted(true);
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isThinking]);

  function logout() {
    localStorage.removeItem("token");
    localStorage.removeItem("userName");
    setToken(null);
    setUserName(null);
    setMessages([]);
    setSessionId(null);
  }

  async function submitAuth(e) {
    e?.preventDefault();
    if (authMode === "register" && !regConsent) {
      setAuthError("Please agree to the privacy notice to create an account.");
      return;
    }
    setBusy(true);
    setAuthError("");
    try {
      const path = authMode === "login" ? "login" : "register";
      const body = authMode === "login"
        ? { email: authForm.email, password: authForm.password }
        : authForm;
      const r = await fetch(`${API}/api/auth/${path}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await r.json();
      if (!r.ok) {
        setAuthError(data.detail || "Authentication failed.");
        return;
      }
      localStorage.setItem("token", data.token);
      localStorage.setItem("userName", data.full_name);
      setToken(data.token);
      setUserName(data.full_name);
    } catch {
      setAuthError("Cannot reach the server. Is the backend running on port 8000?");
    } finally {
      setBusy(false);
    }
  }

  async function sendMessage(text) {
    if (!text.trim() || isThinking) return;

    const userMsg = { role: "user", text: text };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setIsThinking(true);

    try {
      const r = await fetch(`${API}/api/agents/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify({
          message: text,
          sector: sector,
          session_id: sessionId
        }),
      });

      if (r.status === 401) {
        logout();
        return;
      }

      const data = await r.json();
      if (!r.ok) throw new Error(data.detail || "Failed to get response");

      setSessionId(data.session_id);

      const agentMsg = {
        role: "agent",
        text: data.response,
        sources: data.sources || [],
        disclaimer: data.disclaimer || "AI-generated response. Decision-support, not legal advice."
      };
      setMessages((prev) => [...prev, agentMsg]);
    } catch (err) {
      setMessages((prev) => [...prev, {
        role: "agent",
        text: "I'm temporarily unable to reach the agent engine. If Ollama is running locally, ensure 'llama3.2' is installed. You can also review controls manually in the Assessment tab.",
        sources: [],
        disclaimer: "System notification."
      }]);
    } finally {
      setIsThinking(false);
    }
  }

  if (!mounted) {
    return (
      <div style={{ maxWidth: 440, margin: "80px auto", textAlign: "center", color: "#64748b" }}>
        <div className="radar-sweep" style={{ margin: "0 auto 16px", width: 44, height: 44 }}></div>
        <p style={{ fontSize: "0.9rem" }}>Loading Copilot...</p>
      </div>
    );
  }

  // If user is not authenticated, show modern auth card
  if (!token) {
    return (
      <div className="animate-fade-in" style={{ maxWidth: 440, margin: "40px auto", padding: "0 16px" }}>
        <div className="card" style={{ padding: 32 }}>
          <div style={{ textAlign: "center", marginBottom: 24 }}>
            <div className="brand-icon" style={{ width: 44, height: 44, margin: "0 auto 12px", display: "flex", alignItems: "center", justifyContent: "center", color: "#fff" }}>
              <IconRobot size={24} color="#fff" />
            </div>
            <h2 style={{ fontSize: "1.35rem", marginBottom: 6 }}>
              {authMode === "login" ? "Sign In to AI Copilot" : "Create Your Account"}
            </h2>
            <p style={{ fontSize: "0.85rem", color: "#64748b" }}>
              Access specialized sector agents for Education, Healthcare & Finance
            </p>
          </div>

          {authError && (
            <div style={{
              background: "#fef2f2", border: "1px solid #fecaca", borderRadius: 8,
              padding: "10px 14px", color: "#dc2626", fontSize: "0.85rem", marginBottom: 16
            }}>
              {authError}
            </div>
          )}

          <form onSubmit={submitAuth}>
            {authMode === "register" && (
              <div style={{ marginBottom: 14 }}>
                <label>Full Name</label>
                <input
                  type="text"
                  value={authForm.full_name}
                  onChange={(e) => setAuthForm({ ...authForm, full_name: e.target.value })}
                  placeholder="Compliance Officer"
                  required
                />
              </div>
            )}

            <div style={{ marginBottom: 14 }}>
              <label>Work Email</label>
              <input
                type="email"
                value={authForm.email}
                onChange={(e) => setAuthForm({ ...authForm, email: e.target.value })}
                placeholder="officer@company.com"
                required
              />
            </div>

            <div style={{ marginBottom: 18 }}>
              <label>Password (min 8 chars)</label>
              <input
                type="password"
                value={authForm.password}
                onChange={(e) => setAuthForm({ ...authForm, password: e.target.value })}
                placeholder="••••••••"
                required
                minLength={8}
              />
            </div>

            {authMode === "register" && (
              <label style={{ display: "flex", gap: 10, alignItems: "flex-start", fontSize: "0.82rem", color: "#475569", marginBottom: 18 }}>
                <input
                  type="checkbox"
                  checked={regConsent}
                  onChange={(e) => setRegConsent(e.target.checked)}
                  required
                  style={{ marginTop: 3 }}
                />
                <span>I accept the <a href="/privacy" style={{ color: "var(--brand-primary)" }}>Privacy Notice</a> and consent to account data processing.</span>
              </label>
            )}

            <button type="submit" disabled={busy} className="btn-gradient" style={{ width: "100%", padding: 12 }}>
              {busy ? "Processing..." : authMode === "login" ? "Sign In →" : "Create Account →"}
            </button>
          </form>

          <div style={{ textAlign: "center", marginTop: 20, fontSize: "0.85rem", color: "#64748b" }}>
            {authMode === "login" ? (
              <span>
                Need an account?{" "}
                <a onClick={() => setAuthMode("register")} style={{ color: "var(--brand-primary)", fontWeight: 700, cursor: "pointer" }}>
                  Register here
                </a>
              </span>
            ) : (
              <span>
                Already registered?{" "}
                <a onClick={() => setAuthMode("login")} style={{ color: "var(--brand-primary)", fontWeight: 700, cursor: "pointer" }}>
                  Sign in
                </a>
              </span>
            )}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="chat-wrapper animate-fade-in">
      <div className="chat-container">
        {/* Chat Header */}
        <div className="chat-header">
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <div style={{
              width: 32, height: 32, borderRadius: "50%", background: "var(--brand-gradient-subtle)",
              display: "flex", alignItems: "center", justifyContent: "center", color: "var(--brand-primary)"
            }}>
              <IconBalance size={18} color="var(--brand-primary)" />
            </div>
            <div>
              <h2 style={{ fontSize: "1.05rem", lineHeight: 1.2 }}>AI Governance Copilot</h2>
              <span style={{ fontSize: "0.75rem", color: "#64748b" }}>Grounding: DPDP Act, MeitY 7 Sutras, ISO 42001</span>
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
            {/* Segmented Sector Switcher */}
            <div className="sector-segmented-tabs">
              {SECTORS.map((s) => (
                <button
                  key={s}
                  onClick={() => setSector(s)}
                  className={`sector-tab ${sector === s ? "active" : ""}`}
                >
                  {s}
                </button>
              ))}
            </div>

            <button
              onClick={logout}
              style={{
                background: "transparent", border: "1px solid var(--border-subtle)",
                color: "#64748b", padding: "5px 12px", fontSize: "0.8rem", borderRadius: 6
              }}
            >
              Sign out
            </button>
          </div>
        </div>

        {/* Message Feed */}
        <div className="chat-messages">
          {messages.length === 0 ? (
            <div className="chat-empty-state">
              <div className="chat-empty-icon" style={{ display: "flex", alignItems: "center", justifyContent: "center" }}>
                <IconMessageSquare size={28} color="var(--brand-primary)" />
              </div>
              <h3 style={{ fontSize: "1.2rem", marginBottom: 8, color: "#0f172a" }}>
                How can I assist your {sector} governance posture?
              </h3>
              <p style={{ fontSize: "0.88rem", color: "#64748b", marginBottom: 20 }}>
                Ask regulatory questions, request control explanations, or explore compliance requirements.
              </p>
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8, justifyContent: "center" }}>
                {SUGGESTIONS.map((sug, i) => (
                  <button
                    key={i}
                    onClick={() => sendMessage(sug)}
                    className="btn-secondary"
                    style={{ fontSize: "0.8rem", padding: "6px 12px", borderRadius: 20 }}
                  >
                    {sug}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((m, index) => (
              <div
                key={index}
                className={m.role === "user" ? "chat-bubble-user" : "chat-bubble-agent"}
              >
                {m.role === "agent" && (
                  <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 8 }}>
                    <span style={{ fontSize: "0.75rem", fontWeight: 700, color: "var(--brand-primary)", textTransform: "uppercase" }}>
                      {sector} Advisor Agent
                    </span>
                  </div>
                )}

                <div style={{ whiteSpace: "pre-wrap" }}>{m.text}</div>

                {m.sources && m.sources.length > 0 && (
                  <div className="chat-citations">
                    <span style={{ fontSize: "0.72rem", color: "#64748b", marginRight: 4 }}>Sources:</span>
                    {m.sources.map((s, i) => (
                      <span key={i} className="citation-chip" style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
                        <IconFileText size={12} />
                        <span>{s.label || s.title || `Ref [${i + 1}]`}</span>
                      </span>
                    ))}
                  </div>
                )}

                {m.disclaimer && (
                  <div className="chat-disclaimer" style={{ display: "flex", alignItems: "center", gap: 6 }}>
                    <IconInfo size={14} color="#64748b" />
                    <span>{m.disclaimer}</span>
                  </div>
                )}
              </div>
            ))
          )}

          {/* Typing Indicator */}
          {isThinking && (
            <div className="chat-bubble-agent animate-fade-in" style={{ padding: "12px 18px" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <span style={{ fontSize: "0.82rem", color: "#64748b", fontStyle: "italic" }}>
                  {sector} Agent researching regulatory corpus...
                </span>
                <div className="typing-indicator">
                  <div className="typing-dot"></div>
                  <div className="typing-dot"></div>
                  <div className="typing-dot"></div>
                </div>
              </div>
            </div>
          )}

          <div ref={chatEndRef} />
        </div>

        {/* Input Bar */}
        <div className="chat-input-bar">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                sendMessage(input);
              }
            }}
            placeholder={`Ask a question on ${sector} AI governance (Press Enter to send)...`}
            disabled={isThinking}
          />
          <button
            onClick={() => sendMessage(input)}
            disabled={isThinking || !input.trim()}
            className="btn-gradient"
          >
            Send ↵
          </button>
        </div>
      </div>
    </div>
  );
}
