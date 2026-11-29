# Grup B ön kayıt taslakları (29.11.2026)

**Durum (29.11.2026): sahip onayladı, DECISIONS'a taşındı.** Bağlayıcı metin `docs/DECISIONS.md` K-133 (ortak kurallar ve onay) ile K-134 … K-139'dadır: K-T2 → K-134, K-T3 → K-135, K-T4 → K-136, K-T5 → K-137, K-T6 → K-138, K-T7 → K-139. Bu belge tasarım kaynağı olarak durur; ikisi çelişirse DECISIONS geçerlidir. **K-139 (K-T7) yürürlüğe girmedi:** eşik sahibin kararıdır ve henüz verilmedi. Yalnız belge; kod, veri ve canlı kurulum değişmedi, hiçbir ölçüm çalıştırılmadı.

(Aşağıdaki metin, onaydan önceki taslak halidir ve aynen korunur. "Taslak", "onay gelince" gibi ifadeler o günkü durumu anlatır.)

- Kaynak: `docs/denetim/denetim_raporu_2026-11-28.md` §7.3 (K-T2 … K-T7). K-T1 (B-006) ayrı ve onaylı: K-129.
- Neden taslak: ön kayıt ve eşik onayı sahibin ayrı ve açık "evet"idir (K-118, K-132 (4)). Onay gelince her madde `on-kayit` skill'ine göre DECISIONS'a bir sonraki boş K numarasıyla yazılır, `KARAR_DEFTERI.csv`'ye satır eklenir ve ölçümden önce commit'lenir. K numarası şimdi verilmez (eşzamanlı oturum aynı numarayı alabilir).
- Yazım izni: belge yazımı 18.12'ye kadar serbest (K-125). Getiri ve strateji hesabı 18.12'ye kadar yasak (K-106, K-116).
- Bu belgedeki hiçbir sayı bir ölçümün sonucu değildir. "Beklenti" satırları yazarın tahminidir ve kaynaksızdır; ölçümden önce yazıldıkları için kayıt değeri taşır.

## Ortak kurallar (her maddeye uygulanır)

1. **Tek deneme.** Her ölçüm bir kez, 18.12.2026 ya da sonrasında çalışır. Başarısız ya da beğenilmeyen ölçüm başka ayarla yeniden çalıştırılmaz.
2. **Holdout'a dokunulmaz.** Veri tabanı `HOLDOUT_START` (02.11.2026) öncesidir. Önerilen sabit veri: `quantbist-veri` deposundaki `snap_daily` görüntüsü (208 hisse, 01.11.2021 – 30.10.2026, veri özeti sha256 `56016f5992f458527a3100321379a11a5a6753730e0e1fbc848ce30505508a18`, kaynak `ICERIK.md`). Görüntü holdout öncesi olduğu için bu ölçümlerde holdout dışarıda kalır. Okuma `python -m core.analytics.provenance show` ile doğrulanır.
3. **Düzeltme, performans seçimi değildir.** Düzeltilmiş yöntem, sonucu daha iyi göründüğü için değil, yanlış olduğu kanıtlanan yöntemin yerine geçtiği için kullanılır. Eski ve yeni sonuç yan yana raporlanır; hangisinin resmî olacağı ölçüt sonucuna göre değiştirilmez.
4. **Mevcut ön kayıtlar değişmez** (K-119: a3, a4 ve K-93 kendi ölçütleriyle sonuçlanır). Düzeltilmiş ölçüt onlara ek bilgi satırı olarak yazılır. Düzeltilmiş ölçüt yalnız yeni ön kayıtlarda kullanılır.
5. **Deneme sayısı.** Bu ölçümler yeni strateji hipotezi değildir; kayıtlı kuralları yeniden ölçer. DSR için N (K-93 (4): 14) bunlarla artmaz. Her ölçüm RESEARCH_LOG'a "yeniden ölçüm" olarak yazılır (emsal: 04.11.2026 Faz B yeniden ölçümleri, hiçbir karar değişmedi; kaynak DURUM_NOTU).
6. **Kod değişikliği ayrı onay ister.** Burada yazılı olan yalnız ölçüm tasarımıdır. Davranış değiştiren kod dalda hazırlanır, kapıdan geçer ve 18.12'den önce canlıya girmez.
7. **Ölçülemedi** her maddede açık bir sonuçtur (veri yok, kapsam eksik, tutarsız özet). Ölçülemeyen madde "geçti" sayılmaz.
8. Sonuç, aynı kaydın altına "Sonuç" olarak eklenir; ölçüt değiştirilmez.

## K-T2: karşılaştırma ölçütü ve risk düzeltmesi (B-007, B-033, B-059)

