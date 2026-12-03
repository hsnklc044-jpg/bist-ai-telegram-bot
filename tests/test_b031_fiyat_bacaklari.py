"""B-031 / K-138, THE THIRD LOOK (Merkez on 5b2774f, 03.12.2026): a result is printed only if every price it is made of is a price.

The second look closed five things in 0617711 and the switch `respect_limit_locks` passed it. The third look found, by running
the cases (synthetic candles only), that the rule checked the STOCK's prices and not the benchmark's, and that `lock_counts` did not
count what the scorers leave out for a price that is not there:

  1. the day the exit moved to (a stuck seller gets out at the open of the first free session): the benchmark's open there was not
     checked. A zero open gave a finite, wrong answer: the index "fell 100 %" and the excess return came out +85 % instead of -15 %.
     Now a session is a place to exit only if the stock AND the index have an open price there (this file, "the index has no open").
  2. the buy: an entry open of zero or missing was dropped by the scorers, but `lock_counts` still called the day scored, and a
     NEGATIVE entry open was not dropped at all (-101.0 came out). Every price leg is checked now, the days left out for it are counted
     in their own field, `LockCounts.unpriced`, and `scored` and `moved` are the numbers the three scorers give ("a price is a price").
  3. the card's n for a stock that ended (M5-5) differs from `scored` by exactly `unresolved + (h - 1)`; written, and tested.

The first point is below, the others after it. The switch is OFF by default and the registered scoring is not touched (K-133 (4));
none of this reaches a caller that does not ask for it. Version and CHANGELOG are the coordinator's.
"""

import numpy as np
import pytest

from core.market.fills import lock_counts, sell_exit
from core.reports.forward import forward_excess
from core.screen import card
from tests.test_b031_kilitli_gun import P, candles, card_stats, locked, normal, stuck, vectorized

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
