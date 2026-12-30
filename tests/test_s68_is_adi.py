"""A1 second eye, 29.11.2026, S68 (follow-up of audit B-060).

A job whose send ended in RetryAfter or Forbidden left "Telegram handler failed." without the job's name.
10.12.2026 (independent read, finding A4): a BadRequest (Telegram refused the message itself: too long, chat not found,
bad HTML) is a NetworkError subclass in python-telegram-bot and was logged as an outage WARNING, although
RecordingBot._send_with_retries already treats it as a final refusal. A job's BadRequest is an ERROR line with the
job's name too; outside a job nothing changed. No network. Written before the fix: red first."""

import asyncio
import logging
from types import SimpleNamespace

import pytest
from telegram.error import BadRequest, Forbidden, NetworkError, RetryAfter

from bot import handlers


@pytest.mark.parametrize("error", [RetryAfter(5), Forbidden("bot was blocked by the user"),
                                   BadRequest("Message is too long"), BadRequest("Chat not found")])
def test_a_jobs_refused_send_is_an_error_line_with_the_jobs_name(error, caplog):
    context = SimpleNamespace(error=error, job=SimpleNamespace(name="otonom_summary", chat_id=1))
    caplog.set_level(logging.DEBUG, logger=handlers.__name__)

    asyncio.run(handlers.on_error(None, context))

    lines = [r for r in caplog.records if r.name == handlers.__name__]
    assert [r.levelno for r in lines] == [logging.ERROR]  # as before: a refusal is an ERROR
    assert "otonom_summary" in lines[0].getMessage()


def test_a_jobs_message_is_not_modified_stays_a_warning(caplog):
    """Merkez 11.12 (Z59): 'Message is not modified' is Telegram saying the edit changed nothing; the message is not
    lost. As an ERROR it would lock release-gate line 2 and the end-of-day count for nothing."""

    context = SimpleNamespace(error=BadRequest("Message is not modified: specified new message content and reply "
                                               "markup are exactly the same"),
                              job=SimpleNamespace(name="screen_watch", chat_id=1))
    caplog.set_level(logging.DEBUG, logger=handlers.__name__)

    asyncio.run(handlers.on_error(None, context))

    lines = [r for r in caplog.records if r.name == handlers.__name__]
    assert [r.levelno for r in lines] == [logging.WARNING]
    assert "screen_watch" in lines[0].getMessage()


@pytest.mark.parametrize("text", ["Message is not modified", "Message is too long", "Query is too old"])
def test_a_bad_request_outside_a_job_is_still_the_outage_warning(text, caplog, monkeypatch):
    """Independent audit 23.12 (A4, T1): with only 'not modified' here, an ERROR for every refusal outside a job too
    stayed green; a late button press would then close release-gate line 2."""
    context = SimpleNamespace(error=BadRequest(text))
    caplog.set_level(logging.DEBUG, logger=handlers.__name__)
    monkeypatch.setattr(handlers, "_network_reported_at", None)

    asyncio.run(handlers.on_error(None, context))

    lines = [r for r in caplog.records if r.name == handlers.__name__]
    assert [r.levelno for r in lines] == [logging.WARNING]  # unchanged: only a job's lost message is an ERROR


def test_a_jobs_timeout_is_still_a_warning_with_the_jobs_name(caplog):
    context = SimpleNamespace(error=NetworkError("getaddrinfo failed"), job=SimpleNamespace(name="otonom_summary"))
    caplog.set_level(logging.DEBUG, logger=handlers.__name__)

    asyncio.run(handlers.on_error(None, context))

    lines = [r for r in caplog.records if r.name == handlers.__name__]
    assert [r.levelno for r in lines] == [logging.WARNING]  # B-060: an outage is a WARNING, as before
    assert "otonom_summary" in lines[0].getMessage()
