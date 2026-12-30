"""
QuantBIST
One source for the two install rules shared by the release gate and the updater (KUSURLAR S140).

    scripts/surum_kapisi.py  asks the hours before it merges and writes the approval record
    scripts/guncelle.py      asks the hours again and installs only a commit with that record

1. Hours: no install in the session, while the daily report runs, or in the updater's last run of the day.
2. Approval: cikti/kapi_onay.jsonl in the tools folder, one JSON line per event, only appended:
   {"zaman", "sha" (40 characters), "durum": "onay" | "iptal", "yol": "birlestir" | "onay-yaz", "not"}.
   The last line of a SHA decides. A push from another machine or a cloud session cannot write this file, so a
   commit that did not pass the gate on this PC has no line. Everything unreadable means "not approved".

Standard library only, no project import: a broken release must not break the updater. A change here changes the
updater, so the file is on the gate's ALONE list.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

UPDATER_FIRST, UPDATER_LAST = 7, 23  # "QuantBIST Guncelle": 07:40 then hourly for 16 hours
SESSION = (9 * 60 + 40, 18 * 60 + 15)  # minutes of the day, both ends closed
REPORT = (18, 20)  # hours: 18:00-19:59, the daily report

APPROVED, CANCELLED = "onay", "iptal"


def report_window(now: datetime) -> bool:
    """18:00–19:59, every day: the daily report runs; the bot is not restarted under it."""

    return REPORT[0] <= now.hour < REPORT[1]


def hours_ok(at: datetime, session_day: bool) -> tuple[bool, str]:
    """The session and, on a session day, the report window; without the last run's rule (window_ok)."""

    if not session_day:
        return True, f"{at:%a %d.%m %H:%M} seans günü değil, pencere açık"
    m = at.hour * 60 + at.minute
    if SESSION[0] <= m <= SESSION[1]:
        return False, f"{at:%a %d.%m %H:%M} seans saatinde (09:40–18:15)"
    if REPORT[0] * 60 <= m <= REPORT[1] * 60:
        return False, f"{at:%a %d.%m %H:%M} rapor penceresinde (18:00–20:00)"
    return True, f"{at:%a %d.%m %H:%M} seans ve rapor penceresi dışında"


def window_ok(at: datetime, session_day: bool) -> tuple[bool, str]:
    """Whether an updater run at `at` may install."""

    if at.hour == UPDATER_LAST:  # S207: every day (KARARLAR 27a (1)); the day end must see a healthy install
        return False, f"{at:%a %d.%m %H:%M} kullanılmaz; akşamın son kurulumu 22:40"
    return hours_ok(at, session_day)


def approval_record(output: Path) -> Path:
    """`output`: the tools folder's cikti/."""

    return output / "kapi_onay.jsonl"


def write_approval(path: Path, sha: str, state: str, how: str, note: str = "") -> None:
    """Append one line; OSError is the caller's (the gate does not push without a record)."""

    entry = {"zaman": f"{datetime.now():%Y-%m-%d %H:%M:%S}", "sha": sha, "durum": state, "yol": how, "not": note}
    torn = path.exists() and not path.read_bytes().endswith(b"\n") and path.stat().st_size > 0
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(("\n" if torn else "") + json.dumps(entry, ensure_ascii=False) + "\n")


def approved(path: Path, sha: str) -> bool:
    """The gate approved exactly this commit and did not cancel it; no file or no readable line: False."""

    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()  # one broken line never hides the rest
    except OSError:
        return False
    state = None
    for line in lines:
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict) and entry.get("sha") == sha:
            state = entry.get("durum")
    return state == APPROVED
