"""Denetim 28.11.2026, B-001: the bot's own messages (job messages and replies) went out in one attempt with
python-telegram-bot's default timeouts (5 s to connect, read and write, 1 s for a free connection); 8 messages were
lost in 17 days (logs/telegram_giden.jsonl: the 21:0x robot summaries of 14, 18, 19, 20, 22, 23 and 24.11 "Timed
out", the 24.11 20:00:21 health alert). The daily report's own sender (3 attempts, 30 s) delivered 58 of 58.

A network error or a timeout is tried again: 3 attempts, 5 and 20 s apart. A RetryAfter waits as long as Telegram
asks and counts as an attempt. A refusal (BadRequest, Forbidden) is final. The outbox gets one line per message
with the last result. No network and no real wait: the sender is a fake, asyncio.sleep and time.sleep are patched.
Written before the fix: red first."""

import asyncio
import json
from unittest import mock

import httpx
import pytest
from telegram.error import BadRequest, Forbidden, NetworkError, RetryAfter, TimedOut

from bot import application
from core.infrastructure import outbox

TOKEN = "1:x"
CHAT = 42


def outbox_rows():
    path = outbox.OUTBOX_FILE
    if not path.exists():
        return []
    return [(r["kaynak"], r["sonuc"]) for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())]


def send(*failures):
    """One RecordingBot.send_message; the fake Telegram raises `failures` in turn, then takes the message.
    Returns (the result or the exception, the attempts, the asyncio waits)."""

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
            mock.patch("time.sleep", side_effect=blocking.append):
        bot = application.RecordingBot(token=TOKEN)
        try:
            outcome = asyncio.run(bot.send_message(CHAT, "robot özeti"))
        except Exception as exc:  # noqa: BLE001 - the test looks at it
            outcome = exc
    assert blocking == []  # never a blocking wait inside the bot
    return outcome, attempts, waits


def test_two_timeouts_then_success_is_one_message_one_outbox_line_and_waits_5_and_20():
    outcome, attempts, waits = send(TimedOut(), TimedOut())
    assert outcome == "mesaj"
    assert len(attempts) == 3
    assert waits == [5, 20]
    assert outbox_rows() == [("bot", "gönderildi")]  # no "başarısız" line for the attempts in between


def test_a_network_error_is_tried_again_too():
    outcome, attempts, waits = send(NetworkError("httpx.ConnectError: [Errno 11001] getaddrinfo failed"))
    assert outcome == "mesaj"
    assert waits == [5]
    assert outbox_rows() == [("bot", "gönderildi")]


def test_after_three_failed_attempts_the_error_is_raised_and_recorded_once():
    outcome, attempts, waits = send(TimedOut(), TimedOut(), TimedOut())
    assert isinstance(outcome, TimedOut)
    assert len(attempts) == 3
    assert waits == [5, 20]
    assert outbox_rows() == [("bot", "başarısız")]


@pytest.mark.filterwarnings("ignore::DeprecationWarning")  # python-telegram-bot 22.2+: int retry_after
@pytest.mark.parametrize("timedelta_api", ["false", "true"])
def test_retry_after_waits_as_long_as_telegram_asks_and_counts_as_an_attempt(timedelta_api, monkeypatch):
    monkeypatch.setenv("PTB_TIMEDELTA", timedelta_api)  # the library's int form now, its timedelta form later
    outcome, attempts, waits = send(RetryAfter(3))
    assert outcome == "mesaj"
    assert len(waits) == 1 and waits[0] >= 3

    outcome, attempts, waits = send(RetryAfter(3), TimedOut(), TimedOut())
    assert isinstance(outcome, TimedOut)  # the RetryAfter was the first of the three attempts
    assert len(attempts) == 3


@pytest.mark.parametrize("refusal", [BadRequest("Message is too long"), Forbidden("Forbidden: bot was blocked")])
def test_a_refusal_is_tried_once_and_raised(refusal):
    outcome, attempts, waits = send(refusal)
    assert outcome is refusal
    assert len(attempts) == 1
    assert waits == []
    assert outbox_rows() == [("bot", "başarısız")]


def test_the_bot_request_waits_20_s_and_5_s_for_a_free_connection():
    bot = application._bot(TOKEN)
    request = bot._request[1]  # the one every send uses; [0] is getUpdates (polling)
    assert request._client_kwargs["timeout"] == httpx.Timeout(connect=20, read=20, write=20, pool=5)
    assert request._client_kwargs["limits"].max_connections == 256
