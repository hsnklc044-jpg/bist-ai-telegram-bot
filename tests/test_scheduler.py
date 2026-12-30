import asyncio
import json
import unittest
from datetime import date, datetime, time, timedelta
from types import SimpleNamespace
from unittest import mock

import pandas as pd
import pytest
from telegram.ext import ApplicationBuilder

from bot import scheduler
from core.market import quality
from core.market.calendar import ISTANBUL
from core.reports import health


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

        self.assertEqual(self._run([health.Check("Fiyat verisi", health.UNKNOWN, "x")]), [])

    def test_s6_a_lost_github_access_is_sent_in_one_line_and_not_every_evening(self):
        # S6/S11 (SINIF2 item 1, the owner's yes of 28.11.2026): "GitHub kontrolü BİLİNMİYOR'a düşünce Telegram'a
        # tek satır gitsin"; the UYARI of the same check keeps the full text
        from core.reports import health

        def get(error):
            def refuse(*args, **kwargs):
                raise error
            return refuse

        now = datetime(2027, 1, 7, 20, 0, tzinfo=ISTANBUL)
        lost = health.research_check(now, get(OSError("ağ yok")))
        self.assertEqual(lost.state, health.UNKNOWN)
        (message,) = self._run([lost])
        self.assertNotIn("\n", message[1])
        self.assertIn("BİLİNMİYOR · GitHub araştırması: sorgulanamadı (OSError)", message[1])
        self.assertIn("GitHub Actions", message[1])  # where to look
        # the same loss with another error type is the same problem: not sent again
        self.assertEqual(self._run([health.research_check(now, get(TimeoutError()))]), [])

        (message,) = self._run([health.Check("GitHub araştırması", health.WARN, "haftalık çalışma gecikti")])
        self.assertIn("\nYapılacak:", message[1])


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

    def test_no_session_no_backup(self):
        from datetime import date

        self.assertEqual(self._run(date(2026, 10, 29), have_today=False), (None, []))  # Cumhuriyet Bayramı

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
        sent = self._job(return_value=made)
        self.assertEqual(len(sent), 1)
        self.assertIn("raporu almamıştı", sent[0][1])
        self.assertIn("quantbist_2026-11-04.zip", sent[0][1])

    def test_nothing_to_do_is_silent(self):
        self.assertEqual(self._job(return_value=None), [])


# --- S124: a new problem of a check whose old problem goes on is sent the same evening ------------------------------
# The alert key was "name|state": while one problem of a check lasted, another one of the same check waited up to 3
# days. The texts below come from the real checks. The other half of the rule: the same problem is not sent every
# evening because a date or a count in its text moved on.

EVENING = datetime(2027, 1, 11, 20, 0, tzinfo=ISTANBUL)  # a Monday


def _evening(days):
    return EVENING + timedelta(days=days)


def _due(state, days, *checks):
    """The names the 20:00 check sends `days` evenings after EVENING; every one of them reached Telegram."""

    return [c.name for c in scheduler.due_alerts(list(checks), _evening(days), state)]


@pytest.fixture
def alerts(tmp_path):
    return tmp_path / "logs" / "alerts_sent.json"


def _quality(days, zero=(), missing=(), behind=(), count=12):
    """The real "Veri kalitesi" check on `count` stocks and XU100. zero, missing: (symbol, session) pairs, the session
    counted back from EVENING's; behind: (symbol, how many sessions old its last candle is on that evening)."""

    now = _evening(days)
    sessions = quality.recent_sessions(date(2027, 1, 11), 60)
    later = [d for d in quality.recent_sessions(now.date(), 10) if d > sessions[-1]]
    every = [*sessions, *later]
    frames = {}
    for symbol in ["XU100", *(f"H{i:02d}" for i in range(count))]:
        closes = pd.Series(100.0, index=pd.DatetimeIndex(every))
        closes[[pd.Timestamp(sessions[-1 - back]) for s, back in zero if s == symbol]] = 0.0
        frame = pd.DataFrame({k: closes for k in ("open", "high", "low", "close")}).assign(volume=1000.0)
        frame = frame.drop([pd.Timestamp(sessions[-1 - back]) for s, back in missing if s == symbol])
        for s, old in behind:
            if s == symbol:
                frame = frame.iloc[:-old]
        frames[f"{symbol}.IS"] = frame
    check = health.data_quality_check(now, symbols=list(frames), read=lambda s, start=None: frames[s], exceptions=[],
                                      actions=[])
    assert check.state == health.WARN, check.text
    return check


