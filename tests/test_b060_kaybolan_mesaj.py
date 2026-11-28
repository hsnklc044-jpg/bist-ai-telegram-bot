"""Denetim 28.11.2026, B-060: lost messages showed in no check. The 21:0x robot summaries of 22, 23 and 24.11 were not
sent, and the GUN_SONU files of those evenings said "kırmızı yok / 0 ERROR".

bot/handlers.on_error wrote one WARNING per NETWORK_REPORT_EVERY (600 s) for every network failure, with "bot yeniden
deniyor": a second job failure within 10 minutes left no line, no line named the job, and nothing runs a failed job
again. A job's failure (context.job set) is now one WARNING every time, with the job's name; a polling outage stays one
WARNING per quiet period. Nothing new is logged as ERROR (the release gate's condition 2 counts ERROR lines).
No network and no wait: time.monotonic is patched. Written before the fix: red first."""

import asyncio
import logging
from types import SimpleNamespace

from telegram.error import NetworkError, TimedOut

from bot import handlers, scheduler


def job_failure(name, error):
    """The error handler's context for a job that raised (python-telegram-bot: CallbackContext.from_error(job=...))."""

    return SimpleNamespace(error=error, job=SimpleNamespace(name=name, chat_id=777))


def polling_failure(error):
    return SimpleNamespace(error=error)  # getUpdates: no job, no update


def handler_lines(caplog):
    return [r for r in caplog.records if r.name == handlers.__name__]


def test_two_job_failures_within_ten_minutes_are_two_lines_with_the_job_names(caplog, monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(handlers, "_network_reported_at", None)
    monkeypatch.setattr(handlers.time, "monotonic", lambda: clock[0])
    caplog.set_level(logging.DEBUG, logger=handlers.__name__)

    asyncio.run(handlers.on_error(None, job_failure(scheduler.OTONOM_JOB, TimedOut())))
    clock[0] += 60  # well inside NETWORK_REPORT_EVERY
    asyncio.run(handlers.on_error(None, job_failure(scheduler.WATCH_JOB, NetworkError("getaddrinfo failed"))))

    lines = handler_lines(caplog)
    assert [r.levelno for r in lines] == [logging.WARNING, logging.WARNING]  # not ERROR: gate condition 2
    assert f"mesaj gönderilemedi: {scheduler.OTONOM_JOB}" in lines[0].getMessage()
    assert f"mesaj gönderilemedi: {scheduler.WATCH_JOB}" in lines[1].getMessage()
    assert not any("yeniden deniyor" in r.getMessage() for r in lines)  # nothing runs a failed job again
    assert all(r.exc_info is None for r in lines)


def test_a_polling_outage_stays_one_line_per_quiet_period_and_a_job_failure_inside_it_still_shows(caplog, monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(handlers, "_network_reported_at", None)
    monkeypatch.setattr(handlers.time, "monotonic", lambda: clock[0])
    caplog.set_level(logging.DEBUG, logger=handlers.__name__)

    asyncio.run(handlers.on_error(None, polling_failure(NetworkError("getaddrinfo failed"))))
    clock[0] += 30
    asyncio.run(handlers.on_error(None, job_failure(scheduler.OTONOM_JOB, TimedOut())))
    clock[0] += 30
    asyncio.run(handlers.on_error(None, polling_failure(NetworkError("getaddrinfo failed"))))  # every 30 s in an outage

    lines = handler_lines(caplog)
    assert len(lines) == 2
    assert "mesaj gönderilemedi" not in lines[0].getMessage()
    assert f"mesaj gönderilemedi: {scheduler.OTONOM_JOB}" in lines[1].getMessage()
    assert not [r for r in lines if r.levelno >= logging.ERROR]
