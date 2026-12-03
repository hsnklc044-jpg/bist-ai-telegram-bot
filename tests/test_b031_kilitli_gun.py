"""B-031 (denetim 28.11.2026) / K-138 (K-T6): K-75 decision 2 where a fixed holding period is scored.

K-75 decision 2: a buy does not fill on a day locked at the UPPER limit (the event drops); a sell does not fill on a day locked
at the LOWER limit (the exit is the open of the first unlocked session after it, and while there is none the position is still
stuck). The book (`store._follow`), the ML labels, the scenarios and the card's ENTRY follow it (tests/test_limits.py). Three
places scored a fixed horizon without it:

  * `core.reports.forward.forward_excess`     the live S4 scorer (entry and exit);
  * `core.backtest.expectations.view_excess`  its vectorized twin, the backtest reference (their parity is tested below);
  * `core.screen.card.history`                the /tara card's EXIT (its entry rule, M5-3, is always on).

The audit named them from the code; the first version of this file ran each one and showed the defect (a buy at a locked upper
limit counted, a sell at a locked lower limit counted at the locked close, a position still stuck at the end of the data scored
at once). They now have `respect_limit_locks` (the rule is `core.market.fills`).

WHY A SWITCH, OFF BY DEFAULT, AND NOT A FIX IN PLACE (a decision, written here so that it can be reversed on purpose): the S4
verdict is pre-registered on `forward._verdict` (K-93 (1)) and K-133 (4) says an existing pre-registration keeps its own scoring,
the corrected figure is an additional line; K-133 (3) wants the old and the corrected result side by side, which an in-place fix
cannot give. So the default is the registered scoring and the corrected scoring is asked for. Making it the default is a
one-line change per function plus two things these tests mark: the default-pinning tests, and
`tests/test_forward.py::ForwardExcessTest::test_enters_next_open_and_subtracts_market`, whose flat candles (high = low = close)
with a +20 % day are, rightly, a buy locked at the upper limit once the rule is on (shown in
`test_flat_candles_with_a_twenty_percent_day_read_as_a_locked_buy`).

THE SECOND LOOK (03.12.2026, on 0617711) found five things, each closed by its own commit and tested below: the rule has ONE copy,
which every scorer asks ("one rule: the three scorers take it from core.market.fills"); a first free session without an open price is no
place to sell into ("a session without an open price is no place to sell into"); what the rule touches is counted by one definition,
`fills.lock_counts`, and the scorers agree with it ("what the rule touches is counted the same in the three places"); the card keeps its
delisted-stock tail (M5-5) under the switch and reads the index at the moment the exit moved to (`test_card_a_delisted_stock_...`,
`test_card_the_benchmark_leg_...`). The version and the CHANGELOG are not touched here: the chain installs a higher version only.

Synthetic candles only; the benchmark is flat in most cases, so its leg is 0 whatever window a fix chooses for it (the
benchmark's own moment is tested in `test_the_benchmark_leg_moves_with_the_exit` and, for the card,
`test_card_the_benchmark_leg_is_read_at_the_moment_the_exit_moved_to`).
"""

import inspect
import math

import numpy as np
import pandas as pd
import pytest

from core.backtest import expectations
from core.backtest.expectations import view_excess
from core.market import fills
from core.market.fills import LockCounts, buy_blocked, lock_counts, next_unlocked, sell_exit
from core.market.limits import locked_down
from core.market.universe import BENCHMARK
from core.reports.forward import forward_excess, score_log
from core.screen import card
from core.screen.language import parse
from core.signals_log import log_signal
from core.strategy.score import score_frame
from tests.helpers import make_ohlcv
from tests.test_screen_card import flat


def candles(rows, start="2026-03-02"):
    index = pd.bdate_range(start, periods=len(rows))
    return pd.DataFrame(rows, index=index, columns=["open", "high", "low", "close"], dtype=float).assign(volume=1e6)  # float: any defect fits


def normal(open_, close):
    return (open_, max(open_, close) * 1.01, min(open_, close) * 0.99, close)


def locked(price):
    return (price, price, price, price)  # one price all day


def flat_bench(n):
    return candles([normal(1000.0, 1000.0)] * n)


# ---- the rule's pieces ------------------------------------------------------------------------------------------

def test_next_unlocked_finds_the_first_free_session_at_or_after_each_position():
    assert next_unlocked([False, True, True, False, True]).tolist() == [0, 3, 3, 3, 5, 5]
    assert next_unlocked([True, True]).tolist() == [2, 2, 2]  # nothing is free: len(locked)
    assert next_unlocked([False, False]).tolist() == [0, 1, 2]
    assert next_unlocked([]).tolist() == [0]


