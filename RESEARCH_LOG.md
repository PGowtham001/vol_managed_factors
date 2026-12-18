# Research log

Entries are in the order the work was done. Entries 1 to 3 were committed before any
out-of-sample number was computed; the git history shows this.

## 1. Question

Moreira and Muir (2017, *Journal of Finance*) scale each stock factor by the inverse of last
month's variance: hold less after a volatile month, more after a calm one. On US data to 2015
this gives positive alpha for most factors. The idea works if volatility is persistent and
expected return does not rise with it in proportion.

Does it hold after the paper's sample ends, in other regions, and with rules a trader could follow?

**What I expect.** The effect is contested. Cederburg, O'Doherty, Wang and Yan (2020, *JFE*) find
no systematic gain across 103 strategies in real time, with momentum among the exceptions. So I
expect momentum to hold up, and the average across factors to be weak, especially after costs.

**What would make me wrong:** the average Sharpe improvement is clearly above zero out of sample
after costs, or momentum shows none.

## 2. Replication, data to 2015-12 only

The paper's construction reproduces closely on today's data vintage (`results/replication.csv`).
Alphas in % a year, paper against mine: Mkt 4.86 / 4.79, SMB -0.58 / -0.47, HML 1.97 / 1.70,
Mom 12.51 / 12.41, RMW 2.44 / 2.88, CMA 0.38 / 0.25.

The paper's version cannot be traded: its scaling constant uses the whole sample, and weights reach
8 to 20 times. `results/replication_steps.csv` changes one thing at a time, on 1973-08 to 2015-12.
The figure is the average Sharpe improvement over the six factors:

| version | improvement | 95% interval |
|---|---|---|
| paper version | 0.14 | 0.02 to 0.24 |
| constant estimated in real time | 0.13 | 0.01 to 0.24 |
| + weight capped at 2 | 0.15 | 0.03 to 0.24 |
| + 10 bps per dollar traded | 0.04 | -0.08 to 0.14 |

Look-ahead and leverage are not the problem. Trading costs are: even inside the paper's own
period, most of the average gain goes. Momentum is the exception (+0.50 after costs).

The cap (2), cost (10 bps) and 120-month burn-in were set before this table was produced and have
not been changed since.

## 3. Test plan, fixed before the run

**Strategy:** real-time constant, weight capped at 2, 10 bps per dollar traded. Long-short factors
pay on both legs. All settings are in `volman/design.py`.

**Two samples**
- *New time:* six US factors, 2016-01 to 2026-10. The paper stops in 2015.
- *New place:* the same six factors in Europe, Japan and Asia Pacific ex Japan. Data start in 1990
  and the first 120 months set the first weight, so the test starts in late 2000.

**Four tests in each sample:** the average improvement in annualised Sharpe ratio (managed minus
original) for all factors and for momentum only, each before and after costs. The all-factor
test is the main one. Before costs asks whether the effect exists; after costs, whether it pays.

**Verdicts:** *supported* if the 95% interval is above zero, *contradicted* if it is below zero,
otherwise *not supported*. Intervals come from a stationary bootstrap of whole months (average
block 6 months, 10,000 draws).

**Power.** The US sample is only 130 months. Scaling the replication standard error (0.053 on 509
months) gives about 0.105, so a true improvement needs to be near 0.29 to be found 80% of the
time, twice the size seen in the replication. A US "not supported" will therefore be weak
evidence against the effect. The regional sample is longer and has 18 factors, so it carries more weight.

**Secondary, for description only:** per-factor alphas with Holm-adjusted p-values, cost
sensitivity, and the regions from 2016 on.

**Known limits.** I have read the later literature, so my expectations are not blind. The paper also
tested country market indexes, so the regional *market* factors are not fully new. Costs cover
only changes in the volatility weight, not the trading inside each factor.

## 4. Out-of-sample results

Run once with the settings in entry 3. Full table: `results/out_of_sample_tests.csv`.

| sample | factors | returns | improvement | 95% interval | verdict |
|---|---|---|---|---|---|
| US 2016 on | all | before costs | -0.08 | -0.25 to 0.09 | not supported |
| US 2016 on | all | after costs | -0.18 | -0.35 to -0.02 | contradicted |
| US 2016 on | momentum | before costs | 0.10 | -0.29 to 0.46 | not supported |
| US 2016 on | momentum | after costs | -0.01 | -0.41 to 0.37 | not supported |
| Regions | all | before costs | 0.11 | 0.02 to 0.19 | supported |
| Regions | all | after costs | 0.00 | -0.10 to 0.08 | not supported |
| Regions | momentum | before costs | 0.51 | 0.22 to 0.81 | supported |
| Regions | momentum | after costs | 0.40 | 0.11 to 0.70 | supported |

**Against my expectations (entry 1).** The average across factors is weak after costs, as expected. Momentum
holds up in the regions, as expected, but not in the US after 2015, which I did not expect. The US
momentum interval is wide enough to include the gain seen before 2015, so this does not show that it has gone.

**Per factor.** After a Holm correction across the 18 regional factors, only European momentum has a
significant alpha after costs (6.4% a year, t 5.6). Asia Pacific momentum is similar in size (6.2%)
but noisier (t 2.4, adjusted p 0.27).

**Drawdowns** are smaller for most managed factors, but the managed versions also hold less on
average, so this is not a like-for-like gain.

## 5. After the fact

These checks were chosen after seeing entry 4 (`results/after_the_fact.csv`). They describe; they do not test.

- **It is fading or it was lucky.** In the regions, the after-cost change for all factors is +0.07 to 2015 and
  -0.13 since. For momentum it is +0.56 and then +0.12. I cannot tell decay from chance with this much data.
- **Without momentum there is little left.** The other 15 regional factors improve by 0.08 before costs up
  to 2015 and lose 0.06 since. Both intervals include zero.
- **Bootstrap block length** (3, 12 or 24 months) does not change the US or after-cost verdicts. At 24 months
  the regional before-cost interval just touches zero (-0.004 to 0.215).
- The headline figures were recomputed with separately written code that shares nothing with `volman/`, and matched.

## 6. What I would do next

Slower-moving weights, such as a longer variance window or a no-trade band, are the obvious way to keep the gain
and lose the cost. Any such rule chosen now would be fitted to data I have already seen, so it needs
new data: later months, or factors outside this library.
