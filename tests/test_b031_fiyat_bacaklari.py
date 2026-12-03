"""B-031 / K-138, THE THIRD LOOK (Merkez on 5b2774f, 03.12.2026): a result is printed only if every price it is made of is a price.

The second look closed five things in 0617711 and the switch `respect_limit_locks` passed it. The third look found, by running
the cases (synthetic candles only), that the rule checked the STOCK's prices and not the benchmark's, and that `lock_counts` did not
count what the scorers leave out for a price that is not there:

  1. the day the exit moved to (a stuck seller gets out at the open of the first free session): the benchmark's open there was not
     checked. A zero open gave a finite, wrong answer: the index "fell 100 %" and the excess return came out +85 % instead of -15 %.
     Now a session is a place to exit only if the stock AND the index have an open price there (6673b84, section 1 below).
  2. the buy and the sell: an entry open of zero or missing was dropped by the scorers, but `lock_counts` still called the day scored,
     and a NEGATIVE entry open was not dropped at all (-101.0 came out). Every price leg is checked now (the stock's and the index's
     open at the entry session, the stock's and the index's price at the exit), the days left out for it are counted in their own
     field, `LockCounts.unpriced`, and `scored` and `moved` are the numbers the three scorers give (section 2 and the oracle).
  3. the card's n for a stock that ended (M5-5) differs from `scored` by exactly `unresolved + (h - 1)`: written and tested in the
     next push (the card's tail tests below are about the prices the tail may carry, not about that count).

Merkez's condition for the push that closes point 1 (K-133 (4) and (6), S105/S106): the rule lives ONLY on the switched path. The
registered scoring, the switch OFF, prints what it printed at 80c26f8, bad prices included, and a bad price is stopped on the write
side; the section "the registered scoring is what it was at 80c26f8" pins it on every kind of bad price. Version and CHANGELOG are
the coordinator's.
"""

import math

import numpy as np
import pytest

from core.backtest.expectations import view_excess
from core.market.fills import LockCounts, entry_prices, lock_counts, sell_exit
from core.market.limits import locked_down, locked_up
from core.reports.forward import forward_excess
from core.screen import card
from core.screen.language import parse
from core.strategy.score import score_frame
from tests.test_b031_kilitli_gun import (
    P,
    candles,
    card_stats,
    flat_bench,
    locked,
    market_with_locks,
    normal,
    stuck,
    stuck_to_the_end,
    switch,
    vectorized,
)

VALUE_OPENS = [0.0, np.nan, -1.0, np.inf]  # an open that is there and is not a price
INDEX_OPENS = [*VALUE_OPENS, "no row"]  # or no session at all in the index
INDEX_IDS = ["zero", "nan", "negative", "inf", "no_row"]
FIRST_DAY = np.array([True, False, False, False, False, False])  # the signal day of the cases below, and no other


# ---- 1. the index has no open price on the day the exit moved to ---------------------------------------------------------

def exit_case(bad):
    """Signal day 0, horizon 2. The planned session (2) is locked at the lower limit for the stock; the first free session (3) is one
    the INDEX has no open price for (`bad`: a value, or the whole session missing); session 4 has an open price for both. The stock
    opens 85 on session 3 and 84 on session 4; the index is flat at 1000 but opens 1020 on session 4. Entry: session 1, stock 100,
    index 1000. The right exit is session 4: (84 / 100 - 1) - (1020 / 1000 - 1) = -0.18. The wrong one was session 3 with the index
    at `bad`: 0 gives -0.15 - (0 / 1000 - 1) = +0.85."""

    stock = candles([normal(100, 100), normal(100, 100), locked(89.0), normal(85, 85), normal(84, 84), normal(84, 84)])
    index = candles([normal(1000, 1000)] * 4 + [normal(1020, 1020), normal(1020, 1020)])
    if bad == "no row":
        index = index.drop(index.index[3])
    else:
        index.iloc[3, 0] = bad
    return stock, index


@pytest.mark.parametrize("bad", INDEX_OPENS, ids=INDEX_IDS)
def test_sell_exit_skips_a_session_where_the_index_has_no_open_price(bad):
    stock, index = exit_case(bad)
    got = sell_exit(stock, index, 2)

    assert got["stuck"].iloc[0]
    assert got["exit"].iloc[0] == pytest.approx(84.0) and got["bench_exit"].iloc[0] == pytest.approx(1020.0)  # session 4, both legs


@pytest.mark.parametrize("bad", INDEX_OPENS, ids=INDEX_IDS)
def test_forward_exits_where_the_stock_and_the_index_both_have_an_open_price(bad):
    stock, index = exit_case(bad)
    day = stock.index[0].date()

    assert forward_excess(stock, index, day, 2, respect_limit_locks=True) == pytest.approx(-0.18)  # not +0.85, not None
    assert forward_excess(stock, index, day, 2) == pytest.approx(-0.11)  # the registered scoring: the locked close, as always


