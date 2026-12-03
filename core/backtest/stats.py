"""
QuantBIST
Is a backtest result distinguishable from luck?

- excess_returns(): daily strategy return minus the benchmark's, same days.
- return_index(): the XU100 getiri endeksi (gross return index, official end-of-day files, K-86). Stocks come
  dividend-adjusted, so their excess return is measured against it; against the price index XU100.IS the
  dividend yield would count as excess (audit B-007).
- bootstrap_excess(): moving-block bootstrap of the mean daily excess,
  annualised. Blocks (default 21 sessions, about a month) keep the
  autocorrelation and volatility clusters that an ordinary bootstrap
  would destroy, so the interval is not falsely narrow.
- When k strategies are compared, the interval is widened to the
  Bonferroni level 1 - alpha / k: testing many rules and keeping the best
  one is the most common way to fool oneself (data snooping).

A rule counts as "beating XU100" only when the whole interval is above
zero. Anything else is reported as not significant, whatever its point
estimate.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

TRADING_DAYS = 252
BLOCK = 21
SAMPLES = 2000
ALPHA = 0.05
RETURN_INDEX_CODE = "XU100"  # core.official.indices: its return_close column is the XU100 getiri endeksi


@dataclass
class ExcessStats:
    mean: float  # annualised mean daily excess return (arithmetic)
    low: float
    high: float
    level: float
    days: int

    @property
    def significant(self) -> bool:
        return self.low > 0

    @property
    def verdict(self) -> str:
        if self.significant:
            return "XU100'den anlamlı yüksek"
        if self.high < 0:
            return "XU100'den anlamlı düşük"
        return "anlamlı değil"


def excess_returns(equity: pd.Series, benchmark_close: pd.Series) -> pd.Series:
    joined = pd.concat({"s": equity, "b": benchmark_close}, axis=1, sort=True).dropna()
    daily = joined.pct_change().dropna()
    return daily["s"] - daily["b"]


def return_index(db: Path | str | None = None) -> pd.Series:
    """The XU100 getiri endeksi (dividends reinvested) from Borsa İstanbul's official end-of-day files
    (core.official.indices, K-86). Empty when the official database is not there: it is read, never created."""

    from core.official import indices, prices

    path = Path(db) if db is not None else prices.OFFICIAL_DB
    if not path.exists():
        return pd.Series(dtype=float, name=RETURN_INDEX_CODE, index=pd.DatetimeIndex([]))
    series = indices.series(RETURN_INDEX_CODE, column="return_close", db=path).dropna()
    return series[series > 0]


def uncovered_days(benchmark: pd.Series, days) -> int:
    """How many of `days` the benchmark has no value for; 0 means it covers the whole period."""

    return int(len(pd.DatetimeIndex(days).difference(benchmark.dropna().index)))


def bonferroni_level(tests: int, alpha: float = ALPHA) -> float:
    return 1 - alpha / max(tests, 1)


def bootstrap_excess(
    excess: pd.Series,
    level: float = 1 - ALPHA,
    block: int = BLOCK,
    samples: int = SAMPLES,
    seed: int = 0,
) -> ExcessStats | None:
    values = np.asarray(excess.dropna(), dtype=float)
    n = len(values)
    if n < 2 * block:
        return None

    rng = np.random.default_rng(seed)
    blocks = int(np.ceil(n / block))
    # circular moving blocks: each sample is `blocks` random starting points
    starts = rng.integers(0, n, size=(samples, blocks))
    index = (starts[:, :, None] + np.arange(block)) % n
    means = values[index.reshape(samples, -1)[:, :n]].mean(axis=1)

    tail = (1 - level) / 2
    low, high = np.quantile(means, [tail, 1 - tail])

    return ExcessStats(
        mean=float(values.mean() * TRADING_DAYS),
        low=float(low * TRADING_DAYS),
        high=float(high * TRADING_DAYS),
        level=level,
        days=n,
    )


__all__ = ["ExcessStats", "bonferroni_level", "bootstrap_excess", "excess_returns", "return_index", "uncovered_days"]
