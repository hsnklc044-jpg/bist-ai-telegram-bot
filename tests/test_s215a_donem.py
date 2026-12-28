"""S215 (a): a /tara heading names the index period its member list belongs to and says when a new period
has begun without its changes. The health reminder watches both membership files (audit S-1), and the
frozen K-64 list is pinned stock by stock (audit S-3)."""

import csv
from datetime import date, datetime

from core.config.bist30 import BIST30_TICKERS
from core.config.paths import DATA_DIR
from core.market import index_period
from core.market.calendar import ISTANBUL
from core.reports import health
from core.screen import universe

HEAD = "effective_date,symbol,action,source\n"


def _file(tmp_path, *rows, name="degisiklik.csv"):
    path = tmp_path / name
    path.write_text(HEAD + "".join(f"{r},kaynak\n" for r in rows), encoding="utf-8")
    return path


def test_heading_names_the_period_of_the_members(tmp_path):
    path = _file(tmp_path, "2026-07-01,AAA,add", "2026-10-01,BBB,add", "2026-10-01,AAA,remove")
    assert universe.label("bist100", date(2026, 12, 31), path) == "BIST 100 (01.10.2026 dönemi üyeliği)"


def test_heading_says_the_new_period_is_not_entered(tmp_path):
    path = _file(tmp_path, "2026-10-01,BBB,add")
    text = universe.label("bist100", date(2027, 1, 4), path)
    assert text == "BIST 100 (01.10.2026 dönemi üyeliği; 01.01.2027 dönemi henüz girilmedi)"


def test_a_change_entered_early_does_not_count_before_its_day(tmp_path):
    path = _file(tmp_path, "2026-10-01,BBB,add", "2027-01-01,CCC,add")
    assert "01.10.2026 dönemi üyeliği)" in universe.label("bist100", date(2026, 12, 31), path)
    assert universe.label("bist100", date(2027, 1, 4), path) == "BIST 100 (01.01.2027 dönemi üyeliği)"


def test_a_change_inside_the_quarter_is_not_a_new_period(tmp_path):
    path = _file(tmp_path, "2026-04-01,AAA,add", "2026-07-20,BBB,add")
    assert "01.04.2026 dönemi üyeliği; 01.07.2026 dönemi henüz girilmedi" in universe.label(
        "bist100", date(2026, 8, 3), path)


def test_a_file_that_starts_with_a_full_list_counts_for_its_quarter(tmp_path):
    path = _file(tmp_path, "2026-11-30,AAA,add", "2026-11-30,BBB,add")
    assert universe.label("bist30", date(2026, 12, 1), path) == "BIST 30 (01.10.2026 dönemi üyeliği)"


def test_a_quarter_without_changes_can_be_recorded(tmp_path):
    from core.market.membership import dynamic_members, load_changes

    path = _file(tmp_path, "2026-11-30,AAA,add", "2027-04-01,DEGISIKLIK-YOK-2027-04,none",
                 "2027-07-01,DEGISIKLIK-YOK-2027-07,none")
    assert universe.label("bist30", date(2027, 7, 5), path) == "BIST 30 (01.07.2027 dönemi üyeliği)"
    for day in (date(2027, 3, 1), date(2027, 4, 1), date(2027, 7, 5)):
        assert dynamic_members(load_changes(path), day) == {"AAA"}


def test_an_unreadable_file_never_claims_a_period(tmp_path):
    assert universe.label("bist100", date(2027, 1, 4), tmp_path / "yok.csv") == "BIST 100 (üyelik dönemi okunamadı)"


def test_other_universes_keep_their_names():
    assert universe.label("izleme", date(2027, 1, 4)) == "izleme listesi"
    assert universe.label("quantbist", date(2027, 1, 4)) == "QuantBIST evreni"


def test_the_scan_heading_uses_the_label():
    from pathlib import Path

    text = (Path(__file__).resolve().parents[1] / "core/screen/command.py").read_text(encoding="utf-8")
    assert "universe.label(q.universe)}" in text  # the day symbols() uses, not the last close
    for source in ("universe.py", "command.py"):
        assert "güncel üyelik" not in (Path(universe.__file__).parent / source).read_text(encoding="utf-8")


