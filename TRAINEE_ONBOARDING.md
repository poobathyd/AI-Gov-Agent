# AIGovern — Trainee Onboarding Handbook

**Product:** AIGovern, India-first multi-sector AI-governance self-assessment  
**Repo:** https://github.com/poobathyd/ai-gov-edu (private)  
**Local path:** `D:\Projects\ai-gov-edu`  
**Handbook date:** 30 August 2026  
**Written against branch:** `catalog-legal-cleanup` (`972518e`)  
**Audience:** a new project trainee

If `README.md` disagrees with this document, trust this document and the code. The README still describes an older education-only 54-control build.

---

## 1. What this product is (and is not)

AIGovern is a **local MVP SaaS** for organisations that want a structured first look at AI governance. It is India-first (DPDP Act 2023, MeitY guidelines, sector regulators) with overlays for ISO/IEC 42001, NIST AI RMF, OECD AI Principles, and the EU AI Act.

Two products share one backend:

1. **Free public-site scan** (no login). Heuristic check of *publicly visible HTML* (privacy language, cookie banners, AI-use disclosure, grievance contact). It is **not** a DPDP compliance finding.
2. **Full self-assessment** (login required). Profile-driven questionnaire across Education, Healthcare, and Finance. Mix of legal/policy **gates** (Pass / Fail / NA) and **0-4 maturity** items, then a dashboard, ISO coverage bars, and a remediation roadmap.

**It is:** a decision-support / pre-audit self-attestation tool.

**It is not:** an ISO/IEC 42001 certification audit, legal advice, an always-on AI management system (no AI system registry, no risk register, no real Statement of Applicability), or a live AI/LLM product. Scoring is arithmetic. The scanner is regex over HTML. There is no model inference in this repo.

Never write UI copy, PDFs, or emails that say the user is "certified", "DPDP ready", or that a scan applied "the laws that apply to you" as a legal verdict.

## 2. Who it is for

| Sector | Typical assessee | Subsectors (additive question packs) |
|---|---|---|
| Education | Higher-education institution | University, College |
| Healthcare | Facility | Hospital, Clinic, Diagnostic lab, Telemedicine |
| Finance | Regulated entity | Bank, NBFC/Fintech lending, Payments, Markets, Insurance |

Manufacturing is planned in `MULTI_SECTOR_PLAN.md` and **not implemented**. Do not add it to the sector dropdown until there is a seed pack (N1-N10).

## 3. Architecture

```mermaid
flowchart LR
  subgraph client [Browser]
    Scan["/  Free scan"]
    Assess["/assess  Wizard + dashboard"]
    Legal["/privacy  /unsubscribe"]
  end
  subgraph next [Next.js 14 :3000]
    AppRouter["App Router"]
  end
  subgraph api [FastAPI :8000]
    ScanAPI["/api/scan"]
    AuthAPI["/api/auth"]
    AssessAPI["/api/assessments"]
    Mail["mailer.py"]
  end
  subgraph data [Local data]
    SQLite["SQLite aigov.db"]
    Uploads["backend/uploads"]
    JSON["seed_data JSON"]
  end
  Scan --> AppRouter
  Assess --> AppRouter
  Legal --> AppRouter
  AppRouter -->|"REST JSON, JWT"| api
  ScanAPI --> SQLite
  AuthAPI --> SQLite
  AssessAPI --> SQLite
  AssessAPI --> Uploads
  Mail --> SQLite
  JSON -->|"seed.py upsert"| SQLite
```

| Layer | Choice | Notes |
|---|---|---|
| Frontend | Next.js 14 App Router, React 18, Recharts | Four routes. No Redux. No component library. |
| Backend | FastAPI 0.2.0, Pydantic v2, Uvicorn | CORS allowlist: `http://localhost:3000` only. |
| DB | SQLite `backend/aigov.db` | Optional Postgres via `docker-compose.yml` (not required). |
| Auth | PBKDF2-HMAC-SHA256 + JWT HS256 | 12-hour tokens in `localStorage` (`token`). |
| PDF | reportlab | Scan PDF only. Full assessment is JSON + on-screen dashboard. |
| Email | smtplib / Brevo SMTP | Lead magnet. Dev fallback: `backend/sent_reports/`. |

