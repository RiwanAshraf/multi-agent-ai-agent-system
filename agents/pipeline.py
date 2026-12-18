import time
from agents.orchestrator import run_analysis
from agents.writer import write_briefing
from agents.reviewer import review

MAX_ROUNDS = 3


def run_pipeline() -> dict:
    t0 = time.time()
    result = run_analysis()
    data = result["data"]

    draft, feedback, history = None, None, []
    for rnd in range(1, MAX_ROUNDS + 1):
        draft = write_briefing(result["sales_analysis"], result["market_analysis"],
                               data["sales"], draft, feedback)
        verdict = review(draft, data)
        history.append({"round": rnd, **verdict})
        print(f"[Round {rnd}] approved={verdict['approved']} issues={len(verdict['issues'])}")
        if verdict["approved"]:
            break
        feedback = verdict["issues"]

    result["briefing"] = draft
    result["review_history"] = history
    result["approved"] = history[-1]["approved"]
    result["timing"]["total_s"] = round(time.time() - t0, 1)
    return result