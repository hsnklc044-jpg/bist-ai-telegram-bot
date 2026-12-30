"""
QuantBIST
The health line of the 21:00 summary (S191; DECISIONS K-132 (6) and its addendum: the owner's approval of 25.12.2026).

One line, four fields, green or red:
- lost messages: "başarısız" lines of logs/telegram_giden.jsonl since the start of the previous summary; 1 is red;
- last report: the last "sent" row of logs/runs.csv; red without a sent/skipped/holiday run after 18:15 of the due day;
- data: the report's own day (core/reports/daily.py build_daily, K-129 included) against the last final session;
  1 session behind is red;
- installed fix: version changes in the bot's start lines since the previous summary; never red.

A field that cannot be read says "doğrulanmadı". It is never green, so the line is red (the robot treats it as red).
There is no open-P1 field (alternative B of the approved proposal).

The start of the previous summary (window): `zaman` in data/saglik_satiri.json, which the previous summary wrote when it
began. Without a usable one, or when the outbox knows a later summary: 21:00 of the evening of the last "robot özeti"
line in the outbox. With neither, the start is unknown: a failed message since yesterday 21:00 is still red, but zero is
"doğrulanmadı", and so is the installed fix.

add() writes the colour and the fields to STATE_FILE before the summary is sent (atomic) and never raises. The fields
are read in a thread that is waited for at most TIMEOUT seconds, so a locked file or database cannot hold back the
summary, the S4 decision after it, or the bot. Every failure leaves a WARNING.
"""

from __future__ import annotations

import json
import os
import re
import threading
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, time, timedelta

from core.config.paths import DATA_DIR
from core.infrastructure import outbox
from core.infrastructure.logger import get_logger
from core.market.calendar import (
    ISTANBUL,
    SESSION_FINAL,
    last_final_session_date,
    report_due_day,
    sessions_between,
)
from core.reports import runs as run_log

logger = get_logger(__name__)

STATE_FILE = DATA_DIR / "saglik_satiri.json"  # the bot's own file, rebuilt every evening: ignored by git, not backed up
SUMMARY_AT = time(21, 0, tzinfo=ISTANBUL)  # bot/scheduler.OTONOM_AT; a test keeps the two equal
SUMMARY_SOURCE = "robot özeti"  # the summary's source label in the outbox
TIMEOUT = 20.0  # seconds, for all fields together (an ordinary evening needs about one)
INSTALLS_SHOWN = 5  # the summary is one Telegram message

GREEN, RED, UNKNOWN = "yeşil", "kırmızı", "doğrulanmadı"
MARKS = {GREEN: "🟢", RED: "🔴"}
LABELS = {"kaybolan_mesaj": "kaybolan mesaj", "son_rapor": "son rapor", "veri": "veri",
          "kurulan_duzeltme": "kurulan düzeltme"}  # the order in the line


@dataclass(frozen=True)
class Field:
    state: str
    text: str


def unverified(name: str) -> Field:
    return Field(UNKNOWN, f"{LABELS[name]} {UNKNOWN}")


def _when(text) -> datetime | None:
    """A stored time as Istanbul time; None when it cannot be read."""

    try:
        at = datetime.fromisoformat(text)
    except (TypeError, ValueError):
        return None
    return at.replace(tzinfo=ISTANBUL) if at.tzinfo is None else at.astimezone(ISTANBUL)


def evening(moment: datetime) -> datetime:
    """The last 21:00 at or before `moment`: a summary that ran late, even after midnight, keeps its evening."""

    moment = moment.astimezone(ISTANBUL)
    at = datetime.combine(moment.date(), SUMMARY_AT)
    return at if at <= moment else at - timedelta(days=1)


# ---------------------------------------------------------------------------
# The start of the previous summary
# ---------------------------------------------------------------------------


def _outbox() -> list[tuple[datetime, str, bool] | None]:
    """(time, source, sent) per outbox line, None for a line that cannot be read. The texts are never kept."""

    out: list[tuple[datetime, str, bool] | None] = []
    # not splitlines(): a message may hold U+2028 and the like, which is no end of a line here
    for line in outbox.OUTBOX_FILE.read_text(encoding="utf-8", errors="replace").split("\n"):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            at, result = _when(row["zaman"]), {"gönderildi": True, "başarısız": False}[row["sonuc"]]
            out.append((at, str(row["kaynak"]), result) if at else None)
        except (ValueError, KeyError, TypeError):
            out.append(None)
    return out


