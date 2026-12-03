"""S93 second eye on 8c72a53 (merkez, 03.12.2026), finding 2: the U12 rounding tolerance read its decimal places as the
largest count over the whole window (stats.inconsistent_sessions). One session stored with 3-4 decimals in a
2-decimal series, or float noise of 1e-9, shrank the tolerance 100 times or more for every session, and the ordinary
rounding of a flat TR/P ratio (no dividend that day) was flagged: 89-155 false flags in 819 sessions in the second
eye, enough to make every excess "ölçülemedi" (K-134).

The fix: a series' decimal places are the most frequent count over its values (ties: the larger), and float noise
does not add places to a value. Synthetic series only (a TR/P ratio that is flat but on 25 dividend days, 819
sessions, rounded once to the shown decimals): no real file is read; counting the decimals of the real official
files is the coordinator's separate check.
"""

from __future__ import annotations

import unittest

import numpy as np
import pandas as pd

from core.backtest import stats

SESSIONS = 819


def _true_market(seed: int = 11) -> tuple[pd.Series, pd.Series]:
    """(return index, price index) before any rounding. The TR/P ratio is flat but on 25 dividend days, so once both
    are rounded the shown ratio moves only by rounding on most sessions and falls on about half of them."""

    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2023-08-01", periods=SESSIONS)
    price = 7000.0 * np.exp(np.cumsum(rng.normal(0.0005, 0.015, SESSIONS)))
    steps = np.zeros(SESSIONS)
    steps[rng.choice(np.arange(1, SESSIONS), size=25, replace=False)] = rng.uniform(0.0005, 0.004, 25)
    total = price * 1.25 * np.cumprod(1 + steps)
    return pd.Series(total, index=days), pd.Series(price, index=days)


def _two_decimals(seed: int = 11) -> tuple[pd.Series, pd.Series]:
    total, price = _true_market(seed)
    return total.round(2), price.round(2)


class DecimalsTest(unittest.TestCase):
    def test_float_noise_does_not_add_decimal_places(self):
        cases = {1153.15 + 1e-9: 2, 1153.15 - 1e-9: 2, 11.5315 + 1e-9: 4, 1153.1499999999999: 2, 0.1 + 0.2: 1,
                 10100.0 + 1e-9: 0}
        for value, places in cases.items():
            with self.subTest(value=repr(value)):
                self.assertEqual(stats.decimals(value), places)

    def test_the_old_cases_stay(self):
        self.assertEqual([stats.decimals(v) for v in (1153.15, 11.5315, 1153.0, 1153.1, 0.5)], [2, 4, 0, 1, 1])
        self.assertEqual(stats.decimals(float(np.pi)), 8)  # a computed float: `most`

    def test_a_series_has_the_most_frequent_count(self):
        self.assertEqual(stats.series_decimals(pd.Series([1.25, 2.57, 3.75, 4.1234, 5.1])), 2)
        self.assertEqual(stats.series_decimals(pd.Series([10000.25, 10100.0])), 2)  # a tie goes to the larger
        self.assertEqual(stats.series_decimals(pd.Series([12000.3014, 12119.999])), 4)


class U12FalseFlagTest(unittest.TestCase):
    def test_a_clean_two_decimal_series_has_no_flag(self):
        total, price = _two_decimals()
        self.assertEqual(list(stats.inconsistent_sessions(total, price)), [])

    def test_one_session_with_four_decimals_does_not_shrink_the_tolerance(self):
        true_total, true_price = _true_market()
        total, price = _two_decimals()
        price.iloc[400] = round(true_price.iloc[400], 4)  # one session stored with 4 decimals
        self.assertEqual(list(stats.inconsistent_sessions(total, price)), [])
        total.iloc[500] = round(true_total.iloc[500], 4)  # and one in the other series
        self.assertEqual(list(stats.inconsistent_sessions(total, price)), [])

    def test_float_noise_on_one_value_does_not_shrink_the_tolerance(self):
        total, price = _two_decimals()
        total.iloc[300] += 1e-9
        self.assertEqual(list(stats.inconsistent_sessions(total, price)), [])

    def test_float_noise_on_every_value_does_not_shrink_the_tolerance(self):
        total, price = _two_decimals()
        rng = np.random.default_rng(5)
        total = total + rng.choice([-1e-9, 1e-9], size=SESSIONS)
        price = price * (1 + rng.choice([-1e-15, 1e-15], size=SESSIONS))  # representation noise as well
        self.assertEqual(list(stats.inconsistent_sessions(total, price)), [])

    def test_a_four_decimal_series_keeps_its_own_tolerance(self):
        true_total, true_price = _true_market()
        self.assertEqual(list(stats.inconsistent_sessions(true_total.round(4), true_price.round(4))), [])
        late = true_total.copy()
        late.iloc[200:] *= 1 - 3e-7  # beyond 4 decimals' rounding (e about 2.2e-8 there), within 2 decimals' (2.2e-6)
        self.assertEqual(list(stats.inconsistent_sessions(late.round(4), true_price.round(4))), [late.index[200]])

    def test_a_real_fall_is_still_caught_in_a_noisy_series(self):
        true_total, true_price = _true_market()
        fallen = true_total.copy()
        fallen.iloc[650:] *= 0.99  # the ratio falls 1% once
        total = fallen.round(2) + np.random.default_rng(5).choice([-1e-9, 1e-9], size=SESSIONS)
        price = true_price.round(2)
        price.iloc[600] = round(true_price.iloc[600], 4)
        self.assertEqual(list(stats.inconsistent_sessions(total, price)), [total.index[650]])


if __name__ == "__main__":
    unittest.main()
