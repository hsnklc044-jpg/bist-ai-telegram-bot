"""S106 (merkez kararı 2 (b) and ek 1, 03.12.2026): a price that is zero, negative, NaN or ±infinite is never stored,
and nothing is refused without a word.

- Price store (core/market/store.py, update): such a candle is dropped right after the download, before the overlap
  check and the write. The rest of the download is written as before; a stored candle is never replaced or deleted
  because of a refused one (an incremental update leaves that day as stored, a download whose every candle is refused
  counts as empty); one WARNING line per update names every refused candle.
- Official imports (core/official/prices.py, indices.py): a row with a negative, NaN or ±infinite price is not stored,
  the rest of the file is, and one WARNING line per import names the rows (ImportResult.invalid). The old conventions
  stay: a 0 close is a day without trade, a 0 or empty open is "no open", a 0 high or low is the close.
Before: zero, negative and infinite values were stored as they came, and a NaN stopped the whole write (SQLite's NOT
NULL), or was stored as an empty open. Synthetic data and temporary databases only."""

from __future__ import annotations

import math
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from core.market import store
from core.market.calendar import ISTANBUL
from core.official import indices, prices
from tests.helpers import FakeProvider, make_ohlcv, offline_market
from tests.test_official_indices import NEW_HEAD as INDEX_HEAD
from tests.test_official_indices import new_row as index_row
from tests.test_official_indices import write as write_index
from tests.test_official_prices import (
    NEW_HEAD,
    NEW_HEAD_EN,
    OLD_HEAD,
    OLD_HEAD_EN,
    new_row,
    old_row,
    write,
)

NOW = datetime(2026, 10, 23, 20, 0, tzinfo=ISTANBUL)  # after make_ohlcv's last session
PRICES = ["open", "high", "low", "close"]


def _with(frame: pd.DataFrame, changes: dict) -> pd.DataFrame:
    frame = frame.copy()
    for (row, column), value in changes.items():
        frame.iloc[row, frame.columns.get_loc(column)] = value
    return frame


def _line(warn: mock.Mock, call: int = -1) -> str:
    args = warn.call_args_list[call].args
    return args[0] % args[1:]


