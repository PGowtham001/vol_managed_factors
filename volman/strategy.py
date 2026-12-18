"""Volatility-managed returns.

The managed factor holds w(t) of the factor during month t, where w(t) is proportional
to 1 / variance of daily returns in month t-1.
"""
import numpy as np
import pandas as pd

from .design import BURN_IN, COST_BPS, MIN_DAYS, WEIGHT_CAP, sides


def realized_variance(daily, min_days=MIN_DAYS):
    """Variance of daily returns in each calendar month, scaled to 22 trading days."""
    g = daily.groupby(daily.index.to_period("M"))
    return (g.var(ddof=0) * 22).where(g.count() >= min_days)


def paper_version(monthly, rv):
    """The paper's construction. The scaling constant uses the whole sample, so nobody
    could have traded it: it sets the managed factor's volatility equal to the original's."""
    inv = (1.0 / rv.where(rv > 0)).shift(1, freq="M").reindex(monthly.index)
    raw = monthly * inv
    ok = raw.notna()
    c = monthly.where(ok).std() / raw.std()
    return raw * c, inv * c


def real_time_version(monthly, rv, cap=WEIGHT_CAP, cost_bps=COST_BPS, burn_in=BURN_IN):
    """Same idea using only information available when the weight is set.

    The weight for month t uses variance from month t-1 and a constant estimated on
    returns up to month t-1. It is capped, and changes in weight pay trading costs.
    Returns (net returns, weights).
    """
    inv = (1.0 / rv.where(rv > 0)).shift(1, freq="M").reindex(monthly.index)
    raw = monthly * inv
    past = monthly.where(raw.notna())
    c = (past.expanding(burn_in).std() / raw.expanding(burn_in).std()).shift(1)
    w = c * inv
    if cap is not None:
        w = w.clip(upper=cap)
    n_sides = pd.Series({k: sides(k) for k in monthly.columns})
    traded = w.diff().abs().fillna(w.abs()) * n_sides
    return w * monthly - traded * cost_bps / 1e4, w


def common_window(a, b, start=None, end=None):
    """Both series on the months where every column of both exists."""
    ok = a.notna().all(axis=1) & b.notna().all(axis=1)
    a, b = a[ok][start:end], b[ok][start:end]
    if len(a) and len(a) != (a.index[-1] - a.index[0]).n + 1:
        raise ValueError("gap inside the evaluation window")
    return a, b


def sharpe(r):
    return np.sqrt(12) * r.mean() / r.std()


def max_drawdown(r):
    wealth = (1 + r).cumprod()
    return (wealth / wealth.cummax().clip(lower=1.0) - 1).min()
