"""KARARLAR 24 (the owner's decision, 09.12.2026): the owner sends the monthly Borsa İstanbul DataStore files to the
bot on Telegram; the bot checks them and saves them where the nightly 02:30 import reads them (prices.INBOX,
indices.INBOX/YYYYMM). Written before the code: red first.

- Only the owner is answered: a private chat whose user is the configured chat id. Anyone else is ignored, with one
  INFO line that says nothing about the file, and nothing is downloaded.
- Telegram lets a bot download at most 20 MB: a larger document is refused before the download ("zip yapıp
  gönderin"); the 30-50 MB price file comes zipped.
- Names and months as the importers know them; zip paths only at the top or in one YYYYMM folder; a zip bomb and a
  too large unpacked size are refused before anything is unpacked.
- The file is checked in a temporary folder by the importers' own readers (the K-84 header rules): a refused file
  never reaches the inbox. A file already there is never replaced: the same bytes are "zaten var", other bytes keep
  the old file."""

import asyncio
import errno
import io
import logging
import os
import shutil
import stat
import struct
import tempfile
import threading
import time
import zipfile
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pytest

from core.official import compare, indices, prices
from tests.test_official_indices import NEW_HEAD as INDEX_HEAD
from tests.test_official_indices import OLD_HEAD as OLD_INDEX_HEAD
from tests.test_official_indices import new_row as index_row
from tests.test_official_prices import NEW_HEAD as PRICE_HEAD
from tests.test_official_prices import NEW_HEAD_EN as PRICE_HEAD_EN
from tests.test_official_prices import OLD_HEAD as OLD_PRICE_HEAD
from tests.test_official_prices import new_row as price_row
from tests.test_official_prices import old_row as old_price_row

OWNER = 42
TODAY = date(2026, 12, 9)
PRICE = "PP_GUNSONUFIYATHACIM.M.202611.csv"
INDEX = "PP_GUNSONUENDEKS_M.csv"


