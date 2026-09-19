"""Agent Orchestrator — Multi-agent routing, RAG context assembly, and LLM coordination.

Routes user requests to the appropriate sector knowledge base and LLM provider.
Manages conversation state, context window, and guardrails.
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from agents.guardrails import DISCLAIMER, sanitize_output
from agents.llm_provider import LLMProvider, get_provider

logger = logging.getLogger(__name__)


@dataclass
class AgentRequest:
    type: str
    content: Any
    sector: Optional[str]
    session_id: Optional[str]
    metadata: Dict[str, Any]


@dataclass
class AgentResponse:
    status: str
    message: str
    data: Optional[Dict[str, Any]] = None


class AgentOrchestrator:
    """Orchestrates multi-agent routing, sector regulatory context, and session state."""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        if config is None:
            try:
                from agents.config import config as default_cfg
                self.config = default_cfg.__dict__
            except Exception:
                self.config = {}
        else:
            self.config = config
        self._llm_provider: Optional[LLMProvider] = None
        self._agents: Dict[str, Any] = {}
        self._sessions: Dict[str, List[Dict[str, str]]] = {}
        self._corpus_cache: Dict[str, str] = {}
        self._load_corpus()

    def _load_corpus(self) -> None:
        """Loads regulatory markdown files from corpus directory for RAG context."""
        corpus_dir = Path(__file__).parent / "data_pipeline" / "corpus"
        if corpus_dir.exists():
            for p in corpus_dir.glob("*.md"):
                try:
                    self._corpus_cache[p.stem] = p.read_text(encoding="utf-8")
                except Exception as e:
                    logger.warning(f"Could not load corpus file {p}: {e}")

    def _get_corpus_context(self, sector: Optional[str], query: str) -> str:
        """Retrieves relevant regulatory excerpts based on sector and query."""
        context_parts = []
        sec = (sector or "").lower()
        q = query.lower()

        # Sector-specific documents get priority
        if "health" in sec or any(k in q for k in ["health", "hospital", "patient", "cdsco", "samd", "doctor"]):
            if "healthcare_cdsco_abdm" in self._corpus_cache:
                context_parts.append(self._corpus_cache["healthcare_cdsco_abdm"])
        elif "fin" in sec or any(k in q for k in ["bank", "rbi", "sebi", "loan", "credit", "finan"]):
            if "finance_rbi_sebi" in self._corpus_cache:
                context_parts.append(self._corpus_cache["finance_rbi_sebi"])
        elif "edu" in sec or any(k in q for k in ["student", "school", "college", "ugc", "aicte", "edu"]):
            if "education_regulations" in self._corpus_cache:
                context_parts.append(self._corpus_cache["education_regulations"])

        # Selectively attach DPDP or MeitY based on query relevance
        if any(k in q for k in ["dpdp", "privacy", "consent", "penalty", "breach", "fiduciary", "minor", "data"]):
            if "dpdp_2023" in self._corpus_cache:
                context_parts.append(self._corpus_cache["dpdp_2023"])
        elif any(k in q for k in ["meity", "sutra", "risk", "bias", "fairness", "transparency", "guideline"]):
            if "meity_ai_guidelines" in self._corpus_cache:
                context_parts.append(self._corpus_cache["meity_ai_guidelines"])
        elif not context_parts:
            # Fallback for general queries: attach DPDP as the base statutory standard
            if "dpdp_2023" in self._corpus_cache:
                context_parts.append(self._corpus_cache["dpdp_2023"])

        return "\n\n---\n\n".join(context_parts)

    def _get_provider(self) -> LLMProvider:
        """Lazy initialization of the LLM provider."""
        if self._llm_provider is None:
            self._llm_provider = get_provider(self.config)
        return self._llm_provider

    async def route_request(self, request: AgentRequest) -> AgentResponse:
        """Routes user requests to appropriate capability or sector agents."""
        try:
            return AgentResponse(
                status="success",
                message=f"Request of type {request.type} processed for {request.sector or 'General'}.",
                data={"handled_by": "orchestrator_routing"}
            )
        except Exception as e:
            return AgentResponse(
                status="error",
                message=f"Failed to process request: {str(e)}",
                data=None
            )

    async def chat(self, message: str, sector: Optional[str], session_id: Optional[str]) -> AgentResponse:
        """Conversational interface for Governance Copilot powered by LLM & RAG context."""
        sid = session_id or "default_session"

        if sid not in self._sessions:
            self._sessions[sid] = []

        # Build sector-specific system prompt and regulatory grounding
        sector_name = sector or "General"
        corpus_context = self._get_corpus_context(sector, message)

        system_prompt = f"""You are the AIGovern Copilot, an expert AI governance and regulatory advisor specializing in {sector_name} sector compliance in India.
