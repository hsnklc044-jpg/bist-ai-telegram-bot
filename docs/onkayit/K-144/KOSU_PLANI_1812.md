# 18.12 ölçüm koşu planı (KUSURLAR S111) · 11.12.2026

Yazan: koordinatör (11.12.2026 11:45:32). Ön kayıt metni değişmez; bu ayrı bir belgedir. Ön kayda ekleme 18.12 karar paketinde sahibe sorulur (K-132 (4)). Kurallar: tek deneme (K-133 (1)); veri özeti doğrulanır (K-133 (2)); kod 18.12'den önce canlıya girmez (K-133 (6)). Ölçüm dalı `claude/olcum-d1d4-0212` 3961155baaef0571dbd864d3479ca2b0ff504c42, CI 47564904100 başarılı. Kod okuması `git grep` ile, salt okuma.

## Ön kayıt başına durum
| Ön kayıt | Ne ölçer | Kod (3961155) | 18.12'de koşar mı | Sonraki adım |
|---|---|---|---|---|
| K-134 | XU100 getiri endeksi ve politika faizli nakitle fazla getiri (B-007) | var: research.py 294-300, 405 | Evet, Z21 cevapları tamsa | Aşağıdaki komut |
| K-137 | Tarih bloklu bootstrap (B-030) ve DSR deneme sayısı (B-034) | N var (research.py 201-233, 416); tarih bloklu bootstrap bulunamadı | Yalnız DSR N satırı, K-134 komutunun içinde | Tarih bloklu kısmın kodu 18.12 sonrası; tarih 18.12 paketinde |
| K-135 | Motor muhasebesi (B-008) | engine.py 23-69, varsayılan kapalı, çağıran yok | Hayır | Z52 14.12, Z53 16.12, Z54 17.12; yol sahibin 18.12 paketindeki cevabıyla; H4/H5 kısmı en erken 27.04.2027 |
| K-136 | Evren, veri penceresi, sızıntı (B-009 ve ötekiler) | Yalnız testler | Hayır: sahibin 29.11 seçimi, 18.12 sonrası | Ölçüm kodu 18.12 sonrası |
| K-138 | Dolum ve etiket kurallarının birliği | Yalnız kayıt adı (experiments.py 48) | Hayır | Kod 18.12 sonrası |
| K-139 ve K-140 | Hesaplanamayan hisse oranı, eşik %5 | %5 eşiği kodda yok | Hayır | Kod 18.12 sonrası |

## K-134 komutu
Ön koşullar:
1. 18.12 20:40 ölçüm hattı kurulumunun sağlığı aynı turda doğrulanır (KURULUM_PLANI_0612 satır 234; S161).
2. Z21'in 11 sorusunun hepsi cevaplıdır (`Z21_SORU_METNI_1112.md`, "Nasıl cevaplanır").
3. Veri özeti tutar: `python -m core.analytics.provenance show`, sha256 `56016f5992f458527a3100321379a11a5a6753730e0e1fbc848ce30505508a18` (K-133 (2)). Tutmazsa sonuç "ölçülemedi".
4. Ön kayıt commit'i ölçüm commit'inden önce gelir (`on-kayit`).

```
python -m core.backtest.research --records results/history.csv --run-date "2026-12-18 SS:DD" --cash rate:data/cash/policy_rate.csv,tax=data/cash/withholding.csv
```
- Varsayılanlar: başlangıç 2023-08-01, evren pit, 10 pozisyon. `--exclude-suspects` kullanılmaz. `--universe today` kullanılmaz (ön kayıt kuralı, merkez 03.12).
- **`--cash` eklendi (S171).**
  - Merkezin `DURUM.md` 602'deki komutunda yoktu. Seçenek verilmezse research nakdi "faizsiz (%0)" sayar (research.py 323; cash.py 194-195).
  - K-134'ün Veri satırı ise "politika faizli nakit (`core/backtest/cash.py`)" der (9d9442d DECISIONS 64).
  - Eklenen seri, botun araştırma nakdiyle aynıdır (`macro.policy_cash`, macro.py 419-426: politika faizi, stopaj sonrası). Z21 4. sorunun merkez önerisi de budur.
  - Sahip gecelik borç alma faizini seçerse o seri depoda yok: önce veri birimi gerekir.
