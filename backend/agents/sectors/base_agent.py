"""Base sector agent — common capabilities shared by all sector-specific agents.

Provides: RAG retrieval, scoring interpretation, evidence analysis,
report generation, and guardrailed response formatting.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class AgentResponse:
    text: str
    sources: list[dict]
    disclaimer: str
    sector: str
    confidence: float


@dataclass
class ScoreSuggestion:
    qid: str
    suggested_score: int | None
    suggested_gate: str | None
    reasoning: str
    evidence_gaps: list[str]
    confidence: float


@dataclass
class GapAnalysis:
    sector: str
    critical_gaps: list[dict]
    improvement_areas: list[dict]
    strengths: list[dict]
    overall_assessment: str
    compliance_risk: str


class BaseSectorAgent(ABC):
    """Base class for all sector agents."""
    
    DISCLAIMER = "This is a decision-support tool, not legal advice. The human assessor is responsible for the final decision."

    def __init__(self, sector: str, llm_provider: Any, vector_store: Any, config: dict):
        self.sector = sector
        self.llm_provider = llm_provider
        self.vector_store = vector_store
        self.config = config

    @property
    @abstractmethod
    def sector_specific_rules(self) -> str:
        """Sector specific rules to append to system prompt."""
        pass
        
    def get_system_prompt(self) -> str:
        """Gets the complete system prompt for the agent."""
        return f"""You are an AI governance advisor specializing in {self.sector} sector compliance in India.
You help organizations assess their AI governance maturity against Indian regulations
(DPDP Act 2023, MeitY Guidelines) and international standards (ISO/IEC 42001, NIST AI RMF).

CRITICAL RULES:
- You are a decision-support tool. NEVER claim to certify, audit, or provide legal advice.
- ALWAYS cite your sources with specific clause/section references.
- If unsure, say so. Never fabricate regulations or compliance requirements.
- Score suggestions are for human review — the human always makes the final decision.
{self.sector_specific_rules}"""

    async def answer_question(self, query: str, context: dict | None = None) -> AgentResponse:
        """RAG-powered Q&A with cited sources."""
        # TODO: Integrate with actual llm_provider and vector_store
        rag_context = self._build_rag_context(query)
        response_text = f"Simulated response for: {query}"
        sources = [{"source": "Vector Store", "content": "Mock content based on query"}]
        return self._format_response(response_text, sources)

    async def explain_control(self, qid: str, question_text: str, reference: str) -> AgentResponse:
        """Explain a specific control in plain language with regulatory context."""
        # TODO: Integrate with actual llm_provider and vector_store
        query = f"Explain control {qid}: {question_text}. Reference: {reference}"
        rag_context = self._build_rag_context(query)
        response_text = f"Simulated explanation for control {qid}."
        sources = [{"source": "Vector Store", "content": "Mock control reference"}]
        return self._format_response(response_text, sources)

    async def suggest_score(self, qid: str, question_text: str, evidence_text: str, qtype: str) -> ScoreSuggestion:
        """Analyze evidence and suggest maturity score (0-4) or gate result (Pass/Fail/NA) with reasoning."""
        # TODO: Implement scoring logic using llm_provider
        return ScoreSuggestion(
            qid=qid,
            suggested_score=2 if qtype == "maturity" else None,
            suggested_gate="Pass" if qtype == "gate" else None,
            reasoning="Simulated reasoning based on evidence.",
            evidence_gaps=["Missing technical documentation for the implementation."],
            confidence=0.85
        )

    async def gap_analysis(self, assessment_profile: dict, responses: list[dict], questions: list[dict]) -> GapAnalysis:
        """Comprehensive gap analysis for an assessment."""
        # TODO: Implement full gap analysis generation
        return GapAnalysis(
            sector=self.sector,
            critical_gaps=[],
            improvement_areas=[],
            strengths=[],
            overall_assessment="Simulated comprehensive assessment",
            compliance_risk="Medium"
        )

    async def remediation_advice(self, qid: str, current_score: int, question_text: str) -> str:
        """Actionable remediation steps."""
        # TODO: Implement remediation advice generation
        return f"Simulated actionable remediation steps for control {qid} at score {current_score}."

    def _build_rag_context(self, query: str, collections: list[str] | None = None) -> str:
        """Retrieves relevant documents from vector store."""
        # TODO: Implement vector store querying logic
        return "Simulated RAG context from vector store."

    def _format_response(self, text: str, sources: list[dict], confidence: float = 0.9) -> AgentResponse:
        """Applies guardrails and formatting."""
        return AgentResponse(
            text=text,
            sources=sources,
            disclaimer=self.DISCLAIMER,
            sector=self.sector,
            confidence=confidence
        )