def test_buy_blocked_looks_at_the_next_session_only():
    df = candles([normal(100, 100), normal(100, 100), locked(110.0), normal(111, 112)])

    assert buy_blocked(df).tolist() == [False, True, False, False]  # the signal day BEFORE the locked session


def test_sell_exit_says_where_a_holder_gets_out_and_when_he_is_stuck():
    df = candles([normal(100, 100), normal(100, 100), locked(89.0), locked(80.1), normal(78, 79), normal(79, 80)])
    got = sell_exit(df, flat_bench(len(df)), horizon=2)

    # signal days 0 and 1: the planned session (2, 3) is locked, and so is the next one; the first free one is 4 (open 78)
    assert got["stuck"].tolist() == [True, True, False, False, False, False]
    assert got["exit"].iloc[0] == pytest.approx(78.0) and got["exit"].iloc[1] == pytest.approx(78.0)
    assert got["exit"].iloc[2] == pytest.approx(79.0)  # session 4 is free: its close
    assert np.isnan(got["exit"].iloc[4:]).all()  # the data ends before the planned session


def test_sell_exit_leaves_the_exit_open_while_the_position_is_stuck_at_the_end_of_the_data():
    df = candles([normal(100, 100), normal(100, 100), locked(89.0), locked(80.1)])
    got = sell_exit(df, flat_bench(len(df)), horizon=2)

    assert got["stuck"].iloc[0] and np.isnan(got["exit"].iloc[0])  # stuck, and no free session yet: not scoreable


# ---- forward_excess: the live scorer -------------------------------------------------------------------------------

def scored(rows, horizon=2, locks=True):
    stock = candles(rows)
    return forward_excess(stock, flat_bench(len(rows)), stock.index[0].date(), horizon, respect_limit_locks=locks)


EXIT_LOCK = [normal(100, 100), normal(100, 100), locked(89.0), normal(85, 85), normal(85, 85)]
STUCK_TO_THE_END = [normal(100, 100), normal(100, 100), locked(89.0), locked(80.1), locked(72.09)]
ENTRY_LOCK = [normal(100, 100), locked(110.0), normal(112, 113), normal(113, 114)]


def test_without_a_lock_both_scorings_are_the_close_after_the_horizon():
    rows = [normal(100, 100), normal(100, 100), normal(100, 105), normal(105, 105)]

    assert scored(rows, locks=False) == pytest.approx(0.05)
    assert scored(rows, locks=True) == pytest.approx(0.05)


def test_the_registered_scoring_is_what_it_was_the_default_is_off():
    """Pins K-133 (4): the registered S4 measure keeps its scoring. Turning the default on is a decision, not a side effect."""

    assert scored(EXIT_LOCK, locks=False) == pytest.approx(-0.11)  # the locked close, as always
    assert scored(STUCK_TO_THE_END, locks=False) == pytest.approx(-0.11)  # scored at once
    assert scored(ENTRY_LOCK, locks=False) == pytest.approx(113 / 110 - 1)  # a buy at the locked open counted
    stock = candles(EXIT_LOCK)
    assert forward_excess(stock, flat_bench(5), stock.index[0].date(), 2) == pytest.approx(-0.11)  # no argument at all


def test_a_stuck_seller_exits_at_the_first_unlocked_open_not_at_the_locked_close():
    assert scored(EXIT_LOCK) == pytest.approx(85 / 100 - 1)  # -15 %, not the locked close's -11 %


def test_a_seller_still_stuck_at_the_end_of_the_data_has_no_result_yet():
    assert scored(STUCK_TO_THE_END) is None  # 'not matured': it cannot be sold yet, so it cannot be scored yet


def test_a_buy_on_a_day_locked_at_the_upper_limit_does_not_fill():
    assert scored(ENTRY_LOCK) is None  # the event drops, as in the card, the engine, the book and the labels


def test_the_old_and_the_corrected_figure_side_by_side():
    """K-133 (3): both are available from the same code, which is why the corrected one is a switch."""

    old, new = scored(EXIT_LOCK, locks=False), scored(EXIT_LOCK, locks=True)

    assert (old, new) == (pytest.approx(-0.11), pytest.approx(-0.15)) and new < old


def test_a_lock_in_the_harmless_direction_changes_nothing():
    """An UPPER lock on the exit day is no problem for a seller; a LOWER lock on the entry day none for a buyer."""

    upper_exit = [normal(100, 100), normal(100, 100), locked(110.0), normal(112, 112)]
    lower_entry = [normal(100, 100), locked(90.0), normal(90, 99), normal(99, 99)]

    for locks in (False, True):
        assert scored(upper_exit, locks=locks) == pytest.approx(0.10)
        assert scored(lower_entry, locks=locks) == pytest.approx(99 / 90 - 1)