- **Çalışma yeri: ayrık worktree (merkez kararı 11.12 (K-118; imza 'Get-Date 11:5x' merkezin kendi yazısı, saat okunmamış bir tahmin: mesaj koordinatörün 11:47:53 Get-Date okumasından önce ulaştı; sahip onayı değil); 11.12.2026 11:47:53).** İlk yazımdaki "açık" satırın yerine geçer. Koşullar:
  1. Worktree, 18.12 20:40 kurulumunun sağlığı doğrulandıktan sonra canlının tam SHA'sında (`git rev-parse HEAD`) açılır. SHA sonuç satırına yazılır.
  2. Veri: `data/*.parquet` ve `*.db` git'te yok (.gitignore). Gereken dosyalar canlı klasörden worktree'ye kopyalanır; canlıdan okumak serbest, canlıya yazmak yasak. Komut canlı `data` klasörünü göstermez (önbellek yazabilir). Ön koşul 3 (provenance sha256) worktree'de, kopyalanan veride koşar; tutmazsa "ölçülemedi".
  3. Komut internetten veri çekmeye kalkarsa durur ve "ölçülemedi" yazılır. Başka ayarla ikinci deneme yok (K-133 (1)).
  4. Botun 21:00 işi bittikten sonra koşar. `--run-date` dakikası Get-Date ile alınır.
  5. Dala yalnız sonuç tablosu ve history.csv satırı girer; ham fiyat satırı girmez (açık depo). Dal kapıdan geçer.
- **`--cash` (merkez kararı 11.12 (K-118; imza 'Get-Date 11:5x' merkezin kendi yazısı, saat okunmamış bir tahmin: mesaj koordinatörün 11:47:53 Get-Date okumasından önce ulaştı; sahip onayı değil)): KABUL.** Merkez doğruladı: macro.py 46-47 iki dosya git'te izleniyor; komutun yazımı sonuçtan önce ve ön kayıt metnine birebir uyuyor, yeni serbest unsur değil. DURUM.md 602'ye DÜZELTME merkezde.
- `--run-date` dakikası koşu anında Get-Date ile yazılır.

## Merkezin 03.12 c91bd5c ikinci gözünden kalan beş iş (son tarih 11.12)
1. `kur` aracının canlı klasör içi koruması: durumu 13.12 araç gününde okunur.
2. Komutun ön kayda yazılması ve testte sabitlenmesi: yazım bu belgede. Testte sabitleme (`--cash` dahil, önce kırmızı test) 13.12 araç gününde ölçüm dalında yapılır (S171).
3. Etiket ve açıklama satırı: 13.12'de okunur.
4. Belge dizgisi: 13.12'de okunur.
5. history.csv'nin eski adları: 13.12'de okunur.

## Eski ve yeni fazla getiri aynı koşuda mı (11.12.2026 11:47:53; merkezin 11.12 sorusu, 13.12 yerine bugün okundu)
Evet. `core/backtest/research.py` (3961155) 355-361: her satır için aynı `equity` serisi kullanılır.
- Eski: `excess_returns(equity, bench["close"])`, yani XU100.IS fiyat kapanışı.
- Yeni: `excess_returns(equity, total_index)`, yani resmî getiri endeksi.
- `equity` aynı `run_backtest` çağrısından ve aynı `BacktestConfig(cash=cash)` ile gelir (246, 253). Bu yüzden `--cash` ikisine aynı işler; yalnız ölçüt değişir.
- Eski sütun 14.11 kayıtlarından okunmaz. Sonuç tablosunda (`excess_price`) durur, history.csv'ye yazılmaz (sütunlar sabit).
- K-134 ölçütündeki "eskisinden" karşılaştırması bu yüzden aynı koşunun içindedir; iki etki karışmaz.
- Bilgi: 14.11 kayıtlarındaki değerler nakit ayarı farklıysa (`--cash` yoksa faizsiz) bu koşunun eski sütunuyla birebir aynı olmayabilir. Bu fark ölçütü etkilemez, raporda tek satırla yazılır.

## EVDS notları (araştırma, DUZELTME_LISTESI_arastirma-yazari.md bölüm AA; merkez 14.12; 14.12.2026 19:48:51)
- **Maliyet (madde 4), yazıldı:** K-134 komutu maliyeti motorun varsayılanından alır: `core/backtest/engine.py` 43-44 commission 0.001 ve slippage 0.0005, her yönde (gidiş-dönüş %0,30). Bu, K-94'ün kesinleşmiş değeridir. research.py komutunda maliyet seçeneği yoktur, yani 18.12 paketinin 9. maddesi (maliyet değerleri) bu komutu değiştirmez; yalnız ek duyarlılık satırlarını etkiler, ölçüm onu beklemez. S172'deki defter maliyeti (features.py %0,15) K-134'ü etkilemez.
- **17.12'ye kadar (sonuç görülmeden, Z65):** (1) DSR eşiği ≥0,95 kaynağıyla (K-119 satırı) ön kayıt ekine; (2) N tabanı: kod sayacının (research.registered_trials) tarihli çıktısı ön kayıt ekine, 1. soruya 'evet' gelirse +4 ile; (3) 18.12 raporunda K-134'ün Geçti/Geçmedi'si (hipotezin yönü: fazla getiri artmadı mı) ile kuralın başarısı ayrı satırlarda.

