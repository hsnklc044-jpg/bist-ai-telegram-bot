"""
QuantBIST
System health (/durum): is the daily chain actually working?

Every line is read from evidence: logs/runs.csv, the price store and its
SQLite integrity, data/signal_log.csv, data/equity_log.csv, the backup
folder, the bot's heartbeat file, free disk space, the headers of the
personal files and the last GitHub research run.

States: SAĞLIKLI, UYARI, KRİTİK, BİLİNMİYOR. A check that cannot be made
is BİLİNMİYOR, never SAĞLIKLI.

The Windows scheduled task itself is not visible from here; its work
shows up in logs/runs.csv.
"""

from __future__ import annotations

import csv
import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

from core import __version__
from core.config.paths import (
    ALERTS_LOG_FILE,
    DATA_DIR,
    EQUITY_LOG_FILE,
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
    UPPER_BUY_FILE,
)
from core.market.calendar import (
    ISTANBUL,
    PROVISIONAL,
    SESSION_FINAL,
    covered_until,
    holidays,
    last_final_session_date,
    now_istanbul,
    sessions_between,
)
from core.infrastructure.logger import get_logger
from core.market.universe import BENCHMARK
from core.reports import runs as run_log
from core.reports.daily import adjusted_bars, tr
from core.signals_log import audit_log

logger = get_logger(__name__)

OK, WARN, CRIT, UNKNOWN = "✅", "⚠️", "🛑", "❔"
INFO = "ℹ️"  # a fact, not a problem: never changes the verdict, never alerts
LABELS = {OK: "SAĞLIKLI", WARN: "UYARI", CRIT: "KRİTİK", UNKNOWN: "BİLİNMİYOR", INFO: "BİLGİ"}
BOT_PING_STALE = timedelta(minutes=20)  # Healthchecks "QuantBIST bot": 5 min period, 20 min grace
HEARTBEAT_FILE = LOG_DIR / "heartbeat.txt"
HEARTBEAT_STALE = timedelta(minutes=20)  # the bot writes it every 5 minutes
DISK_WARN, DISK_CRIT = 1_000_000_000, 200_000_000  # free bytes
BACKUP_CRIT_AGE = timedelta(days=10)
RESEARCH_MAX_AGE = timedelta(days=8)  # weekly on Saturdays
_http_get = None  # tests replace it so that no test reaches the network
RESEARCH_API = "https://api.github.com/repos/hsnklc044-jpg/bist-ai-telegram-bot/actions/workflows/research.yml/runs"

BACKUP_MAX_AGE = timedelta(days=4)


@dataclass
class Check:
    name: str
    state: str
    text: str

    def line(self) -> str:
        return f"{self.state} {LABELS[self.state]} · {self.name}: {self.text}"


def _date(day: date) -> str:
    return day.strftime("%d.%m.%Y")


def _session_start(day: date) -> datetime:
    return datetime.combine(day, SESSION_FINAL, tzinfo=ISTANBUL)


def due_session(now: datetime) -> date:
    """The latest session whose daily report should already have gone out (core.market.calendar)."""

    from core.market.calendar import report_due_day

    return report_due_day(now)


def report_check(now: datetime, path: Path | str | None = None) -> Check:
    rows = run_log.read_runs(path)
    done = [r for r in rows if r.status in (run_log.SENT, "skipped", "holiday")]
    sent = [r for r in rows if r.status == run_log.SENT]

    if not done:
        return Check("Günlük rapor", UNKNOWN, "henüz gönderim kaydı yok (kayıt v0.22.0 ile başladı)")

    last = sent[-1] if sent else None
    text = (
        f"son gönderilen {_date(date.fromisoformat(last.data_day))} kapanışı "
        f"({datetime.fromisoformat(last.started_at):%d.%m %H:%M})"
        if last
        else "gönderilmiş rapor yok"
    )

    due = due_session(now)
    covered = any(datetime.fromisoformat(r.started_at) >= _session_start(due) for r in done)
    failed = [r for r in rows if r.status == "failed"]
    if failed and (not done or failed[-1].started_at > done[-1].started_at):
        return Check("Günlük rapor", CRIT, f"{text}; son çalıştırma hata verdi: {failed[-1].detail}")
    stale = [r for r in rows if r.status == "stale" and datetime.fromisoformat(r.started_at) >= _session_start(due)]
    if not covered and stale:
        return Check("Günlük rapor", WARN, f"{text}; {_date(due)} kapanış verisi gelmedi ({stale[-1].detail})")
    if not covered:
        return Check("Günlük rapor", CRIT, f"{text}; {_date(due)} kapanış raporu gitmedi")

    return Check("Günlük rapor", OK, text)


def price_check(now: datetime, bars=adjusted_bars) -> Check:
    try:
        bench = bars(BENCHMARK)
    except Exception as exc:  # noqa: BLE001 - shown as unknown, never as OK
        return Check("Fiyat verisi", UNKNOWN, f"okunamadı ({type(exc).__name__})")

    if bench.empty:
        return Check("Fiyat verisi", UNKNOWN, "XU100 verisi yok")

    last = bench.index[-1].date()
    expected = due_session(now)  # prices arrive with the 18:30 report (D11)
    behind = sessions_between(last, expected)

    if behind <= 0:
        return Check("Fiyat verisi", OK, f"XU100 son kapanış {_date(last)}")
    return Check("Fiyat verisi", WARN, f"XU100 son kapanış {_date(last)}; {behind} seans geride")


