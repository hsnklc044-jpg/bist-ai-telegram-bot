"""Z66 (3): accounting invariants of the backtest engine (merkez's K-134 code-path review, 15.12.2026).

- profit = equity change: the final equity equals the starting capital plus the profit of every trade,
  including the positions still open at the last close (they are booked with the exit cost);
- both sides pay commission and slippage;
- cash never goes below zero (exposure = invested / equity stays within [0, 1]);
- no look-ahead: data after day t does not change the equity curve before day t.
"""

import unittest

import numpy as np
import pandas as pd

from core.backtest.engine import BacktestConfig, run_backtest
from core.backtest.walkforward import walk_forward


def _frame(closes, opens=None, start="2024-01-01"):
    idx = pd.bdate_range(start, periods=len(closes))
    closes = np.asarray(closes, dtype=float)
    opens = closes if opens is None else np.asarray(opens, dtype=float)
    return pd.DataFrame(
        {"open": opens, "high": np.maximum(opens, closes) * 1.01, "low": np.minimum(opens, closes) * 0.99,
         "close": closes, "volume": 1_000_000.0},
        index=idx,
    )


def _signals(frame, enter_days=(), exit_days=()):
    sig = pd.DataFrame({"enter": False, "exit": False, "rank": 1.0}, index=frame.index)
    for d in enter_days:
        sig.iloc[d, 0] = True
    for d in exit_days:
        sig.iloc[d, 1] = True
    return sig


def _trade_profit(trades):
    return sum(t.shares * (t.exit_price - t.entry_price) for t in trades)


def _random_market(seed, n_symbols=6, n_days=300):
    rng = np.random.default_rng(seed)
    frames = {}
    for k in range(n_symbols):
        steps = rng.normal(0.0004, 0.02, n_days)
        closes = 50 * np.exp(np.cumsum(steps))
        opens = closes * np.exp(rng.normal(0, 0.005, n_days))
        frames[f"S{k}"] = _frame(closes, opens)
    return frames


def _momentum(df):
    return _momentum_with(df, 5)


def _momentum_with(df, window):
    fast = df["close"].rolling(window).mean()
    slow = df["close"].rolling(20).mean()
    return pd.DataFrame({"enter": fast > slow, "exit": fast < slow, "rank": (fast / slow).fillna(0)}, index=df.index)


class ProfitEqualsEquityChangeTest(unittest.TestCase):
    def test_position_open_at_the_end_is_booked_with_its_exit_cost(self):
        frame = _frame([100.0] * 10)
        config = BacktestConfig()
        result = run_backtest({"A": frame}, {"A": _signals(frame, enter_days=[0])}, config)
        self.assertEqual([t.exit_reason for t in result.trades], ["end"])
        change = result.equity.iloc[-1] - config.initial_capital
        self.assertAlmostEqual(change, _trade_profit(result.trades), places=6)

    def test_closed_trades_only(self):
        frame = _frame([100, 101, 103, 102, 104, 106, 105, 107, 108, 109])
        config = BacktestConfig()
        result = run_backtest({"A": frame}, {"A": _signals(frame, enter_days=[0], exit_days=[5])}, config)
        self.assertEqual([t.exit_reason for t in result.trades], ["signal"])
        change = result.equity.iloc[-1] - config.initial_capital
        self.assertAlmostEqual(change, _trade_profit(result.trades), places=6)

    def test_random_markets_with_stops_and_rebalancing(self):
        for seed in range(5):
            for config in (BacktestConfig(), BacktestConfig(atr_stop=2.0, max_holding_days=30),
                           BacktestConfig(rebalance_monthly=True, max_positions=3),
                           BacktestConfig(commission=0.0, slippage=0.0)):
                with self.subTest(seed=seed, config=config):
                    result = run_backtest(_random_market(seed), _momentum, config)
                    change = result.equity.iloc[-1] - config.initial_capital
                    self.assertAlmostEqual(change, _trade_profit(result.trades), delta=1e-6 * config.initial_capital)


