# Weekly Business Intelligence Briefing Agent

A multi-agent AI system that gathers data from several sources, analyzes it
with LLMs in parallel, verifies the result, and delivers an executive briefing
by PDF and email.

## Architecture

```mermaid
flowchart TD
    A[Retriever - parallel] --> S[(sales.csv)]
    A --> P[(report.pdf)]
    A --> M[(Live APIs: FX rates + news RSS)]
    S --> SA[Sales Analyst]
    P --> MA[Market Analyst]
    M --> MA
    SA --> W[Writer]
    MA --> W
    W --> R{Reviewer: code check + LLM check}
    R -- issues found, max 3 rounds --> W
    R -- approved --> D[Dispatcher]
    D --> O1[PDF + Markdown]
    D --> O2[Email]
    D --> O3[JSON run log]
```

## Agents
| Agent | Role |
|---|---|
| Retriever | Loads CSV, PDF, and live APIs in parallel. Pandas computes all numbers. Each source fails independently, with a 10 s deadline on the APIs |
| Sales Analyst / Market Analyst | Run in parallel with the LLM. Each sees only its own data. The Market Analyst filters out irrelevant headlines |
| Writer | Merges both analyses into one briefing and revises when the Reviewer finds problems |
| Reviewer | Layer 1 (code): every number in the draft must exist in the source data. Layer 2 (LLM): checks claims against the data |
| Dispatcher | Saves PDF, Markdown, and a JSON log, then emails the PDF |

## Reliability design
- Python computes numbers, not the LLM
- Retries with backoff for temporary errors (rate limits); permanent errors fail fast
- Missing sources degrade gracefully instead of crashing
- Reviewer loop capped at 3 rounds; a malformed review is never treated as approval
- Every run saves its inputs and review history to `output/run_*.json`

## Setup
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python make_sample_data.py
python make_sample_pdf.py
# fill in .env (LLM_API_KEY, LLM_MODEL, LLM_BASE_URL, email settings)
python main.py
```

## Evaluation (python evaluate.py)
| Metric | Result |
|---|---|
| Runs without crashing | 5/5 |
| Approved by Reviewer | 5/5 (4/5 in round 1) |
| Figure accuracy | 100% |
| Average / slowest run | 10.4 s / 15.7 s |
| Failure cases (PDF missing, APIs dead, sales file missing) | 3/3 handled without crashing |
## Limitations
- Data is synthetic sales data; the PDF is a sample report
- The numeric check confirms numbers exist in the source, not that they are used in the right context (the LLM check covers that, but it is not perfect)
- Free-tier rate limits can slow runs
- Headline relevance filtering is a judgment by the LLM and is sometimes debatable