"""Managed against original factors over one test window."""
import pandas as pd

from . import stats, strategy
from .design import COST_BPS, COST_GRID


def evaluate(monthly, daily, start, end=None):
    """Returns (headline tests, per-factor table, cost sensitivity, monthly returns)."""
    rv = strategy.realized_variance(daily)
    gross, w = strategy.real_time_version(monthly, rv, cost_bps=0)
    net, _ = strategy.real_time_version(monthly, rv, cost_bps=COST_BPS)
    g, o = strategy.common_window(gross, monthly, start, end)
    n, _ = strategy.common_window(net, monthly, start, end)
    w = w.loc[g.index]

    mom = [c for c in g if c.split(":")[-1] == "Mom"]
    tests = [{"test": label, "returns": kind, **stats.mean_sharpe_difference(r[cols], o[cols])}
             for label, cols in (("all factors", list(g)), ("momentum only", mom))
             for kind, r in (("before costs", g), ("after costs", n))]

    rows = []
    for c in g:
        fit = stats.spanning_alpha(n[c], o[c], hac_lags=6)
        rows.append({"factor": c, "sharpe_original": strategy.sharpe(o[c]),
                     "sharpe_before_costs": strategy.sharpe(g[c]),
                     "sharpe_after_costs": strategy.sharpe(n[c]),
                     "alpha_after_costs": fit["alpha"], "t": fit["t"], "p": fit["p"],
                     "drawdown_original": strategy.max_drawdown(o[c]),
                     "drawdown_after_costs": strategy.max_drawdown(n[c]),
                     "mean_weight": w[c].mean(),
                     "weight_traded_per_year": w[c].diff().abs().mean() * 12})
    factors = pd.DataFrame(rows)
    factors["p_holm"] = stats.holm(factors["p"])

    costs = []
    for bps in COST_GRID:
        r, _ = strategy.real_time_version(monthly, rv, cost_bps=bps)
        r, _ = strategy.common_window(r, monthly, start, end)
        d = strategy.sharpe(r) - strategy.sharpe(o)
        costs.append({"cost_bps": bps, "all_factors": d.mean(), "momentum_only": d[mom].mean()})

    series = pd.concat({"original": o, "before_costs": g, "after_costs": n}, axis=1)
    return pd.DataFrame(tests), factors, pd.DataFrame(costs), series
