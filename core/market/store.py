"""
QuantBIST
Local price store (SQLite).

One row per symbol per trading day. The store keeps HISTORY_YEARS of
daily candles and only downloads what is missing, so after the first
run an update takes seconds and the bot keeps working (with the last
stored data) when the provider is unreachable.

Prices are dividend/split adjusted by the provider. Adjustment changes
old prices, so every update re-downloads an overlap window and, if the
overlap no longer matches, replaces that symbol's whole history.
"""

from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from core.config.paths import MARKET_DB
from core.infrastructure.logger import get_logger
from core.market.calendar import ISTANBUL
from core.market.provider import COLUMNS, get_provider

logger = get_logger(__name__)

HISTORY_YEARS = 5
OVERLAP_DAYS = 10
ADJUSTMENT_TOLERANCE = 0.005
REFRESH_MINUTES = 15
PRICE_COLUMNS = ("open", "high", "low", "close")
VOLUME_COLUMNS = ("volume",)  # S120: 0 is valid (no trade); a negative, NaN or ±infinite volume refuses the candle
REFUSED_SHOWN = 20  # S106, S120: refused candles named in the WARNING line; the counts are always given

_SCHEMA = """
CREATE TABLE IF NOT EXISTS prices (
    symbol TEXT NOT NULL,
    date   TEXT NOT NULL,
    open   REAL NOT NULL,
    high   REAL NOT NULL,
    low    REAL NOT NULL,
    close  REAL NOT NULL,
    volume REAL NOT NULL,
    PRIMARY KEY (symbol, date)
);
CREATE TABLE IF NOT EXISTS sync (
    symbol     TEXT PRIMARY KEY,
    checked_at TEXT NOT NULL,
    source     TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS price_sources (
    symbol TEXT NOT NULL,
    date   TEXT NOT NULL,
    source TEXT NOT NULL,
    PRIMARY KEY (symbol, date)
);
"""
# Each price row's source (J madde 4, K-83) lives in its own table keyed like `prices`, not as an 8th column of
# `prices`: versions up to 0.99.125 insert positionally (7 values), so a new column would break a rollback.
# A row with no source entry was written before this version, by Yahoo.
DEFAULT_SOURCE = "yahoo"

_db_path: Path = MARKET_DB
_lock = threading.Lock()


def configure(path: Path) -> None:
    """Point the store at another database file (tests)."""

    global _db_path
    _db_path = Path(path)


@contextmanager
def _connect():
    _db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(_db_path, timeout=30)
    try:
        conn.executescript(_SCHEMA)
        yield conn
        conn.commit()
    finally:
        conn.close()


def read(
    symbol: str,
    start: date | None = None,
) -> pd.DataFrame:
    """Stored candles for a symbol, oldest first."""

    query = "SELECT date, open, high, low, close, volume FROM prices WHERE symbol = ?"
    params: list = [symbol]

    if start is not None:
        query += " AND date >= ?"
        params.append(start.isoformat())

    query += " ORDER BY date"

    with _connect() as conn:
        df = pd.read_sql_query(query, conn, params=params)

    if df.empty:
        return pd.DataFrame(columns=list(COLUMNS))

    df["date"] = pd.to_datetime(df["date"])

    return df.set_index("date")


def last_date(symbol: str) -> date | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT MAX(date) FROM prices WHERE symbol = ?", (symbol,)
        ).fetchone()

    return date.fromisoformat(row[0]) if row and row[0] else None


def symbols() -> list[str]:
    with _connect() as conn:
        rows = conn.execute("SELECT DISTINCT symbol FROM prices ORDER BY symbol").fetchall()

    return [r[0] for r in rows]


def _write(
    conn: sqlite3.Connection,
    symbol: str,
    df: pd.DataFrame,
    replace_all: bool = False,
    source: str = DEFAULT_SOURCE,
) -> int:
    if replace_all:
        conn.execute("DELETE FROM prices WHERE symbol = ?", (symbol,))
        conn.execute("DELETE FROM price_sources WHERE symbol = ?", (symbol,))

    rows = [
        (
            symbol,
            idx.date().isoformat(),
            float(r.open),
            float(r.high),
            float(r.low),
            float(r.close),
            float(r.volume),
        )
        for idx, r in df.iterrows()
    ]

    conn.executemany(
        "INSERT OR REPLACE INTO prices VALUES (?, ?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.executemany(
        "INSERT OR REPLACE INTO price_sources VALUES (?, ?, ?)",
        [(symbol, row[1], source) for row in rows],
    )

    return len(rows)


