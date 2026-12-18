import json
import os
import time
import statistics
import pandas as pd

import agents.retriever as retriever
from agents.pipeline import run_pipeline

N_RUNS = 5


def ground_truth():
    """Compute expected figures straight from the CSV (independent of the Retriever)."""
    df = pd.read_csv("data/sales.csv", parse_dates=["date"])
    df["month"] = df["date"].dt.strftime("%Y-%m")
    by_month = df.groupby("month")["revenue"].sum()
    by_region = df.groupby("region")["revenue"].sum()
    by_product = df.groupby("product")["revenue"].sum()
    growth = round((by_month.iloc[-1] / by_month.iloc[-2] - 1) * 100, 1)
    return {
        "total revenue": int(df["revenue"].sum()),
        "first month revenue": int(by_month.iloc[-2]),
        "latest month revenue": int(by_month.iloc[-1]),
        "growth pct": growth,
        "best region": by_region.idxmax(),
        "best region revenue": int(by_region.max()),
        "best product": by_product.idxmax(),
        "best product revenue": int(by_product.max()),
    }


def check_accuracy(briefing: str, truth: dict) -> dict:
    plain = briefing.replace(",", "")
    results = {}
    for key, val in truth.items():
        results[key] = str(val) in plain
    return results


def test_reliability_and_accuracy():
    truth = ground_truth()
    rows = []
    for i in range(1, N_RUNS + 1):
        print(f"\n--- Run {i}/{N_RUNS} ---")
        t = time.time()
        try:
            r = run_pipeline()
            acc = check_accuracy(r["briefing"], truth)
            rows.append({
                "run": i, "crashed": False, "approved": r["approved"],
                "rounds": len(r["review_history"]),
                "total_s": round(time.time() - t, 1),
                "retrieval_s": r["timing"]["retrieval_s"],
                "accuracy": round(sum(acc.values()) / len(acc) * 100),
                "missing": [k for k, ok in acc.items() if not ok],
            })
        except Exception as e:
            rows.append({"run": i, "crashed": True, "error": f"{type(e).__name__}: {e}",
                         "total_s": round(time.time() - t, 1)})
        time.sleep(3)  # be gentle with the free-tier rate limit
    return rows


def run_failure_case(name, patches):
    """Temporarily break something in the retriever, run the pipeline, restore."""
    originals = {k: getattr(retriever, k) for k in patches}
    for k, v in patches.items():
        setattr(retriever, k, v)
    t = time.time()
    try:
        r = run_pipeline()
        out = {"case": name, "crashed": False, "approved": r["approved"],
               "briefing_chars": len(r["briefing"]), "total_s": round(time.time() - t, 1)}
    except Exception as e:
        out = {"case": name, "crashed": True, "error": f"{type(e).__name__}: {e}"}
    finally:
        for k, v in originals.items():
            setattr(retriever, k, v)
    return out


def test_failures():
    real_load_pdf, real_load_sales = retriever.load_pdf, retriever.load_sales
    cases = [
        ("PDF missing", {"load_pdf": lambda: real_load_pdf("data/does_not_exist.pdf")}),
        ("Both live APIs dead", {"FX_API": "http://localhost:9/fx", "NEWS_RSS": "http://localhost:9/news"}),
        ("Sales file missing", {"load_sales": lambda: real_load_sales("data/does_not_exist.csv")}),
    ]
    results = []
    for name, patches in cases:
        print(f"\n--- Failure case: {name} ---")
        results.append(run_failure_case(name, patches))
        time.sleep(3)
    return results


if __name__ == "__main__":
    rows = test_reliability_and_accuracy()
    failures = test_failures()

    ok = [r for r in rows if not r["crashed"]]
    print("\n" + "=" * 60)
    print("RELIABILITY / ACCURACY / EFFICIENCY")
    print("=" * 60)
    for r in rows:
        print(r)
    print(f"\nRuns completed without crashing: {len(ok)}/{len(rows)}")
    if ok:
        print(f"Approved by Reviewer:            {sum(r['approved'] for r in ok)}/{len(ok)}")
        print(f"Approved in round 1:             {sum(r['rounds'] == 1 for r in ok)}/{len(ok)}")
        print(f"Average accuracy:                {statistics.mean(r['accuracy'] for r in ok):.0f}%")
        print(f"Average total time:              {statistics.mean(r['total_s'] for r in ok):.1f}s")
        print(f"Slowest run:                     {max(r['total_s'] for r in ok):.1f}s")

    print("\nFAILURE HANDLING")
    for f in failures:
        print(f)

    os.makedirs("output", exist_ok=True)
    with open("output/evaluation.json", "w", encoding="utf-8") as fh:
        json.dump({"runs": rows, "failure_cases": failures}, fh, indent=2)
    print("\nSaved output/evaluation.json")