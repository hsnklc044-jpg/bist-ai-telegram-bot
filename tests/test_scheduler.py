import asyncio
import unittest
from datetime import datetime, time
from types import SimpleNamespace
from unittest import mock

from telegram.ext import ApplicationBuilder

from bot import scheduler
from core.market.calendar import ISTANBUL


def _app():
    return ApplicationBuilder().token("123:ABC").build()


class ReportTimeTest(unittest.TestCase):
    def test_parses_istanbul_time(self):
        self.assertEqual(scheduler.report_time("18:30"), time(18, 30, tzinfo=ISTANBUL))

    def test_unset_means_off(self):
        self.assertIsNone(scheduler.report_time(""))

    def test_rejects_garbage(self):
        with self.assertRaises(ValueError):
            scheduler.report_time("akşam")


class ScheduleTest(unittest.TestCase):
    def test_off_by_default(self):
        app = _app()

        with mock.patch.dict("os.environ", {scheduler.ENV: ""}):
            self.assertFalse(scheduler.schedule_daily_report(app))

        self.assertEqual(app.job_queue.get_jobs_by_name(scheduler.JOB_NAME), ())

    def test_weekday_job_when_set(self):
        app = _app()

        with mock.patch.dict("os.environ", {scheduler.ENV: "18:30"}):
            self.assertTrue(scheduler.schedule_daily_report(app))

        jobs = app.job_queue.get_jobs_by_name(scheduler.JOB_NAME)
        self.assertEqual(len(jobs), 1)

    def test_missed_report_is_caught_up_once_after_a_restart(self):
        # a server restarting at 18:31 must not lose the day's report; the run itself
        # sends nothing when that data day already went out (core/reports/runs.py)
        app = _app()
        with mock.patch.dict("os.environ", {scheduler.ENV: "18:30"}):
            scheduler.schedule_daily_report(app)
        catchup = app.job_queue.get_jobs_by_name(scheduler.CATCHUP_JOB)
        self.assertEqual(len(catchup), 1)
        self.assertIs(catchup[0].callback, scheduler.daily_report_job)

    def test_no_catch_up_when_off(self):
        app = _app()
        with mock.patch.dict("os.environ", {scheduler.ENV: ""}):
            scheduler.schedule_daily_report(app)
        self.assertEqual(app.job_queue.jobs(), ())

    def test_job_runs_the_daily_report_and_sends(self):
        with mock.patch("core.reports.daily.main", return_value=0) as run:
            asyncio.run(scheduler.daily_report_job(SimpleNamespace()))

        run.assert_called_once_with(["--send", "--log-dir", "logs"])


class ReportWatchTest(unittest.TestCase):
    def setUp(self):
        import tempfile
        from pathlib import Path

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        patcher = mock.patch("core.config.paths.LOG_DIR", Path(tmp.name))
        patcher.start()
        self.addCleanup(patcher.stop)

    def _run(self, checks):
        from core.reports import health

        sent = []

        async def send_message(chat_id, text):
            sent.append((chat_id, text))

        context = SimpleNamespace(bot=SimpleNamespace(send_message=send_message), job=SimpleNamespace(chat_id=777))
        with mock.patch.object(health, "health_checks", return_value=checks):
            asyncio.run(scheduler.report_watch_job(context))
        return sent

    def test_registered_on_weekdays(self):
        app = _app()
        self.assertTrue(scheduler.schedule_report_watch(app, 777))
        self.assertEqual(len(app.job_queue.get_jobs_by_name(scheduler.WATCH_JOB)), 1)
        self.assertTrue(scheduler.schedule_heartbeat(app))
        self.assertEqual(len(app.job_queue.get_jobs_by_name(scheduler.HEARTBEAT_JOB)), 1)

    def test_silent_when_report_went_out(self):
        from core.reports import health

        self.assertEqual(self._run([health.Check("Günlük rapor", health.OK, "x")]), [])

    def test_warns_when_missing_or_unknown(self):
        from core.reports import health

        for state in (health.CRIT, health.WARN, health.UNKNOWN):
            with self.subTest(state=state):
                import shutil

                from core.config import paths

                shutil.rmtree(paths.LOG_DIR, ignore_errors=True)  # fresh alert state
                sent = self._run([health.Check("Günlük rapor", state, "x")])
                self.assertEqual(sent[0][0], 777)
                self.assertIn("Günlük rapor", sent[0][1])
                self.assertIn("Etkisi:", sent[0][1])
                self.assertIn("Yapılacak:", sent[0][1])

    def test_other_unknowns_only_in_durum(self):
        from core.reports import health

        self.assertEqual(self._run([health.Check("GitHub araştırması", health.UNKNOWN, "x")]), [])


