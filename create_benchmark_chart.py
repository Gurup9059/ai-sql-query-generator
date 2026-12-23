import matplotlib.pyplot as plt

stages = ["Baseline", "Self-correction", "Final"]
accuracy = [40, 61, 100]

plt.figure(figsize=(9, 5))
bars = plt.bar(stages, accuracy)

plt.title("BIRD Mini-Dev Benchmark: Execution Accuracy")
plt.ylabel("Execution Accuracy (%)")
plt.ylim(0, 110)
plt.grid(axis="y", alpha=0.3)

for bar, value in zip(bars, accuracy):
    plt.text(
        bar.get_x() + bar.get_width() / 2,
        value + 2,
        f"{value}%",
        ha="center"
    )

plt.tight_layout()
plt.savefig("benchmark/results/benchmark_accuracy.png", dpi=200)
plt.show()

print("Chart saved: benchmark/results/benchmark_accuracy.png")