def test_s124_a_new_data_problem_is_sent_while_the_old_one_goes_on(alerts):
    gap = [("XU100", 6)]  # the K-129 case: XU100 without a candle keeps the check at UYARI for 30 sessions
    assert _due(alerts, 0, _quality(0, missing=gap)) == ["Veri kalitesi"]
    assert _due(alerts, 1, _quality(1, missing=gap)) == []
    assert _due(alerts, 2, _quality(2, missing=gap, zero=[("H03", 0)])) == ["Veri kalitesi"]  # new: a zero price
    assert _due(alerts, 3, _quality(3, missing=gap, zero=[("H03", 0)])) == []
    assert _due(alerts, 4, _quality(4, missing=gap, zero=[("H03", 0)])) == []  # both went out two evenings ago
    assert _due(alerts, 5, _quality(5, missing=gap, zero=[("H03", 0)])) == ["Veri kalitesi"]  # the 3-day reminder


def test_s124_the_same_kind_on_another_session_or_past_the_five_shown_is_new_too(alerts):
    five = [(f"H{i:02d}", 3) for i in range(health.DATA_QUALITY_SHOWN)]
    assert _due(alerts, 0, _quality(0, zero=five)) == ["Veri kalitesi"]
    assert _due(alerts, 1, _quality(1, zero=[*five, ("H09", 3)])) == ["Veri kalitesi"]  # only "+1 daha" in the text
    assert _due(alerts, 2, _quality(2, zero=[*five, ("H09", 3), ("H09", 0)])) == ["Veri kalitesi"]  # a second day
    assert _due(alerts, 3, _quality(3, zero=[*five, ("H09", 3), ("H09", 0)])) == []
    gone = dict(zero=five[:4], missing=[("H04", 3)])  # H04's bad candle was deleted: another kind on the same session
    assert _due(alerts, 4, _quality(4, **gone)) == ["Veri kalitesi"]


def test_s124_a_lasting_problem_is_not_sent_again_because_its_numbers_move(alerts):
    def bars(symbol):
        return pd.DataFrame({"close": [1.0]}, index=pd.DatetimeIndex(["2027-01-08"]))

    def checks(days):
        # the index falls one session further behind each evening; other stocks lag every evening
        lagging = [(f"H{days + i:02d}", 1) for i in range(4)]
        return [_quality(days, behind=[("XU100", days + 1), *lagging]), health.price_check(_evening(days), bars),
                health.Check("Telegram botu", health.CRIT, f"{24 * days + 5.5:.1f} saattir yaşam sinyali yok"),
                health.Check("Yedek", health.WARN, f"quantbist_20270104.zip; {5 + days} gündür yeni yedek yok")]

    assert "1 seans geride" in checks(0)[1].text and "2 seans geride" in checks(1)[1].text
    assert len(_due(alerts, 0, *checks(0))) == 4
    assert _due(alerts, 1, *checks(1)) == []
    assert _due(alerts, 2, *checks(2)) == []
    assert len(_due(alerts, 3, *checks(3))) == 4


def test_s124_a_solved_part_is_not_a_new_problem_but_alerts_again_when_it_comes_back(alerts):
    both, one = [("H01", 2), ("H02", 2)], [("H02", 2)]
    assert _due(alerts, 0, _quality(0, zero=both)) == ["Veri kalitesi"]
    assert _due(alerts, 1, _quality(1, zero=one)) == []
    assert _due(alerts, 2, _quality(2, zero=both)) == ["Veri kalitesi"]


