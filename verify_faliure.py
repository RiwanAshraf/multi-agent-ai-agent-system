import agents.retriever as retriever
from agents.pipeline import run_pipeline

# Simulate a missing sales file
real = retriever.load_sales
retriever.load_sales = lambda: real("data/does_not_exist.csv")

r = run_pipeline()
print("SALES ANALYSIS:\n", r["sales_analysis"])
print("\n" + "-" * 50 + "\n")
print(r["briefing"])