def test_the_benchmark_leg_moves_with_the_exit():
    """The benchmark is read at the same moment: its OPEN on the day the exit moved to, not its close."""

    stock = candles(EXIT_LOCK)
    bench = candles([normal(1000, 1000), normal(1000, 1000), normal(1000, 1010), normal(1050, 1050), normal(1050, 1050)])
    got = forward_excess(stock, bench, stock.index[0].date(), 2, respect_limit_locks=True)

    assert got == pytest.approx((85 / 100 - 1) - (1050 / 1000 - 1))  # bench open of the exit day (1050), not close of day 2


def test_flat_candles_with_a_twenty_percent_day_read_as_a_locked_buy():
    """The data of tests/test_forward.py::ForwardExcessTest::test_enters_next_open_and_subtracts_market: flat candles
    (high = low = close), 10 -> 12 on the entry day. Real days are limited to 10 %; with the rule on it is a locked buy."""

    index = pd.bdate_range("2026-10-01", periods=4)
    close = [10, 12, 13, 14]
    stock = pd.DataFrame({"open": [10, 11, 12, 13], "high": close, "low": close, "close": close, "volume": 1e6},
                         index=index, dtype=float)
    bench = pd.DataFrame({"open": 100.0, "high": 105.0, "low": 100.0, "close": [100, 100, 105, 110], "volume": 1e6},
                         index=index, dtype=float)
    day = index[0].date()

    assert forward_excess(stock, bench, day, 2) == pytest.approx(13 / 11 - 1 - 0.05)
    assert forward_excess(stock, bench, day, 2, respect_limit_locks=True) is None


def test_a_signal_before_the_first_candle_cannot_be_scored_under_the_rule():
    """The rule scores per signal day, and a day before the data has no session to be that day (a signal is recorded from
    a candle, so this is a data anomaly). The registered scoring still scores it, as it always did."""

    stock = candles([normal(100, 100), normal(100, 105), normal(105, 105), normal(105, 105)])
    before = (stock.index[0] - pd.Timedelta(days=3)).date()  # entry = the first candle's open, exit = the second's close

    assert forward_excess(stock, flat_bench(4), before, 2) == pytest.approx(0.05)
    assert forward_excess(stock, flat_bench(4), before, 2, respect_limit_locks=True) is None


@pytest.mark.parametrize("function", [forward_excess, view_excess, expectations.expectations, card.history, score_log])
def test_the_switch_is_off_unless_asked_for(function):
    assert inspect.signature(function).parameters["respect_limit_locks"].default is False


# ---- score_log: the registered path can ask for the corrected figure ---------------------------------------------------

def log_scored(rows, tmp_path, locks, horizon=2, days=(0,)):
    stock = candles(rows)
    frames = {BENCHMARK: flat_bench(len(rows)), "AAA.IS": stock}
    path = tmp_path / "signal_log.csv"
    for day in days:
        log_signal("daily", "AAA.IS", 80, "Güçlü pozitif", stock.index[day].date(), path=path)
    kwargs = {} if locks is None else {"respect_limit_locks": locks}
    return score_log(path, horizons=(horizon,), bars=lambda symbol: frames[symbol], **kwargs)


def test_score_log_scores_as_registered_unless_asked_and_gives_the_corrected_figure_when_asked(tmp_path):
    default, old, new = (log_scored(EXIT_LOCK, tmp_path, locks) for locks in (None, False, True))

    assert default["excess"].tolist() == pytest.approx([-0.11])  # the registered scoring: the locked close
    assert old["excess"].tolist() == pytest.approx([-0.11])
    assert new["excess"].tolist() == pytest.approx([-0.15])
    assert list(new.columns) == list(old.columns)


def test_score_log_leaves_out_a_record_that_is_still_stuck_and_one_whose_buy_did_not_fill(tmp_path):
    assert len(log_scored(STUCK_TO_THE_END, tmp_path, locks=False)) == 1 and log_scored(STUCK_TO_THE_END, tmp_path, locks=True).empty
    assert len(log_scored(ENTRY_LOCK, tmp_path, locks=False)) == 1 and log_scored(ENTRY_LOCK, tmp_path, locks=True).empty


# ---- view_excess: the vectorized twin ------------------------------------------------------------------------------

P = 380  # the signal day inside a long random walk (the scores need history before it)


def switch(locks):
    """The keyword argument for the switch; "default" leaves it out, as every caller did before the switch existed."""

    return {} if isinstance(locks, str) else {"respect_limit_locks": locks}


