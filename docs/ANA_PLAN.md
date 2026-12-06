# QuantBIST Ana Plan v1

TASLAK (06.12.2026, dal claude/f0b-belgeler-0612). Kaynak: KOORDINATOR_TALIMATI_ANA_PLAN_V1.md (19.11.2026); sahip onayı K-119. Kurulumda yeni K numarası verilir. Durumlar bu belgede güncellenmez.

Kaynağın "Koordinatöre talimat" çerçevesi, §7 "Teslim" bölümü ve sahibin onay satırı bu belgeye alınmadı; onay K-119'dadır. §3 ayrı belgededir: `docs/ISTATISTIK_PROTOKOLU.md`. K-119'un uygulama yorumu (1)–(5) en sondaki Ek bölümündedir. 06.12.2026 sahip kararlarının notları ilgili yerlerin altındadır; özgün metin silinmedi.

---

## 0. Çerçeve

**Hedef.** "BIST'in en dürüst ve en sağlam sistemi." Bu hedefin ölçüsü kâr değildir; şunlardır:
- Her sonuç gerçek mi?
- Her karar izlenebilir mi?
- Her hata yakalanıp ders oldu mu?

**Yöntem.** Önce sağlam ölçüm, sonra test, sonra ileri kanıt. Her geçiş bir aşama kapısıyla yapılır (öğrenci döngüsü, K-117).

**Gerçekçilik.** Araştırma açık bir sınır çiziyor:
- 5 yıllık veriyle bir kuralın Harvey–Liu–Zhu t>3 eşiğini geçmesi için yıllık Sharpe ≥ 1,34 gerekir. 10 yılda bu eşik ≈ 0,95'tir.
- Sharpe 0,5 olan bir kuralı %95 güvenle kanıtlamak ≈ 11 yıllık kayıt ister.

Bu yüzden 2027'de "kanıtlanmış kâr" beklenmez. Beklenen şey, kanıt üretebilen bir makinedir. "Henüz kanıt yok" sonucu başarısızlık değil, dürüst bir çıktıdır.

---

## 1. Çözülmesi gereken yapısal çelişkiler

Sahip Ç1–Ç6 çözümlerini önerildiği gibi onayladı; Ç3'te düzeltilmiş kod hüküm sayılır (K-119).

