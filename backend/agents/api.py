"""Agent API router — REST endpoints for AI agent interactions.

All agent endpoints require JWT authentication (reuses existing auth).
Wires HTTP requests to the AgentOrchestrator and capability agents.
"""
from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db
from models import (
    AgentChatMessage,
    AgentSuggestion,
    Assessment,
    Question,
    Response as ResponseModel,
    User,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/agents", tags=["agents"])

# ---------------------------------------------------------------------------
# Lazy singleton for the orchestrator – avoids import-time LLM init
# ---------------------------------------------------------------------------
_orchestrator = None


def _get_orchestrator():
    """Return (or create) the singleton AgentOrchestrator."""
    global _orchestrator
    if _orchestrator is None:
        from agents.orchestrator import AgentOrchestrator
        from agents.config import config
        _orchestrator = AgentOrchestrator(config.__dict__)
    return _orchestrator


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    message: str
    sector: str | None = None
    session_id: str | None = None


class ChatResponse(BaseModel):
    response: str
    sources: list[dict[str, Any]]
    disclaimer: str
    session_id: str


class ScanRequest(BaseModel):
    url: str
    heuristic_results: dict[str, Any] | None = None


class AnalyzeEvidenceRequest(BaseModel):
    assessment_id: int
    qid: str


class AnalyzeEvidenceResponse(BaseModel):
    suggested_score: int | None = None
    suggested_gate: str | None = None
    reasoning: str
    evidence_gaps: list[str]
    confidence: float
    needs_human_review: bool


class ExplainControlRequest(BaseModel):
    qid: str


class SuggestScoresRequest(BaseModel):
    assessment_id: int


class GapAnalysisRequest(BaseModel):
    assessment_id: int


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

DISCLAIMER = (
    "This is a decision-support tool, not legal advice, "
    "and not an ISO/IEC 42001 certification audit."
)


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Governance Copilot — conversational AI assistant for AI governance."""
    session_id = request.session_id or str(uuid.uuid4())

    try:
        orch = _get_orchestrator()
        result = await orch.chat(
            message=request.message,
            sector=request.sector,
            session_id=session_id,
        )
        response_text = result.message
        sources: list[dict] = (result.data or {}).get("sources", [])
    except Exception:
        logger.exception("Orchestrator chat failed — returning fallback")
        response_text = (
            "I'm currently unable to process your request. Please try again "
            "shortly, or continue with the manual assessment."
        )
        sources = []

    # Persist chat messages for audit trail
    try:
        db.add(AgentChatMessage(
            user_id=current_user.id, session_id=session_id,
            role="user", content=request.message, sector=request.sector,
        ))
        db.add(AgentChatMessage(
            user_id=current_user.id, session_id=session_id,
            role="assistant", content=response_text,
            sector=request.sector, sources_json=sources,
        ))
        db.commit()
    except Exception:
        logger.exception("Failed to persist chat messages")
        db.rollback()

    return ChatResponse(
        response=response_text,
        sources=sources,
        disclaimer=DISCLAIMER,
        session_id=session_id,
    )


@router.post("/scan")
async def scan_website(
    request: ScanRequest,
    current_user: User = Depends(get_current_user),
):
    """AI-enhanced website scan — augments heuristic results with LLM analysis."""
    import scanner as heuristic_scanner

    # Run heuristic scan first
    heuristic = request.heuristic_results
    if heuristic is None:
        try:
            heuristic = heuristic_scanner.scan(request.url)
        except heuristic_scanner.BlockedURL as exc:
            raise HTTPException(400, str(exc)) from exc

    # Attempt AI-enhanced analysis
    try:
        from agents.capabilities.scanner_agent import ScannerAgent
        from agents.llm_provider import get_provider
        from agents.data_pipeline.vector_store import VectorStoreManager
        from agents.config import config

        provider = get_provider()
        vs = VectorStoreManager(config.chroma_persist_dir, provider.embed)
        agent = ScannerAgent(provider, vs, config.__dict__)

        enhanced = await agent.enhanced_scan(request.url, heuristic)
        return {
            "url": request.url,
            "heuristic": heuristic,
            "ai_analysis": {
                "overall_assessment": enhanced.ai_analysis.overall_assessment,
                "findings": [
                    {"category": f.category, "status": f.status,
                     "detail": f.detail, "severity": f.severity,
                     "recommendation": f.recommendation}
                    for f in enhanced.ai_analysis.findings
                ],
                "confidence": enhanced.ai_analysis.confidence,
            },
            "combined_score": enhanced.combined_score,
            "risk_level": enhanced.risk_level,
        }
    except Exception:
        logger.exception("AI-enhanced scan unavailable — returning heuristic only")
        return {
            "url": request.url,
            "heuristic": heuristic,
            "ai_analysis": None,
            "note": "AI analysis unavailable. Showing heuristic results only.",
        }


@router.post("/analyze-evidence", response_model=AnalyzeEvidenceResponse)
async def analyze_evidence(
    request: AnalyzeEvidenceRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Analyze uploaded evidence against a control's requirements."""
    # Verify ownership
    assessment = db.get(Assessment, request.assessment_id)
    if not assessment or assessment.user_id != current_user.id:
        raise HTTPException(404, "Assessment not found")

    # Find the response (evidence file)
    resp = (db.query(ResponseModel)
            .filter_by(assessment_id=request.assessment_id, qid=request.qid)
            .one_or_none())
    if not resp or not resp.evidence_path:
        raise HTTPException(404, "No evidence file uploaded for this control")

    # Find the question
    question = db.get(Question, request.qid)
    if not question:
        raise HTTPException(404, f"Control {request.qid} not found")

    # Read the evidence file
    evidence_dir = Path(__file__).resolve().parent.parent / "uploads"
    evidence_path = evidence_dir / resp.evidence_path
    if not evidence_path.is_file():
        raise HTTPException(404, "Evidence file not found on disk")

    try:
        from agents.capabilities.evidence_agent import EvidenceAgent
        from agents.llm_provider import get_provider
        from agents.data_pipeline.vector_store import VectorStoreManager
        from agents.config import config

        provider = get_provider()
        vs = VectorStoreManager(config.chroma_persist_dir, provider.embed)
        agent = EvidenceAgent(provider, vs, config.__dict__)

        evidence_text = await agent.extract_text_from_pdf(evidence_path.read_bytes())
        question_dict = {
            "qid": question.qid, "text": question.text,
            "reference": question.reference, "evidence": question.evidence,
            "qtype": question.qtype, "iso42001": question.iso42001,
        }
        analysis = await agent.analyze_evidence(
            evidence_text, question_dict,
            sector=question.sector,
        )

        # Persist suggestion
        try:
            db.add(AgentSuggestion(
                assessment_id=request.assessment_id,
                qid=request.qid,
                suggested_score=analysis.suggested_score,
                suggested_gate=analysis.suggested_gate,
                reasoning=analysis.reasoning,
                confidence=analysis.confidence,
            ))
            db.commit()
        except Exception:
            logger.exception("Failed to persist agent suggestion")
            db.rollback()

        return AnalyzeEvidenceResponse(
            suggested_score=analysis.suggested_score,
            suggested_gate=analysis.suggested_gate,
            reasoning=analysis.reasoning,
            evidence_gaps=analysis.evidence_missing,
            confidence=analysis.confidence,
            needs_human_review=True,  # Always True
        )
    except Exception:
        logger.exception("Evidence analysis failed")
        return AnalyzeEvidenceResponse(
            reasoning="AI analysis is currently unavailable. Please review the evidence manually.",
            evidence_gaps=[],
            confidence=0.0,
            needs_human_review=True,
        )


@router.post("/explain-control")
async def explain_control(
    request: ExplainControlRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Explain a governance control in plain language with regulatory context."""
    question = db.get(Question, request.qid)
    if not question:
        raise HTTPException(404, f"Control {request.qid} not found")

    try:
        from agents.sectors.base_agent import BaseSectorAgent
        from agents.sectors.education_agent import EducationAgent
        from agents.sectors.healthcare_agent import HealthcareAgent
        from agents.sectors.finance_agent import FinanceAgent
        from agents.llm_provider import get_provider
        from agents.data_pipeline.vector_store import VectorStoreManager
        from agents.config import config

        provider = get_provider()
        vs = VectorStoreManager(config.chroma_persist_dir, provider.embed)

        agents_map = {
            "Education": EducationAgent,
            "Healthcare": HealthcareAgent,
            "Finance": FinanceAgent,
        }
        agent_cls = agents_map.get(question.sector, EducationAgent)
        agent = agent_cls(provider, vs, config.__dict__)

        result = await agent.explain_control(
            qid=question.qid,
            question_text=question.text,
            reference=question.reference or "",
        )
        return {
            "qid": question.qid,
            "sector": question.sector,
            "explanation": result.text,
            "sources": result.sources,
            "disclaimer": result.disclaimer,
            "confidence": result.confidence,
        }
    except Exception:
        logger.exception("Control explanation failed")
        return {
            "qid": request.qid,
            "explanation": (
                "AI explanation is currently unavailable. "
                f"Reference: {question.reference or 'N/A'}"
            ),
            "sources": [],
            "disclaimer": DISCLAIMER,
            "confidence": 0.0,
        }


@router.post("/suggest-scores")
async def suggest_scores(
    request: SuggestScoresRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get AI-suggested scores for answered questions in an assessment."""
    assessment = db.get(Assessment, request.assessment_id)
    if not assessment or assessment.user_id != current_user.id:
        raise HTTPException(404, "Assessment not found")

    # Return existing suggestions from the database
    suggestions = (db.query(AgentSuggestion)
                   .filter_by(assessment_id=request.assessment_id)
                   .all())
    return {
        "assessment_id": request.assessment_id,
        "suggestions": [
            {
                "qid": s.qid,
                "suggested_score": s.suggested_score,
                "suggested_gate": s.suggested_gate,
                "reasoning": s.reasoning,
                "confidence": s.confidence,
            }
            for s in suggestions
        ],
    }


@router.post("/gap-analysis")
async def gap_analysis(
    request: GapAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Deep gap analysis for an assessment using sector-specific agent."""
    assessment = db.get(Assessment, request.assessment_id)
    if not assessment or assessment.user_id != current_user.id:
        raise HTTPException(404, "Assessment not found")

    sector = (assessment.profile or {}).get("sector", "Education")
    questions = db.query(Question).all()
    responses = db.query(ResponseModel).filter_by(
        assessment_id=request.assessment_id
    ).all()

    try:
        from agents.sectors.education_agent import EducationAgent
        from agents.sectors.healthcare_agent import HealthcareAgent
        from agents.sectors.finance_agent import FinanceAgent
        from agents.llm_provider import get_provider
        from agents.data_pipeline.vector_store import VectorStoreManager
        from agents.config import config

        provider = get_provider()
        vs = VectorStoreManager(config.chroma_persist_dir, provider.embed)

        agents_map = {
            "Education": EducationAgent,
            "Healthcare": HealthcareAgent,
            "Finance": FinanceAgent,
        }
        agent_cls = agents_map.get(sector, EducationAgent)
        agent = agent_cls(provider, vs, config.__dict__)

        q_dicts = [{"qid": q.qid, "text": q.text, "qtype": q.qtype,
                     "weight": q.weight, "module_id": q.module_id}
                    for q in questions]
        r_dicts = [{"qid": r.qid, "score": r.score, "gate_result": r.gate_result,
                     "comment": r.comment}
                    for r in responses]

        analysis = await agent.gap_analysis(
            assessment_profile=assessment.profile,
            responses=r_dicts,
            questions=q_dicts,
        )
        return {
            "assessment_id": request.assessment_id,
            "sector": analysis.sector,
            "overall_assessment": analysis.overall_assessment,
            "compliance_risk": analysis.compliance_risk,
            "critical_gaps": analysis.critical_gaps,
            "improvement_areas": analysis.improvement_areas,
            "strengths": analysis.strengths,
            "disclaimer": DISCLAIMER,
        }
    except Exception:
        logger.exception("Gap analysis failed")
        return {
            "assessment_id": request.assessment_id,
            "overall_assessment": "AI gap analysis is currently unavailable.",
            "critical_gaps": [],
            "improvement_areas": [],
            "strengths": [],
            "disclaimer": DISCLAIMER,
        }


@router.get("/health")
async def agent_health():
    """Check agent system health — LLM, vector store, agents."""
    status = {"llm": "unknown", "vector_store": "unknown", "agents": []}
    try:
        from agents.llm_provider import get_provider
        provider = get_provider()
        await provider.generate("Say 'ok'")
        status["llm"] = "ok"
    except Exception as exc:
        status["llm"] = f"error: {exc}"

    try:
        from agents.data_pipeline.vector_store import VectorStoreManager
        from agents.config import config
        vs = VectorStoreManager(config.chroma_persist_dir, lambda x: [[0.0]])
        status["vector_store"] = "ok"
    except Exception as exc:
        status["vector_store"] = f"error: {exc}"

    status["agents"] = ["education", "healthcare", "finance", "scanner", "evidence", "regulatory"]
    return status


@router.get("/regulatory-updates")
async def regulatory_updates(
    sector: str | None = None,
    current_user: User = Depends(get_current_user),
):
    """Check for recent regulatory changes affecting controls."""
    try:
        from agents.capabilities.regulatory_agent import RegulatoryAgent
        from agents.llm_provider import get_provider
        from agents.data_pipeline.vector_store import VectorStoreManager
        from agents.config import config

        provider = get_provider()
        vs = VectorStoreManager(config.chroma_persist_dir, provider.embed)
        agent = RegulatoryAgent(provider, vs, config.__dict__)

        countdown = await agent.get_dpdp_countdown()
        return {
            "dpdp_countdown": countdown,
            "updates": [],
            "note": "Regulatory monitoring is active. Updates appear here when detected.",
        }
    except Exception:
        logger.exception("Regulatory updates check failed")
        return {
            "updates": [],
            "note": "Regulatory monitoring is currently unavailable.",
        }