## DÜZELTME 16.12.2026 20:51:56 (merkez kararları 16.12 20:35:58, 20:39, 20:41, 20:47:23; K-118, sahip onayı değil; ön kayıt metni değişmez, plan ön kayda uydurulur)
- **Koşu SHA'sı (merkez 20:35):** koşu SHA'sı = 18.12 20:15 kapı kanıtındaki tam SHA; 18.12'de buraya ve koşu raporuna aynısı yazılır. Başlıktaki ve metindeki "3961155" artık uç değildir (ölçüm dalı ucu 16.12'de 30d1c96, 17.12'de değişecek). Ön kayıt metnine SHA yazılmaz.
- **Maliyet atfı (merkez 20:35):** EVDS notlarındaki "core/backtest/engine.py 43-44" yanlış; doğrusu 57-58 (değerler 0.001 / 0.0005 doğru).
- **Veri yolu (merkez 20:39, YÜKSEK; KUSURLAR S184):** yukarıdaki "Çalışma yeri" 2. madde (canlı data'dan worktree'ye kopya) ve ön koşul 3 ("provenance show") GEÇERSİZ, eski metin yerinde kalır. Neden: research data/market.db'yi okur (run.py:35, config/paths.py:19); canlı market.db 209 hisse / 240.123 mum, özeti f447e332…; ön kayıttaki sabit veri snap_daily 208 hisse, 56016f59… (K-133 (2), DECISIONS:80); "provenance show" klasörsüz yalnız yardım basar (provenance.py:399-401). Yeni yol:
  1. Worktree'deki market.db canlıdan kopyalanmaz; snap_daily görüntüsünden (quantbist-veri / veri-klon daily-snapshot-41880444802.zip; thaw manifest dosya özetini doğrular) yeni, boş bir market.db'ye yazılır. Adım koordinatörce yazılır (Quantbist sistem ilerlemesi oturumunun goruntuden_depo.py betiği okunur, kopyalanmaz).
  2. Ön koşul 3'ün yeni metni: worktree'de `python -m core.analytics.provenance daily` → sha256 56016f5992f458527a3100321379a11a5a6753730e0e1fbc848ce30505508a18; tutmazsa koşu başlamaz. Koşudan sonra raporun "Veri özeti" satırı da 56016f59… olmalı; değilse sonuç "ölçülemedi", kullanılmaz.
  3. 17.12 kuru prova (ölçümsüz; research KOŞULMAZ, K-133 (1)): scratch worktree'de görüntüden depo, provenance daily 56016f59; research'ün okuduğu her girdinin envanteri (fiyat deposu, XU100 fiyat endeksi ve kaynağı, resmî getiri endeksi, üyelik, kurumsal işlem, mum istisnaları, nakit dosyaları, macro ek satır dosyaları): her biri git'te izlenen dosyadan ya da görüntüden; canlı data/ ya da logs/ okuyan yol kalmaz. Aynı provada O1: pencere içinde mum tarihleri birleşimi eksi resmî getiri endeksi tarihleri (XU100.IS dahil); çıkan olursa 18.12 08:00'den önce merkeze, kural seçilmez.
  4. Kod koruması 18.12 öncesi zorunlu değil; eklenirse önce kırmızı test, ölçüm dalında, 17.12 19:31 kuru kapısından önce.
- **Koşu öncesi ölçüm dalı işleri (merkez 20:41; her biri ayrı commit, önce kırmızı test, 17.12 19:31 kuru kapısından önce):** Y2 Z21 10. soru (ilk ve son ortak seansta TR/P; son ≤ ilk → ölçülemedi; iki oran raporda); Y3 mekanik "K-134: Geçti / Geçmedi / Ölçülemedi" satırı, eski ve düzeltilmiş yıllık fazla getiri en az 2 ondalık ve farkı, kırmızı testte 2,96/3,04; Y4 walk-forward nakit üstü ek satırı (eğitimde sharpe_excess ile seçim, resmî değerler ve N değişmez; yetişmezse "üretilmedi" ve sahip paketine K-132 (4) satırı); O2 (a)-(e) sahip metni ve etiketler; O3 toplam nakit-eksik gün satırı. O4 kod değişmeden Z69 ekine sınırlılık olarak.

