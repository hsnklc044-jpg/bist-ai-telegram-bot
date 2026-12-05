"""
QuantBIST
K8 çürütmesi 3.1 (merkez, 05.12.2026): BIST100 üyelik denetimi (membership.check_sizes) gerçek
dosyalarda kendiliğinden çalışmıyordu; testler sentetik veri kullanıyordu. 18.12'nin pit evreni bu iki
izlenen dosyaya dayanır: data/bist100_changes.csv ve data/bist100_stable.csv.
Bu test o dosyaları salt okunur denetler: 2022-01-03'te ve her değişim gününde tam 100 üye, her satırda
kaynak dolu, sabit hisse hiçbir değişim satırında yok. Bozma denetimi: bir satırı silinmiş ya da kaynağı
boşaltılmış kopya yakalanır.
"""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

import pytest

from core.market import membership as m

ROOT = Path(__file__).resolve().parents[1]
CHANGES = ROOT / "data" / "bist100_changes.csv"
STABLE = ROOT / "data" / "bist100_stable.csv"
START = date(2022, 1, 3)


def _rows(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _sorunlar(changes: Path, stable: Path) -> list[str]:
    """Dosya çiftindeki sorunlar; boş liste temiz demektir."""
    out = [f"{p.name}: kaynaksız satır {r}" for p in (changes, stable) for r in _rows(p)
           if not (r.get("source") or "").strip()]
    try:
        events = m.load_changes(changes)
    except m.MembershipError as exc:  # kaynaksız ya da art arda aynı işlem
        return [*out, f"{changes.name}: {exc}"]
    sabit = m.load_stable(stable)
    if len(sabit) != len(_rows(stable)):
        out.append(f"{stable.name}: yinelenen hisse")
    if sabit & set(events):
        out.append(f"değişim satırı olan sabit hisse: {sorted(sabit & set(events))}")
    sizes = m.check_sizes(events, sabit, START)
    out += [f"{d}: {n} üye" for d, n in sizes.items() if n != m.INDEX_SIZE]
    return out


def _kopya(tmp_path: Path, path: Path, sil: int | None = None, bosalt: int | None = None) -> Path:
    """path'in kopyası; sil: o veri satırı çıkar, bosalt: o satırın kaynağı boşalır."""
    rows = _rows(path)
    if bosalt is not None:
        rows[bosalt]["source"] = ""
    if sil is not None:
        del rows[sil]
    dst = tmp_path / path.name
    with open(dst, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(_rows(path)[0]))
        w.writeheader()
        w.writerows(rows)
    return dst


def test_gercek_dosyalar_her_degisim_gununde_100_uye():
    assert _sorunlar(CHANGES, STABLE) == []
    events = m.load_changes(CHANGES)
    sizes = m.check_sizes(events, m.load_stable(STABLE), START)
    degisim = {d for ev in events.values() for d, _ in ev}
    assert START in sizes and degisim <= set(sizes)
    assert len(degisim) >= 10, "değişim günü beklenenden az: dosya kesilmiş olabilir"
    assert set(sizes.values()) == {m.INDEX_SIZE}


def test_gercek_dosyalarda_her_satirin_kaynagi_dolu():
    for path in (CHANGES, STABLE):
        rows = _rows(path)
        assert rows, f"{path.name} boş"
        assert all((r.get("source") or "").strip() for r in rows), path.name


@pytest.mark.parametrize("path", [CHANGES, STABLE], ids=["changes", "stable"])
@pytest.mark.parametrize("konum", ["ilk", "orta", "son"])
def test_bozma_bir_satiri_silinmis_kopya_yakalanir(tmp_path, path, konum):
    n = len(_rows(path))
    sil = {"ilk": 0, "orta": n // 2, "son": n - 1}[konum]
    kopya = _kopya(tmp_path, path, sil=sil)
    changes, stable = (kopya, STABLE) if path == CHANGES else (CHANGES, kopya)
    assert _sorunlar(changes, stable), f"{path.name} satır {sil} silindi ama yakalanmadı"


@pytest.mark.parametrize("path", [CHANGES, STABLE], ids=["changes", "stable"])
def test_bozma_kaynagi_bos_kopya_yakalanir(tmp_path, path):
    kopya = _kopya(tmp_path, path, bosalt=len(_rows(path)) // 2)
    changes, stable = (kopya, STABLE) if path == CHANGES else (CHANGES, kopya)
    assert _sorunlar(changes, stable)
