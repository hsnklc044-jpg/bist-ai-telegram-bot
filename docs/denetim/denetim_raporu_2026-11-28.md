# QuantBIST uçtan uca denetim raporu, 28.11.2026

Sahibin 28.11.2026 akşamki "uçtan uca denetim ve güvenli onarım" görevi için hazırlandı. Koordinatör oturumu, beş paralel salt okunur alt ajan ve üç tur bağımsız kanca denetimiyle yapıldı.
- **Dal:** `denetim/2026-11-28` (171fa9e, v0.99.170 üstünde).
- **Temel etiket:** `denetim-temel-2026-11-28` = canlı 3050572 (v0.99.165).
- **Temel çizgi kopyaları:** `C:\Projeler\QuantBIST-araclar\cikti\denetim\2026-11-28\temel\`.

## 0. Özet

- **73 bulgu.** Kritik 0, Yüksek 9, Orta 33, Düşük 31. Bunların 64'ü kanıtlı, 9'u doğrulama gerektiren şüphe.
- **Grup A (davranışı korur): 51 bulgu.** Yüksek olan 5'inden 4'ü bu dalda onarılıyor (§7.1). B-005, test yazım işi büyük olduğu için onarım haftasına kaldı; listenin geri kalanıyla birlikte tarihli (§7.2).
- **Grup B (sonucu değiştirir): 22 bulgu.** Canlıya alınmaz. 7 K-kararı teklifi olarak sunuldu (§7.3). Önce/sonra karşılaştırması K-106/K-116 gereği 18.12'den önce çalıştırılamaz; yalnız sentetik testle gösterilebilenler gösterildi.
- **En acil:**
  - B-006: 25.12.2026'da Yahoo XU100 mumu gelmezse günlük rapor gitmez ve tarama boşalır. Karar 18.12'ye kadar gerekiyor.
  - B-001 ve B-002: botun zamanlanmış mesajları tek denemede gidiyor ve hata olsa da "gönderildi" diye işaretleniyor. 17 günde 8 mesaj kayboldu.
- **Strateji yolunda kritik açık yok.** Karar anı (t kapanışı → t+1 açılışı), sinyal düzeyinde geleceğe bakma, holdout kesimi, walk-forward seçimi ve istatistik formülleri doğru bulundu. Araştırma tarafındaki sorunlar karşılaştırma ölçütü, motor muhasebesi ve evren seçimi tanımlarında (B-007, B-008, B-009).

## 1. Güvenlik kuralları ve sınırlar

- Durum sabitlendi. Dal açıldı, canlı commit etiketlendi ve etiket uzakta okundu. Yapılandırma, son araştırma çıktıları, paket listesi ve görev tanımları kopyalandı. `.env` okunmadı ve kopyalanmadı.
- Canlı süreçler durdurulmadı. Canlı yapılandırma, veri ya da log değişmedi. Git geçmişi yeniden yazılmadı.
- Telegram ya da emir yolu çalıştırılmadı. SQLite yalnız `mode=ro` ile okundu. Veri kaynaklarına istek atılmadı; yalnız resmî Borsa İstanbul takvim PDF'leri okundu.
- **Backtest yeniden çalıştırılmadı.** K-106 ve K-116, 18.12.2026'ya kadar getiri ve strateji hesabını yasaklıyor; CLAUDE.md ölçümden önce ön kayıt istiyor.
  - Temel çizgi son gerçek araştırma çalışmasıdır (14.11.2026 14:26).
  - Grup A düzeltmelerinde "backtest metriği değişmedi" kontrolü sonuç karşılaştırmasıyla değil, şu üç yolla yapıldı: (1) değişikliğin strateji, sinyal ve backtest dosyalarına dokunmadığı fark listesiyle, (2) tam test paketi ve (3) `tests/golden.py` regresyon testleriyle.
- **Canlıya aktarım yok.**
  - Kurulum kapısının 3. satırı (SLO bekletmesi) en geç 01.12'ye kadar kapalı.
  - Grup A dalda bekler; kapı açılınca birer birer, seans dışında kurulur.
  - Grup B, onaylı bir K-kararı olmadan canlıya alınmaz.
- **Bu görev sırasında getirilen bir yanlış pozitif, robot turundan önce giderildi.** Canlı koruma kancasının bugünkü sıkılaştırması (S50) tırnaklı `cd` ve değişkenli yol kullanan olağan komutları reddediyordu (bkz. §6). 20:26 robot turundan önce düzeltildi ve gerçek ortamda denendi.

## 2. Envanter (171fa9e)

Bileşen haritası: ~210 Python dosyası, ~35 bin satır, 218 test dosyası, 2090 test.

| Bileşen | Yer | Not |
|---|---|---|
| Veri alma, temizleme | `core/market/` (25 dosya, 5.005 satır): provider, store, quality, corrections, calendar, kap, macro, crosscheck, official | Yahoo `auto_adjust=True`; resmî Borsa İstanbul dosyaları `official.db` |
| Sinyal ve strateji | `core/signals/`, `core/strategy/`, `core/analytics/`, `core/screen/`, `core/ml/` | |
| Risk, pozisyon | `core/strategy`, `core/ledger/` (sanal emir; gerçek emir yok, K-54) | |
| Backtest, walk-forward | `core/backtest/` (16 dosya), `core/research/` (8 dosya) | K-116: kural testi 18.12'ye kadar durdurulmuş |
| Zamanlanmış işler | `bot/scheduler.py`; Windows görevleri (Bot, Guncelle, Gunluk Rapor, YerelIlerleme); Claude görevleri (robot, hazırlık, merkez, kapanış); GitHub Actions (16 akış) | |
| Telegram botu | `bot/` (12 dosya), `core/reports/daily.py` (rapor gönderimi) | |
| Raporlama | `core/reports/` (22 dosya; SLO, sağlık, haftalık, S4 kararı) | |
| Kurulum | `scripts/surum_kapisi.py` (kapı), `scripts/guncelle.py` (güncelleyici, :40) | |
| Yedek | `core/backup.py`, dr-drill akışı | |
| Ders defteri | `cikti/DERS_DEFTERI_TASLAK_1911.md`, `docs/DERS_DEFTERI.md` | |
| Loglar | `logs/` (quantbist.log ×3, runs.csv, heartbeats.csv, telegram_giden.jsonl, haftalik_slo) | |
| Yapılandırma ve gizli anahtar | `core/config/`, `core/infrastructure/settings.py`, `.env` | `.env` izlenmiyor; okunmadı |

## 3. Temel çizgi

- **Testler:** 171fa9e'de `pytest` (CI ayarlarıyla, `-W error::EncodingWarning`) 2088 geçti, 2 atlandı, 649 alt test geçti, 249 sn sürdü; ruff temiz. Kanıt: `temel/pytest_171fa9e.txt` (28.11.2026 19:21:21). CI 46113217858 success (dört iş).
- **Son backtest** (`temel/runs/2026-11-14_14-26`; özet 28.11 çalışmasının `history.txt` dosyasında). Geçmiş üyelik, dönem 2023-08-01 – 2026-10-30:

  | Strateji | Yıllık |
  |---|---|
  | Bot sinyali | +9,8% |
  | Bot sinyali + rejim | +8,1% |
  | Trend kuralı | +37,3% |
  | Momentum 6 ay, en iyi 10 | −13,8% |
  | Momentum + rejim | −13,5% |
  | Momentum walk-forward | +14,6% |
  | XU100 al-tut | +13,3% |

  Hiçbiri "anlamlı" değil (0/13 çalışma).
  - İşlem sayısı ve toplam maliyet bu çıktılarda ayrı satır olarak yok; maliyet toplamı raporlanmıyor (bkz. B-036).
  - 21.11 ve 28.11 çalışmalarında kural testi adımı K-116 gereği durduruldu; yalnız veri adımları çalıştı.
- **Zamanlanmış görevler, son 7 gün** (`temel/zamanlanmis_gorevler_7gun.md`):
  - Claude robot ve bakım görevlerinin hepsi "succeeded". 23–24.11'de haftalık kota %70'in üstünde olduğu için iş yapılmadı.
  - Windows'ta Bot 22.11 14:45'ten beri çalışıyor. Güncelleyici ve Günlük Rapor görevleri 0 ile bitiyor. YerelIlerleme ölü (B-073).
  - Bot işlerinde istisna 0, ERROR 0. 21:00 robot özeti 22, 23 ve 24.11'de gönderilemedi (B-001).

## 4. Bulgular: kanıtlı

Kimliklerin sırası önem sırasıdır. "Kaynak" sütunu alt ajan raporundaki kimliktir: ORT ortam, TST test, VER veri, ARS araştırma, CAN canlı akış. Satır numaraları 171fa9e'ye göredir.

### 4.1 Yüksek

| Kimlik | Grup | Yer | Koşul → etki | Kanıt | Kaynak |
|---|---|---|---|---|---|
| B-001 | A | `bot/application.py:37-48, 56`; `bot/scheduler.py` gönderimleri | Botun zamanlanmış mesajları tek denemede ve 5 sn zaman aşımıyla gidiyor. Ağ takılınca mesaj bir daha denenmiyor. 21:00 robot özeti 17 akşamın 7'sinde gitmedi; tek sağlık uyarısı (24.11 20:00) gitmedi. Tek uyarı kanalı Telegram (S2). | `logs/telegram_giden.jsonl` "başarısız": 14, 18, 19, 20, 22, 23, 24.11 21:0x; 24.11 20:00:21. Rapor yolu 3 deneme ve 30 sn ile 58/58 iletti. | CAN-1 |
| B-002 | A | `bot/scheduler.py:183, 188, 200-205`; `core/reports/s4_decision.py:170-179`; `core/infrastructure/power.py:60-63` | "Gönderildi" durumu gönderimden önce yazılıyor. Gönderim düşerse uyarı 3 gün tekrar gitmiyor ve sıradaki uyarılar da düşüyor. S4/S5 kararı ile pil uyarısı tek seferlik. | `quantbist.log.1:30247-30248`; outbox 24.11 20:00:21 "başarısız" iken durum "gönderildi". | CAN-2 |
| B-003 | A | `core/reports/daily.py:589, 596, 568, 1352-1355, 960`; `scripts/bildir.py:30`; `scripts/guncelle.py:138-141` | Telegram 400, 401, 403 ya da 404 döndüğünde token içeren URL hata metnine giriyor. Bu metin quantbist.log, daily log, runs.csv (yani her yedek) ve sahibin sohbetine yazılıyor. 400/403'te token hâlâ geçerli. | httpx 0.28.1 `HTTPStatusError` metni URL'yi içeriyor (denendi). Bugün loglarda 0 eşleşme; olay yaşanmadı. | ORT-1 |
| B-004 | A | `core/infrastructure/settings.py:21`; `tests/conftest.py:4`; `tests/write_guard.py:22-45`; `scripts/setup.ps1:16, 50`; `scripts/verify.ps1:21` | Test paketi kurulum klasöründe gerçek `.env` ile koşabiliyor: BOT_TOKEN, CHAT_ID ve BACKUP_DIR test sürecine giriyor. Yamasını unutan tek bir test gerçek sohbete mesaj ya da gerçek yedek klasörüne yazı gönderebilir. | `logs/setup_report.txt` 03.11.2026 15:13 (paket canlıda koşmuş). conftest yalnız QUANTBIST_LOG_FILE'ı boşaltıyor. | TST-1 |
| B-005 | A | `scripts/surum_kapisi.py:235-332`; `scripts/guncelle.py:242-427`; `.github/workflows/ci.yml:27` | Kapının birleşik akışı (0–8 koşulları, kilit, push) ve güncelleyici akışı (yedek, deneme kopyası, durdur, ileri sar, geri al) hiç sınanmıyor. `scripts/` kapsam ölçümünde değil. | Testlerde `kapi.main(`, `g._main(`, `start_bot`, `robocopy` çağrısı yok. | TST-2 |
| B-006 | B | `core/reports/daily.py:375, 976-977, 1207, 1243`; `core/screen/engine.py:125, 136` | Yahoo 25 Aralık seansında XU100 mumu vermiyor, hisseleri veriyor. 25.12.2026 raporu "veri bayat" diye gitmez; 25.12 /tara ve 28.12 sabah tablosu bütün hisseleri dışarıda bırakır. | `market.db`'de XU100 için 2023, 2024 ve 2025'in 25 Aralık'ı yok; `official.db`'de o günlerde 541, 573 ve 592 işlem var. 28.11 tam indirmede XU100 "Eksik 3". | VER-1 |
| B-007 | B | `core/market/provider.py:96`; `core/backtest/universe.py:19`; `stats.py:53-56`; `research.py:223`; `a4.py:76, 86`; `forward.py:150-158`; `card.py:172-184` | Hisseler temettü dahil (toplam getiri) geliyor, karşılaştırma ölçütü XU100 ise fiyat endeksi. Fazla getiri, temettü verimi × piyasada kalma oranı kadar yukarı kayıyor. Etkilenenler: birincil ölçüt, a3/a4 kapıları, K-93 ve /tara karnesi. | `auto_adjust=True`, `BENCHMARK = "XU100.IS"`; RESEARCH_LOG.md:153, MODEL_6_12_AY.md:53 | ARS-1 |
| B-008 | B | `core/backtest/engine.py:231-252, 287-291`; `rules.py:187-218`; `a4.py:8-9` | Motor tutulan pozisyonu yeniden boyutlandırmıyor. H4, H5 ve A3-H1 ön kaydındaki "her ay eşit ağırlık" uygulanmıyor; portföy eşit başlıyor, sonra ağırlıklar kayıyor. | `budget = min(slot, cash)`; açık pozisyonlar yeniden dengeleme dışında (engine.py:287) | ARS-2 |
| B-009 | B | `core/backtest/research.py:84`; `run.py:46-57`; `core/market/quality.py:331-340` | Tarama evreni holdout mumları dahil tüm veriyle kuruluyor (300 mum şartı, ±%20 sıçrama). Holdout verisi evreni belirliyor; bu K-22 ihlali. PAHOL yaklaşık 29.01.2027'de evrene girer. | `tradable_symbols` `before` almadan çağrılıyor. Sınanan yalnız `load_frames` (test_holdout.py:16-28). | ARS-3 |

### 4.2 Orta

| Kimlik | Grup | Yer | Koşul → etki | Kanıt | Kaynak |
|---|---|---|---|---|---|
| B-010 | A | `tests/test_verify.py:11, 16`; `bot/application.py:132` | Gerçek Telegram sohbet kimliği herkese açık depoda ve her açılışta INFO logunda. Kişisel kayıt kuralına aykırı. | Değer 7 commit'te geçiyor; `quantbist.log.1` ve `.2`'de 69 satır. Değer rapora yazılmadı. | ORT-2 |
| B-011 | A | Etkin kanca `C:\Projeler\QuantBIST-araclar\hooks\canli_koruma.py`; depo kopyası `scripts/hooks/canli_koruma.py` (v0.99.163) | Etkin kanca sürüm denetiminde değil. Depo kopyası eski ve S7/S50 korumalarını içermiyor; CI eski sürümü test ediyor. | 200 ref'in hiçbirinde etkin sürüm yok. `cp … canlı` komutunu depo kopyası geçiriyor, etkin kopya reddediyor. | ORT-3 |
| B-012 | A | `bot/handlers.py:219-241`; `bot/scheduler.py:68, 243-244`; `scripts/surum_kapisi.py:124` | ERROR'lar Telegram'a genel olarak gitmiyor (K-70); yalnız rapor, yedek ve tükenen tekrar denemeleri bildiriliyor. Kapı yfinance'ın kendi ERROR satırlarını da sayıyor. | `quantbist.log.2`'de 560, `.1`'de 405 ERROR satırı; 16.11'de 253 yfinance ERROR satırı. | ORT-4 |
| B-013 | B | `core/screen/ai.py:67-68`; `core/analytics/signals.py:186-192`; `core/market/extended.py:66-68`; `core/ml/signal_filter.py:96-97` | Hisse başına hata yalnız WARNING yazılıp atlanıyor. "Aday yok" ile "hesaplanamadı" ayrılamıyor; model daha az satırla sessizce eğitiliyor (K-70'e aykırı). | Dönen listede hata sayısı yok | ORT-5 |
| B-014 | A | `tests/conftest.py:73-79, 139-140` | Testlerde ağ yalnız health, ping ve macro için kapalı. Yahoo, KAP, İş Yatırım, Telegram ve GitHub için genel engel yok; sahtesini unutan test gerçek ağa çıkar ve çoğu zaman yine geçer. | AST taraması; genel ağ koruması yok | TST-3 |
| B-015 | A | `.github/workflows/ci.yml:26-27`; `core/reports/slo.py:340` | Kapsam kapısı sabit %91. "Hiç düşmez" (CHARTER) karşılaştırması yok ve ölçülen değer kaydedilmiyor; %1'lik düşüş CI'ı yeşil geçirir. | Son ölçüm %92 (11.11, `cikti/devir_2026-11-11/kapsam.txt:182`) | TST-4 |
| B-016 | A | `bot/application.py:102-123`; `tests/test_bot.py:162` | `build_app()` hiçbir testte çalışmıyor; 14 `schedule_*` bağlantısı doğrulanmıyor. Bir satır düşerse iş canlıda sessizce durur. | `schedule_signal_tracking` testlerde hiç geçmiyor | TST-5 |
| B-017 | A | `core/analytics/signals.py:48, 101` | /top hattının doğrudan testi yok: eşik, geçerlilik ve sıralama. | `get_top_signals` yalnız bot/analysis.py'de geçiyor | TST-6 |
| B-018 | A | `tests/test_strategies.py:79-98`; `core/backtest/walkforward.py:77-107` | Walk-forward'da sınanmayanlar: yalnız eğitim penceresiyle seçim, sermaye aktarımı ve "hepsi NaN ise grid[0]". | Tek test var | TST-7 |
| B-019 | A | `tests/test_no_orders.py:62-99`; `core/reports/daily.py:566` | "Emir yok" testi yalnız `X.post(...)` biçimine bakıyor. Takma ad (`post = post or httpx.post`), `request("POST")`, `send` ve `Request(data=)` biçimleri kaçıyor. | Telegram satırı kuralı takma adla atlıyor | TST-8 |
| B-020 | A | `tests/conftest.py:159-171` | Yazma koruması yalnız `data/` ve `logs/` klasörüne bakıyor; izlenen `docs/`, `reports/` ve `cikti/` hedefleri kapsam dışında. | Bugün aktif örnek yok | TST-9 |
| B-021 | A | `core/reports/daily.py:483`; `core/config/alerts.py:24` | Bayatlık eşiği takvim günüyle (5 gün). 1–3 seans geride kalan hisse raporda sessizce kullanılıyor. | `freshness.csv` 23.11'de 116/117, raporda "Veri notları" yok | VER-2 |
| B-022 | A | `core/market/provider.py:92-100`; `store.py:279-291`; `daily.py:995-1000, 1207` | Yahoo indirmesinde tekrar deneme yok (yfinance `retries=0`). Kısmi hata ve geç gelen mum yeniden denenmiyor; 'empty' başarı sayılıyor. | 16.11'de 136, 19.11'de 33 hata; 23.11'de 116/117 iken durum 'incremental' | VER-3 |
| B-023 | A | `core/reports/slo.py:31, 196-237` | "Veri tazeliği" SLO'su dar ve rapor saatine bağlı. Evren dışı hisseler, mumun doğruluğu ve 19:00 sonrası taze veri ölçülmüyor. Doğruluk özetinde dönem yaşı denetlenmiyor. | 24.11 20:04'te 117/117 tazeydi ama 27.11 raporu %75 gösterdi; `price_second_source.json` "period" 2026-10 | VER-4 |
| B-024 | A | `core/reports/daily.py:986, 1201-1217, 1362-1365`; Günlük Rapor görevi PT30M | Tam Yahoo kesintisinde çalışma yaklaşık 38–40 dk sürer; görev öldürülür, runs.csv kaydı ve ping çıkmaz. | Gözlenen deneme süreleri (16.11, 19.11) | VER-5 |
| B-025 | A | `core/reports/daily.py:296-310`; `core/market/update.py:27-37`; `crosscheck.py:193, 276-279` | 75 tarihsel BIST 100 hissesi 28.10'dan beri güncellenmiyor. Resmî karşılaştırma bunu "Yahoo yayımlamadı" diye yazıyor. | `sync` tablosu 2026-10-28 14:31 | VER-6 |
| B-026 | B | `core/market/quality.py:112-126, 187-190` | Kalite raporunun "çoğunluk takvimi" piyasa geneli boşluğu gizliyor: 09.04.2024'te 72, 27.06.2022'de 91 sahte (hacimsiz, düz) mum gösterge ve backtest'e giriyor. | `official.db`'de 09.04.2024'te 550 işlem | VER-7 |
| B-027 | B | `core/screen/filtre_kayitlari.py:126-154` | Filtre sonucu dondurulmuş referans ile ham güncel depoyu karıştırıyor. Arada bedelsiz olursa sahte −%50 sonuç kalıcı yazılır; ilk sonuçlar yaklaşık 18.12'de. | Kod yolu; bugün 21 kayıt depoyla birebir | VER-8 |
| B-028 | B | `research.yml:58-65`; `store.py:137-139, 254`; `walkforward.py:71` | Haftalık araştırma her hafta boş depoya `now−5y`'den indiriyor; veri başlangıcı her hafta kayıyor. WF ısınması eğitimi kısaltıyor (7 pencerenin 6'sında 63 gün seçilmiş); sonuç yeniden üretilemiyor. | `update.txt:3, 6`; `research.txt:40-46` | ARS-4 |
| B-029 | B | `core/reports/daily.py:928`; `expectations.py:73-117`; `forward.py:335-343` | K-93 canlı kaydı ile referansı farklı evrenleri karşılaştırıyor (117 hisse ve o günkü BIST 100). | `log_daily_scores(load_universe())` ve `_universe("pit")` | ARS-5 |
| B-030 | B | `dip_study.py:88-96`; `signal_filter.py:256-263`; `k64_forward.py:5-38` | Güven aralığı örtüşen etiketlerde günleri bağımsız sayıyor (iid bootstrap). Aralık dar çıkıyor; yanlış "GEÇTİ" olasılığı %5'in üstünde. | `ml_filter.py`'de (K-77) düzeltilmiş, buralarda değil | ARS-6 |
| B-031 | B | `card.py:179-184`; `forward.py:146-158`; `expectations.py:55-57` | K-75 Karar 2 (tabanda kilitli günde çıkış dolmaz) bu üç yerde uygulanmıyor; getiri yukarı kayıyor. | Kod satırları | ARS-7 |
| B-032 | B | `features.py:73`; `signals/store.py:254` | ML etiketi sabit %2 stop kullanıyor, defter ve kart izleyen stop. Docstring ikisini "aynı kural" diye anlatıyor. | Kod satırları | ARS-8 |
| B-033 | B | `engine.py:335`; `overfit.py:39-67`; `research.py:137`; `walkforward.py:79-81` | Sharpe ve DSR nominal getiriyle ve risksiz faiz 0 alınarak hesaplanıyor. Nakitte bekleyen seçim yanlı; 7 pencerenin 7'sinde "rejim kapalı". | `research.txt:2, 13, 18, 22, 26` | ARS-9 |
| B-034 | B | `research.py:180, 259`; `experiments.py:128-131` | DSR'de deneme sayısı N=6. Gerçek sayı en az 13 kural + 18 ızgara; K-93 (4) "N = 14" diyor. DSR yukarı kayıyor. | `RESEARCH_LOG.md:95`; `DECISIONS.md:110` | ARS-10 |
| B-035 | A | `tests/test_backtest.py`; `engine.py:347-364` | Muhasebe değişmez testi yok: özsermaye = nakit + pozisyon, Σ K/Z = özsermaye değişimi, gidiş-dönüşte 2 maliyet, nakit ≥ 0. Maliyet toplamı raporlanmıyor. | `tests/golden.py` yalnız regresyon | ARS-11 |
| B-036 | A | `bot/scheduler.py:39, 676-677`; pil izleme yalnız 171fa9e'de | Pilde uyku: 18:30 raporu 20:04'e kaldı. 20:00 denetimi uyanış sonrası telafiden önce çalışıp alarm üretti, o alarm da gitmedi. Tekrar eden hata (DERS #18, #31, #35, #40). | `heartbeats.csv` 24.11 13:45 → 19:57 boşluk; `runs.csv` 20:04 | CAN-3 |
| B-037 | A (sahip adımı) | Claude robot görevleri (jitter ile 20:26, 21:18, 22:28); `surum_kapisi.py:45` | Robot birleştirmeleri bir güncelleyici turu geç kuruluyor. 22:28 turunun kurulumu 23:40'a düşüyor ve K-122 sınırıyla çakışıyor (22 ve 23.11: 23:50). DERS #19 açık. | `list_task_runs`, güncelleyici logları, OTONOM_RAPOR | CAN-4 |
| B-038 | A | `core/infrastructure/ping.py:28, 64-70` | Ağ hataları akşam yoğunlaşıyor; ping günlüğü yalnız hata sınıfını yazıyor (TLS, DNS ve TCP ayrılamıyor). ConnectTimeout denemeleri 70–100 sn sürüyor. | 228/5030 ping hatası; 01–07 arası 0, 18–23 arası %10–16 | CAN-5 |
| B-039 | A (guncelle.py: sahip yazısı) | `scripts/guncelle.py:152-164, 311-314` | GitHub 403 kota yanıtı "ağ yok" sayılıyor: 3 kez daha soruluyor, sahibe haber gitmiyor, kurulum bir saat kayıyor. | `guncelle_20261121-2140.log:1-4` | CAN-6 |
| B-040 | A (kapı eşiği: sahip kararı) | `scripts/surum_kapisi.py:119-128` | Kapı satır 2 paylaşılan logdaki herhangi bir ERROR'da (yfinance dahil) botun yeniden başlamasına kadar kapalı kalıyor. | DERS #9 ve #11; 19.11 elle yeniden başlatma | CAN-7 |
| B-041 | A (guncelle.py: sahip yazısı) | `QuantBIST_Bot.xml`; `guncelle.py:223-271` | Ölen botu yeniden başlatan bir bekçi yok. 20:00, 21:00 ve yedek işleri çalışmaz. | 16.11 23:01 → 23:20 elle başlatma | CAN-8 |
| B-042 | A | `C:\Projeler\QuantBIST-araclar\scripts\sistem_kontrol.py:178-181`; `durum.py:26-28, 141-147` | git başarısız olunca "canlı SHA ve sürüm" ✅ çıkıyor (`'' == ''`); K-127 (3)'e aykırı. Ayrıca sayım satırı "sorunlu" listesine giriyor ve yedeğin hiç olmaması kırmızı sayılmıyor. | Sahte durum.json ile `k_bot` ✅ (denetçinin scratchpad dosyası) | S52 3. denetim #8, #11 |

### 4.3 Düşük

| Kimlik | Grup | Yer | Koşul → etki | Kaynak |
|---|---|---|---|---|
| B-043 | B | `core/ledger/paper.py:189-228`; `service.py:175-176` | Fiyat okuma hatasında sanal emir anlık görüntüsü ve risk payı sessizce boş kalıyor. | ORT-6 |
| B-044 | A | `outbox.py:85-86, 127`; `screen/command.py:244, 443, 526`; `bot/analysis.py:153`; `macro.py:382` | İzlenebilirlik kayıtları ve kullanıcıya görünen bloklar iz bırakmadan düşebiliyor (51 BLE001 ve 3 S110 noqa ile susturulmuş). | ORT-7 |
| B-045 | A | `core/market/hourly.py:91`; `provenance.py:417` ve diğerleri (DTZ005=21, DTZ011=14) | Saat dilimsiz zaman: CI'daki köken kaydı UTC; kayıt biçimleri karışık. PC'de bugün hata yok. | ORT-8 |
| B-046 | A | `requirements.txt`; `requirements-dev.txt`; `Dockerfile:11-12`; `ci.yml` | Doğrudan kullanılan requests, bs4, joblib ve httpx bildirilmemiş. Geliştirme araçları sabitlenmemiş ve üretim imajında. Actions yalnız ana sürüm etiketiyle; `permissions:` yok. | ORT-10 |
| B-047 | A (sahip adımı) | `.venv/pyvenv.cfg` 3.11.8; CI ve Docker son 3.11.x | Python yama sürümü sabit değil; PC eski yamada (zipfile CVE-2024-8088, etkisi şüphe). | ORT-11 |
| B-048 | A | `.dockerignore:13`; `daily.py:774, 803-807` | Docker imajında `scripts/` yok; Cuma model kontrolü sunucuda hep "DOĞRULANAMADI". | ORT-12 |
| B-049 | A | `tests/test_pull_backups.py:35`; `test_backup_restore.py:233` | Atlanan 2 test Windows'ta hep atlanıyor; PC'ye yedek çekme davranışı sınanmıyor. | TST-10 |
| B-050 | A | `daily.py:594`; `tests/test_write_safety.py` | Telegram 429 dalı için test yok; `retry_after` kullanılmıyor. | TST-11 |
| B-051 | A | `tests/test_surum_kapisi_ci_yedek.py:31-32` | `raising=False` yamaları sessizce boşa düşebilir; test gerçek GitHub'a gider. | TST-12 |
| B-052 | A | `scripts/bildir.py`; `tests/test_bildir.py` | `bildir.main` hiç çalışmıyor; güncelleyicinin tek Telegram kanalı bozulursa sessiz kalır. | TST-13 |
| B-053 | B | `quality.py:93-94` | Yahoo geçmişi 12 halka arzda resmî ilk işlemden geç başlıyor (INVES 741 gün); sistem yakalamıyor. Raporlama kısmı A. | VER-9 |
| B-054 | A | `core/market/triage.py:35-76` | Kurumsal işlem triyajı İş Yatırım kapalıyken hiç "güçlü" öneri üretemiyor; resmî kod kullanılmıyor. | VER-14 |
| B-055 | A | `kap.py:144-155`; `macro.py:143-147` | KAP ve TÜFE çağrılarında tekrar deneme yok; TÜFE hatası iz bırakmıyor. | VER-15 |
| B-056 | B | `engine.py:271-298`; `walkforward.py:92-95` | Açık pozisyonun tasfiye maliyeti işlem listesinde var, eğride yok: 461.939 TL ile 462.048 TL arasında 109 TL fark. | ARS-12 |
| B-057 | B | `engine.py:232, 245, 289`; `score.py:72-87` | Eşit rankta seçim ters alfabetik; kesirli adet; tavan açılışında alım (diğer modüller "dolmadı" sayıyor). | ARS-13 |
| B-058 | B | `card_study.py:177-183`; `hourly.py:88-90`; `engine.py:381-383`; `membership.py:71-80` | Yardımcı ölçümlerde bugünkü BIST 30 listesi geçmişe uygulanıyor; al-tutta `bfill`. | ARS-14 |
| B-059 | B | `stats.py:28, 86`; `expectations.py:84` | Fazla getiri aritmetik ortalama × 252; %99,2 düzeyinde 2000 örnek; `period_end` her ufukta aynı. | ARS-15 |
| B-060 | A | `bot/handlers.py:80-81, 198-206` | Kayıp mesajlar hiçbir kontrolde görünmüyor; 10 dk içindeki ikinci hata loglanmıyor. GUN_SONU 22–24.11 "kırmızı yok" dedi. | CAN-9 |
| B-061 | A (guncelle.py) | `guncelle.py:362-369, 426-427`; `bildir.py:30` | Başarısız sürüm her saat yeniden test edilip bildiriliyor (21.11'de 11 aynı mesaj); kaynak yanlış kaydediliyor. | CAN-10 |
| B-062 | A | `apscheduler` varsayılanları; `scheduler.py:253, 491, 512, 609` | Dört işte kaçırma payı 1 sn; 02:30 resmî içe aktarımın telafisi yok. | CAN-12 |
| B-063 | A (sahip adımı) | Windows görevi QuantBIST-YerelIlerleme | Ölü görev: tetiği 10.11'de bitti, hâlâ Ready. Elle çalışırsa canlıda git status çalıştırır. | CAN-14 |
| B-064 | A (sahip ya da Merkez) | Claude görev metinleri | Görev metinleri ile cron uyuşmuyor: olgunluk 08:30 ölçümü 25.11'den beri yok; hazırlık ve kapanış saatleri farklı. | CAN-15 |

## 5. Şüpheler (doğrulama gerekir)

| Kimlik | Grup | Yer | Şüphe | Doğrulama yolu | Kaynak |
|---|---|---|---|---|---|
| Ş-1 | A | `core/infrastructure/logger.py:45-50` | Çok süreçli RotatingFileHandler'da döndürme başarısız olursa kayıt kaybı; güncelleyici logları hiç temizlenmiyor (447 dosya). | Windows CI'da iki süreçli deneme | ORT-9 |
| Ş-2 | A | Üretimde 119 örtük "şimdi" çağrısı; 11 test satırı | Seans günü, yarım gün ya da yıl sonunda kırmızıya dönen gizli test. | Sabit saatli CI matrisi | TST-14 |
| Ş-3 | A | `tests/test_screen_engine.py:261-281` | Süre testi pilde ya da yavaş PC'de deneme kopyasını kırmızı yapar (17.11'de 10,45 sn). | Yalnız CI'da koşturma | TST-15 |
| Ş-4 | B | `daily.py:1192`; `macro.py:272-273` | TCMB bülteni yayından önce sorulursa 404 kalıcı "yok" diye önbelleğe yazılır. | Saat korumalı test | VER-10 |
| Ş-5 | A | `store.py:137-139, 249-254` | Tam yeniden indirme geçmişi doğrulamadan siliyor; Yahoo kısa seri dönerse 5 yıl kısalır. | Sahte sağlayıcıyla test | VER-11 |
| Ş-6 | B | `store.py:33-34, 208-218` | Fiyat düzeltme kontrolü yalnız kapanışa bakıyor (%0,5, 10 gün). | Kasım resmî dosyası gelince | VER-12 |
| Ş-7 | B | `calendar.py:39`; `store.py:194-205` | 18:15–18:25'te indirilen mum kapanış seansını içermeyebilir (Yahoo gecikmesi). | sync saatine göre yeniden indirme testi | VER-13 |
| Ş-8 | A | `daily.py:594-602`; `bot/common.py:10-24`; `trust.py:164-173` | Telegram sınırları: 429'da `retry_after` okunmuyor; not eklenince parça 4096'yı aşabilir. | Birim testleri | CAN-11 |
| Ş-9 | A | `surum_kapisi.py:263, 316-332`; robot.lock | Kilitlerde PID ve yaş yok; git push ve fetch'te zaman aşımı yok. | Ölü PID'li kilit testi | CAN-13 |

## 6. Bugün yapılan düzeltmeler

Denetimden önce ve denetim sırasında, araçlarda ve kayıtlarda yapıldı. Kanıtlar KUSURLAR.csv'de.

| Kimlik | Ne | Dosya | Test | Durum |
|---|---|---|---|---|
| S40 | 47 eski dal `arsiv/<dal>` etiketiyle arşivlendi (yerel dal silindi, uzak dal duruyor) | `scripts/dal_arsivle.py` | 3, sonra 6 test | kapandı |
| S51 | Dal arşivleme koruması: GEÇERLİ satırı okunamazsa durur; zincirin üstüne kurulan, son 3 günde commit alan ya da KUSURLAR'da geçen dalları korur | `scripts/dal_arsivle.py` | 6 test | düzeltildi, ikinci göz bekliyor |
| S7, S50 | Canlı koruma kancası şunları engelliyor: canlıya worktree, kopyalama, yönlendirme, göreli yazma, canlı ağaçta git checkout/pull/add/commit/stash, python ve .NET ile canlı yola yazma, 20000 karakterden uzun canlı komut. Türkçe karakterde çöküp her korumayı düşüren kodlama hatası giderildi. 3. denetimin yanlış pozitifleri (tırnaklı cd, değişkenli yol, heredoc'lu tee) ve üstel regex de giderildi. | `hooks/canli_koruma.py` (depo dışında, bkz. B-011) | 12 test; gerçek ortamda 4 deneme | düzeltildi, 4. ikinci göz bekliyor |
| S52 (kısmi) | Sistem kontrolünde güç sayımı yeşil tik yerine "📊 sayım"; `--yazma` belgesi | `scripts/sistem_kontrol.py` | 17 test | kısmi; kalanı B-042 |
| S53 | Kayıt tutarsızlıkları: eski "EN GÜNCEL" etiketleri, S40 yerel/uzak notu, SINIF2 kanıtı, Z2, S3/S6/S11 tarihleri, KARARLAR 10 | kayıtlar | – | kapandı |
| S54 | Tahmini saat taraması CSV, denetim ve bellek dosyalarını kapsıyor; "yaklaşık 19:08" gibi sözcüklü tahmini de yakalıyor (3. tekrar) | `scripts/saat_tara.py`, `rapor_ekle.py` | 20 test | düzeltildi, ikinci göz bekliyor |
| S49 | Yedek her gün (hafta sonu ve tatil dahil), saklama 42 | `claude/yedek-hergun-2811` a0365b3, v0.99.172 | 2092 test; CI 46162069441 ve dr-drill 46162069438 success | dalda, TEK BAŞINA |

## 7. Onarım planı

### 7.1 Grup A, şimdi (bu dalda, bulgu başına ayrı commit)

Her düzeltme sırası: hatayı gösteren test kırmızı → en küçük düzeltme → ilgili testler → ortak bileşense tam paket → strateji, sinyal ve backtest dosyalarına dokunmadığının fark kontrolü → geri alma notu (§10).

| Kimlik | Dosyalar | Durum |
|---|---|---|
| B-003 (token sızıntısı) | `core/reports/daily.py`, `scripts/bildir.py` | bu oturumda |
| B-004 (test ortamı yalıtımı) | `tests/conftest.py` | bu oturumda |
| B-001 + B-002 (bot gönderimi: tekrar deneme, gönderdikten sonra işaretleme) | `bot/application.py`, `bot/scheduler.py` | bu oturumda (kullanım hakkı yeterse; değilse 29.11) |
| B-042 (sistem kontrolü yanlış yeşil) | `C:\Projeler\QuantBIST-araclar\scripts\sistem_kontrol.py` (araç) | bu oturumda |

Kurulum: kapı satır 3 açıldıktan sonra zincirin sırasında, seans dışında. Bu dal 171fa9e'nin üstünde olduğu için .171 ve .172 TEK BAŞINA paketlerinden önce kurulabilir. Bu durumda .171/.172 bu dalın ucuna `cherry-pick -x` ile yeniden hazırlanır (geçmiş yeniden yazılmaz).

### 7.2 Grup A, onarım haftası listesi (tarihli)

| Hedef | Kimlikler | Not |
|---|---|---|
| 29.11–01.12 | B-010 (sahte sohbet kimliği), B-011 (etkin kancayı depoya al), B-016, B-019, B-050, B-052, B-062 | Yalnız test ya da küçük kod |
| 02.12–05.12 | B-005 (kapı ve güncelleyici akış testleri), B-012, B-014, B-015, B-017, B-018, B-020, B-021, B-022, B-024, B-036, B-038, B-060 | Ortak bileşen: tam paket |
| 06.12–12.12 | B-023, B-025, B-035, B-044, B-045, B-046, B-048, B-049, B-051, B-054, B-055, Ş-1, Ş-2, Ş-3, Ş-5, Ş-8, Ş-9 | 12.12'ye kadar riskli canlı değişikliği yok (Aralık planı) |
| Sahip adımı | B-037 (robot görev saatleri), B-039, B-041 ve B-061 (`guncelle.py`), B-040 (kapı eşiği), B-047 (Python yaması), B-063 (ölü görev), B-064 (görev metinleri) | Zamanlanmış görev ve güncelleyici değişikliği sahibin yazısıyla |

### 7.3 Grup B, K-kararı teklifleri (taslak; canlıya alınmaz)

Ortak not:
- Önce/sonra karşılaştırması strateji ya da getiri hesabı gerektiriyor. K-106/K-116 gereği 18.12.2026'dan önce çalıştırılamaz. Her teklif önce `on-kayit` ile DECISIONS'a yazılır; karşılaştırma 18.12 sonrası tek denemeyle yapılır.
- Farkın kaynağı her teklifte yazılıdır.
- Yalnız K-T1 sentetik testle şimdi gösterilebilir.

1. **K-T1 (B-006, acil): XU100 eksik seansta rapor ve tarama günü.**
   - Öneri: takvime göre beklenen seansta evrenin en az %98'inde mum varsa rapor günü ve `engine.latest` o seans olur. XU100 önceki kapanışla doldurulur ve "XU100 eksik" notu eklenir.
   - Fark yalnız XU100'ün eksik olduğu seanslarda oluşur: son 3 yılda 3 seans, her biri 25 Aralık.
   - Önce/sonra: sentetik test (hisselerde 25.12 var, XU100'de yok) eskiyle "stale", yeniyle "sent".
   - Karar: 18.12'ye kadar. Kurulum: 24.12'den önce.
2. **K-T2 (B-007, B-033, B-059): karşılaştırma ölçütü ve risk düzeltmesi.**
   - Öneri: fazla getiri XU100 getiri endeksiyle (`official.indices`, K-86) hesaplanır. Sharpe, DSR ve WF seçimi politika faizli nakde göre fazla getiriden yapılır. Log fazla getiri kapısı, en az 20.000 bootstrap örneği.
   - Fark: temettü verimi × piyasada kalma oranı ile oynaklık farkı (σs² − σb²)/2.
   - Karar: a4'ten (27.04.2027) önce.
3. **K-T3 (B-008, B-056, B-057): motor muhasebesi.**
   - Öneri: aylık yeniden dengeleme (H1, H4, H5 için); tasfiye maliyetinin eğriye yansıması; eşitlik kırma anahtarı (TL hacmi); tam lot; tavan açılışı için tek kural.
   - Fark: kayan ağırlık yerine eşit ağırlık; eğride en fazla %0,15 × piyasada kalma oranı; küçük paylarda sıfır adet.
4. **K-T4 (B-009, B-028, B-029, B-058, B-026, B-053): evren, veri penceresi ve sızıntı.**
   - Öneri: `tradable_symbols(..., before=HOLDOUT_START)`; sabit veri tabanı (`min(HISTORY_FLOOR, now−5y)`) ya da dondurulmuş görüntü (K-80); tek evren seçici; geçmiş üyelik; resmî seans takvimi; 72 + 91 sahte mumun atılması.
   - Fark: holdout'un evrene etkisi, haftalık kayan başlangıç, evren farkı.
5. **K-T5 (B-030, B-034): istatistik.**
   - Öneri: tarih bloklu bootstrap (blok en az 2 × ufuk); DSR'de N = kayıtlı toplam deneme sayısı + ızgara.
   - K-80'in dondurduğu kod değişmez; ek bilgi satırı olarak eklenir.
6. **K-T6 (B-031, B-032, B-027, Ş-4, Ş-6, Ş-7): dolum ve etiket kurallarının birliği.**
   - Öneri: ortak giriş/çıkış dolum yardımcısı (kilitli gün); ML etiketi izleyen stop; filtre sonucunun iki ucu da düzeltilmiş seriden; TCMB saat koruması; düzeltme ve son mum yeniden indirme kuralları.
7. **K-T7 (B-013, B-043): hesaplanamayan hisse sayısı sonuca yazılır.**
   - Öneri: tarama, model ve sanal emirde "N hisse hesaplanamadı" yazılır; oran bir eşiği aşarsa sonuç "DOĞRULANAMADI" olur.
   - Eşik sahibin kararıdır.

## 8. Kontroller

**Tamamlanan:**
- Envanter, temel çizgi (testler, son backtest, görevlerin 7 günü) ve bağımlılıklar (lock = canlı freeze, kırık gereksinim yok).
- Ortam değişkenleri: yalnız adlar. Saat dilimi: Turkey Standard Time.
- ruff, yutulan istisnalar (54 yer).
- Gizli bilgi: HEAD ve 903 commit'lik geçmiş taraması; gerçek token yok. Loglarda gizli bilgi: 0 eşleşme.
- Test envanteri (2090), modül atıf haritası, sıra bağımlılığı (son 100 CI koşusu).
- Veri: yinelenen ve eksik bar taraması (242.956 satır; tekrar 0, hafta sonu mumu 0). Takvim: 2026 resmî EK-3 ile birebir; yarım günler 19.03, 26.05 ve 28.10. Bölünme ve temettü yolu.
- Araştırma: karar anı, shift/rolling, holdout kesimi, WF seçimi, CPCV, üyelik, Bonferroni, DSR/PSR/PBO formülleri, maliyet ve saklı tabloların aritmetiği.
- Canlı akış: zamanlama haritası ve çakışmalar, 7 gün süreleri, kilitler, Telegram sınırları.
- Bilinen sorunlar: rapor gecikmesi ve TLS kök nedeni (§9).

**Başarısız:** Yok. Kanca denetiminin 1–3. turları bulgu verdi; hepsi düzeltildi, 4. tur bekliyor.

**Çalıştırılamayan:**

| Kontrol | Neden |
|---|---|
| Tip kontrolü (mypy), vulture, bandit, pip-audit | Kurulu değil; paket kurmak yasak. pip-audit CI'da haftalık çalışıyor; sonucu anonim API ile görülemedi. |
| Yerel kapsam ölçümü | pytest-cov kurulu değil. CI yalnız ≥%91 olduğunu kanıtlıyor; iş kaydı anonim erişime 403. |
| Backtest, walk-forward ve önce/sonra metrikleri | K-106/K-116 ve ön kayıt kuralı |
| Veri kaynaklarına canlı istek (Yahoo, KAP, TCMB, İş Yatırım) | 25.12 davranışı, Yahoo gecikmesi ve TCMB 404'ü canlı denenmedi |
| Windows Sistem günlüğü ayrıntısı, Healthchecks geçmişi | Alt ajan okumadı ya da erişim yok |
| Docker imajını derleme | Yapılmadı |
| 2027 bayram günlerinin bağımsız doğrulaması | Borsa İstanbul 2027 tablosunu henüz yayımlamadı |

## 9. Bilinen sorunların kök nedeni

- **Tekrar eden rapor gecikmesi.**
  - 19:00'dan sonra biten tek rapor 24.11 (20:04 → 20:06).
  - Zaman çizelgesi: 13:45 son nabız; 13:47 pil bitti ve bilgisayar uyudu; 19:57 uyanış; 20:00 denetimi alarm üretti ama alarm gönderilemedi; 20:04 rapor StartWhenAvailable ile gitti.
  - Kök neden: bilgisayar pilde uyudu, kod hatası değil (19.11, 21.11, 24.11 ve 25.11'de tekrar etti). Canlıda koruma yok (B-036). Sahibin adımı: pilde uyku ayarı ve şarj bağlantısı.
- **TLS ve ağ hataları.** quantbist.log ×3 (33.294 kayıt) ve 446 güncelleyici logunda SSL, TLS ve CERTIFICATE 0 kez geçiyor. Hata sayıları:

  | Hata | Sayı | Not |
  |---|---|---|
  | ConnectError | 852 | 645'i DNS (getaddrinfo), 04–11.11 kesintileri |
  | ConnectTimeout | 110 | 106'sı ping |
  | ReadError | 38 | |
  | Telegram 502 | 17 | |

  - Tek TLS olayı botun dışında: 22.11 21:20'de robotun git fetch'i SEC_E_UNTRUSTED_ROOT aldı. Wi-Fi o sırada yeniden bağlanıyordu; olay tekrarlamadı.
  - Olası kök neden: akşam saatlerinde kısa süreli tam bağlantı kopması (paket dönmüyor). Wi-Fi mi ISS mi olduğu ayırt edilemiyor; B-038 ile görünür hale gelir.
  - Etki: 8 bot mesajı kayboldu (B-001) ve 228 ping denemesi düştü. Rapor yolu etkilenmedi (58/58).
- **Ders defterindeki açık maddeler:**
  - Hâlâ geçerli: #6, #15 (sessiz robot hatası), #9 (yfinance ERROR kapıyı kilitler, şu an 0 ERROR), #13, #26, #29 (geç sinyal; son 4 gün uyumlu, kurulum günü riski sürüyor), #16, #39 (kuyruk kilidi, sahipte), #18, #31, #35, #40 (pil), #19 (kurulum bir saat geç), #54 (GitHub kotası).
  - Doğru kapatılmış: #27, #46, #49 (TLS).
  - 171fa9e'de düzeltilmiş: #44 (log döndürme); bot dalına henüz girmedi.

## 10. Geri alma

- Her Grup A düzeltmesi bu dalda ayrı commit'tir. Kurulumdan sonra geri almak için ilgili commit `git revert <sha>` ile bot dalına geri alınır (ileri sarma; geçmiş yeniden yazılmaz). Commit'lerin listesi son raporda.
- Araç değişikliklerinin (kanca, `dal_arsivle`, `sistem_kontrol`, `saat_tara`) önceki sürümleri `C:\Projeler\QuantBIST-araclar\cikti\koordinator\yedek\` altında (`*_2811*.py`). Geri almak için dosya geri kopyalanır.
- Kayıt değişikliklerinin önceki halleri aynı klasörde: `KUSURLAR_2811*.csv`, `KARARLAR_2811*.md`, `otonom_kurallar_2811*.md`.

## 11. Durum güncellemesi, 28.11.2026 akşam

Bu bölüm yalnız eklenir.

**Sahip kararları:**

| Karar | İçerik | Kayıt |
|---|---|---|
| K-129 | K-T1 (B-006) onaylandı | KARARLAR 12, 20:12 |
| K-130 | Genel onay; kapsamı K-130'da yazılı | KARARLAR 13, 20:15 |
| K-131 | Süreç kuralları koordinatöre devredildi | KARARLAR 14, 20:17 |
| K-128 | TEK BAŞINA paketlerini koordinatör kurar; guncelle.py ve setup.ps1 hariç | 11:24 ve 19:49 |

**Yapılanlar:**

| Bulgu | Ne yapıldı | Kanıt | Durum |
|---|---|---|---|
| B-003 | Token sızıntısı | 7c0ddb2; 6 test önce kırmızı, sonra yeşil | Dalda |
| B-004 | Testte .env yalıtımı | 5b154e6; 2 test önce kırmızı, sonra yeşil | Dalda |
| B-042 | Sistem kontrolünün yanlış yeşili | Araç; 3 test önce kırmızı, sonra yeşil | Yapıldı |
| B-063 | Ölü Windows görevi | 20:15:50'de devre dışı (silinmedi) | Yapıldı |
| B-037 | Seans günü 22:15 turunda birleştirme yok | Kural `otonom_kurallar` dosyasına eklendi | Yapıldı |
| SINIF2 1. ve 2. madde | Evet | Uygulama onarım haftasında, kurulum en erken 08.12 | Bekliyor |

B-003 ve B-004 için tam paket 2097 geçti, 2 atlandı; ruff temiz. Strateji klasörleri ve sürüm dosyaları değişmedi.

**Sırada:**
- B-001 ve B-002 (bot gönderimi).
- Bugünkü araç düzeltmelerinin (S50, S51, S52, S54) 4. tur ikinci gözü.
- K-129 uygulaması, 29.11.

**21:43 güncellemesi.** Sahibin K-132 talimatı yürürlükte. P1 dalda tamamlandı:

| Bulgu | Commit | Ne değişti |
|---|---|---|
| B-001 | 3ea3708 | 3 deneme; RetryAfter'a uyulur; zaman aşımları 20/20/20/5 |
| B-002 | 14db67b | Önce gönderilir, sonra işaretlenir; S4/S5 bekleyen listesi |
| B-060 | 0909b63 | İş hatası her seferinde iş adıyla loglanır; sistem kontrolüne "kaybolan mesaj" satırı eklendi |
| B-036 | 65fcdc6 | Uyanıştan sonra 20:00 denetimi bir kez ertelenir; 02:30 işine LATE_START verildi |

- Her düzeltme önce kırmızı testle geldi.
- Tam paket 2116 geçti, 2 atlandı; ruff temiz.
- Strateji ve sürüm dosyaları değişmedi.

**Bağımsız 4. tur sonuçları:**
- Dal arşivleme (S51): çürütülemedi, kapandı.
- Kanca (S50): gerçek komut geçmişinde 9 yanlış pozitif ve 4 gerileme bulundu; düzeltme sürüyor.
- Saat taraması (S54): büyük-küçük harf açığı kapandı.
- Sistem kontrolü: iki yanlış yeşil bulundu (S63).
