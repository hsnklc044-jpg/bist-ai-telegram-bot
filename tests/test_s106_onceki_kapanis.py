"""S106 correction (merkez, 05.12.2026, task 7 (b)): a row is refused only when the day's own prices (open, high, low,
close) are bad. A bad prev_close (zero or below, NaN, ±infinite) no longer drops the day: it is stored as NULL, "no
value" (official_prices.prev_close takes NULL; 2,341 rows are NULL today), and counted apart from the refused rows in
the same WARNING line ("prev_close not stored: n"). No schema change; rows already stored are not touched.

Why (task 7 (a), read only): official.db holds 349 rows with a negative prev_close, all from 1988-01-04 to 1999-05-26
and all exactly -0.001. In their source files the first session's ONCEKI KAPANIS FIYAT is "-1" (one digit, a sign
in the file itself; the second session's field is an ordinary price), and the reader divides pre-2005 prices by 1 000.
So the files say "no previous close"; S106 as first written would have dropped those 349 days with valid closes.
Synthetic files and temporary databases only."""

from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest import mock

from core.official import prices
from tests.test_official_prices import (
    NEW_HEAD,
    NEW_HEAD_EN,
    OLD_HEAD,
    OLD_HEAD_EN,
    new_row,
    old_row,
    write,
)

NAME = "PP_GUNSONUFIYATHACIM.M.202610.csv"


class _Import(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.inbox = Path(tmp.name) / "bist"
        self.inbox.mkdir()
        self.db = Path(tmp.name) / "official.db"

    def import_(self):
        with mock.patch.object(prices.logger, "warning") as warn:
            got = prices.import_folder(self.inbox, db=self.db)
        return got, warn

    def stored(self) -> dict:
        with closing(sqlite3.connect(self.db)) as conn:
            return {code: (close, prev) for code, close, prev in
                    conn.execute("SELECT code, close, prev_close FROM official_prices")}


class PrevCloseTest(_Import):
    def test_a_negative_prev_close_is_stored_as_null_and_the_day_is_kept(self):
        write(self.inbox, NAME, [NEW_HEAD, NEW_HEAD_EN, new_row("2026-10-01", "THYAO.E"),
                                 new_row("2026-10-01", "KCHOL.E", close="12.5", prev="-1")])
        got, warn = self.import_()
        self.assertEqual(self.stored(), {"THYAO": (10.5, 10.0), "KCHOL": (12.5, None)})
        self.assertEqual((got.rows, got.invalid, got.prev_close_cleared), (2, [], 1))
        warn.assert_called_once()
        args = warn.call_args.args
        self.assertIn("prev_close not stored: 1", args[0] % args[1:])

    def test_nan_and_infinite_prev_close_are_no_value_too(self):
        write(self.inbox, NAME, [NEW_HEAD, NEW_HEAD_EN, new_row("2026-10-01", "GARAN.E", prev="nan"),
                                 new_row("2026-10-01", "EREGL.E", prev="inf")])
        got, _ = self.import_()
        self.assertEqual(self.stored(), {"GARAN": (10.5, None), "EREGL": (10.5, None)})
        self.assertEqual((got.invalid, got.prev_close_cleared), ([], 2))

    def test_the_old_files_first_session_minus_one_keeps_the_day(self):
        # as AKYO 26.05.1999 in the real file: session 1 says "-1", session 2 an ordinary price (that day's own)
        path = write(self.inbox, "PP_GUNSONUFIYATHACIM.M.199905.csv", [
            OLD_HEAD, OLD_HEAD_EN,
            old_row("26.05.1999", 1, "AKYO", low="1200", high="1300", prev="-1", close="1250", bist100=""),
            old_row("26.05.1999", 2, "AKYO", low="1240", high="1310", prev="1250", close="1300", bist100="")])
        got = prices.read_file(path)
        self.assertEqual(got.invalid, [])
        self.assertEqual(len(got.rows), 1)
        row = got.rows[0]
        self.assertIsNone(row.prev_close)  # was -0.001: "-1" divided by OLD_PRICE
        self.assertAlmostEqual(row.close, 1.3)  # the last session's close, ÷ 1 000 before 2005, as before
        self.assertEqual(got.prev_close_cleared, 1)

    def test_a_bad_own_price_still_refuses_the_row(self):
        write(self.inbox, NAME, [NEW_HEAD, NEW_HEAD_EN, new_row("2026-10-01", "THYAO.E"),
                                 new_row("2026-10-01", "SISE.E", close="-5", prev="-1")])
        got, warn = self.import_()
        self.assertEqual(sorted(self.stored()), ["THYAO"])
        self.assertEqual(got.invalid, [f"{NAME}: SISE 2026-10-01 close -5.0"])
        self.assertEqual(got.prev_close_cleared, 0)  # counted once, as a refused row
        args = warn.call_args.args
        self.assertIn("prev_close not stored: 0", args[0] % args[1:])

    def test_the_schema_is_unchanged(self):
        write(self.inbox, NAME, [NEW_HEAD, NEW_HEAD_EN, new_row("2026-10-01", "THYAO.E")])
        self.import_()
        with closing(sqlite3.connect(self.db)) as conn:
            columns = [(r[1], r[2], r[3]) for r in conn.execute("PRAGMA table_info(official_prices)")]
        self.assertIn(("prev_close", "REAL", 0), columns)  # nullable, as it was
        self.assertEqual([c[0] for c in columns], ["code", "date", "open", "high", "low", "close", "prev_close",
                                                   "value", "quantity", "bist100", "bist30", "corp_action", "file"])


if __name__ == "__main__":
    unittest.main()
