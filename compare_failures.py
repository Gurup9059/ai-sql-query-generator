import json

source = "benchmark/results/baseline_failed_questions.json"
output = "benchmark/results/failure_sql_comparison.txt"

with open(source, encoding="utf-8") as f:
    data = json.load(f)

with open(output, "w", encoding="utf-8") as f:
    for r in data:
        f.write("\n" + "=" * 80 + "\n")
        f.write(f"ID: {r['question_id']} | DB: {r['db_id']} | Difficulty: {r['difficulty']}\n")
        f.write(f"QUESTION:\n{r['question']}\n")
        f.write(f"\nGOLD SQL:\n{r.get('gold_sql')}\n")
        f.write(f"\nGENERATED SQL:\n{r.get('generated_sql')}\n")
        f.write(f"\nERROR:\n{r.get('error')}\n")

print("Comparisons exported:", len(data))
print("Saved to:", output)