def read_sources(symbol: str) -> pd.Series:
    """Each stored row's source, oldest first; rows written before v0.99.126 are Yahoo's."""

    query = ("SELECT p.date, COALESCE(s.source, ?) FROM prices p LEFT JOIN price_sources s "
             "ON s.symbol = p.symbol AND s.date = p.date WHERE p.symbol = ? ORDER BY p.date")
    with _connect() as conn:
        rows = conn.execute(query, (DEFAULT_SOURCE, symbol)).fetchall()
    return pd.Series([r[1] for r in rows], index=pd.to_datetime([r[0] for r in rows]), dtype=object)


def source_of(symbol: str, day: date) -> str | None:
    """The source of one stored row; None when there is no such row."""

    with _connect() as conn:
        row = conn.execute(
            "SELECT COALESCE(s.source, ?) FROM prices p LEFT JOIN price_sources s "
            "ON s.symbol = p.symbol AND s.date = p.date WHERE p.symbol = ? AND p.date = ?",
            (DEFAULT_SOURCE, symbol, day.isoformat()),
        ).fetchone()
    return row[0] if row else None


def _istanbul(moment: datetime) -> datetime:
    """Istanbul time; a time without a zone is the computer's local time (PC, server or CI)."""

    return moment.astimezone(ISTANBUL)


def _checked_recently(symbol: str, now: datetime) -> bool:
    with _connect() as conn:
        row = conn.execute(
            "SELECT checked_at FROM sync WHERE symbol = ?", (symbol,)
        ).fetchone()

    if not row:
        return False

    checked = _istanbul(datetime.fromisoformat(row[0]))

    return _istanbul(now) - checked < timedelta(minutes=REFRESH_MINUTES)


def _refuse_invalid(symbol: str, df: pd.DataFrame | None, refused: list[str],
                    refused_volume: list[str]) -> pd.DataFrame | None:
    """S106 (merkez, 03.12.2026): a candle whose open, high, low or close is zero, negative, NaN or ±infinite is
    never stored. It is dropped right after the download, before the overlap check and the write, so it neither
    replaces nor deletes a stored candle; each one is named in `refused` ("AAA.IS 2026-11-03 open 0.0").
    S120 (merkez, 05.12.2026): the same for a candle whose volume is negative, NaN or ±infinite; it is named apart,
    in `refused_volume` ("AAA.IS 2026-11-03 volume -5.0"), unless a bad price already names it in `refused`. A 0
    volume is valid (the provider gives 0 for a missing one, normalize_ohlcv); None is no value, not refused here."""

    if df is None or df.empty:
        return df
    values = df[list(PRICE_COLUMNS)].astype(float)
    good = np.isfinite(values.to_numpy()) & (values.to_numpy() > 0)
    raw = df[list(VOLUME_COLUMNS)]
    volumes = raw.astype(float).to_numpy()
    good_volume = (np.isfinite(volumes) & (volumes >= 0)) | raw.map(lambda v: v is None).to_numpy(dtype=bool)
    good_price = good.all(axis=1)
    keep = good_price & good_volume.all(axis=1)
    if keep.all():
        return df
    for i in np.flatnonzero(~keep):
        day = f"{values.index[i]:%Y-%m-%d}"
        if not good_price[i]:  # counted once, as S106's
            bad = ", ".join(f"{c} {values.iat[i, j]}" for j, c in enumerate(PRICE_COLUMNS) if not good[i, j])
            refused.append(f"{symbol} {day} {bad}")
        else:
            bad = ", ".join(f"{c} {volumes[i, j]}" for j, c in enumerate(VOLUME_COLUMNS) if not good_volume[i, j])
            refused_volume.append(f"{symbol} {day} {bad}")
    return df[keep]


def _overlap_matches(stored: pd.DataFrame, fresh: pd.DataFrame) -> bool:
    common = stored.index.intersection(fresh.index)

    if len(common) == 0:
        return True

    old = stored.loc[common, "close"]
    new = fresh.loc[common, "close"]
    drift = ((new - old).abs() / old).max()

    return bool(drift <= ADJUSTMENT_TOLERANCE)


