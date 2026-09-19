"use client";
import { useState, useEffect, useRef } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const SECTORS = ["Education", "Healthcare", "Finance", "General"];
const SUGGESTIONS = [
  "Explain DPDP Act 2023",
  "What controls apply to my sector?",
  "Gap analysis for my assessment",
  "Latest regulatory updates"
];

export default function ChatPage() {
  const [token, setToken] = useState(
    typeof window !== "undefined" ? localStorage.getItem("token") : null
  );
  const [userName, setUserName] = useState(
    typeof window !== "undefined" ? localStorage.getItem("userName") : null
  );
  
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

  async function submitAuth() {
    if (authMode === "register" && !regConsent) {
      setAuthError("Please agree to the privacy notice to create an account.");
      return;
    }
    setBusy(true); setAuthError("");
    try {
      const path = authMode === "login" ? "login" : "register";
      const body = authMode === "login"
        ? { email: authForm.email, password: authForm.password }
        : authForm;
      const r = await fetch(`${API}/api/auth/${path}`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await r.json();
      if (!r.ok) { setAuthError(data.detail || "Something went wrong"); return; }
      localStorage.setItem("token", data.token);
      localStorage.setItem("userName", data.full_name);
      setToken(data.token); setUserName(data.full_name);
    } catch { setAuthError("Cannot reach the server — is the backend running?"); }
    finally { setBusy(false); }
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

      if (r.status === 401) { logout(); return; }
      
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
        text: "Sorry, I encountered an error. Please try again.",
        isError: true
      }]);
    } finally {
      setIsThinking(false);
    }
  }

  function handleKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage(input);
    }
  }

  // Formatting response text simple way
  function formatText(text) {
    return text.split('\n').map((line, i) => (
      <p key={i}>{line}</p>
    ));
  }

  if (!token) {
    return (
      <div className="card authcard">
        <h1>{authMode === "login" ? "Log in" : "Create your account"}</h1>
        <p>Log in to access the Governance Copilot.</p>
        {authMode === "register" && (<>
          <label>Full name</label>
          <input type="text" value={authForm.full_name}
            onChange={(e) => setAuthForm({ ...authForm, full_name: e.target.value })} />
        </>)}
        <label>Email</label>
        <input type="text" value={authForm.email}
          onChange={(e) => setAuthForm({ ...authForm, email: e.target.value })} />
        <label>Password {authMode === "register" && <small>(min 8 characters)</small>}</label>
        <input type="password" value={authForm.password}
          onChange={(e) => setAuthForm({ ...authForm, password: e.target.value })}
          onKeyDown={(e) => e.key === "Enter" && submitAuth()} />
        {authMode === "register" && (
          <label className="consentrow">
            <input type="checkbox" checked={regConsent}
              onChange={(e) => setRegConsent(e.target.checked)} required />
            <span>I agree to the <a href="/privacy">Privacy notice</a>.</span>
          </label>
        )}
        {authError && <p className="autherr">{authError}</p>}
        <button disabled={busy || !authForm.email || !authForm.password || (authMode === "register" && !regConsent)}
          onClick={submitAuth}>
          {busy ? "Please wait…" : authMode === "login" ? "Log in" : "Register"}
        </button>
        <p className="authswitch">
          {authMode === "login" ? "No account yet? " : "Already registered? "}
          <a onClick={() => { setAuthMode(authMode === "login" ? "register" : "login"); setAuthError(""); }}>
            {authMode === "login" ? "Create one" : "Log in"}
          </a>
        </p>
      </div>
    );
  }

  return (
    <div className="chat-container">
      <div className="chat-header">
        <h2>Governance Copilot</h2>
        <div style={{ display: "flex", gap: "12px", alignItems: "center" }}>
          <select value={sector} onChange={(e) => setSector(e.target.value)}>
            {SECTORS.map((s) => <option key={s} value={s}>{s} Sector</option>)}
          </select>
          <div className="userbar" style={{ margin: 0 }}>
            <span>{userName}</span>
            <a onClick={logout}>Log out</a>
          </div>
        </div>
      </div>
      
      <div className="chat-messages">
        {messages.length === 0 && (
          <div style={{ textAlign: "center", color: "#5a6472", marginTop: "40px" }}>
            <h3 style={{ fontSize: "1.2rem", color: "#1f3864", marginBottom: "8px" }}>Welcome to AI Governance Copilot</h3>
            <p>Ask questions about compliance, frameworks, or your sector.</p>
          </div>
        )}
        
        {messages.map((m, i) => (
          <div key={i} className={m.role === "user" ? "chat-bubble-user" : "chat-bubble-agent"}
               style={m.isError ? { border: "1px solid #c62828", background: "#fbdfe3", color: "#c62828" } : {}}>
            {m.role === "user" ? (
              m.text
            ) : (
              <>
                <div>{formatText(m.text)}</div>
                {m.sources && m.sources.length > 0 && (
                  <div style={{ marginTop: "12px" }}>
                    <strong style={{ fontSize: "0.8rem", color: "#556" }}>Sources: </strong>
                    {m.sources.map((s, idx) => (
                      <a key={idx} href={s.url || "#"} target="_blank" rel="noopener noreferrer" className="source-citation">
                        {s.title || s.label || s} ↗
                      </a>
                    ))}
                  </div>
                )}
                {m.disclaimer && (
                  <div className="chat-disclaimer">{m.disclaimer}</div>
                )}
              </>
            )}
          </div>
        ))}
        {isThinking && (
          <div className="thinking-indicator">Thinking...</div>
        )}
        <div ref={chatEndRef} />
      </div>

      {messages.length === 0 && !isThinking && (
        <div className="ai-suggestion-panel">
          {SUGGESTIONS.map(s => (
            <button key={s} onClick={() => sendMessage(s)}>{s}</button>
          ))}
        </div>
      )}

      <div className="chat-input">
        <input 
          type="text" 
          placeholder="Ask about AI governance, regulations, or controls..." 
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={isThinking}
        />
        <button onClick={() => sendMessage(input)} disabled={isThinking || !input.trim()}>
          Send
        </button>
      </div>
    </div>
  );
}
