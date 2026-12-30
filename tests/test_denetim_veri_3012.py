"""Audit of 30.12.2026: a late-booked trade, a missing week, mixed publication time formats."""

import tempfile
import unittest
from datetime import date
from pathlib import Path

import pandas as pd

from core.ledger.book import Entry
from core.reports import weekly_series as ws
from core.reports.daily import performance_index, read_equity, record_equity


class LateTradeTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "equity_log.csv"

    def growth(self, values_and_ids, entries):
        for day, value, last_id in values_and_ids:
            record_equity(self.path, day, "real", value, 0.0, value, 1, last_id=last_id)
        return list(performance_index(read_equity(self.path, "real"), entries, "real").round(6))

    def test_a_sale_booked_after_the_report_is_not_a_loss(self):
        entries = [Entry(date(2026, 12, 21), "real", "THYAO.IS", "buy", 100, 100.0, id=1),
                   Entry(date(2026, 12, 22), "real", "THYAO.IS", "sell", 50, 100.0, id=2)]
        got = self.growth([(date(2026, 12, 21), 10000, 1), (date(2026, 12, 22), 10000, 1),
                           (date(2026, 12, 23), 5000, 2)], entries)
        self.assertEqual(got, [1.0, 1.0, 1.0])

    def test_rows_without_a_mark_keep_the_date_rule(self):
        entries = [Entry(date(2026, 12, 22), "real", "THYAO.IS", "buy", 50, 100.0, id=1)]
        got = self.growth([(date(2026, 12, 21), 10000, None), (date(2026, 12, 22), 15000, None)], entries)
        self.assertEqual(got, [1.0, 1.0])

    def test_the_first_marked_row_does_not_count_a_late_trade_twice(self):
        entries = [Entry(date(2026, 12, 21), "real", "THYAO.IS", "buy", 100, 100.0, id=1),
                   Entry(date(2026, 12, 22), "real", "THYAO.IS", "sell", 50, 100.0, id=2)]
        got = self.growth([(date(2026, 12, 21), 10000, None), (date(2026, 12, 22), 10000, 1),
                           (date(2026, 12, 23), 5000, 2)], entries)
        self.assertEqual(got, [1.0, 1.0, 1.0])

    def test_a_later_record_shows_the_trade_did_not_exist_for_an_unmarked_one(self):
        entries = [Entry(date(2026, 12, 21), "real", "THYAO.IS", "buy", 100, 100.0, id=1),
                   Entry(date(2026, 12, 22), "real", "THYAO.IS", "sell", 50, 100.0, id=2)]
        got = self.growth([(date(2026, 12, 21), 10000, None), (date(2026, 12, 22), 10000, None),
                           (date(2026, 12, 23), 10000, 1), (date(2026, 12, 24), 5000, 2)], entries)
        self.assertEqual(got, [1.0, 1.0, 1.0, 1.0])

    def test_closed_history_typed_later_is_not_todays_return(self):
        entries = [Entry(date(2025, 1, 6), "real", "ASELS.IS", "buy", 100, 100.0, id=2),
                   Entry(date(2025, 2, 6), "real", "ASELS.IS", "sell", 100, 150.0, id=3)]
        got = self.growth([(date(2026, 12, 21), 10000, 1), (date(2026, 12, 22), 10000, 3)], entries)
        self.assertEqual(got, [1.0, 1.0])

    def test_a_rerun_of_the_same_day_replaces_its_mark(self):
        self.growth([(date(2026, 12, 22), 10000, 1), (date(2026, 12, 22), 5000, 2)], [])
        self.assertEqual(read_equity(self.path, "real").attrs["last_ids"], {pd.Timestamp("2026-12-22"): 2})

    def test_the_marks_are_backed_up(self):
        from core.backup import PERSONAL_FILES
        from core.config.paths import EQUITY_LOG_FILE

        self.assertIn(EQUITY_LOG_FILE.with_name("equity_log_marks.csv"), PERSONAL_FILES)


class WeekGapTest(unittest.TestCase):
    def rows(self, *weeks):
        return [{"hafta": w, "Veri doğruluğu": ws.OK, "not": ""} for w in weeks]

    def test_a_missing_week_breaks_the_streak(self):
        weeks, holds, _ = ws.two_source(self.rows("2026-11-14", "2026-11-21", "2026-12-19", "2026-12-26"))
        self.assertEqual((weeks, holds), (2, False))

    def test_a_late_measurement_still_counts_for_its_week(self):
        weeks, holds, _ = ws.two_source(self.rows("2026-12-05", "2026-12-13", "2026-12-19", "2026-12-26"))
        self.assertEqual((weeks, holds), (4, True))


class PublishedAtTest(unittest.TestCase):
    def test_mixed_formats_in_the_file_are_read_and_new_rows_are_stored_one_way(self):
        from core.fundamentals import store

        base = {"symbol": "THYAO", "period_end": "2026-09-30", "item": store.CORE_ITEMS[0], "value": "1",
                "unit": "TL", "consolidated": "1", "inflation_adjusted": "1", "source": "test"}
        clean, why = store._check({**base, "published_at": "2026-11-09T15:30:00+00:00"})
        self.assertEqual((why, clean["published_at"]), ("", "2026-11-09T18:30:00"))
        data = pd.DataFrame([{**base, "published_at": p, "recorded_at": ""}
                             for p in ("2026-11-09T18:30:00", "2026-11-09T18:30:00+03:00")])
        self.assertEqual(len(store._usable(data, "THYAO", store.CORE_ITEMS[0])), 2)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "f.csv"
            data.reindex(columns=store.COLUMNS, fill_value="").to_csv(path, index=False, encoding="utf-8")
            self.assertIn("son yayın 09.11.2026", store.status_text(path=path))

    def test_an_evening_publication_is_usable_the_next_day_not_the_day_after(self):
        from core.fundamentals import store

        for raw in ("2026-11-09T22:00:00", "2026-11-09T22:00:00+03:00"):
            data = pd.DataFrame([{"symbol": "THYAO", "item": "x", "period_end": "2026-09-30", "value": "1",
                                  "consolidated": "1", "published_at": raw}])
            with self.subTest(raw=raw):
                self.assertEqual(store._usable(data, "THYAO", "x")["usable"].iloc[0], pd.Timestamp("2026-11-10"))

    def test_the_same_publication_written_two_ways_is_one_row(self):
        from core.fundamentals import store

        a = {"symbol": "THYAO", "period_end": "2026-09-30", "item": "x", "consolidated": "1"}
        self.assertEqual(store._key({**a, "published_at": "2026-11-09T18:30:00+03:00"}),
                         store._key({**a, "published_at": "2026-11-09T18:30:00"}))


if __name__ == "__main__":
    unittest.main()
