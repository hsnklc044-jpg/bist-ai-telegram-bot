"""
QuantBIST
Which index period (quarter) a membership change file has reached. Borsa İstanbul reviews its indices every
quarter; a review takes effect on the quarter's first session (e.g. 2027-01-04), so changes dated in the first
week of Jan/Apr/Jul/Oct count as that quarter's review. A file that starts with a full list (data/bist30_uyelik.csv,
30.11.2026) counts for the quarter of its first day. A BIST 30 quarter without any change is recorded with one
row whose action is "none" and whose symbol is its own, e.g. 2027-04-01,DEGISIKLIK-YOK-2027-04,none,<source>.
Only data/bist30_uyelik.csv may hold such a row: every code of data/bist100_changes.csv enters the research
universe (membership.ever_members).
"""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path


def quarter_start(day: date) -> date:
    return date(day.year, (day.month - 1) // 3 * 3 + 1, 1)


def last_period(path: Path | str, on: date | None = None) -> date | None:
    """First day of the latest recorded period, only from changes in effect on `on` when it is given;
    None when the file cannot be read or holds no period yet."""

    try:
        with open(path, encoding="utf-8-sig", newline="") as fh:
            days = [date.fromisoformat(r["effective_date"]) for r in csv.DictReader(fh)]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if not days:
        return None
    first = min(days)
    periods = [quarter_start(d) for d in days
               if (d == first or (d.month in (1, 4, 7, 10) and d.day <= 7)) and (on is None or d <= on)]
    return max(periods) if periods else None


__all__ = ["last_period", "quarter_start"]