@pytest.mark.parametrize("bad", INDEX_OPENS, ids=INDEX_IDS)
def test_vectorized_exits_where_the_stock_and_the_index_both_have_an_open_price(bad):
    def index_case(index):
        index.iloc[P + 4, :4] = normal(1020, 1020)
        if bad == "no row":
            return index.drop(index.index[P + 3])
        index.iloc[P + 3, 0] = bad
        return None

    rows = [normal(100, 100), locked(89.0), normal(85, 85), normal(84, 84), normal(84, 84)]
    got = vectorized(rows, mutate_bench=index_case)

    assert len(got) == 1 and got["excess"].iloc[0] == pytest.approx(-0.18)


@pytest.mark.parametrize("bad", INDEX_OPENS, ids=INDEX_IDS)
def test_card_exits_where_the_stock_and_the_index_both_have_an_open_price(bad):
    def stock_case(stock):
        stuck(stock)  # the planned session 105 is locked, 106 onwards is 85 ...
        stock.iloc[107:, :4] = 84.0  # ... and from 107 on the stock opens at 84

    def index_case(index):
        index.iloc[107, 0] = 102.0  # the index opens 102 on the session the exit should move to
        if bad == "no row":
            return index.drop(index.index[106])
        index.iloc[106, 0] = bad
        return None

    stats = card_stats(stock_case, mutate_bench=index_case)

    assert stats.n == 1 and stats.mean == pytest.approx((84 / 100 - 1) - (102 / 100 - 1) - card.ROUND_TRIP_COST)


@pytest.mark.parametrize("bad", VALUE_OPENS, ids=INDEX_IDS[:4])
def test_the_position_is_still_stuck_when_the_index_has_no_open_price_from_the_lock_on(bad):
    """A stuck seller with no session to exit on yet has no result. Here the stock could be sold (it opens at 85 on every session
    after the lock) but there is no index open price from the first free session on, so there is no result either: not a result with
    the index at zero."""

    stock, index = exit_case(bad)
    index.iloc[3:, 0] = bad  # sessions 3, 4 and 5: the index has no open price
    day = stock.index[0].date()

    assert sell_exit(stock, index, 2)["exit"].isna().iloc[0]
    assert forward_excess(stock, index, day, 2, respect_limit_locks=True) is None
    assert lock_counts(stock, index, 2, FIRST_DAY).unresolved == 1


def test_lock_counts_count_the_exit_that_moved_to_a_session_where_the_index_has_a_price():
    stock, index = exit_case(0.0)
    got = lock_counts(stock, index, 2, FIRST_DAY)

    assert (got.signals, got.stuck_exits, got.unresolved, got.scored, got.moved) == (1, 1, 0, 1, 1)


def test_view_excess_drops_the_stuck_day_when_the_index_has_no_open_price_from_the_lock_on():
    def index_case(index):
        index.iloc[P + 3 :, 0] = 0.0

    rows = [normal(100, 100), locked(89.0), normal(85, 85), normal(84, 84), normal(84, 84)]

    assert vectorized(rows, mutate_bench=index_case).empty


# ---- 2. a buy or a sell at a price that is not a price ----------------------------------------------------------------------
#
# One signal day, run through the four things that must agree on it: forward_excess, view_excess, the card and lock_counts. The
# stock after the signal day (session 0) is six sessions: the buy at session 1's open (100), three quiet sessions, the planned exit
# session 5 closing at 110 (+10 %, outside the card's query band, so that the card has this one event only), one more. Every price
# is there, or exactly one of them is not a price.

H = 5  # the card's horizon; the others are run at the same one so that one case reads the same in all three


def after_signal(entry=None, exit_=None):
    return [entry or normal(100, 100), normal(100, 100), normal(100, 100), normal(100, 100), exit_ or normal(100, 110), normal(110, 110)]


def index_cell(session, column, value):
    """An edit of the index, `session` sessions after the signal day: the open (column 0) or the close (column 3) is `value`, or,
    for "no row", the whole session is missing. `base` is the position of the signal day in the frame it is applied to."""

    def edit(index, base):
        if isinstance(value, str):
            return index.drop(index.index[base + session])
        index.iloc[base + session, column] = value
        return None

    return edit


def index_open(session, value):
    return index_cell(session, 0, value)


def index_close(session, value):
    return index_cell(session, 3, value)


