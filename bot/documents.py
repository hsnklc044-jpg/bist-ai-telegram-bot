"""
QuantBIST
Documents sent to the bot: the owner's monthly Borsa İstanbul DataStore files (KARARLAR 24, 09.12.2026).

Only the owner is answered: a private chat whose user is the configured chat id (in a private chat the chat id is
the user's id) and, when USER_ID is set, that user too (the commands' own rule). Any other document is ignored with one INFO line that says nothing about it, and nothing is
downloaded. The owner's document is downloaded into a temporary folder, never into the inbox; core.official.upload
checks it there with the importers' own readers and only then saves it where the nightly 02:30 import reads it.
A document over Telegram's 20 MB download limit is refused before the download (the 30-50 MB price file comes
zipped). Documents are taken one after another. No traceback reaches the chat.
"""

from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path

from telegram import Update
from telegram.constants import ChatType
from telegram.ext import ContextTypes

from bot.common import reply
from core.infrastructure.logger import get_logger
from core.official import upload

logger = get_logger(__name__)

DOWNLOAD_TIMEOUT = 60  # seconds to wait for the next part of a download (20 MB on a slow line)


def is_owner(update: Update, owner_id: int, user_id: int = 0) -> bool:
    """The owner's private chat: the chat and its user are both the configured chat id. `user_id` is USER_ID (0: not
    set): with another user there the commands do not answer this chat's user, so neither do documents."""

    chat, user = update.effective_chat, update.effective_user
    return (bool(owner_id) and chat is not None and user is not None and chat.type == ChatType.PRIVATE
            and chat.id == owner_id and user.id == owner_id and user_id in (0, owner_id))


def document_handler(owner_id: int, user_id: int = 0):
    """The callback registered for documents (bot.handlers.register_handlers); `owner_id` is config.chat_id and
    `user_id` config.user_id. One document at a time: a month's file is about 50 MB of text in memory while it is
    checked, and a year of files sent together would take the memory and the threads the other jobs use."""

    one_at_a_time = asyncio.Lock()

    async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        await receive(update, context, owner_id, user_id, one_at_a_time)

    handle.owner_id, handle.user_id = owner_id, user_id
    return handle


async def receive(update: Update, context: ContextTypes.DEFAULT_TYPE, owner_id: int, user_id: int,
                  one_at_a_time: asyncio.Lock) -> None:
    message = update.effective_message
    document = getattr(message, "document", None)
    if document is None:
        return
    if not is_owner(update, owner_id, user_id):
        logger.info("A document from outside the owner's private chat was ignored.")
        return
    name = document.file_name or ""
    refused = upload.precheck(name)
    if refused:  # a name that can never be saved: not downloaded
        await reply(update, upload.message(upload.Result(name, refused=refused)))
        return
    if document.file_size is not None and document.file_size > upload.MAX_DOCUMENT:
        await reply(update, upload.too_big(name, document.file_size))
        return
    async with one_at_a_time:
        answer = await _download_and_save(context, document, name)
    await reply(update, answer)


async def _download_and_save(context: ContextTypes.DEFAULT_TYPE, document, name: str) -> str:
    from telegram.error import BadRequest, TelegramError

    with tempfile.TemporaryDirectory(prefix=upload.DOWNLOAD_PREFIX, ignore_cleanup_errors=True) as folder:
        path = Path(folder) / "belge"  # never the sent name: a name never becomes a path
        try:
            file = await context.bot.get_file(document.file_id)
            await file.download_to_drive(custom_path=path, read_timeout=DOWNLOAD_TIMEOUT)
        except BadRequest as exc:
            if "too big" in str(exc).lower():
                return upload.too_big(name)
            logger.warning("Document download refused by Telegram (%s)", type(exc).__name__)
            return f"Dosya indirilemedi: {upload.shown(name)}. Telegram dosyayı vermedi; yeniden gönderin."
        except TelegramError as exc:
            logger.warning("Document download failed (%s)", type(exc).__name__)
            return (f"Dosya indirilemedi: {upload.shown(name)}. Bağlantı sorunu olabilir; "
                    "biraz sonra yeniden gönderin.")
        except Exception:  # noqa: BLE001 - the trace goes to the log, never to the chat
            logger.exception("Document download failed")
            return f"Dosya indirilemedi: {upload.shown(name)}. Ayrıntı log dosyasında."
        try:
            result = await asyncio.to_thread(upload.save_document, path, name)
        except Exception:  # noqa: BLE001 - the trace goes to the log, never to the chat
            logger.exception("Document could not be processed")
            return f"Dosya işlenemedi: {upload.shown(name)}. Ayrıntı log dosyasında."
    return upload.message(result)


__all__ = ["document_handler", "is_owner", "receive"]
