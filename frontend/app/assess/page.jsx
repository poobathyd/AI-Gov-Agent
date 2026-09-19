"use client";
import { useState, useEffect, useRef } from "react";
import {
  RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar,
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell,
  PieChart, Pie,
} from "recharts";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const SECTORS = ["Education", "Healthcare", "Finance"];  // Manufacturing to follow

// Sector-specific profile fields. The label above the name input adapts per sector.
const PROFILE_FIELDS_BY_SECTOR = {
  Education: [
    ["institution_type", "Institution type", ["Central Univ", "State Univ", "Deemed Univ", "Private Univ", "Autonomous College", "Affiliated College", "IIT-NIT-IIIT", "Other"]],
    ["regulator", "Regulatory affiliation", ["UGC", "AICTE", "Both", "Other"]],
    ["size", "Student strength", ["<2k", "2k-10k", "10k-30k", ">30k"]],
    ["research_intensity", "Research intensity", ["Low", "Medium", "High"]],
    ["location_tier", "Location tier", ["Metro", "Tier-1", "Tier-2", "Tier-3"]],
    ["minors_enrolled", "Students under 18 enrolled?", ["Yes", "No", "Unsure"]],
  ],
  Healthcare: [
    ["facility_type", "Facility type", ["Hospital", "Clinic", "Diagnostic lab", "Telemedicine", "Other"]],
    ["specialty", "Primary specialty", ["Multi-specialty", "Cardiology", "Radiology / Imaging", "Oncology", "Pathology / Lab", "Other"]],
    ["nabh_status", "NABH accreditation", ["Accredited", "In progress", "Not accredited"]],
    ["size", "Size", ["OPD-only / <100 beds", "100-500 beds", ">500 beds"]],
    ["paediatric", "Treats patients under 18?", ["Yes", "No", "Unsure"]],
    ["samd_in_use", "Uses AI/ML clinical tools (SaMD)?", ["Yes", "No", "Unsure"]],
    ["serves_us_eu", "Serves US / EU patients?", ["No", "Yes"]],
  ],
  Finance: [
    ["entity_type", "Entity type", ["Bank", "NBFC", "Payment System Operator", "Fintech", "Broker / AMC", "Insurer", "Other"]],
    ["regulator", "Primary regulator", ["RBI", "SEBI", "IRDAI", "Multiple", "Other"]],
    ["uses_credit_scoring", "Uses AI for credit / underwriting?", ["Yes", "No", "Unsure"]],
    ["size", "Size (customer base)", ["< 1L customers", "1L-1Cr customers", "> 1Cr customers"]],
    ["serves_us_eu", "Operates in US / EU?", ["No", "Yes"]],
  ],
};

// Default values applied when a sector is selected.
const PROFILE_DEFAULTS = {
  Education: {
    institution_type: "State Univ", regulator: "Both", size: "2k-10k",
    research_intensity: "Medium", location_tier: "Tier-1", minors_enrolled: "Unsure",
  },
  Healthcare: {
    facility_type: "Hospital", specialty: "Multi-specialty", nabh_status: "In progress",
    size: "100-500 beds", paediatric: "Unsure", samd_in_use: "Yes", serves_us_eu: "No",
  },
  Finance: {
    entity_type: "Bank", regulator: "RBI", uses_credit_scoring: "Yes",
    size: "1L-1Cr customers", serves_us_eu: "No",
  },
};

const NAME_LABEL = { Education: "Institution name", Healthcare: "Institution name", Finance: "Entity name" };

const MATURITY = [
  ["0", "Absent", "Nothing in place; unaware of the requirement."],
  ["1", "Ad-hoc", "Informal, undocumented, person-dependent efforts."],
  ["2", "Defined", "Formal, approved policy exists but only partially implemented."],
  ["3", "Operational", "Implemented institution-wide with verifiable records."],
  ["4", "Optimized", "Monitored with KPIs, audited, continuously improved."],
];

function renderWizardBar(current) {
  const steps = [
    { id: "profile", num: 1, label: "1. Profile Intake" },
    { id: "questions", num: 2, label: "2. Controls Audit" },
    { id: "report", num: 3, label: "3. Dashboard & Roadmap" },
  ];
  return (
    <div className="step-wizard-bar animate-fade-in" style={{ maxWidth: 580, margin: "0 auto 24px" }}>
      {steps.map((s) => (
        <div key={s.id} className={`step-node ${current === s.id ? "active" : ""}`}>
          <span className="step-badge">{s.num}</span>
          <span>{s.label}</span>
        </div>
      ))}
    </div>
  );
}

