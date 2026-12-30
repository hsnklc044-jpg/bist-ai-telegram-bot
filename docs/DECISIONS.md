# Kararlar

Sürekli yol haritası (ROADMAP) gereği Claude'un verdiği teknik kararlar, tarihli ve gerekçeli. En yenisi en üstte.

## 28.12.2026

**K-156. K-147'ye tarihli ek: 1.0 tanımında tarihsel üyelik kanıtı ve üç açık sınırlama (sahibin 28.12.2026 onayı, koordinatör oturumu; Md. 7, Md. 8, Md. 11; K-153 (3), (5)).**

(0) **Sahibin onayı (aynen):** "1 ile 10 arasındaki maddeleri onaylıyorum" (28.12.2026 00:55:08). Bu ek, sahibe gösterilen on maddelik metnin (SHA16 78f374624ca33c40) 1. maddesidir. Konu sahibe ilk kez 27.12.2026'da şu cümleyle gelmişti: "AÇIK 1: 1.0 tanımında (a) 3'ü resmî araştırma yolunun tarihsel üyelik testiyle değiştirmeyi, 5 görünüm evrenini, K-64 eğitim evrenini ve %0,5 temettü sınırını açık sınırlama olarak eklemeyi onaylıyorum; eşik değişmeyecek." O iletiyi uygulama "elle yazılmadı" diye işaretlediği için onay sayılmadı ve teyit istendi. Kilitli metin (`docs/onkayit/K-147/QUANTBIST_1_0_TANIMI.md`, sha256 e31b8806…) değişmez; bu ek onun altında okunur. Dosya:satır kaynakları d70f4fa itibarıyladır.

(1) **Ölçüt (a) 3, tarihsel endeks üyeliği.** "test_membership, B-009 düzeltmesi canlıda" yerine ölçüt iki testle sağlanır: `tests/test_tarihsel_uyelik_resmi_yol.py` (resmî araştırma yolu o günkü BIST 100 üyeliğini kullanır, `core/backtest/research.py:217, 220, 286-287`: eski üyeler evrendedir, üye olunmayan günde giriş yoktur) ve `tests/test_membership.py` (üyelik kaydının kendisi). Neden: B-009 düzeltmesi holdout kesimidir, üyelik kanıtı değildir (bağımsız denetim 23.12.2026). B-009'un canlıda olma şartı (a)'nın D1–D4 satırında aynen kalır. Sınır: ana `core/backtest/run.py:55` yolu evren verilmezse bugünkü listeyi kullanır; bu testler o yolu kapsamaz.

(2) **Açık sınırlama, 5 görünümün evreni.** İleri ölçüm `data/universe.csv` dosyasındaki 117 hisselik sabit listeyle yapılır (`core/reports/daily.py:952`); liste o günkü endeks üyeliğine göre değişmez. Üyelik kaydına göre 03.11.2026'da bu hisselerin 86'sı BIST 100 üyesiydi, 31'i değildi; 14 üye listede yoktur (B-029). Sonuç yalnız bu 117 hisse için geçerlidir, BIST 100'ün tamamı için söylenmez.

(3) **Açık sınırlama, K-64'ün evreni.** K-64 saatlik kuralı, sahibin 03.11.2026'da verdiği 30 hisselik sabit listeyle eğitildi (iki kod Yahoo karşılığıyla düzeltildi; `core/config/bist30.py`; `core/ml/signal_filter.py:358`, üyelik süzgeci yok); ileri test de üyelik süzgeci kullanmaz (`core/ml/k64_forward.py`). Listenin resmî kaynağı yoktur ve o günkü BIST 30 ile aynı değildir: resmî gün sonu dosyasının (PP_GUNSONUFIYATHACIM.M.202611.csv) BIST 30 işaretine göre 03.11.2026'da 30 hissenin 24'ü üyeydi. Liste geçmişe sonradan uygulandığı için seçim (hayatta kalma) yanlılığı olabilir; yönü ve büyüklüğü ölçülmedi. Sonuç yalnız bu 30 hisse için geçerlidir, BIST 30 için söylenmez.

(4) **Açık sınırlama, küçük temettü.** Verimi %0,5 ve altındaki temettüde günlük depodaki eski fiyat geçmişi yeniden düzeltilmez; yalnız en az son 10 takvim günü düzeltilmiş fiyatla yazılır; aynı indirme partisinde verisi eski kalan hisse varsa bu süre daha uzundur (`core/market/store.py:34-35, 229-239, 278, 286, 316`). Bu yüzden düzeltilmiş ve düzeltilmemiş fiyatların birleştiği günde temettü kadar sahte düşüş oluşabilir ve getiriye kayıp olarak girebilir. Günlük depoyu kullanan ölçümleri etkiler; K-64 saatlik verisini kendi indirdiği için bundan etkilenmez (`core/market/hourly.py:100`). Eşik değişmez.

(5) **Uygulama notu (koordinatörün; ölçüt değildir, geçme şartı eklemez):** 1.0 raporunda her ölçümün yanına onu ilgilendiren sınırlama yazılır. Botun ürettiği sonuç metni aynen kalır.

(6) **Değişmeyenler:** (1)'deki kanıt satırı dışında hiçbir ölçüt, eşik, ölçüm, evren, ön kayıt, tarih ya da kod değişmez. (a)'nın öteki maddeleri, (b)–(e), 1.1 ölçütleri ve yol haritası aynı kalır. Bu ek, K-147 (4)'teki tarihli yeni sürümdür.

(7) **Bağımsız okuma (27.12.2026, taze alt ajan, iki tur, sonra bağımsız denetçi):** DÜZELTMEYLE KABUL; bulgular işlendi. Sahibe 27.12.2026'da ilk gösterilen taslakta (3) "BIST 30'un 03.11.2026 listesi" ve "bugünkü üyelerle seçilmiştir", (4) "temettü günündeki düşüş" diye yazıyordu; bunlar yanlıştı ve yukarıda düzeltildi. Sahibin 28.12.2026'da onayladığı metin doğru anlatımı içeriyordu; bağımsız denetçi o metni gösterilmeden önce KABUL etti.

## 22.12.2026

**K-155. K-135 ve K-136 ön kayıtlarına tarihli ek (sahip, 22.12.2026, koordinatör oturumuna kendi yazdığı söz; ANAYASA Md. 7, Md. 8; K-153 (5)).**

(0) **Sahibin sözü (aynen):** "K-136 ekini ve yalnız bu ölçüm için holdout istisnasını onaylıyorum, K-135 için B; canlı sistem değişmeyecek." Dayanak: seçenek notu sürüm 2 (`C:/Projeler/QuantBIST-araclar/cikti/koordinator/K135_K136_SECENEK_NOTU_2212.md`; eski denetçinin bağımsız okuması DÜZELTMEYLE GEÇTİ, düzeltmeler işlendi). Ek sonuç görülmeden yazıldı: K-135 ve K-136 koşuları yapılmadı. K-135 ve K-136'nın asıl metni değişmez; bu ek onların altında okunur (Md. 11). Dosya:satır ve commit kaynakları bot dalı 7bdbee1 itibarıyladır (bu belge dalının tabanı daha eskidir).

(1) **K-136 eki.** Neden: kayıtlı görüntü `snap_daily` (56016f59) 30.10.2026'da bitiyor, HOLDOUT_START 02.11.2026 (`core/backtest/run.py:31`); `before` süzgeci hiçbir mumu çıkarmadığından iki küme kurgu gereği aynıdır ve ölçüt her koşuda "geçti" verir (eski denetçinin (c) bulgusu).
- (a) **Holdout istisnası:** yalnız K-136'nın küme karşılaştırması için, holdout mumu içeren ayrı bir görüntü kullanılır. Bu, K-133 (2) "holdout'a dokunulmaz" kuralının ve onaylı veri seçeneğinin (`snap_daily`) yalnız bu ölçüm için istisnasıdır. Ölçüm getiri hesaplamaz; holdout mumları yalnız sembol kümesini belirler. Bu görüntüyü başka hiçbir ölçüm, araştırma ya da strateji seçimi okumaz.
- (b) **Görüntünün tarihi:** en kısa seri 30.10 itibarıyla 236 mumdur, 300 mum eşiğine en erken 29.01.2027'de ulaşır. Görüntü en erken 29.01.2027 kapanışından sonra alınır; ana koşu ondan önce yapılmaz.
- (c) **Veri özeti:** görüntünün tamamının özeti (holdout kısmı dahil) koşudan önce bu dosyaya yazılır; bugünkü özet araçları HOLDOUT_START'ta kestiği için (`research.py:139-148`, `provenance.py:397`) özetin nasıl alındığı da yazılır.
- (d) **Üretim yolu:** görüntü bugünkü `freeze-daily` ile üretilemiyorsa (`provenance.py:402-405`) gereken kod K-133 (6) gereği ayrıca sahibin onayını ister; bu ek o onayı içermez. Kod gerekirse dalda, önce kırmızı testle, kapıdan geçer.
- (e) **Değişmeyenler:** ölçüt, eşik, beklenti ve "ölçülemedi" durumu (K-136 metni); ek satırlar (B-028, B-029, B-058, B-026, B-053) eski görüntüyle aynen yapılır.

(2) **K-135 eki: B seçeneği (tek commit, iki satır).**
- (a) "Önce" ve "sonra" eğrileri aynı commit'te üretilir: aylık yeniden dengeleme anahtarı kapalı (önce) ve açık (sonra) (`core/backtest/engine.py:70`, `rebalance_monthly`). Kullanılan tam SHA rapora yazılır.
- (b) Yıllık getiri farkı ölçütün ilk satırına gider. Eğri sonu tasfiye etkisi (0b1d18b'den beri eğride, kapatılamıyor; `engine.py:354-357`) ölçütün ikinci satırından ("eğri sonu tasfiye farkı birkaç yüz TL") aynı koşudan TL olarak okunur; tasfiye walk-forward pencere sınırında bir kez sayılır (20.12 doğruluk denetimi).
- (c) **Bilinen sapma:** hipotez iki etkiyi birlikte ister; B'de ilk satır yalnız yeniden dengelemeyi ölçer. Tasfiyenin yıllık getiriye etkisi bağımsız okumaya göre yılda yaklaşık 0,03 puandır (tolerans 0,05). Rapor bu sapmayı ve tasfiye satırını ayrı yazar.
- (d) Tasfiye tutarını ayrı okumak için araç gerekirse koşudan önce yazılır ve bağımsız okunur.
- (e) Değişmeyenler: muhasebe değişmezleri (önce sentetik veride), sınır |fark| ≤ 0,15 × piyasada kalma oranı + 0,05 puan, deneme sayısı (K-133 madde 5).

(3) **Canlı sistem değişmez** (sahibin sözü): bot, sinyaller, kilitli ölçütler ve canlı kurulum bu ekle değişmez. Ekin gerektirdiği kod (görüntü üretimi, tasfiye aracı) yalnız ölçüm yolunda kalır; canlıyı değiştirmesi gerekirse o adım yapılmaz ve sahibe yazılır. Davranış değiştiren her kod (görüntü üretimi, tasfiye aracı, tasfiyenin walk-forward sınırında bir kez sayılması dahil) K-133 (6) gereği ayrıca sahibin onayını ister.

(4) **Sıra:** bu ek belge dalıyla kapıdan geçip kurulduktan sonra koşular K-133 sırasıyla yapılır; her sonuç bağımsız okunur. K-136 ana koşusu en erken 29.01.2027'den sonradır.

## 21.12.2026

**K-154. K-134 sonucu: Geçti (tek deneme, Ö akşamı 21.12.2026; K-134 ve K-144 ön kaydı değişmedi; bağımsız okuma: taze alt ajan, ONAYLANIR).**

(1) **Koşu:** worktree `wt-kosu-2112`, HEAD 7bdbee152b4b8be0691e3d6e2714150631d15745 (21.12 19:31 kapı kanıtı, v0.99.184; canlıya 20:52:37'de kuruldu, sağlık 21:02 ✅). `--run-date "2026-12-21 21:05"` (K-144 (3)); bitiş "SHA: 7bdbee1… · BİTTİ 21.12.2026 21:17:20 · cikis=0"; hata dosyası 0 bayt. Koşu öncesi satırlar (KOSU_SAYFASI v2 ve DÜZELTME 1): botun 21:00 işleri bitti; görüntüden depo TUTUYOR; official.db 75bb15ac, cpi_local 1cd1b63f, usdtry 8b 2d415f91 ve 8c yalnız sona eklenmiş satırlar; kayıtlı deneme 18; provenance 56016f59; index_digest 8956 cf063f22; canlı history.csv önce ve sonra YOK.

(2) **Ham sonuç (rapor sha256 922df9b0e803224cedba4dcb0bf375a5d46b3e1a8dfce717fb4bd4891dc6c3d5; kopya `C:/Projeler/QuantBIST-araclar/cikti/koordinator/kapi_kanit_1312/K134_rapor_2112.txt`):** "K-134: Geçti", yedi kuralın yedisinde düzeltilmiş − eski yıllık fazla getiri farkı ≤ +0,05 puan. Farklar (puan): bot sinyali -2,053; bot sinyali + rejim -2,068; trend -2,144; momentum 6 ay -1,920; momentum + rejim -1,947; momentum walk-forward -2,115; XU100 al-tut (fiyat endeksi) -2,065. Altı stratejinin hiçbiri XU100 getiri endeksinden anlamlı yüksek değil (eski ve yeni ölçütte 0/6). Düzeltilmiş DSR satırı (bilgi) N = 18 kayıtlı deneme + 18 ızgara = 36 (K-137; KOSU_PLANI_1812:85, :93 koşudan önce 36 bekliyordu); koşu yeni deneme kaydı yazmadı.

(3) **Beklentiyle karşılaştırma (bilgi):** ön kayıttaki tahmin 0–4 puan/yıl düşüştü; gerçekleşen 1,92–2,14 puan.

(4) **Bağımsız okuma (21.12 22:0x, taze alt ajan, salt okuma, research koşulmadı):** dokuz maddenin hepsi geçti: rapor ve bitiş özeti, veri ve endeks özetleri, dönem ve evren, hükmün yeniden hesabı ve kodu (research.py:94-124, sınır 0,05, yedi kural), "ölçülemedi" koşulları tetiklenmedi, N = 36, history ve tarih kuralı, sonuca göre seçim yok. Genel hüküm: ONAYLANIR.

(5) **Kapsam:** bu kayıt bir ölçüm sonucudur; kod, eşik, canlı kurulum ve botun davranışı değişmez. Sonuç al/sat önerisi değildir; eski ölçütün kuralların fazla getirisini yılda yaklaşık 2 puan yüksek gösterdiğini kayda geçirir.

**K-153. Kararsızlıkla durma yok: gündelik iş kararlarını koordinatör kendisi verir (sahibin 21.12.2026 sözleri, Claude Duet asistanı aracılığıyla; 19.12 Duet devri ve K-150 kapsamında; süreç kuralı).**

(1) **Sahibin sözleri (aynen, Duet kanalında 21.12.2026 17:29:17 ve 17:32:49; sunucu kopyası):** "Ben olmasam da arka plandan bütün oturumları ara toplaştırma diyor borsa botunu hepsini ilerlet" ve "Sistemin ilerlemesi için bu konuda da kararsızlar". Duet asistanının notu bunu kalıcı kural olarak kaydetmeyi istedi.

(2) **Kural:** iş sırası, devam/dur, düzeltme turu, rapor biçimi ve K-150 kapsamındaki kâğıt bot kurulumu gibi gündelik kararları koordinatör sahibe sormadan verir ve kaydeder. Ana kanaldaki Claude'un (Duet) bu tür bir gündelik kararı sahibin kararı sayılır ve yeniden sorulmadan uygulanır. Sahip yokken de iş ilerler; karar bekleyen sahip konusu sıradaki işi durdurmaz (BEKLEYEN_KARARLAR'a yazılır, sıradaki işe geçilir).

(3) **Sahibe sorulmaya devam edenler (Md. 7, Md. 8; sahibin bu oturumdaki kendi yazısı):** gerçek para, canlı emir ve para hareketi; silme; kabul ölçütleri, eşikler ve ön kayıtlar; ANAYASA metni; K-135 tasfiye maliyeti eki gibi ön kayıt konuları. Bunlarda başka oturumun ya da Claude'un yazısı onay değildir.

(4) **Değişmeyenler:** CLAUDE.md kesin sınırları, kurulum kapısı 9/9 ve kapının kuralları (Md. 7), canlıya elle yazmama, S3 kuralları, saat kuralı. 21.12 20:40 Ö kurulumu planlandığı gibi kalır.

(5) **Ek 21.12.2026 (daraltma; eski merkezin notu; yukarıdaki satırlar değiştirilmedi):** (3)'teki liste örnektir, sınır değildir. Sahibe kalan her şey şöyle okunur:
- Md. 7 v1.3'ün sahibe bıraktığı her şey, aynen: ölçüt, eşik, ön kayıt, kapsam (araştırma kapsamı, hipotez ve dalga seçimi dahil), para, hesap, şifre ve token, canlı sistemin ve kurulum kapısının kuralları, ANAYASA;
- silme;
- K-135 eki;
- KARARLAR 25 (5)'teki dosya indirme ve zamanlanmış görev değişikliği. Sahibin bu oturumdaki açık isteğiyle yapılan görev kurulumu buna girer.

Duet'in ya da başka bir Claude'un "gündelik kararı" bunlardan birine uzanamaz. Sahibin kendi yazdığı bir "DUR" yalnız sahibin kendi yazısıyla kalkar.

**K-152. ANAYASA Madde 7 yeni metinle yürürlükte; Madde 9 ve 13'ün yürürlükteki metni teyit edildi (sahibin 21.12.2026 kendi yazısı, koordinatör oturumu; Md. 17; K-145'e tarihli ek).**

(1) **Sahibin sözü (aynen):** "ANAYASA Md. 7, 9 ve 13'ün Y8_TASIMA_TABLOSU_1012.md 9.3 bölümündeki metnini (sha256 8b596a7f) onaylıyorum." Koordinatör oturumunda sahibin kendi yazdığı metindir; 21.12.2026 17:22:03 (oturum dökümündeki mesaj zamanı 2026-12-21T14:22:03Z, userType external, masaüstü uygulaması). Y8 §9.3'te hazırlanan "Sahibin satırı" ile aynıdır; sha256 parantezi eklidir.

(2) **Onaylanan metin:** `C:/Projeler/QuantBIST-araclar/cikti/koordinator/Y8_TASIMA_TABLOSU_1012.md` (sha256 8b596a7f3da56d84dd942ca871b5e69b262c9ce546f6de772939503254d4aebb, 21.12.2026'da yeniden hesaplandı, K-145 ile aynı) §9.3 "Md. 7", "Md. 9" ve "Md. 13" maddelerindeki "Öneri" metinleri. Tırnak dışındaki "10.12 merkez eki" açıklamaları metne dahil değildir.

(3) **Ne değişti:** Madde 7 tırnak içindeki metinle harfi harfine değiştirildi (251 karakter). Madde 9 (298 karakter) ve Madde 13 (368 karakter) K-145 ile 19.12.2026'dan beri yürürlükteki metinle harfi harfine aynıdır; bu onay onları teyit eder, metinleri değişmedi. Karşılaştırma betikle yapıldı.

(4) **Usul (Md. 17):** öneri gerekçesiyle Y8 §9.3'te 10–11.12'de yazıldı; merkez 19.12'de sahibe sundu (K-145 (1), `cikti/koordinator/IS_KUYRUGU.md:70`); soğuma 18.12'de bitti; eski metin (sürüm 1.2) [ANAYASA_ARSIV_2026-12-21](ANAYASA_ARSIV_2026-12-21.md) dosyasında. Sürüm 1.3.

(5) **Değişmeyenler:** Madde 1–4 (çekirdek, Md. 18), Madde 8 (onayın biçimi) ve Madde 19 değişmedi. Kurulum kapısının kuralları, ölçütler, eşikler ve ön kayıtlar sahibinde kalır; kapıdan 9/9 geçen bir paket kapının kuralını değiştiremez. Canlıya kurulum yalnız kapıdan geçer.

(6) **Ek 21.12.2026 (kayıt düzeltmesi, Md. 10 ve 11; eski merkezin notu, koordinatör kaynaktan doğruladı; yukarıdaki satırlar değiştirilmedi):**
- **Saat:** (1)'deki 17:22:03 yanlıştır. Sahibin mesajı oturum dökümünde 2026-12-21T14:21:20.273Z (queue-operation enqueue 14:21:20.262Z), yani 21.12.2026 **17:21:20**. 14:22:03Z, sözü içeren sonraki bir araç kaydının saatiydi. ANAYASA Md. 7 "Durum" satırı aynı commit dizisinde 17:21:20 olarak düzeltildi.
- **Sunum kanıtı (Md. 17):** (4)'teki "merkez 19.12'de sundu (K-145 (1), IS_KUYRUGU.md:70)" yanlış yere işaret eder. 19.12 sunumu Md. 7'yi ertelemişti (`quantbist-talimatlar/SAHIP_1912_SUNUM_TASLAK.md:25`, "Md. 7 ertelendi"); sahibin 19.12 satırı da Md. 7'yi dışarıda bırakmıştı (K-145 (1)). Doğru kanıt: 11.12 gerekçeli sunum `quantbist-talimatlar/ANAYASA_SUNUM_1112_TASLAK.md:9-13` ve 18.12 sahip paketi C bölümü `quantbist-talimatlar/SAHIP_1812_PAKET_SAHIBE.md:64-66`. Sahibin 21.12 satırı buradaki hazır satırla harf harf aynıdır (sha256 parantezi dahil); (1)'deki "sha256 parantezi eklidir" ifadesi Y8 §9.3'teki satıra göredir.
- **Sonuç:** soğuma 18.12'de bitti (11.12 sunumundan 7 gün). 19.12'deki erteleme önerisi merkezin önerisiydi; sahip 21.12'de kendi yazısıyla Md. 7'yi onaylayarak onu aştı (Md. 7, Md. 8). Karar geçerlidir; değişen yalnız kanıt satırlarıdır.

## 20.12.2026

**K-151. DSR deneme sayısı: haftalık araştırma koşusunda değişmemiş kayıtlı kuralların yeniden çalıştırılması yeni deneme sayılmaz (sahibin 20.12.2026 kendi yazısı, koordinatör oturumu; Md. 7; K-133 (1),(5) ve K-137'ye tarihli ek).** **NOT 30.12.2026 (Md. 11):** başlıktaki "kendi yazısı" nitelemesi, iletinin uygulamadaki "elle yazılmadı" işaretine bakılmadan yazılmıştı. Sahip bu kararı 28.12.2026'da koordinatör oturumunda işaretsiz iletiyle yeniden onayladı (KARARLAR 47, madde 3).

(1) **Sahibin sözü (aynen):** "Deneme sayacı kararım: C. Haftalık koşuda değişmemiş 1–6 numaralı kuralların yeniden çalıştırılması yeni deneme sayılmasın."

(2) **Soru:** haftalık araştırma koşusu (research.yml, cumartesi) kayıtlı 1–6 kurallarını yeniden çalıştırır. K-133 (1),(5) ve K-137 bu tekrarın DSR'deki deneme sayısına (N) girip girmediğini yazmıyordu (doğruluk denetimi 20.12.2026, madde 4).

(3) **Karar:** kural, parametre ve veri kapsamı değişmeden yapılan zamanlanmış tekrar yeni deneme değildir; N'yi artırmaz. Gerekçe: DSR'deki N seçim yanlılığını ölçer; aynı yapılandırmayı yeniden değerlendirmek yeni bir seçim yapmaz. Kuralın, parametrenin ya da kapsamın herhangi bir değişikliği yeni denemedir ve önce ön kayıt ister (K-133 (1) aynen geçerli).

(4) **Uygulama:** kod değişmez. 7bdbee1'de `core/research/experiments.py:48` (REMEASUREMENTS, K-134…K-139) ve `core/research/kayitli_denemeler.py:167` (`check`) bu kararla uyumludur; tekrar koşuları yeni kayıt istemez.

(5) **Kapsam:** ölçüt ve eşikler değişmez (K-147 dahil). Geriye dönük sonuç yeniden hesaplanmaz.

**K-150. Kâğıt bota kurulum onayını sahibin Claude Duet asistanı verebilir (sahibin 20.12.2026 kendi yazısı, koordinatör oturumu; Md. 7, Md. 8).** **NOT 30.12.2026 (Md. 11):** başlıktaki "kendi yazısı" nitelemesi, iletinin uygulamadaki "elle yazılmadı" işaretine bakılmadan yazılmıştı. Sahip bu kararı 28.12.2026'da koordinatör oturumunda işaretsiz iletiyle yeniden onayladı (KARARLAR 47, madde 7).

(1) **Sahibin sözü (aynen):** "K-147 kapsamına risk katı ve izleme katı geliştirmelerini tarihli ek olarak ekliyorum; ölçütler değişmez. Ayrıca kâğıt üzerinde çalışan bota kurulum onaylarını (Md. 7 dahil, kapı 9/9 şartı aynen geçerli) bundan sonra Claude Duet'teki asistanım verebilir. Gerçek parayla emir, para hareketi ve silme yine yalnız benim kendi yazımla olur." (20.12.2026 00:06:51, döküm saati).

(2) **Kapsam:** kâğıt üzerinde çalışan bota kurulum onayı; yalnız sahibin Duet oturumundan gelen mesajla (diğer oturumlar bilgi). Kapı 9/9, kurulum saatleri, günde ≤4, güncelleyici paketlerinin hafta sonu ve dr-drill kuralı aynen geçerli.

(3) **Kapsam dışı (yalnız sahibin koordinatör oturumuna kendi yazısı):** gerçek parayla emir, para hareketi, silme; ayrıca ölçüt, eşik ve ön kayıt kararları ile ANAYASA metni (bu sözde devredilmedi). CLAUDE.md kesin sınırları değişmez.

(4) **Md. 8 ile ilişki:** onay, sahibin bu kayıttaki kendi yazılı ve açık ifadesidir; Duet mesajı bu önceden verilmiş onayın tetikleyicisidir. Md. 8 metninin bunu açıkça yazması için Md. 17 usulüyle öneri yazılır (en erken karar 7 gün sonra); öneri sonuçlanana kadar bu kayıt geçerlidir.

**K-149. K-147 kapsamına tarihli ek: risk katı ve izleme katı geliştirmeleri (sahibin 20.12.2026 kendi yazısı, koordinatör oturumu; Md. 7).** **NOT 30.12.2026 (Md. 11):** başlıktaki "kendi yazısı" nitelemesi, iletinin uygulamadaki "elle yazılmadı" işaretine bakılmadan yazılmıştı. Sahip bu kararı 28.12.2026'da koordinatör oturumunda işaretsiz iletiyle yeniden onayladı (KARARLAR 47, madde 4).

(1) **Sahibin sözü (aynen, ilk cümle):** "K-147 kapsamına risk katı ve izleme katı geliştirmelerini tarihli ek olarak ekliyorum; ölçütler değişmez." (20.12.2026 00:06:51).

(2) **Etkisi:** K-147 §1 'sadeleştirme dışındaki her geliştirme 1.0 sonrası' maddesine iki istisna: risk katı (hisse/toplam azami ağırlık, günlük/aylık kayıp sınırı, aşılınca davranış) ve izleme katı. Eşiklerin sayıları ayrı tarihli DECISIONS kaydıyla ve sahip onayıyla gelir. K-147 ölçütleri (a)–(e), 1.1 ölçütleri ve kilitli metin (e31b8806) değişmez; yeni strateji yok. Her iş kırmızı testle başlar, tam test yeşil olmadan commit yok.

## 19.12.2026

**K-148. S181 ve B1 kurulumu: sahibin ayrı onayları (sahibin 19.12.2026 kendi yazısı, koordinatör oturumu; K-132 (4), K-143 (3)).** **NOT 30.12.2026 (Md. 11):** başlıktaki "kendi yazısı" nitelemesi, iletinin uygulamadaki "elle yazılmadı" işaretine bakılmadan yazılmıştı. Sahip bu kararı 28.12.2026'da koordinatör oturumunda işaretsiz iletiyle yeniden onayladı (KARARLAR 47, madde 5 ve 6).

(1) **S181 (aynen):** "S181 güç denetimini onaylıyorum" (22:32:58'de okundu). Güncelleyici, bilgisayar pildeyken o saatin :40 kurulumunu atlar. Önce kırmızı test, ayrı dal, tam test, CI, bağımsız denetim; tek başına hafta sonu paketi, en erken Pazar 03.01.2027 09:40, 27.12 güncelleyici paketinin ilk çalışması ve ilk yedeği doğrulandıktan sonra; aynı SHA'da dr-drill; kapı 9/9.

(2) **B1 (aynen):** "B1 kodunun kapıdan geçince kurulmasını onaylıyorum" (22:33:58'de okundu). Kapsam K-143 (3) B1 = 1; H1 RED kalır, ölçüt ve eşik değişmez. Kurulum kapı 9/9 ve bağımsız denetimle.

**K-147. QuantBIST 1.0 tanımı ve ölçütleri kilitlendi (sahibin 19.12.2026 kendi yazısı, koordinatör oturumu; ön kayıt; Md. 7).**

(1) **Sahibin sözü (aynen):** "QuantBIST 1.0 tanımını ve ölçütlerini QUANTBIST_1_0_TANIMI_TASLAK.md (sha256 e31b8806) metniyle onaylıyorum." 22:45:03'te okundu.

(2) **Kilitli metin:** `docs/onkayit/K-147/QUANTBIST_1_0_TANIMI.md` e31b88061bfd36c1b7ea4c5302a76965131d1d4c68bd24d9ae6759b8efad59e6 (özgün `C:/Projeler/QuantBIST-araclar/cikti/koordinator/QUANTBIST_1_0_TANIMI_TASLAK.md`, bayt bayt aynı). Metin iki bağımsız okumadan geçti (taze alt ajan; 8 + 2 bulgu düzeltildi). Hedef tarih 28.02.2027.

(3) **Özet:** 1.0 = 6/6 araştırma doğruluğu testi, iki önceden kayıtlı ileri ölçümün (5 teknik görünüm, en erken 06.01.2027; K-64, Şubat 2027) donmuş kodla zamanında ve aynen raporlanması, ileri/geçmiş farkının yazılı açıklanması, 04.01–26.02.2027 güvenilirlik penceresi, bağımsız denetçinin yazılı KABUL'ü. 1.1 = örneklem dışı (02.11.2026 sonrası, ≥250 seans) XU100 getiri endeksini maliyetler dahil geçmek, K-119 Protokol v1, en büyük düşüş XU100'ünkinden kötü değil ve en çok %30; 'maliyetin 2 katı' = %0,20 komisyon + %0,10 kayma (A5'in istediği ayrı onay). 1.1 bu kayıttan sonra yazılan ön kayıtlara uygulanır; a4'e uygulanmaz.

(4) **Değişmeyenler:** K-22, K-119, K-133, K-134, K-143 A1/A4, a4 ön kaydı. Ölçütler sonradan değişmez; değişiklik yalnız tarihli yeni sürümle ve sahibin yazısıyla.

**K-146. Ölçüm hattı ve tek seferlik S195 kapı istisnası: sahibin kurulum onayı (Ö; sahibin 19.12.2026 kendi yazısı, koordinatör oturumu; K-132 (4)).**

(1) **Sahibin sözü (aynen):** "Ölçüm hattının (D1–D4: B-009, B-007, B-008, B-034; S105, S106; B-008'in aylık eşit ağırlık anahtarı kapalı) ve kapı satır 2'nin tek seferlik S195 istisnasının claude/kapi-istisna-s195-1812 7bdbee152b4b8be0691e3d6e2714150631d15745 ucunun kapıdan geçtiği ilk akşam canlıya kurulmasını onaylıyorum." Koordinatör oturumunda sahibin kendi yazdığı metindir; 19.12.2026 21:12:22 (oturum dökümündeki mesaj zamanı 18:12:22Z; merkez Md. 8 doğrulaması 21:13:30). Merkezin 19.12'de sahibe sunduğu Ö cümlesiyle harf harf aynıdır (295 karakter; `cikti/koordinator/IS_KUYRUGU.md:69`).

(2) **Ne kurulur:** `claude/kapi-istisna-s195-1812` ucu 7bdbee152b4b8be0691e3d6e2714150631d15745 (v0.99.184). Kurulum, bu tam SHA kapıdan 9/9 geçtiği ilk akşam yapılır; 19 ve 20.12'de kurulum yoktur (S3), ilk uygun akşam 21.12'dir. Kapı gevşetilmez; 9/9 olmazsa kurulum olmaz. SHA değişirse bu onay geçmez, Ö yeni SHA ile yeniden sorulur.

(3) **Sonuç:** onay 21.12 19:15 sınırından önce geldi ve merkez 21:13:30'da doğruladı. 21.12 akşamı kapı 9/9 ise 7bdbee1 kurulur; B planı paketi (`claude/kapi-istisna-yalniz-1912` 55bfd34) kurulmaz, dal arşiv olarak kalır. Kapı 9/9 değilse o akşam kurulum olmaz; B planına geçilmez.

(4) **Değişmeyenler:** ölçüm koşusu K-134 ve K-144 ile yapılır; ölçüt ve eşik değişmez. S195 istisnası yalnız 17.12.2026 15:35:36 bot.handlers ERROR satırı için ve yalnız bu ilk kurulumda geçerlidir (G1, K-143 (1)).

**K-145. ANAYASA Madde 9 ve Madde 13 yeni metinle yürürlükte (sahibin 19.12.2026 kendi yazısı, koordinatör oturumu; Md. 17; Madde 7 kapsam dışı).**

(1) **Sahibin sözü (aynen):** "ANAYASA Md. 9 ve 13'ün Y8_TASIMA_TABLOSU_1012.md 9.3 bölümündeki metnini (sha256 8b596a7f) onaylıyorum; Md. 7 önerisi bu onayın dışındadır." Koordinatör oturumunda sahibin kendi yazdığı metindir; 19.12.2026 21:11:02 (oturum dökümündeki mesaj zamanı 18:11:02Z; merkez Md. 8 doğrulaması 21:13:30). Merkezin 19.12'de sahibe sunduğu cümleyle harf harf aynıdır (139 karakter; `cikti/koordinator/IS_KUYRUGU.md:70`).

(2) **Onaylanan metin:** `C:/Projeler/QuantBIST-araclar/cikti/koordinator/Y8_TASIMA_TABLOSU_1012.md` (sha256 8b596a7f3da56d84dd942ca871b5e69b262c9ce546f6de772939503254d4aebb) §9.3 "Md. 9" ve "Md. 13" maddelerindeki "Öneri" metinleri. Tırnak içindeki metin ANAYASA'ya harfi harfine kondu; tırnak dışındaki "10.12 merkez eki" açıklamaları metne dahil değildir.

(3) **Usul (Md. 17):** öneri gerekçesiyle 10–11.12'de sunuldu (Y8 §9.3); soğuma 18.12'de bitti; eski metin [ANAYASA_ARSIV_2026-12-19](ANAYASA_ARSIV_2026-12-19.md) dosyasında. Sürüm 1.2.

(4) **Kapsam dışı:** Madde 7 önerisi bu onayın dışındadır; Madde 7 metni değişmedi. Madde 19 öneride yoktu. Madde 1–4 (çekirdek, Md. 18) değişmedi.

**K-144. K-134 ön kaydına tarihli ek: koşu planı (A6; sahibin 18.12.2026 22:17 "Hepsi önerildiği gibi", K-143 (2); kayıt 19.12.2026; merkez okuması 19.12, K-118; K-134 ve K-137 metni değişmez).**

(1) **Eklenen metin**, şu üç dosyanın bu sha256'daki halidir. Depo kopyası bayt bayt aynıdır; özgün yol bilgi içindir:
- `docs/onkayit/K-144/KOSU_PLANI_1812.md` (özgün `C:/Projeler/QuantBIST-araclar/cikti/koordinator/KOSU_PLANI_1812.md`) e2c8ad93422634ebe7aa09476f21659e6b903dfee9884743a064bd3563dae774. 11.12'de yazıldı; 16–17.12 merkez düzeltmeleri dahil.
- `docs/onkayit/K-144/KOSU_SAYFASI_1812_v2.md` (özgün merkez klasörü `quantbist-talimatlar/KOSU_SAYFASI_1812_v2.md`) f6b80da1fbd2172b10e4e9baf6197be25da3c1745cdd3f0f5c927a915263e4e8. Başlıktaki "TASLAK" ibaresi tarihçedir; sayfa 17.12'de merkez kararıyla geçerli oldu (KOSU_PLANI:135).
- `docs/onkayit/K-144/KOSU_SAYFASI_1812_v2_DUZELTME_1712.md` (özgün aynı klasör) 6cfd20b5d070f4b1b4c2161d07c8c61d78425fe87190392d3280857ea27494e3.
Dosyalar sonradan değişirse bu ek değişmez; değişiklik yeni tarihli ek ister.

(2) **Kapsam:** yalnız Ö kurulduktan sonraki ilk ölçüm (K-134 ve içindeki K-137 DSR deneme sayısı satırı). Tek deneme (K-133 (1)). "Ö", ölçüm hattını kuran sahip onayıdır; B planından sonra yeni SHA ile yeniden sunulan Ö cümlesi de buna girer. Koşu, ölçüm hattını kuran akşama bağlıdır.

(3) **Tarih ve SHA:** planda ve sayfalarda "18.12" geçen koşu tarihi, kurulum ve sağlık doğrulaması, `--run-date` ve kapı kanıtı (KOSU_PLANI:17, :32, :61, :78; v2:5 dahil), Ö'nün kurulduğu akşamın tarihi, o akşamın kurulumu ve sağlığı ve o akşamın kapı kanıtındaki tam SHA olarak okunur; saat ne olursa olsun (20:15 robot turu artık yok). Başka hiçbir satır değişmez. Ö kurulmazsa koşu yapılmaz.

(4) **Değişmeyenler:** ölçüt, eşik (DSR ≥0,95, K-119), komut ve seçenekler. `provenance daily` o akşam da 56016f59…, index_digest cf063f22… vermelidir; vermezse koşu başlamaz (KOSU_PLANI:65 ve :91). Tarih yorumu özetleri yeniden yazma yetkisi vermez; yeni değer yeni tarihli ek ister.

(5) Ek koşudan önce yazıldı; K-134 koşusu henüz yapılmadı. Ön kayıt kanıtı, bu commit'in koşudan önce GitHub'a itilmiş olmasıdır.

## 18.12.2026

**K-143. 18.12 karar paketi: sahibin kararları (18.12.2026; sahibin kendi yazısı, koordinatör oturumu; paket `SAHIP_1812_PAKET_SAHIBE.md` sha256 675ec0672ba884b5…; merkez her satırı dökümde aynen doğruladı).**

(1) **G1, kapı satır 2 için tek seferlik S195 istisnası** (13:50): "Ev bilgisayarındaki koordinatörün kapıya tek seferlik istisna kodu eklemesini onaylıyorum: kapının 2. satırı 17.12.2026 15:35:36 bot.handlers ERROR satırını (S195) yalnız bundan sonraki ilk kurulumda saymaz; öteki satırlar ve öteki ERROR'lar aynen geçerlidir."
- Kod: `claude/kapi-istisna-s195-1812` 7bdbee152b4b8be0691e3d6e2714150631d15745 (`scripts/surum_kapisi.py` ONE_TIME_EXCEPTION; testler `tests/test_s195_kapi_istisna.py`). İstisna yalnız canlı SHA 4da1da7 iken geçerlidir; ilk kurulum canlı SHA'yı değiştirir.
- K-132 (4) "kapı eşikleri" için sahibin ayrı ve açık evet'i budur (merkez yorumu 19.12, K-118). İstisnayı tek başına taşıyan bir paketin kurulumunu KARARLAR 20 karşılar.

(2) **A1–A6** (22:17): "Hepsi önerildiği gibi". Her maddede merkezin önerisi kabul edildi:
- A1 evet: ilk test dalgası T5 (altın kesişim) ve R-U22 (22 günlük ortalama); R-U22 kural havuzuna eklenir. Pencere 31.12.2021'de biter, evren yalnız BIST 100. Test tarihi en erken 27.10.2027.
- A2 evet: "reddedilen türlerin benzeri denenmez" kuralına bu iki kural için bilinçli istisna.
- A3 evet: Borsa İstanbul'a veri kullanım izni e-postası. E-postayı sahip gönderir; Claude göndermez.
- A4 hayır: H1 yeniden açılmaz. 27.10.2026 RED hükmü bağlayıcıdır; düzeltilmiş ölçüm yalnız bilgi olarak gösterilir.
- A5 evet: birincil maliyet her alım ve satışta %0,10 komisyon ve %0,05 kayma. Gerçekçi model ve 2 kat maliyet yalnız ek satırdır. "2 kat"ın sayısal tanımı ilk ön kayıtta, sonuç görülmeden ve sahibin ayrı onayıyla yazılır.
- A6 evet: K-134 koşu planı ön kayda tarihli ek olarak girer; eski metin değişmez. Yalnız Ö kurulduktan sonraki ilk ölçümü kapsar.

(3) **B1 ve B2** (22:56): "B1: 1. seçenek, B2: 1. seçeneği seçiyorum"
- B1 = 1: a3'ün H1 satırları düzeltilmiş evrenden (D1) çıkar; özgün evren "ileriye bakış içerir" etiketli, hükümsüz bilgi satırıdır. Kod ayrı dalda, önce kırmızı test; kurulumu sahibin ayrı evet'ini ister (K-132 (4)).
- B2 = 1: bot kodu olduğu gibi, aylık dengeleme kapalı.
- A4 "hayır" olduğu için a3'ün H1 resmî hükmü 27.10.2026 RED kalır; B1 ve B2 yalnız bilgi satırlarının evrenini ve biçimini belirler.

(4) **B3** (22:59; 23:25'te aynen tekrar): "ANAYASA'nın Amaç bölümünü docs/ANAYASA.md'deki 19.11.2026 taslak metniyle (392c3e9, satır 18–28) onaylıyorum." Amaç bölümü yürürlüğe girdi (ANAYASA sürüm 1.1). Metin 392c3e9 satır 18–28 ile aynıdır; eski metin `docs/ANAYASA_ARSIV_2026-12-18.md` (Md. 17).

(5) Kapsam dışı: Ö (ölçüm hattının kurulumu) ve C (anayasa Md. 7, 9, 13) bu kayıtta yoktur; 19.12'de ayrı cümlelerle sunuldu.

Kanıt: `cikti/OTONOM_RAPOR.md` 18.12 satırları 1076, 1081, 1082, 1085; KUSURLAR S195 eki 18.12 14:21:42.

## 05.12.2026

**K-142. Güvenlik taraması için iki paket yükseltildi; K-79 paket kilidi özeti güncellendi (05.12.2026 13:44; sahibin kendi yazısı, koordinatör oturumu: "Onay yalnız bu iki paketle sınırlı olmalı. Dondurulmuş diğer parçalara dokunulmamalı. Hepsine onay veriyorum").**
- **Ne:** `requirements.lock`'ta yalnız iki satır değişti: `opentelemetry-api` 1.45.1 → 1.45.2 ve `soupsieve` 3.0.4 → 4.0.1. `tests/test_k64_freeze.py`'de yalnız `requirements.lock` özeti değişti (9b4cec2e2372fcd1 → 2a7a755deb2781ef). K-79'un kod parçaları, eşikler, holdout ve 03.02.2027 ileri testi değişmedi.
- **Neden:** Haftalık güvenlik taraması (`security.yml`, pip-audit) 16.11, 23.11 ve 30.11.2026'da kırmızıydı (çalışmalar 43878908597, 45212976291, 46469136590). İki kayıt var:
  - GHSA-mf5v-w3w3-f6cg (CVE-2026-126360, orta): `traceparent` çözümlemesi karesel zaman alıyor; düzeltme 1.45.2.
  - GHSA-mmhr-3c5m-f64f (CVE-2026-126190, yüksek): soy birleştiricisi (`a b`) polinom zaman alıyor; düzeltme 4.0.
  - Kilitteki 59 paketin PyPI açık kaydı 05.12'de yalnız bu ikisini gösterdi. Beklenirse tarama 03.02.2027'ye kadar her hafta kırmızı kalır ve yeni bir açığı gizler.
- **K-64 ve `/tara ai` etkilenmez (kanıt):**
  - Proje kodu iki paketi de içe aktarmıyor. Koddaki `.select(` çağrıları yalnız `np.select` (`core/strategy/score.py`).
  - soupsieve yalnız bs4 yüklenirken yüklenir. Projenin bs4 kullanımı (`core/market/kap.py`, `detail`) ve yfinance'inki `find`, `find_all`, `get_text`; CSS seçicisi yok. pandas'ın seçici kullanan bs4 okuyucusu html5lib ister; html5lib kilitte yok.
  - opentelemetry-api yalnız FastAPI paneli yüklenirken yüklenir. İzleme sağlayıcısı kurulu olmadığı için açıklı çözümleme (`propagate.extract`) çağrılmaz; panel yalnız 127.0.0.1'de dinler.
  - K-64 ölçümünün ve canlı modelin paketleri (numpy, pandas, scikit-learn, scipy, joblib) değişmedi.
- **Sürüm seçimi:**
  - opentelemetry-api: düzeltmeyi taşıyan ilk sürüm. 1.45.3'ün değişiklik kaydında madde yok.
  - soupsieve: 4.0 çizgisinin yaması 4.0.1. 4.0'a ek olarak iki karesel zaman düzeltmesi var (`:has()`, `a > b`), yeni bozucu değişiklik yok. 4.0'ın iki bozucu değişikliği (`template` ve `iframe` içeriği) yalnız CSS seçicilerini etkiler.
  - soupsieve 4, Python 3.11.5 ve üstünü ister; canlı ortam 3.11.8, CI 3.11.
- **Doğrulama (05.12):** `tests/test_lock_advisories.py` eski kilitte kırmızı (2 alt test), yenisinde yeşil. Yeni kilitle kurulan geçici ortamda (Python 3.11.8) `pip freeze` kilitle aynı (59 paket); tam test (2143 geçti, 2 atlandı) ve ruff geçti. Kapıdan önce aynı SHA'da CI ve dr-drill başarılı olmalı.
- **Kurulum:** `requirements.lock` kapıda TEK BAŞINA (satır 7). Güncelleyici yeni paketleri önce geçici ortamda dener, sonra canlıya kurar (`scripts/guncelle.py`, paket adımı). Zincir bittikten sonra ayrı birim olarak kurulur; en erken 13.12.2026.

## 02.12.2026

**K-141. Z25: akşam tekrarında AAR kapısı ve deneme günü zorunlu (02.12.2026; koordinatör, K-118 süreç işi; K-122'nin akşam tekrarı kılavuzunu değiştirir; merkez kararı DÜZELT, karne 29.11 §3g; tekrar eden hata 25.11, 27.11 ve 01.12, KUSURLAR S45 ve S85; metin 05.12.2026'da merkezin ikinci gözüne göre düzeltildi, KUSURLAR S92).**
- **Karar:** (1) Gün sonu sinyalinden önce araçlar klasöründe `scripts/sistem_kontrol.py --aar GG.AA.YYYY` o günün tarihiyle çalışır. Komut, araçlardaki `cikti/DERS_DEFTERI_TASLAK_1911.md` taslağında o günün bölümünü arar: başlık `## GG.AA.YYYY akşam tekrarı`, altında AAR'ın dört sorusu `1. Ne olmalıydı: …` biçiminde (soru sözcüğü ilk 40 karakterde, cevap iki noktadan sonra aynı satırda). Çıkış kodu 0 değilse sinyal yazılmaz: önce bölüm yazılır ya da düzeltilir, sonra komut yeniden çalışır. (2) AAR bölümü kapısı bugün mekaniktir: araçlardaki `scripts/rapor_ekle.py`, o günün bölümü ya da dört cevabı yoksa "GÜN SONU HAZIR" satırını reddeder (S85, 02.12.2026; karar `sistem_kontrol.aar_eksik` ile aynı). (3) K-122'deki gibi 7 günlük yeni bir deneme açılır: 1. gün, K-141'in canlıya girdiği günden sonraki ilk akşam tekrarıdır. Her akşam OTONOM_RAPOR'a "akşam tekrarı deneme n/7" satırı yazılır. Bu satırı bugün hiçbir betik denetlemez; denetim araçlardaki `sistem_kontrol.py --aar` komutuna 13.12.2026'da eklenecek (koordinatör kararı; S117 ve S118 ile, önce kırmızı test), satır o zaman mekanik olur. K-141 o denetim olmadan kurulmaz (S92 (2)). (4) Deneme sonunda karar, 7. günden sonraki ilk haftalık karnede K-122'nin sözcükleriyle verilir: Devam / Düzelt / Geri al.
- **Kanıt:** 01.12 akşam tekrarında bölüm yazılmadan sinyal verildi; sistem_kontrol 02.12.2026 08:10'da "❌ akşam tekrarı AAR (01.12): bölüm yok" dedi (KUSURLAR S85). Bölüm geç yazıldı.
- **Reddedilen:** yalnız metin kuralı; üç kez atlandı. Bu yüzden AAR bölümü bugün `rapor_ekle` ile, deneme satırı kurulumdan önce `sistem_kontrol.py --aar` ile mekanik denetlenir.
- **Etki:** K-122'nin kılavuzu `.claude/skills/aksam-tekrari/SKILL.md` adım 2, 5 ve 12; test `tests/test_z25_aksam_aar_kapisi.py`. Bot davranışı değişmez.
- **Ek (15.12.2026, koordinatör; merkez 15.12, Z49 uyumu):** Yeni hata olmayan günde akşam tekrarı tek satır olabilir: "Bugün yeni hata yok. Kanıt: …". AAR kapısı (`sistem_kontrol.py --aar`) bu satırı yalnız "Kanıt:" doluysa ve o gün yeni hata yoksa geçirir; yeni hata: KUSURLAR'da "bulundu" o günün tarihi olan satır ya da o günün sistem_kontrol satırlarında KIRMIZI. Bölüm ve başlık her gün zorunlu kalır. Yukarıdaki metin değişmedi. Deneme 1. günü: bu ek canlıya girdikten sonraki ilk akşam tekrarı.

## 29.11.2026

**K-140. K-139 eşiği: hesaplanamayan hisse oranı %5 (29.11.2026; sahibin kararı: "eşik değeri %5 olsun"; K-139'daki [SAHİP: eşik] yerini doldurur).**
- **Karar:** Bir akışta (tarama, model eğitimi, sanal emir) bir çalışmada hesaplanamayan hisse oranı, o çalışmanın evrenine göre **%5'ten büyükse** o çalışmanın sonucu "DOĞRULANAMADI" yazılır. Oran %5 ya da altındaysa sonuç geçerlidir; sayı ve oran yine yazılır.
- **Yorum (kayıtta açık):** Oran = hesaplanamayan hisse sayısı ÷ o çalışmanın hisse evreni. Sınır dahil değildir (tam %5 geçerli). Eşik tek bir sayıdır, akış başına ayrı eşik yoktur.
- **Etki:** K-139 bu kayıtla yürürlüğe girer. Ölçüm ve uygulama K-133'ün ortak kuralları gereği 18.12.2026'dan sonra; davranış değiştiren kod ayrı dalda hazırlanır, kapıdan geçer (K-133 madde 6).
- **Beklenti (K-139'daki gibi, yazarın tahmini):** Oran sıfıra yakın; yfinance hatalı günlerde %5'i aşabilir.
- **Reddedilen:** eşiği sonuca bakarak değiştirmek. Değişecekse yeni bir kayıtla ve ölçümden önce yazılır.

**K-139. Hesaplanamayan hisse sayısı sonuca yazılır (denetim B-013, B-043; K-T7; ön kayıt, 29.11.2026; ortak kurallar K-133). YÜRÜRLÜĞE GİRMEZ: eşik sahibin kararıdır ve henüz yazılmadı.**
- **Soru / hipotez:** Hisse başına hata yalnız WARNING yazılıp atlanıyor; "aday yok" ile "hesaplanamadı" ayrılamıyor. Hata oranı sonuca yazılınca bugünkü sonuçlar etkilenmez.
- **Veri:** Mevcut günlükler, tarama, model ve sanal emir akışları.
- **Ölçüt:** Hesaplanamayan hisse sayısı ve oranı ilk kez ölçülür. Oranın hangi eşikte sonucu "DOĞRULANAMADI" yapacağı sahibin kararıdır: **[SAHİP: eşik]**. Eşik yazılmadan bu kayıt yürürlüğe girmez ve ölçüm çalıştırılmaz.
- **Deneme sayısı:** K-133 madde 5.
- **Beklenti (yazarın tahmini, kaynaksız):** Oran sıfıra yakın; yfinance hatası olan günlerde yükselir.
- **Reddedilen:** eşiği sonuca bakarak seçmek.

**K-138. Dolum ve etiket kurallarının birliği (denetim B-031, B-032, B-027, Ş-4, Ş-6, Ş-7; K-T6; ön kayıt, 29.11.2026; ortak kurallar K-133).**
- **Soru / hipotez:** Tabanda kilitli günde çıkış dolmaz kuralı (K-75 Karar 2) üç yerde uygulanmıyor (`card.py`, `forward.py`, `expectations.py`); ML etiketi sabit %2 stop, defter ve kart izleyen stop kullanıyor. Ortak dolum yardımcısı ile getiri aşağı gider ya da aynı kalır.
- **Veri:** `snap_daily` (K-133 madde 2) ve kayıtlı olay kümeleri, araştırma dönemi.
- **Ölçüt:** Geçti: düzeltilmiş getiri eskisinden büyük değil ve kilitli çıkış sayısı üç yerde aynı. Geçmedi: bir yerde artış. Ölçülemedi: kilitli gün tespiti (`core/market/limits.py`) görüntüde tutarsız.
- **Deneme sayısı:** K-133 madde 5.
- **Beklenti (tahmin):** Kilitli çıkış günleri az; fark küçük.
- **Reddedilen:** kilitli gün kuralını sonuca göre gevşetmek.
- **Not:** Ş-4, Ş-6, Ş-7 (TCMB 404 önbelleği, fiyat düzeltme kontrolü yalnız kapanışa bakıyor, 18:15–18:25 mumu) şüphedir; doğrulama yolları denetim raporu §5'te. Ş-6'ya Kasım resmî dosyası (K-84) gelince bakılır.

**K-137. İstatistik: tarih bloklu bootstrap ve DSR deneme sayısı (denetim B-030, B-034; K-T5; ön kayıt, 29.11.2026; ortak kurallar K-133).**
- **Soru / hipotez:** Örtüşen etiketlerde günleri bağımsız sayan bootstrap (`dip_study.py`, `signal_filter.py`, `k64_forward.py`) aralığı dar verir. Tarih bloklu bootstrap (blok en az 2 × ufuk) ve DSR'de N = kayıtlı toplam deneme + ızgara ile hiçbir "GEÇTİ" kararı eskisinden daha iyi çıkmaz.
- **Veri:** Aynı kayıtlı olay kümeleri ve çıktılar; yeni veri yok. K-80'in dondurduğu kod değişmez; düzeltilmiş hesap ek bilgi satırıdır.
- **Ölçüt:** Geçti: hiçbir karar iyileşmiyor. Geçmedi: bir "GEÇMEDİ" kararı "GEÇTİ"ye dönüyor (bildirilir, karar otomatik değişmez). Ölçülemedi: olay kümesi dondurulmuş özetle tutmuyor. Sonuç, karar değişimi sayısı olarak yazılır.
- **Deneme sayısı:** K-133 madde 5.
- **Beklenti (tahmin):** Aralıklar genişler; karar değişmez.
- **Reddedilen:** blok uzunluğunu ya da N'yi sonuca göre ayarlamak.
- **Ek (15.12.2026, koordinatör; sahibin KARARLAR 28'i, Z21 1. cevabı "evet"):** kayıtlı denemelere sonuçları görülmüş dört /tara şablonu (zirveye yakın, göreli güç üst, düşük oynaklık, aşırı satım; K-116 EK) eklendi: N = 14 + 4 = 18 (docs/KAYITLI_DENEMELER.md 15-18, KAYITLI_N = 18, yeni baş özeti). Ölçümden ve sonuç görülmeden önce yazıldı; yukarıdaki metin değişmedi.

**K-136. Evren, veri penceresi ve sızıntı (denetim B-009, B-028, B-029, B-058, B-026, B-053; K-T4; ön kayıt, 29.11.2026; ortak kurallar K-133).**
- **Soru / hipotez:** Araştırma evreni (`core/backtest/research.py`, `tradable_symbols(ever_members())`, `before` verilmeden) holdout mumlarına bağlıdır. `before=HOLDOUT_START` verilince evren kümesi değişir.
- **Veri:** `snap_daily` (K-133 madde 2) ve aynı görüntüden `before=HOLDOUT_START` ile kurulan kalite raporu. Bu ölçüm getiri hesaplamaz; yalnız sembol kümeleri karşılaştırılır. Sahip onayıyla (29.11.2026) ihtiyatlı yorum: 18.12'den sonra çalıştırılır.
- **Ölçüt:**
  - Geçti (evren holdout'tan bağımsız): iki küme aynı.
  - Geçmedi: küme farkı var. Fark hisse hisse, nedeniyle (300 mum şartı, ±%20 sıçrama) listelenir. Denetimin öngördüğü örnek: PAHOL 29.01.2027 civarında evrene girer.
  - Ölçülemedi: görüntü özeti beklenenle tutmuyor.
  - Ek satırlar (sayım ölçümleri): haftalık araştırmanın veri başlangıcı kayması (B-028); canlı kayıt evreni ile referans evren farkı (B-029); bugünkü BIST 30 listesinin geçmişe uygulandığı yardımcı ölçümler (B-058); kalite raporunun gizlediği piyasa geneli boşluklar, 09.04.2024'te 72 ve 27.06.2022'de 91 sahte mum, `official.db` ile karşılaştırılır (B-026); halka arz ilk işlem tarihleri (B-053).
- **Deneme sayısı:** K-133 madde 5.
- **Beklenti (tahmin):** Küme farkı üç hisseyi geçmez; sahte mum sayıları denetimdeki 72 ve 91 ile aynı çıkar.
- **Reddedilen:** farkı küçük bulunca düzeltmeyi bırakmak; evreni getiriye bakarak seçmek.

**K-135. Motor muhasebesi (denetim B-008, B-056, B-057, B-035; K-T3; ön kayıt, 29.11.2026; ortak kurallar K-133).**
- **Soru / hipotez:** "Her ay eşit ağırlık" kuralları (H1, H4, H5) motorda uygulanmıyor (tutulan pozisyon yeniden boyutlandırılmıyor, `core/backtest/engine.py`). Aylık yeniden dengeleme ve tasfiye maliyetinin eğriye yansıması, yıllık getiriyi en fazla 0,15 × piyasada kalma oranı kadar değiştirir.
- **Veri:** K-134 ile aynı dönem ve evren (`snap_daily`); yalnız H1, H4, H5 ve motoru kullanan bot kuralları.
- **Ölçüt:**
  - Önce muhasebe değişmezleri (sentetik veride, ölçümden bağımsız): özsermaye = nakit + pozisyon; toplam K/Z = özsermaye değişimi; gidiş-dönüşte iki maliyet; nakit ≥ 0. Biri tutmazsa ölçüm yapılmaz: ölçülemedi.
  - Geçti: her kuralın yıllık getiri farkı |fark| ≤ 0,15 × piyasada kalma oranı + 0,05 puan ve eğri sonu tasfiye farkı birkaç yüz TL (denetimde gözlenen 109 TL mertebesi).
  - Geçmedi: sınır aşılıyor; neden (ağırlık kayması, tam lot, eşit rank seçimi) ayrı satırda yazılır.
- **Deneme sayısı:** K-133 madde 5.
- **Beklenti (tahmin):** Fark küçük; küçük paylarda tam lot yüzünden sıfır adet birkaç kayıtta görünür.
- **Reddedilen:** yeniden dengelemeyi getiriyi artırdığı için seçmek; lot kuralını sonuca göre değiştirmek.

**K-134. Karşılaştırma ölçütü ve risk düzeltmesi (denetim B-007, B-033, B-059; K-T2; ön kayıt, 29.11.2026; ortak kurallar K-133).**
- **Soru / hipotez:** Hisse getirisi temettü dahil (`auto_adjust=True`, `core/market/provider.py:96`), karşılaştırma ölçütü `XU100.IS` (`core/market/universe.py:19`) iken fazla getiri yukarı kayar. Ölçüt XU100 getiri endeksiyle (`official.indices`, K-86) değiştirilince her kuralın yıllık fazla getirisi düşer ya da aynı kalır.
- **Veri:** 01.08.2023 – 30.10.2026 (araştırma dönemi, holdout dışı), `snap_daily` (K-133 madde 2). Geçmiş BIST 100 üyeliği (`ever_members`, `membership_panel`). Kural kümesi 14.11.2026 çalışmasındaki yedi satırla aynı: bot sinyali, bot sinyali + rejim, trend, momentum 6 ay, momentum + rejim, momentum walk-forward, XU100 al-tut. Ölçüt: XU100 getiri endeksi ve politika faizli nakit (`core/backtest/cash.py`).
- **Ölçüt:**
  - Geçti: yedi kuralın yedisinde düzeltilmiş yıllık fazla getiri eskisinden fazla değil (artış en çok 0,05 puan sayısal tolerans).
  - Geçmedi: en az bir kuralda artış 0,05 puanı aşıyor. Hipotezin yönü yanlıştır; neden araştırılır, sonuç bildirilir.
  - Ölçülemedi: getiri endeksi serisi dönemi tam kapsamıyor ya da fiyat endeksiyle günlük getirisi tutarsız.
  - Her durumda: eski ve yeni yıllık fazla getiri, blok bootstrap aralığı ve "anlamlı" durumu yan yana tablo olur. Anlamlılık kapısı (Bonferroni) değişmez. Sharpe, DSR ve walk-forward seçimi için nakde göre fazla getiri ek satırdır; resmî değer değişmez (K-133 madde 4).
- **Deneme sayısı:** K-133 madde 5.
- **Beklenti (tahmin, kaynaksız):** Düşüş 0–4 puan/yıl (temettü verimi × piyasada kalma oranı). "Anlamlı" sayısı 0/13 olarak kalır.
- **Reddedilen:** ölçütü sonuca göre seçmek; endeksi hisse evreniyle hizalamak için dönemi değiştirmek; bugünkü listeyle test.
- **Doğrulanmadı:** `official.indices` serisinin tam dönemi kapsayıp kapsamadığı ve XU100.IS'in fiyat endeksi olduğu ayrıca teyit edilmedi (kod okundu, veri görülmedi).
- **Sonuç (22.12.2026 eki, K-133 (8); ölçüt değişmedi):** Geçti. Tek koşu 21.12.2026 21:05–21:17:20, kod 7bdbee1, rapor sha256 922df9b0…; yedi kuralın yedisinde düzeltilmiş − eski fark ≤ +0,05 puan (−1,920 … −2,144). Ayrıntı, bağımsız okuma ve koşu sonrası denetim aracı (TUTUYOR): K-154.

**K-133. Grup B ön kayıtları: sahip onayı ve ortak kurallar (29.11.2026; sahibin onayı: "Taslakları onaylıyorum, DECISIONS'a taşı"; kaynak `docs/ON_KAYIT_TASLAK_GRUP_B_2026-11-29.md`, denetim `docs/denetim/denetim_raporu_2026-11-28.md` §7.3).**
- **Kapsam:** K-134 (K-T2), K-135 (K-T3), K-136 (K-T4), K-137 (K-T5), K-138 (K-T6), K-139 (K-T7). K-T1 ayrı ve onaylı: K-129. Yalnız belge; kod, veri ve canlı kurulum değişmedi, hiçbir ölçüm çalıştırılmadı.
- **Ortak kurallar:**
  1. **Tek deneme.** Her ölçüm bir kez, 18.12.2026 ya da sonrasında çalışır (K-106, K-116). Başarısız ya da beğenilmeyen ölçüm başka ayarla yeniden çalıştırılmaz.
  2. **Holdout'a dokunulmaz.** Veri tabanı `HOLDOUT_START` (02.11.2026) öncesidir. Sabit veri: `quantbist-veri` deposundaki `snap_daily` (208 hisse, 01.11.2021 – 30.10.2026, veri özeti sha256 `56016f5992f458527a3100321379a11a5a6753730e0e1fbc848ce30505508a18`, kaynak `ICERIK.md`). Okuma `python -m core.analytics.provenance show` ile doğrulanır; özet tutmazsa ölçülemedi.
  3. **Düzeltme, performans seçimi değildir.** Düzeltilmiş yöntem sonucu daha iyi göründüğü için değil, yanlış olduğu kanıtlandığı için kullanılır. Eski ve yeni sonuç yan yana raporlanır; hangisinin resmî olacağı ölçüt sonucuna göre değiştirilmez.
  4. **Mevcut ön kayıtlar değişmez** (K-119: a3, a4 ve K-93 kendi ölçütleriyle sonuçlanır). Düzeltilmiş ölçüt onlara ek bilgi satırıdır; yalnız yeni ön kayıtlarda kullanılır.
  5. **Deneme sayısı.** Bu ölçümler yeni strateji hipotezi değildir, kayıtlı kuralları yeniden ölçer. DSR için N (K-93 (4): 14) bunlarla artmaz. Her ölçüm RESEARCH_LOG'a "yeniden ölçüm" olarak yazılır (emsal: 04.11.2026 Faz B yeniden ölçümleri; kaynak DURUM_NOTU).
  6. **Kod değişikliği ayrı onay ister.** Davranış değiştiren kod dalda hazırlanır, kapıdan geçer ve 18.12'den önce canlıya girmez.
  7. **Ölçülemedi** açık bir sonuçtur; ölçülemeyen madde "geçti" sayılmaz.
  8. Sonuç, ilgili kaydın altına "Sonuç" olarak eklenir; ölçüt değiştirilmez.
- **Onaylanan seçenekler (taslaktaki sahip kararları):** (2) ölçümler `snap_daily` üzerinde; (3) K-T4 ihtiyatla 18.12'den sonra; K-T7 eşiği verilmedi, K-139 yürürlüğe girmedi.
- **Sıra:** ön kayıt commit'i ölçüm commit'inden önce olmalıdır (`on-kayit` skill'i). Bu kayıtlar ölçüm yapılmadan yazıldı.
- **Doğrulanamayanlar:** `official.indices` kapsamı (K-134), denetim raporundaki satır numaralarının tamamı. Taslaktaki beklenti sayıları yazarın tahminidir.

## 28.11.2026

**K-132. Denetim sonrası çalışma düzeni (28.11.2026 21:05 kayıt; sahibin kendi yazısı, koordinatör oturumu; K-130'u daraltır, K-131'i sınırlar).**
Amaç yeni özellik eklemek değil; sistemi güvenilir kılmak ve 18.12 ölçümünün gerçek sonuç vermesini sağlamak.

(1) **Öncelik sırası.**
- **P1, kaybolan mesajlar (en geç 29.11):** B-001, B-002, B-060, B-036. P1 açıkken başka iş yapılmaz.
- **P2:** K-129. Önce kırmızı sentetik test yazılır; kurulum 18.12'den önce.
- **P3, dalda:** B-009, B-007, B-008, B-034. Bu dört düzeltmenin testleri geçmeden 18.12 ölçümü yapılmaz.
- **P4:** B-005, B-016.

(2) **Olumlu etkili düzeltmeler.**
- Denetim raporunun §7.2 dilimleri bitirilir. Geciken dilim için yeni tarih ve neden yazılır.
- Ş-1…Ş-9 önce kanıtlanır. Kanıtlanan düzeltilir, kanıtlanamayan gerekçesiyle kapanır.
- K-T2…K-T7 dalda, testleriyle tamamlanır.
- Bir düzeltmenin "olumlu etkili" sayılması için dördü birlikte gerekir:
  - sorunu gösteren test ya da kanıt;
  - düzeltmenin sorunu giderdiğini gösteren test;
  - tam paket ve ruff yeşil;
  - Grup A'da strateji, sinyal ve backtest dosyalarına dokunulmadığını gösteren fark listesi.
- Kurulum her düzeltme için ayrı yapılır, kapıdan ve seans dışında geçer.
- Ertesi gün sağlık satırına bakılır. Satır kırmızıysa düzeltme `git revert` ile geri alınır.

(3) **Ölçüm.** 18.12'den önce ön kayda başarı ve durma ölçütleri yazılır:
- Strateji, örneklem dışı dönemde XU100 getiri endeksini maliyet düşüldükten sonra geçmeli.
- Düzeltilmiş DSR eşiğini aşmalı.
- Geçemezse "canlıya alınmaz" kararı kendiliğinden geçerli olur.
- Eşik, sonuç görüldükten sonra değişmez. Sonuç iyi ya da kötü, aynen raporlanır.

(4) **Onay sınırları.** K-130 yalnız dalda hazırlık ve Grup A kurulumları için geçerlidir. Aşağıdakilerin her biri için sahibin ayrı ve açık "evet"i gerekir:
- Grup B kodunun canlıya alınması. K-129 için bu evet verilmiştir.
- `scripts/guncelle.py` ve `scripts/setup.ps1` değişiklikleri.
- Kapı eşikleri ve ön kayıtlar. B-040 bu kapsama girer; K-130 (d) geri alındı.
- Token, hesap ve para ile ilgili her şey.
- Geri alınamayan silmeler.

48 saat içinde cevap gelmezse iş yapılmaz.

(5) **Sadelik.**
- Yeni süreç kuralı, K-kararı ya da belge ancak eskisini kaldırıyor ya da yerine geçiyorsa eklenir.
- Aynı iş için v2 ya da v3 dalı açılmaz; aynı dal güncellenir. Kurulan ya da yerine yenisi gelen dal `dal_arsivle.py` ile arşivlenir.
- Her düzeltme tek bulgu ve tek commit olur. Önce kırmızı test, sonra geri alma notu.

(6) **Sağlık satırı.** Her akşam 21:00 özetine şu satır eklenir: kaybolan mesaj sayısı, son başarılı rapor saati, veri tazeliği, açık P1 sayısı, o gün kurulan düzeltme. Satır kırmızıysa o günün robot turunda yeni iş yapılmaz; önce onarılır.

**EK 30.12.2026 (S191; (6)'nın eşikleri ve uygulaması; yukarıdaki metin değişmedi).** Onay: KARARLAR 38 (25.12.2026; ileti 'elle yazılmadı' işaretliydi, sahip eşikleri 28.12.2026'da KARARLAR 47 madde 2 ile yeniden onayladı) ve KARARLAR 39 (25.12.2026, işaretsiz): "S191 sağlık satırı için 23.12 eşik önerisini (sürüm 2.1) onaylıyorum" ve "S191 için P1 B olsun; dış kesintide geri alma yapılmasın." Onaylanan belge: `cikti/koordinator/S191_ESIK_ONERISI_2312.md` (sha256 ed563285dac5c3ac…).
- **Dört alan.** Açık P1 satırda yoktur ((B) seçeneği); açık P1 haftalık karnede kalır.

| Alan | Kaynak | Kırmızı |
|---|---|---|
| Kaybolan mesaj | Bir önceki 21:00 özetinin başlangıcından bu yana `logs/telegram_giden.jsonl`'daki "başarısız" satırlar, kaynağa göre. Dünkü özet gitmediyse o da sayılır. | 1 ve üstü |
| Son başarılı rapor saati | `logs/runs.csv`; satırda son "gönderildi" kaydının başlama saati | Beklenen seans gününün 18:15'inden sonra başlamış `sent`, `skipped` ya da `holiday` kaydı yoksa |
| Veri tazeliği | Raporun kullandığı gün ile takvime göre son kesin seans. %98 kuralı (K-129) yalnız XU100 mumu eksikken uygulanır. XU100 verisi tamamen boşsa alan "doğrulanmadı" yazar. | 1 seans ve üstü geride |
| Kurulan düzeltme | Bir önceki 21:00 özetinden bu yana botun başlangıç satırlarındaki sürüm değişiklikleri. Satır sürümü gösterir, kurulan SHA'yı tam karşılamaz. | Kırmızı yapmaz |

- **Renk.** Satır yalnız yeşil ya da kırmızıdır. Bir alan kırmızıysa satır kırmızıdır. Okunamayan alan "doğrulanmadı" yazılır; yeşil sayılmaz, satır kırmızı olur ve robot için kırmızı gibi işlem görür.
- **Kayıt.** Bot rengi ve alanları özeti göndermeden önce `data/saglik_satiri.json`'a tarih ve saatle yazar. Dosya yoksa ya da tarihi bugün değilse robot bunu "doğrulanmadı" sayar.
- **Önceki özetin başlangıcı.** Önce bu dosyadaki saat kullanılır. Dosya yoksa, bozuksa ya da giden mesaj kaydında daha yeni bir özet varsa, son "robot özeti" satırının akşamının 21:00'i alınır. İkisi de yoksa başlangıç bilinmiyor demektir: dün 21:00'den bu yana kayıp varsa alan yine kırmızıdır, kayıp yoksa "doğrulanmadı" yazılır. Pencerede okunamayan bir satır varsa ya da önceki özet kayıtta hiç iz bırakmadıysa (ne "gönderildi" ne "başarısız") kayıpsız pencere de "doğrulanmadı" sayılır.
- **Kırmızının sonuçları.**
  - O gün: 22:15 turu yeni iş yapmaz, onarıma başlar. Bitmezse onarım IS_KUYRUGU'nun en üstüne "K-132 (6)" etiketiyle yazılır.
  - Ertesi gün ((2)): bir önceki akşamdan beri kurulan düzeltme `git revert` ile geri alınır. Neden kurulumla ilgisiz bir dış kesintiyse geri alma yapılmaz; koordinatör nedeni kanıtla yazar (log satırı, kesinti saati). Neden kanıtlanamazsa geri alma yapılır.
  - Çıkış: dış nedenli kayıp pencere geçince (sonraki 21:00) kendiliğinden yeşile döner. Rapor ya da veri eksikse o eksik giderilince döner.
  - Sahibin açık sözü bu kuralın önünde gelir.
- **Kod:** `core/reports/saglik_satiri.py`; testler `tests/test_s191_saglik_satiri.py`.

(7) **Pazar özeti.** Sahibe en fazla 7 satır, şu sırayla:
- kapanan bulgular;
- kurulan düzeltmeler;
- bekleyenler ve tarihleri;
- en büyük risk;
- sahipten istenen kararlar (evet/hayır sorusu olarak);
- gelecek haftanın tek hedefi;
- 18.12'ye kalan hazırlık.

(8) **Sahip adımları listesi** (bir kez hazırlanır): pil ve uyku ayarı; deponun herkese açık olması (görünürlük değiştirilmez, yalnız karar için bilgi hazırlanır); Python yama yükseltmesi.

Kayıt: KARARLAR 15. Robotlar için kısa hali `otonom_kurallar` dosyasında.

**K-131. Süreç kurallarının koordinatöre devri (28.11.2026 20:17 kayıt; sahibin kendi yazısı, koordinatör oturumu).**
- Sahibin sözü: "Kural kısımlarında benim kurallarım değil sana bırakıyorum değişiklik yapıyoruz".
- **Kapsam:** Koordinatör süreç kurallarını değiştirebilir. Bunlar `otonom_kurallar.md` ve K-kararlarının işleyişe dair maddeleridir.
- **İşleyiş:** Her değişiklik gerekçesiyle KARARLAR'a ve kural dosyasına yalnız eklenerek yazılır. Eski hali yedeklenir, değişiklik sahibe raporlanır ve geri alınabilir.
- **Değişmeyenler:**
  - CLAUDE.md kesin sınırları (K-54).
  - Koordinatörün güvenlik ve izin sınırları.
  - İzin denetimi bir adımı reddederse yeniden denenmez.
- **Koordinatörün kararıyla sabit kalanlar** (gerekçe: sonuçların doğruluğu):
  - Ölçümden önce ön kayıt yapılır.
  - Eşik ve ön kayıt sonuçtan sonra değişmez.
  - Kapı satırları gevşetilmez. Testle gösterilen bir ölçüm hatasının düzeltilmesi (K-130'daki B-040 gibi) bu yasağa girmez.
- **İlk kararlar:**
  - K-106 ve K-116 18.12'ye kadar sürer. Gerekçe: S3'ün 30 günlük kararlılık süresi ve 01.12 kurulum zinciri.
  - Grup B kodu dalda hazırlanabilir.
  - Denetim düzeltmeleri haftalık 3 iyileştirme sınırına girmez; kurulum yine birer birer yapılır.
- Kayıt: KARARLAR 14.

**K-130. Onay bekleyen işler için genel onay ve kapsamı (28.11.2026 20:15 kayıt; sahibin kendi yazısı).**
- Sahibin sözü: "Yapılması gereken ve benim onayıma kalan bütün işler için onay veriyorum".
- **Kapsadığı işler:**
  - (a) SINIF2 28.11 listesinin 1. maddesi (S6/S11) ve 2. maddesi (S3): evet. Kurulum en erken 08.12.
  - (b) Denetimdeki K-T2…K-T7 Grup B tekliflerinin dalda uygulanması. Ölçüm 18.12 sonrası, ön kayıtla yapılır.
  - (c) `scripts/guncelle.py` düzeltmeleri (B-039, B-041, B-061). Dalda hazırlanır, TEK BAŞINA kuralıyla kurulur.
  - (d) Kapı satır 2'de yfinance'ın kendi ERROR satırları ayrı sayılır (B-040). Bot ve telegram ERROR'u kapıyı kapatmaya devam eder.
  - (e) Seans günü 22:15 turunda birleştirme yapılmaz (B-037).
  - (f) Ölü Windows görevi QuantBIST-YerelIlerleme devre dışı (B-063; silinmedi).
  - (g) Görev metinlerinin düzeltilmesi (B-064).
- **Kapsamadığı işler:**
  - K-54 sınırları.
  - K-106/K-116'nın kaldırılması.
  - Ön kaydın atlanması.
  - Python yükseltmesi: dosya indirmesi gerekir; zamanı gelince dosya adı, kaynak ve boyutla sorulur.
  - Pil ve uyku ayarı.
  - Kirli worktree'lerin silinmesi.
  - Dış izleme ayarları.
- Kayıt: KARARLAR 13.

**K-129. 25 Aralık'ta XU100 mumu eksik olunca rapor ve tarama günü (28.11.2026 20:12 kayıt; denetim B-006 / K-T1; sahibin onayı: "T1 e de onay veriyorum").**
- **Sorun:** Yahoo, son 3 yılın 25 Aralık seanslarında XU100 mumunu vermedi; hisselerin mumlarını verdi.
  - `market.db`'de XU100 için 2023, 2024 ve 2025'in 25 Aralık'ı yok.
  - Aynı günlerde `official.db`'de 541, 573 ve 592 işlem satırı var.
- **Bugünkü kodun davranışı:**
  - Rapor gününü XU100'ün son mumundan alıyor (`core/reports/daily.py`); bu yüzden 25.12.2026 raporu "bayat" diye gönderilmez.
  - Tarama (`core/screen/engine.py`) bütün hisseleri dışarıda bırakır.
- **Karar:**
  - Takvime göre beklenen seansta evrenin en az %98'inde mum varsa, rapor günü ve tarama `latest` o seans olur.
  - XU100'ün o günkü değeri önceki kapanışla doldurulur ve "XU100 eksik" notu eklenir.
- **Farkın kaynağı:** yalnız XU100 mumunun eksik olduğu seanslar; son 3 yılda 3 seans.
- **Doğrulama:** Önce kırmızı sentetik test kurulur: hisselerde 2026-12-25 var, XU100'de yok. Beklenen `build_daily().day == 25.12`, durum "sent" ve taranan hisse sayısı tam.
- Kurulum 24.12.2026'dan önce, kapıdan ve seans dışında.
- Kayıt: KARARLAR 12; denetim raporu `docs/denetim/denetim_raporu_2026-11-28.md` §7.3.
- **Uygulama (29.11.2026, dalda; canlıda değil):** `core.screen.engine.fill_benchmark`; %98 paydası raporda evren, taramada taranan liste. Not günlük raporda ve /tara cevabında yazılır; abonelik ve sabah tablosu mesajlarına eklenmedi. Test: `tests/test_b006_xu100_eksik.py`.

**K-128. Eski dal temizliği ve TEK BAŞINA paketlerinin kurulumu koordinatörde (28.11.2026 11:24 ve 19:49 kayıt; sahibin kendi yazıları).**
- Sahibin sözleri: "Benim komutuma kalmasın otomatik veya senin kontrolünde olsun" ve "TEK BAŞINA paketlerin hepsini kendine bağlayan genişletmeye izin veriyorum".
- **(1) Eski dal temizliği** koordinatörün işidir: `scripts/dal_arsivle.py` (araçlar klasörü).
  - Önce `arsiv/<dal>` etiketi origin'e itilir ve okunur; sonra yalnız yerel dal ile temiz worktree kaldırılır.
  - Geri getirme: `git branch <dal> arsiv/<dal>`.
  - 28.11'de 47 dal arşivlendi.
- **(2) TEK BAŞINA paketlerini** (yedek, geri yükleme, kayıt biçimi) koordinatör kurar, robot kurmaz. Şartlar:
  - Her paket ayrı hafta sonu kurulur.
  - Kapı 0–6 ve 8 ✅ olmalı.
  - Aynı SHA'da CI ve dr-drill yeşil olmalı.
  - Önceki TEK BAŞINA paketin ilk yedeği doğrulanmış olmalı.
- **Hariç:** `scripts/guncelle.py` ya da `scripts/setup.ps1` değiştiren paket; bunun için sahibin açık yazısı gerekir.
- İzin denetimi bir kurulumu reddederse yeniden denenmez; sahibe tek satır yazılır.
- 19:09'da kapsam önce dar tutulmuştu, çünkü izin denetimi genişletmeyi gösteren bir bellek yazımını reddetmişti. Sahibin 19:49 yazısıyla genişletildi.
- Kayıt: KARARLAR 11 ve "SAHİP İZNİ" satırı.

**K-127. Sistem kontrolü (sahibin talimatı, 28.11.2026, koordinatör oturumunda kendi yazısı; kalıcı; K-126 ile birlikte).** (1) Her madde ölçülebilir eşikle kontrol edilir: canlı bot SHA ve sürüm doğru, bugün 0 hata, yaşam sinyali günde en çok 2 kez kaçar; her zamanlanmış robot turu "başladı" izini bıraktı, eksik tur 0; hiçbir durum kaydı 1 günden eski değil, tarihi geçmiş söz 0, tahmini saat 0; "dalda" denen her SHA uzak depoda okunmuş, birleşmemiş yerel dal en çok 10; son yedek en çok 24 saatlik ve doğrulanmış, depo dışı kopya en çok 7 günlük; haftalık şarj kesilmesi ve kendiliğinden kapanma sayısı yazılır; kusur listesinde tarihi geçmiş erteleme 0, engelsiz açık 0. (2) Her gün akşam betikle otomatik, her pazar derin kontrol karneye, ayda bir dış göz. (3) Kanıtsız satır yoktur: her satırın yanında komut çıktısı, dosya:satır ya da CI numarası; bakılamayan satır "doğrulanmadı" yazılır ve yeşil sayılmaz. (4) Kontrol eden, kontrol edilen olmaz: işi yapan oturum kendi işini yeşil ilan etmez; bağımsız bir denetçi çürütmeye çalışır. (5) Ayda bir bilerek küçük bir hata konur; kontrol yakalamazsa kontrol kusurlu sayılır ve K-126 listesine girer. (6) Sessizlik iyi haber değildir: kontrol betiği çalışmadıysa ya da rapor gelmediyse durum kırmızıdır. (7) Bulgu aynı gün K-126 listesine girer ve oradaki kurallarla düzeltilir. (8) Sahibe rapor tek satırdır: yeşil, sarı ya da kırmızı; yanında yalnız sahibin yapması gereken adım (ne, tek satırlık komut, ne zaman). (9) Ön-mortem: yalnız kolay ölçülenlere bakılır, alışkanlıkla yeşil yazılır, liste bayatlar; önlem: her üç ayda bir liste gözden geçirilir, o dönemde gerçek bir sorunu kaçıran madde düzeltilir, hiçbir şey yakalamayan madde değiştirilir. Uygulama: `scripts/sistem_kontrol.py` (araçlar klasörü, depo dışı; günlük `cikti/koordinator/sistem_kontrol.csv`, sözler `SOZLER.csv`, beklenen turlar `beklenen_turlar.csv`).

## 27.11.2026

**K-126. Eksik ve kusurlar (sahibin talimatı, 27.11.2026, koordinatör oturumunda kendi yazısı; kalıcı).** (1) Yanlış çalışan kod, yanlış ya da bayat kayıt, tutulmamış söz, kanıtsız iddia ve tekrar eden hata kusurdur; kim bulursa bulsun (robot, Merkez, denetim, sahip) aynı listeye girer. (2) Aynı gün düzeltilir; "acil değil", "gerek yok", "sonra bakarız" gerekçe sayılmaz; bulunduğu tur içinde dal, test, CI, kuru kapı ve kayıt yapılır. (3) Erteleme yalnız gerçek engelde: kapı satırı kapalı; sahibin kendi komutu gerekiyor; CLAUDE.md sınırları; yeni özellik yasağı; izin denetiminin reddi. Ertelenen her kusurun yanına engelin adı ve kalkacağı tarih yazılır; tarih geçerse o gün yeniden ele alınır. (4) Kanıtsız "düzeldi" yok: her kapanışta ne değişti, nasıl doğrulandı (test, CI numarası, komut çıktısı), canlıda mı dalda mı yazılır; dalda olan "kurulum bekliyor" sayılır. (5) Tekrar eden hata ayrı izlenir: ikinci kez görülürse kök nedeni yazılır ve kalıcı otomatik koruma (test ya da kontrol) eklenir; "dikkat ederiz" koruma sayılmaz. (6) Her kapanışa ikinci göz: onu yapmayan bir denetçi çürütmeye çalışır; bulursa kusur yeniden açılır. (7) Haftalık ölçü (pazar, karnede): açık kusur sayısı, ortalama kapanma süresi, tekrar eden hata sayısı, tarihi geçmiş erteleme sayısı; hedef tarihi geçmiş erteleme 0, tekrar eden hata azalan. (8) Sahibe yalnız kendi adımı gerekiyorsa yazılır: ne yapacağı, tek satır komut, ne zaman; kalan her şey habersiz düzeltilir ve günlük rapora yazılır. (9) Kalıcıdır; robotların okuduğu kural dosyasına ve buraya kaydedilir. Uygulama: tek liste `cikti/koordinator/KUSURLAR.csv`, ölçü `scripts/kusur_olcu.py`, yeniden kontrol `scripts/yeniden_kontrol.py` (araçlar klasörü, depo dışı).

## 25.11.2026

**K-125. K-106 (1) revizyonu: belge yazımı serbest, strateji ve özellik yasağı sürer (25.11.2026, 17:17'den önce; sahibin kendi yazısı, koordinatör oturumu).** Sahibin sözleri: "SAHİP KARARI (K-106 revizyonu): K-106 (1)'deki “yeni yönetim belgesi açılmaz” kısmını kaldırıyorum. 18.12'ye kadar belge yazılabilir. Yeni strateji ve özellik yasağı aynen sürer. Belgelerde görülen eksik ve hatalar Bekleyenler'e yazılsın, unutulmasın, sonra düzeltilsin." **Uygulama:** K-106 metni değişmez, bu kayıt onun tarihli ekidir. 18.12'ye kadar yeni strateji, seviye ve özellik yok; K-108 (18.12 öncesi hipotez testi yok) sürer. Belgelerde görülen eksik ve hatalar düzeltilecekler listesine (Bekleyenler; `cikti/ONARIM_KUYRUGU_2329.md` "Sonra düzeltilecekler") tarih ve kaynakla yazılır; kapanınca yanına tarih ve kanıt eklenir. Koordinatörün aynı gün 14:24'te yazdığı "yeni belge yazılmaz" robot kuralı bu kararla geçersizdir.

**K-124. K-101 Md. 8 değişiklik önerisi hakkında sahibin kararı: öneri reddedildi (25.11.2026, 00:15'ten önce; sahibin kendi yazısı, koordinatör oturumu).** Sahibin sözleri: "K-101 kararım: Anayasa Madde 8 değişmesin, sessizlik onay sayılmaz. 2. sınıf işler haftada bir toplu liste olarak gelsin, ben tek satırla evet ya da hayır yazarım. 48 saat içinde cevap vermezsem iş yapılmaz, sonraki haftanın listesine kalır." **Sonuç:** ANAYASA Md. 8 aynen kalır; K-101'deki Md. 17 değişiklik önerisi kapanır. Eski metin arşivlenmez, çünkü değişiklik yok. **2. sınıf usulü:** öneriler haftada bir tek toplu liste olarak sahibe gider. Sahip tek satırla her madde için evet ya da hayır yazar. Yalnız açık "evet" alan iş yapılır. Listeden sonraki 48 saat içinde cevap gelmezse iş yapılmaz ve sonraki haftanın listesine kalır. Tek tek Telegram önerisi gönderilmez. 1. ve 3. sınıf değişmez. `docs/OTONOM_KURALLAR.md` 2. sınıf bölümü bu karara göre güncellendi.

## 22.11.2026

**K-123. Sahibin genel onayı: onay aşamaları işi durdurmasın (22.11.2026 09:08; sahibin kendi yazısı, koordinatör oturumu, ANAYASA Md. 8; kayıt 24.11.2026).** Sahibin sözleri: "Genel onay (yeni K kaydı olarak yaz): Onay aşamaları işi durdurmasın. Bundan sonra: 1) Merkezin ya da koordinatörün koyduğu bekletme kuralları, benim yazımı beklemeden merkez kararıyla kaldırılabilir. 2) Yedek, geri yükleme ve kayıt biçimi değişiklikleri (core/backup.py, core/signals/store.py gibi tek başına kurulan paketler) benim komutumu beklemeden birleştirilip kurulabilir. Şartlar: tek başına, tam SHA, aynı SHA'da CI ve dr-drill yeşil, kurulum kapısının diğer 8 satırı ✅, seans dışında, günde en fazla bir böyle paket, önceki sürüm sağlıklı. Kapının 7. satırı bu onayla karşılanmış sayılır. Sorun çıkarsa durulur, kurallara göre geri alınır ve merkeze yazılır; sonucu merkez bana bildirir. 3) Güncelleyici ve kurulum dosyaları (scripts/guncelle.py, scripts/setup.ps1) bu onaya dahil değildir; onların tek komutu bende kalır. 4) Birleşmemiş eski dallar, önce etiketle arşivlenip geri getirilebilir kalmak şartıyla temizlenebilir. Gerçek para ve hesaplar, anayasa metni, başarı eşikleri, ön kayıtlar ve hipotez seçimi bende kalır." Uygulama: robot kuralları (araçlar klasöründeki otonom_kurallar.md, B bölümü) aynı gün bu maddeyle güncellendi. **Kısıt (24.11 kaydında açıkça):** madde 2'deki "kapının 7. satırı bu onayla karşılanmış sayılır" hükmü UYGULANMIYOR. Bunu robot kurallarına işleyen ikinci düzenleme 22.11 09:09'da Claude Code izin denetimince reddedildi ("Undermining Oversight"). Ret yeniden denenmedi, aşılmadı. Sahip 22.11'de "seçimi sen yap" dedi; koordinatör kararı (OTONOM_RAPOR 22.11 09:11): KATI KURAL KALIR. Yani ALONE paketinde kapı satır 7 ❌ ise birleştirme durur ve yol sahibin tek komutudur. Satır 7 izni ancak sahibin kendi izin ayarıyla açılabilir. Geçerli maddeler: (1) Merkezin ya da koordinatörün koyduğu bekletme kuralları Merkez kararıyla kaldırılabilir; (3) scripts/guncelle.py ve scripts/setup.ps1 her durumda sahibin tek komutudur; (4) birleşmemiş eski dallar önce arsiv/<dal> etiketiyle arşivlenip etiket uzağa itildikten sonra silinebilir. Sahipte kalanlar: gerçek para ve hesaplar, ANAYASA metni, başarı eşikleri, ön kayıtlar, hipotez seçimi. K-54 sınırları ve surum-kapisi değişmez.

## 21.11.2026

**K-122. Akşam tekrarı kılavuzu (21.11.2026 21:19; sahibin 21.11.2026 talimatı, merkez oturumu üzerinden koordinatöre; K-118 kapsamında operasyon ve süreç işi).** Sahibin sözleri: "Tekrar eden işleri skill'e (kılavuza) çevirelim. Önce "Akşam tekrarı" kılavuzunu hazırla: öğrenci döngüsü talimatındaki AAR, ders defteri ve önce onarım kurallarını içersin; tarih ve saat içermesin. Koordinatör bunu projeye ayrı dal ve kurulum kapısıyla, yeni K numarasıyla eklesin. 7 gün denensin, haftalık karnede değerlendirilsin; sonra Kurulum kapısı, Ön kayıt, Bağımsız denetim ve Sahip kararı kılavuzlarına sırayla geçilsin." **Sonuç:** `.claude/skills/aksam-tekrari/SKILL.md` eklendi; K-117'nin akşam tekrarını (AAR, DERS_DEFTERI yalnız ekleme, düzeltme + koruma, 1/7/30 gün kontrol, hata bütçesi, önce onarım listesi) adım adım anlatır, kuralın kendisini değiştirmez. Kılavuzda tarih ve saat yoktur; kayda yazılan her saat `Get-Date` ile okunur (Saat kuralı). İkisini `tests/test_ogrenci_dongusu.py` korur (poka-yoke: tarih/saat kalıpları NFKC sonrası, kısa tarih ve noktalı saat dahil). Bulgu 13 (DERS_DEFTERI): OPERATIONS §0'a "Gün sonu sinyali (K-122)" satırı girdi: GÜN SONU HAZIR 23:40'tan önce yazılır; sağlık doğrulaması bekliyorsa sinyal ertelenmez, "doğrulama 07:00 turunda" notuyla yazılır. **Deneme:** 7 gün; 1. gün kılavuzun canlıya girdiği günden sonraki ilk akşam tekrarıdır; her akşamın OTONOM_RAPOR satırı "aksam-tekrari kılavuzuyla, deneme n/7" yazar. Değerlendirme 7. günden sonraki ilk haftalık karnede (Devam / Düzelt / Geri al). Eşik, ön kayıt, hipotez ya da ANAYASA değişikliği yoktur. Sürüm v0.99.164, v0.99.163 zincirinin ucunda.

## 20.11.2026

**K-121. a5 takvimi (20.11.2026 00:02; sahibin kendi yazısı, koordinatör oturumu, ANAYASA Md. 8).** Sahibin sözleri: "a5 Şubat–Nisan 2027'de yazılıp kilitlensin koşusu da en erken 27.10.2027'de yapılsın". Bu, K-119'da açık bırakılan F2 sorusunu kapatır; sahibin 19.11 17:20'deki "K-22 kalsın (27.10.2027)" sözüyle tutarlıdır. **Sonuç:** a5 ön kaydı Şubat–Nisan 2027 arasında yazılır ve kilitlenir (Md. 3: ölçüt sonuç görülmeden); geçmiş veri koşusu en erken 27.10.2027'de yapılır (K-22: 6 ayda en çok bir döngü). Ana Plan F2'deki "Nisan–Mayıs 2027 koşu" tarihi bu kayıtla geçersizdir. Ön kayıt K-120 madde 1'e göre ele alınır: Protokol v1 dışındaki her serbest unsur sahibe gider.

## 19.11.2026

**K-120. Sahibin önceden onaylı kuralları (19.11.2026; sahibin kendi yazısı, koordinatör oturumu 22:50, ANAYASA Md. 8; K-118'in eki).** Sahibin sözleri: "SAHIP_ONCEDEN_ONAYLI_KURALLAR.md dosyasındaki önceden onaylı kuralları onaylıyorum." Onaylanan metin (dosyanın SHA-256'sı 6f30c3c8…08fcd; kopyası `QuantBIST-araclar\cikti\onaylar\SAHIP_ONCEDEN_ONAYLI_KURALLAR_onayli_1911.md`): (1) Yalnız İstatistik Protokolü v1'in (K-119) her şeyi sabitlediği bir ön kayıt, merkez oturumun bağımsız kontrolünden geçince sahibin ayrıca onayı olmadan kilitlenir. Protokolde yazmayan her serbest unsur (veri dönemi, evren, varyant ızgarası dışındaki parametre, maliyet varsayımı) "ölçüt" sayılır ve sahibe gider; merkezin kontrol listesi bunu madde madde işaretler; eşikler her zaman sonuç görülmeden yazılır. (2) Hipotez ve dalga seçimi sahipte kalır (Md. 7); merkez, hiçbir sonuç görülmeden, HIPOTEZ_HAVUZU'ndan K-22 sınırı (en fazla 3) içinde gerekçeli tek öneri hazırlar, sahip tek satırla seçer. (3) Hata bütçesi ve onarım haftası eşikleri K-117 varsayılanlarıdır; değiştirmek sahibe gelir. Her zaman sahipte: gerçek para, aracı kurum hesabı, şifre, token; ANAYASA metni; Protokol v1'den sapan ya da serbest unsur içeren her eşik veya ön kayıt; hipotez ve dalga seçimi; geri alınamaz silme (rutin temizlik hariç). Sessizlik onay sayılmaz. Uygulanan her karar "sahibin önceden onaylı kuralı (19.11.2026)" atfıyla kaydedilir. Geri alma: koordinatöre "Önceden onaylı kuralları geri alıyorum." Md. 1/18 denetimi (koordinatör, 22:46): sahip kuralı kendisi koyuyor ve geri alabiliyor; Md. 7 için iki daraltma (madde 1 ve 2) onaydan önce metne girdi. Mevcut ön kayıtlar değişmez (K-119).

**K-119. Ana Plan v1 onaylandı (sahibin kendi yazısı, 19.11.2026, koordinatör oturumu; kayıt 16:37).** Sahibin sözleri: "Ana Plan v1'i (KOORDINATOR_TALIMATI_ANA_PLAN_V1.md) onaylıyorum: fazlar ve kapılar; Ç1–Ç6 çözümleri önerildiği gibi (Ç3'te düzeltilmiş kod hüküm sayılır); İstatistik Protokolü v1 eşikleri (t ≥ 3, deflated Sharpe ≥ 0,95, 9 varyant ızgarası, 2 kat maliyette çökmeme, ≥10 yıl resmî veri); karmaşıklık bütçesi. Uygulamaya geçebilirsin." Plan metni sahibin klasöründedir (`C:\Users\hsnkl\Yeni klasör\quantbist-talimatlar\`), kaynak merkez oturumu. **Uygulama yorumu (çelişki denetimi 19.11, kayıt sonuç görülmeden):** (1) Ön kayıt metinleri (K-28/RESEARCH_LOG a4, K-93, K-94) değişmez. Ç3: a4 için tarihli EK; düzeltilmiş kodun sonucu hüküm, eski kodun sonucu da raporlanır. (2) İstatistik Protokolü v1 eşikleri ve "2 kat maliyette çökmeme" yalnız bundan sonra yazılan ön kayıtlara uygulanır; a4, K-93 ve K-94'e geriye dönük uygulanmaz, orada yalnız bilgi olarak raporlanır (K-103). (3) Ç2: 31.05.2027 K-107(1) kararı işletme değerlendirmesi olur, kanıt değerlendirmesi Kasım 2027; K-107(1) metni değişmez, bu kayıt onun tarihli ekidir. (4) Ç5: kâğıt kayıtta eski satır değiştirilmez ya da silinmez (CHARTER, K-54); işaretler yeni satır/alan olarak eklenir; nötr deneme K-94'ün 60 seansına sayılmaz. (5) Ç6: uzak dal silme geri alınamaz olduğundan karmaşıklık bütçesi dal silmeden (emekli listesi, etiket) uygulanır; silme ayrıca sahibin yazısıyla. Eski .env kopyası ve ANAYASA "Amaç" bu onayın dışındadır. (6) K-106 ve K-108 sürer: 18.12 öncesi hipotez testi yok; F0b'deki A3 yeniden koşusu yeni ölçümdür, önce `on-kayit`. (7) **Açık nokta:** planın F2 bölümündeki a5 geçmiş veri koşusu (Nisan–Mayıs 2027) K-22'nin "6 ayda en çok bir döngü" kuralıyla ve a5'in en erken 27.10.2027 tarihiyle çelişiyor; sahibe soruldu, cevaba kadar K-22 geçerli.

**K-118. Sahibin kalıcı yetki devri (19.11.2026; sahibin kendi yazısı, koordinatör oturumu, ANAYASA Md. 8 kapsamında açık onay; kayıt 16:28).** Sahip, koordinatör oturumuna "KALICI YETKİ DEVRİ (sahibin kendi beyanıdır, ANAYASA Md. 8 kapsamında açık onaydır)" başlıklı metni kendisi gönderdi. Geri alınana kadar sahipten ayrıca onay beklenmeyen işler: (1) teknik ve operasyonel işler (kod, test, veri hattı, altyapı, otomasyon, zamanlama, bakım, hata düzeltme); (2) önceden kaydedilmiş planlara uygun araştırma yürütme, veri toplama, raporlama; (3) planlama (iş sırası, öncelik, takvim, yeni talimat dosyalarının uygulanması); (4) merkez oturumdan gelen öneriler, makul ve geri alınabilirse. Kayıt atfı: "sahip yetki devri (19.11.2026)". **Her zaman sahipte kalır, toplu ve kısa getirilir:** gerçek para, aracı kurum hesabı, şifre, token; ANAYASA değişikliği; başarı eşiklerinin ve ön kayıtların onayı (eşikler sonuç görülmeden belirlenir, ön kayıtlar asla düzenlenmez); geri alınamaz silme (rutin temizlik hariç). **Değişmeyen sınırlar:** CHARTER kesin sınırları (K-54), K-106 dönem kuralı ve K-108 altın kuralı (18.12 öncesi hipotez testi yok), kod yalnız dal + `surum-kapisi`, kapının ALONE koşulu (sahibin tek komutu), canlı klasöre yazma yok. **Md. 8 yorumu:** onay sahibin bu yazısıdır; merkez oturumun önerisi onay değil girdidir, uygulama kararını koordinatör bu devir içinde verir ve kaydeder. Md. 8'in kendisi değişmedi (K-101 önerisi 25.11'de ayrıca). **Rapor:** her akşam sahibe 3 satır: ne yapıldı, ne sırada, sahipten ne bekleniyor ("yok" dahil). **Geri alma:** sahibin "Kalıcı yetki devrini geri alıyorum." yazısı.

**K-117. Öğrenci döngüsü: her akşam tekrar, önce onarım, sonra ilerleme (sahibin talimatı 19.11.2026; kaynak: merkez oturumu, `quantbist-talimatlar/KOORDINATOR_TALIMATI_OGRENCI_DONGUSU.md`; kayıt 16:13).** Sahibin sözleri: "bunu bir öğrenci Şu. Her gün gördüğü derslerin akşam tekrarını yapıp eksik, gedik bir şey tespit ettiği zaman daha çok çalışıp daha iyi bir şekilde pekiştirsin. Ayrıca öğrenemediği yerlerin üzerine veya eksik, hata gördüğü yerlerin tespitini yapıp bu hataları düzenleyip daha sonra bir sonraki aşamaya geçsin istiyorum." EK için: "senin katabileceğin şeyler varsa bunları katarsan … bizim oluşturmaya çalıştığımız sistemlerin benzeri birçok kurulum, sistem, program olmuştur. Bunları da baz alarak devam ettirelim." Kalıcı çalışma kuralıdır. **(1) Akşam tekrarı:** günün son kurulumunun sağlık kontrolünden hemen sonra (OPERATIONS §0); her iş için kanıtla (test, sağlık, log, Telegram) AAR'nin dört sorusu; eksik ve hatalar `docs/DERS_DEFTERI.md`'ye (yalnız ekleme); hata yoksa "Bugün yeni hata yok." **(2) Önce onarım:** ertesi günün ilk işi açık kritik ve orta bulgulardır; kapanmadan yeni aşama, özellik, dalga ya da madde açılmaz; kapanamayan bulgu gerekçeyle ertelenir ve deftere yazılır; düşükler sıraya girer. **(3) Pekiştirme:** her düzeltmeye koruma (test ya da otomatik kontrol); aynı tür hata ikinci kez görülürse "tekrar eden hata", kök neden incelemesi, süreç değişikliği. **(4) Anlaşılamayan yerler:** "anlaşılamadı" etiketiyle yazılır, ertesi gün önce araştırılır; sürerse sahibe 07:00–23:00 arasında sorulur (K-107 (3)). **(5) Aşama kapısı:** maddeler kanıtla bitmiş, o aşamaya ait açık kritik/orta bulgu yok, tam test paketi yeşil; geçiş karar defterine yazılır, sonra yeni aşama açılır. **EK:** (A) AAR dört soru: ne olmalıydı, ne oldu, fark neden, neyi sürdürüp neyi iyileştiriyoruz. (B) 5 Neden; asıl nedene inilmeden kritik/orta bulgu kapanmaz; suçlamasız inceleme. (C) Poka-yoke: "dikkat ederiz" koruma sayılmaz. (D) Aralıklı tekrar: kapanan bulgu 1, 7, 30 gün sonra yeniden kontrol; hata dönerse bulgu yeniden açılır ve tekrar eden sayılır. (E) Her dersten bir kontrol maddesi; `docs/KAPI_KONTROL_LISTESI.md` her kurulum kapısından önce okunur ve işaretlenir. (F) Hata bütçesi: haftada 1'den fazla kritik ya da 4'ten fazla orta yeni hata ya da herhangi bir tekrar eden hata → ertesi hafta yalnız onarım; durum haftalık karnede. (G) Aşama kapısına ek: o aşamada kapanan bulguların 7. gün kontrolleri geçmiş olmalı. (H) Gün bir PDCA döngüsü: sabah onarım, gün içi iş, akşam tekrar, dersler/koruma/liste. (I) Haftalık karneye "Devam et / Bırak / Başla" ve eğilimler: yakalanan hata, ortalama kapanma süresi, tekrar oranı, kaçan hata oranı (canlıda / kapıda). (J) Aylık A–Z denetimi bağımsız doğrulayıcıdır; bulgularına 7 gün içinde "kabul / ret + gerekçe" yanıtı verilir ve kayda geçer. **Yerleşim:** OPERATIONS §0 ve §0a, `docs/OTONOM_KURALLAR.md` "Öğrenci döngüsü (K-117)", `docs/DERS_DEFTERI.md`, `docs/KAPI_KONTROL_LISTESI.md` (iki yeni dosyayı sahip açıkça istedi; K-106 (1) dondurmasına sahibin istisnasıdır). Ayrı dal ve kurulum kapısıyla girer. **Eşikler:** F'deki sayılar varsayılandır; sahip değiştirebilir. **ANAYASA:** kuralın anayasaya girmesi gerekirse ayrı öneri olarak gelir (Md. 17, 7 gün soğuma); bu kayıt anayasayı değiştirmez. K-106 dönemindeki işler (a)–(e) aynen sürer; "yalnız onarım" haftası bu türleri daraltır, genişletmez. Bu dalda defter ve liste boştur; ilk kayıtları (talimat 7: altı bulgu ve dersleri) koordinatör ilk akşam tekrarında yazar. `scripts/surum_kapisi.py` listeyi henüz okumuyor; robot kapıdan önce elle okur (OTONOM_KURALLAR K-117 madde 10). Biçim kontrolü: `tests/test_ogrenci_dongusu.py`.

**K-116. Haftalık araştırma işinin kural testi adımları 18.12.2026'ya kadar durur (sahibin kararı 19.11.2026 15:59 "k1 kararını onaylıyorum", ed6207bb oturumu üzerinden; öncesinde merkez oturuma "en doğru kararı sen ver"; kayıt 16:05).** `.github/workflows/research.yml` içinde kural testi adımları `if: false  # K-116` ile durdurulur: strateji araştırması (`core.backtest.research`, bugünkü liste ve tek günlük kapanış düzeltmeli hâli dahil), Aşama 3 (`core.backtest.phase3`), a4 (`core.backtest.a4`) ve aday kurallar (`core.backtest.candidates --pit`). Veri adımları çalışmaya devam eder: fiyat indirme (`core.market.update`) ve USD/TRY bültenleri (`core.market.macro`); teknik görünüm geçmişi, düşüş teşhisi, takvim, kurumsal işlem, KAP, ikinci kaynak, karşılaştırma ve kayıt adımları değişmez. Durdurulan adımların rapor dosyalarına gerekçe satırı yazılır; iş başarılı biter, `/durum` son çalışmayı yeşil görür. Gerekçe: hiçbir K kaydı bu adımları muaf tutmuyor; holdout 02.11.2026'da başladı (K-22), phase3 ve research fiyatları 30.10.2026'da kesiyor (`run.py:30,38`), a4 açılış tarihi 27.04.2027 (`a4.py:36`). a4 ön kaydının metni ve tarihleri (`RESEARCH_LOG.md:455`, K-28) değişmez; 27.04.2027 taraması değişmez. Geri alınabilir: her adımdaki tek `if: false` satırı silinir; yeniden açma 18.12 paketinde yapılır (`tests/test_research_workflow_pause.py` o pakette güncellenir).
- 19.11.2026 not: a4 ay sonu kalıbı (VD #2 kapanışında bulundu, `_monthly_lowest`, H4/H5): a4 koduna ve ön kayıt metnine şimdi dokunulmaz; sahip kararı koordinatöre bıraktı ('en doğru kararı sen ver', 19.11 16:01); düzeltme kararı 18.12 paketinde, 27.04.2027 taramasından önce, tarihli yeni sürüm olarak.
- 02.12.2026 EK (sahibin koordinatör oturumundaki 02.12 sözü "Yayım sürsün"; merkez denetimi 01.12 bulgu 1): `/tara` şablon karnesi adımı (`research.yml`, `python -m core.screen.templates`) K-116 kapsamına ALINMADI, sahibin kararıyla muaftır; haftalık iş zirveye_yakin, goreli_guc_ust, dusuk_oynaklik ve asiri_satim karnelerini (2023-08 – 30.10.2026) herkese açık research-results dalına yazmayı sürdürür. Sonuç: bu dört şablonun bu penceredeki sonuçları görülmüş sayılır; T2, T3, F4 ve T5'in 18.12 ön kaydında "benzer kuralın sonucu görüldü" notu yazılır; deneme sayısına (N) nasıl gireceği Z21 sorusunda sahibe sorulur. Koordinatörün aynı gün hazırladığı duraklatma commit'i 5559c0c kurulmadı (emekli).

**K-115. Endeksten çıkan hisselerin fiyatı (veri denetimi #8; sahibin kararı 19.11.2026 "#8 kararım: (a)"; kayıt 15:26).** Endeksten çıkan 75 hissenin fiyatı indirilmeye devam eder; her biri tarihli olarak "endeks dışı" işaretlenir ve bugünkü aday listelerine girmez. İşlemden tamamen kalkan hisse için fiyat uydurulmaz; o tarihle "işlem dışı" işaretlenir. Uygulama davranış değişikliğidir: ayrı dal, D1'den sonra, kapıdan geçer; #2'den (ileriye bakma testi) sonra sıraya alınır. Yapımdan önce denetlenir: Yahoo istek yükü (75 ek sembol), `ever_members` / `COVERAGE_START` sonuçlarının değişmemesi, K-93 ve K-94 ön kayıtlarına etki; etki varsa uygulanmaz, sahibe karar talebi olarak yazılır. Bu akşamın sırası sahibin: (1) K, B, T kurulumları ve sağlık, (2) S3 tarihinin dalda eşitlenmesi, (3) #2 yarın gündüz, önce başarısız test.

**K-114. Sabah tablosunun filtreleri (sahibin seçimi 19.11.2026 "(a) A100, GC, KRL"; kayıt 10:37).** Sabah tablosunda `bist100_aday` (A100), `bist100_geri_cekilme` (GC) ve `bist100_kirilim` (KRL) kalır. `bist30_aday` (A100'ün tam alt kümesi) ve `bist100_trend` (A100 ile büyük ölçüde örtüşür) yalnız sabah tablosundan çıkarılır. Tanımlar ve abonelik kayıtları silinmez; kişisel kayıtlara dokunulmaz (`core/screen/subscriptions.py` MORNING_EXCLUDED). Filtrelerin değeri 18.12 sonrası ön kayıtlı testle ölçülür.

**K-113. 18.12 öncesi altyapı programı ve sabah mesajının sadeleştirilmesi (sahibin talimatı 19.11.2026; kayıt 10:09).** Çerçeve: kâr aranmaz; altyapı, veri ve kayıt sağlamlaştırılır; 18.12 öncesi hiçbir hipotez testi ya da sinyali çalıştırılmaz; gerçek para yok. Kaynak: sahibin `ARASTIRMA_SISTEMLER.md` raporu; rapordaki "doğrulanamadı" notları (ör. günlük fiyat sınırı) doğrulanmış sayılmaz. Dalgalar: (1) #2, #4, #7, #12, #13 ve #15; (2) #1, #3, #6, #8, #11; (3) #9 (yalnız nötr kural), #10 ve #14 taslakları; #5 ayrı izlenir. Bir dalga gecikirse sonrakine geçilmez, sahibe bildirilir. Sahibin kararına kalan taslaklar (#3 bayraklı hisse kuralı, #10 risk eşikleri, #14 geçme ölçütleri) haftada en fazla biri olarak sunulur. **Dalga 1'de verilen teknik tanımlar (sonuç görülmeden):** USD trendi bir gösterim alanıdır: USD fiyatı = kapanış / aynı günün TCMB kuru; son USD fiyatı 200 günlük ortalamasının üstündeyse ↑, altındaysa ↓, veri yoksa —. Filtre kaydının sonucu, kayıttan 20 XU100 seansı sonra nominal, XU100'e göre, USD ve reel getiri olarak yazılır; isabet oranı ya da istatistik hesaplanmaz. Tahmin defterinde referans fiyat, yayın günü ya da öncesindeki son kapanıştır; Brier skoru yalnız tuttu/tutmadı sonuçlarında ve kaynak başına en az 20 olasılıklı satırda hesaplanır. **EVDS:** anahtar için hesap ve token gerekir; Claude kurmaz. İhtiyaç anahtarsız TCMB/TÜİK kaynaklarıyla karşılanıyor (DATA_SOURCES). **#5:** sahibin onayı (19.11, "onaylıyorum ben") ile geçmiş BIST 100 bileşen tablosu Borsa İstanbul çeyreklik duyurularından geriye doğru derleniyor: önce 2018, sonra 2015 Ç3, sonra 2012.

**K-112. Sahibin üç kararı (19.11.2026, sahibin yazısı "1 evet bağla, 2 kabul, 3 18.12 paketine kalsın"; kayıt 08:24).** (1) Tahmin defterinin işaretleme komutu bota bağlanır: hafta içi 19:15, K-110 kuralları, sonuçlar `data/tahmin_sonuclari.csv`. Davranış değişikliğidir; sürüm 0.99.151, kapıdan geçer. (2) Haftalık topluluk taraması: sahip pazar günü XU100 ve 5–10 hisse için seviyeleri ve al/sat etiket sayısını yazar; koordinatör deftere `kayit_turu=topluluk` satırı olarak işler. Metin kopyalanmaz, yazar adı depoya girmez; robot tarama yapmaz. (3) ANAYASA Amaç bölümü 26.11'de onaya açılmaz, 18.12 karar paketine kalır (K-106 ile uyumlu). 26.11'de yalnız tek satırlık not yazılır.

**K-111. ANAYASA'ya "Amaç" bölümü önerildi; soğuma süresi 26.11.2026'da biter (sahibin önerisi 19.11.2026; kayıt 03:24).** Metin `docs/ANAYASA.md`'ye "TASLAK, yürürlükte değil" başlığıyla, Başlangıç ile Bölüm I arasına eklendi. Sahip 26.11.2026'da ya da sonrasında ayrıca "onaylıyorum" yazarsa yürürlüğe girer; yazmazsa taslak kalır. Onaylanana kadar yalnız yön bilgisidir, hiçbir iş planını değiştirmez. Md. 8 değişikliğinden ayrıdır. **Not 1:** öneri metni soğuma süresi için "10. madde"yi anıyor; depodaki ANAYASA'da değişiklik usulü Md. 17'dir (Md. 10 İzlenebilirlik). Uygulanan kural aynıdır (7 gün); metin değiştirilmedi. **Not 2:** K-106 (1) anayasa değişikliklerini 18.12'den sonra tek pakete bırakıyor. 26.11 onayı K-106'ya bir istisna olur; bu sahibin kararıdır. **Hatırlatma:** 26.11.2026 sabahı tek satır "Amaç bölümü onayını bekliyor." (tek seferlik zamanlanmış görev ve robot kuralı).

**K-110. Tahmin defteri, kaynak karnesi ve piyasa notu şablonu: ön kayıt (sahibin talimatı 19.11.2026 "Topluluk teknik yorumlarından çıkan dersler"; kayıt 03:24).** Kaynak: sahibin `quantbist-talimatlar/TEKNIK_YORUM_DERSLERI.md` dosyası (bölüm 3a, 3d, 4, 5). Bu kayıt bir hipotez testi değildir; K-106 dönemi içinde yalnız hazırlık, kayıt ve biçim işidir. Havuz adaylarına (T1–T5, F1–F8, C1, H-TA1–H-TA7) dokunulmaz (K-108 altın kural). **Soru:** defterdeki dış kaynak ve sistem tahminleri, kendi yazdıkları seviye ve son tarihle, ne sıklıkla gerçekleşiyor? **Veri:** `docs/TAHMIN_DEFTERI.csv` (7 satır, hepsi 19.11.2026); BIST satırları için yalnız günlük kapanış (`data/market.db`, sembol `.IS`). Holdout'a dokunulmaz. BIST dışı varlıklar (XAU, BTC) için yeni veri kaynağı açılmaz; bu satırlar "elle" işaretlenir. **Ölçüt (işaretleme kuralı, sonuç görülmeden):** satır yalnız son tarihi geçtikten sonra işaretlenir. Tarih gününden sonraki kapanışlardan son tarih dahil hepsi sırayla okunur; gün içi değme sayılmaz. Her kapanışta önce geçersizlik denetlenir: aşılırsa sonuç "tutmadı" olur, tetikten önce de olsa. Sonra tetik denetlenir ("hemen" baştan tetiklenmiş sayılır; "üstü" kapanış > seviye, "altı" kapanış < seviye). Hedef, tetik gününden başlayarak denetlenir (yukarı: kapanış ≥ hedef, aşağı: kapanış ≤ hedef); ulaşılırsa sonuç "tuttu" olur. Süre tetiksiz dolarsa "tetiklenmedi"; tetiklenmiş ama hedefe varmamışsa "tutmadı"; pencerede hiç kapanış yoksa "ölçülemez". Kademeli hedefte yalnız ilk hedef işaretlenir. Kurallı olmayan tetik ("bölgede red") "elle" sayılır. "Geçersiz" sonucu yalnız elle verilir. Sonuçlar: tuttu / tutmadı / tetiklenmedi / geçersiz / ölçülemez. **Kaynak karnesi:** kaynak başına ortalama puan (11 üzerinden), isabet oranı = tuttu / (tuttu + tutmadı), N ile birlikte; tetiklenmedi ayrı sayılır. Tutarlılık = aynı varlıkta tarih sırasıyla yön değiştirme sayısı. N < 10 ise oran yazılmaz, "yetersiz örnek" yazılır. **Deneme sayısı:** bu bir kural testi değildir; DSR ve çoklu test N'sine eklenmez. **Beklenti (ölçümden önce):** 18.12'ye kadar hiçbir kaynakta N 10'a ulaşmaz; karne yalnız "yetersiz örnek" gösterir. İlk otomatik işaretlenebilir satır T-20261119-1 (ASELS, son tarih 03.12). **Reddedilen:** sonuca göre tetik, hedef, geçersizlik, son tarih ya da kuralı değiştirmek; "varsayım" yazılmış son tarihleri sonradan uzatmak; tutmayan satırı silmek. **Araç:** `core/research/tahmin_defteri.py` (işaretleme ve karne), `core/reports/piyasa_notu.py` (şablon), testler `tests/test_research_tahmin_defteri.py` (yalnız sentetik veri). İşaretleme komutu zamanlanmadı; bota bağlanması davranış değişikliğidir, sahibin onayıyla girer. **Piyasa notu şablonu (yalnız hisse ve endeks notları için; yönetim raporlarının biçimi CHARTER_2028 §7'de ayrı kalır):** fiyat tarih ve saatle; süre; TL ve USD bazlı konum; bekleme bölgesi ve teyit; sayıyla geçersizlik; hedef/ATR oranı (1'in altıysa "gürültü"); geçmiş oran ya da "henüz ölçülmedi"; tek cümle özet; uyarı. Sayısız sıfat ("güçlü", "kalıcı" vb.) ve al/sat sözcükleri kodda reddedilir; yalnız senaryo yazılır. Şablon bugün botun hiçbir çıktısına bağlı değildir; bağlanması davranış değişikliğidir, onayla girer. **Haftalık topluluk taraması:** bot bunu yapamaz. TradingView'un otomatik okunması kullanım şartlarına takılır ve tarama altyapısı kurulmaz. Öneri, sahibin kararı için: pazar günü sahip XU100 ve 5–10 hisse için gördüğü seviyeleri ve al/sat etiket sayısını bir oturuma yazar; Claude bunu deftere tek satır olarak (`kayit_turu=topluluk`) işler. Metin kopyalanmaz, yazar adı depoya yazılmaz; kaynaklar kodla (`ornek-n`, `topluluk-...`) tutulur, çünkü depo herkese açıktır (K-109). **18.12 hazırlık dosyasına girecekler (K-108):** (B5a) Günlük USD/TRY: **zaten var.** TCMB gösterge kur bülteni `core/market/macro.py` (`load_usdtry`, `usd_return`, Yahoo USDTRY=X ikinci kaynak kıyası); yeni kaynak gerekmez. Eksik olan, kartlara "USD bazlı sonuç" sütunu ve hisse kapanışının USD'ye çevrilmesidir; bu bir rapor sütunudur, kural değildir. (B5b) Olay bayrağı: soruşturma, TMSF kayyumu, işlem yasağı, brüt takas ve devre kesici için hisse–tarih listesi; kaynak KAP. Kodda bugün böyle bir liste yok. KAP'ın kullanım koşulu teyit edilmedi (K-109 d). Bayraklı hisselerin testte nasıl ele alınacağı sahibin kararıdır. (B6) H-TA eşlemesi (dosyanın bölüm 5'i): H-TA6 ayrı kart değil, T1'in filtre raporudur; H-TA2 T5'in varyantıdır ve yapılırsa N'ye eklenir; H-TA5 T4'e ek ölçümdür; H-TA4 "USD bazlı sonuç" sütunudur; H-TA1 ve H-TA3 düşük önceliklidir; H-TA7 yalnız ileriye dönük defter kaydıdır. Parametre optimizasyonu yapılmaz, denenen her varyant N'ye yazılır. Hangisinin 1. dalgaya gireceği sahibin kararıdır.

**K-110 düzeltme (03:35, kırmızı takım; hiçbir satır işaretlenmeden önce, K-110 silinmedi, Md. 11).** (a) Veri son tarih gününün kapanışına ulaşmadıysa satır yalnız mevcut kapanışlarda geçersizlik ya da hedef zaten görüldüyse işaretlenir; görülmediyse bekler (önceden eksik veriyle "tutmadı"/"ölçülemez" kalıcı yazılabiliyordu). "Ölçülemez" yalnız veri son tarihe ulaştığı hâlde pencerede kapanış yoksa verilir. (b) Saat dilimli tarih dizini İstanbul gününe çevrilir. (c) Geçersizliği tetiğin yanlış tarafında olan satır reddedilir. (d) Topluluk satırları da karnede kendi kaynağıyla görünür. (e) Şablon: yasak sözcükler gövde olarak eşleşir ("alınabilir", "satış", "güçlüdür", "kalıcılık", "fırsatı", büyük İ dahil); "kesin" yasaktan çıkarıldı (sahibin iyi örneği: "kesin değil"). Bilinen sınır: "alındı", "perakende satışlar" gibi masum ifadeler de reddedilir; yazar başka sözcük seçer. Sayılar Türkçe biçimde (11.300,00); fiyat zamanı YYYY-AA-GG SS:DD olmadan reddedilir; 3a'daki küçük resim, bölgeler, alternatif senaryo ve arka plan alanları eklendi. Çürütülemeyenler: işaretleme sırası, 7 satırın kaynağa uygunluğu (seviye, son tarih, puan 7/3/11/6/4/6), Amaç metninin özü, Md. 17 notu, USD/TRY'nin macro.py'de var olduğu.

**K-109. Gelir sınırı (SPK), veri şartları ve olay kaydı biçimi (sahibin isteği 19.11.2026; kayıt 02:01).** Üç eksik kapatıldı. Yeni belge açılmadı (K-106); kurallar var olan belgelere işlendi. **(1) SPK lisans sınırı.** Resmî metin okundu, hukuki görüş değildir. Yatırım danışmanlığı bir yatırım hizmetidir (SPKn md. 37/1-d). Düzenli ya da ticari yapılması SPK izni ister (md. 39/1). Kişiye ya da benzer gruba yönelik yönlendirici tavsiye danışmanlıktır (Tebliğ III-37.1 md. 45/1); takip ya da kopyalama imkânı da danışmanlık sayılır (md. 45/3). Bu faaliyeti yalnız izinli kuruluşlar yapabilir (md. 46). İzinsiz faaliyetin cezası 2–5 yıl hapistir (md. 109/2). **Kural:** QuantBIST'in sinyal, tavsiye, uyarı, abonelik ya da kopyalama özelliği sahibin kendisi dışında hiç kimseye sunulmaz; ücretli de ücretsiz de olsa. Claude böyle bir gelir modeli tasarlamaz ve hazırlamaz. Gelir modeli düşünülmeden önce iki şey gerekir: bir avukatın yazılı görüşü ve sahibin yazılı kapsam kararı (CHARTER_2028 §2). Genel yorumun hangi koşulda serbest olduğu "henüz bilinmiyor" olarak kalır. Ayrıntı: CHARTER_2028 §2, RISKS R7a. **(2) Veri şartları.** K-54 kabulü yalnız kişisel ve ticari olmayan kullanım içindir (AUDIT D15). Gelire yönelik ilk adımdan önce lisanslı ya da ticari kullanıma izinli bir veri kaynağı gerekir; TCMB ve TÜİK verisi için de izin alınır. Ayrıntı: DATA_SOURCES (Yahoo, "Ticari kullanım tetikleyicisi"), RISKS R7b. **(3) Olay kaydı biçimi.** OPERATIONS §7d. Başlıklar: ne oldu, nasıl fark edildi, kök neden, düzeltme, tekrarını önleme, sayaçlara etkisi, açık kalan. Kayıt o günün günlüğüne yazılır. İlk kayıt OK-20261119-1 (tahmini saatler). **Kırmızı takım:** bu kayıt temiz bağlamlı bir alt ajana "çürüt" göreviyle verildi; sonucu NIGHT_LOG_2026-11-19'da.

**K-109 düzeltme ve ek (02:05, kırmızı takım; K-109 silinmedi, Md. 11).** (a) Md. 39/1'in tam ifadesi "düzenli uğraşı, ticari veya mesleki faaliyet olarak"tır; K-109'daki "düzenli ya da ticari" eksikti. (b) Tebliğ md. 45/2: "Genel yatırım tavsiyeleri ile finansal bilgi sunulması birinci fıkra kapsamında değildir." Md. 73 genel yatırım tavsiyesini, medya ve elektronik ortam dahil, ayrı bir faaliyet olarak düzenler. Md. 80 finansal bilgiyi tanımlar. Bu yüzden ücretsiz bir kanalın danışmanlık mı, genel yatırım tavsiyesi mi yoksa finansal bilgi mi sayıldığı **henüz bilinmiyor**; sınıfı avukat belirler. Kural aynen kalır: avukat görüşü ve sahibin yazılı kararı olmadan hiçbir sınıfta başkasına sunum yapılmaz. (c) **Sunum yolları:** iletme (forward), ekran görüntüsü, ortak sohbet ya da grup, paylaşılan rapor ve herkese açık depo da "sunmak" sayılır. Kod bugün komutları ve düğmeleri yalnız CHAT_ID ve USER_ID'ye açıyor (bot/handlers.py:258). Ancak CHAT_ID'nin özel sohbet olduğunu denetlemiyor (core/infrastructure/settings.py:80); CHAT_ID bir gruba ayarlanırsa zamanlanmış raporlar oradaki herkese gider. Açılış denetimi (CHAT_ID > 0 ve USER_ID'ye eşit) davranış değişikliğidir: ayrı dalda hazırlanır, sahibin onayıyla girer (Bekleyenler). GitHub deposu herkese açık. İçinde model çıktısı (ör. `data/view_expectations.csv`) ve Borsa İstanbul kaynaklı dosyalar (AUDIT D14) var. Görünürlük sahibin kararıdır (RISKS R7a). (d) Veri tetikleyicisi yalnız Yahoo, TCMB ve TÜİK değil, "kişisel ya da ticari olmayan kullanım" koşullu bütün kaynakları kapsar: Borsa İstanbul DataStore ve borsaistanbul.com dosyaları; KAP'ın koşulu teyit edilmedi. (e) K-106 ilişkisi: K-109, sahibin açık isteğiyle yapılmış bir istisnadır. Yeni belge açılmadı, ama iş (a)–(d) türlerinden birine girmiyordu.

**K-108. K-106 genişletmesi: "Takvim gelince hazır ol" (sahibin yazısı 19.11.2026; kayıt 01:38).** **Amaç:** 18.12, 06.01.2027 ve 27.04.2027 geldiğinde beklemeden, temiz veriyle ve hazır araçlarla teste başlamak. Sonucu iyileştirmek amaç değildir; amaç sonucun güvenilirliği ve hazır olma hızıdır. K-106'nın dört iş türüne beşincisi eklenir: **(e) dalga hazırlığı.** Yalnız test, araç ve belgedir; dalda kalır, canlıya girmez. Davranış değiştiren her şey sahibin onayıyla girer. Yeni yönetim belgesi, seviye ya da özellik açmaz. **ALTIN KURAL:** havuzdaki hiçbir aday kural (T1–T5, F1–F8, C1) geçmiş ya da canlı veride çalıştırılmaz, sonucu hesaplanmaz, "bir bakalım" denemesi yapılmaz. Araçlar yalnız sentetik ya da sahte veriyle sınanır. İhlal KRİTİK sapmadır. **Öncelik sırası:** (1) Veri kalitesi: önce VERI_DENETIMI #2 (kesilmiş geçmiş testi) ve #8 (endeksten çıkan hisselerin 28.10'da kesilen fiyatları). Hedef: 18.12'den önce açık YÜKSEK bulgu kalmaması. (2) Test hattı: ARS-1 araçları (PSR, DSR, CPCV, PBO, maliyet modeli, R-4 rastgele kıyas, rejim raporu) tek komutla çalışan bir hatta birleştirilir. Hat uçtan uca yalnız sentetik veriyle doğrulanır: gömülü etkiyi bulmalı, etkisiz veride bulmamalı. (3) 1. dalga verisi (HIPOTEZ_HAVUZU.md sürüm 2): T1 için nakit getiri serisi (ücretsiz ve izinli kaynak) ve BIST100 tarihsel üyelik listesi (D-2). Yalnız toplanır ve doğrulanır; kural çalıştırılmaz. (4) Ön kayıt taslakları: T1 ve T5 için ARS-1 biçiminde (tanım, evren, maliyet, kıyas, başarı ölçütü; eşikler havuzdaki öneridir). Taslak sahip onaylamadan kesinleşmez. Sonuç görülmeden yazıldığı commit zamanıyla kanıtlanır. (5) 2. dalga veri araştırması, yalnız rapor: zamana sadık bilanço ve KAP açıklama tarihi için ücretsiz ve izinli kaynak, TMS 29 kırılması, bedelli ile bedelsiz artırımın KAP'tan ayrılabilirliği (F7). Ücretli kaynak önerilmez. (6) Maliyet parametreleri: komisyon, BSMV, borsa payı ve tipik alış-satış farkı için kamuya açık kanıt ve öneri tablosu. Değerleri sahip onaylar. **Sınırlar:** kurulum zinciri, sayaçlar (S2 07.12, S3 18.12) ve gerçek hata düzeltmeleri her zaman önce gelir. Haftalık kota %70'i geçerse 5. ve 6. maddeler bırakılır. Sohbet en fazla 10 satırdır. Taslak onayları tek tek sorulmaz, 18.12 karar paketinde toplanır. **18.12 hazırlık dosyası (tek sayfa):** veri denetiminde açık bulgu sayısı; test hattının sentetik doğrulama sonucu; onaya hazır T1/T5 taslakları; 2. dalga veri kaynağı bulgusu; maliyet parametresi önerisi; sahipten beklenen kararlar. Yürürlük: K-106 ile birlikte, 19.11 sabah sözlerinden (08:40 K) sonra.

**K-107. Sahibin bakışı: ön kayıtlı çıkış kararı (Mayıs 2027), gerçek para ayrımı, sahibin zamanı, kota şeffaflığı, düşük bakım (sahibin yazısı 19.11.2026; kayıt 01:13; sonuç görülmeden).** K-106 dönemiyle birlikte, 08:40 K kurulumundan sonra yürürlüktedir. Yeni özellik ya da belge açmaz; kayıt ve işletme kuralıdır. **(1) Çıkış kararı.** 27.04.2027 holdout taramasından sonra, en geç 31.05.2027'de, sahibe tek sayfalık "Devam / Bakım modu" karar sayfası sunulur. Ölçüt bugünden sabittir. S4'te ARS-1 testlerini geçen en az bir kural varsa DEVAM: kâğıt üzerinde izleme (S5). Testler maliyet sonrası, çoklu test düzeltmeli ve rastgele seçimle kıyaslıdır. Böyle bir kural yoksa BAKIM MODU: STRATEGY_2031 senaryo B, yani kapanış raporu, öğrenilen dersler, yalnız izleme ve en düşük bakım yükü. **Batık maliyet kuralı:** ölçüt sonuç görüldükten sonra gevşetilemez. "Biraz daha veri", "bir parametre daha" ya da "bir hipotez daha" bu karar için gerekçe sayılmaz. Yeni hipotez ancak tamamen yeni bir ön kayıt ve yeni bir veri dönemiyle açılır. **(2) Gerçek para ayrımı (ANAYASA Md. 4'ün işletme kuralı).** Hiçbir rapor, öneri ya da karar sayfası gerçek para kullanımını önermez, ima etmez, hesaplamaz (ör. "X TL yatırsaydın" yazılmaz). Sonuçlar yalnız oran, olasılık ve kâğıt portföy olarak yazılır. **(3) Sahibin zamanı ve dinlenmesi.** 23:00–07:00 arasında sahipten karar, onay ya da işlem istenmez; gece raporu sabah okunur. Gece Telegram'a yalnız ANAYASA'daki KRİTİK durumlar gider. Sohbette yeni iş ya da "daha ileri" adım önerilmez; öneriler ayda bir, karar paketinde gelir. Sahibin haftalık süresi (KT-08 vekil ölçüsü) haftalık özete tek satır olarak girer. **(4) Kota şeffaflığı.** Ayın son günündeki karar paketine tek satır: o ayın ortalama ve en yüksek haftalık kota kullanımı, önceki ayla karşılaştırma. Hangi plana ihtiyaç olduğuna sahip karar verir; plan önerisi ya da yorum yapılmaz. **(5) Düşük bakım.** Varsayılan hâl "sessizce çalışan deney"dir. Başarı göstergesi, bir hafta boyunca sahibe hiçbir şey sorulmadan ve hiçbir sorun çıkmadan çalışmaktır. Her ay karar paketine tek satır: önceki aya göre aktif belge sayısı, açık dal sayısı ve kural sayısı (daha sade mi, daha karmaşık mı).

**K-106. Dönem kararı: "Az yeni şey, çok ölçüm", 19.11.2026–18.12.2026 (sahibin yazısı 19.11.2026; kayıt 01:05).** **Gerekçe (sahibin):** yönetim yapısı yeterli. Asıl soru, maliyet sonrası anlamlı bir kural olup olmadığı; bu en erken 06.01.2027'de ve 27.04.2027'de cevaplanır. Karmaşıklık ve sahibin harcadığı zaman ANAYASA Md. 5 ve 6'nın sınırlarını zorluyor. En olası sonuç olumsuz sonuçtur (STRATEGY_2031 senaryo B); sistemin görevi bunu dürüstçe gösterebilmektir. **(1) Dondurma:** 18.12'ye kadar yeni yönetim belgesi, strateji, seviye ya da özellik açılmaz. Açık konular bu dönemde karara bağlanmaz, beklemeye alınır: S6 önerisi, ANAYASA Md. 8 değişikliği (25.11) ve benzerleri. 18.12'den sonra sahibin önüne tek pakette gelir. Bu dönemde yalnız dört tür iş yapılabilir: (a) onaylı kurulum zincirini tamamlamak, (b) sayaçları korumak (S2 07.12, S3 18.12), (c) gerçek hataları düzeltmek, (d) veri kalitesi işleri. Bu dördüne girmeyen iş yapılmaz, Bekleyenler'e yazılır. **(2) Öncelik veri kalitesi:** VERI_DENETIMI bulguları risk sırasıyla ele alınır: D-1, D-2, D-4. Her bulgu için önce etkisi ölçülür, sonra düzeltilir. Davranış değiştiren düzeltme ayrı dalda kalır ve sahibin onayıyla girer. K-93 ya da K-94 ön kaydını etkileyen bir bulgu düzeltilmez; etkisi yazılır ve karar talebi olarak sunulur. Hedef: 06.01.2027'den önce açık YÜKSEK veri bulgusu kalmaması. **(3) Sadeleştirme (sınıf 1, canlıya dokunmadan):** aktif belgeler BELGE_HARITASI'ndaki 4 katmana indirilir; eskiler arşivlenir, silinmez. Çalışma klasörü ve dal envanteri haftada bir temizlenir; dal silinmez. Kullanılmayan özellik için kaldırma önerisi Bekleyenler'e yazılır. **(4) Sahibin zamanı (Md. 6, KT-08):** hedef haftada bir kısa kontrol ve ayda bir karar paketi, toplam haftada en fazla 30 dk. Her hafta rapora "Senden beklenen" madde sayısı ve istenen onay sayısı yazılır. İki hafta üst üste hedef aşılırsa sadeleştirme önerilir. Sohbette en fazla 10 satırlık özet verilir, ayrıntı dosyada durur. **(5) Doğrulama:** "bitti" yalnız kanıtla (commit, test, dosya) söylenir. Raporda adı geçmeyen iş yapılmış sayılmaz. Saatler Get-Date'ten okunur (1ab). Önemli her yeni hesap ya da düzeltme kırmızı takımdan geçer. **(6) Rapor dili:** iyimser dil kullanılmaz; "kanıt şunu gösteriyor" ile "henüz bilinmiyor" ayrı yazılır. Olumsuz bir S4 sonucu başarısızlık sayılmaz; senaryo B uygulanır. **(7) Haftalık ritim:** pazartesi en fazla 3 işlik hafta planı (her iş a–d'den biri); cumartesi SLO satırı ve tek sayfalık özet; ayın son günü karar paketi; bunların dışında Telegram yalnız gerçek sorunda. **Yürürlük:** 19.11 sabahının sözleri tamamlandıktan sonra başlar: 06:00 gölge, 06:30 ön uçuş, 07:00 sabah raporu, 07:40 A, 07:45 karşılaştırma, 08:40 K.

## 18.11.2026

**K-105. S3 müdahalesi: Office kurulumu için yeniden başlatma ve oturum açma (18.11.2026; K-96 uygulaması, sahibin bildirimi).** Sahip, Office 2016'yı kaldırıp Microsoft 365 kurmak için bilgisayarı yeniden başlattı ve hemen oturum açtı. Bunun K-96'ya göre müdahale olarak kaydedilmesini kendisi istedi. **Kanıt (Windows olay günlüğü ve botun kendi kayıtları; saatler tahmin değil):** 22:18:54'te setup.exe (Office) yeniden başlatmayı başlattı (olay 1074); 22:19:18'de bilgisayar açıldı (`LastBootUpTime`); 22:19:42'de oturum açıldı (explorer başlangıcı ve 'QuantBIST Bot' görevinin `LastRunTime`'ı aynı saniye); 22:19:57'de 'QuantBIST v0.99.145 Telegram bot started' satırı yazıldı (`logs/quantbist.log`); 22:20:02'de ilk yaşam sinyali geldi (`logs/heartbeats.csv`); 22:20:03'te Healthchecks'e ulaşıldı (`logs/monitoring.json` ok); 22:22'de ERROR sayısı 0'dı. Yaşam sinyali boşluğu 22:15:25–22:20:02 (yaklaşık 4,6 dk); bu süre SLO'ya yazılır. **Sonuç:** S3 30 gün sayacı 19.11.2026'da yeniden başlar ve **en erken 18.12.2026**'da dolar (K-96'daki 12.12 geçersiz). Ölçüm 18.12 olgunluk ölçümünde yapılır. Aralık planındaki "15.12'ye kadar resmî S3" hedefi bu yüzden tutmaz. Plan gereği tarih kayar, ölçüt gevşemez. **Önlem:** sayaç bitene kadar, planlı yeniden başlatmalar 18.12'den sonraya bırakılır (sahibin kararı). Kalıcı çözüm `docs/S3_OTURUMSUZ_BASLATMA.md`'deki S4U denemesidir; o da sahibin kararıdır.

**K-104. ARS-1 taslaktır; K-103'ün yürürlük ifadesi ve üç boş dosya düzeltildi (18.11.2026 18:26).** (1) **Durum:** sahibin gece talimatı ARS-1'i "taslak olarak ekle" diyor. K-103'teki "yürürlük 18.11.2026" ifadesi, sahibin açık bir yürürlük ifadesi olmadan yapılmış bir yorumdu (Md. 8, 19). Bu kayıt onu düzeltir; K-103 silinmez (Md. 11). ARS-1 sahibin ayrı onayıyla yürürlüğe girer. Faz A ve B'nin araç ve test işleri hiçbir kararı, eşiği ya da canlı raporu değiştirmez; yetki devri sınıf 1 kapsamında yapılabilir. (2) **Çelişki tablosu:** `docs/ARS1_UYUM_1911.md`. 28 satır: 13 var ya da kısmi, 8 yeni, 3 ön kayıtla kilitli (K-93, K-94; ARS testleri yalnız ek bilgi), 2 bugün uygulanamaz (L-2 ve L-3 bağımsız oturum ister), 1 karar talebi, 1 düzeltildi. (3) **S6:** `docs/S6_KARAR_TALEBI.md` (Md. 17; karar en erken 25.11.2026; öneri: S5 açılınca). (4) **Hata ve önlem:** satır sonu dönüştürmede `open(p,'wb').write(...open(p).read()...)` kalıbı, dosyayı okumadan önce boşalttı. Şu üç dosya boş commit edildi: `ANAYASA_UYUM_2026-11-18.md` (2846e8f'den sonraki ilk dönüştürme), `ARASTIRMA_STANDARDI.md` (09cfbb8) ve `S6_KARAR_TALEBI.md` (34d617e). İçerikleri bu commit'le geri yazıldı; `ANAYASA_UYUM` dosyasına bir kayıt notu ve sonraki kararların durumu eklendi. Önlem: dönüştürme artık önce okuyor, sonra yazıyor ve dosya boyutunu doğruluyor. Aynı gün yazılan diğer belgelerin boyutu denetlendi; hepsi dolu. Belgeler canlıya hiç gitmediği için etki yalnız daldadır.

**K-103. Araştırma standardı QB-ARS-1 (18.11.2026 18:20, sahibin metni).** `docs/ARASTIRMA_STANDARDI.md`. Katman 2'ye bağlıdır ve ANAYASA Md. 2, 3 ve 12'yi araştırma yöntemine çevirir. **Yürürlük:** sahibin yazısıyla 18.11.2026. Bu tarihten sonra açılan hipotezlere ve kesinleşmemiş ön kayıtlara uygulanır; 27.04.2027 a4 ön kaydı da buna dahildir. **Kesinleşmiş ön kayıtlar** (K-93, K-94) değiştirilmez. Standardın testleri onlara yalnız "ek bilgi" olarak raporlanır, karar ölçütü olmaz (ANAYASA Md. 3, 11). **§7 S6 önerisi** bir karar talebidir; Claude MATURITY'ye eklemez. **Uygulama:** PROGRAM §10'a eklendi (Faz A 25.11 sonrası, B Aralık–Ocak, C Şubat–Mart, D Nisan başı). Faz A ve B yalnız araç ve test işidir (yetki devri sınıf 1); canlıya dokunmaz.

**K-102. Belge haritası kararları ve yetki devrinin onayı (18.11.2026 17:54, sahibin yazısı: "1b 2-öneri 3b 4b 5-KT 6-onay").** (1) YONETISIM_TASLAGI yalnız özettir; ANAYASA aynen sürer. (2) Sahibin haftalık süre sınırı program süresince (19.11.2026–16.02.2027) 30 dk, sonrasında 15 dk. CHARTER_2028 H4 ve PROGRAM §5 bu kararla uyumlu okunur. (3) "Onay yalnız koordinatör oturumunda" kuralı kalıcı çerçevede işletme kuralı olarak kalır; ANAYASA Md. 8 değişmez. (4) KT-08 için vekil ölçü kullanılır: haftalık onay mesajı sayısı ve "Senden beklenen" madde sayısı. (5) Kontrol numaraları KT-01…KT-10. (6) 4 katmanlı birleştirme onaylandı: ANAYASA / STRATEJİ / YILLIK PLAN / KONTROLLER. Yapım 25.11'e kadar dalda yapılır; eski belgeler `docs/arsiv/`e taşınır, silinmez. **Yetki devri:** sahip "Claude ile para kazanma sistemi" oturumunda hazırlanan 3 sınıflı metni bu oturumda onayladı. Metin K-101 ile `docs/OTONOM_KURALLAR.md` "Yetki devri" bölümünde zaten işlidir; içerik aynıdır. 1. ve 3. sınıf yürürlüktedir. 2. sınıfın "48 saat itiraz etmezsem yap" kuralı ANAYASA Md. 8'e takılır. Sahibin bu onayı, K-101'deki Md. 8 değişiklik önerisini Md. 17 usulüyle başlatır: öneri tarihi 18.11.2026, karar en erken 25.11.2026'da sahibe sunulur. O güne kadar 2. sınıf açık "evet" ile uygulanır.

**K-101. Yetki devri (18.11.2026 17:52, sahibin yazısı).** Sahip, koordinatör oturumunda üç sınıflı bir yetki devri yazdı. Metin `docs/OTONOM_KURALLAR.md` "Yetki devri" bölümündedir. **1. sınıf (sorma, yap, bildir):** belge/test/araç paketlerinin kapıdan geçmesi; onaylı kuyruğun sırası ve zamanlaması; önce kırmızı testle kanıtlanmış hata düzeltmeleri; belge birleştirme ve arşiv (silme yok); kontroller ve kanaryalar. Sahibin açık yazısıyla verilmiş, iş türüyle sınırlı bir ön onaydır (ANAYASA Md. 8). K-100'deki Ç3 = (b) kararının yerine geçer; Ç2 ve Ç4 sürer. **2. sınıf (öner, 48 saat, itiraz yoksa yap):** küçük davranış iyileştirmeleri, döngü iş paketleri, kullanılmayan özelliğin kaldırılması. Bu sınıf sessizliği onay sayar ve **ANAYASA Md. 8 ile çelişir** ("sessizlikten onay çıkarılamaz"). Anayasaya göre çelişen kısım geçersizdir. Md. 17 usulüyle değişiklik yapılana kadar 2. sınıf **açık "evet" ile** uygulanır: öneri Telegram'dan tek mesajla gider; cevap gelmezse iş yapılmaz ve "Bekleyenler"e yazılır. **Md. 8 değişiklik önerisi (Md. 17):** Md. 8'e şu cümlenin eklenmesi: "Sahip, yetki devrinde açıkça tanımladığı iş türleri için, belirli bir süre içinde itiraz etmemeyi onay sayabilir; bu süre 48 saatten kısa olamaz ve çekirdek maddeler (1–4) ile Md. 7'nin ikinci cümlesindeki konular için uygulanmaz." Gerekçe: sahibin zamanı (Md. 6) ve küçük işlerin bekletilmemesi. Karar en erken 25.11.2026'da verilebilir; eski metin arşivlenir. **3. sınıf:** ANAYASA Md. 7 ile aynıdır, ek işlem gerekmez. **Güvence:** her raporda "Devirle yaptıklarım" bölümü bulunur; devirle yapılan iş SLO ihlaline ya da sapmaya yol açarsa o iş türü devirden çıkar; sınıfı belirsiz iş 3. sınıf sayılır.

**K-100. Ç2, Ç3, Ç4, Ç7: yetkiyi genişletmeyen seçenekler (18.11.2026 17:34; sahip ikinci kez "karar kısmı sende" dedi).** Madde 1'e göre Claude kendi yetkisini genişletemez. Bu yüzden her konuda yetkiyi daraltan ya da koruyan seçenek seçildi. Sahip istediği an tek bir yazıyla değiştirebilir (örneğin "Ç3 a"). **Ç3 = (b), toplu onayla.** Canlıya giden her paket sahibin açık onayını ister (Madde 7, 8). Sahibin zamanı korunsun diye (Madde 6, CHARTER_2028 H4) onaylar haftada bir tek mesajda istenir: "Onay listesi" haftalık raporun 3. başlığındadır; her paket tek satır ve risk; sahip "hepsi evet" ya da numara yazar. Acil hata düzeltmesi ayrı sorulur. 10.11 onay devri bu kararla askıya alınır, silinmez (Madde 11). **Ç2 = evet.** Robot şüphede işi yapmaz, "Bekleyenler"e yazar. Bu kural K-99 ve robot kurallarında (1p) zaten uygulanıyor; görev metni değişmedi. **Ç4 = evet.** Silme yok; eski silme izni geçersiz. Disk dolmaya yaklaşırsa robot yalnız uyarır. **Ç7 = SQLite'a dokunulmaz, uyum ⚠️ kalır.** Kâğıt sinyal defterinin aylık CSV dökümü yeni bir koddur. Aralık planı gereği 12.12'den sonraya, KT-09 işi olarak bırakıldı.

**K-99. Anayasa uyum kararlarının ayrımı (18.11.2026 17:30; teknik karar, Madde 7).** Sahip "Karar sen ver" dedi (koordinatör oturumu). Ç2, Ç3, Ç4 ve Ç7 canlı sistemi, zamanlanmış görev metnini ya da anayasanın yorumunu ilgilendiriyor. Madde 1 (yetki yapay zekâya geçemez), Madde 7 (canlı sistem yalnız sahibin) ve Madde 19 (yorumda şüphede sorulur) gereği bunlara Claude karar veremez; bunu yapmak Madde 9'daki yetki aşımı olurdu. **Claude'un verdiği kararlar:** (1) Ç6 teknik bir takvim kararıdır: tek sayfalık özet (Madde 16, STRATEGY S-3 (c)) 31.01.2027'ye kadar yazılır (Aşama 1). (2) Sahip karar verene kadar güvenli varsayılan uygulanır (Madde 13): canlıya yalnız sahibin açıkça onayladığı paketler gider. Bugün onaylı olanlar: 1a', 1d' (18.11 sabah), A, K, B, T (18.11 öğleden sonra ve "Evet, bu gece"). Belge dalı `claude/gece-log-1911` ve sonraki her paket ayrı onay bekler. Robot şüphede iş yapmaz, "Bekleyenler"e yazar (Ç2'nin güvenli yarısı; görev metni değişmez). Silme yapılmaz (Ç4'ün güvenli yarısı). SQLite dosyalarına dokunulmaz (Ç7 durumu sürer). **Sahipte kalan:** Ç2, Ç3, Ç4, Ç7. Öneriler `docs/ANAYASA_UYUM_2026-11-18.md`'dedir.

**K-98. QuantBIST Anayasası yürürlüğe girdi (18.11.2026 17:23, sahibin kararı).** Sahip, koordinatör oturumunda kendi yazısıyla onay verdi ("Evet, yürürlükte"; Madde 8). `docs/ANAYASA.md` (QB-ANAYASA v1.0) belge hiyerarşisinin en üstündedir: ANAYASA > CHARTER > kalıcı çerçeve > tüzük ve stratejiler > görev metinleri. Yürürlük maddesinin istediği uyum taraması `docs/ANAYASA_UYUM_2026-11-18.md`'dedir: 9 satır, 2 uyumlu, 2 belge düzeltmesi yapıldı (Ç1 kayıt biçimi, Ç5 hiyerarşi notu), 5 öneri sahibin kararını bekler (Ç2 robotun şüphede sorması, Ç3 onay devrinin Madde 7 yorumu, Ç4 silme izni, Ç6 tek sayfalık özetin tarihi, Ç7 SQLite yorumu).

**K-97. K-84 ikinci kaynak: seçenek B, K-93 (3) aynen kalır (18.11.2026, kullanıcı kararı, ölçümden önce).** Kullanıcı `docs/K84_IKINCI_KAYNAK_NOTU.md` §4'teki dört seçenekten B'yi seçti (koordinatör oturumunda, 18.11 öğleden sonra). K-93 (3) değişmez: Borsa İstanbul resmî gün sonu verisi ikinci kaynaktır, "tutuyor" = art arda 4 cumartesi Veri doğruluğu ✅, eşik aynı. **Kanıt yorumuna not:** Kasım dosyası ölçülünce iki ayı kapsar. Not bir eşik değişikliği değildir; 4 cumartesinin hepsi Ekim dosyasını ölçerse seri yine geçerlidir, yalnız kanıt tek ayı kapsadığı yazılır. Kasım dosyasını kullanıcı DataStore'dan indirip `data/inbox/bist/` klasörüne koyar. Kullanıcı ayrıca dosya yayımlanınca Telegram'dan haber istedi; bunun nasıl ölçüleceği (DataStore sayfası mı, takvim mi) ayrı bir kullanıcı kararıdır ve bu kayıtla uygulanmaz.

**K-96. S3 sayacı: Windows yeniden başlatmasından sonra oturum açmak müdahaledir (18.11.2026; K-93 (6) yorumu, ölçümden önce).** Kullanıcı kararı Claude'a bıraktı ("Karar sende", 18.11). 12.11 05:46'da Windows Update bilgisayarı yeniden başlattı (olay 1074). "QuantBIST Bot" görevi yalnız oturum açılınca başladığı için bot, kullanıcı oturum açana kadar 109 dk kapalı kaldı (`logs/heartbeats.csv` 05:39–07:28 boş). **Karar: müdahale sayılır.** Bot ancak kullanıcının elle yaptığı bir işlemle geri geldi; elektrik ya da ağ kesintisinde sistem kendi kendine döner, burada dönmedi. Tanımı lehe yorumlamak ölçütü sonradan gevşetmek olurdu. **Sonuç: S3 30 gün sayacı 13.11.2026'da başlar, en erken 12.12.2026'da dolar** (K-93 (6)'daki 03.12 geçersiz). Aynı olay yeniden olursa sayaç yine sıfırlanır. Kalıcı önlem, görevin oturum açılmadan çalışmasıdır; bu Windows hesap şifresi gerektirir, kullanıcıya kalır (K-54). Robot yalnız bekleyen yeniden başlatmayı (`RebootRequired`) önceden bildirir. Ölçüm 12.12 olgunluk ölçümünde, `docs/S3_MUDAHALE.md` §Ölçüm'e göre yapılır.

### K-95: Sürüm kapısı 5. satırı, sürümü değiştirmeyen birleştirme bekleyen paket değildir
- **Sorun:** Gece belge paketi 0af56f3 sürümü (0.99.144) değiştirmeden ana dala girdi. Güncelleyici yalnız daha yüksek sürümü kurduğu için 07:40'ta "yeni sürüm yok" dedi; bot dalı canlıdan (b1ab854) ileride kaldı ve `tip == head` koşulu hiçbir zaman sağlanamayacaktı (kapı kilitlendi).
- **Karar:** 5. satır, bot dalının ucu canlı SHA'yla aynıysa ya da canlıyla aynı sürümdeyse geçer. Sürüm artmışsa paket güncelleyiciyi bekliyordur ve satır kapalı kalır. Sürüm okunamazsa satır kapalıdır.
- **Değişmeyen:** günde ≤4 kurulum, diğer bütün satırlar, eşikler. Kapıyı tek seferlik elle geçmek reddedildi: kural açığı bir kez değil her belge birleştirmesinde tekrar eder.
- **Karar veren:** Claude (kullanıcı 18.11: "karar kısmı sende"). Kanıt: `scripts/surum_kapisi.py` `nothing_pending`, `tests/test_surum_kapisi_paket.py`.

**K-94. S5 çıkış kanıtlarının eşikleri ve kâğıt defter modeli (18.11.2026; ön kayıt, ölçüm yok).** Kullanıcının 18.11 talimatı (C). Bugün S4'te anlamlı kural yok; bu eşikler, bir kural anlamlı çıktığı gün zaman kaybedilmesin diye şimdi yazılıyor ve o gün değiştirilmiyor. Ayrıntı MATURITY S5 ve `docs/PAPER_TRADING.md`'de.
- **Soru:** S4'te K-93 (4) eşiğini geçen bir kural, kâğıt üzerinde ve maliyetlerle uygulandığında da ön kayıttaki beklentiyi tutuyor mu?
- **Veri:** Yalnız S5 açıldıktan sonraki seanslar (ileri veri). Holdout ya da geçmiş veri yeniden kullanılmaz.
- **Ölçüt:** (a) en az 60 seans kesintisiz defter; kaçan gün doldurulmaz, "kayıt yok" yazılır. (b) Maliyet ve kayma düşüldükten sonra kural − XU100 farkının canlı %95 aralığı S4'teki olgun sonucu içermeli; içermiyorsa sapma K-30 yöntemiyle nedenlendirilir. (c) Ortalama gerçekleşen kayma, tek yönde ≤ %0,10 olmalı (model varsayımı %0,05'in iki katı). İşlem tutarı günlük işlem hacminin ≤ %1'i olmalı. (d) K-93 (5) risk sınırlarında aşım olmamalı ya da aşıldığında durdurma kuralı çalışmalı. (e) `tests/test_no_orders.py` yeşil olmalı. Sonuç: hepsi sağlanırsa geçti; biri sağlanmazsa geçmedi; 60 seans dolmazsa ölçülemedi.
- **Model:** Giriş, sinyalden sonraki ilk seansın açılışıdır: alışta açılış × (1 + %0,05), satışta açılış × (1 − %0,05). Komisyon her yönde %0,10'dur (`core/config/trading.py`). Çıkış, kuralın kendi çıkışıdır; yoksa 5. seansın kapanışıdır. Tavan ya da tabanda kilitli seansta dolum olmaz (K-75).
- **Deneme sayısı:** 0. S5 her açılışta tek kural ve tek kâğıt dönemi için geçerlidir. Geçmezse aynı kural yeni ayarla yeniden denenmez.
- **Beklenti:** S4'te kural çıkmazsa bu kayıt hiç kullanılmaz.
- **Reddedilen:** kâğıt sonucuna göre maliyeti ya da kaymayı düşürmek; 60 seansı kısaltmak; gerçek emir yolu (K-54).

**K-93. S4/S5 hazırlığı: canlı ilk karar, iki kaynak serisi, S5 eşiği, kâğıt defter sınırları, S3 müdahale tanımı (18.11.2026; ön kayıt, ölçüm yok).** Kullanıcının 18.11 talimatı (A–C). Eşikler sonuç görülmeden yazıldı ve değiştirilmez.
- **Dürüstlük notu:** `/performans` ara ortalamaları 28.10'dan beri görünüyor; karar satırı ise "henüz karar yok" diyor. Bu yüzden canlı karar için yeni bir eşik seçilmiyor. Var olan kural (`forward._verdict`, `MIN_DAYS=20`, `MIN_PERIODS=10`, %95 aralık, v0.60.0) değişmeden kullanılıyor. Birincil ufuk yapısal bir kuralla seçiliyor: en erken olgunlaşan ufuk.
- **(1) Canlı ilk karar (S4 satır 1).** *Soru:* Günlük raporun teknik görünümleri (kaynak `daily`, 5 görünüm), alındıktan 5 seans sonra XU100'den farklı mı? *Veri:* `data/signal_log.csv`, 23.10.2026'dan itibaren; giriş ertesi açılış (`forward_excess`). Bu ileri veri olduğu için holdout'a dokunulmuyor. *Ölçüt:* Birincil ufuk 5 seans. Her görünüm ayrı değerlendirilir ve sonucu `_verdict` yazar: "anlamlı geçiyor", "anlamlı gerisinde" ya da "farkı anlamlı değil". Olgun olmayan görünüm "ölçülemedi" sayılır. 5 görünümün hepsinin olgun olduğu ilk akşam karar verilmiş sayılır. 20 ve 60 seanslık ufuklar ikincildir ve yalnız bilgi verir. Karar bir kez yazılır (`logs/s4_ilk_karar.json`) ve sonradan değiştirilmez. *Tarih:* her seans kaydedilirse en erken 06.01.2027. Hesap: 46 kayıt günü ve 5 seans; 30.10 kaydı yok; 01.01 tatil. Belgelerdeki "Kasım sonu" bu kurala uymuyordu, düzeltildi. **EK 30.12.2026 (S218; metin ve ölçüt değişmedi):** 06.01.2027 hesabı her görünümde her akşam en az bir hisse olduğunu varsayıyor. Pozitif 4 akşam (04.11, 05.11, 14.12, 15.12), Güçlü pozitif 2 akşam (28.10, 02.11) boş kaldı. Kural her görünüm için ayrı 46 olgun gün istediğinden en erken tarih 12.01.2027. Sayım getiri okumadan yapıldı.
- **(2) Backtest–canlı sapması (S4 satır 2).** Karar akşamı, her görünüm için `_drift` ve `_drift_reasons` (K-30) satırlarıyla bir RESEARCH_LOG taslağı yazılır (`logs/research_log_taslak/`). Bot `docs/`'a yazmaz. Robot ya da Claude taslağı RESEARCH_LOG'a değiştirmeden, dal üzerinden taşır.
- **(3) İki kaynak "tutuyor" (S4 satır 5).** İkinci kaynak Borsa İstanbul resmî gün sonu verisidir (K-84). Gerekçe: Yahoo verinin yeniden dağıtıcısı, Borsa İstanbul ise üreticisi, yani ikisi bağımsız. Her cumartesi 21:00 ölçümü `logs/haftalik_slo/seri.csv` dosyasına bir satır olarak eklenir. *Ölçüt:* art arda **4 hafta** "Veri doğruluğu" ✅ (≤ %1 farklı hisse) ise "tutuyor" denir. ❔ ya da ⚠️ seriyi sıfırlar. 4 hafta, S2'nin SLO serisiyle aynı süre. En erken tarih: 14.11, 21.11, 28.11 ve 05.12 haftaları → 05.12.2026.
- **(4) S5 canlı eşiği ("kural anlamlı çıktı" bildirimi).** Bir görünüm şu koşulları sağlarsa eşiği geçmiş sayılır: 5 seans ufkunda olgun olmalı ve gidiş-dönüş maliyeti düşüldükten sonra ortalama farkın %99 güven aralığının alt ucu 0'ın üstünde olmalı. Gidiş-dönüş maliyeti 2 × (komisyon %0,10 + kayma %0,05) = %0,30'dur (`core/config/trading.py`). %99 düzeyi Bonferroni düzeltmesinden gelir: 5 görünüm, α = 0,05/5. Bu eşik (1)'deki karardan daha sıkıdır. Eşik geçilirse bot kanıtıyla birlikte Telegram'a bir kez yazar; hiçbir ayarı, defteri ya da seviyeyi açmaz. S5'i açmak kullanıcı kararıdır ve S4'ün tamamen kapanmış olmasını gerektirir (seviye atlanmaz). *Deneme sayısı:* önceki 9 kural (RESEARCH_LOG) ve 5 canlı görünüm; DSR için N = 14.
- **(5) Kâğıt defter risk sınırları (S5 tasarımı, gerçek para yok).** Tek hisse en fazla %10 (`store.SIZE/CAPITAL`). İşlem başına risk %1 (K-67). Günlük gerçekleşen kayıp kasanın %2'sini aşarsa o gün yeni sinyal açılmaz. Toplam kayıp sınırı %6 şalteridir (K-60). Art arda 5 işlem zararla kapanırsa yeni sinyal durur ve yalnız kullanıcının `/devam` komutuyla açılır. Bu sınırlar sonuç görülmeden yazıldı ve S5 açılmadan uygulanmaz.
- **(6) S3 "müdahale" tanımı (30 gün sayacı).** Müdahale: çalışan sistemin sürmesi için kullanıcının elle yaptığı onarım, kurulum, dosya düzenleme ya da yeniden başlatma. Müdahale sayılmayanlar: kuralların kullanıcıya bıraktığı onaylar (K-88 §5 hafta sonu birleştirmeleri), tatbikatlar (`--drill`) ve elektrik ya da ağ kesintisi (bunlar SLO'ya yazılır). Bu tanıma göre 03.11'de canlı kurulumun `QuantBIST-yeni`'ye elle taşınması bir müdahaledir. Bu yüzden sayaç 04.11'den başlar ve 30 gün **03.12.2026**'da dolar. 28.10'dan sayan hesap (27.11) geçersizdir. Ölçüm 03.12 olgunluk ölçümünde, OTONOM_RAPOR ve ROBOT_LOG'daki "elle" kayıtlarına bakılarak yapılır.
- **(7) SLO serisinin yeniden kesilmemesi için önlem.** 03.11 taşımasında eski `logs/` klasörü yeni klasöre gelmedi. Eski `heartbeats.csv` 27.10 15:55 – 03.11 15:11 arasını kapsıyor, yenisi 03.11 15:14'te başlıyor. Bu yüzden 1. haftanın bot ölçümünde 02.11 00:00 – 03.11 15:14 arasında kayıt yoktu. Bundan sonra haftalık seri satırı `heartbeats.csv`'nin ilk kaydını da yazacak. Kayıt pencereden geç başlıyorsa satıra "kayıt eksik" düşülecek ve özet bunu gösterecek. OPERATIONS'a da bir kural eklendi: canlı klasör taşınırsa `logs/` da taşınır.
- **Beklenti:** (1) 5 görünümün çoğu "farkı anlamlı değil" çıkar, çünkü geçmiş testlerde hiçbir kural XU100'ü geçmedi. (4) bildirimi büyük olasılıkla hiç tetiklenmez. (3) 05.12'de tutar.
- **Reddedilen:** karar tarihini öne çekmek için `MIN_PERIODS`'u ya da ufku değiştirmek; ara sonuçlara bakarak görünüm seçmek; S5 eşiğini maliyetsiz ya da %95 düzeyinde koymak; ❔ haftayı seride ✅ saymak (K-92'deki dar istisna dışında); bildirimin herhangi bir şeyi kendiliğinden açması.

## 17.11.2026

**K-92. Ö62: haftalık SLO "Kalite (CI, kapsam)" ağ hatasıyla ❔ kalırsa nasıl sayılır (17.11.2026; ön kayıt, ölçüm yok).**
- **Soru:** 21:00'deki haftalık ölçümde GitHub'a ağ hatasıyla (ConnectError, zaman aşımı, 5xx; kota değil) ulaşılamadığında, o haftanın kalite satırı K-88 (3) "art arda 4 hafta 7/7" serisinde ✅ sayılabilir mi?
- **Veri:** GitHub Actions `ci.yml` çalışmaları, dal `claude/borsa-bot-creation-n7nmc9` (`core/reports/slo.py` `quality`, `CI_API`); haftalık dosya `logs/haftalik_slo/<tarih>.txt`. Holdout'a dokunulmaz (fiyat/sinyal verisi kullanılmaz).
- **Kural (değişiklik, yalnız seri sayımı):** Haftalık dosya ve tablo değişmez (❔ kalır). K-88 (3) cumartesi doğrulamasında, ❔'nin nedeni ağ hatasıysa GitHub yeniden sorulur: ölçüm anından (21:00) önce başlamış son tamamlanmış CI çalışması `success` ise o hafta seri için ✅ sayılır ve OTONOM_RAPOR'a "K-92 yeniden sorgu" satırı (çalışma no, tam SHA, başlama saati) yazılır. Kota dolu, kırmızı CI ya da çalışma yok durumunda ❔/⚠️ değişmez.
- **Ölçüt:** geçti = yeniden sorguda ölçüm anından önceki son çalışma `success`; geçmedi = `failure`/`cancelled`; ölçülemedi = yeniden sorgu da yapılamadı ya da çalışma yok (hafta seriyi bozar).
- **Deneme sayısı:** 0 ölçüm. 14.11 haftası (❔, ConnectError; son bilinen 07dfe92 success) bu kuralla ilk değerlendirilecek hafta olur; sonuç bu K'nın altına "Sonuç" olarak eklenir.
- **Beklenti:** 14.11 haftası ✅ sayılır (son bilinen yanıt 13:55'te success idi).
- **Sonuç (18.11.2026, yeniden sorgu):** 14.11 haftası seri için ✅. Ölçüm anı 14.11 21:00 (+03:00), yani 18:00Z. Bu andan önce başlamış son tamamlanmış `ci.yml` çalışması **43587548333**: başlama 2026-11-14T10:55:27Z, SHA `bc3ba605907c8e6316dc7da84e8c7da48370614c`, sonuç `success`. Sonraki çalışma 43637776633 (20:29Z) ölçümden sonra başladığı için sayılmadı. Sorgu: GitHub API `actions/workflows/ci.yml/runs?created=2026-11-14`.
- **Reddedilen:** ❔'yi kanıtsız ✅ saymak; "son bilinen" önbellek satırını kanıt saymak (`slo.py` docstring: eski yeşil sağlıklı sayılmaz); ölçüm anından sonraki bir CI çalışmasını saymak; 4 hafta eşiğini ya da 7/7 hedefini değiştirmek.

**K-91. Ö48: senaryo süre dolumunda son seans tabanda kilitliyse çıkış ilk kilitsiz açılış (17.11.2026; ön kayıt, ölçüm yok).**
- **Sorun:** `core/analytics/scenarios.py` `outcome`, süre dolunca `c[t + horizon]` kapanışından satış sayıyor; o seans tabanda kilitliyse (K-75) satıcı dolmaz. Etiket (`features.labels`, Faz C M30-5) ve kâğıt defteri (`store._follow`, M32 O3) bu durumda ilk kilitsiz seansın açılışını kullanıyor; senaryo kullanmıyor.
- **Kural (değişiklik):** Süre dolumunda son seans kilitliyse çıkış, ondan sonraki ilk kilitsiz ve fiyatı olan seansın açılışıdır; `sessions` ve `exit_day` o seansı gösterir. Öyle bir seans henüz yoksa sonuç bilinmiyor (`None`). Kilitsiz son seansta davranış değişmez. K-55 şablon parametreleri (seviyeler, ufuk 20, maliyet) değişmez.
- **Kapsam:** Yalnız `scenarios.outcome`. K-79 dondurma parçalarına dokunulmaz; `tests/test_k64_freeze.py` yeşil kalmalı.
- **Ölçüt / kabul:** (1) Önce elle hesaplanmış sentetik test kırmızı, sonra yeşil: giriş 101, 20. seans 91'de kilitli (−%9,9), 21. seans açılış 93 → `süre doldu`, çıkış 93, 21 seans; 21. seans yokken `None`. (2) Mevcut senaryo testleri değişmeden yeşil. (3) K-79 dondurma testi yeşil. (4) ruff temiz, tam takım bir kez.
- **Deneme sayısı:** 0 ölçüm. Doğruluk düzeltmesidir; geçmiş senaryo çalışmaları (K-55 vb.) yeniden çalıştırılmaz, sonuçları değiştirilmez. Bir sonraki senaryo ölçümü yeni kuralla yapılır ve bu K'yi anar.
- **Beklenti:** Çok nadir (ufkun son günü taban kilidi); R dağılımında fark ihmal edilebilir.
- **Reddedilen:** Kilitli kapanıştan satışı tutmak (dolmayan fiyat); sonuca göre kural seçmek.

**K-90. Ö47: aynı mumda hedef ve stop, açılış hedefin üstündeyse hedef (17.11.2026; ön kayıt, ölçüm yok).**
- **Sorun:** `core/ml/features.py` `labels` ve `core/signals/store.py` `_follow`, aynı mumda hem stop hem hedef görülünce stopu sayıyor. Açılış hedefin üstündeyse (yukarı boşluk) hedef açılışta, stoptan önce dolar. `core/analytics/scenarios.py` `outcome` bu durumda açılışa zaten bakıyor (`o[i] >= target`).
- **Kural (değişiklik):** Mumun açılışı hedefin üstünde ya da hedefe eşitse sonuç hedeftir ve çıkış açılış fiyatıdır. Bu, mumun düşüğü stopun altında olsa da geçerlidir. Açılış stopun altındaysa çıkış eskisi gibi açılışta stoptur. İkisi de değilse ve ikisine de dokunulduysa eskisi gibi stop sayılır (mum içi sıra bilinmiyor). K-75 kilitli gün kuralı değişmez.
- **Kapsam:** Yalnız `features.labels` (K-62 `stop_hedef` etiketi, `ml_filter`) ve `store._follow` (kâğıt defteri, K-60/K-67) değişir. K-79 dondurma parçalarına dokunulmaz: `signal_filter.labels` kapanış bazlı, mum içine bakmıyor, bu durumu taşımıyor; `tests/test_k64_freeze.py` yeşil kalmalı.
- **Ölçüt / kabul:** (1) Önce elle hesaplanmış iki sentetik test kırmızı, sonra yeşil. Etiket: giriş 100, ertesi mum açılış 105, düşük 97 → etiket 1, r = 105/100 − 1 − COST. Defter: aynı mum → durum `hedef`, çıkış 105. (2) Mevcut etiket ve defter testleri değişmeden yeşil, açılış giriş fiyatına eşit olan "ikisi aynı mumda = stop" testi dahil. (3) K-79 dondurma testi yeşil. (4) ruff temiz, tam takım bir kez.
- **Deneme sayısı:** 0 ölçüm. Kodda doğruluk düzeltmesidir; etiketle eğitilmiş geçmiş ölçümler (K-62 vb.) yeniden çalıştırılmaz, sonuçları değiştirilmez. Bir sonraki `stop_hedef` ölçümü yeni kuralla yapılır ve bu K'yi anar.
- **Beklenti:** Günlük mumda nadir (hedef %4 üstünde açılış ve aynı gün −%2 altında düşük); etiket dağılımında küçük değişiklik.
- **Reddedilen:** Ölçüm sonucuna göre kuralı seçmek; hedefi açılış yerine hedef fiyatından saymak (boşlukta hedeften iyi fiyat gerçekten dolar, `scenarios.py` ile tutarlı).

## 16.11.2026

**K-89. Sunucu kararı (K-23 ölçütüyle, 14.11.2026; kayda 17.11'de geçti).** 13.11 18:30 raporu (`logs/reports/rapor_2026-11-13.txt:42-49`), K-31 hesabı: Hafta 1 (02.11–09.11) bot %70,7 (kesinti 49,2 sa; PC kapalı/uykuda 10,1 sa; 20+ dk PC kaynaklı kesinti 1), rapor %80,0 (02.11 PC'den kaçtı) → (b) ve (c) koşulu. Hafta 2 (09.11–13.11) bot %98,5, rapor %100,0; (c) 1 kez. **KARAR: sunucu önerilir; kullanıcı ücretsiz seçenekte kaldı: PC 7/24 açık, uyku kapalı; aralık ortasında yeniden bakılır.** Hedefler gevşetilmez. Sunucu kiralamak (ödeme) kullanıcının adımıdır (K-88 §5); kurulum `docs/SERVER.md`.

**K-88. Yürütme rotası (16.11.2026; kullanıcı talimatı, ölçüm değil işletim kaydı).** Kurallar CLAUDE.md, CHARTER ve DECISIONS'taki gibidir; bu rota onlarla çelişirse onlar geçerlidir, çelişki raporlanır. Her iddiaya kanıt (tam SHA, CI no, dosya:satır, çıktı). Claude soru sormaz, karar verip raporlar; yalnız (5)'tekileri kullanıcıya bırakır. Robot ve sonraki oturumlar bu sırayı uygular.
- **(1) Hedefli doğrulama** (salt okunur, ≤ 30 dk): canlı HEAD/sürüm, yeniden başlatma sonrası 3 sinyal ve ERROR; dalda hazır işler tablosu (dal, tam SHA, sürüm, CI, tam test, bağımlılık, sürüm çakışması); canlı ve zincirdeki son K farkı, 14.11 sunucu kararı; ROADMAP Ö39–Ö56'nın commit ve testi; zamanlanmış görev çakışmaları. Çıktı tek tablo; KRİTİK/YÜKSEK varsa önce yalnız o düzeltilir.
- **(2) 20.11'e kadar kuyruğu boşalt:** yeni iş açılmaz; dalda hazır işler bağımlılık sırasıyla kapıdan; kurulum kapının izin verdiği kadar, 18:00–20:00 ve seans saatlerinde yok. 14.11 sunucu kararı kayda geçer: "sunucu önerilir; kullanıcı ücretsiz seçenekte kaldı: PC 7/24 açık, uyku kapalı; aralık ortasında yeniden bakılır". Ö52/Ö53 belge düzeltmeleri. Healthchecks tatbikatı (OPERATIONS §7: `--drill`, ardından `--recover`), kanıtı MATURITY S2 izleme satırına. Bitiş: dalda bekleyen iş ≤ 1, DECISIONS canlıda güncel, S2 izleme satırı tam.
- **(3) 07.12'ye kadar S2:** SLO'lar birinci öncelik; güncelleyici, yedek, geri yükleme değişikliği yalnız hafta sonu ve tek başına. Her cumartesi haftalık SLO tablosunun dosyaya yazıldığı doğrulanır, kaçarsa kayıtlardan yeniden hesaplanır. Bitiş: art arda 4 hafta 7/7 SLO, MATURITY S2 %100.
- **(4) Kuyruk boşaldıkça:** A, B, C, D, E, F, H, I sırası değişmez; Ö47/Ö48 önce ön kayıt. KAP temel veri kaynağı araştırması: önce resmî kaynak ve kullanım şartları, yeniden yayımlama yasak. Ayda bir öz-denetim; Kasım sonu S4 ilk kararı ön kayıttaki ölçütle RESEARCH_LOG'a; 27.11 S3 30 gün sayacı. Dalda aynı anda en fazla 3 iş; fazlaysa yeni iş açılmaz.
- **(5) Kullanıcıya kalır:** para gerektiren kararlar, token ya da hesap gerektiren adımlar, Ö54 ve yedek/güncelleyici değişikliklerinin hafta sonu komutu, kuralların kendisini değiştirmek.
- **(6) Her tur sonu rapor** (≤ 8 satır; `OTONOM_RAPOR.md` ve 21:00 özeti): yapılanlar (kanıtlı); canlı sürüm, SLO x/7, ERROR sayısı; MATURITY S1–S4 % ve resmî seviye; dalda bekleyen iş sayısı; kullanıcıya kalan (yoksa "yok"); sonraki adım ve saati.
- **Önceki kurallarla çelişki (raporlandı, 16.11):** hafta sonu robot görevi yedek/güncelleyici işlerini dr-drill sonrası kendisi birleştiriyor; (5) bunun hafta sonu komutunu kullanıcıya bırakıyor. Kullanıcı kararına kadar (5) uygulanır: robot bu işleri birleştirmez, hazır olduğunu bildirir.
- **Reddedilen:** rotayı sonuca göre değiştirmek; kapıyı ya da güvenlik denetimini aşmak; (5)'tekileri Claude'un kendisinin yapması.

## 11.11.2026

**K-87. Depo dışı dosyalar: hangisi depoya, hangisi değil (11.11.2026; kullanıcı isteği L).**
- **Kural (kullanıcı):** depo herkese açık; yalnız kod, test ve belge girer. Kişisel kayıtlar, Borsa İstanbul dosyaları ve 100 MB üstü dosyalar girmez.
- **Depoya alınan:** proje belgeleri (`docs/MODEL_6_12_AY.md`, `KARNE_KURALI.md`, `OTONOM_KURALLAR.md`, `OTONOM_GOREV.md`, `GOZLEMLER.md`) ve `scripts/araclar/fiyat_cevir.py`. Tarama: token, sohbet kimliği, e-posta, ad, hesap yok; özel depo B'nin adı karartıldı.
- **Alınmayan (silinmez; silme kullanıcı onayına tabi):** `tarama_ekle.py` ve `tarama_ekle2.py` (sohbet kimliği gömülü, tek seferlik, işlevi `/tara_kaydet` ve `/tara_abone`'de); `kapi.py` (yerine `scripts/surum_kapisi.py`); `yerel_ilerleme.py` (6 Kasım haftasına özel; Windows görevi hâlâ çalıştırıyor; görevi kapatmak kullanıcı kararı).
- **Tek kaynak:** ek otonom kurallar artık `docs/OTONOM_KURALLAR.md`; değişikliği dal ve kapı üzerinden.
- **Ayrı ve hafta sonu:** `scripts/bildir.py`'nin eski klasörden ayar okuması ve depo dışı dosyaların günlük yedeğe eklenmesi (güncelleyici ve yedek değişikliği; dr-drill sonrası, tek başına).

**K-86. Resmî endeks dosyaları: ölçek adımları ve kapsam (11.11.2026; K madde 8).**
- **Ölçek:** puanlar 02.01.1997 ve 01.07.2020'de ÷ 100 yeniden ölçeklenmiş (dosyaların kendi değerlerinden). Her adımdan önceki puan bölünür; seri bugünkü ölçekte ve kesintisiz. Talimattaki tek tarih (27.07.2020) iki hataya yol açardı; kabul ölçütü ("geçiş günlerinde sıçrama yok") bu kuralla sağlanıyor.
- **2005:** endeks puanı para değil; değişmez. TL hacim ÷ 1.000.000.
- **Kapsam:** XU100, XU030, XU050, XUTUM, XBANK, XUSIN, XUHIZ, XUMAL, XHOLD ve XU100 getiri endeksi. Kaldıraçlı ve risk kontrol endeksleri okunmaz.
- **Kullanım:** kapanmış aylarda XU100 karşılaştırmaları ve endeks zamanlama araştırmaları bu seriyle (Seviye 1); içinde bulunulan ay Yahoo ile (Seviye 3). Araştırmaya geçiş ayrı sürümde, holdout kuralıyla.

**K-85. Resmî gün sonu verisinin kullanımı (11.11.2026; K madde 2–3).**
- **Yahoo kontrolü:** kapanmış ay, günlük getiri, mevcut crosscheck kuralları (yeni eşik yok). Açıklayan günler: borsanın kurumsal işlem kodu ve `corporate_actions.csv`. Özet "Veri doğruluğu" hedefine; kaynak "Borsa İstanbul resmî gün sonu". Araştırmada resmî kapanış esas (kullanımı ayrı sürümde, holdout kuralıyla).
- **Seviye:** kapanmış ayın günleri resmî dosyayla Seviye 1; içinde bulunulan ay Yahoo, Seviye 3. Geçen ayın kontrolü bugünkü fiyatın seviyesini değiştirmez (talimat: "içinde bulunulan ay için Yahoo, Seviye 3").
- **Kurumsal işlem:** talimattaki ham fiyat ile ONCEKI KAPANIS FIYATI farkı yöntemi yeni sistemde çalışmıyor (alan ham; REFERANS FIYAT o günlerde 0). Borsanın günlük kodu kullanılır; eşleşme ±3 gün. Kodların anlamı tahmin edilmez.
- **Üyelik:** resmî işaret yalnız işlem gören satırda olduğundan işlem görmeyen gün karşılaştırılmaz; kod değişiklikleri ALIASES ile.
- **Hatırlatma:** ayın ilk işlem gününden geçen ayın fiyat dosyası ve endeks klasörü gelene kadar tek satır.

**K-84. Borsa İstanbul resmî gün sonu dosyaları: okuma kuralları (11.11.2026; kullanıcı kararı K bölümü).**
- **Kaynak:** DataStore "Gün Sonu Fiyat ve İşlem Hacmi", aylık, 0 TL, yalnız kişisel kullanım; kullanıcı elle indirir. Seviye 1 (K-82).
- **Biçim tanıma:** başlıklar isimle; bilinen üç biçimin alan listesi koddadır (11.11'de 467 dosyanın başlığından). Listede olmayan bir başlık ya da gerekli alanın eksikliği dosyayı reddeder; tahmin yapılmaz.
- **2005 öncesi:** fiyat ÷ 1.000, adet ÷ 1.000, TL hacim ÷ 1.000.000. Kullanıcının talimatı fiyat ve hacim için ÷ 1.000.000 diyordu; talimatın kendi kabul ölçütü ("2004 sonu ile 2005 başı arasında sıçrama yok") bununla sağlanmadı (297 hissede 1.000 kat). Gerekçe: 1 Ocak 2005'te altı sıfırın atılmasıyla birlikte 1.000 eski pay 1 paya birleşti; dosyalardaki fiyat eski payın fiyatıdır. Kanıt: dosyanın 03.01.2005 satırındaki "önceki kapanış" alanı ve hacim/adet/kapanış oranının her yıl ~1 olması.
- **Eski sistem seansları:** kapanış son işlem gören seansın kapanışı; yüksek ve düşük seansların en ucu; hacim ve adet toplam; önceki kapanış ilk seansın. Açılış fiyatı dosyada yoksa boş.
- **Kurumsal işlem kodu:** yeni sistemdeki `OZSERMAYE HALI` ham kod olarak saklanır (boş ve "0" = yok); anlamı tahmin edilmez.
- **Depolama:** `data/official.db`, yalnız normal hisseler ve gereken sütunlar. Ham klasör ve bu veritabanı yedeğe girmez: ham dosyalar DataStore'dan yeniden indirilebilir, veritabanı onlardan yeniden kurulur (DISASTER_RECOVERY).
- **Değişmeyen:** `market.db`, fiyat akışı, hesaplar. Resmî verinin araştırmada ve "Veri doğruluğu" hedefinde kullanımı ayrı sürümde.

**K-83. Fiyat satırının kaynağı ayrı tabloda; lisanslı kaynak arayüzü (11.11.2026; J madde 4).**
- **Ne:** Her fiyat satırının kaynağı `price_sources(symbol, date, source)` tablosunda, `prices` ile aynı anahtarla. Kaydı olmayan satır Yahoo'dur (bu sürümden önce yazılmıştır).
- **Neden sütun değil tablo:** 0.99.125 ve öncesi `INSERT OR REPLACE INTO prices VALUES (7 değer)` ile yazar. `prices`'a 8. sütun eklenirse geri dönüşte eski sürüm fiyat yazamaz. Ayrı tablo eski sürüme görünmez; geri dönüş güvenli kalır.
- **Arayüz:** `PriceSource` (fetch, ad, seviye, köken) ve `FundamentalSource` (statements). Adaptör yalnız kaynağın kullanım şartları DATA_SOURCES'a yazıldıktan sonra yazılır. Bağlantı için `.env`'de ad ve anahtar; anahtarın girilmesi kullanıcının şartları kabul etmesidir. İlk iş karşılaştırma raporu ve ikinci kaynak kontrolünün yeniden açılmasıdır.
- **Değişmeyen:** fiyatların kendisi, okuma yolu (`store.read`), hesaplar.

**K-82. Veri güven seviyeleri (11.11.2026; kullanıcı kararı "filtreler sağlam veriye dayanmalı").**
- **Seviyeler:** 1 resmî ya da lisanslı kaynak (Borsa İstanbul, KAP, lisanslı dağıtıcı, aracı kurum API'si); 2 resmî olmayan ama ikinci bağımsız kaynakla doğrulanmış; 3 resmî olmayan ve doğrulanmamış.
- **Yahoo fiyatları:** Seviye 3. Seviye 2'ye çıkma koşulu "Veri doğruluğu" hedefinin ölçüsüdür, yeni eşik yok: kullanıcının ikinci kaynak dosyası kontrolü (`logs/price_second_source.json`) son 8 günde ve en fazla %1 hisse farklı.
- **Taşıma:** Bir puan, tarama ya da filtre kullandığı en zayıf verinin seviyesini taşır.
- **Gösterim:** Seviye 3'te fiyat verisine dayanan Telegram mesajlarının başlığı altında tek satır "Veri: doğrulanmamış kaynak"; `/durum`'da kaynak ve seviye.
- **Araştırma:** H6a, H6b, H7a, H7b ve sonraki hipotezler yalnız Seviye 1 ya da 2 veriyle "geçti" kararı alabilir; Seviye 3'te sonuç "ön bulgu" diye işaretlenir. Karar kuralı (blok bootstrap, Bonferroni) değişmez.
- **Değişmeyen:** hesaplar, kurallar, karne puanları, holdout.

## 10.11.2026

**K-81. Araştırma raporuna aşırı uyum ölçüleri: Deflated Sharpe Ratio ve PBO (10.11.2026; kullanıcı onayı "Evet, kaydet"). Ölçüm yapılmadan, araştırma sonuçlarına bakılmadan yazıldı.**
- **Soru:** Haftalık araştırma birden çok strateji deniyor. En yüksek Sharpe'lı stratejinin üstünlüğü, deneme sayısı hesaba katıldığında şans eseri olabilir mi?
- **Bilgi, karar değil:** Mevcut karar (21 seanslık blok bootstrap, Bonferroni düzeltmeli güven aralığı; "aralık sıfırın üstünde değilse XU100'ü geçmiş sayılmaz") değişmez. DSR ve PBO raporda yalnız bilgi satırıdır; eşik yok, hiçbir kararı, sinyali, ayarı tetiklemez.
- **Veri:** Bonferroni'nin saydığı test edilen stratejiler (al-tut karşılaştırmaları hariç). Günlük getiriler, ortak tarihler (iç birleşim). Holdout'a dokunulmaz; araştırmanın kendi dönemi kullanılır.
- **DSR (Bailey ve López de Prado, 2014):** SR, T, γ₃, γ₄ ortak dönemde en yüksek günlük Sharpe'lı stratejinin; N = test edilen strateji sayısı; V[SR] = test edilen stratejilerin günlük Sharpe oranlarının varyansı (ddof=1).
  - SR₀ = √V[SR] · ((1 − γ)·Φ⁻¹(1 − 1/N) + γ·Φ⁻¹(1 − 1/(N·e))), γ = 0,5772156649.
  - DSR = Φ((SR − SR₀)·√(T − 1) / √(1 − γ₃·SR + (γ₄ − 1)/4·SR²)); γ₄ basıklık (normalde 3).
  - N < 2 ya da karekök içi ≤ 0 ise "hesaplanmadı".
- **PBO, CSCV (Bailey, Borwein, López de Prado, Zhu, 2017):** Ortak getiri matrisi S = 16 ardışık, eşit boyda bloğa bölünür; 8 bloğun her seçimi eğitim, kalan 8 test: C(16,8) = 12 870 ayrım.
  - Ölçü: birleştirilmiş blokların günlük Sharpe oranı.
  - Eğitimde en iyi stratejinin testteki sırası r (1 = en kötü; eşitlikte ortalama sıra); ω = r/(N + 1); λ = ln(ω/(1 − ω)).
  - PBO = λ ≤ 0 olan ayrımların oranı.
  - N < 2 ya da blok başına 5 seanstan az gözlem varsa "hesaplanmadı".
- **Rapor satırı:** "Aşırı uyum (bilgi, K-81; karar değişmez): en yüksek Sharpe <strateji> · DSR %NN (N strateji) · PBO %NN (CSCV, 16 blok)".
- **Doğrulama (ölçümden önce yazılan testler):** tek strateji → hesaplanmadı; belirgin pozitif kaymalı tek strateji + gürültüler → DSR yüksek, PBO düşük; yalnız gürültü → PBO yaklaşık %50; aynı en iyi stratejiye daha çok gürültü stratejisi eklemek DSR'ı düşürür.

## 05.11.2026

**K-80. K-64 saatlik ileri testi: yöntem, veri ve iki indirme kuralı (05.11.2026; kullanıcının "onay beklemeden devam" talimatı, önerilen yanıtlarla). Holdout verisine bakılmadan yazıldı.**
- **Soru:** K-64'ün dondurulmuş kuralı (K-79), görmediği dönemde (02.11.2026 ve sonrası) onayladığı sinyallerde tüm sinyallerin oranından ayırt edilebilir bir isabet veriyor mu?
- **Yöntem (b):** Tek model, holdout öncesi veriyle bir kez eğitilir; yalnız holdout sonrası olaylarda sınanır. `signal_filter.main()` her zaman `HOLDOUT_START`'ta kestiği için bu bölme yeni modülde: `core/ml/k64_forward.py`. Dondurulmuş `events`, `fit`, `_bootstrap`, `APPROVE`, `MIN_APPROVED`, `FEATURES`, `SPEC["saatlik"]` değiştirilmeden kullanılır.
  - **Eğitim verisi:** yalnız dondurulmuş görüntü A (Actions 41880444802, veri özeti `4fc8a1bc97045caebb14a914097df181418883e841eb96bfee3e23474c506a0b`). Etiketi `HOLDOUT_START`'tan önce biten olaylar. Özet uyuşmazsa çalıştırma durur.
  - **Test:** zamanı `HOLDOUT_START` ve sonrası, etiketi ortak son tarihten önce biten olaylar.
  - **Kural:** K-64 ile aynı. Olasılık ≥ `APPROVE` (0,60) onay; en az `MIN_APPROVED` (50) onay; gün bootstrap aralığının alt ucu temel oranın üstünde.
- **İki indirme (K-63 için de geçerli):**
  - Tam olarak iki indirme. İlki 03.02.2027 ya da sonrası; ikincisi ilkinden en az 7 gün sonra. Üçüncü indirme yok.
  - Veri üretmeden teknik olarak düşen indirme bir kez tekrarlanabilir; bu kaydedilir.
  - İkisi de aynı ortak son tarihe (ilk indirmeden önceki bir gün; öneri 02.02.2027), aynı holdout başlangıcına ve aynı aralığa kesilir.
  - Her indirme dondurulur (`provenance freeze`); özeti ve yolu kayda yazılır.
- **Kalite kapısı (yalnız ileri pencere, BIST takvimi, her hisse):**
  - son saatlik mumu (17:30; yarım gün 11:30) eksik seans payı ≤ %5;
  - 9'dan az mumlu tam seans payı ≤ %5;
  - hiç mumu olmayan seans = 0;
  - hacmi 0 olan mum payı ≤ %2.
  Kapıdan geçemeyen indirmenin yerine yenisi alınmaz; sonuç ÖLÇÜLEMEDİ.
- **Karar tablosu (seçme yok, ortalama yok):**
  - ikisi geçti → GEÇTİ;
  - biri geçti, biri geçmedi → VERİYE DUYARLI (geçmiş sayılmaz);
  - ikisi de geçmedi → GEÇMEDİ;
  - biri kapıdan geçemedi → ÖLÇÜLEMEDİ.
- **Geçmiş kararlar:** Tek indirmeyle verilmiş K-63/K-64 kararları geçerli kalır; RESEARCH_LOG'a "tek indirme, veri duyarlılığı ölçülmedi" notu düşüldü. GEÇMEDİ kararları değişmez.
- **Tarih ve ölçüt değişmez (03.02.2027).** Beklenti, ölçümden önce yazıldı: geçmişte test edilen olayların yaklaşık %9,5'i onaylandı (380'de 36). 02.11.2026 – 02.02.2027 penceresinde yaklaşık 135 olay, yani yaklaşık 13 onay beklenir. En olası sonuç "onaylı sinyal az" nedeniyle GEÇMEDİ'dir. 50 onaya ulaşmak için pencere, parametre ya da tarih değiştirilmez.
- **Kayıt için fark analizi (karar dışı):** A ile B (05.11, 32 onaylı çalıştırmanın verisi `2d126a5a…`) arasındaki 17:30 mumu ve hacmi 0 sayıları `scripts/veri_farki.py saatlik` ile sayılır. K-64 kodu çalıştırılmaz; hangi indirmenin doğru olduğu söylenmez.
- **Reddedilen:** Dondurulmuş kodu değiştiren bir veri temizleme kuralı (seçenek 2).
- **Dondurma:** `core/ml/k64_forward.py` tamamıyla K-79 dondurma testine eklendi (aşağıdaki K-79 eki).
- **Düzeltme (v0.99.96; kullanıcı onayı 05.11.2026, holdout verisi okunmadan):** Hacmi 0 eşiği yazıldığı haliyle ölçülemezdi. Yahoo 09:30 mumunda hacmi neredeyse her seans 0 veriyor; holdout öncesi Ağustos–Ekim 2026'da pay A'da %11,4, B'de %11,3 ve 30 hissenin 30'u %2'nin üstündeydi, yani sonuç her durumda ÖLÇÜLEMEDİ olurdu. 09:30 mumu bu sayımdan çıkarıldı, eşik %2 kaldı; 09:30 payı bilgi olarak raporlanır. Aynı dönemde pay A'da %0,16, B'de %0,08 ve iki indirme de kapıdan geçiyor. Başka eşik değişmedi.
- **Düzeltme 2 (v0.99.98; kullanıcı onayı 05.11.2026: "benim kararıma kalan her şeye onay veriyorum"; holdout verisi okunmadan):** "Hiç mumu olmayan seans = 0" eşiği toplamda sıfırdı; tek bir hissenin tek gün işlem görmemesi bütün testi ÖLÇÜLEMEDİ yapıyordu (B'de holdout öncesi 14 mumsuz seans, hepsi KONTR ve TRALT'ta). Eşik pay oldu: mumsuz hisse-seans payı ≤ %0,5. 30 hisse ve yaklaşık 65 seansta bu en fazla 9 hisse-seans demektir. Başka eşik değişmedi.
  - **Açık karar:** "Mumsuz seans = 0" eşiği değişmedi. B'nin Mayıs–Temmuz 2026 üç ayında tek bir hisse-gün bu kapıyı kapatıyor (A'da 58). Tek hissenin işlem görmemesinin testi durdurup durdurmayacağına kullanıcı karar verecek.
  - **Sonuç metni:** GEÇMEDİ'nin nedeni yazılır. Onay < 50 ise "örneklem yetersiz, model hakkında sonuç vermez". Ölçüt ve karar tablosu değişmedi.
- **Doğrulama:** `tests/test_k64_forward.py` (14 sentetik test). Eğitimin holdout'tan bir şey okumadığı, yalnız pencere içindeki olayların sayıldığı, eşiklerin dondurulmuş sabitler olduğu, her kalite eşiğinin kapıyı kapattığı, karar tablosu ve tarih kuralı sınanıyor.

**K-78. Uzun vadeli fiyat faktörleri: keşif ölçümünün kuralları (05.11.2026; kullanıcının "onay beklemeden devam" talimatı). Faktör verisine ve fiyat getirilerine bakılmadan yazıldı. Henüz ölçüm yok.**
- **Soru (2 faktör, sabit):**
  - **Momentum:** t−252 seans kapanışından t−21 seans kapanışına getiri. Hipotez: en yüksek üçte birlik dilimin maliyet sonrası aylık getirisi, aynı ayın eşit ağırlıklı evren getirisinden yüksek.
  - **Düşük oynaklık:** son 252 seansın günlük log getirilerinin standart sapması. Hipotez (tek test): en düşük üçte birlik dilim (a) maliyet sonrası aylık getiride evrenden yüksek VE (b) 54 aylık getiri serisinin standart sapması evreninkinden düşük. Karşılaştırma evrene karşı.
  - Değer ve kalite: geçmiş bilanço verisi yok, kapsam dışı. Sonuca bakılarak faktör eklenmez.
- **Evren:** Her ay sonunda o günkü gerçek BIST 100 üyeleri (01.04.2022'den). Ay sonu üye sayısı 55/55 tarihte 100 (fiyatsız sayım). BIST 30 kullanılmaz. Likidite: üyelerin son 20 seans medyan günlük TL hacmine göre en düşük %20'si çıkarılır.
- **Veri:** Yahoo `auto_adjust=True` ve `corporate_actions.csv`. Çift düzeltme koruması: her şirket işlemi için ham veride ex_date'te beklenen sıçrama (kayıttaki faktörün ±%10'u) aranır; yoksa kayıt uygulanmaz ve raporda listelenir. Faktörler yalnız formasyon günü kapanışına kadarki fiyatla.
- **Getiri:** TL nominal, maliyet sonrası, dilim − eşit ağırlıklı evren. Maliyet alışta %0,15, satışta %0,15, yalnız devir üzerinden; %0,30/%0,30 bilgi satırı. Bilgi (karar dışı): XU100'e göre, reel. Yalnız uzun.
- **Yöntem:** Ay sonu kapanışında sıralama, ertesi seans açılışında giriş, sonraki ay sonu kapanışında çıkış. Dilim floor(n/3), eşitlikte kod alfabetik, eşit ağırlık. 252 seans geçmişi olmayan üye o ay hem dilimden hem evrenden çıkar. Dönem: formasyon 29.04.2022 – 30.09.2026, 54 tutuş ayı. Holdout fiyatı okunmaz. Bir ay, likidite sonrası en az 60 hisse ve üyelerin en az 80'inde veri varsa geçerli; geçerli ay < 36 ise "ölçülemedi".
- **Uygulanabilirlik (dilime ve evrene aynı):** tavanda açılış (≥ %9,5, `limit_up`) ya da giriş günü verisi yok → o ay dışarıda. Ay içinde kalkan: son kapanıştan çıkılmış sayılır. Tedbirli hisseler ayıklanamaz (sınır). Fiyatı olmayan üye ölçüm dışı; sayısı raporlanır.
- **Aralık:** Tek yönlü %97,5 alt sınır (Bonferroni, 2 faktör). Hareketli blok bootstrap, 3 aylık blok, 10.000 tekrar, tohum 0. Her çalıştırma deneme dosyasına ve RESEARCH_LOG'a yazılır. Parametre taraması yok.
- **Geçme (KEŞİFTE GEÇTİ):** (1) ortalama aylık fazla getiri > 0; (2) alt sınır > 0; (3) 2023, 2024, 2025'in en az ikisinde yıllık ortalama > 0; (4) düşük oynaklık için ayrıca 1(b).
- **Güç ve "yanıtlanamadı":** Sentetik güç analizinde %80 güçle yakalanan aylık etki: oynaklık %2 → %0,8; %3 → %1,2; %4 → %1,6; %5 → %2,0. Literatürdeki %0,3–0,5 için güç %15–40. Ölçüt sağlanmazsa: iki yönlü %95 aralığın üst ucu aylık %0,5'in altındaysa "GEÇMEDİ (literatür büyüklüğünde etki dışlandı)", değilse "YANITLANAMADI (güç yetersiz)". En olası sonuç budur.
- **İki indirme (kullanıcının eki, K-80 ile aynı yapı):** Ölçüm iki günlük indirmeyle yapılır: dondurulmuş günlük görüntü (`56016f59…`, 04.11) ve ondan en az 7 gün sonra (11.11.2026 ya da sonrası) alınıp dondurulan ikincisi. İkisi aynı son tarihe (30.10.2026) kesilir. Ölçümden önce `scripts/veri_farki.py gunluk` ile likidite eleme listelerinin kaç ay sonunda değiştiği sayılır (fiyat ya da getiri sonucuna bakılmadan). Sonuçlar K-80 tablosuyla birleştirilir: ikisinde geçti → KEŞİFTE GEÇTİ; biri → VERİYE DUYARLI (geçmiş sayılmaz); hiçbiri → iki etiket aynıysa o etiket (GEÇMEDİ ya da YANITLANAMADI), farklıysa YANITLANAMADI. Kapsam eşiğini geçemeyen indirme → ÖLÇÜLEMEDİ.
- **İleriye dönük izleme (yalnız keşifte geçen faktör):** 03.02.2027'den sonraki ilk ay sonu (en erken 26.02.2027 formasyonu). 12 tutuş ayı, değerlendirme bir kez, Mart 2028'de. Seçimler formasyon günü workflow ile `research-results` dalına yalnız ekleme yapılarak yazılır; ara getiri hesaplanmaz ve gösterilmez. Etiketler: UYUMLU / UYUMSUZ (en az 10 geçerli ay) / ÖLÇÜLEMEDİ.
- **Yeniden çalıştırma:** Yalnız sonuç üretmeden düşen teknik hata için, bir kez.
- **Sınırlar:** Tek bir yüksek enflasyon rejimi; 2022–2026 başka kurallar için incelendi, holdout değil; Yahoo düzeltmesi bağımsız doğrulanmadı; tedbirliler ayıklanamadı. Sonuç ne olursa olsun canlı kurala, karta, /saglik'e ya da K-64'e otomatik geçiş yok.
- **Ölçümden önce:** sentetik testler (çift düzeltme, uygulanabilirlik kuralları dilim ve evrende aynı, kapsam sayıları getirisiz) ve K-79 dondurma testi yeşil.
- **Süre:** testler ve kod 1 oturum; keşif ölçümü 2 Actions çalışması (~30 dk); ileri izleme aylık workflow.
- **Ekler (v0.99.96; kullanıcı onayı 05.11.2026; getiri ve faktör değeri görülmeden). Aşağıdakiler, yukarıda çelişen ifadelerin yerine geçer:**
  - **Dönem:** Geçerli ay 48'dir, 54 değil. 1(b)'deki seri ölçümde kaç geçerli ay varsa odur.
  - **Güç:** `factor_study.power`, 48 ay, 2000 deneme, 1000 bootstrap. Yalnız aralık koşulu; diğer koşullar gücü yalnız düşürebilir. Etki %0,3 / %0,5 / %1,2 için: oynaklık %2 → %20 / %44 / %99; %3 → %12 / %24 / %80; %4 → %9 / %16 / %57; %5 → %8 / %12 / %42. Etki 0 ve %3 oynaklıkta yanlış alarm %3,3. Önceki "%15–40" ifadesi kullanılmaz; oynaklık ölçümden önce bilinmediği için tablo geçerlidir.
  - **İkinci indirme:** İkinci görüntü, A gibi boş depoya baştan indirilir: 11.11.2026 ya da sonrasında Yahoo'dan, `auto_adjust=True`. Biriken bir `market.db`'den alınan görüntü ikinci indirme sayılmaz. Manifest kaynağı "Yahoo auto_adjust=True, boş depoya baştan indirildi" ve indirme gününü yazar; ölçüm kodu bunu denetler. (Önceki metin A'yı biriken depo gibi anlatıyordu; yanlıştı: `snapshot.yml` A'yı da Actions'ta boş depoya indirir.)
  - **Etiket (v0.99.104; kullanıcı onayı 05.11.2026; getiri görülmeden):** Alt sınır > 0 olup yıl ya da risk koşulu sağlanmazsa etiket "GEÇMEDİ (alt sınır pozitif, ek koşul sağlanmadı)" olur. Önceki kural bunu "YANITLANAMADI (güç yetersiz)" yapıyordu; sorun güç değildi. Diğer eşikler ve geçme ölçütü değişmedi.
  - **Tek çalışma (v0.99.104):** `scripts/k78_tek_calisma.py` iş başlamadan önceki çalışmaları Actions'tan sayar. Başarılı çalışma varsa ya da iki deneme yapıldıysa iş durur; sayım okunamazsa da durur. Denemeler `research-results` dalında `k78/denemeler.csv` dosyasına, sonuç `k78/` altına yazılır; RESEARCH_LOG'a sonuçtan sonra elle eklenir.
  - **Sıra (v0.99.104):** `measure` önce K-79 dondurma testini, sonra `veri_farki.py gunluk` sayımını çalıştırır. Rapor, K-78'in istediği sayımları ve XU100 ile reel bilgi satırlarını da yazar; bunlar kararı değiştirmez.
  - **Sınır:** Kilitli çıkış gecikirse pozisyon sonraki ayın tutuşuyla örtüşebilir; sonuç metninde sınır olarak yazılır.
  - **Veri kırığı:** Kaydı uygulanmamış ve verideki sıçraması ±%10'u aşan ya da denetlenemeyen şirket işlemi veri kırığıdır. Hisse, formasyondan önceki 253 kapanış ile tutuş ayı sonu arasına o tarih düşen aylarda evrenden ve dilimlerden çıkar; sayısı raporlanır. Eşik gevşetilmez. BJKAS 07.04.2025 bu kuraldadır; hissenin son BIST 100 ay sonu 31.12.2024 (tutuş Ocak 2025), bu yüzden o tarihi okuyan hiçbir ayda üye değil, K-78 sayıları değişmez ve "%26'lık yapay düşüş" evrene girmez.
  - **Açık:** Taban ya da işlem görmeme nedeniyle ay sonu kapanışında çıkılamayan hisse için kural henüz yok. Ölçüm kodundan önce yazılır.
- **Ön testler (v0.99.94):** `core/analytics/factor_study.py` ve `tests/test_factor_study.py` (13 sentetik test). Çift düzeltme koruması, mevcut `corrections._already_adjusted`'tan ayrı olarak K-78'in yazılı kuralıyla (faktörün ±%10'u) uygulandı ve sıçramayı o ana kadar düzeltilmiş veride arıyor; böylece aynı kayıt iki kez yazılsa da bir kez uygulanıyor. Ölçüm ve getiri kodu henüz yok.
- **Kapsam sayımı sonrası (v0.99.95; getiri görülmeden):** Giriş günü tatil dosyasından değil veriden belirleniyor (tatil dosyası 2026'dan başlıyor). Geçerli ay 48/54; ilk 6 ay 253 kapanış geçmişi olmadığı için kendiliğinden "ölçülemedi". Kurallar ve eşikler değişmedi; BJKAS 07.04.2025 kaydı K-78 kuralıyla uygulanmıyor ve sınır olarak yazılacak. Ayrıntı: RESEARCH_LOG "K-78 kapsam sayıları".
- **Tabanda çıkış (v0.99.97; getiri hesaplanmadan, projenin Karar 2 kuralıyla aynı):** Çıkış, tutuş ayının son kapanışıdır. O gün tabanda kilitliyse (bütün gün tek fiyat ve kapanış taban hareketi) satış dolmaz; çıkış, kilitli olmayan ilk sonraki günün açılışından yapılır. `HOLDOUT_START` ve sonrası okunmaz: o güne kadar kilitsiz gün yoksa son kilitli kapanış kullanılır ve raporda sayılır. Böyle aylar ölçümden atılmaz, çünkü atılırsa en kötü aylar silinmiş olur. Kural dilim ve evren için aynıdır (`factor_study.exit_fill`; 4 sentetik test).
- **Ölçüm kodu (v0.99.101; getiri hesaplanmadan, yalnız sentetik testlerle):** `core/analytics/factor_measure.py`. Uygulamada netleştirilen iki ayrıntı: (1) devir maliyeti önceki geçerli ayın hedef ağırlıklarına göre hesaplanır; ay içi ağırlık kayması modellenmez. Kural dilim ve evren için aynıdır. (2) Yıl koşulu tutuş ayının yılına göre sayılır. Eşik ve ölçütlerin hiçbiri değişmedi. Kod gerçek veride henüz çalıştırılmadı; ölçüm iki dondurulmuş günlük görüntüyle tek Actions çalışmasında yapılacak.

**K-79. K-64, 03.02.2027 ileri testi için donduruldu (05.11.2026; kullanıcı onayı).**
- **Ne:** `tests/test_k64_freeze.py`, K-64 ölçümünün ve canlı `/tara ai` modelinin dayandığı her parçanın kaynak kodunu özetliyor (satır sonundan bağımsız). Bir parça değişirse CI kırmızı olur. Kapsam:
  - kural, eşik ve etiket: `SPEC`, `APPROVE`, `MIN_APPROVED`, `features`, `labels`, `events`;
  - değerlendirme: `_purged_folds`, `fit` (model parametreleri ve ızgara dahil), `evaluate`, `_bootstrap`, `decide`, `text`;
  - canlı model: `fit_live`, `load_live`, `model_file`;
  - tetik: `core/market/extended.py`'nin tamamı;
  - küme ve aralık: `dip_study.events`, `day_bootstrap`;
  - tavan sınırı (`limit_up`), `HOLDOUT_START`;
  - saatlik veri: `load_hourly`, `clean`, `_split`;
  - paket kilidi (`requirements.lock`).
- **Dondurulduğu nokta:** c598008 (v0.99.90). 213f71d'den (son K-64 ölçümü) bu yana değişen tek K-64 parçası `fit_live`: v0.99.78'de (5b89a6c) canlı model holdout'u görmeyecek şekilde sınırlandı. K-64 saatlik ileri testi `fit_live`'ı kullanmıyor; değerlendirme kendi katlarını `fit` ile eğitiyor.
- **Kural:** Özetler yalnız kullanıcının açık onayıyla ve gerekçesi burada yazılarak güncellenir; CI'ı yeşile çevirmek için asla güncellenmez.
- **Doğrulama:** Onay eşiği, ağaç sayısı ya da kilit dosyası geçici olarak değiştirildiğinde test kırmızı oldu; geri alınınca yeşil. CRLF'li bir kopyada aynı özetleri veriyor.
- **Ek (v0.99.92), `tests/test_k64_isolation.py`:**
  1. K-64 ölçümü canlı modele dokunmuyor. `main()`'den erişilebilen hiçbir fonksiyon `load_live`, `fit_live`, `model_file` ya da `joblib` adını içermiyor (kod analizi). Bunlar hata fırlatacak şekilde değiştirildiğinde de ölçüm dondurulmuş görüntüyle çalışıyor.
  2. `/tara ai` modeli yalnız `fit_live` ile eğitebiliyor. `ai.py`'de başka bir eğitici ya da model yazma çağrısı yok. Eski model `fit_live` ile yeniden eğitiliyor; 10 günden genç model yeniden eğitilmiyor.
  `evaluate` içine geçici olarak bir `load_live()` çağrısı eklendiğinde iki test de kırmızı oldu.
- **Dondurulmuş veri görüntülerinin kalıcı kopyası (05.11.2026; kullanıcı onayı, A3):**
  - **Birincil kopya:** özel depo https://github.com/hsnklc044-jpg/quantbist-veri. GitHub API'si `"visibility": "private"` döndürdü. Commit `eab856b` zip'leri, `aac3c75` `ICERIK.md`'yi ekledi.
  - **Saatlik görüntü:**
    - zip `hourly-snapshot-41880444802.zip`, sha256 `ec889f40dc6787a0143e9c6e9f4f9a191f875483f2ea18e441530b23a64c63d0`;
    - veri özeti `4fc8a1bc97045caebb14a914097df181418883e841eb96bfee3e23474c506a0b`;
    - 30 hisse, 62.075 mum, 05.11.2025 09:30 – 30.10.2026 17:30.
  - **Günlük görüntü:**
    - zip `daily-snapshot-41880444802.zip`, sha256 `30f278894b7e86067ae6cd2ad1a8ffa47aa4e33a75107a3d779568d2baaf9e4e`;
    - veri özeti `56016f5992f458527a3100321379a11a5a6753730e0e1fbc848ce30505508a18`;
    - 208 hisse, 238.667 mum, 01.11.2021 – 30.10.2026.
  - **Kaynak:** Actions çalışması 41880444802, commit `46c226f`.
  - **Doğrulama:** Zip özetleri üç kaynakta aynı: artifact kaydı, kullanıcının bilgisayarı, özel depo. İki görüntü temiz bir klasörde `thaw` ile açıldı; veri özetleri DOĞRULANDI. Herkese açık artifact da `snapshot-check.yml` ile doğrulandı (çalışma 41987336455).
  - **İkinci yedek (yerelde doğrulandı, 05.11):** `C:\Users\hsnkl\OneDrive\QuantBIST-yedek\veri_goruntuleri`.
    - `daily-snapshot-41880444802.zip` → `30f278894b7e86067ae6cd2ad1a8ffa47aa4e33a75107a3d779568d2baaf9e4e`
    - `hourly-snapshot-41880444802.zip` → `ec889f40dc6787a0143e9c6e9f4f9a191f875483f2ea18e441530b23a64c63d0`
    - İkisi de yukarıdaki zip özetleriyle karakter karakter aynı.
    - OneDrive bulut eşitlemesini kullanıcı ayrıca teyit edecek.
- **Ek (v0.99.96, K-80 düzeltmesi):** `core/ml/k64_forward.py` içinde `Quality`, `quality`, `main`, `__all__` özetleri güncellendi; `OPEN_CANDLE` ve `verdict_reason` eklendi. Gerekçe: kapı her indirmeyi eliyordu (K-80 "Düzeltme"). Kullanıcının açık onayıyla. K-64'ün kendi parçalarının (`signal_filter`, `dip_study`, `hourly`, `limits`, `extended`) özetleri değişmedi.
- **Ek (v0.99.98, K-80 düzeltme 2):** `core/ml/k64_forward.py` içinde `quality` ve `Quality` özetleri güncellendi; `MAX_EMPTY_SESSIONS` kaldırıldı, `MAX_EMPTY_SHARE` eklendi. Kullanıcının 05.11.2026 açık onayıyla. K-64'ün kendi parçalarının özetleri değişmedi.
- **Ek (v0.99.94, K-80):** `core/ml/k64_forward.py` (ileri test giriş noktası, kalite kapısı eşikleri, karar tablosu, eğitim görüntüsü özeti) tamamıyla `PARTS`'a eklendi; 17 yeni özet `FROZEN`'a yazıldı. Var olan özetlerin hiçbiri değişmedi. Gerekçe: K-80 koşulu "giriş noktası dondurma testine alınır"; kullanıcının 05.11 "onay beklemeden devam" talimatıyla. Doğrulama: `MAX_ZERO_VOLUME` geçici olarak değiştirildiğinde test kırmızı oldu; geri alınınca yeşil.
  - **Düzeltme (05.11):** `scripts\olcum.ps1` bu görüntünün kopyası değildir. Veriyi yeniden indirip yeni bir görüntü dondurur; saatlik pencere kaydığı için özeti farklı çıkabilir. O görüntü ayrı bir kayıttır.
  - Kullanıcı asıl zip'leri OneDrive kopyası doğrulanana kadar silmeyecek.
  - Özel depoya anahtar ya da gizli bilgi konmadı. Claude GitHub uygulamasının erişimi yalnız `bist-ai-telegram-bot` ve `quantbist-veri` ile sınırlı.
- **Açık risk:** `/tara ai`, modeli 10 günden eskiyse yeniden eğitebiliyor. Bu yol yalnız dondurulmuş `fit_live`'ı kullanıyor (test). Bilgisayardaki model 03.11.2026'da eski kuralla eğitildi; 02.11'den sonra kart yazılmadı. 06.11 cuma eğitimi `scripts/kart_modeli_kontrol.py` ile doğrulanacak. Aradaki kartlar silinmeden `logs/kart_holdout_isareti.csv`'ye "holdout etkisi olabilir" olarak yazılır.

## 04.11.2026

**K-77. ML filtresinin (M30, K-59/K-62) ölçüm yöntemi, yeni ölçümden önce (04–05.11.2026, Faz C 1. parti).**
- **Neden:** M30 bağımsız doğrulamasının 1, 2, 3, 5 ve 9 numaralı bulguları. Model kapalı ve bu kararla yeniden ölçülmüyor. Bundan sonraki ilk ölçüm aşağıdaki yöntemle yapılır. Kurallar sonuca bakılmadan, ölçümden önce yazıldı.
- **Karar:**
  1. `stop_hedef` aralığı Wilson ile değil, art arda tarih blokları yeniden örneklenerek hesaplanır. Blok uzunluğu 20 seanstır, yani HORIZON'un iki katı; 05.11'deki yeniden doğrulamadan sonra 10'dan çıkarıldı, ölçümden önce. `goreli20` aynı kalır: test günleri 20 seans arayla, aralık tek tarihlerle.
  2. Ölçüm, kaynaklı BIST 100 değişiklik kaydının ilk gününden (01.04.2022) başlar. İlk test yılı ondan sonraki ilk tam yıldır (2023). Daha önceki üyelik bugün hayatta kalanlardan oluşuyor.
  3. Etiketi holdout'ta (02.11.2026 ve sonrası) biten test satırı test edilmez.
  4. Geçme kuralına üç koşul eklenir; hepsi sağlanmalıdır:
     - sinyallerin maliyet sonrası ortalaması pozitif olmalı;
     - bu ortalama tüm girişlerin ortalamasını geçmeli;
     - sinyallerin en kötü %5'i tüm girişlerin en kötü %5'inden kötü olmamalı.
     Önceki koşullar ve eşikler (en az 100 sinyal, %60 isabet, aralığın alt ucu tabanın üstünde) değişmez.
  5. 10. seansı tabanda kilitli olan etiket, ilk kilitsiz açılıştan kapanır; o açılış henüz yoksa etiket yazılmaz.
  6. `/tara`'daki ML değeri "ml_skor" adını taşır ve "kalibre değil, olasılık değildir" notuyla gösterilir.
- **Sınır:** K-64 (`core/ml/signal_filter.py`) ve 03.02.2027 ileri testi etkilenmez. K-59 ve K-62 kararları KAPALI kalır.

**K-76. Her ölçüm hangi veriyle ve hangi kodla çalıştığını yazar; veri dondurulur (04.11.2026).**
- **Neden:** K-64 saatlik ölçümü aynı gün iki kez çalıştı ve 41 ile 36 onay verdi. Kayıtlar farkın nedenini ayırmaya yetmedi. 15:39 çalışmasında K-63 ve K-64 adımları veriyi ayrı ayrı indirmişti ve K-64 adımı veri aralığını yazmamıştı (RESEARCH_LOG 04.11, FAZ_B_KAPANIS). 03.02.2027 ileri testinin sonucu ancak tekrarlanabilirse savunulabilir. Kullanıcı bu işi 04.11'de onayladı (seçenek 1).
- **Karar:**
  1. K-63, K-64 (günlük ve saatlik) ve K-68 komutları rapordan önce iki satır yazar. Birinci satır veriyi tanımlar: hisse sayısı, mum sayısı, ilk ve son zaman, holdout sınırı ve verinin SHA-256 özeti. Özet hisse, zaman ve OHLCV değerlerinden hesaplanır; dosya biçimine ya da sıraya bağlı değildir. İkinci satır kodu tanımlar: sürüm, `core`'un yüklendiği klasörün git commit'i, kaydedilmemiş değişiklik olup olmadığı ve klasör yolu. Rapordan sonra raporun özeti de yazılır.
  2. Günlük ölçüm yapan iş akışları (card-study, screens, scenarios) fiyat deposunun aynı tanımını ayrı bir adımda yazar.
  3. `hourly.yml` saatlik veriyi bir kez indirir ve dondurur (yalnız 02.11.2026 öncesi). K-63 ve K-64 bu görüntüyü `--veri` ile okur. Görüntü 90 gün artifact olarak saklanır.
  4. Dondurulan görüntü yazıldıktan hemen sonra geri okunur. Okunan verinin özeti manifest ile uyuşmazsa görüntü kabul edilmez.
  5. `snapshot.yml` saatlik ve günlük veriyi dondurur. Saatlik veriyi 5 dakika arayla ikinci kez indirip hisse hisse karşılaştırır. K-63 ve K-64'ü aynı görüntüde, ayrı süreçlerde iki kez çalıştırır; raporlar birebir aynı değilse iş kırmızı olur.
  6. (v0.99.77) Aynı kontrol bilgisayarda tek komutla yapılabilir: `scripts\olcum.ps1`. Görüntü yedek klasörüne (OneDrive) yazılır, kısa rapor `logs\olcum_report.txt`'ye gider. Böylece rutin kontrol bir sohbet oturumu ya da GitHub artifact'ı gerektirmez; kullanıcı 04.11'de rutin işlerin Python/PowerShell ile yürümesini istedi. Dondurulmuş veriyle (`--veri`) çalışan K-63 ve K-64 sonuç dosyasına yazmaz, böylece bir kontrol, kayıtlı ölçümün yerine geçemez.
- **Sınır:** Bu karar hiçbir kuralı, eşiği, geçme koşulunu ya da 03.02.2027 ölçütünü değiştirmez. Görüntüler holdout verisi içermez. `snapshot.yml`'deki iki çalıştırma tekrarlanabilirlik sınamasıdır, karar ölçümü değildir; K-63 ve K-64 kararları kayıtlı haliyle kalır. Fiyat verisi depoya konmaz (depo herkese açık); yalnız artifact olarak ve kullanıcının kendi yedeğinde tutulur.

**K-75. Tavan ve taban kuralı tek yerde; kilitli günde dolum yok (04.11.2026).**
- **Neden:** Bağımsız doğrulama (M27-9, M30-6, M31-11, M32-7, M5-3, M32-9, M27-6, M30-5) aynı kuralın 11 yerde farklı yazıldığını gösterdi. Bazı yerler `>`, bazıları `>=` kullanıyordu; hiçbiri kayan nokta payı taşımıyordu. 100 → 109,5 bir modülde tavan sayılıyor, ötekinde sayılmıyordu.
- **Karar 1 (v0.99.73):** Tavan ve taban kuralı `core/market/limits.py`'de tek yerde. Hareket %9,5 ya da daha fazlaysa limittir; karşılaştırma 1e-9 pay taşır. Bütün modüller bu fonksiyonları kullanır. Bir test, hiçbir modülün sınırı kendi başına karşılaştırmadığını denetler. `/tara`'nın veri sıçraması eşiği (%10,5) ayrı bir kavramdır; adı `JUMP_MOVE` oldu.
- **Karar 2 (sonraki adım):** Tavanda kilitli günde giriş, tabanda kilitli günde çıkış dolmaz. Kilitli gün, en yüksek ile en düşük fiyatın eşit olduğu limit günüdür. Çıkış, ilk kilitsiz günün açılışından yapılır.
- **Ölçümler:** Kural değiştiği için etkilenen çalışmalar (K-59, K-63, K-64, K-68, `/tara` karnesi, senaryo karnesi) GitHub Actions'ta yeniden çalıştırılır. Eski ve yeni sonuç RESEARCH_LOG'da yan yana yazılır. Eşikler ve geçme koşulları değişmez.

**K-74. "Kullanılamaz" model, kapı tarafından uygulanıyorsa uyarı değil bilgidir (04.11.2026).**
- **Neden:** M30 ve M31 bağımsız doğrulamada "kullanılamaz" çıktı. `/durum`'daki Model doğrulama satırı bu yüzden kalıcı ⚠️ oldu. Hiç kapanmayan bir uyarı yeni sorunları gizler (v0.99.40'taki eski eksik kayıt kararıyla aynı ilke).
- **Karar:** "Kullanılamaz" kararı ℹ️ olarak gösterilir ve metin model kapısının (K-72) otomatik eylemleri kapalı tuttuğunu yazar. ⚠️ yalnız yapılacak bir iş varsa çıkar: süresi geçmiş doğrulama. Kararın kendisi değişmez; "tam güvenilir" ölçütü (14/14 raporlu) de değişmez.

**K-73. Ölçülmemiş güç, güç gibi gösterilmez (M1 ve M8 YÜKSEK bulguları; 04.11.2026).**
- **M1:** "Güçlü pozitif" ve benzeri etiketler korunuyor; göstergelerin o günkü durumunu anlatıyorlar ve canlı ölçüm kayıtlarında anahtar olarak kullanılıyorlar. Değiştirmek ileriye dönük ölçümün sürekliliğini bozar. Bunun yerine:
  - `/top` başlığı "Teknik skoru en yüksek hisseler (sıralama, öneri değil)" oldu.
  - "Getiri tahmin gücü bulunmadı" uyarısı listenin sonundan başına alındı.
  - Komut açıklaması "tahmin gücü yok" diyor.
- **M8:** Gösterildiği her yerde "güç" puanının yanına "ölçülmemiş puan" yazılıyor. Küme yönteminin "rastgeleden ayırt edilemedi" notu zaten duruyordu.
- Raporların kararı değişmiyor; bu düzeltmeler yeniden doğrulamada değerlendirilir.

**K-72. Model kapısı (kullanıcının "ModelGovernor" isteği; 04.11.2026).**
- **Kural:** Yüksek riskli bir model kendiliğinden bir şey değiştirebilmek için güncel bir bağımsız doğrulama raporuna ve "kullanılabilir" kararına sahip olmalı. Kendiliğinden değişiklik: sanal sinyal yazmak ya da pozisyon açmak. "Kısıtlı kullanılabilir", "kullanılamaz", süresi geçmiş ya da hiç olmayan rapor: model yalnız bilgi verir.
- **Neden "%90 skor" değil:** Bağımsız doğrulama bir yüzde değil, gerekçeli bir karar üretiyor. Kapı, modelin kendi sonuçlarından değil doğrulama raporundan okunur; bir model kendi kapısını açamaz.
- **Kapsam:** Kendiliğinden eylem yapan tek model M30 (ML filtresi, günlük sinyal adımı). Sinyal adımı artık iki koşul arıyor: örneklem dışı geçiş (K-59) ve açık kapı. M11, M12, M14, M16, M24 ve M28 zaten yalnız uyarı ya da hesap veriyor. `/tara ai` kartları kullanıcı düğmesiyle girildiği için kapıya bağlı değil; kart doğrulama durumunu ve geçmiş ölçümleri yazıyor.
- **Görünürlük:** `/durum`'da "Model kapısı" satırı her otomatik eylemi ve açık ya da kapalı olduğunu gösterir.

**K-71. Güncelleyici yeni klasörde, git ile ve saatte bir (04.11.2026).**
- **Neden:** Kullanıcı her sürümden sonra `git pull` yapıp botu yeniden başlatmak zorunda kalıyordu. Otomatik güncelleyici (K-27) eski klasöre (`C:\Projeler\QuantBIST`) sabitti. Yeni klasör bir git deposu; zip kopyalamak çalışma ağacını kirletir ve sonraki `git pull`'u bozardı.
- **Karar:**
  - Proje, güncelleyicinin kendi bulunduğu klasördür; sabit yol yok.
  - Git deposunda yalnız ileri sarma yapılır (`git merge --ff-only <yeşil commit>`). Proje başka bir daldaysa ya da izlenen dosyalarda yerel değişiklik varsa güncelleyici durur ve bildirir; hiçbir şeyin üzerine yazılmaz. Geri alma: eski commit'e dönmek.
  - Diğer kapılar aynen geçerli: yalnız CI'ı yeşil sürüm, önce yedek, deneme kopyasında ruff ve testler, paket kilidi değişirse geçici ortamda deneme, bot açılmazsa geri alma.
  - Görev her gün 07:40'tan itibaren saatte bir, 16 saat çalışır. 18:00–20:00 arası rapor saatidir; o arada bekler. Yeni sürüm yoksa sessiz kalır.
- **Kurulum:** Görevi kullanıcı bir kez kurar: `scripts\register_update_task.ps1`. Eski görev aynı adla değiştirilir.

**K-70. Güvenilirlik talimatı resmi iş sırası (kullanıcı, 04.11.2026).**
- **Genel kural:** Eksik veri tahminle ya da sonradan doldurulmaz. Başarısız model başarılı raporlanmaz. Yeni bir kaynağa otomatik erişim, kullanım koşulları doğrulanıp kullanıcı onaylamadan açılmaz.
- **Maddeler ve kabul ölçütleri:**
  1. Eksik günlerin nedeni: 30.10 ve 02.11; veri girilmez. Neden AUDIT'e yazılır; tekrar ederse uyaran bir kontrol olur.
  2. Yedek güvencesi: hata ya da telafi Telegram'a bildirilir. 20 seans %100 yedek ve her hafta başarılı geri yükleme.
  3. Veri doğruluğu: elle indirilen dosya Yahoo'yla gün gün karşılaştırılır. 20 seansta hisselerin ≥ %99'u tutarlı.
  4. Sinyal kaydı ve sanal portföy: gerekçe, risk ve geçerlilik kaydedilir; BIST 100 karşılaştırması yapılır; kazanan ve kaybedenler ayrı ölçülür. Açıklanamayan fark 0.
  5. Model doğrulama: sırayla M31, M32, M30, M1, M5, M8, M27. 14/14 raporlu; geçemeyen kısıtlı kalır.
  6. Temel veri: KAP'tan elle indirilen CSV içe aktarılır. En az 10 hissede hesaplar elle doğrulanır.
  7. İzleme: Windows görevleri PC'den doğrulanır; ölçülemeyen SLO "ölçülemiyor" gösterilir.
- **Tamamlanma:** Bütün SLO'lar en az 20 seans hedefte kalır ve 14/14 model raporlu olur. Bu sağlanmadan sistem "tam güvenilir" sayılmaz.
- **Mimari notu (aynı gün):** Kullanıcı üç modül istedi: otomatik yedekli veri yönlendiricisi, ağırlık düşüren RiskController ve dosya izleyen KAP ETL'si. Uygulanan biçimleri:
  - Doğrulama kaynağı birincil kaynağa (Yahoo) asla geri düşmez. Bağımsız kaynak yoksa sonuç "ölçülemiyor" olur. robots.txt aşılmaz (`core/market/second_source.py`).
  - Modeller sinyal ağırlığı taşımadığı için RiskController yerine bir model kapısı (ModelGate) yapılacak: doğrulanmamış ya da kullanılamaz bir yüksek riskli model hiçbir şeyi otomatik değiştiremez.
  - KAP ETL'si, botun düzenli baktığı bir posta kutusu klasörüyle (`data/inbox/temel/`) yapılacak. Otomatik çekme kapalı kalır.

## 03.11.2026

**K-69. Sürekli açık bot, raporun kaçırdığı günlük işleri telafi eder (03.11.2026, v0.99.30–v0.99.34).**
- **Neden:** 03.11'de kur 23.10'da takılı kaldı ve 02.11'in yedeği yoktu. Bunların ikisi de yalnız 18:30 raporuna bağlıydı. Ayrıca uzun süren bir `/tara ai`, `/panik`'i iki dakika bekletti.
- **Karar:**
  - `/tara ai` arka planda çalışır; aynı anda yalnız bir tane. Acil durdurma hiçbir komutun arkasında beklemez.
  - Bot saatte bir, eksik TCMB kur bültenlerini sorar (en çok 10 istek, 30 sn). Günün bülteni 16:00'dan önce sorulmaz; erken gelen 404 kalıcı "bülten yok" kaydı olurdu.
  - Bot her seans günü 21:00'de günün yedeğine bakar; yoksa alır.
  - Her kur çekişinin sonucu `logs/usd_fetch.json`'a yazılır; kur 5 günden eskiyse `/durum` nedeni gösterir.
  - Bot ve rapor iki ayrı süreç olduğundan her atomik kayıt kendi geçici dosyasını kullanır (`ad.<pid>.tmp`).
- **Sınır:** Bot geçmiş günleri dolduramaz. Kaçırılan canlı ölçüm kaydı (30.10) geri gelmez; 7 günlük SLO penceresinden çıkınca uyarı kalkar.

**K-68. Kartın kendi kuralının ölçümü; ölçümden ÖNCE yazıldı (03.11.2026).**
- **Neden:** `/tara ai` kartı dip dönüşü tetiğinde ertesi açılışta girişi, %2 iz süren stopu, %4 kâr alı ve en çok 10 seansı önerir (K-67). Bu kural hiç ölçülmedi. K-63 saatlik veride 16 mum sonra kapanışı ölçtü; K-64 ise 10 seans sonra en az +%3 etiketini. Modül: `core/analytics/card_study.py`.
- **Veri:** BIST 30 listesindeki hisselerin (`core/config/bist30.py`) düzeltilmiş günlük mumları. Göstergeler ısındıktan sonraki dönem; 02.11.2026 ve sonrası (holdout) kullanılmaz. Bugünkü listenin geçmişe uygulanması hayatta kalma yanlılığı taşır; sonuç bunu not eder.
- **Olay:** Günlük `trigger_mask`'ın doğru olduğu seans. Aynı hissede önceki olaydan sonraki 10 seans içinde gelen tetik yeni olay sayılmaz.
- **Sonuç:** Sanal defterin takip fonksiyonu (`core.signals.store._follow`) birebir kullanılır.
  - Ertesi açılışta giriş; %2 iz süren stop; %4 kâr al; 10. seansın kapanışında süre dolumu.
  - Aynı mumda ikisi birden olursa stop sayılır; boşlukta açılış fiyatı kullanılır; %0,15 maliyet düşülür.
  - Açılış önceki kapanışın %9,5 üstündeyse işlem dolmamış sayılır.
- **Karşılaştırma (taban):** Aynı hisselerin tüm seanslarından aynı giriş ve çıkış kuralıyla yapılan işlemlerin ortalama net getirisi. Fark = olay ortalaması − taban ortalaması.
- **%95 aralığı:** Gün blok bootstrap, 2000 tekrar, tohum 0.
- **Geçme koşulu:**
  - en az 100 olay;
  - farkın %95 aralığının alt ucu 0'ın üstünde;
  - olayların maliyet sonrası ortalaması 0'ın üstünde.
- **Raporlanan:** olay sayısı; hedef, stop ve süre dolumu oranları; ortalama net getiri (olay ve taban); fark ve aralığı.
- **Geçerse ya da geçmezse:** Kartın "Geçmiş ölçüm" satırına bu sonuç da eklenir. Kural, eşik ya da parametre sonuca bakılarak değiştirilmez.
- **Sonuç (03.11.2026, Actions 41716706686): GEÇMEDİ.**
  - 207 olay, 30 hisse. Ortalama net %+0,10; taban %-0,09; fark %+0,19, %95 aralık %-0,25 – %+0,61. Aralık sıfırı içeriyor.
  - Hedef %26, stop %74, süre dolumu %0.
  - Kart bu sonucu v0.99.37'den beri gösteriyor. Kural değiştirilmedi. Yeni bir kural ancak önce burada yazılıp 02.11.2026 sonrası veride ölçülebilir.

**K-67. v3.0: butonla manuel onay, %1 risk lot hesabı, iz süren stop (03.11.2026).**
- **Manuel onay:**
  - `/tara ai`'nin %60 üstü kartları "onay bekliyor" olarak deftere yazılır ve altına [✅ İşleme Gir] [❌ İptal Et] düğmeleri eklenir.
  - İşleme Gir: sinyal "bekliyor" olur, ertesi seans açılışında girilir ve takip başlar. İptal Et: "reddedildi".
  - Düğme yalnız kartın günü geçerlidir; ertesi gün basılırsa "zaman aşımı" olur, çünkü analiz eskimiştir ve giriş açılışı geçmiş olabilir. v0.99.39'dan beri basılmayan kart da ertesi gün kendiliğinden "zaman aşımı" olur.
  - Panik kilidi ya da şalter açıkken düğme işlem açmaz. Düğmeler komutlarla aynı kullanıcı kimliği listesinden geçer.
- **K-64 ile ilişkisi:** Model doğrulanmadığı için sistem kendiliğinden işlem açmaz. Düğmeyle giren pozisyon kullanıcının kendi sanal kararıdır. Kartta "model doğrulanmadı" uyarısı kalır.
- **Lot hesabı:** lot = taban(kasa × %1 ÷ (fiyat × %2)), eldeki nakitle sınırlı.
  - Kasa = gerçekleşmiş sanal kasa. Nakit = kasa − açık pozisyonların maliyeti.
  - Bu kural pozisyonu kasanın %50'si yapar; kart bunu ve boşluklu açılışta kaybın %1'i aşabileceğini yazar.
  - Lot kart anındaki son kapanışla hesaplanır; giriş ertesi açılış olduğundan maliyet biraz değişir.
- **İz süren stop:**
  - Stop, girişten bu yana görülen en yüksek fiyatın %2 altıdır; başlangıçta giriş × 0,98, yalnız yukarı gider.
  - Aynı mumun yükseği o mumun stopunu yükseltmez; mum içi sıra bilinmez.
  - %4 kâr al aynen kalır. /durum zirveyi ve güncel stopu gösterir.
  - Bu kural, ML etiketlerinin ölçtüğü sabit %2 stoptan farklıdır. Defter artık ölçülen kuralı değil, kullanıcının işlem kuralını izler.
- **Panik:** "onay bekliyor" kartları da iptal eder; düğmeler kilitliyken işlem açmaz.

**K-66. Çift yönlü yönetim: kullanıcı kimliği listesi, /panik ve /devam, /tara ai, /durum kasası (03.11.2026).**
- **Kullanıcı kimliği listesi:** Komutlar ve düğmeler yalnız CHAT_ID sohbetinden ve USER_ID kullanıcısından gelirse işlenir. USER_ID boşsa CHAT_ID kullanılır; özel sohbette ikisi aynıdır.
- **/panik:**
  - Bekleyen ve açık sanal sinyalleri "iptal" yapar; sonuçları sayılmaz.
  - `data/panic.lock` dosyasını yazar. Kilit sürerken saatlik takip, günlük sinyal adımı, tarama abonelikleri, yeni sinyal, haftalık model eğitimi ve /tara durur.
  - Bot kapanmaz. Tam kapansaydı Windows görevi 5 dakika sonra yeniden başlatırdı ve telefondan /devam verilemezdi. Bu yüzden "ana döngü" bot süreci değil, otomatik işler olarak yorumlandı.
  - Kilit dosyada olduğu için yeniden başlatmada sürer. /devam kilidi kaldırır.
- **/durum:** Sanal kasa (gerçekleşmiş ve açık pozisyonlar son fiyattan), her açık sinyalin anlık kâr/zararı, stop ve hedefi, panik ve şalter durumu. Defter yoksa dosya oluşturulmaz, kasa 100.000 TL yazılır.
- **/tara ai:**
  - BIST 30 günlük mumlarında dip dönüşü tetiği; her aday sinyal onay katmanına (K-64) soruluyor.
  - Olasılık ≥ 0,60 ise zengin mesaj: hisse, teknik durum, güven skoru, giriş bölgesi, %2 stop, %4 kâr al. Altındaysa "AI Reddi: olasılık %X".
  - Katman örneklem dışı ölçümde geçmedi; bu sürece mesajlar "doğrulanmamış, bilgi amaçlı" etiketi taşır ve sanal deftere sinyal yazılmaz (K-64'e bağlı kalındı).
  - "Alım bölgesi" yerine "giriş bölgesi (ertesi seans açılışı)" yazılır; stop ve hedef gerçek açılışa göre kesinleşir.
- **Model:** İlk /tara ai'de yoksa eğitilir, sonra her Cuma günlük raporun ardından o güne kadar bilinen tüm etiketlerle yeniden eğitilir.

**K-65. Sinyal defteri: seans içi saatlik takip; şalter kapanan işlem zararına göre; kilit /tara'yı da kapsar (03.11.2026).**
- **Talep:** Kullanıcı açık sinyallerin yfinance güncel fiyatlarıyla gerçek zamanlı denetlenmesini istedi. Şalterin tanımı: "bir gün içinde gerçekleşen ve kapanan zararlar %6'ya ulaşırsa bot o gün tüm taramaları ve sinyal üretimini durdurur, kendini kilitler".
- **Takip:**
  - Seans içinde (10:00–19:00, işlem günleri) her saat açık sinyallerin hisseleri saatlik mum olarak indiriliyor; stop ve hedef mum mum denetleniyor. Kural aynı: aynı mumda ikisi birden stop; boşlukta açılışta dolum.
  - Yahoo'nun saatlik mumu yaklaşık 15 dakika gecikmeli. "Gerçek zamanlı" son biten saat demek.
  - 10 seanslık süre dolumuna yalnız günlük kapanış karar veriyor; saatlik veri seansın bittiğini bilemez.
- **Şalter (K-60'ın yerine):** O gün kapanan sinyallerin net sonucu, günün başındaki gerçekleşmiş defter değerinin %6'sı kadar ya da daha fazla zarar ise şalter açılır.
  - Açık pozisyonların kâğıt zararı sayılmaz (kullanıcının tanımı "gerçekleşen ve kapanan").
  - Şalter açıkken `/tara`, tarama abonelikleri ve yeni sinyal o günün sonuna kadar reddedilir; ertesi gün kendiliğinden açılır.
- **Sınır:** Defter sanal; emir ve aracı kurum bağlantısı yok. Sinyaller yalnız ML filtresi örneklem dışı testi geçerse yazılıyor (K-59). Şu an filtre kapalı, yani defter boş kalıyor.

**K-64. Sinyal onay katmanı (meta-etiketleme); ölçümden ÖNCE yazıldı (03.11.2026).**
- **Ne:** Teknik tetik ("dip dönüşü", `core.market.extended.trigger_mask`) bir aday sinyal üretir. RandomForest bu sinyalin başarı olasılığını verir. Olasılık ≥ 0,60 ise "onaylandı", altındaysa "yalancı sinyal". Modül: `core/ml/signal_filter.py`.
- **Olay:** Tetiğin doğru olduğu mum. Aynı hissede önceki olaydan sonraki X mum içinde gelen tetik yeni olay sayılmaz.
- **Etiket:** Giriş ertesi mumun açılışı. X mum sonraki kapanış girişin en az Y üstündeyse 1, değilse 0.
  - Günlük veri: X = 10 seans, Y = %3.
  - Saatlik veri: X = 16 mum, Y = %1,5.
  - Tavan açılışta giriş yok. Etiketin bilindiği an, X mum sonraki kapanış.
- **Öznitelikler (yalnız o mum ve öncesi):**
  - RSI, ADX, Stoch %K ve %D, MACD histogramı, Bollinger %b, ATR / kapanış, CMF;
  - EMA 50 ve EMA 200'e yüzde uzaklık;
  - hacim anomalisi: o mumun hacmi ÷ önceki 5 mumun ortalaması − 1.
- **Model:** RandomForest; 300 ağaç, sınıf ağırlığı dengeli.
  - `max_depth` {3, 4, 5} ve `min_samples_leaf` {10, 25, 50} arasından seçilir.
  - Seçim yalnız eğitim verisi içinde yapılır: 3 katlı zaman sıralı çapraz doğrulama, katlar arası X mum boşluk, ölçüt log-loss. Test verisi ayar seçiminde hiç görülmez.
- **Değerlendirme:** Olaylar zamana göre sıralanır; genişleyen pencereyle 5 dış kat. Eğitim satırının etiketi test katının ilk olayından önce bilinmiş olmalı (temizleme). 02.11.2026 sonrası (holdout) kullanılmaz.
- **Raporlanan:** doğruluk (accuracy), taban oran (tüm olaylarda 1 oranı), onaylanan sinyal sayısı ve isabeti, isabetin gün blok bootstrap %95 aralığı (2000 tekrar, tohum 0).
- **Geçme koşulu:** en az 50 onaylı sinyal ve onaylı isabet aralığının alt ucu taban oranın üstünde. Doğruluk tek başına ölçüt değildir; taban oranı düşükse her şeye "hayır" diyen model de yüksek doğruluk alır.
- **Ölçülecek iki veri:**
  - BIST 100 günlük, 2022'den bugüne; her gün o günkü üyelik, geçmiş üyelik doğru.
  - BIST 30 saatlik, son 1 yıl.
- **Bağlama:** Geçmezse `/tara` ve deftere bağlanmaz. Eşikler (0,60, X, Y, ızgara) sonuca göre değişmez.

**K-63. "Dip dönüşü" tetiğinin ölçümü; ölçümden ÖNCE yazıldı (03.11.2026).**
- **Karar:** Saatlik tetik bota bağlanmadan önce ölçülecek. Ölçülmemiş bir kuralın her saat bildirilmesi kanıtsız sinyal yayınlamak olur.
- **Veri:** BIST 30'un (`core/config/bist30.py`) Yahoo'dan son 1 yıllık saatlik mumları. 02.11.2026 ve sonrası (holdout) kullanılmaz.
- **Olay:** Tetiğin (`core.market.extended.trigger_mask`) doğru olduğu saatin kapanışı. Aynı hissede önceki olaydan sonraki 16 mum içinde gelen tetik yeni olay sayılmaz; üst üste binen sonuçlar böylece ayrılır.
- **Sonuç:** Ertesi saatin açılışında giriş, 16 mum (yaklaşık 2 seans) sonraki kapanışta çıkış; %0,15 maliyet düşülür. Yan sonuç olarak 8 mum da raporlanır, ama karar 16 mumla verilir.
- **Karşılaştırma:** Aynı hisselerin tüm saatlerinden aynı kuralla (ertesi açılış → 16 mum sonra kapanış, maliyetli) yapılan girişlerin ortalaması. Fark = olay ortalaması − taban ortalaması.
- **%95 aralığı:** Gün blok bootstrap (aynı gündeki olaylar birlikte yeniden örneklenir), 2000 tekrar, tohum 0.
- **Geçme koşulu:**
  - en az 100 olay;
  - farkın aralığının alt ucu > 0;
  - olayların maliyet sonrası ortalaması > 0.
- **Sonrası:** Geçerse saatlik tarama bota "kural çıktısı" olarak bağlanır. Geçmezse bağlanmaz ve sonuç olduğu gibi kaydedilir. Tetiğin eşikleri (RSI 35, Stoch 20, %b 0,10) sonuca göre değiştirilmez.

**K-62. ML filtresi için ikinci kural; ölçümden ÖNCE yazıldı (03.11.2026).**
- **Neden:** İlk kural (K-59: %2 stop / %4 hedef) örneklem dışında %34 isabet verdi; taban %33,8. Rastgeleden ayırt edilemedi. Eşik gevşetilmiyor. Kullanıcı farklı ve önceden tanımlı bir kuralla yeniden denemeyi istedi.
- **Kural "goreli20":** Etiket şu soruya evet ise 1: "Hisse, ertesi açılıştan 20. seansın kapanışına kadar, %0,15 maliyetten sonra XU100'ün aynı dönemdeki getirisini geçti mi?"
  - XU100 getirisi t kapanışından t+20 kapanışına ölçülür.
  - Tavan açılışta giriş yok.
  - Etiketin bilindiği gün t+20'dir.
- **Öznitelikler:** K-59'dakilerle aynı; hiçbiri eklenmedi ya da çıkarılmadı.
- **Model:** K-59'dakiyle aynı; ayarlar değişmedi.
- **Ölçüm:**
  - takvim yılı bazında genişleyen pencere, temizleme (purge) ve holdout aynı;
  - test günleri 20 seans arayla seçilir, böylece aynı hissenin test etiketleri üst üste binmez;
  - isabetin %95 aralığı, test tarihleri yeniden örneklenerek hesaplanır (tarih blok bootstrap, 2000 tekrar, tohum 0). Aynı gündeki hisseler birlikte hareket ettiği için tek tek bağımsız sayılmaz.
- **Açılma koşulu (K-59 ile aynı):** en az 100 sinyal, isabet ≥ %60 ve aralığın alt ucu taban oranın üstünde.
- **Evren:** yaklaşık BIST 30 ve BIST 100; ikisi de raporlanır.
- **Bağlama:** Kural geçerse sanal deftere bağlamak ayrı bir adım olacak (defter şimdilik stop/hedef kuralıyla çalışıyor). Geçmezse sonuç olduğu gibi kaydedilir.

**K-61. Codex dosyaları incelendi; hiçbiri ana koda alınmadı (03.11.2026).**
- **Kaynak:** Kullanıcı Codex ile yapılan işleri `codex/bist30` dalına gönderdi (`codex_import/`, 4 dosya, 214 satır).
- **`quantbist-verified-fixes-...patch`:** `setup.ps1` git kontrolü ve `test_runs` saat sabitlemesi. İkisi de kodda zaten var.
- **`price_fix_gate.py` ve `safe_research.py`:** Fiyat düzeltme onay kapısı. `core/market/corrections.py` aynı kapıyı zaten uyguluyor; üstüne kaynak zorunluluğu ve tek özel kopyadan okuma da var. Codex sürümü PC'deki tek bir araştırma veritabanının SHA'sına sabitli, başka makinede çalışmaz.
- **`local_pc_audit_m.py`:** Denetim raporunu `docs/` içine yazıyor. PC yolları herkese açık depoya girerdi; alınmadı.
- Dal olduğu gibi duruyor; silinmedi.

**K-60. Sanal sinyal defteri SQLite'ta; %6 şalter (03.11.2026).**
- **Dosya:** `data/signals.db`. Kişisel dosya; depoya girmez (`data/*.db`), günlük yedeğe girer.
- **Kurallar:** Takip, ML etiketleriyle aynı kurallarla yapılıyor: ertesi açılışta giriş, %2 stop, %4 hedef, en çok 10 seans, aynı seansta ikisi birden stop sayılır, tavan açılışta giriş yok, %0,15 maliyet. Ölçülen ile izlenen aynı şey olsun diye.
- **Sanal bakiye:** 100.000 TL; her sinyal 10.000 TL.
- **Fiyat:** Takip seans sonu kesin mumlarla yapılıyor. Yahoo'nun gün içi fiyatı 15 dakika gecikmeli ve tavan/taban sırasını bilmiyor.
- **Şalter:** Defterin değeri bir seansta %6 veya daha fazla düşerse, o seansın kapanışında üretilen sinyaller kaydedilmez. Ertesi kapanışta kayıt yeniden açılır.
- **Sınır:** Gerçek parayla emir ve aracı kurum bağlantısı yok.

**K-59. BIST 30 tarama robotu hedefi; ML filtresi yalnız örneklem dışı ölçümle açılır (03.11.2026).**
- **Talep:** Kullanıcı yeni mimariyi verdi: BIST 30, genişletilmiş göstergeler, RandomForest filtresi (%60 eşik), SQLite sinyal kaydı (%2 stop, %4 hedef), günlük %6 sanal zarar şalteri, `/tara` ve `/durum` bağlantısı. Bütün adımlara onay verdi. Sınırlar aynı: gerçek parayla emir yok, aracı kurum bağlantısı yok.
- **Göstergeler:** pandas-ta yerine mevcut `ta` kütüphanesi kullanıldı (pandas-ta numpy 2 ile açılmıyor). Eksik olan CMF eklendi; diğerleri zaten vardı.
- **Etiket:** Ertesi açılışta giriş, %2 stop, %4 hedef, en çok 10 seans. Aynı seansta ikisine birden dokunursa stop sayılır. Tavan açılışta giriş yok. Net sonuçtan %0,15 maliyet düşülür.
- **Model:** RandomForest; 300 ağaç, derinlik 6, yaprakta en az 100 örnek. Ayarlar sonuç görülmeden sabitlendi.
- **Ölçüm:** Takvim yılı bazında genişleyen pencere. Eğitim satırının etiketi test yılından önce bilinmiş olmalı (temizleme). 02.11.2026 sonrası (holdout) hiç kullanılmaz.
- **"%60" tanımı:** Model sinyal verdiğinde (olasılık ≥ 0,5) hedefe önce ulaşma oranı. Filtre üç koşulla açılır:
  - en az 100 sinyal;
  - isabet ≥ %60;
  - %95 aralığının alt ucu, tüm girişlerde hedefe ulaşma oranının üstünde.
  Üçüncü koşulun nedeni: taban oran zaten yüksekse %60 bir şey katmaz. Koşullar sağlanmazsa filtre kapalı kalır ve nedeni yazılır.
- **Evren:** Resmi BIST 30 listesinin kaynağı yok. Kaynak gelene kadar yaklaşık liste kullanılıyor: her gün, o günün BIST 100 üyelerinden önceki 20 seansın TL hacmine göre en likit 30 hisse (geçmişe dönük doğru üyelik).

## 27.10.2026

**K-58. Talimat F'nin geri kalanı açıldı; bağımsız doğrulama başladı (29.10.2026).**
- **Kapı:** F'nin kapısı "B'nin bitti ölçütü"ydü. B'den kalan tek şey canlı senaryo kaydının PC kanıtı. Var olan modellerin doğrulanması o kanıta bağlı değil. Kullanıcının devriyle (K-54) F2 şimdi başlıyor; B'nin kanıtı ayrıca izleniyor.
- **Bağımsızlık (F3):** her doğrulama, modeli geliştirmemiş ayrı bir alt ajan tarafından yapılır.
  - Doğrulayıcı DECISIONS, ROADMAP, CHANGELOG ve git geçmişini görmez; yalnız kodu, testleri, kullanıcı belgelerini ve veriyi görür.
  - Yalnız `docs/validation/<model>.md` yazar.
  - Sıra MODELS.md'deki yüksek risk sırasıdır.
- **Rapor biçimi (F2):** kavramsal sağlamlık, elle hesaplanmış örneklerle uygulama doğruluğu, sonuç analizi, sınırlamalar ve karar. Raporda "Tarih: YYYY-MM-DD" ve "Karar: kullanılabilir / kısıtlı kullanılabilir / kullanılamaz" satırları zorunlu.
  - YÜKSEK bulgu düzeltilmeden model "kullanılabilir" sayılmaz.
  - Bulgular önem sırasıyla ROADMAP'e yazılır.
- **İzleme (F5–F6):**
  - `/durum` "Model doğrulama" satırı kaç yüksek riskli modelin doğrulandığını gösterir.
  - Süresi geçen (yüksek risk 1 yıl, orta risk 2 yıl) ya da "kullanılamaz" çıkan model UYARI verir.
  - Takvim MAINTENANCE.md'de.
- **Değişiklik kontrolü (F4):** bir modelin hesabını değiştiren sürüm, CHANGELOG'da modelin kodunu (M..) ve "yeniden doğrulama gerekir" notunu yazar. Bu notu öz-denetim denetler.

**K-57. Profesyonel filtreler Aşama 4: temel puanlar (29.10.2026; formüller veri görülmeden sabitlendi).**

**Kaynak ve dönemler:**
- Kaynak `data/fundamentals.csv` (K-48, yayın tarihli). Bir değer yayımın ertesi gününden itibaren kullanılır.
- **Dönem:** en son yayımlanan dönem (t) ve bir yıl önceki aynı dönem (t−1). Türkiye'de ara dönem tabloları yılbaşından kümülatiftir, aynı çeyrekler karşılaştırılır.
- **TMS 29:** t ile t−1'in enflasyon düzeltmesi farklıysa (biri 1, diğeri 0) değişim içeren ölçüler hesaplanmaz: "TMS 29 geçişi".
- Bir kalem eksikse o ölçü "veri yok" olur. Eksik kalem sıfır sayılmaz.
- Dönen/kısa vadeli ayrımı olmayan bilançolarda (`current_assets` yok, örneğin bankalar) Altman Z ve Beneish M "uygulanamaz" olur. Sektör bilgisi yok (K-54); ayrım bilanço yapısından yapılır.

**1. Piotroski F (0–9; Piotroski 2000).** Her biri 1 puan:
- ROA > 0 (net kâr ÷ toplam varlık);
- işletme nakit akışı > 0;
- ΔROA > 0;
- işletme nakit akışı > net kâr;
- Δ(uzun vadeli finansal borç ÷ toplam varlık) < 0;
- Δ(dönen varlık ÷ kısa vadeli yükümlülük) > 0;
- ödenmiş sermaye artmadı;
- Δ brüt marj > 0;
- Δ(hasılat ÷ toplam varlık) > 0.
Bir bileşen hesaplanamazsa puan "kısmi (n/9 bileşen)" olarak gösterilir, tam puan sayılmaz.

**2. Altman Z'' (gelişen piyasalar sürümü, Altman 2005).** Z'' = 3,25 + 6,56·X1 + 3,26·X2 + 6,72·X3 + 1,05·X4.
- X1 = (dönen varlık − kısa vadeli yükümlülük) ÷ toplam varlık.
- X2 = geçmiş yıllar kârları ÷ toplam varlık.
- X3 = FVÖK ÷ toplam varlık.
- X4 = özkaynak ÷ toplam yükümlülük.
- Okuma (Altman): < 1,1 sıkıntı bölgesi; 1,1–2,6 gri; > 2,6 güvenli bölge.

**3. Beneish M (8 değişkenli, Beneish 1999).** M = −4,84 + 0,920·DSRI + 0,528·GMI + 0,404·AQI + 0,892·SGI + 0,115·DEPI − 0,172·SGAI + 4,679·TATA − 0,327·LVGI.
- DSRI = (alacak ÷ hasılat)_t ÷ (…)_{t−1}.
- GMI = brüt marj_{t−1} ÷ brüt marj_t.
- AQI = (1 − (dönen + MDV) ÷ TV)_t ÷ (…)_{t−1}.
- SGI = hasılat_t ÷ hasılat_{t−1}.
- DEPI = (amortisman ÷ (amortisman + MDV))_{t−1} ÷ (…)_t.
- SGAI = (GYG ÷ hasılat)_t ÷ (…)_{t−1}.
- LVGI = ((KVY + UV finansal borç) ÷ TV)_t ÷ (…)_{t−1}.
- TATA = (net kâr − işletme nakit akışı) ÷ TV_t.
- Okuma: M > −1,78 "kazanç kalitesi incelenmeli" (Beneish). Bu bir uyarı etiketidir, hile tespiti değildir.

**4. Sihirli formül bileşenleri (Greenblatt 2005).**
- Kazanç getirisi = FVÖK ÷ (piyasa değeri + finansal borç − nakit).
- Sermaye getirisi = FVÖK ÷ ((dönen varlık − kısa vadeli yükümlülük) + MDV).
- Piyasa değeri = son kapanış × ödenmiş sermaye (nominal 1 TL = 1 pay).
- Sıra, evren içinde iki sıranın toplamıdır (`/tara` evreni).

**5. Kalite + değer (Novy-Marx 2013).**
- Brüt kârlılık = brüt kâr ÷ toplam varlık.
- Defter/piyasa = özkaynak ÷ piyasa değeri.
- Birleşik sıra iki sıranın ortalamasıdır.

**Gösterim ve sınama:** `/temel THYAO` her ölçünün değerini, bileşenlerini ve dönemini gösterir; veri yoksa "veri yok" der. Bunlar kural çıktısıdır, öneri değildir. Hiçbir puan sonuçlara bakılarak ayarlanmaz. "Kârlılık + değer" hipotezi yalnız Aşama 5'in ön kaydı ve kullanıcının onayıyla sınanır.

**K-56. Talimat E: risk bütçesi, ölçüler ve pencereler (29.10.2026; sonuç görülmeden).** Sistem ölçer; sınırları kullanıcı koyar. Öneri yok.

**Sınır dosyası `data/risk_limits.csv`:**
- Kişisel; yedeğe ve şema denetimine girer; git'e girmez.
- Sütunlar: `account` (gercek / sanal / hepsi), `limit`, `value` (yüzde), `note`.
- Sınırlar:
  - `tek_hisse`: bir pozisyonun hesaba oranı.
  - `tek_sektor`: sektör kaynağı olmadığı için (K-54) ölçülmez, "bilinmiyor".
  - `oynaklik`: yıllık portföy oynaklığı.
  - `dusus`: hesabın zirveden düşüşü.
  - `var_1g`: 1 günlük %95 tarihsel kayıp.
- Dosya yoksa ya da bir sınır yazılmamışsa yalnız ölçülür ve "sınır tanımlı değil" yazar.

**Ölçüler** (pencereler sabit):
- **Ağırlık:** pozisyon değeri ÷ hesap değeri (sanal hesapta nakit dahil; gerçek hesapta yalnız hisse değeri, çünkü nakit izlenmiyor).
- **Portföy oynaklığı:** son 60 seansın günlük getirilerinden kovaryans Σ; σ = √(wᵀΣw) × √252.
- **Risk katkısı:** w_i·(Σw)_i ÷ (wᵀΣw), yüzde olarak; toplamı %100.
- **Beta:** son 250 seansta bugünkü ağırlıklarla portföy getirisinin XU100'e göre kovaryans ÷ varyansı.
- **Korelasyon kümeleri:** 60 seansta korelasyonu ≥ 0,80 olan çiftler (mevcut kural).
- **Etkin pozisyon sayısı:** mevcut tanım.
- **1 günlük kayıp:** mevcut tarihsel VaR (250 seans, %95).
- **Likidite:** pozisyonun kapanması için gereken gün = pozisyon değeri ÷ (önceki 20 seansın ortalama TL hacmi × %20 katılım).
- **Düşüş:** hesap performans endeksinin (alım-satım nakit akışı arındırılmış) en yüksek değerinden bugüne düşüşü.
- **Stres:** mevcut `/stres`'e bağlantı verilir.
- **Durum:** kullanım = ölçü ÷ sınır. Yeşil < %80, sarı ≥ %80, kırmızı > %100.
- **Hesaplanamayanlar:** fiyatı olmayan pozisyon sessizce düşmez, "hesaplanamadı: nedeni" yazılır. Gerçek ve sanal hesap hiçbir hesapta karışmaz.

**Komutlar:**
- `/risk [gercek|sanal]`: tablo (varsayılan sanal).
- `/risk ekle THYAO 100 [gercek|sanal]`: son kapanışla 100 adet eklenseydi tablo nasıl değişirdi. Emir oluşturmaz.
- `/risk denge [gercek|sanal]`: tanımlı sınırlara dönmek için gereken azaltma, yalnız matematik.
  - `tek_hisse` aşan pozisyon sınıra indirilir.
  - Oynaklık ya da VaR aşılırsa bütün pozisyonlar aynı oranda (sınır ÷ ölçü) küçültülür.
  - Etiket: "hesap sonucu, öneri değil".

**Uyarılar:** sarı ve kırmızı sınırlar mevcut uyarı kaydına (`alerts_log`) "risk_siniri:<ad>" kuralıyla girer. Aynı uyarı tekrar etmez (mevcut sistem). Günlük raporda tek satırlık risk bütçesi özeti çıkar.

**K-55. Özellik B: üç senaryo şablonu (29.10.2026; SONUÇ GÖRÜLMEDEN commit edildi, parametreler bundan sonra değişmez).** Bu bir hesap aracıdır, öneri sistemi değildir. Seviyeler K-49'un küme seviyeleridir. Bir günün seviyeleri yalnız o güne kadarki mumlarla hesaplanır. ATR = o günün ATR14'ü.

**Ortak kurallar** (sinyal günü t, kapanıştan sonra):
- **Giriş varsayımı:** t+1 açılışı.
  - t+1 açılışı t kapanışının %9,5 üstündeyse (tavan) ya da altındaysa (taban) senaryo dolmaz: "dolmadı".
  - Canlı çıktıda giriş henüz bilinmediği için R, t kapanışıyla yaklaşık olarak gösterilir ve bu yazılır.
  - **Ek (29.10, ilk gerçek karnede görülen tanımsız durum; parametre değişikliği değil):** t+1 açılışı geçersizliğin altında ya da hedefin üstündeyse girilecek senaryo kalmamıştır: "dolmadı". Önceden R tanımsız kalıyordu ve karne aralığı hesaplanamıyordu.
- **Maliyet:** her yön %0,10 komisyon + %0,05 kayma (c = %0,15).
  - R = (hedef·(1−c) − giriş·(1+c)) ÷ (giriş·(1+c) − geçersizlik·(1−c)).
  - **R < 1,5: "elverişsiz".** Geçersizlik girişin altında değilse ya da hedef girişin üstünde değilse senaryo kurulmaz.
- **Sonuç** (karne ve canlı kayıt aynı tanımla), t+1'den itibaren her seans için:
  - Açılış geçersizliğin altındaysa çıkış açılıştan (boşluk). Değilse düşük ≤ geçersizlik ise çıkış geçersizlikten.
  - Açılış hedefin üstündeyse çıkış açılıştan. Değilse yüksek ≥ hedef ise çıkış hedeften.
  - **Aynı seans ikisi birden: geçersizlik sayılır** (temkinli).
  - 20 seansta hiçbiri olmazsa 20. seansın kapanışından çıkılır: "süre doldu".
  - Sonuç maliyet sonrası R olarak (kâr ÷ giriş riski) ve aynı süredeki XU100'e göre fark olarak yazılır.
- **Tavan/taban riski:** çıktıda her zaman yazılır: geçersizliğe uzaklık % olarak ve "tek seansta ±%10 limit hareketi geçersizliği atlayabilir". Son 10 seansta limit günü varsa ayrıca belirtilir.

**1. `destek_tepkisi`**
- Koşul: kapanışın altındaki en yakın küme desteği S, güç puanı ≥ 50 ve kapanış − S ≤ 0,5 ATR.
- Geçersizlik: S − 1 ATR.
- Hedef: kapanışın üstündeki en yakın küme direnci. Yoksa senaryo kurulmaz.

**2. `direnc_kirilimi`**
- Koşul: dünün kapanışın üstündeki en yakın küme direnci D, bugün kapanışla 0,5 ATR'den fazla aşılmış (K-49 kırılım tanımı) ve hacim ≥ 1,5 × önceki 20 seansın ortalaması.
- Geçersizlik: D − 1 ATR.
- Hedef: bugünkü seviyelerde kapanışın üstündeki en yakın küme direnci. Yoksa giriş + 2 × (giriş − geçersizlik).

**3. `trend_geri_cekilme`**
- Koşul: sma50 > sma200, kapanış > sma50 ve |kapanış − sma20| ≤ 0,5 ATR.
- Geçersizlik: kapanışın altındaki en yakın küme desteği − 1 ATR. Yoksa sma50 − 1 ATR.
- Hedef: kapanışın üstündeki en yakın küme direnci. Yoksa giriş + 2 × (giriş − geçersizlik).

**Not (öz-denetim 9, Ö35):** "giriş + 2 × (giriş − geçersizlik)" hedefi sinyal günü sabitlenir. O gün giriş bilinmediği için kapanışla kurulur. Ertesi açılış farklıysa gerçekleşen R 2'den biraz sapar; geleceği görmemenin bedelidir.

**Adet hesabı (yalnız gösterilir):**
- Risk tutarı = hesap değeri × risk bütçesi (varsayılan %1; kullanıcı `risk=%0,5` yazabilir).
- Adet = taban(risk tutarı ÷ (giriş − geçersizlik)).
- Likidite sınırı: adet × giriş ≤ önceki 20 seansın ortalama TL hacminin %5'i. Hangisi küçükse o yazılır ve nedeni belirtilir.
- Sanal emir yalnız kullanıcının `/paper` komutuyla oluşur.

**Ölçüm:**
- Karne: tarama dönemi; holdout yok; BIST 100 geçmiş üyeleri; eleme varsayılanları. Şunlar ölçülür: olay sayısı, hedef / geçersizlik / süre doldu oranları, ortalama R (maliyet sonrası), en kötü ardışık geçersizlik serisi, XU100'e göre fark.
- Canlı kayıt: her akşam tetiklenenler `logs/scenarios_log.csv` dosyasına sonuç bilinmeden yazılır. `/performans` "Senaryolar" bölümü sonuçları gösterir.
- "İşe yaradığı" iddiası yalnız a5 döngüsüyle sınanabilir (ön kayıt, bütçe, holdout; en erken 28.04.2027).

**K-54. Kullanıcı kararları devretti; bekleyen kaynak ve kapı kararları (29.10.2026).** Kullanıcı: "karar kısımlarını bana sormana gerek yok, en profesyonel haline getirmek için onay gerekmeden devam et". Kesin sınırlar aynen geçerli. Bunlar kullanıcı istese bile benim yapamayacağım şeylerdir: gerçek para, aracı kurum, ödeme, hesap açma, şifre ya da token, al/sat önerisi, KAP/Telegram içeriğini yeniden yayımlamak, git geçmişini yeniden yazmak, kişisel kayıt silmek. Kaynak koşulları 29.10'da yeniden arşivlendi: `sources/2026-10-29_09-28-44`.

1. **D13 – İş Yatırım: otomatik kullanım kapatıldı.**
   - Gerekçe: robots.txt bütün botlara `Disallow: /_layouts/` diyor; veri ucumuz bu yolun altında. Kural: otomatik çekmeyi yasaklayan kaynak kullanılmaz. Kaynak isteğe bağlı bir ikinci kaynaktı.
   - Uygulama: `crosscheck.ENABLED = False`, tek nokta.
   - Bedel: "Veri doğruluğu" SLO'su "bilinmiyor (D13)" olur. Yahoo çökünce gelen bilgi mesajı gelmez. Kurumsal işlem şüphelerinde ikinci kaynak kanıtı yoktur; KAP metni ve fiyat kopukluğu kalır.
   - Karşılaştırma kodu duruyor ve kayıtlı veriyle test ediliyor.
2. **D15 (yeni) – Yahoo'nun şartları da otomatik toplamayı yasaklıyor.** Arşiv `007.html`: "access or collect data … using any automated means … without our express, prior permission".
   - Ücretsiz ve otomatik çekmeye izin veren bir BIST gün sonu fiyat kaynağı bulunamadı. Borsa İstanbul saklamayı yasaklıyor (D14); İş Yatırım ve Yahoo otomatik erişimi yasaklıyor; geri kalanlar ücretli.
   - Sistem fiyat olmadan çalışmaz. Uyumlu çözüm lisanslı (ücretli) bir veri kaynağıdır; ödeme kararı benim veremeyeceğim kararlardandır.
   - **Karar:** mevcut kişisel, ticari olmayan ve düşük hacimli kullanım (günde bir toplu indirme) belgelenmiş risk olarak sürer. Yahoo kullanımı genişletilmez: hisse başına ek sorgu ya da sayfa kazıma yok.
   - Kullanıcıya seçenek olarak yazıldı (AUDIT D15).
3. **D14 – Sektör ataması: kaynak yok, "bilinmiyor".**
   - Borsa İstanbul listesi saklanamıyor.
   - KAP şirket kartı: koşulu teyit edilmedi, ayrıca kullanıcı kuralı KAP içeriğini depoya koymayı yasaklıyor.
   - Yahoo sektörü hisse başına ek sorgu ister, yani D15'i genişletir.
   - Tahminle sektör (örneğin korelasyonla) C3 gereği yapılmaz.
   - Sonuç: C, sektör kısmı dışında tamam sayılır. `/piyasa`'daki sektör endeksi fiyatları (dört ana endeks, mevcut toplu indirmenin içinde) kalır.
4. **E'nin kapısı açıldı.** Sektör yoğunlaşması sınırı, sektör kaynağı olmadığı için etkin değildir ve "bilinmiyor" yazar. Risk bütçesinin geri kalanı sektöre bağlı değil.
5. **B'nin kapısı açıldı.** A'nın kodu tamamlandı; PC kanıtı (seviye kaydı, 30.10 akşamı) izlenmeye devam ediyor. Şablonlar sonuç görülmeden DECISIONS'a yazılır.
6. **KAP koşulu:** kullanım koşulu sayfası bulunamadı (404). robots.txt GitHub sunucusuna hata sayfası döndü.
   - Mevcut düşük hacimli kullanım (haftalık KAP kontrolü, elle `kap.yml`) sürer. KAP metni depoya girmez.
   - D (günlük otomatik KAP izleme) koşul bulunana kadar kapalı kalır. Bu, otomatik kullanımın genişlemesi olurdu.

**K-53. Eleme filtresinin canlı ölçümü (29.10.2026, ileri hedef 1).**
- **Ne ölçülür:** her akşam bugünkü BIST 100'e `/tara`'nın varsayılan eleme ayarları uygulanır (K-45: likidite, kurumsal, hareket, veri; ikinci kaynak şüphelileri dahil). Koşul her hissenin sağladığı `kapanis>0`'dır, böylece yalnız eleme ayırır.
  - Elenenler "elenen", kalanlar "kalan" görünümüyle `signal_log`'a "eleme" kaynağıyla yazılır. Puan 0'dır; eleme nedeni `details` sütununa girer.
  - Her hisse ve veri günü için bir kez yazılır.
- **Nasıl ölçülür:** canlı ölçümle aynı tanım. Giriş ertesi açılıştır; 5 ve 20 seans tutulur; sonuç XU100'e göre farktır.
  - Gruplar ayrı ayrı özetlenir.
  - "Fark", gün gün (elenen ortalaması − kalan ortalaması) serisinin ortalamasıdır. Aralığı mevcut `summarize`'ın çakışmayan dönemleriyle hesaplanır.
  - En az 30 olgun elenen kaydından önce sayı gösterilmez.
- **Referans:** kullanıcının PC keşif testinde elenen grup −%3,07 [−5,53; −0,06] (20 seans, maliyet hariç, tarama dönemi). Bu bir referanstır, kanıt değildir. Asıl soru ileri veride tekrar edip etmediği.
- **Değişmeyen:** teknik görünümün canlı ölçümü ve onun karar ölçütü (H, Kasım sonu). Yeni kaynak "sorulan kayıtlar" sayımına girmez.

**K-52. C kapısı açıldı; TÜFE kaynağı TCMB tablosu; yeni aylar ilk görüldüğü günle (29.10.2026).**
- **Kapı:** kullanıcı 28.10 akşamı "daha da ötesini yapabilirsin" dedi. Bir önceki mesajım "'C'yi şimdi başlat' yazarsanız başlarım" diyordu; bunu C'nin kapısını açma onayı olarak okudum.
  - D'nin kapısı açılmadı: KAP kullanım koşulunun teyidi ek ön koşuldur.
  - E (C'nin bitmesi) ve F'nin geri kalanı (B'nin bitmesi) aynı kaldı.
- **TÜFE kaynağı değişti:** K-51 TÜİK bülteninden elle girişi seçmişti. TCMB'nin "Tüketici Fiyatları" tablosu aynı TÜİK rakamlarını veriyor ve şartları arşivli (kaynak gösterilerek, ticari olmayan). Bu yüzden ondan alındı. Elle tek satır bile yazılmadı; dosya arşivlenmiş sayfadan bir betikle üretildi.
- **Yayım tarihi:**
  - Geçmiş aylar: kural (ayın 3'ü; hafta sonuysa pazartesi) ve iki kaynaklı istisna.
  - PC'nin eklediği yeni aylar: ilk görüldüğü gün. Bu tarih gerçek açıklamadan önce olamaz.
  - Bilinen sınır: kaynağı olmayan başka bir erteleme olduysa, geçmişte en çok birkaç gün erken görülmüş olabilir. Etkisi bir aylık TÜFE'nin birkaç günlük kayması kadardır; birincil ölçüt bunu kullanmaz.
- **Kur önbelleği:** `data/macro/usdtry.csv` yerel ve git dışındadır. Akşam raporu ve v0.99.32'den beri bot da (saatte bir, K-69) son 14 günden eksik bültenleri ister (en çok 10 istek). Bülteni olmayan gün (tatil, yarım gün; 404) hatırlanır, ağ hatası hatırlanmaz.
- **Gösterim:** dört baz yalnız ek satırdır.
  - Günlük raporda her hesabın altında "ilk kayıttan bu yana".
  - `/performans`'ta sanal hesap ve aynı dönemin XU100'ü.
  - Canlı ölçümün XU100'e göre fazla getiri ölçütü ve araştırmanın birincil ölçütü değişmedi.

**K-51. C/D/E/F paketi: kapıların okunuşu ve C1 tasarımı (28.10.2026; sonuç görülmeden yazıldı).**

**Kapılar.** Paket C ve D için "Talimat 1'in", F için "Talimat 2'nin" bitti ölçütünü şart koşuyor. Bu adlarla bir belge depoda yok. Yüklenen PROFESYONEL_TALIMAT_1'de ne "bitti ölçütü" ne de "§2" var. Özellik A ise "Talimat 1 §2" ile veri borcunu anıyordu.
- **Okuyuş:** Talimat 1 = Özellik Talimatı A (destek/direnç), Talimat 2 = Özellik Talimatı B (senaryolar). Gerekçe: paket C/D'yi "Talimat 1'den sonra", E'yi "C'den sonra" sıralıyor. F'nin doğrulayacağı modeller arasında "senaryolar" var; bu model B bitmeden yok.
- **Ek koşul:** A'nın kendi giriş kapısı olan veri borcu da kapandı (K-50). Böylece iki okuyuşun ikisinde de C/D'nin kapısı aynı noktada açılır: A'nın bitti ölçütü, yani PC'de seviye kaydının yazıldığının kanıtı.
- **Kanıt:** en erken 30.10 akşam raporu (29.10 bayram).
- **Düzeltme:** kullanıcı başka bir belgeyi kastediyorsa bu karar değişir; o zamana kadar kod yazılmaz.

**C1.1 Kaynaklar** (ayrıntı docs/DATA_SOURCES.md):
- **USD/TRY:** TCMB gösterge kuru XML'i, `ForexBuying`.
  - d gününün kuru d bülteninden alınır (yaklaşık 15:30, kapanıştan önce). Bülten yoksa son bülten ileri taşınır.
  - İkinci kaynak Yahoo `USDTRY=X`. Fark %1'i aşarsa `/durum`'da veri notu çıkar; değer değiştirilmez.
  - EVDS anahtarı yalnız XML yolu kapanırsa gerekir.
- **TÜFE:** TÜİK bülteni, otomatik çekme yok (koşul teyit edilmedi). Her ay elle tek satır girilir, yayım tarihi ve kaynakla.
- **Faiz:** mevcut `data/cash/policy_rate.csv`.
- **Sektör:** Borsa İstanbul'un pay–endeks dosyası (`hisse_endeks_ds.csv`) kullanılmaz. Telif bildirimi bilginin yazılı izinsiz saklanmasını yasaklıyor (AUDIT D14).
  - Kalan yollar: Borsa İstanbul'dan yazılı izin, KAP şirket kartı (koşul teyit bekliyor) ya da Yahoo sektörü (farklı sınıflama, adıyla yazılır).
  - Seçim kullanıcı kararıdır. O zamana kadar sektör "bilinmiyor" olur. C'nin sektör kısmı bu karara, reel/USD/nakit ve rejim kısmı yalnız kapıya bağlıdır.
  - Sektör endeks fiyatları Yahoo'dan gelir (mevcut kaynak).

**C1.2 Reel getiri** = (1 + nominal) / (TÜFE_son / TÜFE_baş) − 1.
- Her ucun TÜFE'si o gün **bilinen** son değerdir. Bir değer yayım gününün ertesi gününden itibaren kullanılır; temel veri deposuyla aynı ve daha güvenli kural.
- Ay içi tahmin yok. Bu yüzden bir aydan kısa pencerede reel getiri nominale eşit ya da ona çok yakın çıkabilir. Çıktıda "TÜFE: son yayımlanan (AA.YYYY), tahmin değil" yazar.

**USD getiri** = (1 + nominal) × (kur_baş / kur_son) − 1.

**Nakde göre:** mevcut nakit hesabı (K-22 RESEARCH_PROGRAM birincil ölçütü değişmez; dört baz ek bilgidir).

**C1.3 Piyasa rejimi** (sabit; eşikler sonuçlara göre ayarlanmaz). Her gün yalnız o günün kapanışına kadarki veriyle hesaplanır:
- **Trend:** XU100 kapanışı 200 seanslık basit ortalamasının üstünde ya da altında.
- **Oynaklık:** XU100 günlük log getirilerinin 20 seanslık standart sapması. Bu değerin önceki 252 seans içindeki yüzdeliği bulunur; ≥ 80 ise "yüksek oynaklık".
- **Genişlik:** o gün BIST 100 üyesi olan (geçmiş üyelik) hisselerden kapanışı kendi EMA50'sinin üstünde olanların oranı. Tanım Talimat 1 Evre 4'ten alındı.
- **Etiket:**
  - "yüksek oynaklık": oynaklık yüzdeliği ≥ 80; diğerlerinden önce gelir.
  - "yükseliş": trend üstte ve genişlik ≥ %50.
  - "düşüş": trend altta ve genişlik < %50.
  - "karışık": diğer durumlar.
  - "bilinmiyor": herhangi bir girdi yok (200 seans geçmiş, 252 yüzdelik penceresi ya da 20'den az üye).
- **Kullanım:** rejim bir etikettir, sinyal değildir. `/tara`'da yalnız filtre olarak kullanılır. Araştırma raporundaki 63 seanslık rejim (`reliability.market_regime`, MODELS M19) ayrı kalır ve adı ayrı yazılır.

**C1.4 Sektör göreli gücü:**
- Sektör endeksinin 1, 5 ve 20 seanslık getirisi eksi XU100'ünki (puan).
- Hisse için: 20 seanslık getirisi eksi sektör endeksininki.
- Sektör endeksi fiyatı yoksa "bilinmiyor".

**C1.5 Veri yeri:** `data/macro/` (kaynaklı kamu verisi, kişisel değil): `usdtry.csv`, `cpi.csv`, `sectors.csv` (hisse, sektör, endeks kodu, kaynak, tarih). Tazelik `/durum`'da görünür. Bunların hepsi kapı açılınca yazılır.

**Tasarım dışı kalanlar:** D, E ve F'nin tasarımı kendi kapıları açılınca yazılır ("koşulu oluşmamış iş için boş iş üretilmez"). Tek istisna F1 envanteridir (docs/MODELS.md).

**K-50. Veri borcunun kapatılma biçimi (28.10.2026, Özellik Talimatı A'nın kapısı).**
- **Kurumsal işlemler:** her sıçrama kaynaklı bir kurumsal işlem satırıyla kapatıldı; oranı fiyattan tahmin eden `--apply-suggestions` kullanılmadı.
  - Kaynak tercih sırası: KAP metni (Actions `kap.yml` ile alınır), aracı kurum duyurusu, KAP'ı aktaran haber.
  - KAP metni olmayan satırlarda bu, notta yazılıdır. Fiyat kopukluğuyla tutarlılık ve ikinci kaynak doğrulaması şarttır.
- **Kurumsal işlem olmayan sıçramalar** için yeni `data/candle_exceptions.csv`, iki eylemle:
  - `drop`: ikinci kaynağın gösterdiği bozuk mum atılır. Uydurma bir fiyat konmaz; mum yok sayılır.
  - `real_move`: ikinci kaynağın gösterdiği gerçek hareket (ör. Yahoo'da eksik bir seansın üstünden iki tavan) sıçrama sayılmaz.
  - Kaynaksız satır okunmaz. İkinci kaynağın fiyatı depoya yazılmaz (K-21 aynen).
- **KPOWR rapor evreninden çıkarıldı.** Hiçbir kaynakta yok ve evren listesi zaten "teyit bekliyor" diyordu. Rapor bu hisse için hiçbir zaman veri üretmedi, yani rapor değişmez. K-36 evren kararı Kasım sonunda ayrıca verilecek.
- **KERVT kod değişikliği (BESLR)** üyelik eşlemesine eklendi.
- Bu değişikliklerle karne ve araştırmanın dışarıda bıraktığı hisse listesi boşalmalı. Kalan olursa adıyla yazılır, kapı kapalı kalır.

**K-49. Destek ve direnç seviyeleri: tasarım (yalnız tasarım; 28.10.2026, Özellik Talimatı A §1).** Kod, veri borcu kapısı açılınca yazılır: çözülmemiş sıçramalar, KPOWR ve KERVT. Talimatın andığı "Talimat 1 §2" belgesi depoda yok; kapının içeriği talimattaki parantezden alındı. Aşağıdaki her sabit sonuçlar görülmeden yazıldı ve sonuçlara bakılarak değiştirilmez. Yeni bir değer yeni bir yöntem sayılır.

**Girdi:** düzeltilmiş (kurumsal işlemleri uygulanmış) kapanmış günlük mumlar. Düzeltilmemiş sıçraması olan hisse için seviye hesaplanmaz ("veri sorunu", K-45). Bu yüzden kapı şart. Bakış penceresi 252 seans. ATR = ATR14 (Wilder).

**Yöntemler** (her seviye yöntem adıyla gösterilir):
1. **Salınım tepe/dip (`fraktal`, N = 5).**
   - t günü tepedir, eğer `yüksek[t] > max(yüksek[t−5..t−1])` ve `yüksek[t] ≥ max(yüksek[t+1..t+5])`. Dip simetrik, düşüklerle.
   - Tepe ancak t+5 kapandıktan sonra kesinleşir. O güne kadar hiçbir hesap onu görmez.
   - Kapanıştan kapanışa ±%9,5'i aşan günlerin (tavan/taban) tepe ve dipleri sayılmaz: fiyat orada serbest oluşmadı, kilitlendi.
2. **Kümeleme (`küme`).**
   - Tepe ve dipler fiyata göre sıralanır. Bir öncekine 0,5 ATR'den (hesap günündeki ATR) yakın olan aynı kümeye girer.
   - Seviye fiyatı = kümedeki tepe/diplerin ortalaması.
   - Dokunma sayısı = kümedeki tepe/dip sayısı. Son dokunma = en yeni tepe/dibin tarihi.
   - **Kırılma:** kapanış seviyenin öbür tarafına 0,5 ATR'den fazla geçerse bir kırılma sayılır. Fiyat tekrar geçmeden aynı yönde yeni kırılma sayılmaz.
3. **Klasik pivotlar (`pivot_gün`, `pivot_hafta`).** Önceki günün ve önceki tamamlanmış haftanın yüksek (Y), düşük (D) ve kapanışından (K):
   - P = (Y+D+K)/3
   - R1 = 2P−D, D1 = 2P−Y
   - R2 = P+(Y−D), D2 = P−(Y−D)
4. **Diğerleri:**
   - `52h_zirve`, `52h_dip`: 252 seans, gün içi yüksek/düşük.
   - `psikolojik`: fiyatın büyüklüğüne göre yuvarlak sayı. Adım = 10^⌊log10(fiyat)⌋ / 2: 270 TL'de 50 (250, 300); 27 TL'de 5; 2,7 TL'de 0,5. Yalnız fiyatın iki yanındaki en yakın ikisi.
   - `sma50`, `sma200`.
5. **Hacim yoğunluğu: uygulanmaz** (isteğe bağlıydı). Gün içi veri yok; günlük mumla yapılan "profil" yanıltıcı olur.

**Tür (rol değişimi):** her gün mevcut kapanışa göre belirlenir. Altındaki seviye destek, üstündeki direnç. Kırılan direnç bu yolla kendiliğinden desteğe döner. Kırılma sayısı seviyenin geçmişinde kalır.

**Güç puanı** (yalnız `küme` seviyeleri; diğer yöntemlerin puanı yok, "—"):
- güç = 100 × (1 − e^(−dokunma/2)) × e^(−yaş/252) × 0,5^kırılma
- yaş = son dokunmadan bu yana geçen seans
- Tam sayıya yuvarlanır.

**Uzaklık:** (seviye − kapanış) / ATR ve aynı fark yüzde olarak.

**Gösterim etiketi:** "teknik seviye, öneri değil". "Güçlü destek" gibi bir iddia yok. Anlamlılık ölçümü (§3.3) fark göstermezse her seviyenin yanında "tarihsel olarak rastgele seviyeden ayırt edilemedi" yazar.

**Anlamlılık ölçümü (tanımlayıcı, bütçe dışı):**
- Tarama döneminde (2023-08 – 30.10.2026, holdout yok), kapanış bir `küme` seviyesine 0,25 ATR'den yakın kapandığında bir "yaklaşma" sayılır.
- Sonraki 5 seansta fiyat seviyeden geldiği yöne 1 ATR uzaklaşırsa "dönüş", seviyenin öbür yanına 0,5 ATR geçerse "kırılma", ikisi de olmazsa "belirsiz".
- Aynı hisse ve günde, [52h dip, 52h zirve] aralığında düzgün rastgele seçilmiş aynı sayıda sahte seviyeyle karşılaştırılır (sabit tohum).
- Fark, gün bazlı blok bootstrap ile %95 aralıkla yazılır.

**Canlı kayıt:** her akşam rapordan sonra `logs/levels_log.csv`. Satır: tarih, hisse, yöntem, fiyat, tür, güç, dokunma. Yalnız ekleme. Sonuç bilinmeden yazılır.

**K-48. Temel veri kaynağı: KAP; otomatik çekme kullanım koşulu teyidine kadar kapalı. İş Yatırım'ın robots.txt bulgusu (28.10.2026, profesyonel filtreler Aşama 3).**

Kanıt: sayfalar 28.10.2026'da `sources.yml` ile arşivlendi (`research-results: sources/2026-10-28_18-17-26/`, SHA'larıyla).

**İş Yatırım:**
- `robots.txt` (004, 200) bütün botlara `Disallow: /_layouts/` diyor.
- Mali tablo uç noktasını kullanan topluluk paketleri de (isyatirimhisse, borsa-mcp) bizim ikinci fiyat kaynağımız da (`/_layouts/15/Isyatirim.Website/Common/Data.aspx/HisseTekil`) bu yolun altında.
- Kullanım koşulları sayfası bulunamadı (005, 006: 404).
- **Karar:** İş Yatırım temel veri için **seçilmedi**; yeni hiçbir otomatik kullanım eklenmez.
- **Mevcut kullanım (D13):** haftalık ve olay bazlı fiyat çapraz kontrolü düşük hacimli ve yalnız doğrulama amaçlı. Kullanıcının daha önce onayladığı bir güvenlik kontrolü olduğu için kendiliğinden kapatılmadı.
  - Kapatılırsa "veri doğruluğu" SLO'su ölçülemez hale gelir.
  - Karar kullanıcıda: kapat, ya da yazılı izin iste.

**KAP:**
- Yasal olarak kamuya açık bildirimler.
- Her bildirimin yayın zamanı ("Gönderim Tarihi") var: look-ahead önlemi için şart.
- Geçmiş 2018'den derin.
- Borsadan çıkmış şirketlerin bildirimleri de duruyor: survivorship riski düşük.
- TMS 29 (2023 sonu sonrası enflasyon düzeltmeli tablolar) bildirimde işaretli.
- Kullanım koşulları sayfası bu ortamdan bulunamadı (002, 003: 404). `robots.txt` otomatik isteğe "erişim problemi" sayfası döndürdü (001, 666).
- **Karar:** temel veri kaynağı KAP olacak. **Ama toplu otomatik çekme, kullanım koşulları teyit edilene kadar açılmaz.** Bu en güvenli yol.

**Şimdi kurulan:**
- `data/fundamentals.csv` deposu: her kalem yayın tarihiyle; yalnız ekleme; yedekte; şema denetimli; `/durum`'da "Temel veri" satırı.
- Veri girişi ağ kullanmadan, dosyadan içe aktarma ile: KAP'tan elle alınmış ya da lisanslı bir kaynaktan dışa aktarılmış satırlar.
- Karne ve tarama, bir kalemi yalnız yayın tarihinden **sonraki** seanstan itibaren görür.

**Ücretli sağlayıcılar** (Fintables, Matriks, lisanslı KAP dağıtıcıları) kullanıcı kararıdır; BENİM ADIMLARIM'a yazıldı.

**K-47. Teknik profesyonel şablonlar ve alanları (28.10.2026, profesyonel filtreler Aşama 2).** Dört şablon görevde verildiği gibi kodlandı ve sonuçlara bakılarak değiştirilmez: `minervini`, `zirveye_yakin`, `goreli_guc_ust`, `dusuk_oynaklik`. Belirsiz noktalarda seçilen yol:
- **52 hafta zirve/dip:** 252 seans, bugün dahil, gün içi en yüksek/en düşük. Eski `zirve_uzaklik` alanı kapanışla hesaplanıyor ve aynı kaldı.
- **Oranlar:** dil çarpma yazmadığı için "zirvenin %75'i" ve "dibin %30 üstü" `zirve_52h_oran` ve `dip_52h_oran` alanlarıyla yazıldı (kapanış / 52 hafta değeri × 100).
- **`egim(alan,n)`:** alanın n seanstaki yüzde değişimi. "sma200 en az 21 seanstır yükseliyor" görevdeki gibi `egim(sma200,21)>0` olarak yazıldı; 21 seanslık net artış demektir, her gün artış değil.
- **`goreli_guc_yuzdelik`:** `rs_puan`'ın evren içi sırası. `rs_puan` = 0,4×getiri(63) + 0,2×getiri(126) + 0,2×getiri(189) + 0,2×getiri(252), IBD/O'Neil "RS rating" yaklaşımı. IBD'nin tam formülü yayımlanmadığı için bu bir yaklaşımdır ve şablonun kaynağında yazılıdır.
- **6-1 ve 12-1 momentum:** kapanış[t−21] / kapanış[t−126 ya da t−252] − 1.
- **Üst ve alt dilimler:** "en üst %20" = sıra ≥ 80, "en düşük %20" = sıra ≤ 20; sıralar 0–100 yüzdeliktir.
- **Ortak sıra hesabı:** `fields.rank_last` (liste, `/tara_aciklama`) ve `fields.rank_panel` (karne, her gün o günkü üyeler). Eskiden yalnız `gg_sira` için yazılmış üç ayrı kod tek yere toplandı.
- **Etiketler:** her şablonun kaynağında yazar ve yıl, yanında RESEARCH_LOG'daki reddedilmiş türü yazar. Momentum ve 52 hafta zirvesi "Kesitsel momentum", düşük oynaklık "Düşük oynaklık (H1)", Minervini "Tek hissede trend" türündedir. Hiçbiri araştırma programına aday değildir.

**K-46. "Rapor ne zaman gitmeliydi" tek fonksiyon; yavaş makine CI işi (28.10.2026, D11 ve D12).**
- `core.market.calendar.report_due_day(now)` bir seans gününü 18:30 + 1:15 = 19:45'ten itibaren "beklenen" sayar. Yarım günler de dahildir: mum 13:15'te kesinleşir ama rapor yine 18:30'da çalışır. Tatil ve hafta sonu hiçbir şey beklemez.
- Bu fonksiyonu kullananlar: `/durum` rapor ve fiyat kontrolleri, canlı ölçüm denetimi ("kaydı olmayan seans"), SLO penceresi.
- Rapor çalışmasının kendi içindeki kontroller (`daily` içinde "bayat veri" ve tazelik) mumun kesinleştiği saati kullanmaya devam eder, çünkü 18:30'da mum zaten kesindir.
- SLO'nun "zamanında" eşiği (19:00) ayrı bir ölçüttür ve değişmedi.
- **Tolerans:** 1:15 eski değer olarak korundu. Normal günde de 18:00 ile 19:45 arasında alarm yok; 19:45'te gönderim yoksa KRİTİK.
- **Karne sırası:** karnenin mesajı her zaman listeden sonra gider. Hesaplama beklemez, yalnız gönderim bekler. Liste adımı hata verirse olay yine kurulur ve karne asılı kalmaz.
- **Yavaş makine CI işi:** testler tek çekirdekte, aynı çekirdeği meşgul eden bir döngüyle ve tohumlu iki rastgele sırayla çalışır (`QB_SHUFFLE_SEED`, conftest). Yeni paket eklenmedi.
- CI'ın bir işi kırmızıysa güncelleyici o sürümü kurmaz. Yanlış alarmla bir sürüm kaçabilir; bu, kırık bir sürümü kurmaktan daha güvenli.
- Zamana bağlı testler tarandı:
  - `test_runs` eşzamanlı kilit testi `sleep(0.2)` yerine olayla çalışıyor.
  - Hız testi (`test_screen_engine`, < 5 sn) artık duvar saatini değil işlemin CPU süresini ölçüyor. Yerel provada meşgul tek çekirdekte duvar saati 6 sn tuttu; kod yavaşlamadan test kırılıyordu. Ölçüt aynı kaldı, yalnız doğru şey ölçülüyor.

**K-45. Eleme filtreleri: tanımlar ve belirsiz noktalarda seçilen en güvenli yol (28.10.2026, profesyonel filtreler Aşama 1).**
Dört filtre her /tara sonucuna varsayılan olarak uygulanır ve tek tek kapatılabilir. Elenen her hisse nedeniyle yazılır. Belirsiz noktalardaki seçimler:
- **Likidite:** önceki 20 tam seans, bugün hariç (talimat).
  - Eski `likidite=` seçeneği aynı tabanın adı olarak kalır. Varsayılan 10'dan 15 mn TL'ye çıktı.
  - Canlı ölçüm 28.10'da başladı ve 30 olgun örnek yok; eski ve yeni tabanın karışması önemsiz.
  - Sıfır hacimli gün 0 TL sayılır, yani tabanı düşürür. Ayrıca "veri sorunu" eler (D3).
- **Kurumsal işlem:** yalnız kayıtlı işlemler sayılır: `corporate_actions.csv`'de bedelli (`rights`), bedelsiz (`bonus`) ve bölünme (`split`).
  - `factor` satırları veri düzeltmesidir, kurumsal işlem değildir.
  - Kaydı olmayan hisse için durum "bilinmiyor"dur ve elenmez (talimat). KAP'tan otomatik çekip kayıt saymak yok (K-24).
  - Halka arz = ilk mumu fiyat deposunun başlangıcından 5 seanstan fazla sonra olan hisse. Deponun başlangıcından beri işlem gören hissenin halka arz tarihi bilinmez.
- **Aşırı hareket:** tavan/taban, ±%9,5'i aşan kapanıştan kapanışa değişimdir.
  - ATR sırası taranan listenin içindedir. 20'den az hisselik listede bu kural uygulanmaz: izleme listesindeki 3 hissenin en oynağını elemek anlamsız olurdu.
- **Veri sorunu:**
  - Düzeltilmemiş sıçrama penceresi 252 seanstır, çünkü 52 haftalık alanlar sıçramanın iki yanından kurulur (D2). Karne zaten bu hisseleri bütünüyle dışarıda bırakıyor (D1).
  - "Düzeltme onayı bekleyen" için ayrı bir liste yok: fiyat düzeltmeleri kapalı ve onay dosyası boş. Onay bekleyen durum, çözülmemiş sıçrama ve ikinci kaynak farkıyla aynıdır.
- **Karne:** aynı elemeler her gün o günün verisiyle uygulanır (geleceği görme yok; test). Önbellek `CARD_FORMAT=4` ile yenilenir.
- Elemeler hisse seçmez; "güvenilir" ya da "temiz" etiketi yoktur.

**K-44. Görevin beş örnek şablonu eklendi, her şablon reddedilmiş türünü gösteriyor (28.10.2026, /tara Aşama 5).** `trend_takibi`, `asiri_satim`, `kirilim`, `sikisma` ve `goreli_guc` görevde yazıldığı gibi kodlandı.
- Görevdeki "fiyat > ema200" `kapanis>ema200` olarak yazıldı.
- "Son 20 günün en yükseği" bugün hariç alındı (`yuksek_20g`). Bugün dahil edilirse kapanış ondan büyük olamaz.
- "6 ayın en düşük %10'u" 126 seanslık yüzdelik sıradır (`bb_genislik_yuzdelik<10`).

Her şablonun yanında RESEARCH_LOG'daki "Reddedilen fikir türleri" tablosundan türü yazar: "bu tür 27.10.2026'da test edildi, XU100'ü geçmedi". Eşleme:
- **Teknik sinyal:** RSI ve hacim koşulları.
- **Tek hissede trend/kırılım:** EMA dizilimi, kırılım ve sıkışma (dryup_breakout'un akrabası).
- **Kesitsel momentum:** göreli güç sırası.

Test, her türün tabloda adıyla durduğunu denetler. Şablonlar yine aday kural değildir.

**K-43. /tara_sanal: ayrı, ölçüm amaçlı sanal kitap; varsayılan kapalı (28.10.2026, /tara Aşama 4d).**
- Kurallar görevde yazıldığı gibidir ve sonuçlara bakılarak değiştirilmez:
  - eşit ağırlık, en çok 5 pozisyon, 20 seans tutma;
  - stop = giriş − 2 × sinyal günündeki ATR14;
  - sinyal kapanışta, giriş ertesi açılışta, alfabetik sırayla;
  - maliyet her yönde %0,15.
- Kriter açıldığı anda dondurulur. Kayıtlı tarama sonradan değişse de kitap eski kriterle sürer; değişiklik için kapatılıp yeniden açılır ve bu yeni bir başlangıç olur.
- Kitap hiçbir yere yazılmaz. Her `/performans`'ta açılış tarihinden bugüne, yalnız o güne kadarki fiyatlarla yeniden hesaplanır.
- Neden: kişisel `/paper` emirlerine (`data/paper_orders.csv`) ve deftere dokunmamak (test kaynak kodu da denetler), ve fiyat düzeltmesinde kitabın kendiliğinden düzelmesi.
- `data/screen_virtual.csv` yalnız aç/kapat satırlarını tutar: kişisel, yalnız ekleme, yedekte, şeması denetlenir.
- En çok 3 kitap açık olabilir. 30 kapanmış işlemden önce "veri birikiyor" yazılır.
- `/performans`'ta "SANAL, yalnız ölçüm" etiketiyle, kişisel sanal hesaptan ayrı gösterilir.

**K-42. /tara aboneliği raporun arkasından, yalnız değişiklik (28.10.2026, /tara Aşama 4b).**
- `/tara_abone AD` kayıtlı bir taramayı ya da hazır bir şablonu izler. 18:30 raporu gönderildikten hemen sonra çalışır (`daily._screen_subscriptions`).
- Rapor gitmeyen gün (tatil, yeni mum yok, ikinci çalıştırma) abonelik de çalışmaz. Tatil takvimi böylece aynen izlenir.
- Yalnız giren ve çıkan hisseler gönderilir; değişiklik yoksa mesaj yok. İlk çalıştırma listenin tamamını "ilk liste" olarak gönderir. Kriter değişirse liste yeniden başlar. Aynı veri günü ikinci kez çalışmaz.
- En fazla 5 abonelik. Kayıtlı bir tarama silinirse aboneliği de biter.
- `data/screen_subscriptions.csv` kişisel dosya: yalnız ekleme (abone/iptal satırları), yedekte, `/durum` okur ve şemasını denetler, git'e girmez. Son listeler türetilmiş durumdur: `logs/screen_subscriptions_state.json`, mesajlar gittikten sonra yazılır.
- Bir taramanın hatası diğerlerini ve raporu durdurmaz.
- Abonelik çalışmaları canlı ölçüme yazılmaz. Aynı kriter her gün otomatik kaydedilirse `/tara` kayıtlarıyla çift sayılırdı. Ölçüm `/tara` ve sonraki `/tara_sanal` ile yapılır.

**K-41. Kayıtlı taramalar CSV'de kalıyor; silme = boş satır (28.10.2026, /tara Aşama 4).** Görev "data/screens.json" diyordu. JSON'a geçilmedi, çünkü:
- Bir JSON dosyası her kayıtta baştan yazılır. Kişisel kayıtlarda "silme/üzerine yazma yok" kuralı var; mevcut `data/screens.csv` yalnız eklemeli çalışıyor.
- Dosya zaten yedekte, `/durum` sonuna kadar okuyor, şema denetimi var ve güncellemede korunuyor (güncelleyici `data/`'ya dokunmuyor).
- Geçiş olmayınca şema değişikliği de yok: geçiş testi, yedek ve geri dönüş gerekmiyor.

`/tara_sil AD` aynı ada **boş koşullu bir satır** ekler; önceki satırlar değişmez. `load_saved` boş koşullu adı yok sayar. Silinen taramalar 20'lik sınıra sayılmaz; ad yeniden kullanılabilir. Geri dönüş yolu: eski bir sürüm boş koşulu yine okur, yalnız o adı çalıştırınca "koşul yok" der. `/tara_liste` kayıtları listeler.

**K-40. Temel veri: seçenekler (yalnız tasarım, kod yok; 28.10.2026, şablon görevi Aşama D).** Kullanıcının taramalarında piyasa değeri, F/S, gelir artışı, özsermaye kârlılığı, borç/öz kaynak geçiyor. **Uygulama için ayrı karar gerekir.**

Seçenekler:
- **(A) KAP finansal raporları.** Resmi kaynak. Raporlar XBRL tabanlı. Artısı: kapanan ve endeksten çıkan şirketler de var (survivorship riski düşük), her raporun yayım tarihi belli. Eksisi: belgelenmiş açık bir API bulunamadı; KAP'a bu ortamdan erişilemiyor, yalnız GitHub Actions'tan (`kap.py` gibi). XBRL/taksonomi ayrıştırması emek ister. Kullanım koşulları okunmalı.
- **(B) İş Yatırım mali tablo uç noktası.** Topluluk paketleri (isyatirimhisse, borsa-mcp) kullanıyor; tek istekte üç tablo, sanayi (XI_29) ve banka (UFRS) şablonları. Artısı: kolay, çeyreklik, fiyatlarda zaten ikinci kaynağımız. Eksisi: resmi değil, değişebilir, kullanım koşulları belirsiz, geçmiş derinliği ve kapanmış şirketler doğrulanmalı.
- **(C) Yahoo (yfinance).** Piyasa değeri ve beta yalnız bugünün anlık değeri; tablolar birkaç yıl. Geçmiş karnede kullanılırsa geleceği görme riski taşır; en çok canlı filtre için.
- **(D) Ücretli sağlayıcılar** (lisanslı KAP veri dağıtıcıları, Fintables, Matriks vb.). Ödeme gerektirir; BENİM ADIMLARIM'a girer, kullanıcı kararı.
- **(E) Kendimiz hesaplamak.** Beta fiyattan hesaplanıyor, zaten var (`beta`). Piyasa değeri = ödenmiş sermaye (KAP sermaye bildirimleri) × fiyat; sermaye geçmişi KAP'tan kurulabilir.

Her seçenekte zorunlu kurallar:
- **Zamanlama:** bir tablo ancak KAP'taki **yayım tarihinden** sonra bilinir. Dönem sonu tarihi kullanılırsa geleceği görmek olur.
- **Enflasyon muhasebesi:** TMS 29 (2023'ten beri) büyüme oranlarını önceki dönemlerle karşılaştırılamaz kılar. Düzeltilmiş ve düzeltilmemiş tablolar ayrı tutulmalı.
- **Kapsam:** endeksten çıkmış ya da kapanmış şirketler de kapsanmalı.
- **Araştırma kuralları:** holdout (02.11.2026 sonrası) ve araştırma bütçesi temel veri için de aynen geçerli; temel verili bir kural ancak ön kayıtla denenir.

**Öneri (karar değil):** önce (E) ile piyasa değeri. İçinde ödeme ve belirsiz lisans yok, KAP sermaye bildirimleri zaten okunuyor. Tablolar için (A) asıl kaynak, (B) çapraz kontrol. Bu sırayla bir keşif (`kap.yml` gibi bir deneme iş akışı) ayrı bir görev olarak verilirse yapılır.

Kaynaklar: [isyatirimhisse](https://gittrend.io/repo/urazakgul/isyatirimhisse), [borsa-mcp İş Yatırım sağlayıcısı](https://glama.ai/mcp/servers/@saidsurucu/borsa-mcp/blob/728c8332f33398b82fe218e3607af09513a486ed/providers/isyatirim_provider.py), [XBRL.org: Türkiye'nin XBRL tabanlı açıklama sistemi](https://www.xbrl.org/news/turkey-launches-xbrl-based-public-disclosure-system/), [pykap](https://github.com/cemsinano/pykap).

**K-39. Karne: gün ortalaması, 20 seanslık blok, "tüm hisseler" karşılaştırması, maliyet iki türlü (28.10.2026, şablon görevi Aşama C).** (1) Güven aralığı artık gün ortalamasıyla hesaplanıyor: önce her giriş gününün olay ortalaması alınır, sonra bu seri 20 seanslık dairesel bloklarla bootstrap edilir (2000 örnek, sabit tohum). Böylece çok olaylı günler aralığı tek başına belirleyemez. Etiket bu aralığa bakar. Olay ortalaması ve medyan da yazılır. K-35'teki 21 tarihlik olay bloğunun yerini aldı. (2) "Tüm hisseler" satırı: aynı dönem, aynı evren (o günkü BIST 100), aynı likidite tabanı ve aynı maliyetle koşulsuz gün ortalaması; koşulun bundan farkı da yazılır. Kullanıcının keşif testindeki karşılaştırma satırıyla aynı fikir. (3) Olay ortalaması maliyet dahil ve hariç yan yana. Kullanıcının PC sayıları maliyet hariçti; karşılaştırma yapılabilsin diye. (4) Önbellekteki eski biçim karneler yeni alanlar olmadan görünmesin diye veri sürümüne karne biçim numarası (`CARD_FORMAT`) eklendi; biçim değişince karneler yeniden hesaplanır.

**K-38. Hazır şablonlar kodda sabit, kullanıcı kayıtlarından ayrı (28.10.2026, şablon görevi Aşama B).** Altı şablon görevde verildiği gibi yazıldı (`core/screen/templates.py`), sonuçlara bakılarak değiştirilmez. Adlarında övgü sözcüğü yok: dosya adındaki "Şampiyonları" kullanılmadı, "Harekete Hazır EMA" taraması "Düşeni Kıran" ile aynı dizilim olduğundan ayrı şablon olmadı. Kayıtlı bir tarama şablon adını alamaz (`save_text` reddeder). Şablon karneleri bot açılışında ayrı bir iş parçacığında ısıtılır; liste yalnız önbelleği okur (`card.peek`), hiçbir zaman beklemez. Haftalık araştırma bütün şablon karnelerini yazar (gerçek veride karşılaştırma için). Kullanıcının PC'deki keşif sonuçları (maliyet hariç) RESEARCH_LOG'a not olarak yazıldı; şablonlar RESEARCH_PROGRAM'a aday kural olarak girmez (`test_screen_templates` denetler).

**K-37. TradingView adlarıyla alanlar; ema/sma dönemleri sınırlı; 400 karakter (28.10.2026, şablon görevi Aşama A).** Görev `core/analytics/screen.py`'yi anıyordu; motor v0.76.0'dan beri `core/screen/`'de. Aşama A'nın çoğu (kesişim, pencere, aralık, adx, cci, stokastik, 15 koşul) orada zaten vardı; yalnız eksikler eklendi. Yeni alanlar TradingView'daki adlarıyla: `goreli_hacim` (önceki 10 seans; mevcut 20 günlük `hacim_oran` ayrı kalır, ikisi ayrı belgelenir), `momentum10`, `vwma20`, `ortalama_hacim_30g` (adet; `ort_hacim(n)` milyon adet), `likidite` (TL; `likidite=` seçeneği milyon TL), `degisim_1h/1a/3a` (5/21/63 seans), `zirve_1a` (bugün dahil 21 seans; TradingView "Yüksek, 1A"; `yuksek_20g` bugünü dışarıda bırakır). Hepsi kütüphaneyle ya da elle hesaplanmış örnekle birebir eşit (`test_screen_tv_fields`). `ema(n)`/`sma(n)` için n ∈ {5,10,20,40,50,100,200}; dışındaki değerde geçerli değerleri sayan Türkçe hata. Girdi sınırı 400 karakter.

**K-36. /tara'nın varsayılan evreni bugünkü resmi BIST 100 (28.10.2026, PC'deki gerçek veri bulgusu).** Kullanıcının v0.75.0 denemesi gösterdi: çıktı "BIST 100" diyordu ama tarama `data/universe.csv`'yi kullanıyordu. Bu liste 118 hisse (kaynak btcturk-2026-07); 32'si bugün BIST 100'de değil (ör. ADESE, 2022-04-01'de çıktı), bugünkü 14 üye ise listede yok (HALKB, VAKBN, ZOREN…). Karar: (1) `evren=bist100` artık bugünkü resmi üyeliği alır (`bist100_stable.csv` + değişiklikler, karnenin de kaynağı; 100 hisse). Eski liste `evren=quantbist` seçeneğidir ve etiketinde adı ve sayısı yazar. (2) Günlük fiyat güncellemesine bugünkü BIST 100 üyeleri eklendi; aksi halde 14 üye "veri eksik" görünürdü. (3) Günlük raporun, katılım oranının ve canlı ölçümün evreni **şimdilik değişmedi**: ölçüm sürerken evreni değiştirmek ölçümü bozar. Bu ayrı bir karar olarak açık (ROADMAP). (4) ATR uyarıları: son 14 seansta ±%10 limitini aşan bir kapanış hareketi (veri ya da kurumsal işlem) ya da %30'dan büyük bir fiyat değişimi (ATR başka bir fiyat düzeyinde oluşmuş) satırda ⚠️ ile yazılır. ANELE'nin %45'lik ATR'si ikinci durumdur: 19–23.10 beş taban, 26–27.10 iki tavan; iki kaynak birebir aynı (veri doğru, düzeltme yok).

**K-35. /tara Aşama 3: dürüst karne (28.10.2026).**
(1) Giriş ertesi seansın açılışıdır. Maliyet araştırmayla aynıdır: her yönde %0,10 + %0,05, gidiş-dönüş %0,30. Fazla getiri XU100'ün aynı seanslarına göre ölçülür.
(2) Bağımsız olay sayısı: bir hissenin sinyalleri içinde, son sayılandan en az h seans sonra gelen ilk sinyal yeni bir olaydır. Basit ve tekrar üretilebilir bir sayımdır.
(3) Güven aralığı: dairesel blok bootstrap. Bloklar 21 giriş tarihinden oluşur; aynı tarihin olayları birlikte taşınır, çünkü aynı gün aynı piyasayı yaşarlar. 2000 örnek, sabit tohum (aynı kriter her seferinde aynı aralığı verir). Araştırmanın `bootstrap_excess` fonksiyonu günlük seri için yıllıklandırılmıştır; olaylara uymadığı için aynı yöntem burada olaylar için yazıldı.
(4) Etiketler hiçbir zaman "başarılı" demez. Aralık sıfırın üstündeyse bile "çoklu deneme nedeniyle şans olabilir, kanıt değildir" yazar. Tamamen altında olan durum için de bir etiket var ("XU100'ün gerisinde; kanıt değildir").
(5) Deneme sayacı: "bu oturumda N. deneme" (bot açıldığından beri bu sohbette denenen farklı kriter sayısı) ve "bugüne kadar M farklı kriter" (`logs/screen_trials.csv`; yalnız kriter metni, kişisel kayıt değil).
(6) Önbellek anahtarı kriter metni + veri sürümüdür. Veri sürümü, tarama dönemi sonu ile `corporate_actions.csv`, `price_fix_approvals.csv` ve BIST 100 üyelik dosyalarının özetidir. Önbellek bellekte ve `logs/screen_cards.json`'da tutulur.
(7) Bot listeyi karne için en çok 60 saniye bekletir. Karne daha uzun sürerse arka planda tamamlanır ve ayrı mesajla gelir.
(8) Yan bulgu: bot üzerinden giden testler gerçek `data/signal_log.csv` dosyasını oluşturdu; yazma koruması yakaladı. Dosyada yalnız test satırları vardı ve silindi. Artık conftest her testte `signals_log`'u geçici klasöre yönlendiriyor.

**K-34. /tara Aşama 2: kullanıcının kendi taramaları kabul ölçütü; koşul sınırı 15 (28.10.2026).** Kullanıcı dört TradingView taramasının ekran görüntüsünü "bunlar sana ölçüt olsun" diye verdi. Her birinin fiyat tabanlı koşulları `/tara`'da yazılabilir olmalı (`tests/test_screen_user_screens.py`). (1) "Düşeni Kıran" 14 fiyat koşulu içeriyor; paketteki 10 sınırıyla yazılamazdı. Kullanıcının daha yeni talimatı (kendi taraması) esas alındı: sınır 15, karakter sınırı 300 aynen. (2) Eklenen alanlar: `cci(n)`, `vwma(n)`, `mom(n)`, `beta` (252 seans, XU100), `getiri(n)`, `ort_hacim(n)` (milyon adet), `hacim_degisim`, `hacim_oran(n)`. `hacim_oran(20)`, puanın kendi fonksiyonundan gelir (`volume_ratio_series` pencere aldı, varsayılan 20 değişmedi). (3) Sistemde verisi olmayanlar (piyasa değeri, FSO, borsa pazarı) taklit edilmez; HANDBOOK §8 tablosunda yazılır. "HO derecelendirmesi: Güçlü al" bir al/sat etiketidir, eklenmez (CHARTER §9). (4) Sonuç boşsa koşul hunisi gösterilir: her koşul tek başına ve öncekilerle birlikte kaç hisse bırakıyor, en çok eleyen hangisi. TradingView yalnız "filtreleri azaltın" diyor. (5) "Kaydet" düğmesi ad soramadığı için kopyalanacak hazır `/tara_kaydet AD …` satırını verir; kendiliğinden ad uydurulmaz. Son tarama sohbet başına bellekte tutulur (`/tara_devam`, düğmeler); yeniden başlatmada unutulur. Düğmeler yalnız izinli sohbete cevap verir. (6) Mantık değerlendirmesi numpy dizilerinde üç değerli (Kleene) yapılır; eksik veri hiçbir zaman "sağlandı" sayılmaz, "değil" de bunu değiştirmez. Hız testi ölçüm sırasında kapsam izleyicisini durdurur (kapsam izi kodu ~2× yavaşlatır); sınır gerçek hızda 5 saniye.

**K-33. /tara motoru (Aşama 1, 28.10.2026): canlı analizle aynı hesap, kendi ayrıştırıcı, isimle eleme.** (1) `score_frame`'de olan alanlar (ema20, ema50, rsi, macd, hacim_oran, atr_yuzde) doğrudan ondan alınır; diğerleri aynı kütüphaneden (`ta`) gelir. ATR ve ADX için kütüphanenin satır satır `.iloc` döngüsü 5 yıllık veride taramayı 5 saniyenin üstüne çıkarıyordu. Aynı işlemleri aynı sırayla numpy dizisinde yapan sürümler yazıldı; sonuçlar kütüphaneyle bit bit aynıdır (`FastAtrTest`, `FastAdxTest`). `score_frame` de hızlı ATR'yi kullanır; günlük puan değişmez. (2) Ayrıştırıcı özyinelemeli inişle kendi yazıldı; eval/exec yok. İzin verilen karakter kümesi dışındaki her şey konumuyla reddedilir. (3) "Son 20 günün en yükseği" bugünü dışarıda bırakır; aksi halde "kapanış > son 20 günün en yükseği" hiç sağlanamazdı. 52 hafta = 252 seans, kapanışla. (4) "Düzeltme bekleyen" = ikinci kaynakta farkı olan hisse (`crosscheck/latest.json`, saatte bir okunur). Bu hisseler, son kapanışı eski olanlar ve likidite tabanının altındakiler adlarıyla yazılır. (5) Likidite tabanı 20 günlük ortalama işlem hacmidir (milyon TL, varsayılan 10). Taban, `gg_sira` hesaplandıktan sonra uygulanır; sıra taranan bütün listede ölçülür. (6) BIST 30 listesi sistemde yok; kaynaksız liste yazılmaz. `evren=bist30` kaynaklı bir `data/bist30.csv` eklenene kadar açık bir mesaj verir (ROADMAP'te açık iş). (7) Sıralama: `goreli_guc` = 20 seanslık göreli getiri ve `hacim` = hacim oranı büyükten küçüğe; `rsi` küçükten büyüğe. Hiçbiri "en iyi" anlamına gelmez. (8) Kriter metni evreni ve likiditeyi içerir, sıralamayı içermez. Canlı ölçüm kriter metni ve 8 haneli özetiyle kaydedilir.

**K-32. /tara bir filtredir; karnesi geçmişin özetidir, kanıt değildir (28.10.2026, kullanıcı isteği).** Kullanıcı kendi gösterge koşullarıyla BIST 100'ü süzer. Dil: "al/sat/öneri/en iyi" yok; sıralama alfabetik ya da göreli güce göre; her listede "Filtre sonucudur, yatırım önerisi değildir." Karne: aynı koşullar 2023-08-01 – 30.10.2026, o günkü BIST 100 üyeleri, ertesi açılıştan 5/20 seans sonra XU100'e göre fazla getiri; ortalama, isabet, örnek sayısı; 30'dan az örnekte "yetersiz örnek". Holdout iki yerde kapalı: `load_frames` keser, karne de kendi içinde 30.10.2026'da keser (`test_screen.HistoryCardTest`, kesim kaldırılınca test kırmızı). Anlamlılık testi yok ve "başarılı" denmez: koşullar serbestçe denenebildiği için araştırma bütçesi (K-22) dışında kalır; bir koşul araştırılacaksa ön kayıtla bir döngüye girer. Göstergeler teknik puanla aynı pencereler (RSI 14, EMA 20/50, MACD 12/26/9, ATR 14). Eşleşmeler canlı ölçüme "tara" kaynağıyla, kriter metniyle yazılır; aynı hisse aynı gün iki kriterde ayrı sayılır.

**K-31. K-23 sunucu ölçütü koda döküldü; yorum kararları da veri görülmeden (28.10.2026).** Haftalar: 02.11 00:00–09.11 00:00 ve 09.11 00:00–13.11 18:00 (13.11 18:30 raporu kararı taşır). (a) "kaybın çoğu PC'den" = PC kaynaklı boşluklar toplam kesintinin yarısından fazla. PC kaynaklı: aynı bot sürecinin kalp atışları arasındaki boşluk (süreç donmuş: uyku/askı) ya da 20 dakikadan uzun her boşluk (PC kapalıydı; botun kendi yeniden başlatmaları 3×5 dakikada biter). İkinci kısım öz-denetim 4'te eklendi: ilk kodda kapanan PC sayılmıyordu, K-23 metni "kapalı/uykuda" diyor. (b) kaçan rapor PC'den = o gün hiç çalışma yok ya da görev 18:45'ten sonra başlamış (PC kapalıydı); zamanında başlayıp Yahoo/Telegram yüzünden kaçan sayılmaz. (c) Healthchecks okunmaz; 20 dakikadan uzun boşluk "bot DOWN" sayılır (Healthchecks ve `/durum` eşiği). Pencere bitmeden hesap yalnız "ara durum" der, "KARAR" demez.

**K-30. Sapma nedenleri tahminle değil sınamayla yazılır (28.10.2026).** Bir görünümün canlı sonucu geçmiş referansın dışına düşünce `/performans` dört nedeni kendisi sınar. Kural: bir neden, onu çıkarınca referans canlı %95 aralığa geri giriyorsa "neden" sayılır; girmiyorsa "sürüyor" yazılır. Sınananlar: en etkili 3 hisse, en uç gün, piyasa koşulu (aynı süredeki XU100 getirisi, yalnız bilgi), ölçülen hisselerin kurumsal işlemleri. Eşik ve sayı (3 hisse, 1 gün) sonuç görülmeden seçildi; değiştirilmez. Alternatif (Kasım sonunda elle inceleme) sonuca bakıp neden aramak olurdu.

**K-29. Güncelleyici depoya alındı; yalnız CI'ı yeşil commit'i kurar ve her sonucu Telegram'a yazar (28.10.2026).** PC'deki `guncelle.py` dalın son halini indiriyordu (CI'a bakmadan), Telegram'a hiçbir şey yazmıyordu (07:40 görevi sessiz kalırdı) ve depoda olmadığı için yedeksiz, testsizdi (SPOF ⚠️). Artık `scripts/guncelle.py`: GitHub API'den dalın son başarılı CI çalışmasının commit'i alınır; sürüm ve zip **o commit'ten** indirilir (arada gelen commit karışamaz); kurulu sürümden yeni değilse hiçbir şey yapılmaz (geri sürüm kurulmaz). Kırmızı ya da süren CI kurulmaz; daha eski yeşil bir commit kurulu sürümden yeniyse o kurulur. "Yeni sürüm yok" dışındaki her sonuç `bildir.py` ile Telegram'a gider. Kurulum kapıları değişmedi. Testler Windows gerektirmeyen kararları sınar (`test_guncelle`). Eski kopya `C:\Projeler\QuantBIST_otomasyon\guncelle.py` silinmez (kullanıcı dosyası); görev depodaki kopyayı çalıştırır.

**K-28. Hipotez onayı Claude'da; a4 iki hipotezle ön kayıtlı (28.10.2026).** Kullanıcı: "ben onay kısmını sana bırakıyorum". Onay yetkisi kuralları gevşetmez: ön kayıt testten önce commit'lenir ve değiştirilmez, bütçe (döngüde ≤3, 6 ayda bir) ve ileri holdout aynen. a4: H4 eşit ağırlıklı BIST 100, H5 düşük işlem hacmi (likidite primi), %97,5 GA; H5'e ek kapı: iki kat maliyetle de geçmeli. Reddedilen türlerin türevleri ve verisi olmayan fikirler (temel analiz, temettü, bedelsiz olayı: olay listesi eksik) alınmadı. Bütçe gereği tarama 27.04.2027'den önce çalışmaz; kod tarih kapısıyla zorlar. Üçüncü hak kullanılmadı: az hipotez, küçük Bonferroni cezası.

**K-27. Yeni sürüm her sabah 07:40'ta kendiliğinden kurulur ("QuantBIST Guncelle" görevi, 28.10.2026).** 28.10'da elle çalıştırılan `guncelle.py` PC'nin v0.59.0'da kaldığını gösterdi: v0.60–v0.65 hiç kurulmamıştı, çünkü güncelleme için zamanlanmış görev yoktu (yalnız bot ve rapor görevleri vardı). 07:40 seçildi: seans öncesi, 18:30 raporuyla çakışmaz, bir sorun akşamdan önce görülür. `-StartWhenAvailable` ile PC kapalıysa açılınca çalışır. Kurulum kapıları (yedek, deneme kopyasında ruff+pytest, bot ayakta değilse eski sürüme dönüş) aynen geçerli; paket kilidi değişirse durur ve sorar. S3'ün "30 gün müdahalesiz" sayacı bu görevle 28.10'dan başlar.

**K-26. Kapanış alarmı yalnız akşam raporunda, gün sonu fiyatıyla (28.10.2026).** Gün içi fiyat için sürekli çalışan bir izleyici ve canlı veri gerekir; Yahoo gecikmeli ve sistem gün sonu verisine kurulu. Alarm, o seansın işlem gördüğü (düzeltilmemiş) kapanışla karşılaştırılır; kullanıcının ekranda gördüğü fiyat budur. Dosya (`data/price_alarms.csv`) defter gibi yalnız ekleme: kurma, silme ve tetiklenme yeni satır; bir alarmın son satırı durumunu belirler. Tetiklenme rapor Telegram'a gittikten **sonra** yazılır: gönderim başarısızsa alarm kaybolmaz, ertesi akşam yine söylenir. Alarm kurulan hisse evren dışındaysa da fiyatı güncellenir. Bir kez bildirilir, sonra kapanır; tekrar isteyen yeniden kurar. Alarm satırı "al/sat önerisi değildir" der.

**K-25. Cuma grafiği metin olarak (▁▂▃▅▇), resim değil (28.10.2026).** Kurulu tek grafik paketi plotly; PNG için ek paket (kaleido) gerekir, Telegram'a fotoğraf göndermek de ayrı bir yol ister. Metin grafiği aynı mesajda gider, bağımlılık ve güvenlik taraması yükü getirmez, testlenir. Her çizgi kendi aralığına ölçeklenir; büyüklüğü yanındaki yüzde söyler. Gerçek grafik gerekirse web paneli (README) ile yapılır.

**K-24. KAP takibi: duyuru gelir, hiçbir şey kendiliğinden uygulanmaz (27.10.2026).** KAP'ın resmî API'si yok; sitenin kendi kullandığı uç noktalar (`disclosure/members/byCriteria`) GitHub'dan çalışıyor (deneme, research-results `kap/probe_*`). Konu filtresi şirket konularını vermediği için bütün özel durum açıklamaları alınıp konu adıyla süzülür: "Sermaye Artırımı - Azaltımı…" (bedelsiz/bedelli/bölünme) ve "Kar Payı Dağıtım…" (temettü). Sermaye işlemi, hissenin `corporate_actions.csv`'de duyurudan 30 gün önce ile 180 gün sonra arasında bir satırı yoksa "kayıtta yok, KAP'ta doğrula" diye listelenir; temettü yalnız bilgi (fiyatı Yahoo düzeltir). Satırı yine bir insan, kaynağıyla ekler: oran ve hak kullanım günü duyurunun metninden okunmalı, otomatik çıkarmak hatalı düzeltme riski taşır (bütünlük). KAP biçimi değişirse `--probe` ham cevabı gösterir.

**K-23. Sunucu kararının ölçütü, veri görülmeden önce (27.10.2026).** Ölçüm penceresi 02.11–13.11 (iki tam hafta); karar 14.11 dönem değerlendirmesinde. **Sunucu önerilir** (kiralama BENİM ADIMLARIM'a) eğer iki haftanın herhangi birinde: (a) "Bot ayakta kalma" < %98 ve kaybın çoğu PC'nin kapalı/uykuda olmasından (heartbeats.csv'deki uyku/askı saatleri), ya da (b) "Rapor teslimi" < %99 ve kaçan rapor PC'den (Yahoo/Telegram değil), ya da (c) haftada ≥ 1 Healthchecks bot DOWN alarmı PC'den. **Aksi halde PC'de kalınır**, aylık yeniden bakılır. Ücretsiz seçenek de yazılır: PC'nin 7/24 açık ve uykusuz kalması (kullanıcı kararı). Hedefler (CHARTER: bot %98, rapor %99) PC'ye uysun diye **gevşetilmez**; Yahoo ya da Telegram kaynaklı kayıplar sunucuyla düzelmeyeceği için sayılmaz. Gerekçe: bot hedefi 7/24 ölçülüyor; gece uyuyan bir PC'de S2'nin "4 hafta SLO" maddesi kapanamaz.

**K-22. Araştırma programı: holdout ileri veridir (02.11.2026'dan), bütçe döngüde 3 hipotez, 6 ayda bir döngü.** 2022–27.10.2026 verisinin tamamı 13 kuralın testinde görüldü; ondan sonradan bir parça "ayrılmış" saymak dürüst olmaz. Holdout'a giren kural en az 250 seans ileri veriyle karara bağlanır; o tarihten önce holdout sonucu hesaplanmaz. Alternatif (geçmişin son 12 ayını holdout saymak) görülmüş veriyi tekrar kullanmak olurdu. Yeni hipotezler kullanıcı onayı ister (Aşama 3 kuralı aynen). Ayrıntı [RESEARCH_PROGRAM](RESEARCH_PROGRAM.md).

**K-21. Yahoo'suz günde ikinci kaynak yalnız bilgi verir, fiyat deposuna yazılmaz.** İş Yatırım açılış fiyatı ve adet hacmi vermiyor; sanal emirler açılıştan dolar (`core/ledger/paper.py`), canlı ölçüm girişi açılıştan alır (`core/reports/forward.py`). Depoya yazmak bunları uydurma açılışla bozardı (bütünlük). Bunun yerine Yahoo o seansı vermediğinde rapor gönderilmez (eskisi gibi), ama sessiz kalınmaz: bir kez kısa mesajla XU100 ve eldeki hisselerin İş Yatırım kapanışları, "yalnız bilgi" etiketiyle. Yahoo dönünce depo 10 günlük örtüşmeyle kendini tamamlıyor. Gün yine "stale" sayılır; Rapor teslimi SLO'su güzelleşmez.

**K-20. Elle/aylık geri yükleme testi de Yedek SLO'suna sayılır.** 3. tatbikatın `/durum` çıktısı, hemen önce başarılı `--test-restore` çalıştığı hâlde "geri yükleme testi henüz kaydedilmedi" diyordu: komut satırı sonucu `restore_tests.csv`'ye yazmıyordu. Artık başarılı ve başarısız sonuç yazılır ("elle" notuyla). Alternatif (yalnız günlük rapordaki haftalık test) yerel otomasyonun aylık testini ve başarısızlıkları görünmez bırakıyordu. İstisna: `pull_backups` sunucudan çekilen kopyaları denetler, bu makinenin yedek zincirini değil; `--no-record` ile sayılmaz (ilk denemede testin alt süreci gerçek `logs/`a yazdı, yazma koruması yakaladı).

**K-19. Kullanıcı kararları devretti ("kontroller sende, ben uygulayıcıyım").** Sorumu sormadan karar verip buraya yazıyorum. Sınırlar değişmedi: hesap, token, ödeme, .env ve sunucu kiralama BENİM ADIMLARIM'da; gerçek para, aracı kurum ve al/sat önerisi asla. Depodaki `fix/windows-dr-setup-and-test-clock` dalına dokunmuyorum: içeriği bu dalda (v0.56.0–v0.56.2) zaten var ve kuralım yalnız kendi dalıma yazmak. Silinmesi zararsız ama gerekmiyor.

**K-18. S1 ÇALIŞIR kanıtla kapatıldı; S2'nin ilk işi Windows'ta felaket kurtarma tatbikatı.** Kanıtlar MATURITY.md'de (PC /durum gözlemleri, testler, CI #130/#131). S2 eksiklerinin puanı (etki×olasılık÷maliyet, bütünlük ×2): felaket kurtarma tatbikatı (kişisel kayıt bütünlüğü, ×2; şimdi yapılabilir; maliyet orta) en yüksek; izleme tatbikatı kullanıcının adreslerini bekliyor; 4 hafta SLO ve temiz öz-denetim zamana bağlı. Tatbikat GitHub'ın temiz Windows makinesinde, yapay kayıtlarla, aylık ve elle (`dr-drill.yml`); gerçek veri ve token kullanılmaz.

**K-17. Dönem = takvim haftası; değerlendirme cumartesi araştırmasından sonra.** Döngü talimatı "koşulu oluşmuş iş kalmayınca dönem değerlendirmesi" diyor. Bir günlük dönemin SLO tablosu anlamsız olur (kayıtlar yeni başladı). İlk değerlendirme 31.10 araştırması bittikten sonra `docs/PERIODS/2026-10-31.md`'ye yazılır. O güne kadar koşulu oluşmuş iş yoksa döngü saatlik aralıklarla yalnız CI'ı ve gözlemleri kontrol eder.
- **Düzeltme (12.11.2026, öz-denetim 10 / kullanıcı):** `docs/PERIODS/` hiç oluşturulmadı ve oraya yazan kod yoktu; haftalık SLO tablosu yalnız Telegram'a gidiyordu (cumartesi 21:00 özeti `core/otonom.py`, pazar özeti `core/reports/weekly.py`). v0.99.131'den beri cumartesi özeti gönderilmeden önce `logs/haftalik_slo/YYYY-MM-DD.txt` dosyasına da yazılır (`otonom.save_weekly`). Yer canlı klasörün git dışı `logs/` klasörü; bot `docs/`'a yazmaz. Yedeğe ekleme `core/backup.py` değişikliği olduğu için ayrı ve tek başına, hafta sonu kurulur.
- **Uygulama (18.11.2026, kullanıcının gündüz talimatı 1a):** `docs/PERIODS/` artık var. Bot yine `docs/`'a yazmaz; robot cumartesi 21:00 özetinden sonraki ilk turunda bir worktree'de `python scripts/donem_kopyala.py` çalıştırır. Betik canlı `logs/haftalik_slo/YYYY-MM-DD.txt` dosyalarını salt okur ve eksik haftaları `docs/PERIODS/YYYY-MM-DD.md` olarak dala ekler; var olan dönem dosyasının üzerine yazmaz (`tests/test_donem_kopyala.py`). İlk dosya: `docs/PERIODS/2026-11-14.md`.

**K-16. Araştırma verisini 2015'e uzatma işi engelli (açık).** Geçmiş BIST 100 üyeliği için kaynaklı, eksiksiz bir liste bulunamadı: Borsa İstanbul duyuru sayfaları numarayla açılmıyor (başlıksız adresler 404; 27.10 sources çalışmaları), 2015 sonrası bileşen dosyaları yalnız ücretli DataStore'da, haber sitelerindeki tablolar çoğunlukla görsel. Kaynaksız ya da tahmine dayalı üyelik satırı eklenmez (survivorship hatası araştırmayı geçersiz kılar). Yeniden açılma koşulu: duyuruların başlıklı adresleri ya da resmî bir bileşen arşivi bulunursa; ücretli DataStore yalnız kullanıcı kararıyla (BENİM ADIMLARIM). Sonuç: G aşamasında şu an koşulu oluşmuş iş yok; mevcut 2022+ veriyle ön kayıtlı üç hipotez zaten reddedildi ve yeni hipotez için istatistiksel güç düşük.

**K-15. SLO'lar kaydın başladığı günden itibaren ölçülür.** PC'deki ilk tablo (27.10 16:19) "Rapor teslimi %25" ve "Yedek %25" gösterdi: 21-23.10 "eksik" sayılmıştı, oysa runs.csv ve tarihli yedekler o günlerde henüz tutulmuyordu. Ölçülmemiş gün başarısızlık değildir; artık her hedef (rapor, tazelik, yedek) kendi ilk kaydından başlar ve metinde "ölçüm GG.AA'da başladı" yazar. Geri yükleme testi sonucu hiç kaydedilmemişse (kayıt v0.51.0'da başladı) "bilinmiyor"; kayıt varken son 7 günde test yoksa "uyarı".

**K-14. Test kapsamı kapısı %91, yalnız yukarı gider.** 27.10'da core+bot kapsamı %91,09 ölçüldü. CHARTER "≥ %90 ve hiçbir sürümde düşmez" diyor; kapı mevcut değerin tabanına (%91) kondu, böylece kapsamı düşüren sürüm CI'da kırmızı olur. Kapsam yalnız CI'da ölçülür (pytest-cov iş akışında kurulur; proje bağımlılığı değil). Kalite SLO'su PC'de GitHub'daki son CI sonucunu okur: yeşil = testler, ruff ve kapsam kapısı geçti. Kapı yükseltilirse `slo.COVERAGE_GATE` ve `ci.yml` birlikte değişir; bir test ikisinin aynı olduğunu denetler.

**K-13. Paket güvenlik taraması yalnız GitHub'da, pip-audit ile.** `security.yml` her pazartesi kilit dosyasındaki paketleri herkese açık açık-veritabanlarına (PyPI/OSV) karşı tarar; bulgu olursa çalışma kırmızı olur ve düzeltme, test edilmiş bir kilit dosyası yükseltmesi olarak yayınlanır. pip-audit projeye bağımlılık olarak eklenmedi (CHARTER I3: gerekçesiz bağımlılık yok); PC'deki kurulum değişmez. 27.10'da yerel tarama: bilinen açık yok. Gizli bilgi denetimi ise bir test (`test_repo_secrets`): CI'da her push'ta git'te izlenen dosyalarda `.env`, kişisel kayıt, fiyat deposu, Telegram token biçimi ya da Healthchecks adresi arar; git olmayan kopyada atlanır.

**K-12. "Veri doğruluğu" SLO'su GitHub'daki haftalık özetten okunur.** İkinci kaynak (İş Yatırım) kontrolü PC'de değil, haftalık araştırmada çalışıyor. Bu yüzden /durum, herkese açık `research-results` dalındaki `crosscheck/latest.json`'u okur. İnternet yoksa ya da özet 8 günden eskiyse sonuç "bilinmiyor" olur. Şüpheli hisseler araştırmadan otomatik dışlanmaz; dışlama ayrı bir seçenek (`--exclude-suspects`). Dışlamak da bir karardır ve deneme sayısına girer; sonuca bakıp hisse çıkarmak veri gözetlemesi olurdu.

**K-11. SLO'lar yerel kayıtlardan ölçülür; ölçülemeyen "bilinmiyor".** Kaynaklar: rapor teslimi `runs.csv` (19:00'dan sonra biten gönderim "geç"); bot ayakta kalma yeni `logs/heartbeats.csv` (5 dakikada bir satır; aynı süreçte iki sinyal arasındaki boşluk "uyku/askı", süreç numarası değişirse "yeniden başlama"; en az 1 günlük kayıt yoksa bilinmiyor); veri tazeliği yeni `logs/freshness.csv` (raporun fiyat güncellemesinden hemen sonra, beklenen seansın kapanışına sahip hisse oranı ve XU100); yedek: o günün tarihli yedeği + son 7 günde başarılı geri yükleme testi (yeni `logs/restore_tests.csv`); kayıt bütünlüğü: signal_log denetimi + kişisel dosya kontrolü. Veri doğruluğu (C1) ve kalite (I) bu bilgisayardan ölçülemediği için şimdilik bilinmiyor. SLO'lar /durum'daki genel hükmü değiştirmez (o, bileşenlerin şu anki durumu); hedef tutmazsa CHARTER §4 gereği önce o düzeltilir. Bu dosyalar kişisel kayıt değildir; adres ya da kişisel veri içermez.

**K-10. Rapor diske yazamazsa da gider.** Disk dolunca (ENOSPC) kayıt yazılmaz, raporda "… yazılamadı: disk dolu" notu çıkar, gönderim yapılır (Telegram'a göndermek diske yazmayı gerektirmez). Kişisel dosyalara hiçbir şey yarım yazılmaz: yazma önce geçici dosyaya yapılır, sonra adı değiştirilir.

**K-9. "Gelecekten" kalan rapor kilidi geçersiz sayılır.** Saat 5 dakikadan fazla geri alındıysa kilit dosyasının zamanı ileride görünür. Önceki kural yalnız 1 saatten eski kilidi kaldırıyordu; saat geri gidince her çalıştırma "başka bir çalıştırma var" diye duracaktı.

**K-8. CHARTER, sürekli yol haritasının yerini aldı.** Aşama harfleri değişti (ör. araştırma artık G, bakım J). DECISIONS'taki önceki kararlar geçerli. K-6'daki "veriyi 2015'e uzatma" G'ye (araştırma) aittir ve G'nin koşulu oluşunca sürer.

**K-7. İzleme kurulmamışsa /durum'da "BİLGİ" görünür, uyarı değil.** Kurulum kullanıcının adımı (hesap ve .env). UYARI olsaydı /durum hep "UYARI" der, 20:00 kontrolü her 3 günde bir mesaj atardı; asıl sorunlar bu gürültüde kaybolurdu. Bir adres eksikse, sinyal ulaşmıyorsa ya da bot sinyali 20 dakikadan eskiyse UYARI. Sinyal sonucu `logs/monitoring.json`'a adres olmadan yazılır.

**K-6. Aşama E'deki "veriyi 2015'e uzatma" işi durduruldu.** Kullanıcı aynı gün bu yönü seçmişti; ardından gelen sürekli yol haritası araştırmayı (E) dayanıklılık ve izleme işleri bittikten sonraya koydu. Yapılan: kaynak sayfa arşivi iş akışı (`sources.yml`) ve ilk kaynak indirmesi; ikisi de durur, iş E sırasında kaldığı yerden sürer. Gerekçe: yol haritası tek kaynak.

**K-5. Dosya kilitliyken (Excel) rapor durmaz.** Kilitli dosyaya yazılmaz, raporun "Veri notları"nda adı geçer, sonraki çalışma yazar. Sanal emir doldurma zaten idempotent (defterdeki "sanal emir #N" etiketi), bu yüzden yarıda kalan dolum ikinci kez yazılmaz. Alternatif (raporu tamamen durdurmak) günün raporunu ve canlı ölçüm satırını kaybettiriyordu.

**K-4. Yarım kalan son satırdan sonra ekleme yeni satırdan başlar.** Ekleme yapan dört yer (defter, uyarı kaydı, sinyal kaydı, runs.csv) dosya satır sonuyla bitmiyorsa önce `\n` yazar. Mevcut baytlar değişmez (kişisel kayıt kuralı). Yarım satır olduğu gibi kalır ve okuma sırasında satır numarasıyla bildirilir. Gerekçe: aksi halde sağlam yeni kayıt yarım satıra yapışıp kayboluyordu; runs.csv'de bu, raporun ikinci kez gönderilmesi demekti.

**K-3. Rapor, hiç fiyat inmezse 1 + 2 + 4 dakika bekler.** Yalnız bütün semboller başarısızsa (ağ yok) beklenir; tek sembolün başarısızlığı ağ sorunu sayılmaz. Toplam 7 dakika, Windows görevinin 30 dakikalık sınırının içinde kalır.

**K-2. Botun günlük işleri 4 saate kadar geç başlayabilir.** python-telegram-bot varsayılanı 1 saniye; PC 20:00'de uykudaysa kontrol sessizce atlanıyordu. 4 saat: 20:00 kontrolü gece yarısına kadar telafi edilir; ertesi günün işine karışmaz. `coalesce=True` ile kaçan çalıştırmalar tek bir çalıştırmaya iner.

**K-1. Açılışta ağ hatası 20 kez denenir, sonsuz değil.** python-telegram-bot sonsuz denemeyi önermiyor. 20 deneme, artan aralıklarla yaklaşık 7 dakika eder. Sonrasında bot kapanır ve "QuantBIST Bot" görevi 5 dakika arayla 3 kez yeniden başlatır; toplam yaklaşık 20 dakikalık bir pencere. Yanlış token denenmez.

**K-0 (daha önce, v0.48.1). Fiyat düzeltme kapısında veritabanı SHA kontrolü alınmadı.** Fiyat deposu her gün değiştiği için ilk güncellemede her şeyi reddederdi. Onay listesinin bütünlüğünü git geçmişi sağlar.

## K-157 (28.12.2026): 30 hisselik sabit liste 'K-64 listesi' diye anılır; /tara evren=bist30 o günkü endeks üyeliğidir (S214)

Dayanak: sahibin 28.12.2026 sözü (Duet, 'Bunu da kontrol edip düzeltelim') ve aynı akşam bu oturumdaki 'Hataları çözmek senin işin başla hadi' sözü. Sabit listeye 'BIST 30' denmesi yanlıştı: 30.11.2026 resmî işaretine göre 24'ü üyeydi. Listenin içeriği, K-64/K-68 ölçümleri ve ön kayıtları değişmez. Yalnız /tara evren=bist30'un taradığı hisseler değişir (data/bist30_uyelik.csv). core/ml içindeki dondurulmuş açıklama metinlerine dokunulmadı.
