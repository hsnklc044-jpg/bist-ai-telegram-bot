"""Borsa İstanbul DataStore files sent to the bot on Telegram (KARARLAR 24, the owner's 09.12.2026 decision).

Until now the owner copied the monthly files by hand into data/inbox/bist (the price file) and
data/inbox/bist_endeks/YYYYMM (the index month folder). Now they may be sent to the bot from the phone: this module
checks a document the bot downloaded into a temporary folder and saves its files where the nightly import
(prices.IMPORT_AT, 02:30) already reads them (prices.INBOX, indices.INBOX). Nothing is imported here; the importers
are unchanged.

- A document is a .zip of expected files or one expected file. Telegram lets a bot download at most MAX_DOCUMENT
  (20 MB), so the 30-50 MB price file comes zipped.
- Names as the importers know them (any letter case; saved in the DataStore spelling): the price file
  PP_GUNSONUFIYATHACIM.M.YYYYMM.csv; the index file PP_GUNSONUENDEKS_M.csv (from 09.2019) or
  PP_GUNSONUENDEKSHACIM.M.YYYYMM.csv/.txt; each may start with BISTECH_Oncesi_, only for 11.2015. The leveraged and
  risk control index files are skipped (the importer does not read them); any other name is refused.
- A month is a real month before the current one (a saved file is never replaced, so a half month must not get
  in first). The new index file's name has no month: its dates give it, and a zip folder
  or an older name must agree with them. A price file's dates must be in its name's month. In the years the holiday
  file covers, the month's last session day must be in the file: a file cut short would block the whole one.
- Zip: files at the top or in one YYYYMM folder. An absolute path, "..", another folder, an encrypted member, a
  compression other than deflate, more than MAX_MEMBERS entries, more than MAX_TOTAL bytes unpacked or a member that
  grows more than MAX_RATIO times (a zip bomb) refuse the whole zip before anything is unpacked; the unpacking is
  counted too. The __MACOSX folder Apple's zip tool adds is never unpacked.
- Every file is checked in the temporary folder by the importer's own reader (prices.read_file with the K-84 header
  rules, indices.read_file): a refused header, no data row or a date the reader cannot read refuses the file (such a
  date would stop the night's import), and so does a row the import could not store (_importable). A refused file
  never reaches the inbox.
- Saving: a copy next to the target under a .tmp name the importers never read, then a hard link to the final name,
  which never replaces a file (a rename where hard links are missing), so the importer never sees half a file. A file
  already there with the same bytes is "zaten var" and left untouched (not read again); with other bytes it is kept
  and the new one is not saved. A .tmp or a temporary folder of this feature older than STALE_TEMP (a power cut) is
  removed first. With less than MIN_FREE bytes free nothing is unpacked or saved.
- One file a month (Z47): the readers take a month's file under any of its names, a copy made by hand too, so a file
  whose month is already there under another name would be read twice. The same bytes are "zaten var"; other bytes
  are refused (OTHER_NAME). The price and the index file do not count against each other, nor do the two halves of
  November 2015."""

from __future__ import annotations

import filecmp
import math
import os
import re
import shutil
import tempfile
import threading
import time
import zipfile
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from core.infrastructure.logger import get_logger
from core.official import indices, prices

logger = get_logger(__name__)

MAX_DOCUMENT = 20_000_000  # what Telegram lets a bot download (telegram.constants.FileSizeLimit.FILESIZE_DOWNLOAD)
MAX_TOTAL = 200_000_000  # a zip's files unpacked; a month's price file is 30-50 MB
MAX_RATIO = 100  # unpacked / packed size of one zip member; a CSV file packs about 5-15 times
MAX_MEMBERS = 50  # zip entries; a month's files are a handful
MAX_CODES = 10_000  # shares in one day; the exchange has about 600
FIRST_YEAR = 1986  # Borsa İstanbul's first trading year; the DataStore files start in 1988
REASON_LIMIT = 300  # characters of a refusal reason, chat and log (the importer lists every unknown column)
STALE_TEMP = 3600  # seconds: an older .gelen-*.tmp in an inbox folder was left by a power cut (a save takes seconds)
DOWNLOAD_PREFIX, _SCRATCH_PREFIX = "quantbist-belge-", "quantbist-veri-"  # folders in the system's temporary folder
MIN_FREE = 1_000_000_000  # free bytes: one document needs at most MAX_TOTAL twice (unpacked, then the copy)
_saving = threading.Lock()  # looking at a month's files and saving one more is one step: two uploads never interleave
_TEMP_PREFIX, _TEMP_SUFFIX = ".gelen-", ".tmp"  # never read by the importers (*.csv; PP_GUNSONUENDEKS*)

