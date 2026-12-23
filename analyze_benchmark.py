import json

files = [
    "baseline_100_verified.json",
    "baseline_100_self_correction.json",
    "official_benchmark_100.json"
]

for filename in files:
    with open("benchmark/results/" + filename, encoding="utf-8") as f:
        data = json.load(f)

    print("\n==========", filename, "==========")

    for level in ["simple", "moderate", "challenging"]:
        records = [r for r in data if r.get("difficulty") == level]
        correct = sum(bool(r.get("execution_accuracy")) for r in records)
        print(f"{level}: {correct}/{len(records)}")

    times = [
        r["generation_time_seconds"]
        for r in data
        if isinstance(r.get("generation_time_seconds"), (int, float))
    ]

    if times:
        print(f"Average generation time: {sum(times) / len(times):.2f} seconds")
        print(f"Records with timing: {len(times)}/{len(data)}")
    else:
        print("Average generation time: Not available")
