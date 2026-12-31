"""Audit of 30.12.2026: a late-booked trade, a missing week, mixed publication time formats."""

import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import pandas as pd

from core.infrastructure.exceptions import PersonalFileError
from core.ledger.book import Entry
from core.reports import weekly_series as ws
from core.reports.daily import marks_path, performance_index, read_equity, record_equity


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

    def test_a_buy_booked_after_the_report_is_not_a_loss(self):
        entries = [Entry(date(2026, 12, 21), "real", "THYAO.IS", "buy", 100, 100.0, id=1),
                   Entry(date(2026, 12, 22), "real", "THYAO.IS", "buy", 100, 100.0, id=2)]
        got = self.growth([(date(2026, 12, 21), 10000, 1), (date(2026, 12, 22), 10000, 1),
                           (date(2026, 12, 23), 20000, 2)], entries)
        self.assertEqual(got, [1.0, 1.0, 1.0])

    def test_a_late_buy_ends_where_a_buy_typed_in_time_ends(self):
        # auditor's K-4: 100 shares, 100 more bought at the close of the 22nd, typed after that day's record
        entries = [Entry(date(2026, 12, 21), "real", "THYAO.IS", "buy", 100, 100.0, id=1)]
        for close in (90.0, 97.0, 100.0, 103.0, 110.0):
            with self.subTest(close=close):
                self.path.unlink(missing_ok=True)
                marks_path(self.path).unlink(missing_ok=True)
                bought = [*entries, Entry(date(2026, 12, 22), "real", "THYAO.IS", "buy", 100, close, id=2)]
                late = self.growth([(date(2026, 12, 21), 10000, 1), (date(2026, 12, 22), 100 * close, 1),
                                    (date(2026, 12, 23), 200 * close, 2)], bought)
                in_time = self.growth([(date(2026, 12, 21), 10000, 1), (date(2026, 12, 22), 200 * close, 2),
                                       (date(2026, 12, 23), 200 * close, 2)], bought)
                self.assertEqual(late, in_time)

    def test_a_buy_typed_several_records_late_ends_where_it_should(self):
        # bought at 103, typed three records later at 106: the total is 21200 / (10000 + 10300)
        entries = [Entry(date(2026, 12, 21), "real", "THYAO.IS", "buy", 100, 100.0, id=1),
                   Entry(date(2026, 12, 22), "real", "THYAO.IS", "buy", 100, 103.0, id=2)]
        got = self.growth([(date(2026, 12, 21), 10000, 1), (date(2026, 12, 22), 10300, 1),
                           (date(2026, 12, 23), 10400, 1), (date(2026, 12, 24), 10500, 1),
                           (date(2026, 12, 25), 21200, 2)], entries)
        self.assertEqual(got[-1], round(21200 / 20300, 6))
        self.assertGreater(min(got), 0.99)  # no false loss on the days between

    def test_a_buy_of_the_first_record_day_typed_later_is_no_gain(self):
        entries = [Entry(date(2026, 12, 18), "real", "THYAO.IS", "buy", 100, 100.0, id=1),
                   Entry(date(2026, 12, 21), "real", "THYAO.IS", "buy", 100, 100.0, id=2)]
        got = self.growth([(date(2026, 12, 21), 10000, 1), (date(2026, 12, 22), 20000, 2)], entries)
        self.assertEqual(got, [1.0, 1.0])

    def test_a_share_swap_typed_late_moves_no_money(self):
        # 100 A sold and 110 B bought for the same money on the 22nd, both typed after the record
        for close in (110.0, 90.0):
            with self.subTest(close=close):
                self.path.unlink(missing_ok=True)
                marks_path(self.path).unlink(missing_ok=True)
                entries = [Entry(date(2026, 12, 21), "real", "THYAO.IS", "buy", 100, 100.0, id=1),
                           Entry(date(2026, 12, 22), "real", "THYAO.IS", "sell", 100, close, id=2),
                           Entry(date(2026, 12, 22), "real", "ASELS.IS", "buy", close, 100.0, id=3)]
                got = self.growth([(date(2026, 12, 21), 10000, 1), (date(2026, 12, 22), 100 * close, 1),
                                   (date(2026, 12, 23), 100 * close, 3)], entries)
                self.assertEqual(got, [1.0, close / 100, close / 100])

    def test_trades_of_one_day_typed_on_different_evenings_stay_apart(self):
        # a buy typed after the first record and a sale typed after the second: neither is a gain
        entries = [Entry(date(2026, 12, 21), "real", "THYAO.IS", "buy", 100, 100.0, id=1),
                   Entry(date(2026, 12, 22), "real", "ASELS.IS", "buy", 100, 100.0, id=2),
                   Entry(date(2026, 12, 22), "real", "THYAO.IS", "sell", 50, 100.0, id=3)]
        got = self.growth([(date(2026, 12, 21), 10000, 1), (date(2026, 12, 22), 10000, 1),
                           (date(2026, 12, 23), 20000, 2), (date(2026, 12, 24), 15000, 3)], entries)
        self.assertEqual(got, [1.0, 1.0, 1.0, 1.0])

    def test_the_fee_of_a_late_buy_is_a_cost_on_the_day_it_is_seen(self):
        entries = [Entry(date(2026, 12, 21), "real", "THYAO.IS", "buy", 100, 100.0, id=1),
                   Entry(date(2026, 12, 22), "real", "THYAO.IS", "buy", 100, 100.0, fee=50.0, id=2)]
        got = self.growth([(date(2026, 12, 21), 10000, 1), (date(2026, 12, 22), 10000, 1),
                           (date(2026, 12, 23), 20000, 2)], entries)
        self.assertEqual(got, [1.0, 1.0, round(20000 / 20050, 6)])

    def test_a_late_buy_and_its_late_sale_keep_the_gain_between_them(self):
        # bought at 100 and sold at 110 on the 22nd, both typed after the record: 1000 earned on 10000
        entries = [Entry(date(2026, 12, 21), "real", "THYAO.IS", "buy", 100, 100.0, id=1),
                   Entry(date(2026, 12, 22), "real", "ASELS.IS", "buy", 100, 100.0, id=2),
                   Entry(date(2026, 12, 22), "real", "ASELS.IS", "sell", 100, 110.0, id=3)]
        got = self.growth([(date(2026, 12, 21), 10000, 1), (date(2026, 12, 22), 10000, 1),
                           (date(2026, 12, 23), 10000, 3)], entries)
        self.assertEqual(got, [1.0, 1.0, 1.1])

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

    def test_a_dividend_typed_a_day_late_stays_on_its_own_day(self):
        # the price already fell on the ex-date, whether or not the dividend was typed (auditor's K-3)
        entries = [Entry(date(2026, 12, 21), "real", "THYAO.IS", "buy", 100, 100.0, id=1),
                   Entry(date(2026, 12, 22), "real", "THYAO.IS", "dividend", 100, 5.0, id=2)]
        got = self.growth([(date(2026, 12, 21), 10000, 1), (date(2026, 12, 22), 9500, 1),
                           (date(2026, 12, 23), 9500, 2)], entries)
        self.assertEqual(got, [1.0, 1.0, 1.0])

    def test_rights_typed_a_day_late_leave_no_lasting_loss(self):
        # 100 shares at 10, 100 new ones at 1: 5.50 after the ex-date; the total must come back to 1.0
        entries = [Entry(date(2026, 12, 21), "real", "THYAO.IS", "buy", 100, 10.0, id=1),
                   Entry(date(2026, 12, 22), "real", "THYAO.IS", "rights", 100, 1.0, id=2)]
        got = self.growth([(date(2026, 12, 21), 1000, 1), (date(2026, 12, 22), 550, 1),
                           (date(2026, 12, 23), 1100, 2)], entries)
        self.assertEqual(got[-1], 1.0)

    def test_the_marks_are_backed_up(self):
        from core.backup import PERSONAL_FILES
        from core.config.paths import EQUITY_LOG_FILE

        self.assertIn(EQUITY_LOG_FILE.with_name("equity_log_marks.csv"), PERSONAL_FILES)