DATA_QUALITY_SHOWN = 5  # items per kind in the one-line text; the rest is counted


STALE_SHARE = 0.10  # stale candles WARN only above this share of the symbols (or on the index itself)
MISSING_KIND = "eksik seans"  # core.market.quality.recent_problems


def _k129_known(frames: dict, sessions: list) -> list:
    """S110 X1: the window's single-session XU100 gaps of K-129 (Yahoo gave the stocks' candle, not XU100's): XU100
    lacks the session while at least K-129's share (BENCH_FILL_SHARE) of the other symbols have it, and XU100 has the
    session before it and the one after it (or it is the window's last session). Two or more missing XU100 sessions
    in a row are an outage, never known."""

    from core.market.calendar import is_session_day
    from core.screen.engine import BENCH_FILL_SHARE

    if BENCHMARK not in frames or len(frames) < 2 or frames[BENCHMARK].empty:
        return []
    have = set(frames[BENCHMARK].index.normalize())
    stocks = [set(df.index.normalize()) for s, df in frames.items() if s != BENCHMARK and not df.empty]
    total = len(frames) - 1

    def step(day, days: int) -> pd.Timestamp:
        day += timedelta(days=days)
        while not is_session_day(day):
            day += timedelta(days=days)
        return pd.Timestamp(day)

    known = []
    for day in sessions:
        stamp = pd.Timestamp(day)
        if stamp in have or sum(stamp in days for days in stocks) < BENCH_FILL_SHARE * total:
            continue
        if step(day, -1) in have and (day == sessions[-1] or step(day, 1) in have):
            known.append(day)
    return known


def data_quality_check(now: datetime, symbols: list[str] | None = None, read=None, exceptions=None,
                       actions=None) -> Check:
    """#2: the stored universe over the last 30 sessions (core.market.quality.recent_problems).
    WARN: zero or negative prices, missing sessions, moves beyond ±20% that data/candle_exceptions.csv or a
    corporate action on that day (data/corporate_actions.csv) do not explain ("olası düzeltilmemiş sıçrama"),
    and stale or missing candles only when XU100.IS itself or more than 10% of the symbols are behind.
    INFO (one line, no alarm): a count of moves between the session limit and ±20% (the store has no dividend
    table; Yahoo's dividend/base-price adjustment makes such moves) and a few stale symbols (halted,
    suspended or out of the index). Reads the price store only; no network. The ±10% limit is not verified
    from the Pay Piyasası Prosedürü and the text says so. Nothing is corrected automatically.
    S110 X1: a session where XU100 has no candle but at least 98% of the other symbols have one (K-129) is a known
    gap: one INFO item, never a WARN of its own, so the open alert of that gap never holds a real problem back."""

    name = "Veri kalitesi"
    try:
        from core.market import quality
        from core.market import store
        from core.market.calendar import drop_open_candle
        from core.market.corrections import clean, load_candle_exceptions, load_corporate_actions
        from core.market.universe import load_universe

        symbols = symbols or [BENCHMARK, *load_universe()]
        read = read or store.read
        exceptions = load_candle_exceptions() if exceptions is None else exceptions
        actions = load_corporate_actions() if actions is None else actions
        sessions = quality.recent_sessions(due_session(now))
        start = sessions[0] - timedelta(days=20)  # a candle before the window for the first day's move
        frames = {s: drop_open_candle(clean(read(s, start), s), now) for s in symbols}
        found = quality.recent_problems(frames, sessions, exceptions, actions)
        known = _k129_known(frames, sessions)
    except Exception as exc:  # noqa: BLE001 - /durum must still answer
        return Check(name, UNKNOWN, f"okunamadı ({type(exc).__name__})")
    head = f"son {len(sessions)} seans, {len(symbols)} sembol"
    limit = f"seans limiti {quality.THRESHOLD_TEXT}"
    if len(found.get(quality.NO_DATA_KIND, ())) == len(symbols):
        return Check(name, UNKNOWN, f"{head}: fiyat verisi yok")

    def listed(kind: str, items: list[str]) -> str:
        more = len(items) - DATA_QUALITY_SHOWN
        return (f"{kind} ({len(items)}): " + "; ".join(items[:DATA_QUALITY_SHOWN])
                + (f"; +{more} daha" if more > 0 else ""))

    behind = found.pop(quality.STALE_KIND, []) + found.pop(quality.NO_DATA_KIND, [])
    breaches = found.pop(quality.BREACH_KIND, [])
    bench = BENCHMARK.removesuffix(".IS")
    if known:  # S110 X1: XU100's K-129 gap is known; only XU100's other gaps stay a problem
        index = frames.get(BENCHMARK)
        days = set(index.index.normalize().date) if index is not None and not index.empty else set()
        last = max(days) if days else None
        gaps = [d for d in sessions if last is not None and d <= last and d not in days and d not in known]
        items = [i for i in found.get(MISSING_KIND, []) if i.split()[0] != bench]
        items += [f"{bench} " + ", ".join(f"{d:%d.%m}" for d in gaps)] if gaps else []
        if items:
            found[MISSING_KIND] = items
        else:
            found.pop(MISSING_KIND, None)
        if last is not None and all(d in known for d in sessions if d > last):
            behind = [i for i in behind if i.split()[0] != bench]
    stale_warn = any(item.split()[0] == bench for item in behind) or len(behind) > STALE_SHARE * len(symbols)
    warn = [listed(kind, items) for kind, items in found.items()]
    info = []
    if behind:
        (warn if stale_warn else info).append(listed(f"{quality.STALE_KIND}/{quality.NO_DATA_KIND}", behind))
    if known:
        from core.screen.engine import BENCH_FILL_SHARE

        info.append(f"{bench} {', '.join(f'{d:%d.%m}' for d in known)} mumu yok (K-129, bilinen; hisselerin en az "
                    f"%{BENCH_FILL_SHARE * 100:.0f}'inde var)")
    if breaches:
        info.append(f"{quality.BREACH_KIND} %10,5–20: {len(breaches)} hisse (bilgi; temettü/baz fiyat "
                    "düzeltmesi olabilir)")
    if warn:
        return Check(name, WARN, f"{head}; " + " | ".join(warn + info) + f" | {limit}")
    if info:
        return Check(name, INFO, f"{head}: sorun yok; bilgi: " + " | ".join(info) + f" | {limit}")
    return Check(name, OK, f"{head}: sorun yok; {limit}")


