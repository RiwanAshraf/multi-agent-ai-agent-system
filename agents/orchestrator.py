import time
from concurrent.futures import ThreadPoolExecutor
from agents.retriever import retrieve_all
from agents.analysts import sales_analyst, market_analyst


def run_analysis() -> dict:
    t0 = time.time()
    data = retrieve_all()
    t_retrieve = time.time() - t0

    t1 = time.time()
    with ThreadPoolExecutor(max_workers=2) as pool:
        f_sales = pool.submit(sales_analyst, data["sales"])
        f_market = pool.submit(market_analyst, data["pdf"], data["market"])
        sales_text = f_sales.result()
        market_text = f_market.result()
    t_analysis = time.time() - t1

    return {
        "data": data,
        "sales_analysis": sales_text,
        "market_analysis": market_text,
        "timing": {
            "retrieval_s": round(t_retrieve, 1),
            "parallel_analysis_s": round(t_analysis, 1),
        },
    }