"""K-134 scope (merkez 15.12 23:59, the coordinator checked DECISIONS.md K-134): "Sharpe, DSR ve walk-forward seçimi
için nakde göre fazla getiri ek satırdır; resmî değer değişmez (K-133 madde 4)". Only the corrected DSR is measured
above cash (KARARLAR 28 (8), Z21 question 8). So with a cash model:

- the official "sharpe" (table, history.csv) and the walk-forward choice stay on the raw return;
- the Sharpe above cash is an extra key and an extra report line;
- the old overfit line (report_line) is the same with or without cash; the corrected DSR line is above cash;
- the walk-forward choice above cash is an extra line (merkez 16.12.2026, Y4; it used to say 'üretilmedi').
"""

import unittest
from unittest import mock

import numpy as np
import pandas as pd

from core.backtest.cash import FixedRate
from core.backtest.engine import BacktestConfig, compute_metrics, run_backtest
from core.backtest.walkforward import walk_forward
from tests import test_z66_nakit_eksik_gun as z66_4

CASH = FixedRate(0.45)


def _curve(seed=0, n=300):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2024-01-01", periods=n)
    return pd.Series(100_000 * np.cumprod(1 + rng.normal(0.0012, 0.012, n)), index=idx)


class OfficialSharpeIsRawTest(unittest.TestCase):
    def test_sharpe_and_sortino_do_not_change_with_cash(self):
        eq = _curve()
        raw, with_cash = compute_metrics(eq), compute_metrics(eq, cash=CASH)
        self.assertAlmostEqual(with_cash["sharpe"], raw["sharpe"], places=12)
        self.assertAlmostEqual(with_cash["sortino"], raw["sortino"], places=12)

    def test_the_sharpe_above_cash_is_an_extra_key(self):
        eq = _curve()
        m = compute_metrics(eq, cash=CASH)
        self.assertLess(m["sharpe_excess"], m["sharpe"])
        self.assertIn("sortino_excess", m)
        self.assertNotIn("sharpe_excess", compute_metrics(eq))


class WalkForwardChoiceIsRawTest(unittest.TestCase):
    """Cash interest stays inside the curve (K-134 'Veri'), so curves with and without --cash differ; what must hold is
    that nothing is subtracted: each step's choice is the raw Sharpe of its own training curve."""

    def test_choice_is_the_raw_sharpe_of_the_training_curve(self):
        frames = z66_4._frames()
        days = frames["S0"].index
        grid = [{"fast": 3}, {"fast": 8}, {"fast": 15}]
        config = BacktestConfig(cash=CASH)
        result = walk_forward(frames, z66_4._build(frames), grid, config, start=days[250].strftime("%Y-%m-%d"),
                              train_months=6, test_months=3, positions_key=None)
        build = z66_4._build(frames)
        self.assertGreater(len(result.steps), 2)
        for step in result.steps:
            end = step.test_start - pd.Timedelta(days=1)
            runs = [run_backtest(frames, build(p), config, start=step.train_start, end=end) for p in grid]
            raw = [compute_metrics(r.equity, r.trades)["sharpe"] for r in runs]
            best = int(np.argmax(raw))
            self.assertEqual(step.params, grid[best])
            self.assertAlmostEqual(step.train_sharpe, raw[best], places=12)
            self.assertNotAlmostEqual(step.train_sharpe, runs[best].metrics["sharpe_excess"], places=6)


class ResearchReportK134Test(unittest.TestCase):
    def _report(self, cash, records=None):
        return z66_4.ResearchReportWithCashTest._report(self, cash, records)

    def test_history_sharpe_is_raw(self):
        records = []
        text = self._report(CASH, records)
        line = next(ln for ln in text.splitlines() if ln.startswith("Nakde göre fazla getiriden Sharpe"))
        excess = {}
        for part in line.split(": ", 1)[1].split(" · "):
            name, value = part.rsplit(" ", 1)
            excess[name] = float(value)
        checked = 0
        for r in records:
            if r["strategy"] in excess and r["sharpe"] is not None:
                self.assertGreater(r["sharpe"], excess[r["strategy"]])
                checked += 1
        self.assertGreater(checked, 3)

    def test_old_overfit_line_is_called_without_cash_and_the_corrected_one_with_it(self):
        from core.backtest import overfit

        calls = {}

        def spy(name, original):
            def f(*a, **k):
                calls[name] = k.get("cash")
                return original(*a, **k)
            return f

        with mock.patch.object(overfit, "report_line", spy("old", overfit.report_line)), \
                mock.patch.object(overfit, "corrected_line", spy("corrected", overfit.corrected_line)):
            self._report(CASH)
        self.assertIsNone(calls["old"])
        self.assertIs(calls["corrected"], CASH)

    def test_extra_lines_only_with_cash(self):
        text_cash = self._report(CASH)
        text_plain = self._report(None)
        self.assertIn("Nakde göre fazla getiriden Sharpe (ek satır, K-134", text_cash)
        self.assertIn("Nakit üstü walk-forward seçimi (ek satır, K-134", text_cash)  # merkez 16.12.2026, Y4
        self.assertNotIn("Nakde göre fazla getiriden Sharpe (ek satır", text_plain)
        self.assertNotIn("Nakit üstü walk-forward seçimi", text_plain)


if __name__ == "__main__":
    unittest.main()
