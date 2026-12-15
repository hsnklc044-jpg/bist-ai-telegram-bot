# Kayıtlı denemeler (DSR'nin N'si)

Düzeltilmiş DSR'de N = kayıtlı deneme + ızgara (K-137, denetim B-034). Bu tablo "kayıtlı deneme"lerin listesidir: Grup B için N = 14 (K-93 (4), K-133 (5)), 15.12.2026'dan beri 18 (aşağıdaki '14 + 4 = 18'). Kod bu dosyayı okur (`core/research/kayitli_denemeler.py`, `KAYITLI_N = 18`); satır sayısı 18 değilse N hesaplanmaz. Liste ölçümden önce yazıldı (merkez kararı S103, 03.12.2026). Bir satır ancak ölçümden önce yazılan yeni bir DECISIONS kaydıyla değişir; aynı commit'te `KAYITLI_N` ve aşağıdaki baş özeti de değişir.

**13 ile 14:** RESEARCH_LOG'un 13 kuralı (6 ana tablo + 4 aday kural + Aşama 3'ün 3 hipotezi) ile K-93 (4)'ün 14'ü (9 önceki kural + 5 canlı görünüm) ayrı sayımlardır: K-93'ün 9'u 6 ana tablo ile Aşama 3'ün 3'üdür (MATURITY S5: "6 eski + Aşama 3'ün 3'ü"), 4 aday kural (weekly_trend, breakout, dryup_breakout, grouped_score) ona girmemiş, 5 canlı görünüm girmiştir: 13 − 4 + 5 = 14.

Yeniden ölçümler (Grup B, K-133 (5)) bu listeye girmez ve N'yi artırmaz: deney kaydına yeniden ölçüm işaretiyle yazılır (`experiments.register(..., remeasurement=True)`), RESEARCH_LOG'a "yeniden ölçüm" olarak.

**14 + 4 = 18 (15.12.2026):** sahibin Z21 1. cevabıyla (KARARLAR 28, "Hepsi önerildiği gibi") sonuçları görülmüş dört /tara şablonu (K-116 EK) kayıtlı denemelere eklendi; N = 18, ölçümden ve sonuç görülmeden önce.

Liste tarihi: 2026-12-15

