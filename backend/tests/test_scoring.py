"""Offline tests for non-gameable scoring and gate NA rules."""
import json
import unittest
from pathlib import Path
from types import SimpleNamespace

from scoring import compute_report, effective_gate_result, question_applies


def Q(**kw):
    defaults = dict(
        qid="X", module_id="M1", qtype="Maturity", text="control",
        reference="ref", applies_to="All", focus_areas="All", weight=2,
        sector="Education", iso42001="", source_url=None, sources=None, reviewed_on=None,
    )
    defaults.update(kw)
    return SimpleNamespace(**defaults)


def M(**kw):
    defaults = dict(id="M1", name="Governance", base_weight=1.0)
    defaults.update(kw)
    return SimpleNamespace(**defaults)


def R(**kw):
    defaults = dict(
        qid="X", score=None, gate_result=None, comment=None,
        evidence_path=None, answered_at=None,
    )
    defaults.update(kw)
    return SimpleNamespace(**defaults)


PROFILE = {
    "sector": "Education", "institution_type": "State Univ", "regulator": "Both",
    "size": "2k-10k", "research_intensity": "Medium", "location_tier": "Tier-1",
    "minors_enrolled": "No", "focus_areas": ["All"],
}


class UnansweredMaturityTests(unittest.TestCase):
    def test_unanswered_maturity_included_as_zero(self):
        modules = [M()]
        questions = [
            Q(qid="GL-1", weight=2),
            Q(qid="GL-2", weight=2),
        ]
        # Only GL-1 scored Optimized (4). Old behaviour omitted GL-2 from the average.
        responses = [R(qid="GL-1", score=4)]
        report = compute_report(modules, questions, responses, PROFILE)
        self.assertEqual(report["modules"][0]["applicable"], 2)
        self.assertEqual(report["modules"][0]["answered"], 1)
        self.assertEqual(report["modules"][0]["unanswered"], 1)
        self.assertEqual(report["maturity_unanswered"], 1)
        # (4*2 + 0*2) / 4 = 2.0  => 50%
        self.assertEqual(report["modules"][0]["maturity_avg"], 2.0)
        self.assertEqual(report["modules"][0]["score_pct"], 50.0)
        self.assertEqual(report["overall_pct"], 50.0)

    def test_all_answered_still_averages_normally(self):
        modules = [M()]
        questions = [Q(qid="GL-1", weight=2), Q(qid="GL-2", weight=2)]
        responses = [R(qid="GL-1", score=4), R(qid="GL-2", score=0)]
        report = compute_report(modules, questions, responses, PROFILE)
        self.assertEqual(report["modules"][0]["unanswered"], 0)
        self.assertEqual(report["modules"][0]["maturity_avg"], 2.0)


class GateNaTests(unittest.TestCase):
    def test_na_without_comment_is_unanswered(self):
        self.assertEqual(effective_gate_result(R(gate_result="NA", comment=None)), "Unanswered")
        self.assertEqual(effective_gate_result(R(gate_result="NA", comment="  ")), "Unanswered")
        self.assertEqual(effective_gate_result(R(gate_result="NA", comment="Not in scope")), "NA")

    def test_na_without_comment_fails_compliance(self):
        modules = [M()]
        questions = [Q(qid="G-1", qtype="Gate", text="duty")]
        responses = [R(qid="G-1", gate_result="NA", comment="")]
        report = compute_report(modules, questions, responses, PROFILE)
        self.assertEqual(report["gates"][0]["result"], "Unanswered")
        self.assertFalse(report["compliant"])
        self.assertEqual(report["gates_unanswered"], 1)
        self.assertGreaterEqual(report["gates_failed"], 1)

    def test_all_na_with_reasons_is_not_compliant(self):
        modules = [M()]
        questions = [
            Q(qid="G-1", qtype="Gate", text="duty one"),
            Q(qid="G-2", qtype="Gate", text="duty two"),
        ]
        responses = [
            R(qid="G-1", gate_result="NA", comment="Does not apply: no AI system in production."),
            R(qid="G-2", gate_result="NA", comment="Out of regulatory perimeter."),
        ]
        report = compute_report(modules, questions, responses, PROFILE)
        self.assertTrue(report["all_gates_na"])
        self.assertFalse(report["compliant"])
        self.assertEqual(report["gates_failed"], 0)
        self.assertIn("Applicability was not established", report["compliance_note"])

    def test_pass_plus_na_with_reason_can_be_compliant(self):
        modules = [M()]
        questions = [
            Q(qid="G-1", qtype="Gate", text="duty one"),
            Q(qid="G-2", qtype="Gate", text="duty two"),
            Q(qid="GL-1", qtype="Maturity", score_ignore=True),
        ]
        responses = [
            R(qid="G-1", gate_result="Pass", comment="policy on file"),
            R(qid="G-2", gate_result="NA", comment="No minors enrolled."),
            R(qid="GL-1", score=2),
        ]
        report = compute_report(modules, questions, responses, PROFILE)
        self.assertTrue(report["compliant"])
        self.assertFalse(report["all_gates_na"])

    def test_zero_applicable_gates_is_compliant(self):
        modules = [M()]
        questions = [Q(qid="GL-1", qtype="Maturity")]
        responses = [R(qid="GL-1", score=3)]
        report = compute_report(modules, questions, responses, PROFILE)
        self.assertEqual(report["gates"], [])
        self.assertTrue(report["compliant"])

    def test_failed_gate_caps_leading_to_developing(self):
        modules = [M()]
        questions = [
            Q(qid="G-1", qtype="Gate", text="duty"),
            Q(qid="GL-1", qtype="Maturity", weight=2),
        ]
        responses = [R(qid="G-1", gate_result="Fail"), R(qid="GL-1", score=4)]
        report = compute_report(modules, questions, responses, PROFILE)
        self.assertFalse(report["compliant"])
        self.assertEqual(report["rating"], "Developing")
        self.assertEqual(report["overall_pct"], 100.0)