SAVED, SAME, DIFFERENT, SKIPPED, REFUSED = "kaydedildi", "zaten var", "farklı dosya var", "atlandı", "reddedildi"
OTHER_NAME = "ay başka adla var"  # the month is there under another name with other content (Z47)

_OLD_HALF = "BISTECH_Oncesi_"  # November 2015's first half, before BISTECH
_OLD_HALF_MONTH = "201511"  # the only month in two files
_PRICE = re.compile(r"(BISTECH_ONCESI_)?PP_GUNSONUFIYATHACIM\.M\.(\d{6})\.CSV")
_INDEX = re.compile(r"(BISTECH_ONCESI_)?PP_GUNSONUENDEKS(?:_M|HACIM\.M\.(\d{6}))\.(CSV|TXT)")
_SIDE = re.compile(r"PP_(?:KALDIRACLIENDEKSLER|RISKKONTROLENDEKSLERI)[A-Z0-9_.]*\.(?:CSV|TXT)")
_MONTH_FOLDER = re.compile(r"[0-9]{6}")  # \d would take other scripts' digits
_APPLE_FOLDER = "__MACOSX"
EXPECTED = ("beklenen: PP_GUNSONUFIYATHACIM.M.YYYYMM.csv, PP_GUNSONUENDEKS_M.csv ya da bunların zip'i "
            "(fiyat dosyası 20 MB'tan büyükse zip'li)")


@dataclass
class Outcome:
    name: str  # as sent: the document, or the member's path in the zip
    status: str  # SAVED, SAME, DIFFERENT, OTHER_NAME, SKIPPED or REFUSED
    target: str = ""  # e.g. bist/PP_GUNSONUFIYATHACIM.M.202611.csv, bist_endeks/202611/PP_GUNSONUENDEKS_M.csv
    rows: str = ""  # e.g. "10.234 hisse-gün": what the importer will read
    reason: str = ""


@dataclass
class Result:
    document: str  # the name as sent
    outcomes: list[Outcome] = field(default_factory=list)
    refused: str = ""  # the whole document, with the reason


class _Refused(Exception):
    """A file (or the whole zip) must not be saved; the message is the reason in Turkish."""


@dataclass(frozen=True)
class _Kind:
    what: str  # "fiyat", "endeks" or "yan" (an index file the importer does not read)
    canonical: str = ""  # the DataStore spelling it is saved under
    month: str | None = None  # the month in the name, if any


def _kind(name: str) -> _Kind | None:
    if not name.isascii():  # upper() turns some look-alike letters into ours, and \d takes other scripts' digits
        return None
    upper = name.upper()
    if found := _PRICE.fullmatch(upper):
        old, month = found.groups()
        return _Kind("fiyat", f"{_OLD_HALF if old else ''}PP_GUNSONUFIYATHACIM.M.{month}.csv", month)
    if found := _INDEX.fullmatch(upper):
        old, month, suffix = found.groups()
        stem = f"PP_GUNSONUENDEKSHACIM.M.{month}" if month else "PP_GUNSONUENDEKS_M"
        return _Kind("endeks", f"{_OLD_HALF if old else ''}{stem}.{suffix.lower()}", month)
    if _SIDE.fullmatch(upper):
        return _Kind("yan")
    return None


