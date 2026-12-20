# QuantBIST 1.0 tanımı (TASLAK 2, 19.12.2026; kilit sahibin tek satırıyla)

Hedef tarih: 28.02.2027. 1.0'a kadar yeni özellik, yeni strateji, yeni oturum yok. Bu sayfada olmayan her şey 1.0 sonrasına ertelenir.

## 0. Başlangıç noktası (önerinizi neden değiştiriyorum)
- 2023-08 – 2026-10 arasında 13 kural ve ML kuralları test edildi; hiçbiri BIST100'ü anlamlı geçmedi (RESEARCH_LOG:95-103, 589-665). H1 RED (27.10.2026) bağlayıcı (K-143 A4).
- 2022 – 27.10.2026 verisinin tamamı "görülmüş" sayılıyor. Gerçek örneklem dışı karar için 02.11.2026'dan sonra en az 250 seans ileri veri gerekiyor; en erken Kasım 2027 (K-22, DECISIONS:1352). Sıradaki testler de 28.02'den sonra: a4 27.04.2027; T5 + R-U22 ve a5 27.10.2027.
- Bu yüzden "walk-forward örneklem dışı testte BIST100'ü geçmek" 28.02.2027'ye kadar dürüstçe ölçülemez; görülmüş veride yeniden test etmek sonucu şişirir. Bu ölçütü **1.1 (strateji onayı)** ölçütü olarak bugünden kilitlemeyi öneriyorum.
- **1.0** = güvenilir ölçen, önceden kayıtlı ölçümleri zamanında ve dürüst raporlayan, kâğıt üzerinde çalışan sistem. **1.1** = bir stratejinin örneklem dışı başarısı (en erken Kasım 2027).

## 1. Kapsam
**Ölçülen stratejiler (ikisi de zaten önceden kayıtlı, kodları donmuş):**
1. Günlük rapordaki 5 "teknik görünüm" sinyali. 23.10.2026'dan beri 5 seans ufkunda XU100'e göre fazla getiriyle ileri ölçülüyor (core/signals_log.py kaynak "daily", core/reports/forward.py). İlk karar en erken 06.01.2027 (her seans kayıtlıysa) (S4; DECISIONS:413, MATURITY:44). 28.02'ye kadar ~18 haftalık ileri veri.
2. K-64 dondurulmuş kuralı. İleri pencere 02.11.2026 – 02.02.2027 (13 hafta); ilk indirme 03.02, ikinci indirme en az 7 gün sonra (K-80); kesin GEÇTİ/GEÇMEDİ 28.02'den önce.
3. Referans: XU100 getiri endeksi (XU100_CFNNTLTL) ve nakit (TCMB politika faizi).

