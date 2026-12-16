"""D3 / B-008 (audit 28.11.2026; DUZELTME_TALIMATI_2811 §D; K-135): monthly rebalancing in the backtest engine.

The "equal weight every month" rules (A3-H1, A4-H4, A4-H5) need every held position resized to one slot on the
first session of each month. The engine bought each position once and never resized it, so the weights drifted.
With `BacktestConfig(rebalance_monthly=True)` the engine resizes every position that can trade to an equal slot of
the equity at that open; only the difference is traded and commission + slippage apply to that amount. The option
is off by default, so existing results do not change. Synthetic prices only: no measurement.
"""

from __future__ import annotations

import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from core.backtest import engine
from core.backtest.engine import BacktestConfig, run_backtest

JANUARY = pd.bdate_range("2026-01-02", "2026-01-30")
FEBRUARY = pd.bdate_range("2026-02-02", "2026-02-27")
DAYS = JANUARY.append(FEBRUARY)
SECOND_MONTH = FEBRUARY[0]


def _frame(closes) -> pd.DataFrame:
    closes = pd.Series(closes, index=DAYS, dtype=float)
    return pd.DataFrame({"open": closes, "high": closes * 1.001, "low": closes * 0.999, "close": closes,
                         "volume": 1_000_000.0}, index=DAYS)


# A: 100 on the first two sessions (bought at the second open), then up to 200 by the end of January, then flat.
A = np.concatenate([[100.0, 100.0], np.linspace(100.0, 200.0, len(JANUARY) - 1)[1:], np.full(len(FEBRUARY), 200.0)])
FRAMES = {"A": _frame(A), "B": _frame(np.full(len(DAYS), 100.0))}


