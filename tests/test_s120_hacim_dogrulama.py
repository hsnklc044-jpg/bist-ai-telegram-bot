"""S120 (merkez, 05.12.2026 and 06.12.2026, K-118; "S106 (c)"): a traded amount that is negative, NaN or ±infinite
is never stored as it came, and nothing is changed without a word. Which columns: market.db prices has volume;
official_prices has value (TL) and quantity (shares); official_indices has value (TL) only (the index files' ISLEM
MIKTARI is not stored).

- Price store (core/market/store.py): such a candle is refused whole, as S106 refuses a bad price (H5 reads the
  volume); the rest of the download is stored, and a stored candle is never replaced or deleted because of a refused
  one. The one WARNING line per update counts them apart ("... S120) | n | names").
- Official imports (core/official/prices.py, indices.py; merkez 06.12.2026): the row is KEPT with the day's prices,
  and the bad amount is written as 0, as the readers already write 0 for an empty field; so 0 in these columns means
  "sıfır, boş ya da bozuk değer (S120)". A refused row would leave a gap day: official_indices also carries XU100's
  return index (stats.return_index), and K-134 counts a gap as "ölçülemedi". The one WARNING line per import counts
  them as prev_close's NULLs are counted ("... written as 0 (..., S120): n | names", 20 named). A bad price still
  refuses the row (S106), counted once, as S106's.
- 0 is valid everywhere. A missing value keeps today's behaviour: an empty field in the official files is stored as
  0, the price provider turns a missing volume into 0 (normalize_ohlcv), and None is no value, never a reason to
  refuse or rewrite (as in S106's bad_prices).
Before: a NaN amount stopped the whole write (SQLite NOT NULL: IntegrityError), a negative or infinite one was stored.
Synthetic data and temporary databases only."""

from __future__ import annotations

import math
import re
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from core.backtest import stats
from core.market import store
from core.market.calendar import ISTANBUL
from core.market.provider import normalize_ohlcv
from core.official import indices, prices
from tests.helpers import FakeProvider, make_ohlcv, offline_market
from tests.test_official_indices import NEW_HEAD as INDEX_HEAD
from tests.test_official_indices import OLD_EN as INDEX_OLD_EN
from tests.test_official_indices import OLD_HEAD as INDEX_OLD_HEAD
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
NAME = "PP_GUNSONUFIYATHACIM.M.202610.csv"
KEY = "endeks/202610/PP_GUNSONUENDEKS_M.csv"


def _with(frame: pd.DataFrame, changes: dict) -> pd.DataFrame:
    frame = frame.copy()
    for (row, column), value in changes.items():
        frame.iloc[row, frame.columns.get_loc(column)] = value
    return frame


def _line(warn: mock.Mock, call: int = -1) -> str:
    args = warn.call_args_list[call].args
    return args[0] % args[1:]


def _counts(line: str) -> tuple[int | None, int | None]:
    """The S106 and the S120 count of one WARNING line: "... S106) | n | ..."; for S120 "... S120) | n | ..." in the
    store's line (refused candles) and "... S120): n | ..." in the official imports' (written as 0)."""

    found = [re.search(rf"{tag}\)(?: \||:) (\d+)", line) for tag in ("S106", "S120")]
    return tuple(int(m.group(1)) if m else None for m in found)


