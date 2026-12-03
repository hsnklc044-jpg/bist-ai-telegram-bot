"""D2 / B-007 (audit 28.11.2026; DUZELTME_TALIMATI_2811 §D; K-86, K-134): the research report measures the excess
return against the XU100 getiri endeksi (gross return index from the official end-of-day files,
core.official.indices), not against the price index XU100.IS.

Stock prices come dividend-adjusted (Yahoo auto_adjust=True, a total return series). Against the price index, a
stock that is just "the XU100 price path plus 3% dividends a year" shows an excess return of about +3% a year: the
dividend yield, not skill. Against the return index the same stock shows about zero. The old figure stays in the
report beside the new one (K-133 (3)); without a return index that covers the period the excess is "ölçülemedi"
(K-133 (7), K-134). Synthetic prices and the test's own temporary official database only: no network, no real
data, no measurement.

S93 (4): K-134's second "ölçülemedi" condition, as the oversight session's U12 (03.12.2026) implements it: the
return index divided by the price index (TR/P) never falls; a session with ratio_t < ratio_(t-1) × (1 − e), e the
rounding tolerance read from the data's decimal places, makes the whole excess "ölçülemedi". Every row gets both
measures (not only the tested strategies), and the rows, walk-forward windows and robustness lines that use the
price index say so.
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


def _official(index, price, total, until: str | None = None, drop: tuple[str, float] | None = None) -> None:
    """XU100 rows (price close and return index) in the official database the tests point at (conftest). `drop`
    (day, factor): from that day on the stored return index is multiplied by factor, so TR/P falls there once."""

    if drop is not None:
        total = np.where(index >= pd.Timestamp(drop[0]), total * drop[1], total)
    rows = [("XU100", day.date().isoformat(), p, p, p, t, 1.0, "test") for day, p, t in zip(index, price, total)
            if until is None or day <= pd.Timestamp(until)]
    with prices._connect() as conn:
        indices._schema(conn)
        conn.executemany("INSERT INTO official_indices VALUES (?, ?, ?, ?, ?, ?, ?, ?)", rows)


def _report(official: bool = True, until: str | None = None, drop: tuple[str, float] | None = None):
    index, price, total = _paths()
    provider = FakeProvider()
    provider.overrides[BENCHMARK] = _candles(index, price)
    provider.overrides[STOCK] = _candles(index, total * 0.05)  # the same daily returns as the return index
    if official:
        _official(index, price, total, until, drop)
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


class D2ConsistencyGuardTest(unittest.TestCase):  # S93 (4), U12: K-134's second "ölçülemedi" condition
    def test_decimal_places_are_read_from_the_values(self):
        from core.backtest import stats

        self.assertEqual([stats.decimals(v) for v in (1153.15, 11.5315, 1153.0, 1153.1, 0.5)], [2, 4, 0, 1, 1])

    def test_a_ratio_that_never_falls_is_consistent(self):
        from core.backtest import stats

        days = pd.bdate_range("2026-01-02", periods=6)
        price = pd.Series([10000.25, 10100.50, 9900.75, 9950.00, 10050.10, 10000.00], index=days)
        total = (price * pd.Series([1.2, 1.2, 1.2, 1.203, 1.203, 1.21], index=days)).round(2)  # flat, or a dividend
        self.assertEqual(list(stats.inconsistent_sessions(total, price)), [])

    def test_a_fall_within_the_rounding_of_the_shown_decimals_is_not_inconsistent(self):
        from core.backtest import stats

        days = pd.bdate_range("2026-01-02", periods=2)
        price = pd.Series([10000.25, 10100.00], index=days)  # the true 10099.9951 shown rounded up
        total = pd.Series([12000.30, 12119.99], index=days)  # the true 1.2 × 10099.9951 = 12119.99412 rounded down
        self.assertLess(total.iloc[1] / price.iloc[1], total.iloc[0] / price.iloc[0])  # the shown ratio did fall
        self.assertEqual(list(stats.inconsistent_sessions(total, price)), [])

    def test_a_fall_beyond_the_rounding_is_inconsistent(self):
        from core.backtest import stats

        days = pd.bdate_range("2026-01-02", periods=4)
        price = pd.Series([10000.25, 10100.00, 10200.00, 10300.00], index=days)
        total = pd.Series([12000.30, 12120.00, 12227.76, 12360.00], index=days)  # day 3: 1.19880 after 1.2
        self.assertEqual(list(stats.inconsistent_sessions(total, price)), [days[2]])

    def test_the_tolerance_comes_from_the_data_not_a_constant(self):
        from core.backtest import stats

        days = pd.bdate_range("2020-06-01", periods=2)  # four decimals, as the official files before 01.07.2020
        price = pd.Series([10000.2512, 10100.0000], index=days)
        total = pd.Series([12000.3014, 12119.9990], index=days)  # a fall of 8e-8: beyond 4 decimals' rounding
        self.assertEqual(list(stats.inconsistent_sessions(total, price)), [days[1]])

    def test_only_the_sessions_both_indices_have_are_compared(self):
        from core.backtest import stats

        days = pd.bdate_range("2026-01-02", periods=4)
        price = pd.Series([10000.25, 10100.00, 10300.00], index=days[[0, 1, 3]])
        total = pd.Series([12000.30, 12120.00, 1.0, 12360.00], index=days)  # day 3 has no price: not compared
        self.assertEqual(list(stats.inconsistent_sessions(total, price)), [])

    def test_an_inconsistent_return_index_makes_every_excess_unmeasured(self):
        text, rows = _report(drop=("2026-03-02", 0.99))
        self.assertTrue(rows)
        for name, row in rows.items():
            self.assertEqual(row["verdict"], "ölçülemedi", name)
            self.assertIsNone(row["excess"], name)
        self.assertGreater(rows[HELD]["excess_price"], 0.02)  # the old figure is still there, marked old
        self.assertIn("fiyat endeksine oranı 1 seansta", text)
        self.assertIn("02.03.2026", text)
        self.assertNotIn("XU100 getiri endeksi al-tut", rows)


class D2LabelsTest(unittest.TestCase):  # S93 (4): every row measured; price-index figures labelled
    def test_every_row_has_both_measures_and_the_benchmark_rows_say_which_index(self):
        text, rows = _report()
        price_hold = rows["XU100 al-tut (fiyat endeksi)"]
        total_hold = rows["XU100 getiri endeksi al-tut"]
        self.assertNotIn("XU100 al-tut", rows)  # no unlabelled XU100 row
        self.assertAlmostEqual(price_hold["excess_price"], 0.0, places=9)  # against itself
        self.assertLess(price_hold["excess"], -0.02)  # the dividends the price index leaves out (3% a year)
        self.assertGreater(price_hold["excess"], -0.04)
        self.assertEqual(price_hold["verdict"], "XU100'den anlamlı düşük")
        self.assertAlmostEqual(total_hold["excess"], 0.0, places=9)
        self.assertGreater(total_hold["excess_price"], 0.02)
        self.assertIn("XU100 al-tut (fiyat endeksi)", text.split("Eski ölçüt")[1])  # old measure for every row too

    def test_walk_forward_and_robustness_say_which_index_they_compare_with(self):
        text, _ = _report()
        steps = text.split("Walk-forward adımları")[1]
        self.assertRegex(steps, r"\| XU100 fiyat [+-]\d+\.\d% · getiri [+-]\d+\.\d%")
        self.assertRegex(steps, r"XU100 fiyat endeksini geçen pencere \d+/\d+ · getiri endeksini geçen \d+/\d+")
        robust = text.split("Sağlamlık")[1].split("Walk-forward")[0]
        self.assertRegex(robust, r"XU100 fiyat endeksi yıllık [+-]\d+\.\d%; getiri endeksi yıllık [+-]\d+\.\d%")
        self.assertIn("  XU100 fiyat ", robust)
        self.assertIn("  XU100 getiri ", robust)

    def test_without_the_return_index_the_new_figures_say_unmeasured(self):
        text, rows = _report(official=False)
        self.assertEqual(rows["XU100 al-tut (fiyat endeksi)"]["verdict"], "ölçülemedi")
        self.assertNotIn("XU100 getiri endeksi al-tut", rows)
        self.assertIn("getiri endeksine göre ölçülemedi", text.split("Walk-forward adımları")[1])
        self.assertIn("getiri endeksi yıllık ölçülemedi", text.split("Sağlamlık")[1])

    def test_a_strategy_below_either_index_without_its_best_stocks_is_flagged_with_that_index(self):
        idx = pd.bdate_range("2025-01-01", "2026-06-30")
        equity = pd.Series(range(len(idx)), index=idx, dtype=float) + 100
        lines = research._robustness_lines(
            [("A", equity, ["X.IS"], {"cagr": -0.05}), ("B", equity, ["Y.IS"], {"cagr": 0.30})],
            equity, 0.10, equity * 1.1, 0.40)
        text = "\n".join(lines)
        self.assertIn("XU100 fiyat endeksinin altında: A.", text)
        self.assertIn("XU100 getiri endeksinin altında: A, B.", text)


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
