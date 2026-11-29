"""A1 second eye, 29.11.2026, S68 (follow-up of audit B-060).

A job whose send ended in RetryAfter or Forbidden left "Telegram handler failed." without the job's name.
No network. Written before the fix: red first."""

import asyncio
import logging
from types import SimpleNamespace

import pytest
from telegram.error import Forbidden, RetryAfter

from bot import handlers


@pytest.mark.parametrize("error", [RetryAfter(5), Forbidden("bot was blocked by the user")])
def test_a_jobs_refused_send_is_an_error_line_with_the_jobs_name(error, caplog):
    context = SimpleNamespace(error=error, job=SimpleNamespace(name="otonom_summary", chat_id=1))
    caplog.set_level(logging.DEBUG, logger=handlers.__name__)

    asyncio.run(handlers.on_error(None, context))

    lines = [r for r in caplog.records if r.name == handlers.__name__]
    assert [r.levelno for r in lines] == [logging.ERROR]  # as before: a refusal is an ERROR
    assert "otonom_summary" in lines[0].getMessage()
