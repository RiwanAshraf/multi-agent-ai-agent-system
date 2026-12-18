from agents.retriever import retrieve_all
from agents.reviewer import review

data = retrieve_all()
bad = ("Total revenue was 1,486,550 USD. The North region was the best performer "
       "with 379,050 USD, and sales fell 6.1% in October.")
print(review(bad, data))