class CatalogLegalApplicabilityTests(unittest.TestCase):
    """SDF DPIA, EU overlay, and demoted FREE-AI/draft gates."""

    def _seed_questions(self):
        root = Path(__file__).resolve().parents[1] / "seed_data"
        out = {}
        for qfile in root.glob("questions*.json"):
            for q in json.loads(qfile.read_text(encoding="utf-8")):
                out[q["qid"]] = q
        return out

    def test_demoted_qid_is_maturity_after_seed_parse(self):
        qs = self._seed_questions()
        for qid in ("F-GV-1", "F-CP-1", "H-MD-1", "SD-01"):
            self.assertEqual(qs[qid]["qtype"], "Maturity", qid)

    def test_sdf_dpia_not_applied_to_small_education(self):
        # DG-6 is the DPDP s.10 SDF/DPIA control; RM-3 is AIMS for All.
        dg6 = Q(qid="DG-6", qtype="Maturity", applies_to="Large institutions (Profiling Q3)")
        rm3 = Q(qid="RM-3", qtype="Maturity", applies_to="All")
        small = dict(PROFILE)
        small["size"] = "2k-10k"
        self.assertFalse(question_applies(dg6, small))
        self.assertTrue(question_applies(rm3, small))
        large = dict(PROFILE)
        large["size"] = "10k-30k"
        self.assertTrue(question_applies(dg6, large))

    def test_eu_tagged_skipped_when_serves_us_eu_false(self):
        q = Q(qid="H-MD-6", sector="Healthcare", applies_to="US/EU", qtype="Maturity")
        hc = {
            "sector": "Healthcare", "facility_type": "Hospital",
            "size": "100-500 beds", "paediatric": "No", "samd_in_use": "Yes",
            "serves_us_eu": "No", "focus_areas": ["All"],
        }
        self.assertFalse(question_applies(q, hc))
        hc_yes = dict(hc)
        hc_yes["serves_us_eu"] = "Yes"
        self.assertTrue(question_applies(q, hc_yes))

    def test_existing_rbi_and_samd_tags_unchanged(self):
        rbi_q = Q(qid="F-GV-1", sector="Finance", applies_to="RBI-regulated only", qtype="Maturity")
        fin = {
            "sector": "Finance", "entity_type": "Bank", "regulator": "RBI",
            "uses_credit_scoring": "Yes", "size": "1L-1Cr customers",
            "serves_us_eu": "No", "focus_areas": ["All"],
        }
        self.assertTrue(question_applies(rbi_q, fin))
        fin_sebi = dict(fin)
        fin_sebi["regulator"] = "SEBI"
        self.assertFalse(question_applies(rbi_q, fin_sebi))

        samd = Q(qid="H-MD-1", sector="Healthcare",
                 applies_to="SaMD/AI-ML clinical tool in use only", qtype="Maturity")
        hc = {
            "sector": "Healthcare", "facility_type": "Hospital",
            "size": "100-500 beds", "paediatric": "No", "samd_in_use": "No",
            "serves_us_eu": "No", "focus_areas": ["All"],
        }
        self.assertFalse(question_applies(samd, hc))
        hc["samd_in_use"] = "Yes"
        self.assertTrue(question_applies(samd, hc))



if __name__ == "__main__":
    unittest.main()
