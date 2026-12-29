"""S215: the first quarter 2027 BIST 100 change (announcement 15665 of 19.12.2026)."""

from datetime import date

from core.market.membership import (
    check_sizes,
    dynamic_members,
    load_changes,
    load_stable,
    members_on,
)
from core.screen.universe import BIST30_FILE, BIST30_SIZE, label

ADDED = {"ARDYZ", "ATATP", "GSRAY", "ORZAX", "RYGYO", "SARKY", "SKBNK", "SMRTG", "YEOTK"}
REMOVED = {"AKCNS", "ASTOR", "BTCIM", "ECZYT", "EGEEN", "ISDMR", "KATMR", "OTKAR", "VESTL"}


def test_members_change_on_2027_01_01():
    before, after = members_on(date(2026, 12, 31)), members_on(date(2027, 1, 1))
    assert after - before == ADDED
    assert before - after == REMOVED
    assert len(before) == len(after) == 100


def test_every_change_date_still_has_100():
    assert set(check_sizes(load_changes(), load_stable()).values()) == {100}


def test_every_bist30_change_date_has_30():
    # audit E-4: symbols() refuses a BIST 30 list that is not 30 long, so a wrong row must fail here, not on its day
    events = load_changes(BIST30_FILE)
    days = sorted({day for rows in events.values() for day, _ in rows})
    assert date(2027, 1, 1) in days
    assert {day: len(dynamic_members(events, day)) for day in days} == dict.fromkeys(days, BIST30_SIZE)


def test_the_heading_no_longer_says_the_january_period_is_missing():
    assert label("bist100", date(2026, 12, 31)) == "BIST 100 (01.10.2026 dönemi üyeliği)"
    assert label("bist100", date(2027, 1, 4)) == "BIST 100 (01.01.2027 dönemi üyeliği)"
