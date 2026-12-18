"""Step 1: the paper's own period (to 2015-12). Nothing after that month is loaded into a result."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from volman import data, design, stats, strategy  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "results"
# Moreira and Muir (2017), Table I, univariate regressions: alpha and standard error, % a year
PAPER = {"Mkt": (4.86, 1.56), "SMB": (-0.58, 0.91), "HML": (1.97, 1.02),
         "Mom": (12.51, 1.71), "RMW": (2.44, 0.83), "CMA": (0.38, 0.67)}


def main():
    monthly, daily = data.load_us()
    end = pd.Period(design.REPLICATION_END, "M")
    monthly, daily = monthly[:end], daily[:end.end_time]
    rv = strategy.realized_variance(daily)

    managed, w = strategy.paper_version(monthly, rv)
    rows = []
    for f in design.US_FACTORS:
        fit = stats.spanning_alpha(managed[f], monthly[f])
        ok = managed[f].notna()
        rows.append({"factor": f, "paper_alpha": PAPER[f][0], "paper_se": PAPER[f][1],
                     "alpha": fit["alpha"], "se": fit["se"], "t": fit["t"], "months": fit["n"],
                     "sharpe_original": strategy.sharpe(monthly[f][ok]),
                     "sharpe_managed": strategy.sharpe(managed[f][ok]),
                     "max_weight": w[f].max()})
    rep = pd.DataFrame(rows)
    rep.round(4).to_csv(OUT / "replication.csv", index=False)
    print(rep.round(2).to_string(index=False))

    # From the paper's version to one that could be traded, on one common window.
    first = real_time_start(monthly, rv)
    steps = {
        "paper version": managed,
        "real-time constant": strategy.real_time_version(monthly, rv, cap=None, cost_bps=0)[0],
        "+ weight cap": strategy.real_time_version(monthly, rv, cost_bps=0)[0],
        "+ trading costs": strategy.real_time_version(monthly, rv)[0],
    }
    rows = []
    for name, r in steps.items():
        a, b = strategy.common_window(r, monthly, first)
        res = stats.mean_sharpe_difference(a, b)
        rows.append({"version": name, "start": str(a.index[0]), "end": str(a.index[-1]), **res,
                     **{f: strategy.sharpe(a[f]) - strategy.sharpe(b[f]) for f in design.US_FACTORS}})
    st = pd.DataFrame(rows)
    st.round(4).to_csv(OUT / "replication_steps.csv", index=False)
    print(st.round(3).to_string(index=False))


def real_time_start(monthly, rv):
    r, _ = strategy.real_time_version(monthly, rv)
    return r.dropna().index[0]


if __name__ == "__main__":
    main()