class StoreTest(unittest.TestCase):
    def update(self, symbols, **kwargs):
        try:
            return store.update(symbols, **kwargs)
        except sqlite3.IntegrityError as exc:
            self.fail(f"a NaN volume stopped the whole update, nothing of the batch was stored: {exc}")

    def test_negative_and_infinite_volume_is_not_stored_the_rest_is(self):
        good = make_ohlcv(rows=60, seed=21)
        fake = FakeProvider(rows=60)
        fake.overrides["AAA.IS"] = _with(good, {(10, "volume"): -5.0, (20, "volume"): math.inf,
                                                (30, "volume"): -math.inf, (40, "volume"): 0.0})
        with offline_market(fake), mock.patch.object(store.logger, "warning") as warn:
            status = self.update(["AAA.IS"], now=NOW)
            stored = store.read("AAA.IS")
        days = [good.index[i] for i in (10, 20, 30)]
        expected = _with(good, {(40, "volume"): 0.0}).drop(days)  # a 0 volume is stored
        pd.testing.assert_frame_equal(stored, expected, check_names=False, check_freq=False)
        self.assertEqual(status, {"AAA.IS": "full"})
        warn.assert_called_once()
        line = _line(warn)
        self.assertEqual(_counts(line), (0, 3))
        for day, refused in zip(days, ("volume -5.0", "volume inf", "volume -inf")):
            self.assertIn(f"AAA.IS {day:%Y-%m-%d} {refused}", line)

    def test_a_nan_volume_is_not_stored_and_no_longer_stops_the_batch(self):
        good = make_ohlcv(rows=60, seed=22)
        fake = FakeProvider(rows=60)
        fake.overrides["BBB.IS"] = _with(good, {(15, "volume"): math.nan})
        with offline_market(fake), mock.patch.object(store.logger, "warning") as warn:
            status = self.update(["BBB.IS", "CCC.IS"], now=NOW)
            bbb, ccc = store.read("BBB.IS"), store.read("CCC.IS")
        self.assertEqual(status, {"BBB.IS": "full", "CCC.IS": "full"})
        self.assertNotIn(good.index[15], bbb.index)
        self.assertEqual((len(bbb), len(ccc)), (59, 60))
        self.assertTrue(np.isfinite(bbb["volume"].to_numpy()).all())
        warn.assert_called_once()
        self.assertEqual(_counts(_line(warn)), (0, 1))
        self.assertIn(f"BBB.IS {good.index[15]:%Y-%m-%d} volume nan", _line(warn))

    def test_a_refused_volume_never_replaces_or_deletes_a_stored_candle(self):
        good = make_ohlcv(rows=60, seed=23)
        fake = FakeProvider(rows=60)
        fake.overrides["DDD.IS"] = good
        with offline_market(fake), mock.patch.object(store.logger, "warning") as warn:
            self.assertEqual(self.update(["DDD.IS"], now=NOW), {"DDD.IS": "full"})
            before = store.read("DDD.IS")
            # a NaN volume inside the overlap window: refused before the check, the stored candle of that day stays
            fake.overrides["DDD.IS"] = _with(good, {(57, "volume"): math.nan})
            self.assertEqual(self.update(["DDD.IS"], now=NOW + timedelta(hours=1)), {"DDD.IS": "incremental"})
            pd.testing.assert_frame_equal(store.read("DDD.IS"), before)
            # a full download whose every volume is negative is an empty download: nothing is deleted
            fake.overrides["DDD.IS"] = good.assign(volume=-1.0)
            status = self.update(["DDD.IS"], force=True, now=NOW + timedelta(hours=2))
            self.assertEqual(status, {"DDD.IS": "empty"})
            pd.testing.assert_frame_equal(store.read("DDD.IS"), before)
        self.assertEqual(warn.call_count, 2)  # one line for each update that refused something
        self.assertEqual(_counts(_line(warn, 0)), (0, 1))
        self.assertIn(f"DDD.IS {good.index[57]:%Y-%m-%d} volume nan", _line(warn, 0))
        self.assertEqual(_counts(_line(warn, 1)), (0, 60))

    def test_zero_and_missing_volume_are_stored_as_before(self):
        # the provider's own convention (normalize_ohlcv, unchanged): a missing volume reaches the store as 0
        good = make_ohlcv(rows=60, seed=24)
        raw = _with(good.rename(columns=str.title), {(5, "Volume"): 0.0, (6, "Volume"): math.nan,
                                                     (7, "Volume"): None})
        fake = FakeProvider(rows=60)
        fake.overrides["EEE.IS"] = normalize_ohlcv(raw)
        fake.overrides["FFF.IS"] = normalize_ohlcv(good.drop(columns="volume"))  # no volume column at all
        with offline_market(fake), mock.patch.object(store.logger, "warning") as warn:
            status = self.update(["EEE.IS", "FFF.IS"], now=NOW)
            eee, fff = store.read("EEE.IS"), store.read("FFF.IS")
        self.assertEqual(status, {"EEE.IS": "full", "FFF.IS": "full"})
        self.assertEqual((len(eee), len(fff)), (60, 60))
        self.assertEqual(list(eee["volume"].iloc[5:8]), [0.0, 0.0, 0.0])
        self.assertEqual(eee["volume"].iloc[8], good["volume"].iloc[8])
        self.assertTrue((fff["volume"] == 0.0).all())
        warn.assert_not_called()

    def test_a_none_volume_is_no_value_for_the_check(self):
        # merkez: a missing value keeps today's behaviour; None is no value, never a reason to refuse (S106's
        # bad_prices). Yahoo never gives one (normalize_ohlcv makes it 0); what _write does with it is unchanged.
        frame = _with(make_ohlcv(rows=5, seed=25).astype({"volume": object}), {(2, "volume"): None})
        refused, refused_volume = [], []
        kept = store._refuse_invalid("GGG.IS", frame, refused, refused_volume)
        self.assertEqual((len(kept), refused, refused_volume), (5, [], []))

    def test_a_candle_with_a_bad_price_and_a_bad_volume_is_counted_once_as_s106(self):
        good = make_ohlcv(rows=60, seed=26)
        fake = FakeProvider(rows=60)
        fake.overrides["HHH.IS"] = _with(good, {(10, "open"): 0.0, (10, "volume"): -1.0, (20, "volume"): -2.0})
        with offline_market(fake), mock.patch.object(store.logger, "warning") as warn:
            self.update(["HHH.IS"], now=NOW)
            stored = store.read("HHH.IS")
        self.assertEqual(len(stored), 58)
        line = _line(warn)
        self.assertEqual(_counts(line), (1, 1))
        self.assertIn(f"HHH.IS {good.index[10]:%Y-%m-%d} open 0.0", line)
        self.assertIn(f"HHH.IS {good.index[20]:%Y-%m-%d} volume -2.0", line)
        self.assertNotIn("volume -1.0", line)


