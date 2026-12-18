from agents.pipeline import run_pipeline

r = run_pipeline()
print("\n" + r["briefing"])
print("\nApproved:", r["approved"])
for h in r["review_history"]:
    print(f"Round {h['round']}: approved={h['approved']}")
    for i in h["issues"]:
        print("   -", i)
print("Timing:", r["timing"])