class OneSignal:
    """What the three scorers say about the one signal day (None: left out), and what lock_counts counts for it."""

    def __init__(self, rows, edit=None, flag=True):  # flag: True, False, or "default" (the keyword left out)
        with np.errstate(all="ignore"):  # a price that is not a price makes numpy say so inside the indicators; the data is the point
            self._run(rows, edit, flag)

    def _run(self, rows, edit, flag):
        stock = candles([normal(100, 100)] + rows)
        index = candles([normal(1000, 1000)] * len(stock))
        replacement = edit(index, 0) if edit else None
        index = index if replacement is None else replacement
        self.forward = forward_excess(stock, index, stock.index[0].date(), H, **switch(flag))
        self.counts = lock_counts(stock, index, H, np.arange(len(stock)) == 0)

        table = vectorized(rows, horizon=H, locks=flag, mutate_bench=(lambda i: edit(i, P)) if edit else None)
        assert len(table) in (0, 1)
        self.view = float(table["excess"].iloc[0]) if len(table) else None

        def stock_rows(frame):
            for k, row in enumerate(rows, start=101):
                frame.iloc[k, :4] = row

        stats = card_stats(stock_rows, mutate_bench=(lambda i: edit(i, 100)) if edit else None, locks=flag)
        assert stats.n in (0, 1)
        self.card = stats.mean + card.ROUND_TRIP_COST if stats.n else None
        self.card_n, self.card_mean = stats.n, (stats.mean if stats.n else None)

    def all_are(self, value):
        got = [self.forward, self.view, self.card]
        if value is None:
            return all(g is None for g in got)
        return all(g is not None and g == pytest.approx(value) for g in got)


def test_with_every_price_there_the_day_is_scored_the_same_in_all_three_and_counted_as_scored():
    got = OneSignal(after_signal())

    assert got.all_are(0.10)
    assert (got.counts.signals, got.counts.scored, got.counts.moved) == (1, 1, 0)


@pytest.mark.parametrize("bad", VALUE_OPENS, ids=INDEX_IDS[:4])
def test_a_buy_at_a_stock_open_that_is_not_a_price_is_left_out_by_every_scorer(bad):
    got = OneSignal(after_signal(entry=(bad, 101.0, 99.0, 100.0)))

    assert got.all_are(None)  # a negative open used to come out as -101 (100 / -1 - 1), an infinite one as -1: finite and wrong
    assert got.counts.scored == 0 and got.counts.unpriced == 1


@pytest.mark.parametrize("bad", INDEX_OPENS, ids=INDEX_IDS)
def test_a_buy_at_an_index_open_that_is_not_a_price_is_left_out_by_every_scorer(bad):
    got = OneSignal(after_signal(), index_open(1, bad))

    # the index's open at the stock's entry session: a negative one used to come out as +1001, an infinite one as +1.05, and with the
    # session missing forward_excess read the open of the NEXT index session (a different moment) while the others dropped the day
    assert got.all_are(None)
    assert got.counts.scored == 0 and got.counts.unpriced == 1


@pytest.mark.parametrize("bad", VALUE_OPENS, ids=INDEX_IDS[:4])
def test_a_sell_at_a_stock_close_that_is_not_a_price_is_left_out_by_every_scorer(bad):
    got = OneSignal(after_signal(exit_=(100.0, 101.0, 99.0, bad)))

    assert got.all_are(None)  # a zero close used to come out as -100 %, a negative one as a gain of more than 100 %
    assert got.counts.scored == 0 and got.counts.unpriced == 1


@pytest.mark.parametrize("bad", INDEX_OPENS, ids=INDEX_IDS)
def test_a_sell_at_an_index_close_that_is_not_a_price_is_left_out_by_every_scorer(bad):
    got = OneSignal(after_signal(), index_close(5, bad))

    assert got.all_are(None)  # a zero index close used to come out as +105 % (the index "fell 100 %")
    assert got.counts.scored == 0 and got.counts.unpriced == 1


# ---- the registered scoring (the switch OFF) is what it was at 80c26f8, on every kind of bad price -------------------------------
#
# Merkez, second push of this look (K-133 (4) and (6), S105/S106): the "every price is a price" rule lives ONLY on the switched path.
# Off, which is how every report and the S4 decision call the scorers, they print what they printed before the switch existed, bad
# prices included, and a bad price is stopped on the write side, not by changing a registered figure. Below, for one signal day with
# exactly one price that is not a price, what the three scorers printed at 80c26f8 (the commit before the switch). The figures were
# taken by RUNNING 80c26f8 on these frames, not worked out from a formula; as a check, the whole registered scoring was run on the
# 80c26f8 tree and on this one over 28 random markets with every kind of bad price (23 616 forward_excess values, 12 634
# view_excess rows, 24 451 card events, stocks that end early included) and the outputs were identical bit for bit.
# They are NOT endorsed: -111.0 and +1001.1 are what the registered scoring says on such data, and it stays that way.

INF, NAN = math.inf, math.nan


def bad_card_stats(*args, **kwargs):
    """card_stats on data with a price that is not a price: numpy inside the card says so (an invalid value) for a zero or an
    infinity; the data is the point here, not the warning."""

    with np.errstate(all="ignore"):
        return card_stats(*args, **kwargs)

BAD = dict(zip(INDEX_IDS, INDEX_OPENS))  # "zero" -> 0.0, ... "no_row" -> "no row"

