"""Independent read of the code that went live after v0.99.171 (10.12.2026), finding A3: the same class as audit B-002.

`scheduler._guarded` asks `retry.should_alert` whether the critical alert of a job that failed 5 times may be sent,
and should_alert wrote the "told" mark to critical_alerts.json BEFORE the message was sent. When the network is down,
the job fails five times and the alert fails too: the mark stayed, and the same job and error type was silent for the
next 6 hours (QUIET) although nobody had been told. The mark is written only after Telegram took the alert.
No network and no real wait: the sender is a fake, asyncio.sleep is patched. Written before the fix: red first."""

import asyncio
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest import mock

import pytest
from telegram.error import NetworkError

from bot import scheduler
from core.infrastructure import retry
from core.market.calendar import ISTANBUL

NOW = datetime(2026, 12, 10, 15, 0, tzinfo=ISTANBUL)


@pytest.fixture
def state(tmp_path, monkeypatch):
    monkeypatch.setattr(retry, "STATE_FILE", tmp_path / "critical_alerts.json")
    return retry.STATE_FILE


def failing_job():
    raise OSError("network is unreachable")


def guarded(send):
    """One _guarded run of a job that fails every attempt; `send` is the context bot's send_message."""

    async def no_wait(seconds):
        return None

    context = SimpleNamespace(job=SimpleNamespace(chat_id=7), bot=SimpleNamespace(send_message=send))
    with mock.patch("asyncio.sleep", no_wait):
        return asyncio.run(scheduler._guarded(context, "saatlik takip", failing_job))


def test_an_alert_that_could_not_be_sent_is_not_marked_as_told(state):
    sent = []

    async def network_down(chat_id, text):
        raise NetworkError("httpx.ConnectError: getaddrinfo failed")

    async def network_back(chat_id, text):
        sent.append(text)

    with pytest.raises(NetworkError):
        guarded(network_down)  # the alert did not go: this must not start the 6 quiet hours
    assert not state.exists() or "saatlik takip" not in state.read_text(encoding="utf-8")

    guarded(network_back)  # the next failure of the same job can still tell the user
    assert len(sent) == 1 and "KRİTİK" in sent[0]


def test_an_alert_that_was_sent_is_told_once_per_quiet_period(state):
    sent = []

    async def send(chat_id, text):
        sent.append(text)

    guarded(send)
    guarded(send)  # the quiet period: one message, not one per failure

    assert len(sent) == 1
    assert "saatlik takip|OSError" in state.read_text(encoding="utf-8")


def test_should_alert_can_ask_without_marking_and_mark_alerted_writes_the_mark(state):
    exc = retry.RetryExhausted("saatlik takip", 5, OSError("x"))

    assert retry.should_alert(exc, NOW, state, mark=False) is True
    assert not state.exists()  # asking is not telling
    assert retry.should_alert(exc, NOW, state, mark=False) is True

    retry.mark_alerted(exc, NOW, state)
    assert retry.should_alert(exc, NOW + timedelta(hours=1), state, mark=False) is False
    assert retry.should_alert(exc, NOW + timedelta(hours=7), state, mark=False) is True


def test_the_default_still_marks_when_asked_so_the_old_callers_keep_working(state):
    exc = retry.RetryExhausted("saatlik takip", 5, OSError("x"))

    assert retry.should_alert(exc, NOW, state) is True
    assert retry.should_alert(exc, NOW + timedelta(hours=1), state) is False
