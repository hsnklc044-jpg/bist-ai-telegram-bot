"""B-031 (denetim 28.11.2026) / K-138 (K-T6): K-75 decision 2 in the three places that still do not apply it.

K-75 decision 2: a buy does not fill on a day locked at the UPPER limit (the event drops), a sell does not fill on a day
locked at the LOWER limit (the exit is the open of the first unlocked day, and while no such day exists the position is
still stuck). The book (`store._follow`), the ML labels, the scenarios and the card's ENTRY follow it and are tested in
tests/test_limits.py. Three places score a fixed horizon without it:

  * `core.reports.forward.forward_excess`     the live S4 scorer: entry at the next open, exit at the close `h` later;
  * `core.backtest.expectations.view_excess`  its vectorized twin, the backtest reference (tests/test_expectations.py
                                              keeps the two equal, so a fix has to change both);
  * `core.screen.card.history`                the /tara card's EXIT (its entry is right).

What the tests do: each case builds a few candles with ONE locked day and states what K-75 says. The cases are written as
`xfail(strict=True)`: they document today's defect and run, and the day the pre-registered change (K-138) lands they turn
into an unexpected pass, which fails the suite until the marker is removed. The unlocked paths are plain tests (they pass
today and must keep passing).

Why it is not a detail (counted on the frozen daily snapshot, 03.12.2026; aggregate counts only, no signal, no strategy,
no ticker or price copied here): a day locked at the lower limit is rare overall (0.21 % of stock-days) but 0.74 % in
2026, almost all of it in September-October 2026 (38 stocks, streaks up to 32 days, some still running on the last day of
the data; each locked day of a streak is exactly -10 %). A seller stuck on such a day leaves, on average, 27 % (median
19 %) below the locked close, in 90 % of the cases lower. The live scorer counts that stuck position as sold at the locked
close, and scores it as soon as the horizon day is locked, instead of waiting for the first unlocked open.

What a fix has to touch besides the three functions: `tests/test_forward.py::ForwardExcessTest::
test_enters_next_open_and_subtracts_market` builds flat candles (high = low = close) with a +20 % day; K-75 rightly reads
that as a buy locked at the upper limit, so its data has to become realistic candles in the same change.

Synthetic candles only; the benchmark is flat, so its leg is 0 whatever window a fix chooses for it.
"""

import pandas as pd
import pytest

from core.backtest.expectations import view_excess
from core.reports.forward import forward_excess
from core.screen import card
from core.screen.language import parse
from tests.helpers import make_ohlcv
from tests.test_screen_card import flat

DEFECT = pytest.mark.xfail(
    strict=True, raises=AssertionError,
    reason="B-031 / K-138 (K-T6): K-75 decision 2 is not applied here yet; remove the marker with the change")


def candles(rows, start="2026-03-02"):
    index = pd.bdate_range(start, periods=len(rows))
    return pd.DataFrame(rows, index=index, columns=["open", "high", "low", "close"]).assign(volume=1e6)


def normal(open_, close):
    return (open_, max(open_, close) * 1.01, min(open_, close) * 0.99, close)


def locked(price):
    return (price, price, price, price)  # one price all day


def flat_bench(n):
    return candles([normal(1000.0, 1000.0)] * n)


# ---- forward_excess: the live scorer ------------------------------------------------------------------------

def scored(rows, horizon=2):
    stock = candles(rows)
    return forward_excess(stock, flat_bench(len(rows)), stock.index[0].date(), horizon)


def test_without_a_lock_the_exit_is_the_close_after_the_horizon():
    """The path every fix has to leave alone: entry at the next open (100), exit at the close 2 sessions later (105)."""

    assert scored([normal(100, 100), normal(100, 100), normal(100, 105), normal(105, 105)]) == pytest.approx(0.05)


@DEFECT
def test_a_stuck_seller_exits_at_the_first_unlocked_open_not_at_the_locked_close():
    got = scored([normal(100, 100), normal(100, 100), locked(89.0), normal(85, 85), normal(85, 85)])

    assert got == pytest.approx(85 / 100 - 1)  # -15 %, not the locked close's -11 %


@DEFECT
def test_a_seller_still_stuck_at_the_end_of_the_data_has_no_result_yet():
    got = scored([normal(100, 100), normal(100, 100), locked(89.0), locked(80.1), locked(72.09)])

    assert got is None  # 'not matured': it cannot be sold yet, so it cannot be scored yet


