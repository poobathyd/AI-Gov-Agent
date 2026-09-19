# AIGovern Agentic AI — Multi-Sector AI Governance Platform

**AI-powered governance assessment for Education, Healthcare, and Finance sectors.**

An intelligent AI governance SaaS that extends the [AIGovern](https://github.com/poobathyd/ai-gov-edu) self-assessment platform with agentic AI capabilities — sector-specific AI agents, RAG-powered regulatory knowledge, evidence analysis, and a Governance Copilot chat interface.

## What This Does

| Feature | Description |
|---------|-------------|
| 🎓💰🏥 **Sector Agents** | Specialized AI agents for Education, Healthcare, and Finance — each trained on sector-specific regulations |
| 🔍 **AI-Enhanced Scanner** | LLM-powered website analysis augmenting the existing heuristic scanner |
| 📄 **Evidence Analyzer** | Reads uploaded evidence files and suggests maturity scores with reasoning |
| 💬 **Governance Copilot** | Conversational AI assistant for AI governance questions with cited sources |
| 📜 **Regulatory Monitor** | Tracks DPDP, RBI, SEBI, UGC, CDSCO, MeitY updates and maps impact to controls |
| 📊 **Full Assessment** | 30 modules, 239+ controls, gate/maturity scoring, ISO 42001 mapping, remediation roadmap |

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Frontend (Next.js 14)                                       │
│  Scanner │ Assessment │ Chat Copilot │ Dashboard              │
└──────────────────────────┬──────────────────────────────────┘
                           │ REST + JWT
┌──────────────────────────┴──────────────────────────────────┐
│  API Gateway (FastAPI)                                       │
│  /api/scan │ /api/assessments │ /api/agents/*                │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────┴──────────────────────────────────┐
│  Agent Orchestrator (LangGraph)                              │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐               │
│  │ Education   │ │ Healthcare │ │ Finance    │  Sector       │
│  │ Agent       │ │ Agent      │ │ Agent      │  Agents       │
│  └────────────┘ └────────────┘ └────────────┘               │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐               │
│  │ Scanner    │ │ Evidence   │ │ Regulatory │  Capability    │
│  │ Agent      │ │ Agent      │ │ Agent      │  Agents        │
│  └────────────┘ └────────────┘ └────────────┘               │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────┴──────────────────────────────────┐
│  Knowledge Layer                                             │
│  ChromaDB (vectors) │ SQLite (data) │ Ollama (LLM)           │
│  Regulatory corpus: DPDP, RBI, SEBI, UGC, CDSCO, MeitY     │
└─────────────────────────────────────────────────────────────┘
```

## Quick Start (Windows)

### Prerequisites

- Python 3.11+
- Node.js 18+
- [Ollama](https://ollama.com/) installed with a model pulled:
  ```bash
  ollama pull llama3.2
  ollama pull nomic-embed-text
  ```

### Run

```bash
# Double-click or run:
start.bat
```

This will:
1. Create a Python venv and install dependencies
2. Seed the 239-control catalog into SQLite
3. Start the FastAPI backend on http://localhost:8000
4. Start the Next.js frontend on http://localhost:3000

### Manual Setup

```bash
# Backend
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # Edit as needed
python seed.py              # Seed catalog (no --force!)
uvicorn main:app --reload --host 127.0.0.1 --port 8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

### Docker (optional — Ollama + ChromaDB + Postgres)

```bash
docker compose up -d
```

## Environment Variables

Copy `backend/.env.example` to `backend/.env`:

| Variable | Default | Purpose |
|----------|---------|---------|
| `LLM_PROVIDER` | `ollama` | `ollama` / `openai` / `gemini` |
| `LLM_MODEL` | `llama3.2` | Model name |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API |
| `EMBEDDING_MODEL` | `nomic-embed-text` | Embedding model |
| `CHROMA_PERSIST_DIR` | `./chroma_data` | Vector store path |
| `SECRET_KEY` | *(auto-generated)* | JWT/HMAC signing |
| `DATABASE_URL` | `sqlite:///./aigov.db` | Database |

## API Endpoints

### Existing (from AIGovern)
| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| POST | `/api/scan` | No | Free heuristic site scan |
| POST | `/api/auth/register` | No | User registration |
| POST | `/api/auth/login` | No | JWT login |
| POST | `/api/assessments` | JWT | Create assessment |
| GET | `/api/assessments/{id}/questions` | JWT | Profile-filtered questions |
| GET | `/api/assessments/{id}/report` | JWT | Scores, gates, roadmap |

### New (Agent-Powered)
| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| POST | `/api/agents/chat` | JWT | Governance Copilot conversation |
| POST | `/api/agents/scan` | JWT | AI-enhanced website scan |
| POST | `/api/agents/analyze-evidence` | JWT | Analyze evidence against control |
| POST | `/api/agents/explain-control` | JWT | Plain-language control explanation |
| POST | `/api/agents/suggest-scores` | JWT | AI-suggested scores |
| POST | `/api/agents/gap-analysis` | JWT | Deep gap analysis |
| GET | `/api/agents/health` | No | Agent system health |
| GET | `/api/agents/regulatory-updates` | JWT | Regulatory change alerts |

## Guardrails

All AI agents enforce strict safety constraints:
- ❌ Never says "certified", "DPDP ready", or "audit passed"
- ❌ Never gives legal, medical, or financial advice
- ✅ Always cites regulatory sources
- ✅ Always includes disclaimer: *"Decision-support tool, not legal advice"*
- ✅ Score suggestions are always for human review — never auto-scored

## Regulatory Coverage

| Framework | Jurisdiction | Type |
|-----------|-------------|------|
| DPDP Act 2023 & Rules 2025 | India | Law |
| MeitY India AI Guidelines (7 Sutras) | India | Guidelines |
| UGC Academic Integrity 2018 | India (Education) | Regulation |
| AICTE Mandates | India (Education) | Regulation |
| RBI FREE-AI Framework | India (Finance) | Guidance |
| SEBI AI/ML Circulars | India (Finance) | Circular |
| CDSCO SaMD 2025 | India (Healthcare) | Draft Guidance |
| ISO/IEC 42001:2023 | International | Standard |
| NIST AI RMF 1.0 | International | Framework |
| EU AI Act | International | Law (overlay) |

## Project Structure

```
AI-Gov-Agent/
├── backend/
│   ├── agents/
│   │   ├── config.py              # Agent configuration
│   │   ├── llm_provider.py        # Unified LLM interface (Ollama/cloud)
│   │   ├── guardrails.py          # Safety constraints
│   │   ├── orchestrator.py        # LangGraph agent routing
│   │   ├── api.py                 # Agent REST endpoints
│   │   ├── data_pipeline/
│   │   │   ├── ingester.py        # Document loader & chunker
│   │   │   ├── embedder.py        # Embedding pipeline
│   │   │   ├── vector_store.py    # ChromaDB management
│   │   │   └── corpus/            # Regulatory source texts
│   │   ├── sectors/
│   │   │   ├── base_agent.py      # Base sector agent
│   │   │   ├── education_agent.py # 🎓 Education specialist
│   │   │   ├── healthcare_agent.py# 🏥 Healthcare specialist
│   │   │   └── finance_agent.py   # 💰 Finance specialist
│   │   └── capabilities/
│   │       ├── scanner_agent.py   # 🔍 AI-enhanced scanner
│   │       ├── evidence_agent.py  # 📄 Evidence analyzer
│   │       └── regulatory_agent.py# 📜 Regulatory monitor
│   ├── main.py                    # FastAPI application
│   ├── models.py                  # SQLAlchemy models
│   ├── scoring.py                 # Scoring engine
│   ├── scanner.py                 # Heuristic scanner
│   ├── seed_data/                 # 30 modules, 239 questions
│   └── requirements.txt
├── frontend/
│   ├── app/
│   │   ├── page.jsx               # Scanner landing
│   │   ├── assess/page.jsx        # Assessment wizard
│   │   ├── chat/page.jsx          # 💬 Governance Copilot
│   │   ├── privacy/page.jsx
│   │   └── unsubscribe/page.jsx
│   └── package.json
├── docker-compose.yml
├── start.bat / stop.bat
└── README.md
```

## Disclaimer

AIGovern is a **decision-support tool** — not legal advice, not an ISO/IEC 42001 certification audit, and not a compliance guarantee. All AI-generated suggestions are for human review.