def levels_check(path: Path | str | None = None, now: datetime | None = None) -> Check:
    """Özellik A §2.5: the last day the evening report wrote the levels (logs/levels_log.csv)."""

    from core.analytics.levels import last_log_day

    now = now or now_istanbul()
    try:
        last = last_log_day(path)
    except (OSError, ValueError, IndexError) as exc:
        return Check("Seviye hesabı", UNKNOWN, f"okunamadı ({type(exc).__name__})")
    if last is None:
        return Check("Seviye hesabı", UNKNOWN, "henüz kayıt yok (her akşam rapordan sonra yazılır)")
    due = due_session(now)
    if last < due:
        return Check("Seviye hesabı", WARN, f"son tarih {_date(last)}; {_date(due)} bekleniyordu")
    return Check("Seviye hesabı", OK, f"son tarih {_date(last)}")


def fundamentals_check() -> Check:
    """Fundamental data (K-48): a fact, not a fault, while the store is empty by design."""

    from core.fundamentals import store

    try:
        from core.market.universe import load_universe

        symbols = load_universe()
    except Exception:  # noqa: BLE001 - the line still shows the store itself
        symbols = None
    text = store.status_text(symbols=symbols)
    return Check("Temel veri", UNKNOWN if text.startswith("okunamadı") else INFO, text)


def calendar_check(now: datetime) -> Check:
    until = covered_until()
    upcoming = [h for d, h in sorted(holidays().items()) if now.date() <= d <= now.date() + timedelta(days=14)]
    soon = "; yaklaşan: " + ", ".join(
        f"{h.day:%d.%m} {h.name}{' (yarım gün)' if h.kind == 'half' else ''}" for h in upcoming
    ) if upcoming else ""

    if until is None or until < now.year:
        return Check("Tatil takvimi", UNKNOWN, f"{now.year} yılı tatilleri data/bist_holidays.csv'de yok")
    if until == now.year and now.month == 12:
        return Check("Tatil takvimi", WARN, f"{until + 1} tatilleri henüz eklenmedi{soon}")
    near = now.year + 1 if now.month == 12 else now.year
    pending = sorted(y for y in PROVISIONAL if y <= near)
    if pending:
        years = ", ".join(f"{y} ({PROVISIONAL[y]})" for y in pending)
        return Check("Tatil takvimi", WARN, f"{years} geçici; Borsa İstanbul duyurusuyla teyit edin{soon}")
    later = "".join(f"; {y} geçici" for y in sorted(PROVISIONAL) if y <= until)
    return Check("Tatil takvimi", OK, f"{until} sonuna kadar{later}{soon}")


PYTHON_END_OF_LIFE = date(2027, 10, 31)  # Python 3.11 security support ends (python.org)
REVIEW_NOTICE = timedelta(days=14)  # Borsa İstanbul announces each quarterly review ~10 days ahead
EOL_NOTICE = timedelta(days=120)


def _next_quarter(day: date) -> date:
    month = (day.month - 1) // 3 * 3 + 4
    return date(day.year + (month > 12), (month - 1) % 12 + 1, 1)


def _last_review(path: Path | None = None) -> date | None:
    """Start of the quarter of the latest quarterly BIST 100 review in data/bist100_changes.csv. A review takes
    effect on the quarter's first session (e.g. 2027-01-04), so the first week of Jan/Apr/Jul/Oct counts."""

    try:
        with open(path or DATA_DIR / "bist100_changes.csv", encoding="utf-8-sig", newline="") as fh:
            days = [date.fromisoformat(r["effective_date"]) for r in csv.DictReader(fh)]
    except (OSError, ValueError, KeyError):
        return None
    reviews = [date(d.year, d.month, 1) for d in days if d.month in (1, 4, 7, 10) and d.day <= 7]
    return max(reviews) if reviews else None


