"""S171 (15.12.2026): the pre-registered K-134 command is pinned in code, with the cash K-134 names.

K-134's data line says "politika faizli nakit (core/backtest/cash.py)"; without --cash the research report counts cash at
0 % (research.py: "faizsiz (%0)"). The owner chose the bot's policy-rate series, after withholding (KARARLAR 28, Z21
question 4). The command in KOSU_PLANI_1812.md is the one pinned here, so it cannot drift before 18.12.
"""

import csv
from datetime import date
from pathlib import Path

from core.backtest import research
from core.backtest.cash import parse_cash_option

ROOT = Path(__file__).resolve().parents[1]


def test_k134_command_carries_policy_cash_and_the_registered_defaults():
    args = research.build_parser().parse_args(list(research.K134_ARGS) + ["--run-date", "2026-12-18 21:30"])
    assert args.cash == "rate:data/cash/policy_rate.csv,tax=data/cash/withholding.csv"
    assert args.start == "2023-08-01" and args.end is None and args.positions == 10
    assert args.universe == "pit"  # point-in-time BIST 100 membership, never today's list
    assert args.exclude_suspects is None and args.price_fixes is None
    assert args.records == "results/history.csv"


def test_k134_cash_series_loads_and_is_not_zero(monkeypatch):
    monkeypatch.chdir(ROOT)
    cash = parse_cash_option(research.CASH_POLICY)
    assert cash is not None  # None would be "faizsiz (%0)"


def _rows(name):
    with open(ROOT / "data" / "cash" / name, encoding="utf-8-sig", newline="") as fh:
        return [r for r in csv.reader(fh) if r and not r[0].startswith("#") and r[0] != "effective_date"]


def test_policy_rate_covers_the_window_without_look_ahead():
    rows = _rows("policy_rate.csv")
    days = [date.fromisoformat(r[0]) for r in rows]
    assert days == sorted(days) and len(days) == len(set(days))  # one rate per effective day, in order
    assert days[0] <= date(2023, 8, 1)  # the window's first session has a rate
    assert all(0 < float(r[1]) < 1 for r in rows)
    assert all(r[2].strip() for r in rows)  # every rate names its source


def test_withholding_is_dated_and_sourced():
    rows = _rows("withholding.csv")
    days = [date.fromisoformat(r[0]) for r in rows]
    assert days == sorted(days) and days[0] <= date(2023, 8, 1)
    assert all(0 <= float(r[1]) < 1 and r[2].strip() for r in rows)