**Veri kaynakları:** Yahoo (temettü dahil); Borsa İstanbul resmî gün sonu dosyaları (ikinci kaynak, endeksler); TCMB faizi; data/corporate_actions.csv; BIST100 tarihsel üyelik (2022'den beri).

**Raporlar:** 18:30 günlük rapor; 21:00 yedek ve özet; Pazar 18:00 haftalık; Cumartesi 21:00 SLO; /performans, /durum, /paper, /ozet. Yeni rapor yok.

**1.0 sonrasına ertelenenler:** yeni hipotezler ve yeni ML kuralları; a4, a5, T5, R-U22 testleri; yeni komutlar; TradingView/Pine işleri; sadeleştirme dışındaki her geliştirme.

## 2. Başarı ölçütleri (kilitlenince değişmez)
**1.0 ölçütleri (hepsi gerekli):**
- **(a) Araştırma doğruluğu, 6/6.** Her kontrol adı belli testle, tam test 0 failed:
  1. karar anında erişilebilir veri: test_no_lookahead, test_holdout;
  2. dönemler arası sızıntı yok: test_research_cpcv (purge/embargo);
  3. tarihsel endeks üyeliği: test_membership, B-009 düzeltmesi canlıda;
  4. bölünme ve temettü: test_corrections, test_corporate_rows, test_corporate_scan, test_paper_corporate;
  5. maliyet: %0,10 komisyon + %0,05 kayma her yön, maliyet testleri;
  6. nakit ve muhasebe mutabakatı: test_cash, test_b035_muhasebe_degismezleri (K-135).
  Ek: D1–D4 (B-007 getiri endeksi, B-008, B-009, B-034) canlıda.
- **(b) İki ileri ölçüm zamanında ve donmuş kodla biter.** 5 görünüm kararı (en erken 06.01) ve K-64 kararı (Şubat) önceden kayıtlı yöntemle hesaplanır, veri parmak izi kayıtla tutar, sonuç ne çıkarsa çıksın aynen raporlanır. Sonucun iyi çıkması 1.0 şartı değildir; dürüst ve tam ölçülmesi şarttır.
- **(c) İleri ve geçmiş tutarlılığı açıklanır.** Her iki ölçüm için ileri sonuç, aynı kuralın kayıtlı geçmiş sonucuyla (RESEARCH_LOG) yan yana yazılır; fark ve olası nedenleri (piyasa dönemi, maliyet, veri) yazılı açıklanır. Yeni geçmiş testi yapılmaz. Açıklama bağımsız denetçi tarafından KABUL edilmeden ölçüt geçmez.
- **(d) Güvenilirlik:** 04.01 – 26.02.2027 (8 hafta) boyunca her işlem günü günlük rapor ve yedek eksiksiz; ERROR yalnız açıklanmış ve kapanmış olanlar.
- **(e) Bağımsız denetim:** bağımsız denetçi oturumu (a)–(d)'yi ayrıca kontrol eder ve yazılı KABUL verir. KABUL yoksa 1.0 denmez.

Düşüş sınırı 1.0'da yok: 5 görünüm ve K-64 sinyal ölçümüdür, portföy defteri değildir; ölçülecek bir düşüş yok. Sınır 1.1'de.

**1.1 ölçütleri (bugün kilitlenir, en erken Kasım 2027'de ölçülür; bu kilitten sonra yazılan ön kayıtlara uygulanır, a4'e uygulanmaz):**
- Örneklem dışı (02.11.2026 sonrası, ≥250 seans) testte, maliyetler dahil, XU100 getiri endeksini geçmek; K-119 Protokol v1 (t ≥ 3, düzeltilmiş Sharpe ≥ 0,95, maliyetin 2 katında çökmeme).
- En büyük düşüş aynı dönemde XU100'ünkinden kötü değil **ve** mutlak olarak **%30'u aşmaz**. Gerekçe: H1 −%37,7 düşüşle reddedildi, XU100 2023-26'da −%26,5 gördü; %30 bu ikisinin arasında.
- "Maliyet 2 katı": komisyon %0,20 + kayma %0,10 (her yön). Bu satır A5'in istediği ayrı sahip onayını da karşılar.

## 3. Yol haritası (her Pazar akşamı tek mesaj: ne bitti, yüzde, sapma)
Yüzde = 10 kilometre taşından bitenlerin oranı.
| Hafta | Tarih | İş | Taş |
|---|---|---|---|
| 1 | 21–27.12 | Ö kurulumu (D1–D4) 21.12; K-134 yeniden ölçümü; belge paketi; güncelleyici paketi 27.12; tanım kilitlenir | 1: tanım kilitli · 2: D1–D4 canlı |
| 2 | 28.12–03.01 | B1 kodu (B-009) 31.12; S181 03.01; 6 kontrolün test eşlemesi | 3: B-009 canlı |
| 3 | 04–10.01 | Güvenilirlik penceresi başlar (04.01); 5 görünüm kararı en erken 06.01 | 4: 5 görünüm kararı raporlandı |
| 4 | 11–17.01 | Maliyet ve nakit mutabakatı; 6/6 tam test | 5: 6/6 yeşil |
| 5 | 18–24.01 | 5 görünüm için ileri/geçmiş tutarlılık açıklaması | 6: açıklama 1 yazıldı |
| 6 | 25–31.01 | Sadeleştirme (kullanılmayan komut ve görevler) | |
| 7 | 01–07.02 | K-64 penceresi kapandı; ilk indirme 03.02; aylık denetim | |
| 8 | 08–14.02 | K-64 ikinci indirme ve kesin karar | 7: K-64 kararı raporlandı |
| 9 | 15–21.02 | K-64 tutarlılık açıklaması; denetim paketi | 8: açıklama 2 · denetim paketi |
| 10 | 22–28.02 | Pencere 26.02'de kapanır; bağımsız denetçi kontrolü | 9: güvenilirlik 8 hafta · 10: denetçi KABUL |

Takvim riski: Ö 21.12'de kurulamazsa satırlar bir hafta kayar; sapma Pazar raporunda yazılır.

## 4. Kilit
Sahip bu metni onaylarsa koordinatör aynı metni DECISIONS'a yeni K numarasıyla (on-kayit) koyar; sonra hiçbir ölçüt değişmez. Değişiklik yalnız tarihli yeni sürümle ve sahibin yazısıyla olur (Md. 7, Md. 11).