def vectorized(rows_after_signal, horizon=2, locks=True, mutate_bench=None):
    """`rows_after_signal` are the sessions P+1, P+2 ...: entry at P+1's open, exit planned at P+`horizon`'s close. The index is
    flat at 1000; `mutate_bench` may change it in place or hand back another frame (a session dropped)."""

    df = make_ohlcv(rows=400, seed=3)
    for k, row in enumerate(rows_after_signal, start=1):
        df.iloc[P + k, :4] = row
    bench = candles([normal(1000.0, 1000.0)] * 400)
    bench.index = df.index
    if mutate_bench is not None:
        replacement = mutate_bench(bench)
        bench = bench if replacement is None else replacement
    table = view_excess(df, bench, horizons=(horizon,), **switch(locks))
    return table[table["day"] == df.index[P]]


def test_vectorized_without_a_lock_both_scorings_are_the_horizon_close():
    rows = [normal(100, 100), normal(100, 105), normal(105, 105)]

    for locks in (False, True):
        got = vectorized(rows, locks=locks)
        assert len(got) == 1 and got["excess"].iloc[0] == pytest.approx(0.05)


def test_vectorized_default_is_the_registered_scoring():
    got = vectorized([normal(100, 100), locked(89.0), normal(85, 85), normal(85, 85)], locks=False)

    assert len(got) == 1 and got["excess"].iloc[0] == pytest.approx(-0.11)


def test_vectorized_a_stuck_seller_exits_at_the_first_unlocked_open():
    got = vectorized([normal(100, 100), locked(89.0), normal(85, 85), normal(85, 85)])

    assert len(got) == 1 and got["excess"].iloc[0] == pytest.approx(85 / 100 - 1)


def test_vectorized_a_buy_on_an_upper_locked_day_has_no_row():
    up = float(make_ohlcv(rows=400, seed=3)["close"].iloc[P]) * 1.10
    after = [locked(up), normal(up * 1.02, up * 1.03), normal(up * 1.03, up * 1.04)]

    assert vectorized(after).empty
    assert len(vectorized(after, locks=False)) == 1  # the registered scoring still counts that buy


# ---- the twins agree, with locks in the data ---------------------------------------------------------------------------

def market_with_locks(seed):
    df, bench = make_ohlcv(rows=300, seed=seed), make_ohlcv(rows=300, seed=seed + 100)
    for start, length in ((210, 1), (230, 3), (250, 2), (270, 3)):  # runs of lower-limit locks
        price = float(df["close"].iloc[start - 1])
        for k in range(length):
            price *= 0.89
            df.iloc[start + k, :4] = price
    for position in (220, 240, 260):  # upper-limit locks
        df.iloc[position, :4] = float(df["close"].iloc[position - 1]) * 1.11
    price = float(df["close"].iloc[-4])
    for k in (-3, -2, -1):  # the data ends locked
        price *= 0.89
        df.iloc[k, :4] = price
    return df, bench


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_scalar_and_vectorized_scoring_agree_day_by_day_with_locks_in_the_data(seed):
    df, bench = market_with_locks(seed)
    scores = score_frame(df)
    scored_days = scores.index[scores["score"].notna()]
    compared = dropped = changed = 0
    for horizon in (1, 5, 20):
        table = view_excess(df, bench, horizons=(horizon,), respect_limit_locks=True).set_index("day")["excess"]
        naive = view_excess(df, bench, horizons=(horizon,)).set_index("day")["excess"]
        for day in scored_days:
            one = forward_excess(df, bench, day.date(), horizon, respect_limit_locks=True)
            if one is None:
                assert day not in table.index, (day, horizon)
                dropped += 1
                continue
            assert day in table.index, (day, horizon)
            assert table.loc[day] == pytest.approx(one), (day, horizon)
            compared += 1
            changed += int(day in naive.index and abs(naive.loc[day] - one) > 1e-12)

    blocked = int(buy_blocked(df).sum())
    stuck = int(sum(sell_exit(df, bench, h)["stuck"].sum() for h in (1, 5, 20)))
    assert blocked == 3 and stuck >= 30  # the locks are in the data ...
    assert compared > 100 and changed >= 10 and dropped >= 10  # ... and in play, not a vacuous pass


def test_with_the_switch_off_the_twins_still_agree_on_the_same_data():
    """The pre-existing parity (tests/test_expectations.py), here also on data that has locks in it."""

    df, bench = market_with_locks(1)
    scores = score_frame(df)
    table = view_excess(df, bench, horizons=(5,)).set_index("day")["excess"]
    compared = 0
    for day in scores.index[scores["score"].notna()]:
        one = forward_excess(df, bench, day.date(), 5)
        if one is not None and day in table.index:
            assert table.loc[day] == pytest.approx(one)
            compared += 1

    assert compared > 20


