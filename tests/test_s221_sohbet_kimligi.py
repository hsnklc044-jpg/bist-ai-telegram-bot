"""S221 (29.12.2026): the start line held the chat id, so everyone who printed that line printed the id too.
The line itself no longer holds it; the gate, the 21:00 summary and the health scripts read only its first part."""

import logging
from types import SimpleNamespace

from bot import application
from core.otonom import installs_today

CHAT, USER = 1790000001, 1790000002


def test_the_start_line_holds_no_chat_or_user_id(monkeypatch, caplog):
    monkeypatch.setattr(application, "require_bot_settings", lambda: SimpleNamespace(
        app_name="QuantBIST", version="9.9.9", chat_id=CHAT, user_id=USER, bot_token="x"))
    monkeypatch.setattr(application, "build_app", lambda: SimpleNamespace(run_polling=lambda **kwargs: None))
    caplog.set_level(logging.INFO, logger=application.__name__)

    application.main()

    lines = [r.getMessage() for r in caplog.records]
    assert any("QuantBIST v9.9.9 Telegram bot started" in line for line in lines)  # the form every reader looks for
    assert not any(str(CHAT) in line or str(USER) in line for line in lines)


def test_the_summary_still_reads_the_new_line():
    from datetime import date

    log = [f"2027-01-0{d} 21:44:10,1 | INFO | bot.application | QuantBIST v0.99.{v} Telegram bot started."
           for d, v in ((1, 1), (2, 2))]
    assert installs_today(log, date(2027, 1, 2)) == [("0.99.2", "21:44")]
