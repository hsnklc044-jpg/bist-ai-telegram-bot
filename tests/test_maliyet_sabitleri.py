"""merkez (05.12.2026, K-118): the cost assumptions are one set, pinned by value.

BacktestConfig's defaults (core/backtest/engine.py) are the constants of core/config/trading.py that the paper account
and the S5 threshold (core/reports/s4_decision.ROUND_TRIP_COST) use: commission 0.10% and slippage 0.05%, each per
side. A cost assumption is a measurement parameter: changing it is the owner's or merkez's call, never a code edit, and
this test then fails on purpose. Test only; nothing is computed on data."""

from __future__ import annotations

import unittest

from core.backtest.engine import BacktestConfig
from core.config import trading


class CostConstantsTest(unittest.TestCase):
    def test_the_engine_defaults_are_the_trading_constants(self):
        config = BacktestConfig()
        self.assertEqual((config.commission, config.slippage), (trading.COMMISSION, trading.SLIPPAGE))

    def test_by_value_per_side(self):
        self.assertEqual((trading.COMMISSION, trading.SLIPPAGE), (0.001, 0.0005))
        config = BacktestConfig()
        self.assertEqual((config.commission, config.slippage), (0.001, 0.0005))


if __name__ == "__main__":
    unittest.main()
