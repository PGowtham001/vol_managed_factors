"""Draw the README figures from the saved results."""
from pathlib import Path

import matplotlib
import matplotlib.dates

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "results"
FIG = OUT / "figures"
BLUE, ORANGE, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e7e7e7"
plt.rcParams.update({"font.size": 10, "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK, "axes.edgecolor": GRID, "axes.titlesize": 12,
                     "axes.titlelocation": "left", "figure.facecolor": "white"})


def label(x):
    """Signed, two decimals, with a plain 0.00 instead of a signed zero."""
    s = f"{x:+.2f}".replace("-", "−")
    return s if s[1:] != "0.00" else "0.00"


def headline():
    t = pd.read_csv(OUT / "out_of_sample_tests.csv")
    t = t[t["sample"] != "regions_2016_on"]
    rows = [("us_2016_on", "all factors", "US, 2016–2026\nall 6 factors"),
            ("regions_full", "all factors", "Other regions, 2000–2026\nall 18 factors"),
            ("us_2016_on", "momentum only", "US, 2016–2026\nmomentum only"),
            ("regions_full", "momentum only", "Other regions, 2000–2026\nmomentum only (3)")]
    fig, ax = plt.subplots(figsize=(8.6, 4.4))
    ax.axvline(0, color=INK2, lw=1)
    for i, (sample, test, _) in enumerate(rows):
        for kind, color, dy in (("before costs", BLUE, 0.16), ("after costs", ORANGE, -0.16)):
            r = t[(t["sample"] == sample) & (t.test == test) & (t.returns == kind)].iloc[0]
            y = len(rows) - 1 - i + dy
            ax.plot([r.lo, r.hi], [y, y], color=color, lw=2, solid_capstyle="round")
            ax.plot(r.difference, y, "o", color=color, ms=9, mec="white", mew=1.5,
                    label=kind.capitalize() if i == 0 else None)
            ax.annotate(label(r.difference), (r.hi, y), xytext=(8, 0),
                        textcoords="offset points", va="center", fontsize=9, color=INK)
    ax.set_yticks(range(len(rows)), [r[2] for r in rows[::-1]])
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xlabel("Change in Sharpe ratio from managing volatility (average, with 95% interval)")
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    ax.spines[:].set_visible(False)
    fig.suptitle("Only momentum outside the US keeps its gain after costs", x=0.02, ha="left", fontsize=13)
    fig.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.01, 0.94), ncols=2,
               frameon=False, labelcolor=INK2)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(FIG / "01_out_of_sample.png", dpi=150)


def momentum():
    s = pd.read_csv(OUT / "regions_full_returns.csv", index_col="month")
    x = pd.PeriodIndex(s.index, freq="M").to_timestamp(how="end")
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.9), sharey=True)
    for ax, (key, name) in zip(axes, (("Europe", "Europe"), ("Japan", "Japan"),
                                      ("Asia_Pacific_ex_Japan", "Asia Pacific ex Japan"))):
        for kind, color, label in (("original", BLUE, "Original momentum"),
                                   ("after_costs", ORANGE, "Volatility-managed, after costs")):
            r = s[f"{kind}|{key}:Mom"]
            r = r * 0.10 / (r.std() * np.sqrt(12))
            ax.plot(x, (1 + r).cumprod(), color=color, lw=2, label=label)
        ax.set_yscale("log")
        ax.set_yticks([1, 2, 5, 10, 20], ["1", "2", "5", "10", "20"])
        ax.minorticks_off()
        ax.set_title(name, fontsize=10.5)
        ax.grid(axis="y", color=GRID, lw=0.8)
        ax.tick_params(length=0)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.xaxis.set_major_locator(matplotlib.dates.YearLocator(10))
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%Y"))
    axes[0].set_ylabel("Growth of 1 (log scale)")
    fig.suptitle("Momentum outside the US, both versions scaled to 10% volatility", x=0.02, ha="left", fontsize=13)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.01, 0.93), ncols=2,
               frameon=False, labelcolor=INK2)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(FIG / "02_momentum_regions.png", dpi=150)


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    headline()
    momentum()