Frontend API base: `process.env.NEXT_PUBLIC_API_URL` or `http://localhost:8000`.

---

## 4. Specifications the trainee must internalise

### 4.1 Question types

| Type | UI | Scoring |
|---|---|---|
| **Gate** | Pass / Fail / NA | NA requires a written comment. NA without comment = Unanswered = failed. |
| **Maturity** | 0 Absent, 1 Ad-hoc, 2 Defined, 3 Operational, 4 Optimized | No NA. Unanswered counts as 0 and stays in the denominator. |

Question `weight` is 1 / 2 / 3 (importance), not the 0-4 scale.

### 4.2 Compliance and rating (non-gameable)

Implemented in `backend/scoring.py`:

- `compliant` is gates-only, not overall percent.
- `compliant` is true only if: no Fail, no Unanswered, and (at least one Pass or zero applicable gates).
- All-NA, even with reasons, is not compliant ("applicability not established").
- If not compliant and the band would be Leading or Established, cap to Developing.
- Bands: at least 80 Leading, 60 Established, 40 Developing, else Nascent.
- Module score: weighted average of 0-4 including unanswered as 0, then percent = avg/4 * 100.
- Overall: modules rolled up by `base_weight` (Education-only extra modifier for research-intensive / Tier-2-3).
- ISO heatmap: citation coverage from `Question.iso42001` tokens. Not a Statement of Applicability and not a certification. Many tags are still cloned per module; only recently edited questions were retagged per control.

### 4.3 Applicability

`scoring.question_applies(question, profile)`:

1. Sector must match (Education JSON may omit `sector`; DB default is Education).
2. Tag substrings: AICTE, minors, Large / SDF, UGC, Research-intensive, Paediatric, SaMD, RBI-regulated, SEBI-regulated, Credit/underwriting, and similar.
3. `Sub:<group>` attaches extra packs from `questions_*_sub.json` using institution / facility / entity type. "Other" gets no sub pack.
4. If `applies_to` mentions EU AI Act / US/EU / EU MDR / standalone EU, the profile must have `serves_us_eu` truthy (`Yes`, `Unsure`, `true`, `Operates in US/EU`).

`focus_areas` exists on questions but the UI always sends `["All"]`. Ignore it unless you are building a focus picker.

### 4.4 Legal labelling (catalog rules)

- DPDP Act 2023 has no SPDI-style "sensitive personal data" class. Do not reintroduce it. Health data is personal data. DPIA section 10 is for Significant Data Fiduciaries (Large / SDF items such as `DG-6`, `H-DG-6`), not every institution.
- RBI FREE-AI is a committee report / guidance, not a statute. Do not mark FREE-AI-only items as Gate.
- Draft CDSCO 2025 software guidance is not a licence-condition Gate. Indian Medical Device Rules can be discussed as "check current licence"; EU MDR is overlay.
- EU AI Act / EU MDR are not Indian law. Apply only when `serves_us_eu`.
- OECD principles are not controls. If you cite them, use the correct numbers (capacity 2.4, human oversight 1.5 / 1.2, not 1.3 for human-in-the-loop).
- Keep real DPDP/UGC gates (`DG-1` to `DG-4`, `AI-1`, and healthcare/finance DPDP twins).
- Do not paste ISO/IEC or EU official standard text. Citation codes only.
- Keep `qid` stable. Never rename `F-GV-1`; saved responses key on `qid`.

### 4.5 Scanner (honest limits)

`backend/scanner.py`:

- Fetches user URL (https assumed), timeout 8s, at most 800 KB, up to 5 same-host pages whose path looks like policy/legal.
- No JavaScript, no cookies, no robots.txt.
- SSRF guard: localhost, loopback, RFC1918, link-local, metadata IP, non-http(s) return HTTP 400.
- Unknown jurisdiction stays Unknown. Do not default to India. `example.com` must not become a DPDP fail stack.
- Sector-regulator HTML check is Education + India (UGC/AICTE) only. Do not advertise RBI/SEBI/CDSCO on the homepage until those controls exist.
- Instant scan is not stored. Emailing the PDF does store a `Lead` and requires `consent: true`.

---

## 5. End-to-end flow

### 5.1 Free scan

