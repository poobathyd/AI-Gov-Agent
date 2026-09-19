"""Finance sector agent specializing in financial AI governance.

Applies RBI, SEBI, IRDAI, and DPDP rules for financial institutions.
"""
from __future__ import annotations

from typing import Any
from .base_agent import BaseSectorAgent


class FinanceAgent(BaseSectorAgent):
    """Finance sector specialist agent."""

    def __init__(self, llm_provider: Any, vector_store: Any, config: dict):
        super().__init__("Finance", llm_provider, vector_store, config)
        self.default_collections = ["catalog_questions", "regulatory_shared", "regulatory_finance"]

    @property
    def sector_specific_rules(self) -> str:
        return """FINANCE-SPECIFIC RULES:
- NEVER give financial or investment advice. You advise on GOVERNANCE of AI in finance.
- RBI FREE-AI is a committee report/guidance, NOT a statute. Do not mark FREE-AI-only items as legal gates.
- Adverse action: if AI denies credit, the borrower must receive specific, actionable reasons. This is a real regulatory expectation.
- Model risk management: independent validation is an RBI/global banking expectation for material models.
- SEBI circulars on AI/ML testing are enforceable for SEBI-regulated entities."""

    def _get_profile_context(self, profile: dict) -> str:
        """Generates context string from finance profile attributes."""
        entity_type = profile.get("entity_type", "Unknown")
        regulator = profile.get("primary_regulator", "Unknown")
        credit = profile.get("uses_credit_scoring", "Unknown")
        size = profile.get("size", "Unknown")
        op_us_eu = profile.get("operates_us_eu", "Unknown")
        
        return (f"Entity Type: {entity_type}, Regulator: {regulator}, Credit Scoring: {credit}, "
                f"Size: {size}, Operates US/EU: {op_us_eu}")

    def _build_rag_context(self, query: str, collections: list[str] | None = None) -> str:
        """Retrieves relevant documents from vector store using finance collections by default."""
        if collections is None:
            collections = self.default_collections
        return super()._build_rag_context(query, collections)
