from agents.pipeline import run_pipeline
from agents.dispatcher import dispatch

result = run_pipeline()
out = dispatch(result)

print("\n=== DONE ===")
print("Approved by reviewer:", result["approved"])
print("Timing:", result["timing"])
print("PDF:", out["pdf"])
print("Log:", out["log"])
print("Email:", out["email"])