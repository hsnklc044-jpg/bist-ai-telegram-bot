"""Merkez 16.12.2026, O2: four label fixes in the research report.

(b) The walk-forward border line says that each test piece earns no interest on its first session (the engine
    pays interest only from the previous close, engine.py: prev_day is None on a piece's first session).
(c) On the K-134 path (research_report) the data-trust line is fixed: it does not depend on the age of
    logs/price_second_source.json (trust.price_trust), and the word "geçti" does not appear in it.
(d) The border line claims no direction for the liquidation's effect (merkez 16.12.2026 21:21, Z69): no "temkinli".
(e) The corrected DSR label says it is measured on the return above cash ("nakde göre fazla getiriden") when a
    cash model is given; without one the label does not claim it.
"""

from __future__ import annotations

import inspect
import unittest
from unittest import mock

import pandas as pd

from core.backtest import research
from core.backtest.cash import RateSeries
from core.market import trust
from tests import test_olcum_d2_getiri_endeksi as d2
from tests import test_z66_nakit_eksik_gun as z66

CASH = RateSeries(pd.Series([0.40], index=[pd.Timestamp("2025-01-01")]), name="test")


class BorderLineTest(unittest.TestCase):
    def test_the_border_line_says_the_first_session_earns_no_interest(self):
        text = z66.ResearchReportWithCashTest._report(None, CASH)
        border = next(ln for ln in text.splitlines() if "Walk-forward sınırı " in ln)
        self.assertIn("her test parçasının ilk seansında faiz yok", border)

    def test_the_border_line_claims_no_direction(self):
        for cash in (CASH, None):
            text = z66.ResearchReportWithCashTest._report(None, cash)
            border = next(ln for ln in text.splitlines() if "Walk-forward sınırı " in ln)
            self.assertNotIn("temkinli", border)
            self.assertIn("sınır başına en çok bir gidiş-dönüş maliyeti; tasfiyenin sonuca etkisinin yönü belirsiz "
                          "(Z69)", border)



class FixedTrustLineTest(unittest.TestCase):
    def _line(self, text):
        return next(ln for ln in text.splitlines() if ln.startswith("Veri güveni"))

    def test_the_line_does_not_follow_the_second_source_file(self):
        fresh = trust.Trust(2, "Yahoo, ikinci kaynak ile doğrulandı (16.12)")
        with mock.patch.object(trust, "price_trust", return_value=fresh):
            level2 = self._line(d2._report()[0])
        with mock.patch.object(trust, "price_trust", return_value=trust.Trust(3, "Yahoo")):
            level3 = self._line(d2._report(official=False)[0])  # the official rows are already in
        self.assertEqual(level2, level3)
        self.assertEqual(level2, trust.RESEARCH_FIXED_LINE)
        self.assertNotIn("geçti", level2.lower())
        self.assertNotIn("price_trust(", inspect.getsource(research))



class CorrectedDsrLabelTest(unittest.TestCase):
    def _equities(self):
        import numpy as np

        idx = pd.bdate_range("2024-01-02", periods=300)
        rng = np.random.default_rng(3)
        return {f"s{i}": pd.Series(100_000 * np.cumprod(1 + 0.001 * i + rng.normal(0, 0.01, 300)), index=idx)
                for i in range(3)}

    def test_the_label_names_the_return_above_cash(self):
        from core.backtest import overfit
        from core.backtest.cash import FixedRate

        line = overfit.corrected_line(self._equities(), 18, 18, cash=FixedRate(0.40))
        self.assertTrue(line.startswith("Düzeltilmiş DSR (bilgi, B-034; nakde göre fazla getiriden; "
                                        "N = kayıtlı deneme + ızgara): "), line)
        self.assertNotIn("nakde göre", overfit.corrected_line(self._equities(), 18, 18))


if __name__ == "__main__":
    unittest.main()
