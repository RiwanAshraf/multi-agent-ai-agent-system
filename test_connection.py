import time
from llm import ask

start = time.time()
print(ask("You are a helpful assistant.", "Reply with exactly: Connection OK"))
print(f"Took {time.time() - start:.1f} seconds")