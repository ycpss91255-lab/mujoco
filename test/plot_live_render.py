import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt

from live_render import first_completions, gaps, trailing_fps


def main():
    evidence = Path(__file__).resolve().parents[1] / "doc/verification/evidence"
    runs = defaultdict(list)
    with (evidence / "live_render.csv").open() as stream:
        for row in csv.DictReader(stream):
            key = int(row["width"]), row["settings"], int(row["run"])
            runs[key].append((float(row["wall_done_s"]), row["rgb_sha256"]))

    ends = [i / 60 for i in range(60, 601)]
    for metric, title, xlabel, ylabel in [
        ("fps", "Distinct frames in the preceding second", "Wall time (s)", "Distinct fps"),
        ("gaps", "Time between distinct frames", "Gap (ms)", "Gaps at or below (%)"),
    ]:
        fig, axes = plt.subplots(2, 2, figsize=(11, 6), sharex=True, sharey=True)
        for row, width in enumerate((640, 320)):
            for col, settings in enumerate(("default", "reduced")):
                ax = axes[row, col]
                ax.set_title(f"{width} × {width * 3 // 4}   ·   {settings}")
                ax.grid(alpha=0.2)
                ax.spines[["top", "right"]].set_visible(False)
                for run, color in enumerate(("#00689d", "#d35218", "#00876b"), 1):
                    samples = runs[width, settings, run]
                    if metric == "fps":
                        x, y = ends, trailing_fps(samples, ends)
                    else:
                        x = sorted(1000 * gap for gap in gaps(first_completions(samples)))
                        y = [100 * i / len(x) for i in range(1, len(x) + 1)]
                    ax.step(x, y, where="post", color=color, lw=1.4, alpha=0.85, label=f"Run {run}")
                if metric == "gaps":
                    ax.axvline(1000 / 60, color="0.35", ls="--", lw=1)
                else:
                    ax.axhline(60, color="0.35", ls="--", lw=1)
                if row == 1:
                    ax.set_xlabel(xlabel)
                if col == 0:
                    ax.set_ylabel(ylabel)
        fig.suptitle(title, fontsize=16, weight="bold")
        fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False)
        fig.tight_layout(rect=(0, 0.06, 1, 1))
        fig.savefig(evidence / f"live_render_{metric}.png", dpi=145)
        plt.close(fig)


if __name__ == "__main__":
    main()
