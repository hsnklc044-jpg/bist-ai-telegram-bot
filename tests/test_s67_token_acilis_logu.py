"""A1 second eye, 29.11.2026, S67 (follow-up of audit B-003).

When Telegram rejects the token at bot start, python-telegram-bot's InvalidToken text holds the token; the library
logs it with its traceback and main() let it reach stderr. Fake token, no network. Written before the fix: red first."""

import io
import logging
from types import SimpleNamespace

import pytest
from telegram.error import InvalidToken

from bot import application
from core.infrastructure import logger as qb_logger

FAKE = "123456789:" + "A" * 35
REJECTED = f"The token `{FAKE}` was rejected by the server."


def installed_formatter():
    """The formatter QuantBIST put on the root handlers (console and quantbist.log share it)."""

    qb_logger.get_logger(__name__)
    return next(h.formatter for h in logging.getLogger().handlers
                if h.formatter is not None and h.formatter._fmt == qb_logger.LOG_FORMAT)


def test_a_library_traceback_holding_the_token_is_written_without_it():
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(installed_formatter())
    library = logging.getLogger("telegram.ext.Application")
    library.addHandler(handler)
    try:
        try:
            raise InvalidToken(REJECTED)
        except InvalidToken:
            library.exception("Network Retry Loop (Bootstrap Initialize Application): Invalid token.")
    finally:
        library.removeHandler(handler)

    written = stream.getvalue()
    assert "Invalid token" in written and "InvalidToken" in written  # the line and its traceback stay
    assert FAKE not in written


def test_a_rejected_token_ends_the_bot_with_exit_code_1_and_no_token_in_the_output(monkeypatch, caplog, capsys):
    class App:
        def run_polling(self, **kwargs):
            raise InvalidToken(REJECTED)

    monkeypatch.setattr(application, "require_bot_settings",
                        lambda: SimpleNamespace(app_name="QuantBIST", version="0", chat_id=1))
    monkeypatch.setattr(application, "build_app", App)
    caplog.set_level(logging.INFO, logger=application.__name__)

    with pytest.raises(SystemExit) as stop:
        application.main()

    assert stop.value.code == 1
    assert stop.value.__suppress_context__  # the traceback with the token is not printed
    assert any(r.levelno == logging.ERROR and "token" in r.getMessage() for r in caplog.records)
    assert FAKE not in caplog.text + "".join(capsys.readouterr())
