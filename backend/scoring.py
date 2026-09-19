"""Scoring engine: profile-driven applicability, gate compliance, weighted maturity index."""

from datetime import datetime, timezone
import re

# Overlay tags: EU AI Act / EU MDR / US-EU operations apply only when the profile
# actually offers into the US/EU. Do not treat these as India-wide legal duties.
_EU_OVERLAY_RE = re.compile(
    r"EU AI Act|US/EU|EU MDR|(?:^|[\s;/,()])EU(?:$|[\s;/,()])"
)


def _requires_us_eu(tag: str) -> bool:
    return bool(_EU_OVERLAY_RE.search(tag or ""))


def _serves_us_eu(profile) -> bool:
    """Truthy if the org offers into the US/EU (profile.serves_us_eu)."""
    v = profile.get("serves_us_eu")
    if v in (True, "Yes", "Unsure", "true", "TRUE", "Operates in US/EU"):
        return True
    v2 = profile.get("Operates in US/EU")
    return v2 in (True, "Yes", "Unsure")


RATING_BANDS = [(0.8, "Leading"), (0.6, "Established"), (0.4, "Developing"), (0.0, "Nascent")]

# ISO/IEC 42001:2023 areas (management clauses + Annex A control categories).
# Citation only — codes and short category titles, no reproduction of standard text.
ISO_AREAS = [
    ("Cl.4-5", "Context & Leadership"),
    ("Cl.6", "Planning"),
    ("Cl.7", "Support"),
    ("Cl.8", "Operation"),
    ("Cl.9-10", "Performance evaluation & Improvement"),
    ("A.2", "Policies related to AI"),
    ("A.3", "Internal organization"),
    ("A.4", "Resources for AI systems"),
    ("A.5", "Assessing impacts of AI systems"),
    ("A.6", "AI system life cycle"),
    ("A.7", "Data for AI systems"),
    ("A.8", "Information for interested parties"),
    ("A.9", "Use of AI systems"),
    ("A.10", "Third-party & customer relationships"),
]



def iso_utc(dt):
    if dt is None:
        return None
    if isinstance(dt, str):
        return dt
    if getattr(dt, "tzinfo", None) is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def effective_gate_result(r) -> str:
    """Pass | Fail | NA | Unanswered. NA without a written reason is Unanswered."""
    if not r or not getattr(r, "gate_result", None):
        return "Unanswered"
    gr = r.gate_result
    if gr == "NA":
        if not (getattr(r, "comment", None) or "").strip():
            return "Unanswered"
        return "NA"
    if gr in ("Pass", "Fail"):
        return gr
    return "Unanswered"

def iso_coverage(applicable, resp):
    """Per-area ISO/IEC 42001 coverage from the applicable questions and responses."""
    out = []
    for code, label in ISO_AREAS:
        qs = [q for q in applicable
              if code in [t.strip() for t in (getattr(q, "iso42001", "") or "").split(";")]]
        if not qs:
            out.append({"code": code, "label": label, "applicable": 0,
                        "answered": 0, "pct": None, "status": "n/a"})
            continue
        num, den, answered = 0.0, 0, 0
        for q in qs:
            r = resp.get(q.qid)
            if q.qtype == "Gate":
                result = effective_gate_result(r)
                if result == "NA":
                    answered += 1
                    continue
                den += 1
                if result == "Pass":
                    answered += 1
                    num += 1.0
                elif result == "Fail":
                    answered += 1
            else:
                den += 1
                if r and r.score is not None:
                    answered += 1
                    num += r.score / 4.0
        pct = round(num / den * 100, 1) if den else 0.0
        status = "covered" if pct >= 80 else "partial" if pct >= 40 else "gap"
        if answered == 0:
            status = "gap"
        out.append({"code": code, "label": label, "applicable": len(qs),
                    "answered": answered, "pct": pct, "status": status})
    return out


