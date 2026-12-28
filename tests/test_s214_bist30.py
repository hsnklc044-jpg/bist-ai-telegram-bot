"""S214: the fixed 30-share list (K-64) must not be shown as "BIST 30"; /tara evren=bist30 scans the
index members of the day (official flag of 30.11.2026 and announcement 15665)."""

from datetime import date

import pytest

from core.config.bist30 import BIST30_TICKERS
from core.screen import universe
from core.screen.language import ScreenError

# official_prices.bist30 = 1 on 30.11.2026
MEMBERS_2026_11_30 = (
    "AEFES AKBNK ASELS ASTOR BIMAS EKGYO ENKAI EREGL FROTO GARAN GUBRF ISCTR KCHOL KRDMD MGROS "
    "PETKM PGSUS SAHOL SASA SISE TAVHL TCELL THYAO TOASO TRALT TRMET TTKOM TUPRS VAKBN YKBNK"
).split()


def test_bist30_is_the_membership_of_the_day():
    got = universe.symbols("bist30", today=date(2026, 12, 31))
    assert got == sorted(f"{c}.IS" for c in MEMBERS_2026_11_30)


def test_bist30_first_quarter_2027_change():
    got = universe.symbols("bist30", today=date(2027, 1, 1))
    assert len(got) == 30
    assert "HALKB.IS" in got
    assert "ASTOR.IS" not in got


def test_bist30_refuses_a_day_before_the_record():
    with pytest.raises(ScreenError):
        universe.symbols("bist30", today=date(2026, 11, 1))


def test_bist30_refuses_a_list_that_is_not_thirty(tmp_path):
    path = tmp_path / "uyelik.csv"
    path.write_text("effective_date,symbol,action,source\n2026-11-30,THYAO,add,x\n", encoding="utf-8")
    with pytest.raises(ScreenError):
        universe.symbols("bist30", bist30_path=path, today=date(2026, 12, 1))


def test_fixed_list_is_unchanged():
    assert len(BIST30_TICKERS) == 30
    assert "ALARK.IS" in BIST30_TICKERS  # K-64/K-68 and /tara ai keep the owner's list


def test_fixed_list_is_not_called_bist30_in_user_texts():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for name in ("bot/start.py", "bot/reports.py", "core/screen/ai.py", "core/analytics/card_study.py"):
        lines = (root / name).read_text(encoding="utf-8").splitlines()
        shown = [ln for ln in lines if "BIST 30" in ln and ('"' in ln and not ln.lstrip().startswith(('#', '"""'))
                                                          or ln.startswith("/tara ai"))]
        assert not shown, f"{name}: {shown}"
    assert "K-64 listesi (30 hisse)" in (root / "bot/start.py").read_text(encoding="utf-8")
