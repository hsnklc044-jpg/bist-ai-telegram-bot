"""S93 second eye on 8c72a53 (merkez, 03.12.2026), finding 3: three mutants of the D2 code survived the whole suite.
Each test here passes on the code as it is and fails when its mutant is put back (checked on the branch with
throwaway edits that were reverted):

1. research.py, the holdout cut on the official XU100 getiri endeksi removed (`total_index[total_index.index <
   HOLDOUT_START]`, the most critical): the report would read the return index's holdout values (K-22) into its data
   digest line. Pinned: the report text does not change when only the official holdout values change, and the
   digest line counts and hashes the sessions before HOLDOUT_START only.
2. research.py, K-134's consistency check (U12) run against Yahoo's XU100.IS instead of the official price index: a
   wrong Yahoo close would make every excess "ölçülemedi", and an official price index the return index does not fit
   would pass. Pinned both ways.
3. stats.py, only the t terms kept in e (`rel["tr"] + rel["p"]`): half the rounding tolerance, so a fall that the
   rounding of session t-1 explains is flagged. Pinned with a fall between the two-term and the four-term bound.

Synthetic prices and the test's own temporary official database only (conftest): no network, no real data, no
measurement.
"""

from __future__ import annotations

import unittest
from unittest import mock

import numpy as np
import pandas as pd

from core.backtest import research, stats
from core.backtest.run import HOLDOUT_START
from core.market import store
from core.market.universe import BENCHMARK
from core.official import indices, prices
from tests.helpers import FakeProvider, offline_market

STOCK = "TEMETTU.IS"
ROWS = 600
END = "2026-10-23"
START = "2025-06-01"
HELD = "Momentum 6 ay, en iyi 1"  # one stock, one slot: fully invested from the second session to the end
WRONG_DAY = pd.Timestamp("2026-03-02")


def _paths():
    """D2's synthetic market (tests/test_olcum_d2_getiri_endeksi.py): XU100 price index and its return index with
    3% a year of dividends reinvested, so TR/P rises every session."""

    index = pd.bdate_range(end=END, periods=ROWS)
    rng = np.random.default_rng(7)
    price = 1000.0 * np.exp(np.cumsum(rng.normal(0.0004, 0.01, ROWS)))
    total = price * 1.03 ** (np.arange(ROWS) / 252)
    return index, price, total


def _candles(index, close) -> pd.DataFrame:
    opens = np.concatenate([[close[0]], close[:-1]])
    return pd.DataFrame({"open": opens, "high": np.maximum(opens, close) * 1.001,
                         "low": np.minimum(opens, close) * 0.999, "close": close, "volume": 1_000_000.0},
                        index=index)


def _official(days, price, total) -> None:
    """XU100 rows (price close and return index) in the official database the tests point at (conftest)."""

    rows = [("XU100", day.date().isoformat(), p, p, p, t, 1.0, "test") for day, p, t in zip(days, price, total)]
    with prices._connect() as conn:
        indices._schema(conn)
        conn.executemany("INSERT OR REPLACE INTO official_indices VALUES (?, ?, ?, ?, ?, ?, ?, ?)", rows)


def _report(yahoo_close):
    """The research report on one stock that moves exactly like the return index; `yahoo_close` is XU100.IS."""

    index, _, total = _paths()
    provider = FakeProvider()
    provider.overrides[BENCHMARK] = _candles(index, yahoo_close)
    provider.overrides[STOCK] = _candles(index, total * 0.05)
    records: list[dict] = []
    with offline_market(provider), mock.patch("core.backtest.run.load_universe", return_value=[STOCK]), \
            mock.patch("core.market.membership.ever_members", return_value=[STOCK]), \
            mock.patch("core.market.membership.membership_panel",
                       side_effect=lambda idx, names, **_: pd.DataFrame(True, index=idx, columns=names)), \
            mock.patch.object(research, "GRID", [dict(lookback=126, top_n=1, regime=False)]):
        store.update([BENCHMARK, STOCK])
        text = research.research_report(start=START, positions=1, records=records)
    return text, {r["strategy"]: r for r in records}


class HoldoutCutOnTheReturnIndexTest(unittest.TestCase):  # mutant 1
    def test_the_official_holdout_values_are_not_read(self):
        index, price, total = _paths()
        _official(index, price, total)
        holdout = pd.bdate_range(HOLDOUT_START, periods=5)
        _official(holdout, np.full(5, price[-1]), np.full(5, total[-1]))
        text, _ = _report(price)
        _official(holdout, np.full(5, price[-1] * 2), np.full(5, total[-1] * 3))  # only holdout values change
        again, _ = _report(price)
        self.assertEqual(text, again, "the report changed with the return index's holdout values")
        before = stats.return_index()
        before = before[before.index < HOLDOUT_START]
        self.assertEqual(len(before), ROWS)
        self.assertIn(f"resmî XU100 getiri endeksi ({ROWS} seans): sha256 {research._index_digest(before)}", text)


class ConsistencyAgainstTheOfficialPriceIndexTest(unittest.TestCase):  # mutant 2
    def test_a_wrong_yahoo_close_does_not_make_the_excess_unmeasured(self):
        index, price, total = _paths()
        _official(index, price, total)  # the official files are right
        yahoo = price.copy()
        yahoo[index.get_loc(WRONG_DAY)] *= 1.01  # one wrong Yahoo close
        text, rows = _report(yahoo)
        self.assertNotEqual(rows[HELD]["verdict"], "ölçülemedi")
        self.assertIsNotNone(rows[HELD]["excess"])
        self.assertNotIn("fiyat endeksine oranı", text)

    def test_an_official_price_index_the_return_index_does_not_fit_is_caught(self):
        index, price, total = _paths()
        official_price = np.where(index >= WRONG_DAY, price * 1.01, price)  # TR/P falls 1% once, Yahoo agrees with TR
        _official(index, official_price, total)
        text, rows = _report(price)
        self.assertEqual(rows[HELD]["verdict"], "ölçülemedi")
        self.assertIsNone(rows[HELD]["excess"])
        self.assertIn(f"fiyat endeksine oranı 1 seansta yuvarlama payından fazla düştü (ilk {WRONG_DAY:%d.%m.%Y})",
                      text)


class ToleranceHasFourTermsTest(unittest.TestCase):  # mutant 3
    def test_the_rounding_of_the_previous_session_counts_too(self):
        days = pd.bdate_range("2026-01-02", periods=5)
        price = pd.Series([10000.25, 10050.37, 10020.13, 10000.27, 10100.05], index=days)
        total = pd.Series([12000.30, 12060.44, 12024.16, 12000.32, 12120.04], index=days)  # round(1.2 × P, 2) ...
        ratio = total / price
        fall = 1 - ratio.iloc[-1] / ratio.iloc[-2]
        rel = 0.005 / total + 0.005 / price  # two decimals: half a unit of the last digit, relative
        self.assertGreater(fall, 1.4 * rel.iloc[-1])  # ... the last one 2 kuruş low: more than session t's rounding
        self.assertLess(fall, 0.8 * (rel.iloc[-1] + rel.iloc[-2]))  # but less than t and t-1 together
        self.assertEqual(list(stats.inconsistent_sessions(total, price)), [])


if __name__ == "__main__":
    unittest.main()