| # | Çelişki | Kanıt | Çözüm (K-119 ile onaylı) |
|---|---|---|---|
| Ç1 | **Araştırma temposu.** K-22 "6 ayda en fazla 1 döngü" diyor. a4 28.10.2026'da açıldı, ama 1. dalga 18.12'den hemen sonraya planlandı. | RESEARCH_PROGRAM.md:22,33; HIPOTEZ_HAVUZU.md:231 | K-22 korunur. **18.12 test başlangıcı değil, dondurmanın bitişidir.** Yeni döngü a5 (T5 + 1 kart) 18.12–04.2027 arasında ön kayda bağlanır. Koşu, K-22'nin izin verdiği en erken tarihte ve **resmî ≥10 yıllık veriyle** yapılır. |
| Ç2 | **Çıkış kararı kanıttan önce geliyor.** K-107 kararı 31.05.2027'de, ama holdout hükmü en erken Kasım 2027'de. | K-107; RESEARCH_PROGRAM.md (≥250 seans) | 31.05.2027 bir **"İşletme değerlendirmesi"** olur ve süreç ölçütleriyle karar verir: güvenilirlik, dürüstlük, maliyet ve karmaşıklık. Strateji kanıtı için ayrı bir **"Kanıt değerlendirmesi"** Kasım 2027'de yapılır. |
| Ç3 | **Dondurulmuş ön kayıtlar ile düzeltmeler çatışıyor.** a4'ün metni "değiştirilmez" (K-28); oysa ARS-1 Nisan'da yeniden yazımı öngörüyor ve H4/H5'te ay sonu hatası var. | RESEARCH_LOG.md:455-495; ARASTIRMA_STANDARDI.md:14; VD #2 | Ön kayıt metni asla değişmez. Kod hatası **tarihli bir ek (amendment)** olarak kaydedilir. Tarama günü **iki sonuç birlikte raporlanır**: özgün kod ve düzeltilmiş kod. Hangisinin hüküm sayılacağı EK'te sonuç görülmeden yazılır. Önerilen: düzeltilmiş kod hüküm sayılır, özgün kod bilgi olarak raporlanır. |
| Ç4 | **İki ayrı maliyet modeli var.** K-94: 0,10% + 0,05%. #7 taslağı ise BSMV ve borsa payını ekliyor. | K-94; MALIYET_ONERI | Ön kayıtlı model (K-94) birincil olarak kalır. Gerçekçi model ve **2 kat maliyet** her raporda duyarlılık olarak verilir. **Kural 2 kat maliyette çöküyorsa hüküm "geçmedi" olur.** |
| Ç5 | **Üç ayrı "kâğıt" kavramı var:** canlı kâğıt hesap (kuralsız THYAO test alımı), signal book ve S5 kagit_defter tasarımı. | PAPER_TRADING.md:3; data/ledger.csv | **Tek resmî ileri test kaydı** kagit_defter olur. THYAO test pozisyonu "test" diye işaretlenip raporlardan çıkarılır; silinmez. #9'daki nötr kuru çalıştırma aynı motorla yapılır. |
| Ç6 | **Karar hızı sahibin kapasitesini aşıyor.** 24 günde 117 K kaydı (19.11'de 12), 99 uzak dal, ~31 worktree. Sahibin bütçesi haftada 30 dakika. | DECISIONS; SADELESTIRME_1911 | **Karmaşıklık bütçesi** konur (Bölüm 4.6). Sahibe haftada tek bir onay paketi gider (K-100). |

---

## 2. Fazlar ve aşama kapıları

| Faz | Tarih | Amaç | Kapı (geçiş şartları; hepsi kanıtla) |
|---|---|---|---|
| **F0a Temel ve Onarım** | 19.11 – 18.12.2026 | K-106 dondurması içinde yalnız onarım, veri kalitesi, kurulum ve sadeleştirme | **G0 (18.12):** açık KRİTİK ve YÜKSEK bulgu 0, VD #10 dahil · K-116 canlıda · yeni defterler git'te ve yedekte · robotlar sessiz hata verirse uyarı gidiyor · 03.12 felaket kurtarma tatbikatı geçti · karmaşıklık bütçesi içinde · S2 ve S3 durumu raporlandı |
| **F0b Ölçüm Makinesi** | 18.12.2026 – 31.01.2027 | Resmî verili araştırma motoru, PIT bileşenler, istatistik protokolü, sentetik doğrulama, kâğıt motoru ve nötr kuru çalıştırma | **G1 (~31.01, K-99 özetiyle):** sentetik doğrulama geçti (sinyalsiz veride yanlış pozitif ≈ %5, ekilmiş sinyal yakalandı) · resmî verili motor, A3 sonuçlarını belgelenmiş tolerans içinde yeniden üretti · nötr kâğıt koşusu 20 seans boyunca temiz · çalıştırma manifesti zorunlu ve CI'da |
| **F1 a5 Ön Kaydı** | 02 – 04.2027 | T5 + 1 kartın ARS-1 ve İstatistik Protokolü v1'e göre ön kaydı, 9 komşu varyant ızgarası, N sayımı, hash ile dondurma; a4 için tarihli EK | **G2 (a4 taramasından önce):** ön kayıtlar hash ile kilitli · eşikler sahip onaylı · N ham ve etkin olarak hesaplı · 2 kat maliyet duyarlılığı tanımlı |
| **F2 İlk tam döngü (a4)** | 27.04 – 31.05.2027 | a4 taraması ve raporu, S4 kapanışı, 31.05 İşletme değerlendirmesi. **a5 koşusu burada yapılmaz** (K-22). | **G3:** iki sonuç (özgün ve düzeltilmiş) raporlandı · S4 satırları kapandı · İşletme değerlendirmesi yazıldı |
| **F3 İleri kanıt ve a5** | 06 – 11.2027 | Nötr kural ve kâğıt kayıtla izleme, aylık değerlendirme. **a5 koşusu K-22'nin izin verdiği en erken tarihte (27.10.2027)** yapılır; a5'in ön kaydı F1'den beri kilitli bekler. Holdout ≥250 seans. | **G4 (Kasım 2027):** Kanıt değerlendirmesi (a4 holdout + a5 geçmiş veri sonucu). S5 yalnız K-93(4) şartı sağlanırsa açılır. |
| **F4** | 2028 | S6 kararı, CHARTER_2028 ölçütleri | — |

**Düzeltme (19.11 16:45):** İlk sürümde a5 koşusu F2'ye konmuştu. Bu, K-22 ile ve planın kendi Ç1 ifadesiyle çelişiyordu; koordinatör çelişkiyi doğru yakaladı. a5 F3'e alındı. ARS-1 yalnız a5 ve sonrasına uygulanır; a4 ARS-1'e göre yeniden yazılmaz, yalnız tarihli EK alır (K-28 korunur).

Not (06.12.2026): G0'daki "karmaşıklık bütçesi içinde" şartı 06.12.2026 sahip kararıyla kalktı, KARARLAR 19.

Not (06.12.2026): G0'daki "yeni defterler git'te ve yedekte" ve "03.12 felaket kurtarma tatbikatı geçti" şartları 06.12.2026 sahip kararıyla okunur (KARARLAR 21). Sahibin sözü: "G0'daki iki şartı şöyle okuyun: (3) Kişisel ya da resmî veri taşıyan defterler açık depoya girmez; günlük yedekte olmaları ve geri yükleme testinden geçmeleri yeterlidir. Veri taşımayan defterler git'te tutulur. (5) 03.12 tatbikatı koşmadığı için 18.12'den önceki son başarılı felaket kurtarma tatbikatı sayılır." G0 satırındaki özgün metin değişmedi.

Not (06.12.2026): F0a satırındaki "K-106 dondurması içinde yalnız onarım" ifadesinin "yeni özellik yok" kısmı 06.12.2026 sahip kararıyla kalktı (KARARLAR 20; §5'teki not ile aynı). Ön kayıt olmadan ölçüm yapılmaz; K-106'nın 18.12'ye kadarki ölçüm dondurması sürüyor (KARARLAR 20, uygulama (3)).

**Kurallar**
- Bir kapı geçilmeden sonraki fazın yeni işi açılmaz ("önce onarım").
- Kapı geçişleri karar defterine yazılır.

---

## 3. İstatistik Protokolü v1

Ayrı belgededir: `docs/ISTATISTIK_PROTOKOLU.md`. Eşikler sahibin onayıyla, sonuç görülmeden kesinleşir.

---

## 4. İşletme ve güvenlik kuralları

1. **Çalıştırma manifesti** (VD #10'u kapatır). Her koşuya şunlar yazılır: git SHA, veri SHA256, ayar hash'i, paket kilidi, tohum. Manifesti olmayan sonuç geçersizdir.
2. **Değişmezler CI'da.** Yalnız CLAUDE.md'de yazılı olması yetmez. Şunlar test olarak CI'da çalışır:
   - ön kayıt hash kilidi
   - defterlerin yalnız ekleme denetimi
   - test yasağı tarih kapısı
   - emir yolu olmaması (mevcut)

   Kritik test dosyaları da hash ile kilitlenir, çünkü ajanların görünür testleri "oynama" riski var.
3. **Canlı kod parmak izi.** Her gün çalışan kodun SHA'sı beklenenle karşılaştırılır.
4. **Uyarılar.** Robot, olgunluk ve bakım görevleri Healthchecks'e eklenir. Hedef: günde en fazla ~3 eyleme dönük uyarı, ve okunan tek bir kanal.
5. **Kâğıt motoru acil durdurma.** `DURDUR` dosyası + kodda pozisyon ve devir sınırları. Ayda bir tatbikat yapılır.
6. **Karmaşıklık bütçesi.** Ay sonu raporuna yazılır; aşılırsa yeni iş açılmaz.
   - açık uzak dal ≤ 10
   - worktree ≤ 5
   - her yeni belge bir eskisini birleştirir ya da emekliye ayırır
   - sahibe haftada ≤ 1 onay paketi

   Not (06.12.2026): Uzak dal ve worktree sayı sınırları 06.12.2026 sahip kararıyla kalktı (KARARLAR 20). İlk kayıt KARARLAR 19, uygulama (3): dal arşivi ve temizlik iş olarak sürer, yeni işe engel olmaz.
7. **Ölü kod ve emekli dallar silinir** (Knight Capital dersi). Emekli dala işaret eden zamanlanmış görev bırakılmaz.
8. **Gizli bilgi.** Eski `C:\Projeler\QuantBIST\.env` içindeki token kopyası kaldırılır. Token yenileme sahibin işidir.

---

## 5. F0a iş listesi (bugün – 18.12)

**Sıra "önce onarım"dır.** K-106 içinde yeni özellik açılmaz.

Not (06.12.2026): "K-106 içinde yeni özellik açılmaz" cümlesi 06.12.2026 sahip kararıyla kalktı (KARARLAR 20). Ön kayıt olmadan ölçüm yapılmaz; K-106'nın 18.12'ye kadarki ölçüm dondurması sürüyor (KARARLAR 20, uygulama (3)).

1. **Bu hafta**
   - K-116 ve K-117 kurulumları.
   - Yeni defterler ile heartbeats/runs dosyaları git'e ve yedeğe.
   - 21.11 görevinin düzeltilmesi.
   - Robot uyarıları.
2. **VD #10 (YÜKSEK):** Çalıştırma manifesti (4.1). G0'ın şartıdır.
3. **VD #7 ve #8:** IPEKE/KERVT fiyatları ve K-115'in uygulanması. Ayrıca VD #9: listeden çıkan ile endeksten çıkan ayrımı.
4. **CI değişmezleri** (4.2) ve canlı kod parmak izi (4.3).
5. **Ç3 ve Ç4 hazırlığı:** a4 EK taslağı ve maliyet duyarlılık tanımı. Yalnız yazılır, çalıştırılmaz.
6. **Ç5:** THYAO test pozisyonunun işaretlenmesi; kagit_defter'in resmî kayıt olarak belirlenmesi.
7. **Sadeleştirme:** worktree ≤ 5 ve uzak dal ≤ 10 hedefi. SADELESTIRME_1911 envanterine göre yapılır; uzak dal silmeden önce içeriği doğrulanır.

   Not (06.12.2026): Bu sayılar §4.6'daki sınırlardır; 06.12.2026 sahip kararıyla kalktı (KARARLAR 20). Dal arşivi ve temizlik iş olarak sürer (KARARLAR 19, uygulama (3)).
8. **Belgeler:**
   - felaket kurtarma yolu
   - OPERATIONS sürüm ve 19:15 işi
   - S3 tarihinin tek kaynakta eşitlenmesi
   - ANAYASA'nın canlıda anılması
   - sahip için tek sayfalık "X bozulursa ne yaparım" belgesi
9. **K-108 hazırlık dosyası** (18.12). İçeriği bu planın G0 tablosu ve F0b iş listesi olur.

**F0b'ye bırakılanlar** (yeni iş oldukları için):
- resmî verili araştırma motoru (MERKEZ #3)
- #5'in 2015'e uzatılması
- #1 ve #3 verileri
- #6 TMS 29: finansal şirketler ayrı evren, 2023 Ç4 kırılım değişkeni
- İstatistik Protokolü kodu
- sentetik doğrulama
- #9 nötr kâğıt koşusu
- #14 değerlendirme şablonu

---

## 6. Raporlama ve sahibin yükü

- **Sahibe haftada tek bir onay paketi** (K-100). Her madde için şunlar yazılır:
  - seçenekler
  - önerilen seçenek
  - yapıştırmaya hazır tek satırlık onay cümlesi
- Merkez gözetim (08:47 / 21:47), haftalık karne (Pazar) ve aylık denetim (ayın 1'i) bu planın kapılarını izler.
- Her kapı tarihinde tek sayfalık bir **"Kapı raporu"** yazılır. İçeriği: şartlar, kanıtlar, geçti / kaldı.

---

## Ek. K-119 uygulama yorumu (1)–(5)

Kaynak: `docs/DECISIONS.md` satır 35 (uç aec7404), K-119, "Uygulama yorumu (çelişki denetimi 19.11, kayıt sonuç görülmeden)". Maddeler aynen alındı:

- (1) Ön kayıt metinleri (K-28/RESEARCH_LOG a4, K-93, K-94) değişmez. Ç3: a4 için tarihli EK; düzeltilmiş kodun sonucu hüküm, eski kodun sonucu da raporlanır.
- (2) İstatistik Protokolü v1 eşikleri ve "2 kat maliyette çökmeme" yalnız bundan sonra yazılan ön kayıtlara uygulanır; a4, K-93 ve K-94'e geriye dönük uygulanmaz, orada yalnız bilgi olarak raporlanır (K-103).
- (3) Ç2: 31.05.2027 K-107(1) kararı işletme değerlendirmesi olur, kanıt değerlendirmesi Kasım 2027; K-107(1) metni değişmez, bu kayıt onun tarihli ekidir.
- (4) Ç5: kâğıt kayıtta eski satır değiştirilmez ya da silinmez (CHARTER, K-54); işaretler yeni satır/alan olarak eklenir; nötr deneme K-94'ün 60 seansına sayılmaz.
- (5) Ç6: uzak dal silme geri alınamaz olduğundan karmaşıklık bütçesi dal silmeden (emekli listesi, etiket) uygulanır; silme ayrıca sahibin yazısıyla. Eski .env kopyası ve ANAYASA "Amaç" bu onayın dışındadır.

Aynı satırdaki (6) ve (7) bu bölüme alınmadı; tam metinleri kaynak satırdadır.
