"""Merkez 16.12.2026, O3: under the walk-forward steps the report gives the total of days without cash data, the
training runs and the test pieces apart (the step lines already carry each step's counts, Z66 (4))."""

from __future__ import annotations

import re
import unittest

import pandas as pd

from core.backtest.cash import RateSeries
from tests import test_z66_nakit_eksik_gun as z66

LATE = RateSeries(pd.Series([0.40], index=[pd.Timestamp("2025-09-01")]), name="test")  # starts inside the window


class CashMissingTotalTest(unittest.TestCase):
    def test_total_line_sums_the_step_lines(self):
        text = z66.ResearchReportWithCashTest._report(None, LATE)
        steps = [re.search(r"nakit verisi eksik gün: eğitim (\d+) · test (\d+)", ln)
                 for ln in text.splitlines() if "eğitim Sharpe" in ln]
        train, test = sum(int(m.group(1)) for m in steps), sum(int(m.group(2)) for m in steps)
        self.assertGreater(train + test, 0)
        self.assertIn(f"  Walk-forward toplam nakit verisi eksik gün: eğitim {train} · test {test}", text)

    def test_no_total_without_cash(self):
        self.assertNotIn("toplam nakit verisi eksik gün", z66.ResearchReportWithCashTest._report(None, None))


if __name__ == "__main__":
    unittest.main()
