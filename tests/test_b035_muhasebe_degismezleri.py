"""B-035 (denetim 28.11.2026) / K-135: accounting invariants of the backtest engine.

Until now `tests/golden.py` only pinned results (regression); nothing said that the engine's books add up.
K-135 (pre-registration) states that the measurement is not run if one of these invariants fails, so they
are written first. Synthetic data only, no network, no research data, no strategy result is computed.

The invariants use the engine's public output only (equity, trades, exposure):

1. A buy and a sell at a flat price cost exactly two sides (commission + slippage each), not one, not three.
2. Capital is split into equal slots and nothing is bought beyond the capital (no leverage).
3. Cash never goes negative: exposure (invested / equity) stays within 0..1.
4. Books add up: final equity - initial capital = sum of trade profits (+ the liquidation cost of positions
   still open at the end, which the curve does not pay: B-056).

Test 4b pins the CURRENT behaviour of B-056 (the curve is marked at the last close, the trade list pays the
exit cost). K-135 changes this on purpose; that change must update test 4b in the same commit.
"""

import unittest

import pandas as pd

from core.backtest.engine import BacktestConfig, run_backtest
from tests.helpers import make_ohlcv

COST = BacktestConfig().commission + BacktestConfig().slippage  # one side


def flat_frame(days=12, price=100.0):
    index = pd.bdate_range(start="2026-03-02", periods=days)
    return pd.DataFrame(
        {"open": price, "high": price * 1.001, "low": price * 0.999, "close": price, "volume": 1_000.0},
        index=index,
    )


def on_days(enter_day=None, exit_day=None, rank=1.0):
    def rule(df):
        enter = pd.Series(False, index=df.index)
        leave = pd.Series(False, index=df.index)
        if enter_day is not None:
            enter.iloc[enter_day] = True
        if exit_day is not None:
            leave.iloc[exit_day] = True
        return pd.DataFrame({"enter": enter, "exit": leave, "rank": rank}, index=df.index)

    return rule


def momentum_rule(df):
    """Enter when the close crosses above its 10-day mean, leave when it crosses below (uses day t only)."""

    mean = df["close"].rolling(10).mean()
    above = df["close"] > mean
    before = above.shift(1, fill_value=False)
    return pd.DataFrame(
        {"enter": above & ~before, "exit": ~above & before, "rank": (df["close"] / mean).fillna(0.0)},
        index=df.index,
    )


def random_market(symbols=5, rows=250):
    return {f"S{i}": make_ohlcv(rows=rows, seed=100 + i, drift=0.0005, vol=0.02) for i in range(symbols)}


def profit(trade):
    return trade.shares * (trade.exit_price - trade.entry_price)


class RoundTripCostTest(unittest.TestCase):
    def test_flat_price_round_trip_pays_exactly_two_sides(self):
        config = BacktestConfig(max_positions=1)
        result = run_backtest({"A": flat_frame()}, on_days(enter_day=1, exit_day=5), config)

        self.assertEqual([t.exit_reason for t in result.trades], ["signal"])
        expected = config.initial_capital * (1 - COST) / (1 + COST)
        self.assertAlmostEqual(result.equity.iloc[-1], expected, places=6)

    def test_one_side_cost_is_charged_on_each_fill_price(self):
        config = BacktestConfig(max_positions=1)
        result = run_backtest({"A": flat_frame()}, on_days(enter_day=1, exit_day=5), config)

        trade = result.trades[0]
        self.assertAlmostEqual(trade.entry_price, 100.0 * (1 + COST))
        self.assertAlmostEqual(trade.exit_price, 100.0 * (1 - COST))