@DEFECT
def test_a_buy_on_a_day_locked_at_the_upper_limit_does_not_fill():
    got = scored([normal(100, 100), locked(110.0), normal(112, 113), normal(113, 114)])

    assert got is None  # the event drops, as in the card, the engine, the book and the labels


def test_a_lock_on_the_horizon_day_in_the_other_direction_changes_nothing():
    """An UPPER lock on the exit day is no problem for a seller; a LOWER lock on the entry day none for a buyer."""

    assert scored([normal(100, 100), normal(100, 100), locked(110.0), normal(112, 112)]) == pytest.approx(0.10)
    assert scored([normal(100, 100), locked(90.0), normal(90, 99), normal(99, 99)]) == pytest.approx(99 / 90 - 1)


# ---- view_excess: the vectorized reference --------------------------------------------------------------------

P = 380  # the signal day inside a long random walk (the scores need history before it)


def vectorized(rows_after_signal, horizon=2):
    """`rows_after_signal` are the sessions P+1, P+2 ...: entry at P+1's open, exit planned at P+`horizon`'s close."""

    df = make_ohlcv(rows=400, seed=3)
    for k, row in enumerate(rows_after_signal, start=1):
        df.iloc[P + k, :4] = row
    bench = candles([normal(1000.0, 1000.0)] * 400)
    bench.index = df.index
    table = view_excess(df, bench, horizons=(horizon,))
    return table[table["day"] == df.index[P]]


def test_vectorized_without_a_lock_enters_next_open_and_exits_at_the_horizon_close():
    got = vectorized([normal(100, 100), normal(100, 105), normal(105, 105)])

    assert len(got) == 1 and got["excess"].iloc[0] == pytest.approx(0.05)


@DEFECT
def test_vectorized_a_stuck_seller_exits_at_the_first_unlocked_open():
    got = vectorized([normal(100, 100), locked(89.0), normal(85, 85), normal(85, 85)])

    assert len(got) == 1 and got["excess"].iloc[0] == pytest.approx(85 / 100 - 1)


@DEFECT
def test_vectorized_a_buy_on_an_upper_locked_day_has_no_row():
    df = make_ohlcv(rows=400, seed=3)
    up = float(df["close"].iloc[P]) * 1.10
    got = vectorized([locked(up), normal(up * 1.02, up * 1.03), normal(up * 1.03, up * 1.04)])

    assert got.empty


# ---- card.history: the /tara card's exit --------------------------------------------------------------------------

def card_mean(mutate, n=300):
    stock, bench = flat(n), flat(n)
    stock.loc[stock.index[100], "close"] = 101.0  # kapanis 100,5..105 holds on that day alone
    mutate(stock)
    return card.history(parse("kapanis 100,5..105"), {"A.IS": stock}, bench, horizons=(5,))[5]


def test_card_without_a_lock_exits_at_the_horizon_close():
    def calm(stock):
        stock.loc[stock.index[105], "close"] = 110.0

    stats = card_mean(calm)

    assert stats.n == 1 and stats.mean == pytest.approx(110 / 100 - 1 - card.ROUND_TRIP_COST)


@DEFECT
def test_card_a_stuck_seller_exits_at_the_first_unlocked_open():
    def stuck(stock):
        stock.iloc[105, :4] = 89.0  # locked at the lower limit (-11 %)
        stock.iloc[106:, :4] = 85.0  # the first unlocked day

    stats = card_mean(stuck)

    assert stats.n == 1 and stats.mean == pytest.approx(85 / 100 - 1 - card.ROUND_TRIP_COST)


@DEFECT
def test_card_a_seller_still_stuck_at_the_end_of_the_data_has_no_event():
    def stuck_to_the_end(stock):
        stock.iloc[105, :4] = 89.0
        stock.iloc[106, :4] = 80.1
        stock.iloc[107, :4] = 72.09

    stats = card_mean(stuck_to_the_end, n=108)

    assert stats.n == 0


def test_the_card_already_drops_a_buy_on_an_upper_locked_day():
    """Pinned here as well, next to its exit twin (it is also in tests/test_limits.py)."""

    def locked_entry(stock):
        stock.iloc[101, :4] = 111.1
        stock.iloc[102:, :4] = 111.1

    assert card_mean(locked_entry).n == 0
