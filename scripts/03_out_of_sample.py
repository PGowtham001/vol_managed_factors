"""Step 2: the two out-of-sample tests set out in RESEARCH_LOG.md (entry 3)."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from volman import data, design  # noqa: E402
from volman.evaluate import evaluate  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "results"


def main():
    us, regions = data.load_us(), data.load_regions()
    runs = {
        "us_2016_on": (*us, design.US_OOS_START),
        "regions_full": (*regions, None),
        "regions_2016_on": (*regions, design.US_OOS_START),   # secondary: both new in time and place
    }
    tests = []
    for name, (monthly, daily, start) in runs.items():
        t, f, c, s = evaluate(monthly, daily, start)
        t.insert(0, "sample", name)
        t.insert(1, "start", str(s.index[0]))
        t.insert(2, "end", str(s.index[-1]))
        tests.append(t)
        f.round(4).to_csv(OUT / f"{name}_factors.csv", index=False)
        c.round(4).to_csv(OUT / f"{name}_costs.csv", index=False)
        s.columns = ["|".join(k) for k in s.columns]
        s.round(6).to_csv(OUT / f"{name}_returns.csv", index_label="month")
        print(f"\n=== {name}\n{f.round(3).to_string(index=False)}\n{c.round(3).to_string(index=False)}")
    tests = pd.concat(tests, ignore_index=True)
    tests["verdict"] = ["supported" if lo > 0 else "contradicted" if hi < 0 else "not supported"
                        for lo, hi in zip(tests.lo, tests.hi)]
    tests.round(4).to_csv(OUT / "out_of_sample_tests.csv", index=False)
    print("\n=== tests\n" + tests.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
