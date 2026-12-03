"""
QuantBIST
One fill rule for scoring a fixed holding period (DECISIONS K-75 decision 2, audit B-031, K-138).

A view is scored as "buy at the open of the next session, sell at the close `horizon` sessions after the signal day". K-75
decision 2 says two things about a day locked at a price limit (core.market.limits): a buy does not fill on a day locked at
the UPPER limit (the event drops), and a sell does not fill on a day locked at the LOWER limit: that exit is the open of the
first unlocked session after it (one that has an open price, for the stock and for the benchmark: a session where either is
zero, negative or missing is skipped, as the ML labels and the scenarios skip it), and while there is none (the data ends
locked) the position is still stuck and cannot be scored yet.

    next_unlocked(locked)            the first session at or after each position that is not locked
    buy_blocked(df)                  per signal day: the buy at the next open does not fill
    sell_exit(df, bench, horizon)    per signal day: the exit price, the benchmark's price at the same moment, and whether the
                                     planned exit day was locked
    lock_counts(df, bench, horizon)  how many signals the rule touches: the one definition of K-138's "the number of locked exits
                                     is the same in the three places"

The book, the ML labels and the scenarios apply the rule in their own code (tests/test_limits.py). The three places that score a
fixed horizon (core.reports.forward.forward_excess, core.backtest.expectations.view_excess, core.screen.card.history) use this
module when they are asked to: `respect_limit_locks`, OFF by default. Off, they score exactly as before, so the registered S4
measure keeps its pre-registered scoring (K-133 (4)); on, the corrected figure can be shown next to the old one (K-133 (3)).
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np
import pandas as pd

from core.market.limits import locked_down, locked_up


def is_price(x) -> np.ndarray:
    """True where `x` is a price: a finite number above zero. A zero, a negative number, an infinity and a missing value are defects
    in the data, not prices; a result made of one is left out (K-138, third look at 5b2774f), never printed."""

    x = np.asarray(x, dtype=float)
    with np.errstate(invalid="ignore"):
        return np.isfinite(x) & (x > 0)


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
                unlocked session after it that has an open price, for the stock AND for the benchmark (a session where either
                is not a price is skipped, as the ML labels and the scenarios skip a stock's: it cannot be sold into, and the
                benchmark is read at the same moment). NaN when the data ends before the planned session, or while the position
                is still stuck at the end of the data.
    bench_exit  the benchmark at the same moment (its close, or its open on the day the exit moved to). NaN where `exit` is.
    stuck       the planned session was locked at the lower limit (also when no unlocked session follows).
    """

    n = len(df)
    down = np.asarray(locked_down(df), dtype=bool)
    b_open = bench["open"].reindex(df.index).to_numpy(float)
    b_close = bench["close"].reindex(df.index).to_numpy(float)
    # a session is a place to exit only if the stock can be sold into it (an open price) and the benchmark is read at the same moment
    # (an open price too: its zero open used to read as "the index fell 100 %", an excess return of +85 % instead of -15 %)
    no_open = ~is_price(df["open"].to_numpy(float)) | ~is_price(b_open)
    after = next_unlocked(down | no_open)
    planned = np.arange(n) + horizon
    inside = planned < n
    at = np.where(inside, planned, 0)
    stuck = inside & down[at]
    day = np.where(stuck, after[at + 1], at)  # position of the session the exit happens on
    known = inside & (day < n)
    day = np.where(known, day, 0)
    exit_ = np.where(stuck, df["open"].to_numpy(float)[day], df["close"].to_numpy(float)[at])
    bench_exit = np.where(stuck, b_open[day], b_close[at])
    return pd.DataFrame(
        {"exit": np.where(known, exit_, np.nan), "bench_exit": np.where(known, bench_exit, np.nan), "stuck": stuck},
        index=df.index,
    )


class LockCounts(NamedTuple):
    """What the rule does to one stock at one horizon. A signal day is counted when the registered scoring could score it (the
    entry session and the planned exit session are in the data); the counts after `signals` are nested, none is counted twice."""

    signals: int  # signal days (inside `mask`) the registered scoring can score
    blocked_buys: int  # of them: the buy at the next open does not fill (upper limit), the event drops
    stuck_exits: int  # of the others: the planned exit session is locked at the lower limit
    unresolved: int  # of those: no free session with an open price follows yet, so there is no result until the data goes on

    @property
    def scored(self) -> int:
        """Signal days the rule can score: every signal but the blocked buys and the unresolved exits."""

        return self.signals - self.blocked_buys - self.unresolved

    @property
    def moved(self) -> int:
        """Of the scored days, those whose exit the rule moved to a later open (the registered scoring read the locked close)."""

        return self.stuck_exits - self.unresolved


def lock_counts(df: pd.DataFrame, bench: pd.DataFrame, horizon: int, mask=None) -> LockCounts:
    """Count what the rule touches among the signal days: all of them, or those where `mask` is True (a boolean array or Series
    with one entry per row of `df`). The scorers that take `respect_limit_locks` must agree with these numbers on the same days
    (tests/test_b031_kilitli_gun.py): what they drop is the blocked buys plus the unresolved exits, what they change is `moved`."""

    n = len(df)
    can = np.arange(n) + horizon < n
    if mask is not None:
        can &= np.asarray(mask, dtype=bool)
    blocked = can & buy_blocked(df).to_numpy()
    sold = sell_exit(df, bench, horizon)
    stuck = can & ~blocked & sold["stuck"].to_numpy()
    unresolved = stuck & sold["exit"].isna().to_numpy()
    return LockCounts(int(can.sum()), int(blocked.sum()), int(stuck.sum()), int(unresolved.sum()))


__all__ = ["LockCounts", "buy_blocked", "is_price", "lock_counts", "next_unlocked", "sell_exit"]
