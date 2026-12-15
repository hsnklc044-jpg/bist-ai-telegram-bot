"""D4 / B-034 (audit 28.11.2026; DUZELTME_TALIMATI_2811 §D; K-137): the Deflated Sharpe Ratio's N is the registered
number of real trials plus the parameter grid, not the number of strategies in the research table (6).

A larger N raises the Sharpe ratio that luck alone would give the best of N tries, so on the same data
DSR(N=31) < DSR(N=6): with N=6 the DSR was too high. The registered number is counted by code from the experiment
registry (core.research.experiments.trial_count, data/deneyler: append-only, hash-chained) after its integrity check;
it is never typed in, so it cannot be chosen after a result is seen (K-137; S93 (1)). The grid size
(len(research.GRID)) is added. The K-81 line stays as it was; the corrected DSR is an extra line (K-137).
S103 (merkez 03.12.2026): the registry must be the one docs/KAYITLI_DENEMELER.md builds, so the registered number is
14 (K-93 (4), K-133 (5)) or none; tests/test_s103_kayitli_denemeler.py covers the list, the head and re-measurements.
Synthetic returns and a temporary registry only: no measurement.
"""

from __future__ import annotations

import contextlib
import inspect
import io
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from core.backtest import overfit, research
from core.research import experiments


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


class _Registry(unittest.TestCase):
    """A temporary experiment registry in place of data/deneyler (experiments.ROOT is read when the report runs)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "deneyler"
        patcher = mock.patch.object(experiments, "ROOT", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)

    def runs(self, n: int, name: str = "h1-ornek") -> None:
        experiments.register(name, {"soru": "sentetik"}, "test", "sha256:00", {}, root=self.root)
        for i in range(n):
            experiments.record_result(name, {"i": i}, root=self.root)


class D4RegisteredTrialsTest(_Registry):
    def test_the_registered_trials_are_the_listed_ones_in_the_registry(self):
        # S103 (merkez 03.12.2026): not every run in the registry but the 14 listed trials (K-93 (4), K-133 (5)),
        # docs/KAYITLI_DENEMELER.md; tests/test_s103_kayitli_denemeler.py has the rest
        from core.research import kayitli_denemeler

        kayitli_denemeler.install(self.root)
        n, _ = research.registered_trials()
        self.assertEqual(n, 18)  # 14 + 4 /tara templates (KARARLAR 28)
        self.assertEqual(n, experiments.trial_count(root=self.root))
        self.runs(3, "h2-ornek")  # three more runs of an unlisted experiment: no N, not 17
        self.assertEqual(research.registered_trials()[0], None)

    def test_an_empty_or_missing_registry_counts_nothing(self):
        n, why = research.registered_trials()
        self.assertIsNone(n)
        self.assertIn("deney kaydında deneme yok", why)
        self.assertFalse(self.root.exists(), "reading the registry created it")

    def test_a_registry_that_fails_its_integrity_check_is_not_counted(self):
        self.runs(13)
        (self.root / "h1-ornek" / "sonuc_0001.json").write_text("{}\n", encoding="utf-8")  # changed afterwards
        n, why = research.registered_trials()
        self.assertIsNone(n)
        self.assertIn("deney kaydı doğrulanamadı", why)

    def test_n_cannot_be_given_by_hand(self):
        self.assertNotIn("registered_trials", inspect.signature(research.research_report).parameters)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            research.main(["--registered-trials", "13"])


class D4ResearchReportTest(_Registry):
    def _report(self):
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
            return research.research_report(start="2025-06-01", positions=3)

    def test_the_report_counts_n_from_the_registry_plus_the_grid(self):
        from core.research import kayitli_denemeler

        kayitli_denemeler.install(self.root)  # S103: the 14 listed trials
        text = self._report()
        old = re.search(r"DSR %(\d+) \(6 strateji\)", text)
        new = re.search(r"Düzeltilmiş DSR .*N = 18 \(deney kaydı\) \+ 2 = 20 · en yüksek Sharpe .* · DSR %(\d+)", text)
        self.assertIsNotNone(old, "the K-81 line changed")
        self.assertIsNotNone(new, "no corrected DSR line with N = registry count + grid")
        self.assertLessEqual(int(new.group(1)), int(old.group(1)))

    def test_without_registered_trials_the_corrected_dsr_is_not_computed(self):
        text = self._report()
        self.assertIn("Düzeltilmiş DSR", text)
        self.assertIn("hesaplanmadı, deney kaydında deneme yok", text)
        self.assertRegex(text, r"DSR %\d+ \(6 strateji\)")


if __name__ == "__main__":
    unittest.main()