- **Soru / hipotez:** Hisse getirisi temettü dahil (`auto_adjust=True`, `core/market/provider.py:96`), karşılaştırma ölçütü `XU100.IS` ise (`core/market/universe.py:19`), fazla getiri aşağıdaki biçimde yukarı kayar: ölçüt, XU100 getiri endeksiyle (`official.indices`, K-86) değiştirilince her kuralın yıllık fazla getirisi düşer ya da aynı kalır.
- **Veri:** 01.08.2023 – 30.10.2026 (araştırma dönemi, holdout dışı). Geçmiş BIST 100 üyeliği (`ever_members`, `membership_panel`). Kural kümesi 14.11.2026 çalışmasındaki yedi satırla aynı: bot sinyali, bot sinyali + rejim, trend, momentum 6 ay, momentum + rejim, momentum walk-forward, XU100 al-tut. Ölçüt: XU100 getiri endeksi ve politika faizli nakit (`core/backtest/cash.py`).
- **Ölçüt:**
  - Geçti: yedi kuralın yedisinde düzeltilmiş yıllık fazla getiri, eskisinden fazla değil (artış en çok 0,05 puan sayısal tolerans).
  - Geçmedi: en az bir kuralda artış 0,05 puanı aşıyor. Bu hipotezin yönü yanlıştır; neden araştırılır, sonuç bildirilir.
  - Ölçülemedi: getiri endeksi serisi dönemi tam kapsamıyorsa ya da fiyat endeksiyle günlük getirisi tutarsızsa.
  - Her durumda: eski ve yeni yıllık fazla getiri, blok bootstrap aralığı ve "anlamlı" durumu yan yana tablo olur. Anlamlılık kapısı (Bonferroni) değişmez.
  - Sharpe, DSR ve walk-forward seçimi için nakde göre fazla getiri ek satırdır; resmî değer değişmez (madde 4).
- **Deneme sayısı:** madde 5.
- **Beklenti (tahmin, kaynaksız):** Düşüş 0–4 puan/yıl; fark temettü verimi × piyasada kalma oranı kadar. "Anlamlı" sayısı 0/13 olarak kalır.
- **Reddedilen:** ölçütü sonuca göre seçmek; endeksi hisse evreniyle hizalamak için dönemi değiştirmek; bugünkü listeyle test.
- **Doğrulanmadı:** `official.indices` serisinin tam dönemi kapsayıp kapsamadığı ve XU100.IS'in fiyat endeksi olduğu bu oturumda ayrıca teyit edilmedi (kod satırları okundu, veri görülmedi).

## K-T3: motor muhasebesi (B-008, B-056, B-057, B-035)

- **Soru / hipotez:** "Her ay eşit ağırlık" kuralları (H1, H4, H5) motorda uygulanmıyor (tutulan pozisyon yeniden boyutlandırılmıyor, `core/backtest/engine.py`). Aylık yeniden dengeleme ve tasfiye maliyetinin eğriye yansıması, yıllık getiriyi en fazla 0,15 × piyasada kalma oranı kadar ve ağırlık kayması yönünde değiştirir.
- **Veri:** K-T2 ile aynı dönem ve evren; yalnız H1, H4, H5 ve motoru kullanan bot kuralları.
- **Ölçüt:**
  - Önce muhasebe değişmezleri (sentetik veride, ölçümden bağımsız): özsermaye = nakit + pozisyon; toplam K/Z = özsermaye değişimi; gidiş-dönüşte iki maliyet; nakit ≥ 0. Biri tutmazsa ölçüm yapılmaz: ölçülemedi.
  - Geçti: her kuralın yıllık getiri farkı |fark| ≤ 0,15 × piyasada kalma oranı + 0,05 puan ve eğri sonu tasfiye farkı ≤ birkaç yüz TL (denetimde gözlenen 109 TL mertebesi).
  - Geçmedi: sınır aşılıyor; neden (ağırlık kayması, tam lot, eşit rank seçimi) ayrı satırda yazılır.
- **Beklenti (tahmin):** Fark küçük; küçük paylarda tam lot yüzünden sıfır adet birkaç kayıtta görünür.
- **Reddedilen:** yeniden dengelemeyi getiriyi artırdığı için seçmek; lot kuralını sonuca göre değiştirmek.

## K-T4: evren, veri penceresi ve sızıntı (B-009, B-028, B-029, B-058, B-026, B-053)

