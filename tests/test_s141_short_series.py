"""
S141 (audit 28.11, Ş-5): a full re-download deletes a symbol's stored history before checking that the new
series covers it. If the provider returns a short series, the history silently shrinks and the symbol falls
out of the 300-candle universe.

Both paths that replace the whole history are covered: a forced update and the re-download after the overlap
no longer matches. The history must keep its first date and must stay on one price basis, so keeping the old
rows next to new, differently adjusted ones is not a fix either.
"""

import unittest
from datetime import datetime

import pandas as pd

from core.market import store
from tests.helpers import offline_market

SHORT_ROWS = 200


class ShortFullDownloadTest(unittest.TestCase):
    def _assert_history_kept(self, before: pd.DataFrame) -> None:
        after = store.read("AAA.IS")

        self.assertEqual(after.index[0], before.index[0], f"history shrank: {len(before)} -> {len(after)} rows")
        ratio = after["close"].reindex(before.index) / before["close"]
        self.assertAlmostEqual(ratio.min(), ratio.max(), places=6, msg="two price bases in one history")

    def test_forced_update_with_short_series_keeps_history(self):
        with offline_market() as fake:
            store.update(["AAA.IS"])
            before = store.read("AAA.IS")
            self.assertGreater(len(before), SHORT_ROWS)
            fake.overrides["AAA.IS"] = fake.frame("AAA.IS").tail(SHORT_ROWS).copy()

            store.update(["AAA.IS"], force=True)

            self._assert_history_kept(before)

    def test_readjustment_with_short_series_keeps_history(self):
        with offline_market() as fake:
            store.update(["AAA.IS"])
            before = store.read("AAA.IS")
            self.assertGreater(len(before), SHORT_ROWS)
            short = fake.frame("AAA.IS").tail(SHORT_ROWS).copy()
            short[["open", "high", "low", "close"]] *= 0.9  # dividend adjustment
            fake.overrides["AAA.IS"] = short

            store.update(["AAA.IS"], now=datetime.now() + pd.Timedelta(hours=1))

            self._assert_history_kept(before)


if __name__ == "__main__":
    unittest.main()
