"""
QuantBIST
Backups of the personal records.

    python -m core.backup                     # back up now
    python -m core.backup --list              # list backups
    python -m core.backup --restore FILE.zip  # restore (current files are backed up first)
    python -m core.backup --test-restore      # restore the newest backups into a temporary folder and read them
    python -m core.backup --market-db         # snapshot data/market.db now

The personal records (ledger, paper orders, watchlist and the logs) exist
only on this machine and are not in git. The daily report backs them up
after every run into a dated zip with a SHA-256 manifest; every zip is
read back and verified after writing. The newest BACKUP_KEEP daily
backups are kept (default 42: one a day, about six weeks).

Backups go to data/backups, or to BACKUP_DIR from .env: point it at a
synced folder (e.g. OneDrive) so a disk failure does not take the
backups with it. .env (the bot token) is never backed up.

The price store (data/market.db) is re-downloadable only for the last
five years, so it is snapshotted weekly as well (quantbist_marketdb_*.zip,
newest MARKET_DB_KEEP kept) with SQLite's online backup API, which gives
a consistent copy even while the bot is reading or writing it.

test_restore() restores the newest backups into a temporary folder,
checks every hash and reads every file with the code that uses it
(ledger, paper orders, signal log, equity, alerts, watchlist, SQLite
integrity_check). It never touches the live files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import zipfile
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from core.config.paths import (
    ALERTS_LOG_FILE,
    DATA_DIR,
    EQUITY_LOG_FILE,
    EVENTS_FILE,
    FUNDAMENTALS_FILE,
    LEDGER_FILE,
    LOG_DIR,
    MARKET_DB,
    PAPER_ORDERS_FILE,
    PRICE_ALARMS_FILE,
    RISK_LIMITS_FILE,
    SCREEN_SUBSCRIPTIONS_FILE,
    SCREEN_VIRTUAL_FILE,
    SCREENS_FILE,
    SIGNAL_LOG_FILE,
    SIGNALS_DB,
    UPPER_BUY_FILE,
    WATCHLIST_FILE,
)
from core.infrastructure import settings as _settings  # noqa: F401 - loads .env (BACKUP_DIR)
from core.infrastructure.logger import get_logger

logger = get_logger(__name__)

PERSONAL_FILES = (
    LEDGER_FILE,
    PAPER_ORDERS_FILE,
    WATCHLIST_FILE,
    ALERTS_LOG_FILE,
    SIGNAL_LOG_FILE,
    EQUITY_LOG_FILE,
    PRICE_ALARMS_FILE,
    SCREENS_FILE,
    SCREEN_SUBSCRIPTIONS_FILE,
    UPPER_BUY_FILE,
    SCREEN_VIRTUAL_FILE,
    FUNDAMENTALS_FILE,
    RISK_LIMITS_FILE,
    SIGNALS_DB,  # SQLite; written only by the daily run, briefly
    EVENTS_FILE,
    # Denetim 19.11 #5: append-only records that are in neither git (.gitignore) nor any other copy
    DATA_DIR / "tahmin_sonuclari.csv",  # core.research.tahmin_defteri.RESULTS (K-112)
    DATA_DIR / "filtre_kayitlari.csv",  # core.screen.filtre_kayitlari.RECORDS (K-113)
    DATA_DIR / "filtre_sonuclari.csv",  # core.screen.filtre_kayitlari.RESULTS (K-113)
    LOG_DIR / "heartbeats.csv",  # core.reports.slo.HEARTBEATS_FILE: S2/S3 counter evidence
    LOG_DIR / "runs.csv",  # core.reports.runs.RUNS_FILE
)
LOG_PREFIX = "logs/"  # name inside the zip of a file in LOG_DIR; restored to LOG_DIR, not to data/
WEEKLY_SLO_DIR = LOG_DIR / "haftalik_slo"  # same folder as core.otonom.WEEKLY_DIR: dated Saturday SLO tables (2b)
WEEKLY_PREFIX = "haftalik_slo/"  # their name inside the zip; restored to WEEKLY_SLO_DIR, not to data/
MANIFEST = "manifest.json"
PREFIX = "quantbist_"
DEFAULT_KEEP = 42  # 28.11.2026: her gün yedek; 42 gün ≈ eski 30 seans gününün kapsadığı 6 hafta
MARKET_DB_PREFIX = f"{PREFIX}marketdb_"
MARKET_DB_KEEP = 4
UPDATE_KEEP = 5  # backups taken before an update (guncelle.py)


class BackupError(Exception):
    pass


@dataclass
class Backup:
    path: Path
    files: list[str]

    def line(self) -> str:
        return f"💾 Yedek: {self.path.name} ({len(self.files)} dosya, doğrulandı)"


def backup_dir() -> Path:
    raw = os.getenv("BACKUP_DIR", "").strip()
    return Path(raw) if raw else DATA_DIR / "backups"


def keep_count() -> int:
    raw = os.getenv("BACKUP_KEEP", "").strip()
    return int(raw) if raw else DEFAULT_KEEP


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify(path: Path) -> dict[str, str]:
    """Check every file in a backup against its manifest; returns the manifest."""

    try:
        with zipfile.ZipFile(path) as zf:
            manifest = json.loads(zf.read(MANIFEST))
            for name, digest in manifest["files"].items():
                if _sha256(zf.read(name)) != digest:
                    raise BackupError(f"{path.name}: {name} bozuk (özet tutmuyor)")
    except (zipfile.BadZipFile, KeyError, json.JSONDecodeError) as exc:
        raise BackupError(f"{path.name} okunamadı: {exc}") from exc

    return manifest["files"]


SQLITE_MAGIC = b"SQLite format 3\x00"


def _weekly_files() -> list[Path]:
    return sorted(WEEKLY_SLO_DIR.glob("*.txt")) if WEEKLY_SLO_DIR.is_dir() else []


def _arcname(path: Path) -> str:
    if path.parent == WEEKLY_SLO_DIR:
        return WEEKLY_PREFIX + path.name
    if path.parent == LOG_DIR:
        return LOG_PREFIX + path.name
    return path.name


def _restore_path(name: str, data_dir: Path) -> Path:
    if name.startswith(WEEKLY_PREFIX):
        return WEEKLY_SLO_DIR / Path(name).name
    if name.startswith(LOG_PREFIX):
        return LOG_DIR / Path(name).name
    return data_dir / name


def _backup_bytes(path: Path) -> bytes:
    """
    The bytes to put in a backup. A SQLite file (signals.db) is copied with SQLite's online backup API, like
    market.db: a plain file read can miss committed rows that still sit in a -wal file or catch a write half
    done. Anything else, or a file SQLite cannot back up (the restore test then says why), is read as it is.
    """

    import sqlite3
    import tempfile

    path = Path(path)
    if path.suffix != ".db":
        return path.read_bytes()
    with open(path, "rb") as fh:
        if fh.read(len(SQLITE_MAGIC)) != SQLITE_MAGIC:
            return path.read_bytes()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / path.name
            source = sqlite3.connect(path, timeout=60)
            dest = sqlite3.connect(copy)
            try:
                source.backup(dest)
            finally:
                dest.close()
                source.close()
            return copy.read_bytes()
    except sqlite3.Error:
        logger.warning("SQLite snapshot failed for %s; the file is backed up as it is", path.name, exc_info=True)
        return path.read_bytes()


def create_backup(
    files: tuple[Path, ...] | list[Path] | None = None,
    target: Path | None = None,
    name: str | None = None,
    keep: int | None = None,
) -> Backup | None:
    """Zip the existing personal files (default: PERSONAL_FILES as it is now); None when there is nothing."""

    present = [Path(f) for f in (PERSONAL_FILES if files is None else files) if Path(f).exists()]
    if files is None:
        present += _weekly_files()

    if not present:
        return None

    target = Path(target or backup_dir())
    target.mkdir(parents=True, exist_ok=True)
    path = target / (name or f"{PREFIX}{date.today():%Y-%m-%d}.zip")
    tmp = path.with_name(f"{path.stem}.{os.getpid()}.tmp")  # one temp file per process (bot + report)

    manifest = {"created": datetime.now().isoformat(timespec="seconds"), "files": {}}

    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in present:
            data = _backup_bytes(f)
            zf.writestr(_arcname(f), data)
            manifest["files"][_arcname(f)] = _sha256(data)
        zf.writestr(MANIFEST, json.dumps(manifest, indent=2))

    verify(tmp)
    tmp.replace(path)

    if name is None:
        _rotate(target, keep if keep is not None else keep_count())

    logger.info("Backup written | %s | %d files", path, len(present))

    return Backup(path=path, files=sorted(manifest["files"]))


def catch_up(today: date, target: Path | None = None, create=None):
    """The bot's evening step (v0.99.33): on any day without today's backup, take it.
    The 18:30 report normally has on a session day; 02.11.2026 had none because the report did not run.
    v0.99.172 (K-127, 28.11.2026): weekends and holidays too, so every day has a backup.
    That does not keep the newest one under 24 hours (S73). On schedule two backups are at most
    26.5 hours apart: 24 h + 18:30 -> 21:00 (calendar.REPORT_TIME, bot.scheduler.BACKUP_AT). The newest
    can be older than 24 hours only between 18:30 and 21:00, and it is on every first non-session day
    after a session day (Friday 18:30 -> Saturday 21:00; a holiday after a session day).
    tests/test_scheduler.py BackupCatchUpTest derives this from the schedule."""

    target = Path(target or backup_dir())
    if (target / f"{PREFIX}{today:%Y-%m-%d}.zip").exists():
        return None
    create = create_backup if create is None else create
    return create(target=target)


def _daily_backups(target: Path) -> list[Path]:
    """Dated daily backups only (not the safety copies made before a restore)."""

    return sorted(target.glob(f"{PREFIX}????-??-??.zip"))


def _rotate(target: Path, keep: int) -> None:
    for old in _daily_backups(target)[:-keep] if keep > 0 else []:
        old.unlink()
        logger.info("Old backup removed | %s", old.name)


def list_backups(target: Path | None = None) -> list[Path]:
    target = Path(target or backup_dir())
    return sorted(target.glob(f"{PREFIX}*.zip")) if target.exists() else []


def daily_backups(target: Path | None = None) -> list[Path]:
    """Dated backups of the personal records, oldest first."""

    target = Path(target or backup_dir())
    return _daily_backups(target) if target.exists() else []


def market_db_backups(target: Path | None = None) -> list[Path]:
    target = Path(target or backup_dir())
    return sorted(target.glob(f"{MARKET_DB_PREFIX}????-??-??.zip")) if target.exists() else []


def backup_market_db(db: Path | None = None, target: Path | None = None, keep: int = MARKET_DB_KEEP) -> Backup | None:
    """Consistent SQLite snapshot (online backup API), zipped with a manifest."""

    import sqlite3
    import tempfile

    db = Path(db or MARKET_DB)
    if not db.exists():
        return None
    target = Path(target or backup_dir())
    target.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / db.name
        source = sqlite3.connect(db, timeout=60)
        dest = sqlite3.connect(copy)
        try:
            source.backup(dest)
        finally:
            dest.close()
            source.close()
        backup = create_backup([copy], target=target, name=f"{MARKET_DB_PREFIX}{date.today():%Y-%m-%d}.zip")
    for old in market_db_backups(target)[:-keep] if keep > 0 else []:
        old.unlink()
    return backup


SIGNALS_TABLES = ("signals", "breaker")


def _check_signals_db(path: Path) -> str:
    """
    The paper signal book is SQLite, not a CSV: open the restored copy read-only (the check never repairs or
    changes it), run the integrity check, require the tables the app uses and read them with the app's own
    queries. A file that is not a database, is damaged or lacks a table fails with its reason.
    """

    import sqlite3

    conn = sqlite3.connect(f"{Path(path).resolve().as_uri()}?mode=ro", uri=True)
    try:
        result = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if result != "ok":
            raise BackupError(f"{path.name}: SQLite bütünlük kontrolü: {result}")
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        missing = [t for t in SIGNALS_TABLES if t not in tables]
        if missing:
            raise BackupError(f"{path.name}: beklenen tablo yok: {', '.join(missing)}")
        signals = conn.execute(
            "SELECT count(*) FROM (SELECT id, created, symbol, status FROM signals ORDER BY created, symbol)"
        ).fetchone()[0]
        days = conn.execute("SELECT count(*) FROM (SELECT day, change FROM breaker)").fetchone()[0]
    finally:
        conn.close()
    return f"sinyal defteri bütünlük ok ({signals} sinyal, {days} devre kesici günü)"


def _check_file(path: Path) -> str:
    """Read one restored file with the code that uses it; returns a short description."""

    import csv as _csv
    import sqlite3

    name = path.name
    if path.parent.name == WEEKLY_PREFIX.rstrip("/"):
        lines = path.read_text(encoding="utf-8").splitlines()
        return f"haftalık SLO {path.stem} {len(lines)} satır"
    if name == LEDGER_FILE.name:
        from core.ledger.book import load_ledger, replay

        entries = load_ledger(path)
        replay(entries)  # books must still balance (no sale above holdings)
        return f"defter {len(entries)} satır"
    if name == PAPER_ORDERS_FILE.name:
        from core.ledger.paper import load_orders

        return f"sanal emir {len(load_orders(path))}"
    if name == WATCHLIST_FILE.name:
        return f"takip listesi {len(json.loads(path.read_text(encoding='utf-8')))} kullanıcı"
    if name == MARKET_DB.name:
        conn = sqlite3.connect(path)
        try:
            result = conn.execute("PRAGMA integrity_check").fetchone()[0]
            if result != "ok":
                raise BackupError(f"{name}: SQLite bütünlük kontrolü: {result}")
            tables = conn.execute("SELECT count(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
        finally:
            conn.close()
        return f"fiyat veritabanı bütünlük ok ({tables} tablo)"
    if name == SIGNALS_DB.name:
        return _check_signals_db(path)
    with open(path, encoding="utf-8", newline="") as fh:
        rows = list(_csv.DictReader(fh))
    return f"{path.stem} {len(rows)} satır"


def test_restore(paths: list[Path] | None = None) -> list[str]:
    """
    Restore backups into a temporary folder and read every file back.
    Default: the newest daily backup and the newest price store snapshot.
    Raises BackupError on any problem; returns one line per checked file.
    """

    import tempfile

    if paths is None:
        paths = [p for p in (daily_backups()[-1:] + market_db_backups()[-1:])]
    if not paths:
        raise BackupError("test edilecek yedek yok")
    lines = []
    for path in paths:
        names = verify(path)
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(path) as zf:
                for name in names:
                    out = Path(tmp) / name
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_bytes(zf.read(name))
            for name in sorted(names):
                try:
                    lines.append(f"{path.name}: {_check_file(Path(tmp) / name)}")
                except BackupError:
                    raise
                except Exception as exc:  # noqa: BLE001 - any unreadable file fails the test
                    raise BackupError(f"{path.name}: {name} geri yüklendi ama okunamadı: {exc}") from exc
    return lines


def restore_backup(path: Path, data_dir: Path = DATA_DIR) -> tuple[list[str], Backup | None]:
    """
    Restore a backup into data_dir. The backup is verified first, and the
    current files are saved to a safety backup before anything is replaced.
    Returns (restored file names, safety backup).
    """

    path = Path(path)
    names = verify(path)
    data_dir = Path(data_dir)

    safety = create_backup(
        [_restore_path(n, data_dir) for n in names],
        target=path.parent,
        name=f"{PREFIX}before_restore_{datetime.now():%Y%m%d-%H%M%S}.zip",
    )

    with zipfile.ZipFile(path) as zf:
        for name in names:
            out = _restore_path(name, data_dir)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(zf.read(name))

    logger.info("Backup restored | %s | %d files", path.name, len(names))

    return sorted(names), safety


def _record_restore_test(ok: bool, detail: str) -> None:
    """Manual and monthly tests count for the backup SLO like the weekly one in the daily report."""

    from core.reports.slo import record_restore_test

    try:
        record_restore_test(ok, detail)
    except OSError:
        logger.exception("Restore test result not recorded")


def main(argv: list[str] | None = None) -> int:
    from core.infrastructure.console import utf8_output

    utf8_output()  # Windows console / redirected output is cp1254
    parser = argparse.ArgumentParser(description="Back up / restore QuantBIST personal records")
    parser.add_argument("--list", action="store_true", help="yedekleri listele")
    parser.add_argument("--restore", metavar="ZIP", help="bu yedeği geri yükle")
    parser.add_argument("--test-restore", action="store_true", help="son yedekleri geçici klasöre açıp oku")
    parser.add_argument("--no-record", action="store_true",
                        help="sonucu Yedek hedefine yazma (sunucudan çekilen kopyalar)")
    parser.add_argument("--market-db", action="store_true", help="fiyat veritabanını şimdi yedekle")
    parser.add_argument("--guncelleme-oncesi", action="store_true",
                        help="güncelleme öncesi yedek: günün yedeği sayılmaz, son 5'i tutulur")
    args = parser.parse_args(argv)

    try:
        if args.list:
            backups = list_backups()
            for p in backups:
                try:
                    print(f"{p.name}  {len(verify(p))} dosya")
                except BackupError as exc:  # e.g. the off-repo copy has no manifest (lesson 23.11)
                    print(f"{p.name}  doğrulanamadı: {exc}")
            print(f"{len(backups)} yedek, klasör: {backup_dir()}")
            return 0

        if args.test_restore:
            try:
                checked = test_restore()
            except BackupError as exc:
                if not args.no_record:
                    _record_restore_test(False, str(exc))
                raise
            if not args.no_record:
                _record_restore_test(True, f"{len(checked)} dosya (elle)")
            for line in checked:
                print(line)
            print("Geri yükleme testi başarılı (canlı dosyalara dokunulmadı).")
            return 0

        if args.guncelleme_oncesi:
            # 04.11.2026: the updater's 15:40 backup was named like the day's backup, so the day counted
            # as backed up before the 18:30 report and the 21:00 catch-up would have skipped it
            backup = create_backup(name=f"{PREFIX}guncelleme_{datetime.now():%Y-%m-%d_%H%M%S}.zip")
            target = backup_dir()
            for old in sorted(target.glob(f"{PREFIX}guncelleme_*.zip"))[:-UPDATE_KEEP]:
                old.unlink()
            print(backup.line() if backup else "Yedeklenecek kişisel dosya yok.")
            return 0

        if args.market_db:
            backup = backup_market_db()
            print(backup.line() + f"\n{backup.path}" if backup else "Fiyat veritabanı yok.")
            return 0

        if args.restore:
            names, safety = restore_backup(Path(args.restore))
            print(f"Geri yüklendi: {', '.join(names)}")
            if safety:
                print(f"Önceki hâl şuraya yedeklendi: {safety.path}")
            return 0

        backup = create_backup()
        print(backup.line() + f"\n{backup.path}" if backup else "Yedeklenecek kişisel dosya yok.")
        return 0
    except BackupError as exc:
        print(f"HATA: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "PERSONAL_FILES",
    "Backup",
    "BackupError",
    "backup_dir",
    "backup_market_db",
    "create_backup",
    "daily_backups",
    "list_backups",
    "market_db_backups",
    "test_restore",
    "restore_backup",
    "verify",
]