def update(
    symbol_list: list[str],
    force: bool = False,
    now: datetime | None = None,
) -> dict[str, str]:
    """
    Bring the given symbols up to date.

    Returns {symbol: status}; status is one of
    "fresh" (checked recently, nothing done), "full", "incremental",
    "readjusted" (overlap mismatch, history replaced), "empty",
    "failed" (provider error; stored data, if any, is kept).

    S106: a candle with a zero, negative, NaN or infinite price is never stored (_refuse_invalid);
    one WARNING line per update names them. A download whose every candle is refused counts as
    an empty one ("empty" when full, "failed" when incremental): nothing stored is deleted.
    S120: the same for a negative, NaN or infinite volume (0 is valid), counted apart in that line.
    """

    now = _istanbul(now or datetime.now())
    provider = get_provider()
    status: dict[str, str] = {}
    refused: list[str] = []
    refused_volume: list[str] = []

    full: list[str] = []
    incremental: dict[str, date] = {}

    for symbol in symbol_list:
        if not force and _checked_recently(symbol, now):
            status[symbol] = "fresh"
            continue

        last = last_date(symbol)

        if last is None or force:
            full.append(symbol)
        else:
            incremental[symbol] = last - timedelta(days=OVERLAP_DAYS)

    history_start = (now - timedelta(days=365 * HISTORY_YEARS + 5)).date()

    batches: list[tuple[list[str], date, str]] = []
    if full:
        batches.append((full, history_start, "full"))
    if incremental:
        batches.append((list(incremental), min(incremental.values()), "incremental"))

    readjust: list[str] = []

    with _lock:
        for batch, start, mode in batches:
            try:
                fetched = provider.fetch(batch, start)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Price download failed | %s | %s", batch, exc)
                fetched = {}
                for symbol in batch:
                    status[symbol] = "failed"
                continue

            with _connect() as conn:
                for symbol in batch:
                    df = _refuse_invalid(symbol, fetched.get(symbol), refused, refused_volume)

                    if df is None or df.empty:
                        status.setdefault(symbol, "empty" if mode == "full" else "failed")
                        continue

                    if mode == "incremental":
                        stored = read(symbol, start=incremental[symbol])

                        if not _overlap_matches(stored, df):
                            readjust.append(symbol)
                            continue

                    _write(conn, symbol, df, replace_all=(mode == "full"), source=provider.name)
                    status[symbol] = mode

                    conn.execute(
                        "INSERT OR REPLACE INTO sync VALUES (?, ?, ?)",
                        (symbol, now.isoformat(timespec="seconds"), provider.name),
                    )

        if readjust:
            logger.info("Adjusted history changed, re-downloading | %s", readjust)

            try:
                fetched = provider.fetch(readjust, history_start)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Re-download failed | %s | %s", readjust, exc)
                fetched = {}

            with _connect() as conn:
                for symbol in readjust:
                    df = _refuse_invalid(symbol, fetched.get(symbol), refused, refused_volume)

                    if df is None or df.empty:
                        status[symbol] = "failed"
                        continue

                    _write(conn, symbol, df, replace_all=True, source=provider.name)
                    status[symbol] = "readjusted"
                    conn.execute(
                        "INSERT OR REPLACE INTO sync VALUES (?, ?, ?)",
                        (symbol, now.isoformat(timespec="seconds"), provider.name),
                    )

    changed = {k: v for k, v in status.items() if v != "fresh"}
    if changed:
        logger.info("Price store updated | %s", changed)
    if refused or refused_volume:  # S106, S120: one line per update, never silent (a re-download names a candle once)
        named = list(dict.fromkeys(refused))
        named_volume = list(dict.fromkeys(refused_volume))
        logger.warning("Price candles not stored (zero, negative or not finite price, S106) | %s | %s | "
                       "candles not stored (negative or not finite volume, S120) | %s | %s",
                       len(named), "; ".join(named[:REFUSED_SHOWN]),
                       len(named_volume), "; ".join(named_volume[:REFUSED_SHOWN]))

    return status


__all__ = [
    "HISTORY_YEARS",
    "REFRESH_MINUTES",
    "configure",
    "read",
    "read_sources",
    "source_of",
    "last_date",
    "symbols",
    "update",
]