class DamagedMarksTest(unittest.TestCase):
    """The marks belong to the real account only (auditor's K-2)."""

    DAMAGED = {"empty": "", "half a row": "date,account,last_id\n2026-12-21,re", "not a number":
               "date,account,last_id\n2026-12-21,real,x\n"}

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "equity_log.csv"
        self.marks = self.path.with_name("equity_log_marks.csv")

    def damage(self, text):
        self.path.unlink(missing_ok=True)
        self.marks.write_text(text, encoding="utf-8")

    def test_the_paper_row_is_written_and_read(self):
        for name, text in self.DAMAGED.items():
            with self.subTest(name):
                self.damage(text)
                record_equity(self.path, date(2026, 12, 22), "paper", 100000.0, 100000.0, 0.0, 0, last_id=1)
                self.assertEqual(list(read_equity(self.path, "paper")), [100000.0])
                self.assertEqual(self.marks.read_text(encoding="utf-8"), text)  # left as it was

    def test_the_paper_row_needs_no_marks_file(self):
        record_equity(self.path, date(2026, 12, 22), "paper", 100000.0, 100000.0, 0.0, 0, last_id=1)
        self.assertFalse(self.marks.exists())

    def test_the_real_row_still_stops_before_anything_is_written(self):
        for name, text in self.DAMAGED.items():
            with self.subTest(name):
                self.damage(text)
                with self.assertRaises(PersonalFileError) as ctx:
                    record_equity(self.path, date(2026, 12, 22), "real", 10000.0, 0.0, 10000.0, 1, last_id=1)
                self.assertIn("equity_log_marks.csv", str(ctx.exception))
                self.assertFalse(self.path.exists())

    def test_the_portfolio_report_still_shows_the_paper_account(self):
        from core.reports import portfolio_health
        from tests.helpers import make_ohlcv

        paper = Entry(date(2026, 12, 21), "paper", "THYAO.IS", "buy", 10, 100.0, id=1)
        for account in ("real", "paper"):
            record_equity(self.path, date(2026, 12, 21), account, 10000.0, 0.0, 10000.0, 1)
        self.marks.write_text("", encoding="utf-8")
        with mock.patch("core.config.paths.EQUITY_LOG_FILE", self.path), \
                mock.patch("core.ledger.book.load_ledger", return_value=[paper]), \
                mock.patch("core.reports.daily.adjusted_bars", side_effect=lambda s: make_ohlcv(rows=60)), \
                mock.patch("core.reports.daily.raw_bars", side_effect=lambda s: make_ohlcv(rows=60)), \
                mock.patch("core.market.macro.load_cpi", side_effect=OSError("yok")), \
                mock.patch("core.market.macro.load_usdtry", side_effect=OSError("yok")):
            text = portfolio_health.report(date(2026, 12, 22))
        self.assertIn("equity_log_marks.csv", text)
        self.assertIn("Sanal hesap", text)

    def test_the_health_check_names_the_damaged_marks(self):
        from core.reports import health

        for name, text in self.DAMAGED.items():
            with self.subTest(name):
                self.damage(text)
                record_equity(self.path, date(2026, 12, 22), "paper", 100000.0, 100000.0, 0.0, 0)
                with mock.patch.object(health, "EQUITY_LOG_FILE", self.path):
                    readers = {p: r for p, r in health._personal_readers().items() if Path(p).parent == self.path.parent}
                check = health.personal_files_check(readers)
                self.assertEqual(check.state, health.CRIT)
                self.assertIn("equity_log_marks.csv", check.text)

    def test_the_health_check_knows_the_columns(self):
        from core.config.paths import EQUITY_LOG_FILE
        from core.reports import health

        self.assertEqual(health.SCHEMAS[EQUITY_LOG_FILE.with_name("equity_log_marks.csv")],
                         ({"date", "account", "last_id"},))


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
