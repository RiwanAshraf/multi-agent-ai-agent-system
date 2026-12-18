import json
from llm import ask

SALES_SYSTEM = """You are a Sales Analyst for a consumer electronics company.
Rules:
- Use ONLY the numbers in the data provided. Never invent or estimate figures.
- Copy numbers exactly as given.
- Be concise and specific."""

MARKET_SYSTEM = """You are a Market Analyst for a consumer electronics company.
Rules:
- Use ONLY the information provided (market report text, exchange rates, headlines).
- Include a headline ONLY if it is about business conditions that directly affect
  consumer electronics: supply chain, consumer spending, regulation, tariffs, currency,
  or company business results (earnings, production, product launches).
- ALWAYS exclude: personal scandals, affairs, investigations of individuals, crime,
  gossip, and stories about sectors outside electronics (e.g. discount retail, public jobs).
  A stock drop caused by a personal scandal is gossip, so exclude it.
- Never claim that a named company is a supplier, customer or competitor of ours.
  No such information is provided.
- In the ignored line, name EVERY headline you excluded (short title each).
- The market report may be older than the current data. Always name it and its date
  when citing it, and describe its findings as "the [date] survey found...", never as
  the current outlook.
- For exchange rates: state the rates, then give one sentence on why currency matters
  for pricing or imports. No previous rates are provided, so do NOT say whether a
  currency rose or fell.
- Never invent figures. Be concise and specific."""


def sales_analyst(sales: dict) -> str:
    if not sales.get("ok"):
        return "Sales data was unavailable for this run. Do not report any sales figures."
    prompt = f"""Analyze this sales data (all figures in USD):

{json.dumps(sales, indent=2)}

Write:
1. Headline: one sentence on overall performance.
2. Key findings: 3-4 bullets covering month-over-month growth, best and weakest region, best and weakest product.
3. Concerns or opportunities: 2 bullets."""
    return ask(SALES_SYSTEM, prompt)


def market_analyst(pdf: dict, market: dict) -> str:
    parts = []
    if pdf.get("ok"):
        parts.append("MARKET REPORT (PwC Global Consumer Insights Pulse Survey, "
            "February 2023, pages 3-7; OLDER than the sales data):\n" + pdf["text"])
    if market.get("fx"):
        parts.append(f"EXCHANGE RATES (per 1 USD):\n{json.dumps(market['fx'])}")
    if market.get("headlines"):
        parts.append(f"LATEST BUSINESS HEADLINES:\n{json.dumps(market['headlines'], indent=2)}")
    if not parts:
        return "Market data was unavailable for this run."

    prompt = "\n\n".join(parts) + """

Write:
1. Market outlook: 2-3 sentences based on the report.
2. Relevant news: bullets for relevant headlines only, each with a one-line business impact.
3. Currency note: one sentence on the exchange rates.
4. Ignored headlines: one short line."""
    return ask(MARKET_SYSTEM, prompt)