class StoreTest(unittest.TestCase):
    def update(self, symbols, **kwargs):
        try:
            return store.update(symbols, **kwargs)
        except sqlite3.IntegrityError as exc:
            self.fail(f"a NaN price stopped the whole update, nothing of the batch was stored: {exc}")

    def test_zero_negative_and_infinite_prices_are_not_stored_the_rest_is(self):
        good = make_ohlcv(rows=60, seed=7)
        fake = FakeProvider(rows=60)
        fake.overrides["AAA.IS"] = _with(good, {(10, "open"): 0.0, (20, "close"): -3.0, (30, "high"): math.inf,
                                                (40, "low"): -math.inf})
        with offline_market(fake), mock.patch.object(store.logger, "warning") as warn:
            status = self.update(["AAA.IS"], now=NOW)
            stored = store.read("AAA.IS")
        days = [good.index[i] for i in (10, 20, 30, 40)]
        self.assertEqual(list(stored.index), [d for d in good.index if d not in days])
        pd.testing.assert_frame_equal(stored, good.drop(days), check_names=False, check_freq=False)
        self.assertEqual(status, {"AAA.IS": "full"})
        warn.assert_called_once()
        line = _line(warn)
        self.assertIn("S106", line)
        for day, refused in zip(days, ("open 0.0", "close -3.0", "high inf", "low -inf")):
            self.assertIn(f"AAA.IS {day:%Y-%m-%d} {refused}", line)

    def test_a_nan_price_is_not_stored_and_no_longer_stops_the_batch(self):
        good = make_ohlcv(rows=60, seed=8)
        fake = FakeProvider(rows=60)
        fake.overrides["BBB.IS"] = _with(good, {(15, "close"): math.nan})
        with offline_market(fake), mock.patch.object(store.logger, "warning") as warn:
            status = self.update(["BBB.IS", "CCC.IS"], now=NOW)
            bbb, ccc = store.read("BBB.IS"), store.read("CCC.IS")
        self.assertEqual(status, {"BBB.IS": "full", "CCC.IS": "full"})
        self.assertNotIn(good.index[15], bbb.index)
        self.assertEqual((len(bbb), len(ccc)), (59, 60))
        self.assertTrue(np.isfinite(bbb[PRICES].to_numpy()).all())
        warn.assert_called_once()
        self.assertIn(f"BBB.IS {good.index[15]:%Y-%m-%d} close nan", _line(warn))

    def test_a_refused_candle_never_replaces_or_deletes_a_stored_one(self):
        good = make_ohlcv(rows=60, seed=10)
        fake = FakeProvider(rows=60)
        fake.overrides["DDD.IS"] = good
        with offline_market(fake), mock.patch.object(store.logger, "warning") as warn:
            self.assertEqual(self.update(["DDD.IS"], now=NOW), {"DDD.IS": "full"})
            before = store.read("DDD.IS")
            # a 0 close inside the overlap window: refused before the check, so the history is neither readjusted
            # nor is the stored candle of that day replaced
            fake.overrides["DDD.IS"] = _with(good, {(57, "close"): 0.0})
            self.assertEqual(self.update(["DDD.IS"], now=NOW + timedelta(hours=1)), {"DDD.IS": "incremental"})
            pd.testing.assert_frame_equal(store.read("DDD.IS"), before)
            # a full download whose every candle is refused is an empty download: nothing is deleted
            fake.overrides["DDD.IS"] = good.assign(open=0.0)
            status = self.update(["DDD.IS"], force=True, now=NOW + timedelta(hours=2))
            self.assertEqual(status, {"DDD.IS": "empty"})
            pd.testing.assert_frame_equal(store.read("DDD.IS"), before)
        self.assertEqual(warn.call_count, 2)  # one line for each update that refused something
        self.assertIn(f"DDD.IS {good.index[57]:%Y-%m-%d} close 0.0", _line(warn, 0))
        self.assertIn("| 60 |", _line(warn, 1))


class _Official(unittest.TestCase):
    module = prices
    table = "official_prices"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = self.root / "official.db"

    def import_(self, folder):
        try:
            with mock.patch.object(self.module.logger, "warning") as warn:
                got = self.module.import_folder(folder, db=self.db)
        except sqlite3.IntegrityError as exc:
            self.fail(f"a NaN price stopped the import: {exc}")
        return got, warn

    def stored(self, columns="code, close") -> dict:
        with closing(sqlite3.connect(self.db)) as conn:
            return {r[0]: r[1:] for r in conn.execute(f"SELECT {columns} FROM {self.table}")}


