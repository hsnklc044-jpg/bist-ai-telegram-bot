"""29.11.2026 18:00: the Sunday weekly operations summary was lost to one Telegram timeout (logs/telegram_giden.jsonl
29.11 18:00:17 "başarısız"; quantbist.log 18:00:17 "Timed out"); the Monday 09:00 watch then told the owner. The
summary job sends with context.bot, the application's RecordingBot, so B-001 (3ea3708: 3 attempts, 5 and 20 s
apart) covers it. These tests pin that path. Written after the fix (DERS_DEFTERI row 88, coordinator 30.11.2026):
red without B-001 (its retry taken out), green with it. No network and no real wait: the sender is a fake, the
summary text is fixed, asyncio.sleep, time.sleep and the sent record are patched."""

import asyncio
import json
from types import SimpleNamespace
from unittest import mock

from telegram.error import TimedOut

from bot import application, scheduler
from core.infrastructure import outbox
from core.reports import weekly

TOKEN = "1:x"
CHAT = 42
TEXT = "🗒 Haftalık işletme özeti (test)"


def outbox_rows():
    path = outbox.OUTBOX_FILE
    if not path.exists():
        return []
    return [(r["kaynak"], r["sonuc"]) for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())]


def run_weekly_job(*failures):
    """The Sunday 18:00 job once; the fake Telegram raises `failures` in turn, then takes the message.
    Returns (the job's exception or None, the attempts, the asyncio waits, how often the sent record was written)."""

    attempts, waits, blocking = [], [], []
    left = list(failures)

    async def fake_telegram(self, chat_id, text, *args, **kwargs):
        attempts.append(text)
        if left:
            raise left.pop(0)
        return "mesaj"

    async def fake_sleep(seconds):
        waits.append(seconds)

    with mock.patch("telegram.ext.ExtBot.send_message", fake_telegram), \
            mock.patch("asyncio.sleep", fake_sleep), \
            mock.patch("time.sleep", side_effect=blocking.append), \
            mock.patch.object(weekly, "summary", return_value=TEXT), \
            mock.patch.object(weekly, "record_sent") as record_sent:
        context = SimpleNamespace(bot=application.RecordingBot(token=TOKEN), job=SimpleNamespace(chat_id=CHAT))
        try:
            asyncio.run(scheduler.weekly_summary_job(context))
            error = None
        except Exception as exc:  # noqa: BLE001 - the test looks at it
            error = exc
    assert blocking == []  # never a blocking wait inside the bot
    return error, attempts, waits, record_sent.call_count


def test_one_timeout_at_sunday_18_00_is_tried_again_and_the_summary_counts_as_sent():
    """The 29.11 case: one "Timed out". The second attempt, 5 s later, takes it."""

    error, attempts, waits, sent = run_weekly_job(TimedOut())
    assert error is None
    assert attempts == [TEXT, TEXT]
    assert waits == [5]
    assert sent == 1  # the Monday watch reads this record and stays quiet
    assert outbox_rows() == [("bot", "gönderildi")]


def test_three_timeouts_still_fail_once_and_leave_the_summary_to_the_monday_watch():
    error, attempts, waits, sent = run_weekly_job(TimedOut(), TimedOut(), TimedOut())
    assert isinstance(error, TimedOut)
    assert len(attempts) == 3
    assert waits == [5, 20]
    assert sent == 0  # not sent, so Monday 09:00 still tells the owner
    assert outbox_rows() == [("bot", "başarısız")]