1. User opens `http://localhost:3000`, enters a URL.
2. `POST /api/scan` with `{ "url": "..." }`.
3. Server fetches public HTML, runs substring controls, returns score 0-100, LOW/MEDIUM/HIGH, framework chips, Pass/Partial/Fail/N/A rows.
4. Optional: user checks privacy consent, enters email, `POST /api/scan/email`. PDF attached; `Lead` row written; unsubscribe HMAC link points at `/unsubscribe`.

### 5.2 Full assessment

```mermaid
sequenceDiagram
  participant U as User
  participant FE as Next.js /assess
  participant API as FastAPI
  participant DB as SQLite
  U->>FE: Register or login
  FE->>API: POST /api/auth/register or login
  API-->>FE: JWT
  FE->>API: GET /api/assessments
  API-->>FE: List with answered/total
  U->>FE: Continue or New Assessment
  FE->>API: POST /api/assessments
  FE->>API: GET questions already filtered
  loop Each answer
    U->>FE: Score, comment, or file
    FE->>API: POST responses upsert
    FE->>API: POST evidence file
  end
  U->>FE: Generate Report
  FE->>API: GET report
  API->>API: scoring.compute_report
  API-->>FE: Dashboard JSON
```

- Answers save as you go (about 450 ms debounce). Generate Report does not wipe rows.
- After login: continue latest incomplete, open a finished report, or start new.
- Last answer wins on the response row; `answered_at` is UTC. There is no full changelog yet.

### 5.3 Privacy / unsubscribe

- `/privacy` — short notice (what we collect, scan vs lead, SMTP, not legal advice).
- `/unsubscribe` — uses `email` plus HMAC `token` from the mailer. Email-only paste cannot forge the token.
- Successful unsub: suppression table and delete `Lead` rows for that email.

---

## 6. Codebase map

```
D:\Projects\ai-gov-edu\
  start.bat / stop.bat          Windows one-click (backend + frontend)
  docker-compose.yml            Optional Postgres 16, not required
  README.md                     STALE (education-only). Prefer this handbook.
  EMAIL_SETUP.md                SMTP / Brevo
  MULTI_SECTOR_PLAN.md          Manufacturing still proposal-in-doc
  TOP_5_IMPROVEMENTS.md         Unbuilt roadmap (registry, monitoring, ...)
  GUVN_AI_ANALYSIS.md           Competitor notes (Guvn is always-on platform)
  backend\
    main.py                     HTTP API (start here)
    models.py                   SQLAlchemy tables
    database.py                 Engine + ensure_schema() ALTERs
    scoring.py                  Applicability + scores + roadmap + ISO overlay
    scanner.py                  Public HTML heuristic + scan PDF
    persist.py                  Response upsert + evidence on disk
    auth.py                     Passwords + JWT
    mailer.py                   Scan PDF email
    seed.py                     Catalog upsert (see --force warning)
    seed_data\                  Source of truth for modules/questions
    tests\                      unittest (scanner, scoring, responses)
    uploads\                    Evidence files (gitignored)
    .env / .env.example         Secrets; never commit .env
  frontend\app\
    layout.jsx                  Shell, nav, title
    page.jsx                    Free scan landing
    assess/page.jsx             Entire assessment UI (large file)
    privacy/page.jsx
    unsubscribe/page.jsx
    globals.css
```

There is no `frontend/components/` directory. Almost all assessment UX lives in `assess/page.jsx`.

### Seed JSON (catalog)

| File | Role |
|---|---|
| `modules.json` | Education M1-M10 (often no `sector` key; DB default Education) |
| `modules_healthcare.json` / `modules_finance.json` | H1-H10, F1-F10 |
| `questions.json` | Education core (about 54) |
| `questions_healthcare.json` / `questions_finance.json` | Healthcare / Finance core |
| `questions_*_sub.json` | Additive subsector questions, unique qids, reuse parent module_id |

Live counts on this branch: **30 modules, 239 questions**. Gate vs maturity mix changes when non-statute gates are demoted.

Typical question keys: `qid`, `module_id`, `qtype`, `text`, `reference`, `evidence`, `applies_to`, `focus_areas`, `weight`, `source_url`, `sources[]`, `reviewed_on`, `iso42001`, `sector`.

There are no dedicated columns for NIST / OECD / DPDP / EU. Those live in `reference` and `sources[].label`. Do not invent columns in a drive-by change; a mapping engine is a planned feature.