class AlertDedupTest(unittest.TestCase):
    def test_same_problem_once_then_after_three_days(self):
        import tempfile
        from datetime import datetime
        from pathlib import Path

        from core.reports import health

        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "alerts.json"
            disk = [health.Check("Disk", health.WARN, "0.8 GB boş")]

            def at(day):
                return datetime(2026, 10, day, 20, tzinfo=ISTANBUL)

            self.assertEqual(len(scheduler.due_alerts(disk, at(26), state)), 1)
            self.assertEqual(scheduler.due_alerts(disk, at(27), state), [])  # not repeated
            self.assertEqual(scheduler.due_alerts(disk, at(28), state), [])
            self.assertEqual(len(scheduler.due_alerts(disk, at(29), state)), 1)  # reminder after 3 days

            worse = [health.Check("Disk", health.CRIT, "0.1 GB boş")]
            self.assertEqual(len(scheduler.due_alerts(worse, at(29), state)), 1)  # escalation is new

            ok = [health.Check("Disk", health.OK, "5 GB")]
            scheduler.due_alerts(ok, at(30), state)  # solved: forgotten
            self.assertEqual(len(scheduler.due_alerts(disk, at(30), state)), 1)  # comes back: sent again


if __name__ == "__main__":
    unittest.main()


class SeverityTest(unittest.TestCase):
    def test_levels(self):
        from bot import scheduler
        from core.reports.health import CRIT, WARN, Check

        self.assertEqual(scheduler.severity(Check("Fiyat veritabanı", CRIT, "")), "KRİTİK")
        self.assertEqual(scheduler.severity(Check("Fiyat veritabanı", WARN, "")), "YÜKSEK")
        self.assertEqual(scheduler.severity(Check("GitHub araştırması", WARN, "")), "DÜŞÜK")
        self.assertEqual(scheduler.severity(Check("Bilinmeyen", CRIT, "")), "ORTA")
        self.assertTrue(set(scheduler.SEVERITY) <= set(scheduler.GUIDANCE))
        self.assertIn("önem: KRİTİK", scheduler._alert_text(Check("Veri şeması", CRIT, "x"), datetime(2026, 10, 26, 20)))


class SleepWakeTest(unittest.TestCase):
    """PC asleep at 20:00 and awake at 20:30: python-telegram-bot's default allows a job only 1 second
    of delay, so the 20:00 check (and the in-bot 18:30 report on a server) was silently skipped."""

    def grace(self, app, name):
        (job,) = app.job_queue.get_jobs_by_name(name)
        return getattr(job.job, "misfire_grace_time", 1)  # unset: the scheduler default, 1 second

    def test_report_watch_runs_after_a_late_wake_up(self):
        app = _app()
        scheduler.schedule_report_watch(app, 777)
        self.assertGreaterEqual(self.grace(app, scheduler.WATCH_JOB), 3 * 3600)

    def test_in_bot_report_runs_after_a_late_wake_up(self):
        app = _app()
        with mock.patch.dict("os.environ", {scheduler.ENV: "18:30"}):
            scheduler.schedule_daily_report(app)
        self.assertGreaterEqual(self.grace(app, scheduler.JOB_NAME), 3 * 3600)


