"""
QuantBIST
Telegram Application
"""

from __future__ import annotations

import asyncio
from datetime import timedelta

from telegram.ext import Application, ApplicationBuilder, ExtBot

from bot.handlers import register_handlers
from bot.scheduler import (
    schedule_backup_catch_up,
    schedule_daily_report,
    schedule_fundamentals_inbox,
    schedule_heartbeat,
    schedule_macro_refresh,
    schedule_morning_screens,
    schedule_official_prices,
    schedule_otonom_summary,
    schedule_portfolio_health,
    schedule_power_watch,
    schedule_prediction_ledger,
    schedule_report_watch,
    schedule_signal_tracking,
    schedule_weekly_summary,
)
from core.infrastructure.logger import get_logger
from core.infrastructure.settings import require_bot_settings

logger = get_logger(__name__)

SEND_ATTEMPTS = 3
SEND_PAUSES = (5, 20)  # seconds before the 2nd and the 3rd attempt, as the daily report's sender (core.reports.daily)


class RecordingBot(ExtBot):
    """Every message the bot sends (replies and job messages) is copied to logs/telegram_giden.jsonl with its
    source (core.infrastructure.outbox; the user's 10.11.2026 request). A failed send is recorded too.
    B-001 (audit 28.11.2026): a network error or a timeout is tried again (SEND_ATTEMPTS, SEND_PAUSES apart); a
    RetryAfter waits as long as Telegram asks and counts as an attempt; a refusal (BadRequest, Forbidden) is final.
    One outbox line per message, with the last attempt's result."""

    async def send_message(self, chat_id, text, *args, **kwargs):
        from core.infrastructure import outbox
        from core.market import trust

        text = trust.note_outgoing(text)  # level 3 data: one line under the title (J, 11.11.2026)
        try:
            message = await self._send_with_retries(chat_id, text, *args, **kwargs)
        except Exception:
            outbox.record(outbox.current_source(), text, False)
            raise
        outbox.record(outbox.current_source(), text, True)
        return message

    async def _send_with_retries(self, chat_id, text, *args, **kwargs):
        from telegram.error import BadRequest, NetworkError, RetryAfter

        for attempt in range(1, SEND_ATTEMPTS + 1):
            try:
                return await super().send_message(chat_id, text, *args, **kwargs)
            except BadRequest:  # a NetworkError subclass in python-telegram-bot, but Telegram refused the message
                raise
            except (NetworkError, RetryAfter) as exc:  # TimedOut is a NetworkError
                if attempt == SEND_ATTEMPTS:
                    raise
                wait = _seconds(exc.retry_after) if isinstance(exc, RetryAfter) else SEND_PAUSES[attempt - 1]
                logger.warning("Telegram send failed (attempt %d of %d), trying again in %s s: %s",
                               attempt, SEND_ATTEMPTS, wait, exc)
                await asyncio.sleep(wait)


def _seconds(period) -> float:
    """RetryAfter.retry_after: seconds in python-telegram-bot 22 (deprecated since 22.2), a timedelta later."""

    return period.total_seconds() if isinstance(period, timedelta) else float(period)


def _bot(token: str) -> RecordingBot:
    """256 connections as ApplicationBuilder's default (1 for polling). B-001: a send waits 20 s to connect, write
    and read and 5 s for a free connection (the library's 5 s and 1 s timed out 8 messages in 17 days)."""

    from telegram.request import HTTPXRequest

    return RecordingBot(token=token, request=HTTPXRequest(connection_pool_size=256, connect_timeout=20,
                                                          read_timeout=20, write_timeout=20, pool_timeout=5),
                        get_updates_request=HTTPXRequest(connection_pool_size=1))

# A network error while starting (e.g. DNS not ready right after the PC wakes up) is retried
# with python-telegram-bot's back-off (1 s growing to 30 s); a TimedOut is retried at once after
# its own ~7 s timeout. -1 = until Telegram answers. A limit is not safe: on 16.11 23:03 twenty
# timeouts were gone in ~2 minutes, the bot exited with code 1, and the "QuantBIST Bot" task does
# not restart a program that exits with an error (its restart setting covers a failed launch only).
# A wrong token is never retried.
BOOTSTRAP_RETRIES = -1


async def _set_menu(app: Application) -> None:
    """Fill Telegram's "Menu" list; a failure only costs the list, never the bot."""

    from telegram import BotCommand

    from bot.handlers import MENU

    try:
        await app.bot.set_my_commands([BotCommand(c, d) for c, d in MENU])
    except Exception:  # noqa: BLE001
        logger.warning("Telegram command menu not set", exc_info=True)


async def _start_up(app: Application) -> None:
    await _set_menu(app)
    _warm_templates()


def _warm_templates() -> None:
    """The template cards in the background: /tara and /tara_sablonlar never wait for them."""

    import threading

    from core.screen import templates

    def run():
        try:
            templates.warm()
        except Exception:  # noqa: BLE001 - only the cards are late
            logger.warning("Template cards not computed", exc_info=True)

    threading.Thread(target=run, name="tara-templates", daemon=True).start()


def build_app() -> Application:
    config = require_bot_settings()

    app = ApplicationBuilder().bot(_bot(config.bot_token)).post_init(_start_up).build()

    register_handlers(app, config.chat_id, config.user_id)
    schedule_daily_report(app)
    schedule_report_watch(app, config.chat_id)
    schedule_heartbeat(app)
    schedule_power_watch(app, config.chat_id)
    schedule_macro_refresh(app)
    schedule_backup_catch_up(app, config.chat_id)
    schedule_fundamentals_inbox(app, config.chat_id)
    schedule_portfolio_health(app, config.chat_id)
    schedule_weekly_summary(app, config.chat_id)
    schedule_otonom_summary(app, config.chat_id)
    schedule_morning_screens(app, config.chat_id)
    schedule_signal_tracking(app, config.chat_id)
    schedule_official_prices(app, config.chat_id)
    schedule_prediction_ledger(app, config.chat_id)

    return app


def main() -> None:
    from telegram.error import InvalidToken

    config = require_bot_settings()

    app = build_app()

    # S221: no chat id here; the gate and the health scripts look for "v<version> Telegram bot started"
    logger.info("%s v%s Telegram bot started.", config.app_name, config.version)

    try:
        app.run_polling(bootstrap_retries=BOOTSTRAP_RETRIES)
    except InvalidToken:  # S67: its text holds the token; the traceback must not reach stderr
        logger.error("Telegram token reddedildi; bot başlamadı. .env içindeki BOT_TOKEN değerini denetleyin.")
        raise SystemExit(1) from None
