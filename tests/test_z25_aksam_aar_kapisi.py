"""
QuantBIST
Z25 (K-141): akşam tekrarında AAR kapısı ve deneme günü kılavuzda zorunlu adımdır ve karar defterinde kayıtlıdır.
Tekrar eden hata: 25.11, 27.11 ve 01.12 akşam tekrarlarında AAR bölümü yazılmadan gün sonu sinyali verildi (S45, S85).
S92 (merkezin ikinci gözü, 02.12): eski testler yalnız sözcüklere bakıyordu; ters çevrilmiş kural da geçiyordu.
Bu testler kuralın yönünü ve sırasını, kapının okuduğu dosyayı ve biçimi, K-122 uyumunu denetler.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".claude" / "skills" / "aksam-tekrari" / "SKILL.md"
DECISIONS = ROOT / "docs" / "DECISIONS.md"
TASLAK = re.compile(r"cikti[\\/]DERS_DEFTERI_TASLAK_1911\.md")  # kapının okuduğu taslak (araçlar klasöründe)
BASLIK = "## GG.AA.YYYY akşam tekrarı"
CIKIS_KURALI = "Çıkış kodu 0 değilse sinyal yazılmaz"
BIRINCI_GUN = "1. gün, K-141'in canlıya girdiği günden sonraki ilk akşam tekrarıdır"
K122_SOZLERI = "Devam / Düzelt / Geri al"

AAR_SORU = {1: ("olmalı",), 2: ("oldu",), 3: ("neden",), 4: ("sürdür", "iyileştir")}


def aar_eksik(metin: str, gun: date) -> list[str]:
    """Araçlardaki `sistem_kontrol.aar_eksik` kuralının (scripts/sistem_kontrol.py) 05.12.2026 hâlinin kopyasıdır.

    Kapı depoda değildir, CI onu göremez; kural bu yüzden burada kopyalanır. Kapı değişirse kopya da değişir.
    O günün "## GG.AA.YYYY akşam tekrarı" satırından sonraki "## " satırına kadar her soru için bir satır aranır:
    "k. " ile başlar, ilk 40 karakterinde soru sözcüğü geçer, iki noktadan sonra boş olmayan cevabı vardır.
    """
    bas = f"## {gun:%d.%m.%Y} akşam tekrarı"
    satirlar = metin.splitlines()
    i = next((i for i, s in enumerate(satirlar) if s.startswith(bas)), None)
    if i is None:
        return [f"{gun:%d.%m.%Y} akşam tekrarı bölümü yok"]
    bolum = []
    for s in satirlar[i + 1:]:
        if s.startswith("## "):
            break
        bolum.append(s)

    def dolu(k: int) -> bool:
        return any(s.startswith(f"{k}. ")
                   and any(w in s[:40].replace("İ", "i").replace("I", "ı").lower() for w in AAR_SORU[k])
                   and s.partition(":")[2].strip() for s in bolum)

    yok = [str(k) for k in range(1, 5) if not dolu(k)]
    return [f"{gun:%d.%m.%Y} AAR sorusu yok: {', '.join(yok)}"] if yok else []


def _adim(no: int) -> str:
    """Kılavuzun bir adımı: "**no. " satırından sonraki adıma ya da bölüme kadar; ``` bloğundaki satır sınır değildir."""
    satirlar = SKILL.read_text(encoding="utf-8").splitlines()
    bas = next((i for i, s in enumerate(satirlar) if s.startswith(f"**{no}. ")), None)
    assert bas is not None, f"kılavuzda adım {no} yok"
    out, cit = [satirlar[bas]], False
    for s in satirlar[bas + 1:]:
        if s.startswith("```"):
            cit = not cit
        elif not cit and (re.match(r"\*\*\d+\. ", s) or s.startswith("## ")):
            break
        out.append(s)
    return "\n".join(out)


def _maddeler(metin: str) -> list[str]:
    return [s for s in metin.splitlines() if s.startswith("- ")]


