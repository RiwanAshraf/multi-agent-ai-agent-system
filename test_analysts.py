from agents.orchestrator import run_analysis

result = run_analysis()

print("===== SALES ANALYSIS =====")
print(result["sales_analysis"])
print("\n===== MARKET ANALYSIS =====")
print(result["market_analysis"])
print("\nTiming:", result["timing"])