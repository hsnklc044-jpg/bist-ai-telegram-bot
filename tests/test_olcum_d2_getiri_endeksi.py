"""D2 / B-007 (audit 28.11.2026; DUZELTME_TALIMATI_2811 §D; K-86, K-134): the research report measures the excess
return against the XU100 getiri endeksi (gross return index from the official end-of-day files,
core.official.indices), not against the price index XU100.IS.

Stock prices come dividend-adjusted (Yahoo auto_adjust=True, a total return series). Against the price index, a
stock that is just "the XU100 price path plus 3% dividends a year" shows an excess return of about +3% a year: the
dividend yield, not skill. Against the return index the same stock shows about zero. The old figure stays in the
report beside the new one (K-133 (3)); without a return index that covers the period the excess is "ölçülemedi"
(K-133 (7), K-134). Synthetic prices and the test's own temporary official database only: no network, no real
data, no measurement.
"""

from __future__ import annotations

import unittest
from unittest import mock

import numpy as np
import pandas as pd

from core.backtest import research
from core.market import store
from core.market.universe import BENCHMARK
from core.official import indices, prices
from tests.helpers import FakeProvider, offline_market

STOCK = "TEMETTU.IS"
DIVIDEND = 0.03  # a year, reinvested
ROWS = 600
END = "2026-10-23"
START = "2025-06-01"
HELD = "Momentum 6 ay, en iyi 1"  # one stock, one slot: fully invested from the second session to the end


def _paths():
    index = pd.bdate_range(end=END, periods=ROWS)
    rng = np.random.default_rng(7)
    price = 1000.0 * np.exp(np.cumsum(rng.normal(0.0004, 0.01, ROWS)))  # XU100 price index
    total = price * (1 + DIVIDEND) ** (np.arange(ROWS) / 252)  # XU100 return index: dividends reinvested
    return index, price, total


def _candles(index, close) -> pd.DataFrame:
    opens = np.concatenate([[close[0]], close[:-1]])  # open at the previous close: no overnight gap
    return pd.DataFrame({"open": opens, "high": np.maximum(opens, close) * 1.001,
                         "low": np.minimum(opens, close) * 0.999, "close": close, "volume": 1_000_000.0},
                        index=index)


def _official(index, price, total, until: str | None = None) -> None:
    """XU100 rows (price close and return index) in the official database the tests point at (conftest)."""

    rows = [("XU100", day.date().isoformat(), p, p, p, t, 1.0, "test") for day, p, t in zip(index, price, total)
            if until is None or day <= pd.Timestamp(until)]
    with prices._connect() as conn:
        indices._schema(conn)
        conn.executemany("INSERT INTO official_indices VALUES (?, ?, ?, ?, ?, ?, ?, ?)", rows)


def _report(official: bool = True, until: str | None = None):
    index, price, total = _paths()
    provider = FakeProvider()
    provider.overrides[BENCHMARK] = _candles(index, price)
    provider.overrides[STOCK] = _candles(index, total * 0.05)  # the same daily returns as the return index
    if official:
        _official(index, price, total, until)
    records: list[dict] = []
    with offline_market(provider), mock.patch("core.backtest.run.load_universe", return_value=[STOCK]), \
            mock.patch("core.market.membership.ever_members", return_value=[STOCK]), \
            mock.patch("core.market.membership.membership_panel",
                       side_effect=lambda idx, names, **_: pd.DataFrame(True, index=idx, columns=names)), \
            mock.patch.object(research, "GRID", [dict(lookback=126, top_n=1, regime=False)]):
        store.update([BENCHMARK, STOCK])
        text = research.research_report(start=START, positions=1, records=records)
    return text, {r["strategy"]: r for r in records}


class D2ExcessOverReturnIndexTest(unittest.TestCase):
    def test_xu100_plus_dividends_has_no_excess_over_the_return_index(self):
        text, rows = _report()
        held = rows[HELD]
        self.assertLess(abs(held["excess"]), 0.005,
                        f"fazla getiri {held['excess']:+.4f}: temettü verimi fazla getiri sayıldı (fiyat endeksi)")
        self.assertIn("XU100 getiri endeksine göre fazla getiri", text)
        # the old figure, side by side: the dividend yield shows up as excess against the price index
        self.assertGreater(held["excess_price"], 0.02)
        self.assertLess(held["excess_price"], 0.04)
        self.assertIn("XU100 fiyat endeksine göre", text)

    def test_without_the_official_database_the_excess_is_not_measured(self):
        text, rows = _report(official=False)
        self.assertEqual(rows[HELD]["verdict"], "ölçülemedi")
        self.assertIsNone(rows[HELD]["excess"])
        self.assertGreater(rows[HELD]["excess_price"], 0.02)  # the old figure is still there, marked old
        self.assertIn("ölçülemedi", text)
        self.assertFalse(prices.OFFICIAL_DB.exists(), "the report created the official database")

    def test_a_return_index_that_stops_before_the_period_ends_is_not_measured(self):
        _, rows = _report(until="2026-09-30")
        self.assertEqual(rows[HELD]["verdict"], "ölçülemedi")
        self.assertIsNone(rows[HELD]["excess"])


class ReturnIndexSeriesTest(unittest.TestCase):
    def test_reads_the_return_column_and_never_creates_the_database(self):
        from core.backtest import stats

        self.assertTrue(stats.return_index().empty)
        self.assertFalse(prices.OFFICIAL_DB.exists())
        index, price, total = _paths()
        _official(index[:5], price[:5], total[:5])
        got = stats.return_index()
        self.assertEqual(list(got.index), list(index[:5]))
        np.testing.assert_allclose(got.to_numpy(), total[:5])

    def test_uncovered_days(self):
        from core.backtest import stats

        days = pd.bdate_range("2026-10-01", periods=10)
        series = pd.Series(1.0, index=days[:8])
        self.assertEqual(stats.uncovered_days(series, days), 2)
        self.assertEqual(stats.uncovered_days(series, days[:8]), 0)
        self.assertEqual(stats.uncovered_days(pd.Series(dtype=float), days), 10)


if __name__ == "__main__":
    unittest.main()