- **Soru / hipotez:** Araştırma evreni (`core/backtest/research.py`, `tradable_symbols(ever_members())`, `before` verilmeden) holdout mumlarına bağlıdır. `before=HOLDOUT_START` verilince evren kümesi değişir.
- **Veri:** `snap_daily` (madde 2 ortak kural) ve aynı görüntüden `before=HOLDOUT_START` ile kurulan kalite raporu. Bu ölçüm getiri hesaplamaz; yalnız sembol kümeleri karşılaştırılır. K-106/K-116 kapsamına girip girmediği sahibin yorumudur; ihtiyatla 18.12'den sonra.
- **Ölçüt:**
  - Geçti (evren holdout'tan bağımsız): iki küme aynı.
  - Geçmedi: küme farkı var. Fark hisse hisse, nedeniyle (300 mum şartı, ±%20 sıçrama) listelenir. Denetimin öngördüğü örnek: PAHOL 29.01.2027 civarında evrene girer.
  - Ölçülemedi: görüntü özeti beklenenle tutmuyorsa.
  - Ek satırlar (evren kümesine bağlı olmayan, sayım ölçümleri): haftalık araştırmanın veri başlangıcı kayması (B-028), canlı kayıt evreni ile referans evren farkı (B-029), bugünkü BIST 30 listesinin geçmişe uygulandığı yardımcı ölçümler (B-058), kalite raporunun gizlediği piyasa geneli boşluklar: 09.04.2024'te 72, 27.06.2022'de 91 sahte mum (B-026; resmî `official.db` ile karşılaştırılır), halka arz ilk işlem tarihleri (B-053).
- **Beklenti (tahmin):** Küme farkı üç hisseyi geçmez; sahte mum sayıları denetimdeki 72 ve 91 ile aynı çıkar.
- **Reddedilen:** farkı küçük bulunca düzeltmeyi bırakmak; evreni getiriye bakarak seçmek.

## K-T5: istatistik (B-030, B-034)

- **Soru / hipotez:** Örtüşen etiketlerde günleri bağımsız sayan bootstrap (`dip_study.py`, `signal_filter.py`, `k64_forward.py`) aralığı dar verir; tarih bloklu bootstrap (blok en az 2 × ufuk) ve DSR'de N = kayıtlı toplam deneme + ızgara ile hiçbir "GEÇTİ" kararı eskisinden daha iyi çıkmaz.
- **Veri:** Aynı kayıtlı olay kümeleri ve çıktılar; yeni veri yok. K-80'in dondurduğu kod değişmez; düzeltilmiş hesap ek bilgi satırıdır.
- **Ölçüt:** Geçti: hiçbir karar iyileşmiyor. Geçmedi: bir "GEÇMEDİ" kararı "GEÇTİ"ye dönüyor (bu durum bildirilir, karar otomatik değişmez). Ölçülemedi: olay kümesi dondurulmuş özetle tutmuyor. Sonuç, karar değişimi sayısı olarak raporlanır.
- **Beklenti (tahmin):** Aralıklar genişler; karar değişmez.
- **Reddedilen:** bootstrap blok uzunluğunu ya da N'yi sonuca göre ayarlamak.

## K-T6: dolum ve etiket kurallarının birliği (B-031, B-032, B-027, Ş-4, Ş-6, Ş-7)

- **Soru / hipotez:** Tabanda kilitli günde çıkış dolmaz kuralı (K-75 Karar 2) üç yerde uygulanmıyor (`card.py`, `forward.py`, `expectations.py`); ML etiketi sabit %2 stop, defter ve kart izleyen stop kullanıyor. Ortak dolum yardımcısı ile getiri aşağı ya da aynı gider.
- **Veri:** `snap_daily` ve kayıtlı olay kümeleri, araştırma dönemi.
- **Ölçüt:** Geçti: düzeltilmiş getiri eskisinden büyük değil, kilitli çıkış sayısı üç yerde aynı. Geçmedi: bir yerde artış. Ölçülemedi: kilitli gün tespiti (`core/market/limits.py`) görüntüde tutarsız.
- **Beklenti (tahmin):** Kilitli çıkış günleri az; fark küçük.
- **Reddedilen:** kilitli gün kuralını sonuca göre gevşetmek.
- **Not:** Ş-4, Ş-6, Ş-7 (TCMB 404 önbelleği, fiyat düzeltme kontrolü yalnız kapanışa bakıyor, 18:15–18:25 mumu) şüphedir; doğrulama yolları denetim §5'te yazılı. Kasım resmî dosyası (K-84) gelince Ş-6 bakılır.

## K-T7: hesaplanamayan hisse sayısı (B-013, B-043)

- **Soru / hipotez:** Hisse başına hata yalnız WARNING yazılıp atlanıyor; "aday yok" ile "hesaplanamadı" ayrılamıyor. Hata oranı sonuca yazılınca bugünkü sonuçlar etkilenmez.
- **Veri:** Mevcut günlükler, tarama, model ve sanal emir akışları.
- **Ölçüt:** Hesaplanamayan hisse sayısı ve oranı ilk kez ölçülür. Bir oranı aşınca sonucun "DOĞRULANAMADI" olması kuralı için **eşik sahibin kararıdır: [SAHİP: eşik]**. Eşik yazılmadan bu madde yürürlüğe girmez.
- **Beklenti (tahmin):** Oran sıfıra yakın; yfinance hatası olan günlerde yükselir.
- **Reddedilen:** eşiği sonuca bakarak seçmek.

## Sahibin vereceği kararlar

1. Bu taslakların DECISIONS'a ön kayıt olarak yazılması (evet / değişiklik / hayır), madde madde.
2. Ortak kural 2: ölçümler `quantbist-veri` / `snap_daily` üzerinde mi çalışsın (öneri), yoksa canlı `market.db` üzerinde mi?
3. K-T4'ün K-106/K-116 kapsamına girip girmediği (sembol kümesi karşılaştırması getiri hesaplamaz).
4. K-T7 eşiği.

Geri alma: bu dosya yeni ve izlenmeyen bir belgedir; geri almak için commit `git revert` ile geri alınır. Başka dosya değişmedi.
