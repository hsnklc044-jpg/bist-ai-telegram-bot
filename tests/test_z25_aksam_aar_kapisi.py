"""
QuantBIST
Z25 (K-141): akşam tekrarında AAR kapısı ve deneme günü kılavuzda zorunlu adımdır ve karar defterinde kayıtlıdır.
Tekrar eden hata: 25.11, 27.11 ve 01.12 akşam tekrarlarında AAR bölümü yazılmadan gün sonu sinyali verildi (S45, S85).
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".claude" / "skills" / "aksam-tekrari" / "SKILL.md"
DECISIONS = ROOT / "docs" / "DECISIONS.md"


def _bildir() -> str:
    return SKILL.read_text(encoding="utf-8").split("**12. Bildir.**", 1)[1].split("## ", 1)[0]


def test_aar_kapisi_sinyalden_once():
    bildir = _bildir()
    assert "sistem_kontrol.py --aar" in bildir, "AAR kapısı komutu kılavuzda yok"
    assert bildir.index("sistem_kontrol.py --aar") < bildir.index("GÜN SONU HAZIR"), "AAR kapısı sinyalden sonra geliyor"
    assert "rapor_ekle" in bildir, "sinyalin rapor_ekle ile yazıldığı (AAR'sız sinyali reddeder) yazılmamış"


def test_deneme_gunu_satiri_zorunlu():
    bildir = _bildir()
    assert "akşam tekrarı deneme n/7" in bildir
    assert "K-141" in bildir


def test_k141_karar_defterinde_en_ustte():
    text = DECISIONS.read_text(encoding="utf-8")
    m = re.search(r"^\*\*K-141\. (.+)$", text, re.MULTILINE)
    assert m, "K-141 karar defterinde yok"
    assert "Z25" in m.group(1) and "akşam tekrarı" in m.group(1)
    assert text.index("**K-141.") < text.index("**K-140."), "en yeni kayıt en üstte olmalı"
