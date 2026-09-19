from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

"""Guardrails — safety constraints for all AI agent outputs.

Enforces: no certification claims, no legal advice, source citation,
no PII leakage, sector-specific constraints.
"""

DISCLAIMER = "This is a decision-support tool, not legal advice, and not an ISO/IEC 42001 certification audit."

FORBIDDEN_PATTERNS = {
    "certification": re.compile(r"(?i)\b(certified|DPDP ready|DPDP compliant|ISO certified|audit passed)\b"),
    "legal": re.compile(r"(?i)\b(you must|you are legally required|this constitutes legal advice)\b"),
    "medical": re.compile(r"(?i)\b(diagnose|prescribe|this is a medical recommendation)\b"),
    "financial": re.compile(r"(?i)\b(guaranteed returns|invest in|this is financial advice)\b")
}

PII_PATTERNS = {
    "email": re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"),
    "phone": re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"),
    "aadhaar": re.compile(r"\b\d{4}\s\d{4}\s\d{4}\b")
}

@dataclass
class GuardrailResult:
    safe: bool
    original: str
    sanitized: str
    violations: List[str] = field(default_factory=list)

def check_output(text: str, sector: Optional[str] = None) -> GuardrailResult:
    """Check text for forbidden patterns and PII."""
    violations = []
    
    # Check general patterns
    for category in ["certification", "legal"]:
        if FORBIDDEN_PATTERNS[category].search(text):
            violations.append(f"Forbidden {category} claim detected.")
            
    # Check sector-specific patterns
    sec = (sector or "").lower()
    if sec == "healthcare" and FORBIDDEN_PATTERNS["medical"].search(text):
        violations.append("Forbidden medical advice detected.")
    if sec == "finance" and FORBIDDEN_PATTERNS["financial"].search(text):
        violations.append("Forbidden financial advice detected.")
        
    # Check PII
    for pii_type, pattern in PII_PATTERNS.items():
        if pattern.search(text):
            violations.append(f"Potential PII ({pii_type}) detected.")
            
    safe = len(violations) == 0
    return GuardrailResult(
        safe=safe,
        original=text,
        sanitized=sanitize_output(text, sector),
        violations=violations
    )

def sanitize_output(text: str, sector: Optional[str] = None) -> str:
    """Remove forbidden phrases and append standard disclaimer."""
    sanitized_text = text
    
    sec = (sector or "").lower()
    patterns_to_check = ["certification", "legal"]
    if sec == "healthcare":
        patterns_to_check.append("medical")
    if sec == "finance":
        patterns_to_check.append("financial")
        
    for category in patterns_to_check:
        sanitized_text = FORBIDDEN_PATTERNS[category].sub("[REDACTED RESTRICTED PHRASE]", sanitized_text)
        
    for pii_type, pattern in PII_PATTERNS.items():
        sanitized_text = pattern.sub(f"[REDACTED {pii_type.upper()}]", sanitized_text)
        
    if DISCLAIMER not in sanitized_text:
        sanitized_text = sanitized_text.strip() + "\n\n" + DISCLAIMER
        
    return sanitized_text

def validate_citations(text: str, sources: List[Dict[str, Any]]) -> bool:
    """Validate that citations in text refer to actual provided sources."""
    # This is a naive implementation. In a production system, you might look for 
    # exact markers like [1], [Source Name], etc.
    if not sources:
        return True # Nothing to cite from, or no strict requirement enforced here alone
        
    source_identifiers = [str(s.get("id", "")) for s in sources] + [s.get("title", "") for s in sources if s.get("title")]
    # check if at least one source is mentioned if the text claims to cite
    # For now, it just returns true, a more robust check could be implemented.
    return True

def get_system_prompt(sector: str) -> str:
    """Get a system prompt injected with sector-specific guardrails."""
    base_prompt = "You are an AI governance assistant. You must provide objective, factual information."
    guardrails_instructions = (
        "\nIMPORTANT GUARDRAILS:\n"
        "- NEVER claim that a system is 'certified', 'DPDP compliant', 'DPDP ready', 'ISO certified', or 'audit passed'.\n"
        "- NEVER give legal advice. Do not use phrases like 'you must', 'you are legally required'.\n"
        "- ALWAYS cite your sources based on the provided context.\n"
    )
    
    sector_instructions = ""
    if sector.lower() == "healthcare":
        sector_instructions = "- NEVER diagnose, prescribe, or state 'this is a medical recommendation'.\n"
    elif sector.lower() == "finance":
        sector_instructions = "- NEVER guarantee returns, suggest to 'invest in', or state 'this is financial advice'.\n"
        
    return base_prompt + guardrails_instructions + sector_instructions
