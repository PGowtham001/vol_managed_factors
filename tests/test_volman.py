import numpy as np
import pandas as pd
import pytest

from volman.data import parse
from volman.stats import holm, mean_sharpe_difference, spanning_alpha, stationary_indices
from volman.strategy import (common_window, max_drawdown, paper_version, real_time_version,
                             realized_variance)


@pytest.fixture
def fake():
    rng = np.random.default_rng(0)
    days = pd.bdate_range("1990-01-01", "2009-12-31")
    vol = 0.01 * np.exp(np.sin(np.arange(len(days)) / 200))
    daily = pd.DataFrame({"Mkt": rng.normal(0.0004, vol), "SMB": rng.normal(0.0001, vol / 2)}, index=days)
    monthly = (1 + daily).groupby(daily.index.to_period("M")).prod() - 1
    return monthly, daily


def test_parse_stops_before_annual_table():
    text = "note 2026\n\n,Mkt-RF,SMB\n192607,  2.89, -99.99\n192608, -1.00,  0.50\n\n Annual\n,Mkt-RF,SMB\n  1927, 29.0, 1.0\n"
    df = parse(text, 6)
    assert list(df.columns) == ["Mkt", "SMB"] and len(df) == 2
    assert df.iloc[0, 0] == pytest.approx(0.0289) and np.isnan(df.iloc[0, 1])


def test_parse_accepts_spaced_regional_layout():
    df = parse("\n,WML\n19900702    ,1.50\n19900703    ,-8.04\n", 8)
    assert df["Mom"].tolist() == pytest.approx([0.015, -0.0804])


def test_variance_is_monthly(fake):
    _, daily = fake
    rv = realized_variance(daily)
    x = daily.loc["1995-03", "Mkt"]
    assert rv.loc["1995-03", "Mkt"] == pytest.approx(((x - x.mean()) ** 2).mean() * 22)


def test_paper_version_matches_volatility(fake):
    monthly, daily = fake
    managed, _ = paper_version(monthly, realized_variance(daily))
    ok = managed.notna().all(axis=1)
    assert np.allclose(managed[ok].std(), monthly[ok].std())


def test_real_time_version_never_uses_the_future(fake):
    """Changing everything from month T on must not change any weight up to and including T."""
    monthly, daily = fake
    cut = pd.Period("2004-06", "M")
    m2, d2 = monthly.copy(), daily.copy()
    m2.loc[cut:] = 0.5
    d2.loc[cut.start_time:] *= 7
    _, w1 = real_time_version(monthly, realized_variance(daily))
    _, w2 = real_time_version(m2, realized_variance(d2))
    pd.testing.assert_frame_equal(w1.loc[:cut], w2.loc[:cut])
    assert not np.allclose(w1.loc[cut + 1:], w2.loc[cut + 1:])


def test_costs_and_cap(fake):
    monthly, daily = fake
    rv = realized_variance(daily)
    gross, w = real_time_version(monthly, rv, cap=1.5, cost_bps=0)
    net, _ = real_time_version(monthly, rv, cap=1.5, cost_bps=10)
    assert w.max().max() <= 1.5
    t = pd.Period("2005-05", "M")
    move = (w.loc[t] - w.loc[t - 1]).abs()
    assert (gross - net).loc[t, "Mkt"] == pytest.approx(move["Mkt"] * 0.001)
    assert (gross - net).loc[t, "SMB"] == pytest.approx(move["SMB"] * 0.002)


def test_spanning_alpha_recovers_known_value():
    rng = np.random.default_rng(1)
    x = pd.Series(rng.normal(0, 0.04, 5000))
    y = 0.002 + 0.5 * x + rng.normal(0, 0.01, 5000)
    fit = spanning_alpha(y, x)
    assert fit["alpha"] == pytest.approx(2.4, abs=0.5) and fit["beta"] == pytest.approx(0.5, abs=0.02)


def test_holm():
    assert holm({"a": 0.01, "b": 0.04, "c": 0.03}).to_dict() == pytest.approx({"a": 0.03, "b": 0.06, "c": 0.06})


def test_bootstrap_blocks_are_consecutive():
    idx = stationary_indices(100, 200, 6, np.random.default_rng(2))
    assert idx.min() >= 0 and idx.max() < 100
    assert ((np.diff(idx, axis=1) % 100) == 1).mean() == pytest.approx(1 - 1 / 6, abs=0.02)


def test_identical_series_have_zero_difference(fake):
    monthly, _ = fake
    r = mean_sharpe_difference(monthly, monthly, draws=200)
    assert r["difference"] == r["lo"] == r["hi"] == 0


def test_window_rejects_gaps(fake):
    monthly, _ = fake
    broken = monthly.copy()
    broken.iloc[50] = np.nan
    with pytest.raises(ValueError):
        common_window(broken, monthly)


def test_drawdown_counts_a_first_month_loss():
    assert max_drawdown(pd.Series([-0.1, 0.05])) == pytest.approx(-0.1)


def test_evaluate_runs_end_to_end(fake):
    from volman.evaluate import evaluate
    monthly, daily = (x.assign(Mom=x["SMB"] * 0.5 + x["Mkt"] * 0.1) for x in fake)
    tests, factors, costs, series = evaluate(monthly, daily, "2005-01")
    assert len(tests) == 4 and len(factors) == 3 and str(series.index[0]) == "2005-01"
    assert tests.loc[0, "difference"] > tests.loc[1, "difference"]      # costs can only hurt
    assert costs.all_factors.is_monotonic_decreasing
