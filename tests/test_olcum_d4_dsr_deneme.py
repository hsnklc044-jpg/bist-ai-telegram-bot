"""D4 / B-034 (audit 28.11.2026; DUZELTME_TALIMATI_2811 §D; K-137): the Deflated Sharpe Ratio's N is the registered
number of real trials plus the parameter grid, not the number of strategies in the research table (6).

A larger N raises the Sharpe ratio that luck alone would give the best of N tries, so on the same data
DSR(N=31) < DSR(N=6): with N=6 the DSR was too high. Which registered number to use is the owner's pre-registration
decision; the code takes it only as an explicit parameter (research --registered-trials) and adds the grid size
(len(research.GRID)). The K-81 line stays as it was; the corrected DSR is an extra line (K-137).
Synthetic returns only: no measurement.
"""

from __future__ import annotations

import re
import unittest
from unittest import mock

import numpy as np
import pandas as pd

from core.backtest import overfit, research


def _matrix(strategies: int = 6, days: int = 750, seed: int = 3) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    data = rng.normal(0.0, 0.01, (days, strategies))
    data[:, 0] += 0.0008  # one strategy with an edge, the others noise
    return pd.DataFrame(data, index=pd.bdate_range("2023-08-01", periods=days),
                        columns=[f"S{i}" for i in range(strategies)])


class D4TrialCountTest(unittest.TestCase):
    def test_on_the_same_data_dsr_with_31_trials_is_below_dsr_with_6(self):
        m = _matrix()
        best6, dsr6, n6 = overfit.deflated_sharpe(m, trials=6)
        best31, dsr31, n31 = overfit.deflated_sharpe(m, trials=31)
        self.assertEqual((n6, n31), (6, 31))
        self.assertEqual(best6, best31)
        self.assertLess(dsr31, dsr6)

    def test_without_trials_n_is_the_number_of_strategies(self):  # the K-81 line does not change
        m = _matrix()
        self.assertEqual(overfit.deflated_sharpe(m), overfit.deflated_sharpe(m, trials=6))

    def test_fewer_trials_than_strategies_is_refused(self):
        with self.assertRaises(ValueError):
            overfit.deflated_sharpe(_matrix(), trials=5)

    def test_n_is_the_registered_trials_plus_the_grid(self):
        self.assertEqual(overfit.trial_count(13, 18), 31)
        for bad in ((0, 18), (-1, 18), (13, -1), (None, 18), (13.0, 18), (True, 18)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                overfit.trial_count(*bad)

    def test_the_grid_is_the_research_walk_forward_grid(self):
        self.assertEqual(len(research.GRID), 18)  # 3 lookbacks x 3 portfolio sizes x regime on/off


class D4ResearchReportTest(unittest.TestCase):
    def _report(self, registered):
        from core.market import store
        from core.market.universe import BENCHMARK
        from tests.helpers import offline_market

        symbols = [f"R{i}.IS" for i in range(8)]
        grid = [dict(lookback=63, top_n=3, regime=False), dict(lookback=126, top_n=3, regime=False)]
        with offline_market(), mock.patch("core.backtest.run.load_universe", return_value=symbols), \
                mock.patch("core.market.membership.ever_members", return_value=symbols), \
                mock.patch("core.market.membership.membership_panel",
                           side_effect=lambda index, names, **_: pd.DataFrame(True, index=index, columns=names)), \
                mock.patch.object(research, "GRID", grid):
            store.update([BENCHMARK, *symbols])
            return research.research_report(start="2025-06-01", positions=3, registered_trials=registered)

    def test_the_report_uses_registered_trials_plus_the_grid(self):
        text = self._report(13)
        old = re.search(r"DSR %(\d+) \(6 strateji\)", text)
        new = re.search(r"Düzeltilmiş DSR .*N = 13 \+ 2 = 15 · en yüksek Sharpe .* · DSR %(\d+)", text)
        self.assertIsNotNone(old, "the K-81 line changed")
        self.assertIsNotNone(new, "no corrected DSR line with N = registered + grid")
        self.assertLessEqual(int(new.group(1)), int(old.group(1)))

    def test_without_the_registered_number_the_corrected_dsr_is_not_computed(self):
        text = self._report(None)
        self.assertIn("Düzeltilmiş DSR", text)
        self.assertIn("kayıtlı deneme sayısı verilmedi", text)
        self.assertRegex(text, r"DSR %\d+ \(6 strateji\)")

    def test_a_wrong_registered_number_is_refused_before_any_price_is_loaded(self):
        class Loaded(Exception):
            pass

        with mock.patch.object(research, "_universe", side_effect=Loaded):
            for bad in (0, -3):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    research.research_report(registered_trials=bad)

    def test_the_number_comes_only_from_the_command_line(self):
        for argv, expected in ((["--registered-trials", "13"], 13), ([], None)):
            with self.subTest(argv=argv), mock.patch.object(research, "research_report", return_value="") as report:
                research.main(argv)
            self.assertEqual(report.call_args.kwargs["registered_trials"], expected)


if __name__ == "__main__":
    unittest.main()
