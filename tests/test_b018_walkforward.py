"""B-018 (denetim 28.11.2026): what makes the walk-forward honest was not tested.

`tests/test_strategies.py::WalkForwardTest` only says that the reported curve starts at the first test day and that
the chosen parameters come from the grid. The properties that make the result trustworthy had no test:

1. NO LEAK: the parameter of a window is chosen from data before that window only. Proved by changing every price from
   the window's first day on (x5): the choice and its in-sample Sharpe must not move, only the out-of-sample result may.
2. SELECTION: the grid point with the best in-sample Sharpe wins; a point that stays out of the market (Sharpe 0) beats
   one that loses money in sample.
3. CAPITAL: each test window starts with the equity the previous one ended with (no reset to the initial capital).
4. WINDOWS: they follow each other day by day, never overlap, and the stitched curve has no repeated date.
5. FALLBACK: when no grid point has a Sharpe (an empty train window), the first grid point is taken (pinned as it is).
6. POSITIONS: the grid's `top_n` limits how many stocks the test window may hold (`positions_key`).

Synthetic prices, no network. Signals are causal (they look only backwards), which the leak test relies on.
"""

import unittest

import numpy as np
import pandas as pd

from core.backtest.engine import BacktestConfig
from core.backtest.walkforward import walk_forward

NO_COST = BacktestConfig(commission=0, slippage=0)
TRAIN, TEST = 6, 3  # months


def market(trend=0.001, symbols=("A", "B", "C"), rows=520, seed=7):
    """Business days, a steady trend with a little noise, candles wide enough never to look like a locked limit."""

    index = pd.bdate_range(start="2024-01-01", periods=rows)
    frames = {}
    for k, name in enumerate(symbols):
        rng = np.random.default_rng(seed + k)
        close = 100 * np.cumprod(1 + trend + rng.normal(0, 0.004, rows))
        frames[name] = pd.DataFrame(
            {"open": close * 0.999, "high": close * 1.004, "low": close * 0.996, "close": close, "volume": 1e6},
            index=index,
        )
    return frames


def always_or_never(frames):
    """Grid {on: True} holds every stock all the time; {on: False} never enters."""

    def build(params):
        return {name: pd.DataFrame({"enter": params["on"], "exit": False, "rank": 1.0}, index=df.index)
                for name, df in frames.items()}

    return build


def momentum(frames):
    """Causal: enter while the close is above the close `lookback` days ago, leave when it is not."""

    def build(params):
        out = {}
        for name, df in frames.items():
            above = df["close"] > df["close"].shift(params["lookback"])
            out[name] = pd.DataFrame({"enter": above, "exit": ~above, "rank": df["close"] / df["close"].shift(params["lookback"])},
                                     index=df.index)
        return out

    return build


def run(frames, build, grid, start_row=260, config=NO_COST, **kwargs):
    start = frames["A"].index[start_row].date().isoformat()
    return walk_forward(frames, build(frames), grid, config, start=start, train_months=TRAIN, test_months=TEST, **kwargs)


def shifted_from(frames, day, factor=5.0):
    """The same market with every price from `day` on multiplied: a jump the earlier days cannot know about."""

    out = {}
    for name, df in frames.items():
        copy = df.copy()
        copy.loc[copy.index >= day, ["open", "high", "low", "close"]] *= factor
        out[name] = copy
    return out


class NoLeakTest(unittest.TestCase):
    GRID = [dict(lookback=10, top_n=3), dict(lookback=40, top_n=3), dict(lookback=80, top_n=3)]

    def test_the_choice_of_a_window_does_not_depend_on_that_windows_data(self):
        frames = market(trend=0.0006)
        base = run(frames, momentum, self.GRID)
        self.assertGreaterEqual(len(base.steps), 3)

        for k in range(len(base.steps)):
            with self.subTest(window=k):
                day = base.steps[k].test_start
                changed = run(shifted_from(frames, day), momentum, self.GRID)
                for before, after in zip(base.steps[: k + 1], changed.steps[: k + 1], strict=True):
                    self.assertEqual(before.params, after.params)
                    self.assertAlmostEqual(before.train_sharpe, after.train_sharpe, places=12)
                    self.assertEqual((before.train_start, before.test_start), (after.train_start, after.test_start))

    def test_the_out_of_sample_result_does_react_to_that_windows_data(self):
        """Control for the test above: the perturbation is real, the window it hits does change."""

        frames = market(trend=0.0006)
        base = run(frames, momentum, self.GRID)
        changed = run(shifted_from(frames, base.steps[1].test_start), momentum, self.GRID)

        self.assertNotAlmostEqual(base.steps[1].test_return, changed.steps[1].test_return, places=6)