def maintenance_check(now: datetime, last_review: date | None = None) -> Check:
    """CHARTER J3: the quarterly BIST 100 review and the Python version, announced before they expire."""

    name = "Bakım takvimi"
    last_review = last_review or _last_review()
    if last_review is None:
        return Check(name, UNKNOWN, "bist100_changes.csv okunamadı")
    today = now.date()
    review = _next_quarter(last_review)
    notes, state = [], OK
    if today >= review:
        state = WARN
        notes.append(f"BIST 100 {review:%d.%m.%Y} dönem değişiklikleri girilmedi: data/bist100_changes.csv ve "
                     "universe.csv (Borsa İstanbul duyurusu)")
    elif review - today <= REVIEW_NOTICE:
        state = INFO
        notes.append(f"BIST 100 dönem değişikliği {review:%d.%m.%Y}'de; duyuru çıkınca bist100_changes.csv'ye girilecek")
    else:
        notes.append(f"sonraki BIST 100 dönemi {review:%d.%m.%Y}")
    if PYTHON_END_OF_LIFE - today <= EOL_NOTICE:
        state = WARN
        notes.append(f"Python 3.11 desteği {PYTHON_END_OF_LIFE:%d.%m.%Y}'de bitiyor: yeni sürüme geçiş planlanmalı")
    return Check(name, state, "; ".join(notes))


def signal_check(path: Path | str | None = None, now: datetime | None = None) -> Check:
    path = Path(path or SIGNAL_LOG_FILE)
    if not path.exists():
        return Check("Canlı ölçüm kaydı", UNKNOWN, "signal_log.csv yok")

    try:
        audit = audit_log(path, now)
    except (OSError, csv.Error) as exc:
        return Check("Canlı ölçüm kaydı", WARN, f"okunamadı ({exc})")

    if not audit.days:
        return Check("Canlı ölçüm kaydı", WARN if audit.problems else UNKNOWN, audit.text())
    # a missing or late day cannot be filled afterwards: like the SLO, only the last 7 days warn, older
    # gaps stay in the text as history (04.11.2026: 30.10 would have warned for good)
    from core.reports.slo import WINDOW

    start = (now or datetime.now(ISTANBUL)).date() - WINDOW + timedelta(days=1)
    recent = [d for d in audit.missing + audit.late if d >= start]
    current = bool(audit.bad_rows or audit.duplicates or audit.empty_file or recent)
    text = audit.text()
    if audit.problems and not current:
        text += " (7 günden eski; geri doldurulamaz, uyarı değil)"
    return Check("Canlı ölçüm kaydı", WARN if current else OK, text)


def equity_check(path: Path | str | None = None) -> Check:
    path = Path(path or EQUITY_LOG_FILE)
    if not path.exists():
        return Check("Sanal hesap kaydı", UNKNOWN, "equity_log.csv yok")

    try:
        df = pd.read_csv(path)
        paper = df[df["account"] == "paper"]
        last = paper.iloc[-1]
    except Exception as exc:  # noqa: BLE001 - shown as a problem, never as OK
        return Check("Sanal hesap kaydı", WARN, f"okunamadı ({type(exc).__name__})")

    return Check(
        "Sanal hesap kaydı", OK, f"{_date(date.fromisoformat(last['date']))}: {tr(float(last['value']))} TL"
    )


PULL_MARKER = "pulled.txt"  # written by scripts/pull_backups after copying the backups off a server
PULL_MAX_AGE = timedelta(days=8)
SYNCED_FOLDERS = ("onedrive", "dropbox", "google drive", "googledrive", "icloud")


def _device(path: Path) -> int:
    return os.stat(path).st_dev


def _location_warning(target: Path, data_dir: Path) -> str | None:
    """A backup lost together with the data is not a backup: same folder tree or same disk."""

    try:
        target, data_dir = target.resolve(), data_dir.resolve()
    except OSError:
        return None
    if target == data_dir or data_dir in target.parents:
        return "proje klasöründe; disk arızasında verilerle birlikte kaybolur. .env'de BACKUP_DIR'i OneDrive'a veya başka bir diske ayarlayın"
    if any(name in part.lower() for part in target.parts for name in SYNCED_FOLDERS):
        return None  # synced to the cloud: a copy lives off this disk
    try:
        same = _device(target) == _device(data_dir)
    except OSError:
        return None
    if same:
        return "verilerle aynı diskte; disk arızasında ikisi birlikte kaybolur. BACKUP_DIR'i OneDrive'a veya başka bir diske ayarlayın"
    return None


def backup_check(now: datetime, target: Path | None = None, data_dir: Path | None = None) -> Check:
    from core.backup import backup_dir
    from core.backup import daily_backups as list_backups

    target = Path(target or backup_dir())
    try:
        backups = list_backups(target)
    except OSError as exc:
        return Check("Yedek", UNKNOWN, f"klasör okunamadı ({exc})")

    if not backups:
        return Check("Yedek", UNKNOWN, f"yedek yok ({target})")

    last = backups[-1]
    taken = datetime.fromtimestamp(last.stat().st_mtime, tz=ISTANBUL)
    text = f"{last.name} ({taken:%d.%m %H:%M})"

    if now - taken > BACKUP_CRIT_AGE:
        return Check("Yedek", CRIT, f"{text}; {(now - taken).days} gündür yeni yedek yok")
    if now - taken > BACKUP_MAX_AGE:
        return Check("Yedek", WARN, f"{text}; {(now - taken).days} gündür yeni yedek yok")
    where = _location_warning(target, Path(data_dir or DATA_DIR))
    if where:
        marker = target / PULL_MARKER
        if not marker.exists():
            return Check("Yedek", WARN, f"{text}; yedek {where}")
        try:
            pulled = datetime.fromisoformat(marker.read_text(encoding="utf-8").strip())
            if pulled.tzinfo is None:
                pulled = pulled.replace(tzinfo=ISTANBUL)
        except (OSError, ValueError):
            return Check("Yedek", WARN, f"{text}; {PULL_MARKER} okunamadı, yedeğin başka yere alındığı doğrulanamıyor")
        if now - pulled > PULL_MAX_AGE:
            return Check("Yedek", WARN, f"{text}; yedek {(now - pulled).days} gündür sunucudan alınmadı "
                                        "(scripts/pull_backups)")
        return Check("Yedek", OK, f"{text}; PC'ye alındı {pulled:%d.%m %H:%M}")
    return Check("Yedek", OK, text)


