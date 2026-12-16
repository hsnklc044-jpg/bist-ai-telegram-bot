"""Merkez 16.12.2026, O2: three label fixes in the research report.

(b) The walk-forward border line says that each test piece earns no interest on its first session (the engine
    pays interest only from the previous close, engine.py: prev_day is None on a piece's first session).
"""

from __future__ import annotations

import unittest

import pandas as pd

from core.backtest.cash import RateSeries
from tests import test_z66_nakit_eksik_gun as z66

CASH = RateSeries(pd.Series([0.40], index=[pd.Timestamp("2025-01-01")]), name="test")


class BorderLineTest(unittest.TestCase):
    def test_the_border_line_says_the_first_session_earns_no_interest(self):
        text = z66.ResearchReportWithCashTest._report(None, CASH)
        border = next(ln for ln in text.splitlines() if "Walk-forward sınırı " in ln)
        self.assertIn("her test parçasının ilk seansında faiz yok", border)


if __name__ == "__main__":
    unittest.main()