def _saved() -> dict:
    try:
        record = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return record if isinstance(record, dict) else {}


def window(now: datetime) -> datetime | None:
    """When the previous 21:00 summary began; None when nothing stored tells it (see the module text)."""

    current = evening(now)
    found = []
    record = _saved()
    began = _when(record.get("zaman"))
    if began and began <= now:
        if evening(began) == current:  # a second run of the same evening: the first run's window
            began = _when(record.get("pencere_basi"))
        if began and evening(began) < current:
            found.append(began)
    if outbox.OUTBOX_FILE.exists():
        evenings = (evening(row[0]) for row in _outbox() if row and row[1] == SUMMARY_SOURCE)
        found += [at for at in evenings if at < current]
    return max(found, default=None)


# ---------------------------------------------------------------------------
# The four fields
# ---------------------------------------------------------------------------


def lost_messages(now: datetime, start: datetime | None) -> Field:
    """Failed sends in [start, now) by source. Zero is green only when the whole window could be read."""

    name = "kaybolan_mesaj"
    if not outbox.OUTBOX_FILE.exists():
        return unverified(name)
    since = start or evening(now) - timedelta(days=1)
    until = now.replace(microsecond=0)  # the outbox keeps whole seconds: a line of this second is the next evening's
    lost: Counter[str] = Counter()
    broken = summary = False
    for row in _outbox():
        if row is None:
            broken = True
            continue
        at, kind, sent = row
        if at < since:
            broken = False  # the file only grows: a broken line above this one is older than the window
        elif at < until:
            summary = summary or kind == SUMMARY_SOURCE
            if not sent:
                lost[kind] += 1
    if lost:
        kinds = ", ".join(f"{kind} {n}" for kind, n in sorted(lost.items(), key=lambda item: (-item[1], item[0])))
        return Field(RED, f"{LABELS[name]} {sum(lost.values())} ({kinds})")
    # `summary`: the previous summary itself must have left its line, sent or failed
    if start is None or broken or not summary or now - start > timedelta(days=outbox.ARCHIVE_DAYS):
        return unverified(name)
    return Field(GREEN, f"{LABELS[name]} 0")


def last_report(now: datetime) -> Field:
    """The rule of health.report_check for "did the due report run"; its colour is not used (approved proposal)."""

    name = "son_rapor"
    rows = run_log.read_runs()
    if not rows:
        return unverified(name)
    due = report_due_day(now)
    start = datetime.combine(due, SESSION_FINAL, tzinfo=ISTANBUL)
    last, covered, broken = None, False, False
    for row in rows:
        at = _when(row.started_at)
        if at is None:
            broken = True
            continue
        if at > now:
            continue
        if at < start:
            broken = False  # rows are only appended: a broken row above this one is older than the due report
        elif row.status in (run_log.SENT, "skipped", "holiday"):
            covered = True
        if row.status == run_log.SENT:
            last = at
    text = f"{LABELS[name]} {last:%d.%m %H:%M}" if last else f"{LABELS[name]} yok"
    if covered:
        return Field(GREEN, text)
    return unverified(name) if broken else Field(RED, f"{text} ({due:%d.%m} raporu gitmedi)")


def freshness(now: datetime) -> Field:
    """The day build_daily works with, against the calendar. An empty XU100 makes build_daily take the calendar's own
    day, which would always look fresh: unverified instead."""

    from core.market.universe import BENCHMARK, load_universe
    from core.reports import daily
    from core.screen.engine import fill_benchmark

    name = "veri"
    bench = daily.adjusted_bars(BENCHMARK)
    if bench.empty:
        return unverified(name)
    expected = last_final_session_date(now)
    if bench.index[-1].date() < expected:  # K-129 counts the stocks only when XU100 has no candle
        bench, _ = fill_benchmark(bench, {s: daily.adjusted_bars(s) for s in load_universe()})
    day = bench.index[-1].date()
    behind = sessions_between(day, expected)
    text = f"{LABELS[name]} {day:%d.%m}"
    return Field(RED, f"{text} ({behind} seans geride)") if behind >= 1 else Field(GREEN, text)