DB_TIMEOUT = 30  # seconds to wait for a writer before reporting the store as locked


def database_check(db: Path | None = None) -> Check:
    import sqlite3

    db = Path(db or MARKET_DB)
    if not db.exists():
        return Check("Fiyat veritabanı", UNKNOWN, f"{db.name} yok")
    try:
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=DB_TIMEOUT)
        try:
            result = conn.execute("PRAGMA quick_check").fetchone()[0]
        finally:
            conn.close()
    except sqlite3.OperationalError as exc:
        if "locked" in str(exc):  # another process is writing; temporary, the data is not damaged
            return Check("Fiyat veritabanı", WARN, f"kilitli, kontrol edilemedi ({exc}); başka bir işlem yazıyor olabilir")
        return Check("Fiyat veritabanı", CRIT, f"açılamadı ({exc})")
    except sqlite3.Error as exc:
        return Check("Fiyat veritabanı", CRIT, f"açılamadı ({exc})")
    if result != "ok":
        return Check("Fiyat veritabanı", CRIT, f"bütünlük hatası: {result}")
    return Check("Fiyat veritabanı", OK, f"bütünlük ok ({db.stat().st_size / 1e6:.0f} MB)")


def official_check(path: Path | None = None) -> Check:
    """Ö39: the nightly official import (02:30); a failure or a refused file shows here, not only in the log."""

    from core.official.status import read_state

    name = "Resmî veri içe aktarımı"
    try:
        state = read_state(path)
    except (OSError, ValueError) as exc:
        return Check(name, WARN, f"durum dosyası okunamadı ({exc})")
    if state is None:
        return Check(name, INFO, "henüz çalışma kaydı yok (gece 02:30 işi)")

    def when(text: str | None) -> str:
        try:
            return datetime.fromisoformat(text).strftime("%d.%m %H:%M")
        except (TypeError, ValueError):
            return "?"

    if state.get("error"):
        return Check(name, WARN, f"son çalışma {when(state.get('at'))} başarısız: {state['error'][:150]}; ayrıntı log'da")
    last = state.get("last_read")
    if not last:
        return Check(name, OK, f"son çalışma {when(state.get('at'))}: yeni dosya yok")
    if last.get("rejected"):
        names = ", ".join(last["rejected"][:3])
        return Check(name, WARN, f"{when(last.get('at'))}: {len(last['rejected'])} dosya okunamadı ({names}); "
                                 "ayrıntı: python -m core.official.prices --durum")
    return Check(name, OK, f"son okuma {when(last.get('at'))}: {last.get('files')} dosya, {last.get('rows')} satır")


def disk_check(folder: Path | None = None) -> Check:
    import shutil

    folder = Path(folder or DATA_DIR)
    try:
        free = shutil.disk_usage(folder).free
    except OSError as exc:
        return Check("Disk", UNKNOWN, f"okunamadı ({exc})")
    text = f"{free / 1e9:.1f} GB boş"
    if free < DISK_CRIT:
        return Check("Disk", CRIT, f"{text}; yedek ve veri yazılamayabilir")
    if free < DISK_WARN:
        return Check("Disk", WARN, text)
    return Check("Disk", OK, text)


def write_heartbeat(path: Path | None = None, now: datetime | None = None) -> None:
    live = path is None
    path = Path(path or HEARTBEAT_FILE)
    path.parent.mkdir(parents=True, exist_ok=True)
    now = now or now_istanbul()
    path.write_text(now.isoformat(timespec="seconds"), encoding="utf-8")
    if live:  # the history behind the "bot ayakta kalma" objective (core/reports/slo.py)
        from core.reports.slo import record_heartbeat

        try:
            record_heartbeat(now=now)
        except OSError:
            logger.exception("Heartbeat history not written")


def bot_check(now: datetime, path: Path | None = None) -> Check:
    path = Path(path or HEARTBEAT_FILE)
    if not path.exists():
        return Check("Telegram botu", UNKNOWN, "yaşam sinyali yok (bot v0.37.0 öncesi ya da hiç başlamadı)")
    try:
        beat = datetime.fromisoformat(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError) as exc:
        return Check("Telegram botu", UNKNOWN, f"yaşam sinyali okunamadı ({exc})")
    age = now - beat
    if age > HEARTBEAT_STALE:
        hours = age.total_seconds() / 3600
        return Check("Telegram botu", CRIT, f"{hours:.1f} saattir yaşam sinyali yok (son {beat:%d.%m %H:%M}); "
                                            "komutlar ve 20:00 kontrolü çalışmıyor")
    return Check("Telegram botu", OK, f"çalışıyor (son sinyal {beat:%H:%M})")


