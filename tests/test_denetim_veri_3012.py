"""Audit of 30.12.2026: a missing week, mixed publication time formats."""

import tempfile
import unittest
from pathlib import Path

import pandas as pd

from core.reports import weekly_series as ws


class WeekGapTest(unittest.TestCase):
    def rows(self, *weeks):
        return [{"hafta": w, "Veri doğruluğu": ws.OK, "not": ""} for w in weeks]

    def test_a_missing_week_breaks_the_streak(self):
        weeks, holds, _ = ws.two_source(self.rows("2026-11-14", "2026-11-21", "2026-12-19", "2026-12-26"))
        self.assertEqual((weeks, holds), (2, False))

    def test_a_late_measurement_still_counts_for_its_week(self):
        weeks, holds, _ = ws.two_source(self.rows("2026-12-05", "2026-12-13", "2026-12-19", "2026-12-26"))
        self.assertEqual((weeks, holds), (4, True))

    def test_two_measurements_of_one_week_count_once(self):
        weeks, holds, _ = ws.two_source(self.rows("2026-12-05", "2026-12-12", "2026-12-13", "2026-12-19"))
        self.assertEqual((weeks, holds), (3, False))

    def test_a_week_that_cannot_be_read_ends_the_streak(self):
        weeks, holds, _ = ws.two_source(self.rows("2026-12-05", "12.12.2026", "2026-12-19", "2026-12-26"))
        self.assertEqual((weeks, holds), (2, False))


class PublishedAtTest(unittest.TestCase):
    def test_a_time_of_a_clock_change_night_is_read(self):
        from core.fundamentals import store

        for raw in ("2015-11-08T03:30:00", "2015-03-29T03:30:00"):
            data = pd.DataFrame([{"symbol": "THYAO", "item": "x", "period_end": "2014-12-31", "value": "1",
                                  "consolidated": "1", "published_at": raw}])
            with self.subTest(raw=raw):
                self.assertEqual(len(store._usable(data, "THYAO", "x")), 1)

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