def test_s124_a_missing_day_is_sent_while_a_duplicate_record_keeps_the_log_at_uyari(alerts, tmp_path):
    from core.signals_log import log_signal

    path = tmp_path / "signal_log.csv"

    def record(day):
        log_signal("daily", "AAA.IS", 50, "Nötr", day, path=path,
                   now=datetime(day.year, day.month, day.day, 18, 30, tzinfo=ISTANBUL))

    def check(days):
        result = health.signal_check(path, _evening(days))
        assert result.state == health.WARN
        return result

    # 24.12 has no record: history, older than 7 days, but in the text on every evening
    for day in (date(2026, 12, 23), *(d for d in quality.recent_sessions(date(2027, 1, 11), 30)
                                      if d > date(2026, 12, 24))):
        record(day)
    record(date(2027, 1, 11))  # a duplicate: it stays in the file, UYARI from now on
    assert "kaydı olmayan" in check(0).text and "tekrar kayıt" in check(0).text
    assert _due(alerts, 0, check(0)) == ["Canlı ölçüm kaydı"]
    record(date(2027, 1, 12))
    assert _due(alerts, 1, check(1)) == []
    assert _due(alerts, 2, check(2)) == ["Canlı ölçüm kaydı"]  # 13.01 was not recorded
    assert _due(alerts, 3, check(3)) == []  # nor was 14.01: the same problem goes on


def test_s124_macro_notes_are_separate_problems(alerts, monkeypatch):
    from core.market import macro

    sources = {"second": {}, "fetch": {}, "usd": date(2027, 1, 11)}
    cpi = pd.DataFrame({"index": [1.0]}, index=pd.PeriodIndex(["2026-11"], freq="M"))  # December's is not entered
    monkeypatch.setattr(macro, "load_cpi", lambda: cpi)
    monkeypatch.setattr(macro, "load_usdtry", lambda: pd.Series([50.0], index=[pd.Timestamp(sources["usd"])]))
    monkeypatch.setattr(macro, "_load_second", lambda: sources["second"])
    monkeypatch.setattr(macro, "_load_fetch", lambda: sources["fetch"])
    monkeypatch.setattr(macro, "_empty_days", lambda now: [])

    def check(days):
        result = health.macro_check(_evening(days))
        assert result.state == health.WARN, result.text
        return result

    assert _due(alerts, 0, check(0)) == ["Makro veri"]
    sources["second"] = {"max_diff_pct": macro.SECOND_LIMIT / 2, "days": 5}  # the comparison came, no problem
    assert _due(alerts, 1, check(1)) == []
    sources["second"] = {"max_diff_pct": macro.SECOND_LIMIT * 3, "days": 5}
    assert _due(alerts, 2, check(2)) == ["Makro veri"]
    sources["usd"] = date(2027, 1, 6)  # the rate is 8 days old: too old
    sources["fetch"] = {"day": "2027-01-14", "asked": 3, "added": 0, "problems": {"404": 3}}
    assert _due(alerts, 3, check(3)) == ["Makro veri"]
    sources["fetch"] = {"day": "2027-01-15", "asked": 4, "added": 0, "problems": {"zaman aşımı": 1, "404": 3}}
    assert _due(alerts, 4, check(4)) == []
    monkeypatch.setattr(macro, "load_usdtry", lambda: pd.Series(dtype=float))  # the whole cache is gone
    assert _due(alerts, 5, check(5)) == ["Makro veri"]


def test_s124_the_upcoming_holidays_in_the_calendar_text_are_not_a_problem(alerts, monkeypatch):
    monkeypatch.setattr(health, "PROVISIONAL", {2027: "teyit edilmedi"})

    def check(day):
        return health.calendar_check(datetime(2027, day.month, day.day, 20, tzinfo=ISTANBUL))

    # Ramazan Bayramı comes into the 14-day view day by day while "2027 geçici" lasts
    first, second = check(date(2027, 2, 19)), check(date(2027, 2, 23))
    assert first.state == second.state == health.WARN and "yaklaşan" in second.text and "yaklaşan" not in first.text
    assert _due(alerts, 0, first) == ["Tatil takvimi"]
    assert _due(alerts, 1, second) == []