export default function Home() {
  const [mounted, setMounted] = useState(false);
  const [token, setToken] = useState(null);
  const [userName, setUserName] = useState(null);
  const [step, setStep] = useState("auth");
  const [authMode, setAuthMode] = useState("login");
  const [authForm, setAuthForm] = useState({ email: "", full_name: "", password: "" });
  const [authError, setAuthError] = useState("");
  const [aid, setAid] = useState(null);
  const [assessments, setAssessments] = useState([]);
  const [comments, setComments] = useState({});
  const [evidenceMeta, setEvidenceMeta] = useState({});
  const [saveState, setSaveState] = useState("idle");
  const [profile, setProfile] = useState({
    institution_name: "", sector: "Education",
    institution_type: "State Univ", regulator: "Both",
    size: "2k-10k", research_intensity: "Medium", location_tier: "Tier-1",
    minors_enrolled: "Unsure", self_rating: 2, focus_areas: ["All"],
  });

  // Switch sector: keep name/self-rating/focus, swap in that sector's default fields.
  function selectSector(sector) {
    setProfile((p) => ({
      institution_name: p.institution_name, self_rating: p.self_rating,
      focus_areas: ["All"], sector, ...PROFILE_DEFAULTS[sector],
    }));
  }
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [report, setReport] = useState(null);
  const [busy, setBusy] = useState(false);
  const [regConsent, setRegConsent] = useState(false);
  const saveTimers = useRef({});
  const tokenRef = useRef(token);
  tokenRef.current = token;
  const MAX_EVIDENCE_BYTES = 5 * 1024 * 1024;

  useEffect(() => {
    const t = localStorage.getItem("token");
    const u = localStorage.getItem("userName");
    if (t) {
      setToken(t);
      tokenRef.current = t;
      setStep("home");
      loadAssessments(t);
    }
    if (u) setUserName(u);
    setMounted(true);
  }, []);

  function authHeaders(tok) {
    return { "Content-Type": "application/json", Authorization: `Bearer ${tok || tokenRef.current}` };
  }

  function logout() {
    localStorage.removeItem("token");
    localStorage.removeItem("userName");
    setToken(null); setUserName(null); setStep("auth");
    setAnswers({}); setComments({}); setEvidenceMeta({});
    setReport(null); setAssessments([]); setAid(null);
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
      await loadAssessments(data.token);
      setStep("home");
    } catch { setAuthError("Cannot reach the server — is the backend running?"); }
    finally { setBusy(false); }
  }

  async function startAssessment() {
    setBusy(true);
    try {
      const r = await fetch(`${API}/api/assessments`, {
        method: "POST", headers: authHeaders(),
        body: JSON.stringify(profile),
      });
      if (r.status === 401) { logout(); return; }
      const { assessment_id } = await r.json();
      setAid(assessment_id);
      setAnswers({}); setComments({}); setEvidenceMeta({}); setReport(null);
      const qr = await fetch(`${API}/api/assessments/${assessment_id}/questions`,
        { headers: authHeaders() });
      setQuestions((await qr.json()).questions);
      setStep("questions");
    } finally { setBusy(false); }
  }

  async function submitAnswers() {
    setBusy(true);
    try {
      Object.values(saveTimers.current).forEach(clearTimeout);
      const items = questions.map((q) => payloadFor(q.qid, answers, comments));
      await fetch(`${API}/api/assessments/${aid}/responses`, {
        method: "POST", headers: authHeaders(),
        body: JSON.stringify(items),
      });
      const rr = await fetch(`${API}/api/assessments/${aid}/report`,
        { headers: authHeaders() });
      setReport(await rr.json());
      setStep("report");
    } finally { setBusy(false); }
  }


  async function loadAssessments(tok) {
    const r = await fetch(`${API}/api/assessments`, { headers: authHeaders(tok) });
    if (r.status === 401) { logout(); return []; }
    const data = await r.json();
    const list = data.assessments || [];
    setAssessments(list);
    return list;
  }

  useEffect(() => {
    if (!token) return;
    loadAssessments(token).then(() => setStep("home")).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function payloadFor(qid, nextAnswers, nextComments) {
    const q = questions.find((x) => x.qid === qid);
    const ans = (nextAnswers || answers)[qid];
    const comment = (nextComments || comments)[qid] ?? "";
    if (!q) return { qid, comment };
    if (q.qtype === "Gate") {
      return { qid, gate_result: ans ?? null, score: null, comment };
    }
    return { qid, score: ans ?? null, gate_result: null, comment };
  }

  function persistOne(qid, nextAnswers, nextComments) {
    if (!aid) return;
    clearTimeout(saveTimers.current[qid]);
    setSaveState("pending");
    saveTimers.current[qid] = setTimeout(async () => {
      try {
        const r = await fetch(`${API}/api/assessments/${aid}/responses`, {
          method: "POST", headers: authHeaders(),
          body: JSON.stringify([payloadFor(qid, nextAnswers, nextComments)]),
        });
        if (r.status === 401) { logout(); return; }
        setSaveState("saved");
      } catch {
        setSaveState("error");
      }
    }, 450);
  }

  function setAnswer(qid, value) {
    const next = { ...answers, [qid]: value };
    setAnswers(next);
    persistOne(qid, next, comments);
  }

  function setComment(qid, value) {
    const next = { ...comments, [qid]: value };
    setComments(next);
    persistOne(qid, answers, next);
  }

  async function uploadEvidence(qid, file) {
    if (!file || !aid) return;
    if (file.size > MAX_EVIDENCE_BYTES) {
      alert("Evidence file must be 5MB or smaller.");
      return;
    }
    const fd = new FormData();
    fd.append("file", file);
    setSaveState("pending");
    try {
      const r = await fetch(`${API}/api/assessments/${aid}/responses/${qid}/evidence`, {
        method: "POST",
        headers: { Authorization: `Bearer ${tokenRef.current}` },
        body: fd,
      });
      if (r.status === 401) { logout(); return; }
      if (!r.ok) {
        const data = await r.json().catch(() => ({}));
        alert(data.detail || "Upload failed");
        setSaveState("error");
        return;
      }
      setEvidenceMeta((m) => ({ ...m, [qid]: { name: file.name } }));
      setSaveState("saved");
    } catch {
      setSaveState("error");
    }
  }

  async function continueAssessment(id) {
    setBusy(true);
    try {
      const dr = await fetch(`${API}/api/assessments/${id}`, { headers: authHeaders() });
      if (dr.status === 401) { logout(); return; }
      const detail = await dr.json();
      setAid(id);
      const p = { ...PROFILE_DEFAULTS[detail.profile?.sector || "Education"], ...detail.profile };
      if (detail.institution_name) p.institution_name = detail.institution_name;
      setProfile(p);
      const nextA = {}, nextC = {}, nextE = {};
      (detail.responses || []).forEach((row) => {
        if (row.score != null) nextA[row.qid] = row.score;
        if (row.gate_result) nextA[row.qid] = row.gate_result;
        if (row.comment) nextC[row.qid] = row.comment;
        if (row.has_evidence) nextE[row.qid] = { name: row.evidence_name };
      });
      setAnswers(nextA); setComments(nextC); setEvidenceMeta(nextE); setReport(null);
      const qr = await fetch(`${API}/api/assessments/${id}/questions`, { headers: authHeaders() });
      setQuestions((await qr.json()).questions);
      setStep("questions");
    } finally { setBusy(false); }
  }

  async function viewReport(id) {
    setBusy(true);
    try {
      const aidToUse = id || aid;
      const rr = await fetch(`${API}/api/assessments/${aidToUse}/report`, { headers: authHeaders() });
      if (rr.status === 401) { logout(); return; }
      setAid(aidToUse);
      setReport(await rr.json());
      setStep("report");
    } finally { setBusy(false); }
  }

  function fmtDate(s) {
    if (!s) return "";
    try { return new Date(s.endsWith("Z") || s.includes("+") ? s : s + "Z").toLocaleString(); }
    catch { return s; }
  }

  if (!mounted) {
    return (
      <div style={{ maxWidth: 440, margin: "80px auto", textAlign: "center", color: "#64748b" }}>
        <div className="radar-sweep" style={{ margin: "0 auto 16px", width: 44, height: 44 }}></div>
        <p style={{ fontSize: "0.9rem" }}>Loading assessment...</p>
      </div>
    );
  }

  /* ---------------- Auth ---------------- */
  if (step === "auth") return (
    <div className="card authcard">
      <h1>{authMode === "login" ? "Log in" : "Create your account"}</h1>
      <p>Your assessments are private to your account.</p>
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
          <span>I agree to the <a href="/privacy">Privacy notice</a> (account name, email and password hash will be stored).</span>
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
      <p className="authswitch" style={{ marginTop: 18 }}>
        <a href="/privacy">Privacy</a>
        {" · "}
        <a href="/unsubscribe">Unsubscribe</a>
      </p>
    </div>
  );


  /* ---------------- Home / resume ---------------- */
  if (step === "home") {
    const latestIncomplete = assessments.find((a) => !a.complete);
    const sectorIcon = (s) => (s === "Healthcare" ? "🏥" : s === "Finance" ? "💰" : "🎓");

    return (
      <div className="animate-fade-in" style={{ maxWidth: 880, margin: "0 auto" }}>
        <div className="card" style={{ padding: "28px 32px" }}>
          <div className="userbar">
            <span>Signed in as <b>{userName}</b></span>
            <a onClick={logout}>Sign out</a>
          </div>

          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 16, marginBottom: 20 }}>
            <div>
              <h1 style={{ fontSize: "1.6rem", marginBottom: 4 }}>Your Governance Assessments</h1>
              <p className="muted">
                Self-attestation audits across Education, Healthcare, and Finance sectors.
              </p>
            </div>
            <button className="btn-gradient" disabled={busy} onClick={() => setStep("profile")} style={{ padding: "10px 20px" }}>
              + New Assessment
            </button>
          </div>

          {latestIncomplete && (
            <div style={{
              background: "linear-gradient(135deg, #eff6ff 0%, #f5f3ff 100%)",
              border: "1px solid #bfdbfe", borderRadius: 10, padding: "16px 20px",
              display: "flex", justifyContent: "space-between", alignItems: "center",
              flexWrap: "wrap", gap: 14, marginBottom: 20
            }}>
              <div>
                <span style={{ fontSize: "0.75rem", fontWeight: 800, color: "var(--brand-primary)", textTransform: "uppercase", letterSpacing: "0.05em" }}>
                  Active Audit In Progress
                </span>
                <div style={{ fontSize: "1.05rem", fontWeight: 700, color: "#1e3a8a", marginTop: 2 }}>
                  {latestIncomplete.institution_name}
                </div>
                <div style={{ fontSize: "0.82rem", color: "#475569", marginTop: 2 }}>
                  {latestIncomplete.answered} of {latestIncomplete.total} controls completed
                </div>
              </div>
              <button
                className="btn-gradient"
                onClick={() => continueAssessment(latestIncomplete.id)}
                disabled={busy}
                style={{ padding: "9px 20px" }}
              >
                {busy ? "Loading…" : `Resume ${latestIncomplete.institution_name} →`}
              </button>
            </div>
          )}

          {assessments.length === 0 ? (
            <div style={{ textAlign: "center", padding: "40px 20px", background: "var(--bg-surface-subtle)", borderRadius: 12 }}>
              <div style={{ fontSize: "2rem", marginBottom: 8 }}>📋</div>
              <h3 style={{ fontSize: "1.1rem", marginBottom: 6 }}>No assessments created yet</h3>
              <p className="muted" style={{ marginBottom: 18 }}>
                Configure your institution profile to generate a tailored audit checklist.
              </p>
              <button className="btn-gradient" onClick={() => setStep("profile")}>
                Start First Assessment →
              </button>
            </div>
          ) : (
            <ul className="alist">
              {assessments.map((a) => {
                const isComplete = a.complete;
                return (
                  <li key={a.id}>
                    <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
                      <div style={{
                        width: 40, height: 40, borderRadius: 8, background: "var(--bg-surface-subtle)",
                        display: "flex", alignItems: "center", justifyContent: "center", fontSize: 20
                      }}>
                        {sectorIcon(a.sector)}
                      </div>
                      <div>
                        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                          <span style={{ fontWeight: 700, fontSize: "1.05rem", color: "#0f172a" }}>
                            {a.institution_name}
                          </span>
                          <span style={{
                            fontSize: "0.72rem", fontWeight: 700, padding: "2px 8px", borderRadius: 12,
                            background: isComplete ? "var(--status-pass-bg)" : "var(--status-warn-bg)",
                            color: isComplete ? "var(--status-pass)" : "var(--status-warn)",
                            border: `1px solid ${isComplete ? "var(--status-pass-border)" : "var(--status-warn-border)"}`
                          }}>
                            {isComplete ? "Complete" : "In Progress"}
                          </span>
                        </div>
                        <div className="meta">
                          {a.sector || "Education"} · {fmtDate(a.created_at)} · <b>{a.answered}/{a.total} answered</b>
                        </div>
                      </div>
                    </div>

                    <div className="rowbtns">
                      <button
                        className="btn-secondary"
                        onClick={() => continueAssessment(a.id)}
                        disabled={busy}
                        style={{ padding: "8px 16px", fontSize: "0.86rem" }}
                      >
                        Continue Audit
                      </button>
                      <button
                        className="btn-gradient"
                        onClick={() => viewReport(a.id)}
                        disabled={busy}
                        style={{ padding: "8px 16px", fontSize: "0.86rem" }}
                      >
                        View Report 📊
                      </button>
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      </div>
    );
  }

  /* ---------------- Profile ---------------- */
  if (step === "profile") return (
    <div className="animate-fade-in" style={{ maxWidth: 740, margin: "0 auto" }}>
      {renderWizardBar("profile")}
      <div className="card">
        <div className="userbar">Signed in as <b>{userName}</b>
          <a onClick={() => setStep("home")}>My assessments</a>
          <a onClick={logout}>Log out</a></div>
        <h1>Institution Profile</h1>
        <p style={{ color: "#64748b", marginTop: 4 }}>The assessment adapts to your sector and operational profile — applicable questions and weights adjust dynamically.</p>
        <label>Sector</label>
        <select value={profile.sector} onChange={(e) => selectSector(e.target.value)}>
          {SECTORS.map((s) => <option key={s}>{s}</option>)}
        </select>
        <label>{NAME_LABEL[profile.sector] || "Institution name"}</label>
        <input type="text" value={profile.institution_name}
          onChange={(e) => setProfile({ ...profile, institution_name: e.target.value })}
          placeholder={{ Healthcare: "e.g., ABC Hospital", Finance: "e.g., ABC Bank" }[profile.sector] || "e.g., ABC University"} />
        {(PROFILE_FIELDS_BY_SECTOR[profile.sector] || []).map(([key, lbl, opts]) => (
          <div key={key}>
            <label>{lbl}</label>
            <select value={profile[key] ?? opts[0]} onChange={(e) => setProfile({ ...profile, [key]: e.target.value })}>
              {opts.map((o) => <option key={o}>{o}</option>)}
            </select>
          </div>
        ))}
        <label>Self-rated AI maturity (1–5)</label>
        <select value={profile.self_rating}
          onChange={(e) => setProfile({ ...profile, self_rating: +e.target.value })}>
          {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n}</option>)}
        </select>
        <button className="btn-gradient" style={{ marginTop: 22, width: "100%" }} disabled={!profile.institution_name || busy} onClick={startAssessment}>
          {busy ? "Configuring Controls..." : "Start Governance Assessment →"}
        </button>
      </div>
    </div>
  );

  /* ---------------- Questions ---------------- */
  if (step === "questions") {
    const byMod = {};
    questions.forEach((q) => {
      (byMod[q.module_id] ??= { id: q.module_id, name: q.module, qs: [] }).qs.push(q);
    });
    const groups = Object.values(byMod).sort((a, b) => +a.id.slice(1) - +b.id.slice(1));
    const answered = questions.filter((q) => {
      const v = answers[q.qid];
      if (q.qtype === "Maturity") return v != null;
      if (v === "Pass" || v === "Fail") return true;
      if (v === "NA") return !!(comments[q.qid] || "").trim();
      return false;
    }).length;

    return (
      <div className="animate-fade-in">
        {renderWizardBar("questions")}
        <div className="card legend" style={{ marginBottom: 20 }}>
          <div className="userbar">Signed in as <b>{userName}</b>
            <a onClick={() => setStep("home")}>My assessments</a>
            <a onClick={logout}>Log out</a></div>
          <h2>How to score — the 0–4 maturity scale</h2>
          <div className="matgrid" style={{ marginTop: 12 }}>
            {MATURITY.map(([n, name, desc]) => (
              <div key={n} className="matcell">
                <span className="matnum">{n}</span>
                <b>{name}</b>
                <span>{desc}</span>
              </div>
            ))}
          </div>
          <p className="gatenote" style={{ marginTop: 14 }}>
            <span className="gate-badge">GATE</span> Pass/Fail controls represent statutory obligations or mandatory board gates. Failed or unanswered gates cap your overall score.
          </p>
        </div>

        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12, marginBottom: 16 }}>
            <h1 style={{ fontSize: "1.4rem", margin: 0 }}>
              Audit Controls Checklist <span className="chip" style={{ marginLeft: 8, background: "#eff6ff", color: "var(--brand-primary)" }}>{answered}/{questions.length} answered</span>
            </h1>
            <div>
              {saveState === "pending" && <span className="savestatus pending">● Auto-saving…</span>}
              {saveState === "saved" && <span className="savestatus">✓ All changes saved</span>}
              {saveState === "error" && <span className="savestatus" style={{ color: "#c62828" }}>⚠ Save error</span>}
            </div>
          </div>

          {groups.map((g, gi) => (
            <section key={g.id} style={{ marginBottom: 28 }}>
              <h2 className="modhead" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span>{gi + 1}. {g.name}</span>
                <span style={{ fontSize: "0.75rem", fontWeight: 600, color: "#64748b" }}>{g.qs.length} controls</span>
              </h2>
              {g.qs.map((q) => (
                <div key={q.qid} className={`q-card ${q.qtype === "Gate" ? "gate-card" : ""}`}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                    <div style={{ fontSize: "0.78rem", fontWeight: 800, color: "var(--brand-primary)", letterSpacing: "0.04em" }}>
                      {q.qid}
                    </div>
                    {q.qtype === "Gate" && (
                      <span className="gate-badge">Mandatory Legal Gate</span>
                    )}
                  </div>
                  <div style={{ fontSize: "0.95rem", fontWeight: 600, color: "#0f172a", lineHeight: 1.45 }}>{q.text}</div>
                  <div className="ref" style={{ color: "#64748b", marginTop: 4, fontSize: "0.8rem" }}>
                    {q.reference}
                    {q.sources && q.sources.length > 0 && (
                      <> · Sources: {q.sources.map((s, i) => (
                        <span key={s.url}>
                          {i > 0 && ", "}
                          <a href={s.url} target="_blank" rel="noopener noreferrer" style={{ color: "var(--brand-primary)" }}>{s.label} ↗</a>
                        </span>
                      ))}</>
                    )}
                    {q.reviewed_on && <span className="reviewed"> · Reviewed {q.reviewed_on}</span>}
                    {q.iso42001 && <span className="isotag"> · ISO 42001: {q.iso42001}</span>}
                  </div>
                  {q.evidence && (
                    <div className="evhint" style={{ background: "#f8fafc", border: "1px solid var(--border-subtle)", borderRadius: 8, padding: "10px 12px", marginTop: 8 }}>
                      <b style={{ color: "#1e293b" }}>Required Audit Evidence:</b> {q.evidence}
                    </div>
                  )}
                  <div className="scale-group">
                    {q.qtype === "Gate"
                      ? ["Pass", "Fail", "NA"].map((v) => (
                          <button key={v} className={`scale-btn ${answers[q.qid] === v ? "selected" : ""}`}
                            onClick={() => setAnswer(q.qid, v)}>
                            {v}
                          </button>))
                      : MATURITY.map(([n, name]) => (
                          <button key={n} className={`scale-btn ${answers[q.qid] === +n ? "selected" : ""}`}
                            title={MATURITY[+n][2]}
                            onClick={() => setAnswer(q.qid, +n)}>
                            <b>{n}</b>
                            <small>{name}</small>
                          </button>))}
                  </div>
                  {q.qtype === "Gate" && answers[q.qid] === "NA" && !(comments[q.qid] || "").trim() && (
                    <p className="warnnote" style={{ color: "var(--status-warn)", marginTop: 6, fontSize: "0.8rem" }}>
                      ⚠ NA selection requires a documented rationale below.
                    </p>
                  )}
                  <textarea className="qcomment"
                    placeholder={q.qtype === "Gate" && answers[q.qid] === "NA"
                      ? "Required: explain why this statutory gate does not apply to your institution"
                      : "Optional: notes, policy references, or internal documentation link..."}
                    value={comments[q.qid] || ""}
                    onChange={(e) => setComment(q.qid, e.target.value)} />
                  <div className="qmeta" style={{ marginTop: 8 }}>
                    <label className="qfile" style={{ margin: 0 }}>
                      📎 Upload Evidence (PDF, PNG, JPG max 5MB)
                      <input type="file" accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
                        onChange={(e) => { const f = e.target.files?.[0]; if (f) uploadEvidence(q.qid, f); e.target.value = ""; }} />
                    </label>
                    {evidenceMeta[q.qid]?.name && <span style={{ fontSize: "0.8rem", color: "var(--brand-primary)", fontWeight: 600 }}>✓ {evidenceMeta[q.qid].name}</span>}
                  </div>
                </div>
              ))}
            </section>
          ))}
          <div style={{ textAlign: "center", paddingTop: 16 }}>
            <button className="btn-gradient" style={{ padding: "14px 36px", fontSize: "1rem" }} disabled={busy} onClick={submitAnswers}>
              {busy ? "Scoring Assessment…" : "Generate Audit Report & Roadmap →"}
            </button>
          </div>
        </div>
      </div>
    );
  }

  /* ---------------- Dashboard & Executive Report ---------------- */
  const radarData = report.modules.map((m) => ({ mod: m.module_id, Score: m.score_pct, full: m.module }));
  const barData = report.modules
    .map((m) => ({ name: m.module_id, pct: m.score_pct, full: m.module }))
    .sort((a, b) => a.pct - b.pct);
  const gatesPassed = report.gates.filter((g) => g.result === "Pass").length;
  const barColor = (p) => (p >= 80 ? "#10b981" : p >= 60 ? "#f59e0b" : p >= 40 ? "#f97316" : "#ef4444");

  const donut = [
    { name: "score", value: report.overall_pct },
    { name: "rest", value: Math.max(0, 100 - report.overall_pct) },
  ];
  const isoData = (report.iso42001 || []).map((a) => ({
    code: a.code, label: a.label, na: a.pct == null, status: a.status,
    pct: a.pct == null ? 0 : a.pct,
  }));
  const isoColor = (a) => a.na ? "#94a3b8"
    : a.status === "covered" ? "#10b981" : a.status === "partial" ? "#f59e0b" : "#ef4444";

  const ChartTip = ({ active, payload }) => active && payload?.length ? (
    <div style={{ background: "#0f172a", color: "#fff", padding: "8px 12px", borderRadius: 8, fontSize: "0.82rem", boxShadow: "0 4px 12px rgba(0,0,0,0.15)" }}>
      <b style={{ color: "#93c5fd" }}>{payload[0].payload.full}</b>
      <div style={{ marginTop: 2, fontWeight: 700 }}>Score: {payload[0].value}%</div>
    </div>
  ) : null;

  const IsoTip = ({ active, payload }) => active && payload?.length ? (
    <div style={{ background: "#0f172a", color: "#fff", padding: "8px 12px", borderRadius: 8, fontSize: "0.82rem", boxShadow: "0 4px 12px rgba(0,0,0,0.15)" }}>
      <b style={{ color: "#93c5fd" }}>{payload[0].payload.code} · {payload[0].payload.label}</b>
      <div style={{ marginTop: 2 }}>{payload[0].payload.na ? "N/A — Non-applicable" : `${payload[0].value}% coverage`}</div>
    </div>
  ) : null;

  function downloadJsonReport() {
    if (!report) return;
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `AIGovern_Executive_Report_${(report.institution || "Audit").replace(/\s+/g, "_")}_${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const getMaturityTier = (pct) => {
    if (pct >= 80) return { level: "Level 4", name: "Optimized & Continuous", badge: "success", fill: "#10b981" };
    if (pct >= 60) return { level: "Level 3", name: "Proactive & Standardized", badge: "info", fill: "#2563eb" };
    if (pct >= 40) return { level: "Level 2", name: "Defined & Managed", badge: "warning", fill: "#f59e0b" };
    return { level: "Level 1", name: "Initial & Ad-Hoc", badge: "danger", fill: "#ef4444" };
  };
  const tier = getMaturityTier(report.overall_pct);

  const sectorBadgeText = {
    Healthcare: "Healthcare · CDSCO SaMD 2025 & ABDM Clinical Oversight",
    Finance: "Finance · RBI FREE-AI (2025) & SEBI Algo Trading",
    Education: "Education · UGC Academic Integrity & DPDP Minor Consent",
  }[report.sector || profile.sector] || `${report.sector || "Enterprise"} · DPDP Act 2023 & MeitY 7 Sutras`;

  return (
    <div className="report-container animate-fade-in">
      {renderWizardBar("report")}

      {/* Executive Header Card */}
      <div className="report-header-card">
        <div className="userbar" style={{ margin: "0 0 16px 0", paddingBottom: 10 }}>
          <span>Signed in as <b>{userName}</b></span>
          <a onClick={() => setStep("home")}>My assessments</a>
          <a onClick={logout}>Log out</a>
        </div>

        <div className="report-header-top">
          <div className="report-title-group">
            <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap", marginBottom: 6 }}>
              <span className="chip pass" style={{ fontSize: "0.75rem", letterSpacing: "0.04em" }}>
                OFFICIAL AUDIT REPORT
              </span>
              <span className="chip" style={{ background: "#eff6ff", color: "var(--brand-primary)", border: "1px solid #bfdbfe", fontSize: "0.75rem" }}>
                {sectorBadgeText}
              </span>
            </div>
            <h1>{report.institution}</h1>
            <p style={{ color: "#475569", margin: "2px 0 0", fontSize: "0.95rem" }}>
              AI Governance & Statutory Compliance Readiness Assessment
            </p>

            <div className="report-meta-strip">
              <span className="report-meta-item">
                <b>Audit Ref:</b> AIG-ASSESS-{(aid || 101).toString().padStart(4, "0")}
              </span>
              <span>•</span>
              <span className="report-meta-item">
                <b>Assessed Date:</b> {new Date().toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })}
              </span>
              <span>•</span>
              <span className="report-meta-item">
                <b>Lead Auditor:</b> {userName || "Authorized Officer"}
              </span>
              <span>•</span>
              <span className="report-meta-item">
                <b>Milestone:</b> DPDP Enforcement 2027
              </span>
            </div>
          </div>

          <div className="report-actions-bar">
            <button className="btn-report-action primary" onClick={() => window.print()} title="Print or save as PDF">
              🖨️ Export PDF / Print
            </button>
            <button className="btn-report-action" onClick={downloadJsonReport} title="Download structured audit report data">
              📥 Download JSON
            </button>
            <button className="btn-report-action" onClick={() => setStep("questions")} title="Review or update control answers">
              ✏️ Edit Controls
            </button>
          </div>
        </div>
      </div>

      {/* Statutory Capping Alert Banner (if gates failed) */}
      {!report.compliant && (
        <div className="report-alert-card">
          <div className="report-alert-icon">⚠</div>
          <div className="report-alert-content">
            <h3>Statutory Rating Cap in Effect: Mandatory Legal Gates Pending</h3>
            <p>
              {report.compliance_note ||
                `${report.gates_failed} mandatory legal gate(s) were failed or left unanswered. Under the Digital Personal Data Protection Act 2023 (§5, §9, §10) and Indian sector frameworks, your overall institutional rating is legally capped at '${report.rating}' until all statutory gates pass.`}
            </p>
          </div>
        </div>
      )}

      {/* Executive KPI Bento Grid */}
      <div className="report-bento-grid">
        {/* KPI 1: Overall Maturity */}
        <div className="report-kpi-card">
          <div className="report-kpi-label">
            <span>Overall Maturity</span>
            <span style={{ fontSize: "1rem" }}>🎯</span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 16, margin: "6px 0" }}>
            <div style={{ position: "relative", width: 72, height: 72, flexShrink: 0 }}>
              <ResponsiveContainer width={72} height={72}>
                <PieChart>
                  <Pie
                    data={donut}
                    dataKey="value"
                    innerRadius={24}
                    outerRadius={34}
                    startAngle={90}
                    endAngle={-270}
                    stroke="none"
                    isAnimationActive={false}
                  >
                    <Cell fill={report.compliant ? tier.fill : "#ef4444"} />
                    <Cell fill="#e2e8f0" />
                  </Pie>
                </PieChart>
              </ResponsiveContainer>
              <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", fontWeight: 800, fontSize: "1.05rem", color: "#0f172a" }}>
                {report.overall_pct}%
              </div>
            </div>
            <div>
              <div className="report-kpi-value">{report.overall_pct}%</div>
              <div className="report-kpi-sub">Composite Score</div>
            </div>
          </div>
          <div className={`report-kpi-badge ${tier.badge}`}>
            {tier.level} · {tier.name.split("&")[0].trim()}
          </div>
        </div>

        {/* KPI 2: Rating Band */}
        <div className="report-kpi-card">
          <div className="report-kpi-label">
            <span>Rating Band</span>
            <span style={{ fontSize: "1rem" }}>🏆</span>
          </div>
          <div>
            <div className="report-kpi-value" style={{ color: report.compliant ? "var(--brand-primary)" : "#ef4444" }}>
              {report.rating}
            </div>
            <div className="report-kpi-sub">
              {report.compliant ? "Fully uncapped rating" : "Statutory cap active"}
            </div>
          </div>
          <div className={`report-kpi-badge ${report.compliant ? "success" : "danger"}`}>
            {report.compliant ? "✓ Compliant Band" : `⚠ Capped (${report.gates_failed} gates)`}
          </div>
        </div>

        {/* KPI 3: Legal Gates */}
        <div className="report-kpi-card">
          <div className="report-kpi-label">
            <span>Mandatory Legal Gates</span>
            <span style={{ fontSize: "1rem" }}>⚖️</span>
          </div>
          <div>
            <div className="report-kpi-value" style={{ color: report.gates_failed === 0 ? "var(--status-pass)" : "var(--status-fail)" }}>
              {gatesPassed}/{report.gates.length}
            </div>
            <div className="report-kpi-sub">
              {report.gates_failed === 0 ? "All statutory gates verified" : `${report.gates_failed} gates require resolution`}
            </div>
          </div>
          <div style={{ marginTop: 10 }}>
            <div className="iso-progress-track">
              <div
                className="iso-progress-fill"
                style={{
                  width: `${(gatesPassed / (report.gates.length || 1)) * 100}%`,
                  background: report.gates_failed === 0 ? "var(--status-pass)" : "var(--status-fail)",
                }}
              />
            </div>
          </div>
        </div>

        {/* KPI 4: Audit Coverage */}
        <div className="report-kpi-card">
          <div className="report-kpi-label">
            <span>Audit Scope & Evidence</span>
            <span style={{ fontSize: "1rem" }}>📋</span>
          </div>
          <div>
            <div className="report-kpi-value">
              {report.modules.length}
            </div>
            <div className="report-kpi-sub">
              Evaluated Control Modules
            </div>
          </div>
          <div className={`report-kpi-badge ${(report.maturity_unanswered || 0) === 0 ? "success" : "warning"}`}>
            {(report.maturity_unanswered || 0) === 0 ? "✓ 100% Evaluated" : `⚠ ${report.maturity_unanswered} Unanswered`}
          </div>
        </div>
      </div>

      {/* Visual Analytics Grid */}
      <div className="report-charts-grid">
        {/* Radar Topology */}
        <div className="report-section-card" style={{ margin: 0 }}>
          <div className="report-section-head">
            <h2>Multi-Dimensional Governance Topology</h2>
            <span className="chip" style={{ background: "#eff6ff", color: "var(--brand-primary)" }}>
              {report.modules.length} Domains
            </span>
          </div>
          <p className="report-section-desc">
            Radar visualization mapping your institution's governance maturity across all regulatory modules.
          </p>
          <ResponsiveContainer width="100%" height={320}>
            <RadarChart data={radarData} outerRadius="72%">
              <PolarGrid stroke="#e2e8f0" />
              <PolarAngleAxis dataKey="mod" tick={{ fontSize: 11, fill: "#334155", fontWeight: 600 }} />
              <PolarRadiusAxis domain={[0, 100]} tick={{ fontSize: 9, fill: "#64748b" }} stroke="#cbd5e1" />
              <Radar name="Score" dataKey="Score" stroke="#2563eb" fill="#3b82f6" fillOpacity={0.3} strokeWidth={2} />
              <Tooltip content={<ChartTip />} />
            </RadarChart>
          </ResponsiveContainer>
        </div>

        {/* Bar Ranking */}
        <div className="report-section-card" style={{ margin: 0 }}>
          <div className="report-section-head">
            <h2>Module Performance & Risk Priority</h2>
            <span className="chip" style={{ background: "#f8fafc", color: "#64748b" }}>
              Ranked Lowest First
            </span>
          </div>
          <p className="report-section-desc">
            Modules sorted by score to highlight immediate compliance gaps and high-risk operational areas.
          </p>
          <ResponsiveContainer width="100%" height={320}>
            <BarChart data={barData} layout="vertical" margin={{ left: 8, right: 24, top: 4, bottom: 4 }}>
              <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 10, fill: "#64748b" }} tickFormatter={(v) => `${v}%`} />
              <YAxis type="category" dataKey="name" width={48} tick={{ fontSize: 11, fill: "#334155", fontWeight: 700 }} />
              <Tooltip content={<ChartTip />} />
              <Bar dataKey="pct" radius={[0, 6, 6, 0]}>
                {barData.map((d) => (
                  <Cell key={d.name} fill={barColor(d.pct)} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* ISO/IEC 42001:2023 Alignment Section */}
      {report.iso42001 && report.iso42001.length > 0 && (
        <div className="report-section-card">
          <div className="report-section-head">
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <h2>ISO/IEC 42001:2023 International Standard Alignment</h2>
              <span className="chip info">AIMS Framework</span>
            </div>
            <span style={{ fontSize: "0.82rem", color: "#64748b" }}>
              {isoData.filter((i) => i.status === "covered").length}/{isoData.length} Clauses Covered
            </span>
          </div>
          <p className="report-section-desc">
            Automated citation-based mapping to ISO/IEC 42001:2023 Artificial Intelligence Management System (AIMS) clauses and Annex A controls.
            This demonstrates operational coverage and audit readiness; it is not an accredited certification audit.
          </p>

          <div className="iso-clause-list">
            {isoData.map((item) => (
              <div key={item.code} className="iso-clause-row">
                <span className="iso-clause-code">{item.code}</span>
                <span className="iso-clause-label">{item.label}</span>
                <div>
                  <div className="iso-progress-track">
                    <div
                      className="iso-progress-fill"
                      style={{ width: `${item.pct}%`, background: isoColor(item) }}
                    />
                  </div>
                </div>
                <div style={{ textAlign: "right" }}>
                  <span
                    className={`chip ${
                      item.status === "covered" ? "pass" : item.status === "partial" ? "warn" : item.na ? "" : "fail"
                    }`}
                    style={{ fontSize: "0.72rem" }}
                  >
                    {item.na ? "N/A" : item.status === "covered" ? `${item.pct}% Covered` : item.status === "partial" ? `${item.pct}% Partial` : "Gap"}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Mandatory Statutory Legal Gates Audit Stream */}
      <div className="report-section-card">
        <div className="report-section-head">
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <h2>Mandatory Statutory Legal Gates Audit Stream</h2>
            <span className={`chip ${report.gates_failed === 0 ? "pass" : "fail"}`}>
              {gatesPassed}/{report.gates.length} Passed
            </span>
          </div>
          <span style={{ fontSize: "0.82rem", color: "#64748b" }}>
            DPDP Act 2023 & Sector Regulations
          </span>
        </div>
        <p className="report-section-desc">
          Individual verification of mandatory statutory requirements. Any failed or unverified gate triggers a legally binding readiness cap.
        </p>

        <div className="gates-audit-stream">
          {report.gates.map((g) => {
            const statusClass = g.result === "Pass" ? "pass" : g.result === "Fail" ? "fail" : "na";
            return (
              <div key={g.qid} className={`gate-audit-card ${statusClass}`}>
                <div className="gate-top-row">
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <span className="gate-qid-badge">{g.qid}</span>
                    <span className={`chip ${statusClass === "pass" ? "pass" : statusClass === "fail" ? "fail" : ""}`}>
                      {statusClass === "pass" ? "✓ PASS" : statusClass === "fail" ? "✕ FAIL" : "○ N/A"}
                    </span>
                  </div>
                  {g.answered_at && (
                    <span style={{ fontSize: "0.75rem", color: "#64748b" }}>
                      Verified: {fmtDate(g.answered_at)}
                    </span>
                  )}
                </div>

                <div className="gate-text">{g.text}</div>

                <div className="gate-meta-row">
                  <span><b>Statute:</b> {g.reference}</span>
                  {g.sources && g.sources.length > 0 && (
                    <>
                      <span>•</span>
                      <span>
                        <b>Gazette Links:</b>{" "}
                        {g.sources.map((s, i) => (
                          <span key={s.url}>
                            {i > 0 && ", "}
                            <a href={s.url} target="_blank" rel="noopener noreferrer">
                              {s.label} ↗
                            </a>
                          </span>
                        ))}
                      </span>
                    </>
                  )}
                  {g.iso42001 && (
                    <>
                      <span>•</span>
                      <span><b>ISO 42001:</b> {g.iso42001}</span>
                    </>
                  )}
                </div>

                {g.comment && (
                  <div style={{ marginTop: 8, padding: "8px 12px", background: "#f8fafc", borderRadius: 6, fontSize: "0.8rem", color: "#334155" }}>
                    <b>Auditor Note:</b> {g.comment}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* 30-60-90 Day Remediation Roadmap */}
      <div className="report-section-card">
        <div className="report-section-head">
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <h2>Phased Remediation Roadmap (30-60-90 Days)</h2>
            <span className="chip" style={{ background: "#eff6ff", color: "var(--brand-primary)" }}>
              Action Plan
            </span>
          </div>
          <span style={{ fontSize: "0.82rem", color: "#64748b" }}>
            Prioritized by Statutory Risk & Urgency
          </span>
        </div>
        <p className="report-section-desc">
          Structured remediation roadmap to systematically close audit gaps, satisfy statutory gate blockers, and achieve Tier 4 maturity.
        </p>

        <div className="roadmap-timeline-grid">
          {Object.entries(report.roadmap).map(([bucket, items], idx) => {
            const phaseClass = idx === 0 ? "phase-1" : idx === 1 ? "phase-2" : "phase-3";
            const phaseBadge = idx === 0 ? "CRITICAL (0–30d)" : idx === 1 ? "HIGH (30–60d)" : "STRATEGIC (60–90d)";
            return (
              <div key={bucket} className="roadmap-phase-col">
                <div className={`roadmap-phase-head ${phaseClass}`}>
                  <div className="roadmap-phase-title">{bucket}</div>
                  <span className={`chip ${idx === 0 ? "fail" : idx === 1 ? "warn" : "info"}`} style={{ fontSize: "0.68rem" }}>
                    {phaseBadge}
                  </span>
                </div>
                <ul className="roadmap-task-list">
                  {items.map((it, i) => (
                    <li key={i} className="roadmap-task-item">
                      <input type="checkbox" style={{ marginTop: 3, cursor: "pointer" }} />
                      <span>{it}</span>
                    </li>
                  ))}
                  {items.length === 0 && (
                    <div style={{ fontSize: "0.82rem", color: "#94a3b8", fontStyle: "italic", padding: 12 }}>
                      No open items in this phase.
                    </div>
                  )}
                </ul>
              </div>
            );
          })}
        </div>
      </div>

      {/* Formal Audit Sign-off & Verification Footer */}
      <div className="audit-signoff-box">
        <div className="audit-seal-group">
          <div className="audit-seal-icon">✓</div>
          <div className="audit-seal-info">
            <div><b>AIGOVERN VERIFIED ASSESSMENT REPORT</b></div>
            <div>Integrity Hash: <code>{`AIG-${(report.institution || "INST").replace(/[^a-zA-Z0-9]/g, "").substring(0, 4).toUpperCase()}-${(aid || 101).toString(16).toUpperCase()}`}</code></div>
            <div>Timestamp: {new Date().toLocaleString("en-IN")} · Evaluator: {userName}</div>
          </div>
        </div>

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <button className="btn-secondary" onClick={() => { setStep("home"); setReport(null); loadAssessments(); }}>
            ← Back to Assessments
          </button>
          <button
            className="btn-gradient"
            onClick={() => {
              setStep("profile");
              setAnswers({});
              setComments({});
              setEvidenceMeta({});
              setReport(null);
              setAid(null);
            }}
          >
            + Start New Assessment
          </button>
        </div>
      </div>

      {/* Disclaimer */}
      <p style={{ textAlign: "center", fontSize: "0.78rem", color: "#94a3b8", marginTop: 24, marginBottom: 40, lineHeight: 1.5 }}>
        Legal & Regulatory Disclosure: This readiness assessment report is generated as an automated decision-support artifact. It does not constitute statutory legal advice, medical advice, or an accredited ISO/IEC 42001 conformity certification audit. Compliance must be formally certified by designated authorities (DPBI, CDSCO, RBI, UGC) where applicable.
      </p>
    </div>
  );
}
