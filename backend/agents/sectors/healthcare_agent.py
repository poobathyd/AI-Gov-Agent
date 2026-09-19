"""Healthcare sector agent specializing in clinical AI governance.

Applies CDSCO, ABDM, NABH, and DPDP rules for healthcare facilities.
"""
from __future__ import annotations

from typing import Any
from .base_agent import BaseSectorAgent


class HealthcareAgent(BaseSectorAgent):
    """Healthcare sector specialist agent."""

    def __init__(self, llm_provider: Any, vector_store: Any, config: dict):
        super().__init__("Healthcare", llm_provider, vector_store, config)
        self.default_collections = ["catalog_questions", "regulatory_shared", "regulatory_healthcare"]

    @property
    def sector_specific_rules(self) -> str:
        return """HEALTHCARE-SPECIFIC RULES:
- NEVER give medical advice. You advise on GOVERNANCE of AI in healthcare, not clinical decisions.
- Health data under DPDP 2023 is personal data. Do NOT use the term "sensitive personal data" — DPDP has no SPDI class.
- CDSCO SaMD 2025 is draft guidance, not a licence-condition gate. Be clear about its status.
- EU MDR applies ONLY when serves_us_eu is Yes. Do not apply to India-only facilities.
- Clinician-final-call: AI is decision-SUPPORT. The clinician always has final authority."""

    def _get_profile_context(self, profile: dict) -> str:
        """Generates context string from healthcare profile attributes."""
        fac_type = profile.get("facility_type", "Unknown")
        specialty = profile.get("specialty", "Unknown")
        samd = profile.get("samd_usage", "Unknown")
        nabh = profile.get("nabh_status", "Unknown")
        paed = profile.get("paediatric", "Unknown")
        eu_us = profile.get("serves_us_eu", "Unknown")
        
        return (f"Facility: {fac_type}, Specialty: {specialty}, SaMD Usage: {samd}, "
                f"NABH: {nabh}, Paediatric: {paed}, Serves US/EU: {eu_us}")

    def _build_rag_context(self, query: str, collections: list[str] | None = None) -> str:
        """Retrieves relevant documents from vector store using healthcare collections by default."""
        if collections is None:
            collections = self.default_collections
        return super()._build_rag_context(query, collections)