def _personal_readers() -> dict:
    from core.alerts import levels
    from core.alerts.log import open_alerts
    from core.screen import command as screen
    from core.alerts import budget
    from core.fundamentals import store as fundamentals
    from core.market import upper_buy
    from core.screen import subscriptions, virtual
    from core.ledger import load_ledger
    from core.ledger.paper import load_orders
    from core.reports.daily import read_equity
    from core.watchlist import repository

    return {
        LEDGER_FILE: load_ledger,
        PAPER_ORDERS_FILE: load_orders,
        EQUITY_LOG_FILE: lambda p: read_equity(p, "paper"),
        ALERTS_LOG_FILE: open_alerts,
        PRICE_ALARMS_FILE: levels.active,
        SCREENS_FILE: screen.load_saved,
        SCREEN_SUBSCRIPTIONS_FILE: subscriptions.active,
        UPPER_BUY_FILE: upper_buy.load,
        SCREEN_VIRTUAL_FILE: virtual.books,
        FUNDAMENTALS_FILE: fundamentals.load,
        RISK_LIMITS_FILE: lambda p: budget.load_limits("paper", p),
        repository.WATCHLIST_FILE: lambda p: repository.load_watchlist(),
    }


def personal_files_check(readers: dict | None = None) -> Check:
    """Every personal file must be readable to the last line; a damaged one is named with its line."""

    from core.infrastructure.exceptions import PersonalFileError

    readers = readers if readers is not None else _personal_readers()
    problems, checked = [], 0
    for path, read in readers.items():
        path = Path(path)
        if not path.exists():
            continue
        checked += 1
        try:
            read(path)
        except PersonalFileError as exc:
            problems.append(str(exc))
        except Exception as exc:  # noqa: BLE001 - e.g. an impossible ledger history; shown, not hidden
            problems.append(f"{path.name}: {exc}")
    if problems:
        return Check("Kişisel dosyalar", CRIT, " | ".join(problems))
    return Check("Kişisel dosyalar", OK, f"{checked} dosya sonuna kadar okundu")


SCHEMAS = {
    LEDGER_FILE: ({"id", "date", "account", "symbol", "side", "quantity", "price", "fee", "note"},),
    PAPER_ORDERS_FILE: ({"id", "created_at", "symbol", "side", "quantity", "status", "fill_date", "fill_price",
                         "note"},),
    SIGNAL_LOG_FILE: ({"logged_at", "source", "symbol", "score", "view", "data_date", "price", "details"},),
    EQUITY_LOG_FILE: ({"date", "account", "value", "cash", "invested", "positions"},),
    PRICE_ALARMS_FILE: ({"id", "at", "symbol", "direction", "level", "event", "close"},),
    SCREENS_FILE: ({"at", "name", "criteria"},),
    SCREEN_SUBSCRIPTIONS_FILE: ({"at", "chat", "name", "action"},),
    UPPER_BUY_FILE: ({"at", "symbol", "price", "note"},),
    SCREEN_VIRTUAL_FILE: ({"at", "name", "criteria", "action"},),
    FUNDAMENTALS_FILE: ({"symbol", "period_end", "published_at", "item", "value", "unit", "consolidated",
                         "inflation_adjusted", "source", "recorded_at"},),
    RISK_LIMITS_FILE: ({"account", "limit", "value", "note"},),
}


def schema_check(schemas: dict | None = None) -> Check:
    """Every personal file must have at least the columns this version reads (extra columns are fine)."""

    schemas = schemas or SCHEMAS
    problems, seen = [], 0
    for path, (required,) in schemas.items():
        path = Path(path)
        if not path.exists():
            continue
        seen += 1
        try:
            with open(path, encoding="utf-8-sig", newline="") as fh:
                header = set(next(csv.reader(fh), []))
        except (OSError, UnicodeDecodeError) as exc:
            problems.append(f"{path.name} okunamadı ({exc})")
            continue
        missing = required - header
        if missing:
            problems.append(f"{path.name} eksik sütun: {', '.join(sorted(missing))}")
    if problems:
        return Check("Veri şeması", CRIT, "; ".join(problems))
    if not seen:
        return Check("Veri şeması", UNKNOWN, "kişisel dosya yok")
    return Check("Veri şeması", OK, f"{seen} dosya bu sürümle uyumlu")


def research_check(now: datetime, get=None) -> Check:
    """Last GitHub research run (public API, no token)."""

    try:
        get = get or _http_get or __import__("httpx").get
        response = get(RESEARCH_API, params={"per_page": 5}, timeout=10)
        response.raise_for_status()
        runs = [r for r in response.json().get("workflow_runs", []) if r.get("status") == "completed"]
    except Exception as exc:  # noqa: BLE001 - offline or API change: unknown, never OK
        return Check("GitHub araştırması", UNKNOWN, f"sorgulanamadı ({type(exc).__name__})")
    if not runs:
        return Check("GitHub araştırması", UNKNOWN, "tamamlanmış çalışma yok")
    last = runs[0]
    started = datetime.fromisoformat(last["run_started_at"].replace("Z", "+00:00")).astimezone(ISTANBUL)
    text = f"son çalışma {started:%d.%m %H:%M}: {last.get('conclusion')}"
    if last.get("conclusion") != "success":
        return Check("GitHub araştırması", WARN, f"{text} (Actions sekmesinden bakın)")
    if now - started > RESEARCH_MAX_AGE:
        return Check("GitHub araştırması", WARN, f"{text}; haftalık çalışma gecikti")
    return Check("GitHub araştırması", OK, text)


