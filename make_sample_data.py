import pandas as pd
import numpy as np
import os

os.makedirs("data", exist_ok=True)
np.random.seed(42)

regions = ["North", "South", "East", "West"]
products = ["Laptop", "Phone", "Tablet", "Headphones"]
dates = pd.date_range("2026-09-01", "2026-10-31")

rows = []
for d in dates:
    for _ in range(np.random.randint(3, 8)):
        rows.append({
            "date": d.date(),
            "region": np.random.choice(regions),
            "product": np.random.choice(products),
            "units": np.random.randint(1, 15),
            "unit_price": np.random.choice([1200, 800, 450, 150]),
        })

df = pd.DataFrame(rows)
df["revenue"] = df["units"] * df["unit_price"]
df.to_csv("data/sales.csv", index=False)
print(f"Created data/sales.csv with {len(df)} rows")