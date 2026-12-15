"""Z21 question 1 (KARARLAR 28, owner 14.12.2026: "Hepsi önerildiği gibi"): the four /tara templates whose results were
seen (K-116 EK) are added to the registered trials, so DSR's N is 14 + 4 = 18 (merkez 15.12.2026, item 2).

Without them the corrected DSR line would count N four short and come out looser than the owner chose.
"""

from core.research import kayitli_denemeler as kd

SABLONLAR = ("tara-zirveye-yakin", "tara-goreli-guc-ust", "tara-dusuk-oynaklik", "tara-asiri-satim")


def test_n_is_eighteen_with_the_four_tara_templates():
    listed = kd.read()
    assert kd.KAYITLI_N == 18
    assert len(listed.trials) == 18
    deneyler = [t.name for t in listed.trials]
    for s in SABLONLAR:
        assert s in deneyler, s
    assert listed.head.startswith("36:")  # 18 records and 18 counted runs
