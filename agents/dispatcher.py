import os
import re
import json
import smtplib
from datetime import datetime
from email.message import EmailMessage
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

import config

OUT_DIR = "output"


def _inline(text: str) -> str:
    text = escape(text)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)


def _format_numbers(text: str) -> str:
    """Add thousands separators to money and unit figures (same digits, only commas)."""
    return re.sub(r"\b(\d{4,})(?= USD| units)", lambda m: f"{int(m.group(1)):,}", text)


def _plain(md: str) -> str:
    """Turn the Markdown briefing into clean plain text for the email body."""
    lines = []
    for line in md.splitlines():
        s = line.strip()
        if s.startswith("# "):
            lines.append(s[2:].upper())
        elif s.startswith("## "):
            lines.append("\n" + s[3:].upper())
        else:
            lines.append(line.replace("**", ""))
    return "\n".join(lines)


def save_pdf(briefing: str, path: str):
    styles = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=10.5, leading=15)
    bullet = ParagraphStyle("bullet", parent=body, leftIndent=16, bulletIndent=4)
    numbered = ParagraphStyle("num", parent=body, leftIndent=16)

    story = []
    for line in briefing.splitlines():
        s = line.strip()
        if not s:
            story.append(Spacer(1, 4))
        elif s.startswith("## "):
            story.append(Spacer(1, 6))
            story.append(Paragraph(_inline(s[3:]), styles["Heading2"]))
        elif s.startswith("# "):
            story.append(Paragraph(_inline(s[2:]), styles["Title"]))
        elif s.startswith(("- ", "* ")):
            story.append(Paragraph(_inline(s[2:]), bullet, bulletText="\u2022"))
        elif re.match(r"\d+\.\s", s):
            story.append(Paragraph(_inline(s), numbered))
        else:
            story.append(Paragraph(_inline(s), body))

    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=2*cm, rightMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    doc.build(story)


def send_email(pdf_path: str, briefing: str) -> dict:
    if not (config.EMAIL_SENDER and config.EMAIL_APP_PASSWORD and config.EMAIL_RECIPIENT):
        return {"sent": False, "reason": "Email credentials not set, skipped."}
    try:
        msg = EmailMessage()
        msg["Subject"] = "Weekly Business Intelligence Briefing"
        msg["From"] = config.EMAIL_SENDER
        msg["To"] = config.EMAIL_RECIPIENT
        msg.set_content("Your automated weekly briefing is attached as a PDF.\n\n" + _plain(briefing))
        with open(pdf_path, "rb") as f:
            msg.add_attachment(f.read(), maintype="application", subtype="pdf",
                               filename=os.path.basename(pdf_path))
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as server:
            server.login(config.EMAIL_SENDER, config.EMAIL_APP_PASSWORD)
            server.send_message(msg)
        return {"sent": True, "to": config.EMAIL_RECIPIENT}
    except Exception as e:
        return {"sent": False, "reason": f"{type(e).__name__}: {e}"}


def dispatch(result: dict) -> dict:
    os.makedirs(OUT_DIR, exist_ok=True)
    result["briefing"] = _format_numbers(result["briefing"])

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    md_path = f"{OUT_DIR}/briefing_{stamp}.md"
    pdf_path = f"{OUT_DIR}/briefing_{stamp}.pdf"
    log_path = f"{OUT_DIR}/run_{stamp}.json"

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(result["briefing"])
    save_pdf(result["briefing"], pdf_path)

    with open(log_path, "w", encoding="utf-8") as f:
        json.dump({
            "approved": result["approved"],
            "review_history": result["review_history"],
            "timing": result["timing"],
            "inputs": result["data"],
            "sales_analysis": result["sales_analysis"],
            "market_analysis": result["market_analysis"],
        }, f, indent=2, default=str)

    email = send_email(pdf_path, result["briefing"])
    return {"markdown": md_path, "pdf": pdf_path, "log": log_path, "email": email}