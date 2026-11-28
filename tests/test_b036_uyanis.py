"""Denetim 28.11.2026, B-036: after the PC slept on battery the missed jobs were not caught up and the 20:00 check gave
a false alarm. 24.11: last heartbeat 13:45, wake-up 19:57:58, 20:00:16 the "Günlük rapor … gitmedi" alarm, 20:04 the
report went with the Windows task's StartWhenAvailable.

- Right after a wake-up (the latest heartbeat gap of 15 minutes or more ended in the last 15 minutes) the 20:00 check
  sends nothing and runs once more 15 minutes later (run_once); that run never waits again, so no loop.
- Every daily job may start late after a wake-up (misfire_grace_time >= 60 s, coalesce on): the 02:30 official import
  (CAN-12) kept python-telegram-bot's 1 s and was skipped silently.
No network and no wait: the health checks and the clock are patched, the heartbeat record is a test file.
Written before the fix: red first."""

import asyncio
import inspect
from datetime import datetime, time, timedelta
from types import SimpleNamespace
from unittest import mock

from apscheduler.triggers.cron import CronTrigger
from telegram.ext import ApplicationBuilder

from bot import scheduler
from core.config import paths
from core.market.calendar import ISTANBUL
from core.reports import health, slo
from core.reports.health import CRIT, Check


def at(hour, minute):
    return datetime(2026, 11, 24, hour, minute, tzinfo=ISTANBUL)  # Tuesday 24.11.2026


REPORT = Check("Günlük rapor", CRIT, "24.11 kapanış raporu gitmedi")


def heartbeats(*ranges):
    """logs/heartbeats.csv (the test copy): one beat every 5 minutes in each (first, last) range, one process."""

    rows = ["at,pid"]
    for first, last in ranges:
        beat = first
        while beat <= last:
            rows.append(f"{beat.isoformat(timespec='seconds')},4242")
            beat += timedelta(minutes=5)
    slo.HEARTBEATS_FILE.write_text("\n".join(rows) + "\n", encoding="utf-8")


def watch(app, now, name=scheduler.WATCH_JOB):
    """One run of the 20:00 check as python-telegram-bot runs it; returns the messages it sent."""

    sent = []

    async def send_message(chat_id, text):
        sent.append(text)

    context = SimpleNamespace(bot=SimpleNamespace(send_message=send_message), job_queue=app.job_queue,
                              job=SimpleNamespace(chat_id=777, name=name))
    with mock.patch.object(health, "health_checks", return_value=[REPORT]), \
            mock.patch.object(scheduler, "now_istanbul", return_value=now):
        asyncio.run(scheduler.report_watch_job(context))
    return sent


def app_():
    return ApplicationBuilder().token("123:ABC").build()


def test_right_after_a_wake_up_the_check_sends_nothing_and_waits_15_minutes_once(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "LOG_DIR", tmp_path)
    heartbeats((at(7, 0), at(13, 45)), (at(19, 58), at(19, 58)))  # asleep 13:45 -> 19:58
    app = app_()

    assert watch(app, at(20, 0)) == []

    jobs = app.job_queue.jobs()
    assert len(jobs) == 1
    (later,) = jobs
    assert later.name == scheduler.WATCH_AFTER_WAKE_JOB and later.callback is scheduler.report_watch_job
    assert later.chat_id == 777
    assert later.job.trigger.run_date == at(20, 15)
    assert getattr(later.job, "misfire_grace_time", 1) >= 60  # a second sleep over 20:15 does not lose it
    assert not (tmp_path / scheduler.ALERT_STATE).exists()  # nothing was marked


def test_on_a_normal_day_the_check_alerts_as_before(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "LOG_DIR", tmp_path)
    heartbeats((at(7, 0), at(19, 55)))  # awake all day
    app = app_()

    sent = watch(app, at(20, 0))

    assert len(sent) == 1 and "Günlük rapor" in sent[0]
    assert app.job_queue.jobs() == ()


def test_the_check_after_the_wait_never_waits_again(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "LOG_DIR", tmp_path)
    heartbeats((at(7, 0), at(13, 45)), (at(19, 58), at(19, 58)), (at(20, 14), at(20, 14)))  # asleep again 19:58-20:14
    app = app_()

    sent = watch(app, at(20, 15), name=scheduler.WATCH_AFTER_WAKE_JOB)

    assert len(sent) == 1 and "Günlük rapor" in sent[0]
    assert app.job_queue.jobs() == ()


def test_every_daily_job_may_start_late_after_a_wake_up():
    app = app_()
    for name, schedule in inspect.getmembers(scheduler, inspect.isfunction):
        if not name.startswith("schedule_"):
            continue
        params = inspect.signature(schedule).parameters
        kwargs = {"chat_id": 777} if "chat_id" in params else {}
        if "at" in params:
            kwargs["at"] = time(18, 30, tzinfo=ISTANBUL)  # the in-bot report, off unless DAILY_REPORT_AT is set
        schedule(app, **kwargs)
    daily = {job.name: job.job for job in app.job_queue.jobs() if isinstance(job.job.trigger, CronTrigger)}
    assert {scheduler.OFFICIAL_JOB, scheduler.WATCH_JOB, scheduler.JOB_NAME, scheduler.OTONOM_JOB} <= set(daily)

    grace = {name: getattr(job, "misfire_grace_time", 1) for name, job in daily.items()}  # unset: the 1 s default
    assert {name: seconds for name, seconds in grace.items() if seconds < 60} == {}
    assert all(getattr(job, "coalesce", True) for job in daily.values())
