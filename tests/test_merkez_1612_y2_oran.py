"""Merkez 16.12.2026, Y2 (Z21 question 10): the return index divided by the price index must have risen over the
window. The ratio is taken on the window's first and last session both official series have; when the last is not
above the first (last <= first) the excess is "ölçülemedi". No other threshold. The report prints both ratios.

A return index equal to the price index (no dividends at all) passes the coverage check and U12's session check
(question 9) but fails question 10. Synthetic prices and the test's own temporary official database only."""

from __future__ import annotations

import unittest
from unittest import mock

import pandas as pd

from core.backtest import stats
from tests import test_olcum_d2_getiri_endeksi as d2

_PATHS = d2._paths


def _flat_paths():
    index, price, _total = _PATHS()
    return index, price, price.copy()  # TR = P: the ratio never rises


class RatioEndsTest(unittest.TestCase):
    def test_first_and_last_common_session(self):
        days = pd.bdate_range("2026-01-02", periods=4)
        price = pd.Series([100.0, 101.0, 102.0], index=days[[0, 1, 3]])
        total = pd.Series([200.0, 1.0, 206.0, 210.0], index=days)  # day 3 has no price: not used
        ends = stats.ratio_ends(total, price)
        self.assertEqual(ends[0], days[0])
        self.assertAlmostEqual(ends[1], 2.0)
        self.assertEqual(ends[2], days[3])
        self.assertAlmostEqual(ends[3], 210.0 / 102.0)

    def test_no_common_session(self):
        days = pd.bdate_range("2026-01-02", periods=2)
        self.assertIsNone(stats.ratio_ends(pd.Series([1.0], index=days[:1]), pd.Series([1.0], index=days[1:])))


class Question10Test(unittest.TestCase):
    def test_a_ratio_that_did_not_rise_makes_every_excess_unmeasured(self):
        with mock.patch.object(d2, "_paths", _flat_paths):
            text, rows = d2._report()
        self.assertTrue(rows)
        for name, row in rows.items():
            self.assertEqual(row["verdict"], "ölçülemedi", name)
            self.assertIsNone(row["excess"], name)
        self.assertIn("Z21 10. soru", text)
        self.assertIn("son ≤ ilk", text)

    def test_the_report_prints_both_ratios_when_it_rose(self):
        text, rows = d2._report()
        line = next(ln for ln in text.splitlines() if ln.startswith("Getiri endeksi ÷ fiyat endeksi"))
        self.assertRegex(line, r"ilk ortak seans \d\d\.\d\d\.\d{4} \d+\.\d{6} · son ortak seans \d\d\.\d\d\.\d{4} "
                               r"\d+\.\d{6}")
        self.assertNotEqual(rows[d2.HELD]["verdict"], "ölçülemedi")


if __name__ == "__main__":
    unittest.main()