def subsector(sector, profile):
    """Resolve the profile's sub-sector group from its sub-type field.

    Sub-sector-specific questions are tagged applies_to="Sub:<group>" (or a
    ';'-separated list) and only apply when the profile resolves to that group.
    """
    if sector == "Education":
        it = profile.get("institution_type") or ""
        if it in ("Central Univ", "State Univ", "Deemed Univ", "Private Univ", "IIT-NIT-IIIT"):
            return "University"
        if it in ("Autonomous College", "Affiliated College"):
            return "College"
        return "Other"
    if sector == "Healthcare":
        # facility_type values already match the tags: Hospital / Clinic / Diagnostic lab / Telemedicine
        return profile.get("facility_type") or "Other"
    if sector == "Finance":
        et = profile.get("entity_type") or ""
        return {
            "Bank": "Bank",
            "NBFC": "NBFC/Fintech lending",
            "Fintech": "NBFC/Fintech lending",
            "Payment System Operator": "Payments",
            "Broker / AMC": "Markets",
            "Insurer": "Insurance",
        }.get(et, "Other")
    return "Other"


def question_applies(q, profile):
    """Decide if a question applies given the institution profile.

    Sector is checked first: a question only applies within its own sector.
    Each sector then interprets its own applicability tags against the profile.
    """
    sector = profile.get("sector") or "Education"
    if (getattr(q, "sector", None) or "Education") != sector:
        return False

    tag = (q.applies_to or "All")

    if _requires_us_eu(tag) and not _serves_us_eu(profile):
        return False

    if sector == "Education":
        if "AICTE" in tag and profile.get("regulator") not in ("AICTE", "Both"):
            return False
        if "minors" in tag and profile.get("minors_enrolled") not in ("Yes", "Unsure"):
            return False
        if "Large" in tag and profile.get("size") not in ("10k-30k", ">30k"):
            return False
        if "UGC" in tag and profile.get("regulator") not in ("UGC", "Both"):
            return False
        if "Research-intensive" in tag and profile.get("research_intensity") != "High":
            return False
    elif sector == "Healthcare":
        if "Paediatric" in tag and profile.get("paediatric") not in ("Yes", "Unsure"):
            return False
        if "Large providers" in tag and profile.get("size") not in ("100-500 beds", ">500 beds"):
            return False
        if "SaMD" in tag and profile.get("samd_in_use") not in ("Yes", "Unsure"):
            return False
    elif sector == "Finance":
        if "RBI-regulated" in tag and profile.get("regulator") not in ("RBI", "Multiple"):
            return False
        if "SEBI-regulated" in tag and profile.get("regulator") not in ("SEBI", "Multiple"):
            return False
        if "Credit/underwriting" in tag and profile.get("uses_credit_scoring") not in ("Yes", "Unsure"):
            return False
        if "Large / SDF" in tag and profile.get("size") not in ("1L-1Cr customers", "> 1Cr customers"):
            return False

    # Sub-sector targeting: "Sub:<group>[;<group2>]" applies only to that sub-type
    if tag.startswith("Sub:"):
        groups = [g.strip() for g in tag[4:].split(";")]
        if subsector(sector, profile) not in groups:
            return False

    # Focus-area filter (shared across sectors)
    focus = profile.get("focus_areas") or ["All"]
    if "All" in focus:
        return True
    qf = q.focus_areas or "All"
    if qf == "All":
        return True
    return any(f.strip() in focus for f in qf.split(";"))


def module_modifier(module_id, profile):
    """Profile-driven weight modifiers (see Profiling sheet of the assessment model)."""
    mod = 1.0
    if module_id == "M7" and profile.get("research_intensity") == "High":
        mod *= 1.25
    if module_id == "M8" and profile.get("location_tier") in ("Tier-2", "Tier-3"):
        mod *= 1.25
    return mod


