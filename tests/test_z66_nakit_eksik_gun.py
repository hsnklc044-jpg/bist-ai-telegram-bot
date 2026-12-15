"""Z66 (4) and merkez's second look (15.12.2026, point 2): days without cash data are counted per walk-forward step
(training and test window apart), in the walk-forward total and in the research report; the report also states
how many walk-forward borders the window has (each border liquidates, Z66 (3))."""

import contextlib
import unittest
from unittest import mock

import numpy as np
import pandas as pd

from core.backtest import research
from core.backtest.cash import RateSeries
from core.backtest.engine import BacktestConfig
from core.backtest.walkforward import walk_forward
from tests.test_holdout_kesimi_ucdan_uca import SYMBOLS, _market, _official


def _frames(n_days=700, seed=5):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2022-01-03", periods=n_days)
    out = {}
    for k in range(5):
        close = 50 * np.exp(np.cumsum(rng.normal(0.0004, 0.02, n_days)))
        out[f"S{k}"] = pd.DataFrame({"open": close, "high": close * 1.01, "low": close * 0.99, "close": close,
                                     "volume": 1e6}, index=idx)
    return out


def _build(frames):
    def build(params):
        sig = {}
        for s, df in frames.items():
            fast = df["close"].rolling(params["fast"]).mean()
            slow = df["close"].rolling(20).mean()
            sig[s] = pd.DataFrame({"enter": fast > slow, "exit": fast < slow, "rank": (fast / slow).fillna(0)},
                                  index=df.index)
        return sig
    return build


class WalkForwardStepCountsTest(unittest.TestCase):
    def test_missing_cash_days_per_step_and_in_total(self):
        frames = _frames()
        days = frames["S0"].index
        cash_from = days[420]  # the rate series starts inside the walk-forward window
        cash = RateSeries(pd.Series([0.40], index=[cash_from]), name="test")
        config = BacktestConfig(cash=cash)
        result = walk_forward(frames, _build(frames), [{"fast": 3}, {"fast": 8}], config,
                              start=days[250].strftime("%Y-%m-%d"), train_months=6, test_months=3,
                              positions_key=None)
        steps = result.steps
        self.assertGreater(len(steps), 2)
        self.assertGreater(steps[0].cash_missing_days, 0)
        self.assertGreater(steps[0].train_cash_missing_days, 0)
        self.assertEqual(steps[-1].cash_missing_days, 0)  # the last test window lies after cash_from
        self.assertEqual(result.metrics["cash_missing_days"], sum(s.cash_missing_days for s in steps))
        self.assertEqual(result.metrics["walk_forward_borders"], len(steps) - 1)

    def test_without_cash_model_nothing_is_counted(self):
        frames = _frames()
        days = frames["S0"].index
        result = walk_forward(frames, _build(frames), [{"fast": 3}], BacktestConfig(),
                              start=days[250].strftime("%Y-%m-%d"), train_months=6, test_months=3,
                              positions_key=None)
        self.assertTrue(all(s.cash_missing_days == 0 and s.train_cash_missing_days == 0 for s in result.steps))
        self.assertNotIn("cash_missing_days", result.metrics)


class ResearchReportWithCashTest(unittest.TestCase):
    """End to end: research_report with a cash model that starts late (like the policy rate on 23.06.2023)."""

    def _report(self, cash, records=None):
        frames = _market("a")
        _official("a")
        with contextlib.ExitStack() as stack:
            for target, kwargs in (
                ("core.market.store.read", {"side_effect": lambda symbol, *a, **k: frames[symbol].copy()}),
                ("core.market.store.symbols", {"return_value": sorted(frames)}),
                ("core.market.quality.clean", {"side_effect": lambda df, symbol: df}),
                ("core.market.quality.drop_open_candle", {"side_effect": lambda df: df}),
                ("core.backtest.run.clean", {"side_effect": lambda df, symbol: df}),
                ("core.backtest.run.drop_open_candle", {"side_effect": lambda df: df}),
                ("core.backtest.run.load_universe", {"return_value": list(SYMBOLS)}),
                ("core.market.membership.ever_members", {"return_value": list(SYMBOLS)}),
                ("core.market.membership.membership_panel",
                 {"side_effect": lambda index, names, **_: pd.DataFrame(True, index=index, columns=names)}),
            ):
                stack.enter_context(mock.patch(target, **kwargs))
            stack.enter_context(mock.patch.object(research, "GRID", [dict(lookback=126, top_n=3, regime=False)]))
            return research.research_report(start="2025-06-01", positions=3, cash=cash, records=records)

    def test_each_step_and_the_borders_are_reported(self):
        cash = RateSeries(pd.Series([0.40], index=[pd.Timestamp("2025-09-01")]), name="test")
        text = self._report(cash)
        step_lines = [ln for ln in text.splitlines() if ln.startswith("  ") and "eğitim Sharpe" in ln]
        self.assertTrue(step_lines)
        for ln in step_lines:
            self.assertIn("nakit verisi eksik gün: eğitim ", ln)
        self.assertIn("Walk-forward sınırı ", text)

    def test_without_cash_the_steps_carry_no_cash_count(self):
        text = self._report(None)
        self.assertNotIn("nakit verisi eksik gün: eğitim ", text)
        self.assertIn("Walk-forward sınırı ", text)


if __name__ == "__main__":
    unittest.main()
