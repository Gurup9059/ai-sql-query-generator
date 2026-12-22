
import json
import random
from pathlib import Path
from collections import Counter

SOURCE = Path("benchmark/bird_mini_dev_full.json")
OUTPUT = Path("benchmark/bird_benchmark_100.json")

SEED = 42

with open(SOURCE, encoding="utf-8") as f:
    records = json.load(f)

simple = [r for r in records if r["difficulty"] == "simple"]
moderate = [r for r in records if r["difficulty"] == "moderate"]
challenging = [r for r in records if r["difficulty"] == "challenging"]

assert len(simple) == 8
assert len(moderate) == 32
assert len(challenging) == 460

rng = random.Random(SEED)

selected = (
    simple
    + moderate
    + rng.sample(challenging, 60)
)

selected.sort(key=lambda x: x["question_id"])

assert len(selected) == 100
assert len({r["question_id"] for r in selected}) == 100

OUTPUT.parent.mkdir(exist_ok=True)

with open(OUTPUT, "w", encoding="utf-8") as f:
    json.dump(selected, f, indent=2, ensure_ascii=False)

print("Benchmark selection completed.")
print("Total selected:", len(selected))
print("Difficulty:", Counter(r["difficulty"] for r in selected))
print("Unique databases:", len(set(r["db_id"] for r in selected)))
print("Random seed:", SEED)
print("Saved:", OUTPUT)