def compute_report(modules, questions, responses, profile):
    resp = {r.qid: r for r in responses}
    applicable = [q for q in questions if question_applies(q, profile)]

    gates = []
    for q in (x for x in applicable if x.qtype == "Gate"):
        r = resp.get(q.qid)
        result = effective_gate_result(r)
        gates.append({
            "qid": q.qid, "text": q.text, "reference": q.reference, "result": result,
            "comment": (getattr(r, "comment", None) if r else None),
            "answered_at": iso_utc(getattr(r, "answered_at", None) if r else None),
            "has_evidence": bool(getattr(r, "evidence_path", None) if r else None),
            "source_url": getattr(q, "source_url", None),
            "sources": getattr(q, "sources", None),
            "reviewed_on": getattr(q, "reviewed_on", None),
        })
    n_pass = sum(1 for g in gates if g["result"] == "Pass")
    n_na = sum(1 for g in gates if g["result"] == "NA")
    n_fail = sum(1 for g in gates if g["result"] == "Fail")
    n_unans = sum(1 for g in gates if g["result"] == "Unanswered")
    gates_failed = n_fail + n_unans
    all_na = len(gates) > 0 and n_na == len(gates)
    compliant = (n_fail == 0 and n_unans == 0) and (n_pass >= 1 or len(gates) == 0)

    module_scores, total_w, total_pts = [], 0.0, 0.0
    maturity_unanswered = 0
    maturity_applicable = 0
    for m in modules:
        mqs = [q for q in applicable if q.module_id == m.id and q.qtype == "Maturity"]
        if not mqs:
            continue
        parts = []
        unanswered = 0
        for q in mqs:
            r = resp.get(q.qid)
            w = q.weight if q.weight is not None else 2
            if r and r.score is not None:
                parts.append((r.score, w))
            else:
                parts.append((0, w))
                unanswered += 1
        avg = sum(s * w for s, w in parts) / sum(w for _, w in parts)
        pct = avg / 4.0
        w = m.base_weight * module_modifier(m.id, profile)
        total_w += w
        total_pts += pct * w
        maturity_unanswered += unanswered
        maturity_applicable += len(mqs)
        module_scores.append({
            "module_id": m.id, "module": m.name, "score_pct": round(pct * 100, 1),
            "maturity_avg": round(avg, 2), "weight": round(w, 2),
            "answered": len(mqs) - unanswered, "applicable": len(mqs),
            "unanswered": unanswered,
        })

    overall = (total_pts / total_w) if total_w else 0.0
    rating = next(label for cutoff, label in RATING_BANDS if overall >= cutoff)
    if not compliant and rating in ("Leading", "Established"):
        rating = "Developing"

    if all_na:
        compliance_note = (
            "Applicability was not established: every applicable gate was marked NA. "
            "The result is not treated as compliant until at least one gate is Pass."
        )
    elif gates_failed:
        compliance_note = (
            f"{gates_failed} gate(s) failed or unanswered. "
            "The rating is capped until these are resolved."
        )
    else:
        compliance_note = None

    return {
        "overall_pct": round(overall * 100, 1),
        "rating": rating,
        "compliant": compliant,
        "compliance_note": compliance_note,
        "gates_failed": gates_failed,
        "gates_unanswered": n_unans,
        "gates_na": n_na,
        "gates_pass": n_pass,
        "all_gates_na": all_na,
        "maturity_unanswered": maturity_unanswered,
        "maturity_applicable": maturity_applicable,
        "gates": gates,
        "modules": module_scores,
        "roadmap": build_roadmap(applicable, resp, gates),
        "iso42001": iso_coverage(applicable, resp),
    }


def build_roadmap(applicable, resp, gates):
    """Bucket gaps into remediation horizons (rules from the Report Blueprint)."""
    buckets = {"0-3 months (critical)": [], "3-6 months": [], "6-12 months": [], "Strategic": []}
    for g in gates:
        if g["result"] in ("Fail", "Unanswered"):
            buckets["0-3 months (critical)"].append(f'{g["qid"]}: {g["text"]}')
    for q in (x for x in applicable if x.qtype == "Maturity"):
        r = resp.get(q.qid)
        s = r.score if r and r.score is not None else 0
        item = f"{q.qid}: {q.text}"
        if s <= 1 and q.weight == 3:
            buckets["0-3 months (critical)"].append(item)
        elif s <= 1 or (s == 2 and q.weight == 3):
            buckets["3-6 months"].append(item)
        elif s == 2:
            buckets["6-12 months"].append(item)
        elif s == 3:
            buckets["Strategic"].append(item)
    return buckets