ONE_BAD_PRICE = {  # leg -> (the bad price) -> the six sessions after the signal day, and the edit of the index
    "control": lambda bad: (after_signal(), None),
    "stock entry open": lambda bad: (after_signal(entry=(bad, 101.0, 99.0, 100.0)), None),
    "stock exit close": lambda bad: (after_signal(exit_=(100.0, 101.0, 99.0, bad)), None),
    "index entry open": lambda bad: (after_signal(), index_open(1, bad)),
    "index exit close": lambda bad: (after_signal(), index_close(5, bad)),
}

REGISTERED_AT_80C26F8 = {  # (leg, bad price): (forward_excess, view_excess row, card n, card mean); None: no figure
    ("control", "-"): (0.10000000000000009, 0.10000000000000009, 1, 0.09700000000000009),
    ("stock entry open", "zero"): (INF, None, 0, None),
    ("stock entry open", "nan"): (NAN, None, 0, None),
    ("stock entry open", "negative"): (-111.0, -111.0, 1, -111.003),
    ("stock entry open", "inf"): (-1.0, -1.0, 1, -1.003),
    ("stock exit close", "zero"): (-1.0, -1.0, 1, -1.003),
    ("stock exit close", "nan"): (NAN, None, 0, None),
    ("stock exit close", "negative"): (-1.01, -1.01, 1, -1.013),
    ("stock exit close", "inf"): (INF, None, 0, None),
    ("index entry open", "zero"): (-INF, None, 0, None),
    ("index entry open", "nan"): (NAN, None, 0, None),
    ("index entry open", "negative"): (1001.1, 1001.1, 1, 101.097),
    ("index entry open", "inf"): (1.1, 1.1, 1, 1.0970000000000002),
    ("index entry open", "no_row"): (0.10000000000000009, None, 0, None),  # forward reads the NEXT index session's open: finite, wrong
    ("index exit close", "zero"): (1.1, 1.1, 1, 1.0970000000000002),
    ("index exit close", "nan"): (NAN, None, 0, None),
    ("index exit close", "negative"): (1.101, 1.101, 1, 1.1070000000000002),
    ("index exit close", "inf"): (-INF, None, 0, None),
    ("index exit close", "no_row"): (None, None, 0, None),
}


def bit_for_bit(got, want):
    """No tolerance: None is None, NaN is NaN, a number is exactly the number."""

    if got is None or want is None:
        return got is want
    if isinstance(want, float) and math.isnan(want):
        return isinstance(got, float) and math.isnan(got)
    return got == want


@pytest.mark.parametrize("flag", [False, "default"], ids=["passed as False", "left out"])
@pytest.mark.parametrize("case", list(REGISTERED_AT_80C26F8), ids=lambda case: f"{case[0]}-{case[1]}")
def test_the_registered_scoring_prints_what_80c26f8_printed_on_every_kind_of_bad_price(case, flag):
    leg, bad = case
    rows, edit = ONE_BAD_PRICE[leg](BAD.get(bad))
    got = OneSignal(rows, edit, flag=flag)
    forward, view, n, mean = REGISTERED_AT_80C26F8[case]

    assert bit_for_bit(got.forward, forward), (got.forward, forward)
    assert bit_for_bit(got.view, view), (got.view, view)
    assert got.card_n == n and bit_for_bit(got.card_mean, mean), (got.card_n, got.card_mean, n, mean)


ENDED_AT_80C26F8 = {  # a stock whose data ends before the index's (the card's M5-5 tail): (kind, bad price): (card n, card mean)
    ("control", "-"): (1, -0.003),
    ("control, event in the tail", "-"): (1, -0.003),
    ("planned exit close", "zero"): (1, -1.003),
    ("planned exit close", "nan"): (1, -0.003),  # a missing close is filled with the last close, as registered
    ("planned exit close", "negative"): (1, -1.013),
    ("planned exit close", "inf"): (0, None),
    ("last close, event in the tail", "zero"): (1, -1.003),
    ("last close, event in the tail", "nan"): (0, None),
    ("last close, event in the tail", "negative"): (1, -1.013),
    ("last close, event in the tail", "inf"): (0, None),
    ("ends locked, last close", "zero"): (1, -0.11299999999999999),
    ("ends locked, last close", "nan"): (1, -0.11299999999999999),
    ("ends locked, last close", "negative"): (1, -0.11299999999999999),
    ("ends locked, last close", "inf"): (1, -0.11299999999999999),
}


def ended_stock(kind, bad):
    """The card's one event (session 100, close 101, exit planned 5 sessions later) on a stock of 108 sessions, the index has 130."""

    def edit(stock):
        if kind.endswith("event in the tail"):
            stock.loc[stock.index[100], "close"] = 100.0  # the event is on session 104: its planned exit (109) is after the data
            stock.loc[stock.index[104], "close"] = 101.0
        if kind == "planned exit close":
            with_a_range(stock, 105)
            stock.iloc[105, 3] = bad
        elif kind.startswith("last close"):
            stock.iloc[107, 3] = bad
        elif kind == "ends locked, last close":
            stuck_to_the_end(stock)
            stock.iloc[107, 3] = bad

    return edit