| # | deney | kural | grup | tarih | kaynak |
|---|---|---|---|---|---|
| 1 | ana-bot-sinyali | Bot sinyali | ana tablo | 2026-10-26 | RESEARCH_LOG 26.10.2026 "Araştırma tablosu, geçmiş BIST 100 üyeliğiyle" (Actions 40319864774) |
| 2 | ana-bot-sinyali-rejim | Bot sinyali + rejim filtresi | ana tablo | 2026-10-26 | RESEARCH_LOG 26.10.2026, aynı tablo |
| 3 | ana-trend | Trend kuralı | ana tablo | 2026-10-26 | RESEARCH_LOG 26.10.2026, aynı tablo |
| 4 | ana-momentum-6ay | Momentum 6 ay, en iyi 10 | ana tablo | 2026-10-26 | RESEARCH_LOG 26.10.2026, aynı tablo |
| 5 | ana-momentum-6ay-rejim | Momentum 6 ay, en iyi 10 + rejim | ana tablo | 2026-10-26 | RESEARCH_LOG 26.10.2026, aynı tablo |
| 6 | ana-momentum-walk-forward | Momentum walk-forward (18 ayarlık ızgara N'ye ayrıca eklenir) | ana tablo | 2026-10-26 | RESEARCH_LOG 26.10.2026, aynı tablo |
| 7 | a3-h1-dusuk-oynaklik | A3-H1 Düşük oynaklık | Aşama 3 | 2026-10-27 | RESEARCH_LOG "Aşama 3 – H1 ilk sonuç: RED" (Actions 40464071625) |
| 8 | a3-h2-endeks-trendi | A3-H2 Endeks trendi | Aşama 3 | 2026-10-27 | RESEARCH_LOG "Aşama 3 – H2 ve H3 ilk sonuç: RED" (Actions 40488966701) |
| 9 | a3-h3-ay-donumu | A3-H3 Ay dönümü | Aşama 3 | 2026-10-27 | RESEARCH_LOG "Aşama 3 – H2 ve H3 ilk sonuç: RED" (Actions 40488966701) |
| 10 | canli-guclu-pozitif | Güçlü pozitif (canlı görünüm, 5 seans) | canlı görünüm | 2026-11-18 | K-93 (1) ve (4); kayıtlar 23.10.2026'dan |
| 11 | canli-pozitif | Pozitif (canlı görünüm, 5 seans) | canlı görünüm | 2026-11-18 | K-93 (1) ve (4); kayıtlar 23.10.2026'dan |
| 12 | canli-notr | Nötr (canlı görünüm, 5 seans) | canlı görünüm | 2026-11-18 | K-93 (1) ve (4); kayıtlar 23.10.2026'dan |
| 13 | canli-negatif | Negatif (canlı görünüm, 5 seans) | canlı görünüm | 2026-11-18 | K-93 (1) ve (4); kayıtlar 23.10.2026'dan |
| 14 | canli-guclu-negatif | Güçlü negatif (canlı görünüm, 5 seans) | canlı görünüm | 2026-11-18 | K-93 (1) ve (4); kayıtlar 23.10.2026'dan |
| 15 | tara-zirveye-yakin | /tara şablonu: zirveye yakın | /tara şablonu | 2026-12-02 | K-116 EK (02.12.2026, sonuçları görülmüş /tara şablon karnesi); sahibin KARARLAR 28 (14.12.2026) Z21 1. cevabı |
| 16 | tara-goreli-guc-ust | /tara şablonu: göreli güç üst | /tara şablonu | 2026-12-02 | K-116 EK (02.12.2026, sonuçları görülmüş /tara şablon karnesi); sahibin KARARLAR 28 (14.12.2026) Z21 1. cevabı |
| 17 | tara-dusuk-oynaklik | /tara şablonu: düşük oynaklık | /tara şablonu | 2026-12-02 | K-116 EK (02.12.2026, sonuçları görülmüş /tara şablon karnesi); sahibin KARARLAR 28 (14.12.2026) Z21 1. cevabı |
| 18 | tara-asiri-satim | /tara şablonu: aşırı satım | /tara şablonu | 2026-12-02 | K-116 EK (02.12.2026, sonuçları görülmüş /tara şablon karnesi); sahibin KARARLAR 28 (14.12.2026) Z21 1. cevabı |

Beklenen baş özeti: `36:010e7756999aa8d3dc2a979b46dce46d46b61891ead7a5a5451be233d05fd8c2`

## Canlı kayıt (`data/deneyler`) nasıl kurulur

- **Ne zaman:** bir kez, ölçüm zamanında. Dal kapıdan geçip canlıya girdikten sonra (18.12 sahip onayı), Grup B ölçümünün ilk adımı olarak, ölçümü yapan bilgisayarda (resmî veri oradadır, S93 (5)). Kurulum betiği (`guncelle.py`, `setup.ps1`) bunu yapmaz.
- **Komut:** `python -m core.research.kayitli_denemeler kur`. `data/deneyler` yoksa bu tablodan kurar: 18 deney, her birinde kayıt ve bir sayılan çalışma; sonuç sayısı yazılmaz, sonuç kaynağındadır. Bütün zaman alanları liste tarihidir (kurulum saati değil); bu yüzden aynı liste her bilgisayarda aynı baytları ve aynı baş özetini verir. Önce yan klasörde kurar; baş özeti yukarıdakiyle aynıysa yerine taşır, değilse hiçbir şey bırakmaz.
- `data/deneyler` varsa `kur` hiçbir şey yazmaz, yalnız denetler.
- **Denetim:** `python -m core.research.kayitli_denemeler denetle` N'yi ya da sorunu yazar (salt okunur). Araştırma raporunun düzeltilmiş DSR satırı aynı denetimi yapar. Kayıt yoksa, bu baş özetini içermiyorsa (kuyruk kesilmiş) ya da sayılan denemeleri listedekilerle aynı değilse N hesaplanmaz; daha küçük ya da büyük bir N yazılmaz.
- Canlı klasöre elle yazılmaz; bu kayda yalnız bu komut ve `experiments` modülü yazar.
- `python -m core.research.kayitli_denemeler bas`: tablonun kurduğu baş özetini yazar. Liste değişirse yukarıdaki satır bununla güncellenir.
