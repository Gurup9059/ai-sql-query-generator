
from datasets import load_dataset
import json
from pathlib import Path
from collections import Counter

print("Downloading BIRD Mini-Dev...")

dataset = load_dataset("birdsql/bird_mini_dev")
records = [dict(row) for row in dataset["mini_dev_sqlite"]]

print("Total questions:", len(records))
print("Databases:", len(set(r["db_id"] for r in records)))
print("Difficulty distribution:")
print(Counter(r["difficulty"] for r in records))

print("\nFirst question:")
print(json.dumps(records[0], indent=2))

output = Path("benchmark")
output.mkdir(exist_ok=True)

with open(output / "bird_mini_dev_full.json", "w", encoding="utf-8") as f:
    json.dump(records, f, indent=2, ensure_ascii=False)

print("\nDataset saved successfully.")