def monitoring_check(now: datetime, state_path: Path | None = None) -> Check:
    """Outside monitoring (OPERATIONS §7): addresses set, last pings delivered. Never shows an address."""

    from core.infrastructure import ping

    name = "Dışarıdan izleme"
    have = {env: bool(ping.address(env)) for env in (ping.REPORT_ENV, ping.BOT_ENV)}
    if not any(have.values()):
        return Check(name, INFO, "kurulmadı (isteğe bağlı): .env'de HC_REPORT_URL ve HC_BOT_URL yok; OPERATIONS §7")
    missing = [env for env, ok in have.items() if not ok]
    if missing:
        return Check(name, WARN, f"{', '.join(missing)} .env'de yok; iki adres de gerekli (OPERATIONS §7)")
    malformed = [f"{env} biçimi hatalı: {why}" for env in have if (why := ping.address_problem(env))]
    if malformed:
        return Check(name, WARN, "; ".join(malformed) + " (OPERATIONS §7)")

    pings = ping.last_pings(state_path)
    problems, parts = [], []
    bot = pings.get(ping.BOT_ENV)
    if not bot:
        problems.append("bot sinyali yok (adres girildikten sonra bot yeniden başlatılmalı)")
    else:
        at = datetime.fromisoformat(bot["at"])
        if not bot.get("ok"):
            problems.append(f"son bot sinyali ulaşmadı ({at:%d.%m %H:%M})")
        elif now - at > BOT_PING_STALE:
            problems.append(f"son bot sinyali {at:%d.%m %H:%M} (20 dakikadan eski)")
        else:
            parts.append(f"bot sinyali {at:%H:%M}")
    report = pings.get(ping.REPORT_ENV)
    if not report:
        parts.append("rapor sinyali henüz yok (ilk 18:30 raporundan sonra gelir)")
    else:
        at = datetime.fromisoformat(report["at"])
        if not report.get("ok"):
            problems.append(f"son rapor sinyali ulaşmadı ({at:%d.%m %H:%M})")
        else:
            parts.append(f"rapor sinyali {at:%d.%m %H:%M}" + (" (/fail: rapor gitmedi)" if report.get("fail") else ""))
    if problems:
        return Check(name, WARN, "; ".join(problems + parts))
    return Check(name, OK, "açık; " + ", ".join(parts))


def weekly_summary(day: date, checks: list[Check], runs_path: Path | str | None = None) -> str:
    """Friday report: reports sent this week (Monday to `day`), open problems, backup, monitoring.
    `day` is the report being built, so it counts as sent."""

    from core.market.calendar import is_session_day

    monday = day - timedelta(days=day.weekday())
    weekdays = [monday + timedelta(days=i) for i in range((day - monday).days + 1)]
    sessions = [d for d in weekdays if is_session_day(d)]
    closed = [d for d in weekdays if not is_session_day(d)]
    sent = {r.data_day for r in run_log.read_runs(runs_path) if r.status == run_log.SENT} | {day.isoformat()}
    missing = [d for d in sessions if d.isoformat() not in sent]

    reports = f"rapor {len(sessions) - len(missing)}/{len(sessions)} seans"
    notes = ([f"eksik: {', '.join(f'{d:%d.%m}' for d in missing)}"] if missing else []) + (
        [f"tatil: {', '.join(f'{d:%d.%m}' for d in closed)}"] if closed else [])
    if notes:
        reports += f" ({'; '.join(notes)})"
    problems = [c.name for c in checks if c.state in (WARN, CRIT)]
    by_name = {c.name: c for c in checks}
    backup = by_name.get("Yedek")
    monitor = by_name.get("Dışarıdan izleme")
    monitor_text = {INFO: "kurulmadı", OK: "açık", None: "?"}.get(monitor.state if monitor else None, "sorunlu")
    return " · ".join([
        f"🩺 Bu hafta sistem: {reports}",
        f"açık uyarı: {', '.join(problems)}" if problems else "açık uyarı yok",
        f"yedek {backup.state if backup else UNKNOWN}",
        f"izleme: {monitor_text}",
    ])


def verdict(checks: list[Check]) -> str:
    states = [c.state for c in checks]
    if CRIT in states:
        return f"{CRIT} KRİTİK: {states.count(CRIT)} açık kritik sorun"
    if WARN in states:
        return f"{WARN} UYARI: dikkat gereken bileşen var"
    if UNKNOWN in states:
        return f"{UNKNOWN} BİLİNMİYOR: bazı bileşenler doğrulanamadı"
    return f"{OK} SAĞLIKLI: tüm kontroller geçti"


def macro_check(now: datetime) -> Check:
    """Talimat C: is the CPI file current and is the USD/TRY cache being filled?"""

    try:
        from core.market import macro

        state, text = macro.freshness(now.date())
    except Exception as exc:  # noqa: BLE001 - /durum must still answer
        return Check("Makro veri", UNKNOWN, f"okunamadı: {type(exc).__name__}")
    return Check("Makro veri", {"ok": OK, "warn": WARN}.get(state, UNKNOWN), text)


def gate_check(now: datetime) -> Check:
    """K-70 madde 5: which automatic actions the model gate lets run."""

    try:
        from core.reports import model_gate

        _, text = model_gate.status(now.date())
    except Exception as exc:  # noqa: BLE001 - /durum must still answer
        return Check("Model kapısı", UNKNOWN, f"okunamadı: {type(exc).__name__}")
    return Check("Model kapısı", INFO, text)


def validation_check(now: datetime) -> Check:
    """Talimat F: how many high-risk models have a current independent validation report."""

    try:
        from core.reports import validation

        state, text = validation.status(now.date())
    except Exception as exc:  # noqa: BLE001 - /durum must still answer
        return Check("Model doğrulama", UNKNOWN, f"okunamadı: {type(exc).__name__}")
    return Check("Model doğrulama", {"ok": OK, "warn": WARN}.get(state, INFO), text)