class MacroRefreshTest(unittest.TestCase):
    def test_registered_hourly_and_runs_refresh(self):
        app = _app()
        self.assertTrue(scheduler.schedule_macro_refresh(app))
        self.assertEqual(len(app.job_queue.get_jobs_by_name(scheduler.MACRO_JOB)), 1)
        with mock.patch("core.market.macro.refresh_usd", return_value=2) as refresh:
            asyncio.run(scheduler.macro_refresh_job(SimpleNamespace()))
        refresh.assert_called_once()


class BackupCatchUpTest(unittest.TestCase):
    """v0.99.33: 02.11.2026 had no backup (the report did not run); the always-on bot fills the gap at 21:00."""

    def _run(self, day, have_today):
        import tempfile
        from datetime import date  # noqa: F401
        from pathlib import Path

        from core import backup

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            if have_today:
                (target / f"quantbist_{day:%Y-%m-%d}.zip").write_bytes(b"x")
            made = []
            result = backup.catch_up(day, target=target, create=lambda **kw: made.append(kw) or "yeni")
            return result, made

    def test_missing_backup_is_taken(self):
        from datetime import date

        result, made = self._run(date(2026, 11, 2), have_today=False)
        self.assertEqual(result, "yeni")
        self.assertEqual(len(made), 1)

    def test_existing_backup_is_left_alone(self):
        from datetime import date

        self.assertEqual(self._run(date(2026, 11, 3), have_today=True), (None, []))

    def test_weekend_and_holiday_backup_is_taken(self):
        """K-127 (28.11.2026): hafta sonu ve tatilde de alınır (eskiden yalnız seans günü). Son yedeği her an
        24 saatin altında tutmaz: iki yedek arası en çok 26,5 saat (S73, test_backup_gap_bound_and_window_...)."""
        from datetime import date

        for day in (date(2026, 11, 28), date(2026, 11, 29), date(2026, 10, 29)):  # cumartesi, pazar, bayram
            result, made = self._run(day, have_today=False)
            self.assertEqual((result, len(made)), ("yeni", 1), day)

    def test_keep_covers_six_weeks_of_daily_backups(self):
        from core import backup

        self.assertGreaterEqual(backup.DEFAULT_KEEP, 42)

    @staticmethod
    def _scheduled_backup(day):
        """When `day`'s backup is taken on schedule: on a session day the report takes it (scheduler.WEEKDAYS at
        calendar.REPORT_TIME; on a full holiday the report sends nothing and takes none), otherwise the bot's
        catch-up does (scheduler.BACKUP_DAYS at scheduler.BACKUP_AT). None: no backup that day."""
        from core.market.calendar import REPORT_TIME, is_session_day

        weekday = day.isoweekday() % 7  # python-telegram-bot: 0 = Sunday
        if weekday in scheduler.WEEKDAYS and is_session_day(day):
            return datetime.combine(day, REPORT_TIME, tzinfo=ISTANBUL)
        if weekday in scheduler.BACKUP_DAYS:
            return datetime.combine(day, scheduler.BACKUP_AT)
        return None

    def test_backup_gap_bound_and_window_follow_the_schedule(self):
        """S73: a backup every day does not keep the newest one under 24 hours (the red first version of this
        test asserted that and failed: Friday 27.11 -> Saturday 28.11 is 26:30). On schedule two backups are at
        most 24 h + (BACKUP_AT - REPORT_TIME) = 26.5 h apart, reached on every first non-session day after a
        session day (Friday 18:30 -> Saturday 21:00; the 28.10 half day -> the 29.10 holiday). Window: on that
        day, from REPORT_TIME to BACKUP_AT (18:30-21:00), the newest backup is older than 24 hours."""
        from datetime import date, timedelta

        from core.market.calendar import REPORT_TIME, is_session_day

        # 26.10-06.12.2026: six weekends, the 28.10 half day and the 29.10 holiday
        days = [date(2026, 10, 26) + timedelta(days=n) for n in range(42)]
        taken = [self._scheduled_backup(day) for day in days]
        self.assertNotIn(None, taken)  # a backup every day (v0.99.172)
        bound = timedelta(hours=24) + (datetime.combine(days[0], scheduler.BACKUP_AT)
                                       - datetime.combine(days[0], REPORT_TIME, tzinfo=ISTANBUL))
        self.assertEqual(bound, timedelta(hours=26, minutes=30))
        gaps = {day: at - before for before, day, at in zip(taken, days[1:], taken[1:])}
        self.assertEqual(max(gaps.values()), bound)
        over = {day for day, gap in gaps.items() if gap > timedelta(hours=24)}
        first_off = {day for day in days[1:] if is_session_day(day - timedelta(days=1)) and not is_session_day(day)}
        self.assertEqual(over, first_off)
        self.assertIn(date(2026, 11, 28), over)  # Saturday after Friday
        self.assertIn(date(2026, 10, 29), over)  # Cumhuriyet Bayramı after the half day
        for day in over:
            self.assertEqual(gaps[day], bound, day)
            older_from = taken[days.index(day) - 1] + timedelta(hours=24)  # the previous backup turns 24 h old
            self.assertEqual((older_from, taken[days.index(day)]),
                             (datetime.combine(day, REPORT_TIME, tzinfo=ISTANBUL),
                              datetime.combine(day, scheduler.BACKUP_AT)), day)

    def _job(self, **patch):
        sent = []

        async def send_message(chat_id, text):
            sent.append((chat_id, text))

        async def no_wait(s):
            return None

        context = SimpleNamespace(bot=SimpleNamespace(send_message=send_message), job=SimpleNamespace(chat_id=777))
        with mock.patch("core.backup.catch_up", **patch) as catch_up, \
                mock.patch("core.infrastructure.retry.asyncio.sleep", no_wait):
            asyncio.run(scheduler.backup_catch_up_job(context))  # never raises
        self.calls = catch_up.call_count
        return sent

    def test_job_registered_and_failure_is_reported(self):
        # K-70 madde 2: a failed backup reaches Telegram, not only the log
        app = _app()
        self.assertTrue(scheduler.schedule_backup_catch_up(app, 777))
        self.assertEqual(len(app.job_queue.get_jobs_by_name(scheduler.BACKUP_JOB)), 1)
        sent = self._job(side_effect=OSError("disk dolu"))
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0][0], 777)
        self.assertIn("Yedek alınamadı", sent[0][1])
        self.assertIn("disk dolu", sent[0][1])
        self.assertEqual(self.calls, 5)  # retried after 2, 4, 8 and 16 s before reporting

    def test_a_catch_up_is_reported(self):
        from pathlib import Path

        made = SimpleNamespace(path=Path("quantbist_2026-11-04.zip"), files=["a", "b"])
        with mock.patch("core.market.calendar.is_session_day", return_value=True):  # seans günü: rapor kaçmış demektir
            sent = self._job(return_value=made)
        self.assertEqual(len(sent), 1)
        self.assertIn("raporu almamıştı", sent[0][1])
        self.assertIn("quantbist_2026-11-04.zip", sent[0][1])

    def test_nothing_to_do_is_silent(self):
        self.assertEqual(self._job(return_value=None), [])

    def test_job_runs_every_day(self):
        app = _app()
        scheduler.schedule_backup_catch_up(app, 777)
        self.assertEqual(len(app.job_queue.get_jobs_by_name(scheduler.BACKUP_JOB)), 1)
        self.assertEqual(scheduler.BACKUP_DAYS, (0, 1, 2, 3, 4, 5, 6))
        fake = SimpleNamespace(job_queue=mock.Mock())
        scheduler.schedule_backup_catch_up(fake, 777)
        self.assertEqual(fake.job_queue.run_daily.call_args.kwargs["days"], (0, 1, 2, 3, 4, 5, 6))

    def test_non_session_day_backup_is_silent(self):
        """Hafta sonu 18:30 raporu zaten çalışmaz: alınan yedek mesaj üretmez, yalnız loglanır."""
        from pathlib import Path

        made = SimpleNamespace(path=Path("quantbist_2026-11-28.zip"), files=["a"])
        with mock.patch("core.market.calendar.is_session_day", return_value=False):
            self.assertEqual(self._job(return_value=made), [])