def _ornek_bolum() -> list[str]:
    """Adım 5'teki örnek bölüm: ``` çitleri arasındaki satırlar."""
    m = re.search(r"^```[^\n]*\n(.*?)\n```", _adim(5), re.MULTILINE | re.DOTALL)
    assert m, "adım 5'te örnek bölüm (``` bloğu) yok"
    return m.group(1).splitlines()


def _karar(no: int) -> str:
    """Karar defterindeki bir K kaydı: "**K-no. " satırından sonraki kayda ya da tarih başlığına kadar."""
    text = DECISIONS.read_text(encoding="utf-8")
    m = re.search(rf"^\*\*K-{no}\. .*?(?=\n## |\n\*\*K-\d+\. |\Z)", text, re.MULTILINE | re.DOTALL)
    assert m, f"K-{no} karar defterinde yok"
    return m.group(0)


def _k141() -> str:
    return _karar(141)


def test_aar_kapisi_sinyalden_once():
    """(b) Kapı adım 12'nin ilk maddesidir, sinyal maddesinden önce gelir; sinyal rapor_ekle ile yazılır."""
    adim = _adim(12)
    maddeler = _maddeler(adim)
    kapi = [i for i, s in enumerate(maddeler) if "sistem_kontrol.py --aar" in s]
    sinyal = [i for i, s in enumerate(maddeler) if s.startswith("- Gün sonu sinyalini")]
    assert kapi and kapi[0] == 0, "AAR kapısı adım 12'nin ilk maddesi değil"
    assert sinyal and kapi[0] < sinyal[0], "AAR kapısı sinyalden sonra geliyor"
    assert "sinyalden önce" in maddeler[0] and "sinyalden sonra" not in adim
    assert "rapor_ekle" in maddeler[0], "sinyalin rapor_ekle ile yazıldığı (AAR'sız sinyali reddeder) yazılmamış"


def test_cikis_kodu_0_degilse_sinyal_yazilmaz():
    """(a, c) Çıkış kodu 0 değilse sinyal yazılmaz; bölüm yazılır ya da düzeltilir, komut yeniden çalıştırılır."""
    kapi = _maddeler(_adim(12))[0]
    assert CIKIS_KURALI in kapi, "çıkış kodu kuralı yok"
    assert "yeniden çalıştırılır" in kapi
    assert not re.search(r"sinyal\s+yazılır", _adim(12), re.IGNORECASE), "kural ters çevrilmiş"


def test_kapinin_okudugu_taslak_ve_baslik():
    """(d) Adım 5 ve 12 kapının okuduğu araçlar taslağını anar; örnek bölüm kapının aradığı başlıkla başlar.
    Kalıcı docs/DERS_DEFTERI.md'ye bulgular ayrı dalla aktarılır (adım 11)."""
    adim5 = _adim(5)
    assert TASLAK.search(adim5.split("```", 1)[0]), "adım 5 bölümün yazıldığı taslağı anmıyor"
    assert TASLAK.search(_maddeler(_adim(12))[0]), "adım 12 kapının okuduğu taslağı anmıyor"
    assert _ornek_bolum()[0] == BASLIK, "örnek bölümün başlığı kapının aradığı biçimde değil"
    kalici = [s for s in adim5.splitlines() if "docs/DERS_DEFTERI.md" in s]
    assert kalici and all("adım 11" in s for s in kalici), "kalıcı defter ayrı dalla (adım 11) beslenmiyor"


def test_ornek_bolum_kapinin_kuralindan_gecer():
    """(e) Adım 5'teki örnek, tarih yazılınca kapının kuralından geçer; adım 2 cevapları bu biçime gönderir."""
    gun = date(2026, 12, 5)
    metin = "\n".join(_ornek_bolum()).replace("GG.AA.YYYY", f"{gun:%d.%m.%Y}")
    assert aar_eksik(metin, gun) == []
    assert "adım 5" in _adim(2)


