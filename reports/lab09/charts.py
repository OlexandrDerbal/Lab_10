import csv
from pathlib import Path

import matplotlib.pyplot as plt

folder = Path(__file__).parent
with (folder / "benchmark.csv").open(encoding="utf8") as f:
    rows = [r for r in csv.DictReader(f) if r["operation"] == "reprice"]

methods = ["Python", "Threads", "Processes", "NumPy+input", "NumPy"]
labels = ["Python", "Потоки", "Процеси", "З підготовкою", "Готовий масив"]
colors = ["#425672", "#487da5", "#bc633d", "#318e8b", "#156453"]

for field, title, file in [
    ("mean_ms", "Час перерахунку, мс", "time"),
    ("speedup", "Прискорення відносно Python, разів", "speedup"),
]:
    fig, ax = plt.subplots(figsize=(8.4, 3.1))
    for i, method in enumerate(methods):
        best = min(
            (r for r in rows if r["size"] == "300000" and r["method"] == method),
            key=lambda r: float(r["mean_ms"]),
        )
        value = float(best[field])
        label = labels[i]
        if i in (1, 2):
            label += f" ({best['workers']})"
        ax.barh(label, value, color=colors[i], height=0.58)
        ax.text(value, i, f"  {value:.3f}".replace(".", ","), va="center")
    ax.invert_yaxis()
    ax.set_title(title, loc="left", weight="bold")
    ax.margins(x=0.22)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0)
    ax.set_xticks([])
    fig.tight_layout()
    fig.savefig(folder / (file + ".png"), dpi=180)