class _Official(unittest.TestCase):
    module = prices
    table = "official_prices"
    amounts = "value, quantity"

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
            self.fail(f"a NaN amount stopped the import: {exc}")
        return got, warn

    def stored(self, columns: str | None = None) -> dict:
        with closing(sqlite3.connect(self.db)) as conn:
            return {r[0]: r[1:] for r in
                    conn.execute(f"SELECT code, {columns or self.amounts} FROM {self.table}")}


class OfficialPricesTest(_Official):
    def setUp(self):
        super().setUp()
        self.inbox = self.root / "bist"
        self.inbox.mkdir()

    def test_new_system_a_bad_value_or_quantity_is_written_as_0_and_the_day_is_kept(self):
        write(self.inbox, NAME, [
            NEW_HEAD, NEW_HEAD_EN,
            new_row("2026-10-01", "THYAO.E"),
            new_row("2026-10-01", "GARAN.E", value="-5"),
            new_row("2026-10-01", "AKBNK.E", value="nan"),
            new_row("2026-10-01", "EREGL.E", value="inf"),
            new_row("2026-10-01", "SISE.E", qty="-3"),
            new_row("2026-10-01", "KCHOL.E", qty="nan"),
            new_row("2026-10-01", "ASELS.E", value="-inf", qty="-1"),
            new_row("2026-10-01", "TUPRS.E", value="0", qty="0"),  # zero is valid
            new_row("2026-10-01", "BIMAS.E", value="", qty=""),  # empty: no value, stored as 0 as before
        ])
        got, warn = self.import_(self.inbox)
        self.assertEqual(self.stored(), {
            "THYAO": (5000.0, 500.0), "GARAN": (0.0, 500.0), "AKBNK": (0.0, 500.0), "EREGL": (0.0, 500.0),
            "SISE": (5000.0, 0.0), "KCHOL": (5000.0, 0.0), "ASELS": (0.0, 0.0), "TUPRS": (0.0, 0.0),
            "BIMAS": (0.0, 0.0)})
        # the day's own prices are kept as they came; only the bad amount is 0
        self.assertEqual(self.stored("open, high, low, close, prev_close")["GARAN"], (10.0, 11.0, 9.0, 10.5, 10.0))
        self.assertEqual((got.files, got.rows, got.rejected, got.invalid, got.prev_close_cleared),
                         (1, 9, [], [], 0))
        self.assertEqual(got.volume_zeroed, [f"{NAME}: {x}" for x in (
            "GARAN 2026-10-01 value -5.0", "AKBNK 2026-10-01 value nan", "EREGL 2026-10-01 value inf",
            "SISE 2026-10-01 quantity -3.0", "KCHOL 2026-10-01 quantity nan",
            "ASELS 2026-10-01 value -inf, quantity -1.0")])
        warn.assert_called_once()
        line = _line(warn)
        self.assertEqual(_counts(line), (0, 6))
        self.assertIn("value or quantity written as 0", line)
        self.assertIn("ASELS 2026-10-01 value -inf, quantity -1.0", line)
        self.assertIn("prev_close not stored: 0", line)  # a0b6264's count stays in the same line

    def test_old_system_a_bad_value_or_quantity_is_written_as_0_and_the_day_is_kept(self):
        path = write(self.inbox, "PP_GUNSONUFIYATHACIM.M.200806.csv", [
            OLD_HEAD, OLD_HEAD_EN,
            old_row("02.06.2008", 1, "THYAO"),
            old_row("02.06.2008", 1, "GARAN", value="-1000"),
            old_row("02.06.2008", 1, "AKBNK", qty="inf"),
            old_row("02.06.2008", 1, "EREGL", value="nan"),  # one session's NaN makes the day's sum NaN
            old_row("02.06.2008", 2, "EREGL"),
            old_row("02.06.2008", 1, "ISCTR", value="", qty="0"),  # empty and zero: 0, as before
        ])
        got = prices.read_file(path)
        self.assertEqual([(r.code, r.close, r.value, r.quantity) for r in got.rows], [
            ("AKBNK", 8.02, 1000.0, 0.0), ("EREGL", 8.02, 0.0, 200.0), ("GARAN", 8.02, 0.0, 100.0),
            ("ISCTR", 8.02, 0.0, 0.0), ("THYAO", 8.02, 1000.0, 100.0)])
        self.assertEqual(got.invalid, [])
        self.assertEqual(got.volume_zeroed, ["AKBNK 2008-06-02 quantity inf", "EREGL 2008-06-02 value nan",
                                             "GARAN 2008-06-02 value -1000.0"])

    def test_a_bad_price_still_refuses_the_row_and_each_rewrite_is_counted(self):
        write(self.inbox, NAME, [
            NEW_HEAD, NEW_HEAD_EN,
            new_row("2026-10-01", "THYAO.E"),
            new_row("2026-10-01", "SISE.E", close="-5", value="nan"),  # its price refuses it: S106's, counted once
            new_row("2026-10-01", "KCHOL.E", prev="-1", value="-5"),  # kept: prev_close NULL and value 0, both counted
            new_row("2026-10-01", "AKBNK.E", prev="-1"),  # a0b6264: kept, prev_close NULL
        ])
        got, warn = self.import_(self.inbox)
        self.assertEqual(self.stored("prev_close, value, quantity"), {
            "THYAO": (10.0, 5000.0, 500.0), "KCHOL": (None, 0.0, 500.0), "AKBNK": (None, 5000.0, 500.0)})
        self.assertEqual(got.invalid, [f"{NAME}: SISE 2026-10-01 close -5.0"])
        self.assertEqual(got.volume_zeroed, [f"{NAME}: KCHOL 2026-10-01 value -5.0"])
        self.assertEqual(got.prev_close_cleared, 2)
        warn.assert_called_once()
        line = _line(warn)
        self.assertEqual(_counts(line), (1, 1))
        self.assertIn("prev_close not stored: 2", line)

    def test_the_check_itself(self):
        self.assertEqual(prices.bad_volumes(value=0.0, quantity=None), "")  # zero valid, None no value
        self.assertEqual(prices.bad_volumes(value=1e12, quantity=-0.0), "")
        self.assertEqual(prices.bad_volumes(value=-0.5, quantity=math.nan), "value -0.5, quantity nan")
        self.assertEqual(prices.bad_volumes(value=math.inf, quantity=-math.inf), "value inf, quantity -inf")
        self.assertEqual([prices.volume_or_zero(v) for v in (-0.5, math.nan, math.inf, -math.inf, 0.0, 12.5, None)],
                         [0.0, 0.0, 0.0, 0.0, 0.0, 12.5, None])


