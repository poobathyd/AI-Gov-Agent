"""Email delivery for the free-scan PDF (marketing lead magnet).

Configured via env (SMTP_*). If SMTP is not configured, falls back to writing
the PDF into backend/sent_reports/ so the feature still works in development.
"""
import os
import pathlib
import smtplib
import ssl
from email.message import EmailMessage


def _cfg():
    return {
        "host": os.getenv("SMTP_HOST"),
        "port": int(os.getenv("SMTP_PORT", "587")),
        "user": os.getenv("SMTP_USER"),
        "pw": os.getenv("SMTP_PASS"),
        "sender": os.getenv("SMTP_FROM", "AIGovern <no-reply@localhost>"),
        "tls": os.getenv("SMTP_TLS", "1") not in ("0", "false", "False", ""),
    }


def _bodies(result, assessment_url, unsubscribe_url=None):
    score, risk = result.get("score", 0), result.get("risk", "")
    domain = result.get("domain", "your site")
    gaps = result.get("top_gaps", [])[:3]
    gap_lines = "\n".join(f"  • {g['label']}" for g in gaps) or "  • (see the attached report)"
    text = (
        f"Hi,\n\n"
        f"Here's your free public-site surface scan for {domain}.\n\n"
        f"Score: {score}/100  ·  Risk: {risk}\n\n"
        f"Top gaps to fix first:\n{gap_lines}\n\n"
        f"The full PDF is attached. Remember — this is a surface scan of your public site; "
        f"it can't see your internal AI practices (model validation, human oversight, board policy).\n\n"
        f"For a detailed pre-audit compliance report — gates, ISO/IEC 42001 coverage and a remediation "
        f"roadmap — complete the full assessment:\n{assessment_url}\n\n"
        f"— AIGovern\n"
        f"Decision-support tool, not legal advice."
    )
    if unsubscribe_url:
        text += f"\n\nYou received this because you requested a scan. Unsubscribe: {unsubscribe_url}"
    gap_html = "".join(f"<li>{g['label']}</li>" for g in gaps) or "<li>See the attached report</li>"
    html = f"""<div style="font-family:Segoe UI,Arial,sans-serif;max-width:560px;color:#1a2233">
<h2 style="color:#1f3864;margin:0 0 8px">Your public-site surface scan</h2>
<p style="color:#5a6472;margin:0 0 16px">{domain}</p>
<div style="background:#f7f9fc;border-radius:10px;padding:16px 18px;margin-bottom:16px">
  <span style="font-size:30px;font-weight:700;color:#1f3864">{score}</span>
  <span style="color:#5a6472">/100 · {risk} risk</span>
</div>
<p style="margin:0 0 6px"><b>Top gaps to fix first</b></p>
<ul style="color:#5a6472;margin:0 0 16px">{gap_html}</ul>
<p style="color:#5a6472;font-size:14px">The full PDF is attached. This is a surface scan of your public
site — it can't see your internal AI practices.</p>
<p style="margin:18px 0"><a href="{assessment_url}" style="background:#1f3864;color:#fff;
text-decoration:none;font-weight:600;padding:11px 20px;border-radius:9px">
Get the detailed pre-audit report →</a></p>
<p style="color:#8593ab;font-size:12px">AIGovern · Decision-support tool, not legal advice.</p>
{f'<p style="color:#8593ab;font-size:11px">You received this because you requested a scan. <a href="{unsubscribe_url}" style="color:#8593ab">Unsubscribe</a>.</p>' if unsubscribe_url else ''}
</div>"""
    return text, html


def send_scan_report(to, result, pdf_bytes, assessment_url, unsubscribe_url=None):
    cfg = _cfg()
    subject = (f"Your public-site surface scan: {result.get('domain','site')} — "
               f"{result.get('score',0)}/100 ({result.get('risk','')} risk)")
    text, html = _bodies(result, assessment_url, unsubscribe_url)

    if not (cfg["host"] and cfg["user"] and cfg["pw"]):
        outdir = pathlib.Path(__file__).parent / "sent_reports"
        outdir.mkdir(exist_ok=True)
        safe = (result.get("domain") or "site").replace(":", "_").replace("/", "_")
        fn = outdir / f"scan_{safe}_{to.replace('@', '_at_')}.pdf"
        fn.write_bytes(pdf_bytes)
        return {"emailed": False, "saved": True, "path": str(fn),
                "reason": "SMTP not configured — saved PDF locally (dev fallback)"}

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = cfg["sender"]
    msg["To"] = to
    if unsubscribe_url:
        msg["List-Unsubscribe"] = f"<{unsubscribe_url}>"
        msg["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"
    msg.set_content(text)
    msg.add_alternative(html, subtype="html")
    msg.add_attachment(pdf_bytes, maintype="application", subtype="pdf",
                       filename="ai-governance-scan.pdf")
    try:
        ctx = ssl.create_default_context()
        with smtplib.SMTP(cfg["host"], cfg["port"], timeout=20) as s:
            if cfg["tls"]:
                s.starttls(context=ctx)
            s.login(cfg["user"], cfg["pw"])
            s.send_message(msg)
        return {"emailed": True}
    except Exception as e:
        return {"emailed": False, "error": f"{type(e).__name__}: {e}"}