def _maintenance(day, last100, last30):
    return health.maintenance_check(datetime(*day, 12, 0, tzinfo=ISTANBUL), last_review=last100, last_review30=last30)


def test_reminder_names_the_bist30_file_too():
    check = _maintenance((2027, 4, 2), date(2027, 4, 1), date(2027, 1, 1))
    assert check.state == health.WARN
    assert "BIST 30 01.04.2027" in check.text and "data/bist30_uyelik.csv" in check.text
    assert "bist100_changes.csv" not in check.text


def test_reminder_never_asks_to_edit_the_fixed_universe():
    check = _maintenance((2027, 1, 4), date(2026, 10, 1), date(2027, 1, 1))
    assert check.state == health.WARN and "bist100_changes.csv" in check.text
    assert "ve universe.csv" not in check.text and "bist30_uyelik.csv" not in check.text


def test_reminder_is_unknown_when_a_file_cannot_be_read(tmp_path):
    assert index_period.last_period(tmp_path / "yok.csv") is None
    check = _maintenance((2026, 11, 10), date(2026, 10, 1), False)
    assert check.state == health.UNKNOWN and "bist30_uyelik.csv" in check.text


def test_the_frozen_list_is_pinned_stock_by_stock():
    frozen = ("AKBNK ALARK ARCLK ASELS ASTOR BIMAS BRSAN EKGYO ENKAI EREGL FROTO GARAN HEKTS ISCTR KCHOL KONTR TRALT "
              "KRDMD MGROS ODAS PETKM PGSUS SAHOL SASA SISE TAVHL TCELL THYAO TOASO TUPRS").split()
    assert BIST30_TICKERS == [f"{c}.IS" for c in frozen]
    with open(DATA_DIR / "bist30.csv", encoding="utf-8") as fh:
        assert [r["symbol"] for r in csv.DictReader(fh)] == frozen


def test_the_frozen_list_no_longer_asks_for_updates():
    import core.config.bist30 as module

    assert "update both" not in module.__doc__ and "never" in module.__doc__


def test_an_unreadable_file_does_not_hide_the_other_warnings():
    check = _maintenance((2027, 8, 10), date(2027, 4, 1), False)
    assert check.state == health.WARN
    for text in ("bist30_uyelik.csv okunamadı", "BIST 100 01.07.2027", "Python 3.11"):
        assert text in check.text


def test_the_measured_universe_is_pinned():
    """The five views' forward measurement runs on this fixed list (K-156 (2)): an index change must not touch it."""

    import hashlib

    with open(DATA_DIR / "universe.csv", encoding="utf-8-sig", newline="") as fh:
        codes = [r["symbol"].strip() for r in csv.DictReader(fh)]
    assert (len(codes), hashlib.sha256("\n".join(codes).encode()).hexdigest()[:16]) == (117, "bd0f38bfcaf190d4")


def test_the_guides_do_not_ask_to_edit_the_measured_universe():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    row = next(x for x in (root / "docs/MAINTENANCE.md").read_text(encoding="utf-8").splitlines() if "dönem değişiklikleri" in x)
    assert "data/bist100_changes.csv" in row and "data/bist30_uyelik.csv" in row
    assert "`data/universe.csv` değiştirilmez (K-156)" in row and "universe.csv` güncelleme" not in row
    assert "satır ekleyerek" not in (root / "README.md").read_text(encoding="utf-8")
    assert "Add rows" not in (root / "core/market/universe.py").read_text(encoding="utf-8")


def test_the_bist100_file_holds_only_real_changes():
    """ever_members() feeds every code of this file to the research universe, so it may not hold a "none" row."""

    with open(DATA_DIR / "bist100_changes.csv", encoding="utf-8-sig", newline="") as fh:
        assert {r["action"] for r in csv.DictReader(fh)} == {"add", "remove"}
