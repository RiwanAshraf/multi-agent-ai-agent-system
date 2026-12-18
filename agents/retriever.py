import pandas as pd
import requests
import feedparser
from pypdf import PdfReader
import time
from concurrent.futures import ThreadPoolExecutor

NEWS_RSS = "https://feeds.bbci.co.uk/news/business/rss.xml"
FX_API = "https://open.er-api.com/v6/latest/USD"


def load_sales(path="data/sales.csv") -> dict:
    """Load the sales CSV and compute the key numbers in pandas."""
    try:
        df = pd.read_csv(path, parse_dates=["date"])
        df["month"] = df["date"].dt.strftime("%Y-%m")

        by_month = df.groupby("month")["revenue"].sum()
        months = list(by_month.index)
        growth = None
        if len(months) >= 2 and by_month.iloc[-2] != 0:
            growth = round((by_month.iloc[-1] / by_month.iloc[-2] - 1) * 100, 1)

        return {
            "ok": True,
            "rows": len(df),
            "date_range": f"{df['date'].min().date()} to {df['date'].max().date()}",
            "total_revenue": int(df["revenue"].sum()),
            "total_units": int(df["units"].sum()),
            "revenue_by_month": by_month.astype(int).to_dict(),
            "latest_month_growth_pct": growth,
            "revenue_by_region": df.groupby("region")["revenue"].sum().astype(int).to_dict(),
            "revenue_by_product": df.groupby("product")["revenue"].sum().astype(int).to_dict(),
        }
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}


def load_pdf(path="data/report.pdf", max_chars=12000) -> dict:
    """Extract text from the PDF (truncated to keep the prompt small)."""
    try:
        reader = PdfReader(path)
        if reader.is_encrypted:
            reader.decrypt("")  # many PDFs are 'encrypted' with an empty password
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
        if len(text.strip()) < 200:
            return {"ok": False, "error": "PDF has little or no selectable text (scanned?)"}
        return {
            "ok": True,
            "pages": len(reader.pages),
            "chars_total": len(text),
            "text": text[:max_chars],
        }
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}


def _fetch_fx():
    r = requests.get(FX_API, timeout=(4, 6))
    r.raise_for_status()
    rates = r.json()["rates"]
    return {c: rates[c] for c in ["EUR", "GBP", "EGP", "JPY"] if c in rates}


def _fetch_news():
    r = requests.get(NEWS_RSS, timeout=(4, 6))
    r.raise_for_status()
    feed = feedparser.parse(r.content)
    return [{"title": e.get("title", ""), "summary": e.get("summary", "")}
            for e in feed.entries[:8]]


def fetch_market_data(deadline_s=10) -> dict:
    """Fetch FX and news in parallel; give up after deadline_s and use what arrived."""
    result = {"ok": True, "fx": None, "headlines": []}
    pool = ThreadPoolExecutor(max_workers=2)
    f_fx, f_news = pool.submit(_fetch_fx), pool.submit(_fetch_news)
    end = time.time() + deadline_s

    try:
        result["fx"] = f_fx.result(timeout=max(0.1, end - time.time()))
    except Exception as e:
        result["fx_error"] = f"{type(e).__name__}: {e}"
    try:
        result["headlines"] = f_news.result(timeout=max(0.1, end - time.time()))
    except Exception as e:
        result["news_error"] = f"{type(e).__name__}: {e}"

    pool.shutdown(wait=False)
    if result["fx"] is None and not result["headlines"]:
        result["ok"] = False
    return result

def _timed(fn):
    t = time.time()
    out = fn()
    out["took_s"] = round(time.time() - t, 1)
    return out


def retrieve_all() -> dict:
    """Run all three retrievals in parallel and return one bundle."""
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {
            "sales": pool.submit(_timed, load_sales),
            "pdf": pool.submit(_timed, load_pdf),
            "market": pool.submit(_timed, fetch_market_data),
        }
        return {name: f.result() for name, f in futures.items()}