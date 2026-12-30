"""Audit of 30.12.2026: long help, refused replies, edited commands, Turkish numbers, watchlist file."""

import asyncio
import logging
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from telegram import Chat, Message, MessageEntity, Update, User
from telegram.error import BadRequest
from telegram.ext import CommandHandler


class HelpLengthTest(unittest.TestCase):
    def test_help_is_sent_in_parts_telegram_accepts(self):
        from bot.start import HELP_TEXT, KEYBOARD, start

        sent = []

        async def reply_text(text, reply_markup=None):
            sent.append((text, reply_markup))

        message = SimpleNamespace(reply_text=reply_text)
        asyncio.run(start(SimpleNamespace(message=message, effective_message=message), SimpleNamespace(args=[])))
        self.assertTrue(all(len(t.encode("utf-16-le")) // 2 <= 4096 for t, _ in sent))
        self.assertEqual("".join(t for t, _ in sent).replace("\n", ""), HELP_TEXT.replace("\n", ""))
        self.assertIs(sent[-1][1], KEYBOARD)


class RefusedReplyTest(unittest.TestCase):
    def test_refused_command_reply_is_an_error_and_the_user_is_told(self):
        from bot import handlers

        sent = []

        async def reply_text(text, **_):
            sent.append(text)

        update = mock.Mock(spec=Update)
        update.effective_message = SimpleNamespace(reply_text=reply_text)
        context = SimpleNamespace(error=BadRequest("Message is too long"), job=None)
        with self.assertLogs(handlers.logger, level=logging.ERROR):
            asyncio.run(handlers.on_error(update, context))
        self.assertEqual(len(sent), 1)

    def test_a_refusal_that_lost_nothing_stays_a_warning(self):
        """An ERROR line closes the release gate; a late button press must not."""
        from bot import handlers

        for text in ("Message is not modified", "Query is too old and response timeout expired", "Query_id_invalid"):
            with self.subTest(text=text), mock.patch.object(handlers, "_network_reported_at", None):
                context = SimpleNamespace(error=BadRequest(text), job=None)
                with self.assertLogs(handlers.logger, level=logging.WARNING) as logged:
                    asyncio.run(handlers.on_error(mock.Mock(spec=Update), context))
                self.assertEqual([r.levelno for r in logged.records], [logging.WARNING])


class EditedMessageTest(unittest.TestCase):
    def test_editing_a_command_does_not_run_it_again(self):
        from bot.handlers import register_handlers

        added = []
        app = SimpleNamespace(add_handler=added.append, add_error_handler=lambda *_: None)
        register_handlers(app, chat_id=42)
        handler = next(h for h in added if isinstance(h, CommandHandler) and "trade" in h.commands)
        message = Message(1, datetime.now(timezone.utc), Chat(42, "private"), from_user=User(42, "a", False),
                          text="/trade al THYAO 100 10",
                          entities=(MessageEntity(MessageEntity.BOT_COMMAND, 0, 6),))
        message.set_bot(SimpleNamespace(username="bot"))
        self.assertTrue(handler.check_update(Update(1, message=message)))
        self.assertFalse(handler.check_update(Update(2, edited_message=message)))


class TurkishNumberTest(unittest.TestCase):
    def test_a_thousands_dot_is_not_a_decimal_point(self):
        from bot.analysis import _parse_price
        from core.alerts.levels import _number
        from core.ledger.commands import parse_number
        from core.market.upper_buy import _parse

        for parse in (_parse_price, _number, parse_number, _parse):
            with self.subTest(parse=parse.__module__):
                self.assertEqual(parse("1.250"), 1250.0)
                self.assertEqual(parse("1.250,50"), 1250.5)
                self.assertEqual(parse("240,5"), 240.5)
                self.assertEqual(parse("240.5"), 240.5)
                self.assertEqual(parse("0.125"), 0.125)

    def test_english_grouping_is_refused_not_misread(self):
        from core.infrastructure.numbers import parse_tr_number

        with self.assertRaises(ValueError):
            parse_tr_number("1,250.50")

    def test_a_dividend_per_share_with_an_ambiguous_dot_asks_for_a_comma(self):
        from core.ledger.book import LedgerError
        from core.ledger.commands import parse_trade

        with self.assertRaisesRegex(LedgerError, "virgül"):
            parse_trade(["temettü", "THYAO", "100", "3.442"])
        self.assertEqual(parse_trade(["temettü", "THYAO", "100", "3,442"]).price, 3.442)

    def test_a_trade_price_or_fee_with_an_ambiguous_dot_asks_for_a_comma(self):
        """Independent review of 0.99.209: '12.345' became 12 345 TL in the ledger, where no row is ever deleted."""
        from core.ledger.book import LedgerError
        from core.ledger.commands import parse_trade

        for words in ("al THYAO 100 12.345", "al THYAO 100 285,50 3.125", "bedelli THYAO 100 1.000"):
            with self.subTest(words=words), self.assertRaisesRegex(LedgerError, "belirsiz"):
                parse_trade(words.split())
        trade = parse_trade("al THYAO 1.000 1.250,50 3,125 28.12.2026".split())
        self.assertEqual((trade.quantity, trade.price, trade.fee), (1000, 1250.5, 3.125))

    def test_not_a_finite_number_is_refused(self):
        from bot.analysis import _parse_price
        from core.alerts.budget import parse_args
        from core.alerts.levels import _number

        for parse in (_parse_price, _number):
            for raw in ("inf", "nan"):
                with self.subTest(parse=parse.__module__, raw=raw), self.assertRaises(ValueError):
                    parse(raw)
        for raw in ("inf", "nan"):
            with self.assertRaises(ValueError):
                parse_args(["ekle", "THYAO", raw])
        self.assertEqual(parse_args(["ekle", "THYAO", "1.000"])[2], ("THYAO.IS", 1000.0))


class WatchlistFileTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "watchlist.json"
        from core.watchlist import repository

        patch = mock.patch.object(repository, "WATCHLIST_FILE", self.path)
        patch.start()
        self.addCleanup(patch.stop)

    def test_a_damaged_file_is_not_shown_as_an_empty_list(self):
        from core.infrastructure.exceptions import PersonalFileError
        from core.watchlist.service import get_watchlist

        self.path.write_text('{"1": ["EREGL.IS",', encoding="utf-8")
        with self.assertRaises(PersonalFileError):
            get_watchlist(1)

    def test_a_file_that_is_not_utf8_is_damaged_not_empty(self):
        from core.infrastructure.exceptions import PersonalFileError
        from core.watchlist.service import get_watchlist

        self.path.write_bytes(b'{"1": ["\xdd.IS"]}')
        with self.assertRaises(PersonalFileError):
            get_watchlist(1)

    def test_a_failed_save_keeps_the_old_list(self):
        from core.watchlist.repository import save_watchlist

        save_watchlist({"1": ["EREGL.IS"]})
        before = self.path.read_bytes()
        with mock.patch("os.fsync", side_effect=OSError("disk full")), self.assertRaises(OSError):
            save_watchlist({"1": ["THYAO.IS"]})
        self.assertEqual(self.path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
