"""Spanning regressions and the bootstrap for average Sharpe differences."""
import numpy as np
import pandas as pd
import statsmodels.api as sm

from .design import BLOCK, DRAWS, SEED


def spanning_alpha(managed, original, hac_lags=None):
    """Annualised alpha (in %) of managed on original, with its standard error and t-stat."""
    d = pd.concat([managed, original], axis=1, keys=["y", "x"]).dropna()
    kw = {"cov_type": "HC1"} if hac_lags is None else \
         {"cov_type": "HAC", "cov_kwds": {"maxlags": hac_lags}}
    fit = sm.OLS(d["y"], sm.add_constant(d["x"])).fit(**kw)
    return {"alpha": fit.params["const"] * 1200, "se": fit.bse["const"] * 1200,
            "t": fit.tvalues["const"], "p": fit.pvalues["const"],
            "beta": fit.params["x"], "r2": fit.rsquared, "n": int(fit.nobs)}


def holm(p):
    """Holm-adjusted p-values."""
    p = pd.Series(p)
    s = p.sort_values()
    adj = (s * np.arange(len(s), 0, -1)).cummax().clip(upper=1.0)
    return adj.reindex(p.index)


def stationary_indices(n, draws, block, rng):
    """Politis-Romano stationary bootstrap: blocks of random length that wrap around."""
    start = rng.integers(0, n, size=(draws, n))
    new = rng.random((draws, n)) < 1.0 / block
    new[:, 0] = True
    pos = np.arange(n)
    last = np.maximum.accumulate(np.where(new, pos, 0), axis=1)
    return (np.take_along_axis(start, last, axis=1) + pos - last) % n


def mean_sharpe_difference(managed, original, draws=DRAWS, block=BLOCK, seed=SEED, chunk=500):
    """Average across factors of Sharpe(managed) - Sharpe(original), with a 95% interval.

    Whole months are resampled, so the correlation between factors, and between each
    managed factor and its original, is kept.
    """
    a, b = managed.to_numpy(), original.to_numpy()
    if np.isnan(a).any() or np.isnan(b).any():
        raise ValueError("missing returns in the test window")

    def stat(x, y, axis):
        s = lambda z: np.sqrt(12) * z.mean(axis=axis) / z.std(axis=axis, ddof=1)
        return (s(x) - s(y)).mean(axis=-1)

    rng = np.random.default_rng(seed)
    out = []
    for i in range(0, draws, chunk):
        idx = stationary_indices(len(a), min(chunk, draws - i), block, rng)
        out.append(stat(a[idx], b[idx], 1))
    out = np.concatenate(out)
    lo, hi = np.percentile(out, [2.5, 97.5])
    return {"difference": float(stat(a, b, 0)), "lo": float(lo), "hi": float(hi),
            "se": float(out.std(ddof=1)), "months": len(a), "factors": a.shape[1]}
