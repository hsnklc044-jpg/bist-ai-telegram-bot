"""
QuantBIST
S133: OPERATIONS §0 is "the one table of hours". Every fixed daily time of the bot's scheduler must have a
row there that names the constant and carries its time (the 19:15 prediction-ledger job had none).
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _hours_table() -> list[str]:
    lines = (ROOT / "docs" / "OPERATIONS.md").read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("## 0. "))
    end = next(i for i in range(start + 1, len(lines)) if lines[i].startswith(("## ", "### ")))
    return [line for line in lines[start:end] if line.startswith("|")]


def test_every_scheduler_time_has_its_row():
    source = (ROOT / "bot" / "scheduler.py").read_text(encoding="utf-8")
    times = re.findall(r"^(\w+_AT) = time\((\d+), (\d+)", source, re.MULTILINE)
    assert times
    rows = _hours_table()
    missing = [
        name
        for name, hour, minute in times
        if not any(f"`{name}`" in row and f"{int(hour):02d}:{int(minute):02d}" in row for row in rows)
    ]
    assert missing == []
