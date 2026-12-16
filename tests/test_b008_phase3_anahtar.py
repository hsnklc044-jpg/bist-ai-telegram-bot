"""Z52 (merkez Z48 kararı (a) koşul 1, 10.12.2026): H1'in motoru için aylık eşit ağırlık anahtarı.

Ön kayıt 'her ay eşit ağırlık' der (B-008, K-135). Anahtar phase3'te bir parametredir, varsayılanı KAPALI
(A ucu). B ucu yalnız varsayılanı açan tek commit olur; hangi ucun hüküm sayılacağı sahibindir (18.12 paketi).
"""

import unittest
from unittest import mock

import numpy as np
import pandas as pd

from core.backtest import phase3
from core.backtest.engine import BacktestConfig, run_backtest
from core.backtest.reliability import contribution
from tests.test_phase3 import _frame, market


class SwitchDefaultTest(unittest.TestCase):
    def test_the_switch_exists_and_is_off_by_default(self):
        self.assertIs(phase3.REBALANCE_MONTHLY, False)

    def test_evaluate_passes_the_default_to_every_engine_run(self):
        frames, bench, eligible = market(-0.0005)
        seen = []
        real = phase3.run_backtest

        def spy(frames_, signals, config, **kw):
            seen.append(config.rebalance_monthly)
            return real(frames_, signals, config, **kw)

        with mock.patch.object(phase3, "run_backtest", spy):
            phase3.evaluate(frames, bench, eligible)
        self.assertEqual(len(seen), 3)  # two starts and the run without the five best stocks
        self.assertEqual(set(seen), {False})

    def test_evaluate_passes_the_switch_when_turned_on(self):
        frames, bench, eligible = market(-0.0005)
        seen = []
        real = phase3.run_backtest

        def spy(frames_, signals, config, **kw):
            seen.append(config.rebalance_monthly)
            return real(frames_, signals, config, **kw)

        with mock.patch.object(phase3, "run_backtest", spy):
            phase3.evaluate(frames, bench, eligible, rebalance_monthly=True)
        self.assertEqual(set(seen), {True})

    def test_judge_h1_passes_the_module_switch_to_both_universes(self):
        """Merkez 16.12 20:35 (tip A note): both calls are counted, the D1 universe and the original one."""

        calls = []

        def fake_evaluate(frames, bench, eligible, seed=0, rebalance_monthly="missing"):
            calls.append(rebalance_monthly)
            return "result"

        for value in (False, True):
            calls.clear()
            with mock.patch.object(phase3, "REBALANCE_MONTHLY", value), \
                    mock.patch.object(phase3, "_universe", return_value=({}, None, None)), \
                    mock.patch.object(phase3, "evaluate", fake_evaluate), \
                    mock.patch.object(phase3, "report", return_value=""), \
                    mock.patch.object(phase3, "extra_report", return_value=""), \
                    mock.patch.object(phase3, "records", return_value=[]):
                phase3.judge_h1(None)
            with self.subTest(switch=value):
                self.assertEqual(calls, [value, value])


class RebalanceSlicesTest(unittest.TestCase):
    """Merkez 16.12 20:35 (tip B k2): with the switch on, rebalance sales become 'rebalance' slices and top-ups
    average the entry price. contribution() (the 'without the 5 best stocks' choice) must still give each stock
    its own profit, and the H1 verdict uses no trade count or win rate."""

    def test_contribution_gives_each_stock_its_own_profit(self):
        index = pd.bdate_range("2024-01-02", "2024-12-31")
        flat = pd.Series(100.0, index=index)
        rising = pd.Series(100.0 * np.exp(np.linspace(0, 0.5, len(index))), index=index)
        frames = {"FLAT": _frame(flat), "RISE": _frame(rising)}
        signals = {s: pd.DataFrame({"enter": [True] + [False] * (len(index) - 1), "exit": False, "rank": 1.0},
                                   index=index) for s in frames}
        config = BacktestConfig(max_positions=2, commission=0.0, slippage=0.0, rebalance_monthly=True)
        result = run_backtest(frames, signals, config)
        slices = [t for t in result.trades if t.exit_reason == "rebalance"]
        self.assertTrue(any(t.symbol == "RISE" for t in slices))  # RISE was trimmed: the path really ran
        pnl = contribution(result.trades)
        self.assertAlmostEqual(pnl["FLAT"], 0.0, places=6)  # topped up at an unchanged price: no profit
        self.assertAlmostEqual(pnl.sum(), result.equity.iloc[-1] - config.initial_capital, places=6)
        self.assertGreater(pnl["RISE"], 0.0)

    def test_the_h1_gates_use_no_trade_count_or_win_rate(self):
        frames, bench, eligible = market(-0.0005)
        result = phase3.evaluate(frames, bench, eligible, rebalance_monthly=True)
        self.assertEqual(set(result["gates"]), {"primary", "both_starts", "without_best", "drawdown"})


if __name__ == "__main__":
    unittest.main()
