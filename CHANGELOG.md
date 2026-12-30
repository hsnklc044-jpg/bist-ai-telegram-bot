# Sürüm geçmişi

Sade dille: ne değişti, nasıl doğrulandı. Her sürüm CI'da (ruff, tüm testler, v0.54.1'den beri kapsam ≥ %91) geçti; aksi yazılıysa o sürüm kırmızıydı ve bir sonraki düzeltti. Daha eski sürümler: `git log`.

## v0.99.209 – 30.12.2026 (kod denetimi: bot ve kayıt katmanında 8 hata)
- /start ve /help yardım metni 4096 sınırını aştığı için gönderilemiyordu; artık parçalar halinde gider.
- Telegram'ın reddettiği komut cevabı 'ağ kesintisi' sayılmaz: ERROR yazılır, kullanıcıya bildirilir.
- Gönderilmiş bir komutu düzenlemek komutu yeniden çalıştırmaz (ikinci /trade kaydı oluşmaz).
- '1.250' her yerde 1250 okunur (alarm, /uzun, /uzun_ust, /risk ekle, /paper ve /trade adedi); sonsuz ve nan reddedilir. /trade fiyatında, komisyonunda ve temettüsünde '12.345' belirsiz sayılır, kaydedilmez ve sorulur.
- Bozuk watchlist.json artık 'liste boş' diye gösterilmez; kayıt tek adımda yazılır.
- Haftalık seride ölçümü eksik olan hafta 'ardışık' sayılmaz (K-93 (3)'ün metni; eşik aynı).
- Temel veri yayın zamanı tek biçimde saklanır; karışık biçimli dosya okunur.
- Aynı denetimin dokuzuncu düzeltmesi (rapordan sonra yazılan işlemin getirisi) yedek listesine dokunduğu için bu pakette yok, yedek paketiyle tek başına kurulur.
- Doğrulama: tests/test_denetim_3012.py ve tests/test_denetim_veri_3012.py (önce başarısız), tam test paketi, ruff, CI.

## v0.99.208 – 30.12.2026 (bağımsız okumaların düzeltmeleri ve belge aktarımı)
- Telegram'dan gelen veri dosyası (Z47): gece içe aktarmasının saklayamayacağı bir değer (sayı olmayan ya da sonsuz) içeren dosya reddedilir; eskiden kabul edilip 02:30 işini her gece durdurabilirdi. Ayın son seans günü eksik olan dosya da eksik günü söyleyerek reddedilir.
- 21:00 özeti hazırlanamadığında giden satır kendi adıyla kaydedilir; o gün kaybolan bir mesaj ertesi akşamki sağlık satırında kırmızı görünür (S226).
- GitHub cevabında başlangıç saati ya da commit numarası bozuksa haftalık seri satırı 'bilinmiyor' olarak yazılır, hafta kaybolmaz (S225).
- Geri dönüş talimatı: kapının 2. ya da 3. satırı kapalıysa istisnayı yalnız sahip verir (örnek: KARARLAR 33).
- Belgeler: ders defterine 145-234. satırlar, kontrol listesine 50 madde aktarıldı; MATURITY'ye 26-27.12 ölçümleri tarihli notla eklendi; bağımsız okumanın iki metin düzeltmesi (D1, D2) işlendi.
- Denetçinin S178, S189, S190 ve A5 için önerdiği ek testler eklendi. Ölçüm, eşik ve S4 kuralı değişmedi.
- Doğrulama: her kod düzeltmesi için önce başarısız test, tam test paketi, ruff, CI.

## v0.99.207 – 30.12.2026 (S225, S226: 21:00 özetindeki bir hata S4 kararını artık bekletmez)
- 21:00 özeti hazırlanamazsa iş orada bitmez: 'özet hazırlanamadı' diyen tek satır gider ve o akşamın S4 karar adımı yine çalışır (S226).
- GitHub'ın cevabında başlangıç saati eksik ya da bozuksa ilgili satır 'bilinmiyor' olur; eskiden 20:00 denetimi, /durum ve 21:00 özeti bütünüyle düşerdi, haftalık seri satırı da yazılmazdı (S225).
- Geri dönüş talimatı düzeltildi: geri alma paketi daha yüksek bir sürüm numarası taşır; yoksa güncelleyici 'yeni sürüm yok' der ve kurmaz. Kapı kuralları değişmedi.
- S4 kararının kuralı, ölçütü, verisi ve eşikleri değişmedi.
- Doğrulama: tests/test_otonom.py, tests/test_health_ops.py, tests/test_slo.py (önce başarısız), tam test paketi, ruff, CI.

## v0.99.206 – 30.12.2026 (S143, S223: kurulum kapısı git'ten cevap alamazsa kapanır, adı değişen dosyayı da görür)
- Uzak dalın bilgisi 60 saniyede alınamazsa ya da alma başarısız olursa kapı kapanır; eskiden eski bilgiyle açık kalabiliyordu.
- 'Canlı klasör temiz' ve 'paket istisnası yok' satırları, git komutu çalışmazsa artık yeşil olmaz.
- Birleştirme 120 saniyede bitmezse 'sonuç bilinmiyor' yazar (çıkış kodu 3); yeniden denemeden önce uzak dala bakılır.
- Adı değiştirilen güncelleyici ya da yedek dosyası eski adıyla da denetlenir (S223).
- Kapının koşulları, saatleri ve eşikleri gevşemedi; canlıdaki bot kodu değişmedi.
- Doğrulama: tests/test_b005_kapi_akisi.py (önce başarısız), tam test paketi, ruff, CI.

## v0.99.205 – 30.12.2026 (KARARLAR 24: aylık resmî veri dosyaları bota Telegram'dan gönderilebilir)
- Sahibin özel sohbetinden bota gönderilen aylık DataStore dosyası (zip ya da csv) denetlenip gece 02:30 işinin okuduğu klasöre kaydedilir. Başka sohbetten ya da kişiden gelen belge indirilmez.
- Bir ayın tek dosyası olur: aynı içerik ikinci kez kaydedilmez, aynı ayın farklı içerikli ikinci dosyası var olanın adıyla reddedilir.
- 20 MB üstü belge indirilmeden, zip isteyen bir cevapla geri çevrilir. Bozuk, şifreli, aşırı büyüyen ya da adı tanınmayan dosya kaydedilmez; 1 GB'tan az boş yer varsa hiçbir şey açılmaz.
- Dosyalar yalnız kişisel kullanımdadır, yeniden yayımlanmaz. Veri tabanına yazan iş, ölçüm ve eşikler değişmedi.
- Doğrulama: tests/test_telegram_veri.py (önce başarısız), tam test paketi, ruff, CI.

## v0.99.204 – 30.12.2026 (S191, S224: 21:00 özetinin başında tek satır sağlık durumu)
- 21:00 özetinin başlığının altına yeşil ya da kırmızı tek satır gelir: kaybolan mesaj, son rapor, veri günü, kurulan düzeltme (K-132 (6); sahibin 25.12.2026'da onaylayıp 28.12.2026'da teyit ettiği dört alan ve eşikler; KARARLAR 47 madde 2).
- Okunamayan alan 'doğrulanmadı' yazar ve satır kırmızı olur; okunamayan bir şey yeşil görünmez. Satır en çok 20 saniye bekler, özeti ve ilk S4 kararını durdurmaz.
- Aynı bilgi data/saglik_satiri.json dosyasına yazılır; robot buradan okur.
- Giden mesaj arşivi, içinde özel satır ayırıcı (U+2028 gibi) olan bir mesajı ikiye bölüyordu; artık bütün kalır (S224).
- Eşikler onaylanan metindeki gibidir; tarama, puanlama, veri ve ölçüm değişmedi.
- Doğrulama: tests/test_s191_saglik_satiri.py ve tests/test_s224_arsiv_satiri.py (önce başarısız), tam test paketi, ruff, CI.

## v0.99.203 – 30.12.2026 (S146, S148, S150, S195: sessiz kalan hatalar log'a iz bırakır)
- Giden mesaj kopyası yazılamazsa, kayıtlı taramalar okunamazsa, tarama sayacı, seviye bölümü ya da ikinci kur kaynağı başarısız olursa artık log'a bir UYARI satırı düşer. Verilen cevaplar aynı kalır (S146).
- TCMB'nin TÜFE tablosu okunamazsa bir UYARI satırı yazılır; yeniden denemeyi eskisi gibi sonraki rapor yapar (S148).
- Aynı token'la iki bot çalışırsa hata satırı çalışma başına bir kez değil, sürdükçe 10 dakikada bir yazılır; böylece sorunun sürdüğü ya da geri geldiği görülür (S195).
- Araştırma kaydındaki indirme saati her bilgisayarda İstanbul saatidir (S150). Donmuş `load_hourly` değişmedi (K-79).
- Hata satırlarına adres, token ya da mesaj metni yazılmaz. Mesajlar, veri, ölçüm ve eşikler değişmedi.
- Doğrulama: tests/test_iz_birakma_3012.py (önce başarısız), tam test paketi, ruff, CI.

## v0.99.202 – 30.12.2026 (S6, S11, S124: 20:00 denetimi yeni sorunu gizlemez; GitHub'a ulaşılamazsa tek satır gelir)
- 20:00 uyarısı bir denetimin adını ve rengini hatırlıyordu: aynı denetimde süren bir sorun varken çıkan yeni sorun 3 güne kadar haber verilmeyebiliyordu. Artık her sorun ayrı hatırlanır; yeni sorun aynı akşam gelir, süren sorun eskisi gibi 3 günde bir yinelenir.
- GitHub araştırma denetimi 'bilinmiyor'a düşerse 20:00'de tek satır gelir (sahibin 28.11.2026 onayı). Aynı durum 3 gün içinde yeniden yazılmaz.
- Kurulum akşamı eski uyarılar yeniden gelmez: eski kayıt dosyası okunur, tarihleri korunur.
- Denetimlerin kendisi, renkleri, eşikleri, veri ve ölçüm değişmedi.
- Doğrulama: tests/test_scheduler.py ve ilgili denetim testleri (önce başarısız), tam test paketi, ruff, CI.

## v0.99.201 – 30.12.2026 (S221: bot açılırken sohbet kimliğini log'a yazmaz; belge ve test onarımları)
- Botun açılış satırında sohbet kimliği duruyordu; satırı ekrana basan herkes kimliği de basıyordu. Artık satırda yalnız ad ve sürüm var. Sürüm kapısı, 21:00 özeti ve sağlık betikleri satırın yalnız bu bölümünü okur.
- 21:00 özeti, sürüm başlığının içinde parantez varsa (ör. 'S215 (a)') başlığı yarıda kesiyordu; artık bütün yazar (S190).
- Belgelerde sonraki kararlarla değişmiş yerlere tarihli not eklendi: olgunluk ölçütleri, model listesi, S4 karar notu, yol haritası (S218), robot kılavuzundaki kalkmış kuyruk ve kota sınırı (S127), yedek düzeni (S155), altı haftanın dönem kayıtları (S66). Karar ve kayıt belgelerinde eski satırlar silinmedi; robot kılavuzunun iki cümlesi ve OPERATIONS saat tablosunun satırları yenisiyle değişti.
- Cumartesi akşamını deneyen testler gerçek `logs/` klasörüne dosya bırakmıyor (S204). ruff artık `core/reports/` klasörünü de denetler; bulunan içe aktarma sırası ve iki kullanılmayan ad düzeltildi, davranış aynı (S123).
- OPERATIONS saat tablosunda kapanmış görevler 'kapalı' yazıldı (S29); yanıtı kaybolan gönderimin bilerek iki kez gelebileceği yazıldı (S169 A1). Araştırma tablolarında 'XU100 al-tut' satırının adı 03.12'den beri 'XU100 al-tut (fiyat endeksi)'dir; not RESEARCH_LOG'a eklendi (S104).
- Raporların içeriği, veri, ölçüm ve eşikler değişmedi.
- Doğrulama: tests/test_s221_sohbet_kimligi.py ve tests/test_surum_basligi_3012.py (önce başarısız), tam test paketi, ruff, CI.

## v0.99.200 – 30.12.2026 (S207: sürüm kapısı 23:40 kurulumuna izin vermez)
- Kapının 4. satırı 23:40 kurulumunu açık sayıyordu, oysa yazılı kural bu saati kapatıyor. Artık kapı 23:40'ı her gün reddeder; akşamın son kurulumu 22:40'tır.
- Kapı, kurulum saatini CI 25 dakika sürecek varsayımıyla hesaplıyordu; 24.12'den beri gerçek süre 22–36 dakika, 15.12'de 14 dakikalık koşu da var. Artık 13, 25 ve 50 dakika için ayrı ayrı bakar; biri kapalı saate düşerse birleştirme reddedilir.
- Kurulum düşerse güncelleyici sonraki :40'ta kendiliğinden yeniden dener; bunu kapı önleyemez, ayrı iş (S140).
- Yalnız sıkılaştırır: önceden reddedilen hiçbir birleştirme kabul edilmez. Bot, mesajlar, veri, ölçüm ve eşikler değişmedi.
- Doğrulama: tests/test_claude_rules.py ve tests/test_b005_kapi_akisi.py (önce başarısız), tam test paketi, ruff, CI.

## v0.99.199 – 29.12.2026 (S215 (b): 01.01.2027 BIST 100 değişikliği)
- Duyuru 15665: giren ARDYZ, ATATP, GSRAY, ORZAX, RYGYO, SARKY, SKBNK, SMRTG, YEOTK; çıkan AKCNS, ASTOR, BTCIM, ECZYT, EGEEN, ISDMR, KATMR, OTKAR, VESTL. OTKAR ve VESTL sabit listeden çıktı (50 -> 48).
- `/tara` başlığı artık '01.01.2027 dönemi henüz girilmedi' demez. 5 görünümün ölçüldüğü 117 hisselik liste (`universe.csv`) değişmedi.
- Yeni test, BIST 30 üyelik dosyasının her değişiklik gününde 30 hisse verdiğini denetler.
- İçerik v0.99.194 dalındaki (5ca68f2) ile aynıdır, güncel sürümün üstüne taşındı. İlk S4 kararı kayda geçmeden ve S122 (v0.99.198) kurulup bir işlem günü temiz geçmeden kurulmaz.
- Doğrulama: tests/test_s215_bist100_2027.py (önce başarısız), tam test paketi, ruff, CI.

## v0.99.198 – 29.12.2026 (S122: büyük bir fiyat güncellemesi artık kendi kilidine takılmaz)
- Fiyat deposu akşam güncellemesinde kayıtlı mumları ikinci bir bağlantıyla okuyordu. Güncelleme büyüyünce bu okuma kendi açık yazma işlemini 30 saniye bekleyip 'database is locked' ile duruyor, o akşamın bütün güncellemesi geri alınıyordu. Artık okuma aynı bağlantıdan yapılır.
- Olağan akşamlarda bu hiç görülmedi. Dört ya da daha çok seans kaçarsa ya da listeye uzun süredir güncellenmemiş bir hisse girerse görülebilirdi.
- Kaydedilen fiyatlar ve güncelleme sonuçları değişmedi; veri biçimi, ölçüm ve eşikler aynı. 06.12 dalı (001d289) içeriği aynı kalarak güncel sürümün üstüne taşındı. İlk S4 kararı kayda geçmeden kurulmaz (KARARLAR 44).
- Doğrulama: tests/test_s122_store_kilit.py (önce başarısız), tam test paketi, ruff, CI.

## v0.99.197 – 29.12.2026 (S219: akşam özetindeki dal satırı bütün dalları tek seferde okur; okuyamazsa yeşil yazmaz)
- 29.11–28.12 arasındaki 30 akşam özetinin 13'ünde dal satırı 'kontrol edilemedi' yazdı (7 akşam süre aşımı, 6 akşam TypeError). Eskiden her dal için iki ayrı git komutu çalışıyordu; artık bütün dallar tek komutla okunur, yalnız farklı olanlar karşılaştırılır.
- Git hata verirse ya da hiç dal listelemezse satır artık '✅ 0 yerel dal aynı' demez, 'kontrol edilemedi' der. Tanınmayan bir git uyarısında da yeşil yazmaz. Tek bir dal karşılaştırılamazsa o dal adıyla yazılır, ötekiler denetlenmeye devam eder.
- Satırda en çok 10 dal adı yazılır, kalanı sayıyla; önce GitHub'ın ileride olduğu ve gönderilmemiş commit'i olan dallar gelir. Okunamayan dal adıyla yazılmaya devam eder (S154).
- Doğrulama: tests/test_safekeeping.py (önce başarısız; biri gerçek git deposuyla), tam test paketi, ruff, CI. Mesajın öteki satırları, veri, ölçüm ve eşikler değişmedi.

## v0.99.196 – 29.12.2026 (S154: akşam özetindeki dal satırı okunamayan dalı adıyla yazar)
- 05.12 ve 06.12 akşamlarında özetin dal satırı 'kontrol edilemedi (TypeError)' yazmıştı: listelenen bir dal okunurken yoksa denetimin tamamı düşüyordu. Artık o dal 'yerelde okunamadı' diye adıyla yazılır, öteki dallar denetlenmeye devam eder.
- Denetim başka bir hatayla durursa satır hangi git adımında durduğunu da yazar. Dalın neden okunamadığı kanıtlanamadı; düzeltme nedenden bağımsızdır.
- 08.12 dalı (212d823) içeriği aynı kalarak güncel sürümün üstüne taşındı. Başka mesaj, veri, ölçüm ya da eşik değişmedi.
- Doğrulama: tests/test_safekeeping.py (önce başarısız), tam test paketi, ruff, CI.

## v0.99.195 – 29.12.2026 (S215 (a): /tara başlığı endeks üyeliğinin hangi dönemden olduğunu yazar; yalnız metin ve hatırlatma)
- `/tara` başlığı artık 'güncel üyelik' yerine 'BIST 100 (01.10.2026 dönemi üyeliği)' gibi son kayıtlı dönemi yazar. Yeni dönem başlamış ama değişiklikler girilmemişse bunu da yazar. Aynı kural evren=bist30 için de geçerlidir.
- Bakım hatırlatması artık BIST 30 üyelik dosyasını da izler ve `universe.csv`'yi değiştirmeyi istemez (o liste sabittir, K-156); MAINTENANCE, README ve kod açıklamaları da böyle düzeltildi, test listeyi sabitler. Değişiklik olmayan dönem, işlemi `none` olan tek satırla kaydedilir.
- K-64 listesinin açıklaması düzeltildi: liste dondurulmuştur, endeks değişince güncellenmez. Test 30 hissenin hepsini sabitler. Üyelik verisi, taranan hisseler, ölçümler ve eşikler değişmedi. v0.99.194 Ocak üyelik verisidir; S122'den sonra, güncel sürümün üstüne yeniden kurulacak.
- Doğrulama: tests/test_s215a_donem.py (önce başarısız), tam test paketi, ruff, CI.

## v0.99.193 – 28.12.2026 (S214: sabit 30 hisselik listeye artık 'BIST 30' denmiyor; /tara evren=bist30 o günkü gerçek üyeliği tarar)
- Sabit liste (K-64 ve K-68'in listesi, /tara ai) botta ve belgelerde 'K-64 listesi (30 hisse)' diye anılır. Liste, ön kayıtlar ve ölçümler değişmedi.
- /tara evren=bist30 artık data/bist30_uyelik.csv'den o günkü endeks üyelerini okur: 30.11.2026 resmî BIST 30 işareti ve 01.01.2027 değişikliği (duyuru 15665: HALKB girer, ASTOR çıkar). 30 hisse vermeyen kayıt reddedilir. Sonraki dönem değişiklikleri bu dosyaya kaynağıyla eklenir.
- Doğrulama: tests/test_s214_bist30.py (önce başarısız), tam test paketi, ruff, CI.

## v0.99.192 – 28.12.2026 (K-156, yalnız belge: 1.0 tanımına tarihli ek)
- docs/DECISIONS.md K-156: 1.0 ölçütü (a) 3 (tarihsel endeks üyeliği) artık iki testle kanıtlanır (tests/test_tarihsel_uyelik_resmi_yol.py ve tests/test_membership.py). Üç sınırlama açıkça yazıldı: 5 görünümün 117 hisselik sabit evreni, K-64'ün 30 hisselik eğitim listesi (BIST 30 değildir) ve verimi %0,5 ve altındaki temettülerde eski fiyatların düzeltilmemesi.
- Kilitli tanım metni, eşikler, ölçüm ve kod değişmez. Dayanak: sahibin 28.12.2026 onayı. Doğrulama: bağımsız denetçi okuması, tam test paketi, ruff ve CI.

## v0.99.191 – 24.12.2026 (A5: S4 ve S5 bildirimleri her akşam kendi kayıt dosyalarından yeniden kurulur; gönderildi bilgisi kaydın yanındaki işaret dosyasıdır)
- Eskiden S4/S5 mesajları ayrı bir bekleme listesinde (logs/s4_bekleyen_bildirim.json) tutuluyordu; liste ile kayıt ayrışabiliyordu. Artık tek kaynak kayıtların kendisi: core/reports/s4_decision.py her akşam logs/s4_ilk_karar.json ve logs/s5_bildirim.json'dan metni yeniden kurar; Telegram mesajı alınca kaydın yanına '.gonderildi', Telegram reddederse '.reddedildi' işareti yazılır (tam metin s4_reddedilen_<ad>_<tarih>.txt'de kalır). Kayıtlar hiç yeniden yazılmaz; okunamayan kayıt tek ERROR satırıdır ve gönderilmemiş sayılır.
- Taşıma: ilk akşam eski liste bir kez okunur (listede olan gönderilmemiş, okunabilir listede olmayan gönderilmiş, okunamayan liste gönderilmemiş sayılır) ve '<liste>.tasindi' yazılır; liste yoksa da yazılır. Bu yüzden eski bir sürüme dönüp yeniden kurunca geri gelen eski liste hiçbir kaydı gönderilmiş saymaz.
- bot/scheduler.py otonom_summary_job: özet gittiyse ve S4 mesajını Telegram reddettiyse kayıt kenara ayrılır; ağ hatasında ertesi akşam yeniden denenir; başka hata akşamın tek ERROR satırıdır. Özet de gitmediyse S4 hatası ayrı ERROR yazmaz, kayıtlar tek WARNING'de adıyla anılır ve ertesi akşam gider (bağımsız denetim F1 ve F3). Normal akşam WARNING yazmaz.
- Doğrulama: tests/test_a5_tek_kaynak.py (kırmızı başlayan testler; özet ve S4 hata türlerinin bütün eşleşmeleri, taşıma, geri dönüş), elle yapılmış mutantlar öldü; tam test paketi, ruff ve CI. Bağımsız denetçi kurulum öncesi okuması KABUL, iki koşulla (24.12.2026): 1. bu sürüm commit'i (kısa okuması KABUL), 2. kurulum S190'dan sonra ve 06.01.2027'den önce.

## v0.99.190 – 23.12.2026 (S190, yalnız belge: MATURITY güç izleme satırına tarihli düzeltme)
- docs/MATURITY.md 'Açılış / uyku / ağ kesintisi senaryoları testli' satırı 'güç kesintisi izleme kodu yolda' diyordu; güç izleme paketi v0.99.167 02.12.2026 21:45:56'dan beri canlıda (15 dakikada bir bakar; pildeyken şarj %30'un altına inince tek Telegram satırı, %15'in altında bir kez daha, 23:00–07:00 arası susar). Eski metin silinmedi, arkasına tarihli DÜZELTME eklendi; hüküm ve renk (🟡 kısmi) değişmez. 23.12'ye kadar uyarı hiç gitmedi (logda "Power watch:" satırı ve giden mesaj kaydında (aylık arşivleriyle) pil uyarısı yok).
- Kod değişikliği yok; tests/test_guc_izleme.py belge dizesinde gece için 'logged only' yazıyordu, oysa gece uyarı ve pil yüzdesi loglanmaz, yalnız zamanlayıcının iş satırları yazılır (bağımsız okuma 23.12): metin düzeltildi. Doğrulama: tam test paketi ve CI.

## v0.99.189 – 23.12.2026 (S189 (4): çıktı yazan her komut önce utf8_output çağırır; yönlendirilen çıktıda ölmez)
- Windows'ta yönlendirilen stdout (dosya, zamanlanmış görev) cp1254 kullanır; çıktısında bu kodlamada olmayan işaret (ok, uyarı işareti) olan bir komut ilk satırında UnicodeEncodeError ile ölüyordu (S189'da research.main böyle bulundu, yalnız o düzeltilmişti). Artık python -m ile çalışan ve yazdıran 12 core komutunun main() işlevi ilk iş olarak utf8_output() çağırır (backtest: candidates, diagnose, expectations, history, reliability, run, scenarios; market: calendar, crosscheck, membership, quality; research: tahmin_defteri).
- 23.12 bağımsız denetimi: koruma testi yalnız main içindeki doğrudan print'e bakıyordu; argparse (--help), yazdıran bir yardımcı ya da sys.stdout.write önce yazarsa görmüyordu. Kural sıkılaştı: çıktı yazan bir modülde utf8_output, main'in yaptığı İLK çağrıdır (takma adla içe aktarma da tanınır). Bu kurala uymayan iki yer düzeltildi: core/reports/verify.py (argparse önceydi; yardım metni bugün ASCII olduğu için ölmüyordu) ve scripts/bildir.py (mesajı göndermeden önce yazdırıyordu; güncelleyici UTF-8 ortamla çağırdığı için canlıda etkilenmiyordu, çıktısı yönlendirilerek elle çalıştırıldığında emoji'li mesaj gönderilmeden ölüyordu). Koruma testi scripts/bildir.py'yi de tarar.
- Koruma testinin kendisi de sınanır: yapay modüllerde print, argparse, yardımcı ve sys.stdout.write önce gelince kırmızı, utf8_output önce gelince yeşil; incelenen komut sayısı en az 15. Kapsam: core altında `__main__` bloğu ve main işlevi olan modüller ve scripts/bildir.py; çıktıyı yalnız başka bir modülün yardımcısıyla, pprint, json.dump(sys.stdout) ya da parse_known_args ile yazan bir modülü ve koşullu çağrıyı görmez (bugün core'da böyle bir komut yok). Bu 14 komutun main'i bot içinden çağrılmaz; pythonw altında stdout None iken utf8_output hiçbir şey yapmaz.
- 17.12 yan oturumunun dalı (claude/utf8-koruma-canli-1812: 1c529b5, a717cc7) v0.99.188'in (A4) üstüne cherry-pick -x ile taşındı. Doğrulama: yeni tabanda düzeltmeden önce 2 kırmızı (koruma listesi 12 dosya, history cp1254 borusunda ölüyor), sonra 3 yeşil; denetim sonrası sıkı kural verify.py ve bildir.py'de kırmızı (0dc1bde), düzeltmeyle 6 test yeşil; tam test paketi ve CI.

## v0.99.188 – 23.12.2026 (S169 A4 ve Z59: işin BadRequest'i ERROR satırı; 'Message is not modified' WARNING kalır)
- A4: zamanlanmış bir işin mesajını Telegram kalıcı olarak reddederse (BadRequest) bot/handlers.py artık bunu işin adıyla bir ERROR satırı yazar; eskiden ağ kesintisi gibi WARNING yazıyordu ve kapı ile gün sonu kontrolü görmüyordu (Forbidden ve RetryAfter gibi, S68). Z59: 'Message is not modified' (düzenleme bir şey değiştirmedi, kayıp yok) WARNING kalır.
- Ağ hataları (TimedOut, NetworkError, 502) WARNING kalır. 23.12 bağımsız denetimi: 03.11-23.12 canlı loglarında işin BadRequest'i hiç görülmedi; A4 hiçbir normal akşamı kapı satır 2'de kapatmazdı.
- 17.12 dalının iki commit'i (80d25e9, 55f275b) v0.99.187'nin üstüne cherry-pick -x ile taşındı. Merkez 17.12 08:16 koşulu: A4 ve A6 ayrı akşamlarda, her biri kendi sürümü ve kapısıyla; A6 sonraki sürümdür. A5 (S4 bekleyen dosyası) iki denetim turunda yeni kayıp yolları verdiği için yeniden tasarıma ayrıldı, bu pakette yok.
- Doğrulama: tests/test_s68_is_adi.py düzeltmeden önce 1 kırmızı (BadRequest ERROR olmalı), sonra 6 yeşil; Z59 testi eski kodda da yeşildir (eskiden hepsi WARNING'di), A4'ün 'not modified'ı ERROR'a çevirmesini önler; tam test paketi ve CI.

## v0.99.187 – 23.12.2026 (S178: 21:00 robot özeti dönen günlükteki kurulumu da görür)
- Hata: günlük 5 MB'ta dönünce önceki sürümün başlangıç satırı quantbist.log.1'de kalıyordu; 21:00 özeti yalnız quantbist.log'u okuduğu için o günkü kurulumu "Bugün kurulum yok" diye yazıyordu (15.12'de v0.99.181 kurulumu böyle kaçtı).
- Düzeltme: özet, dönen günlükleri eskiden yeniye (quantbist.log.5 … .1) ve en son quantbist.log'u okur. Dönen dosya sayısı logger.py backupCount ile aynıdır; bir test ikisini eşit tutar.
- 17.12 dalındaki iki commit (3f1c78e, 054a2b5; bağımsız denetim KABUL) v0.99.186 paketinin ucunun (fdca1f1, 23.12 20:49'da kuruldu) üstüne cherry-pick -x ile taşındı; kurulum belge paketinden sonra. Botun başka davranışı değişmez.
- Doğrulama: tests/test_otonom.py düzeltmeden önce 2 kırmızı, sonra yeşil. 23.12 bağımsız denetimi iki test boşluğu buldu (dönen dosyaların okunma sırası ve hepsinin okunması; okuma aralığını bozan üç değişiklik yeşil kalıyordu); iki yeni test eklendi, üçü de artık kırmızı. Tam test paketi ve CI.
- Not (v0.99.186): o paketin ucu fdca1f1, belge commit'lerinin (1bf1997) üstünde yalnız test değiştiren 7 commit de taşır: -rfE (726b713), temettü düzeltmesi testleri (bcc4284) ve %0,5 sınırı (fdca1f1), resmî araştırma yolunun tarihsel üyelik testi (aff39d3, 6875b80, affb915), test_write_guard kararlılığı (7123c2b). v0.99.186 girdisi yalnız -rfE'yi yazıyordu; botun davranışı değişmez.

## v0.99.186 – 23.12.2026 (belge birimi: K-143–K-155 kayıtları, ANAYASA v1.3, MATURITY ve ders defteri)
- Yalnız belge; kod ve botun davranışı değişmez. 18–22.12 belge dalının (claude/belge-kararlar-1812) 12 commit'i canlı uca cherry-pick -x ile taşındı.
- DECISIONS: K-143 (sahibin 18.12 kararları), K-144 (K-134 koşu planı eki), K-145 ve K-152 (ANAYASA Md. 9, 13 ve 7 yürürlükte), K-147 (QuantBIST 1.0 tanımı kilitli), K-151 (DSR sayımı, C), K-153 (gündelik kararlar ve eki), K-154 (K-134 sonucu: Geçti), K-155 (sahibin 22.12 sözü: K-136 eki, yalnız bu ölçüm için holdout istisnası, K-135 için B; canlı sistem değişmez).
- ANAYASA arşiv kopyaları (18, 19, 21.12), MATURITY, DERS_DEFTERI ve RESEARCH_LOG (K-134 'yeniden ölçüm' kaydı).
- Test aracı: pyproject'e addopts "-rfE"; sessiz (-q) koşuda da düşen testin adı özet satırında yazılır (23.12 gece bir tam koşuda '1 failed' görüldü, adı kayboldu; sonraki 4 koşu temiz). tests/test_pytest_hata_adi.py önce kırmızı.
- Doğrulama: tam test paketi ve CI.

## v0.99.185 – 22.12.2026 (B1 ve WF düzeltmeleri, kapı satır 2'nin 22.12 tek seferlik istisnası)
- B1 (K-143 (3), K-148 (2)): a3 H1 satırları D1 evreninden; eski satır ileriye bakan bilgi satırı olarak kalır. 27.10.2026 resmî H1 kararı (KIRMIZI) değişmez.
- WF (DUZELTME_ESLEME_2012 madde 6): history.csv, yürüyen ileri testin seçtiği parametreleri de yazar.
- Kapı satır 2 (sahip 22.12, koordinatör oturumu: "İstisna veriyorum"): 22.12.2026 18:33:42 __main__ "Screen subscriptions failed" ERROR satırı (kısa DNS kesintisi, getaddrinfo 11002), yalnız canlı sürüm 7bdbee1 iken ve saniyesi, kaynağı ve mesaj metni aynıysa sayılmaz. S195 gibi ilk kurulumdan sonra etkisizdir; öteki satırlar ve öteki ERROR'lar aynen geçerli. İstisnalar artık bir listede; S195'in bağı değişmedi.
- Doğrulama: `tests/test_dns_2212_kapi_istisna.py` (önce kırmızı: 3 test, mesaj bağı için 1 test daha), `tests/test_s195_kapi_istisna.py`, tam test paketi ve CI.

## v0.99.184 – 18.12.2026 (ölçüm hattı D1–D4 ve kapı satır 2'nin tek seferlik S195 istisnası)
- Ölçüm hattı (ölçüm dalı f85fb7e'nin değişiklikleri canlı sürümün üstüne taşındı): B-009 (hisse evreni yalnız 02.11.2026 öncesi mumlarla, D1), B-007, B-034, B-008 için kapalı "her ay eşit ağırlık" anahtarı; S105, S106 (sıfır ya da eksi fiyatlı mum depoya yazılmaz); geçmiş veri testlerinde son gün açık kalan pozisyonun satış maliyeti eğride (K-135). Botun günlük sinyalleri değişmez; /performans raporuna "D1 evreni" ek sütunu gelir.
- Kapı satır 2 (S195, sahibin 18.12 G cevabı, 1. seçenek): 17.12.2026 15:35:36 bot.handlers ERROR satırı, yalnız canlı sürüm 4da1da7 iken sayılmaz. İlk kurulum canlı SHA'yı değiştirdiği için istisna ondan sonra etkisizdir; öteki satırlar ve öteki ERROR'lar aynen geçerli. Kapı çıktısı istisnayı "tek seferlik istisna 1 (S195 …)" diye yazar.
- Doğrulama: `tests/test_s195_kapi_istisna.py` (önce kırmızı: 5 test), tam test paketi ve CI.

## v0.99.183 – 15.12.2026 (belge birimi: Z49 olumlu kurallar, ders defteri aktarımı, güncel tur takvimi ve olgunluk)
- Z49 (sahibin KARARLAR 27'si): kuyruk boşsa olgunluk satırı açan iş seçilir; yeni hata yoksa akşam tekrarı kanıtlı tek satır (K-141 eki: yalnız "Kanıt:" doluysa ve o gün yeni hata yoksa); paket dışı notu.
- `docs/DERS_DEFTERI.md`: taslağın 78-136. satırları aktarıldı (aktarım notu 5).
- `docs/OPERATIONS.md` ve `docs/OTONOM_KURALLAR.md`: 11.12'den beri robot turları 07:00, 22:15 ve hafta sonu 13:00; 19:15 günlük bakım kapalı; kuyruk sınırının 06.12'de kalktığı notu.
- `docs/MATURITY.md`: son ölçüm 14.12 (~%77), SLO serisi 2/4, iki kaynak 4/4 tutuyor. Puan değişmedi.
- Yalnız belge ve kılavuz; kod değişmedi.

## v0.99.182 – 15.12.2026 (Z25, K-141: akşam tekrarı gün sonu sinyalinden önce AAR kapısını koşturur)
- Akşam tekrarı kılavuzu (`.claude/skills/aksam-tekrari/SKILL.md`) gün sonu sinyalinden önce `sistem_kontrol.py --aar` kapısını ister; deneme günü satırı zorunlu; yeni 7 günlük deneme (K-141, K-122 ile hizalı).
- Test: `tests/test_z25_aksam_aar_kapisi.py` (kılavuzdaki kuralların ters çevrilmesini yakalar).
- İçerik f140185, 772abe3 ve 2b43aa4 ile aynı (cherry-pick -x; DECISIONS'ta K-142'nin altına K-141 bölümü); v0.99.181 üstüne yeniden kesim.

## v0.99.181 – 15.12.2026 (A3: gönderilemeyen kritik uyarı 'söylendi' sayılmaz; B-002 ile aynı sınıf)
- Bağımsız okuma (10.12.2026) bulgusu A3: koruma altındaki bir işin kritik uyarısı Telegram'a gönderilemezse iş artık 'bildirildi' diye işaretlenmez; bir sonraki çalışmada yeniden denenir (`core/infrastructure/retry.py`, `bot/scheduler.py`).
- Önce kırmızı test: `tests/test_guarded_isaret_gonderimden_sonra.py` eski kodda başarısızdı.
- İçerik c339ca6 ile aynı (cherry-pick -x); yeniden kesim v0.99.180 üstüne (merkez 11.12: güvenli, tek başına paket).

## v0.99.180 – 12.12.2026 (güvenlik taraması: iki paket yükseltmesi, K-142; af4a650'nin .179 üstüne yeniden kesimi)
- Haftalık güvenlik taraması (pip-audit) 16.11'den beri kırmızıydı. Sahibin 05.12 onayıyla (K-142) kilitte yalnız iki paket yükseltildi: `opentelemetry-api` 1.45.1 → 1.45.2 (GHSA-mf5v-w3w3-f6cg) ve `soupsieve` 3.0.4 → 4.0.1 (GHSA-mmhr-3c5m-f64f).
- Proje kodu iki paketi de doğrudan kullanmıyor. K-64 ölçümü ve `/tara ai` modeli etkilenmez.
- K-79 dondurma testinde yalnız paket kilidinin özeti güncellendi; dondurulmuş diğer parçalar değişmedi.
- Yeni test `tests/test_lock_advisories.py`: kilit bu iki paketin düzeltilmiş sürümünün altına inemez. Test eski kilitte kırmızıydı.
- Doğrulama: yeni kilitle kurulan geçici ortamda tam test ve ruff geçti; `pip freeze` çıktısı kilitle aynı.
- Paket kilidi değiştiği için kapıda TEK BAŞINA kurulur. Güncelleyici yeni paketleri önce geçici ortamda dener, sonra canlıya kurar.
- Yeniden kesim (12.12.2026, merkez kararı): içerik af4a650 ile aynı (5e0116f cherry-pick -x); yalnız sürüm numarası v0.99.179 test paketinden sonra v0.99.180 oldu.

## v0.99.179 – 10.12.2026 (test paketi: B-005, B-016 ve denetim testleri; K-138 dolum kuralı anahtarı, varsayılan kapalı)
- Kapsam: B-005 (kurulum kapısının ve güncelleyicinin akışı sahte ortamda uçtan uca), B-016 (build_app bağlantıları), B-010, B-014 (bütün test takımı için ağ koruması), B-017, B-018, B-019, B-020, B-035, B-050, B-051, B-052 testleri; K-138 / B-031. İçerik `claude/b050-b052-0212` dalının 16d9fc3 ucu (baaaf21 üstünde, 24 commit). B-038 (2875619) bu pakete girmez, ayrıca değerlendirilir.
- Ürün kodu: K-138 / B-031 için `core/market/fills.py` (dolum kuralının tek tanımı, yeni) ve `respect_limit_locks` anahtarı (`core/reports/forward.py`, `core/screen/card.py`, `core/backtest/expectations.py`). Anahtar varsayılan olarak kapalı; kayıtlı puanlama değişmez. Hiçbir ölçüm çalıştırılmadı. Ayrıntı her commit'in notunda.
- `pyproject.toml`: pytest `allow_network` işareti (B-014).
- Bu sürüm commit'i yalnız sürüm dosyalarını ve RESEARCH_LOG notunu değiştirir; tam test ve ruff bu uçta koşulur.

## v0.99.178 – 02.12.2026 (zincir birim 11: S3 sayacı ve olgunluk başlığı, onarım haftası, ders defteri aktarımı, haftalık özet testi)
- K-116 EK (02.12.2026): /tara şablon karneleri sahibin kararıyla K-116'dan muaf; 2023-08 – 30.10.2026 sonuçları görülmüş sayılır (merkez denetimi 01.12 bulgu 1). Yalnız belge; sürüm değişmedi.
- Zincir birim 11; kapsam Z23, Z24, S76. İçerik `cherry-pick -x 9d9442d..531ed2d` ile .171 üstüne alındı; 4 commit: ders defteri satır 45–77 ve kapı kontrol maddeleri (S22, yalnız belge), MATURITY S2 satırları (yalnız belge), S3 sayacı 20.11'den ve olgunluk başlığı (Z23) ile OPERATIONS 0a onarım haftası 30.11–06.12 (Z24), B-001'in Pazar haftalık özetini de yeniden denediğini gösteren test.
- Ürün kodu değişmez: yalnız belgeler ve bir test dosyası (`tests/test_b001_haftalik_ozet_tekrari.py`).
- Bu sürüm commit'i yalnız sürüm dosyalarını değiştirir. Özgün uca (531ed2d) göre fark yalnız .171'in dosyaları ve sürüm dosyaları; tam test ve ruff bu uçta koşulur.

## v0.99.177 – 02.12.2026 (zincir birim 10: Grup B ön kayıtları K-133..K-140, yalnız belge)
- Zincir birim 10; kapsam Grup B belgeleri; Z22. İçerik `cherry-pick -x 08725d0..9d9442d` ile .171 üstüne alındı; 4 commit, yalnız belge.
- Grup B ön kayıt taslakları K-T2..K-T7; sahip onayıyla DECISIONS'a K-133..K-139 ve K-140 (K-139 eşiği yüzde 5, K-139 yürürlükte); KARAR_DEFTERI'ne yalnız ekleme satırları; koordinatör notu. Ölçüm çalıştırılmadı.
- Bu sürüm commit'i yalnız sürüm dosyalarını değiştirir. Özgün uca (9d9442d) göre fark yalnız .171'in dosyaları ve sürüm dosyaları; tam test ve ruff zincir ucunda (birim 11) koşulur.

## v0.99.176 – 02.12.2026 (zincir birim 9: yfinance kütüphanesinin ERROR satırı kapı satır 2'yi kapatmaz)
- Zincir birim 9; kapsam B-040; Z16. İçerik `cherry-pick -x 110387b..08725d0` ile .171 üstüne alındı; 1 commit.
- B-040: kapı satır 2, logger adı yfinance ya da onun altı olan ERROR satırını "dış kaynak ERROR n" diye sayar ve kapanmaz; botun kendi ERROR satırı yine kapatır, mesaj metni karar vermez (KARARLAR 16). Değişen: `scripts/surum_kapisi.py`, surum-kapisi kılavuzu, OPERATIONS ve yeni test.
- Bu sürüm commit'i yalnız sürüm dosyalarını değiştirir. Özgün uca (08725d0) göre fark yalnız .171'in dosyaları ve sürüm dosyaları; tam test ve ruff zincir ucunda (birim 11) koşulur.

## v0.99.175 – 02.12.2026 (zincir birim 8: XU100 mumu olmayan seans yine rapor ve tarama günü, token log'a girmez)
- Zincir birim 8; kapsam K-129, B-006; S59, S67–S69. İçerik `cherry-pick -x 65fcdc6..110387b` ile .171 üstüne alındı; 5 commit: DECISIONS K-132 ve P1 durumu (yalnız belge), S68, S67, S69, B-006.
- S68: bir işin reddedilen gönderimi işin adıyla ERROR satırı yazar. S67: bot açılışında reddedilen token log'a ve stderr'e ulaşmaz. S69: "bot" sözcüğüne bitişik yazılan token log satırında ve doğrulama raporunda kalmaz.
- B-006 / K-129: hisselerin en az %98'inde beklenen seans varken XU100 mumu yoksa (25 Aralık) gün yine rapor ve tarama günüdür; rapor ve /tara "XU100 eksik" der. Özgün commit notu: Grup B, kapıdan önce canlıya girmez (K-129, KARARLAR 12).
- Bu sürüm commit'i yalnız sürüm dosyalarını değiştirir. Özgün uca (110387b) göre fark yalnız .171'in dosyaları ve sürüm dosyaları; tam test ve ruff zincir ucunda (birim 11) koşulur.

## v0.99.174 – 02.12.2026 (zincir birim 7: gönderilemeyen iş mesajı iş adıyla yazılır, uyanıştan sonra 20:00 kontrolü bekler)
- Zincir birim 7; kapsam B-060, B-036; S64. İçerik `cherry-pick -x 14db67b..65fcdc6` ile .171 üstüne alındı; 2 commit: B-060, B-036.
- B-060: bir işin gönderilemeyen mesajı her seferinde işin adıyla bir WARNING satırı yazar; 10 dakikalık sınır iş hatalarını artık gizlemez. B-036: uyanıştan hemen sonra 20:00 kontrolü bir kez 15 dakika bekler; 02:30 resmî fiyat içe aktarımı uyanınca geç başlayabilir (LATE_START).
- Bu sürüm commit'i yalnız sürüm dosyalarını değiştirir. Özgün uca (65fcdc6) göre fark yalnız .171'in dosyaları ve sürüm dosyaları; tam test ve ruff zincir ucunda (birim 11) koşulur.

## v0.99.173 – 02.12.2026 (zincir birim 6: bot mesajı ağ hatasında yeniden dener, gönderildi işareti Telegram aldıktan sonra)
- Zincir birim 6; kapsam B-001, B-002; S55. İçerik `cherry-pick -x 5b154e6..14db67b` ile .171 üstüne alındı; 3 commit: DECISIONS K-128..K-131 ve rapor durumu (yalnız belge), B-001, B-002.
- B-001: botun kendi mesajları ağ hatası ya da zaman aşımında yeniden denenir (toplam 3 deneme). B-002: uyarı, S4/S5 bildirimi ve pil uyarısı ancak Telegram aldıktan sonra gönderildi sayılır; her mesaj ayrı gönderilir.
- Bu sürüm commit'i yalnız sürüm dosyalarını değiştirir. Özgün uca (14db67b) göre fark yalnız .171'in dosyaları ve sürüm dosyaları; tam test ve ruff zincir ucunda (birim 11) koşulur.

## v0.99.172 – 02.12.2026 (zincir birim 5: Telegram hatasında token sızmaz, testler gerçek .env'i almaz)
- Zincir birim 5; kapsam B-003, B-004; S56, S57. İçerik `cherry-pick -x 171fa9e..5b154e6` ile .171 üstüne alındı (taban 06f2d56); 3 commit: 28.11 denetim raporu (yalnız belge), B-003, B-004.
- B-003: Telegram'ın 4xx yanıtı bot token'ını artık log'a, `logs/runs.csv`'ye ve sohbete taşımaz. B-004: test takımı kurulum klasöründeki gerçek `.env`'i almaz.
- Bu sürüm commit'i yalnız sürüm dosyalarını değiştirir. Özgün uca (5b154e6) göre fark yalnız .171'in dosyaları (`core/backup.py`, `tests/test_backup_restore.py`) ve sürüm dosyaları; tam test ve ruff zincir ucunda (birim 11) koşulur.

## v0.99.171 – 27.11.2026 (yedek listeleme: manifestsiz zip komutu durdurmaz)
- `python -m core.backup --list`, manifesti olmayan zip'i (depo dışı kopya quantbist_depo_disi_*.zip) 'doğrulanamadı' diye yazar ve listelemeye devam eder; 23.11'den beri hatayla duruyordu (ders defteri 23.11, kuyruk 9, KUSURLAR S33).
- Yedek dosyasına dokunduğu için TEK BAŞINA kurulur: hafta sonu, aynı SHA'da dr-drill başarılı, son komut sahipte (KARARLAR 2). Önceki dallar fed5723 ve 6f17f79 bunun yerine geçti, kullanılmaz.

## v0.99.170 – 27.11.2026 (belge onarımları: belge haritası, OPERATIONS saatleri, ARS-1 kapsamı, ders defteri atfı)
- K-126 (sahibin eksik ve kusur talimatı) ve K-127 (sahibin sistem kontrolü talimatı, 28.11) DECISIONS'a yazıldı; K-115 uygulama öncesi denetim notu (docs/K115_DENETIM_NOTU.md); CHANGELOG'da yalnız CR ile ayrılmış 5 satır CRLF oldu (S19).
- docs/BELGE_HARITASI.md son hali (K-102) ve yapım planı; 25.11 sözü kaçmıştı (DUZELTME S31).
- OPERATIONS §0: hazırlık turları, merkez gözetimi, gelişim döngüsü ve gün sonu kapanış saatleri tabloya girdi (hazırlık kuyruğu 3, S29).
- ARASTIRMA_STANDARDI: ARS-1 yalnız a5 ve sonrasına; a4'e yalnız tarihli ek (K-28, K-119; hazırlık kuyruğu 2, S29).
- Ders defteri: kayan satır atfı düzeltildi (S30). CLAUDE.md ve OTONOM_KURALLAR robot günlüğünü 11.11'den beri tutulmayan docs/ROBOT_LOG.md diye gösteriyordu; asıl kayıt cikti\OTONOM_RAPOR.md (Ö65, KUSURLAR S42, 28.11). Yalnız belge, kod değişmedi.

## v0.99.169 – 27.11.2026 (onarım: 21:00 özetinde eski 'sıradaki iş', ders defteri aktarımı)
- 21:00 özeti, 2 günden eski ve güncellenmemiş 'sıradaki iş' kaydını tarihiyle ve ⚠️ ile gösterir; 26.11 özeti 18.11'in işini yarının işi gibi göstermişti (DUZELTME S26).
- Ders defteri: taslak satır 31–44 aktarıldı (DUZELTME S22). Belge değişikliği.
- Kurulum sırası: 55fb360 → cf53e30 → 7ed59aa → bu sürüm; birer birer, kapı satır 3 ✅ olunca.

## v0.99.168 – 27.11.2026 (onarım: log döndürmesinden sonra kapı botu görmüyordu)
- Bulgu (27.11): `quantbist.log` 27.11 04:50'de döndü; 22.11 başlangıç satırı `quantbist.log.1`'de kaldı. Kapı yalnız yeni dosyayı okuduğu için satır 2 sağlıklı bota 'başlangıç satırı yok' dedi; satır 5 kurulum sayısı da aynı satırlardan geliyor.
- `scripts/surum_kapisi.py`: yeni `read_bot_log`, döndürülmüş dosyaları eskiden yeniye okur. Kapı ölçütleri değişmedi. Bot davranışı değişmez (araç).
- Doğrulama: önce başarısız test (`tests/test_surum_kapisi_log_dondurme.py`, 3 test), sonra kod.

## v0.99.167 – 25.11.2026 (güç izleme: pilde ve düşükken sahibe tek satır)
- Tekrar eden hata (19.11, 21.11, 24.11): bilgisayar pilde kalıp uyudu, rapor ve nabız kayboldu. Yeni `core/infrastructure/power.py` (Windows `GetSystemPowerStatus`, ctypes, yeni bağımlılık yok) ve `bot/scheduler.py` `power_job`: 15 dakikada bir bakar. Pilde ve %30 altındaysa tek Telegram satırı ("Bilgisayar pilde, %N; prize takın"); %15 altında bir kez daha. Prize takılınca yeni döngü. 23:00–07:00 arası mesaj gitmez (tüketilmez: 07:00'de hâlâ pildeyse gider). Okunamayan durum sessiz kalır.
- Sürüm 0.99.167: kapı dalı cc2a38b (v0.99.166) ile çakışmasın diye; o dal önce girerse bu dal onun üstüne yeniden kurulur. Dokunulan dosyalar kapı koşulu 7 (ALONE) listesinde DEĞİL.
- Doğrulama: önce başarısız test (`tests/test_guc_izleme.py`, 10 test), sonra kod; yerel tam test aşağıdaki turda.

## v0.99.166 – 24.11.2026 (onarım kuyruğu 3: kapı satır 1, `head_sha` sorgusu boşsa dal sorgusuyla eşleştirme)
- `scripts/surum_kapisi.py`: `head_sha` sorgusu CI çalışması döndürmezse kapı, SHA'yı içeren uzak dalın (`git branch -r --contains`) çalışmalarını sorgular ve `head_sha` eşleşmesini kendisi yapar. Sahte bir ❌ "CI çalışması yok" kurulumu geciktirmesin (bulgu 8). Başarısız ya da başka SHA'nın çalışması hiçbir zaman yeşile çevrilmez.
- Doğrulama: `tests/test_surum_kapisi_ci_yedek.py` düzeltmeden önce 2 başarısız, sonra 4/4 geçti; kapı testleri 16/16, ruff temiz. Bot davranışı değişmez (araç).

## v0.99.165 – 22.11.2026 (yedek: yeni yalnız-ekleme kayıtları ve sayaç günlükleri; TEK BAŞINA kurulur)
- `core/backup.py`: `data/tahmin_sonuclari.csv`, `filtre_kayitlari.csv`, `filtre_sonuclari.csv` ile `logs/heartbeats.csv` ve `logs/runs.csv` ne git'te ne günlük yedekteydi (19.11 denetimi #5). Artık `PERSONAL_FILES` içinde; `logs/` dosyaları yedekte `logs/<ad>` olarak durur ve geri yüklemede `data/`'ya değil `LOG_DIR`'e döner.
- Bu sürüm **tek başına** kurulur: `core/backup.py` kapının TEK BAŞINA dosyasıdır (koşul 7). Commit `claude/yedek-kayitlar-1911` dalındaki ed638b3'ün `cherry-pick -x` kopyasıdır, canlı v0.99.164 (d81762c) üzerine yeniden hazırlandı; eski d782c62 kullanılmaz.
- Doğrulama: yedek testi düzeltmesiz 2 başarısız (asıl dal kaydı), düzeltmeyle geçti; yerel tam test 2070 geçti/2 atlandı, ruff temiz.

## v0.99.164 – 21.11.2026 (K-122: akşam tekrarı kılavuzu; bulgu 13: gün sonu sinyali 23:40'tan önce)
- Yeni proje kılavuzu `.claude/skills/aksam-tekrari/SKILL.md`: K-117 akşam tekrarının adımları (kanıt, AAR dört soru, sınıflama, 5 neden, DERS_DEFTERI yalnız ekleme, koruma, kontrol maddesi, 1/7/30 gün kontrolleri, hata bütçesi, önce onarım listesi, kayıt, bildirim). Kılavuz tarih ve saat içermez, OPERATIONS ve OTONOM_KURALLAR'a işaret eder; saatler `Get-Date` ile okunur. OPERATIONS §0 ve §0a ile `robot` kılavuzuna "yöntem: `aksam-tekrari` kılavuzu" atfı eklendi; kural değişmedi.
- Bulgu 13: OPERATIONS §0'a "Gün sonu sinyali (K-122)" satırı. GÜN SONU HAZIR 23:40'tan önce yazılır; sağlık doğrulaması bekliyorsa sinyal ertelenmez, "doğrulama 07:00 turunda" notuyla yazılır. 7 günlük deneme K-122'de.
- Doğrulama: `tests/test_ogrenci_dongusu.py`'ye 7 test eklendi (tarih/saat koruyucusunun kendisi, ön bilgi, tarih/saat yok, Get-Date zorunlu, gün sonu sinyali satırı, atıflar, K-122 kaydı); düzeltmeden önce 6 başarısız, sonra hepsi geçti; tam test ve ruff dal kaydında.
## v0.99.163 – 21.11.2026 (bulgu 7: canlı yol kancası göreli yola yazmayı da yakalar; K-117 defter aktarımı)
- Canlı yol kancasının (`canli_koruma.py`, PreToolUse) depo kopyası `scripts/hooks/` altına girdi. Çalışma klasörü canlı kurulumken (ya da komut `cd`/`Set-Location` ile oraya geçiyorsa) yapılan göreli yola yazma artık reddedilir. Kapsam: yönlendirme (`>`, `>>`), `Set-Content`/`Out-File`/`New-Item`/`tee`/`touch` ve benzerleri. Okuma, `2>$null`, `2>&1` ve başka mutlak klasörlere yazma serbest kalır. 19.11'deki boş `tests/test_research_workflow_pause.py` dosyası bu yoldan yazılmıştı. Etkin kanca depo dışındadır (`QuantBIST-araclar\hooks`); kopyalama kurulumdan sonra ayrı bir adımdır.
- `docs/DERS_DEFTERI.md`: taslağın 14 satırı aynen aktarıldı, 15. satır eklendi (hafta sonu robot turları izin onayı beklerken kesildi). OPERATIONS'a 23–29.11 onarım haftası, KAPI_KONTROL_LISTESI'ne ".git'siz deneme kopyası" maddesi yazıldı. S3 kaydına 21.11 güç olayları eklendi (müdahale değil).
- Doğrulama: yeni kanca testi önce 13 başarısız, düzeltmeden sonra 36 geçti; eski kanca testleri yeni kancayla 3/3 geçti; tam test ve ruff dal kaydında.
## v0.99.162 – 21.11.2026 (bulgu 14: tam SHA testleri güncelleyicinin deneme kopyasında da geçer)
- v0.99.161'in (bulgu 8: kapı kısa SHA'yı `git rev-parse` ile tama çevirir) iki testi projenin kendi deposunun HEAD'ini okuyordu; güncelleyicinin `.git`'siz deneme kopyasında boş döndü ve v0.99.161 dört turda (08:40–11:40) kurulmadı. Testler artık kendi geçici deposunu kurar; koruma testi dosyayı `.git`'siz bir kopyada çalıştırır (güncelleyici koşulunun taklidi).
- Doğrulama: eski test `.git`'siz kopyada 2 başarısız (güncelleyici kaydıyla aynı), yeni test 5 geçti; tam test ve ruff aşağıdaki dal kaydında.

## v0.99.160 – 19.11.2026 (K-119: Ana Plan v1 onayı, yalnız belge)
- DECISIONS K-119 ve KARAR_DEFTERI satırı: sahibin Ana Plan v1 onayı ve uygulama yorumu (ön kayıtlar değişmez, eşikler yalnız yeni ön kayıtlara, F2 a5 tarihi açık soru).

## v0.99.159 – 19.11.2026 (K-118: sahibin kalıcı yetki devri, yalnız belge)
- DECISIONS K-118 ve KARAR_DEFTERI satırı: teknik, operasyonel, kayıtlı plana uygun araştırma ve planlama işlerinde sahipten ayrıca onay beklenmez; para/hesap/token, ANAYASA, eşik ve ön kayıt onayı, geri alınamaz silme sahipte kalır. Doğrulama: tam test 2018 geçti, ruff temiz.

## v0.99.158 – 19.11.2026 (K-117: öğrenci döngüsü, yalnız belge)
- DECISIONS K-117 ve KARAR_DEFTERI satırı: her akşam tekrar (AAR), önce onarım, düzeltme + koruma, 1/7/30 gün yeniden kontrol, aşama kapısı, hata bütçesi (eşikler varsayılan).
- OPERATIONS §0 saat satırları ve §0a; OTONOM_KURALLAR "Öğrenci döngüsü (K-117)" bölümü.
- Yeni `docs/DERS_DEFTERI.md` (boş tablo, yalnız ekleme) ve `docs/KAPI_KONTROL_LISTESI.md` (boş liste).
- Test: `tests/test_ogrenci_dongusu.py` (önce kırmızı; defter başlığı ve sütun sayısı, dosyalar, bağlantılar).

## v0.99.157 – 19.11.2026 (K-116: haftalık araştırmanın kural testleri 18.12'ye kadar durur)
- `research.yml`: strateji araştırması (üç adım), Aşama 3, a4 ve aday kurallar `if: false  # K-116` ile durdu; fiyat ve USD/TRY adımları çalışıyor. Rapor dosyalarına gerekçe satırı yazılıyor, iş yeşil bitiyor.
- a4 ön kaydı ve 27.04.2027 taraması değişmedi; a4 ay sonu kalıbı kararı 18.12 paketinde (DECISIONS K-116 notu).
- Test: `tests/test_research_workflow_pause.py` (önce kırmızı).

## v0.99.152 – 19.11.2026 (K-113 Dalga 1: sabah tek tablo, defter sütunları, karar defteri, veri kalitesi denetimi)
- K-114 (sahibin seçimi): sabah tablosunda A100, GC, KRL kalır; `bist30_aday` ve `bist100_trend` yalnız sabah tablosundan çıkar (tanımlar silinmez).
- #15 Sabah mesajı tek tablo: her hisse bir satır; sütunlar filtre kodları (A100, A30, TRD, GC, KRL), göreli güç sırası, destek/direnç uzaklığı, uzaklık/ATR (1'in altı "gürültü içinde"), olay bayrağı (şimdilik "—"), USD trendi (gösterim alanı: USD fiyatı 200 günlük ortalamasının üstünde mi). İlk satır: "Bu filtreler henüz test edilmedi (testler 18.12 sonrası). Filtre sonucudur, karar dayanağı değildir." Veri satırı aynen "doğrulanmamış kaynak". Her sabahın satırları `data/filtre_kayitlari.csv`'ye eklenir (yalnız kayıt sütunları; sonuç sütunu yok); 20 seans sonra nominal, XU100'e göre, USD ve reel sonuç `data/filtre_sonuclari.csv`'ye yazılır (kayıt, test değil). 20. seansta hissenin kapanışı yoksa sonraki akşamlar yeniden denenir; 10 seans daha geçerse satır boş getirilerle ve "veri yok" notuyla kesin yazılır. Telegram'ın 4096 karakter sınırı aşılacaksa tablo sonraki mesajda sürer (her mesaj uyarı satırıyla başlar, hiçbir satır düşmez); hata satırları kısaltılır; bir parçanın gönderilememesi diğerlerini durdurmaz. Boş (NaN) uzaklık ve ATR "—" görünür. Filtre tanımları değişmedi.
- #12 Tahmin defterine 9 sütun: olasılık, referans fiyat, varsayım alanları, çözüm kuralı (K-110), yön doğru mu, "hep boğa" kıyası, TL/USD/XU100'e göre getiri. Brier skoru yalnız 20 ve üstü olasılıklı sonuçta.
- #13 Karar defteri `docs/KARAR_DEFTERI.csv` ve kart başına N sayacı. Yalnız eklenme kuralını bot değil bir CI testi denetler (`tests/test_dalga1_redteam.py`): commit'lenmiş defter, bot dalıyla ortak ata commit'e (yoksa bir önceki commit'e) göre karşılaştırılır; eski bir satırın değişmesi, yer değiştirmesi ya da silinmesi testi düşürür. Git ya da geçmiş yoksa test atlanır ve denetim "doğrulanamadı" der.
- #2 Hafta içi 20:00 sağlık kontrolüne "veri kalitesi": sıfır/negatif fiyat, eksik gün ve kurumsal işlem kaydıyla açıklanmayan ±%20 üstü hareket ("olası düzeltilmemiş sıçrama") uyarı verir. %10,5–20 arası hareketler yalnız bilgi olarak sayılır (temettü tablosu yok; eşik Pay Piyasası Prosedürü'nden teyit edilmedi). Eski son mum yalnız XU100 ya da sembollerin %10'undan fazlası gerideyse uyarıdır; birkaç hisse için tek bilgi satırıdır. Otomatik düzeltme yok, ağ çağrısı yok.
- Belge: #7 maliyet ve icra taslağı (MALIYET_ONERI), #4 makro notu (DATA_SOURCES; EVDS kullanılmıyor).
- Test: her özellik önce kırmızı test; yeni test dosyaları test_morning_table, test_tahmin_defteri_sutunlar, test_karar_defteri, test_health_veri_kalitesi; kırmızı takım düzeltmeleri test_dalga1_redteam (19 test, önce 18'i kırmızı).

## v0.99.151 – 19.11.2026 (K-112: tahmin defteri her iş günü akşamı işaretlenir)
- Bot, hafta içi 19:15'te `docs/TAHMIN_DEFTERI.csv`'deki süresi dolan otomatik satırları günlük kapanışla K-110 kurallarına göre işaretler. Sonuçlar `data/tahmin_sonuclari.csv`'ye eklenir; izlenen defter dosyasına bot yazmaz, bu yüzden güncelleyici takılmaz. Bir satır işaretlendiğinde tek mesaj gelir ("Bu bir kayıttır; yatırım tavsiyesi değildir."); işaretlenecek satır yoksa mesaj yok.
- Test: `tests/test_tahmin_defteri_job.py` önce kırmızıydı (7 test): defter dosyası değişmiyor, sonuç bir kez yazılıyor, elle satırlar hiç işaretlenmiyor, iş hafta içi 18:30 raporundan sonra kayıtlı.
- Bu dal (`claude/zincir3-f-1911`) gece belge ve araştırma dalının (faz-a2) T ucuna yeniden kurulmuş hâlidir: K-98–K-111 kayıtları, Faz B araçları (PSR/DSR, CPCV, Bonferroni/BH), tahmin defteri ve piyasa notu şablonu (bota bağlı değil), ANAYASA Amaç taslağı (yürürlükte değil). 8bddfb8 atlandı (K-105 zaten K paketinde).

## v0.99.150 – 18.11.2026 (Ö66/Ö67: testler ve belge; kod değişmedi)
- Ö67: `tests/test_csvfiles.py` ve `tests/test_watchlist_scanner.py` (kişisel CSV okuma/ekleme ve izleme listesi taraması için ilk doğrudan testler). İlk çalıştırmada geçtiler; hata bulunmadı.
- Ö66: ROADMAP durum sütunu doğrulandı ve kapatıldı. `docs/NIGHT_LOG_2026-11-18.md`: gece günlüğü ve sabah raporu.
- K-97 (kullanıcı, 18.11): K-84 seçenek B; K-93 (3) aynen, kanıt notu "Kasım dosyası ölçülünce iki ayı kapsar" (DECISIONS, MATURITY, K-84 notu). `docs/S3_OTURUMSUZ_BASLATMA.md`: yeniden başlamadan sonra oturum açılmadan dönüş için seçenekler ve deneme adımı (taslak, uygulanmadı). ROADMAP Ö71 (`bildir.py` eski klasör yolu).
- T dalı (`claude/o66-o67-test-belge-v2`) kullanıcı onayıyla (18.11) yeni ana dal ucunun üstüne yeniden kuruldu; sürüm numarası ayrı paket olarak kurulabilmesi için artırıldı (K-95).

## v0.99.149 – 18.11.2026 (öz-denetim 11: Ö63 yaşam sinyali, Ö64 "İ" harfi)
- Ö63: 5 dakikalık yaşam sinyali işi 240 saniyeye kadar geç başlarsa yine çalışır ve biriken çalışmalar tek çalışmaya iner. Önceden varsayılan 1 saniyelik pay vardı: 17.11 08:30:45'te 1,2 saniye geç kalan sinyal atlandı (`heartbeats.csv`'de 08:25 → 08:35 boşluğu). Test: `tests/test_o63_heartbeat.py` önce kırmızıydı.
- Ö64: `/risk ekle` ve `/senaryo` ASCII dışı harf içeren kodu (örneğin Türkçe klavyedeki "İSCTR") açık bir hatayla reddeder. Önceden bu kod, var olmayan "İSCTR.IS" sembolüne dönüşüyor ve hiç hata vermiyordu. Test: `tests/test_o64_symbols.py`, önce 3 kırmızı.
- S4 kuru çalıştırma bulgusu (18.11, `docs/S4_KURU_CALISTIRMA.md`): ilk karar mesajı ve RESEARCH_LOG taslağı yüzdeleri raporun kendi biçimiyle yazar ("+%1,49"; önceden "%+1.49", aynı taslaktaki sapma nedenleriyle uyumsuzdu); kayıt günleri GG.AA.YYYY. Karar hesabı değişmedi. Test: `tests/test_s4_number_format.py`, önce 2 kırmızı.

## v0.99.148 – 18.11.2026 (K-96: S3 sayacı; kod değişmedi)
- DECISIONS K-96: Windows yeniden başlatmasından sonra oturum açmak S3 müdahalesidir. S3 30 gün sayacı 13.11'den başlar, en erken 12.12.2026'da dolar. MATURITY S3 satırı buna göre.
- Sürüm numarası, kararın ayrı paket olarak canlıya girmesi için artırıldı (K-95: aynı sürümdeki paketi güncelleyici kurmaz).

## v0.99.147 – 18.11.2026 (pilde kurulum düzeltmesi D.1b; K-17 dönem kopyası; S3 müdahale riskleri)
- Hız testi sınırı makinenin ölçülen hızına bağlandı (`tests/speed_budget.py`): pilde işlemci yavaşlayınca test artık yanlışlıkla düşmez; prizde yavaş kod yine düşer. 17.11 akşamı iki kurulum bu yüzden düşmüştü (Kernel-Power 105). Test önce kırmızıydı.
- Sürüm kapısı 8. satır: bilgisayar pildeyse birleştirme ertelenir (`scripts/surum_kapisi.py`, `tests/test_surum_kapisi_guc.py`).
- K-17: cumartesi SLO tabloları `docs/PERIODS/` altına kopyalanır (`scripts/donem_kopyala.py`, `tests/test_donem_kopyala.py`).
- S4 sahte veriyle kuru çalıştırma (`scripts/s4_kuru_calistirma.py`, `docs/S4_KURU_CALISTIRMA.md`).
- Belgeler: `docs/S3_MUDAHALE.md` (müdahale tanımı, riskler, K-96 ile 12.12.2026), K-84 ikinci kaynak not taslağı, ROADMAP Ö59/Ö65, robot kuralları.
- Kullanıcı çerçevesi (18.11): `docs/OTONOM_KURALLAR.md` başına "Kullanıcı çerçevesi" bölümü (amaç, karar yetkisi, değişmez kurallar, 6 başlıklı rapor, görev şablonu; kuralların tek kaynağı, Ö58). `docs/OPERATIONS.md` §0: kurulum, seans, rapor ve robot saatlerinin tek tablosu.
- Sürüm numarası ayrı bir paket olarak kurulabilmesi için artırıldı: aynı sürümdeki paketi güncelleyici kurmaz (K-95).

## v0.99.146 – 18.11.2026 (S4/S5 hazırlığı: canlı karar hesabı, haftalık seri; K-93; gece belge paketinin üstüne yeniden kuruldu, a9ae94b ile aynı kod)
- `core/reports/s4_decision.py` (yeni): her akşam 21:00 özetinden sonra canlı ölçümün ilk kararına bakar (K-93 (1): 5 seans, 5 görünüm, değişmeyen `forward._verdict`). Karar bir kez `logs/s4_ilk_karar.json`'a ve RESEARCH_LOG taslağı `logs/research_log_taslak/`'a yazılır, Telegram'a gider. S5 eşiğini (maliyet %0,30 sonrası %99 alt uç > 0, K-93 (4)) geçen görünüm varsa kanıtlı tek bir "Kural anlamlı çıktı" mesajı gider; hiçbir şey açılmaz.
- `core/reports/weekly_series.py` (yeni): her cumartesi SLO tablosu `logs/haftalik_slo/seri.csv`'ye bir satır olarak eklenir; 14.11 gibi önceden kaydedilmiş cumartesiler geri doldurulur. Ağ hatasıyla ❔ kalan kalite satırı K-92 kuralıyla yeniden sorulur. Özet "SLO serisi x/4" ve "İki kaynak x/4" yazar. Bot kaydı haftanın başından sonra başlıyorsa "kayıt eksik" yazılır ve o hafta sayılmaz (03.11 klasör taşıması dersi, K-93 (7)).
- `tests/test_no_orders.py` (yeni): kodda aracı kurum ya da borsa SDK'sı, emir ucu, KAP dışında HTTP POST yok; kâğıt defterleri ağsız.
- Belgeler: DECISIONS K-93, K-94 ve K-92 sonucu (14.11 haftası ✅, CI 43587548333). MATURITY: S2 sayacının açıklaması, S3 03.12, S4 satır tarihleri ve S5 çıkış kanıtları taslağı. Yeni dosyalar: `docs/S4_KARAR_NOTU.md`, `docs/PAPER_TRADING.md`. OPERATIONS §7a. Canlı karar tarihi "Kasım sonu" yerine en erken 06.01.2027 (MODELS, ROADMAP, RESEARCH_LOG).
- Sürüm kapısı 5. satır: güncelleyici yalnız sürüm numarası artınca kurar. Bu yüzden sürümü değiştirmeyen belge/test birleştirmesi (0af56f3) bot dalını canlının önünde bıraktı ve kapı kendiliğinden hiç açılamayacaktı. Artık bot dalının ucu canlıyla aynı sürümdeyse bekleyen paket sayılmaz (`nothing_pending`, `tests/test_surum_kapisi_paket.py`, önce 4 kırmızı). Tasarım kararı: DECISIONS K-95.
- Doğrulama: `test_s4_decision`, `test_weekly_series` ve `test_otonom` içindeki iki yeni test önce kırmızıydı (modül yok / 2 başarısız), sonra yeşil.
## v0.99.145 – 17.11.2026 (Healthchecks sinyali bir kez yeniden denenir; Ö61)

- `core/infrastructure/ping.py` `ping`: ağ hatası ya da 5xx yanıtında 30 sn sonra bir kez daha denenir; 4xx (yanlış adres) denenmez. Bot sinyali (`bot/scheduler.py` `heartbeat_job`) ve günlük rapor sinyali aynı yoldan geçer. Kısa ağ kesintisi (14.11 akşamı 18 başarısız sinyal, 22:04–22:19 art arda 4) artık yanlış alarm riskini büyütmez.

- DECISIONS K-92 (Ö62 ön kaydı): ağ hatasıyla ❔ kalan haftalık kalite satırı, K-88 (3) serisinde yalnız yeniden sorguda ölçümden önceki CI çalışması yeşilse ✅ sayılır. Ölçüm yok.

- Doğrulama: `tests/test_ping.py` `RetryTest` önce kırmızıydı (2 başarısız: ağ hatası ve 503 yeniden denenmiyordu), düzeltmeden sonra yeşil.



## Belge – 18.11.2026 (sürüm artmadı, canlı v0.99.144 kalır; gece paketi: yalnız belge ve test; K-92 sonucu, K-93, K-94, S4/S5 hazırlık belgeleri)
- Kod değişmedi; bot ve raporun davranışı aynı. Kullanıcının 18.11 gece kuralı gereği ana dala yalnız belge ve test girdi.
- DECISIONS: K-92 (ön kayıt metni, kodu dalda) ve 14.11 sonucu (✅, CI 43587548333); K-93 (S4 canlı karar ölçütü, iki kaynak 4 hafta, S5 eşiği, kâğıt defter sınırları, S3 müdahale tanımı, SLO serisi önlemi); K-94 (S5 çıkış eşikleri).
- MATURITY: S2 sayacının kesilme nedeni (03.11 klasör taşıması), S3 30 gün 03.12, S4 satır tarihleri (canlı karar en erken 06.01.2027; "Kasım sonu" düzeltildi), S5 çıkış kanıtları taslağı. Yeni belgeler: `docs/S4_KARAR_NOTU.md`, `docs/PAPER_TRADING.md`. Ayrıca OPERATIONS §7a, RESEARCH_LOG şablonu, MODELS/ROADMAP tarihleri.
- Test: `tests/test_no_orders.py`; kodda aracı kurum SDK'sı, emir ucu ya da KAP dışında POST olmadığını denetler.
- **Sürüm numarası:** artmadı. Kod değişmediği için cad9bcd'deki gibi davranıldı (koordinatör notu, 18.11 00:30). Bekleyen 1a (ping, v0.99.145) ve 1d (S4/S5 kodu, v0.99.146) dalları bu ucun üstüne yeniden kurulur ve numaralarını korur. Eski dallar silinmez.

## v0.99.144 – 17.11.2026 (belge: MATURITY S2 dışarıdan izleme ✅)
- `docs/MATURITY.md` S2 izleme satırı: 17.11 Healthchecks tatbikatı (DOWN 09:00, UP 09:05:48, kesinti 5 dk 47 sn, e-posta alarmı ulaştı). Alarm e-posta ve Telegram'a gitti (Healthchecks Entegrasyonlar: ikisi de 2/2, teslim edildi). Kod değişmedi.
- `docs/ROADMAP.md`: öz-denetim 11 (17.11), bulgular Ö58–Ö70; Ö60 (hafta sonu robotu ↔ K-88 §5) görev isteminde zaten düzeltilmiş, ✅.

## v0.99.143 – 17.11.2026 (belge: robotun görevi ve yetkisi)
- `docs/OTONOM_KURALLAR.md` en üstüne 17.11.2026 kullanıcı kararı: robot bütün ilerleme işlerini kullanıcıyı beklemeden yürütür; kesin sınırlar, kapı ve K-88 §5 (güncelleyici/yedek/geri yükleme hafta sonu kullanıcı komutu) değişmedi. Kod değişmedi.

## v0.99.142 – 17.11.2026 (senaryo süre dolumu: kilitli son seansta ilk kilitsiz açılış; Ö48, K-91)
- `core/analytics/scenarios.py` `outcome`: süre dolduğunda son seans tabanda kilitliyse çıkış artık ilk kilitsiz seansın açılışı; öyle bir seans yoksa sonuç bekler. Eskiden kilitli kapanıştan satılıyordu. Etiket ve kâğıt defterinin K-75 kuralıyla aynı.
- Doğrulama: yeni elle hesaplanmış test önce kırmızıydı (('süre doldu', 91.0, 20) ≠ ('süre doldu', 93.0, 21)), düzeltmeden sonra yeşil; K-79 dondurma testi yeşil.

## v0.99.141 – 17.11.2026 (belge: Ö53; sunucu kararı kayıtta, K-89)
- `core/ml/ml_filter.py` `walk_forward`: "Wilson aralığı" değil blok bootstrap (Ö53). Davranış değişmedi.
- DECISIONS K-89: 14.11 sunucu kararı; ROADMAP Ö49–Ö57 durumları.

## v0.99.140 – 16.11.2026 (bot açılışta Telegram zaman aşımıyla kapanmaz; Ö57)
- 16.11 23:01 yeniden başlatma: açılışta Telegram yanıt vermedi; kütüphane `TimedOut`'u beklemeden yeniden dener (her deneme ~7 sn), 20 deneme ~2 dakikada bitti (23:03:21 "Failed run number 20 of 20. Aborting."), bot 1 koduyla kapandı. "QuantBIST Bot" görevinin yeniden başlatma ayarı (3 × 5 dk) yalnız açılamayan görev için çalışır, hata koduyla çıkan programı yeniden açmaz: bot 19 dakika kapalı kaldı (23:20'de elle açıldı).
- `bot/application.py` `BOOTSTRAP_RETRIES = -1`: ağ hatası ve zaman aşımı Telegram yanıt verene kadar denenir; yanlış token yine hemen durur. Görev kaydı değişmedi.
- Doğrulama: `tests/test_bot.py` `test_timeouts_at_start_up_never_end_the_bot` (önce başarısızdı), `test_a_wrong_token_still_stops_at_once`.

## v0.99.139 – 16.11.2026 (kapı kurulum betiğini tek başına yakalar; Ö55)
- `scripts/surum_kapisi.py` tek başına listesi `setup.ps1` diyordu; dosya `scripts/setup.ps1`. Kurulum betiği değişikliği pakete karışabiliyordu. Kural sıkılaştı, gevşemedi.
- Doğrulama: `tests/test_claude_rules.py` listedeki her dosyanın var olduğunu da denetler (önce başarısızdı).

## v0.99.138 – 16.11.2026 (TÜFE dosyasında eksik ay reddedilir; Ö51)
- `core/market/macro.py` `load_cpi`: TÜFE endeksi aylık değişimlerin çarpımıyla zincirleniyor; bir ay eksikse endeks düşük, reel getiri yüksek çıkıyordu ve hata verilmiyordu. Artık eksik ay adıyla `ValueError`; rapor satırları 'hesaplanamadı' der.
- Depodaki dosya (2021-01 → 2026-09, 69 ay) eksiksiz.
- Doğrulama: `tests/test_macro.py` `test_a_missing_month_is_refused` (önce başarısızdı).

## v0.99.137 – 16.11.2026 (sinyal filtresi: 0 onaylı rapor eski sayılarla değişmez; Ö50)
- `core/ml/signal_filter.py` `track_record`: en yeni raporda `approved = 0` yanlış sayılıyor, eski K-64 sayıları (42 onay) gösteriliyordu. Artık kart 'son ölçümde filtre hiçbir sinyali onaylamadı' der.
- Bozuk rapor dosyası artık sessizce atlanmaz, log'a WARNING yazılır; dosyanın yokluğu (olağan durum) sessiz kalır.
- Doğrulama: `tests/test_control.py` iki yeni test (önce başarısızdı).

## v0.99.136 – 16.11.2026 (/risk toplam sıfır ya da eksiyken çökmez; Ö49)
- `core/alerts/budget.py` `measure`: hesap toplamı ≤ 0 iken ağırlıklar boş kalıyor, oynaklık hesabı `KeyError` veriyordu (/risk çöküyordu). Artık bu durumda ölçümler 'hesaplanamadı' kalır.
- Doğrulama: `tests/test_risk_budget.py` `test_zero_or_negative_total_is_not_a_crash` (önce başarısızdı).

## v0.99.135 – 16.11.2026 (Yahoo boş dönünce rapor bir kez daha denenir; Ö56)
- 16.11 18:30'da Yahoo bütün semboller için boş döndü, rapor `stale` olarak sessizce atlandı; 18:39'da Yahoo geri gelmişti. Artık XU100 inmezse rapor 10 dakika sonra bir kez daha denenir (Windows görevi 30 dakikada durur).
- İkinci denemede de veri yoksa ve ikinci kaynak da bir şey göndermediyse Telegram'a o seans için bir kez tek satır uyarı gider; gün yine `stale` sayılır.
- Doğrulama: `tests/test_stale_retry.py` (önce başarısızdı).

## v0.99.134 – 14.11.2026 (haftalık SLO dosyaları günlük yedekte)
- Günlük yedek `logs/haftalik_slo/*.txt` dosyalarını da alır (zip içinde `haftalik_slo/` altında); geri yükleme onları `data/` değil `logs/haftalik_slo/` klasörüne yazar, geri yükleme testi de okur.
- Paket dışı (`core/backup.py`): tek başına, hafta sonu, önce aynı SHA'da `dr-drill`.
- `dr-drill` artık kapının tek başına dosyalarından biri değişince (push) kendiliğinden çalışır; elle başlatma (gh, token) gerekmez.
- 12.11'de v0.99.132 olarak yazıldı; insan onayıyla hafta sonu birleştirileceği için Ö39 ve Ö40'ın arkasına alındı.

## v0.99.133 – 14.11.2026 (güven düzeyi: resmî veritabanı hatası log'a yazılır; Ö40)
- `core/market/trust.py` `for_day`: resmî veritabanı okunamazsa yine güncel fiyat düzeyine düşer ama hatayı artık sessizce yutmaz, log'a WARNING yazar (öz-denetim 10, Ö40).
- 12.11'de v0.99.134 olarak yazıldı; yedek değişikliğinin önüne alındı.

## v0.99.132 – 14.11.2026 (resmî veri içe aktarımı /durum'da; Ö39)
- Gece 02:30 resmî veri işinin sonucu `logs/official_import.json` dosyasına yazılır (`core/official/status.py`); `/durum` yeni "Resmî veri içe aktarımı" satırında başarısız çalışmayı ve okunamayan dosyaları ⚠️ olarak gösterir. Önceden yalnız log uyarısı vardı (öz-denetim 10, Ö39).
- Sessiz gece (yeni dosya yok) son okumayı ve reddedilen dosyaları silmez; yeni bir okuma gelince güncellenir.
- 12.11'de v0.99.133 olarak yazıldı; yedek değişikliğinin (eski 132) önüne alındı, numara kuralı gereği 132 oldu.

## v0.99.131 – 12.11.2026 (haftalık SLO tablosu dosyaya da yazılır; K-17 düzeltmesi)
- Cumartesi 21:00 özeti (haftalık SLO tablosuyla) gönderilmeden önce `logs/haftalik_slo/YYYY-MM-DD.txt` dosyasına da yazılır. K-17 bunu söz vermişti, hiç yapılmamıştı (öz-denetim 10).
- Testler: cumartesi dosya yazılır, diğer günler yazılmaz, özet işi dosyayı gönderimden önce yazar.

## v0.99.130 – 11.11.2026 (bütün bilgiler güvende: depo dışı belgeler depoda, her gece dal ve yedek satırı; K-87)
- Kullanıcı isteği (11.11, L): depo dışındaki iki klasör hiçbir yedekte değildi. Proje belgesi niteliğindeki dosyalar gizli bilgi taramasından geçirilip `docs/`'a alındı: `MODEL_6_12_AY.md`, `KARNE_KURALI.md`, `OTONOM_KURALLAR.md`, `OTONOM_GOREV.md` (özel depo B'nin adı karartıldı), `GOZLEMLER.md`. Eski dosyalar silinmez; sürüm canlıya çıktıktan sonra başlarına "taşındı" notu eklenir.
- Skill'ler (robot, siradaki-is) ek kuralları artık depodaki `docs/OTONOM_KURALLAR.md`'den okur.
- `scripts/araclar/fiyat_cevir.py`: ikinci kaynak fiyat dosyası dönüştürücüsü depoya alındı; girdi ve çıktı git dışındaki `data/inbox/` altında (`--klasor`).
- Depoya alınmayanlar (K-87, silinmedi): `tarama_ekle.py`, `tarama_ekle2.py` (Telegram sohbet kimliği gömülü; 05.11'de bir kez kullanıldı; işlevi botta), `kapi.py` (yerine `scripts/surum_kapisi.py`), `yerel_ilerleme.py` (6 Kasım haftasına özel; "QuantBIST-YerelIlerleme" Windows görevi hâlâ çalıştırıyor, kapatılması kullanıcı kararı).
- 21:00 özetine iki satır: bütün yerel dallar GitHub'daki kopyasıyla aynı mı (yalnız okuma, GitHub'a bağlanmaz; fark türü adıyla: gönderilmemiş commit, GitHub'da yok, ayrışmış, GitHub ileride) ve depo dışı dosyaların yedekteki son kopyasının yaşı (7 günden eskiyse ⚠️). Bugün: 22 dalın 1'i farklı (`claude/k80-kapi-k78-duzeltme`, ayrışmış; kullanıcı kararı bekliyor); son kopya 11.11.
- Bilinen: güncelleyici görevi zaten depodaki `scripts/guncelle.py`'yi çalıştırıyor; depodaki `scripts/bildir.py` ayarları eski `C:\Projeler\QuantBIST` kopyasından okuyor. Düzeltmesi ve depo dışı dosyaların günlük yedeğe eklenmesi güncelleyici/yedek değişikliği olduğu için ayrı, tek başına ve hafta sonu.
- Doğrulama: `test_safekeeping` (önce başarısız testler: dal satırı, her fark türü, git hatası, yalnız okuma, depo dışı kopyanın yaşı, özetteki yer, taşınan belgeler, özel depo adı ve sohbet kimliğinin depoda olmaması, skill yolları, dönüştürücünün depo dışına yazması).
- CI düzeltmesi: bir testteki gereksiz `subprocess.run(text=True)` çağrısı CI'ın kodlama uyarısı ayarında düşüyordu, kaldırıldı; dal kontrolündeki git çağrısı kodlamayı açıkça veriyor.
- Belge eki (12.11, sürüm numarası değişmez): MATURITY 12.11 ölçümüyle güncellendi: S2 SLO satırı (1. hafta hedef dışı, 2. hafta %97,9, en erken 07.12, PERIODS klasörü yok), öz-denetim kanıtı 9-8-7 ve öz-denetim 10, S4 iki kaynak satırına İş Yatırım notu ve resmî veri sorusu.

## v0.99.129 – 11.11.2026 (Borsa İstanbul resmî endeks verisi: XU100 ve getiri endeksi 1988'den; K-86)
- Kullanıcının indirdiği "Gün Sonu Endeks ve İşlem Hacmi" klasörleri (`data/inbox/bist_endeks/YYYYMM`, 1988–2026, 466 ay) okunur (`core/official/indices.py`) ve `data/official.db`'de ayrı tabloya yazılır: XU100, XU030, XU050, XUTUM, XBANK, XUSIN, XUHIZ, XUMAL, XHOLD; XU100'ün getiri endeksi (temettü dahil) de. Kaldıraçlı ve risk kontrol dosyaları okunmaz. Başlıklar isimle; bilinmeyen başlık dosyayı reddeder.
- Biçimler (11.11'de bütün klasörler okunarak): eski sistem seanslı, UTF-8 (talimattaki cp1254 değil; Latin-5 de okunur); Kasım 2015'ten başlık üçüncü satırda; Aralık 2015'ten UTF-16; Şubat 2016'da `.txt` uzantısı.
- **Ölçek (talimattan farklı, kanıtlı):** endeks puanları dosyalarda iki kez ÷ 100 olmuş: 02.01.1997 (27.12.1996 XU100 97.588,81 → 988,93) ve 01.07.2020 (30.06.2020 116.524,78 → 01.07.2020 1.153,15). Talimattaki "27.07.2020 öncesi ÷ 100" 01–24.07.2020'yi iki kez bölerdi ve 1997'yi kaçırırdı. Her iki adımdan önceki puanlar bölünür; 2005'te puan değişmedi (29.12.2004 24.971,68 → 03.01.2005 25.445,15), yalnız TL hacim ÷ 1.000.000.
- Gerçek dosyalarla deneme: 467 dosya 4 sn, 71.644 endeks-gün, 0 red; XU100 9.710 gün kesintisiz, %15'i aşan günler yalnız 1998 ve 2000–2001 kriz günleri.
- Kapanmış ay: Yahoo'nun XU100'ü resmî seriyle günlük getiri bazında karşılaştırılır (`logs/resmi_xu100_YYYY-MM.txt`); deneme: Ekim, Eylül, Haziran 2026 ve Ocak 2023 tutarlı. İçinde bulunulan ay Yahoo ile (Seviye 3).
- Doğrulama: `test_official_indices` (önce başarısız testler: başlık satırları ve UTF-16, getiri endeksi satırı, 1997 ve 2020 ölçek adımları sıçramasız, 2005'te puan değişmemesi, okunmayan dosyalar, bilinmeyen başlık, seanslar, bir kez okuma, 2016 `.txt`, Yahoo XU100 kontrolü, gece işi).

## v0.99.128 – 11.11.2026 (resmî verinin kullanımı: Yahoo kontrolü, kurumsal işlem ve üyelik raporu, ay başı hatırlatması; K-85)
- Kapanmış ay: Yahoo, resmî kapanışlarla günlük getiri bazında, mevcut crosscheck kurallarıyla (eşik, piyasa geneli gün, tek gün kapanış hatası) karşılaştırılır. Borsanın kurumsal işlem kodu ve `corporate_actions.csv` farkı açıklar. Özet "Veri doğruluğu" hedefinin dosyasına "Borsa İstanbul resmî gün sonu" kaynağıyla yazılır; farklı hisseler adıyla `logs/resmi_karsilastirma_YYYY-MM.txt`'de. Gece 02:30'da içe aktarmadan sonra çalışır.
- Gerçek veriyle deneme (11.11, kopyalarda): Ekim 2026 206 hissede 1 farklı (RALYH), Eylül 0, Ağustos 0, Haziran 2 (KONTR, TRILC); Ocak 2023'te 05.01 Yahoo sorunu piyasa geneli gün olarak ayrıldı.
- Güven seviyesi: kapanmış ayın dosyası gelince o ayın günleri Seviye 1 (`trust.for_day`). İçinde bulunulan ay Yahoo, Seviye 3; resmî aylık kontrol bunu yükseltmez.
- Kurumsal işlem raporu: resmî kodlu günler ile `corporate_actions.csv` (aynı gün, ±3 gün içinde farklı gün, yalnız bir tarafta). Deneme: aynı gün 7, farklı gün 5 (TUKAS, EUREN, KENT, CVKMD, SKBNK; dosyamızda Yahoo'nun sıçrama günü yazılı), yalnız bizde 17. Talimattaki "ham fiyat ile önceki kapanış farkı" yöntemi yeni sistem dosyalarında işe yaramıyor (alan ham önceki kapanış; REFERANS FIYAT o günlerde 0); borsanın kodu kullanıldı.
- Üyelik raporu: resmî günlük BIST 100 işaretleri ile bizim liste, kod değişiklikleri (`membership.ALIASES`) izlenerek; o gün işlem görmeyen hisse "üye değil" sayılmaz. 2022–2026: 1.208 günün 1.201'inde aynı; kalan 7 gün işlem görmeyen günler (ISDMR Şubat 2023, OBAMS, KONTR). Resmîde olup bizde olmayan hisse yok.
- Ay başı: ayın ilk işlem gününden itibaren, geçen ayın fiyat dosyası ya da endeks klasörü gelene kadar akşam raporunda tek satır: "Senden beklenen: geçen ayın borsa fiyat ve endeks dosyalarını indir".
- `python -m core.official.compare`: üç raporu birlikte yazar.
- Doğrulama: `test_official_compare` (önce başarısız testler: temiz ay ve kaynak adı, adıyla fark ve kurumsal işlem günü, dosya yokken kontrol yok, ay geçişinde seviye, aylık kontrolün bugünü yükseltmemesi, kurumsal işlem eşleştirmesi, kod değişikliği ve işlem görmeyen gün, hatırlatmanın başlaması ve kaybolması, rapor ve gece işi bağlantıları).

## v0.99.127 – 11.11.2026 (Borsa İstanbul resmî gün sonu fiyatları: okuyucu ve data/official.db; K-84)
- Kullanıcı kararı (11.11): Borsa İstanbul DataStore'un ücretsiz aylık "Gün Sonu Fiyat ve İşlem Hacmi" dosyaları Seviye 1 kaynak. Kullanıcı dosyaları elle indirip `data/inbox/bist`'e koyar (Ocak 1988 – Ekim 2026, 467 dosya, 2,4 GB); otomatik giriş ya da indirme yok.
- Okuyucu (`core/official/prices.py`): başlıklar isimle eşleşir; bilinen üç biçim (11.11'de 467 dosyanın başlığı okunarak bulundu): eski sistem (Kasım 2015'e kadar, seanslı), yeni sistem 2015–2019 (gün ortası sütunlarıyla) ve 2019 sonrası. Bilinmeyen başlık ya da eksik alan dosyayı reddeder, nedeni yazılır. Yalnız normal hisseler (.E / seri E); varant, sertifika, fon dışarıda.
- Eski sistem: bir günün seansları birleşir (kapanış son seansın, yüksek/düşük en uç, hacim ve adet toplam, önceki kapanış ilk seansın). Açılış fiyatı yoksa boş kalır, uydurulmaz. Virgüllü ve noktalı ondalık, Latin-5 kodlama okunur.
- **2005 öncesi birimler (talimattan farklı, kanıtlı):** fiyat ÷ 1.000, adet ÷ 1.000, TL hacim ÷ 1.000.000. 1 Ocak 2005'te altı sıfır atıldı ve 1.000 eski pay bir pay oldu. Talimattaki "fiyat ÷ 1.000.000" ile 03.01.2005'te 297 hissede 1.000 katlık sıçrama çıktı (THYAO 29.12.2004 7950 → 03.01.2005 7,85; dosyanın kendi "önceki kapanış" alanı 7,95). ÷ 1.000 ile sıçrama yok; hacim/adet/kapanış oranı 1988–2006 her yıl ~1,00.
- Kasım 2015'in iki dosyası birlikte okunur (eski: 02–27.11, yeni: 30.11); iki dosyada aynı gün yok, olursa raporlanır.
- Sonuç ayrı veritabanında: `data/official.db` (yalnız normal hisseler, gereken sütunlar); `market.db` ve akış değişmedi. Ham dosyalar yalnız okunur; değiştirilmez, taşınmaz, silinmez; git'e ve günlük yedeğe girmez.
- İlk doldurma ve sonraki aylar gece 02:30'da botun işiyle (bot açılışında ve 18:00–20:00'de ağır okuma yok). Yalnız yeni ya da değişmiş dosyalar okunur. Okunan ya da reddedilen dosya varsa tek kısa mesaj.
- Gerçek dosyalarla deneme (11.11, deneme veritabanına): 467 dosya 128 sn, 3.100.577 hisse-gün, 0 red, 0 çakışma, veritabanı 443 MB. Yahoo ile 2026 Ağustos–Ekim, 6 hisse: 5'inde kapanışlar birebir aynı, BIMAS'ta bir gün %0,59 fark.
- Borsanın günlük kurumsal işlem kodu (`OZSERMAYE HALI`, yeni sistem) ham haliyle saklanır: 2015 sonundan beri 570 hissede 2.902 kodlu gün (en sık 06, 03, 01). Örnek: TUKAS bedelsiz bölünme günü 04.02.2025 "03" (corporate_actions.csv'de Yahoo'nun sıçrama günü 03.02 yazılı), TSPOR 19.06.2025 "01&04". Kodların anlamı tahmin edilmez; DataStore'un dosya desen belgesinden sonraki sürümde eşlenir. `REFERANS FIYAT` bu günlerde 0, `ONCEKI KAPANIS FIYATI` ham önceki kapanış: ikisi de kurumsal işlemi göstermiyor.
- Bulgu: BIST 100 üyelik işareti eski sistem dosyalarında da var (2001'den itibaren dolu, günde ortalama 100 hisse); BIST 30 işareti 16.11.2015'ten.
- Doğrulama: `test_official_prices` (önce başarısız testler: iki başlık satırı ve yalnız .E, 2015–2019 başlığı, seans birleştirme, açılışın uydurulmaması, 2005 geçişi, Latin-5, bilinmeyen/eksik başlıkta red, bir kez okuma ve ham dosyaya dokunmama, Kasım 2015, üyelik işaretleri, gece işi, yedek dışı).

## v0.99.126 – 11.11.2026 (kaynak değiştirmeye hazırlık: her fiyat satırının kaynağı, tek kaynak arayüzü; K-83)
- Fiyat deposunda her satırın kaynağı tutulur (`price_sources` tablosu, `prices` ile aynı anahtar). Bu sürümden önce yazılan satırlar Yahoo sayılır. Ayrı tablo seçildi, çünkü `prices`'a 8. sütun eklemek önceki sürüme geri dönüşte eski yazma kodunu bozardı (K-83).
- Fiyat ve temel veri için tek kaynak arayüzü (`core/market/sources.py`). Lisanslı bir kaynak üç şey varken bağlanır: kullanım şartları `docs/DATA_SOURCES.md`'ye yazıldıktan sonra yazılmış bir adaptör, `.env`'de `QUANTBIST_PRICE_SOURCE` (adı) ve `QUANTBIST_PRICE_SOURCE_KEY` (anahtarı). Bugün kayıtlı adaptör yok; kaynak seçimi kullanıcının.
- Bağlandığı ilk akşam ilk iş, son 60 günün eski veriyle karşılaştırma raporu (mevcut crosscheck kuralları). Özet "Veri doğruluğu" hedefinin okuduğu dosyaya yazılır, yani ikinci kaynak kontrolü yeniden açılır. Rapor bir kez gönderilir. Anahtar hiçbir dosyaya yazılmaz.
- `data/otonom_dur.flag` git dışında (fren tatbikatında `git status`'ta görünüyordu; güncelleyiciyi engellemiyordu).
- Doğrulama: `test_sources` (önce başarısız testler: satır kaynağı, eski satırlar Yahoo, eski sürümün 7 değerli yazımı çalışır, tam yeniden yazımda kaynak da yenilenir, adaptör/ad/anahtar olmadan bağlanmaz, ilk karşılaştırma ve tekrar etmemesi, anahtarın hiçbir dosyaya girmemesi).

## v0.99.125 – 11.11.2026 (veri güveni: her verinin güven seviyesi; K-82)
- Kullanıcı kararı (11.11): filtreler sağlam veriye dayanmalı. Her veri kaynağına güven seviyesi: 1 resmî ya da lisanslı, 2 ikinci bağımsız kaynakla doğrulanmış, 3 doğrulanmamış (`core/market/trust.py`, `docs/DATA_SOURCES.md` "Güven seviyeleri").
- Bugün Yahoo fiyatları Seviye 3 (ikinci kaynak kapalı). Kullanıcının ikinci kaynak dosyası kontrolü son 8 günde geçtiyse (en fazla %1 hisse farklı, "Veri doğruluğu" hedefiyle aynı ölçü) Seviye 2 olur.
- Bir puan, tarama ya da filtre kullandığı en zayıf verinin seviyesini taşır. Seviye 3'teyken fiyat verisine dayanan Telegram mesajlarında başlığın altına tek satır: "Veri: doğrulanmamış kaynak" (komut yanıtları, sabah tarama listesi, saatlik sinyal takibi, haftalık portföy sağlığı, akşam raporu, tarama abonelikleri, sinyal defteri). Uzun mesajda yalnız ilk parçaya. Bot denetimi ve uyarı mesajlarına eklenmez.
- `/durum`: "Fiyat verisi: kaynak · Seviye N (ad)" satırı.
- Araştırma: "geçti" kararı yalnız Seviye 1 ya da 2 veriyle; Seviye 3'te anlamlı çıkan sonuç "ön bulgu". Haftalık araştırma raporuna veri güveni satırı. Hesaplar, kurallar ve karne puanları değişmedi.
- Doğrulama: `test_trust` (önce başarısız testler: en zayıf veri, ikinci kaynak kontrolüyle seviye, başlık altı not ve `<pre>` içine girmemesi, Seviye 3'te "geçti" verilememesi, komut ve iş bağlantıları, `/durum` satırı).

## v0.99.124 – 10.11.2026 (giden Telegram mesajlarının kopyası: logs/telegram_giden.jsonl)
- Kullanıcı isteği: botun gönderdiği her mesaj (yanıtlar ve zamanlanmış işlerin mesajları) ve günlük rapor, gönderimin hemen etrafında `logs/telegram_giden.jsonl`'a bir satır olarak yazılır: zaman, kaynak (bot / günlük rapor / robot özeti / sağlık uyarısı; güncelleyici ayrı sürümde), sonuç (gönderildi / başarısız), metin. Başarısız gönderim de yazılır.
- Token, chat_id ve izleme adresleri dosyaya asla yazılmaz (`[gizli]`; ortam değişkenleri ve genel token/adres kalıpları); testli.
- Dosya yalnız sonuna eklenir. 30 günden eski satırlar mesajın ayına göre `telegram_giden_YYYY-MM.jsonl` arşivine taşınır (önce arşive yazılıp diske işlenir, sonra ana dosya değiştirilir), silinmez. Kayıt hatası mesajı asla durdurmaz.
- Bot: `RecordingBot` (ExtBot alt sınıfı) aynı bağlantı ayarlarıyla (256 bağlantı; yoklama 1). Sağlık uyarıları ve 21:00 robot özeti kaynak etiketiyle.
- Doğrulama: `test_outbox` (önce başarısız testler: kayıt alanları, başarısız gönderim, gizli bilgi, yalnız ekleme, aylık arşiv, bot ve günlük rapor bağlantısı, iş etiketleri).

## v0.99.123 – 10.11.2026 (Ö36: canlı sinyal takibinin hata yolları testli)
- Kapsam ölçüldü: core+bot %92 (kapı %91). Bugün eklenen modüller %96–100.
- `core/signals/live.py` (%76) hata yolları test edildi: sinyal defteri açılamazsa boş döner ve uyarı yazar; Yahoo hatası botu durdurmaz; `strict` ile geçici hata yeniden denemeye bırakılır, geçici olmayan hata yutulur; her durumun Telegram satırı. Kod değişmedi.

## v0.99.122 – 10.11.2026 (robot skill'i ve robot günlüğü)
- `.claude/skills/robot/SKILL.md`: kullanıcının "robot modu": fren → durum → iş seçimi → yapım (önce başarısız test) → CI → kapı ve paket → sağlık → kayıt → baştan; yalnız iş kalmayınca, frende ya da sıradaki adım kullanıcıya kaldığında durur. Kurallar için CLAUDE.md, OPERATIONS §5a ve diğer skill'lere işaret eder, sayı kopyalamaz (testli). Tek robot: `C:\Projeler\QuantBIST_otomasyon\robot.lock`, 6 saatten eskisi devralınır.
- `docs/ROBOT_LOG.md`: her iş için tek satır.

## v0.99.121 – 10.11.2026 (ağ kesintisi ERROR değil, seyrek uyarı)
- 10.11 sabahı internet yaklaşık bir saat kesildi (DNS: getaddrinfo failed); Telegram yoklama döngüsü her 30 sn'de bir "Telegram handler failed" ERROR'u ve tam iz yazdı (113 satır). Kesinti bir kod hatası değil: artık iz olmadan tek WARNING ("Telegram'a ulaşılamıyor (ağ)"), aynı kesinti sürerken en fazla 10 dakikada bir. Gerçek hatalar ve "iki bot" uyarısı değişmedi.
- Neden önemli: sürüm kapısı "kurulumdan beri ERROR yok" koşuluna bakıyor; kısa bir ağ kesintisi gereksiz bir geri dönüşe yol açabilirdi.
- Doğrulama: `test_bot` (önce başarısız test).

## v0.99.120 – 10.11.2026 (/otonom_dur, /otonom_devam, 21:00 otonom özeti)
- `/otonom_dur`: `data/otonom_dur.flag` yazar; bayrak varken otonom çalışma birleştirme, canlı kurulum ve silme yapmaz, yalnız rapor üretir. Bot ve günlük rapor normal çalışır.
- `/otonom_devam`: kullanıcının bayrağını ve otomatik frenin bayrağını (`<araçlar>/cikti/otonom_dur.flag`) kaldırır; freni yalnız kullanıcı kaldırır.
- Her gün 21:00 tek bilgi mesajı: bugün kurulan sürümler (botun kendi başlangıç satırlarından; başlık CHANGELOG'dan), otonom çalışmanın kaydı (paket dalları, CI bağlantıları, geri dönüş, olgunluk, yarın sıradaki iş), 7 SLO; cumartesi haftalık SLO tablosu. Soru içermez.
- Doğrulama: `test_otonom` (bayrak yaz/kaldır, komut kaydı ve yanıtı, özet içeriği, eski kayıt bugünmüş gibi gösterilmez, 21:00 zamanlaması); testlerde bayrak ve araç klasörü geçici klasöre yönlenir.

## v0.99.119 – 10.11.2026 (skill'ler, CLAUDE.md, sürüm kapısı)
- Kullanıcının 10.11 onay devri: birleştirme ve canlı kurulum `scripts/surum_kapisi.py` kapısından geçer (OPERATIONS §5a). Koşullar: test+ruff+CI yeşil, canlı sürüm sağlıklı (≥3 ERROR'suz yaşam sinyali), SLO kötüleşmedi, kurulum seans (09:40–18:15) ve rapor (18:00–20:00) pencereleri dışında, tek paket ve günde ≤4 kurulum, ileri sarma, paket istisnası (güncelleyici/yedek/geri yükleme/kayıt biçimi). Kilit dosyası iki oturumun aynı anda birleştirmesini önler; canlı klasöre hiçbir şey yazılmaz.
- `.claude/skills/`: `siradaki-is` (CHARTER §4), `surum-kapisi`, `olgunluk` (salt okunur), `on-kayit` (ölçümden önce DECISIONS kaydı).
- `CLAUDE.md`: kesin sınırlar K-54 listesiyle aynı (testli), canlı klasör kuralı, çalışma düzeni.
- Doğrulama: `test_claude_rules` (K-54 eşleşmesi, dört SKILL.md başlığı, kapının saf kuralları: sonraki kurulum saati, pencere, günlük kurulum sayısı, SLO kötüleşmesi, canlı sağlık, paket istisnası, canlıya yazmama).

## v0.99.118 – 10.11.2026 (araştırma raporu: DSR ve PBO, yalnız bilgi; K-81)
- K-81 ölçümden önce DECISIONS.md'ye yazıldı (kullanıcı onayı). Haftalık araştırma raporunda Bonferroni notunun altına bir satır: "Aşırı uyum (bilgi, K-81; karar değişmez): en yüksek Sharpe … · DSR %NN (N strateji) · PBO %NN (CSCV, 16 blok)".
- DSR (Deflated Sharpe Ratio): deneme sayısı, Sharpe oranlarının yayılımı, örnek uzunluğu, çarpıklık ve basıklıkla en iyi stratejinin şans eseri olmama olasılığı. PBO: C(16,8) = 12 870 eğitim/test ayrımında eğitimde en iyinin testte alt yarıda kalma oranı.
- Karar değişmedi: bootstrap + Bonferroni aynı; eşik yok, sinyal ya da ayar tetiklemez. Holdout'a dokunulmadı.
- Yeni `core/backtest/overfit.py`. Doğrulama: `test_overfit` (12 test, fonksiyonlardan önce yazıldı: tek strateji, belirgin üstünlük, saf gürültü ≈ %50, daha çok deneme DSR'ı düşürür, kısa veri), `test_backtest` rapor satırı.

## v0.99.117 – 10.11.2026 (Kalite SLO: GitHub hatası açık yazılır)
- 10.11 14:24 haftalık özetinde "Kalite: GitHub sorgulanamadı (HTTPStatusError)" yazıyordu; durum kodu yoktu. Artık HTTP kodu yazılır; kota dolmuşsa (403/429, kalan 0) "GitHub kotası doldu, SS:DD'de açılır".
- Kota dışındaki bir hata 3 sn sonra bir kez yeniden denenir; dolu kotada yeniden sorulmaz (yalnız kotayı harcar).
- Son başarılı CI cevabı `logs/ci_last.json`'a yazılır; GitHub sorulamazsa "son bilinen (saat): …" gösterilir, durum yine ❔ kalır, eski bir yeşil asla sağlıklı sayılmaz.
- GitHub API isteği (kimliksiz, saatte 60): güncelleyici saatte 1, günlük rapor günde 1 (Kalite), /durum ve sağlık denetimi her çağrıda 2 (Kalite + araştırma), haftalık özet haftada 1. Botun kendisi saatte birkaç istekte kalır; 10.11'deki kota dolmalarının asıl kaynağı geliştirme oturumunun 3 dakikada bir yaptığı CI sorgularıydı (o izleme artık yerel dosyalara bakıyor).
- Doğrulama: `test_slo` (kota, yeniden deneme, son bilinen sonuç), testlerde önbellek dosyası geçici klasöre yönlenir.

## v0.99.116 – 10.11.2026 (temel veri girişi: şablon, deneme, TL birimi)
- `python -m core.fundamentals.store --template DOSYA --symbols THYAO,GARAN --period 2026-09-30`: 9 ana kalemlik boş tablo (var olan dosyanın üzerine yazmaz).
- `--check DOSYA`: içe aktarmanın ne yapacağını gösterir, hiçbir şey yazmaz; eklenecek / zaten var / reddedilecek satırlar ve her raporda eksik ana kalemler.
- Birim TL dışındaysa satır reddedilir ("bin TL" ise 1000 ile çarp mesajıyla); önceden birim saklanıyor ama hiç okunmuyordu, yani "bin TL" girilen bir değer piyasa değeriyle karıştırıldığında 1000 kat yanlış sonuç verirdi. Sonsuz değer reddedilir. Henüz veri dosyası yok, mevcut kayıt etkilenmez.
- Yeni `docs/TEMEL_VERI.md`: en küçük girdi (9 ana kalem ve KAP karşılıkları), adımlar, kurallar.
- Doğrulama: `test_fundamentals_store` (32 test).

## v0.99.115 – 10.11.2026 (SLO: "Bot ayakta kalma" penceresi kırpılır)
- Ölçüm tanımı değişti (onayla): 7 günlük pencerenin başını aşan bir yaşam sinyali aralığı artık tamamen düşmüyor; pencere öncesinden bir sinyal tutulur ve kesinti yalnız pencereye giren dilimi kadar sayılır. 5 dakikalık tolerans önce tüm aralıktan düşülür (kesinti t1+5 dk'dan t2'ye), sonra pencereye kırpılır. Eski hesapta 605 dakikalık bir uyku/askı aralığı pencere sınırını aşınca değer bir anda %94,0'dan %100'e atlıyordu; artık dilim dilim azalır.
- Çıktıya "uyku/askı hariç %X" eklendi (aynı süreçle gelen boşluklar çıkarılır). SLO değeri ve eşik (%98) HAM değer olarak kalır.
- Testler: pencere öncesi / sınır içinde / tamamen dışarıda / tolerans sırası / uyku hariç değer.

## v0.99.114 – 10.11.2026 (/uzun_liste: 6–12 ay modeli BIST 100 sıralaması)
- Yeni `/uzun_liste [N]`: BIST 100'ün 100 hissesini 6–12 ay modeline göre değerlendirir; önce "Giriş adayı", sonra "İzle", sonra "Veri yetersiz"; her grupta puana göre, eşitlikte koda göre. Her satırda dört koşulun durumu görünür (SMA trendi, kırılım, hacim, üst alım fiyatı), yani yüksek puanlı ama koşulu eksik hissenin neyi beklediği tek bakışta okunur. Kayıtlı üst alım fiyatları (`/uzun_ust`) kullanılır. Karar mantığı `/uzun` ile aynı; kural, eşik, K-79 parçası değişmedi.
- Henüz yok ve çıktıda yazıyor: temel filtre (finansal veri bağlı değil), sektör farkı.
- Doğrulama: `test_long_list` testleri; gerçek veride 100 hissenin 100'ü hatasız işlendi (yaklaşık 7 sn).

## v0.99.113 – 10.11.2026 (üst alım fiyatı kalıcı kayıt: /uzun_ust)
- Yeni `/uzun_ust THYAO 250`: kullanıcının üst alım fiyatı `data/upper_buy.csv` dosyasına ekleme-yalnız yazılır (son satır geçerli, `sil` kaydı kapatır, `/uzun_ust` listeyi gösterir). `/uzun THYAO` kayıtlı fiyatı kullanır ("kayıtlı" diye işaretler); komutta verilen fiyat o çağrı için kaydı geçersiz kılar. Böylece `/uzun` kayıtlı fiyatla "Giriş adayı" kararı verebilir; fiyat yoksa hiçbir hisse aday olamaz (kural değişmedi).
- Fiyat kullanıcının kendi sınırıdır, hesaplanmaz. Yazım hatası korumaları: sıfır, negatif, sayı olmayan ve 1.000.000 TL üstü fiyat reddedilir; bozuk satır satır numarasıyla bildirilir.
- Dosya yedeğe giriyor, sağlık denetiminde şemasıyla izleniyor, git dışında. Kural, eşik, K-79 parçası değişmedi.
- Doğrulama: `test_upper_buy` testleri.

## v0.99.112 – 10.11.2026 (/uzun: 6–12 ay modelinin teknik puanı ve ayrı giriş kararı)
- Yeni `/uzun THYAO [üst alım fiyatı]`: kullanıcının 06.11 tanımındaki teknik puan, Trend /40 (SMA trendi 15, Supertrend 8, ADX/DMI 10, PSAR 4, Bollinger 3), Momentum /25 (MACD 10, RSI 10, CCI 5), Hacim /35 (OBV 10, göreceli hacim 15, MFI 10), toplam /100. Hacim önceki 20 seansın medyanına göre ve bugünü paydaya katmıyor; ADX Wilder'ın standart ADX'i. Eksik gösterge yeniden 100'e ölçeklenmiyor.
- Puan ile karar ayrı: karar "Giriş adayı" olmak için SMA trendi, önceki 20 seansın en yüksek fiyatının üstünde kapanış (kırılım; bugünün kendi zirvesi sayılmaz), göreceli hacim ≥ 1,5 ve fiyatın üst alım fiyatını aşmaması gerekir. Yüksek puanlı ama koşulu eksik hisse "İzle" olur ve eksik koşul yazılır; üst alım fiyatı girilmezse hiçbir hisse "Giriş adayı" olamaz. Hesaplanamayan koşul "Veri yetersiz".
- Henüz yok ve çıktıda yazılıyor: temel filtre (finansal veri bağlı değil, "Elendi" durumu bu yüzden üretilmiyor), KAP tarihi, sektör farkı (sektör haritası yok), lot hesabı, A/B/C geçmiş testi.
- Doğrulama: `test_long_model` 15 test.

## v0.99.111 – 10.11.2026 (/tablo: RSI, fiyat/EMA, hacim ve mum tablosu)
- Yeni `/tablo`: her hisse için bir satır; RSI(14), kapanışın EMA setine göre durumu (Tümü Üzerinde / Tümü Altında / Karışık), son 5 seansın hacmi (Ortalama Altında / Üzerinde / Yüksek) ve son kapanmış mumun formasyonu (Yutan Boğa / Yutan Ayı, Yükseliş / Düşüş Marubozu). `/tablo` takip listesini, `/tablo AD` kayıtlı bir taramayı ya da şablonu, `/tablo THYAO GARAN` seçilen hisseleri gösterir. Devre kesici ya da panik kilidinde tarama tablosu durur. En çok 30 satır. Yalnız bilgi; kural, model ya da eşik değişmedi.
- Kullanıcı tablonun görünümünü verdi, kurallarını vermedi; kurallar burada yazıldı ve çıktının sonunda belirtiliyor: EMA seti 5/20/50/100/200 (kullanıcının karne betiğiyle aynı); Hacim = son 5 seans ortalaması / önceki 20 seans ortalaması (1 ve üstü "Üzerinde", 1,5 ve üstü "Yüksek"); Marubozu = gövde ≥ %90 aralık ve aralık ≥ 0,5 ATR; yutan mum = karşı renk, önceki gövdeyi kapsayan ve daha büyük gövde.
- Doğrulama: `test_symbol_table` 22 test (her kural elle kurulmuş mumlarla; komutun takip listesi, kayıtlı tarama, hisse listesi, kilit ve hata yolları).

## v0.99.110 – 10.11.2026 (/karne: 12 göstergeli teknik karne)
- Yeni `/karne THYAO`: kullanıcının TradingView "Teknik Gösterge Değerlendirici" betiğindeki 12 gösterge ve puanlar (toplam 100) aynen uygulanıyor: Supertrend 5, MACD 10, RSI 10, SMA 10, ATR 5, Bollinger 10, ADX/DI 10, PSAR 10, OBV 10, CCI 5, göreceli hacim 10, MFI 5. Kapanmış günlük mumlarla hesaplanır; hesaplanamayan gösterge sıfır puan almaz, "veri yok" yazılır ve toplamın yanında sayılır. Altında Trend, Momentum, Hacim, Bantlar ve oynaklık özeti var (toplamı değiştirmez). Yalnız bilgi; hiçbir kural, model ya da eşik değişmedi.
- Betiğin kendine özgü tanımları korundu: ADX, DX'in SMA'sı (Wilder değil); ATR eşiği ortalamasının %110'u; RelVol bugünü ortalamaya dahil ediyor.
- Bulgu: `ta` kütüphanesinin PSAR'ı bu ortamda güvenilmez (pandas 3'te `self._psar[i] = ...` satır ekliyor, 600 mum için 609 değer dönüyor; ayrıca iki önceki zirveyi Wilder kuralından farklı sınırlıyor). PSAR bu yüzden TradingView'ın yerleşik `ta.sar` algoritmasıyla yazıldı.
- Doğrulama: `test_scorecard` 26 test: RSI, MACD, CCI, MFI, OBV, ATR, DI+/DI- `ta` kütüphanesiyle; PSAR elle hesaplanmış örnek ve değişmezlerle; ADX, CCI, MFI elle. Gerçek veri: 100 hissede hata ve eksik gösterge yok; GARAN'ın 11 fiyat göstergesi kullanıcının 06.11 TradingView ekranıyla aynı yönde ("İyi"); toplam farkı canlı mumun kısmî hacminden.

## v0.99.109 – 10.11.2026 (signals.db yedeği SQLite yedek API'siyle)
- Günlük yedek `signals.db`'yi düz bayt okumasıyla kopyalıyordu. WAL dosyasında bekleyen onaylı satırlar kopyaya girmeyebilir, yarım bir yazma yakalanabilir. Artık `market.db` yedeğindeki gibi SQLite'ın çevrimiçi yedek API'si kullanılıyor; SQLite olmayan dosya aynen kopyalanıyor. Anlık görüntü alınamazsa uyarı günlüğe yazılıyor ve dosya olduğu gibi yedekleniyor (diğer dosyalar kaybolmasın); geri yükleme testi bunu yakalar.
- Doğrulama: `test_backup_restore` içinde 4 yeni test (WAL'de bekleyen satır, onaylanmamış yazma, API hatasında geri dönüş, SQLite olmayan dosya).

## v0.99.108 – 10.11.2026 (haftalık geri yükleme testi signals.db'yi SQLite olarak okuyor)
- Hata: 09.11.2026 18:31 haftalık geri yükleme testi "signals.db geri yüklendi ama okunamadı: 'utf-8' codec can't decode byte 0xb9" ile kaldı. Neden: `core/backup.py::_check_file` yalnız `market.db` için SQLite dalına sahipti; `signals.db` (v0.99.14'ten beri günlük yedekte) genel dala düşüp CSV gibi `utf-8` ile okunuyordu. Arşiv sağlamdı: gerçek 09.11 arşivinde `testzip` temiz, `signals.db` başlığı `SQLite format 3`, `PRAGMA integrity_check` = ok.
- Düzeltme: `signals.db` salt okunur açılıyor (kopya değiştirilmez, onarılmaz); bütünlük kontrolü, `signals` ve `breaker` tabloları ve uygulamanın kendi okuma sorgusu denetleniyor. Veritabanı olmayan, bozuk ya da tablosu eksik dosya açık nedenle reddediliyor. Kodlama hatası yutulmuyor, doğrulama atlanmıyor.
- Doğrulama: `test_backup_restore` içinde 8 yeni regresyon testi.

## v0.99.107 – 05.11.2026 (09:30 sabah aday listesi)
- İşlem günleri 09:30'da her abone taramanın tam listesi, son kapanışa göre destek ve dirençle gönderiliyor. Akşam değişiklik mesajı ve durumu aynı kaldı. Tatilde ve devre kesici ya da panik kilidinde sabah mesajı yok.
- Kural, eşik ve K-79 parçaları değişmedi.

## v0.99.106 – 05.11.2026 (günlük rapordaki iki ifade düzeltmesi)
- "23.10.2026'den bu yana" artık "23.10.2026'dan bu yana": ek, yılın okunuşuna göre seçiliyor (yirmi altı → 'dan, yirmi beş → 'ten).
- Pozisyonun altındaki destek satırı: "güç 0 ölçülmemiş puan, -0,0 ATR" yerine "güç puanı 0, bu puan doğrulanmadı; kapanışa uzaklık 0,0 ATR". ATR uzaklığı hiçbir yerde "-0,0" yazılmıyor.
- Kural, eşik ya da K-79 parçası değişmedi.
- Doğrulama: `test_report_wording` (3 test; 19 yıl için ek), seviye ve rapor testleri.

## v0.99.105 – 05.11.2026 (tarama aboneliğine destek ve direnç)
- Akşamki abonelik mesajı artık ilk listedeki ve yeni giren hisselerin en yakın küme destek ve direncini, kapanışa yüzde uzaklığıyla yazıyor (en çok 40 satır; kalanlar `/seviye KOD`). Seviye hesaplanamazsa liste yine gider.
- Kural, eşik ve K-79 parçaları değişmedi.

## v0.99.104 – 05.11.2026 (K-78 ölçümünden önceki beş düzeltme; ölçüm yok)
- Etiket: alt sınır pozitif olup yıl ya da risk koşulu kalırsa sonuç artık "güç yetersiz" değil, "GEÇMEDİ (alt sınır pozitif, ek koşul sağlanmadı)". Kullanıcı onayıyla, getiri görülmeden.
- Tek çalışma: `snapshot` ve `measure` başlamadan önce Actions kayıtlarını sayıyor; başarılı çalışma ya da iki deneme varsa duruyor. Denemeler `research-results` dalına yazılıyor.
- B indirmesi: hata artık gizlenmiyor; boş depo denetleniyor; manifest kaynağı ve indirme günü yazılıyor. Ölçüm kodu kaynağı, günü, sembol sayısını (A'nın en az %95'i) ve son tarihi denetliyor.
- Rapor: ölçülemeyen ay, fiyatsız üye, veri kırığı, tavan açılış, giriş verisi yok, kilitli çıkış sayıları; XU100'e göre ve reel bilgi satırları. Kararı değiştirmezler.
- `measure` sırası: K-79 dondurma testi, `veri_farki.py gunluk`, ölçüm.
- Düzeltme: A'nın kaynağını yanlış anlatan iki kayıt düzeltildi (DECISIONS, RESEARCH_LOG). K-79 özetleri değişmedi.
- Doğrulama: yalnız sentetik testler; gerçek veride getiri hesaplanmadı.

## v0.99.103 – 05.11.2026 (yfinance uyarı gürültüsü)
- yfinance'ın kendi kodundan gelen pandas kullanımdan kalkma uyarıları (Pandas4Warning) artık gizleniyor. Bu uyarılar her indirme günlüğünü dolduruyordu ve QuantBIST hakkında bir şey söylemiyordu. QuantBIST modüllerinden gelen uyarılar görünmeye devam ediyor. yfinance içe aktarılınca kendi filtresini öne eklediği için bizim filtre ondan sonra ekleniyor.
- Doğrulama: `test_quiet_yfinance` (2 test).

## v0.99.102 – 05.11.2026 (K-78 ölçüm girişi ve workflow'u; ölçüm yapılmadı)
- `python -m core.analytics.factor_measure A B --tarih-a … --tarih-b …`: K-78'in tek ölçümü. A dondurulmuş günlük görüntü değilse ya da iki indirme arası 7 günden azsa ölçüme başlamadan durur. İki indirme aynı başlangıca ve holdout öncesine kesilir, şirket işlemleri K-78 kuralıyla uygulanır. Her faktör için A, B ve birleşik sonuç yazılır.
- Yeni `.github/workflows/factor-study.yml` (elle başlatılır):
  - `snapshot`: Yahoo'dan baştan günlük indirme ve dondurma (B). 11.11.2026'dan önce reddeder.
  - `measure`: A (çalışma 41880444802) ve verilen B çalışmasıyla tek ölçüm. "K-78 tek ölçüm" onay metni olmadan çalışmaz.
- Doğrulama: `test_factor_measure` 18 test (yeni: koşullar sağlanmazsa ölçüm hiç başlamaz; holdout ve ortak başlangıç kesimi; sentetik görüntülerle uçtan uca).
- v0.99.101 CI'da kırmızıydı (slow-machine): karar testleri sınıf düzeyinde paylaşılan bir rastgele üreteç kullanıyordu; karışık sırada bir test başka seri gördü. Her test artık kendi tohumuyla, ortalaması sıfırlanmış seri kullanıyor; CI'ın karıştırma tohumuyla yerelde yeşil.

## v0.99.101 – 05.11.2026 (K-78 ölçüm kodu; gerçek veride çalıştırılmadı)
- Yeni `core/analytics/factor_measure.py`: K-78'de önceden yazılan kurallarla aylık tutuş getirisi, devir maliyeti (%0,15 / %0,15; bilgi satırı %0,30), dilim − evren fazla getirisi, 3 aylık hareketli blok bootstrap (10.000, tohum 0), karar (KEŞİFTE GEÇTİ / GEÇMEDİ (etki dışlandı) / YANITLANAMADI / ÖLÇÜLEMEDİ) ve iki indirmenin birleştirilmesi (VERİYE DUYARLI).
- Gerçek veride hiçbir getiri hesaplanmadı. Ölçüm, ikinci günlük indirmeden (en erken 11.11.2026) sonra tek Actions çalışmasıyla yapılacak.
- Doğrulama: `test_factor_measure` (15 sentetik test: tutuş fiyatları, maliyet, bootstrap tekrarlanabilirliği, her karar dalı, yıl koşulu, düşük oynaklığın risk koşulu, iki indirme tablosu, uçtan uca sentetik seri).

## v0.99.100 – 05.11.2026 (cuma model kontrolü kendiliğinden çalışıyor)
- Cuma yeniden eğitiminden hemen sonra `scripts/kart_modeli_kontrol.py` kendiliğinden çalışıyor ve çıktısı Telegram'a "🧪 Cuma model kontrolü (otomatik)" başlığıyla gidiyor. Kullanıcının PowerShell'de elle komut çalıştırması gerekmiyor (kullanıcı isteği). Betik elle de çalışmaya devam ediyor.
- Kontrol çökerse iş durmuyor; mesajda "DOĞRULANAMADI" ve neden yazıyor.
- Doğrulama: `test_friday_model_check` (4 test: cuma çıktısı gider, başka gün gitmez, çöken kontrol bildirilir, gerçek betik bulunur).

## v0.99.99 – 05.11.2026 (canlı model eğitimleri kayda geçiyor)
- Yeni `logs/model_egitim.csv` (kişisel, depoya girmez): `/tara ai` modelinin her eğitimi bir satır yazıyor. Kayıtta zaman, gün, kaynak ("cuma" ya da "tara-ai"), neden (model yok ya da model eski), satır sayısı ve sürüm var. Önceden `/tara ai`'nin eski modeli yeniden eğitmesi iz bırakmıyordu; bir kartın hangi modelle puanlandığı bilinemiyordu. Kaydın yazılamaması eğitimi durdurmaz.
- `/tara ai` bekleme mesajı düzeltildi: "ilk seferde model eğitilir" yerine "model yoksa ya da 10 günden eskiyse önce yeniden eğitilir".
- Model kuralı (`fit_live`) ve K-64 değişmedi; dondurma testi yeşil.
- Doğrulama: `test_training_log` (5 test: kayıt, yazma hatası, `/tara ai` yeniden eğitimi, genç modelde kayıt yok, cuma eğitimi).

## v0.99.98 – 05.11.2026 (K-80 mumsuz seans eşiği pay oldu)
- K-80 kapısında "mumsuz seans" eşiği toplamda 0'dı; tek bir hissenin tek gün işlem görmemesi ileri testi durduruyordu. Artık eşik bir pay: mumsuz hisse-seans payı en fazla %0,5. Kullanıcı onayıyla; başka eşik değişmedi.
- K-79 özetleri yalnız `k64_forward.py` için güncellendi (`quality`, `Quality`, `MAX_EMPTY_SHARE`). K-64'ün kendi kodunun özetleri aynı.
- Doğrulama: `test_k64_forward` (yeni test: 30 hissede bir hisse-gün eksik kapıdan geçer, her hissede bir gün eksik geçemez); dondurma testi değişikliği yakaladı, özetler güncellenince yeşil.

## v0.99.97 – 05.11.2026 (K-78 tabanda çıkış kuralı)
- Yeni `factor_study.exit_fill`: Tutuş ayının son günü tabanda kilitliyse satış dolmaz. Çıkış, kilitli olmayan ilk sonraki günün açılışından yapılır; bu, projenin mevcut Karar 2 kuralıyla aynı. Holdout verisi okunmaz: o tarihe kadar kilitsiz gün yoksa son kilitli kapanış kullanılır ve not düşülür. Bu aylar ölçümden atılmaz.
- Getiri hesaplanmadı; K-78 ölçümü başlamadı.
- Doğrulama: `test_factor_study` (4 yeni test: serbest çıkış, iki gün kilitli, holdout sınırı, işlemden kalkan hisse). İlk sürüm, kilitli günü önceki kapanışı görmeden değerlendirdiği için kilidi hiç yakalamıyordu; testler bunu gösterdi.

## v0.99.96 – 05.11.2026 (K-80 kalite kapısı düzeltmesi; K-78 ekleri)
- K-80 kapısındaki hata düzeltildi: Yahoo 09:30 mumunda hacmi neredeyse her seans 0 veriyor (B'de %98,3). Bu mum sayılınca pay kendiliğinden yaklaşık %11 oluyor, %2 eşiği her indirmeyi eliyor ve ileri test her durumda ÖLÇÜLEMEDİ çıkıyordu. Artık 09:30 mumu bu sayıma girmiyor, eşik %2 kaldı; 09:30 payı yalnız bilgi olarak yazılıyor. Ağustos–Ekim 2026'da hem A hem B kapıdan geçiyor.
- `k64_forward`: GEÇMEDİ sonucunun nedeni yazılıyor; onay sayısı 50'nin altındaysa "örneklem yetersiz, model hakkında sonuç vermez". Ölçüt ve karar tablosu değişmedi.
- K-79 özetleri bu dosya için kullanıcı onayıyla güncellendi (`quality`, `Quality`, `main`, `__all__`, yeni `OPEN_CANDLE`, `verdict_reason`). K-64'ün kendi kodunun özetleri değişmedi.
- `factor_study`: uygulanmayan şirket işlemi sıçraması kalan hisse, o tarihi okuyan aylarda evrenden ve dilimden çıkıyor. BJKAS, 07.04.2025'i okuyan aylarda BIST 100 üyesi olmadığı için sayılar değişmedi (48/54 ay, veri kırığı 0 hisse-ay).
- `factor_study.power`: K-78 aralığının sentetik güç hesabı; K-78 metni 48 aya göre düzeltildi.
- Doğrulama: `test_k64_forward`, `test_k64_freeze`, `test_factor_study`; yeni testler 09:30 ayrımını, neden metnini, veri kırığı penceresini ve gücü sınıyor.

## v0.99.95 – 05.11.2026 (K-78 kapsam sayıları; giriş günü veriden)
- `factor_study`: giriş günü artık verideki bir sonraki işlem günü. Tatil dosyası 2026'dan başladığı için 01.05.2023 gibi tatiller seans sayılıyor ve 8 ayda bütün hisseler "giriş günü veri yok" görünüyordu. Kapsam sayımının ilk çalıştırması bunu gösterdi.
- Dondurulmuş günlük görüntüde kapsam (getirisiz): 48/54 ay geçerli, evren 72–80, dilim 23–26, tavan açılış 6 hisse-ay; uygulanmayan şirket işlemi BJKAS 07.04.2025. RESEARCH_LOG'a yazıldı.
- Doğrulama: `test_factor_study` 14 test (yeni: hiçbir hissenin işlem görmediği gün tatildir).

## v0.99.94 – 05.11.2026 (K-64 ileri test giriş noktası; K-80 ve K-78 kararları)
- Yeni `core/ml/k64_forward.py`: 03.02.2027 ileri testi için. Model, dondurulmuş görüntü A ile (veri özeti `4fc8a1bc…`) holdout öncesi olaylarda bir kez eğitilir; yalnız 02.11.2026 sonrası olaylarda K-64'ün kuralıyla sınanır. Dondurulmuş K-64 kodu değişmedi; yalnız kullanıldı.
  - İki indirme: en az 7 gün arayla, ilki 03.02.2027 ya da sonrası, ikisi de aynı son tarihe kesilir.
  - Kalite kapısı: son mumu eksik seans ≤ %5, eksik saatli seans ≤ %5, mumsuz seans 0, hacmi 0 mum ≤ %2.
  - Sonuç: GEÇTİ / VERİYE DUYARLI / GEÇMEDİ / ÖLÇÜLEMEDİ. İki sonuç arasında seçim ya da ortalama yok.
- Bu modül de K-79 dondurma testine alındı; var olan özetler değişmedi.
- DECISIONS: K-80 (ileri test yöntemi) ve K-78 (uzun vadeli faktör ölçümünün kuralları, ölçüm yok). RESEARCH_LOG: "tek indirme, veri duyarlılığı ölçülmedi" notu.
- Doğrulama: `test_k64_forward` (14 sentetik test); dondurma testi eşik değişikliğini yakaladı.
- K-78 ön testleri: yeni `core/analytics/factor_study.py`, yalnız ölçümden önce sabitlenen parçalar. Getiri hesaplamaz, ölçüm yapmaz.
  - Çift düzeltme koruması: şirket işlemi yalnız ham veride ex-date'te beklenen sıçrama (faktörün ±%10'u) varsa uygulanır. Yahoo'nun zaten düzelttiği ya da aynı satırın iki kez yazıldığı durumda ikinci kez uygulanmaz ve listelenir. İlk sürüm aynı satırı iki kez uyguluyordu; test yakaladı.
  - Momentum (t−252 → t−21) ve 252 seans oynaklığı; yalnız formasyon gününe kadarki fiyat.
  - Aylık evren: o günkü BIST 100 üyeleri, likidite elemesi (%20), 252 seans geçmişi; dilim floor(n/3), eşitlikte kod sırası.
  - Uygulanabilirlik: tavan açılış ve giriş günü verisi yok, dilimden ve evrenden birlikte çıkar; işlemden kalkan son kapanışından çıkar.
  - `python -m core.analytics.factor_study kapsam KLASOR`: ay ay yalnız kapsam sayıları (üye, fiyatsız, kullanılabilir, likidite dışı, tavan açılış, giriş verisi yok, evren, dilim boyu, geçerli).
  - Doğrulama: `test_factor_study` (13 sentetik test).

## v0.99.93 – 05.11.2026 (veri farkı sayımı; K-80 taslağı için)
- Yeni `scripts/veri_farki.py`. Yalnız okur; K-63/K-64'ü çalıştırmaz, getiri hesaplamaz, yalnız sayar.
  - `saatlik A B`: Her görüntü için BIST takvimindeki seanslar sayılır. Ayrıca son saatlik mumu eksik seanslar (17:30; yarım günde 11:30), eksik saatli tam seanslar, hiç mumu olmayan seanslar ve hacmi 0 olan mumlar sayılır.
  - `gunluk A B`: Mum ve değer farkı sayıları. Ayrıca her ay sonunda K-78 v2'nin likidite elemesinin (o günkü BIST 100 üyelerinin 20 seans medyan TL hacmine göre en düşük %20'si) iki indirmede kaç ayda ve kaç isimle farklı olduğu.
- Hangi indirmenin doğru olduğunu söylemez; bağımsız kaynak yok.
- Doğrulama: `test_veri_farki` (3 test, sentetik veri).

## v0.99.92 – 05.11.2026 (K-64'ün canlı modelden ayrımı testle; cuma kart modeli kontrolü)
- Yeni `tests/test_k64_isolation.py`: "K-64 ileri testi canlı modeli kullanmıyor" iddiası artık hem kod analiziyle hem çalıştırmayla sınanıyor. Ayrıca `/tara ai`'nin modeli yalnız dondurulmuş `fit_live` ile eğitebildiği, genç bir modeli yeniden eğitmediği sınanıyor.
- Yeni `scripts/kart_modeli_kontrol.py` (model ve sinyal defteri için yalnız okur). Gösterdikleri:
  - modelin eğitim günü ve satır sayısı;
  - kurulu `fit_live`'ın dondurulmuş kodla aynı olup olmadığı;
  - dondurulmuş kurala göre beklenen satır sayısı ve en son etiketin holdout öncesinde olup olmadığı;
  - 03.11 modelinden bu yana yazılmış `/tara ai` kartları. Bu kartlar `logs/kart_holdout_isareti.csv`'ye işaretleniyor.
  Sonuç satırı "DOĞRULANDI" ya da "DOĞRULANAMADI".
- Kod değişikliği yok: K-64 ve `fit_live` dondurulmuş haliyle duruyor (K-79).
- Doğrulama: `test_k64_isolation` (5 test; bir ihlal eklenince kırmızı oldu) ve `test_kart_modeli_kontrol` (4 test).

## v0.99.91 – 05.11.2026 (K-64 donduruldu; görüntü doğrulama workflow'u; K-79)
- Yeni `tests/test_k64_freeze.py`: K-64'ün kural, eşik, veri ve değerlendirme kodu, canlı model (`fit_live`), model parametreleri ve paket kilidi özetlendi. Bir değişiklik CI'ı kırmızı yapar. Özetler yalnız kullanıcı onayıyla güncellenir (K-79).
- Yeni `snapshot-check.yml` (elle başlatılır, yalnız okur): Dondurulmuş görüntü artifact'ını indirip `thaw` ile açıyor ve veri özetinin beklenen değerle (`4fc8a1bc…`) aynı olduğunu doğruluyor. Bu kapsayıcının ağı artifact deposuna erişemediği için doğrulama GitHub'da yapılıyor.
- Doğrulama: dondurma testi üç değişikliği yakaladı (onay eşiği, ağaç sayısı, kilit dosyası); geri alınınca yeşil. CRLF'li kopyada aynı özetler.

## v0.99.90 – 05.11.2026 (haftalık özet kendi eksikliğini de bildiriyor; /ozet)
- **Sorun:** Haftalık özet başka arızaları yakalıyor, ama kendisi gelmediğinde bunu haber veremiyor (kullanıcının uyarısı).
- **Kayıt:** Pazar özeti gönderildikçe zamanı `logs/weekly_summary_sent.txt` dosyasına yazılıyor. Yalnız gerçekten giden mesaj sayılıyor.
- **Bekçi:** Pazartesi 09:00'da son pazarın 18:00 özeti için kayıt yoksa bot ayrı bir uyarı gönderiyor: tarih, son gönderim, nereye bakılacağı.
- **Yeni `/ozet`:** Özeti istendiği anda gönderiyor; kullanıcı gönderimi kendisi deneyebiliyor.
- Doğrulama: `test_weekly_summary` (7 test). Hiç kayıt yokken uyarı; o pazarın kaydı varken uyarı yok; eski bir kaydın sonradan yazılması durumu bozmuyor; bir hafta sonra eski kayıt uyarı veriyor; bekçi işi; komut. Gerçek zamanlayıcıyla hesaplanan sonraki çalışmalar: haftalık özet pazar 08.11.2026 18:00 +03, sağlık raporu cumartesi 07.11.2026 10:00 +03 (Europe/Istanbul).

## v0.99.89 – 05.11.2026 (yol planı 4. bölüm: haftalık işletme özeti ve tatbikat sonucu)
- Bot her pazar 18:00'de kendiliğinden haftalık işletme özeti gönderiyor. İçeriği:
  - kurulu sürüm;
  - son 7 günün hizmet hedefleri (SLO): rapor teslimi, bot ayakta kalma, veri tazeliği, veri doğruluğu, yedek ve geri yükleme testi, kayıt bütünlüğü, CI;
  - aylık felaket kurtarma tatbikatının son sonucu.
  Böylece yavaş gelişen bir arıza (atlanan raporlar, sınanmayan yedekler, kırmızı CI, aksayan tatbikat) kimse `/durum` sormasa da görünüyor.
- Tatbikat (`dr-drill.yml`, her ayın 3'ü) sonucunu tarihli dosyaya ek olarak `research-results/drills/latest.txt`'ye de yazıyor; bot onu okuyor. Durumlar:
  - başarılı ✅;
  - başarısız ❌;
  - 35 günden eski ⚠️;
  - okunamadı ❔ (hiçbir zaman "tamam" sayılmıyor).
- Doğrulama: yeni `test_weekly_summary` (5 test). Tatbikat satırının biçimi, dört durum, özetin içeriği, workflow'un `latest.txt` yazması, pazar işi.

## v0.99.88 – 05.11.2026 (yol planı 2. bölüm tamam: temettü ve şirket olayları takvimi)
- **Yeni `/takvim`:**
  - Varsayılan görünüm: portföydeki ve izleme listesindeki hisselerin önümüzdeki 30 gündeki kayıtları.
  - `/takvim hepsi`: gelecekteki bütün kayıtlar.
  - `/takvim ekle THYAO 05.12.2026 temettü 3,25 TL brüt` kayıt ekler, `/takvim sil 3` bir kaydı siler.
- KAP'a otomatik erişim yok (K-48); kayıtları kullanıcı elle girer. Dosya `data/events.csv` yalnız ekleme yapılarak tutuluyor: silme de yeni bir satır, hiçbir satırın üzerine yazılmıyor. Dosya kişisel kayıt sayılıyor: yedeğe giriyor, depoya girmiyor (`.gitignore`, gizli dosya testi).
- Haftalık `/saglik` raporu, portföydeki hisselerin yaklaşan takvim kayıtlarını da listeliyor.
- Temel analiz kartı zaten vardı: `/temel` (K-57) posta kutusu verisiyle çalışıyor ve yalnız yayımlandıktan sonraki gün bilinen değerleri kullanıyor. Yol planında tamamlandı olarak işaretlendi.
- Doğrulama: yeni `test_events` (6 test). Yazılırken bir test yalıtım hatası bulundu: kişisel dosya yolu `paths` modülünde yamalanınca, yedek listesi bir testte ilk kez yüklenirse geçici yolu alıyordu. Yama artık yalnız `events` modülünde.

## v0.99.87 – 05.11.2026 (yol planı 2. bölüm: yeniden dengeleme yardımcısı ve stres testinde kur şoku)
- **Yeni `/denge THYAO=30 ASELS=20 [bant=5] [sanal]`:** Her hissenin kullanıcının kendi hedef ağırlığından sapmasını ve hedefe dönmek için gereken en az işlemi tam adet olarak hesaplıyor. Kurallar:
  - bant içindeki sapmaya dokunulmuyor (varsayılan ±5 puan);
  - hedefi yazılmamış hisse olduğu gibi kalıyor;
  - adet sıfıra doğru yuvarlanıyor, böylece hedef aşılmıyor;
  - satış eldeki adedi geçmiyor.
  Nakit etkisi ve tahmini maliyet (işlem başına %0,15) de yazıyor. Hesap sonucudur; öneri değil, emir verilmez. Geçersiz hisse kodu çökme yerine açıklamayla reddediliyor.
- **`/stres` kur şoku bölümü:** TCMB kurlarının kayıtlı geçmişindeki en büyük dolar/TL sıçramaları veriden bulunuyor (1, 5 ve 20 gün). Her pozisyonun aynı günlerdeki TL ve dolar bazındaki değişimi gösteriliyor. Kur dosyası yoksa bunu söylüyor.
- `/start` yardım metnine, komut menüsüne ve HANDBOOK'a `/saglik` ile `/denge` eklendi.
- Doğrulama: yeni `test_rebalance` (9 test) ve `test_stress_fx` (4 test). Yazılırken iki gerçek hata yakalandı: kayan nokta yüzünden 19,999… adet 19'a kesiliyordu; geçersiz kod çöküyordu.

## v0.99.86 – 05.11.2026 (yol planı 2. bölüm, ilk iş: haftalık portföy sağlık raporu)
- Yeni `/saglik` komutu. Bot raporu ayrıca her cumartesi saat 10:00'da kendiliğinden gönderiyor. İçeriği:
  - **Dağılım:** her hissenin ağırlığı.
  - **Yoğunlaşma:** en büyük pozisyon ve etkin pozisyon sayısı (1/Σw²). Dört eşit hisse 4 eder; bir büyük ve üç küçük hisse 1'e yakın.
  - **Birlikte hareket:** son 60 seansta hisseler arası ortalama korelasyon.
  - **Getiri:** son 4 hafta ve ilk kayıttan beri. Para giriş çıkışı ayıklanıyor; komisyon sonrası, vergi hariç. Nominal, reel (TÜİK TÜFE), dolar bazında (TCMB kuru) ve BIST 100 ile farkı.
- Ölçülemeyen bir değer tahminle doldurulmuyor; nedeniyle "ölçülemedi" yazıyor (K-70). Örnekler: dönemi kapsayan TÜFE ayı henüz yayımlanmamışsa ya da iki günlük değer kaydı yoksa.
- Öneri vermiyor; yalnız ölçüm. Sanal hesap da ayrı bir bölüm olarak raporlanıyor.
- Ayrıca: v0.99.78'in bilgisayarda kurulmamasının nedeni burada yeniden üretilemedi. Git'siz bir deneme kopyası ve uyarı bayrakları olmadan 1303 test geçti. Neden bilgisayara özgü ve henüz bilinmiyor.
- Doğrulama: yeni `test_portfolio_health` (11 test). Kapsadıkları: elle hesaplanmış ağırlık ve etkin sayı; aynı ve bağımsız hareket eden hisselerde korelasyon; para girişinin getiri sayılmaması; dolar ve BIST 100 farkı; TÜFE yokken "ölçülemedi"; komut ve cumartesi işi.

## v0.99.85 – 05.11.2026 (M30 yeniden doğrulaması ve bulguların düzeltilmesi)
- Faz C sonrası M30 (ML filtresi) bağımsız olarak yeniden doğrulandı. Karar: **kullanılamaz**. Model kapalı ve kapalı kalıyor. Önceki 10 bulgudan 7'si tamamen giderilmiş bulundu. Rapor `docs/validation/M30.md`'de; inceleyicinin metni değiştirilmedi, sonuna geliştirici eki kondu.
- **YÜKSEK:** Canlı ML modeli, ölçümün dışladığı 2022 öncesi veriyle (yalnız bugün hayatta kalan hisseler) eğitiliyordu. Artık ölçümle aynı veriyle eğitiliyor: 01.04.2022'den başlıyor ve holdout'u görmüyor.
- **ORTA:** Aralığın blok uzunluğu 20 seans oldu; /tara karnesindeki kuralla aynı. 10 seanslık blokla kapsama %87–88'de kalıyordu. Uzun rejim bağımlılığı bir yöntem sınırı olarak kayda geçti.
- **DÜŞÜK:**
  - ML filtresi yalnız "BIST 30" evreninin raporuyla açılabiliyor; "BIST 300" gibi bir ad artık geçmiyor.
  - `goreli20` etiketinde tabanda kilitli çıkış ilk kilitsiz açılıştan.
  - HANDBOOK altı koşulu yazıyor.
- Doğrulama: `test_faz_c_m30` içinde 4 yeni test, önce kırmızı sonra yeşil. Eski canlı model testinin sentetik verisi 2022 sonrasına taşındı.

## v0.99.84 – 05.11.2026 (güncelleyici başarısız testin adını yazıyor)
- 05.11 08:26: v0.99.78 bilgisayardaki deneme kopyasında "1 failed" ile kurulmadı. CI'ın dört işi (Windows dahil) yeşildi. Deneme kopyası bilgisayarın gerçek `data` klasörüyle çalıştığı için fark oradan gelebilir; neden henüz bilinmiyor.
- Telegram mesajı artık başarısız testlerin adını da yazıyor (en çok 3 tane, fazlası sayıyla).
- Bu düzeltme ancak bir sürüm kurulduktan sonra çalışır. O zamana kadar ayrıntı `C:\Projeler\QuantBIST_otomasyon\logs\guncelle_*.log` dosyasında.
- Doğrulama: `test_guncelle` (FailedTestNamesTest, 3 test), önce kırmızı sonra yeşil.

## v0.99.83 – 05.11.2026 (Faz C, 5. parti: teknik görünüm skorunun çevresi, M1; Faz C'nin temiz maddeleri tamam)
- Skorun kendisi değişmedi. M1-4 bilerek bırakıldı, çünkü skoru değiştirmek canlı ölçümü sıfırlar.
- **M1-3:** `/analyze`, son 60 seansta tavan/taban sınırını aşan bir kapanış değişimi görürse kaydı eksik bir şirket işlemine karşı uyarıyor. Böyle bir durumda görünüm, hacim ve oynaklık yanıltıcı olabilir.
- **M1-5:** Günlük skor kaydı, `/analyze` ile aynı 60 mumluk alt sınırı uyguluyor. Önceden 50–59 mumlu hissede kayıt "güçlü negatif" yazarken `/analyze` "analiz yapılamadı" diyordu.
- **M1-8:** `/performans`, canlı ve referans ortalamaların maliyet öncesi olduğunu yazıyor.
- **M1-9:** `/analyze`'daki trend satırı, skordan ayrı bir tanım (EMA20/50/200) kullandığını söylüyor.
- **Faz C durumu:** İleri testi etkilemeyen bütün maddeler v0.99.79–83'te kapandı. K-64 değerlendirme kodunu değiştiren maddeler 03.02.2027 ileri testinden sonraya kaldı: M31-2 (etiket = kartın işlemi), M31-3 (kalibrasyon), M31-8 (K-64 test etiketi), M31-10/12 ve M31 yeniden doğrulamasının D3, D4, D6, D7 maddeleri.
- Doğrulama: yeni `test_faz_c_m1` (5 test), önce kırmızı sonra yeşil.

## v0.99.82 – 05.11.2026 (Faz C, 4. parti: sanal defterde aynı kural, seviyelerde K-49'a uyum; M32-3, M8)
- **M32-3:** Saatlik takip artık günlük kuralı uyguluyor. Bir günün zirvesi iz süren stopu ancak ertesi seanstan itibaren yükseltiyor; saatlik ve günlük yol aynı sonucu veriyor. Önceden gün içindeki zirve stopu aynı gün yükseltiyordu; saatlik yol, ölçülen kuraldan daha sık ve daha erken stop yazıyordu. Günlük çerçevede sonuç birebir aynı.
- **M8-3:** Bir seviye kümesinin fiyat aralığı küme genişliğini (0,5 ATR) aşamıyor. Önceden zincirleme birleşme vardı: 0,45 arayla dizilmiş 10 tepe 4 fiyat birimine yayılan tek bir seviye oluyor, dokunma sayısı ve güç puanı şişiyordu.
- **M8-6:** Pivot olarak yalnız kilitli gün (bütün gün tek fiyat ve limit kadar hareket) dışlanıyor; K-49'un yazdığı kural bu. Önceden gün içinde işlem görmüş her %9,5'lik hareket de dışlanıyordu.
- **M8-5:** Son 252 seansta tavan/taban sınırını aşan bir kapanış değişimi varsa `/seviye` metni kaydı eksik bir şirket işlemine karşı uyarıyor.
- K-49 sabitleri değişmedi. Seviye ölçümü yeniden çalıştırılmadı; kararı ("rastgele seviyeden ayırt edilemedi") aynı.
- Doğrulama: yeni `test_faz_c_m32` (2 test) ve `test_faz_c_m8` (7 test), önce kırmızı sonra yeşil. Davranışı bilerek değişen iki eski seviye testi güncellendi.

## v0.99.81 – 05.11.2026 (Faz C, 3. parti: senaryo karnesi, M27)
- **M27-4:** Karnenin %95 aralığı artık gösterilen ortalamanın aralığı. Olaylar eşit ağırlıklı; tam günler bloklar halinde yeniden örnekleniyor. Önceden aralık gün ortalamalarından hesaplanıyordu. Kalabalık günlerde ortalama aralığın dışında kalabiliyordu; testte ortalama −0,24 iken aralık 0,85'ten başlıyordu.
- **M27-8:** Tam 20 seanslık ufku dönem içinde olmayan sinyaller sayılmıyor. Önceden son 20 seansta yalnız erken biten olaylar giriyordu; bu, sonucu bir yöne kaydırıyordu.
- Doğrulama: yeni `test_faz_c_m27` (3 test), önce kırmızı sonra yeşil. Senaryo testleri geçti.

## v0.99.80 – 05.11.2026 (Faz C, 2. parti: /tara geçmiş karnesinin yöntemi, M5)
- **M5-2:** Karnenin hisse evreni (en az 300 mum ve çözülmemiş sıçrama denetimi) yalnız holdout öncesi veriyle seçiliyor. 02.11 sonrası bir sıçrama, 2023–2026 karnesinden hisseyi düşürmüyor. Araştırmanın varsayılan yolu değişmedi.
- **M5-5:** Verisi dönem bitmeden kesilen bir hissenin (kotasyondan çıkış) son olayları kaybolmuyor; son kapanıştan çıkılmış sayılıyor. Önceden −%40'lık bir düşüş karneye hiç girmiyordu.
- **M5-7:** Bootstrap bloğu tutma süresinin en az iki katı: 20 seansta 40. Önceden kapsama %95 yerine yaklaşık %90'dı.
- **M5-8:** Karne, hisseler arası bağımlılığı da gösteriyor. "Bağımsız tarih" en az h seans aralıklı giriş tarihlerinin sayısı; bütün hisseler birlikte sayılıyor.
- **M5-9:** Üyelik tablosu bittiyse son değer ileri taşınmıyor.
- Karne istatistikleri değiştiği için `CARD_FORMAT` 5 oldu; önbellekteki eski karneler yeniden hesaplanacak.
- Doğrulama: yeni `test_faz_c_m5` (9 test), önce kırmızı sonra yeşil. Bir sınır durumu da yakalandı: fiyat deposunda verisi olmayan hisse için boş tablo artık hata vermiyor.

## v0.99.79 – 05.11.2026 (Faz C, 1. parti: ML filtresinin ölçüm yöntemi; K-77)
- M30 (ML filtresi, kapalı) için bağımsız doğrulamanın beş bulgusu kapatıldı. Model yeniden ölçülmedi.
  - `stop_hedef` aralığı 10 seanslık tarih blok bootstrap ile hesaplanıyor (M30-1). Örtüşen etiketlerde Wilson aralığı 3 kattan fazla dar çıkıyordu.
  - Ölçüm 01.04.2022'den, ilk test yılı 2023'ten başlıyor; öncesinde üyelik zaman noktasında değil (M30-2).
  - Etiketi holdout'ta biten test satırı test edilmiyor (M30-3).
  - Geçme kuralına maliyet sonrası pozitif ortalama, tüm girişlerden yüksek ortalama ve kayıp kuyruğu koşulları eklendi (M30-5).
  - 10. seansı tabanda kilitli etiket ilk kilitsiz açılıştan kapanıyor (M30-5).
  - `/tara`'da ML değeri "ml_skor" adını taşıyor ve "kalibre değil, olasılık değildir" notuyla gösteriliyor (M30-9).
- K-64 kodu ve 03.02.2027 ileri testi etkilenmedi; K-59 ve K-62 KAPALI kaldı.
- Doğrulama: yeni `test_faz_c_m30` (13 test), önce kırmızı sonra yeşil. `test_ml_filter` (15) ve `test_signal_book` geçti.

## v0.99.78 – 04.11.2026 (M31 ve M32 yeniden doğrulaması ve bulguların düzeltilmesi)
- Faz A ve B sonrasında iki bağımsız inceleyici M31 ve M32'yi yeniden doğruladı. Kararlar: M31 **kullanılamaz** (K-64 ve K-68 kendi ölçütlerini geçmiyor), M32 **kısıtlı**. Raporlar `docs/validation/M31.md` ve `M32.md`'de; inceleyicinin metni değiştirilmedi, sonuna ayrı bir geliştirici eki kondu.
- **M32 YÜKSEK – kilitli gün saatlik takipte işlemiyordu.** Tabanda kilitli bir günün yalnız ilk saati kilitli sayılıyordu, sonraki saatlerde stop kilit fiyatından doluyordu. Artık kilit seans günü düzeyinde belirleniyor: o günün bütün mumları tek fiyatsa ve günün kapanışı bir önceki güne göre limitse, bütün saatler kilitli. Günlük çerçevede sonuç aynı.
- **M32 ORTA:**
  - Son seansı kilitli pozisyon, süre dolumunda ilk kilitsiz açılıştan kapanıyor.
  - /panik, girişten önceki günün kapanışıyla kapatmıyor; o pozisyon açık kalıyor.
- **M31:**
  - Doğrulanmamış kartta skor "Model skoru (kalibre değil, olasılık değildir)" olarak yazılıyor. Lot satırı "yalnız sanal defter, işlem önerisi değil" diyor.
  - Kart, giriş seansının tarihini yazıyor.
  - Canlı model 02.11.2026 öncesiyle sınırlı; holdout görmüyor.
  - Yeniden eğitilemeyen eski model tarihiyle bildiriliyor.
  - Aynı günün kartları boş nakdi paylaşıyor.
- **Ölçüm damgası:**
  - Sonuç dosyaları (`logs/*.json`) veri ve kod damgası taşıyor.
  - Damgaya Python ve kütüphane sürümleri eklendi.
  - İzlenmeyen bir .py dosyası varken damga "temiz" demiyor.
- **Diğer:**
  - Testler panik kilidini her zaman geçici klasöre yazıyor.
  - /panik açıklaması güncellendi.
  - Model kapısı "Karar: kısıtlı" biçimini de okuyor; önceden M32 raporu kapıdan düşüyordu.
- **Ertelenenler:** K-63, K-64 ya da K-68 değerlendirme kodunu ya da üretim kuralını değiştiren bulgular (M31 D3, D4, D6, D7; ML etiketlerinde süre dolumu kilidi). Bunlar Faz C'de ya da 03.02.2027 ileri testinden sonra ele alınacak. Eşik, kural ve ileri test ölçütü değişmedi.
- Doğrulama: `test_m31_revalidation` (12 test) ve `test_m32_revalidation` (11 test), önce kırmızı sonra yeşil. Davranışı bilerek değişen iki eski test (`test_control`) yeni beklentiye göre güncellendi.

## v0.99.77 – 04.11.2026 (ölçüm kontrolü bilgisayarda tek komutla; K-76)
- Yeni `scripts\olcum.ps1` (`python -m core.analytics.provenance pc`):
  - Saatlik veriyi indirir ve holdout öncesini yedek klasörüne (`BACKUP_DIR`, ör. OneDrive) dondurur.
  - K-63 ve K-64'ü bu veride ayrı süreçlerde iki kez çalıştırıp karşılaştırır.
  - Günlük fiyat deposunu da dondurur.
  - Kısa raporu `logs\olcum_report.txt`'ye yazar.
  - Rutin kontrol için sohbet oturumu ya da GitHub artifact'ı gerekmez (kullanıcı isteği, 04.11).
- Dondurulmuş veriyle (`--veri`) çalışan K-63 ve K-64 artık `logs/` içindeki sonuç dosyalarına yazmıyor. Bir kontrol, kayıtlı ölçümün yerine geçmesin diye.
- Bot, kural ve eşik değişmedi. Saatlik veri, botun K-65 için zaten kullandığı Yahoo verisi; yeni bir kaynak açılmadı.
- Doğrulama: `test_provenance` testleri 20'ye çıktı:
  - iki aynı çalıştırma "tekrarlanabilir" çıkıyor;
  - farklı çalıştırma "SORUN VAR" çıkıyor;
  - `--veri` çalıştırması sonuç dosyası yazmıyor.
  - Ayrıca gerçek alt süreçlerle uçtan uca sınandı.

## v0.99.76 – 04.11.2026 (CI kırmızısı: iki test sorunu ve Windows'ta çöken uyarı satırı)
- 0c8408a (yalnız belge değişikliği) ve c30c81f CI'da kırmızıydı. PC güncelleyicisi yalnız tamamen yeşil commit'e geçtiği için bu commit'ler PC'ye kurulmadı.
- **Linux:** `test_the_updater_backup_is_not_the_days_backup` başarısızdı. `create_backup`'ın `files` varsayılanı fonksiyon tanımlanırken bağlanıyordu, bu yüzden testteki `PERSONAL_FILES` yaması etkisizdi. Fonksiyon gerçek kişisel dosya listesine bakıyordu; CI'da bu dosyalar olmadığı için yedek oluşmuyordu. Yerelde geçmesinin nedeni bulut kapsayıcısında boş bir `data/watchlist.json` dosyasının bulunmasıydı. Artık varsayılan, çağrı anında okunuyor. Davranış aynı; yalnız yamalanabilir hale geldi.
- **Windows:** `test_control.LiveModelTest` eski bir model veriyordu. `/tara ai` modeli 10 günden eski bulup yeniden eğitiyor ve gerçek `logs/signal_model.joblib`'e yazıyordu. Koruyucu bunu yakaladı, ama uyarı satırı Türkçe karakter yüzünden Windows konsolunda (cp1252) çöktü. Artık her testte model dosyası geçici klasöre yönlendiriliyor (`conftest`) ve uyarı satırı yalnız ASCII basılıyor.
- Doğrulama: Önce `data/watchlist.json` geçici olarak kaldırıldı. Yedek testi düzeltmeden önce kırmızı, sonra yeşil oldu. Tam paket koruyucuyla çalıştırıldı: önce `logs/signal_model.joblib` uyarısı çıktı, düzeltmeden sonra çıkmadı.

## v0.99.75 – 04.11.2026 (ölçüm altyapısı: veri ve kod kimliği, dondurulmuş görüntü; K-76)
- Yeni `core/analytics/provenance.py`. Ölçümün gördüğü veriyi tanımlar: hisse ve mum sayısı, ilk ve son zaman, holdout sınırı, SHA-256 özeti. Çalışan kodu da tanımlar: sürüm, commit, kaydedilmemiş değişiklik olup olmadığı, `core` klasörü. Veriyi dondurur (`snapshot.csv.gz` + `manifest.json`, yalnız 02.11.2026 öncesi) ve geri okurken özeti denetler. İki indirmeyi hisse hisse karşılaştırır.
- K-63 (`dip_study`), K-64 (`signal_filter`) ve K-68 (`card_study`) rapordan önce veri ve kod satırını, rapordan sonra raporun özetini yazıyor. K-63 ve K-64 saatlik `--veri KLASÖR` ile dondurulmuş görüntüyü okuyabiliyor.
- `hourly.yml`: Saatlik veri bir kez indirilip donduruluyor; K-63 ve K-64 aynı görüntüyü okuyor. Önceden her adım ayrı indiriyordu. Görüntü 90 gün artifact olarak saklanıyor.
- card-study, screens ve scenarios iş akışları günlük fiyat deposunun tanımını yazıyor.
- Yeni `snapshot.yml`: saatlik ve günlük veriyi donduruyor; saatlik veriyi iki kez indirip karşılaştırıyor; K-63 ve K-64'ü aynı görüntüde iki kez çalıştırıyor. Raporlar farklıysa kırmızı oluyor.
- Kural, eşik, geçme koşulu ve 03.02.2027 ölçütü değişmedi.
- Doğrulama: yeni `test_provenance` (17 test). Kapsadıkları: özetin sıraya bağlı olmaması; tek değer ya da tek mum değişince özetin değişmesi; dondur ve geri oku sonrası aynı veri; aynı veriden aynı dosya; bozulmuş dosyanın ve manifestin reddi; saat dilimsiz günlük veri; günlük deponun holdout öncesi dondurulması; iki indirmenin hisse hisse farkı; `core`'un yüklendiği klasör; K-63 ve K-64'ün iki kez aynı rapor vermesi (K-64'te model gerçekten eğitiliyor); komutların ilk iki satırı. Yerelde ayrı süreçlerde farklı `PYTHONHASHSEED` ile iki çalıştırma birebir aynı çıktı.

## v0.99.74 – 04.11.2026 (Faz B, 2. adım: kilitli günde dolum yok; K-75)
- `core/market/limits.py`'ye `locked_down` ve `locked_up` eklendi. Kilitli gün, bütün gün tek fiyatın görüldüğü (en yüksek = en düşük) limit günüdür.
- **Tabanda kilitli gün, satış dolmaz.** Stop ya da geçersizlik ilk kilitsiz günün açılışından gerçekleşiyor. Doğrulamadaki iyimser varsayım kalktı. Örnek: 89'da kilitli bir günden sonra 88'den açılışta çıkış; eskiden 98'deki stoptan çıkılmış sayılıyordu.
  - sanal sinyal defterinin takibi (M32-9);
  - ML etiketleri (M30-5);
  - senaryo sonuçları (M27-6).
- **Tavanda kilitli giriş günü, alış dolmaz:** `/tara` karnesi o olayı saymıyor (M5-3).
- Tek fiyatlı −%30'luk bir mumu "boşluklu stop" örneği olarak kullanan üç test, işlem gören bir boşluk mumuyla güncellendi. Beklenen sonuçları aynı kaldı.
- Sırada Faz B'nin son adımı: etkilenen ölçümlerin GitHub Actions'ta yeniden çalıştırılması ve RESEARCH_LOG'a eski ve yeni sonucun yan yana yazılması.
- Doğrulama: `test_limits` (LockedDaysTest, 5 test): maske; defter, ML etiketi ve senaryo ilk kilitsiz açılıştan çıkıyor; karne kilitli tavanda dolum saymıyor. Önce kırmızı, sonra yeşil.

## v0.99.73 – 04.11.2026 (Faz B, 1. adım: tavan ve taban kuralı tek yerde; K-75)
- Yeni `core/market/limits.py`: `limit_up`, `limit_down` ve `limit_move` fonksiyonları. Hareket %9,5 ya da daha fazlaysa limit sayılıyor; karşılaştırma kayan nokta payı taşıyor. 100 → 109,5 artık her yerde limit (0,0949999… < 0,095 sorunu kalktı).
- Bu fonksiyonları kullanan 10 modül: backtest motoru, sanal emirler, sinyal defteri, tarama elemesi, sinyal onay katmanı, ML etiketleri (iki yer), strateji filtresi, pozisyon uyarıları, senaryolar (iki yer), seviyeler (iki yer). `>` ile `>=` farkı kalktı.
- Yeni bir test hiçbir modülün sınırı kendi başına karşılaştırmadığını denetliyor. Kural tekrar dağılırsa CI kırmızı olur.
- `/tara`'nın veri sıçraması eşiği (%10,5) ayrı bir kavram; karışmasın diye adı `JUMP_MOVE` oldu.
- Etki: Yalnız tam %9,5 sınırındaki hareketler değişiyor; bunlar çok seyrek. Kilitli gün dolum kuralı ve ölçümlerin yeniden çalıştırılması sonraki adımlarda.
- Doğrulama: yeni `test_limits` (3 test): sınır çizgisi limit sayılıyor; modüller kendi başına karşılaştırmıyor; defter, ML etiketleri ve senaryolar 109,5 açılışında aynı sonucu veriyor. Tam test geçti.

## v0.99.72 – 04.11.2026 (güncelleyici paket listesini satır sonundan bağımsız karşılaştırıyor)
- Her kurulum "paketler güncellendi" diyor ve 5–7 dakikalık geçici sanal ortam kuruyordu. `requirements.lock` değişmemişti: Windows'taki git kopyası CRLF, GitHub zip'i LF satır sonu taşıyor ve dosyalar bayt bayt karşılaştırılıyordu.
- Artık satır sonları ve boş satırlar hesaba katılmıyor; yalnız paket satırları karşılaştırılıyor. Paket listesi gerçekten değişmedikçe kurulum hızlı gidiyor.
- Doğrulama: `test_guncelle` (LockCompareTest): CRLF ve LF aynı sayılıyor, gerçek bir sürüm farkı fark sayılıyor. Önce kırmızı, sonra yeşil.

## v0.99.71 – 04.11.2026 (Faz A tamam: işlem görmeyen hisse ve bozuk son mum)
- **M1-2:** 60 gün işlem görmeyen hisse (sıfır hacim, tek fiyat) donmuş göstergelerle 90 puan ve "Güçlü pozitif" alıyordu. Artık son 20 seansta hiç hacim yoksa ya da fiyat hiç oynamadıysa teknik görünüm verilmiyor; kısa geçmişteki "görünüm yok" ile aynı.
- **M1-6:** Son mumun kapanışı NaN ise canlı yol sessizce önceki günün değerlerini gösteriyordu. Artık "son mum bozuk (kapanış …, tarih); görünüm hesaplanmadı" hatası veriyor.
- **Faz A'nın 17 bulgusunun hepsi giderildi.** Sıradaki Faz B: tavan ve taban kilidi kuralının bütün modüllerde tek ortak fonksiyonla uygulanması ve etkilenen ölçümlerin yeniden çalıştırılması.
- Doğrulama: `test_phase_a` (Batch4Test, 2 test). Düzeltme olmadan kırmızı, düzeltmeyle yeşil.

## v0.99.70 – 04.11.2026 (Faz A, 3. grup: beş bulgu)
- **M30-7:** Ufuk sonunda kapanış NaN ise satır etiket 0 ve r NaN ile kalıyordu. Artık etiket yazılmıyor. Yalnız sonu verisiz olan satırları etkiliyor.
- **M1-7:** `/analyze`'daki ATR seviyeleri, ATR çarpılmadan önce 2 haneye yuvarlanıyordu. Doğrulamadaki örnek: 1,50 TL ve ATR 0,034 için stop 1,44 çıkıyordu, doğrusu 1,43. Artık önce hesaplanıp sonra yuvarlanıyor.
- **M5-6:** XU100 verisi yoksa karne "yetersiz örnek" diyordu. Artık "XU100 verisi yok; karne hesaplanamadı" diyor.
- **M8-7:** `/tara`'daki seviye alanlarının açıklaması "rastgeleden ayırt edilemedi" notunu, güç puanı ise "ölçülmemiş puan" notunu taşıyor.
- **M31-14:** Yanıltıcı test adı ve `ai.live`'ın dönüş tipi düzeltildi.
- Doğrulama: `test_phase_a` (Batch3Test, 4 test). Düzeltme olmadan kırmızı, düzeltmeyle yeşil.

## v0.99.69 – 04.11.2026 (Faz A, 2. grup: dört bulgu)
- **M30-4:** Canlı ML filtresi, "passed" yazan herhangi bir rapor dosyasıyla açılabiliyordu. Artık yalnız kendi ölçümüyle açılıyor: BIST 30 evreni, stop/hedef kuralı ve holdout kullanılmamış olmalı. BIST 100 ölçümü artık BIST 30 dosyasının üzerine yazılmıyor; ayrı dosyaya gidiyor.
- **M30-10:** `/tara ml=evet` model kapısını okumuyordu. Artık M30'un kapısı kapalıysa liste boş kalıyor ve nedeni yazılıyor.
- **M31-13:** Cuma yeniden eğitimi atlanırsa eski canlı model uyarısız kullanılıyordu. Artık 10 günden eski model `/tara ai`'de yeniden eğitiliyor.
- **M32-10:** `risk_tl` kart fiyatıyla yazılıyordu. Artık giriş gerçekleşince gerçek giriş fiyatıyla güncelleniyor. Doğrulamadaki örnek: boşluklu açılışta kayıtlı risk 200 TL yerine 180 TL.
- Doğrulama: `test_phase_a` (Batch2Test, 4 test). Önce kırmızı, sonra yeşil. Eski gevşek davranışı bekleyen iki test (`test_ml_filter`, `test_signal_book`) yeni kurala göre güncellendi.

## v0.99.68 – 04.11.2026 (Faz A, 1. grup: yedi küçük hata)
- Eksiksiz iş planı ROADMAP'e yazıldı. Bağımsız doğrulama raporlarının her bulgusu bir yerde duruyor: yapıldı, Faz A, Faz B, Faz C ya da gerekçesiyle bırakıldı.
- Faz A, ölçüm kuralını değiştirmeyen düz hatalar. Bu grupta yedisi giderildi:
  - **M27-5:** `/senaryo` risk sınırı mesajda "%0,1 ile %5" diyordu ama kod her pozitif değeri alıyordu. Artık mesajdaki sınır uygulanıyor.
  - **M27-7:** Adet satırı "maliyet ve boşluk hariç" diyor.
  - **M8-4:** Son kapanış NaN ya da 0 iken psikolojik seviye hesabı istisna veriyordu. Artık seviye vermiyor.
  - **M30-8:** `goreli20` kuralı XU100 kapanışları olmadan çağrılınca anlaşılmaz bir `AttributeError` veriyordu. Artık açık bir mesaj veriyor.
  - **M31-9:** Rapor dosyası `null`, `[]` gibi bozuk içerikteyse `validated` ve `track_record` çöküyordu. Artık "doğrulanmadı" ve kayıtlı ölçüm dönüyor.
  - **M5-10:** Karne açıklaması "21 günlük blok" diyordu, sabit 20. Açıklama düzeltildi.
  - **M32-8:** Şalter tablosunun açıklaması "sonraki seansı kilitler" diyordu, kod aynı günü kilitliyor. Açıklama düzeltildi.
- Doğrulama: yeni `tests/test_phase_a.py` (her bulguya bir test). Önce kırmızı, sonra yeşil. İlgili 105 test geçti.

## v0.99.67 – 04.11.2026 (şirket işleminden sonra senaryo kayıtları kaybolmuyor; M27 ORTA 1)
- Canlı senaryo kaydı seviyeleri kayıt gününün fiyatıyla tutuyor. Puanlama ise geriye doğru düzeltilmiş mumlarla yapılıyor. 2:1 bedelsizden sonra geçmiş fiyatlar yarıya iniyor, seviyeler artık girişe uymuyordu. Kayıt "dolmadı" sayılıp sessizce kayboluyordu; doğrulamada 31 kaydın hepsi "0/30 sonuçlanan, 0 süren" oldu.
- Artık geçersizlik ve hedef aynı düzeltme katsayısıyla ölçekleniyor: kayıt günündeki düzeltilmiş kapanış ÷ kayıtlı kapanış. Katsayı yoksa ya da 1 ise hiçbir şey değişmiyor. Temettü düzeltmesi de aynı yolla hesaba giriyor.
- Kayıt dosyası değiştirilmiyor; düzeltme okurken yapılıyor.
- Doğrulama: `test_validation_fixes` (ScenarioCorporateActionTest): bedelsiz sonrası kayıt hedefte sonuçlanıyor. Önce kırmızı, sonra yeşil. Senaryo testleri geçti.

## v0.99.66 – 04.11.2026 (/durum'da kendiliğinden kapanmayan iki uyarı; K-74)
- **Model doğrulama:** M30 ve M31 "kullanılamaz" olduğu için satır kalıcı ⚠️ olmuştu. Model kapısı ikisini zaten kapalı tutuyor. Artık bu durum ℹ️ olarak gösteriliyor ve metin bunu söylüyor. ⚠️ yalnız süresi geçmiş doğrulamada çıkıyor (K-74).
- **Güncelleme öncesi yedek:** Güncelleyicinin kurulumdan önce aldığı yedek (`quantbist_2026-11-04.zip`, 15:40) günün yedeğiyle aynı adı taşıyordu. Gün, 18:30 raporundan önce "yedekli" sayılıyordu; rapor çalışmasa 21:00 telafisi de atlanırdı. Artık bu yedek `quantbist_guncelleme_<tarih_saat>.zip` adıyla alınıyor, günün yedeği sayılmıyor ve son 5'i tutuluyor.
- Doğrulama: `test_validation_fixes` (StandingWarningsTest, 2 test); `test_model_validation`'daki eski beklenti K-74'e göre güncellendi. Önce kırmızı, sonra yeşil.

## v0.99.65 – 04.11.2026 (/tara karnesi "olumlu" demek için tüm hisseleri de geçmeli; M5 ORTA)
- Karne etiketi yalnız XU100'e bakıyordu. Bu yüzden hiçbir şey seçmeyen `kapanis>0` taraması (bütün hisseler) da "geçmişte olumlu" çıkıyordu.
- Artık "olumlu" için iki koşul gerekiyor: aralığın alt ucu hem sıfırın, yani XU100'ün, hem de aynı günlerde "tüm hisseler" tabanının üstünde olmalı. Yalnız XU100'ü geçen tarama "XU100'ün önünde ama tüm hisselerden ayırt edilemiyor; tarama bir şey seçmedi" diyor.
- Etiket hesaplanan bir alan; önbellekteki eski karneler de yeni kuralla okunuyor. Sayılar değişmedi.
- Doğrulama: `test_validation_fixes` (CardLabelTest): tabana eşit tarama "olumlu" olmuyor, tabanı geçen oluyor. Önce kırmızı, sonra yeşil. Karne ve tarama testleri geçti.

## v0.99.64 – 04.11.2026 (/durum kısa özet; tam liste /durum tum; K-70 madde 7)
- `/durum` 30'dan fazla satırdı ve sorunlar sağlıklı satırların arasında kayboluyordu. Artık kısa özet veriyor:
  - sağlıklı bileşenler tek satırda sayılıyor ("✅ 14 bileşen sağlıklı");
  - uyarı, kritik, bilinmeyen ve bilgi satırları tek tek yazılıyor;
  - SLO'lar tek satırda geliyor: kaçı hedefte, kaçı ölçülemiyor, hangileri hedef dışı (değeriyle);
  - güvenilirlik satırı ve sanal kasa olduğu gibi duruyor.
- Eski tam rapor `/durum tum` ile alınıyor. Cuma raporu ve `verify` tam raporu kullanmaya devam ediyor.
- Hiçbir sorun gizlenmiyor: sağlıklı olmayan her satır kısa özette de var.
- Doğrulama: `test_durum_compact` (3 test): kısa özet her sorunu tutuyor, sağlıklıları sayıyor, daha kısa; tam liste eskisi gibi; komut argümanı. Önce kırmızı, sonra yeşil.

## v0.99.63 – 04.11.2026 (karnede sonsuz ortalama ve eski haftalık pivot; M5 ve M8 ORTA)
- **M5:** Tek bir sıfır açılış `/tara` karnesinin ortalamasını +%∞ yapıyor, etiketi "geçmişte olumlu" çıkarıyordu. `~isnan` sonsuzu elemiyordu. Artık yalnız sonlu sonuçlar sayılıyor; hem tarama sonucu hem "tüm hisseler" tabanı için.
- **M8:** Haftalık pivot Cuma kapanışından Pazartesi kapanışına kadar bir hafta eskiydi (doğrulamada P 104,44 yerine 105,75). Artık son mum haftanın son seansıysa (Cuma ya da tatilden önceki gün) biten hafta kullanılıyor.
- Doğrulama: `test_validation_fixes` (MediumFindings2Test, 2 test). İkisi de düzeltme olmadan kırmızı, düzeltmeyle yeşil. Seviye, karne ve senaryo testleri geçti.

## v0.99.62 – 04.11.2026 (ölçülmemiş güç artık güç gibi gösterilmiyor; M1 ve M8 YÜKSEK, K-73)
- **M1:** `/top` başlığı "Teknik görünümü en güçlü hisseler" yerine "Teknik skoru en yüksek hisseler (sıralama, öneri değil)" oldu. "Tahmin gücü bulunmadı" uyarısı listenin başına alındı. Komut açıklaması ve BotFather listesi de güncellendi.
  - "Güçlü pozitif" etiketleri korundu; canlı ölçümde anahtar olarak kullanılıyorlar.
- **M8:** Seviye satırlarında ve rapordaki en yakın destek satırında "güç N"nin yanında "ölçülmemiş puan" yazıyor.
- Doğrulama: `test_validation_fixes` (HonestLabelsTest, 2 test). Önce kırmızı, sonra yeşil. Bot, seviye ve senaryo testleri geçti.
- Telegram menüsü bot açılırken kendiliğinden güncelleniyor (`set_my_commands`); BotFather'da elle bir şey yapmak gerekmiyor.

## v0.99.61 – 04.11.2026 (M1, M5, M8 bağımsız doğrulandı: 14/14 model raporlu)
- Ayrı inceleyici son üç yüksek riskli modeli doğruladı. Raporlar olduğu gibi eklendi: `docs/validation/M1.md`, `M5.md`, `M8.md`. Üçü de **kısıtlı kullanılabilir**.
- **M1 (teknik skor):** Hesaplar ve ileriye bakma denetimi tuttu.
  - YÜKSEK: Kodun kendisi skorun tahmin gücü olmadığını söylüyor, ama skor yine "Güçlü" etiketi veriyor ve /top'u sıralıyor. Rastgele yürüyüşte günlerin %60'ı "Güçlü" çıkıyor.
  - ORTA: 60 gün işlem görmeyen hisse 90 puan alıyor. Eksik şirket işlemi kaydı görünümü tersine çeviriyor. Kural simetrik değil.
- **M5 (/tara karnesi):** Giriş, maliyet, holdout kesimi ve aralıklar elle tuttu. YÜKSEK bulgu yok.
  - ORTA: Etiket "tüm hisseler" yerine XU100 ile kıyaslıyor. Evren bugünkü tam veriyle seçiliyor. Tavan kilitli girişte dolum varsayılıyor. Sıfır açılış ortalamayı sonsuz yapıyor.
- **M8 (destek/direnç):** Zamanlama, ileriye bakma ve formüller tuttu.
  - YÜKSEK: Kodun kendi çalışması küme seviyelerini rastgele seviyelerden ayırt edemiyor. "Güç" puanı ve diğer yedi yöntem hiç ölçülmemiş, ama her yerde gösteriliyor.
  - ORTA: Haftalık pivot Cuma akşamı ve Pazartesi seansında bir hafta eski. Kümeleme zincirleme genişliyor.
- **Model doğrulama 14/14 raporlu.** Hiçbir model "kullanılabilir" değil: M30 ve M31 kullanılamaz, diğer 12'si kısıtlı. Model kapısı otomatik eylemleri kapalı tutuyor.
- YÜKSEK bulguların düzeltmesi sonraki sürümlerde.

## v0.99.60 – 04.11.2026 (güncelleyici botu yeni klasörde görüyor)
- **Olay (04.11, kullanıcının PC'si):** Güncelleyici v0.99.59'u kurdu, botu başlattı ama "açılmadı" sanıp geri aldı. Sonra "BOT KAPALI — müdahale gerekiyor" bildirdi.
- **Neden:** Bot, süreç listesinde sabit `QuantBIST\.venv` yolu aranarak bulunuyordu; bu eski klasörün yolu. `QuantBIST-yeni`'den çalışan bot hiç bulunamıyordu, bot çalışsa bile ölü görünüyordu. v0.99.44'te klasör betiğin kendi yerine çevrilirken bu satır gözden kaçmıştı. PC'deki otomasyon notu bu riski önceden yazmıştı.
- **Düzeltme:** Bot, güncelleyicinin kendi klasöründeki `.venv` ile `main.py` çalıştıran süreç olarak aranıyor. Başka bir klasördeki bot bu klasörün botu sayılmıyor.
- **PC'de bir kez elle güncelleme gerekiyor:** Geri alma, PC'yi hatalı güncelleyiciyi içeren v0.99.44'e döndürdü. Bu yüzden düzeltme kendiliğinden kurulamaz. Kullanıcı bir kez `git pull` yapıp botu yeniden başlatmalı; sonrası saatlik görevle gider.
- Doğrulama: `test_guncelle` (BotDetectionTest): yeni klasörün botu bulunuyor, eski klasörün botu bulunmuyor. Önce kırmızı, sonra yeşil.

## v0.99.59 – 04.11.2026 (CI testleri Windows'ta da çalıştırıyor)
- v0.99.48–57 CI'da geçip kullanıcının Windows PC'sinde düştü; güncelleyici hiçbirini kuramadı. Bilgisayar Windows olduğu için CI'a `windows-latest` üzerinde tam test işi eklendi.
- Güncelleyici yalnız bütün CI işleri yeşil olan commit'i kuruyor. Böylece Windows'ta düşecek bir sürüm PC'ye hiç gönderilmiyor; sorun CI'da görünüyor.
- Doğrulama: ilk sonuç bu sürümün CI çalışmasında görülecek. Kırmızı çıkarsa bu sürüm PC'ye kurulmaz; v0.99.58 kurulur.

## v0.99.58 – 04.11.2026 (Windows'ta düşen iki test düzeltildi: v0.99.48'den beri PC'ye kurulum yoktu)
- **Kanıt (kullanıcının PC'si):** Güncelleyici v0.99.48, v0.99.50, v0.99.54 ve v0.99.57'yi deneme kopyasında "2 failed" diyerek kurmadı; bot v0.99.44'te kaldı. PC'deki otomasyon notu: bir testte SQLite bağlantısı açık kalıyor; ürün hatası değil.
- **Neden:** İki test sinyal defteri bağlantısını kapatmıyordu: `AiTest.test_run_writes_the_book_only_when_validated` ve `ApprovalTest.test_daily_step_and_new_scan_sweep_old_cards`. Linux açık dosyayı silebiliyor, Windows silemiyor; bu yüzden CI'da ve bu ortamda görünmedi. Güncelleyicinin güvenlik kapısı doğru çalıştı: testi geçmeyen sürüm kurulmadı.
- **Düzeltme:** İki test bağlantıyı kapatıyor.
- **Kalıcı koruma:** `tests/conftest.py`'ye her testin sonunda açık kalan sinyal defteri bağlantısını arayan bir denetim eklendi. Açık bağlantı bırakan test artık Linux'ta da düşüyor; denetim iki testi de yakaladı.
- Bir sonraki saatlik çalışmada PC bu sürümü kurabilmeli.

## v0.99.57 – 04.11.2026 (/senaryo: sıfır seviye ve binlik ayırıcı; M27 ORTA 2 ve 3)
- `/senaryo X giris 0 gecersiz -5 hedef 10` sıfıra bölmeyle çöküyordu; negatif geçersizlik de kabul ediliyordu. Artık "giriş, geçersizlik ve hedef sıfırdan büyük olmalı" diyor.
- "1.250" gibi Türkçe binlik ayırıcı 1,25 okunuyor, adet 4.000 çıkıyordu. Artık noktadan sonra üçlü basamak grupları varsa nokta binlik ayırıcı sayılıyor: "1.250" = 1250, "1.250,5" = 1250,5. "240.5" gibi bir ya da iki ondalıklı yazım eskisi gibi ondalık okunuyor.
- Kalan M27 ORTA bulguları: şirket işleminden sonra canlı kaydın puanlanması ve karne ağırlığı. Bu ikisi ölçüm kurallarını etkiliyor; ayrı iş olarak sırada.
- Doğrulama: `test_validation_fixes` (ScenarioInputTest, 2 yeni test). Önce kırmızı, sonra yeşil. Senaryo testlerinin hepsi geçti.

## v0.99.56 – 04.11.2026 (M30 ve M27 bağımsız doğrulandı: kullanılamaz ve kısıtlı)
- Geliştirici notlarını okumayan ayrı bir inceleyici iki modeli daha doğruladı. Raporlar olduğu gibi eklendi: `docs/validation/M30.md`, `M27.md`.
- **M30 (ML filtresi): Kullanılamaz.**
  - YÜKSEK 1: Geçme kuralındaki Wilson aralığı örtüşen ve aynı günde birlikte hareket eden sinyalleri bağımsız sayıyor; aralık olduğundan dar çıkıyor.
  - YÜKSEK 2: 2022 öncesinde endeks üyeliği zaman noktasında değil; hayatta kalanlar yanlılığı var.
  - ORTA: 2026 test etiketleri holdout fiyatlarına uzanıyor; `enabled()` evren, kural ve tarihi denetlemiyor; geçme kuralı getiri şartı koymuyor; taban kilitte çıkış iyimser.
  - Model kapısı M30'u zaten kapalı tutuyor; filtre kendiliğinden hiçbir şey yazamıyor.
- **M27 (senaryo şablonları): Kısıtlı kullanılabilir.** YÜKSEK bulgu yok. ORTA: şirket işleminden sonra canlı kayıt yanlış puanlanıyor; sıfır girişte komut çöküyor; "1.250" gibi binlik ayırıcı 1,25 okunuyor; karnede ortalama R ile aralığı farklı ağırlıklı.
- Model doğrulama: 14 modelden 11'i raporlu. Kalan: M1, M5, M8. Bulguların düzeltmesi sonraki sürümlerde.

## v0.99.55 – 04.11.2026 (güncelleyici ağı bekliyor)
- **Kanıt (kullanıcının PC'si, 04.11):** Saatlik "QuantBIST Guncelle" görevi 09:40, 10:40 ve 11:40'ta `URLError: getaddrinfo failed` ile durdu. Aynı dakikalarda DNS çalışıyordu, Python elle GitHub'a bağlanıyordu (200) ve bot yaşıyordu. Hata yalnız görevin başladığı anda oluşuyor. Bu yüzden PC v0.99.44'te kaldı.
- Aynı hata 28.10 18:30 raporunu da düşürmüştü. 31.10 01:36 telafisinin 30.10 fiyatlarını indirememesinin de en olası nedeni bu (`daily_2026-10-31.log` 28.10 verisiyle rapor üretti). Bu bulgu AUDIT 5'e eklendi.
- **Düzeltme:** Güncelleyici ilk GitHub isteğinde ağ hatası alırsa 30 saniye, 1 dakika ve 2 dakika bekleyip yeniden deniyor. Ağ yine gelmezse "BAĞLANTI YOK" yazıp duruyor; o durumda Telegram'a da ulaşılamayacağı için mesaj denemiyor. Bir saat sonra yeniden çalışıyor.
- Doğrulama: `test_guncelle` (2 yeni test): geç gelen ağ bekleniyor; ağ hiç yoksa bekleme süreleri ve sessiz sonuç doğru.

## v0.99.54 – 04.11.2026 (eski veriyle kart yazılmıyor; yol planı ROADMAP'te)
- **M31-ORTA-3:** Fiyat güncellenmediyse `/tara ai` aylar önceki muma bakıp bugünün tarihli kartını yazıyordu (doğrulamada: son mum 14.07, kart 04.11). Artık tetiğin geldiği mum son kesinleşmiş seanstan eskiyse kart yazılmıyor ve düğme konmuyor. Mesaj "veri eski (son mum …, beklenen …)" diyor ve `/durum`'a yönlendiriyor.
- **M31-ORTA-6 ve M32-4, bilinçli bırakıldı:** Kart, üretildiği günden sonraki ilk açılışta giriyor. Seans içinde üretilen kartın o günün geçmiş açılışından girmesi geleceği görmek olurdu. Tek istisna seans açılmadan önce üretilen kart; o durumda bir seans geç girer, sonuç ihtiyatlı tarafta kalır.
- **ROADMAP:** Kullanıcının "sen kursan neler katardın" sorusuna verilen yol planı yazıldı: güvenilirlik, uzun vade için karar desteği, dürüst araştırma programı, işletme kalitesi ve eklenmeyecekler.
- Doğrulama: `test_validation_fixes` (StaleDataTest, 2 yeni test): eski mumda kart ve düğme yok; güncel mumda kart var. Önce kırmızı, sonra yeşil.

## v0.99.53 – 04.11.2026 (doğrulamanın ORTA ve DÜŞÜK bulgularından üçü düzeltildi)
- **M32-5:** Fiyatı 0 olan bir mum pozisyonu 0'dan kapatıyordu: r = −%100,15, şalter açılırdı. Eksik ya da sıfır/negatif fiyatlı mum artık bozuk veri sayılıp takipte atlanıyor.
- **M32-6:** Süre dolumunda kapanış NaN ise işlem sonuçsuz (NULL) kapanıyor, kasaya girmiyordu. Aynı kural bunu da önlüyor; son geçerli kapanış kullanılıyor.
- **M31-ORTA-4:** Kart kuralı çalışmasında olay sayısı 0 ise kart satırı çöküyordu. Artık "olay yok, ölçülemedi" yazıyor.
- **Düzeltilmedi, belgelendi (M32-7):** %9,5 tavan sınırı kayan noktayla 100 → 109,5'i tavan saymıyor. Aynı karşılaştırma araştırma etiketlerinde, backtest'te ve tarama elemesinde de var (yaklaşık 10 modül). Yalnız defteri değiştirmek, defteri modelin ölçüldüğü kurallardan ayırırdı. Ya hepsi birlikte değiştirilecek ya hiçbiri; AUDIT'e iş olarak eklendi.
- Doğrulama: `test_validation_fixes` (3 yeni test). Önce kırmızı, sonra yeşil.

## v0.99.52 – 04.11.2026 (bağımsız doğrulamanın üç YÜKSEK bulgusu düzeltildi)
- **M32-1, kasa aşımı:** Aynı gün birden çok kart aynı boş nakitle lotlanıyordu; dört kart 100.000 TL'lik kasada 199.673 TL'ye ulaştı. Artık ✅ düğmesi o anki boş nakdi yeniden kontrol ediyor. Nakit yetmezse lot küçülüyor; hiç kalmadıysa "💰 boş nakit yok" deniyor ve kart gün içinde geçerli kalıyor.
- **M32-2, panik zararı siliyor:** Panik açık pozisyonları iptal edip sonucunu siliyordu; 7.000 TL'lik açık zarar kayboluyordu. Artık açık pozisyonlar son kapanıştan "panik" durumuyla kapatılıyor ve sonuç kasaya yazılıyor. Fiyatı olmayan pozisyon açık kalıyor; ne siliniyor ne uyduruluyor. Onay bekleyen ve girişi bekleyen sinyaller eskisi gibi iptal ediliyor.
- **M31-1, geçmeyen model "onay" diyordu:** Kart başlığı "✅ AI onayı" yerine "🧪 Doğrulanmamış model sinyali (M31 bağımsız doğrulamada kullanılamaz)" oldu. Model doğrulanırsa eski başlık dönüyor. `ai.py`'nin açıklaması da gerçeğe uygun hâle getirildi: kart deftere yalnız kullanıcının düğmesi için yazılıyor.
- Bu davranışı doğru sayan dört eski test yeni davranışa göre güncellendi.
- Raporların kararı değişmedi. M31 kullanılamaz, M32 kısıtlı kalıyor; bunu yeniden doğrulama belirler. ORTA bulgular sıradaki işler arasında.
- Doğrulama: `test_validation_fixes` (5 test): kasa aşılmıyor; lot boş nakde iniyor; panik zararı sayıyor; fiyat yoksa pozisyon açık kalıyor; geçmeyen model "onay" demiyor. Önce kırmızı, sonra yeşil.

## v0.99.51 – 04.11.2026 (M31 ve M32 bağımsız doğrulandı: kullanılamaz ve kısıtlı)
- Geliştirici notlarını okumayan ayrı bir inceleyici iki modeli doğruladı. Raporlar olduğu gibi eklendi: `docs/validation/M31.md`, `M32.md`.
- **M31 (sinyal onay katmanı ve kart kuralı): Kullanılamaz.**
  - Modelin kendi örneklem dışı ölçümü geçmedi: onaylananların isabeti %26,2, tabanınki %33,6. Kart kuralı rastgele girişten ayırt edilemedi.
  - İleriye bakma ve sızıntı denetimleri geçti.
  - YÜKSEK bulgu: Geçmeyen model yine "✅ AI onayı" başlıklı, lotlu ve girilebilir kart üretiyor.
- **M32 (sanal sinyal defteri): Kısıtlı kullanılabilir.**
  - 18 elle hesaplanmış senaryonun hepsi tuttu: hedef, boşluk, iz süren stop, süre, şalter, panik reddi, BIST 100 karşılaştırması.
  - YÜKSEK bulgu 1: Aynı gün birden çok kart aynı boş nakitle lotlanıyor; kasa aşılabiliyor.
  - YÜKSEK bulgu 2: Panik, zarardaki açık pozisyonun sonucunu siliyor.
- Model doğrulama: 14 modelden 9'u raporlu. M31 "kullanılamaz" olduğu için `/durum`'daki Model doğrulama satırı uyarıya döndü. Model kapısı zaten kapalıydı.
- Yüksek bulgular sonraki sürümlerde düzeltilecek; raporların kararı değiştirilmeyecek. Yeniden doğrulama ayrı yapılır.

## v0.99.50 – 04.11.2026 (temel veri posta kutusu; K-70 madde 6)
- Yeni `core/fundamentals/inbox.py`: Kullanıcı KAP'tan elle indirip CSV'ye çevirdiği dosyayı `data/inbox/temel/` klasörüne bırakıyor; bot 5 dakikada bir bakıyor.
  - 60 saniyeden yeni dosyaya dokunulmuyor; kopyalama sürüyor olabilir.
  - Mevcut denetimli içe aktarma kullanılıyor: yalnız ekleme, aynı satır iki kez eklenmiyor.
  - Okunan dosya `islendi/`, hiç okunamayan dosya `reddedildi/` klasörüne taşınıyor; reddedilenin yanına nedenleri `.hata.txt` olarak yazılıyor. Aynı adlı eski dosyanın üzerine yazılmıyor.
  - Her dosyanın sonucu Telegram'a bildiriliyor: kaç satır eklendi, kaçı neden reddedildi.
- KAP'a otomatik erişim yok, ağ kodu yok (K-48). Kullanıcının istediği "dosya izleyici ETL", Windows'ta daha sağlam olan bu biçimde yapıldı (K-70 mimari notu).
- `data/inbox/` git dışında.
- Doğrulama: `test_fundamentals_inbox` (6 test): iyi dosya ekleniyor ve taşınıyor; karışık dosyada satırlar sayılıyor; bozuk dosya reddediliyor ve nedeni yazılıyor; kopyalanmakta olan dosya bekliyor; aynı ad üzerine yazılmıyor ve satır iki kez eklenmiyor; bot işi kayıtlı ve her dosyayı bildiriyor. Önce kırmızı, sonra yeşil.

## v0.99.49 – 04.11.2026 (tekrar deneme ve kritik uyarı; kullanıcının "auto-healing" isteği)
- Yeni `core/infrastructure/retry.py`: Geçici hatalar 2, 4, 8 ve 16 saniye sonra yeniden deneniyor; toplam 5 deneme, yaklaşık 30 saniye. Geçici hata: ağ, zaman aşımı, kilitli SQLite. Diğer hatalar programlama hatası sayılıyor ve yeniden denenmiyor, izleriyle log'a yazılıyor.
- Bütün denemeler başarısız olursa Telegram'a "🚨 KRİTİK" mesajı ve JSON yük gidiyor: seviye, iş, deneme sayısı, hata, zaman. Aynı iş ve hata türü 6 saatte bir kez bildiriliyor; uzun bir kesinti tek mesaj olarak geliyor. Bu durum bot yeniden başlasa da korunuyor (`logs/critical_alerts.json`).
- Bağlanan işler: seans içi saatlik sinyal takibi ve 21:00 yedek kontrolü. Saatlik kur tazeleme zaten her saat kendini yeniden deniyor, aynı kalıyor. Fiyat indirmedeki 1, 2 ve 4 dakikalık bekleme de aynı kalıyor.
- Bot hiçbir durumda bu yüzden durmuyor.
- Doğrulama: `test_retry` (6 test): geçici hata yeniden deneniyor ve başarılı oluyor; 5 denemenin bekleme süreleri; programlama hatası yeniden denenmiyor; JSON yük; 6 saatlik tekilleştirme; saatlik takip 5 deneme sonra tek uyarı veriyor. `test_scheduler`: yedek 5 kez deneniyor. Önce kırmızı, sonra yeşil.

## v0.99.48 – 04.11.2026 (K-70 ilerlemesi /durum'da ve cuma raporunda hesaplanıyor)
- Kullanıcı "yüzde kaç olduk" diye sormak zorunda kalmasın, kota da harcanmasın diye ilerleme betikle hesaplanıyor. `/durum`'un ve cuma raporunun SLO bölümünün altında yeni satır var: "🎯 Güvenilirlik (K-70): gözlem x/20 seans · SLO a/b · model doğrulama c/14". Altında "tam güvenilir: hayır (eksik: …)" yazıyor.
- Gözlem: 03.11'den beri gönderilmiş her veri günü bir kez sayılıyor.
- "Tam güvenilir: evet" yalnız bütün ölçütler aynı anda tuttuğunda yazılıyor: en az 20 seans gözlem, bütün SLO'lar hedefte, 14/14 model doğrulama raporu ve ölçülmüş veri doğruluğu.
- Doğrulama: `test_progress` (4 test): aynı gün bir kez sayılıyor; eksik ölçüt "hayır" diyor ve nedenini yazıyor; her şey tamamsa "evet"; `/durum` satırı. Önce kırmızı, sonra yeşil.

## v0.99.47 – 04.11.2026 (model kapısı: doğrulanmamış model kendiliğinden işlem yapamaz; K-72)
- Yeni `core/reports/model_gate.py`: Yüksek riskli bir model yalnız güncel ve "kullanılabilir" kararlı bir bağımsız doğrulamayla kendiliğinden bir şey değiştirebiliyor. Kısıtlı, kullanılamaz, süresi geçmiş ya da raporsuz model yalnız bilgi veriyor. Karar doğrulama raporundan okunuyor, modelin kendi sonucundan değil.
- Günlük sinyal adımı artık iki koşul arıyor: ML filtresinin örneklem dışı geçişi ve M30'un açık kapısı. Bugün M30 kapalı (bağımsız doğrulanmadı).
- `/durum`'a "Model kapısı" satırı eklendi: her otomatik eylem, açık ya da kapalı olduğu ve nedeni.
- Kullanıcının "%90'ın altını karantinaya al" isteğinin uygulanabilir karşılığı bu; doğrulama yüzde değil karar üretiyor (DECISIONS K-72).
- Doğrulama: `test_model_gate` (5 test): yalnız güncel "kullanılabilir" kapıyı açıyor; kısıtlı, kullanılamaz, süresi geçmiş ve raporsuz kapalı; yüksek riskli olmayan model kapıya takılmıyor; `/durum` metni; günlük adım kapalı kapıda kayıt yazmıyor. Önce kırmızı, sonra yeşil.

## v0.99.46 – 04.11.2026 (sinyal kaydı: gerekçe, risk, geçerlilik, BIST 100 karşılaştırması; K-70 madde 4)
- **Defterde yeni alanlar** (eski defterler kendiliğinden yükseltiliyor):
  - `reason`: tetik, göstergeler ve ML olasılığı. Örnek: "dip dönüşü; RSI 31,2; Stoch %K 14,0; …; ML %70".
  - `risk_tl`: stop kart fiyatında gelirse kayıp (lot × fiyat × %2).
  - `valid_until`: girilebilecek son gün; kartta kartın kendi günü.
  - `horizon`: işlemde en çok kaç seans kalınacağı (10).
  - `bench_r`: BIST 100'ün aynı günlerdeki getirisi, giriş açılışından çıkış kapanışına. Bir kez yazılıyor, sonra yeniden hesaplanmıyor.
- **Performans:** Kapanmış sinyaller sayılıyor; kazananlar ve kaybedenler ayrı ortalamayla veriliyor; BIST 100 ortalaması ve fark hesaplanıyor. `/durum`'da "📏 Sinyal performansı" satırı olarak görünüyor.
  - Endeks verisi olmayan işlem varsa karşılaştırma yapılmıyor ve "karşılaştırma yok" yazılıyor; eksik değer sıfır sayılmıyor.
  - Satır küçük örneklem uyarısı taşıyor.
- Doğrulama: `test_signal_record` (7 test): alanlar ve risk elle; eski defter yükseltmesi; iki işlemde kazanan, kaybeden ve BIST 100 elle (%+3,85, %-2,15, endeks %+1,49); `/durum` satırı; boş defter; endeks yoksa sıfır sayılmıyor; `/tara ai` kartı gerekçeyi yazıyor. Önce kırmızı, sonra yeşil.

## v0.99.45 – 04.11.2026 (30.10 eksiğinin nedeni bulundu; eksik kapanış "hafta sonu" diye gizlenmiyor)
- **Kanıt (kullanıcının PC'si, eski klasörün `runs.csv`'si):** 30.10 Cuma 18:30'da PC kapalıydı. 31.10 Cumartesi 01:36'daki gecikmeli çalışma, depoda 30.10 kapanışı yokken `holiday, hafta sonu` yazıp çıktı.
- **Hata:** Rapor "bugün seans var mı" kontrolünü eksik veri kontrolünden önce yapıyordu. Kaçırılan Cuma, Cumartesi günü "hafta sonu" görünüyordu ve dışarıdan izleme alarm vermiyordu.
- **Düzeltme:** Önce beklenen kapanış kontrol ediliyor. Eksikse sonuç "stale" oluyor: "beklenen 30.10.2026 kapanışı, veri 28.10.2026". Bu durumda Healthchecks alarm veriyor. Hafta sonu ya da tatil ancak veri tamsa yazılıyor.
- 30.10 kaydı geri doldurulmadı (K-70). AUDIT bulgu 5 ve 7, kanıtlarıyla güncellendi: Windows görevleri doğrulandı.
- Doğrulama: `test_calendar` (1 yeni test): 31.10 01:36'da 28.10 verisiyle "stale"; 30.10 verisiyle "hafta sonu". Önce kırmızı, sonra yeşil. Rapor, tarama aboneliği ve ikinci kaynak testleri de geçti.

## v0.99.44 – 04.11.2026 (güncelleme kendiliğinden: yeni klasör, git, saatte bir; K-71)
- **Sorun:** Kullanıcı her sürümden sonra elle `git pull` yapıp botu yeniden başlatıyordu. Otomatik güncelleyici `C:\Projeler\QuantBIST` eski klasörüne sabitti ve zip kopyalıyordu; yeni git klasöründe çalışmazdı.
- **Düzeltme (`scripts/guncelle.py`):**
  - Proje, betiğin kendi klasörü.
  - Git deposunda yalnız CI'ı yeşil commit'e ileri sarma yapılıyor. Başka dal ya da yerel değişiklik varsa durup bildiriyor, hiçbir şeyin üzerine yazmıyor.
  - Bot açılmazsa eski commit'e dönülüyor.
  - 18:00–20:00 rapor saatinde beklenip sessiz kalınıyor.
  - Yedek, deneme kopyasında ruff ve testler, paket kilidi kontrolü aynen duruyor.
- **Yeni `scripts/register_update_task.ps1`:** "QuantBIST Guncelle" görevi her gün 07:40'tan itibaren saatte bir, 16 saat çalışıyor. Kullanıcı bunu bir kez kuruyor.
- Doğrulama: `test_guncelle` (8 yeni test): proje klasörü; temiz depo ileri sarılıyor; yerel değişiklik ve başka dal durduruyor; başarısız ileri sarma bildiriliyor; geri alma; rapor saati; görev betiği. Önce kırmızı, sonra yeşil. Windows'a özgü adımlar (görev, robocopy) burada çalıştırılamaz; ilk gerçek kurulum PC'de Telegram mesajıyla görülecek.

## v0.99.43 – 04.11.2026 (yedek hatası ve telafisi Telegram'a bildiriliyor; K-70 madde 2)
- 21:00 yedek kontrolü yedek alamazsa Telegram'a "⚠️ Yedek alınamadı" mesajı gidiyor; mesajda hata ve ne yapılacağı yazıyor. Eskiden yalnız log'a yazılıyordu.
- 18:30 raporu yedeği almamışsa ve bot 21:00'de aldıysa bu da bildiriliyor (dosya adı ve sayısı). Raporun neden çalışmadığına bakmak gerekiyor.
- Yapılacak bir şey yoksa mesaj gitmiyor: rapor yedeği almıştır ya da seans yoktur.
- Raporun kendi yedek hatası zaten rapor mesajında "⚠️ Yedek alınamadı" satırıyla gidiyordu; değişmedi.
- Doğrulama: `test_scheduler` (BackupCatchUpTest, 3 yeni test): hata bildiriliyor, telafi bildiriliyor, yapılacak iş yoksa sessiz. Önce kırmızı, sonra yeşil.

## v0.99.42 – 04.11.2026 (bağımsız ikinci kaynak: elle indirilen dosya; K-70)
- **Talimat:** Kullanıcının 04.11 güvenilirlik talimatı DECISIONS K-70 olarak kaydedildi: yedi madde, kabul ölçütleri ve tamamlanma koşulu. Kullanıcının istediği üç modülün kurallara uygun biçimi de oraya yazıldı.
- **Yeni modül `core/market/second_source.py`:**
  - Kökeni birincil kaynak (Yahoo) olan kaynak reddediliyor; Yahoo'yu Yahoo'yla karşılaştırmak her zaman "%100 doğru" gösterirdi.
  - Onayı ve koşul belgesi olmayan ağ kaynağı hiç çalışmıyor; robots.txt aşılmıyor.
  - Hata olursa yalnız sıradaki bağımsız kaynağa geçiliyor. Hiçbiri yoksa sonuç "ölçülemiyor".
  - İlk kaynak, kullanıcının indirdiği fiyat dosyası: `python -m core.market.second_source --dosya DOSYA.csv --kaynak "…"`. Virgül ya da noktalı virgül ayraç, ondalık virgül ve gün.ay.yıl tarih okunuyor.
  - Karşılaştırma kuralları ve toleransı mevcut `crosscheck.compare` ile aynı, değişmedi.
- **SLO:** "Veri doğruluğu", dosya özetiyle haftalık araştırma özetinden hangisi yeniyse onu kullanıyor ve kaynağı yazıyor. Kapalı ya da eksik özet gerçek bir ölçümün yerine geçmiyor.
- Doğrulama: `test_independent_source` (10 test): birincil kaynak reddi; onaysız ağ kaynağı çalışmıyor; geri düşüş yalnız bağımsız kaynağa; iki dosya biçimi; bozuk dosya reddi; dosyaya konmuş %5'lik fark yakalanıyor; SLO yeni özeti seçiyor; komut özeti yazıyor, Yahoo kökenli dosyayı reddediyor, bozuk hisse kontrolü durdurmuyor. Not: modülün ilk taslağı testten önce yazıldı; SLO bağlantısı önce kırmızı test, sonra kod sırasıyla yapıldı.

## v0.99.41 – 04.11.2026 (güvenilirlik denetimi; model doğrulama sayımı düzeltildi)
- **Denetim:** Kullanıcının 04.11 güvenilirlik talimatına göre `docs/AUDIT.md` "EVRE 1" yazıldı. Her tamamlanma ölçütünün bugünkü durumu kanıtıyla birlikte yazıldı, bulgular önem sırasına kondu, iş sırası belirlendi. Sistem "tam güvenilir" değil; ölçütlerin çoğunda örneklem yetersiz ya da ölçüm yok.
- **Hata 1:** `/durum` "6/11 doğrulandı" diyordu. M15'in raporundaki "## 5. Karar: **kısıtlı kullanılabilir**" satırı okunmuyordu.
- **Hata 2:** MODELS.md'de YÜKSEK olan M30 (ML filtresi) sayıma girmiyordu. Sinyal onay katmanı ve kart kuralı (M31) ile sanal sinyal defteri (M32) envanterde hiç yoktu.
- **Doğru durum:** 14 yüksek riskli modelden 7'si doğrulandı; hepsi "kısıtlı kullanılabilir". Sayı küçüldü, çünkü doğrulanmayan modeller artık gizlenmiyor.
- Doğrulama: `test_model_validation` (3 yeni test): MODELS.md'deki her YÜKSEK satır sayılıyor; depodaki her doğrulama raporu okunuyor; başlık satırındaki karar okunuyor. Önce kırmızı, sonra yeşil.

## v0.99.40 – 04.11.2026 (geri doldurulamayan eski eksik kalıcı uyarı vermiyor)
- **Hata (kendi denetimimden):** `/durum`'daki "Canlı ölçüm kaydı" kontrolü ilk kayıttan bugüne bütün geçmişe bakıyordu. 30.10'un eksik kaydı geri doldurulamadığı için bu satır sonsuza kadar ⚠️ kalacaktı. Böyle bir uyarı yeni sorunları gizler. 03.11'de "7 gün sonra kalkar" demiştim; bu yalnız SLO satırı için doğruydu, bu kontrol için değil.
- **Düzeltme:** SLO'daki gibi yalnız son 7 gündeki kaydı olmayan ya da geç kaydedilen seans ⚠️ veriyor. Daha eski eksik metinde "7 günden eski; geri doldurulamaz, uyarı değil" notuyla görünmeye devam ediyor. Bozuk satır, tekrar kayıt ve boş dosya her zaman uyarıyor.
- Doğrulama: `test_health` (1 yeni test): pencere içindeki eksik uyarıyor, pencere dışındaki uyarmıyor ama yazılıyor. Önce kırmızı, sonra yeşil.

## v0.99.39 – 03.11.2026 (basılmayan kart ertesi gün düşüyor)
- **Hata:** Düğmesine hiç basılmayan `/tara ai` kartı defterde sonsuza kadar "onay bekliyor" kalıyordu ve `/durum`'daki "onay bekleyen kart" sayısı günler geçtikçe büyüyordu. Bu kartlar zaten girilemiyordu, çünkü düğme yalnız kartın günü geçerli (K-67).
- **Düzeltme:** Kartın günü geçince kart "zaman aşımı" oluyor. Bu, ertesi gün düğmeye basılmasıyla aynı sonuç. Defter iki yerde temizleniyor: 18:30 günlük adımında ve yeni bir `/tara ai` kart yazmadan önce. `/durum` yalnız bugünün bekleyen kartlarını sayıyor.
- Doğrulama: `test_control` (2 yeni test): dünkü kart düşüyor, bugünkü kalıyor, sayı 1; ikinci temizlik bir şey yapmıyor; günlük adım eski kartı düşürüyor. Önce kırmızı, sonra yeşil.

## v0.99.38 – 03.11.2026 (belgeler eksiksiz: K-68 sonucu, K-69, yol haritası)
- Bugünkü işlerin belge denetimi yapıldı; bulunan altı eksik kapatıldı.
  - DECISIONS: K-68'e sonuç eklendi (GEÇMEDİ, Actions 41716706686).
  - DECISIONS: Yeni karar K-69: sürekli açık bot raporun kaçırdığı işleri telafi ediyor (arka plan `/tara ai`, saatlik kur, 21:00 yedek, süreç başına geçici dosya).
  - DECISIONS: Kur önbelleği notu güncellendi.
  - ROADMAP: "Kaldığım yer" 03.11 durumuna getirildi; tarihli açık işler yazıldı: 03.02.2027 ileri test, Kasım sonu K-36 kararı, Aralık'ta tatil teyidi. Ö29'un durumu güncellendi.
  - HANDBOOK: "Card rule study" iş akışı zaman çizelgesine eklendi.
- Kod değişmedi.

## v0.99.37 – 03.11.2026 (K-68 sonucu: kartın kuralı geçmedi, kart bunu söylüyor)
- **Ölçüm (Actions 41716706686):** 207 tetik, 30 hisse. Ortalama net %+0,10, rastgele seanslarda %-0,09; fark %+0,19, %95 aralık %-0,25 – %+0,61. Hedef %26, stop %74, süre dolumu %0. GEÇMEDİ: tetik günleri rastgele girişten ayırt edilemiyor. Ayrıntı RESEARCH_LOG'da.
- `/tara ai` kartına yeni satır eklendi: "Kartın kuralı geçmişte (K-68): 207 tetikte hedef %26, stop %74; ortalama net %+0,10, rastgele seanslar %-0,09 (…; rastgele girişten ayırt edilemedi)". Bilgisayarda daha yeni bir `logs/card_study.json` varsa satır onu gösteriyor.
- Kural, stop, hedef ve eşik değiştirilmedi (K-68).
- Doğrulama: `test_control` (1 yeni test) kayıtlı sonucun kartta göründüğünü sınıyor. Önce kırmızı, sonra yeşil.

## v0.99.36 – 03.11.2026 (kartın kendi kuralı ölçülüyor, K-68)
- Kartın önerdiği kural hiç ölçülmemişti: dip dönüşü tetiği, ertesi açılışta giriş, %2 iz süren stop, %4 kâr al, en çok 10 seans. Ölçüm kuralı ölçümden önce DECISIONS K-68'e yazıldı.
- Modül `core/analytics/card_study.py`: sanal defterin takip fonksiyonunu birebir kullanıyor. Tetik olaylarını aynı hisselerin bütün seanslarından girilen aynı kuralla karşılaştırıyor; aralık gün blok bootstrap ile hesaplanıyor. Holdout okunmuyor.
- GitHub Actions'ta yeni iş akışı: "Card rule study" (`card-study.yml`, elle başlatılıyor).
- Doğrulama: `test_card_study` (6 test): elle hesaplanmış bir iz süren stop işlemi; açık kalan son satırlar dışarıda kalıyor; olaylar arası 10 seans boşluk; rastgele yürüyüş geçmiyor; holdout okunmuyor; az olayda doğru gerekçe.

## v0.99.35 – 03.11.2026 (kart, modelin gerçek geçmiş isabetini yazıyor)
- `/tara ai` kartı eskiden yalnız "model geçmedi" diyordu. Artık ✅'e basmadan önce ölçülen rakamı da gösteriyor. Örnek: "Geçmiş ölçüm: onaylanan 42 sinyalde isabet %26,2, tüm tetiklerde %33,6 (onay isabeti artırmadı; isabet: 10 seans sonra kapanış ≥ +%3; BIST 100, örneklem dışı, K-64, Actions 41645852277)".
- Kaynak: Bilgisayarda daha yeni bir örneklem dışı rapor (`logs/signal_filter_gunluk.json`) varsa o kullanılıyor. Yoksa RESEARCH_LOG'a yazılmış K-64 sonucu kullanılıyor; ölçüm GitHub Actions'ta yapıldığı için bilgisayarda genelde rapor yok. Rakam ya da eşik değiştirilmedi.
- Not: Ölçümdeki isabet tanımı (10 seans sonra ≥ +%3) kartın %2 stop / %4 hedef kuralıyla aynı değil; kart bunu açıkça yazıyor.
- Doğrulama: `test_control` (2 yeni test): kayıtlı rakamlar kartta görünüyor; daha yeni bir rapor varsa onun yerine geçiyor ve "artırmadı" ifadesi kalkıyor. Önce kırmızı, sonra yeşil.

## v0.99.34 – 03.11.2026 (iki süreç aynı geçici dosyayı paylaşmıyor)
- Bulgu (kendi incelememden): v0.99.32–33 ile bot da kur önbelleğine ve yedeğe yazıyor. Bot ile 18:30 raporu iki ayrı süreç ve ikisi aynı `….tmp` dosyasını kullanıyordu. Aynı anda yazarlarsa biri ötekinin yarım dosyasını yerine koyabilir, Windows'ta da yazma hata verebilirdi.
- Düzeltme: Altı atomik kayıt noktası artık süreç numarasıyla ayrı bir geçici dosya kullanıyor (`usdtry.<pid>.tmp`): kur önbelleği, yedek, sanal emirler, tarama abonelikleri, kart önbelleği ve rapor durumu. `.gitignore` her `*.tmp` dosyasını dışarıda tutuyor.
- Doğrulama: `test_macro` (TwoWritersTest): geçici dosya süreç numarasını taşıyor, kayıttan sonra geride kalmıyor. Önce kırmızı, sonra yeşil. İlgili 259 test yeniden geçti.

## v0.99.33 – 03.11.2026 (yedeği rapor almazsa bot alıyor)
- 02.11'de yedek yoktu, çünkü o gün 18:30 raporu çalışmamıştı. Artık sürekli açık olan bot her seans günü 21:00'de bakıyor: günün yedeği (`quantbist_YYYY-AA-GG.zip`) yoksa kendisi alıyor. Rapor yedeği zaten aldıysa hiçbir şey yapmıyor. Tatil günlerinde de bir şey yapmıyor.
- Hata botu durdurmuyor, log'a yazılıyor. Eksik gün `/durum`'un Yedek SLO'sunda görünmeye devam ediyor.
- Doğrulama: `test_scheduler` (BackupCatchUpTest): eksik yedek alınıyor; var olana dokunulmuyor; 29.10 (bayram) atlanıyor; iş kaydediliyor ve hatada sessiz kalıyor. Önce kırmızı, sonra yeşil.

## v0.99.32 – 03.11.2026 (kuru bot saatlik tazeliyor)
- Kur artık yalnız 18:30 raporuna bağlı değil. Sürekli açık olan bot saatte bir, önbellekte eksik olan son iki haftanın TCMB bültenlerini soruyor (en çok 10 istek, 30 sn). Önbellek tamsa hiç istek atmıyor. Rapor bir akşam kuru alamazsa bir saat içinde telafi ediliyor (03.11: kur 23.10'da kalmıştı).
- Günün bülteni 16:00'dan önce sorulmuyor. TCMB bülteni ~15:30'da yayımlıyor; daha önce gelen 404 "o gün bülten yok" diye kalıcı kaydedilirdi.
- Hata botu durdurmuyor, yalnız log'a ve `logs/usd_fetch.json`'a yazılıyor.
- Doğrulama: `test_macro` (RefreshTest): 14:00'te bitiş dün, 16:00'da bugün; hata 0 döndürüyor. `test_scheduler` (MacroRefreshTest): iş saatlik kaydediliyor ve tazelemeyi çağırıyor. Önce kırmızı, sonra yeşil.

## v0.99.31 – 03.11.2026 (kur neden eski kaldı, /durum söylüyor)
- **Sorun:** `/durum` kuru 23.10.2026'da takılı gösterdi ama nedenini söylemedi. TCMB bülteni çekilirken bağlantı hatası, HTTP hatası ve okunamayan dosya sessizce atlanıyordu.
- **Teşhis:** Her bülten çekişi `logs/usd_fetch.json`'a yazılıyor: kaç bülten soruldu, kaçı eklendi, kalanı neden olmadı (bağlantı hatası, HTTP kodu, bülten okunamadı, bülten tarihi farklı). Sorun olursa log'a da uyarı düşüyor.
  - Kur 5 günden eskiyse `/durum`'un Makro veri satırı son denemeyi ve son 14 günde boş kaydedilen günleri gösteriyor. Kur güncelse bu ayrıntı yazılmıyor.
- **Onarım komutu:** `python -m core.market.macro --usd 2026-10-20 --yeniden`. Boş kaydedilmiş günleri unutup yeniden soruyor, sonra durumu yazıyor.
- Doğrulama: `test_macro` (FetchReasonTest, 5 yeni test): dört ayrı hata türü sayılıyor; hafta sonu istek yoksa dosya yazılmıyor; eski kurda neden yazılıyor, güncel kurda yazılmıyor; `--yeniden` yalnız boş günleri siliyor. Önce kırmızı, sonra yeşil.

## v0.99.30 – 03.11.2026 (/panik artık /tara ai'yi beklemiyor)
- **Hata:** 03.11.2026 22:48'de `/tara ai` modelini eğitirken gönderilen `/panik` ve `/devam` iki dakika cevapsız kaldı. Bot komutları sırayla işliyor; uzun tarama acil durdurmayı arkasında bekletiyordu.
- **Düzeltme:** `/tara ai` artık arka planda çalışıyor; komut hemen dönüyor, sonuç bitince geliyor. Bu arada `/panik`, `/durum` ve diğer komutlar anında cevaplanıyor.
  - Panik tarama sürerken basılırsa, tarama sonunda kart deftere yazılmıyor (kilit `add`'i reddediyor), düğmeler de "kilitli" diyor.
  - İkinci bir `/tara ai` ilki bitmeden gelirse model iki kez eğitilmiyor: "önceki hâlâ çalışıyor" cevabı veriliyor.
- `/durum`'daki boş defter satırı güncellendi: sistem kendiliğinden sinyal yazmıyor, `/tara ai` kartındaki ✅ ile kullanıcı giriyor.
- Doğrulama: `test_control` (ResponsivenessTest): tarama bitmeden `/panik` cevaplanıyor; ikinci `/tara ai` bekletiliyor, model bir kez çağrılıyor. Önce kırmızı, sonra yeşil.

## v0.99.29 – 03.11.2026 (v3.0: butonla onay, %1 risk lotu, iz süren stop)
- **Manuel onay odası (K-67):** `/tara ai`'nin %60 üstü kartlarının altında [✅ İşleme Gir] ve [❌ İptal Et] düğmeleri var.
  - Basılana kadar pozisyon açılmaz; kart defterde "onay bekliyor" olarak durur.
  - İşleme Gir: ertesi seans açılışında sanal giriş, takip başlar; düğmeler kalkar ve sonuç yazılır.
  - İptal Et: kart atılır. Ertesi gün basılırsa "süresi doldu".
  - Düğmeler kullanıcı kimliği listesinden geçer; panik ya da şalter açıkken işlem açmaz.
- **%1 risk kalkanı:** Kartta lot sayısı ve toplam maliyet var. Lot = kasa × %1 ÷ (fiyat × %2), boş nakitle sınırlı. Kart, pozisyonun kasadaki payını ve boşluklu açılış riskini yazıyor.
- **İz süren stop:** Stop, zirvenin %2 altını yalnız yukarı yönde izliyor; bir mumun kendi yükseği o mumun stopunu yükseltmiyor.
  - `/durum` zirveyi, güncel stopu, stop gelirse sonucu ve toplam dinamik riski gösteriyor.
- **Panik:** Onay bekleyen kartları da iptal ediyor.
- Eski defter dosyaları yeni sütunlarla (lot, zirve) otomatik yükseltiliyor.
- Doğrulama: `test_control` (ApprovalTest, 7 yeni test):
  - elle lot: 105.430 TL, 250 TL → 210 lot;
  - nakit sınırı;
  - giriş, iptal, süre dolumu, kilit ve tek seferlik karar;
  - iz süren stop elle (zirve 103,9 → stop 101,82, kâr kilitlendi);
  - eski defter yükseltmesi;
  - başka kullanıcının düğmesi yok sayılıyor.

## v0.99.28 – 03.11.2026 (çift yönlü yönetim)
- **Kullanıcı kimliği listesi:** Komutlar ve `/tara` düğmeleri yalnız `.env`'deki CHAT_ID sohbetinden ve USER_ID kullanıcısından gelirse işleniyor. USER_ID boşsa CHAT_ID kullanılıyor; özel sohbette ikisi aynı.
- **`/panik`:** Açık ve bekleyen sanal sinyalleri iptal ediyor ve sistemi kilitliyor: saatlik takip, günlük sinyal adımı, tarama abonelikleri, yeni sinyal ve `/tara` duruyor. Kilit dosyada, yeniden başlatmada sürüyor. **`/devam`** kilidi kaldırıyor.
- **`/durum`:** Sanal kasa (gerçekleşmiş + açık pozisyonlar), her açık sinyalin anlık kâr/zararı, stop ve hedefi, panik ve şalter durumu.
- **`/tara ai`:** BIST 30'da teknik tetik → AI onay katmanı.
  - Olasılık ≥ %60: zengin mesaj (teknik durum, güven skoru, giriş bölgesi, %2 stop, %4 kâr al).
  - Altı: "AI Reddi: olasılık %X".
  - Katman doğrulanmadığı için (K-64) mesajlar "bilgi amaçlı" etiketli; deftere sinyal yazılmıyor.
  - Model ilk kullanımda eğitiliyor, her Cuma yeniden eğitiliyor.
- Doğrulama: `test_control` (8 test) ve kullanıcı kimliği testleri:
  - başka kullanıcının düğmesi yok sayılıyor;
  - panik iptal ediyor, kilitliyor, `/devam` açıyor;
  - kasa elle hesapla aynı: giriş 100 → 102,50 = +250 TL;
  - onay ve ret mesajları; doğrulanmamışken deftere yazılmıyor.

## v0.99.27 – 03.11.2026 (sinyal onay katmanı ölçüldü: geçmedi)
- **Günlük BIST 100:** accuracy %62,4 (her şeye "hayır" diyen model %66,4).
  - Onaylanan 42 sinyalin isabeti %26,2, taban %33,6; tabandan kötü.
- **Saatlik BIST 30:** accuracy %74,5 ("hep hayır" %76,4).
  - Onaylanan 39 sinyalin isabeti %41,0, taban %23,6.
  - Umut verici ama örnek, önceden yazılan 50'nin altında.
- Katman bota bağlanmadı; eşikler değiştirilmedi. Saatlik kural 02.11.2026 sonrası yeni veride ileri test olarak yeniden ölçülecek (en erken 03.02.2027). Ayrıntı: RESEARCH_LOG.

## v0.99.26 – 03.11.2026 (sinyal defteri: seans içi takip ve kilitlenen şalter)
- **Seans içi takip** (`core/signals/live.py`): Bot işlem günlerinde 10:00–19:00 arası her saat açık sinyallerin hisselerini saatlik mumlarla denetliyor. Giriş, hedef ve stop olunca Telegram'a yazıyor. Seans sonunda günlük mumlarla tekrar denetleniyor; süre dolumu orada kapanıyor.
- **Şalterin yeni tanımı (K-65):** O gün kapanan sanal işlemlerin net zararı defterin %6'sına ulaşırsa bot o gün kendini kilitliyor; `/tara`, tarama abonelikleri ve yeni sinyal reddediliyor. Ertesi gün kilit kalkıyor.
  - Önceki tanım (açık pozisyonlar dahil defter değerindeki düşüş) kaldırıldı.
  - Şalter açıldığında Telegram'a bir kez haber veriliyor.
- **Hata dayanımı:** Bir hissenin bozuk verisi diğerlerinin takibini durdurmuyor; ağ hatası loglanıp bir sonraki saatte yeniden deneniyor. Defter dosyası yoksa hiçbir şey oluşturulmuyor.
- Doğrulama: `test_signal_book` (18 test, elle hesaplanmış):
  - iki pozisyonun %70'e boşlukla düşmesi −%6,03 ile kilidi açıyor; tek normal stop (−%0,215) açmıyor; açık zarar sayılmıyor;
  - seans içinde hedef saat saat bulunuyor; saatlik veri süre dolumu yapmıyor;
  - şalter mesajı bir kez geliyor; kilit ertesi gün kalkıyor;
  - `/tara` kilitliyken reddediliyor.

## v0.99.25 – 03.11.2026 (sinyal onay katmanı: meta-etiketleme)
- **Yeni: `core/ml/signal_filter.py`** (K-64; kural ölçümden önce yazıldı).
  - Teknik tetik ("dip dönüşü") bir aday sinyal üretiyor; RandomForest bu sinyalin başarı olasılığını veriyor.
  - Olasılık ≥ 0,60 ise "onaylandı", altındaysa "yalancı sinyal".
- **Öznitelikler:** RSI, ADX, Stochastic, MACD histogramı, Bollinger %b, ATR oranı, CMF, EMA 50/200'e yüzde uzaklık ve hacim anomalisi (o mumun hacmi ÷ önceki 5 mumun ortalaması).
- **Sızıntı yok:**
  - öznitelikler yalnız o mum ve öncesinden;
  - eğitim satırının etiketi, test edildiği ilk olaydan önce bilinmiş olmalı (dış değerlendirmede de ayar aramasında da);
  - 02.11.2026 sonrası kullanılmıyor.
- **Ezberleme denetimi:** `max_depth` {3, 4, 5} ve `min_samples_leaf` {10, 25, 50} yalnız eğitim verisi içinde, zaman sıralı çapraz doğrulamayla (log-loss) seçiliyor.
- **Rapor:** `python -m core.ml.signal_filter --zaman gunluk|saatlik` doğruluğu (accuracy) yazıyor; yanında taban oran ve onaylanan sinyallerin isabeti de var.
- Gerçek veriyle ölçüm iki iş akışında: günlük BIST 100 ("Screen templates explain") ve saatlik BIST 30 ("Hourly data check").
- Doğrulama: `test_signal_filter` (7 test):
  - elle hesaplanmış etiket ve hacim anomalisi;
  - geleceğe bakmama;
  - temizlenmiş katlar ve holdout;
  - ayarların ızgaradan seçilmesi;
  - 0,60 karar sınırı;
  - rastgele veride geçmeme ve doğruluğun ekrana basılması.

## v0.99.24 – 03.11.2026 (dip dönüşü ölçüldü: geçmedi)
- **Gerçek veride ölçüm** (BIST 30, 1 yıl saatlik, 30/30 hisse): 576 olay.
  - 16 mum sonra ortalama −%0,22; rastgele saatlerde −%0,19.
  - Fark −%0,02 (%95 aralık −%0,61 … +%0,55); kazançlı olay %48.
- Tetik bota bağlanmadı (K-63); eşikler değiştirilmedi. Ayrıntı: RESEARCH_LOG.

## v0.99.23 – 03.11.2026 (dip dönüşü tetiğinin ölçümü)
- **Yeni: `core/analytics/dip_study.py`.** Kural ölçümden önce yazıldı (K-63).
  - Olay: tetiğin oluştuğu saatin kapanışı; aynı hissede 16 mum içinde gelen yeni tetik ayrı olay sayılmıyor.
  - Sonuç: ertesi saat açılışında giriş, 16 mum sonra çıkış, maliyet düşülü.
  - Karşılaştırma: aynı hisselerin tüm saatlerinden aynı kuralla girişler.
  - %95 aralığı gün blok bootstrap ile. 02.11.2026 sonrası kullanılmıyor.
- "Hourly data check" iş akışı ölçümü de çalıştırıyor.
- Doğrulama: `test_dip_study` (7 test):
  - elle hesaplanmış getiri;
  - olay ayıklama kuralı;
  - rastgele veride geçmiyor; gömülü gerçek etkiyi buluyor;
  - holdout kesiliyor.

## v0.99.22 – 03.11.2026 (BIST 30 kodları düzeltildi, saatlik veride tek tek yeniden deneme)
- **Listede iki kod düzeltildi** (gerçek Yahoo verisiyle denendi, Actions 41637982348):
  - EKOY.IS → **EKGYO.IS** (Emlak Konut): EKOY Yahoo'da yok.
  - KOZAL.IS → **TRALT.IS** (Koza Altın'ın güncel kodu, verisi 24.11.2025'te başlıyor): KOZAL artık veri döndürmüyor.
- **Saatlik indirici:** Toplu istekte boş dönen hisseyi bir kez tek başına yeniden istiyor. ISCTR.IS 30'luk istekte boş dönmüş, tek başına istenince tam gelmişti.
- Doğrulama: `test_a_ticker_empty_in_the_batch_is_asked_alone` (önce kırmızıydı).

## v0.99.21 – 03.11.2026 (iki gerçek veri sonucu)
- **ML ikinci kural (goreli20) ölçüldü: filtre kapalı.**
  - Yaklaşık BIST 30: isabet %45,9, taban %44,6.
  - BIST 100: isabet %45,0, taban %41,7.
  - BIST 100'de model her yıl tabanın biraz üstünde, ama fark güven aralığı içinde. Eşik değiştirilmedi. Ayrıntı: RESEARCH_LOG.
- **Saatlik veri gerçek Yahoo'da denendi.**
  - 27/30 hisse geldi (57.023 mum).
  - EKOY.IS ve KOZAL.IS için Yahoo "veri yok" diyor; ISCTR.IS'den kullanılabilir mum gelmedi.
  - "Hourly data check" iş akışına hisse girişi ve verisi gelmeyen hisse için ham veri tanısı eklendi.

## v0.99.20 – 03.11.2026 (BIST 30 listesi, saatlik veri, genişletilmiş göstergeler)
- **BIST 30 listesi** `core/config/bist30.py` ve `data/bist30.csv` dosyalarında (kullanıcının verdiği 30 hisse). `/tara evren=bist30` artık çalışıyor. EKOY.IS Yahoo'da bulunmayabilir (EKGYO kastedilmiş olabilir); indirici verisi gelmeyen hisseyi adıyla raporluyor.
- **Saatlik veri: `core/market/hourly.py`.**
  - 30 hissenin son 1 yılı tek toplu yfinance isteğiyle indiriliyor; ağ hatasında 3 kez yeniden deneniyor.
  - Temizlik: NaN, sıfır ya da eksi fiyat, yüksek < düşük ve tekrar eden saatler atılıyor. Saat İstanbul'a çevriliyor. Henüz kapanmamış son saat atılıyor.
- **Genişletilmiş göstergeler: `core/market/extended.py`.** Her zaman dilimindeki fiyat tablosuna uygulanabiliyor; `ta` kütüphanesiyle vektörel.
  - EMA 50/200 ve fiyata uzaklıkları, ADX(14), RSI(14), yavaş Stochastic (14, 3, 3), MACD, Bollinger (20, 2) ve %b, ATR(14), CMF(20), OBV.
- **"Dip dönüşü" tetiği:** (RSI < 35 veya Stoch %K < 20) ve Bollinger %b ≤ 0,10 ve MACD histogramı sıfırın altında yükseliyor. Kural çıktısıdır; henüz ölçülmedi.
- **"Hourly data check" iş akışı:** gerçek Yahoo verisiyle indirme ve tarama.
- Doğrulama: `tests/test_data.py` (10 test, ağsız):
  - liste ve CSV aynı;
  - temizlik kuralları ve İstanbul saati;
  - tek toplu istek, yeniden deneme, verisi gelmeyen hissenin raporlanması;
  - göstergeler elle hesap ve kütüphaneyle aynı; geleceğe bakmıyor;
  - tetiğin doğruluk tablosu.

## v0.99.19 – 03.11.2026 (ML filtresi, ikinci kural: goreli20)
- **Yeni kural, ölçümden önce yazıldı (K-62).** Soru: "Hisse, ertesi açılıştan 20. seans kapanışına kadar, maliyetten sonra XU100'ü geçer mi?"
  - Öznitelikler ve model ilk kuralla aynı.
- **Daha dürüst ölçüm.**
  - Test günleri 20 seans arayla seçiliyor; aynı hissenin test etiketleri üst üste binmiyor.
  - İsabetin %95 aralığı, test tarihleri yeniden örneklenerek hesaplanıyor (aynı gün birlikte hareket eden hisseler bağımsız sayılmıyor).
- `python -m core.ml.ml_filter --rule goreli20`; sonuç `logs/ml_report_goreli20.json`. Canlı filtre ve sanal defter ilk kurala bağlı kalıyor; bu kural geçerse bağlama ayrı adım.
- Doğrulama:
  - elle hesaplanmış etiket: +%10'a karşı XU100 +%8 → 1; XU100 +%10 → maliyet yüzünden 0;
  - tavan açılış;
  - 20 seans aralıklı test günleri;
  - bootstrap aralığı Wilson aralığından dar değil;
  - rastgele veride filtre kapalı.

## v0.99.18 – 03.11.2026 (PC kurulumunda bulunan üç hata)
- **Testler gerçek `data\signals.db` dosyasını oluşturuyordu.** PC'deki kurulumun yazma denetimi yakaladı. Günlük defter adımı, ML filtresi kapalıyken ve defter henüz yokken artık dosya oluşturmuyor.
- **`cloudpickle` kilit dosyasına eklendi.** joblib'in bağımlılığı; kurulum "paketler farklı" diyordu.
- **Sürüm numarası düzeltildi.** v0.99.4'ten beri v0.99.3'te kalmıştı. `/durum` artık gerçek sürümü gösteriyor.
- Doğrulama: `test_no_book_is_created_while_the_filter_is_off` (önce kırmızıydı); tüm testlerden sonra `data/` içinde veritabanı yok.

## v0.99.17 – 03.11.2026 (temiz kurulum betiği)
- **Yeni: `scripts/yeni_kurulum.ps1`.** Güncel sürümü eski klasörün yanına, yeni bir klasöre kurar.
  - `.env` dosyasını ve `data\` içindeki kişisel dosyaları (izleme listesi, defter, sanal emirler, `market.db`) kopyalar; sürümdeki dosyaların üzerine eski kopya yazmaz.
  - `setup.ps1` ile ortamı kurar ve testleri çalıştırır.
  - Eski klasörü yalnız okur: hiçbir şeyi silmez, durdurmaz, değiştirmez. Hedef klasör varsa durur.
- Doğrulama: `test_install_script`. Silme/durdurma komutu yok; yalnız eksik dosyalar kopyalanıyor; gizli bilgi yok; Windows PowerShell 5.1 için yalnız ASCII.

## v0.99.16 – 03.11.2026 (ML filtresinin ilk gerçek ölçümü)
- **Sonuç: ML filtresi kapalı.** Gerçek veride, eğitimde görülmemiş 2023–2026 yıllarında ölçüldü:
  - yaklaşık BIST 30: isabet %34,0, tüm girişlerde hedefe ulaşma %33,8;
  - BIST 100: isabet %34,2, taban %33,4.
  - Model rastgele girişten ayırt edilemiyor; %60 eşiğinin çok uzağında. Ayrıntı: docs/RESEARCH_LOG.md.
- Kapalı filtrenin neden metni Türkçe ondalıkla yazılıyor (%34,0).

## v0.99.15 – 03.11.2026 (BIST 30 hedefi, adım 4: Telegram bağlantısı)
- **`/tara ... ml=evet`.** Eşleşmelerden yalnız ML filtresinin geçirdiklerini listeler; her satıra olasılığı ekler.
  - Filtre örneklem dışı testi geçmediyse liste boş kalır ve nedeni yazılır. Örnek: "ML filtresi kapalı (isabet %52,0 < eşik %60)".
  - `ml=` yazılmazsa `/tara` eskisi gibi çalışır.
- **`/durum`a sanal sinyal defteri ve ML filtresinin durumu eklendi.** Defter değeri, açık ve kapanan sinyaller, hedefe ulaşma oranı ve şalter görünüyor.
- **Günlük çalışma, rapordan sonra:**
  - açık sinyalleri kesin mumlarla izliyor;
  - %6 şalteri denetliyor;
  - filtre açıksa yaklaşık BIST 30'un o günkü sinyallerini deftere yazıyor;
  - modeli Cuma günleri (ya da model dosyası yoksa) bilinen tüm etiketlerle yeniden eğitiyor.
- Doğrulama: `ml=evet` ayrıştırması, kapalı filtrede boş liste ve neden, açık filtrede eleme, üç günlük defter akışı, `/durum` satırları, canlı modelin yalnız bilinen etiketlerle eğitilmesi.

## v0.99.14 – 03.11.2026 (BIST 30 hedefi, adım 3: sanal sinyal defteri)
- **Yeni: `core/signals/store.py`.** Sinyaller SQLite'a (`data/signals.db`) yazılıyor ve fiyatlarla izleniyor.
  - Durumlar: bekliyor → açık → hedef / stop / süre doldu; tavan açılışta "dolmadı".
  - Kurallar ML etiketleriyle aynı (K-60). Sanal bakiye 100.000 TL, sinyal başına 10.000 TL.
- **Şalter:** Defter bir seansta %6 veya daha fazla düşerse o kapanışın sinyalleri kaydedilmiyor.
- **Defter değeri:** Her kapanışta kapanan sonuçlar ve açık pozisyonların o günkü değeri.
- Defter dosyası kişisel: depoya girmiyor, günlük yedeğe giriyor.
- Doğrulama: `test_signal_book` (6 test, elle hesaplanmış):
  - hedef;
  - boşlukla stop;
  - süre dolumu;
  - tavan açılış;
  - iki pozisyonun %30 düşüşünde defterin tam −%6 düşmesi ve şalterin o günü kapatıp ertesi günü açması.

## v0.99.13 – 03.11.2026 (BIST 30 hedefi, adım 2: ML filtresi)
- **Yeni: `core/ml/`.** RandomForest filtresi, şu kuralın hedefe önce ulaşıp ulaşmayacağını tahmin ediyor: "ertesi açılışta giriş, %2 stop, %4 hedef, en çok 10 seans".
  - Öznitelikler: EMA 50/200 mesafeleri, hacim anomalisi (önceki 20 seansa göre z-puanı), RSI, ADX, ATR, Bollinger %b, CMF, Stochastic, OBV eğimi, oynaklık, 5 ve 20 günlük getiri.
  - Ölçüm yalnız eğitimde görülmemiş yıllarda yapılıyor. Eğitim etiketi test yılından önce bilinmiş olmalı; 02.11.2026 sonrası hiç kullanılmıyor.
  - Filtre ancak şu üç koşulla açılıyor: en az 100 sinyal, isabet ≥ %60 ve isabet "zaten hedefe ulaşanlar" oranından anlamlı yüksek (K-59). Aksi halde kapalı kalıyor ve nedeni yazılıyor.
- Gerçek veriyle ölçüm GitHub Actions'taki "Screen templates explain" iş akışında. Sonuç `logs/ml_report.json` dosyasına yazılıyor.
- scikit-learn bağımlılığı eklendi (requirements.lock'ta sabit sürüm).
- Doğrulama: `test_ml_filter` (10 test):
  - elle hesaplanmış etiketler: hedef, stop, aynı gün ikisi, boşlukla stop, süre dolumu, tavan açılış;
  - gelecek değişince geçmiş öznitelikler değişmiyor;
  - eğitimde test yılına ait etiket yok; holdout'a dokunulmuyor;
  - rastgele veride filtre kapalı kalıyor; gömülü gerçek örüntüyü buluyor.

## v0.99.12 – 03.11.2026 (BIST 30 hedefi, adım 1: göstergeler)
- **`/tara` için yeni alan: `cmf`.** Chaikin para akışı (20 gün), −100 ile +100 arası. Örnek: `/tara cmf>10 adx>25 evren=bist30`.
- İstenen diğer göstergeler zaten vardı ve testliydi: EMA 50/200 (`ema50`, `ema200`), ADX(14) (`adx`), Stochastic (`stok_k`, `stok_d`), Bollinger (`bb_ust`, `bb_alt`, `bb_yuzde`, `bb_genislik`), ATR (`atr`, `atr_yuzde`), OBV (`obv_egim`).
- pandas-ta eklenmedi: numpy 2 ile açılmıyor. Proje zaten bakımı süren `ta` kütüphanesini kullanıyor.
- Doğrulama: `test_cmf_by_hand`. Elle hesap ve `ta` kütüphanesiyle aynı; düz mum akış eklemiyor.

## v0.99.11 – 29.10.2026 (bağımsız doğrulama M24: TÜFE penceresi)
- **M24 (dört bazlı sonuç) değişti; yeniden doğrulama gerekir.**
- **Reel getirinin başlangıcı düzeltildi** (ORTA). Başlangıç artık başlangıç ayından önceki ayın sonu. Önceden başlangıç gününde açıklanmış son ay alınıyordu. Örnek: 03.01.2022'de başlayan pencereye Aralık 2021'in %13,58'i giriyordu, reel 10,8 puan düşük çıkıyordu. Bitiş eskisi gibi; açıklanmamış ay tahmin edilmez.
- **Pencerede yeni TÜFE yoksa artık "dönemde yeni TÜFE yayımlanmadı" yazıyor** (ORTA). Önceden reel = nominal bir sayı olarak gösteriliyordu.
- Eski davranışı sabitleyen iki test yeni davranışa göre güncellendi.

## v0.99.10 – 29.10.2026 (bağımsız doğrulama M12: stres testi; M24 raporu)
- **M12 (portföy riski) değişti; yeniden doğrulama gerekir.**
- **Stres pencereleri artık seans sayıyor, satır değil** (ORTA).
  - XU100 verisinde boşluk varsa daha uzun bir düşüş "1 seans" gibi görünüyordu. Doğrulamadaki örnek: 19.01 → 29.01, −%20.
  - Eksik veriye denk gelen pencere atlanıyor, sıradaki en kötü tam pencere alınıyor.
  - Tatiller sayılmıyor. Tatil dosyasının kapsadığı yıllarda (2026–2027) seans sayısı tam tutmalı; daha eski yıllarda bir bayram uzunluğu (5 iş günü) pay var.
- **Fiyatı olmayan pozisyon artık stres testinde adıyla yazılıyor** (ORTA). Önceden sessizce düşüyordu.
- **M24 (dört bazlı sonuç) bağımsız doğrulaması:** kısıtlı kullanılabilir (docs/validation/M24.md).
  - 11 elle hesaplanmış durum kodla aynı.
  - TÜFE dosyası kendi içinde tutarlı: 57 ayda 12 aylık zincir ile yıllık arasındaki en büyük fark 0,03 puan.
  - YÜKSEK bulgu yok. ORTA: TÜFE penceresi gerçek pencereden yaklaşık bir ay geride; kısa pencerede reel = nominal bir sayı gibi gösteriliyor.
- Doğrulama: `test_stress_validation` (3 test, önce kırmızıydı).

## v0.99.9 – 29.10.2026 (bağımsız doğrulama M16: ±%10 içindeki hatalar)
- **M16 (veri kalitesi) değişti; yeniden doğrulama gerekir.**
- **Mumun kendi içinden üç yeni kontrol** (YÜKSEK bulgu: ikinci kaynak kapalıyken ±%10 içindeki hatalar görünmüyordu).
  - Açılış artık yüksek–düşük aralığında mı diye denetleniyor; dışındaysa "hatalı OHLC".
  - Düz mum (açılış = yüksek = düşük = kapanış, işlem var; BERA 27.06.2022 türü) listeleniyor.
  - Ertesi gün açılışı önceki kapanışa geri dönen tek günlük mum listeleniyor. Kural: girişte ve çıkışta en az %3 boşluk, ters yönde, geri dönüş %1,5 içinde. ×1,05 tek günlük hata bu türden.
  - Liste bilgi amaçlı; hisse dışlanmıyor, çünkü gerçek hareketi hatalı olandan ayırmak ikinci kaynak ister. Backtest dışlaması değişmedi (yalnız ±%20 sıçramalar).
- Test yardımcısı `make_ohlcv` artık açılışı aralık içinde üretiyor. Önceki hali gerçekte olamayacak mumlar üretiyordu; rastgele çekiliş sırası korundu, bütün testler aynı sonucu veriyor.
- Doğrulama: `test_candle_integrity` (6 test, önce kırmızıydı). Temiz seride liste boş; kalıcı +%5 hareket listelenmiyor.

## v0.99.8 – 29.10.2026 (bağımsız doğrulama M28: /risk denge; M16 raporu)
- **M28 (risk bütçesi) değişti; yeniden doğrulama gerekir.**
- **`/risk denge` gerçek hesapta artık sınıra gerçekten döndürüyor** (YÜKSEK).
  - Gerçek hesabın değeri yalnız hisselerden oluşuyor, satış toplamı da küçültüyor. Hesap artık küçülen toplama göre çözülüyor ve her ağırlık sınıra inene kadar tekrarlanıyor. Doğrulamadaki örnek: %46,3 eskiden %42,7'ye iniyordu, artık %40'ın altına iniyor.
  - Her azaltmadan sonra hesap yeniden ölçülüyor ve "azaltma sonrası" satırı yazılıyor.
  - Satışla ulaşılamayan sınır hesaplanmıyor, nedeniyle söyleniyor:
    - gerçek hesapta oynaklık ve 1 günlük kayıp (nakit yok, eşit azaltma oranı değiştirmez);
    - hisse sayısı yetmediğinde tek hisse sınırı (2 hisseyle en büyük pay en az %50);
    - zirveden düşüş (gerçekleşmiş kayıp).
- **Ölçülemeyen sınır artık "sınırlar içinde" sayılmıyor** (ORTA); günlük satır "ölçülemedi" diyor.
- **data/risk_limits.csv sorunları artık görünüyor** (ORTA): /risk tablosunda ve günlük satırda.
  - nan ve inf değerleri reddediliyor.
  - Noktalı virgüllü dosya (Türkçe Excel) okunuyor.
  - İki kez yazılmış sınır söyleniyor; satır sırası yerine sıkı olan geçerli.
- **M16 (veri kalitesi) bağımsız doğrulaması:** kısıtlı kullanılabilir (docs/validation/M16.md).
  - Temiz seride yanlış eleme yok (74.900 getiride 0).
  - %30 ve üstü kayıtsız bedelsiz ile bölünmeler %93–100 yakalanıyor.
  - YÜKSEK bulgu: ikinci kaynak kapalı olduğu için ±%10 içindeki hatalar görünmüyor (tek günlük ×1,05 hatalı kapanış, düz mum).
- Doğrulama: `test_risk_budget_validation` (12 test, önce kırmızıydı).

## v0.99.7 – 29.10.2026 (M15 D-7; M12 doğrulama raporu)
- **data/corporate_actions.csv silinirse artık söyleniyor** (doğrulama M15 D-7). Önceden bütün geçmişler sessizce düzeltmesiz kalıyordu; artık günlük raporun sorun listesinde görünüyor.
- **M12 (portföy riski) bağımsız doğrulaması:** kısıtlı kullanılabilir (docs/validation/M12.md).
  - Hesaplar doğru: 11 elle hesaplanmış durumda VaR ve etkin pozisyon sayısı kodla aynı çıktı.
  - Stres pencereleri, kaba kuvvet aramasıyla 300 seride aynı.
  - Sentetik veride VaR aşımı yaklaşık %5 (Kupiec p = 0,19).
  - YÜKSEK bulgu yok. İki ORTA bulgu stres raporunda: fiyatsız pozisyon sessizce düşüyor; pencere seans değil satır sayıyor.
- **M28 (risk bütçesi) bağımsız doğrulaması:** kısıtlı kullanılabilir (docs/validation/M28.md).
  - Ölçüler elle hesapla aynı: Euler katkısı, oynaklık, beta, likidite, düşüş, %80 sarı eşiği.
  - YÜKSEK bulgu: `/risk denge` gerçek hesapta sınıra geri götürmüyor (v0.99.8'de düzeltildi).

## v0.99.6 – 29.10.2026 (bağımsız doğrulama M15: erken düzeltme ve etiketler)
- **M15 değişti; yeniden doğrulama gerekir.**
- **İşlem tarihi gelmemiş satır artık bugünkü fiyatları değiştirmiyor** (D-3).
  - Önceden satır önceden girildiğinde bütün geçmiş, son gün dahil, erken yeni ölçeğe geçiyordu. Doğrulamadaki örnekte kapanış 11,0 iken 6,0 görünüyordu; /tara seviyeleri ve stoplar da kayıyordu.
  - Artık satır, işlem gününün ilk mumu gelince uygulanıyor.
- **"Ham" fiyatın tanımı düzeltildi** (O-3). `raw_bars` belgesi artık doğruyu söylüyor: eski günlerde Yahoo'nun kendi temettü ve bölünme düzeltmesi var; yalnız bizim düzeltmelerimiz yok. Bugünkü kapanış işlem fiyatı. Bedelli katsayısındaki etkisi küçük; doğrulamanın örneğinde 0,5500 yerine 0,5526.
- docs/DATA_CORRECTIONS.md'deki seanssız gün satırı koda uyduruldu (D-7). Fiyatlardan yalnız 08.02.2023 çıkarılıyor; tatil dosyası takvim için.
- Doğrulama: `test_double_adjustment::test_a_future_dated_row_waits_for_its_session` (önce kırmızıydı).

## v0.99.5 – 29.10.2026 (bağımsız doğrulama M15: çift düzeltme)
- **M15 (fiyat düzeltmeleri) değişti; yeniden doğrulama gerekir.**
- **Yahoo bir bölünmeyi sonradan kendisi düzeltirse katsayımız artık ikinci kez uygulanmıyor** (doğrulamanın ORTA bulgusu).
  - Önceden aynı düzeltme iki kez yapılıyordu ve sahte bir sıçrama çıkıyordu. Örnek: %100 bedelsiz sonrası 10 → 10,2 olağan bir gün, +%104 görünürdü.
  - Kural: ham açılış ±%10 limit içindeyse ama katsayıyla limit dışına çıkacaksa, veri zaten düzeltilmiş sayılıyor. Satır uygulanmıyor ve günlük rapordaki sorun listesinde adıyla yazılıyor.
  - Ham verideki sıçraması zaten limit dışında olan satırlar (ör. AYGAZ veri hatası, bedelsizler) eskisi gibi uygulanıyor.
- Önbellek testinin fikstürü, ham veride izi olmayan bir katsayı kullanıyordu (imkânsız +%25 sıçrama). Gerçekçi hale getirildi.
- Doğrulama: `test_double_adjustment`. Düzeltilmemiş veri düzeltiliyor; zaten düzeltilmiş veri olduğu gibi kalıyor ve raporda adı geçiyor; küçük katsayılı gerçek hareket yine düzeltiliyor.

## v0.99.4 – 29.10.2026 (bağımsız doğrulama M15: kurumsal işlem satırları)
- **M15 (fiyat düzeltmeleri) değişti; yeniden doğrulama gerekir.**
- **data/corporate_actions.csv'deki bozuk satırlar artık reddediliyor** (doğrulamanın ORTA bulgusu). Önceden bu satırlar fiyat geçmişini sessizce bozabiliyordu. Reddedilen satırın gerekçesi günlük rapordaki sorun listesine yazılıyor. Reddedilen satırlar:
  - kaynağı boş satır;
  - hafta sonu tarihi;
  - aynı hisse, tarih ve tür ikinci kez (iki kez uygulanırdı);
  - sıfır ya da eksi oran;
  - 0–20 dışındaki katsayı;
  - fiyatı yazılmamış bedelli (eskiden 1 TL varsayılıyordu).
- Otomatik öneriler (`--apply-suggestions`) kaynak olarak "otomatik öneri" yazıyor. Kaynak sütunu olmayan eski biçimli dosyalar okunmaya devam ediyor.
- Doğrulama: `test_corporate_rows`, her red nedeni için bir test. Depodaki dosyanın 29 satırının hepsi temiz yükleniyor.

## v0.99.3 – 29.10.2026 (bağımsız doğrulama M11: iz süren stop)
- **M11 (pozisyon uyarıları) değişti; yeniden doğrulama gerekir.**
- **İz süren stop artık yalnız yukarı gidiyor** (doğrulamanın YÜKSEK bulgusu).
  - Önce her gün "alıştan beri en yüksek kapanış − 2 × ATR" yeniden hesaplanıyordu. ATR büyüyünce stop aşağı kayıyordu (günlerin %38'inde), uyarı neredeyse her gün açılıp kapanıyordu.
  - Artık stop, o güne kadarki en yüksek seviye. Fiyat altına inince uyarı açık kalıyor, gidip gelmiyor.
- **Stop hesaplanamazsa artık söyleniyor.** ATR için mum yetmezse ya da alıştan sonra mum yoksa düşük önemli "stop hesaplanamadı" uyarısı çıkıyor; önceden stop sessizce kayboluyordu.
- **Teyitsiz kurumsal işlem kontrolü sağlamlaştı** (ORTA). Türkçe büyük harfi tanıyor ("TEYİT BEKLİYOR"); "teyit edildi" artık teyitsiz sayılmıyor.
- Doğrulama: `test_stop_ratchet`. ATR büyürken stop düşmüyor; elle hesaplanan en yüksek seviyeye eşit; uyarı açık kalıyor; az mum ve teyit ifadeleri denetleniyor.

## v0.99.2 – 29.10.2026 (bağımsız doğrulama M14'ün iki YÜKSEK bulgusu)
- **M14 (hesap ve defter) değişti; yeniden doğrulama gerekir.**
- **Gerçek hesabın getirisi alım günlerinde yanlıştı.** Yeni alınan paranın kazancı yalnız eski değere bölünüyordu. Örnek: 10.000 TL'ye 10.000 TL eklenip fiyat %5 artınca +%9,9 yazıyordu; büyük bir alımda +%293'e kadar çıkıyordu.
  - Artık Modified Dietz kullanılıyor: konan para dönemin başından, çekilen para sonundan sayılıyor. Aynı örnek +%5,0.
  - Bu endeksi kullanan "bu yana" satırı, risk bütçesindeki düşüş ve hesap düşüşü uyarısı da düzeldi.
  - Eski bir testin beklentisi eski formüle göre yazılmıştı. Elle yeniden hesaplanıp güncellendi: 5 TL komisyon, 10.005 TL'ye göre −%0,05.
- **Sanal hesaba bedelsiz/bedelli girilemiyordu.** %100 bedelsiz, sanal pozisyonu yarıya düşmüş gösteriyordu.
  - Artık `/trade bedelsiz THYAO 900 sanal` (bedelli ve temettü için de) sanal hesaba yazıyor.
  - Sanal alım ve satış yine yalnız `/paper` emriyle.
- Doğrulama: `test_performance_index` (doğrulayıcının örnekleri, büyük alım, satış ve temettü günü, sanal hesap) ve `test_paper_corporate`.

## v0.99.1 – 29.10.2026 (Talimat F: bağımsız doğrulama başladı)
- F'nin kapısı açıldı (K-58).
- Yüksek riskli 11 model için bağımsız doğrulama başladı. Her rapor modeli geliştirmemiş ayrı bir alt ajandan geliyor: geliştirme notlarını görmüyor, yalnız kod, test, belge ve veriyle çalışıyor.
- `/durum`'a "Model doğrulama" satırı geldi: kaç yüksek riskli modelin geçerli raporu var. Süresi geçen ya da "kullanılamaz" çıkan model UYARI veriyor.
- Doğrulama takvimi MAINTENANCE.md'de: yüksek risk yılda bir, orta risk iki yılda bir.
- Doğrulama: `test_model_validation` (kayıt MODELS.md ile aynı; durumlar; süre; `/durum` satırı).

## v0.99.0 – 29.10.2026 (profesyonel filtreler Aşama 4 ve 5)
- **Aşama 4 – temel puanlar** (`core/fundamentals/scores.py`). Formüller K-57'de veri görülmeden sabitlendi (1d5f434): Piotroski F, Altman Z'' (gelişen piyasalar), Beneish M, Greenblatt (kazanç getirisi, sermaye getirisi), Novy-Marx (brüt kârlılık, defter/piyasa).
  - Yayın tarihli depodan okunuyor; değer yayımın ertesi gününden itibaren kullanılıyor.
  - En son dönem bir yıl önceki aynı dönemle karşılaştırılıyor.
  - Eksik kalem "veri yok"; banka benzeri bilançoda "uygulanamaz"; TMS 29 geçişinde değişim ölçüleri hesaplanmıyor.
- Yeni `/temel THYAO`. Depo şu an boş, bu yüzden "veri yok" diyor.
- **Aşama 5 – a5 ön kayıt taslağı** ("kârlılık + değer", H6). RESEARCH_LOG ve RESEARCH_PROGRAM'da; durumu "taslak, onaylanmadı". Onay koşulları: yayın tarihli temel veri, kaynağın kullanım koşulu ve 6 ay kuralı (en erken 27.10.2027). Test yok.
- Doğrulama: `test_fundamental_scores` (10 test).
  - Dört puan elle hesaplanıyor; kısmi Piotroski tam sayılmıyor.
  - Banka benzeri bilanço ve yayından önce görünmeme denetleniyor.
  - TMS 29 geçişi, metin ve komut denetleniyor.

## v0.98.1 – 29.10.2026 (ileri hedef 3: kayıtlı taramaların haftalık özeti)
- Cuma raporunda yeni "📌 Kayıtlı taramalar" bölümü. Her kayıtlı taramanın canlı sonucu gösteriliyor: aynı kriterin `/tara` kayıtlarında 20 seans (yoksa 5) sonra XU100'e göre fark, aralıkla. 30 kayıttan önce "veri birikiyor".
- Kayıtlı taramalar PC'de kişisel dosyada olduğu için özet cumartesi araştırmasında değil, cuma raporunda.
- Doğrulama: `test_weekly_screens` (bölüm, eşik, kayıtsız durum, cuma satırı).

## v0.98.0 – 29.10.2026 (Talimat E: risk bütçesi)
- Tasarım K-56'da sonuç görülmeden yazıldı (575237e) ve aynen uygulandı (`core/alerts/budget.py`).
- **Sınırlar:** kullanıcının `data/risk_limits.csv` dosyası; kişisel, yedekte, şema denetiminde, git dışında.
  - Ölçülen sınırlar: tek hisse, portföy oynaklığı (60 seans), zirveden düşüş, 1 günlük %95 kayıp (250 seans).
  - Tek sektör sınırı "bilinmiyor", çünkü sektör kaynağı yok.
  - Durumlar yeşil / sarı (≥ %80) / kırmızı.
- **Ek ölçüler:** risk katkısı, beta, etkin pozisyon sayısı, kapanma süresi (20 seans hacminin %20'si), birlikte hareket eden çiftler.
- **Komutlar:** `/risk [gercek|sanal]`; `/risk ekle THYAO 100` (ya şöyle olsaydı; emir yok); `/risk denge` (sınırlara dönüş matematiği; "hesap sonucu, öneri değil").
- **Rapor ve uyarılar:** günlük raporda her hesabın altında tek satırlık özet var. Sarı ve kırmızı sınırlar `alerts_log`'a "risk_siniri" kuralıyla giriyor ve tekrar etmiyor.
- **Web:** `/risk/sanal`, `/risk/gercek`.
- HANDBOOK §13 "risk bütçemi nasıl tanımlarım", örnek dosyayla.
- Doğrulama: `test_risk_budget` (15 test).
  - İki hisse, korelasyon 1: oynaklık 1,5σ, risk katkısı ⅓ ve ⅔, beta 1,5; elle hesaplanıyor.
  - Kapanma süresi, düşüş, sınır dosyası okuma ve durum eşikleri denetleniyor.
  - Ya şöyle olsaydı ve denge elle hesaplanıyor.
  - Uyarı önemi, fiyatı olmayan pozisyon, komut ayrıştırma, bot, web, yedek ve şema denetleniyor.

## v0.97.3 – 29.10.2026 (senaryo sonucu: boşluklu açılış)
- İlk gerçek karnede görüldü: ertesi açılış geçersizliğin altına ya da hedefin üstüne boşlukla açılınca R tanımsız kalıyordu ve destek tepkisinin aralığı hesaplanamıyordu.
- Artık böyle bir açılışta girilecek senaryo yok: "dolmadı", tavan/taban açılışı gibi. K-55'e ek olarak yazıldı; şablon parametreleri değişmedi.
- Doğrulama: `test_scenarios` boşluklu açılış testi.

## v0.97.2 – 29.10.2026 (Özellik B: /tara senaryo(...))
- `/tara senaryo(destek_tepkisi)`, `senaryo(direnc_kirilimi)`, `senaryo(trend_geri_cekilme)`: şablonun bugün kurulduğu hisseler. Diğer koşullarla birleşiyor.
- Değer, şablonun kendi gün gün sinyali. Liste ve karne aynı tanımı kullanıyor; geleceği görmüyor.
- Alan adı doğrudan yazılırsa doğru yazımı gösteren bir hata çıkıyor. HANDBOOK alan tablosu güncellendi.
- Doğrulama: `test_scenarios_screen` (yazım, hatalı şablon, değerin şablon sinyaline eşitliği) ve alan tamlığı testi.

## v0.97.1 – 29.10.2026 (Özellik B: karne ve canlı kayıt)
- **Karne** (`core/analytics/scenarios_study.py`). Tarama dönemi; holdout okunmuyor; BIST 100 geçmiş üyeliği; günün varsayılan elemesi. Her şablon için olay sayısı, hedef / geçersizlik / süre doldu oranları, ortalama R ve %95 aralığı (20 seanslık blok bootstrap), en kötü geçersizlik serisi, XU100'e göre fark.
  - PC'de cuma akşamları ya da önbellek yoksa raporla hesaplanıyor, `/senaryo`'da görünüyor.
  - GitHub'da `screens.yml` iş akışında yazdırılıyor.
- **Canlı kayıt:** her akşam tetiklenen senaryolar, sonucu bilinmeden, günde bir kez `logs/scenarios_log.csv`'ye yazılıyor. `/performans`'a "🧭 Senaryolar" bölümü geldi; karneyle aynı kuralla puanlıyor. 30 sonuçlanan kayıttan önce "veri birikiyor".
- Hata olursa rapor etkilenmiyor (log'a yazılıyor).
- Doğrulama: `test_scenarios_study` ve `test_scenarios_live` (10 test).
  - Özet elle hesaplanıyor.
  - Karne ve canlı kayıt aynı sonuç kuralını kullanıyor.
  - Holdout değişince karne değişmiyor.
  - Kayıt günde bir kez yazılıyor.
  - Cuma ve önbellek kuralı denetleniyor.
  - Hatalar raporu durdurmuyor.

## v0.97.0 – 29.10.2026 (Özellik B: senaryo şablonları ve /senaryo)
- Üç şablon sonuç görülmeden K-55'e yazıldı (c7b25ea) ve aynen kodlandı (`core/analytics/scenarios.py`): destek tepkisi, direnç kırılımı, trend içi geri çekilme.
- Her senaryo şunları hesaplıyor:
  - giriş varsayımı (ertesi açılış), geçersizlik, hedef;
  - maliyet sonrası R (her yön %0,10 + %0,05); R < 1,5 "elverişsiz";
  - adet hesabı: risk bütçesi ve likidite sınırı; yalnız hesap, emir değil;
  - tavan/taban riski.
- Sonuç kuralı karne ve canlı kayıt için ortak: hedef, geçersizlik ya da 20 seans. Aynı seans ikisi birden olursa geçersizlik sayılıyor. Tavan ya da taban açılışında dolmuyor.
- Yeni `/senaryo THYAO` ve `/senaryo THYAO giris 240 gecersiz 232 hedef 262 [risk=%0,5]`. Her çıktı "Kural çıktısıdır, öneri değildir…" satırıyla bitiyor. HANDBOOK §12 "senaryo nedir, ne değildir".
- Doğrulama: `test_scenarios` (14 test).
  - R, sonuç, boşluk, aynı seans, süre ve tavan kuralları elle hesaplanıyor.
  - Her tetiklenen günde şablon kuralları sağlanıyor.
  - Gelecek değişince geçmiş değişmiyor.
  - Öneri kelimesi yok.
  - Adet elle hesaplanıyor.
  - Komut ayrıştırma ve bot kaydı denetleniyor.

## v0.96.1 – 29.10.2026 (K-54: devredilen kararlar)
- **İş Yatırım ikinci kaynağı kapatıldı (D13).** Sitenin robots.txt'si kullandığımız yolu bütün otomatik erişime yasaklıyor. Hiçbir istek gitmiyor.
  - Haftalık özet "kapalı" yazıyor.
  - "Veri doğruluğu" SLO'su nedeniyle birlikte "bilinmiyor" diyor.
  - Karşılaştırma kodu kayıtlı veriyle test edilmeye devam ediyor.
- **Yahoo riski belgelendi (yeni bulgu D15, yüksek).** Yahoo'nun şartları da otomatik veri toplamayı yasaklıyor. Ücretsiz ve uyumlu bir BIST kaynağı bulunamadı. Mevcut kişisel, günde bir toplu indirme kabul edilmiş risk olarak sürüyor ve genişletilmeyecek. Uyumlu çözüm lisanslı veri; bu bir ödeme kararı.
- **Sektör ataması yapılmayacak (D14).** Uyumlu bir kaynak yok ve tahmin edilmiyor. C sektör dışında tamam.
- **B (senaryolar) ve E (risk bütçesi) açıldı.**
- Doğrulama: `test_isyatirim_off` (kaynak kapalıyken ağ isteği yok, bekleme yok; özet ve SLO metni) ve `test_second_source` (kapalı durum).

## v0.96.0 – 29.10.2026 (ileri hedef 1: eleme filtresinin canlı ölçümü)
- Her akşam bugünkü BIST 100'e `/tara`'nın varsayılan elemesi uygulanıyor. Elenen ve kalan hisseler canlı ölçüme "eleme" kaynağıyla ayrı ayrı yazılıyor (K-53).
- `/performans`'a "🧹 Eleme filtresi (canlı)" bölümü geldi.
  - İki grubun 5 ve 20 seans sonra XU100'e göre sonucu ve gün gün farkı, %95 aralıkla.
  - Keşif referansı (elenen −%3,07) yanında yazıyor.
  - 30 olgun elenen kaydından önce "veri birikiyor".
- Teknik görünümün canlı ölçümü ve karar ölçütü değişmedi. Bu ölçüm hata verirse rapor gidiyor ve bir uyarı satırı ekleniyor.
- Doğrulama: `test_elimination_live` (6 test). Kayıt günde bir kez yazılıyor; fark elle hesaplanıyor; bölüm "sorulan kayıtlar"a karışmıyor; günlük rapora bağlantı ve hata yolu denetleniyor. Testlerde kayıt dosyası geçici klasörde.

## v0.95.7 – 29.10.2026 (Ö34: eski kur hiçbir zaman kullanılmıyor)
- Gerçek veride ilk araştırma çalışmasında XU100'ün USD getirisi +%383 çıktı; doğrusu yaklaşık +%56. Kur önbelleği yarı doluydu ve bitiş günü için aylarca eski bir kur kullanılmıştı. Bu bir deneme çalışmasıydı; PC'deki rapor etkilenmedi.
- Bir günün kuru artık en çok 10 gün eski olabilir (9 günlük bayram tatili sığar). Daha eskiyse "USD: kur yok" yazar.
- Önbellek önce son iki haftayı ve dönemin başını dolduruyor, sonra aradaki günleri. Araştırmada başlangıç, araştırmanın kendi başlangıcının 10 gün öncesi.
- Nakit serisi dönemin başını kapsamıyorsa artık "nakde göre: faiz serisi dönemin başını kapsamıyor" yazıyor. Politika faizi dosyası 23.06.2023'te başlıyor; öncesi tahmin edilmez.
- Doğrulama: `test_macro`.
  - Eski kur reddediliyor; 9 günlük boşluk kabul ediliyor.
  - Önce iki uç dolduruluyor.
  - Nakit notu denetleniyor.
- Reel sütun gerçek veride elle karşılaştırıldı: 2022–2026'da TÜFE yaklaşık 7,2 kat, XU100 nominal 5,8 kat arttı; reel −%19,9 tutarlı.

## v0.95.6 – 29.10.2026 (Talimat C: ikinci kaynak kur)
- Akşam raporu son iki haftanın Yahoo `USDTRY=X` kapanışını TCMB bülteniyle karşılaştırıyor. Sonuç `logs/usd_second_source.json` dosyasına yazılıyor.
- `/durum` "Makro veri" satırı en büyük farkı gösteriyor. Fark %1'i aşarsa UYARI veriyor; hiçbir değer değiştirilmiyor (K-51). Yahoo'nun günlük kapanışı başka bir saatte alındığı için küçük farklar olağan.
- Yahoo isteği fiyat deposunun kullandığı sağlayıcıyla yapılıyor. Testlerde ağ kapalı.
- Doğrulama: `test_macro.SecondSourceTest`. Fark elle hesaplanıyor; yalnız iki kaynakta da olan günler sayılıyor; kaynak yoksa ya da ağ yoksa sessiz; `/durum` metni ve uyarı denetleniyor.

## v0.95.5 – 29.10.2026 (kur adımına süre sınırı; Ö33)
- Gerçek veride ilk denemede görüldü: TCMB'de bir bülten isteği yaklaşık 1,6 saniye sürüyor. Araştırmanın kur adımı bütün geçmişi bir kerede istediği için 33 dakikayı geçti. Bu, cumartesi araştırmasını 90 dakikalık iş sınırına itebilirdi. Deneme çalışması iptal edildi; kayıtlar etkilenmedi.
- Kur önbelleğini dolduran fonksiyonun artık bir süre sınırı var.
  - Araştırmada 8 dakika; adımın kendi sınırı 10 dakika.
  - Akşam raporunda 30 saniye.
- 50 bültende bir ara kayıt yapılıyor. Duran çalışma aldıklarını kaybetmiyor; bir sonraki kaldığı yerden devam ediyor. Bütün geçmiş birkaç cumartesi içinde doluyor.
- Doğrulama: `test_macro` süre sınırı ve ara kayıt testleri.

## v0.95.4 – 29.10.2026 (öz-denetim 8: iki düzeltme)
- `/tara ... rejim=` canlı listede fiyatı olmayan bir hisse varken çöküyordu (Ö27). Verisiz hisseler artık rejim hesabının dışında kalıyor.
- Rejim filtreli bir abonelik listesi rejim değişince boşalıyor. Mesaj artık bunun nedenini yazıyor: bugünkü rejim ve filtre (Ö28).
- Öz-denetim 8'in bulguları ROADMAP'te; kritik ya da yüksek bulgu yok.

## v0.95.3 – 29.10.2026 (Talimat C: araştırma raporunda dört baz)
- Araştırma raporunda strateji tablosunun altına yeni bir bölüm eklendi: her stratejinin ve XU100'ün toplam getirisi nominal, reel, USD ve nakde göre. Ek bilgidir; birincil ölçüt (XU100'e göre fazla getiri, Bonferroni aralığı) değişmedi.
- Haftalık araştırma iş akışı, TCMB kur bültenlerini 01.12.2021'den bu yana dolduruyor (`python -m core.market.macro --usd`). Her gün bir kez soruluyor ve GitHub önbelleğinde tutuluyor. İlk çalışma yaklaşık 10 dakika uzun sürecek.
- Doğrulama: `test_backtest` araştırma raporunda dört baz bölümünü ve XU100 satırını denetliyor.

## v0.95.2 – 29.10.2026 (Talimat C: /tara rejim= filtresi)
- `/tara ... rejim=dusus` (seçenekler `yukselis`, `dusus`, `karisik`, `yuksek_oynaklik`).
  - Liste yalnız bugünkü rejim seçilen rejimse çıkar. Değilse boş kalır ve "Bugünkü rejim: …" diye nedenini yazar.
  - Karne yalnız kendi rejimi seçilen olan günleri sayar. Her günün etiketi o güne kadarki veriyle hesaplanır.
- Seçenek kriterin parçası; aynı koşulun rejimsiz karnesi ayrı kalır.
- Küçük evrenlerde (`evren=izleme`) rejim yine bugünkü BIST 100'den hesaplanır, çünkü genişlik için en az 20 hisse gerekir.
- Doğrulama: `test_screen_regime` (7 test): ayrıştırma ve hatalı değer, canlı liste iki durumda, küçük evren, karnede yalnız seçilen günler, karnenin rejime doğru veriyi vermesi.

## v0.95.1 – 29.10.2026 (Talimat C: /piyasa, rejim, genişlik, sektörler)
- Yeni `/piyasa` komutu üç şeyi gösteriyor:
  - rejim etiketi (yükseliş / düşüş / karışık / yüksek oynaklık / bilinmiyor) ve üç girdisi;
  - BIST 100'ün EMA50 üstündeki payı;
  - dört ana sektörün (Banka, Sınai, Hizmetler, Holding) son 1, 5 ve 20 seansta XU100'e göre puanı.
- Tanım K-51'de sonuç görülmeden yazıldı ve aynen uygulandı. Eşikler sabit; her gün yalnız kendi kapanışına kadarki veriyi kullanıyor.
- Çıktıda "Rejim bir etikettir, sinyal değildir" ve "Kural çıktısıdır, öneri değildir" yazıyor.
- Sektör endeksleri (XBANK, XUSIN, XUHIZ, XHOLD) akşam fiyat güncellemesine eklendi. Verisi olmayan sektör "veri yok" diyor.
- Doğrulama: `test_regime` (12 test).
  - Etiket kurallarının tablosu.
  - Elle hesaplanmış trend, oynaklık yüzdeliği, genişlik ve göreli güç.
  - Gün üyeliği ve en az 20 hisse kuralı.
  - Gelecek değişince geçmiş etiket değişmiyor.
  - Metinde öneri kelimesi yok.
  - Komut kaydı ve BotFather listesi.

## v0.95.0 – 29.10.2026 (Talimat C başladı: enflasyona, dolara ve nakde göre sonuç)
- Kullanıcının "daha da ötesini yapabilirsin" mesajıyla C'nin kapısı açıldı (K-52).
- Yeni `core/market/macro.py`. Her sonuç dört bazda gösteriliyor: nominal, reel (TÜFE), USD (TCMB gösterge kuru) ve nakde göre (politika faizi, stopaj sonrası).
  - Günlük raporda her hesabın altında ilk kayıttan bu yana dört bazlı satır var.
  - `/performans`'ta sanal hesap ve aynı dönemin XU100'ü için aynı satır var.
  - Ek bilgidir; canlı ölçüm ve araştırma ölçütleri değişmedi.
- Yeni `data/macro/cpi.csv`: 2021'den Eylül 2026'ya 69 ay, her ayın yayım günüyle. Veri TÜİK'in, TCMB'nin "Tüketici Fiyatları" tablosundan; şartları arşivli. Elle hiçbir rakam yazılmadı; dosya arşivlenmiş sayfadan üretildi.
  - Yayım tarihi ayın 3'ü; hafta sonuysa pazartesi. Kaynaklı iki istisna var: 5 Mayıs 2022 ve 5 Haziran 2026.
  - Değer yayımın ertesi gününden itibaren kullanılıyor. Ay içinde tahmin yok.
- Veri kendiliğinden güncelleniyor.
  - Akşam raporu son iki haftanın eksik TCMB kur bültenlerini istiyor (en çok 10 istek). Kurlar yerel önbelleğe, git dışına yazılıyor.
  - Her ayın 3'ünden sonra yeni TÜFE ayı TCMB tablosundan ekleniyor. Yayım tarihi olarak ilk görüldüğü gün yazılıyor; gerçek yayımdan önce olamaz.
- `/durum`'a "Makro veri" satırı eklendi: TÜFE ayı ve son kur günü. Gecikirse UYARI veriyor.
- Doğrulama: `test_macro` (19 test). Elle hesaplanmış örnekler var: bir ay, bir yıl, kur, nakit. TÜFE yayımın ertesi gününden önce görünmüyor. Zincirlenen 12 ay TÜİK'in yıllık rakamıyla ±0,15 puan içinde. Gerçek TCMB sayfasından okunan 260 ay dosyayla bire bir aynı. Rapor ve `/performans` testleri dört bazlı satırı denetliyor.

## v0.94.2 – 28.10.2026 (2027 tatil takvimi)
- `data/bist_holidays.csv` 2027'nin 13 gününü içeriyor: 11 tam tatil ve 2 yarım gün (8 Mart Ramazan Bayramı arifesi, 28 Ekim). Kaynaklar: 2429 sayılı Kanun'daki sabit günler ve Diyanet'in 2027 takvimi. Ramazan Bayramı 9–11 Mart; Kurban Bayramı 16–19 Mayıs, 19 Mayıs'la çakışıyor, arifesi cumartesiye denk geliyor.
- Hafta sonuna düşen günler (1 Mayıs, 15–16 Mayıs) dosyada yok.
- 2027 "geçici" sayılıyor, çünkü Borsa İstanbul'un kendi listesi Aralık'ta çıkacak.
  - `/durum` şimdi "2027 geçici" notu gösteriyor. Aralık'tan itibaren teyit için uyarı veriyor.
  - Ocak 2027'de bot artık "tatil takvimi yok" demeyecek; tatil günlerinde yanlış "rapor gitmedi" alarmı vermeyecek.
- Doğrulama: `test_calendar.Holidays2027Test` (günler, bayram sonrası son seans, seans sayımı) ve güncellenmiş `/durum` testi.

## v0.94.1 – 28.10.2026 (C/D/E/F paketi: yol haritası, kaynaklar, model envanteri; kod yok)
- ROADMAP'e dört başlık eklendi: C piyasa bağlamı, D olay takvimi, E risk bütçesi, F model riski. Her birinde koşul, en erken tarih ve bitti ölçütü var. Kapıların okunuşu DECISIONS K-51'de.
- K-51'de C'nin tasarımı var: reel/USD/nakit formülleri, TÜFE'nin ileri taşınması ve sabit rejim tanımı. Hepsi sonuç görülmeden yazıldı.
- Yeni `docs/DATA_SOURCES.md`: her kaynağın kullanımı ve kullanım koşulu.
  - EVDS şartları ve TCMB kur XML'i Actions ile arşivlendi; ikisi de kaynak gösterilerek kullanılabilir.
  - TÜİK koşulu teyit edilemedi, bu yüzden elle giriş yolu seçildi.
  - Borsa İstanbul'un telif bildirimi, bilginin yazılı izinsiz saklanmasını yasaklıyor. Bu yüzden sektör dosyası kullanılmıyor.
  - Mevcut BIST 100 değişiklik dosyası ve sayfa arşivi bu bildirimle çelişebilir; yeni bulgu D14 olarak kaydedildi ve kullanıcı kararı bekliyor.
- Yeni `docs/MODELS.md` (F1): 23 model; amaç, girdi, varsayım, sınır, doğrulama durumu ve risk. 8'i yüksek risk; bağımsız doğrulama sırası yazılı.
- Kod değişmedi; C ve D'nin kodu kapı açılınca yazılacak.

## v0.94.0 – 28.10.2026 (Özellik A tamam: ölçüm sonucu, not, web)
- Anlamlılık ölçümü gerçek veride çalıştı:
  - gerçek küme seviyelerinde dönüş %31,3, rastgele seviyelerde %31,0;
  - fark +0,3 puan, %95 [−0,5; +1,1];
  - sonuç: rastgele seviyeden ayırt edilemedi (RESEARCH_LOG).
- Her seviye çıktısında artık "tarihsel olarak rastgele seviyeden ayırt edilemedi" notu var: `/seviye`, `/analyze`, rapor satırı, web.
- Web panelinde `/seviye/{kod}` adresi listeyi JSON olarak veriyor.
- Kalan bitti ölçütü: seviye kaydının PC'de her akşam yazıldığının kanıtı (ilk iş günü 30.10).

## v0.93.1 – 28.10.2026 (Özellik A §3.3: anlamlılık ölçümü)
- `core/analytics/levels_study.py`: kapanış bir küme seviyesine 0,25 ATR'den yakınken sonraki 5 seans "dönüş", "kırılma" ya da "belirsiz" olarak sınıflanıyor. Aynı sayıda rastgele seviyeyle (52 hafta aralığı, sabit tohum) karşılaştırılıyor; fark 20 seanslık blok bootstrap ile %95 aralıkla veriliyor.
- Tanımlayıcı ölçümdür; hipotez değildir, bütçeden harcamaz. `screens.yml` iş akışında çalışıyor.
- Seviyeler gün gün `cluster_days` ile tek kaynaktan geliyor; `daily_series` de onu kullanıyor.
- Doğrulama: `test_levels_study` (elle sınıflama, sayım tutarlılığı, geleceği görme yok).

## v0.93.0 – 28.10.2026 (Özellik A: /tara alanları, rapor satırı, seviye kaydı)
- `/tara`'ya beş alan geldi: `destek_uzaklik_atr`, `direnc_uzaklik_atr`, `seviye_gucu`, `kirdi_yukari(direnc)`, `kirdi_asagi(destek)`.
  - Gün gün, geleceği görmeden hesaplanıyor; her gün `levels()`'ın o güne kesilmiş sonucuyla aynı (test).
  - Canlı listede yalnız son 64 gün hesaplanıyor, karne hepsini hesaplıyor.
- Günlük raporda her pozisyonun altında en yakın küme desteği bilgi satırı olarak yazıyor. ATR iz süren stop uyarısı aynı.
- Her akşam rapordan sonra o günün küme seviyeleri `logs/levels_log.csv`'ye yazılıyor (yalnız ekleme, günde bir kez). `/durum`'a "Seviye hesabı: son tarih" satırı eklendi.
- Doğrulama: `test_levels_fields`, `test_levels_report`.

## v0.92.0 – 28.10.2026 (Özellik A: destek/direnç seviyeleri, hesap ve görünüm)
- `core/analytics/levels.py` eklendi (K-49 tasarımıyla birebir): salınım tepe/dip (N=5, kesinleşme 5 seans sonra, tavan/taban günleri hariç), 0,5 ATR kümeleme, kırılma sayısı, sabit güç puanı, klasik günlük ve haftalık pivotlar, 52 hafta, psikolojik seviye, sma50/200.
- `/seviye THYAO` tam listeyi veriyor. `/analyze` en yakın 3 destek ve 3 direnci ekliyor; görünüm ve ATR satırları değişmedi.
- Doğrulama: `test_levels`. Elle hesaplanan küçük örnekler (fraktal, kümeleme, kırılma, pivot, yuvarlak sayı, güç) ve geleceği görme testi: gelecek değişse de seviyeler aynı.

## v0.91.2 – 28.10.2026 (öz-denetim 7)
- v0.87.0–v0.91.1 denetlendi: kritik ya da yüksek bulgu yok. Düşük bulgular Ö22–Ö26 (ROADMAP).
- Veri borcu kapısı açıldı. Açıklama çalışması (`screens.yml`, 3beeba3) karnenin dışarıda bıraktığı yalnız PAHOL'u gösteriyor (kısa geçmiş).

## v0.91.1 – 28.10.2026 (dışarıda kalan hisselerin nedeni)
- Karne ve araştırmanın dışarıda bıraktığı hisseler artık nedenleriyle yazılıyor: çözülmemiş sıçrama (tarihleriyle), kısa geçmiş (mum sayısı) ya da veri yok. Böylece veri borcunun kapandığı doğrudan görülebiliyor.
- İkinci kaynak doğrulaması (v0.91.0 satırları): 10 hisse, 11.954 hisse-gün, açıklanamayan fark 2 gün (DATA_CORRECTIONS).

## v0.91.0 – 28.10.2026 (veri borcu: 12 sıçrama, KERVT, KPOWR)
- `corporate_actions.csv`'ye 10 kaynaklı satır eklendi: ADEL, BJKAS×2, EUREN, FENER 2024, GSRAY×2, TSPOR×2, TUKAS.
- TSPOR'un 2025'teki birleşik işlemi (sermaye azaltımı + bedelli) için yeni satır türü eklendi: `reduction_rights`.
- Yeni `data/candle_exceptions.csv`: ASUZU'nun bozuk mumu atılıyor, GOLTS'un eksik yarım gün üstündeki gerçek hareketi sıçrama sayılmıyor.
- KERVT → BESLR kod eşlemesi eklendi. KPOWR rapor evreninden çıkarıldı (hiçbir kaynakta yok).
- Doğrulama: `test_candle_exceptions`, `test_corrections` (azaltım+bedelli formülü elle). İkinci kaynak karşılaştırması Actions'ta (DATA_CORRECTIONS).

## v0.90.1 – 28.10.2026 (tasarım: destek/direnç seviyeleri)
- K-49: Özellik Talimatı A'nın tasarımı sonuç görülmeden yazıldı. Kapsadığı: yöntemler (fraktal N=5, 0,5 ATR kümeleme, klasik pivotlar, 52 hafta, psikolojik, ortalamalar), sabit güç formülü, kırılma ve rol değişimi tanımı, anlamlılık ölçümü ve canlı kayıt. Kod, veri borcu kapısı açılınca yazılacak.

## v0.90.0 – 28.10.2026 (profesyonel filtreler Aşama 3: yayın tarihli temel veri deposu)
- `data/fundamentals.csv` deposu eklendi: her kalem yayın tarihiyle; yalnız ekleme; yedekte; şema denetimli; git'e girmez.
- Bir seans, bir kalemi yalnız yayın gününden sonraki seanstan itibaren görür (`as_of`, `panel`). Düzeltilmiş tablolar yeni satır olarak eklenir. TMS 29 tabloları işaretli.
- Veri girişi denetimli dosya içe aktarmasıyla yapılıyor. Ağ kodu yok: KAP koşulları teyit edilene kadar otomatik çekme kapalı (K-48).
- İkinci kaynakla fark raporu var (`--compare`).
- `/durum`'a "Temel veri" satırı eklendi; depo boşken bilgi satırıdır.
- Doğrulama: `test_fundamentals_store`. Kapsananlar:
  - geçersiz satırlar nedeniyle reddediliyor;
  - yalnız ekleme, aynı satır iki kez yazılmıyor;
  - yayın akşamı kullanılmıyor, ertesi seans kullanılıyor;
  - düzeltilmiş tablonun sonraki yayını geçerli;
  - kapsam satırı, karşılaştırma, yedek/şema/gitignore.

## v0.89.2 – 28.10.2026 (karar: temel veri kaynağı; keşif karşılaştırması)
- K-48: temel veri kaynağı KAP. Toplu otomatik çekme, kullanım koşulları teyit edilene kadar kapalı; İş Yatırım seçilmedi (robots.txt `/_layouts/` yasağı).
- Denetime D13 eklendi: mevcut ikinci fiyat kaynağı İş Yatırım'ın yasak yolunda; karar kullanıcıda.
- RESEARCH_LOG: profesyonel şablonlar ve eleme grupları, kullanıcının PC keşif sayılarıyla karşılaştırıldı. Yön aynı; elenen grup −%4,1, kalan −%0,3.

## v0.89.1 – 28.10.2026 (açıklama: eleme grupları)
- `templates --explain` (`screens.yml`) artık elenen ve kalan hisse-günlerin 20 seanslık olay ortalamasını da yazıyor (maliyet hariç). Kullanıcının PC keşfindeki "elenen grup" sayısıyla karşılaştırma içindir; seçim için kullanılmaz.

## v0.89.0 – 28.10.2026 (profesyonel filtreler Aşama 2: teknik şablonlar)
- Yeni şablonlar, her biri kaynağı ve reddedilmiş türüyle:
  - `minervini`: Minervini 2013, trend şablonu;
  - `zirveye_yakin`: George & Hwang 2004;
  - `goreli_guc_ust`: Jegadeesh & Titman 1993, 6-1 momentum;
  - `dusuk_oynaklik`: Ang ve diğ. 2006, Blitz & van Vliet 2007.
- Yeni alanlar: `sma150`, `zirve_52h`, `dip_52h`, `zirve_52h_oran`, `dip_52h_oran`, `egim(alan,n)`, `getiri_6a_1a_haric`, `getiri_12a_1a_haric`, `oynaklik_60g`, `rs_puan` ve evren içi sıralar `goreli_guc_yuzdelik`, `momentum_sira`, `oynaklik_sira`.
- Evren içi sıra hesabı tek yerde. Liste, karne ve açıklama aynı yöntemi kullanıyor.
- HANDBOOK'a "Profesyonel filtreler ve elemeler" bölümü eklendi: kaynak, ne seçtiği, BIST'teki durum, sınırlar (K-47).
- Doğrulama: `test_screen_pro_fields`. Her alan elle hesapla ya da ta ile birebir eşit; `egim` dili; sıralar listede ve karnede her gün.

## v0.88.2 – 28.10.2026 (D11 yarım gün yanlış alarmı, D12 karne sırası)
- **D11:** yarım günde /durum 14:30'dan itibaren "rapor gitmedi", "fiyat 1 seans geride" ve "kaydı olmayan seans" diyordu. Artık hepsi tek fonksiyonla raporun saatini esas alıyor: 18:30 + 1:15, yarım gün dahil, tatil hariç.
- **D12:** /tara'da yavaş makinede karne listeden önce gidip "Önce /tara ile bir tarama yap." diyebiliyordu. Karnenin mesajı artık her zaman listeden sonra gidiyor.
- CI'a "yavaş makine" işi eklendi: tek meşgul çekirdek, iki rastgele test sırası. Kilit testi uykudan olaya geçirildi.
- AUDIT.md'de PC satırları doğrulandı: kişisel kayıtlar, sanal portföy, yedek SHA testi, PC sürümü.
- Doğrulama:
  - `test_report_due`: 28.10 14:30 ve 18:00 SAĞLIKLI, 19:45 KRİTİK; normal gün 18:00 SAĞLIKLI; 29.10 bayram bir şey beklemiyor.
  - `test_screen_telegram`: karne listeden önce biterse de sıra doğru, 50 tekrar.

## v0.88.1 – 28.10.2026 (veri: FENER ve CVKMD bedellileri)
- `corporate_actions.csv`'ye 3 kaynaklı satır eklendi: FENER 23.06.2025 (%400, 1 TL), FENER 29.12.2025 (%400, 2 TL), CVKMD 03.08.2026 (%170, 1 TL). Kaynaklar: KAP 1452776, 1466238, 1656455 ve KAP'ı aktaran bir haber (DATA_CORRECTIONS).
- Bu iki hisse artık /tara'da "düzeltilmemiş sıçrama" nedeniyle elenmeyecek. Doğrulama: ikinci kaynakla karşılaştırma (Actions `datacheck`).

## v0.88.0 – 28.10.2026 (profesyonel filtreler Aşama 1: eleme filtreleri)
- Her /tara sonucuna varsayılan dört eleme uygulanıyor:
  - **likidite:** önceki 20 seans ortalaması < 15 mn TL;
  - **kurumsal işlem:** son 60 seansta kayıtlı bedelli, bedelsiz/bölünme ya da halka arz;
  - **aşırı hareket:** 10 seansta 3 tavan/taban ya da listenin en oynak %5'i;
  - **veri sorunu:** düzeltilmemiş sıçrama, sıfır hacim ya da ikinci kaynak farkı.
- Elenen her hisse nedeniyle tek satırda yazılıyor. `ele=hayir` hepsini, `ele_likidite=0`, `ele_kurumsal=0`, `ele_hareket=0`, `ele_veri=0` tek tek kapatıyor.
- Karne aynı elemeleri her gün o günün verisiyle uyguluyor. `/tara_aciklama` eleme nedenini gösteriyor. Sanal köprü de aynı elemeleri kullanıyor (K-45).
- Öz-denetimdeki D2 (yakın tarihli sıçrama) ve D3 (sıfır hacim) bulguları bu sürümle eleme olarak kapandı.
- Doğrulama: `test_screen_elimination` (her kural, kapatma seçenekleri, karnede gün gün uygulama ve geleceği görmeme). Eleme konusu olmayan eski testler `ele=hayir` ile açıkça yazıldı.

## v0.87.0 – 28.10.2026 (öz-denetim 6 = EVRE 0 denetimi)
- `docs/AUDIT.md`: mevcut sistemin kanıta dayalı durum raporu. Neyin doğrulandığı, neyin eksik olduğu, neyin buradan doğrulanamadığı (PC'deki kişisel kayıtlar, sanal portföy, yedekler) ayrı ayrı yazıldı.
- **Hata düzeltmesi (D1):** /tara karnesi, araştırmanın dışarıda bıraktığı çözülmemiş sıçramalı ya da kısa geçmişli hisseleri de sayıyordu. Artık aynı hisseleri dışarıda bırakıyor; şablon karneleri hangilerini bıraktığını yazıyor. Eski karne önbelleği geçersiz sayılıyor ve yeniden hesaplanıyor.
- Paket güvenlik taraması ilk kez çalıştırıldı: temiz.
- Doğrulama: `test_screen_card_jumps`.

## v0.86.1 – 28.10.2026 (/tara Aşama 6: kalite ve belgeler)
- `test_screen_quality` eklendi. Denetledikleri:
  - Telegram menü sınırları ve tüm `/tara` komutlarının menüde olması;
  - HANDBOOK'taki BotFather listesinin menüyle aynı olması;
  - CHARTER §9: `core/screen`'de emir, defter ve token yok; metinlerde öneri dili yok; son satır sabit.
- HANDBOOK'a "CHARTER §9 uyumu (/tara)" bölümü ve BotFather listesi yazıldı.
- /tara görev paketi Aşama 1–6 tamamlandı. Kalan iş: K-36 evren kararı (Kasım sonu) ve BIST30 listesi (kaynak gerekiyor).

## v0.86.0 – 28.10.2026 (/tara Aşama 5: görev şablonları ve reddedilmiş türler)
- `/tara_sablonlar`'a görevin beş örnek şablonu eklendi: `trend_takibi`, `asiri_satim`, `kirilim`, `sikisma`, `goreli_guc`.
- Her şablon ait olduğu reddedilmiş araştırma türünü gösteriyor: "bu tür 27.10.2026'da test edildi, XU100'ü geçmedi" (K-44).
- Doğrulama: `test_screen_templates` (koşullar verildiği gibi; her tür RESEARCH_LOG tablosunda var).

## v0.85.0 – 28.10.2026 (/tara Aşama 4d: sanal köprü + şablon farkları)
- `/tara_sanal AD` (varsayılan kapalı): kayıtlı bir tarama ya da şablon, önceden yazılmış kurallarla ölçüm amaçlı bir sanal kitapta işliyor. Kurallar: eşit ağırlık, en çok 5 pozisyon, 20 seans, 2 ATR stop, ertesi açılış.
- Sonuç `/performans`'ta "SANAL" etiketiyle görünüyor. Kişisel `/paper` emirlerine ve deftere dokunmuyor (K-43).
- RESEARCH_LOG: şablon karnelerimizi senin PC sayılarınla karşılaştırdım. Hükümler aynı: hiçbir şablon XU100'ü geçmiyor. Farkın nedenleri:
  - maliyet;
  - olay ve gün ortalaması;
  - 10/20 günlük hacim tanımı (düşeni kıranda en büyük etki);
  - likidite tabanı etkisiz;
  - örnek sayısı farkı açık.
- Doğrulama: `test_screen_virtual`. Kapsananlar:
  - varsayılan kapalı ve kapalıyken fiyat okunmuyor;
  - ertesi açılışta giriş, 20 seansta çıkış, en çok 5 pozisyon, stop;
  - başlangıçtan önceki sinyal yok sayılıyor;
  - geleceği görme yok;
  - `paper_orders` oluşmuyor;
  - yedek, şema ve gitignore.

## v0.84.1 – 28.10.2026 (şablon farklarının açıklaması)
- `python -m core.screen.templates --explain` ve elle başlatılan `screens.yml` iş akışı eklendi. Her şablonu, kullanıcının PC denemesinden farklı olabilecek tanımlarla yeniden hesaplıyor: likidite tabanı, 10/20 günlük göreli hacim, maliyet hariç/dahil, olay ve gün ortalaması. Yalnız açıklama içindir; şablonlar değişmiyor.

## v0.84.0 – 28.10.2026 (/tara Aşama 4c: /performans "Taramalar")
- `/performans` artık her zaman bir "Taramalar" bölümü gösteriyor. Her /tara kriteri için kayıttan sonraki 5 ve 20 seanslık getiri, kriter özetiyle birlikte yazılıyor. 30'dan az olgun örnek varsa sayı yok, "veri birikiyor (n/30 örnek)" yazıyor.
- Doğrulama: `test_screen_performance`.

## v0.83.0 – 28.10.2026 (/tara Aşama 4a–4b: kayıt listesi, silme, abonelik)
- `/tara_abone AD`: kayıtlı tarama ya da şablon her işlem günü 18:30 raporundan sonra çalışıyor. Yalnız giren/çıkan hisseler gönderiliyor; değişiklik yoksa mesaj yok. Rapor gitmeyen gün (tatil) çalışmıyor. `/tara_abonelikler` ve `/tara_abone_iptal AD` de eklendi. Kayıtlar yeni kişisel dosya `data/screen_subscriptions.csv`'de (yalnız ekleme, yedekte, `/durum` denetler; K-42).
- `/tara_liste` kayıtlı taramaları gösteriyor. `/tara_sil AD` bir taramayı siliyor.
- Silme dosyaya boş koşullu bir satır ekliyor; önceki satırlar değişmiyor. Silinen tarama 20'lik sınıra sayılmıyor, ad yeniden kullanılabiliyor.
- `data/screens.json`'a geçilmedi, kayıtlar `data/screens.csv`'de kalıyor (K-41).
- Doğrulama: `test_screen_saved`, `test_screen_subscriptions` (yalnız değişiklik, aynı gün bir kez, tatilde yok, hata raporu durdurmuyor, yedek/şema/gitignore). Silme yalnız ekliyor; eski sürümün yazdığı dosya aynen okunuyor; silinen ad çalışmıyor; komutlar menüde.

## v0.82.1 – 28.10.2026 (şablon görevi Aşama D: temel veri, yalnız tasarım)
- Temel veri kaynakları için seçenekler DECISIONS K-40'a yazıldı: KAP, İş Yatırım, Yahoo, ücretli sağlayıcılar ve kendimiz hesaplamak. Her birinin lisansı, güncelliği, geçmişi ve kapanmış şirketleri kapsayıp kapsamadığı not edildi. Kod yazılmadı; uygulama ayrı bir karar.
- Tek Tuş Trend şablonundaki not düzeltildi: beta fiyattan hesaplanıyor ve `/tara`'da zaten var.

## v0.82.0 – 28.10.2026 (şablon görevi Aşama C: karne)
- Güven aralığı gün ortalamasıyla hesaplanıyor: her gün bir kez sayılıyor, 20 seanslık bloklarla. Böylece aynı gün çok sinyal veren günler sonucu tek başına sürükleyemiyor.
- Yeni "tüm hisseler" satırı: koşulsuz ortalama ve koşulun ondan farkı. Sonuç maliyet hariç ve dahil yan yana yazıyor.
- Eski biçimde önbelleğe alınmış karneler kendiliğinden yenileniyor.

## v0.81.0 – 28.10.2026 (şablon görevi Aşama B: hazır şablonlar)
- `/tara_sablonlar`: TradingView taramalarının teknik kısmından altı hazır şablon. `/tara duseni_kiran` gibi adıyla çalışıyor.
- Her şablonda kaynağı, atlanan koşullar (temel veri yok) ve karnesi yazıyor. Karneler önceden hesaplandığı için liste beklemiyor.
- Şablonlar filtre şablonudur, öneri değildir. Sonuçlara bakılarak ayarlanmazlar ve araştırma programına aday kural olarak girmezler.

## v0.80.0 – 28.10.2026 (şablon görevi Aşama A + öz-denetim 5)
- TradingView adlarıyla yeni alanlar: `goreli_hacim` (10 gün), `momentum10`, `vwma20`, `ortalama_hacim_30g` (adet), `likidite` (TL), `degisim_1h/1a/3a`, `zirve_1a`. Taramalar TradingView'daki gibi yazılabiliyor.
- `ema(n)` ve `sma(n)` için geçerli dönemler: 5, 10, 20, 40, 50, 100, 200. Başka bir değer yazılırsa hata mesajı geçerli değerleri listeliyor. Girdi sınırı 400 karakter.
- Öz-denetim 5 bulguları:
  - Karne artık listedeki likidite tabanını da uyguluyor; önceden listede hiç görünmeyecek sığ hisseleri sayıyordu.
  - Karne önbelleği 500 kayıtla sınırlandı.
  - Kritik ya da yüksek bulgu yok.

## v0.79.0 – 28.10.2026 (PC'deki gerçek veri bulguları)
- `/tara` artık gerçekten bugünkü BIST 100'ü (100 hisse, resmi üyelik) tarıyor. Eskiden "BIST 100" yazıp 118 hisselik rapor listesini tarıyordu. O liste `evren=quantbist` seçeneği olarak kaldı.
- Günlük fiyat güncellemesi bugünkü BIST 100'ün tamamını kapsıyor. Daha önce 14 üye eksikti: HALKB, VAKBN, ZOREN ve diğerleri.
- ATR uyarısı eklendi: son 14 seansta limit dışı ya da sert bir fiyat hareketi varsa satırda ⚠️ yazıyor. ANELE'nin %45'lik ATR'si veri hatası değil; beş gün taban, iki gün tavan yapmış ve iki kaynak birebir aynı.

## v0.78.0 – 28.10.2026 (/tara Aşama 3: dürüst karne)
- Karne artık işlem maliyetini düşüyor (gidiş-dönüş %0,30). Giriş ertesi seansın açılışından yapılıyor.
- Karnede yeni ölçüler: ortalama ve medyan, isabet, örnek ve bağımsız olay sayısı (bir hissenin çakışan sinyalleri bir sayılıyor), %95 güven aralığı, en kârlı 5 hisse çıkarılınca sonuç.
- Etiketler hiçbir zaman "başarılı" demiyor. Aralık olumlu çıksa bile "çoklu deneme nedeniyle şans olabilir, kanıt değildir" yazıyor.
- Kaç farklı kriter denendiği sayılıyor ve karnede veri gözetlemesi uyarısı olarak gösteriliyor.
- Karne önbelleğe alınıyor. Hesap 60 saniyeyi geçerse liste hemen geliyor, karne ayrı mesajla.

## v0.77.0 – 28.10.2026 (/tara Aşama 2: Telegram arayüzü)
- Yeni komutlar: `/tara_alanlar` (tüm alanlar ve birimleri), `/tara_aciklama THYAO rsi<30` (o hissede her koşulun değeri ve sağlanıp sağlanmadığı), `/tara_devam` (sonraki 15 satır).
- Cevabın altında Devam, Karne ve Kaydet düğmeleri var. Uzun cevaplar satırlar bölünmeden parçalanıyor.
- Sonuç boşsa koşul hunisi gösteriliyor: hangi koşul kaç hisse bıraktı, en çok eleyen hangisi.
- Kullanıcının dört TradingView taraması kabul ölçütü oldu. Bunlar için yeni alanlar eklendi: CCI, VWMA, momentum, beta, getiri(n), ortalama hacim (adet), hacim değişimi, hacim_oran(n). Koşul sınırı 15'e çıktı. Karşılık tablosu HANDBOOK §8'de.

## v0.76.0 – 28.10.2026 (/tara Aşama 1: motor)
- `/tara` yeni motora geçti. Yaklaşık 40 alan var: trend, momentum, oynaklık, hacim, göreli güç ve fiyat konumu (tam liste HANDBOOK §8).
- Yazımda yeni olanaklar: aralık (`rsi 30..50`), kesişim (`kesti_yukari(ema20,ema50)`), pencere (`son(5, ...)`), `ve / veya / değil` ve parantez. Hatalı yazımda hatanın yeri gösteriliyor ve en yakın alan öneriliyor ("'rsi' mi demek istediniz?").
- Evren ve eleme: `evren=izleme` seçeneği eklendi. Likidite tabanı varsayılan olarak açık (10 mn TL, `likidite=0` kapatır). Verisi eski ya da düzeltme bekleyen hisseler adlarıyla yazılıyor.
- Göstergeler canlı analizle birebir aynı hesaptan geliyor. Teknik puanın ATR hesabı da hızlandı; sonuç bit bit aynı.
- Satırlarda 1 ve 2 ATR mesafesi var. Seans sürerken çalıştırılırsa cevap hangi kapanışa göre olduğunu yazıyor.

## v0.75.0 – 28.10.2026
- `/tara`: BIST 100'ü kendi gösterge koşullarınla filtreleyebilirsin (ör. `/tara rsi<30 ema20>ema50`). Desteklenen alanlar:
  - RSI, EMA20/50, MACD ve sinyal çizgisi
  - hacim oranı, ATR yüzdesi
  - 5 ve 20 seans getiri, XU100'e göre göreli güç, kapanış
- Her hisse için sağladığı koşullar, kapanış, 1 ATR risk mesafesi ve 20 günlük ortalama TL işlem gösteriliyor; en fazla 15 satır.
- Listenin altında geçmiş karne var: 2023-08 – 30.10.2026 verisi, holdout kullanılmıyor. Karne bir kanıt değil, yalnızca bir özet.
- Sonuçlar canlı ölçüme kaydediliyor; `/performans` her kriterin 5 ve 20 seanslık sonucunu gösteriyor.
- Taramalar `/tara_kaydet` ile kaydedilebiliyor; kayıtlar yedeğe giriyor.
- Filtre sonucudur, yatırım önerisi değildir.

## v0.74.0 – 28.10.2026
- Haftalık araştırmaya "kanıtlar yan yana" raporu (`triage.txt`) eklendi. Bir hissede kurumsal işlem şüphesi çıkınca rapor KAP'taki sermaye bildirimlerini ve İş Yatırım'ın aynı gündeki hareketini birlikte gösteriyor; iki kanıt da varsa hazır bir öneri satırı yazıyor. Bugün SKBNK'yı elle çözmek birkaç adım sürdü; bundan sonra aynı iş tek okumada biter. Hiçbir şey otomatik uygulanmıyor.

## v0.73.1 – 28.10.2026
- SKBNK'nın %40 bedelli sermaye artırımı düzeltmesi doğru güne (19.10) taşındı. Önceki kayıt (22.10) düzeltilmiş seride iki sahte hareket üretiyordu. Doğrulama: KAP'ın kendi metni (yeni araçla getirildi) ve Yahoo ile İş Yatırım'ın aynı gün gösterdiği fiyat kopukluğu.

## v0.73.0 – 28.10.2026
- KAP bildiriminin metni artık GitHub'dan getirilebiliyor: `kap.yml` iş akışına bildirim numarası verilince metni research-results dalına yazılıyor. Bir şirket işleminin tarihi elle KAP'ta aranmak yerine KAP'ın kendi metninden doğrulanıyor. İlk kullanım: SKBNK bedelli tarihi.

## v0.72.1 – 28.10.2026
- İkinci kaynak kontrolü düzeltildi. Yahoo'nun henüz yayımlamadığı son seansı "fark" sayıyordu. 28.10 çalışmasında 118 hissenin 117'si bu yüzden "fark var" göründü; veri doğruluğu SLO'su yanlışlıkla kötü çıkacaktı. O gün artık "henüz yayımlanmamış" diye ayrı yazılıyor ve bir sonraki çalışmada karşılaştırılıyor.

## v0.72.0 – 28.10.2026
- Öz-denetim 4 (v0.64–v0.71): bir orta bulgu düzeltildi. Sunucu kararı hesabı gece kapanan PC'nin kaybını PC'ye saymıyordu (yalnız uykuyu sayıyordu); artık 20 dakikadan uzun her kesinti de sayılıyor. Kritik ya da yüksek bulgu yok.

## v0.71.0 – 28.10.2026
- `/alarm THYAO altında %5`: seviye yerine yüzde yazılabiliyor. Alarm son kapanışın %5 altına (ya da `üstünde %10` ile %10 üstüne) kurulur. Onay mesajı hesaplanan seviyeyi ve hangi kapanıştan hesaplandığını yazar.

## v0.70.0 – 28.10.2026
- Sunucu kararı artık hesaplanıyor. 13.11 akşam raporu, 27.10'da önceden yazılan ölçüte göre "sunucu önerilir" ya da "PC'de kalınır" kararını kendisi yazacak. Yalnız PC kaynaklı kayıplar sayılıyor: uyku, kapalı kalma, rapor görevinin geç başlaması. Ara durum: `python -m core.reports.server_decision`.

## v0.69.0 – 28.10.2026
- `/performans`: bir görünümün canlı sonucu geçmişten anlamlı saparsa altında "neden?" satırları çıkar. Sistem dört olası nedeni kendisi sınar: sapma birkaç hisseden mi, tek bir günden mi geliyor; piyasa geçmişten farklı mıydı; ölçülen hisselerde kurumsal işlem var mıydı. Sapma yokken hiçbir şey eklenmez.

## v0.68.1 – 28.10.2026
- v0.66–v0.68 toplu taramasında iki düzeltme:
  - Güncelleyici, GitHub API'ye özel başlığı zip ve sürüm dosyası isteklerine de gönderiyordu. Zip indirme bu başlıkla hiç denenmemişti; ilk gerçek kurulumda reddedilebilirdi. Başlık artık yalnız API isteğinde.
  - Alarm dosyası bozuksa `/alarm` cevap vermek yerine hata veriyordu. Artık dosyanın okunamadığını söylüyor ve dosya düzelene kadar hiçbir şey yazmıyor.

## v0.68.0 – 28.10.2026
- PC güncelleyicisi depoya alındı (`scripts/guncelle.py`, `scripts/bildir.py`). Artık yalnız GitHub'da CI'ı yeşil olan sürümü kuruyor ve her sonucu (kuruldu, kurulmadı, geri alındı, hata) Telegram'a "🤖 Otomasyon" olarak yazıyor. Yeni sürüm yoksa sessiz kalıyor.

## v0.67.0 – 28.10.2026
- Araştırma döngüsü a4 ön kayda alındı (H4 eşit ağırlık, H5 düşük işlem hacmi). Kurallar yazıldı ve yalnız yapay veriyle test edildi. Haftalık araştırma bu taramayı ön kaydın izin verdiği 27.04.2027'den önce çalıştırmaz; o tarihten sonra kendiliğinden çalıştırıp sonucu `a4` ailesi olarak kaydeder.

## v0.66.0 – 28.10.2026
- `/alarm THYAO altında 240` (ya da `üstünde`): kapanış fiyatı alarmı. Akşam raporu o günün kapanışıyla kontrol eder ve geçen alarmı bir kez "🔔" satırıyla söyler. `/alarm` listeler, `/alarm sil 1` siler. Gün içi fiyat izlenmez. Kayıt `data/price_alarms.csv` (yalnız ekleme, günlük yedekte, `/durum` sağlam okunduğunu kontrol eder).

## v0.65.0 – 28.10.2026
- Cuma raporuna eğilim satırı: sanal hesap ve XU100'ün son 20 seansı yan yana küçük metin grafiğiyle (▁▂▃▅▇) ve yüzde değişimle.

## v0.64.0 – 28.10.2026
- `/stres [sanal]`: stres testi. Açık pozisyonlar XU100'ün kayıtlı geçmişindeki en kötü 1, 5 ve 20 seanslık düşüşlerini yaşasaydı her hisse kendi o günkü getirisiyle ne kaybederdi. Dönemleri veri kendisi bulur; bilgi amaçlıdır.

## v0.63.1 – 27.10.2026
- Öz-denetim 3: kritik ya da yüksek bulgu yok. KAP bir hafta için beklenmedik cevap verirse haftalık kontrol artık çökmüyor; atlanan aralık çıktıda "Eksik kontrol" diye yazıyor.

## v0.63.0 – 27.10.2026
- `/yil [2026] [gerçek|sanal]`: yıllık döküm. Yıl içindeki satışların sonucu (FIFO maliyet, komisyon dahil), net temettüler ve ödenen komisyon. Defter dökümüdür, vergi danışmanlığı değildir.

## v0.62.1 – 27.10.2026
- KAP takibinin ilk gerçek çalışmasında HEKTS'in *tahsisli* sermaye artırımı yanlışlıkla "kayıtta yok" çıktı; tahsisli artırım mevcut ortaklara hak vermez, fiyat düzeltmesi gerekmez. Artık "tahsisli: fiyat düzeltme gerekmez" yazıyor.

## v0.62.0 – 27.10.2026
- KAP takibi: her cumartesi araştırma çalışması son 14 günün KAP duyurularından bizim hisselerdeki sermaye artırımı/azaltımı ve temettüleri listeler; `corporate_actions.csv`'de kaydı olmayan sermaye işlemi "KAP'ta doğrula" diye bağlantısıyla gelir. Hiçbir şey kendiliğinden uygulanmaz.

## v0.61.1 – 27.10.2026
- KAP takibinin 1. adımı: KAP'ın (resmî API'si yok) sitesinin kullandığı uç noktaları GitHub'dan deneyen komut ve iş akışı (`kap.yml`). Hiçbir veri değişmez; amaç ayrıştırıcıyı tahmin değil gerçek cevap üzerine yazmak.

## v0.61.0 – 27.10.2026
- `/rapor_tekrar`: kaçan ya da silinen günlük raporu kayıttan yeniden gönderir (`/rapor_tekrar 27.10`). `/start` sık kullanılan komutları düğme olarak açar; Telegram "Menu" bütün komutları listeler.

## v0.60.1 – 27.10.2026
- Bot ve rapor görevi izleme durumunu aynı anda yazarsa biri artık kaybolmuyor. İkinci kaynak çökmüşse bilgi mesajı denemesi rapor görevini en fazla bir zaman aşımı kadar uzatıyor (önce ~3 dk).

## v0.60.0 – 27.10.2026
- `/performans`: canlı ölçüm olgunlaşınca her teknik görünüm için geçmiş (backtest) sonucuyla "uyumlu" mu, yoksa "anlamlı sapma" mı olduğunu kendisi söyler. Sunucu kararının ölçütü veriden önce yazıldı (DECISIONS K-23).

## v0.59.3 – 27.10.2026
- Gerçek alarm tatbikatı başarılı (DOWN 22:53, UP 22:56; Telegram ve e-posta). İkinci kaynak mesajı artık yalnız Yahoo gerçekten cevap vermediğinde gider; Yahoo yalnız gecikmişse beklenir (öz-denetim Ö6).

## v0.59.2 – 27.10.2026
- Dışarıdan izleme açıldı (PC, 22:23). Kurulumda yaşanan iki yazım hatası artık kendiliğinden yakalanıyor: adrese giren boşluk silinir; `< >` örnek metni ya da eksik kod `/durum`'da "biçimi hatalı" diye görünür (adres gösterilmez).

## v0.59.1 – 27.10.2026
- Erken öz-denetim (ROADMAP "Öz-denetim 2"): kritik ya da yüksek bulgu yok. Bir orta bulgu düzeltildi: GitHub'daki iş akışları sonuçlarını aynı dala aynı anda yazmaya çalışırsa haftalık araştırma sonuçları kaybolabiliyordu; artık yeniden denerler.

## v0.59.0 – 27.10.2026
- Araştırma programı (docs/RESEARCH_PROGRAM.md): deneme bütçesi, ön kayıt ve 02.11.2026'dan başlayan ileri holdout. Araştırma araçları artık 30.10.2026'dan sonraki fiyatları göremez; bu kodla zorunlu. Günlük rapor ve canlı ölçüm etkilenmez.

## v0.58.0 – 27.10.2026
- Yahoo bir seansın verisini vermezse o gün sessiz geçmiyor: bir kez kısa mesajla XU100 ve elindeki hisselerin İş Yatırım'daki kapanışları gelir ("yalnız bilgi"). Bu veri fiyat deposuna yazılmaz; sanal emirler ve ölçüm Yahoo'yu bekler.

## v0.57.0 – 27.10.2026
- Tek arıza noktası analizi (docs/SPOF.md): PC, internet, Yahoo, Telegram, GitHub ve diğerleri için B planları.
- Günlük rapor göndermeden önce `logs/reports/rapor_<gün>.txt` dosyasına da yazılır: Telegram uzun süre çökse bile o günün raporu kaybolmaz.

## v0.56.3 – 27.10.2026
- Felaket kurtarma tatbikatı temiz Windows makinesinde baştan sona başarılı (yedekten geri yüklenen dosyalar birebir aynı). Tatbikatın `/durum` çıktısı son bir eksik gösterdi: elle ya da aylık yapılan geri yükleme testi "Yedek" hedefine sayılmıyordu. Artık sayılıyor; başarısızlık da kaydediliyor. Sunucudan çekilen yedeklerin denetimi bu makinenin hedefine sayılmaz (`--no-record`).

## v0.56.2 – 27.10.2026
- Felaket kurtarma tatbikatının 2. çalışması kurulumu geçti; 574 testten biri, Windows'ta WSL'in boş `bash` kabuğunu çalıştırmaya çalıştığı için düştü. Bu test Windows'ta artık atlanıyor (Windows'un kendi betiği `pull_backups.ps1`'dir).

## v0.56.1 – 27.10.2026
- İlk felaket kurtarma tatbikatı gerçek bir hata buldu: belgedeki gibi zip olarak indirilen kodda `setup.ps1`, git klasörü olmadığı için Windows PowerShell'de duruyordu. Düzeltildi; kurulum adımları artık çıkış koduyla denetleniyor. Git'siz kopyada tüm testler geçti.

## v0.56.0 – 27.10.2026
- İzleme alarm tatbikatı: `python -m core.infrastructure.ping --drill` bilerek bir alarm üretir, `--recover` geri alır; adres hiçbir yerde yazılmaz (OPERATIONS §7). Windows'ta aylık felaket kurtarma tatbikatı iş akışı (dr-drill.yml). Olgunluk merdiveni (docs/MATURITY.md): S1 kapandı.

## v0.55.3 – 27.10.2026
- Öz-denetim (ROADMAP). Bakım takvimi BIST 100 dönemlerini çeyreğin ilk işlem gününden de tanıyor; aksi halde Ocak 2027'de kalıcı yanlış uyarı verecekti.

## v0.55.2 – 27.10.2026
- SLO'lar kaydın başladığı günden ölçülür: PC'de rapor ve yedek hedefi, kaydı olmayan eski günleri "eksik" sayıp %25 gösteriyordu. Hiç kaydedilmemiş geri yükleme testi artık "bilinmiyor".

## v0.55.1 – 27.10.2026
- Bot açılışında tek bir DNS hatasının ardından bağlantı gelirse botun açılmaya devam ettiği, python-telegram-bot'un gerçek yeniden deneme döngüsüyle test edildi (eski ayarla aynı test başarısız olur). PC doğrulamaları (D13, v0.45.13–v0.46.0) ROADMAP'e işlendi.

## v0.55.0 – 27.10.2026
- `/durum`'a "Bakım takvimi": BIST 100 üç aylık dönem değişikliği yaklaşınca haber, girilmezse uyarı; Python 3.11 destek sonu.
- El kitabı (docs/HANDBOOK.md), bakım takvimi (docs/MAINTENANCE.md), bu dosya.
- Doğrulama: yeni testler; belgelerin bağlantıları test ediliyor.

## v0.54.1 – 27.10.2026
- Test kapsamı kapısı: %91'in altına düşen sürüm CI'da kırmızı olur. "Kalite" hedefi GitHub'daki son CI sonucunu gösterir.
- v0.54.0'daki kırmızı test düzeltildi (gizli bilgi testi kendi örneğini yakalıyordu).

## v0.54.0 – 27.10.2026 (CI kırmızı; v0.54.1 düzeltti)
- Her pazartesi paket güvenlik taraması (pip-audit). Depoda token, izleme adresi ya da kişisel kayıt olmadığını denetleyen test.

## v0.53.0 – 27.10.2026
- Felaket kurtarma belgesi: sıfır bilgisayara kurulum, aylık tatbikat, token sızarsa. Belgedeki her komutu test denetliyor.

## v0.52.1 – 27.10.2026
- Haftalık kurumsal işlem şüphesi taraması (bedelsiz/bedelli/bölünme olabilecek sıçramalar); hiçbir şey kendiliğinden uygulanmaz.

## v0.52.0 – 27.10.2026
- "Veri doğruluğu" hedefi ikinci kaynağa (İş Yatırım) bağlandı; şüpheli hisseler isimle. Araştırmada şüphelileri dışlama seçeneği.

## v0.51.1 – 27.10.2026
- Her rapor çalıştırması için tek, aranabilir log satırı (`RUN daily … status=…`).

## v0.51.0 – 27.10.2026
- Sağlık hedefleri (SLO): `/durum` ve cuma raporunda son 7 günün rapor teslimi, bot ayakta kalma, veri tazeliği, yedek, kayıt bütünlüğü; ölçülemeyen "bilinmiyor".

## v0.50.0 – 27.10.2026
- Disk dolunca rapor yine gider; saat geri alınınca rapor kilitlenmez. Yönetim belgesi (CHARTER) kaydedildi.

## v0.49.3 – 27.10.2026
- v0.49.2'de kırık bırakılan test düzeltildi.

## v0.49.2 – 27.10.2026 (CI kırmızı; v0.49.3 düzeltti)
- Cuma raporuna haftalık sistem özeti.

## v0.49.1 – 27.10.2026
- `/durum`'a dışarıdan izleme satırı; adres asla gösterilmez.

## v0.49.0 – 27.10.2026
- Uyku/uyanma, geç internet, Excel'de açık dosya, elektrikte yarım kalan satır senaryoları; kesinti tablosu (OPERATIONS §8).

## v0.48.x – 27.10.2026
- Bot açılışta ağ hatasında ~7 dk yeniden dener (v0.48.4). Fiyat düzeltme onay kapısı (v0.48.1). Şüpheli mumları İş Yatırım ile yan yana gösterme (v0.48.2–3). Aşama 3: H2/H3 (v0.48.0) reddedildi.

## v0.47.x – 27.10.2026
- Aşama 3 H1 (düşük oynaklık) reddedildi (v0.47.0). İkinci kaynak yanıt vermezse kontrol erken biter (v0.47.1).

## v0.46.x – 27.10.2026
- Dışarıdan izleme (Healthchecks) kodu (v0.46.0); Windows konsolunda emoji çökmesi (v0.46.1); iki bot çakışması açık bir satırla (v0.46.2).