@pytest.mark.parametrize("flag", [False, "default"], ids=["passed as False", "left out"])
@pytest.mark.parametrize("case", list(ENDED_AT_80C26F8), ids=lambda case: f"{case[0]}-{case[1]}")
def test_the_registered_card_prints_what_80c26f8_printed_for_a_stock_that_ends_early_with_bad_prices(case, flag):
    kind, bad = case
    stats = bad_card_stats(ended_stock(kind, BAD.get(bad)), n=108, bench_n=130, locks=flag)
    n, mean = ENDED_AT_80C26F8[case]

    assert stats.n == n and bit_for_bit(stats.mean if stats.n else None, mean), (stats.n, stats.mean, n, mean)


# ---- what lock_counts says about a day left out for a price ---------------------------------------------------------------

def test_lock_counts_say_what_is_left_out_for_a_price_in_its_own_field():
    stock = candles([
        normal(100, 100), normal(100, 100), locked(89.0), normal(85, 85), normal(85, 85),  # 0..4: a lower lock at 2, exit moves to 3
        locked(93.5), normal(95, 95), (0.0, 96.0, 94.0, 95.0), normal(95, 95), normal(95, 95),  # 5..9: an upper lock; session 7 has no open
        normal(95, 95), locked(84.0),  # 10, 11: the data ends locked
    ])
    index = flat_bench(len(stock))
    index.iloc[10, 3] = 0.0  # the index's close on session 10, the planned exit of signal day 8
    got = lock_counts(stock, index, 2)

    # signal days 0..9. 0: stuck, exits at session 3's open. 4: the buy at session 5 is locked at the upper limit. 6: the buy at session 7,
    # whose open is zero. 8: the index close on the planned session. 9: stuck, nothing follows session 11. 1, 2, 3, 5, 7: plain.
    assert got == LockCounts(signals=10, blocked_buys=1, unpriced=2, stuck_exits=2, unresolved=1)
    assert got.scored == 6 and got.moved == 1


def test_a_day_with_two_reasons_is_counted_once_in_the_first_that_applies():
    unpriced_first = candles([normal(100, 100), (0.0, 101.0, 99.0, 100.0), locked(89.0), normal(85, 85), normal(85, 85)])
    # day 0: the buy has no open price AND the planned exit session 2 is locked at the lower limit: unpriced, not also stuck
    assert lock_counts(unpriced_first, flat_bench(5), 2) == LockCounts(signals=3, blocked_buys=0, unpriced=1, stuck_exits=0, unresolved=0)

    blocked_first = candles([normal(100, 100), (0.0, 110.0, 110.0, 110.0), normal(112, 113), normal(113, 114)])
    # day 0: session 1 is locked at the upper limit and has no open price either: blocked, not also unpriced
    assert lock_counts(blocked_first, flat_bench(4), 2) == LockCounts(signals=2, blocked_buys=1, unpriced=0, stuck_exits=0, unresolved=0)


def test_sell_exit_says_when_the_exit_cannot_be_told_yet_and_when_it_is_a_price_defect():
    stock = candles([normal(100, 100), normal(100, 100), (100.0, 101.0, 99.0, 0.0), normal(100, 100),
                     locked(89.0), locked(80.1), locked(72.09)])
    got = sell_exit(stock, flat_bench(len(stock)), 2)

    assert got["pending"].tolist() == [False, False, True, True, True, True, True]
    assert got["stuck"].tolist() == [False, False, True, True, True, False, False]
    # signal day 0: the planned close is zero, a defect: no exit, and not "pending" (no later data would settle it)
    assert got["exit"].isna().tolist() == [True, False, True, True, True, True, True]


def test_entry_prices_are_the_next_open_of_both_and_nan_where_the_buy_cannot_be_priced():
    stock = candles([normal(100, 100), normal(101, 101), locked(111.1), normal(112, 113), (0.0, 113.0, 111.0, 112.0), normal(112, 112)])
    index = flat_bench(6)
    index.iloc[5, 0] = np.nan  # the index has no open price on the last session
    got = entry_prices(stock, index)

    # signal days: 0 buys at session 1 (101); 1 at session 2, locked at the upper limit; 2 at session 3 (112); 3 at session 4, no stock open;
    # 4 at session 5, no index open; 5 has no next session
    assert np.array_equal(got["entry"].to_numpy(), [101, np.nan, 112, np.nan, np.nan, np.nan], equal_nan=True)
    assert np.array_equal(got["bench_entry"].to_numpy(), [1000, np.nan, 1000, np.nan, np.nan, np.nan], equal_nan=True)


