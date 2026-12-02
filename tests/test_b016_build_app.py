"""B-016 (denetim 28.11.2026): nothing ran `bot.application.build_app()`, the function that wires every job.

If one `schedule_*` line is dropped (a bad merge, a refactor), the job stops on the live PC and nothing
complains: each `schedule_*` function has its own test, but none of them proves `build_app()` calls it. The
sentence "the 20:00 check, the 21:00 summary, the backup catch-up ... run" is only true if the wiring is.

1. Every `schedule_*` function of `bot.scheduler` is called by `build_app()`, once, with the built app and
   (when it takes one) the configured chat id. The list comes from `bot.scheduler` itself, so a NEW schedule
   function that nobody wires into `build_app()` fails here.
2. The app is built with the recording bot (B-001/B-002: the sent record and the retries live there), not the
   library's default bot.
3. `build_app()` runs end to end with the real schedule functions and registers the jobs the audit names.

No network (nothing is started or polled), the settings are a stand-in.
"""

import inspect
from types import SimpleNamespace
from unittest import mock

from bot import application, scheduler

CHAT_ID = 777
SETTINGS = SimpleNamespace(bot_token="123456:TEST-TOKEN-NOT-REAL", chat_id=CHAT_ID, user_id=555,
                           app_name="QuantBIST", version="test")


def schedule_functions():
    return {n: f for n, f in inspect.getmembers(scheduler, inspect.isfunction) if n.startswith("schedule_")}


def build_with_recording_schedulers():
    calls = {}

    def recorder(name):
        def schedule(app, *args, **kwargs):
            calls.setdefault(name, []).append((app, args, kwargs))
            return True

        return schedule

    patches = [mock.patch.object(application, name, recorder(name), create=False) for name in schedule_functions()]
    with mock.patch.object(application, "require_bot_settings", return_value=SETTINGS):
        for p in patches:
            p.start()
        try:
            app = application.build_app()
        finally:
            for p in patches:
                p.stop()
    return app, calls


def test_the_scheduler_module_has_schedule_functions_and_build_app_imports_them_all():
    names = set(schedule_functions())
    assert len(names) >= 14
    missing = sorted(n for n in names if not hasattr(application, n))
    assert missing == [], f"imported by bot.scheduler but not by bot.application: {missing}"


def test_build_app_calls_every_schedule_function_once():
    app, calls = build_with_recording_schedulers()

    expected = set(schedule_functions())
    assert set(calls) == expected, f"not wired in build_app: {sorted(expected - set(calls))}"
    assert {n: len(c) for n, c in calls.items() if len(c) != 1} == {}


def test_every_schedule_function_gets_the_built_app_and_the_configured_chat():
    app, calls = build_with_recording_schedulers()

    for name, function in schedule_functions().items():
        (got_app, args, kwargs), = calls[name]
        assert got_app is app, name
        if "chat_id" in inspect.signature(function).parameters:
            given = kwargs.get("chat_id", args[0] if args else None)
            assert given == CHAT_ID, f"{name} got chat_id {given!r}"


def test_build_app_uses_the_recording_bot():
    app, _ = build_with_recording_schedulers()

    assert isinstance(app.bot, application.RecordingBot)
    assert app.bot.token == SETTINGS.bot_token


def test_build_app_runs_end_to_end_with_the_real_schedule_functions():
    with mock.patch.object(application, "require_bot_settings", return_value=SETTINGS):
        app = application.build_app()

    names = {job.name for job in app.job_queue.jobs()}
    assert {scheduler.OFFICIAL_JOB, scheduler.WATCH_JOB, scheduler.OTONOM_JOB} <= names
    # the jobs registered on 02.12.2026 (v0.99.178); a new job may be added, one may not silently disappear.
    # The in-bot daily report is not here on purpose: it is off unless DAILY_REPORT_AT is set (server mode).
    registered = {
        "backup_catch_up", "fundamentals_inbox", "heartbeat", "macro_refresh", "morning_screens",
        "official_prices", "otonom_summary", "portfolio_health", "power_watch", "prediction_ledger",
        "report_watch", "signal_track", "weekly_summary", "weekly_summary_watch",
    }
    assert registered - names == set(), f"jobs that build_app() no longer registers: {sorted(registered - names)}"