def test_s124_the_maintenance_calendar_counts_its_warnings_not_its_notices(alerts, monkeypatch):
    now = datetime(2027, 7, 6, 20, 0, tzinfo=ISTANBUL)

    def check(last100, last30, eol=date(2027, 12, 31)):
        monkeypatch.setattr(health, "PYTHON_END_OF_LIFE", eol)
        result = health.maintenance_check(now, last_review=last100, last_review30=last30)
        assert result.state == health.WARN, result.text
        return result

    old, new = date(2027, 4, 1), date(2027, 7, 1)
    assert _due(alerts, 0, check(old, new)) == ["Bakım takvimi"]  # BIST 100 not entered
    assert _due(alerts, 1, check(old, old)) == ["Bakım takvimi"]  # BIST 30 as well
    assert _due(alerts, 2, check(new, old)) == []  # BIST 100 entered: its line is now a notice
    assert _due(alerts, 3, check(new, old, eol=date(2027, 10, 31))) == ["Bakım takvimi"]  # and the Python version


def test_s124_outside_monitoring_the_report_signal_fails_while_the_bot_signal_does(alerts, tmp_path, monkeypatch):
    from core.infrastructure import ping

    monkeypatch.setattr(ping, "address", lambda name: "https://example.invalid/ping/x")
    pings = {}
    monkeypatch.setattr(ping, "last_pings", lambda path=None: pings)

    def check(days, report_ok):
        at = _evening(days) - timedelta(minutes=5 + days)
        pings[ping.BOT_ENV] = {"at": at.isoformat(), "ok": False}
        pings[ping.REPORT_ENV] = {"at": at.isoformat(), "ok": report_ok}
        return health.monitoring_check(_evening(days))

    assert _due(alerts, 0, check(0, True)) == ["Dışarıdan izleme"]
    assert _due(alerts, 1, check(1, True)) == []
    assert _due(alerts, 2, check(2, False)) == ["Dışarıdan izleme"]
    assert _due(alerts, 3, check(3, False)) == []


def test_s124_official_files_another_file_is_new_another_day_of_the_same_file_is_not(alerts, tmp_path):
    from core.official import status

    path = tmp_path / "official_import.json"

    def check(rejected):
        status.record_run(SimpleNamespace(files=5, rows=9, rejected=[f"{r}: başlık yok" for r in rejected]), path=path)
        return health.official_check(path)

    assert _due(alerts, 0, check(["A_20270111.csv", "B_1.csv", "C_1.csv"])) == ["Resmî veri içe aktarımı"]
    assert _due(alerts, 1, check(["A_20270112.csv", "B_2.csv", "C_2.csv"])) == []
    assert _due(alerts, 2, check(["A_20270113.csv", "B_3.csv", "C_3.csv", "ENDEKS_3.csv"])) == [
        "Resmî veri içe aktarımı"]  # the fourth file is not in the text

    def failed(error):
        status.record_run(error=error, path=path)
        return health.official_check(path)

    assert _due(alerts, 3, failed("OSError: disk dolu")) == ["Resmî veri içe aktarımı"]
    assert _due(alerts, 4, failed("ValueError: 7 satır okunamadı")) == ["Resmî veri içe aktarımı"]
    assert _due(alerts, 5, failed("ValueError: 12 satır okunamadı")) == []


def test_s124_a_second_expired_model_is_new(alerts, monkeypatch):
    from core.reports import validation

    def report(day, verdict="kullanılabilir"):
        return validation.Report("M", day, verdict)

    found = {m: report(date(2026, 12, 1)) for m in validation.HIGH_RISK}
    monkeypatch.setattr(validation, "reports", lambda folder=None: found)
    first, second = validation.HIGH_RISK[:2]
    found[first] = report(date(2025, 12, 1))
    assert _due(alerts, 0, health.validation_check(_evening(0))) == ["Model doğrulama"]
    found[second] = report(date(2027, 1, 5), "kısıtlı kullanılabilir")  # a new report, not a problem
    assert _due(alerts, 1, health.validation_check(_evening(1))) == []
    found[second] = report(date(2025, 12, 2))
    assert _due(alerts, 2, health.validation_check(_evening(2))) == ["Model doğrulama"]


