"""
S142 (audit 28.11, B-025): a symbol that stopped updating weeks ago is reported as "not published yet".

`compare` counts every second-source day after our last candle as pending. That is right for the session the
provider has not published yet (28.10.2026 run), but not for a symbol the update list no longer contains:
its missing sessions are a gap, and the symbol is not consistent.
"""

import unittest
from datetime import date

import pandas as pd

from core.market import crosscheck


def frame(closes):
    index = pd.bdate_range("2026-10-14", periods=len(closes))
    return pd.DataFrame({"close": closes}, index=index, dtype=float)


class StaleSymbolTest(unittest.TestCase):
    def test_weeks_behind_is_not_called_unpublished(self):
        closes = [100.0 + i for i in range(41)]
        ours = frame(closes[:11])  # ends 28.10, the day the 75 former members stopped
        theirs = frame(closes)  # 30 more sessions, up to 09.12

        result = crosscheck.compare("AAA.IS", ours, theirs)

        self.assertEqual(ours.index[-1].date(), date(2026, 10, 28))
        self.assertNotEqual(result.state, "tutarlı", f"{len(result.pending)} missing sessions counted as consistent")
        self.assertNotIn("henüz yayımlanmamış", crosscheck.format_report([result], "son 60 gün"))


if __name__ == "__main__":
    unittest.main()
