"""S238 (30.12.2026): four jobs kept the library's 1 second tolerance, so on a busy PC their run was skipped
silently (30.12, 10:41-11:21: seven runs, each 2 to 10 seconds late). Every job now says how late it may start."""

from __future__ import annotations

import ast
import asyncio
import datetime as dt
from pathlib import Path

import pytest
from telegram.ext import Application, JobQueue

from bot import scheduler

SOURCE = Path(scheduler.__file__)


def _calls() -> list[ast.Call]:
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    return [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
            and n.func.attr.startswith("run_") and isinstance(n.func.value, ast.Attribute)
            and n.func.value.attr == "job_queue"]


def test_every_job_names_its_tolerance():
    calls = _calls()
    assert len(calls) >= 15  # the search itself still finds the jobs
    assert [c.lineno for c in calls if "job_kwargs" not in {k.arg for k in c.keywords}] == []


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setenv(scheduler.ENV, "18:30")
    return Application.builder().token("1:x").job_queue(JobQueue()).build()


@pytest.mark.parametrize("schedule, name, interval", [
    (lambda a: scheduler.schedule_signal_tracking(a, 1), scheduler.SIGNAL_TRACK_JOB, 3600),
    (lambda a: scheduler.schedule_fundamentals_inbox(a, 1), scheduler.INBOX_JOB, 300),
    (lambda a: scheduler.schedule_macro_refresh(a), scheduler.MACRO_JOB, 3600),
])
def test_repeating_job_may_start_late_but_never_meets_its_next_run(app, schedule, name, interval):
    assert schedule(app)
    [job] = app.job_queue.get_jobs_by_name(name)
    assert 60 <= getattr(job.job, "misfire_grace_time", 1) < interval  # unset: the 1 s default
    assert getattr(job.job, "coalesce", False) is True


def test_report_catch_up_may_start_as_late_as_the_daily_report(app):
    assert scheduler.schedule_daily_report(app)
    [catch_up] = app.job_queue.get_jobs_by_name(scheduler.CATCHUP_JOB)
    assert getattr(catch_up.job, "misfire_grace_time", 1) == scheduler.LATE_START["misfire_grace_time"]


@pytest.mark.parametrize("kwargs, runs", [(None, 0), (scheduler.LATE_START, 1)])
def test_a_run_ten_seconds_late_is_kept_only_with_a_tolerance(kwargs, runs):
    """The library's own behaviour, so the reason for the rule above stays proven."""

    seen = []

    async def job(context):
        seen.append(1)

    async def scenario():
        application = Application.builder().token("1:x").job_queue(JobQueue()).build()
        queue = application.job_queue
        late = dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=10)
        queue.scheduler.start(paused=True)
        queue.run_once(job, when=late, name="late", job_kwargs=kwargs)
        queue.scheduler.resume()
        await asyncio.sleep(0.3)
        queue.scheduler.shutdown(wait=False)

    asyncio.run(scenario())
    assert len(seen) == runs
