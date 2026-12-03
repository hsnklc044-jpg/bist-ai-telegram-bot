"""
QuantBIST
One fill rule for scoring a fixed holding period (DECISIONS K-75 decision 2, audit B-031, K-138).

A view is scored as "buy at the open of the next session, sell at the close `horizon` sessions after the signal day". K-75
decision 2 says two things about a day locked at a price limit (core.market.limits): a buy does not fill on a day locked at
the UPPER limit (the event drops), and a sell does not fill on a day locked at the LOWER limit: that exit is the open of the
first unlocked session after it (one that has an open price: a zero or missing open is skipped, as the ML labels and the
scenarios skip it), and while there is none (the data ends locked) the position is still stuck and cannot be scored yet.

    next_unlocked(locked)            the first session at or after each position that is not locked
    buy_blocked(df)                  per signal day: the buy at the next open does not fill
    sell_exit(df, bench, horizon)    per signal day: the exit price, the benchmark's price at the same moment, and whether the
                                     planned exit day was locked

The book, the ML labels and the scenarios apply the rule in their own code (tests/test_limits.py). The three places that score a
fixed horizon (core.reports.forward.forward_excess, core.backtest.expectations.view_excess, core.screen.card.history) use this
module when they are asked to: `respect_limit_locks`, OFF by default. Off, they score exactly as before, so the registered S4
measure keeps its pre-registered scoring (K-133 (4)); on, the corrected figure can be shown next to the old one (K-133 (3)).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from core.market.limits import locked_down, locked_up


def next_unlocked(locked) -> np.ndarray:
    """For each position i of `locked`: the position of the first session at or after i that is NOT locked, or len(locked)
    when there is none. The result has one more entry than `locked`; its last one is len(locked)."""

    locked = np.asarray(locked, dtype=bool)
    n = len(locked)
    free = np.where(locked, n, np.arange(n))
    return np.append(np.minimum.accumulate(free[::-1])[::-1], n)


def buy_blocked(df: pd.DataFrame) -> pd.Series:
    """Per signal day t (the index of `df`): the buy at the open of session t + 1 does not fill, because that session is
    locked at the upper limit. The last day has no next session and is not blocked."""

    return pd.Series(locked_up(df), index=df.index).shift(-1, fill_value=False).astype(bool)


def sell_exit(df: pd.DataFrame, bench: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """Per signal day t (the index of `df`): where a holder who sells `horizon` sessions after t gets out.

    exit        the close of session t + horizon; when that session is locked at the lower limit, the open of the first
                unlocked session after it that has an open price (a session whose open is zero or missing is skipped, as the
                ML labels and the scenarios skip it: it cannot be sold into). NaN when the data ends before the planned
                session, or while the position is still stuck at the end of the data.
    bench_exit  the benchmark at the same moment (its close, or its open on the day the exit moved to). NaN where `exit` is.
    stuck       the planned session was locked at the lower limit (also when no unlocked session follows).
    """

    n = len(df)
    down = np.asarray(locked_down(df), dtype=bool)
    with np.errstate(invalid="ignore"):
        no_open = ~(df["open"].to_numpy(float) > 0)  # zero, negative or missing: not a price a sell can be filled at
    after = next_unlocked(down | no_open)
    planned = np.arange(n) + horizon
    inside = planned < n
    at = np.where(inside, planned, 0)
    stuck = inside & down[at]
    day = np.where(stuck, after[at + 1], at)  # position of the session the exit happens on
    known = inside & (day < n)
    day = np.where(known, day, 0)
    b_open = bench["open"].reindex(df.index).to_numpy(float)
    b_close = bench["close"].reindex(df.index).to_numpy(float)
    exit_ = np.where(stuck, df["open"].to_numpy(float)[day], df["close"].to_numpy(float)[at])
    bench_exit = np.where(stuck, b_open[day], b_close[at])
    return pd.DataFrame(
        {"exit": np.where(known, exit_, np.nan), "bench_exit": np.where(known, bench_exit, np.nan), "stuck": stuck},
        index=df.index,
    )


__all__ = ["buy_blocked", "next_unlocked", "sell_exit"]