def installs(now: datetime, start: datetime | None, log_lines: list[str]) -> Field:
    """Version changes in [start, now). The version is shown, not the commit (a limit named in the proposal)."""

    from core.otonom import version_changes

    name = "kurulan_duzeltme"
    if start is None:
        return unverified(name)
    since, until = f"{start:%Y-%m-%d %H:%M:%S}", f"{now:%Y-%m-%d %H:%M:%S}"
    first = next((line[:19] for line in log_lines if re.match(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", line)), None)
    if first is None or first > since:  # the kept logs begin after the previous summary
        return unverified(name)
    found = [c for c in version_changes(log_lines) if since <= c.stamp < until]
    if any(c.previous is None for c in found):  # the version before it is not in the kept logs
        return unverified(name)
    if not found:
        return Field(GREEN, f"{LABELS[name]} yok")
    shown = ", ".join(f"v{c.version} ({c.stamp[8:10]}.{c.stamp[5:7]} {c.stamp[11:16]})" for c in found[-INSTALLS_SHOWN:])
    more = len(found) - INSTALLS_SHOWN
    return Field(GREEN, f"{LABELS[name]} {shown}" + (f" ve {more} sürüm daha" if more > 0 else ""))


# ---------------------------------------------------------------------------
# The line
# ---------------------------------------------------------------------------


def measure(now: datetime, log_lines: list[str]) -> tuple[dict[str, Field], datetime | None]:
    """Every field on its own; one that fails or is not ready after TIMEOUT is unverified."""

    found: dict[str, Field] = {}
    began: list[datetime | None] = [None]

    def read() -> None:
        try:
            began[0] = window(now)
        except Exception:  # noqa: BLE001 - as a start that is not known
            logger.warning("Health line: the previous summary could not be located", exc_info=True)
        start = began[0]
        steps = (("kaybolan_mesaj", lambda: lost_messages(now, start)), ("son_rapor", lambda: last_report(now)),
                 ("kurulan_duzeltme", lambda: installs(now, start, log_lines)),
                 ("veri", lambda: freshness(now)))  # last: the only one that waits for the database
        for name, step in steps:
            try:
                found[name] = step()
            except Exception:  # noqa: BLE001 - this field is unverified, the others are not
                logger.warning("Health line: %s could not be read", name, exc_info=True)

    worker = threading.Thread(target=read, name="saglik-satiri", daemon=True)
    worker.start()
    worker.join(TIMEOUT)
    ready = dict(found)  # a late thread changes nothing after this
    if worker.is_alive():
        logger.warning("Health line: not ready after %s s, read: %s", TIMEOUT, ", ".join(ready) or "-")
    return {name: ready.get(name) or unverified(name) for name in LABELS}, began[0]


def colour(fields: dict[str, Field]) -> str:
    return GREEN if all(f.state == GREEN for f in fields.values()) else RED


def save(now: datetime, start: datetime | None, fields: dict[str, Field], line: str) -> None:
    """The robot reads this file; the next summary reads `zaman` as the start of its window."""

    record = {
        "gun": now.date().isoformat(),
        "zaman": now.isoformat(timespec="seconds"),
        "renk": colour(fields),
        "pencere_basi": start.isoformat(timespec="seconds") if start else None,
        "alanlar": {name: {"durum": f.state, "metin": f.text} for name, f in fields.items()},
        "satir": line,
    }
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_name(f"{STATE_FILE.stem}.{os.getpid()}.tmp")
    try:
        tmp.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        os.replace(tmp, STATE_FILE)
    finally:
        tmp.unlink(missing_ok=True)


def insert(text: str, line: str) -> str:
    """The line goes under the summary's title."""

    title, _, rest = text.partition("\n")
    return "\n".join([title, line, rest] if rest else [title, line])


def add(text: str, now: datetime, log_lines: list[str]) -> str:
    """The summary with the health line; STATE_FILE is written first."""

    try:
        fields, start = measure(now, log_lines)
    except Exception:  # noqa: BLE001 - the summary must still go out
        logger.warning("Health line could not be computed", exc_info=True)
        fields, start = {name: unverified(name) for name in LABELS}, None
    body = "Sağlık: " + " · ".join(f.text for f in fields.values())
    line = f"{MARKS[colour(fields)]} {body}"
    try:
        save(now, start, fields, line)
    except Exception:  # noqa: BLE001 - the robot finds no file of today and treats it as red; the line says the same
        logger.warning("Health line could not be written to %s", STATE_FILE.name, exc_info=True)
        line = f"{MARKS[RED]} {body} · kayıt dosyası {UNKNOWN}"
    return insert(text, line)


__all__ = ["GREEN", "RED", "STATE_FILE", "UNKNOWN", "Field", "add", "evening", "freshness", "installs", "last_report",
           "lost_messages", "measure", "window"]
