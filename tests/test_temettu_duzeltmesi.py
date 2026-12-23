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


if __name__ == "__main__":
    unittest.main()
