"""
QuantBIST
The filter record (owner's instruction #15): every morning table's rows are appended to
data/filtre_kayitlari.csv (append-only, once per day per stock; past rows are never rewritten). The
reference is the last stored close before the message.

When 20 trading days (market-calendar sessions after the reference day, data/bist_holidays.csv) have passed,
the weekday 19:15 job appends the record's outcome to a SEPARATE file, data/filtre_sonuclari.csv (append-only,
the same pattern as core.research.tahmin_defteri daily()/RESULTS):

- nominal: close on the 20th trading day / reference close - 1;
- XU100-relative: nominal minus XU100.IS's return over the same two days (percentage points);
- USD: macro.usd_return (both legs at the TCMB rate of their day);
- real: macro.real_return (TÜFE, months after the last published one are never estimated).

Missing data leaves the field empty; nothing is guessed. A stock with no close on the 20th session (halted,
or the store is behind) is tried again on later evenings; after 10 more XU100 sessions in the store its row is
written with empty returns and "veri yok" in the `not` column (final). S110 (K-129 day: Yahoo gives the stocks'
candle, not XU100's): the 20 sessions are counted on the calendar, never on XU100's stored days (a missing XU100
day made it 21); and when XU100 has no close on the reference or the 20th day, the XU100-relative field waits:
the row says "beklemede: XU100 GG.AA.YYYY kapanışı yok" in `not`, is not written again while it waits, and a
completed row is appended once XU100 has the close. XU100's 25 December close never came later in the last three
years, so once GRACE more XU100 sessions have passed after the 20th session the row is completed with the K-129 fill
(XU100's previous close) and is final: "K-129 dolgusu: XU100 GG.AA kapanışı yok, GG.AA kapanışı kullanıldı". The
latest row of a record counts. The record file holds the
record only; files written before this rule keep their four always-empty sonuc_* columns and are still read and
appended to. This is a record, not a test: no statistics and no hit rates are computed here. Both files are
personal (not in git).
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date

import pandas as pd

from core.config.paths import DATA_DIR
from core.infrastructure.csvfiles import open_append
from core.infrastructure.logger import get_logger

logger = get_logger(__name__)

RECORDS = DATA_DIR / "filtre_kayitlari.csv"
RESULTS = DATA_DIR / "filtre_sonuclari.csv"
RECORD_COLUMNS = ("kayit_tarihi", "hisse", "filtreler", "referans_tarihi", "referans_kapanis")
OLD_RECORD_COLUMNS = (*RECORD_COLUMNS, "sonuc_nominal", "sonuc_xu100_goreli", "sonuc_usd", "sonuc_reel")
RESULT_COLUMNS = ("kayit_tarihi", "hisse", "referans_tarihi", "bitis_tarihi", "nominal_yuzde",
                  "xu100_goreli_yuzde", "usd_yuzde", "reel_yuzde", "isaretlendi", "not")
SESSIONS = 20
GRACE = 10  # more XU100 sessions to wait for a missing 20th-session close before the result is final
NO_DATA = "veri yok"
PENDING = "beklemede"  # S110: the XU100-relative result waits for XU100's close
BENCH = "XU100.IS"


@dataclass(frozen=True)
class Record:
    code: str  # "GARAN" (no .IS)
    screens: list[str]
    ref_day: date
    ref_close: float


def _read(path) -> list[dict]:
    from pathlib import Path

    path = Path(path)
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _header(path) -> tuple[str, ...]:
    from pathlib import Path

    path = Path(path)
    if not path.exists() or not path.stat().st_size:
        return ()
    with open(path, encoding="utf-8", newline="") as fh:
        return tuple(next(csv.reader(fh), ()))


def append_records(records: list[Record], day: date, path=None) -> int:
    """Append today's rows; a stock already recorded today is skipped. Returns the number written. A file in
    the old layout (OLD_RECORD_COLUMNS) gets its empty columns, so its rows stay aligned."""

    path = path or RECORDS
    done = {(r.get("kayit_tarihi"), r.get("hisse")) for r in _read(path)}
    new = [r for r in records if (day.isoformat(), r.code) not in done]
    if not new:
        return 0
    pad = [""] * (len(OLD_RECORD_COLUMNS) - len(RECORD_COLUMNS)) if _header(path) == OLD_RECORD_COLUMNS else []
    fh, new_file = open_append(path)
    with fh:
        out = csv.writer(fh, lineterminator="\n")
        if new_file:
            out.writerow(RECORD_COLUMNS)
        for r in new:
            out.writerow([day.isoformat(), r.code, ";".join(r.screens), r.ref_day.isoformat(),
                          f"{r.ref_close:.6g}", *pad])
    return len(new)


def _days(df: pd.DataFrame) -> pd.Series:
    s = df["close"].dropna().copy()
    s.index = pd.to_datetime(s.index)
    if s.index.tz is not None:
        s.index = s.index.tz_convert("Europe/Istanbul").tz_localize(None)
    s.index = s.index.normalize()
    return s.sort_index()


def _close_on(s: pd.Series | None, day: pd.Timestamp) -> float | None:
    if s is None or day not in s.index:
        return None
    value = float(s.loc[day])
    return value if value > 0 else None


def _close_before(s: pd.Series, day: date) -> tuple[date, float] | None:
    """K-129 fill: the last positive close before `day` and its day (XU100's previous close)."""

    earlier = s[(s.index.date < day) & (s > 0)]
    return (earlier.index[-1].date(), float(earlier.iloc[-1])) if len(earlier) else None


def _num(value: float | None) -> str:
    return "" if value is None else f"{100 * value:.4f}"


def _sessions_after(day: date, count: int) -> list[date]:
    """The first `count` market-calendar sessions after `day` (S110: never XU100's stored days)."""

    from datetime import timedelta

    from core.market.calendar import is_session_day

    out = []
    while len(out) < count:
        day += timedelta(days=1)
        if is_session_day(day):
            out.append(day)
    return out


def outcome(row: dict, bench: pd.Series, read, usd, cpi, today: date) -> dict | None:
    """The results row of a due record; None while its 20 trading days have not passed, and None while the
    stock has no close on the 20th session until GRACE more XU100 sessions have passed in the store: then the row
    is written with empty returns and "veri yok" in `not` (final). Without XU100's close on the reference or the
    20th day the XU100-relative field waits and `not` says "beklemede: XU100 <gün> kapanışı yok" (S110); once GRACE
    more XU100 sessions have passed after the 20th session, the K-129 fill (XU100's previous close) completes it
    and the row is final."""

    from core.market import macro

    ref = date.fromisoformat(row["referans_tarihi"])
    ref_close = float(row["referans_kapanis"])
    end_day = _sessions_after(ref, SESSIONS)[-1]
    if end_day > today:
        return None
    end = pd.Timestamp(end_day)
    try:
        stock = _days(read(f"{row['hisse']}.IS"))
    except KeyError:
        stock = None
    end_close = _close_on(stock, end)
    later = bench.index[bench.index.date > end_day]  # the store's progress after the 20th session
    grace_over = len(later) >= GRACE and later[GRACE - 1].date() <= today
    if end_close is None and not grace_over:
        return None  # tried again on a later evening
    nominal = end_close / ref_close - 1 if end_close is not None and ref_close > 0 else None
    relative = usd_value = real = None
    note = "" if nominal is not None else NO_DATA
    if nominal is not None:
        a, b = _close_on(bench, pd.Timestamp(ref)), _close_on(bench, end)
        fills = {d: _close_before(bench, d) for d, close in ((ref, a), (end_day, b)) if close is None}
        if a is not None and b is not None:
            relative = nominal - (b / a - 1)
        elif grace_over and all(fills.values()):  # S110 ek: the close never came; K-129 fill, final
            a = a if a is not None else fills[ref][1]
            b = b if b is not None else fills[end_day][1]
            relative = nominal - (b / a - 1)
            note = "; ".join(f"K-129 dolgusu: XU100 {d:%d.%m} kapanışı yok, {used:%d.%m} kapanışı kullanıldı"
                             for d, (used, _) in fills.items())
        else:  # S110 (K-129 day): never a silently empty field; it waits for XU100's close
            missing = ", ".join(f"{d:%d.%m.%Y}" for d in fills)
            note = f"{PENDING}: XU100 {missing} kapanışı yok"
        usd_value = macro.usd_return(nominal, ref, end_day, usd) if usd is not None and len(usd) else None
        real = macro.real_return(nominal, ref, end_day, cpi) if cpi is not None and len(cpi) else None
    return {"kayit_tarihi": row["kayit_tarihi"], "hisse": row["hisse"], "referans_tarihi": ref.isoformat(),
            "bitis_tarihi": end_day.isoformat(), "nominal_yuzde": _num(nominal),
            "xu100_goreli_yuzde": _num(relative), "usd_yuzde": _num(usd_value), "reel_yuzde": _num(real),
            "isaretlendi": today.isoformat(), "not": note}


def _store_read(symbol: str) -> pd.DataFrame:
    from core.market import store

    return store.read(symbol)


def fill_results(today: date, records=None, results=None, read=None, usd=None, cpi=None) -> list[str]:
    """Append the outcome of every record whose 20 trading days have passed and that has no final result yet.
    A record whose latest row waits for XU100 ("beklemede") gets a new row only once its result is complete.
    One line per new result (for the log). A bad record is skipped and logged; never raises for one."""

    from core.market import macro

    records, results, read = records or RECORDS, results or RESULTS, read or _store_read
    rows = _read(records)
    if not rows:
        return []
    latest = {(r.get("kayit_tarihi"), r.get("hisse")): r for r in _read(results)}  # the latest row of a record counts
    waiting = {key for key, r in latest.items() if (r.get("not") or "").startswith(PENDING)}
    done = set(latest) - waiting
    todo = [r for r in rows if (r.get("kayit_tarihi"), r.get("hisse")) not in done]
    if not todo:
        return []
    bench = _days(read(BENCH))
    usd = macro.load_usdtry() if usd is None else usd
    cpi = macro.load_cpi() if cpi is None else cpi
    new = []
    for row in todo:
        key = (row.get("kayit_tarihi"), row.get("hisse"))
        if key in done:
            continue
        try:
            got = outcome(row, bench, read, usd, cpi, today)
        except Exception as exc:  # noqa: BLE001 - one bad record never stops the others
            logger.warning("Filtre kaydı atlandı: %s %s | %s: %s", *key, type(exc).__name__, exc)
            continue
        if got and key in waiting and got["not"].startswith(PENDING):
            continue  # still waiting for XU100: its row is already there
        if got:
            new.append(got)
            done.add(key)
    if not new:
        return []
    fields = _header(results) or RESULT_COLUMNS  # an older results file keeps its own columns
    fh, new_file = open_append(results)
    with fh:
        out = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        if new_file:
            out.writeheader()
        out.writerows(new)
    return [f"{r['hisse']} ({r['kayit_tarihi']} → {r['bitis_tarihi']}): nominal {r['nominal_yuzde'] or '—'}"
            + (f" ({r['not']})" if r["not"] else "") for r in new]


__all__ = ["GRACE", "NO_DATA", "OLD_RECORD_COLUMNS", "PENDING", "RECORDS", "RECORD_COLUMNS", "RESULTS", "RESULT_COLUMNS",
           "Record", "append_records", "fill_results", "outcome"]
