"""AIGovern Agentic AI — Multi-sector AI Governance API with AI Agent capabilities.

Extends the base AIGovern assessment platform with LLM-powered agents
for intelligent scanning, evidence analysis, and governance advisory.
"""
import hashlib
import hmac
import os
import asyncio
import logging
from urllib.parse import quote

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, ConfigDict, EmailStr
from sqlalchemy.orm import Session

import models
import persist
import scanner
from auth import create_token, get_current_user, get_secret_key, hash_password, verify_password
from database import Base, engine, ensure_schema, get_db
from scoring import compute_report, question_applies
from agents.api import router as agent_router

logger = logging.getLogger(__name__)

Base.metadata.create_all(bind=engine)
ensure_schema()

app = FastAPI(
    title="AIGovern Agentic AI",
    description="Multi-sector AI Governance with intelligent agents. Decision-support, not legal advice.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(agent_router)

async def _init_agent_orchestrator():
    """Lazy, non-blocking initialization of the agent orchestrator."""
    logger.info("Initializing agent orchestrator...")
    await asyncio.sleep(1) # simulate initialization
    logger.info("Agent orchestrator initialized.")

@app.on_event("startup")
async def startup_event():
    asyncio.create_task(_init_agent_orchestrator())



class RegisterIn(BaseModel):
    email: EmailStr
    full_name: str
    password: str


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class ProfileIn(BaseModel):
    # Sector-specific profile fields (Healthcare, Finance, ...) are accepted via
    # extra="allow" and stored on the assessment's JSON profile for the scoring engine.
    model_config = ConfigDict(extra="allow")

    institution_name: str
    sector: str = "Education"              # Education | Healthcare | ...
    institution_type: str = "State Univ"
    regulator: str = "UGC"                # UGC | AICTE | Both | Other
    size: str = "2k-10k"                  # <2k | 2k-10k | 10k-30k | >30k
    research_intensity: str = "Medium"    # Low | Medium | High
    location_tier: str = "Tier-1"         # Metro | Tier-1 | Tier-2 | Tier-3
    minors_enrolled: str = "Unsure"       # Yes | No | Unsure
    self_rating: int = 2
    focus_areas: list[str] = ["All"]


class ResponseIn(BaseModel):
    qid: str
    score: int | None = None              # 0-4 for Maturity
    gate_result: str | None = None        # Pass | Fail | NA for Gate
    comment: str | None = None            # required for Gate NA


@app.get("/api/health")
def health():
    return {"status": "ok"}


# ---------------- Free public-site scan (top-of-funnel, no auth) ----------------

class ScanIn(BaseModel):
    url: str


@app.post("/api/scan")
def free_scan(body: ScanIn):
    import scanner
    if not (body.url or "").strip():
        raise HTTPException(400, "Enter a website URL")
    try:
        return scanner.scan(body.url)
    except scanner.BlockedURL as e:
        raise HTTPException(400, str(e)) from e


class ScanEmailIn(BaseModel):
    url: str
    email: EmailStr
    company: str | None = None
    consent: bool = False


def _unsub_token(email: str) -> str:
    secret = get_secret_key().encode()
    return hmac.new(secret, email.lower().encode(), hashlib.sha256).hexdigest()[:20]


@app.post("/api/scan/email")
def scan_email(body: ScanEmailIn, db: Session = Depends(get_db)):
    import scanner
    import mailer
    if not body.consent:
        raise HTTPException(400, "Consent is required to email the report and store your address.")
    email = str(body.email).lower()

    # Suppression: never send to an address that has unsubscribed.
    if db.get(models.Unsubscribe, email):
        return {"ok": True, "delivery": {"emailed": False, "skipped": True, "reason": "unsubscribed"}}

    try:
        result = scanner.scan(body.url)
    except scanner.BlockedURL as e:
        raise HTTPException(400, str(e)) from e
    if result.get("error"):
        raise HTTPException(400, result["error"])
    app_url = os.getenv("APP_URL", "http://localhost:3000").rstrip("/")
    assess_url = app_url + "/assess"
    unsub_url = f"{app_url}/unsubscribe?email={quote(email)}&token={_unsub_token(email)}"
    pdf = scanner.report_pdf(result, assessment_url=assess_url, company=body.company)
    delivery = mailer.send_scan_report(email, result, pdf, assess_url, unsubscribe_url=unsub_url)
    db.add(models.Lead(email=email, url=result.get("url"), domain=result.get("domain"),
                       sector=result.get("sector"), jurisdiction=result.get("jurisdiction"),
                       score=result.get("score"), risk=result.get("risk")))
    db.commit()
    return {"ok": True, "delivery": delivery, "score": result.get("score"), "risk": result.get("risk")}


@app.api_route("/api/unsubscribe", methods=["GET", "POST"], response_class=HTMLResponse)
def unsubscribe(email: str = "", token: str = "", db: Session = Depends(get_db)):
    em = (email or "").lower()
    page = ("<html><body style='font-family:system-ui;max-width:520px;margin:60px auto;color:#1a2233'>"
            "<h2 style='color:#1f3864'>{title}</h2><p style='color:#5a6472'>{msg}</p></body></html>")
    if not em or not hmac.compare_digest(token, _unsub_token(em)):
        return HTMLResponse(page.format(title="Invalid link",
                            msg="This unsubscribe link is invalid or has expired."), status_code=400)
    if not db.get(models.Unsubscribe, em):
        db.add(models.Unsubscribe(email=em))
    db.query(models.Lead).filter(models.Lead.email == em).delete()
    db.commit()
    return HTMLResponse(page.format(title="You're unsubscribed",
                        msg=f"{em} will no longer receive scan emails from us. Stored lead records for this address have been deleted."))


# ---------------- Auth ----------------

@app.post("/api/auth/register")
def register(body: RegisterIn, db: Session = Depends(get_db)):
    if len(body.password) < 8:
        raise HTTPException(400, "Password must be at least 8 characters")
    if db.query(models.User).filter_by(email=body.email.lower()).first():
        raise HTTPException(409, "An account with this email already exists")
    user = models.User(email=body.email.lower(), full_name=body.full_name,
                       password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": create_token(user.id, user.email), "full_name": user.full_name}


@app.post("/api/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(models.User).filter_by(email=body.email.lower()).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return {"token": create_token(user.id, user.email), "full_name": user.full_name}


@app.get("/api/auth/me")
def me(user: models.User = Depends(get_current_user)):
    return {"id": user.id, "email": user.email, "full_name": user.full_name}


# ---------------- Assessments (authenticated) ----------------

def _owned(aid: int, user: models.User, db: Session) -> models.Assessment:
    a = db.get(models.Assessment, aid)
    if not a or a.user_id != user.id:
        raise HTTPException(404, "Assessment not found")
    return a


def _progress(a: models.Assessment, questions, db: Session) -> dict:
    applicable = [q for q in questions if question_applies(q, a.profile)]
    rows = db.query(models.Response).filter_by(assessment_id=a.id).all()
    by_qid = {r.qid: r for r in rows}
    answered = sum(1 for q in applicable if persist.is_answered(q, by_qid.get(q.qid)))
    total = len(applicable)
    return {"answered": answered, "total": total, "complete": total > 0 and answered >= total}


@app.post("/api/assessments")
def create_assessment(profile: ProfileIn, db: Session = Depends(get_db),
                      user: models.User = Depends(get_current_user)):
    a = models.Assessment(user_id=user.id, institution_name=profile.institution_name,
                          profile=profile.model_dump())
    db.add(a)
    db.commit()
    db.refresh(a)
    return {"assessment_id": a.id}


@app.get("/api/assessments")
def list_assessments(db: Session = Depends(get_db),
                     user: models.User = Depends(get_current_user)):
    rows = (db.query(models.Assessment).filter_by(user_id=user.id)
            .order_by(models.Assessment.created_at.desc()).all())
    questions = db.query(models.Question).all()
    out = []
    for a in rows:
        prog = _progress(a, questions, db)
        out.append({
            "id": a.id,
            "institution_name": a.institution_name,
            "sector": (a.profile or {}).get("sector"),
            "created_at": persist.iso_utc(a.created_at),
            "answered": prog["answered"],
            "total": prog["total"],
            "complete": prog["complete"],
        })
    return {"assessments": out}


@app.get("/api/assessments/{aid}/questions")
def get_questions(aid: int, db: Session = Depends(get_db),
                  user: models.User = Depends(get_current_user)):
    a = _owned(aid, user, db)
    qs = db.query(models.Question).all()
    mods = {m.id: m.name for m in db.query(models.Module).all()}
    out = [{
        "qid": q.qid, "module_id": q.module_id, "module": mods.get(q.module_id),
        "qtype": q.qtype, "text": q.text, "reference": q.reference,
        "evidence": q.evidence, "weight": q.weight,
        "source_url": q.source_url, "sources": q.sources, "reviewed_on": q.reviewed_on,
        "iso42001": q.iso42001,
    } for q in qs if question_applies(q, a.profile)]
    return {"questions": out}


@app.get("/api/assessments/{aid}")
def get_assessment(aid: int, db: Session = Depends(get_db),
                   user: models.User = Depends(get_current_user)):
    a = _owned(aid, user, db)
    questions = db.query(models.Question).all()
    rows = db.query(models.Response).filter_by(assessment_id=aid).all()
    prog = _progress(a, questions, db)
    return {
        "id": a.id,
        "institution_name": a.institution_name,
        "profile": a.profile,
        "created_at": persist.iso_utc(a.created_at),
        "responses": [persist.response_out(r) for r in rows],
        "answered": prog["answered"],
        "total": prog["total"],
        "complete": prog["complete"],
    }


@app.post("/api/assessments/{aid}/responses")
def save_responses(aid: int, items: list[ResponseIn], db: Session = Depends(get_db),
                   user: models.User = Depends(get_current_user)):
    """Upsert one or more responses. Does not delete existing sibling rows."""
    _owned(aid, user, db)
    saved = 0
    try:
        for it in items:
            persist.upsert_response(
                db, aid, it.qid,
                score=it.score,
                gate_result=it.gate_result,
                comment=it.comment,
            )
            saved += 1
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    db.commit()
    return {"saved": saved}


@app.post("/api/assessments/{aid}/responses/{qid}/evidence")
async def upload_evidence(aid: int, qid: str, file: UploadFile = File(...),
                          db: Session = Depends(get_db),
                          user: models.User = Depends(get_current_user)):
    _owned(aid, user, db)
    data = await file.read()
    try:
        rel, original = persist.save_evidence_file(aid, qid, file.filename or "evidence", data)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    persist.upsert_response(
        db, aid, qid,
        evidence_path=rel,
        evidence_name=original,
    )
    db.commit()
    return {"ok": True, "evidence_name": original}


@app.get("/api/assessments/{aid}/evidence/{qid}")
def download_evidence(aid: int, qid: str, db: Session = Depends(get_db),
                      user: models.User = Depends(get_current_user)):
    _owned(aid, user, db)
    row = db.query(models.Response).filter_by(assessment_id=aid, qid=qid).one_or_none()
    if not row or not row.evidence_path:
        raise HTTPException(404, "No evidence file")
    try:
        path = persist.evidence_abs_path(row.evidence_path)
    except ValueError:
        raise HTTPException(404, "No evidence file")
    if not path.is_file():
        raise HTTPException(404, "No evidence file")
    return FileResponse(path, filename=row.evidence_name or path.name)


@app.get("/api/assessments/{aid}/report")
def report(aid: int, db: Session = Depends(get_db),
           user: models.User = Depends(get_current_user)):
    a = _owned(aid, user, db)
    modules = db.query(models.Module).all()
    questions = db.query(models.Question).all()
    responses = db.query(models.Response).filter_by(assessment_id=aid).all()
    result = compute_report(modules, questions, responses, a.profile)
    result["institution"] = a.institution_name
    result["profile"] = a.profile
    result["self_rating"] = a.profile.get("self_rating")
    result["created_at"] = persist.iso_utc(a.created_at)
    return result
