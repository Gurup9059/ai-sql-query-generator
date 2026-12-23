import json

source = "benchmark/results/baseline_100_verified.json"
output = "benchmark/results/baseline_failed_questions.json"

with open(source, encoding="utf-8") as f:
    data = json.load(f)

failed = [r for r in data if not r.get("execution_accuracy")]

fields = [
    "question_id",
    "db_id",
    "difficulty",
    "question",
    "gold_sql",
    "generated_sql",
    "error"
]

report = [{key: r.get(key) for key in fields} for r in failed]

with open(output, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

print("Failed questions exported:", len(report))
print("Saved to:", output)
