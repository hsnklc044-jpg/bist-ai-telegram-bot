"""1.0 criterion (a) 4, dividends (KONTROL_6_TEST_ESLEMESI_2312.md, independent audit 23.12.2026): research prices
must be dividend-adjusted, and nothing pinned it.

The research path reads market.db, filled only by YahooProvider (core/market/provider.py); the official
end-of-day prices (core/official/prices.py) go to official.db for trust checks, not to research. Yahoo's
auto_adjust=True gives a total return series: the close is adjusted down before each cash dividend, so a
backtest return includes the dividend. B-007 / K-134 (core/backtest/stats.py:7, research.py:356) compare the
stocks with the XU100 getiri endeksi exactly because of this. If auto_adjust were dropped, the dividend would
fall out of every stock return and the excess against the return index would be low by the dividend yield.

This test pins the setting for the daily and the hourly downloads, with a fake download (no network).
"""

import unittest
from datetime import date
from unittest import mock

import pandas as pd

from core.market import hourly, provider


def _frame():
    idx = pd.to_datetime(["2026-12-21", "2026-12-22"])
    return pd.DataFrame({"Open": [10.0, 10.5], "High": [11.0, 11.0], "Low": [9.5, 10.0], "Close": [10.5, 10.8],
                         "Volume": [1000, 1200]}, index=idx)


class DividendAdjustedPricesTest(unittest.TestCase):
    def test_daily_prices_are_fetched_dividend_adjusted(self):
        calls = []

        def fake_download(*args, **kwargs):
            calls.append(kwargs)
            return _frame()

        with mock.patch.object(provider.yf, "download", fake_download):
            out = provider.YahooProvider().fetch(["AAAA.IS"], date(2026, 12, 1))

        self.assertEqual(len(calls), 1)
        self.assertIs(calls[0].get("auto_adjust"), True, "daily research prices must include dividends")
        self.assertIn("AAAA.IS", out)

    def test_hourly_prices_are_fetched_dividend_adjusted(self):
        calls = []

        def fake_download(*args, **kwargs):
            calls.append(kwargs)
            return None

        hourly.load_hourly(["AAAA.IS"], download=fake_download, sleep=lambda s: None)

        self.assertTrue(calls)
        self.assertTrue(all(c.get("auto_adjust") is True for c in calls), "hourly prices must include dividends")


class SmallDividendLimitTest(unittest.TestCase):
    """A KNOWN LIMITATION, pinned so that it is seen, not a wanted behaviour (independent audit of bcc4284, 23.12.2026).

    When Yahoo re-adjusts a stock's history for a new dividend, the store compares the last OVERLAP_DAYS closes and
    re-downloads the whole history only if they moved by more than ADJUSTMENT_TOLERANCE (0.5 %, core/market/store.py:35,
    _overlap_matches). A dividend yielding 0.5 % or less does not trigger it: the older stored closes stay unadjusted, and
    the ex-date drop counts as a loss in a backtest return. Changing the tolerance changes the data path: it is the
    owner's call (BEKLEYEN_KARARLAR 23.12.2026 13:57:18). If it is changed, this test is updated with it."""

    def _readjust(self, factor):
        from datetime import datetime

        import pandas as pd

        from core.market import store
        from tests.helpers import offline_market

        with offline_market() as fake:
            store.update(["AAA.IS"])
            original = store.read("AAA.IS")["close"].iloc[0]
            adjusted = fake.frame("AAA.IS").copy()
            adjusted[["open", "high", "low", "close"]] *= factor
            fake.overrides["AAA.IS"] = adjusted
            status = store.update(["AAA.IS"], now=datetime.now() + pd.Timedelta(hours=1))
            return status, original, store.read("AAA.IS")["close"].iloc[0]

    def test_the_tolerance_is_half_a_percent(self):
        from core.market import store

        self.assertEqual(store.ADJUSTMENT_TOLERANCE, 0.005)

    def test_a_dividend_above_the_tolerance_readjusts_the_history(self):
        status, original, first = self._readjust(0.994)  # 0.6 % dividend

        self.assertEqual(status, {"AAA.IS": "readjusted"})
        self.assertAlmostEqual(first, original * 0.994, places=6)

    def test_a_dividend_at_or_below_the_tolerance_leaves_the_old_closes_unadjusted(self):
        status, original, first = self._readjust(0.996)  # 0.4 % dividend: the limitation

        self.assertEqual(status, {"AAA.IS": "incremental"})
        self.assertAlmostEqual(first, original, places=6)


if __name__ == "__main__":
    unittest.main()
