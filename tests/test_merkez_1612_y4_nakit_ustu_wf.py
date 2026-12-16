"""Merkez 16.12.2026, Y4: K-134 names the walk-forward choice above cash as an extra line ("Sharpe, DSR ve
walk-forward seçimi için nakde göre fazla getiri ek satırdır; resmî değer değişmez"). The report used to say it was
not produced. Now, with a cash model, a second walk-forward is run whose choice is the training curve's
sharpe_excess, and its test results stand on the extra line. The official walk-forward (table row, history.csv, the
step lines, N) keeps the raw Sharpe choice (K-134, 034c518)."""

from __future__ import annotations

import inspect
import unittest

import numpy as np
import pandas as pd

from core.backtest import research
from core.backtest.cash import FixedRate
from core.backtest.engine import BacktestConfig, run_backtest
from core.backtest.walkforward import walk_forward
from tests import test_z66_nakit_eksik_gun as z66

CASH = FixedRate(0.45)


class SelectKeyTest(unittest.TestCase):
    def test_choice_above_cash_is_the_best_training_sharpe_excess(self):
        frames = z66._frames()
        days = frames["S0"].index
        grid = [{"fast": 3}, {"fast": 8}, {"fast": 15}]
        config = BacktestConfig(cash=CASH)
        build = z66._build(frames)
        result = walk_forward(frames, build, grid, config, start=days[250].strftime("%Y-%m-%d"),
                              train_months=6, test_months=3, positions_key=None, select="sharpe_excess")
        self.assertGreater(len(result.steps), 2)
        for step in result.steps:
            end = step.test_start - pd.Timedelta(days=1)
            scores = [run_backtest(frames, build(p), config, start=step.train_start, end=end).metrics["sharpe_excess"]
                      for p in grid]
            best = int(np.argmax(scores))
            self.assertEqual(step.params, grid[best])
            self.assertAlmostEqual(step.train_sharpe, scores[best], places=12)

    def test_the_default_choice_stays_raw(self):
        self.assertEqual(inspect.signature(walk_forward).parameters["select"].default, "sharpe")


class ReportExtraLineTest(unittest.TestCase):
    def test_the_extra_line_carries_the_test_results(self):
        records: list[dict] = []
        text = z66.ResearchReportWithCashTest._report(None, CASH, records)
        self.assertNotIn("üretilmedi", text)
        line = next(ln for ln in text.splitlines() if ln.startswith("Nakit üstü walk-forward seçimi (ek satır"))
        self.assertRegex(line, r"test toplam [+-]\d+\.\d% · yıllık [+-]\d+\.\d% · nakde göre Sharpe -?\d+\.\d\d")
        steps = [ln for ln in text.splitlines() if ln.startswith("    ") and "eğitim nakit üstü Sharpe" in ln]
        self.assertTrue(steps)
        # the official rows are the raw choice: one walk-forward row in the table and history
        self.assertEqual(sum(r["strategy"] == "Momentum walk-forward (test dönemleri)" for r in records), 1)

    def test_no_extra_walk_forward_without_cash(self):
        text = z66.ResearchReportWithCashTest._report(None, None)
        self.assertNotIn("Nakit üstü walk-forward", text)

    def test_the_official_walk_forward_is_called_without_select(self):
        src = inspect.getsource(research.research_report)
        self.assertEqual(src.count('select="sharpe_excess"'), 1)


if __name__ == "__main__":
    unittest.main()
