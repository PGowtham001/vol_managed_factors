"""Step 3: checks chosen AFTER seeing the results. Description, not evidence."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from volman import stats  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "results"
KINDS = {"before_costs": "before costs", "after_costs": "after costs"}


def load(name):
    s = pd.read_csv(OUT / f"{name}_returns.csv", index_col="month")
    s.index = pd.PeriodIndex(s.index, freq="M")
    s.columns = pd.MultiIndex.from_tuples([c.split("|") for c in s.columns])
    return s


def main():
    us, reg = load("us_2016_on"), load("regions_full")
    rows = []
    for kind, label in KINDS.items():
        for period, win in (("to 2015-12", slice(None, "2015-12")), ("from 2016-01", slice("2016-01", None))):
            cols = list(reg["original"])
            groups = {"all factors": cols, "momentum": [c for c in cols if c.endswith("Mom")],
                      "all except momentum": [c for c in cols if not c.endswith("Mom")]}
            for g, use in groups.items():
                r = stats.mean_sharpe_difference(reg[kind][use].loc[win], reg["original"][use].loc[win])
                rows.append({"check": "regions by period", "detail": f"{g}, {period}", "returns": label, **r})
        for block in (3, 12, 24):
            for name, s in (("us_2016_on", us), ("regions_full", reg)):
                r = stats.mean_sharpe_difference(s[kind], s["original"], block=block)
                rows.append({"check": "bootstrap block", "detail": f"{name}, {block} months", "returns": label, **r})
    out = pd.DataFrame(rows)
    out.round(4).to_csv(OUT / "after_the_fact.csv", index=False)
    print(out.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
