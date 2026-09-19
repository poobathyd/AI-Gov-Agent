"""Free public-site scanner (top-of-funnel).

Outside-in heuristic check of a website's *publicly visible* AI-governance and
data-protection signals. It only sees what's on the page — it is NOT a full
audit. Fetching is separated from analysis so the analysis is unit-testable.
"""
import ipaddress
import re
import socket
import urllib.request
from urllib.parse import urljoin, urlparse

UA = "Mozilla/5.0 (compatible; AIGovern-FreeScan/1.0)"
POLICY_HINTS = ["privacy", "cookie", "terms", "grievance", "data-protection",
                "data protection", "legal", "disclosure", "policy", "gdpr"]


class BlockedURL(ValueError):
    """Scan target is not a public http(s) URL."""


_BLOCKED_HOSTS = {
    "localhost",
    "localhost.localdomain",
    "ip6-localhost",
    "ip6-loopback",
    "local",
    "metadata.google.internal",
}


def _is_blocked_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if ip.version == 6 and getattr(ip, "ipv4_mapped", None) is not None:
        return _is_blocked_ip(ip.ipv4_mapped)
    return bool(
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def _normalize_host(host: str) -> str:
    h = (host or "").strip().lower().rstrip(".")
    if h.startswith("[") and h.endswith("]"):
        h = h[1:-1]
    return h


def _host_blocked_no_dns(host: str) -> bool:
    h = _normalize_host(host)
    if not h:
        return True
    if h in _BLOCKED_HOSTS or h.endswith(".localhost") or h.endswith(".local"):
        return True
    try:
        return _is_blocked_ip(ipaddress.ip_address(h))
    except ValueError:
        return False


def _host_resolves_blocked(host: str) -> bool:
    h = _normalize_host(host)
    try:
        infos = socket.getaddrinfo(h, None)
    except OSError:
        return False  # unresolvable: let fetch report a reachability error
    for info in infos:
        addr = info[4][0]
        try:
            if _is_blocked_ip(ipaddress.ip_address(addr)):
                return True
        except ValueError:
            continue
    return False


def assert_public_http_url(url: str, *, resolve: bool = True) -> str:
    """Raise BlockedURL unless *url* is a public http(s) target.

    ``resolve=False`` skips DNS (for offline tests of the syntactic/IP checks).
    """
    raw = (url or "").strip()
    if not raw:
        raise BlockedURL("Enter a website URL.")
    parsed = urlparse(raw)
    scheme = (parsed.scheme or "").lower()
    if scheme not in ("http", "https"):
        raise BlockedURL("Only public http(s) URLs can be scanned.")
    host = parsed.hostname
    if not host or parsed.username is not None or parsed.password is not None:
        raise BlockedURL(
            "That URL is not allowed. Scan a public website, not a local or private address."
        )
    if _host_blocked_no_dns(host) or (resolve and _host_resolves_blocked(host)):
        raise BlockedURL(
            "That URL is not allowed. Scan a public website, not a local or private address."
        )
    return raw


class _PublicRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        assert_public_http_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


# ---------------- fetching ----------------

def _fetch(url, timeout=8):
    assert_public_http_url(url)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    opener = urllib.request.build_opener(_PublicRedirect)
    with opener.open(req, timeout=timeout) as r:
        ctype = r.headers.get_content_type()
        if "html" not in ctype and "text" not in ctype:
            return "", r.geturl()
        raw = r.read(800_000)
        charset = r.headers.get_content_charset() or "utf-8"
        return raw.decode(charset, "ignore"), r.geturl()


def _links(html, base):
    out = []
    for m in re.finditer(r'href=["\']([^"\']+)["\']', html, re.I):
        out.append(urljoin(base, m.group(1)))
    return out


def text_of(html):
    html = re.sub(r"<script.*?</script>", " ", html, flags=re.S | re.I)
    html = re.sub(r"<style.*?</style>", " ", html, flags=re.S | re.I)
    txt = re.sub(r"<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", txt).lower()


# ---------------- detection helpers ----------------

def _has(corpus, *terms):
    return any(t in corpus for t in terms)


def detect_sector(corpus):
    edu = ["university", "college", "institute of technology", "admission", "syllabus",
           "faculty", "campus", "b.tech", "semester", "ugc", "aicte", "students", "academic"]
    health = ["hospital", "clinic", "patient", "diagnostic", "healthcare", "physician", "appointment with a doctor"]
    fin = ["nbfc", "loan", "deposit", "mutual fund", "credit card", "fintech", "payments", "banking", "insurance premium"]
    score = {
        "Education": sum(t in corpus for t in edu),
        "Healthcare": sum(t in corpus for t in health),
        "Finance": sum(t in corpus for t in fin),
    }
    best = max(score, key=score.get)
    return best if score[best] >= 2 else "General"


def detect_jurisdiction(domain, corpus):
    d = (domain or "").lower()
    eu_tlds = (".uk", ".eu", ".de", ".fr", ".it", ".es", ".nl", ".ie", ".se", ".fi", ".dk", ".pl")
    if d.endswith(".in") or ".ac.in" in d or ".edu.in" in d or _has(corpus, "dpdp", "digital personal data protection", "reserve bank of india"):
        return "India"
    if d.endswith(eu_tlds) or _has(corpus, "gdpr", "general data protection regulation", "supervisory authority"):
        return "EU"
    if d.endswith(".us") or d.endswith(".edu") or _has(corpus, "ccpa", "cpra", "do not sell my personal information"):
        return "US"
    return "Unknown"


def _edu_regulator(corpus):
    tech = ["aicte", "engineering", "polytechnic", "diploma", "b.tech", "m.tech", "technical education"]
    return "AICTE" if sum(t in corpus for t in tech) >= 1 else "UGC"


# framework/regulator context shown to the user (label + link)
FW = {
    "DPDP": ("DPDP Act 2023", "https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf"),
    "MeitY": ("India AI Governance Guidelines", "https://static.pib.gov.in/WriteReadData/specificdocs/documents/2025/nov/doc2025115685601.pdf"),
    "GDPR": ("EU GDPR", "https://eur-lex.europa.eu/eli/reg/2016/679/oj"),
    "EUAI": ("EU AI Act", "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32024R1689"),
    "CCPA": ("CCPA / CPRA", "https://oag.ca.gov/privacy/ccpa"),
    "NIST": ("NIST AI RMF", "https://www.nist.gov/itl/ai-risk-management-framework"),
    "ISO": ("ISO/IEC 42001", "https://www.iso.org/standard/81230.html"),
    "UGC": ("UGC", "https://www.ugc.gov.in/"),
    "AICTE": ("AICTE", "https://www.aicte-india.org/"),
    "RBI": ("RBI FREE-AI", "https://rbidocs.rbi.org.in/rdocs/PublicationReport/Pdfs/FREEAIR130820250A24FF2D4578453F824C72ED9F5D5851.PDF"),
    "SEBI": ("SEBI AI/ML", "https://www.sebi.gov.in/"),
    "CDSCO": ("CDSCO SaMD", "https://cdsco.gov.in/"),
}


def framework_set(sector, jurisdiction, corpus):
    """Chips for frameworks we actually apply. Unknown jurisdiction is not India/DPDP.

    Sector-regulator chips: only Education+India UGC/AICTE is implemented.
    RBI/SEBI/CDSCO are not listed as assessed.
    """
    keys = ["ISO"]
    if jurisdiction == "India":
        keys += ["DPDP", "MeitY"]
        if sector == "Education":
            keys.append(_edu_regulator(corpus))
    elif jurisdiction == "EU":
        keys += ["GDPR", "EUAI"]
    elif jurisdiction == "US":
        keys += ["CCPA", "NIST"]
    seen, out = set(), []
    for k in keys:
        if k in FW and k not in seen:
            seen.add(k)
            out.append({"label": FW[k][0], "url": FW[k][1]})
    return out


# ---------------- controls ----------------

def _res(ok, partial=False):
    return "Pass" if ok else ("Partial" if partial else "Fail")


def _law_label(jurisdiction):
    return {"India": "DPDP", "EU": "GDPR", "US": "CCPA"}.get(jurisdiction, "surface scan")


def run_controls(corpus, pages_found, sector, jurisdiction):
    priv_page = any(("privacy" in u.lower()) for u, _ in pages_found)
    cmp_vendors = ["onetrust", "cookieyes", "cookiebot", "cookieconsent", "termly",
                   "quantcast", "osano", "iubenda", "usercentrics"]
    controls = []
    law = _law_label(jurisdiction)

    def add(key, label, result, detail, weight, framework):
        controls.append({"key": key, "label": label, "result": result,
                         "detail": detail, "weight": weight, "framework": framework})

    # 1. Privacy policy
    if priv_page and _has(corpus, "personal data", "personal information", "we collect"):
        add("privacy", "Privacy policy published", "Pass", "A privacy policy covering personal data was found.", 3, law)
    elif priv_page or _has(corpus, "privacy policy"):
        add("privacy", "Privacy policy published", "Partial", "A privacy page exists but lacks clear data-handling detail.", 3, law)
    else:
        add("privacy", "Privacy policy published", "Fail", "No privacy policy was found on the public site.", 3, law)

    # 2. AI-use disclosure
    ai_terms = _has(corpus, "artificial intelligence", "ai-powered", "ai powered", "machine learning", "chatbot", "automated decision")
    ai_disc = _has(corpus, "we use ai", "use of ai", "ai is used", "automated decision", "ai-assisted", "powered by ai")
    add("ai_disclosure", "AI-use disclosure",
        _res(ai_disc, partial=ai_terms),
        "AI use is clearly disclosed to visitors." if ai_disc else
        ("AI/automation is mentioned but not clearly disclosed as decision-making." if ai_terms else
         "No disclosure that AI or automated systems are used."),
        3, "AI disclosure")

    # 3. Cookie consent
    has_cmp = _has(corpus, *cmp_vendors)
    has_banner = _has(corpus, "accept cookies", "reject cookies", "cookie preferences", "manage cookies", "we use cookies")
    cookie_ok = has_cmp or (has_banner and _has(corpus, "reject", "manage", "preferences"))
    cookie_detail = ("A consent manager / opt-in-out cookie control was detected." if has_cmp
                     else "Cookie opt-in/opt-out controls were detected." if cookie_ok
                     else "A cookie notice exists but opt-in/opt-out is unclear." if has_banner
                     else "No cookie consent banner or preference control found.")
    add("cookie", "Cookie consent mechanism", _res(cookie_ok, partial=has_banner), cookie_detail, 2, law)

    # 4. Grievance officer / DPO
    officer = _has(corpus, "grievance officer", "data protection officer", "nodal officer", "dpo")
    contact = bool(re.search(r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}", corpus)) or _has(corpus, "grievance", "contact us")
    add("grievance", "Grievance officer / DPO",
        _res(officer, partial=contact),
        "A named grievance officer / DPO with contact is published." if officer else
        ("A general contact exists but no designated grievance officer / DPO." if contact else
         "No grievance officer or contact channel found."),
        2, law)

    # 5. Data-principal rights
    rights = _has(corpus, "right to access", "request deletion", "erasure", "correct your data",
                  "your rights", "withdraw consent", "data subject rights", "data principal")
    add("rights", "Data rights & consent withdrawal",
        _res(rights),
        "Rights (access/correct/erase/withdraw) are described." if rights else
        "No description of how users exercise their data rights.",
        2, law)

    # 6. Retention disclosure
    ret = _has(corpus, "retention", "how long we keep", "retain your", "retention period")
    add("retention", "Data retention disclosed",
        _res(ret),
        "A data-retention statement was found." if ret else
        "No data-retention period disclosed.",
        1, law)

    # 7. Jurisdiction primary law signal — only when jurisdiction is known or the page cites that law.
    cited_dpdp = _has(corpus, "digital personal data protection", "dpdp")
    cited_gdpr = _has(corpus, "gdpr", "lawful basis", "general data protection regulation")
    cited_ccpa = _has(corpus, "ccpa", "cpra", "do not sell")
    if jurisdiction == "India" or cited_dpdp:
        add("dpdp", "DPDP Act referenced", _res(cited_dpdp),
            "The site references the DPDP Act / Rules." if cited_dpdp else
            "No reference to India's DPDP Act was found on the public HTML.",
            2, "DPDP")
    elif jurisdiction == "EU" or cited_gdpr:
        add("gdpr", "GDPR referenced", _res(cited_gdpr),
            "The site references the GDPR / lawful basis." if cited_gdpr else
            "No reference to the GDPR was found on the public HTML.",
            2, "GDPR")
    elif jurisdiction == "US" or cited_ccpa:
        add("ccpa", "CCPA/CPRA referenced", _res(cited_ccpa),
            "The site references CCPA/CPRA rights." if cited_ccpa else
            "No reference to CCPA/CPRA was found on the public HTML.",
            2, "CCPA")

    # 8. Sector-specific: only Education + India UGC/AICTE is implemented.
    if sector == "Education" and jurisdiction == "India":
        reg = _edu_regulator(corpus)
        mand = _has(corpus, "anti-ragging", "grievance redressal", "internal complaints committee",
                    "mandatory disclosure", "iqac", "approval")
        add("edu_reg", f"{reg} mandatory disclosures",
            _res(mand and _has(corpus, "anti-ragging"), partial=mand),
            f"{reg}-style mandatory disclosures (anti-ragging, grievance redressal, approvals) are present." if mand else
            f"Missing {reg} mandatory disclosures (anti-ragging, grievance redressal, approvals).",
            2, reg)

    return controls


# ---------------- scoring + orchestration ----------------

def score_controls(controls):
    val = {"Pass": 1.0, "Partial": 0.5, "Fail": 0.0}
    num = sum(val[c["result"]] * c["weight"] for c in controls if c["result"] != "N/A")
    den = sum(c["weight"] for c in controls if c["result"] != "N/A")
    pct = round(num / den * 100) if den else 0
    risk = "LOW" if pct >= 70 else "MEDIUM" if pct >= 40 else "HIGH"
    return pct, risk


def analyze(pages, final_url):
    """Pure analysis over already-fetched pages: list[(url, html)]."""
    corpus = " ".join(text_of(h) for _, h in pages if h)
    domain = urlparse(final_url).netloc
    sector = detect_sector(corpus)
    jurisdiction = detect_jurisdiction(domain, corpus)
    controls = run_controls(corpus, pages, sector, jurisdiction)
    pct, risk = score_controls(controls)
    gaps = [c for c in controls if c["result"] in ("Fail", "Partial")]
    gaps.sort(key=lambda c: (c["result"] != "Fail", -c["weight"]))
    return {
        "url": final_url,
        "domain": domain,
        "pages_scanned": len(pages),
        "sector": sector,
        "jurisdiction": jurisdiction,
        "score": pct,
        "risk": risk,
        "frameworks": framework_set(sector, jurisdiction, corpus),
        "controls": controls,
        "top_gaps": gaps[:6],
    }


def report_pdf(result, assessment_url="http://localhost:3000/assess", company=None):
    """Render the free-scan result as a branded PDF (bytes). Lazy-imports reportlab."""
    import io
    from datetime import date
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                    TableStyle, HRFlowable)

    NAVY = colors.HexColor("#1f3864")
    GREY = colors.HexColor("#5a6472")
    rc = {"Pass": colors.HexColor("#2e7d32"), "Partial": colors.HexColor("#b26a00"),
          "Fail": colors.HexColor("#c62828"), "N/A": GREY}
    risk_c = {"LOW": colors.HexColor("#2e7d32"), "MEDIUM": colors.HexColor("#b26a00"),
              "HIGH": colors.HexColor("#c62828")}.get(result.get("risk"), GREY)

    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], fontSize=18, textColor=NAVY, spaceAfter=2)
    sub = ParagraphStyle("sub", parent=ss["Normal"], fontSize=9, textColor=GREY)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=12, textColor=NAVY, spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("body", parent=ss["Normal"], fontSize=9.5, leading=13)
    small = ParagraphStyle("small", parent=ss["Normal"], fontSize=8, textColor=GREY, leading=11)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=18 * mm, bottomMargin=16 * mm,
                            leftMargin=18 * mm, rightMargin=18 * mm,
                            title="AIGovern public-site surface scan",
                            subject="Outside-in heuristic of public HTML — not a legal finding")
    el = []
    el.append(Paragraph("AIGovern — Public-site surface scan", h1))
    who = company or result.get("domain", "")
    el.append(Paragraph(f"{who} &nbsp;·&nbsp; {result.get('url','')} &nbsp;·&nbsp; {date.today():%d %b %Y}", sub))
    el.append(Spacer(1, 8))
    el.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#e2e7ee")))
    el.append(Spacer(1, 8))

    score_tbl = Table([[Paragraph(f'<font size=26 color="#1f3864"><b>{result.get("score",0)}</b></font>'
                                  '<font size=11 color="#5a6472">/100</font>', body),
                        Paragraph(f'<font color="{risk_c.hexval()}"><b>{result.get("risk","")}</b> RISK</font><br/>'
                                  f'<font size=8 color="#5a6472">Detected: {result.get("sector")} · {result.get("jurisdiction")} · '
                                  f'{result.get("pages_scanned",0)} page(s) scanned</font>', body)]],
                       colWidths=[38 * mm, None])
    score_tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    el.append(score_tbl)

    fw = ", ".join(f["label"] for f in result.get("frameworks", []))
    if fw:
        el.append(Spacer(1, 4))
        el.append(Paragraph(f"<b>Signals considered:</b> {fw} — heuristic chips, not a legal finding.", small))

    el.append(Paragraph("Public HTML surface signals", h2))
    rows = [[Paragraph("<b>Control</b>", small), Paragraph("<b>Result</b>", small), Paragraph("<b>Detail</b>", small)]]
    style = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e7ee")),
             ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f4f6f9")),
             ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
             ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    for i, c in enumerate(result.get("controls", []), start=1):
        rows.append([Paragraph(c["label"] + f'<br/><font size=7 color="#8593ab">{c["framework"]}</font>', small),
                     Paragraph(f'<b>{c["result"]}</b>', small),
                     Paragraph(c["detail"], small)])
        style.append(("TEXTCOLOR", (1, i), (1, i), rc.get(c["result"], GREY)))
    t = Table(rows, colWidths=[52 * mm, 20 * mm, None])
    t.setStyle(TableStyle(style))
    el.append(t)

    gaps = result.get("top_gaps", [])
    if gaps:
        el.append(Paragraph("Priority gaps (surface HTML only)", h2))
        for g in gaps:
            el.append(Paragraph(f"• <b>{g['label']}</b> — {g['detail']}", body))

    el.append(Spacer(1, 12))
    cta = Table([[Paragraph(
        "<b>This is a surface scan of publicly visible HTML.</b> It does not execute JavaScript, "
        "does not set cookies, and is not a compliance verdict or legal finding. It cannot see "
        "internal AI practices (model validation, human oversight, board policy, bias testing). "
        "For a structured self-assessment "
        f'(gates, ISO/IEC 42001 mapping, roadmap):<br/><font color="#1f3864">{assessment_url}</font>',
        body)]], colWidths=[None])
    cta.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f7f9fc")),
                             ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#e2e7ee")),
                             ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                             ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))
    el.append(cta)
    el.append(Spacer(1, 10))
    el.append(Paragraph("AIGovern · Decision-support tool, not legal advice. Signals reflect only publicly "
                        "visible HTML at scan time — not the laws that apply to you as a legal conclusion.", small))

    doc.build(el)
    return buf.getvalue()


def scan(url):
    url = (url or "").strip()
    if not url:
        raise BlockedURL("Enter a website URL.")
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    assert_public_http_url(url)
    try:
        home, final = _fetch(url)
    except BlockedURL:
        raise
    except Exception as e:
        return {"error": f"Could not reach the site ({type(e).__name__}). Check the URL and try again."}
    assert_public_http_url(final)
    pages = [(final, home)]
    host = urlparse(final).netloc
    seen = {final}
    for link in _links(home, final):
        if len(pages) >= 5:
            break
        low = link.lower()
        if link in seen or urlparse(link).netloc != host:
            continue
        if any(h in low for h in POLICY_HINTS):
            seen.add(link)
            try:
                parsed = urlparse(link)
                if parsed.scheme.lower() in ("http", "https"):
                    assert_public_http_url(link)
                else:
                    continue
                h2, u2 = _fetch(link)
                if h2:
                    pages.append((u2, h2))
            except BlockedURL:
                continue
            except Exception:
                pass
    return analyze(pages, final)