class WalkForwardPiecesTest(unittest.TestCase):
    """Merkez 15.12 (a): every test piece ends liquidated; the next piece starts from that value and pays its
    entries again, so the stitched curve has no double count and no cost-free carry-over at a piece border."""

    FRAMES = _random_market(3, n_days=700)

    @staticmethod
    def _build(params):
        return {s: _momentum_with(df, params["fast"]) for s, df in WalkForwardPiecesTest.FRAMES.items()}

    def test_profit_equals_equity_change_across_pieces(self):
        start = self.FRAMES["S0"].index[300].strftime("%Y-%m-%d")
        for config in (BacktestConfig(), BacktestConfig(commission=0.0, slippage=0.0)):
            with self.subTest(config=config):
                result = walk_forward(self.FRAMES, self._build, [{"fast": 3}, {"fast": 8}], config, start=start,
                                      train_months=6, test_months=3, positions_key=None)
                self.assertGreater(len(result.steps), 2)
                capital, profit, open_at_border = config.initial_capital, 0.0, 0
                for step in result.steps:
                    piece = run_backtest(self.FRAMES, self._build(step.params),
                                         BacktestConfig(**{**config.__dict__, "initial_capital": capital}),
                                         start=step.test_start, end=step.test_end)
                    pd.testing.assert_series_equal(piece.equity, result.equity.loc[piece.equity.index],
                                                   check_names=False, check_freq=False)
                    piece_profit = _trade_profit(piece.trades)
                    self.assertAlmostEqual(piece.equity.iloc[-1] - capital, piece_profit, delta=1e-6 * capital)
                    open_at_border += sum(t.exit_reason == "end" for t in piece.trades)
                    profit += piece_profit
                    capital = float(piece.equity.iloc[-1])
                self.assertGreater(open_at_border, 0)  # the border case is really exercised
                self.assertAlmostEqual(result.equity.iloc[-1] - config.initial_capital, profit,
                                       delta=1e-6 * config.initial_capital)


class CostsTest(unittest.TestCase):
    def test_both_sides_pay_commission_and_slippage(self):
        frame = _frame([100.0] * 6)
        config = BacktestConfig(commission=0.002, slippage=0.001)
        result = run_backtest({"A": frame}, {"A": _signals(frame, enter_days=[0], exit_days=[2])}, config)
        (trade,) = result.trades
        cost = config.commission + config.slippage
        self.assertAlmostEqual(trade.entry_price, 100 * (1 + cost))
        self.assertAlmostEqual(trade.exit_price, 100 * (1 - cost))
        self.assertAlmostEqual(result.equity.iloc[-1] / config.initial_capital - 1,
                               (1 / config.max_positions) * ((1 - cost) / (1 + cost) - 1), places=9)


class CashNeverNegativeTest(unittest.TestCase):
    def test_exposure_stays_between_zero_and_one(self):
        for seed in range(5):
            for config in (BacktestConfig(max_positions=2), BacktestConfig(rebalance_monthly=True, max_positions=3),
                           BacktestConfig(atr_stop=1.5)):
                with self.subTest(seed=seed, config=config):
                    result = run_backtest(_random_market(seed), _momentum, config)
                    self.assertGreaterEqual(result.exposure.min(), -1e-12)
                    self.assertLessEqual(result.exposure.max(), 1 + 1e-12)
                    self.assertTrue((result.equity > 0).all())


class NoLookAheadTest(unittest.TestCase):
    def test_future_data_does_not_change_the_past_curve(self):
        frames = _random_market(7)
        cut = 200
        changed = {}
        for s, df in frames.items():
            df = df.copy()
            df.iloc[cut:, :4] = df.iloc[cut:, :4] * 3.0  # a very different future
            changed[s] = df
        for config in (BacktestConfig(), BacktestConfig(atr_stop=2.0), BacktestConfig(rebalance_monthly=True)):
            with self.subTest(config=config):
                a = run_backtest(frames, _momentum, config).equity
                b = run_backtest(changed, _momentum, config).equity
                day = a.index[cut - 1]
                pd.testing.assert_series_equal(a.loc[:day], b.loc[:day])


if __name__ == "__main__":
    unittest.main()