def _month_problem(month: str, today: date) -> str:
    """Only a month before the current one: a half month saved early would block the full file later, because a
    saved file is never replaced (merkez review, 09.12.2026)."""

    year, number = int(month[:4]), int(month[4:])
    if year < FIRST_YEAR or not 1 <= number <= 12:
        return f"{month} geçerli bir ay değil"
    if (year, number) > (today.year, today.month):
        return f"{month} ayı henüz gelmedi"
    if (year, number) == (today.year, today.month):
        return f"{month} ayı henüz bitmedi; ay bitince gönderin"
    return ""


def shown(name: str, limit: int = 80) -> str:
    """A name as the chat shows it: printable and short."""

    name = "".join(c if c.isprintable() else "?" for c in name or "?")
    return name if len(name) <= limit else name[: limit - 3] + "..."


def _mb(size: int) -> str:
    return f"{size / 1_000_000:.1f}".replace(".", ",")


def _count(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def precheck(name: str) -> str:
    """Before the download: why a document with this name can never be saved ("" when it may be)."""

    if (name or "").upper().endswith(".ZIP"):
        return ""
    kind = _kind(name or "")
    if kind is None:
        return f"beklenmeyen dosya adı ({EXPECTED})"
    if kind.what == "yan":
        return "endeks içe aktarıcısı bu dosyayı okumuyor; göndermeye gerek yok"
    return ""


def too_big(name: str, size: int | None = None) -> str:
    """The answer to a document Telegram does not let the bot download."""

    hint = ("Fiyat ve endeks dosyalarını ayrı zip'lerle gönderin." if (name or "").upper().endswith(".ZIP")
            else "Dosyayı zip yapıp gönderin.")
    have = f"{_mb(size)} MB; " if size else ""
    return (f"Dosya kaydedilmedi: {shown(name)}\nNeden: {have}Telegram botlara en çok "
            f"{MAX_DOCUMENT // 1_000_000} MB indirme izni veriyor. {hint}")


def save_document(path: Path, name: str, today: date | None = None) -> Result:
    """Check the document downloaded to `path` (in a temporary folder; `name` is its name as sent) and save its files
    into the importers' folders."""

    from core.market.calendar import now_istanbul

    path, today = Path(path), today or now_istanbul().date()
    result = Result(name or "")
    _sweep_all()
    result.refused = precheck(name) or _size_problem(path) or _space_problem()
    if not result.refused:
        with tempfile.TemporaryDirectory(prefix=_SCRATCH_PREFIX, ignore_cleanup_errors=True) as scratch:
            if name.upper().endswith(".ZIP"):
                _from_zip(path, Path(scratch), today, result)
            else:  # the document itself is already in a temporary folder
                result.outcomes.append(_check_and_place(path, name, _kind(name), None, today))
    _log(result)
    return result


def _size_problem(path: Path) -> str:
    size = path.stat().st_size
    if not size:
        return "dosya boş"
    if size > MAX_DOCUMENT:
        return f"dosya {_mb(size)} MB; en çok {MAX_DOCUMENT // 1_000_000} MB"
    return ""


def _space_problem() -> str:
    """The bot's own databases are on this disk: a document must not fill it."""

    for folder in (Path(tempfile.gettempdir()), prices.INBOX, indices.INBOX):
        while not folder.exists() and folder != folder.parent:
            folder = folder.parent
        try:
            free = shutil.disk_usage(folder).free
        except OSError as exc:
            logger.warning("Free space could not be read | %s | %s", folder, exc)
            continue
        if free < MIN_FREE:
            return f"diskte yer az ({_mb(free)} MB boş, en az {_mb(MIN_FREE)} MB gerekir); yer açılınca yeniden gönderin"
    return ""


def _from_zip(path: Path, scratch: Path, today: date, result: Result) -> None:
    try:
        archive = zipfile.ZipFile(path)
    except Exception as exc:  # noqa: BLE001 - damaged bytes also give NotImplementedError ("version needed")
        logger.info("Zip could not be opened | %s", type(exc).__name__)
        result.refused = "zip açılamadı"
        return
    with archive:
        try:
            members = _plan(archive.infolist(), today)
        except _Refused as why:
            result.refused = str(why)
            return
        left = MAX_TOTAL
        for number, (info, folder) in enumerate(members):
            kind = _kind(info.filename.replace("\\", "/").rsplit("/", 1)[-1])
            if kind is None:  # never unpacked
                result.outcomes.append(Outcome(info.filename, REFUSED, reason="beklenmeyen dosya adı"))
                continue
            if kind.what == "yan":
                result.outcomes.append(Outcome(info.filename, SKIPPED, reason="endeks içe aktarıcısı okumuyor"))
                continue
            staged = scratch / str(number) / kind.canonical  # the name is checked: it never leaves the folder
            staged.parent.mkdir()
            try:
                left -= _unpack(archive, info, staged, left)
            except _Refused as why:
                result.outcomes.append(Outcome(info.filename, REFUSED, reason=str(why)))
                continue
            except Exception as exc:  # noqa: BLE001 - a damaged member is refused, the others go on
                result.outcomes.append(Outcome(info.filename, REFUSED,
                                               reason=f"zip'ten çıkarılamadı ({type(exc).__name__})"))
                continue
            result.outcomes.append(_check_and_place(staged, info.filename, kind, folder, today))


def _plan(infos: list[zipfile.ZipInfo], today: date) -> list[tuple[zipfile.ZipInfo, str | None]]:
    """The zip's files with their month folder; _Refused for the whole zip before anything is unpacked."""

    if len(infos) > MAX_MEMBERS:
        raise _Refused(f"zip'te çok fazla dosya var (en çok {MAX_MEMBERS})")
    files, folders, seen, total = [], set(), set(), 0
    for info in infos:
        name = info.filename
        path = name.replace("\\", "/")
        if path.startswith("/") or re.match(r"[A-Za-z]:", path):
            raise _Refused(f"zip'te mutlak yol var: {shown(name)}")
        parts = path.rstrip("/").split("/")
        if ".." in parts:
            raise _Refused(f"zip'te '..' içeren yol var: {shown(name)}")
        if any(part in ("", ".") for part in parts):
            raise _Refused(f"zip'te geçersiz yol var: {shown(name)}")
        if parts[0] == _APPLE_FOLDER:  # Apple's zip tool: attributes beside the files
            continue
        is_dir = info.is_dir() or path.endswith("/")
        folder = parts[0] if is_dir or len(parts) == 2 else None
        if len(parts) > (1 if is_dir else 2) or (folder is not None and not _MONTH_FOLDER.fullmatch(folder)):
            raise _Refused(f"zip'te ay klasörü (YYYYMM) dışında klasör var: {shown(name)}")
        if info.flag_bits & 0x1:
            raise _Refused("şifreli zip kabul edilmiyor")
        if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
            # LZMA takes the memory its header asks for before the first byte is counted
            raise _Refused("zip'in sıkıştırma yöntemi desteklenmiyor; dosyayı telefonda ya da Windows'ta yeniden zip'leyin")
        if folder is not None:
            folders.add(folder)
        if is_dir:
            continue
        if path.upper() in seen:
            raise _Refused(f"zip'te aynı adla iki dosya var: {shown(name)}")
        seen.add(path.upper())
        if info.file_size > MAX_RATIO * info.compress_size:
            raise _Refused(f"zip bombası şüphesi: {shown(name)} açılınca {MAX_RATIO} kattan çok büyüyor")
        total += info.file_size
        files.append((info, folder))
    if total > MAX_TOTAL:
        raise _Refused(f"zip açıldığında {MAX_TOTAL // 1_000_000} MB'ı geçiyor")
    if len(folders) > 1:
        raise _Refused("zip'te birden çok ay klasörü var; her ayı ayrı gönderin")
    for folder in folders:
        if why := _month_problem(folder, today):
            raise _Refused(f"klasör adı: {why}")
    if not files:
        raise _Refused("zip'te dosya yok")
    return files


def _unpack(archive: zipfile.ZipFile, info: zipfile.ZipInfo, target: Path, left: int) -> int:
    """One member into the temporary folder, counted: never more than it declared or than the limit leaves."""

    written = 0
    with archive.open(info) as source, open(target, "wb") as out:
        while chunk := source.read(1 << 20):
            written += len(chunk)
            if written > info.file_size or written > left:
                raise _Refused("zip bombası şüphesi: açılan boyut bildirileni aşıyor")
            out.write(chunk)
    return written


def _read(reader, path: Path):
    try:
        return reader(path)
    except Exception as exc:  # noqa: BLE001 - e.g. a date the reader cannot parse: the night's import would stop on it
        raise _Refused(f"içe aktarıcı okuyamadı ({type(exc).__name__})") from None


def _check(path: Path, kind: _Kind, folder: str | None, today: date) -> tuple[Path, str, str]:
    """The target, its month and the rows the importer will read; _Refused when the file must not be saved."""

    if kind.what == "fiyat":
        if why := _month_problem(kind.month, today):
            raise _Refused(why)
        if folder and folder != kind.month:
            raise _Refused(f"{folder} klasöründe, ama adındaki ay {kind.month}")
        got = _read(prices.read_file, path)
    else:
        got = _read(indices.read_file, path)
    if got.rejected:
        raise _Refused(got.rejected)  # the importer's own words, e.g. "bilinmeyen başlık (yeni sistem): ..."
    if not got.rows:
        raise _Refused("içe aktarıcının okuyacağı veri satırı yok")
    _importable(got.rows)
    months = sorted({f"{row.day:%Y%m}" for row in got.rows})
    if kind.what == "fiyat":
        if months != [kind.month]:
            raise _Refused(f"tarihleri ({', '.join(months)}) adındaki ay ({kind.month}) değil")
        _half_problem(kind, kind.month)
        _whole_month(got.rows, kind, kind.month)
        return prices.INBOX / kind.canonical, kind.month, _rows(got, "hisse-gün")
    if len(months) > 1:
        raise _Refused(f"birden çok ayın tarihi var ({', '.join(months)})")
    month = months[0]
    if why := _month_problem(month, today):
        raise _Refused(why)
    for given, where in ((folder, "klasör"), (kind.month, "dosya adı")):
        if given and given != month:
            raise _Refused(f"{where} {given} diyor, ama tarihleri {month} ayının")
    _half_problem(kind, month)
    _whole_month(got.rows, kind, month)
    return indices.INBOX / month / kind.canonical, month, _rows(got, "endeks-gün")


def _importable(rows) -> None:
    """What the readers let through but import_folder could not store: that file would stop the import every night,
    and the files after it would never be read. The prices are the readers' own check (S106); the volume and the
    quantity are NOT NULL columns, and SQLite writes NaN as NULL (an infinite one it would keep: no number either)."""

    for row in rows:
        if not (math.isfinite(row.value) and math.isfinite(getattr(row, "quantity", 0.0))):  # an index has no quantity
            raise _Refused(f"{row.code} {row.day:%d.%m.%Y} satırında hacim ya da miktar geçerli bir sayı değil")
    # prices.import_folder asks for a day's codes in one query; SQLite takes 32,766 values there
    most = max(Counter(day for _, day in {(row.code, row.day) for row in rows}).values())
    if most > MAX_CODES:
        raise _Refused(f"bir günde {_count(most)} hisse var (en çok {_count(MAX_CODES)})")


def _rows(got, unit: str) -> str:
    dropped = f"; {_count(len(got.invalid))} satır geçersiz, okunmayacak" if got.invalid else ""  # S106
    return f"{_count(len(got.rows))} {unit}{dropped}"


def _half_problem(kind: _Kind, month: str) -> None:
    """A BISTECH_Oncesi_ name for another month would block that month's real file (nothing is ever replaced)."""

    if _is_old_half(kind.canonical) and month != _OLD_HALF_MONTH:
        raise _Refused(f"{_OLD_HALF} adı yalnız 11.2015 için geçerli")


def _whole_month(rows, kind: _Kind, month: str) -> None:
    """A half day is a session day too. Not seen: a file cut inside its last day, or one not in date order."""

    from core.market.calendar import holidays, is_session_day

    year, number = int(month[:4]), int(month[4:])
    if _is_old_half(kind.canonical) or year not in {day.year for day in holidays()}:
        return
    last = date(year + number // 12, number % 12 + 1, 1) - timedelta(days=1)
    while not is_session_day(last):
        last -= timedelta(days=1)
    have = {row.day for row in rows}
    if last not in have:
        raise _Refused(f"ayın son işlem günü ({last:%d.%m.%Y}) dosyada yok, dosyadaki son gün {max(have):%d.%m.%Y}; "
                       "dosya yarım inmiş olabilir, yeniden indirip gönderin")


def _is_old_half(name: str) -> bool:
    return name.upper().startswith(_OLD_HALF.upper())


def _label(path: Path) -> str:
    """bist/<file> or bist_endeks/<month>/<file>: a file as the chat and the log name it."""

    for inbox in (prices.INBOX, indices.INBOX):
        if path.is_relative_to(inbox):
            return f"{inbox.name}/{path.relative_to(inbox).as_posix()}"
    return path.name


def _month_files(kind: _Kind, month: str) -> list[Path]:
    """The files the importer reads as this month's, under any name (its own patterns: prices.import_folder takes
    every *.csv, indices.import_folder every folder's _wanted file), in the same half for November 2015. A price file
    copied by hand without the month in its name (kasim.csv) is not seen: both are then read, the later name's rows
    stand (one row a share and day) and the import logs the overlap."""

    if kind.what == "fiyat":
        found = [p for p in prices.INBOX.glob("*.csv") if month in p.name]
    else:
        found = [p for p in indices.INBOX.glob("*/*")
                 if indices._wanted(p) and (month in p.parent.name or month in p.name)]
    if month == _OLD_HALF_MONTH:
        found = [p for p in found if _is_old_half(p.name) == _is_old_half(kind.canonical)]
    return sorted(p for p in found if p.is_file())


def _check_and_place(path: Path, name: str, kind: _Kind, folder: str | None, today: date) -> Outcome:
    try:
        target, month, rows = _check(path, kind, folder, today)
    except _Refused as why:
        return Outcome(name, REFUSED, reason=str(why))
    label = _label(target)
    try:
        with _saving:
            there = _month_files(kind, month)
            for other in there:
                if _compare(path, other) == SAME:
                    return Outcome(name, SAME, _label(other), rows)
            # the same name in other letters is the same file, also where the file system tells them apart (Linux)
            others = [p for p in there if (p.parent, p.name.casefold()) != (target.parent, target.name.casefold())]
            target = next((p for p in there if p not in others), target)
            if others:
                return Outcome(name, OTHER_NAME, label, rows, reason=f"{month} ayının dosyası başka adla zaten var "
                               f"({_label(others[0])}) ve içeriği farklı: eskisi korundu, yenisi kaydedilmedi")
            return Outcome(name, _place(path, target), label, rows)
    except OSError as exc:
        logger.warning("Official file could not be saved | %s | %s", label, exc)
        return Outcome(name, REFUSED, label, reason=f"yazılamadı ({type(exc).__name__})")


def _sweep_all() -> None:
    """What a power cut left, whatever the next document is: the .tmp copies in every inbox folder and this feature's
    folders in the system's temporary folder (a download, an unpacked zip). Only names this feature gives, and only
    older than STALE_TEMP: a fresh one may be another upload in progress."""

    limit = time.time() - STALE_TEMP
    _sweep(prices.INBOX, limit)
    for folder in indices.INBOX.glob("*/"):
        _sweep(folder, limit)
    for prefix in (DOWNLOAD_PREFIX, _SCRATCH_PREFIX):
        for folder in Path(tempfile.gettempdir()).glob(f"{prefix}*"):
            try:
                if folder.is_dir() and folder.stat().st_mtime < limit:
                    shutil.rmtree(folder)
                    logger.info("Stale temporary folder removed | %s", folder)
            except OSError as exc:
                logger.warning("Stale temporary folder could not be removed | %s | %s", folder, exc)


def _sweep(folder: Path, limit: float) -> None:
    for path in folder.glob(f"{_TEMP_PREFIX}*{_TEMP_SUFFIX}"):
        try:
            if path.is_file() and path.stat().st_mtime < limit:
                path.unlink()
                logger.info("Stale temporary file removed | %s", path)
        except OSError as exc:
            logger.warning("Stale temporary file could not be removed | %s | %s", path, exc)


def _place(source: Path, target: Path) -> str:
    """A copy next to the target, then linked in under its name: the importers never see half a file, and a file
    already there is never replaced (SAME or DIFFERENT)."""

    if target.exists():
        return _compare(source, target)
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(prefix=_TEMP_PREFIX, suffix=_TEMP_SUFFIX, dir=target.parent)
    try:
        with os.fdopen(handle, "wb") as out, open(source, "rb") as data:
            shutil.copyfileobj(data, out, 1 << 20)
            out.flush()
            os.fsync(out.fileno())
        if not _link(Path(temp), target):
            return _compare(source, target)
    finally:
        try:
            Path(temp).unlink(missing_ok=True)  # after the link the target keeps the data
        except OSError as exc:  # e.g. held by a virus scanner: the file is saved all the same, _sweep_all takes this
            logger.warning("Temporary file could not be removed | %s | %s", temp, exc)
    return SAVED


def _link(temp: Path, target: Path) -> bool:
    """`temp` under the final name; False when a file is already there (never replaced)."""

    try:
        os.link(temp, target)  # atomic, and refuses an existing name (NTFS and POSIX)
        return True
    except FileExistsError:
        return False
    except OSError:  # a file system without hard links
        pass
    if target.exists():
        return False
    try:
        os.rename(temp, target)  # Windows refuses an existing name too
    except FileExistsError:
        return False
    return True


def _compare(source: Path, target: Path) -> str:
    try:
        same = filecmp.cmp(source, target, shallow=False)
    except OSError:
        same = False
    return SAME if same else DIFFERENT


def _log(result: Result) -> None:
    if result.refused:
        logger.info("Official file sent to the bot refused | %s | %s", shown(result.document),
                    shown(result.refused, REASON_LIMIT))
    for o in result.outcomes:
        logger.info("Official file sent to the bot | %s | %s | %s", shown(o.name), o.status,
                    o.target or shown(o.reason, REASON_LIMIT))


def message(result: Result) -> str:
    """The short answer in the chat: what was saved and where, or what was refused and why."""

    if result.refused:
        return f"Dosya kaydedilmedi: {shown(result.document)}\nNeden: {shown(result.refused, REASON_LIMIT)}"
    saved = [o for o in result.outcomes if o.status == SAVED]
    kept = [o for o in result.outcomes if o.status != SKIPPED]
    if saved:
        head = "Dosya alındı"
    elif kept and all(o.status == SAME for o in kept):
        head = "Dosya zaten var"
    else:
        head = "Dosya kaydedilmedi"
    lines = [f"{head}: {shown(result.document)}"]
    for o in result.outcomes:
        if o.status == SAVED:
            lines.append(f"✅ {o.target} kaydedildi ({o.rows})")
        elif o.status == SAME:
            lines.append(f"= {o.target} zaten var, içeriği aynı")
        elif o.status == DIFFERENT:
            lines.append(f"⚠️ {o.target} zaten var ve içeriği farklı: eskisi korundu, yenisi kaydedilmedi")
        elif o.status == OTHER_NAME:  # both would be read: the month twice
            lines.append(f"⚠️ {shown(o.name)}: {shown(o.reason, REASON_LIMIT)}")
        elif o.status == SKIPPED:
            lines.append(f"• {shown(o.name)} atlandı: {shown(o.reason, REASON_LIMIT)}")
        else:
            lines.append(f"❌ {shown(o.name)}: {shown(o.reason, REASON_LIMIT)}")
    if saved:
        lines.append(f"İçe aktarma gece {prices.IMPORT_AT:%H:%M}'da çalışır.")
    return "\n".join(lines)


__all__ = ["DIFFERENT", "DOWNLOAD_PREFIX", "MAX_DOCUMENT", "MAX_MEMBERS", "MAX_RATIO", "MAX_TOTAL", "MIN_FREE",
           "OTHER_NAME", "REASON_LIMIT", "REFUSED", "SAME", "SAVED", "SKIPPED", "Outcome", "Result", "message", "precheck", "save_document", "shown", "too_big"]
