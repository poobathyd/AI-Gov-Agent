"""Evidence Agent — analyzes uploaded evidence against control requirements.

Reads PDF/image evidence, compares against control criteria,
and suggests scores with reasoning. Always for human review.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

@dataclass
class EvidenceAnalysis:
    qid: str
    suggested_score: Optional[int]
    suggested_gate: Optional[str]
    reasoning: str
    evidence_present: List[str]
    evidence_missing: List[str]
    confidence: float
    needs_human_review: bool = True

class EvidenceAgent:
    """Agent for analyzing evidence against control criteria."""

    def __init__(self, llm_provider: Any, vector_store: Any, config: Dict[str, Any]) -> None:
        self.llm_provider = llm_provider
        self.vector_store = vector_store
        self.config = config

    async def analyze_evidence(self, evidence_text: str, question: Dict[str, Any], sector: str) -> EvidenceAnalysis:
        """Compares evidence content against expected evidence for a control."""
        # Simulated analysis for evidence
        return EvidenceAnalysis(
            qid=question.get("id", "unknown"),
            suggested_score=2,
            suggested_gate="Open",
            reasoning="Evidence addresses some points but needs further human evaluation.",
            evidence_present=["Found general policy"],
            evidence_missing=["Specific clauses missing"],
            confidence=0.75,
            needs_human_review=True  # MUST always be true
        )

    async def extract_text_from_pdf(self, pdf_bytes: bytes) -> str:
        """Extracts text using pypdf."""
        # Simulated PDF extraction
        return "Extracted text from PDF."

    async def extract_text_from_image(self, image_bytes: bytes) -> str:
        """Extracts text or returns manual review note."""
        return "Image provided. Manual review needed for visual evidence."

    async def batch_analyze(self, evidence_items: List[Dict[str, Any]]) -> List[EvidenceAnalysis]:
        """Analyze multiple evidence files."""
        results = []
        for item in evidence_items:
            res = await self.analyze_evidence(
                item.get("text", ""),
                item.get("question", {}),
                item.get("sector", "")
            )
            results.append(res)
        return results
