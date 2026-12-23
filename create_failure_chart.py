import json
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt


BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "benchmark" / "results" / "failure_classification.json"
OUTPUT_FILE = BASE_DIR / "benchmark" / "results" / "failure_category_chart.png"

with open(INPUT_FILE, encoding="utf-8-sig") as file:
    data = json.load(file)

counts = Counter(item["category"] for item in data)
categories = [item[0].replace("_", " ").title() for item in counts.most_common()]
values = [item[1] for item in counts.most_common()]

plt.figure(figsize=(11, 6))
bars = plt.barh(categories[::-1], values[::-1])

plt.xlabel("Number of Failed Questions")
plt.title("Baseline SQL Generation Failure Analysis (60 Questions)")
plt.grid(axis="x", alpha=0.3)

for bar, value in zip(bars, values[::-1]):
    plt.text(
        bar.get_width() + 0.15,
        bar.get_y() + bar.get_height() / 2,
        f"{value} ({value / len(data) * 100:.1f}%)",
        va="center"
    )

plt.tight_layout()
plt.savefig(OUTPUT_FILE, dpi=300, bbox_inches="tight")
plt.close()

print("Chart created:", OUTPUT_FILE)
print("Total classified failures:", len(data))