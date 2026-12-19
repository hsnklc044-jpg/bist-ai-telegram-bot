# Koşu sayfası v2 · tarihli DÜZELTME 1 (merkez, 17.12.2026 akşamı)

Bu dosya `KOSU_SAYFASI_1812_v2.md` (sha256 f6b80da1…) için tarihli bir ektir. v2 sayfasının kendisi değişmez. Koşu günü iki dosya birlikte okunur; çelişkide bu ek geçerlidir.

## Satır 8 · usdtry.csv

**Eski beklenen:** `<WT>/data/macro/usdtry.csv` sha256 = edff1bcd….

**Neden değişiyor:** Canlı bot bu dosyanın sonuna her gün o günün kurunu ekler (core/market/macro.py:13, "each day asked once"). Bu yüzden tüm dosyanın özeti her gün değişir. Örneğin 17.12 provasında f70ddcbd… çıktı.
- 16.12 kopyası ile 17.12 kopyası arasındaki tek fark sona eklenen satırdır: `diff` çıktısı `43a44 > 2026-12-17,51.2131`. Bunu merkez kendisi çalıştırdı. Karşılaştırılan kopyalar `wt-kuru-1712` (edff1bcd) ve `wt-kuru2-1712` (f70ddcbd).
- Ölçüm penceresi en geç 30.10.2026'da biter (load_frames 30.10.2026'da keser, core/backtest/run.py:30–38). Kur yalnız `rates.loc[:gün]` ile okunur, sonraki satır okunmaz.
- usdtry yalnız "dört baz" bilgi satırlarını besler, K-134 kararını etkilemez (KOSU_PLANI_1812:84). O satırlar da yalnız ölçüm penceresinin başı ve sonundaki kuru kullanır (research.py:590–600, macro.four_basis).

**Yeni kontrol (satır 8'in usdtry kısmı):** official.db ve cpi_local.csv için tam dosya özeti aynen kalır (75bb15ac…, 1cd1b63f…). usdtry.csv için üç adım var:

| | Komut | Beklenen |
|---|---|---|
| 8a | `sha256sum <WT>/data/macro/usdtry.csv` | Beklenen değer yok. Tam özet sonuç satırına yazılır. |
| 8b | tablonun altındaki 8b bloğu | `2d415f9182ca7b51a9b198c26aae8030ca7bb9fa765738685baa3f1788634421` |
| 8c | `sha256sum <REF>` ve sonra `diff <REF> <WT>/data/macro/usdtry.csv` | Önce `sha256sum <REF>` tam olarak `edff1bcdf2d5c785a0427e0dc4a5fb27b99f76e816d76206948abcadbe6f9070` vermeli. diff çıkış kodu 1 normaldir; 2 ise DUR. Geçmesi için `43a44` gibi başlık satırları dışında yalnız `>` satırları olmalı (tarihleri 2026-12-16'dan sonra), `<` ya da `---` satırı olmamalı. |

8b bloğu (boru `|` gerçek borudur; tablodan değil buradan kopyalayın):

```bash
awk -F, 'NR>1 && $1<"2026-11-02"' <WT>/data/macro/usdtry.csv | sha256sum
```

**`<REF>`:** 16.12 kopyası (`edff1bcdf2d5c785a0427e0dc4a5fb27b99f76e816d76206948abcadbe6f9070`). Koordinatör bunu bugün `wt-kuru-1712/data/macro/usdtry.csv`'den `/c/Projeler/QuantBIST-araclar/cikti/koordinator/kapi_kanit_1312/usdtry_1612_edff1bcd.csv` yoluna kopyalar. Kopyanın özeti tam olarak `edff1bcdf2d5c785a0427e0dc4a5fb27b99f76e816d76206948abcadbe6f9070` olmalıdır; olmazsa merkeze bildirilir. `wt-kuru-1712` klasörü ölçüm bitene kadar silinmez.

**Karar:**
- 8b ve 8c geçerse satır 8 ✅ olur.
- 8b tutmazsa ya da 8c'de `<` satırı çıkarsa (geçmiş bir satır değişmişse) koşu başlamaz ve merkeze bildirilir. "Ölçülemedi" sayılmaz; tek hak harcanmaz.

**Kapsam:** Bu ek yalnız koşu sayfasının bir kontrol satırını değiştirir. Eşik, ön kayıt ya da K-134 komutu değişmez.