## EK 16.12.2026 21:00:48 (merkez 16.12 20:57:44 ve 20:59; K-118, sahip onayı değil)
- **O1 KAPANDI (kanıt: Quantbist sistem ilerlemesi oturumu, merkez okudu):** görüntüden kurulan depoda K-134 evreninin 816 mum gününün hepsi resmî getiri endeksinde var, eksik 0; getiri/fiyat tutarsız seans 0. Yalnız tarih denetimi; strateji ya da getiri hesaplanmadı. Kuru provada aynı tarih denetimi bir kez daha yapılır.
- **Araç:** `C:\Users\hsnkl\Yeni klasör\quantbist-talimatlar\goruntuden_depo_1812.py`, sha256 0a947d07f511db6670499d2f1cbca5c9c5cf5014aa8ddb9c00c7b2a51ce5bd68 (70 satır; merkez onayladı). Kullanmadan önce tamamı okunur ve özet doğrulanır. Çalıştırma: canlı venv ile `python -I -B goruntuden_depo_1812.py <worktree>`. Çıkış 1 ise koşu başlamaz; yeniden denemeden önce worktree'deki market.db'nin adı değiştirilir (araç başarısızlıkta dosyayı bırakır).
- **Kopya sırası (üstteki Çalışma yeri 2. maddenin '*.db' kopyası yerine; eski metin yerinde):** (1) araç market.db'yi görüntüden kurar; (2) yalnız data/official.db (ve envanterde gerçekten gerektiği gösterilen dosyalar) canlıdan salt okunur kopyalanır, market.db asla kopyalanmaz; (3) `python -m core.analytics.provenance daily` = 56016f59…; tutmazsa koşu yok.
- **Envanter satırı:** resmî getiri endeksi data/official.db'den okunur, git'te yok; raporun index_digest satırı onu kayda geçirir.
- **Sınır:** görüntü verisiyle research.py koşulmaz; komut denemesi yalnız sentetik veride.

## EK 16.12.2026 21:18:00 (yan oturum kuru provası 16.12 21:16; koordinatör)
- Ölçüm dalı ucu: a0fb307dfd9435f7e3fa4fe537743493e95392d7 (Y2, Y3, O2 b/c/e, O3, Y4; tam test 2397 geçti 2 atlandı). Koşu SHA'sı yine 18.12 20:15 kapı kanıtındaki tam SHA'dır.
- Kuru prova sonucu: araç çıkış 0; official.db salt okunur kopya (sha256 canlı = kopya 75bb15ac…7143); provenance daily 56016f59…; O1 eksik 0 (birleşim 816, XU100.IS 813, resmî 816); 9. soru 0; 10. soru tutuyor.
- **Ek adım (açık girdi data/deneyler):** koşudan önce worktree'de (canlı dışında) `python -m core.research.kayitli_denemeler kur`; yapılmazsa düzeltilmiş DSR satırı "hesaplanmadı" çıkar. Sıra: araç → official.db kopyası → kayitli_denemeler kur → provenance daily.