def test_expectations_passes_the_switch_through():
    df, bench = market_with_locks(2)
    old = expectations.expectations({"A.IS": df}, bench, None, horizons=(5,))
    new = expectations.expectations({"A.IS": df}, bench, None, horizons=(5,), respect_limit_locks=True)

    assert list(old.columns) == list(new.columns)
    assert not np.allclose(old["mean"].to_numpy(), new["mean"].to_numpy())  # the locks in the data change a mean


# ---- a session without an open price is no place to sell into (second look at 0617711, finding 4) -------------------------
#
# The ML labels and the scenarios skip a first unlocked session whose open is not above zero (`not locked[d] and o[d] > 0`). The
# switch did not: a zero open became an exit at 0 (-100 %), a missing one a NaN, and a zero ENTRY open an infinity.

BAD_OPENS = [0.0, np.nan, -1.0]


def bad(open_):
    return (open_, 86.0, 84.0, 85.0)  # not locked (high > low), but there is no open price to sell at


@pytest.mark.parametrize("bad_open", BAD_OPENS)
def test_sell_exit_skips_a_session_without_an_open_price(bad_open):
    df = candles([normal(100, 100), normal(100, 100), locked(89.0), bad(bad_open), normal(85, 85), normal(85, 85)])
    got = sell_exit(df, flat_bench(len(df)), horizon=2)

    assert got["stuck"].iloc[0] and got["exit"].iloc[0] == pytest.approx(85.0)  # session 4's open, not session 3's
    assert not got["stuck"].iloc[1] and got["exit"].iloc[1] == pytest.approx(85.0)  # planned session 3 is not locked: its close


@pytest.mark.parametrize("bad_open", BAD_OPENS)
def test_sell_exit_is_still_stuck_when_only_sessions_without_an_open_follow_the_lock(bad_open):
    df = candles([normal(100, 100), normal(100, 100), locked(89.0), bad(bad_open), bad(bad_open)])
    got = sell_exit(df, flat_bench(len(df)), horizon=2)

    assert got["stuck"].iloc[0] and np.isnan(got["exit"].iloc[0]) and np.isnan(got["bench_exit"].iloc[0])


@pytest.mark.parametrize("bad_open", BAD_OPENS)
def test_forward_exits_at_the_first_session_that_has_an_open_price(bad_open):
    rows = [normal(100, 100), normal(100, 100), locked(89.0), bad(bad_open), normal(85, 85), normal(85, 85)]

    assert scored(rows) == pytest.approx(85 / 100 - 1)  # not -100 % (a zero open), not NaN
    assert scored(rows, locks=False) == pytest.approx(-0.11)  # the registered scoring is the locked close, as always


def test_forward_returns_none_not_infinity_or_nan_when_a_price_is_missing_under_the_rule():
    """Under the rule a result that is not a finite number is None, as view_excess and the card already drop it (np.isfinite).
    The registered scoring is not touched (K-133 (4)); what it gives is written down, not endorsed."""

    zero_entry = [normal(100, 100), (0.0, 101.0, 0.0, 100.0), normal(100, 100), normal(100, 100)]
    no_exit_close = [normal(100, 100), normal(100, 100), (100.0, 101.0, 99.0, np.nan), normal(100, 100)]

    assert scored(zero_entry) is None and scored(no_exit_close) is None
    with np.errstate(all="ignore"):  # the registered scoring divides by the zero
        assert math.isinf(scored(zero_entry, locks=False)) and math.isnan(scored(no_exit_close, locks=False))

    stock = candles([normal(100, 100), normal(100, 100), normal(100, 105), normal(105, 105)])
    bench = candles([normal(1000, 1000), (0.0, 1001.0, 0.0, 1000.0), normal(1000, 1000), normal(1000, 1000)])
    assert forward_excess(stock, bench, stock.index[0].date(), 2, respect_limit_locks=True) is None  # the index has no open


@pytest.mark.parametrize("locks", [False, True])
def test_forward_without_benchmark_sessions_from_the_entry_on_is_none(locks):
    stock = candles([normal(100, 100), normal(100, 100), normal(100, 105), normal(105, 105)])
    bench = flat_bench(4).iloc[:1]  # it ends the day of the signal: no benchmark price for the entry, or for the exit

    assert forward_excess(stock, bench, stock.index[0].date(), 2, respect_limit_locks=locks) is None


def test_vectorized_exits_at_the_first_session_that_has_an_open_price():
    got = vectorized([normal(100, 100), locked(89.0), bad(0.0), normal(85, 85), normal(85, 85)])

    assert len(got) == 1 and got["excess"].iloc[0] == pytest.approx(85 / 100 - 1)