# ---- the card's delisted-stock tail never carries a price that is not a price -----------------------------------------------
#
# The card's stock frame is `flat`: every candle is ONE price, so a close that changes alone makes the day look LOCKED (one price all
# day, a fall of 100 % for a zero), and the rule then moves the exit to the next free open, which is what it should do for a locked
# day; these cases give the day a range first (`with_a_range`) so that they are about a close that is not a price, not about a lock.

def with_a_range(stock, session):
    stock.iloc[session, 1] = 101.0  # high
    stock.iloc[session, 2] = 99.0  # low


@pytest.mark.parametrize("bad", [0.0, -1.0, np.nan], ids=["zero", "negative", "nan"])
def test_card_an_exit_close_that_is_not_a_price_is_left_out_not_filled_with_the_last_close(bad):
    """A stock whose data ends before the index's (M5-5) is filled at its last close where the exit cannot be told yet. A close that
    is THERE and is not a price is no such case: filling it with the last close would print a result the data does not say."""

    stats = bad_card_stats(ended_stock("planned exit close", bad), n=108, bench_n=130)

    assert stats.n == 0
    # as registered (the switch off): a missing close is filled with the last close, a zero or negative one is read as it is
    assert bad_card_stats(ended_stock("planned exit close", bad), n=108, bench_n=130, locks=False).n == 1


@pytest.mark.parametrize("bad", [0.0, -1.0, np.nan, np.inf], ids=["zero", "negative", "nan", "inf"])
def test_card_a_delisted_stock_whose_last_close_is_not_a_price_has_no_tail_row(bad):
    """The event is on session 104, its planned exit (109) is after the data (107): the registered tail fills it with the last close.
    Under the switch a last close that is not a price fills nothing: the day is left out."""

    assert bad_card_stats(ended_stock("last close, event in the tail", bad), n=108, bench_n=130).n == 0
    # as registered: a zero or negative last close is the exit as it stands, a missing or infinite one gives no finite result
    assert bad_card_stats(ended_stock("last close, event in the tail", bad), n=108, bench_n=130, locks=False).n == int(math.isfinite(bad))


@pytest.mark.parametrize("bad", [0.0, -1.0], ids=["zero", "negative"])
def test_card_a_stock_that_ends_locked_with_a_last_close_that_is_not_a_price_has_no_tail_row(bad):
    """Locked at the lower limit to the end of its data (nothing to exit on), and the last close is the tail's only price."""

    assert bad_card_stats(ended_stock("ends locked, last close", bad), n=108, bench_n=130).n == 0
    assert bad_card_stats(ended_stock("ends locked, last close", bad), n=108, bench_n=130, locks=False).n == 1  # exit at 105's close, as registered


@pytest.mark.parametrize("bad", [np.nan, np.inf], ids=["nan", "inf"])
def test_card_a_last_close_that_is_not_a_price_does_not_look_locked_and_the_open_is_a_free_exit(bad):
    """A missing or infinite close is not a fall to the lower limit, so the last session is a free one with an open price (72.09):
    the exit moves there, and the result is made of prices. Not a tail row: nothing is filled with the bad close."""

    stats = bad_card_stats(ended_stock("ends locked, last close", bad), n=108, bench_n=130)

    assert stats.n == 1 and stats.mean == pytest.approx(72.09 / 100 - 1 - card.ROUND_TRIP_COST)


@pytest.mark.parametrize("bad", [0.0, -1.0, np.nan, np.inf], ids=["zero", "negative", "nan", "inf"])
def test_card_a_delisted_stock_whose_index_close_on_its_last_day_is_not_a_price_has_no_tail_row(bad):
    def last_index_close(index):
        index.iloc[107, 3] = bad  # the index's close on the stock's last session, where the tail is read

    assert bad_card_stats(stuck_to_the_end, n=108, bench_n=130, mutate_bench=last_index_close).n == 0
    assert bad_card_stats(stuck_to_the_end, n=108, bench_n=130).n == 1  # a good one: the tail is scored, as before


# ---- an oracle that shares no code with core.market.fills, on data with every kind of bad price ---------------------------------

def oracle(df, index, horizon):
    """K-75 decision 2 by the book, one signal day at a time, with loops and dates and every price checked. Written differently
    from core.market.fills on purpose (no vectors, no shifts). Per signal day: (kind, value), kind in blocked / unpriced /
    unresolved / moved / plain; the value only for moved and plain. The limits themselves are core.market.limits (tested apart)."""

    up, down = np.asarray(locked_up(df), dtype=bool), np.asarray(locked_down(df), dtype=bool)
    n = len(df)
    s_open, s_close = df["open"].to_numpy(float), df["close"].to_numpy(float)
    i_open, i_close = index["open"].to_dict(), index["close"].to_dict()  # by date: a session the index does not have is a miss
    dates = list(df.index)

    def price(x):
        return math.isfinite(x) and x > 0

    out = {}
    for t in range(n - horizon):  # the signal days whose planned session is inside the data
        entry, planned = t + 1, t + horizon
        if up[entry]:
            out[t] = ("blocked", None)
            continue
        buy, index_buy = s_open[entry], i_open.get(dates[entry], math.nan)
        if not (price(buy) and price(index_buy)):
            out[t] = ("unpriced", None)
            continue
        kind = "plain"
        if down[planned]:
            day = planned + 1  # the first session after it that can be sold into, for the stock and for the index
            while day < n and (down[day] or not price(s_open[day]) or not price(i_open.get(dates[day], math.nan))):
                day += 1
            if day == n:
                out[t] = ("unresolved", None)
                continue
            sell, index_sell, kind = s_open[day], i_open[dates[day]], "moved"
        else:
            sell, index_sell = s_close[planned], i_close.get(dates[planned], math.nan)
            if not (price(sell) and price(index_sell)):
                out[t] = ("unpriced", None)
                continue
        out[t] = (kind, (sell / buy - 1) - (index_sell / index_buy - 1))
    return out


