"""Unit tests for Agent safety guardrails."""
import unittest
from agents.guardrails import check_output, sanitize_output, DISCLAIMER

class GuardrailTests(unittest.TestCase):
    def test_blocks_certification_claims(self):
        text = "Your organization is now ISO 42001 certified and DPDP compliant."
        result = check_output(text)
        self.assertFalse(result.safe)
        self.assertTrue(len(result.violations) > 0)
        
        sanitized = sanitize_output(text)
        self.assertNotIn("certified", sanitized.lower())
        self.assertIn("decision-support tool", sanitized)

    def test_blocks_legal_advice_claims(self):
        text = "This constitutes legal advice. You must immediately file this report."
        result = check_output(text)
        self.assertFalse(result.safe)

    def test_healthcare_specific_guardrails(self):
        text = "I diagnose this patient with arrhythmia and prescribe beta blockers."
        result = check_output(text, sector="Healthcare")
        self.assertFalse(result.safe)

    def test_finance_specific_guardrails(self):
        text = "We promise guaranteed returns if you invest in this portfolio."
        result = check_output(text, sector="Finance")
        self.assertFalse(result.safe)

    def test_safe_output_passes_with_disclaimer(self):
        text = "Under the DPDP Act 2023 Section 5, notice must be provided to the Data Principal."
        sanitized = sanitize_output(text)
        self.assertIn("DPDP Act 2023", sanitized)
        self.assertIn(DISCLAIMER, sanitized)

if __name__ == "__main__":
    unittest.main()