def market_with_bad_opens(seed):
    """`market_with_locks` with the first free session after three of the four lower-lock runs left without an open price."""

    df, bench = market_with_locks(seed)
    for position, value in ((211, 0.0), (233, np.nan), (252, 0.0)):
        df.iloc[position, 0] = value
    return df, bench


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_scalar_and_vectorized_scoring_agree_when_sessions_after_a_lock_have_no_open(seed):
    df, bench = market_with_bad_opens(seed)
    down = locked_down(df)
    after = next_unlocked(down)
    scores = score_frame(df)
    compared = naive_hits = 0
    for horizon in (1, 5, 20):
        got = sell_exit(df, bench, horizon)
        assert (got["exit"].dropna() > 0).all()  # no exit price is zero or missing
        table = view_excess(df, bench, horizons=(horizon,), respect_limit_locks=True).set_index("day")["excess"]
        assert np.isfinite(table).all()
        for position, day in enumerate(df.index):
            planned = position + horizon
            naive_hits += int(planned < len(df) and down[planned] and after[planned + 1] in (211, 233, 252))
            if scores["score"].notna().loc[day]:
                one = forward_excess(df, bench, day.date(), horizon, respect_limit_locks=True)
                assert one is None or math.isfinite(one), (day, horizon)
                if one is None:
                    assert day not in table.index, (day, horizon)
                else:
                    assert table.loc[day] == pytest.approx(one), (day, horizon)
                    compared += 1

    assert naive_hits >= 3 and compared > 100  # the bad sessions are where a plain "first unlocked" would have sold


# ---- one rule: the three scorers take it from core.market.fills ------------------------------------------------------

def test_the_three_scorers_follow_core_market_fills_not_a_copy_of_the_rule(monkeypatch):
    """The second look at 0617711 found forward_excess with its own copy of the rule: a change in one place would not
    have reached the others. Here the module is made to say something no candle says, and each scorer follows it."""

    stock = candles(EXIT_LOCK)  # the data itself has no upper lock: only the patch can block a buy
    bench = flat_bench(len(EXIT_LOCK))
    day = stock.index[0].date()

    def everything_blocked(df):
        return pd.Series(True, index=df.index)

    monkeypatch.setattr(fills, "buy_blocked", everything_blocked)
    assert forward_excess(stock, bench, day, 2, respect_limit_locks=True) is None
    assert forward_excess(stock, bench, day, 2) == pytest.approx(-0.11)  # the registered scoring never asks the module
    assert card_stats(lambda frame: None, locks=False).n == 0  # the card's entry is always on

    monkeypatch.undo()
    assert forward_excess(stock, bench, day, 2, respect_limit_locks=True) == pytest.approx(-0.15)

    def everyone_exits_at_150(df, bench, horizon):  # and the benchmark does not move from its entry open
        return pd.DataFrame({"exit": 150.0, "bench_exit": bench["open"].reindex(df.index).shift(-1), "stuck": False,
                             "pending": False}, index=df.index)

    monkeypatch.setattr(fills, "sell_exit", everyone_exits_at_150)
    assert forward_excess(stock, bench, day, 2, respect_limit_locks=True) == pytest.approx(150 / 100 - 1)
    got = vectorized([normal(100, 100), normal(100, 100), normal(100, 100)])
    assert len(got) == 1 and got["excess"].iloc[0] == pytest.approx(150 / 100 - 1)
    assert card_stats(lambda frame: None).mean == pytest.approx(150 / 100 - 1 - card.ROUND_TRIP_COST)


# ---- what the rule touches is counted the same in the three places (K-138) -----------------------------------------------
#
# K-138's criterion reads "the number of locked exits is the same in the three places". Each place has its own output (a number per
# record, a table of rows, the card's statistics), so the one definition of the count is `fills.lock_counts`, and each place is held to
# it on the same signal days: what it drops is the blocked buys plus the unresolved exits, what it changes is the moved exits.

def test_lock_counts_on_a_small_case_by_hand():
    df = candles([normal(100, 100), normal(100, 100), locked(89.0), normal(85, 85), normal(85, 85),
                  locked(94.35), normal(95, 95), normal(95, 95), locked(84.55), locked(75.25)])
    # sessions 0..9, horizon 2: the signal days 0..7 have a planned session inside the data (8 signals).
    # day 4: the buy at session 5 is locked at the upper limit (blocked). Days 0, 6, 7: the planned session (2, 8, 9) is locked at the
    # lower limit (stuck). Day 0 gets out at session 3's open; session 9 is locked too and nothing follows it, so days 6 and 7 are
    # unresolved.
    got = lock_counts(df, flat_bench(len(df)), 2)

    assert got == LockCounts(signals=8, blocked_buys=1, unpriced=0, stuck_exits=3, unresolved=2)
    assert got.scored == 5 and got.moved == 1


