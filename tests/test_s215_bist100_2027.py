"""S215: the first quarter 2027 BIST 100 change (announcement 15665 of 19.12.2026)."""

from datetime import date

from core.market.membership import check_sizes, load_changes, load_stable, members_on

ADDED = {"ARDYZ", "ATATP", "GSRAY", "ORZAX", "RYGYO", "SARKY", "SKBNK", "SMRTG", "YEOTK"}
REMOVED = {"AKCNS", "ASTOR", "BTCIM", "ECZYT", "EGEEN", "ISDMR", "KATMR", "OTKAR", "VESTL"}


def test_members_change_on_2027_01_01():
    before, after = members_on(date(2026, 12, 31)), members_on(date(2027, 1, 1))
    assert after - before == ADDED
    assert before - after == REMOVED
    assert len(before) == len(after) == 100


def test_every_change_date_still_has_100():
    assert set(check_sizes(load_changes(), load_stable()).values()) == {100}