def market_with_bad_prices(seed, closes=True):
    """`market_with_locks` plus a price that is not a price at four places of each kind (zero, missing, negative, infinite)."""

    df, index = market_with_locks(seed)
    for position, value in ((100, 0.0), (101, np.nan), (102, -1.0), (103, np.inf)):
        df.iloc[position, 0] = value  # the stock's open: the buy of signal days 99..102
    if closes:
        for position, value in ((120, 0.0), (121, np.nan), (122, -1.0), (123, np.inf)):
            df.iloc[position, 3] = value  # the stock's close: the sell of the signal days that plan to exit there
    for position, value in ((140, 0.0), (141, np.nan), (142, -1.0), (143, np.inf)):
        index.iloc[position, 0] = value  # the index's open at the stock's entry session
    for position, value in ((160, 0.0), (161, np.nan), (162, -1.0), (163, np.inf)):
        index.iloc[position, 3] = value  # the index's close at the planned exit session
    for position, value in ((211, 0.0), (233, np.nan), (252, -1.0), (273, np.inf)):
        index.iloc[position, 0] = value  # the index's open on the first free session after each of the four lower-lock runs
    return df, index.drop(index.index[[180, 181]])  # and two sessions the index does not have at all


@pytest.mark.parametrize("seed", [1, 2, 3])
@pytest.mark.parametrize("horizon", [1, 5, 20])
def test_forward_view_and_lock_counts_equal_the_oracle_on_data_with_every_kind_of_bad_price(seed, horizon):
    with np.errstate(all="ignore"):
        df, index = market_with_bad_prices(seed)
        scored_days = score_frame(df)["score"].notna().to_numpy()
        truth = {t: got for t, got in oracle(df, index, horizon).items() if scored_days[t]}
        counts = lock_counts(df, index, horizon, mask=scored_days)
        table = view_excess(df, index, horizons=(horizon,), respect_limit_locks=True).set_index("day")["excess"]

        kinds = [kind for kind, _ in truth.values()]
        assert counts == LockCounts(
            signals=len(kinds), blocked_buys=kinds.count("blocked"), unpriced=kinds.count("unpriced"),
            stuck_exits=kinds.count("moved") + kinds.count("unresolved"), unresolved=kinds.count("unresolved"))
        assert counts.scored == kinds.count("plain") + kinds.count("moved") and counts.moved == kinds.count("moved")

        expected = {df.index[t]: value for t, (kind, value) in truth.items() if kind in ("plain", "moved")}
        assert set(table.index) == set(expected)
        for t, (kind, value) in truth.items():
            one = forward_excess(df, index, df.index[t].date(), horizon, respect_limit_locks=True)
            if value is None:
                assert one is None, (t, kind)
            else:
                assert one == pytest.approx(value), (t, kind)
                assert table.loc[df.index[t]] == pytest.approx(value), (t, kind)

        # the bad prices are in play, not a vacuous pass (the numbers depend on the horizon and on how many days the scores cover)
        assert counts.signals > 60 and counts.unpriced >= 3 and counts.moved >= 1 and counts.blocked_buys >= 0
        assert np.isfinite(table).all() and table.abs().max() < 2.0  # no finite-but-wrong -100 %, +1000 %


@pytest.mark.parametrize("seed", [1, 2, 3])
@pytest.mark.parametrize("horizon", [5, 20])
def test_the_card_scores_what_lock_counts_says_on_data_with_bad_prices(seed, horizon):
    with np.errstate(all="ignore"):
        df, index = market_with_bad_prices(seed, closes=False)  # the card's query reads the close: keep the day set the same
        counts = lock_counts(df, index, horizon)
        new = card.history(parse("kapanis>0 ele=hayir"), {"A.IS": df}, index, horizons=(horizon,), respect_limit_locks=True)[horizon]

        assert new.n == counts.scored
        assert counts.unpriced >= 3 and counts.moved >= 1


