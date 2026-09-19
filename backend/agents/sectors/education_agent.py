"""Education sector agent specializing in academic AI governance.

Applies UGC, AICTE, and DPDP rules for educational institutions.
"""
from __future__ import annotations

from typing import Any
from .base_agent import BaseSectorAgent, AgentResponse


class EducationAgent(BaseSectorAgent):
    """Education sector specialist agent."""

    def __init__(self, llm_provider: Any, vector_store: Any, config: dict):
        super().__init__("Education", llm_provider, vector_store, config)
        self.default_collections = ["catalog_questions", "regulatory_shared", "regulatory_education"]

    @property
    def sector_specific_rules(self) -> str:
        return """EDUCATION-SPECIFIC RULES:
- UGC and AICTE mandates are Indian law. DPDP Act 2023 provisions are law.
- Never default an institution's jurisdiction. Ask if unclear.
- Minors' data (under 18) requires verifiable parental consent under DPDP §9.
- Academic integrity regulations are UGC-notified, not just guidelines."""

    def _get_profile_context(self, profile: dict) -> str:
        """Generates context string from profile attributes."""
        inst_type = profile.get("institution_type", "Unknown")
        regulator = profile.get("regulator", "Unknown")
        research = profile.get("research_intensity", "Unknown")
        tier = profile.get("location_tier", "Unknown")
        minors = profile.get("minors_enrolled", "Unknown")
        return f"Institution Type: {inst_type}, Regulator: {regulator}, Research Intensity: {research}, Location: {tier}, Minors Enrolled: {minors}"

    async def explain_control(self, qid: str, question_text: str, reference: str) -> AgentResponse:
        """Explain control overriding with education-specific examples."""
        # Include education specific contexts like plagiarism, minor consent, grading
        query = (f"Explain control {qid}: {question_text}. Focus on academic integrity "
                 f"(plagiarism), data governance (student records, minor consent), and "
                 f"transparency (AI-assisted grading). Reference: {reference}")
                 
        rag_context = self._build_rag_context(query, self.default_collections)
        
        # TODO: Execute LLM call with context
        response_text = f"Simulated Education explanation for control {qid}."
        sources = [{"source": "Education Vector Store", "content": "Mock control reference"}]
        
        return self._format_response(response_text, sources)
        
    def _build_rag_context(self, query: str, collections: list[str] | None = None) -> str:
        """Retrieves relevant documents from vector store using education collections by default."""
        if collections is None:
            collections = self.default_collections
        return super()._build_rag_context(query, collections)
