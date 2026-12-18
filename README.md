# Do volatility-managed factors survive out of sample?

Moreira and Muir (2017) showed that holding less of a stock factor after a volatile month, and more
after a calm one, raises its risk-adjusted return. Their US data stop in 2015. This project
reproduces their result, then tests it on later data and in other regions, with rules a trader could
have followed and trading costs included.

**Mostly, it does not survive.**

- **US after 2015:** no gain before costs, and worse after them.
- **Other regions, 2000–2026:** a real gain before costs, all of it lost to trading costs.
- **Momentum outside the US** is the exception. It keeps its gain after costs over the full period,
  though most of that was earned before 2016.

![Change in Sharpe ratio for each test, before and after costs](results/figures/01_out_of_sample.png)

## Results

The test plan was [committed](RESEARCH_LOG.md) before any of these numbers were computed. Each figure
is the average change in annualised Sharpe ratio, managed minus original, with a 95% interval.

| Sample | Factors | Before costs | After costs |
|---|---|---|---|
| US, 2016-01 to 2026-10 | all 6 | −0.08 (−0.25 to 0.09) | **−0.18** (−0.35 to −0.02) |
| US, 2016-01 to 2026-10 | momentum | +0.10 (−0.29 to 0.46) | −0.01 (−0.41 to 0.37) |
| Europe, Japan, Asia Pacific ex Japan, 2000-12 to 2026-10 | all 18 | **+0.11** (0.02 to 0.19) | 0.00 (−0.10 to 0.08) |
| Same regions and period | momentum (3) | **+0.51** (0.22 to 0.81) | **+0.40** (0.11 to 0.70) |

Bold means the interval excludes zero.

- **Costs decide it.** Weights move a lot from month to month. At 10 basis points per dollar
  traded, the average gain outside the US is gone. Momentum's gain lasts until somewhere between 20 and 50.
- **Momentum differs by region.** Its Sharpe ratio after costs rises from 0.73 to 1.40 in Europe, 0.07 to
  0.34 in Japan and 0.99 to 1.26 in Asia Pacific. Only Europe's alpha passes a correction for testing 18 factors.
- **The gain has faded.** Looking back after the fact, momentum outside the US improved by 0.56 up to 2015
  and by 0.12 since (−0.14 to 0.37), after costs.

![Growth of momentum in three regions, original and volatility-managed](results/figures/02_momentum_regions.png)

## The replication

Alpha of the managed factor over the original, % a year, on data to 2015:

| | Mkt | SMB | HML | Mom | RMW | CMA |
|---|---|---|---|---|---|---|
| Paper, Table I | 4.86 | −0.58 | 1.97 | 12.51 | 2.44 | 0.38 |
| This project | 4.79 | −0.47 | 1.70 | 12.41 | 2.88 | 0.25 |

The paper's version cannot be traded, because it uses the full sample to set its scale and sometimes
holds 8 to 20 times the factor. Removing both features barely changes the average gain. Adding
costs cuts it from 0.15 to 0.04, even inside the paper's own period.

## Method

```
weight(t) = min(2, c(t-1) / variance of daily returns in month t-1)
c(t-1)    = scale that matches the original factor's volatility, using data up to t-1 (120+ months)
cost(t)   = 10 bps × |weight(t) − weight(t-1)| × legs traded (1 for the market, 2 for long-short)
```

Intervals come from a stationary bootstrap that resamples whole months, which keeps the correlation
between factors. Every setting is in [`volman/design.py`](volman/design.py).

## Limits

- **The US test is short.** With 130 months it can only detect large improvements, so "no gain
  before costs" there is weak evidence.
- **Costs are simplified.** They cover changes in the volatility weight only. Trading inside each factor,
  short-selling fees and market impact are left out, so real results would probably be worse.
- **The expectations were not blind.** Cederburg et al. (2020) had already reported weak real-time
  results across 103 strategies, and the original paper also looked at country market indexes.

## Reproduce

```bash
pip install -r requirements.txt
python scripts/01_fetch_data.py      # about 18 small files, no account needed
python scripts/02_replicate.py       # the paper's period
python scripts/03_out_of_sample.py   # the tests above
python scripts/04_after_the_fact.py  # checks chosen after seeing the results
python scripts/05_figures.py
pytest
```

The data library is revised from time to time. `data/manifest.json` records the version used here, and
the first script tells you if yours differs. The tests include one that changes all future data and
checks that no past weight moves.

| Path | Contents |
|---|---|
| `RESEARCH_LOG.md` | Question, expectations, test plan and findings, in order |
| `volman/` | Data, strategy, statistics and frozen settings |
| `scripts/` | Numbered steps |
| `results/` | Every table, monthly return series and figure |

## Sources

- Data: [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html),
  copyright Eugene F. Fama and Kenneth R. French. The raw files are downloaded, not included here.
- A. Moreira and T. Muir (2017), [Volatility-Managed Portfolios](https://amoreira2.github.io/alan-moreira.github.io/VolPortfolios_published.pdf),
  *Journal of Finance* 72(4).
- S. Cederburg, M. O'Doherty, F. Wang and X. Yan (2020),
  [On the performance of volatility-managed portfolios](https://www.lehigh.edu/~xuy219/research/COWY.pdf),
  *Journal of Financial Economics* 138(1).

For research and education only, not investment advice.
