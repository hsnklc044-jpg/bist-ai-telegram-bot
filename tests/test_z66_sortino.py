"""Sortino above cash (merkez's second look at Z66 (1), 15.12.2026).

The numerator was already the return above cash; the denominator must come from the same excess returns,
and a curve with no bad day must give a number, not NaN.
"""

import math
import unittest

import numpy as np
import pandas as pd

from core.backtest.engine import compute_metrics


class _FlatRate:
    """A cash model that pays `daily` for every business day between two closes (enough for daily_returns)."""

    def __init__(self, daily):
        self.daily = daily

    def growth(self, a, b):
        class G:
            pass

        g = G()
        g.factor = (1 + self.daily) ** int(np.busday_count(a.date(), b.date()))
        g.missing_days = 0
        return g


DAYS = pd.bdate_range("2025-01-01", periods=120)


class SortinoTest(unittest.TestCase):
    def test_curve_that_only_earns_cash_has_zero_sortino(self):
        rate = 0.0005
        equity = pd.Series(100_000 * (1 + rate) ** np.arange(len(DAYS)), index=DAYS)
        m = compute_metrics(equity, cash=_FlatRate(rate))
        self.assertTrue(math.isfinite(m["sortino_excess"]), m["sortino_excess"])
        self.assertAlmostEqual(m["sortino_excess"], 0.0, places=6)
        self.assertTrue(math.isfinite(m["sortino"]))  # raw: no bad day, 0 not NaN

    def test_curve_without_a_losing_day_is_finite(self):
        rng = np.random.default_rng(1)
        equity = pd.Series(100_000 * np.cumprod(1 + rng.uniform(0.0001, 0.002, len(DAYS))), index=DAYS)
        m = compute_metrics(equity)
        self.assertTrue(math.isfinite(m["sortino"]), m["sortino"])

    def test_denominator_uses_the_return_above_cash(self):
        # Every raw day is positive, but below the cash rate on some days.
        rng = np.random.default_rng(2)
        raw = rng.uniform(0.0001, 0.0011, len(DAYS) - 1)
        equity = pd.Series(100_000 * np.concatenate([[1.0], np.cumprod(1 + raw)]), index=DAYS)
        rate = 0.0006
        m = compute_metrics(equity, cash=_FlatRate(rate))
        excess = pd.Series(raw - rate)
        expected = excess.mean() * 252 / (excess[excess < 0].std() * np.sqrt(252))
        self.assertAlmostEqual(m["sortino_excess"], expected, places=9)  # K-134: extra key, the official one is raw


class ReturnsMatrixCalendarTest(unittest.TestCase):
    """Merkez 15.12 (3): the cash leg of each curve is taken over the same interval as that curve's own return."""

    def test_curve_with_a_missing_day_gets_cash_for_its_own_interval(self):
        from core.backtest.overfit import returns_matrix

        rng = np.random.default_rng(3)
        a = pd.Series(100 * np.cumprod(1 + rng.normal(0, 0.01, len(DAYS))), index=DAYS)
        b = a.drop(DAYS[50])  # one session missing in b
        rate = 0.001
        m = returns_matrix({"a": a, "b": b}, cash=_FlatRate(rate))
        day = DAYS[51]
        two_day_cash = (1 + rate) ** 2 - 1
        self.assertAlmostEqual(m.at[day, "b"], b[day] / b[DAYS[49]] - 1 - two_day_cash, places=12)
        self.assertAlmostEqual(m.at[day, "a"], a[day] / a[DAYS[50]] - 1 - rate, places=12)

    def test_same_calendar_is_unchanged(self):
        from core.backtest.cash import daily_returns
        from core.backtest.overfit import returns_matrix

        rng = np.random.default_rng(4)
        curves = {k: pd.Series(100 * np.cumprod(1 + rng.normal(0, 0.01, len(DAYS))), index=DAYS) for k in "xyz"}
        m = returns_matrix(curves, cash=_FlatRate(0.0004))
        raw = pd.concat({k: c.pct_change() for k, c in curves.items()}, axis=1).dropna()
        expected = raw.sub(daily_returns(_FlatRate(0.0004), DAYS).reindex(raw.index), axis=0)
        pd.testing.assert_frame_equal(m, expected)


if __name__ == "__main__":
    unittest.main()