def _hold(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({"enter": True, "exit": False, "rank": 1.0}, index=df.index)


def _weights(result) -> dict[str, float]:
    """Each stock's share of the held value after the last session (prices are flat in February)."""

    last = {s: float(df["close"].iloc[-1]) for s, df in FRAMES.items()}
    value = {t.symbol: t.shares * last[t.symbol] for t in result.trades if t.exit_reason == "end"}
    total = sum(value.values())
    return {s: v / total for s, v in value.items()}


class D3MonthlyRebalanceTest(unittest.TestCase):
    def test_weights_are_equal_at_the_open_of_the_second_month(self):
        config = BacktestConfig(max_positions=2, commission=0, slippage=0, rebalance_monthly=True)
        result = run_backtest(FRAMES, _hold, config)
        weights = _weights(result)
        self.assertAlmostEqual(weights["A"], 0.5, places=9)
        self.assertAlmostEqual(weights["B"], 0.5, places=9)
        sold = [t for t in result.trades if t.exit_reason == "rebalance"]
        self.assertEqual([(t.symbol, t.exit_date) for t in sold], [("A", SECOND_MONTH)])
        self.assertAlmostEqual(sold[0].shares, 125.0)  # 500 shares worth 100 000 → 375 worth 75 000
        self.assertAlmostEqual(result.equity[SECOND_MONTH], 150_000.0)  # no cost, no value lost

    def test_without_the_option_the_weights_drift(self):
        result = run_backtest(FRAMES, _hold, BacktestConfig(max_positions=2, commission=0, slippage=0))
        weights = _weights(result)
        self.assertAlmostEqual(weights["A"], 2 / 3)
        self.assertFalse([t for t in result.trades if t.exit_reason == "rebalance"])

    def test_cost_applies_to_the_traded_amount_only(self):
        base = BacktestConfig(max_positions=2)  # commission 0.10% + slippage 0.05% a side
        cost = base.commission + base.slippage
        kept = run_backtest(FRAMES, _hold, base)
        moved = run_backtest(FRAMES, _hold, BacktestConfig(max_positions=2, rebalance_monthly=True))

        sold = next(t for t in moved.trades if t.exit_reason == "rebalance")
        first_b = next(t for t in kept.trades if t.symbol == "B").shares  # bought once, at the first open
        bought_b = next(t for t in moved.trades if t.symbol == "B" and t.exit_reason == "end").shares - first_b
        traded = sold.shares * 200.0 + bought_b * 100.0  # at the second month's open
        lost = kept.equity[SECOND_MONTH] - moved.equity[SECOND_MONTH]
        self.assertGreater(traded, 0)
        self.assertAlmostEqual(lost, cost * traded, places=6)
        self.assertLess(lost, cost * kept.equity[SECOND_MONTH])  # less than turning the whole book over once
        weights = _weights(moved)
        self.assertAlmostEqual(weights["A"], 0.5, delta=0.001)  # the buy is cut to the cash the sale left
        self.assertLessEqual(float(moved.exposure.max()), 1.0 + 1e-12)  # cash never below zero

    def test_a_position_that_cannot_be_sold_counts_at_the_open(self):
        """C is to be sold at the second month's open but is locked at the lower limit (-10%, high == low): it
        stays until the next session and counts at that open (90), so the slots of A and B are a third of the
        equity at the open: (66 666.67 + 33 333.33 + 30 000) / 3."""

        c = np.full(len(DAYS), 100.0)
        c[len(JANUARY):] = 90.0
        frames = {**FRAMES, "C": _frame(c)}
        frames["C"].loc[SECOND_MONTH, ["high", "low"]] = 90.0  # no trading range: locked at the lower limit
        leave = pd.Series(DAYS >= JANUARY[-1], index=DAYS)  # sell C, decided at January's last close
        signals = {s: _hold(df) for s, df in frames.items()}
        signals["C"] = pd.DataFrame({"enter": ~leave, "exit": leave, "rank": 1.0}, index=DAYS)
        config = BacktestConfig(max_positions=3, commission=0, slippage=0, rebalance_monthly=True)
        result = run_backtest(frames, signals, config)

        end = {t.symbol: t for t in result.trades if t.exit_reason == "end"}
        self.assertAlmostEqual(end["A"].shares * 200.0, 130_000 / 3, places=6)
        self.assertAlmostEqual(end["B"].shares * 100.0, 130_000 / 3, places=6)
        sold_c = [t for t in result.trades if t.symbol == "C"]
        self.assertEqual([(t.exit_reason, t.exit_date) for t in sold_c], [("signal", FEBRUARY[1])])

    def test_profit_of_all_trades_equals_the_equity_change(self):
        config = BacktestConfig(max_positions=2, commission=0, slippage=0, rebalance_monthly=True)
        result = run_backtest(FRAMES, _hold, config)
        profit = sum(t.shares * (t.exit_price - t.entry_price) for t in result.trades)
        self.assertAlmostEqual(profit, result.equity.iloc[-1] - config.initial_capital, places=6)


class D3CallersTest(unittest.TestCase):
    """S93 (6): 44f680e said "the K-135 measurement turns it on", but no caller does. The claim is corrected in the
    engine's documentation, not wired: H4 and H5 run only in a4, which computes nothing before 27.04.2027 (its
    budget rule), and a switch in the weekly a3/a4 runs would repeat K-135 every week (K-133 (1): one trial).

    TIP B (merkez 16.12.2026 20:52): bu uç canlıya kurulmaz; canlıdaki koruma A biçimiyle durur. On this tip only, a3's
    H1 turns the switch on, for the single official run the owner may choose in the 18.12 package."""

    def test_it_is_off_by_default_and_no_caller_turns_it_on(self):
        self.assertFalse(BacktestConfig().rebalance_monthly)
        root = Path(engine.__file__).resolve().parents[2]
        users = sorted(p.relative_to(root).as_posix() for p in root.rglob("*.py")
                       if not {"tests", ".venv", ".git"} & set(p.relative_to(root).parts)
                       and "rebalance_monthly" in p.read_text(encoding="utf-8"))
        # Merkez 16.12.2026 20:52 (B-008 / S93 (6)): phase3 carries the B-008 switch (Z52) but keeps it OFF, so no
        # caller turns it on and the weekly a3 run never repeats K-135 (K-133 (1)). Tip B is never installed.
        self.assertEqual(users, ["core/backtest/engine.py", "core/backtest/phase3.py"])
        from core.backtest import phase3

        self.assertIs(phase3.REBALANCE_MONTHLY, True)  # tip B only; never installed

    def test_the_engine_documents_that_no_caller_turns_it_on(self):
        doc = " ".join(engine.__doc__.split())
        self.assertIn("One caller turns it on: a3's H1", doc)
        self.assertIn("tip A keeps it off", doc)


if __name__ == "__main__":
    unittest.main()
