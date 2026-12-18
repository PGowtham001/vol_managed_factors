"""Every choice that affects a result, in one place. Frozen before the out-of-sample run."""

US_FACTORS = ["Mkt", "SMB", "HML", "Mom", "RMW", "CMA"]
REGIONS = ["Europe", "Japan", "Asia_Pacific_ex_Japan"]

REPLICATION_END = "2015-12"   # last month in Moreira and Muir (2017)
US_OOS_START = "2016-01"
DATA_END = "2026-10"          # vintage used here; later downloads are cut to this month

BURN_IN = 120                 # months of history before the first real-time weight
WEIGHT_CAP = 2.0              # maximum exposure to a factor
COST_BPS = 10.0               # cost per dollar traded, basis points
COST_GRID = [0.0, 5.0, 10.0, 20.0, 50.0]
MIN_DAYS = 10                 # months with fewer daily returns have no variance estimate

BLOCK = 6                     # mean block length of the stationary bootstrap, months
DRAWS = 10_000
SEED = 20261218


def sides(factor):
    """Dollars traded per unit change in weight: a long-short factor trades both legs."""
    return 1.0 if factor.split(":")[-1] == "Mkt" else 2.0