def health_checks(now: datetime | None = None, bars=adjusted_bars, online: bool = True) -> list[Check]:
    now = now or now_istanbul()
    checks = [
        bot_check(now),
        report_check(now),
        price_check(now, bars),
        data_quality_check(now),
        database_check(),
        signal_check(now=now),
        equity_check(),
        schema_check(),
        personal_files_check(),
        backup_check(now),
        disk_check(),
        official_check(),
        calendar_check(now),
        fundamentals_check(),
        macro_check(now),
        validation_check(now),
        gate_check(now),
        levels_check(now=now),
        maintenance_check(now),
        monitoring_check(now),
    ]
    if online:
        checks.append(research_check(now))
    return checks


def signal_book_lines(now: datetime, bars, path=None) -> list[str]:
    """K-60: the paper signal book's live result and the ML filter's state, when a book exists."""

    from core.config.paths import SIGNALS_DB

    path = path or SIGNALS_DB
    if not path.exists():  # no book yet: the cash box is untouched; the file is not created
        from core.signals import panic

        lines = ["", f"🧪 Sanal kasa: {100_000:,} TL".replace(",", ".") + "; sinyal defteri boş (sistem kendiliğinden "
                 "sinyal yazmaz: ML katmanı örneklem dışı ölçümü geçmedi; /tara ai kartındaki ✅ ile siz girersiniz)"]
        if panic.active():
            lines.append("⛔ Panik kilidi açık: takip ve taramalar durdu. Kaldırmak için /devam.")
        return lines
    try:
        from core.ml import ml_filter
        from core.reports.daily import raw_bars
        from core.signals import store

        report = ml_filter.load()
        state = ("açık" if report and report.get("passed")
                 else f"kapalı ({report.get('reason') if report else 'ölçüm yok'})")
        conn = store.connect(path)
        try:
            return ["", store.summary(conn, raw_bars, now.date()), f"🤖 ML filtresi {state}"]
        finally:
            conn.close()
    except Exception as exc:  # noqa: BLE001 - /durum must still answer
        logger.exception("Signal book summary failed")
        return ["", f"{UNKNOWN} sanal sinyal defteri okunamadı: {type(exc).__name__}"]


def _slo_summary(results) -> str:
    """One line: how many SLOs are on target, how many cannot be measured, which are off target."""

    met = sum(r.state == OK for r in results)
    unknown = sum(r.state == UNKNOWN for r in results)
    off = [f"{r.name} " + ("—" if r.value is None else f"%{r.value * 100:.1f}".replace(".", ","))
           for r in results if r.state not in (OK, UNKNOWN)]
    line = f"📐 SLO: {met}/{len(results)} hedefte, {unknown} ölçülemiyor"
    return line + (f"; hedef dışı: {', '.join(off)}" if off else "")


def data_trust_line(now: datetime) -> str:
    """The price data's source and trust level (J, 11.11.2026; docs/DATA_SOURCES.md)."""

    from core.market import trust

    return f"📦 Fiyat verisi: {trust.price_trust(now).label()}"


def health_report(now: datetime | None = None, bars=adjusted_bars, full: bool = True) -> str:
    """/durum tum (full=True): every check and SLO. /durum (full=False, K-70 madde 7): the healthy
    checks counted on one line, every other check on its own line, the SLOs in one line."""

    now = now or now_istanbul()
    checks = health_checks(now, bars)
    try:
        from core.reports import progress, slo

        results = slo.measure(now)
        objectives = ["", *(slo.lines(results) if full else [_slo_summary(results)])]
        objectives += progress.lines(progress.measure(now, results))
    except Exception as exc:  # noqa: BLE001 - /durum must still answer
        logger.exception("SLO measurement failed")
        objectives = ["", f"{UNKNOWN} SLO ölçülemedi: {type(exc).__name__}"]

    if full:
        body = [c.line() for c in checks]
        footer = "Windows görevi buradan görülemez; çalışması logs/runs.csv kayıtlarından izlenir."
    else:
        healthy = sum(c.state == OK for c in checks)
        body = [f"{OK} {healthy} bileşen sağlıklı", *(c.line() for c in checks if c.state != OK)]
        footer = "Ayrıntılı liste: /durum tum"
    return "\n".join([
        f"🩺 QuantBIST v{__version__} durum – {now:%d.%m.%Y %H:%M}",
        verdict(checks),
        "",
        *body,
        data_trust_line(now),
        *objectives,
        *signal_book_lines(now, bars),
        "",
        footer,
    ])


def main(argv: list[str] | None = None) -> int:
    """python -m core.reports.health            the /durum text
       python -m core.reports.health --heartbeat exit 0 if the bot wrote its heartbeat recently (Docker)"""

    import argparse

    from core.infrastructure.console import utf8_output

    utf8_output()  # Windows console / redirected output is cp1254
    parser = argparse.ArgumentParser(description="QuantBIST health")
    parser.add_argument("--heartbeat", action="store_true", help="exit 1 when the bot heartbeat is missing or old")
    args = parser.parse_args(argv)
    if args.heartbeat:
        check = bot_check(now_istanbul())
        print(check.line())
        return 0 if check.state == OK else 1
    print(health_report())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["Check", "LABELS", "due_session", "health_checks", "health_report", "write_heartbeat"]
