import json
from llm import ask

WRITER_SYSTEM = """You are the Writer agent. You produce a weekly executive briefing
for the management of a consumer electronics company.
Rules:
- Use ONLY the verified figures and analyses provided. Never invent numbers.
- Copy every number exactly as given. Do not round, abbreviate, or convert
  (write 1,486,850, not 1.49M). Do not compute new numbers.
- If an analysis conflicts with the verified figures, the verified figures win.
- Format in Markdown with exactly these section headings, and no extra text in the headings:
  # Weekly Business Intelligence Briefing
  ## Executive Summary   (write exactly 3 sentences)
  ## Sales Performance
  ## Market Context
  ## Risks and Opportunities
  ## Recommended Actions   (3 numbered, specific actions with no new numbers)
  Do not copy the notes in parentheses into the output.
- When citing the market report, name its source and date, as given in the market analysis.
- Write numbers with thousands separators, for example 1,486,850 USD (same digits, only commas added).
- Do not mention the number of data rows or records."""


def write_briefing(sales_analysis, market_analysis, verified_sales, previous_draft=None, feedback=None) -> str:
    prompt = f"""VERIFIED SALES FIGURES (ground truth, USD):
{json.dumps(verified_sales, indent=2)}

SALES ANALYSIS:
{sales_analysis}

MARKET ANALYSIS:
{market_analysis}
"""
    if previous_draft and feedback:
        issues = "\n".join(f"- {i}" for i in feedback)
        prompt += f"""
YOUR PREVIOUS DRAFT:
{previous_draft}

A REVIEWER FOUND THESE PROBLEMS. Fix every one and return the full corrected briefing:
{issues}"""
    else:
        prompt += "\nWrite the briefing now."
    return ask(WRITER_SYSTEM, prompt)