You help institutions assess their AI governance maturity against Indian regulations (DPDP Act 2023 & Rules 2025, MeitY IndiaAI Guidelines, UGC/AICTE, RBI FREE-AI, CDSCO SaMD 2025) and international standards (ISO/IEC 42001:2023, NIST AI RMF).

REGULATORY GROUNDING CONTEXT:
{corpus_context}

CRITICAL RULES:
1. Always cite specific statutory provisions, sections, or guidelines (e.g. [DPDP Act 2023 §5], [RBI FREE-AI (2025)], [CDSCO SaMD Guidance], [MeitY 7 Sutras]).
2. NEVER claim an organization is 'certified' or that you provide legal/statutory certification.
3. If discussing healthcare, you advise strictly on clinical AI governance, Software as a Medical Device (SaMD) risk tiers (Class A-D), and clinician-in-the-loop oversight. Never provide clinical medical advice.
4. If discussing finance, focus on Model Risk Management (MRM), adverse action explanation, and anti-bias audits.
5. If discussing education, focus on student minor consent under DPDP §9, UGC 2018 Academic Integrity, and AICTE curricular alignment.
6. Provide structured, concise, and helpful answers."""

        # Format conversation messages
        messages = [{"role": "system", "content": system_prompt}]
        for prev in self._sessions[sid][-6:]:
            messages.append({"role": prev["role"], "content": prev["content"]})
        messages.append({"role": "user", "content": message})

        # Generate response using LLM provider
        sources: List[Dict[str, str]] = []
        try:
            provider = self._get_provider()
            raw_response = await asyncio.to_thread(provider.chat, messages)
            response_text = sanitize_output(raw_response, sector)

            # Derive citation sources from the response content
            lower_resp = response_text.lower()
            if "dpdp" in lower_resp:
                sources.append({"title": "DPDP Act 2023 & Rules 2025", "url": "https://www.meity.gov.in"})
            if "meity" in lower_resp or "sutra" in lower_resp:
                sources.append({"title": "MeitY IndiaAI 7 Sutras", "url": "https://indiaai.gov.in"})
            if "cdsco" in lower_resp or "samd" in lower_resp or "health" in (sector or "").lower():
                sources.append({"title": "CDSCO SaMD Guidelines 2025", "url": "https://cdsco.gov.in"})
            if "rbi" in lower_resp or "free-ai" in lower_resp or "finan" in (sector or "").lower():
                sources.append({"title": "RBI FREE-AI Framework", "url": "https://www.rbi.org.in"})
            if "ugc" in lower_resp or "aicte" in lower_resp or "edu" in (sector or "").lower():
                sources.append({"title": "UGC Academic Integrity 2018", "url": "https://www.ugc.gov.in"})
            if "42001" in lower_resp:
                sources.append({"title": "ISO/IEC 42001:2023 Standard", "url": "https://www.iso.org"})

        except Exception as e:
            logger.error(f"Orchestrator chat generation failed: {e}", exc_info=True)
            response_text = (
                f"I encountered an issue connecting to the AI inference engine: {e}. "
                "Please verify that Ollama is running with llama3.2:3b, or review the relevant regulations in the Assessment tab."
            )
            response_text = sanitize_output(response_text, sector)

        # Update session memory
        self._sessions[sid].append({"role": "user", "content": message})
        self._sessions[sid].append({"role": "assistant", "content": response_text})
        self._sessions[sid] = self._sessions[sid][-14:]

        return AgentResponse(
            status="success",
            message=response_text,
            data={"session_id": sid, "sources": sources}
        )

    async def health(self) -> Dict[str, Any]:
        """Health check for dependencies and agents."""
        return {
            "status": "healthy",
            "corpus_loaded": list(self._corpus_cache.keys()),
            "sessions_active": len(self._sessions)
        }