class OfficialIndicesTest(_Official):
    module = indices
    table = "official_indices"
    amounts = "value"

    def write(self, *rows):
        write_index(self.root / "bist_endeks" / "202610", "PP_GUNSONUENDEKS_M.csv",
                    ["Günsonu Endeks - Aylık", "", INDEX_HEAD, *rows], encoding="utf-16")

    def test_a_bad_traded_value_is_written_as_0_and_the_day_is_kept(self):
        self.write(index_row("01/10/2026", "XU100", "12249.04"),
                   index_row("01/10/2026", "XU030", "13000", value="-5"),
                   index_row("01/10/2026", "XU050", "11000", value="inf"),
                   index_row("01/10/2026", "XUTUM", "15000", value="nan"),
                   index_row("01/10/2026", "XBANK", "9000", value="0"),  # zero is valid
                   index_row("01/10/2026", "XUSIN", "8000", value=""))  # empty: no value, stored as 0 as before
        got, warn = self.import_(self.root / "bist_endeks")
        self.assertEqual(self.stored("close, value"), {
            "XU100": (12249.04, 1000.0), "XU030": (13000.0, 0.0), "XU050": (11000.0, 0.0),
            "XUTUM": (15000.0, 0.0), "XBANK": (9000.0, 0.0), "XUSIN": (8000.0, 0.0)})
        self.assertEqual((got.rows, got.invalid), (6, []))
        self.assertEqual(got.volume_zeroed, [f"{KEY}: XU030 2026-10-01 value -5.0",
                                             f"{KEY}: XU050 2026-10-01 value inf",
                                             f"{KEY}: XUTUM 2026-10-01 value nan"])
        warn.assert_called_once()
        line = _line(warn)
        self.assertEqual(_counts(line), (0, 3))
        self.assertIn("traded value written as 0", line)
        self.assertIn("XU030 2026-10-01 value -5.0", line)

    def test_a_bad_traded_value_leaves_no_gap_in_the_xu100_return_index(self):
        # merkez's reason (06.12.2026): stats.return_index reads return_close from these rows; a refused row would be
        # a gap day, and K-134 counts a gap as "ölçülemedi"
        self.write(index_row("01/10/2026", "XU100", "12249.04"),
                   index_row("01/10/2026", "XU100_CFNNTLTL", "30000.5", kind="Getiri"),
                   index_row("02/10/2026", "XU100", "12300.5", value="nan"),
                   index_row("02/10/2026", "XU100_CFNNTLTL", "30126.25", kind="Getiri"))
        got, _ = self.import_(self.root / "bist_endeks")
        days = [pd.Timestamp("2026-10-01"), pd.Timestamp("2026-10-02")]
        self.assertEqual(stats.return_index(self.db).to_dict(), dict(zip(days, (30000.5, 30126.25))))
        self.assertEqual(stats.price_index(self.db).to_dict(), dict(zip(days, (12249.04, 12300.5))))
        self.assertEqual(got.volume_zeroed, [f"{KEY}: XU100 2026-10-02 value nan"])

    def test_old_format_a_bad_traded_value_is_written_as_0_and_the_day_is_kept(self):
        path = write_index(self.root / "bist_endeks" / "201001", "PP_GUNSONUENDEKSHACIM.M.201001.csv", [
            INDEX_OLD_HEAD, INDEX_OLD_EN,
            "04.01.2010;1;XU100;1;1;52490.47;52410.14;53299.43;69149.55;52818.57;1005216408.01;396478182",
            "04.01.2010;1;XU030;1;1;60000;59000;61000;70000;;-5;1",
            "04.01.2010;1;XUTUM;1;1;40000;39000;41000;50000;;nan;1",
            "04.01.2010;2;XUTUM;1;1;40100;39000;41000;50100;;1000;1",  # one session's NaN makes the sum NaN
            "04.01.2010;1;XBANK;1;1;90000;89000;91000;95000;;;1",  # empty traded value: 0, as before
        ])
        got = indices.read_file(path)
        self.assertEqual([(r.code, r.value) for r in got.rows],
                         [("XBANK", 0.0), ("XU030", 0.0), ("XU100", 1005216408.01), ("XUTUM", 0.0)])
        self.assertEqual(got.invalid, [])
        self.assertEqual(got.volume_zeroed, ["XU030 2010-01-04 value -5.0", "XUTUM 2010-01-04 value nan"])

    def test_a_bad_index_value_still_refuses_the_row_counted_once_as_s106(self):
        self.write(index_row("01/10/2026", "XU100", "12249.04"),
                   index_row("01/10/2026", "XU030", "-13000", value="nan"))
        got, warn = self.import_(self.root / "bist_endeks")
        self.assertEqual(sorted(self.stored()), ["XU100"])
        self.assertEqual(got.invalid, [f"{KEY}: XU030 2026-10-01 close -13000.0, low -13000.0, high -13000.0"])
        self.assertEqual(got.volume_zeroed, [])
        self.assertEqual(_counts(_line(warn)), (1, 0))


if __name__ == "__main__":
    unittest.main()