---

## 7. Backend API

OpenAPI: http://localhost:8000/docs  
Health: `GET /api/health` returns `{ "status": "ok" }`

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/api/health` | No | Liveness |
| POST | `/api/scan` | No | Surface scan. 400 if URL blocked (SSRF). |
| POST | `/api/scan/email` | No | PDF lead magnet. Body must include `consent: true`. |
| GET/POST | `/api/unsubscribe` | HMAC | Stop mail and erase leads |
| POST | `/api/auth/register` | No | Email, name, password at least 8. Privacy consent is UI-only today. |
| POST | `/api/auth/login` | No | JWT |
| GET | `/api/auth/me` | Bearer | Current user (UI barely uses this) |
| POST | `/api/assessments` | Bearer | Create with profile JSON |
| GET | `/api/assessments` | Bearer | List plus progress |
| GET | `/api/assessments/{id}` | Bearer | Profile plus saved responses (resume) |
| GET | `/api/assessments/{id}/questions` | Bearer | Already filtered by `question_applies` |
| POST | `/api/assessments/{id}/responses` | Bearer | Upsert one or many; does not delete siblings |
| POST | `/api/assessments/{id}/responses/{qid}/evidence` | Bearer | pdf/png/jpg, max 5 MB, magic-byte check |
| GET | `/api/assessments/{id}/evidence/{qid}` | Bearer | Owner-only download |
| GET | `/api/assessments/{id}/report` | Bearer | `compute_report` JSON |

Ownership: `_owned` returns 404 if `assessment.user_id` is not the current user. No orgs, no RBAC, no sharing.

### Data model

- `modules`, `questions` — catalog
- `users` — email, full_name, password_hash
- `assessments` — user_id, institution_name, profile JSON, created_at
- `responses` — unique (assessment_id, qid); score, gate_result, comment, evidence_path/name, answered_at
- `leads` — scan-email captures
- `unsubscribes` — suppression, primary key = email

SQLite file is gitignored. `database.ensure_schema()` ALTERs new columns, so you should not need `seed.py --force` after a pull.

---

## 8. Frontend routes

| Path | File | Auth |
|---|---|---|
| `/` | `app/page.jsx` | No |
| `/assess` | `app/assess/page.jsx` | Login inside the page (not `/login`) |
| `/privacy` | `app/privacy/page.jsx` | No |
| `/unsubscribe` | `app/unsubscribe/page.jsx` | Token in query string |

`/login`, `/register`, `/terms`, `/cookies` are 404s. Register/login are steps inside `/assess`. JWT in `localStorage`. 401 logs the user out.

---

## 9. How to run (Windows)

The Windows batch file named `start.bat` lives at the repo root. It upserts the catalog without wiping users, then opens two console windows (titles: AI-Gov Backend and AI-Gov Frontend) and launches the app in the browser at the local port 3000.

The matching `stop.bat` file closes those named windows.

### Manual start

If the batch files are not an option:

| Step | What to do |
|---|---|
| Backend venv | Create and use the venv folder under backend |
| Dependencies | Install backend requirements into that venv |
| Catalog | Run `seed.py` without the wipe flag |
| API | Serve FastAPI with uvicorn on 127.0.0.1 port 8000, reload on, using backend/venv/Scripts/python.exe |
| Frontend | In the frontend folder, install npm packages then start the Next.js dev server |

### URLs

| What | Where |
|---|---|
| App | http://localhost:3000 |
| OpenAPI | http://localhost:8000/docs |
| Privacy notice | http://localhost:3000/privacy |
| Assessment | http://localhost:3000/assess |

If port 8000 is held by a leftover uvicorn process, stop that process and restart the API with the venv interpreter under backend/venv/Scripts, loading the uvicorn module, bound to 127.0.0.1 port 8000 with reload.

### Environment

Copy `backend/.env.example` to `backend/.env`. Never commit `.env`.

| Variable | Role |
|---|---|
| `SECRET_KEY` | Signs JWTs and the unsubscribe HMAC. Required when `APP_URL` is not a local URL. |
| SMTP settings | Optional. Without them, mailed PDFs land under `sent_reports`. |
| `DATABASE_URL` | Optional. Default is SQLite. |
| `APP_URL` | Base URL used in unsubscribe links. |

### Tests

From the backend directory, offline, run unittest for tests.test_scanner, tests.test_scoring, and tests.test_responses. Do not POST scan-email against a live SMTP inbox while learning.

### Seed safety

`seed.py` default behaviour is upsert catalog only (modules and questions). Passing the wipe flag on `seed.py` destroys users, assessments, and leads. Never use wipe on a shared database.

---

## 10. Git

Remote: https://github.com/poobathyd/ai-gov-edu.git

| Branch | Meaning |
|---|---|
| `main` | Initial commit `1856f3c` only. Stale. Do not treat as current. |
| `honesty-dpdp-posture` | Scanner honesty, privacy, SSRF, `SECRET_KEY`, `start.bat` no-wipe |
| `evidence-audit-trail` | Evidence, save/resume, timestamps, non-gameable scoring |
| `catalog-legal-cleanup` | **Current working branch.** Gate demotions, DPDP wording, EU overlay |

Work off `catalog-legal-cleanup`. Do not merge to `main` without asking.

Gitignored paths include: `venv`, `node_modules`, `.env`, `aigov.db`, `sent_reports`, `uploads`.

---

## 11. Working agreements

1. Catalog edits go in `seed_data` JSON, then seed **without wipe**. Keep `qid` stable.
2. No certification or DPDP-verdict copy in UI, PDF, or email.
3. Never default an unknown scan jurisdiction to India.
4. The scanner must not fetch localhost or private IPs.
5. Evidence lives on disk under `uploads`, never in git and never as SQLite blobs.
6. No new UI library. Match `globals.css`.
7. New Gates must be real legal obligations, or clearly labelled as policy.

---

## 12. Known gaps (backlog, not drive-by bugs)

These are known and tracked. Do not "fix" them as drive-by PRs:

- AI inventory and risk register
- First-class DPDP / NIST / OECD / EU mappings (today they live in `reference` / `sources`)
- Maturity items that still cite EU / FREE-AI / draft CDSCO as if they were Indian statute
- Module-cloned `iso42001` tags (only recently edited questions were retagged per control)
- Full-assessment PDF (scan PDF exists; assessment is JSON plus on-screen dashboard)
- Register consent is UI-only, not API-enforced
- No org model, RBAC, password reset, or MFA
- Weak accessibility
- Stale README
- Manufacturing sector not implemented
- Last-write-wins on responses; no changelog
- DNS-rebinding window on the scanner
- `TOP_5_IMPROVEMENTS.md` still unbuilt

---

## 13. First week

1. Run `start.bat`. Scan `example.com` and expect jurisdiction **Unknown**, not India.
2. Throwaway register. Complete an Education assessment. Try Gate NA **with** a comment and **without** (without = Unanswered = failed). Upload a tiny PDF as evidence. Refresh and confirm resume.
3. Read `main.py`, `scoring.py`, `scanner.py`, the first modules in `questions.json`, and `assess/page.jsx`.
4. Run the unittests listed in section 9.
5. Do not pick catalog or scoring tickets unless a DPDP-aware reviewer is on the review.

---

## 14. Glossary

| Term | Meaning |
|---|---|
| **Gate** | Pass / Fail / NA item. NA needs a written comment; NA without comment is Unanswered and fails compliance. Gates-only drive `compliant`. |
| **Maturity** | 0–4 scale (Absent to Optimized). No NA. Unanswered counts as 0 and stays in the denominator. |
| **SDF** | Significant Data Fiduciary under DPDP. DPIA-style items (for example `DG-6`, `H-DG-6`) apply to Large / SDF profiles, not every institution. |
| **AIMS** | AI Management System. This product is **not** a live AIMS (no registry, no risk register, no real Statement of Applicability). |
| **SoA** | Statement of Applicability (ISO/IEC 42001). The ISO heatmap is citation coverage only, not an SoA and not certification. |
| **FREE-AI** | RBI committee report / guidance, not a statute. FREE-AI-only items must not be Gates. |
| **Surface scan** | Unauthenticated heuristic over publicly visible HTML. Not a DPDP compliance finding. Unknown jurisdiction stays Unknown. |

---

*AIGovern is a decision-support tool, not legal advice, and not an ISO/IEC 42001 certification audit.*