class OfficialPricesTest(_Official):
    NAME = "PP_GUNSONUFIYATHACIM.M.202610.csv"

    def setUp(self):
        super().setUp()
        self.inbox = self.root / "bist"
        self.inbox.mkdir()

    def test_new_system_rows_with_a_bad_price_are_not_stored(self):
        write(self.inbox, self.NAME, [
            NEW_HEAD, NEW_HEAD_EN,
            new_row("2026-10-01", "THYAO.E"),
            new_row("2026-10-01", "GARAN.E", close="-5"),
            new_row("2026-10-01", "AKBNK.E", opening="nan"),
            new_row("2026-10-01", "EREGL.E", high="inf"),
            new_row("2026-10-01", "SISE.E", low="-inf"),
            new_row("2026-10-01", "KCHOL.E", prev="-1"),  # task 7: kept, prev_close NULL (tests/test_s106_onceki_kapanis.py)
            new_row("2026-10-01", "ASELS.E", opening="0", high="0", low="0"),  # the old conventions
        ])
        got, warn = self.import_(self.inbox)
        self.assertEqual(sorted(self.stored()), ["ASELS", "KCHOL", "THYAO"])
        self.assertEqual(self.stored("code, open, high, low, close")["ASELS"], (None, 10.5, 10.5, 10.5))
        self.assertEqual(self.stored("code, prev_close")["KCHOL"], (None,))
        self.assertEqual((got.files, got.rows, got.rejected), (1, 3, []))
        self.assertEqual(got.invalid, [f"{self.NAME}: {x}" for x in (
            "GARAN 2026-10-01 close -5.0", "AKBNK 2026-10-01 open nan", "EREGL 2026-10-01 high inf",
            "SISE 2026-10-01 low -inf")])
        warn.assert_called_once()
        self.assertIn("S106", _line(warn))
        self.assertIn("GARAN 2026-10-01 close -5.0", _line(warn))

    def test_a_nan_close_no_longer_stops_the_import(self):
        write(self.inbox, self.NAME, [NEW_HEAD, NEW_HEAD_EN, new_row("2026-10-01", "THYAO.E"),
                                      new_row("2026-10-01", "GARAN.E", close="nan")])
        got, warn = self.import_(self.inbox)
        self.assertEqual(sorted(self.stored()), ["THYAO"])
        self.assertEqual(got.invalid, [f"{self.NAME}: GARAN 2026-10-01 close nan"])
        warn.assert_called_once()

    def test_old_system_rows_with_a_bad_price_are_not_kept(self):
        path = write(self.inbox, "PP_GUNSONUFIYATHACIM.M.200806.csv", [
            OLD_HEAD, OLD_HEAD_EN,
            old_row("02.06.2008", 1, "THYAO"),
            old_row("02.06.2008", 1, "GARAN", close="-8,02"),
            old_row("02.06.2008", 1, "AKBNK", high="inf"),
        ])
        got = prices.read_file(path)
        self.assertEqual([r.code for r in got.rows], ["THYAO"])
        self.assertEqual(got.invalid, ["AKBNK 2008-06-02 high inf", "GARAN 2008-06-02 close -8.02"])


class OfficialIndicesTest(_Official):
    module = indices
    table = "official_indices"
    KEY = "endeks/202610/PP_GUNSONUENDEKS_M.csv"

    def write(self, *rows):
        write_index(self.root / "bist_endeks" / "202610", "PP_GUNSONUENDEKS_M.csv",
                    ["Günsonu Endeks - Aylık", "", INDEX_HEAD, *rows], encoding="utf-16")

    def test_index_rows_with_a_bad_value_are_not_stored(self):
        self.write(index_row("01/10/2026", "XU100", "12249.04"),
                   index_row("01/10/2026", "XU100_CFNNTLTL", "30000.5", kind="Getiri"),
                   index_row("01/10/2026", "XU030", "-13000"),
                   index_row("01/10/2026", "XUTUM", "15000"),
                   index_row("01/10/2026", "XUTUM_CFNNTLTL", "inf", kind="Getiri"))
        got, warn = self.import_(self.root / "bist_endeks")
        self.assertEqual(sorted(self.stored()), ["XU100"])
        self.assertEqual(got.invalid, [f"{self.KEY}: XU030 2026-10-01 close -13000.0, low -13000.0, high -13000.0",
                                       f"{self.KEY}: XUTUM 2026-10-01 return_close inf"])
        warn.assert_called_once()
        self.assertIn("S106", _line(warn))

    def test_a_nan_low_no_longer_stops_the_import(self):
        self.write(index_row("01/10/2026", "XU100", "12249.04"), index_row("01/10/2026", "XU050", "11000", low="nan"))
        got, warn = self.import_(self.root / "bist_endeks")
        self.assertEqual(sorted(self.stored()), ["XU100"])
        self.assertEqual(got.invalid, [f"{self.KEY}: XU050 2026-10-01 low nan"])
        warn.assert_called_once()


if __name__ == "__main__":
    unittest.main()
