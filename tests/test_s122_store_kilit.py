"""S122 (KUSURLAR S122, merkez 06.12.2026, K-118): store.update's incremental batch locked itself.

update() read each symbol's stored overlap through read(), which opens a connection of its own, while update's own
write connection held the batch's open transaction. With the rollback journal (journal_mode delete, the live
market.db's mode) and the default 2000 KiB page cache, a transaction that dirties more than cache_spill (483 pages)
writes them to the file under an EXCLUSIVE lock that it keeps until the commit; the next read() then waited for its
own process's lock until the 30 s busy timeout ("database is locked"), and the whole batch was rolled back. S110's
side observation: 131 symbols failed after 43 s, 60 passed; in the S122 analysis the lock started after the 93rd
symbol's write with 1250 candles each, after the 96th with 250.

The incremental batch now reads through its own write connection: the same rows are read and stored, with the same
statuses. Synthetic data and temporary databases only. The busy timeout is cut to 0.5 s here so that a lock shows
at once; it does not decide whether a lock happens."""

from __future__ import annotations

import sqlite3
import unittest
from contextlib import closing
from datetime import datetime, timedelta
from unittest import mock

import pandas as pd

from core.market import store
from core.market.calendar import ISTANBUL
from tests.helpers import FakeProvider, make_ohlcv, offline_market

SYMBOLS = 200  # twice the batch size at which the lock started with this many candles
CANDLES = 250
NOW = datetime(2026, 12, 23, 18, 30, tzinfo=ISTANBUL)


class _FastBusy:
    """core.market.store's sqlite3 module, with a 0.5 s busy timeout instead of 30 s."""

    def __getattr__(self, name):
        return getattr(sqlite3, name)

    @staticmethod
    def connect(path, timeout=5.0, **kwargs):
        return sqlite3.connect(path, timeout=0.5, **kwargs)


class IncrementalBatchTest(unittest.TestCase):
    def setUp(self):
        self.frames = {f"S{i:03d}.IS": make_ohlcv(rows=CANDLES, seed=i, end="2026-12-25") for i in range(SYMBOLS)}
        self.fake = FakeProvider()

    def serve(self, last_day: str) -> None:
        for symbol, frame in self.frames.items():
            self.fake.overrides[symbol] = frame.loc[:last_day]

    def update_next_day(self) -> dict[str, str]:
        """A full write of every symbol on 23.12, then the one-day incremental update of 24.12."""

        self.serve("2026-12-23")
        self.assertEqual(set(store.update(list(self.frames), now=NOW).values()), {"full"})
        self.serve("2026-12-24")
        try:
            return store.update(list(self.frames), now=NOW + timedelta(days=1))
        except sqlite3.OperationalError as exc:
            self.fail(f"the incremental batch locked itself, nothing of it was stored: {exc}")

    def stored(self) -> dict[str, tuple[str, int]]:
        with closing(sqlite3.connect(store._db_path)) as conn:
            return {s: (last, n) for s, last, n in
                    conn.execute("SELECT symbol, MAX(date), COUNT(*) FROM prices GROUP BY symbol")}

    def test_a_large_incremental_batch_does_not_lock_itself(self):
        with offline_market(self.fake), mock.patch.object(store, "sqlite3", _FastBusy()):
            status = self.update_next_day()
            stored = self.stored()
            frames = {s: store.read(s) for s in ("S000.IS", "S099.IS", "S199.IS")}
        self.assertEqual(set(status.values()), {"incremental"})
        self.assertEqual(stored, {s: ("2026-12-24", len(f.loc[:"2026-12-24"])) for s, f in self.frames.items()})
        for symbol, frame in frames.items():
            pd.testing.assert_frame_equal(frame, self.frames[symbol].loc[:"2026-12-24"], check_names=False,
                                          check_freq=False)

    def test_an_overlap_mismatch_in_a_large_batch_still_replaces_that_history(self):
        adjusted = self.frames["S150.IS"].copy()
        adjusted[["open", "high", "low", "close"]] *= 0.9  # a dividend adjustment: the stored overlap no longer matches
        with offline_market(self.fake), mock.patch.object(store, "sqlite3", _FastBusy()):
            self.serve("2026-12-23")
            self.assertEqual(set(store.update(list(self.frames), now=NOW).values()), {"full"})
            self.serve("2026-12-24")
            self.fake.overrides["S150.IS"] = adjusted.loc[:"2026-12-24"]
            try:
                status = store.update(list(self.frames), now=NOW + timedelta(days=1))
            except sqlite3.OperationalError as exc:
                self.fail(f"the incremental batch locked itself, nothing of it was stored: {exc}")
            s150 = store.read("S150.IS")
        self.assertEqual(status.pop("S150.IS"), "readjusted")
        self.assertEqual(set(status.values()), {"incremental"})
        pd.testing.assert_frame_equal(s150, adjusted.loc[:"2026-12-24"], check_names=False, check_freq=False)


if __name__ == "__main__":
    unittest.main()