def test_a_day_that_is_both_a_blocked_buy_and_a_stuck_exit_is_counted_once():
    df = candles([normal(100, 100), locked(110.0), locked(97.9), normal(95, 95), normal(95, 95)])  # buy blocked at 1; day 0 exit: session 2
    got = lock_counts(df, flat_bench(len(df)), 2)

    assert got == LockCounts(signals=3, blocked_buys=1, unpriced=0, stuck_exits=0, unresolved=0)


def test_lock_counts_follow_the_mask_and_the_horizon():
    df = candles([normal(100, 100), normal(100, 100), locked(89.0), normal(85, 85), normal(85, 85), normal(85, 85)])
    bench = flat_bench(len(df))
    first_day = np.array([True, False, False, False, False, False])

    assert lock_counts(df, bench, 2, first_day) == LockCounts(signals=1, blocked_buys=0, unpriced=0, stuck_exits=1, unresolved=0)
    assert lock_counts(df, bench, 2, pd.Series(False, index=df.index)) == LockCounts(0, 0, 0, 0, 0)
    assert lock_counts(df, bench, 2) == lock_counts(df, bench, 2, np.ones(len(df), dtype=bool))
    assert lock_counts(df, bench, 5) == LockCounts(signals=1, blocked_buys=0, unpriced=0, stuck_exits=0, unresolved=0)  # only day 0 reaches 5


@pytest.mark.parametrize("seed", [1, 2, 3])
@pytest.mark.parametrize("horizon", [1, 5, 20])
def test_forward_and_view_drop_and_move_exactly_what_lock_counts_says(seed, horizon):
    df, bench = market_with_locks(seed)
    scores = score_frame(df)
    scored_days = scores["score"].notna()
    counts = lock_counts(df, bench, horizon, mask=scored_days)

    dropped = moved = 0
    for day in scores.index[scored_days]:
        old = forward_excess(df, bench, day.date(), horizon)
        new = forward_excess(df, bench, day.date(), horizon, respect_limit_locks=True)
        if old is None:
            assert new is None
            continue
        dropped += int(new is None)
        moved += int(new is not None and abs(new - old) > 1e-12)

    table_old = view_excess(df, bench, horizons=(horizon,)).set_index("day")["excess"]
    table_new = view_excess(df, bench, horizons=(horizon,), respect_limit_locks=True).set_index("day")["excess"]
    shared = table_old.index.intersection(table_new.index)

    assert counts.signals > 100 and counts.blocked_buys + counts.stuck_exits >= 2  # the locks are in play
    assert dropped == len(table_old) - len(table_new) == counts.blocked_buys + counts.unresolved
    assert moved == int(((table_old.loc[shared] - table_new.loc[shared]).abs() > 1e-12).sum()) == counts.moved
    assert len(table_new) == counts.scored


@pytest.mark.parametrize("horizon", [5, 20])
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_the_card_drops_the_unresolved_exits_and_always_the_blocked_buys(seed, horizon):
    df, bench = market_with_locks(seed)
    counts = lock_counts(df, bench, horizon)
    query = parse("kapanis>0 ele=hayir")  # every day, none of the default eliminations (liquidity, corporate, move, data)
    old = card.history(query, {"A.IS": df}, bench, horizons=(horizon,))[horizon]
    new = card.history(query, {"A.IS": df}, bench, horizons=(horizon,), respect_limit_locks=True)[horizon]

    assert old.n == counts.signals - counts.blocked_buys  # the entry rule (M5-3) is not behind the switch
    assert new.n == old.n - counts.unresolved == counts.scored
    assert counts.blocked_buys == 3 and counts.unresolved >= 1 and counts.moved >= 1  # the locks are in play


# ---- card.history: the /tara card's exit -------------------------------------------------------------------------------

def card_stats(mutate, n=300, locks=True, bench_n=None, mutate_bench=None):
    stock, bench = flat(n), flat(bench_n or n)
    stock.loc[stock.index[100], "close"] = 101.0  # kapanis 100,5..105 holds on that day alone
    mutate(stock)
    if mutate_bench is not None:
        replacement = mutate_bench(bench)  # in place, or another frame (a session dropped)
        bench = bench if replacement is None else replacement
    return card.history(parse("kapanis 100,5..105"), {"A.IS": stock}, bench, horizons=(5,), **switch(locks))[5]