## EK 16.12.2026 21:21:56 (merkez a0fb307 incelemesi 16.12 21:21:17; K-118, sahip onayı değil)
- Y2, Y3, Y4, O2 (b, c, e), O3 KABUL; O2 (a) ayrıca gerekmez. EKSİK: O2 (d) research.py:535 "stratejiye karşı temkinli yön" kalkar (ayrı commit, önce kırmızı test, 17.12 19:31 kuru kapısından önce; kuru kapı o commit'ten sonraki uca); Z69 ekinde (b) aynı düzeltme ve O4 sınırlılığı, 18.12 20:15'ten önce, tarihli.
- **Girdi 3 (macro):** data/macro/cpi_local.csv ve usdtry.csv official.db gibi: canlıdan worktree'ye salt okunur kopya, sha256 envantere; yalnız "dört baz" bilgi satırlarını besler, K-134 kararını etkilemez.
- **Girdi 4 (deneyler):** kur'dan hemen sonra `python -m core.research.kayitli_denemeler denetle` temiz çıkmalı. Son denetim: raporun düzeltilmiş DSR satırında N = 36 (KAYITLI_N 18 + ızgara 18, K-137). 36 değilse K-134 kararı etkilenmez (DSR bilgi satırı); elle düzeltme yok, sahip paketine "DSR satırı K-137'den sapıyor, bilgi değeri yok".
- **Tekrarlanabilirlik 5:** (a) 17.12 kuru provada research koşmadan kopya official.db'de _index_digest (return_index() < HOLDOUT_START) hesaplanıp buraya yazılır; (b) 18.12 raporunun index_digest satırı bu değerle aynı olmalı, farklıysa sonuç kullanılmaz, merkeze yazılır; (c) koşu worktree kökünden; canlı results/history.csv sha256'sı koşudan önce ve sonra aynı; (d) 18.12 worktree'sindeki market.db, official.db ve macro kopyaları en az 07.01.2027 S4 raporuna kadar değiştirilmeden saklanır.
- **SIRA (geçerli):** araç → official.db ve macro kopyaları (sha256) → kayitli_denemeler kur + denetle → provenance daily 56016f59 → endeks özeti (17.12'de yazılan değerle eşit) → koşu.

## EK 16.12.2026 21:31:48 (yan oturum 16.12 21:24 kuru prova ekleri; koordinatör)
- Ölçüm dalı ucu 6afa06d01eaf77150581bd8f056a4d2aeb4d56f4 (O2 (d); kırmızı test tests/test_merkez_1612_o2_etiketler.py::BorderLineTest::test_the_border_line_claims_no_direction; tam test 2398 geçti 2 atlandı). 17.12 19:31 kuru kapı bu uca (ya da merkez incelemesinden sonraki uca).
- **Endeks özeti (5a), 18.12 koşusunda aynı olmalı:** index_digest cf063f22aa5f3376c6c00686f36aa53de711bb67bc46f91ea4d26e264782f0c4 (kopya official.db, return_index() < 02.11.2026, research._index_digest, 8956 seans).
- **Kopya özetleri:** official.db 75bb15ac4aea55868a4a013b3376e16ad43c701bbc2549756d661c5f7ee67143 · data/macro/cpi_local.csv 1cd1b63f9aeb833c4d953651248986716f920c37f507569ab68a001a4ba4877e · data/macro/usdtry.csv edff1bcdf2d5c785a0427e0dc4a5fb27b99f76e816d76206948abcadbe6f9070 (canlı = kopya). 18.12'de kopyalar bu özetlerle doğrulanır; farklıysa merkeze.
- **Deneme kaydı:** kur 'kuruldu: 18 kayıtlı deneme' çıkış 0; denetle 'N = 18' çıkış 0; düzeltilmiş DSR N = 18 + 18 = 36 (research koşmadan).

## EK 16.12.2026 23:05:13 (merkezin 23:04:01 isteği, K-118; onay değil): merkezin koşu sonrası denetimi için
1. **Canlı history.csv özeti, koşudan hemen önce:** research komutundan hemen önce `C:\Projeler\QuantBIST-yeni\results\history.csv` dosyasının sha256'sı salt okumayla alınır (Get-FileHash) ve bu dosyaya "history_once" satırı olarak saatiyle eklenir. Koşudan sonra aynı özet yeniden alınır; iki değer aynı olmalı. Farklıysa sonuç "ölçülemedi" sayılır ve merkeze bildirilir.
2. **Rapor dosyası:** research_report çıktısı koşu worktree'sinde UTF-8 metin olarak `kanit\K134_rapor_1812.txt` dosyasına yazılır: stdout tee ile hem ekrana hem dosyaya gider, PYTHONIOENCODING=utf-8. Tam yolu, kapı SHA'sı ve history_once değeri merkeze tek mesajla gider. Merkez kendi aracını kendisi çalıştırır: `olcum_sonrasi_denetim_1812.py`, sha256 918033144d397b897bfde2a6661c6e4684c7867693668ca9a607f8420cee4ad3. Koordinatör bu aracı çalıştırmaz ve değiştirmez. Aracın çıkış kodu 1 olursa sonuç sahibe "kontrol bekliyor" diye gider.
3. **Sıra:** kapı SHA'sı → worktree, HEAD = kapı SHA'sı → depo görüntüden kurulur ve kopyalar doğrulanır → provenance daily 56016f59 → index_digest cf063f22 → history_once → research (tee) → history sonrası özeti → merkeze mesaj.

## DÜZELTME 16.12.2026 23:18:13 (merkezin 23:05:44 S189 ve 23:1x kararları, K-118; onay değil): 23:05:13 EK'in 1. ve 2. maddeleri bu metinle değişir, eski metin yerinde
1. **Kod (S189):** koşu SHA'sı research.main'de utf8_output() çağıran ucu içerir: claude/olcum-d1d4-0212 f85fb7e8dc17aa32be3dc08fcef2af1ffd7e0a39 (tam test 2400 geçti, 2 atlandı; kanıt kapi_kanit_1312/s189_tam_test_1612.txt). 17.12 19:31 kuru kapısı bu uçta yapılır, 6afa06d'de değil.
2. **Kabuk ve komut:** koşu Git Bash'te çalışır; PowerShell'de Tee-Object, Out-File ve > kullanılmaz. Komut: `PYTHONIOENCODING=utf-8 python -m core.backtest.research <23. satırdaki bayraklar> 2> kanit/K134_hata_1812.txt | tee kanit/K134_rapor_1812.txt`. Koşudan sonra tek satırla gösterilir: dosya geçerli UTF-8 ve "Dönem:" ile başlıyor.
3. **Geçersiz koşu yazımı:** canlı history.csv özeti koşudan önce ve sonra farklıysa, ya da çıktı dosyası boş veya bozuksa "ölçülemedi" YAZILMAZ; bu sözcük K-134'ün ön kayıtlı sonuç sözcüğüdür. Yazım: "koşu geçersiz (canlı history.csv değişti / çıktı boş ya da bozuk); K-134 kararı yazılmaz, sahibe 'kontrol bekliyor'". 23:05:13 EK 1. maddesindeki "ölçülemedi" bu yazımla değişir.
4. **Kuru prova:** 17.12'de bu tam komut satırı (aynı kabuk, aynı bayraklar, aynı yönlendirme) tamamen sentetik veride, ağ kapalıyken uçtan uca koşulur; sonucu buraya yazılır. Gerçek görüntü verisiyle research koşulmaz (K-133 (1)).

## EK 16.12.2026 23:26:58 (yan oturum Quantbist sistem ilerlemesi 23:18 bilgisi ve merkezin 23:19:02, 23:20:31 kararları; K-118, onay değil; koordinatör ikisini de doğruladı)
1. **Yorumlayıcı:** komut `/c/Projeler/QuantBIST-yeni/.venv/Scripts/python.exe -B -m core.backtest.research …` ile çalışır (venv 3.11.8, pandas 3.1.0, numpy 2.4.6; bilgisayarın varsayılan python'u pandas 2.2.2 / numpy 1.26.4, kullanılmaz). PYTHONIOENCODING=utf-8 satırı kalır (stderr'i de kapsar; utf8_output yalnız stdout'u çevirir).
2. **history_once:** canlıda results/ klasörü yok (koordinatörün bu EK öncesi ls okuması: "No such file or directory"). Değer "YOK" yazılır; koşudan sonra da YOK olmalı. Koşu worktree'nin results/history.csv'sine yazar.
3. **Merkezin denetim aracı:** sürüm 3, sha256 6f5d80f18c26c6e464b3f96b19a0fe6d6ad6f5911861d76bcf1ea9ac9de7fe9a (918033… ve 268ee5da… geçersiz). Merkez kendisi çalıştırır; --worktree, --sha (40 karakter) ve --history-once zorunlu.
4. **Tip B ucu (yalnız B seçilirse, bota kurulmaz):** claude/olcum-d1d4-0212-b4 89b63347c0e61fcefada62f75d72e21332ccfbd5 = f85fb7e + 90b291d cherry-pick -x. Ağacı (bbf1214b…) claude/olcum-d1d4-0212-b3 ec8af8fd0a2ccc078226efa51c76e91be327f5ca ile aynı; o uçta tam test 2400 geçti, 2 atlandı (kapi_kanit_1312/b3_s189_tam_test_1612.txt). B3 (90b291d, ec8af8f) ve B4 dışındaki B uçları 21.12 arşivine.

## EK 16.12.2026 23:31:19 (yan oturum Quantbist sistem ilerlemesi 23:32 bilgisi, K-118 değil, bilgi; koordinatör 2. maddeyi doğruladı: f85fb7e ağacında kanit/ yok)
1. **Süre:** tam boy prova 12 dk 9 sn sürdü; Bash aracının ön plan sınırı en çok 10 dk. research komutu run_in_background ile koşar, bitiş bildirimi beklenir; bitene kadar oturum kapatılmaz, devredilmez, yeni tam test başlatılmaz. 17.12 kuru provası da aynı biçimde.
2. **Klasör:** kanit/ git'te izlenmez; yeni worktree'de yönlendirme "No such file or directory" verip python'u hiç çalıştırmaz. Sıra: history_once'tan sonra, research'ten hemen önce `mkdir -p kanit`.

## EK 16.12.2026 23:31:37 (yan oturum 23:35 bilgisi; canli_koruma kancası kuralına uyum, kanca gevşetilmez)
3. **Komut biçimi:** kanca değişkenli cd ve göreli tee hedefini "canlı ya da belirsiz" sayıp engeller (kancanın kendi kuralı: yazma hedefi açıkça mutlak ve canlı dışında olmalı). Komut şu biçimde yazılır: önce düz yolla `cd /c/Projeler/QuantBIST-araclar/<koşu worktree'si>`; `mkdir -p` hedefi, `2>` hedefi ve `tee` hedefi TAM mutlak yol (`/c/Projeler/QuantBIST-araclar/<koşu worktree'si>/kanit/K134_hata_1812.txt` ve `…/kanit/K134_rapor_1812.txt`); yorumlayıcı `/c/Projeler/QuantBIST-yeni/.venv/Scripts/python.exe -B` (yalnız okunur, canlıya yazmaz). 17.12 kuru provasında bu satır aynen (yalnız sentetik veri ve worktree adı farklı) denenir; kanca reddederse kanca gevşetilmez, komut biçimi düzeltilir ve buraya yazılır.
4. **Bitiş kanıtı** (merkez, B-008 KABUL mesajı; 1. ve 2. maddeler merkezce de kabul): arka plan koşusunun bitişi, çıkış kodu ve 'SHA: <tam> · BİTTİ <Get-Date>' satırıyla kanit/ klasöründe ve merkeze giden mesajda gösterilir (16.12.2026 23:31:56).
- DÜZELTME 16.12.2026 23:32:03: üstteki iki EK başlığındaki 'yan oturum 23:32' ve '23:35' saatleri gönderenin kendi yaklaşık etiketidir ('~'), saat okuması değildir; iki mesaj da EK damgalarından (23:31:19, 23:31:37) önce ulaştı.

## EK 16.12.2026 23:42:24 (bilgi, kanıt: yan oturum Quantbist sistem ilerlemesi, merkez iletti; koordinatör çıktıyı kendisi görmedi, kaynak olarak yazılır)
- f85fb7e'de tam plan biçimiyle sentetik prova (ağ kapalı, canlı venv, 2> ve tee mutlak yol, PYTHONIOENCODING VERİLMEDEN): çıkış 0; rapor 87 satır, UTF-8, "Dönem:" ile başlıyor, 6afa06d raporundan 0 satır fark; history.csv 9 satır; ağ isteği 0; merkezin aracı v3 history TAMAM, yalnız beklenen 4 sentetik SORUN (veri özeti, endeks özeti, seans sayısı, worktree). S189 düzeltmesi tek başına yetiyor; PYTHONIOENCODING stderr için kalır. Üç prova süresi 10:15, 11:27, 12:09 (dk:sn): arka plan kuralı gerekli. 17.12 19:31 sonrası koordinatörün kendi kuru provası yine yapılır (bu kayıt onun yerine geçmez).

## DÜZELTME 17.12.2026 00:54:15 (merkezin 17.12 kararı, K-118; onay değil): iki "Sıra" satırı
- **Geçerli sıra :87 "SIRA (geçerli)"dir:** araç → official.db ve macro kopyaları (sha256) → kayitli_denemeler kur + denetle → provenance daily 56016f59 → endeks özeti cf063f22 → history_once → research (tee) → history sonrası özeti → merkeze mesaj.
- **:98 (EK 16.12 23:05:13 madde 3) eksiktir:** macro kopyalarını ve kayitli_denemeler kur + denetle adımını atlıyor; izlenirse düzeltilmiş DSR satırı "hesaplanmadı" çıkar ve denetim aracı "kontrol bekliyor" der. :98 yerinde kalır, izlenmez.

## EK 17.12.2026 00:54:15 (merkezin 17.12 kararı, K-118; onay değil): 18.12 koşu sayfası
- 18.12'de satır satır `C:\Users\hsnkl\Yeni klasör\quantbist-talimatlar\KOSU_SAYFASI_1812_TASLAK.md` izlenir (sha256 aca127929515d000…, 18 satır; yeni kural yok; çelişkide bu plan kazanır).
- **Satır 0 (eklenen, :35 ile):** saat 21:10'u geçti ve OTONOM_RAPOR'da o akşamın 21:00 otonom_summary satırı var; yoksa bekle.
- **Satır 15:** çıkış kodu yalnız `${PIPESTATUS[0]}` ile okunur (tee yüzünden $? hep 0); bitiş satırı `kanit/K134_bitis_1812.txt` dosyasına yazılır (EK 4).
- **17.12 provası için koruma:** satır 15 (research) YALNIZ sentetik veriyle, scratch kopyada koşar; gerçek market.db ya da kopya official.db olan worktree'de KOŞMAZ (:66, K-133 (1): tek deneme hakkı). Gerçek worktree'de yalnız satır 1–14 ve 16–17 denenir (veri kurulur, özetler doğrulanır, sonuç hesaplanmaz). "Aynı komut satırı" yalnız sentetik kopya için geçerlidir; prova kanıtında bu açıkça yazılır. Bu prova yan oturumun koşmadığı 1, 4–8, 17–18 satırlarını kapatır.

## EK 17.12.2026 00:57:07 (merkezin 17.12 kararı, K-118; onay değil): koşu sayfası v2, satır 0 komutu, prova adı
- **Değişen kural:** 18.12 koşusunda ve 17.12 provasında `quantbist-talimatlar\KOSU_SAYFASI_1812_v2.md` izlenir; sha256 f6b80da1fbd2172b10e4… (koordinatör doğruladı). aca127929515d000… artık yalnız tarihçedir. Bir önceki EK'teki sayfa satırı bununla değişir; eski metin yerinde durur.
- **Satır 0 (v2 ile aynı; çelişkide bu plan kazanır):** koşudan önce aşağıdaki komut iki satır vermeli, biri backup_catch_up, biri otonom_summary; yoksa bekle:
  `grep -a "^2026-12-18 21:" /c/Projeler/QuantBIST-yeni/logs/quantbist.log | grep -a "executed successfully" | grep -a -E "backup_catch_up|otonom_summary"`
- **Prova:**
  - Satır 15 yalnız adında "prova" geçen ayrı bir worktree'de koşar; depo `quantbist-talimatlar\sentetik_depo_prova_1812.py` ile kurulur (sha256 90b4be007cbfc7b7…, merkez KABUL).
  - Provada satır 4–8 atlanır.
  - Satır 11 ve 12 kayıtlı özetten FARKLI çıkmalıdır; 56016f59 ya da cf063f22 görülürse depo gerçektir, DUR.
- **18.12 koşusu:** worktree'nin adında "prova" geçmez.

## DÜZELTME 17.12.2026 00:58:30 (merkezin 17.12 kararı, K-118; onay değil): 17.12 provası iki klasörde yapılır
- **Neden:** koordinatörün sözündeki "gerçek ortamda 0–3, 9–14, 16–17" yanlıştı. 4–8 atlanırsa gerçek klasörde market.db kurulmaz, official.db kopyalanmaz; 11 ve 12 kayıtlı özetleri veremez ve :66'nın istediği kanıt çıkmaz.
- **(A) Gerçek prova klasörü** (adında "prova" YOK, örneğin wt-kuru-1712):
  - 1–14 ve 16–17 koşar, 4–8 dahil.
  - 15 (research) KOŞMAZ.
  - 11 ve 12 kayıtlı özetleri vermeli (56016f59, cf063f22).
- **(B) Sentetik klasör** (adında "prova" VAR):
  - 4–8 atlanır; depo sentetik_depo_prova_1812.py ile kurulur.
  - 9–16 koşar, 15 dahil.
  - 11 ve 12 kayıtlıdan FARKLI çıkmalı; kayıtlı değer görülürse DUR.
- **Satır 0:** 17.12 19:31'de geçemez, çünkü 21:00 işi daha koşmamış olur. Provada yalnız komutun çalıştığını göstermek için 16.12 tarihiyle denenir.
- **Kanıt:** (A) ve (B) ayrı başlıklarla yazılır. (A)'da research'ün koşmadığı bir satırla gösterilir: worktree'de results/history.csv ve kanit/K134_rapor_1812.txt yok.

## DÜZELTME 17.12.2026 00:59:02 (merkezin 17.12 kararı, K-118; onay değil): (A) klasörünün adı
- **Değişen ad:** (A), f85fb7e'den yeni ve boş açılan **wt-kuru2-1712** worktree'sinde yapılır; adında "prova" geçmez.
- **Neden wt-kuru-1712 olmaz:** içinde önceki provadan market.db ve deneyler/ var. Bu yüzden goruntuden_depo_1812.py:36-37 "REDDEDILDI" verir ve satır 9'un çıktısı da 18.12'dekinden farklı olabilir.
- **wt-kuru-1712:** dokunulmaz, 21.12 haftasında arşive girer.
- **(B):** yeni bir klasörde yapılır, örneğin wt-prova-1712.
- Önceki DÜZELTME'nin öteki satırları aynen geçerlidir.

## DÜZELTME 17.12.2026 03:56:14 (merkezin 17.12 kararı, K-118; onay değil): (A) klasöründe satır 16 koşmaz
- **Değişen satır listesi:** (A) wt-kuru2-1712'de yalnız **0–14 ve 17** koşar. Satır 16 yalnız (B) wt-prova-1712'de koşar.
- **Neden:** v2 satır 16 kanit/K134_rapor_1812.txt'yi okur. (A)'da research koşmadığı için bu dosya yoktur; satır hata verir ve sayfa DUR der. Hata merkezin 00:58 kararındaydı ("1–14 ve 16–17"); bulgu yan oturumun.
- **Aynen kalan:** (A) kanıtındaki "results/history.csv ve kanit/K134_rapor_1812.txt yok" satırı ve önceki DÜZELTME'lerin öteki satırları.

- 17.12.2026 19:41:24 (koordinatör; merkez kararı 17.12, K-118): satır 8 usdtry → merkez eki KOSU_SAYFASI_1812_v2_DUZELTME_1712.md (8b komutu ekin kod bloğundan; referans kopya kapi_kanit_1312/usdtry_1612_edff1bcd.csv, sha256 edff1bcd…9070; wt-kuru-1712 ölçüm bitene kadar silinmez).
- 17.12.2026 19:45 (koordinatör; Z65, merkez 17.12 K-118; eşik ve ön kayıt değişmedi, yalnız kaynak ve sayı): (1) DSR eşiği ≥0,95, kaynak K-119 (docs/DECISIONS.md:276 @4f2c00b). (2) N tabanı = research.registered_trials() = 18 @4f2c00b48acb2939ee1a0b9e720272026717cd6c (kanıt kapi_kanit_1312/n_tabani_4f2c00b_1712.txt; KAYITLI_DENEMELER.md sha256 fe8aeeb4); 1. soruya evet gelirse +4 koşulu aynen kalır. (3) Kodda her kuralın puan satırı (core/backtest/research.py:101) ile K-134 Geçti/Geçmedi hüküm satırı (:103) ayrı basılıyor; hipotez yönü ile kural başarısının raporda ayrı satır olduğu ölçüm sonrası denetimde (olcum_sonrasi_denetim_1812) rapor üzerinde yeniden bakılacak.