def test_s124_a_second_damaged_personal_file_or_line_is_new(alerts, tmp_path):
    from core.infrastructure.exceptions import PersonalFileError

    def check(*damaged):
        def reader(line):
            def read(path):
                raise PersonalFileError(path, "tarih yok", line)
            return read

        readers = {tmp_path / name: reader(line) for name, line in damaged}
        for path in readers:
            path.touch()
        return health.personal_files_check(readers)

    def schema(*columns):
        schemas = {}
        for i, missing in enumerate(columns):
            path = tmp_path / f"dosya_{'ab'[i]}.csv"
            path.write_text("id\n", encoding="utf-8")
            schemas[path] = ({"id", missing},)
        return health.schema_check(schemas)

    assert len(_due(alerts, 0, check(("ledger.csv", 12)), schema("tarih"))) == 2
    assert _due(alerts, 1, check(("ledger.csv", 12)), schema("tarih")) == []
    assert _due(alerts, 1, check(("ledger.csv", 12), ("watchlist.csv", 3)), schema("tarih", "adet")) == [
        "Kişisel dosyalar", "Veri şeması"]
    assert _due(alerts, 2, check(("ledger.csv", 12)), schema("tarih")) == []  # one of the two was repaired
    assert _due(alerts, 3, check(("ledger.csv", 40))) == ["Kişisel dosyalar"]  # the next bad line of the same file


def test_s124_the_state_file_of_an_older_version_resends_nothing_and_hides_nothing(alerts):
    """The upgrade: logs/alerts_sent.json with "name|state" keys. What is open that evening counts as sent on the old
    date; the 3-day reminder and a new problem on a later evening work."""

    gap = [("XU100", 6)]
    disk = health.Check("Disk", health.CRIT, "0.1 GB boş; yedek ve veri yazılamayabilir")
    alerts.parent.mkdir(parents=True)
    alerts.write_text(json.dumps({f"Veri kalitesi|{health.WARN}": "2027-01-10", f"Disk|{health.CRIT}": "2027-01-09",
                                  f"Makro veri|{health.WARN}": "2027-01-10"}, indent=1), encoding="utf-8")
    assert _due(alerts, 0, _quality(0, missing=gap), disk) == []
    assert _due(alerts, 1, _quality(1, missing=gap, zero=[("H03", 0)]), disk) == ["Veri kalitesi", "Disk"]
    assert _due(alerts, 2, _quality(2, missing=gap, zero=[("H03", 0)]), disk) == []
    saved = json.loads(alerts.read_text(encoding="utf-8"))
    assert all(date.fromisoformat(day) for day in saved.values())  # an older version can still read the file


def test_s124_a_new_problem_that_could_not_be_sent_is_due_the_next_evening(alerts):
    """B-002 holds per problem, also when the old problem is gone and only the new one is left."""

    assert _due(alerts, 0, _quality(0, zero=[("H01", 0)])) == ["Veri kalitesi"]
    for days in (1, 2):  # Telegram did not take it on the first evening: due_alerts alone marks nothing
        new = _quality(days, zero=[("H02", 0), ("H03", 0)])  # both are in the one message that mark_sent marks
        assert scheduler.due_alerts([new], _evening(days), alerts, mark=False) == [new]
    scheduler.mark_sent(new, _evening(2), alerts)
    same = _quality(3, zero=[("H02", 0), ("H03", 0)])
    assert scheduler.due_alerts([same], _evening(3), alerts, mark=False) == []


def test_s124_a_check_that_names_no_problems_is_told_apart_by_its_text_without_the_numbers(alerts):
    def report(text):
        return health.Check("Günlük rapor", health.CRIT, f"son gönderilen 08.01.2027 kapanışı (08.01 18:31); {text}")

    assert _due(alerts, 0, report("11.01.2027 kapanış raporu gitmedi")) == ["Günlük rapor"]
    assert _due(alerts, 1, report("12.01.2027 kapanış raporu gitmedi")) == []
    assert _due(alerts, 2, report("son çalıştırma hata verdi: OSError: disk dolu")) == ["Günlük rapor"]
