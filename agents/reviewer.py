import json
import re
from llm import ask

NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")

REVIEWER_SYSTEM = """You are a strict Reviewer agent. You check a business briefing
against the source data.
Check for: wrong numbers, wrong claims (e.g. the wrong best or worst region or product),
wrong growth direction, and statements not supported by the data.
Headlines from the live news feed are valid sources.
Reply in EXACTLY this format:
Line 1: APPROVED or REVISE
Then, only if REVISE, one line per problem starting with "- ".
Do not nitpick style. Only report factual problems.
- Flag any claim that a named company is our supplier, customer or competitor, since no such data exists."""


def _numbers(text: str) -> set:
    return {m.replace(",", "") for m in NUM.findall(text)}


def numeric_check(draft: str, data: dict) -> list:
    """Code-based check: every number in the draft must exist in the source data."""
    source = json.dumps(data["sales"]) + json.dumps(data["market"])
    if data["pdf"].get("ok"):
        source += data["pdf"]["text"]
    allowed = _numbers(source)

    issues = []
    for n in sorted(_numbers(draft)):
        if "." not in n and float(n) <= 10:   # ignore list markers and tiny counts
            continue
        if n not in allowed:
            issues.append(f"The number {n} in the draft does not appear in the source data. Use the exact figure from the data.")
    return issues


def llm_check(draft: str, data: dict) -> list:
    pdf_text = data["pdf"].get("text", "") if data["pdf"].get("ok") else "N/A"
    headlines = json.dumps(data["market"].get("headlines", []), indent=2)
    prompt = f"""SOURCE DATA
Sales (ground truth): {json.dumps(data['sales'], indent=2)}
Exchange rates per 1 USD: {json.dumps(data['market'].get('fx'))}
Market report text: {pdf_text}
News headlines from the live feed (valid sources): {headlines}

BRIEFING TO REVIEW:
{draft}"""

    reply = (ask(REVIEWER_SYSTEM, prompt) or "").strip()
    lines = reply.splitlines()
    if lines and lines[0].strip().upper().startswith("APPROVED"):
        return []
    issues = [l.lstrip("- ").strip() for l in lines[1:] if l.strip()]
    if not issues:
        # Empty or badly formatted reply: don't silently approve
        issues = ["Reviewer reply was empty or malformed; treat the draft as unverified."]
    return issues


def review(draft: str, data: dict) -> dict:
    issues = numeric_check(draft, data) + llm_check(draft, data)
    return {"approved": len(issues) == 0, "issues": issues}