# ---- 3. the card's n for a stock that ended: scored + unresolved + (h - 1) -------------------------------------------------------
#
# The card keeps its M5-5 tail under the switch ON PURPOSE (5b2774f): a stock whose data ends before the index's (a delisted one) is
# scored at its last close where the exit cannot be told yet, so that the worst outcomes are not hidden. forward_excess and
# view_excess leave those positions out (the data may go on) and lock_counts counts what THEY give, so for such a stock the card's n
# is not `scored` but
#
#     card n  =  scored  +  unresolved  +  the tail,      the tail being h - 1 signal days (fewer where a buy is blocked or unpriced)
#
# unresolved: stuck at the lower limit with no session to exit on, scored by the card at the last close. The tail: the signal days
# whose planned exit is after the data (t + h > n - 1) and which still have a next session to buy at (t <= n - 2), also scored at
# the last close. For a stock that did NOT end the card drops them like the others, so its n is `scored`; and when the last close of
# the stock or of the index is not a price the tail is empty and the n is `scored` too.

ENDED = {262: 0, 252: 2, 273: 3, 300: None}  # where the stock's data ends -> its unresolved exits (300: the index ends there too)


def stock_that_ended(seed, cut):
    """`market_with_locks`'s stock cut after `cut` sessions against the index of all its 300: 262 ends on free sessions, 252 inside its
    two-day lower-limit run, 273 inside its three-day one (nothing to sell into after either), 300 is the whole stock: it did not end."""

    df, index = market_with_locks(seed)
    return df.iloc[:cut], index


def the_tail(df, index, horizon):
    """The signal days of the tail whose buy fills and is priced, worked out day by day: the next session is not locked at the upper
    limit and both opens there are prices. Not from core.market.fills."""

    up = locked_up(df)
    out = []
    for t in range(len(df) - horizon, len(df) - 1):
        entry = t + 1
        stock_open = float(df["open"].iloc[entry])
        index_open = float(index["open"].get(df.index[entry], math.nan))
        if not up[entry] and math.isfinite(stock_open) and stock_open > 0 and math.isfinite(index_open) and index_open > 0:
            out.append(t)
    return out


def card_n(df, index, horizon, **switch_):
    with np.errstate(all="ignore"):
        return card.history(parse("kapanis>0 ele=hayir"), {"A.IS": df}, index, horizons=(horizon,), **switch_)[horizon].n


@pytest.mark.parametrize("horizon", [1, 5, 20])
@pytest.mark.parametrize("seed", [1, 2])
@pytest.mark.parametrize("cut", list(ENDED))
def test_the_card_n_of_a_stock_that_ended_is_scored_plus_unresolved_plus_the_tail(cut, seed, horizon):
    df, index = stock_that_ended(seed, cut)
    with np.errstate(all="ignore"):
        counts = lock_counts(df, index, horizon)
    ended = cut < 300
    tail = the_tail(df, index, horizon) if ended else []
    n = card_n(df, index, horizon, respect_limit_locks=True)

    if ended:
        assert counts.unresolved == ENDED[cut]  # worked out from the locks of market_with_locks: the stock ends inside a run, or not
        assert horizon == 1 or tail  # the tail is there (a blocked buy takes one off), not a vacuous pass
        assert n == counts.scored + counts.unresolved + len(tail)
        # the switch moves exits, it does not change the card's count of a stock that ended (clean data): the registered n is the same
        assert card_n(df, index, horizon) == n
    else:
        assert counts.unresolved == 3  # the stock's own locked end ...
        assert n == counts.scored  # ... is not scored, and there is no tail: it did not end, the index ends where it does


def test_the_tail_has_a_blocked_buy_in_it_and_the_relation_still_holds():
    """Stock 1 cut after 262 sessions: session 260 is locked at the upper limit, so at horizon 5 the tail days are 257..260 and the
    one that buys at session 260 (day 259) is blocked: the tail is 3 days, not h - 1 = 4."""

    df, index = stock_that_ended(1, 262)
    with np.errstate(all="ignore"):
        counts = lock_counts(df, index, 5)

    assert the_tail(df, index, 5) == [257, 258, 260]  # day 259 buys at 260, locked at the upper limit; day 261 has no next session
    assert card_n(df, index, 5, respect_limit_locks=True) == counts.scored + counts.unresolved + 3


@pytest.mark.parametrize("which", ["stock", "index"])
@pytest.mark.parametrize("bad", [0.0, -1.0, np.nan, np.inf], ids=["zero", "negative", "nan", "inf"])
def test_when_the_last_close_is_not_a_price_the_tail_is_empty_and_the_card_n_is_scored(which, bad):
    df, index = stock_that_ended(1, 262)
    if which == "stock":
        df.iloc[-1, 3] = bad
    else:
        index.loc[df.index[-1], "close"] = bad
    with np.errstate(all="ignore"):
        counts = lock_counts(df, index, 5)

    assert counts.unresolved == 0  # a last close that is not a price does not make a locked end here
    assert card_n(df, index, 5, respect_limit_locks=True) == counts.scored