def last_weekday(month: str) -> date:
    """The month's last session day (no month here ends with a holiday; the test that needs one says its days)."""

    day = (date(int(month[:4]), int(month[4:]), 28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    while day.weekday() > 4:
        day -= timedelta(days=1)
    return day


def price_csv(month="202611", codes=("THYAO", "GARAN", "ASELS"), head=PRICE_HEAD, day=None) -> bytes:
    day = f"{month[:4]}-{month[4:]}-{day or last_weekday(month).day:02d}"
    rows = [price_row(day, f"{code}.E", close=str(10 + i)) for i, code in enumerate(codes)]
    return ("\r\n".join([head, PRICE_HEAD_EN, *rows]) + "\r\n").encode("utf-8")


def index_csv(month="202611", days=None, head=INDEX_HEAD) -> bytes:
    days = days or (2, last_weekday(month).day)
    rows = [index_row(f"{d:02d}/{month[4:]}/{month[:4]}", "XU100", str(10000 + d)) for d in days]
    return ("\r\n".join(["Günsonu Endeks - Aylık", "", head, *rows]) + "\r\n").encode("utf-16")


def zipped(members: dict) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        for name, data in members.items():
            zf.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    return buffer.getvalue()


def encrypted(data: bytes) -> bytes:
    """Python cannot write an encrypted zip: bit 0 (encrypted) is set in the one member's local and central header."""

    raw = bytearray(data)
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        (info,) = zf.infolist()
        raw[info.header_offset + 6] |= 0x1  # local file header: general purpose flag at offset 6
        raw[zf.start_dir + 8] |= 0x1  # central directory header: general purpose flag at offset 8
    return bytes(raw)


@pytest.fixture
def inbox(tmp_path, monkeypatch):
    folders = SimpleNamespace(root=tmp_path / "inbox", prices=tmp_path / "inbox" / "bist",
                              indices=tmp_path / "inbox" / "bist_endeks")
    monkeypatch.setattr(prices, "INBOX", folders.prices)
    monkeypatch.setattr(indices, "INBOX", folders.indices)
    yield folders
    # D1 (independent review 30.12.2026): whatever a test got accepted, the night's real import reads it to the end
    night = tmp_path / "gece.db"
    prices.import_folder(db=night)
    indices.import_folder(db=night)


def files_in(root: Path) -> list[str]:
    """Every file under root (temporary files too), as relative paths."""

    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()) if root.exists() else []


def send(tmp_path, name, data, today=TODAY):
    """The core step as the bot runs it: the document is already downloaded into a temporary folder."""

    from core.official import upload

    folder = tmp_path / "indirilen"
    folder.mkdir(exist_ok=True)
    path = folder / "belge"
    path.write_bytes(data)
    return upload.save_document(path, name, today=today)


def statuses(result) -> list[str]:
    return [o.status for o in result.outcomes]


class FakeBot:
    """get_file and download_to_drive without a network; records the file ids asked for."""

    def __init__(self, data=b"", error=None):
        self.data, self.error, self.asked = data, error, []

    async def get_file(self, file_id, **kwargs):
        self.asked.append(file_id)
        if self.error:
            raise self.error
        data = self.data

        class File:
            async def download_to_drive(self, custom_path=None, **kw):
                Path(custom_path).write_bytes(data)
                return Path(custom_path)

        return File()


def deliver(name, data, chat=OWNER, user=OWNER, kind="private", size=None, bot=None, allowed=0):
    """A document message through the bot's handler (`allowed`: USER_ID); the replies and the fake bot."""

    from bot.documents import document_handler

    replies = []

    async def reply_text(text, **kwargs):
        replies.append(text)

    document = SimpleNamespace(file_name=name, file_id="belge-1", file_size=len(data) if size is None else size)
    message = SimpleNamespace(document=document, reply_text=reply_text, chat=SimpleNamespace(id=chat, type=kind))
    update = SimpleNamespace(message=message, effective_message=message,
                             effective_chat=SimpleNamespace(id=chat, type=kind),
                             effective_user=SimpleNamespace(id=user))
    bot = bot or FakeBot(data)
    asyncio.run(document_handler(OWNER, *([allowed] if allowed else []))(update, SimpleNamespace(bot=bot)))
    return replies, bot


class TestOwnerOnly:
    @pytest.mark.parametrize("chat, user, kind", [
        (OWNER, 7, "private"),  # another user inside the owner's chat
        (7, 7, "private"),  # another person's private chat with the bot
        (-100123, OWNER, "group"),  # the owner, but in a group
        (OWNER, OWNER, "group"),  # a group, even with the owner's id
    ])
    def test_anyone_else_is_ignored_with_one_info_line_and_nothing_is_downloaded(self, inbox, caplog, chat, user,
                                                                                 kind):
        caplog.set_level(logging.INFO, logger="bot.documents")
        replies, bot = deliver(PRICE, price_csv(), chat=chat, user=user, kind=kind)
        assert replies == [] and bot.asked == []
        assert files_in(inbox.root) == []
        lines = [r for r in caplog.records if r.name == "bot.documents"]
        assert [r.levelno for r in lines] == [logging.INFO]
        assert PRICE not in caplog.text and str(user) not in lines[0].getMessage()

    def test_the_owner_is_answered(self, inbox):
        replies, bot = deliver(PRICE, price_csv())
        assert bot.asked == ["belge-1"]
        assert len(replies) == 1 and replies[0].startswith("Dosya alındı")
        assert (inbox.prices / PRICE).read_bytes() == price_csv()

    def test_the_handler_is_registered_with_the_configured_chat_as_the_owner(self):
        from telegram.ext import MessageHandler

        from bot import handlers

        added = []
        app = SimpleNamespace(add_handler=added.append, add_error_handler=lambda h: None)
        handlers.register_handlers(app, chat_id=777, user_id=555)
        documents = [h for h in added if isinstance(h, MessageHandler)]
        assert len(documents) == 1
        assert documents[0].callback.owner_id == 777
        assert documents[0].callback.user_id == 555

    def test_user_id_holds_for_documents_as_for_the_commands(self, inbox):
        # USER_ID (settings.user_id) names the only user the commands answer; a document is no way around it
        replies, bot = deliver(PRICE, price_csv(), allowed=555)
        assert replies == [] and bot.asked == [] and files_in(inbox.root) == []
        replies, _ = deliver(PRICE, price_csv(), allowed=OWNER)
        assert replies[0].startswith("Dosya alındı")

    def test_a_slow_download_never_holds_the_commands(self):
        # merkez 09.12.2026: with the default block=True every command, /panik too, waits for a 20 MB download
        from telegram.ext import MessageHandler

        from bot import handlers

        added = []
        handlers.register_handlers(SimpleNamespace(add_handler=added.append, add_error_handler=lambda h: None),
                                   chat_id=OWNER)
        assert [h.block for h in added if isinstance(h, MessageHandler)] == [False]

    def test_only_new_document_messages_reach_the_handler(self):
        from datetime import datetime, timezone

        from telegram import Chat, Document, Message, Update, User
        from telegram.constants import ChatType
        from telegram.ext import MessageHandler

        from bot import handlers

        added = []
        handlers.register_handlers(SimpleNamespace(add_handler=added.append, add_error_handler=lambda h: None),
                                   chat_id=OWNER)
        handler = next(h for h in added if isinstance(h, MessageHandler))
        now, chat, user = datetime.now(timezone.utc), Chat(OWNER, ChatType.PRIVATE), User(OWNER, "Sahip", False)
        sent = Message(1, now, chat, from_user=user, document=Document("f", "u", file_name=PRICE, file_size=10))
        assert handler.check_update(Update(1, message=sent))
        assert not handler.check_update(Update(2, edited_message=sent))  # an edited caption is not a new file
        assert not handler.check_update(Update(3, message=Message(2, now, chat, from_user=user, text="/durum")))


class TestSize:
    def test_a_document_over_telegrams_20_mb_is_refused_before_the_download(self, inbox):
        from telegram.constants import FileSizeLimit

        from core.official import upload

        assert upload.MAX_DOCUMENT == FileSizeLimit.FILESIZE_DOWNLOAD  # 20 MB, what getFile allows a bot
        replies, bot = deliver(PRICE, b"", size=FileSizeLimit.FILESIZE_DOWNLOAD + 1)
        assert bot.asked == []
        assert "20 MB" in replies[0] and "zip yapıp gönderin" in replies[0]
        assert files_in(inbox.root) == []

    def test_telegrams_own_too_big_answer_gets_the_same_hint(self, inbox):
        from telegram.error import BadRequest

        replies, _ = deliver(PRICE, price_csv(), bot=FakeBot(error=BadRequest("File is too big")))
        assert len(replies) == 1 and "zip yapıp gönderin" in replies[0]
        assert files_in(inbox.root) == []

    def test_a_zip_bomb_is_refused_before_anything_is_unpacked(self, inbox, tmp_path):
        result = send(tmp_path, "veri.zip", zipped({PRICE: b"0" * 5_000_000}))
        assert "zip bombası" in result.refused and result.outcomes == []
        assert files_in(inbox.root) == []

    def test_an_encrypted_zip_is_refused(self, inbox, tmp_path):
        data = encrypted(zipped({PRICE: price_csv()}))
        assert zipfile.ZipFile(io.BytesIO(data)).infolist()[0].flag_bits & 0x1  # the zip really says "encrypted"
        result = send(tmp_path, "veri.zip", data)
        assert "şifreli" in result.refused and result.outcomes == []
        assert files_in(inbox.root) == []

    def test_the_unpacked_size_has_a_limit(self, inbox, tmp_path, monkeypatch):
        from core.official import upload

        monkeypatch.setattr(upload, "MAX_TOTAL", 1_000)
        result = send(tmp_path, "veri.zip", zipped({PRICE: price_csv()}))
        assert "açıldığında" in result.refused and result.outcomes == []
        assert files_in(inbox.root) == []


class TestSaved:
    def test_a_good_zip_goes_where_the_importers_read_and_the_reminder_clears(self, inbox):
        data = zipped({PRICE: price_csv(), f"202611/{INDEX}": index_csv(),
                       "202611/PP_KALDIRACLIENDEKSLER_M.csv": b"x;y\r\n"})
        replies, _ = deliver("veri_202611.zip", data)
        text = replies[0]
        assert text.startswith("Dosya alındı")
        assert files_in(inbox.root) == [f"bist/{PRICE}", f"bist_endeks/202611/{INDEX}"]  # no temporary file left
        assert (inbox.prices / PRICE).read_bytes() == price_csv()
        assert (inbox.indices / "202611" / INDEX).read_bytes() == index_csv()
        assert "3 hisse-gün" in text and "2 endeks-gün" in text and "02:30" in text
        assert "PP_KALDIRACLIENDEKSLER_M.csv" in text  # not read by the importer: skipped, and said so
        assert prices.import_folder().rows == 3  # the nightly import finds them
        assert indices.import_folder().rows == 2
        assert compare.reminder(TODAY, prices.INBOX, indices.INBOX) is None  # "Senden beklenen" stops

    def test_a_plain_index_file_goes_into_the_month_folder_of_its_dates(self, inbox, tmp_path):
        from core.official import upload

        result = send(tmp_path, INDEX, index_csv("202611"))
        assert statuses(result) == [upload.SAVED]
        assert files_in(inbox.root) == [f"bist_endeks/202611/{INDEX}"]
        assert upload.message(result).startswith("Dosya alındı")

    def test_a_plain_price_file_under_20_mb_is_saved(self, inbox, tmp_path):
        from core.official import upload

        result = send(tmp_path, PRICE, price_csv())
        assert statuses(result) == [upload.SAVED]
        assert files_in(inbox.root) == [f"bist/{PRICE}"]

    def test_the_same_file_again_is_reported_and_left_untouched(self, inbox, tmp_path):
        from core.official import upload

        assert statuses(send(tmp_path, PRICE, price_csv())) == [upload.SAVED]
        stamp = (inbox.prices / PRICE).stat().st_mtime_ns
        again = send(tmp_path, "veri.zip", zipped({PRICE: price_csv()}))
        assert statuses(again) == [upload.SAME]
        assert (inbox.prices / PRICE).stat().st_mtime_ns == stamp  # so the importer does not read it again
        assert "zaten var" in upload.message(again)
        assert files_in(inbox.root) == [f"bist/{PRICE}"]

    def test_a_temporary_file_a_power_cut_left_is_cleared_and_a_fresh_one_kept(self, inbox, tmp_path):
        # merkez 09.12.2026: a power cut between the copy and the link leaves .gelen-*.tmp in the inbox. A fresh one
        # may be another upload in progress (the handler does not block), so only an old one goes.
        from core.official import upload

        inbox.prices.mkdir(parents=True)
        for name, age in ((".gelen-eski.tmp", 2 * 3600), (".gelen-eski2.tmp", 2 * 3600), (".gelen-simdi.tmp", 0)):
            (inbox.prices / name).write_bytes(b"yarim")
            os.utime(inbox.prices / name, (time.time() - age, time.time() - age))
        assert statuses(send(tmp_path, PRICE, price_csv())) == [upload.SAVED]
        assert files_in(inbox.root) == ["bist/.gelen-simdi.tmp", f"bist/{PRICE}"]
        (inbox.prices / ".gelen-eski.tmp").write_bytes(b"yarim")  # also when the file is already there
        os.utime(inbox.prices / ".gelen-eski.tmp", (time.time() - 7200, time.time() - 7200))
        assert statuses(send(tmp_path, PRICE, price_csv())) == [upload.SAME]
        assert files_in(inbox.root) == ["bist/.gelen-simdi.tmp", f"bist/{PRICE}"]

    def test_a_different_file_already_there_is_kept_and_said(self, inbox, tmp_path):
        from core.official import upload

        old = price_csv(codes=("AKBNK",))
        inbox.prices.mkdir(parents=True)
        (inbox.prices / PRICE).write_bytes(old)
        result = send(tmp_path, "veri.zip", zipped({PRICE: price_csv()}))
        assert statuses(result) == [upload.DIFFERENT]
        assert (inbox.prices / PRICE).read_bytes() == old
        assert files_in(inbox.root) == [f"bist/{PRICE}"]
        text = upload.message(result)
        assert "eskisi korundu" in text and not text.startswith("Dosya alındı")


class TestRefused:
    @pytest.mark.parametrize("name", ["fiyatlar.csv", "PP_GUNSONUFIYATHACIM.M.2026.csv", "rapor.pdf",
                                      "PP_GUNSONUFIYATHACIM.M.202611.csv.exe", "../PP_GUNSONUFIYATHACIM.M.202611.csv"])
    def test_an_unexpected_name_is_refused_before_the_download(self, inbox, name):
        replies, bot = deliver(name, price_csv())
        assert bot.asked == []
        assert len(replies) == 1 and replies[0].startswith("Dosya kaydedilmedi")
        assert files_in(inbox.root) == []

    def test_an_unexpected_name_inside_a_zip_is_refused_and_never_saved(self, inbox, tmp_path):
        from core.official import upload

        result = send(tmp_path, "veri.zip", zipped({"fiyatlar.csv": price_csv(), "notlar.txt": b"merhaba"}))
        assert statuses(result) == [upload.REFUSED, upload.REFUSED]
        assert files_in(inbox.root) == []
        assert upload.message(result).startswith("Dosya kaydedilmedi")

    @pytest.mark.parametrize("member", [f"../{PRICE}", f"/{PRICE}", f"C:/{PRICE}", f"202611/../{PRICE}",
                                        f"baska/{PRICE}", f"202611/alt/{PRICE}", f"..\\{PRICE}"])
    def test_a_path_outside_the_month_folder_refuses_the_whole_zip(self, inbox, tmp_path, member):
        result = send(tmp_path, "veri.zip", zipped({member: price_csv(), INDEX: index_csv()}))
        assert result.refused and result.outcomes == []
        assert files_in(inbox.root) == []
        assert not (tmp_path / PRICE).exists()

    def test_a_file_the_importers_reader_refuses_never_reaches_the_inbox(self, inbox, tmp_path):
        from core.official import upload

        result = send(tmp_path, PRICE, price_csv(head=PRICE_HEAD + ";YENI ALAN"))
        assert statuses(result) == [upload.REFUSED]
        assert "YENI ALAN" in result.outcomes[0].reason  # the importer's own reason (K-84 header rules)
        result = send(tmp_path, "veri.zip", zipped({f"202611/{INDEX}": index_csv(head=INDEX_HEAD + ";Yeni Alan / X")}))
        assert statuses(result) == [upload.REFUSED]
        assert "YENI ALAN" in result.outcomes[0].reason
        assert files_in(inbox.root) == [] and not (inbox.indices / "202611").exists()

    def test_a_month_that_has_not_come_or_does_not_exist_is_refused(self, inbox, tmp_path):
        from core.official import upload

        assert statuses(send(tmp_path, "PP_GUNSONUFIYATHACIM.M.202701.csv", price_csv("202701"))) == [upload.REFUSED]
        assert statuses(send(tmp_path, "PP_GUNSONUFIYATHACIM.M.202613.csv", price_csv())) == [upload.REFUSED]
        assert statuses(send(tmp_path, INDEX, index_csv("202701"))) == [upload.REFUSED]
        assert files_in(inbox.root) == []

    def test_a_long_reason_from_the_reader_is_cut_short_in_the_chat(self, inbox, tmp_path):
        # merkez 09.12.2026: the importer lists every unknown column; the chat gets a bounded line
        from core.official import upload

        head = PRICE_HEAD + ";" + ";".join(f"YENI ALAN {i}" for i in range(80))
        result = send(tmp_path, PRICE, price_csv(head=head))
        assert statuses(result) == [upload.REFUSED] and len(result.outcomes[0].reason) > 500
        text = upload.message(result)
        assert max(len(line) for line in text.splitlines()) <= upload.REASON_LIMIT + 100
        assert "YENI ALAN 0" in text and text.rstrip().endswith("...")

    def test_the_current_month_is_refused_until_it_is_over(self, inbox, tmp_path):
        # merkez 09.12.2026: a half month saved early would block the full file later (nothing is ever replaced)
        from core.official import upload

        price = send(tmp_path, "PP_GUNSONUFIYATHACIM.M.202612.csv", price_csv("202612"))
        assert statuses(price) == [upload.REFUSED] and "bitmedi" in price.outcomes[0].reason
        index = send(tmp_path, INDEX, index_csv("202612", days=(2, 3)))  # not "cut": the month is not over
        assert statuses(index) == [upload.REFUSED] and "bitmedi" in index.outcomes[0].reason
        assert "bitmedi" in send(tmp_path, "veri.zip", zipped({f"202612/{INDEX}": index_csv("202612")})).refused
        assert files_in(inbox.root) == []

    def test_dates_must_agree_with_the_name_and_the_month_folder(self, inbox, tmp_path):
        from core.official import upload

        assert statuses(send(tmp_path, PRICE, price_csv("202610"))) == [upload.REFUSED]
        assert statuses(send(tmp_path, "veri.zip", zipped({f"202610/{INDEX}": index_csv("202611")}))) == [
            upload.REFUSED]
        assert files_in(inbox.root) == []

    def test_an_empty_file_is_refused(self, inbox, tmp_path):
        assert send(tmp_path, PRICE, b"").refused
        assert files_in(inbox.root) == []

    def test_an_unexpected_error_reaches_the_chat_without_a_traceback(self, inbox):
        from core.official import upload

        with mock.patch.object(upload, "save_document", side_effect=RuntimeError("iç ayrıntı")):
            replies, _ = deliver(PRICE, price_csv())
        assert len(replies) == 1 and replies[0].startswith("Dosya işlenemedi")
        assert "Traceback" not in replies[0] and "iç ayrıntı" not in replies[0]


OTHER_INDEX = "PP_GUNSONUENDEKSHACIM.M.202611.csv"  # the name until 08.2019: the reader takes both spellings


class TestOneFileAMonth:
    """Z47, outstanding item 6 (30.12.2026): "never replaced" held per name only. The price reader takes every *.csv in
    bist and the index reader every PP_GUNSONUENDEKS* file of a month folder, so a second, different file of a month
    under another name went in and the month was read twice, the later name silently standing."""

    def test_a_second_index_file_of_the_month_under_another_name_is_refused(self, inbox, tmp_path):
        from core.official import upload

        assert statuses(send(tmp_path, INDEX, index_csv(days=(2, 30)))) == [upload.SAVED]
        result = send(tmp_path, OTHER_INDEX, index_csv(days=(2, 3, 30)))
        assert statuses(result) == [upload.OTHER_NAME]
        assert files_in(inbox.root) == [f"bist_endeks/202611/{INDEX}"]
        assert (inbox.indices / "202611" / INDEX).read_bytes() == index_csv(days=(2, 30))
        text = upload.message(result)
        assert text.startswith("Dosya kaydedilmedi")
        assert "202611" in text and "başka adla" in text and f"bist_endeks/202611/{INDEX}" in text
        assert indices.import_folder().files == 1

    def test_the_same_content_under_another_name_is_only_already_there(self, inbox, tmp_path):
        from core.official import upload

        send(tmp_path, INDEX, index_csv())
        result = send(tmp_path, OTHER_INDEX, index_csv())
        assert statuses(result) == [upload.SAME]
        text = upload.message(result)
        assert text.startswith("Dosya zaten var") and f"bist_endeks/202611/{INDEX}" in text  # the name it is kept under
        assert files_in(inbox.root) == [f"bist_endeks/202611/{INDEX}"]

    def test_two_names_of_one_month_in_a_zip_save_only_the_first(self, inbox, tmp_path):
        from core.official import upload

        result = send(tmp_path, "veri.zip", zipped({PRICE: price_csv(), f"202611/{INDEX}": index_csv(days=(2, 30)),
                                                    f"202611/{OTHER_INDEX}": index_csv(days=(2, 3, 30))}))
        assert statuses(result) == [upload.SAVED, upload.SAVED, upload.OTHER_NAME]
        assert files_in(inbox.root) == [f"bist/{PRICE}", f"bist_endeks/202611/{INDEX}"]
        assert upload.message(result).startswith("Dosya alındı")

    @pytest.mark.parametrize("by_hand", ["PP_GUNSONUFIYATHACIM.M.202611 (1).csv", "202611.csv",
                                         "kopya_PP_GUNSONUFIYATHACIM.M.202611.csv"])
    def test_a_price_file_copied_by_hand_under_another_name_counts(self, inbox, tmp_path, by_hand):
        from core.official import upload

        inbox.prices.mkdir(parents=True)
        (inbox.prices / by_hand).write_bytes(price_csv(codes=("AKBNK",)))
        result = send(tmp_path, PRICE, price_csv())
        assert statuses(result) == [upload.OTHER_NAME] and f"bist/{by_hand}" in upload.message(result)
        assert statuses(send(tmp_path, PRICE, price_csv(codes=("AKBNK",)))) == [upload.SAME]
        assert files_in(inbox.root) == [f"bist/{by_hand}"]

    def test_an_index_file_in_a_folder_copied_by_hand_counts(self, inbox, tmp_path):
        from core.official import upload

        folder = inbox.indices / "202611 (1)"  # the reader takes every folder under bist_endeks
        folder.mkdir(parents=True)
        (folder / INDEX).write_bytes(index_csv(days=(2,)))
        assert statuses(send(tmp_path, INDEX, index_csv())) == [upload.OTHER_NAME]
        assert files_in(inbox.root) == [f"bist_endeks/202611 (1)/{INDEX}"]

    def test_files_the_readers_do_not_read_and_other_months_do_not_count(self, inbox, tmp_path):
        from core.official import upload

        (inbox.indices / "202611").mkdir(parents=True)
        (inbox.indices / "202611" / "PP_KALDIRACLIENDEKSLER_M.csv").write_bytes(b"x")
        inbox.prices.mkdir(parents=True)
        (inbox.prices / "not 202611.txt").write_bytes(b"x")
        (inbox.prices / "PP_GUNSONUFIYATHACIM.M.202610.csv").write_bytes(price_csv("202610"))
        assert statuses(send(tmp_path, PRICE, price_csv())) == [upload.SAVED]
        assert statuses(send(tmp_path, INDEX, index_csv())) == [upload.SAVED]

    def test_the_name_in_another_letter_case_is_the_same_name(self, inbox, tmp_path):
        from core.official import upload

        inbox.prices.mkdir(parents=True)
        (inbox.prices / PRICE.lower()).write_bytes(price_csv(codes=("AKBNK",)))
        assert statuses(send(tmp_path, PRICE, price_csv())) == [upload.DIFFERENT]
        assert files_in(inbox.root) == [f"bist/{PRICE.lower()}"]

    @pytest.mark.parametrize("first", [0, 1])
    def test_the_two_halves_of_november_2015_both_go_in(self, inbox, tmp_path, first):
        from core.official import upload

        pair = [("BISTECH_Oncesi_", ("THYAO",), (2, 3)), ("", ("GARAN",), (16, 17))]
        for prefix, codes, days in (pair[first], pair[1 - first]):
            price = send(tmp_path, f"{prefix}PP_GUNSONUFIYATHACIM.M.201511.csv", price_csv("201511", codes))
            index = send(tmp_path, f"{prefix}PP_GUNSONUENDEKSHACIM.M.201511.csv", index_csv("201511", days))
            assert statuses(price) == statuses(index) == [upload.SAVED]
        assert (prices.import_folder().files, indices.import_folder().files) == (2, 2)

    def test_a_bistech_oncesi_name_is_refused_outside_november_2015(self, inbox, tmp_path):
        # it would stand in the way of the month's real file: a saved file is never replaced
        from core.official import upload

        for name, data in ((f"BISTECH_Oncesi_{PRICE}", price_csv()), (f"BISTECH_Oncesi_{INDEX}", index_csv())):
            result = send(tmp_path, name, data)
            assert statuses(result) == [upload.REFUSED] and "11.2015" in result.outcomes[0].reason
        assert files_in(inbox.root) == []


class TestUploadSafety:
    """Z47 security review (30.12.2026): what a bad document, a full disk, a power cut or two documents at once can do."""

    @pytest.mark.parametrize("name", ["PP_GUNSONUFIYATHACIM.M.\u0662\u0660\u0662\u0666\u0661\u0661.csv",  # Arabic digits
                                      "PP_GUN\u017fONUFIYATHACIM.M.202611.csv",  # long s: upper() makes it an S
                                      "PP_GUNSONUF\u0131YATHACIM.M.202611.csv",  # dotless i: upper() makes it an I
                                      "PP_GUNSONUFIYATHACIM.M.202611.csv.", "PP_GUNSONUFIYATHACIM.M.202611.csv:x",
                                      "PP_GUNSONUFIYATHACIM.M.202611.csv\n", "..\\" + PRICE, "C:" + PRICE])
    def test_a_look_alike_name_is_not_the_name(self, inbox, name):
        replies, bot = deliver(name, price_csv())
        assert bot.asked == [] and replies[0].startswith("Dosya kaydedilmedi")
        assert files_in(inbox.root) == []

    def test_the_answer_shows_no_control_or_direction_character(self, inbox):
        replies, _ = deliver("gizli\u202evsc.exe\n2. satır", b"x")
        assert "\u202e" not in replies[0] and "gizli?vsc.exe?2. satır" in replies[0]

    def test_a_month_folder_in_other_digits_refuses_the_zip(self, inbox, tmp_path):
        folder = "".join(chr(0x660 + int(c)) for c in "202611")
        assert "klasör" in send(tmp_path, "veri.zip", zipped({f"{folder}/{INDEX}": index_csv()})).refused
        assert files_in(inbox.root) == []

    def test_too_many_entries_refuse_the_zip(self, inbox, tmp_path):
        from core.official import upload

        members = {f"{i}.txt": b"x" for i in range(upload.MAX_MEMBERS)} | {PRICE: price_csv()}
        assert "çok fazla dosya" in send(tmp_path, "veri.zip", zipped(members)).refused
        assert files_in(inbox.root) == []

    def test_a_member_that_lies_about_its_size_is_refused(self, inbox, tmp_path):
        from core.official import upload

        raw = bytearray(zipped({PRICE: price_csv()}))
        with zipfile.ZipFile(io.BytesIO(bytes(raw))) as zf:
            struct.pack_into("<L", raw, zf.start_dir + 24, 100)  # central directory: the unpacked size
        assert statuses(send(tmp_path, "veri.zip", bytes(raw))) == [upload.REFUSED]
        assert files_in(inbox.root) == []

    @pytest.mark.parametrize("method", [zipfile.ZIP_LZMA, zipfile.ZIP_BZIP2])
    def test_only_the_usual_compression_is_unpacked(self, inbox, tmp_path, method):
        # an LZMA member names its own dictionary size (memory taken before the first byte); phones and Windows
        # write deflate
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", method) as zf:
            zf.writestr(PRICE, price_csv())
        assert "sıkıştırma" in send(tmp_path, "veri.zip", buffer.getvalue()).refused
        assert files_in(inbox.root) == []

    def test_a_symbolic_link_in_a_zip_is_never_made(self, inbox, tmp_path):
        from core.official import upload

        link = zipfile.ZipInfo(PRICE)
        link.create_system, link.external_attr = 3, (stat.S_IFLNK | 0o777) << 16
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as zf:
            zf.writestr(link, "../../market.db")
        assert statuses(send(tmp_path, "veri.zip", buffer.getvalue())) == [upload.REFUSED]
        assert files_in(inbox.root) == []

    def test_apples_extra_folder_is_ignored_but_its_paths_are_checked(self, inbox, tmp_path):
        # Apple's zip tool adds __MACOSX/._<name> beside the file; the documented way is "Sıkıştır" on the phone
        from core.official import upload

        extra = {f"__MACOSX/._{PRICE}": b"\0\5\x16\7", f"__MACOSX/202611/._{INDEX}": b"\0\5\x16\7"}
        result = send(tmp_path, "veri.zip", zipped({PRICE: price_csv(), **extra}))
        assert statuses(result) == [upload.SAVED]
        assert files_in(inbox.root) == [f"bist/{PRICE}"]
        assert send(tmp_path, "veri.zip", zipped({"__MACOSX/../../x": b"x", PRICE: price_csv()})).refused

    def test_a_nearly_full_disk_refuses_before_anything_is_written(self, inbox, tmp_path, monkeypatch):
        from core.official import upload

        usage = shutil.disk_usage(tmp_path)
        monkeypatch.setattr(shutil, "disk_usage", lambda path: usage._replace(free=upload.MIN_FREE - 1))
        result = send(tmp_path, "veri.zip", zipped({PRICE: price_csv()}))
        assert "diskte" in result.refused and result.outcomes == []
        assert not inbox.root.exists()

    def test_a_disk_that_fills_while_saving_leaves_nothing(self, inbox, tmp_path):
        from core.official import upload

        with mock.patch.object(upload.shutil, "copyfileobj", side_effect=OSError(errno.ENOSPC, "disk full")):
            result = send(tmp_path, PRICE, price_csv())
        assert statuses(result) == [upload.REFUSED] and "yazılamadı" in result.outcomes[0].reason
        assert files_in(inbox.root) == []

    def test_what_a_power_cut_left_is_cleared_everywhere(self, inbox, tmp_path, monkeypatch):
        # the inbox sweep looked only at the target's own folder; the temporary folders (up to 20 MB downloaded, 200 MB
        # unpacked) were never looked at
        temp = tmp_path / "temp"
        temp.mkdir()
        monkeypatch.setattr(tempfile, "tempdir", str(temp))
        old = time.time() - 7200
        other_month = inbox.indices / "202610"
        other_month.mkdir(parents=True)
        (other_month / ".gelen-eski.tmp").write_bytes(b"yarim")
        os.utime(other_month / ".gelen-eski.tmp", (old, old))
        for name, stamp in (("quantbist-belge-eski", old), ("quantbist-veri-eski", old), ("quantbist-veri-yeni", None),
                            ("baska-eski", old)):
            (temp / name).mkdir()
            (temp / name / "belge").write_bytes(b"yarim")
            if stamp:
                os.utime(temp / name, (stamp, stamp))
        send(tmp_path, PRICE, price_csv())
        assert files_in(inbox.root) == [f"bist/{PRICE}"]
        assert sorted(p.name for p in temp.iterdir()) == ["baska-eski", "quantbist-veri-yeni"]

    def test_without_hard_links_a_file_is_still_never_replaced(self, inbox, tmp_path):
        from core.official import upload

        with mock.patch.object(upload.os, "link", side_effect=OSError(errno.ENOTSUP, "no hard links")):
            assert statuses(send(tmp_path, PRICE, price_csv())) == [upload.SAVED]
            assert statuses(send(tmp_path, PRICE, price_csv(codes=("AKBNK",)))) == [upload.DIFFERENT]
        assert (inbox.prices / PRICE).read_bytes() == price_csv()
        assert files_in(inbox.root) == [f"bist/{PRICE}"]

    @pytest.mark.parametrize("second", [INDEX, OTHER_INDEX])
    def test_two_uploads_of_a_month_at_once_save_one(self, inbox, tmp_path, second):
        from core.official import upload

        both, link, results = threading.Barrier(2), upload._link, []

        def slow_link(temp, target):  # both uploads have looked at the folder before either saves
            try:
                both.wait(timeout=1)
            except threading.BrokenBarrierError:
                pass
            return link(temp, target)

        def run(name, days):
            path = tmp_path / f"belge-{days[0]}"
            path.write_bytes(index_csv(days=days))
            results.extend(statuses(upload.save_document(path, name, today=TODAY)))

        with mock.patch.object(upload, "_link", slow_link):
            threads = [threading.Thread(target=run, args=a) for a in ((INDEX, (2, 30)), (second, (3, 30)))]
            for t in threads:
                t.start()
            for t in threads:
                t.join(30)
        assert len(results) == 2 and results.count(upload.SAVED) == 1
        assert len(files_in(inbox.root)) == 1

    def test_documents_are_taken_one_after_another(self, inbox):
        # a month's file is 50 MB of text in memory while it is checked: a year of files at once would fill it, and
        # the threads the evening report uses too
        from bot.documents import document_handler
        from core.official import upload

        now, most = [], []

        class SlowBot(FakeBot):
            async def get_file(self, file_id, **kwargs):
                now.append(file_id)
                most.append(len(now))
                await asyncio.sleep(0.02)
                return await super().get_file(file_id, **kwargs)

        async def reply_text(text, **kwargs):
            now.pop()

        def update():
            document = SimpleNamespace(file_name=PRICE, file_id="b", file_size=10)
            return SimpleNamespace(effective_message=SimpleNamespace(document=document, reply_text=reply_text),
                                   effective_chat=SimpleNamespace(id=OWNER, type="private"),
                                   effective_user=SimpleNamespace(id=OWNER))

        async def together():
            handler, context = document_handler(OWNER), SimpleNamespace(bot=SlowBot(price_csv()))
            await asyncio.gather(*(handler(update(), context) for _ in range(3)))

        with mock.patch.object(upload, "save_document", return_value=upload.Result(PRICE, refused="deneme")):
            asyncio.run(together())
        assert most == [1, 1, 1]

    def test_saving_opens_no_database(self, inbox, tmp_path):
        # nothing is imported here: official.db waits for 02:30, and market.db is never this feature's business
        import sqlite3

        from core.official import upload

        with mock.patch.object(sqlite3, "connect", side_effect=AssertionError("a database was opened")):
            result = send(tmp_path, "veri.zip", zipped({PRICE: price_csv(), INDEX: index_csv()}))
        assert statuses(result) == [upload.SAVED, upload.SAVED]

    def test_rows_the_importer_will_drop_are_said(self, inbox, tmp_path):
        # S106 (03.12.2026): the readers do not keep a row with a bad price; the owner hears it before the night
        from core.official import upload

        day = "2026-11-30"
        rows = [price_row(day, "THYAO.E", close="10"), price_row(day, "GARAN.E", close="-5")]
        data = ("\r\n".join([PRICE_HEAD, PRICE_HEAD_EN, *rows]) + "\r\n").encode("utf-8")
        result = send(tmp_path, PRICE, data)
        assert statuses(result) == [upload.SAVED]
        assert "1 hisse-gün; 1 satır geçersiz" in upload.message(result)


def with_cell(row: str, head: str, column: str, value: str) -> str:
    """The row with one cell changed, by the header's own name."""

    cells = row.split(";")
    cells[head.split(";").index(column)] = value
    return ";".join(cells)


NOT_NUMBERS = ("nan", "NaN", "inf", "-inf", "1e999")


class TestTheNightNeverStops:
    """D1 (independent review 30.12.2026): a volume of "nan" was accepted; SQLite writes NaN as NULL, the column is NOT
    NULL, and the 02:30 import stopped on that file every night. S106's price check does not look at the volume and the
    quantity. The `inbox` fixture runs the real import on every file any test here gets accepted."""

    def accepted_or_refused(self, inbox, tmp_path, name, data):
        """REFUSED leaves no file; an accepted file goes through the real import, then makes room for the next."""

        from core.official import upload

        (outcome,) = send(tmp_path, name, data).outcomes
        assert outcome.status in (upload.SAVED, upload.REFUSED)
        assert bool(files_in(inbox.root)) == (outcome.status == upload.SAVED)
        if outcome.status == upload.SAVED:
            read = [reader.import_folder(db=":memory:").files for reader in (prices, indices)]
            assert sum(read) == 1
            shutil.rmtree(inbox.root)
        return outcome

    @pytest.mark.parametrize("value", NOT_NUMBERS)
    @pytest.mark.parametrize("column", ["TOPLAM ISLEM HACMI", "TOPLAM ISLEM ADEDI"])
    def test_a_price_file_whose_volume_or_quantity_is_not_a_number_is_refused(self, inbox, tmp_path, column, value):
        from core.official import upload

        good, bad = price_row("2026-11-30", "THYAO.E"), price_row("2026-11-30", "GARAN.E")
        data = "\r\n".join([PRICE_HEAD, PRICE_HEAD_EN, good, with_cell(bad, PRICE_HEAD, column, value)]).encode()
        outcome = self.accepted_or_refused(inbox, tmp_path, PRICE, data)
        assert outcome.status == upload.REFUSED
        assert "GARAN 30.11.2026" in outcome.reason and "hacim" in outcome.reason

    @pytest.mark.parametrize("value", NOT_NUMBERS)
    def test_an_index_file_whose_volume_is_not_a_number_is_refused(self, inbox, tmp_path, value):
        from core.official import upload

        rows = [index_row("30/11/2026", "XU100", "10000"), index_row("30/11/2026", "XU030", "11000", value=value)]
        outcome = self.accepted_or_refused(inbox, tmp_path, INDEX, "\r\n".join([INDEX_HEAD, *rows]).encode("utf-16"))
        assert outcome.status == upload.REFUSED
        assert "XU030 30.11.2026" in outcome.reason and "hacim" in outcome.reason

    def test_no_value_in_any_column_can_stop_the_night(self, inbox, tmp_path, monkeypatch):
        """Every column of the four formats, with values a reader may take: refused, or imported without an error."""

        old_index = dict.fromkeys(OLD_INDEX_HEAD.split(";"), "1") | {"TARIH": "02.11.2009", "ENDEKS KODU": "XU100"}
        formats = [
            (PRICE, PRICE_HEAD, price_row("2026-11-30", "THYAO.E")),
            ("PP_GUNSONUFIYATHACIM.M.200911.csv", OLD_PRICE_HEAD, old_price_row("02.11.2009", 1, "THYAO")),
            (INDEX, INDEX_HEAD, index_row("30/11/2026", "XU100", "10000")),
            ("PP_GUNSONUENDEKSHACIM.M.200911.csv", OLD_INDEX_HEAD, ";".join(old_index.values())),
        ]
        seen = set()
        monkeypatch.setattr(os, "fsync", lambda fd: None)  # about a thousand files: no wait for the disk
        for name, head, row in formats:
            assert self.accepted_or_refused(inbox, tmp_path, name, f"{head}\r\n{row}".encode()).status == "kaydedildi"
            for column in head.split(";"):
                for value in ("nan", "inf", "-1", "", "\0"):
                    data = f"{head}\r\n{row}\r\n{with_cell(row, head, column, value)}".encode()
                    seen.add(self.accepted_or_refused(inbox, tmp_path, name, data).status)
        assert seen == {"kaydedildi", "reddedildi"}

    def test_more_codes_in_a_day_than_the_importers_query_takes_are_refused(self, inbox, tmp_path):
        # prices.import_folder asks for a day's codes in one query; SQLite takes 32,766 values there. The exchange has
        # about 600 shares.
        from core.official import upload

        cells = price_row("2026-11-30", "KOD.E")
        rows = [cells.replace("KOD.E", f"K{i}.E") for i in range(33_000)]
        outcome = self.accepted_or_refused(inbox, tmp_path, PRICE, "\r\n".join([PRICE_HEAD, *rows]).encode())
        assert outcome.status == upload.REFUSED and "33.000" in outcome.reason


class TestCutFile:
    """D2 (independent review 30.12.2026): a month's file cut short was accepted, and the whole one was then refused
    because a saved file is never replaced."""

    def test_a_file_without_the_months_last_session_day_is_refused_and_the_whole_one_goes_in(self, inbox, tmp_path):
        from core.official import upload

        for name, cut, whole in ((PRICE, price_csv(day=27), price_csv()),
                                 (INDEX, index_csv(days=(2, 27)), index_csv())):
            result = send(tmp_path, name, cut)
            assert statuses(result) == [upload.REFUSED]
            text = upload.message(result)
            assert "30.11.2026" in text and "27.11.2026" in text  # the day that is missing, the last one there
            assert "yarım" in text and "yeniden" in text
            assert statuses(send(tmp_path, name, whole)) == [upload.SAVED]

    def test_a_half_day_can_be_the_last_session(self, inbox, tmp_path):
        # 28.10.2027 is a half day (it has prices), 29.10 a holiday, 30-31.10 a weekend
        from core.official import upload

        after = date(2027, 11, 2)
        assert statuses(send(tmp_path, INDEX, index_csv("202710", days=(1, 27)), today=after)) == [upload.REFUSED]
        assert statuses(send(tmp_path, INDEX, index_csv("202710", days=(1, 28)), today=after)) == [upload.SAVED]
        price = "PP_GUNSONUFIYATHACIM.M.202710.csv"
        assert statuses(send(tmp_path, price, price_csv("202710", day=28), today=after)) == [upload.SAVED]

    @pytest.mark.parametrize("month", ["202510", "202802"])
    def test_a_year_the_holiday_file_does_not_cover_is_not_judged(self, inbox, tmp_path, month):
        from core.market import calendar
        from core.official import upload

        assert int(month[:4]) not in {d.year for d in calendar.holidays()}
        result = send(tmp_path, INDEX, index_csv(month, days=(2, 3)), today=date(2028, 12, 1))
        assert statuses(result) == [upload.SAVED]

    def test_the_first_half_of_november_2015_never_needs_the_last_day(self, inbox, tmp_path, monkeypatch):
        from core.market import calendar
        from core.official import upload

        known = {date(2015, 10, 29): calendar.Holiday(date(2015, 10, 29), "full", "Cumhuriyet Bayramı")}
        monkeypatch.setattr(calendar, "holidays", lambda path=None: known)  # as if the file covered 2015
        name = "PP_GUNSONUENDEKSHACIM.M.201511.csv"
        assert statuses(send(tmp_path, f"BISTECH_Oncesi_{name}", index_csv("201511", (2, 13)))) == [upload.SAVED]
        assert statuses(send(tmp_path, name, index_csv("201511", (16, 27)))) == [upload.REFUSED]
        assert statuses(send(tmp_path, name, index_csv("201511", (16, 30)))) == [upload.SAVED]


class TestSmallFindings:
    """D3-D5 (independent review 30.12.2026)."""

    def test_a_damaged_zip_is_refused_whatever_the_library_says(self, inbox, tmp_path, caplog):
        raw = bytearray(zipped({PRICE: price_csv()}))
        with zipfile.ZipFile(io.BytesIO(bytes(raw))) as zf:
            raw[zf.start_dir + 6] = 99  # "version needed to extract": zipfile raises NotImplementedError
        with pytest.raises(NotImplementedError):
            zipfile.ZipFile(io.BytesIO(bytes(raw)))
        replies, _ = deliver("veri.zip", bytes(raw))
        assert replies[0].startswith("Dosya kaydedilmedi") and "zip açılamadı" in replies[0]
        assert not [r for r in caplog.records if r.levelno >= logging.ERROR]  # an ERROR of the bot closes the gate

    def test_a_saved_file_is_said_to_be_saved_when_the_copy_cannot_be_removed(self, inbox, tmp_path):
        from core.official import upload

        def held(self, missing_ok=False):
            raise PermissionError(errno.EACCES, "held by a virus scanner")

        with mock.patch.object(Path, "unlink", held):
            result = send(tmp_path, PRICE, price_csv())
        assert statuses(result) == [upload.SAVED]
        assert (inbox.prices / PRICE).read_bytes() == price_csv()
        (left,) = (n for n in files_in(inbox.root) if n.endswith(".tmp"))  # the next sweep takes it
        os.utime(inbox.root / left, (time.time() - 7200, time.time() - 7200))
        send(tmp_path, INDEX, index_csv())
        assert files_in(inbox.root) == [f"bist/{PRICE}", f"bist_endeks/202611/{INDEX}"]

    def test_a_reason_from_the_file_is_short_in_the_log_too(self, inbox, tmp_path, caplog):
        from core.official import upload

        caplog.set_level(logging.INFO, logger="core.official.upload")
        data = price_csv(head=PRICE_HEAD + ";" + "UZUN\u202e" * 5_000)
        result = send(tmp_path, PRICE, data)
        assert statuses(result) == [upload.REFUSED]
        send(tmp_path, "veri.zip", zipped({"../" + "x" * 5_000: b"x"}))
        lines = [r.getMessage() for r in caplog.records if r.name == "core.official.upload"]
        assert len(lines) == 2 and max(map(len, lines)) <= upload.REASON_LIMIT + 200
        assert not any("\u202e" in line for line in lines)

    def test_a_reason_for_the_whole_document_is_short_in_the_log_too(self, inbox, tmp_path, caplog):
        from core.official import upload

        caplog.set_level(logging.INFO, logger="core.official.upload")
        with mock.patch.object(upload, "_plan", side_effect=upload._Refused("uzun " * 5_000)):
            assert send(tmp_path, "veri.zip", zipped({PRICE: price_csv()})).refused
        (line,) = [r.getMessage() for r in caplog.records if r.name == "core.official.upload"]
        assert len(line) <= upload.REASON_LIMIT + 200