def test_kural_kopyasi_eksigi_yakalar():
    """Kopya gevşemesin: iki noktasız, soru sözcüksüz ya da cevapsız satır ve başka başlık eksik sayılır."""
    gun = date(2026, 12, 5)
    tam = ["## 05.12.2026 akşam tekrarı", "1. Ne olmalıydı: a", "2. Ne oldu: b", "3. Fark neden: c", "4. Sürdür: d"]

    def eksik(i: int | None = None, satir: str = "") -> list[str]:
        metin = list(tam)
        if i is not None:
            metin[i] = satir
        return aar_eksik("\n".join(metin), gun)

    yok = "05.12.2026 AAR sorusu yok: "
    assert eksik() == []
    assert eksik(1, "1. NE OLMALIYDI: a") == [] and eksik(4, "4. İYİLEŞTİR: d") == []
    assert eksik(1, "1. Ne olmalıydı? a") == [yok + "1"]  # S92: iki nokta yok
    assert eksik(3, "3. Fark: c") == [yok + "3"]
    assert eksik(2, "2. Ne oldu:  ") == [yok + "2"]
    assert eksik(4, "4. " + "x" * 40 + " sürdür: d") == [yok + "4"]
    assert eksik(2, "## 2. Ne oldu: b") == [yok + "2, 3, 4"]
    assert eksik(0, "## 05.12.2026 Akşam tekrarı") == ["05.12.2026 akşam tekrarı bölümü yok"]
    assert eksik(0, "### 05.12.2026 akşam tekrarı") == ["05.12.2026 akşam tekrarı bölümü yok"]


def test_deneme_gunu_satiri_ve_k122_sayimi():
    """(f, g) Adım 12 deneme satırını ister; 1. gün, K-141'in canlıya girdiği günden sonraki ilk akşam tekrarıdır;
    deneme sonunda karar K-122'nin sözcükleriyle verilir."""
    bildir = _adim(12)
    assert "akşam tekrarı deneme n/7" in bildir and "K-141" in bildir
    assert BIRINCI_GUN in bildir, "1. gün kuralı adım 12'de yok"
    assert K122_SOZLERI in bildir
    assert "kurulduğu günden" not in bildir
    assert not re.search(r"değiştir ya da bırak", bildir, re.IGNORECASE)


def test_k141_k122_ile_uyumlu():
    """(f, g) K-141 değiştirdiği K-122'yi anar; deneme sayımı ve karar sözcükleri K-122'ninkidir."""
    k = _k141()
    assert "K-122" in k, "K-141 K-122'yi anmıyor"
    assert K122_SOZLERI in _karar(122), "karar sözcükleri K-122'deki değil"
    assert K122_SOZLERI in k
    assert not re.search(r"değiştir ya da bırak", k, re.IGNORECASE)
    assert BIRINCI_GUN in k, "1. gün kuralı K-141'de yok"


def test_k141_kapi_ve_deneme_denetimi_durust():
    """(a, c, d) K-141 kapının dosyasını, başlığını ve çıkış kodu kuralını yazar. S92 (2): AAR bölümü bugün
    mekaniktir (rapor_ekle, S85); deneme satırı sistem_kontrol --aar denetimi gelmeden mekanik değildir ve
    K-141 o denetim olmadan kurulmaz."""
    k = _k141()
    assert TASLAK.search(k) and BASLIK in k
    assert CIKIS_KURALI in k
    assert "rapor_ekle" in k and "S85" in k
    assert "K-141 o denetim olmadan kurulmaz" in k


def test_k141_karar_defterinde_en_ustte():
    text = DECISIONS.read_text(encoding="utf-8")
    m = re.search(r"^\*\*K-141\. (.+)$", text, re.MULTILINE)
    assert m, "K-141 karar defterinde yok"
    assert "Z25" in m.group(1) and "akşam tekrarı" in m.group(1)
    assert text.index("**K-141.") < text.index("**K-140."), "en yeni kayıt en üstte olmalı"