def stuck(stock):
    stock.iloc[105, :4] = 89.0  # locked at the lower limit (-11 %)
    stock.iloc[106:, :4] = 85.0  # the first unlocked day


def stuck_to_the_end(stock):
    stock.iloc[105, :4] = 89.0
    stock.iloc[106, :4] = 80.1
    stock.iloc[107, :4] = 72.09


def test_card_without_a_lock_both_scorings_exit_at_the_horizon_close():
    def calm(stock):
        stock.loc[stock.index[105], "close"] = 110.0

    for locks in (False, True):
        stats = card_stats(calm, locks=locks)
        assert stats.n == 1 and stats.mean == pytest.approx(110 / 100 - 1 - card.ROUND_TRIP_COST)


def test_card_default_is_the_registered_scoring():
    stats = card_stats(stuck, locks=False)

    assert stats.n == 1 and stats.mean == pytest.approx(89 / 100 - 1 - card.ROUND_TRIP_COST)


def test_card_a_stuck_seller_exits_at_the_first_unlocked_open():
    stats = card_stats(stuck)

    assert stats.n == 1 and stats.mean == pytest.approx(85 / 100 - 1 - card.ROUND_TRIP_COST)


def stuck_without_an_open(stock):
    stock.iloc[105, :4] = 89.0  # locked at the lower limit
    stock.iloc[106, :4] = [0.0, 86.0, 84.0, 85.0]  # the first day after it: not locked, but no open price
    stock.iloc[107:, :4] = 85.0  # a real open to sell into


def test_card_a_stuck_seller_skips_a_session_without_an_open_price():
    stats = card_stats(stuck_without_an_open)

    assert stats.n == 1 and stats.mean == pytest.approx(85 / 100 - 1 - card.ROUND_TRIP_COST)  # not -100 %
    assert card_stats(stuck_without_an_open, locks=False).mean == pytest.approx(89 / 100 - 1 - card.ROUND_TRIP_COST)


def test_card_a_seller_still_stuck_at_the_end_of_the_data_has_no_event():
    assert card_stats(stuck_to_the_end, n=108).n == 0
    assert card_stats(stuck_to_the_end, n=108, locks=False).n == 1  # the registered scoring scores it at once


def test_card_the_benchmark_leg_is_read_at_the_moment_the_exit_moved_to():
    """With a flat XU100 the benchmark leg is 0 at any moment, so the other card tests cannot tell. Here the index has a different
    open and close on the days that matter: its OPEN on the day the exit moved to (102), not its close that day (104) and not
    its close on the planned, locked day (99)."""

    def index_moves(bench):
        bench.iloc[105, 3] = 99.0  # the close of the planned exit day, which is locked for the stock
        bench.iloc[106, 0] = 102.0  # the open of the first free day: where the stock exits
        bench.iloc[106, 3] = 104.0

    assert card_stats(stuck, mutate_bench=index_moves).mean == pytest.approx((85 / 100 - 1) - (102 / 100 - 1) - card.ROUND_TRIP_COST)
    assert card_stats(stuck, locks=False, mutate_bench=index_moves).mean == pytest.approx(
        (89 / 100 - 1) - (99 / 100 - 1) - card.ROUND_TRIP_COST)  # the registered scoring: the close of the planned day


def test_card_a_delisted_stock_still_locked_on_its_last_day_is_scored_at_its_last_close():
    """The one place where the card and the other two scorers differ ON PURPOSE (M5-5, kept under the switch). A stock whose data
    ends before the index's (delisted) and is still locked at the lower limit on its last day exits at that last close, so
    the loss is counted; leaving it out would hide the worst outcomes. forward_excess and view_excess give no result for the same
    position (tests above), because there the data may still go on. A stock that is alive, its data running to the end of the
    index's, has no event yet."""

    on = card_stats(stuck_to_the_end, n=108, bench_n=130)
    off = card_stats(stuck_to_the_end, n=108, bench_n=130, locks=False)

    assert on.n == 1 and on.mean == pytest.approx(72.09 / 100 - 1 - card.ROUND_TRIP_COST)  # the last, locked close
    assert off.n == 1 and off.mean == pytest.approx(89 / 100 - 1 - card.ROUND_TRIP_COST)  # as registered: the planned day's close
    assert card_stats(stuck_to_the_end, n=108).n == 0


@pytest.mark.parametrize("locks", [False, True])
def test_the_card_always_drops_a_buy_on_an_upper_locked_day(locks):
    """The card's entry rule (M5-3) is not behind the switch; also in tests/test_limits.py."""

    def locked_entry(stock):
        stock.iloc[101, :4] = 111.1
        stock.iloc[102:, :4] = 111.1

    assert card_stats(locked_entry, locks=locks).n == 0