class SelectionTest(unittest.TestCase):
    GRID = [dict(on=True, top_n=3), dict(on=False, top_n=3)]

    def test_a_rising_market_picks_the_point_that_invests(self):
        frames = market(trend=0.0015)
        result = run(frames, always_or_never, self.GRID)

        self.assertGreaterEqual(len(result.steps), 3)
        self.assertEqual({tuple(s.params.items()) for s in result.steps}, {tuple(self.GRID[0].items())})
        self.assertTrue(all(s.train_sharpe > 0 for s in result.steps))

    def test_a_falling_market_picks_the_point_that_stays_out(self):
        frames = market(trend=-0.0015)
        result = run(frames, always_or_never, self.GRID)

        self.assertEqual({tuple(s.params.items()) for s in result.steps}, {tuple(self.GRID[1].items())})
        self.assertTrue(all(s.train_sharpe == 0.0 for s in result.steps))
        self.assertAlmostEqual(result.equity.iloc[-1], NO_COST.initial_capital)  # never invested, never lost


class CapitalCarryTest(unittest.TestCase):
    def test_every_window_starts_with_the_equity_the_previous_one_ended_with(self):
        frames = market(trend=0.002)
        result = run(frames, always_or_never, [dict(on=True, top_n=3)])
        equity = result.equity

        self.assertGreater(equity.iloc[-1], NO_COST.initial_capital * 1.3)  # the capital really grew
        daily = equity.pct_change().dropna()
        # a reset to the initial capital would show up as a drop of about 25 % or more at a window start
        self.assertLess(daily.abs().max(), 0.05)
        self.assertGreater(daily.min(), -0.05)


class WindowTest(unittest.TestCase):
    def test_windows_follow_each_other_day_by_day_and_never_overlap(self):
        result = run(market(), always_or_never, [dict(on=True, top_n=3)])

        self.assertGreaterEqual(len(result.steps), 3)
        for first, second in zip(result.steps, result.steps[1:], strict=False):
            self.assertEqual(second.test_start, first.test_end + pd.Timedelta(days=1))
            self.assertLess(first.test_end, second.test_start)
        for step in result.steps:
            self.assertLessEqual(step.test_start, step.test_end)
            self.assertEqual(step.train_start, step.test_start - pd.DateOffset(months=TRAIN))

    def test_the_stitched_curve_has_no_repeated_date_and_only_out_of_sample_days(self):
        result = run(market(), always_or_never, [dict(on=True, top_n=3)])

        self.assertTrue(result.equity.index.is_unique and result.equity.index.is_monotonic_increasing)
        self.assertGreaterEqual(result.equity.index[0], result.steps[0].test_start)
        self.assertLessEqual(result.equity.index[-1], result.steps[-1].test_end)

    def test_a_given_end_date_is_never_passed(self):
        frames = market()
        end = frames["A"].index[400].date().isoformat()
        result = run(frames, always_or_never, [dict(on=True, top_n=3)], end=end)

        self.assertLessEqual(result.steps[-1].test_end, pd.Timestamp(end))
        self.assertLessEqual(result.equity.index[-1], pd.Timestamp(end))


class FallbackTest(unittest.TestCase):
    def test_without_any_in_sample_sharpe_the_first_grid_point_is_taken(self):
        """Pinned as it is today: an empty train window gives no Sharpe to anyone, and the first point wins.

        The first test window starts on the second day of the data, so the train window holds one day only.
        """

        frames = market()
        grid = [dict(on=False, top_n=3), dict(on=True, top_n=3)]
        result = run(frames, always_or_never, grid, start_row=1)

        first = result.steps[0]
        self.assertEqual(first.params, grid[0])
        self.assertEqual(first.train_sharpe, float("-inf"))

    def test_the_fallback_does_not_hide_a_real_choice_in_later_windows(self):
        frames = market(trend=0.0015)
        grid = [dict(on=False, top_n=3), dict(on=True, top_n=3)]
        result = run(frames, always_or_never, grid, start_row=1)

        self.assertEqual(result.steps[0].params, grid[0])  # no history yet
        self.assertEqual(result.steps[-1].params, grid[1])  # a full train window: the rising market is seen


class PositionsLimitTest(unittest.TestCase):
    def test_top_n_of_the_grid_limits_how_many_stocks_a_window_holds(self):
        frames = market(symbols=("A", "B", "C", "D"))

        def trades_with(top_n):
            result = run(frames, always_or_never, [dict(on=True, top_n=top_n)])
            return result.metrics["trades"], len(result.steps)

        one, windows = trades_with(1)
        three, windows3 = trades_with(3)

        self.assertEqual(windows, windows3)
        self.assertEqual(one, windows)  # one stock per window, closed at its end
        self.assertEqual(three, 3 * windows)

    def test_positions_key_none_uses_the_config_for_every_window(self):
        frames = market(symbols=("A", "B", "C", "D"))
        result = run(frames, always_or_never, [dict(on=True, top_n=1)], config=BacktestConfig(
            commission=0, slippage=0, max_positions=4), positions_key=None)

        self.assertEqual(result.metrics["trades"], 4 * len(result.steps))


if __name__ == "__main__":
    unittest.main()