class SlotSizingTest(unittest.TestCase):
    def test_capital_is_split_into_equal_slots(self):
        frames = {"A": flat_frame(), "B": flat_frame()}
        signals = {"A": on_days(enter_day=1, rank=2.0)(frames["A"]), "B": on_days(enter_day=1, rank=1.0)(frames["B"])}
        config = BacktestConfig(max_positions=5)
        result = run_backtest(frames, signals, config)

        self.assertEqual(len(result.trades), 2)
        slot = config.initial_capital / config.max_positions
        for trade in result.trades:
            self.assertAlmostEqual(trade.shares * trade.entry_price, slot, places=6)

    def test_nothing_is_bought_beyond_the_capital(self):
        frames = random_market()
        result = run_backtest(frames, momentum_rule, BacktestConfig())

        self.assertGreater(len(result.trades), 0)
        events = []
        for t in result.trades:  # on one day the engine fills exits first, then entries
            events.append((t.entry_date, 1, t.shares * t.entry_price))
            events.append((t.exit_date, 0, -t.shares * t.entry_price))
        invested = 0.0
        for _, _, amount in sorted(events):
            invested += amount
            # cost basis of open positions never exceeds the money the account ever had at once
            self.assertLessEqual(invested, result.equity.max() * (1 + 1e-9))


class CashNeverNegativeTest(unittest.TestCase):
    CONFIGS = {
        "default": BacktestConfig(),
        "atr_stop": BacktestConfig(atr_stop=2.0),
        "time_exit": BacktestConfig(max_holding_days=15),
        "three_slots_dear": BacktestConfig(max_positions=3, commission=0.002, slippage=0.001),
    }

    def test_exposure_stays_between_zero_and_one(self):
        for name, config in self.CONFIGS.items():
            with self.subTest(config=name):
                result = run_backtest(random_market(), momentum_rule, config)
                self.assertGreater(len(result.trades), 0)
                # cash = equity * (1 - exposure): exposure above 1 would mean negative cash (leverage)
                self.assertLessEqual(result.exposure.max(), 1 + 1e-9)
                self.assertGreaterEqual(result.exposure.min(), -1e-9)
                self.assertTrue((result.equity > 0).all())


class BooksAddUpTest(unittest.TestCase):
    def test_equity_change_equals_trade_profits_when_nothing_is_left_open(self):
        config = BacktestConfig(max_positions=1)
        df = flat_frame()
        df["open"] = [100, 100, 101, 102, 103, 104, 105, 106, 106, 106, 106, 106]
        df["close"] = df["open"]
        df["high"] = df["open"] * 1.001
        df["low"] = df["open"] * 0.999
        result = run_backtest({"A": df}, on_days(enter_day=1, exit_day=7), config)

        self.assertEqual([t.exit_reason for t in result.trades], ["signal"])
        self.assertAlmostEqual(
            result.equity.iloc[-1] - config.initial_capital, sum(profit(t) for t in result.trades), places=6
        )

    def test_books_add_up_on_a_random_market_for_every_exit_type(self):
        for name, config in CashNeverNegativeTest.CONFIGS.items():
            with self.subTest(config=name):
                result = run_backtest(random_market(), momentum_rule, config)
                cost = config.commission + config.slippage
                profits = sum(profit(t) for t in result.trades)
                # the curve is marked at the last close, the trade list also pays the exit cost (B-056)
                liquidation = sum(
                    t.shares * t.exit_price * cost / (1 - cost) for t in result.trades if t.exit_reason == "end"
                )
                self.assertGreater(len(result.trades), 0)
                self.assertAlmostEqual(
                    result.equity.iloc[-1] - config.initial_capital, profits + liquidation, delta=1e-6
                )

    def test_current_behaviour_exit_cost_of_an_open_position_is_not_in_the_curve(self):
        """Pins B-056 as it is today. K-135 changes it; update this test in that same commit."""

        config = BacktestConfig(max_positions=1)
        result = run_backtest({"A": flat_frame()}, on_days(enter_day=1), config)

        trade = result.trades[0]
        self.assertEqual(trade.exit_reason, "end")
        marked_profit = trade.shares * (100.0 - trade.entry_price)  # curve: last close, no exit cost
        self.assertAlmostEqual(result.equity.iloc[-1] - config.initial_capital, marked_profit, places=6)
        self.assertAlmostEqual(
            marked_profit - profit(trade), trade.shares * 100.0 * COST, places=6
        )  # the missing exit cost


if __name__ == "__main__":
    unittest.main()
