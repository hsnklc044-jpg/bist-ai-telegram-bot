"""
QuantBIST
Is a backtest result distinguishable from luck?

- excess_returns(): daily strategy return minus the benchmark's, same days.
- return_index(): the XU100 getiri endeksi (gross return index, official end-of-day files, K-86). Stocks come
  dividend-adjusted, so their excess return is measured against it; against the price index XU100.IS the
  dividend yield would count as excess (audit B-007).
- inconsistent_sessions(): K-134's second "ölçülemedi" condition (U12): sessions where the return index falls
  against the official price index (price_index()) by more than the data's rounding.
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

from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

TRADING_DAYS = 252
BLOCK = 21
SAMPLES = 2000
ALPHA = 0.05
# decimals(): a value within this share of its last digit's unit of a d-decimal number shows d decimals, so float
# noise (1e-9, or 1153.1499999999999 for 1153.15) adds no places (S93 second eye, 03.12.2026)
NOISE = 1e-3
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


def price_index(db: Path | str | None = None) -> pd.Series:
    """The XU100 price index from the same official files (core.official.indices, column close): the other half of
    K-134's consistency check. Empty when the official database is not there: it is read, never created."""

    from core.official import indices, prices

    path = Path(db) if db is not None else prices.OFFICIAL_DB
    if not path.exists():
        return pd.Series(dtype=float, name=RETURN_INDEX_CODE, index=pd.DatetimeIndex([]))
    series = indices.series(RETURN_INDEX_CODE, column="close", db=path).dropna()
    return series[series > 0]


def decimals(value: float, most: int = 8) -> int:
    """Decimal places a stored value shows: 1153.15 -> 2, 11.5315 -> 4, 1153.0 -> 0; `most` for a computed float.
    Float noise adds none: 1153.15 + 1e-9 and 1153.1499999999999 show 2 (within NOISE of the last digit's unit)."""

    for places in range(most + 1):
        if abs(round(value, places) - value) <= NOISE * 10.0 ** -places:
            return places
    return most


def series_decimals(values) -> int:
    """The decimal places a series is stored with: the most frequent count over its values, a tie going to the larger
    (a value whose last digits are 0 shows fewer). One odd value, stored with more decimals or carrying float noise,
    does not set the count for the whole series as a maximum would (S93 second eye, 03.12.2026). 0 when empty."""

    counts = Counter(decimals(float(v)) for v in values)
    return max(counts, key=lambda places: (counts[places], places)) if counts else 0


def inconsistent_sessions(total: pd.Series, price: pd.Series) -> pd.DatetimeIndex:
    """K-134's second "ölçülemedi" condition (the return index's daily return inconsistent with the price index's), as
    the oversight session's U12 (03.12.2026) implements it. Dividends only ever add to a return index, so its ratio
    to the price index (TR/P) never falls: a session t is inconsistent when ratio_t < ratio_(t-1) × (1 − e_t). e_t is
    the rounding tolerance read from the data's decimal places: each series shows d decimals (series_decimals: the
    most frequent count over its values on these sessions, float noise adding none), so each value may be off by
    0.5 × 10^-d, and e_t is the sum of the four relative half-units (both indices, t and t-1), a bound rounding alone
    cannot cross. Only sessions both series have are compared. One d per series: a window across a change in the
    stored decimals (the official files' scale step of 01.07.2020) gets the more frequent one; Group B's window
    (2023-2026) does not cross it (merkez, 03.12.2026). The rule is theoretical: it was not checked against BIST's
    index methodology documents."""

    both = pd.concat({"tr": total, "p": price}, axis=1, sort=True).dropna()
    if len(both) < 2:
        return pd.DatetimeIndex([])
    places = {c: series_decimals(both[c]) for c in both.columns}
    rel = pd.DataFrame({c: 0.5 * 10.0 ** -places[c] / both[c] for c in both.columns})
    ratio = both["tr"] / both["p"]
    e = rel["tr"] + rel["p"] + rel["tr"].shift(1) + rel["p"].shift(1)
    bad = (ratio < ratio.shift(1) * (1 - e)).fillna(False)
    return pd.DatetimeIndex(both.index[bad.to_numpy(dtype=bool)])


def ratio_ends(total: pd.Series, price: pd.Series):
    """Z21 question 10 (merkez 16.12.2026, Y2): the return index divided by the price index on the first and on the
    last session both series have, as (first day, first ratio, last day, last ratio); None without a common session.
    The research report calls the excess "ölçülemedi" when the last ratio is not above the first (no other
    threshold): over a window with dividends the ratio must have risen."""

    both = pd.concat({"tr": total, "p": price}, axis=1, sort=True).dropna()
    if both.empty:
        return None
    ratio = both["tr"] / both["p"]
    return ratio.index[0], float(ratio.iloc[0]), ratio.index[-1], float(ratio.iloc[-1])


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


__all__ = ["ExcessStats", "bonferroni_level", "bootstrap_excess", "decimals", "excess_returns", "inconsistent_sessions",
           "price_index", "return_index", "series_decimals", "uncovered_days"]
