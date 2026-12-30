# QuantBIST işletim ve kurtarma

Bileşenler, arıza etkileri, korumalar ve kurtarma adımları. Durum: v0.38.0 (27.10.2026).

## 0. Saatler (tek tablo; 18.11.2026, kullanıcı çerçevesi, `docs/OTONOM_KURALLAR.md`)

Saatler İstanbul saatidir. Görev metniyle çelişirse bu tablo geçerlidir; çelişki kullanıcıya yazılır. Zamanlanmış görevlerin saatini yalnız kullanıcı değiştirir; uygulama görevleri birkaç dakika gecikmeyle (jitter) başlatabilir.

| Ne | Saat | Kaynak |
|---|---|---|
| Seans (kurulum yok) | hafta içi 09:40–18:15 | `scripts/kurulum_kurali.py` (kapı satır 4 ve güncelleyici aynı dosyayı okur, S140) |
| Rapor penceresi (kurulum yok) | her gün 18:00–20:00 | `scripts/kurulum_kurali.py` |
| Güncelleyici | her gün saat başı :40, 07:40–23:40 | `scripts/guncelle.py`, Windows görevi |
| Kurulum penceresi | hafta içi 07:40, 08:40, 20:40, 21:40, 22:40; hafta sonu ve tatil 07:40–22:40; 23:40 kullanılmaz (S207) | yukarıdaki üç satırın farkı; 23:40: `scripts/surum_kapisi.py` satır 4 |
| Sabah taramaları | hafta içi 09:30 | `bot/scheduler.py` `MORNING_AT` |
| Günlük rapor | hafta içi `DAILY_REPORT_AT` (18:30) | `.env`; `bot/scheduler.py` `report_time` |
| Rapor gözcüsü | hafta içi 20:00 | `bot/scheduler.py` `WATCH_AT` |
| Yedek telafisi, otonom özet | 21:00 (yedek hafta içi, özet her gün) | `bot/scheduler.py` `BACKUP_AT`, `OTONOM_AT` |
| Resmî fiyat içe aktarma | 02:30 | `core/official/prices.py` `IMPORT_AT` |
| Portföy sağlığı | cumartesi 10:00 | `bot/scheduler.py` `HEALTH_AT` |
| Haftalık özet | pazar 18:00 | `bot/scheduler.py` `WEEKLY_AT` |
| Haftalık izleme | pazartesi 09:00 | `bot/scheduler.py` `WEEKLY_WATCH_AT` |
| Robot turları | 07:00 ve 22:15; hafta sonu 13:00 (11.12.2026'dan beri; 20:15 ve 01:17 hazırlık turu sahibin onayıyla kapandı) | zamanlanmış görevler `quantbist-otonom-*` |
| Günlük bakım (salt okunur) | kapalı (11.12.2026, sahibin onayı); sağlık `cikti\koordinator\sistem_kontrol.csv` | `quantbist-gunluk-bakim` |
| Hazırlık turları (kurulum yok) | her gün 01:17 ve 04:17; hafta içi 10:17 ve 16:17 | `quantbist-hazirlik-gece`, `quantbist-hazirlik-ikindi` (27.11 eklendi) |
| Merkez gözetimi ve gelişim döngüsü (salt okunur) | 08:47; 18:37 | `quantbist-merkez-gozetim`, `quantbist-gelisim-dongusu` |
| Gün sonu kapanış denetimi (salt okunur) | 23:37 (gün sonu sinyaliyle ya da bu yedek saatte) | `quantbist-gun-sonu-kapanis` |
| Olgunluk ölçümü | 08:30 ve 23:30 | `quantbist-olgunluk-olcum`, `cikti/OLGUNLUK_GECMISI.md` |
| Önce onarım (K-117) | günün ilk robot turunun ilk işi (07:00) | §0a, `docs/OTONOM_KURALLAR.md` |
| Akşam tekrarı (K-117) | her gün, günün son kurulumunun sağlık kontrolünden hemen sonra; kurulum yoksa son robot turunun sonunda | §0a, `docs/DERS_DEFTERI.md`; yöntem: `aksam-tekrari` kılavuzu |
| Gün sonu sinyali (K-122) | akşam tekrarının sonunda, 23:40'tan önce (merkezin gün sonu denetiminden önce); sağlık doğrulaması ya da yaşam sinyali bekliyorsa sinyal ertelenmez, "doğrulama 07:00 turunda" notuyla yazılır | §0a, `aksam-tekrari` kılavuzu adım 12, DERS_DEFTERI bulgu 13 |
| Haftalık karne ekleri (K-117) | pazar, robotun haftalık raporunda (bot kodundaki haftalık özet değişmedi) | §0a |
| Aylık denetime yanıt (K-117) | denetim bulgusundan sonra en geç 7 gün | §0a |

### 0a. Öğrenci döngüsü (K-117, 19.11.2026)

- **Akşam tekrarı:** saat yukarıdaki satırdır; yöntem: `aksam-tekrari` kılavuzu (K-122); kayda gerçek başlama saati `Get-Date` ile yazılır. Son kurulum gece yarısını geçerse tekrar o günün tarihiyle yine yapılır; sahibe soru 07:00'yi bekler. Günün commit'leri, kurulumları, kararları ve robot turları kanıtla taranır (test, sağlık, log, Telegram mesajı); "çalıştı sanıyorum" kanıt değildir. Yeni hata yoksa tekrar tek satırdır: "Bugün yeni hata yok." Yeni hata olan her iş için AAR'nin dört sorusu sorulur: ne olmalıydı, ne oldu, fark neden oluştu, neyi sürdürüyor neyi iyileştiriyoruz. Bulgular `docs/DERS_DEFTERI.md`'ye yalnız ekleme ile yazılır. Tekrar sahipten bir şey istemez; 23:00'ten sonra soru yazılmaz (K-107 (3)).
- **Önce onarım:** sabahın ilk işi açık kritik ve orta bulgular, sonra "anlaşılamadı" etiketliler ve o günün 1/7/30 gün yeniden kontrolleri. Ayrıntı `docs/OTONOM_KURALLAR.md` "Öğrenci döngüsü (K-117)".
- **Haftalık karne:** "Devam et / Bırak / Başla" bölümü; hata bütçesinin durumu; eğilimler: yakalanan hata sayısı, ortalama kapanma süresi, tekrar eden hata oranı, kaçan hata oranı (canlıda yakalanan / kapıda yakalanan).
- **Aylık A–Z denetimi:** bağımsız doğrulayıcıdır. Her bulgusuna 7 gün içinde "kabul / ret + gerekçe" yanıtı verilir ve DERS_DEFTERI'ne yazılır.
- **Onarım haftası 23–29.11.2026 (hata bütçesi, `docs/DERS_DEFTERI.md` satır 9 tekrar eden hata):** bu hafta yalnız onarım yapılır. İş sırası: DERS_DEFTERI açık orta bulguları (7 canlı yol kancası, 15 robot turu izi, 8, 9, 11, 12, 13, 14). Ardından birleşmiş ve temiz worktree'lerin temizliği (liste `cikti/WORKTREE_LISTESI_2111.txt`; birleşmemiş iş silinmez). Onaylı kurulum zinciri ve sayaçlar sürer (OTONOM_KURALLAR §Öğrenci döngüsü 9). Haftalık karne 22.11 ve 29.11'de bütçenin durumunu yazar.
- **Onarım haftası 30.11–06.12.2026 (hata bütçesi, `docs/DERS_DEFTERI.md` satır 88 ve 89: 29.11'de iki hata tekrar etti; kural `docs/OTONOM_KURALLAR.md` 'Öğrenci döngüsü' madde 7):** bu hafta da yalnız onarım yapılır; yeni özellik ya da aşama açılmaz. Onaylı kurulum zinciri ve sayaçlar sürer. İş sırası: DERS_DEFTERI açık orta bulguları, önce satır 88 (gönderim tekrarı, B-001 dalda) ve 89 (canlı yol kancası kaçakları).

## 1. Envanter

| Bileşen | Yer | Bağımlılık | Arızada ne olur | Veri kaybı riski | Koruma |
|---|---|---|---|---|---|
| Uygulama (Python 3.11, `requirements.lock`) | `C:\Projeler\QuantBIST` | `.venv` | Bot ve rapor çalışmaz | Yok (GitHub'da) | `setup.ps1 -CheckOnly`: sürüm, paket kilidi, ruff, testler |
| Telegram botu | Windows görevi "QuantBIST Bot": oturum açılışında `pythonw main.py`, tek kopya (`scripts/register_bot_task.ps1`, 27.10.2026'da kuruldu) | `.env` (BOT_TOKEN, CHAT_ID) | Komutlar ve 20:00 kontrolü çalışmaz | Yok | 5 dk yaşam sinyali (`logs/heartbeat.txt`); kapalıysa günlük rapor ve `/durum` KRİTİK der. Çökerse görev 5 dk sonra yeniden başlatır (en çok 3 kez). İkinci kopya Telegram'da `Conflict` verir |
| Günlük rapor | Windows görevi "QuantBIST Gunluk Rapor", 18:30 | fiyat deposu, kişisel dosyalar, internet | Rapor ve canlı kayıt eksik kalır | Düşük (ertesi gün kendini tamamlar) | Kilit (tek çalıştırma), `logs/runs.csv`, hata bildirimi, Telegram yeniden deneme, 20:00 kontrolü |
| Fiyat deposu | `data/market.db` (SQLite) | Yahoo | Fiyatlar okunamaz | Orta: Yahoo yalnız son 5 yılı verir | Haftalık SQLite anlık yedeği (online backup API), `/durum` bütünlük kontrolü |
| İşlem defteri | `data/ledger.csv` | — | Portföy hesaplanamaz | **Yüksek** (yalnız bu PC'de) | Günlük doğrulamalı yedek, yazmalarda kilit |
| Sanal emirler | `data/paper_orders.csv` | defter | Bekleyen emir kaybolur | **Yüksek** | Günlük yedek, kilit, çift dolum koruması, v0.28 öncesi kopya |
| Canlı ölçüm kaydı | `data/signal_log.csv` | rapor | Ölçüm örneklemi bozulur | **Yüksek** (geri üretilemez) | Günlük yedek, bütünlük denetimi |
| Hesap değeri kaydı | `data/equity_log.csv` | rapor | Hesap geçmişi kaybolur | Orta | Günlük yedek |
| Risk uyarı kaydı | `data/alerts_log.csv` | rapor | Uyarı geçmişi kaybolur | Düşük | Günlük yedek |
| Takip listesi | `data/watchlist.json` | bot | Liste kaybolur | Düşük | Günlük yedek |
| Yapılandırma | `.env` | — | Bot başlamaz | Token Telegram'dan yeniden alınır | **Yedeklenmez** (gizli bilgi; uzak klasöre açık metin gönderilmez) |
| Şirket işlemi düzeltmeleri | `data/corporate_actions.csv` | — | Fiyatlar yanlış düzeltilir | Yok (git geçmişi) | Her satırda kaynak ve gerekçe; geri alma = satırı silmek |
| Tatil takvimi | `data/bist_holidays.csv` | — | Tatil eksik rapor sayılır | Yok (git) | Haftalık XU100 karşılaştırması |
| Araştırma sonuçları | GitHub `research-results` dalı | GitHub | Geçmiş karşılaştırma kaybolur | Düşük (git) | Dal geçmişi |
| GitHub iş akışları | `.github/workflows` | GitHub, Yahoo, İş Yatırım | Haftalık araştırma ve veri kontrolü yapılmaz | Yok | pipefail (çöken adım başarılı görünmez), `/durum` son çalışma kontrolü |
| Log kayıtları | `logs/` | — | Kanıt kaybolur | Düşük | Dönen log dosyası (5 × 5 MB) |

## 2. Yedekleme

- **Kişisel kayıtlar:** her günlük raporda `quantbist_YYYY-MM-DD.zip`. İçinde 6 dosya ve SHA-256 manifesti var; zip yazıldıktan sonra geri okunup doğrulanıyor. Son 30 gün tutuluyor (`BACKUP_KEEP`). Hedef `.env`'deki `BACKUP_DIR`, kullanıcıda OneDrive; böylece ayrı fiziksel hedef sağlanıyor. Rapor kilidi altında alındığı için dosyalar tutarlı bir noktayı yansıtıyor.
- **Fiyat deposu:** haftada bir `quantbist_marketdb_YYYY-MM-DD.zip`. SQLite online backup API ile alınıyor, bot yazarken bile tutarlı. Son 4 hafta tutuluyor.
- **Haftalık geri yükleme testi:** en yeni iki yedek geçici bir klasöre açılıyor ve her dosya kendi kodu ile okunuyor:
  - defterin yeniden hesaplanması,
  - sanal emirler,
  - takip listesi,
  - CSV'ler,
  - SQLite `integrity_check`.
  Canlı dosyalara dokunulmuyor. Sonuç raporda tek satır olarak görünüyor.
- **Elle kullanım:**
  - `python -m core.backup --list`: yedekleri listeler.
  - `python -m core.backup --test-restore`: geri yükleme testini çalıştırır.
  - `python -m core.backup --market-db`: fiyat deposunun anlık yedeğini alır.

## 3. Kurtarma senaryoları

Bilgisayar tamamen bozulursa ya da token sızarsa: **docs/DISASTER_RECOVERY.md** (sıfır makinede baştan kurulum, aylık tatbikat, token yenileme).

| Senaryo | Beklenen en fazla kayıp | Geri dönüş | Yol |
|---|---|---|---|
| `ledger.csv` / `paper_orders.csv` bozuldu veya silindi | Son yedekten sonraki komutlar (en fazla 1 gün) | Dakikalar | Botu durdur → `python -m core.backup --restore <zip>`. Önce mevcut hâl `before_restore` olarak yedeklenir. Kullanıcı provası 27.10'da başarılı. |
| `market.db` bozuldu | Son anlık yedekten sonraki günler; Yahoo'dan yeniden inebilir | Dakikalar | `/durum` KRİTİK → botu durdur → `quantbist_marketdb_*.zip` içindeki dosyayı `data/` içine kopyala → `python -m core.market.update` |
| Bekleyen emir kayboldu | Aynı | Dakikalar | Yedekten geri yükle; dolum defterde varsa çift dolum koruması tekrar yazmaz |
| Sanal portföy tutarsız | — | — | `--test-restore` defteri yeniden hesaplar; tutarsızlık hata olarak görünür |
| Bilgisayar beklenmedik kapandı | Yarım kalan rapor | Ertesi açılış | Kilit 1 saatte geçersiz sayılır; Windows görevi açılışta kaçırılan raporu çalıştırır (26.10 06:47'de gözlendi) |
| Yarım kalan yedek | Yok | — | Önce `.tmp` dosyasına yazılır, doğrulanınca adı değiştirilir; doğrulanmayan yedek yok sayılır |
| Hatalı sürüm güncellemesi | Yok (kişisel dosyalar zip'te yok) | Dakikalar | Önceki commit'in zip'iyle aynı `robocopy` komutu (rapordaki geri dönüş bağlantısı) |
| Sürüm ve veri şeması uyuşmaz | Yok | — | `/durum` "Veri şeması" KRİTİK; fazla sütun sorun değil, eksik sütun güncellemeyi geri al demektir |
| İnternet ya da Telegram kesik | Günün raporu gecikir | Ertesi çalıştırma | 3 deneme; başarısızsa `runs.csv`'de `failed` ve 20:00 uyarısı. Geçmiş tarihli veri güncel gibi sunulmaz, rapor başlığı veri tarihini yazar |
| Bilgisayar 18:30'da kapalı | — | Açılışta | Windows görevi `StartWhenAvailable` ile çalışır. **Bilgisayar kapalıyken hiçbir yerel görev çalışmaz.** Kesintisiz çalışma için sunucu gerekir (aşağıda) |

**Üretim geri yüklemesi kullanıcı onayı ister.** Kod hiçbir zaman kendiliğinden geri yükleme yapmaz.

## 4. Hata bildirimleri

20:00 kontrolü ve `/durum` aynı kontrolleri kullanır. Durum dört seviyededir: SAĞLIKLI, UYARI, KRİTİK, BİLİNMİYOR. Kontrol yapılamadıysa durum BİLİNMİYOR olur, asla SAĞLIKLI gösterilmez.

Her bildirim şunları içerir:
- önem,
- tespit zamanı,
- etki,
- "Otomatik işlem: yok",
- yapılacak iş.

Aynı sorun 3 gün içinde tekrar gönderilmez. Çözülen bir sorun geri gelirse hemen yeniden bildirilir.

| Önem (KRİTİK durumda) | Kontroller |
|---|---|
| KRİTİK | Fiyat veritabanı bozuk, veri şeması eksik |
| YÜKSEK | Günlük rapor yok/başarısız, yedek 10 günden eski, canlı ölçüm kaydı, bot kapalı, disk |
| ORTA | Fiyat verisi eski, sanal hesap kaydı |
| DÜŞÜK | Tatil takvimi, GitHub araştırması |

UYARI durumundaki bir sorun bir seviye düşük sayılır. Örneğin kilitli veritabanı geçici bir durumdur ve YÜKSEK olarak bildirilir; bozuk veritabanı KRİTİK olarak bildirilir.

## 5. Güvenli güncelleme

**Normalde elle bir şey yapılmaz.** "QuantBIST Guncelle" görevi her sabah 07:40'ta `scripts\guncelle.py`'yi çalıştırır (K-27, K-29). GitHub'da CI'ı yeşil olan en yeni commit kurulu sürümden yeniyse onu kurar. Sırası: yedek → deneme kopyasında ruff + testler → kurulum → bot yeniden başlatılır → açılmazsa eski sürüme dönülür. Sonuç Telegram'a "🤖 Otomasyon" olarak gelir; yeni sürüm yoksa mesaj gelmez. Görev yoksa (yeni PC) bir kez kur:

```
$a = New-ScheduledTaskAction -Execute "C:\Projeler\QuantBIST\.venv\Scripts\python.exe" -Argument "C:\Projeler\QuantBIST\scripts\guncelle.py" -WorkingDirectory "C:\Projeler\QuantBIST"
$t = New-ScheduledTaskTrigger -Daily -At 07:40
$s = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 1) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName "QuantBIST Guncelle" -Action $a -Trigger $t -Settings $s
```

### Kapı onayı ve kapalı saatler (S140; güncelleyici paketiyle gelir)

Güncelleyici, CI'ı yeşil bir commit'i ancak sürüm kapısı tam o SHA'yı onayladıysa kurar. Onay kaydı: araçlar klasöründe `cikti\kapi_onay.jsonl` (yalnız ekleme; bir SHA'nın son satırı geçerlidir). Kaydı yalnız kapı yazar, dosya elle düzenlenmez.

- **Olağan birleştirme:** `--birlestir` kaydı itmeden önce yazar, itme başarısızsa iptal eder. Ek iş yok.
- **Elle itilen paket** (güncelleyici, yedek, kurulum betiği, kayıt biçimi, `requirements.lock`): itmeden önce `python scripts/surum_kapisi.py <SHA> --testler-gecti --onay-yaz`. Bütün satırlar aranır; satır 7 aynı SHA'da yeşil `dr-drill`, güncelleyici, yedek ve kurulum betiğinde ayrıca hafta sonu ister. İtmez, yalnız kaydı yazar.
- **Kayıt yoksa:** kurulum yapılmaz, bot çalışmaya devam eder, Telegram'a commit başına bir kez "KURULMADI ... sürüm kapısından geçmemiş" gelir. Commit doğruysa aynı `--onay-yaz` komutu bot dalındaki SHA için çalıştırılır; güncelleyici sonraki uygun :40'ta kurar.
- **Acil geri alma:** revert commit'i daha yüksek sürümle hazırlanır ve kapıdan olağan yolla geçer. Kapı canlıdaki sorun yüzünden kapalıysa sahibin yazılı istisnası gerekir (KARARLAR 33 örneği): `--onay-yaz --sahip-karari <KARARLAR numarası>`. O numaralı satırda (ya da sonradan eklenen "| N ek |" satırında) aynen `istisna: <SHA'nın ilk 7 karakteri>` yazmalıdır; başka bir yazılış ("istisna yoktur" gibi) kabul edilmez ve kayıt yazılmaz. "| N ek |" satırı yalnız sahibin istisna verdiği bir karara, o istisnanın SHA'sını yazmak için eklenir; istisna verilmemiş bir karara bağlanmaz. Yalnız satır 2, 3, 5 ve otomatik fren aranmayabilir; atlanan satırlar kayda yazılır. Bot açılmadığında güncelleyicinin kendi geri dönüşü ("GERİ ALINDI") onay istemez ve hafta içi de çalışır.
- **Güncelleyiciyi geri alan revert:** satır 7'ye takılır, çünkü güncelleyici dosyasını o da değiştirir. Hafta içi onay yazılamaz, `--sahip-karari` da bunu açmaz; hafta sonu, aynı SHA'da yeşil `dr-drill` ile tek başına yapılır. O zamana kadar çalışan yol, bozuk güncelleyici kurulum yapmasın diye "QuantBIST Guncelle" görevini duraklatmaktır (aşağıda "Bekçi"); bu arada bekçi de durur.
- **Kapalı saat:** seans, 18:00–20:00 ve 23:40 çalışması "BEKLİYOR" ile sessizce biter. Deneme kopyası uzayıp kapalı saate girerse bot durdurulmaz, sonraki uygun çalışma baştan dener.
- **Durdurma bayrağı (S235):** `data\otonom_dur.flag` (sahibin `/otonom_dur`'u) ya da araçlar `cikti\otonom_dur.flag` (otomatik fren) varken güncelleyici kurulum yapmaz; bayrağın yolu okunamıyorsa var sayar. Kapalı saatteki gibi "BEKLİYOR" yazar, bayrak başına Telegram'a en çok bir mesaj gönderir, bayrak kalkınca sonraki uygun :40'ta kurar. Çalışma başında, deneme kopyasından sonra ve bot durdurulmadan hemen önce bakar. Bot durdurulduktan sonra gelen bayrak o kurulumu yarıda kesmez: kurulum ya da güncelleyicinin kendi geri dönüşü tamamlanır. Bekçi bayrağa bakmaz, ölen botu yine başlatır.
- **Fren varken acil geri alma:** `--onay-yaz --sahip-karari N` otomatik fren varken de kaydı yazar, ama güncelleyici için bayrağın istisnası yoktur: revert bot dalına itilir, sahip freni kaldırınca (`/otonom_devam`; iki bayrağı da kaldırır ve otonom çalışmayı yeniden açar) sonraki uygun :40'ta kurulur. Bot kapalıysa `/otonom_devam` çalışmaz; bayrak dosyasını sahip kendisi kaldırır.
- **Yeni bilgisayarda** araçlar klasörü yoktur: kapı orada bir kez onay yazana kadar hiçbir güncelleme kurulmaz.

**Kurulum doğrulaması (S228):** birleştirmeden sonra HEAD hedef SHA değilse ya da izlenen dosyalar temiz değilse kurulum başarısız sayılır: sürümün kendi dosyaları eski commit'e döner, başkasının değişikliği sıfırlanmaz, bot başlatılır, sonuç "KURULMADI ... doğrulanamadı". Telegram'a gidemeyen bildirimin nedeni (hata türü ya da HTTP kodu) `guncelle_<saat>.log`'da özetin bir üst satırındadır.

### Deneme kopyasında düşen commit (denetim B-061; güncelleyici paketiyle gelir)

Deneme kopyasında (ruff, testler) düşen commit, bildirimi Telegram'a gittikten sonra **bir daha denenmez**; neden geçici olsa bile (pil, kararsız test). Sonraki çalışmalar "ATLANDI" ile sessizce biter, bot çalışmaya devam eder. Bildirim gitmezse aynı commit sonraki saatte yeniden denenir ve yeniden bildirilir. Çare iki tanedir:
- düzeltmeyi taşıyan yeni bir commit (aynı sürüm numarasıyla da olur). Düşen sürüm bot dalında beklediği için kapı satır 5 ❌ verir ve düzeltmeyi geçirmez; sahibin yazılı istisnası gerekir (`--onay-yaz --sahip-karari N`). Ya da:
- neden giderildiyse `C:\Projeler\QuantBIST_otomasyon\basarisiz_surum.json` o klasörden kaldırılır; sonraki uygun :40 çalışması aynı commit'i baştan dener.

Bot durdurulduktan sonra beklenmeyen bir hata olursa güncelleyici botu yeniden başlatır; mesajın sonunda "Bot yeniden başlatıldı." ya da "BOT KAPALI, elle bakılmalı." yazar. "BOT KAPALI" görülürse bekçi sonraki :40 çalışmasında bir kez daha dener.

Yeni sürümle bot açılmazsa eski sürüme dönülür. "GERİ ALINDI" yalnız `git reset` başarılıysa ve HEAD eski commit'se yazılır; değilse mesaj "GERİ ALINAMADI" ile başlar, klasördeki gerçek sürümü ve HEAD'i verir, elle bakılmalıdır. "paketleri kaldı" cümlesi, canlı ortamdaki paketlerin eski sürüme dönmediğini söyler.

### Bekçi (denetim B-041; güncelleyici paketiyle gelir, dal `claude/guncelleyici-3012`)

Paket kurulana kadar canlıda bekçi yoktur. Kurulduktan sonra güncelleyicinin her saatlik çalışması (07:40–23:40, saat başı :40; rapor penceresi 18:00–20:00 dahil) önce botun çalışıp çalışmadığına bakar:
- Bot **ölü** sayılır yalnız şu ikisi birlikte olunca: bot süreci yok **ve** `logs/heartbeats.csv`'deki son nabız 10 dakikadan eski ya da hiç yok.
- Ölü bot "QuantBIST Bot" göreviyle yeniden başlatılır (ikinci kopya açılmaz) ve Telegram'a tek satır "BEKÇİ: ..." gelir. S3 sayacına etkisi için karar yok (`docs/S3_MUDAHALE.md`, satır 4 notu).
- Elle `--no-restart` ile çalıştırılan güncelleyici botu hiç başlatmaz.
- 23:40–07:40 arasında ve güncelleyici görevi çalışmadığında bekçi de yoktur.

**Kural: botu bilerek durdurmadan önce "QuantBIST Guncelle" görevini duraklat.** Bekçi bir durdurma ya da bakım işaretine bakmaz; görev açıkken bilerek durdurulan bot, son nabzından 10 dakika sonraki ilk :40 çalışmasında yeniden başlatılır. Sıra:

```
Disable-ScheduledTask -TaskName "QuantBIST Guncelle"
Stop-ScheduledTask -TaskName "QuantBIST Bot"
# ... bakım ...
Start-ScheduledTask -TaskName "QuantBIST Bot"
Enable-ScheduledTask -TaskName "QuantBIST Guncelle"
```

Görev duraklatıldığı sürece kurulum da olmaz. Görevi açmayı unutmak, güncellemeleri ve bekçiyi birlikte durdurur.

Elle güncelleme (görev çalışmıyorsa):

1. Güncellemeden önce `python -m core.backup` ile yedek al.
2. Zip'i indir ve aç.
3. `robocopy ... /E /XF watchlist.json .env` ile kopyala. **`/MIR` kullanma**, çünkü kişisel dosyaları siler.
4. `setup.ps1 -CheckOnly` çalıştır. Beklenen: sürüm, `identical to requirements.lock`, `tests: OK`.
5. Bota `/durum` yaz; "Veri şeması" SAĞLIKLI olmalı.

Zip kişisel dosyaları içermez (`.gitignore`), bu yüzden kopyalama onları ezemez. Uygulamanın sürümü (`core/__init__.py`) ile veri şeması birbirinden ayrı izlenir: şema, `/durum`'daki zorunlu sütun kontrolüyle doğrulanır.

**Geri dönüş sınırı:** v0.45.15 ile defterde "temettü" (`dividend`) işlem türü geldi. Defterde temettü satırı varsa daha eski bir sürüm defteri okuyamaz ve satır numarasıyla hata verir. Böyle bir durumda geri dönmeden önce şunlardan birini yap:
- o satırları geçici olarak çıkar,
- ya da temettü satırı olmayan bir yedeği geri yükle (`python -m core.backup --list`).

## 5a. Sürüm kapısı ve paketleme (10.11.2026, kullanıcının onay devri)

Birleştirme ve canlı kurulum için kullanıcı onayı beklenmez; `scripts/surum_kapisi.py` (skill: `surum-kapisi`)
koşulların hepsini ✅ bulursa bot dalı ileri sarılır, güncelleyici sonraki :40 çalışmasında kurar.

| # | Koşul |
|---|---|
| 0 | Durdurma bayrağı yok (`data/otonom_dur.flag` ya da araçlar `cikti/otonom_dur.flag`); canlı klasörde yerel değişiklik yok |
| 1 | Birleştirilecek SHA'da tam test ve ruff yerelde geçti; aynı SHA'nın CI'ı yeşil |
| 2 | Canlı sürüm sağlıklı: SHA ve sürüm, "Telegram bot started", sonrasında ≥3 yaşam sinyali ve botun kendi ERROR'u yok (B-040: yfinance günlükleyicisinin ERROR satırları "dış kaynak ERROR n" olarak sayılır, satırı kapatmaz; veri sorunu satır 3'teki veri tazeliğiyle tutulur) |
| 3 | Önceki kurulumdan beri hiçbir SLO kötüleşmedi |
| 4 | Kurulum seans günü 09:40–18:15 ve 18:00–20:00 dışında; hafta sonu ve tatil açık (güncelleyici 07:40–23:40 arası saatte bir); 23:40 hiçbir gün kullanılmaz ve pencere CI 13, 25 ve 50 dakika sürerse diye üç kez denetlenir (S207) |
| 5 | Aynı anda tek paket (bot dalı = canlı SHA ya da bot dalı canlıyla aynı sürümde, yani güncelleyicinin kuracağı bekleyen paket yok; K-95), günde en fazla 4 kurulum |
| 6–7 | Zincir ileri sarılabilir; pakette güncelleyici, yedek, geri yükleme ya da kişisel kayıt biçimi değişikliği yok |
| 8 | Bilgisayar şebekede (prizde). Pildeyse birleştirme ertelenir; her çalışma güç durumunu `cikti/kapi_guc.csv`'ye yazar (18.11, D.1b: 17.11 20:40 ve 21:40 kurulumları pilde hız testinden düştü). Satır yalnız birleştirme anını görür: kurulum :40'ta olduğu için bilgisayar o saate kadar prizde kalmalı |

- **Kaldırıldı (06.12.2026, KARARLAR 19):** aşağıdaki sayı ve kuyruk sınırları kalktı; kapıdaki günde en çok 4 kurulum sınırı sürer.
- **Kuyruk sınırı (10.11.2026):** canlıya çıkmamış sürüm sayısı 5'i geçerse yeni dal açılmaz; önce kuyruk canlıya çıkarılır. Bu sırada yalnız kurtarma ve kuyruktaki dalların düzeltmeleri yapılır.
- **Paketleme:** zincir halinde bekleyen dallar küçük paketlere bölünür (düşük risk ve bot davranışı ayrı); her paket bir öncekinin canlıda sağlıklı olduğu görüldükten sonra birleştirilir. Paketteki her dalın kendi CI'ı yeşil, tam test paketi geçmiş olmalı.
- **Paket dışı:** güncelleyici, yedek ve geri yükleme paketleri hafta sonu, tek başına kurulur. Şartlar: aynı SHA'da `dr-drill` başarılı; güncelleyicinin önceki sürümü `C:\Projeler\QuantBIST_otomasyon\` altına kopyalanmış; itmeden önce kapı onayı `--onay-yaz` ile yazılmış (S140, §5); sonraki birleştirme, ilk güncelleyici çalışması ve ilk yedek doğrulandıktan sonra yapılır. Kişisel kayıt biçimi değişikliği geriye uyumlu olur ve geri yükleme testinden geçer. Riskli paketler (güncelleyici, yedek, geri yükleme, veri katmanı, ölçüm, güvenlik, `.github/workflows/**`, `scripts/surum_kapisi.py`) kapıdan önce merkezin kısa bakışından geçer (sahibin KARARLAR 27'si, merkezin 27b düzeltmesi, 10.12.2026).
- **Sorun:** bot başlamaz, ERROR görülür ya da bir SLO düşerse önceki sürüme dönülür (bot dalına revert commit'i; geçmiş yeniden yazılmaz), sorunlu dal tek tek denenerek bulunur.
- **Otomatik fren** (bayrak yazılır, yalnız kurtarma işi yapılır, kullanıcı kaldırır): aynı gün 2 geri dönüş; KRİTİK SLO; canlı klasörde beklenmeyen değişiklik; güncelleyicinin üst üste 2 başarısız çalışması; aynı hatayı iki kez düzeltememek.
- **Rapor:** her kurulumdan sonra tek satır (sürüm, paketteki dallar, CI bağlantıları, canlı sağlık kanıtı).

## 6. Sunucu seçenekleri (karar kullanıcıda)

| Seçenek | Artı | Eksi |
|---|---|---|
| Bugünkü PC + Windows görevi | Ücretsiz, veriler sende | PC kapalıyken çalışmaz |
| Küçük bulut sunucu (Docker hazır, adımlar docs/SERVER.md) | Kesintisiz; yeniden başlarsa kaçan raporu telafi eder | Aylık ücret, kişisel veriler sunucuda (onay gerekir); yedekler haftalık PC'ye alınmalı |
| GitHub Actions'ta rapor | Ücretsiz | Kişisel dosyalar herkese açık depoda tutulamaz; **uygun değil** |

## 7. Dışarıdan izleme (Healthchecks.io)

Bilgisayar kapalıysa ya da internet kesikse 18:30 raporu ve 20:00 kontrolü kimseyi uyaramaz. Bunu dışarıdaki bir servis çözer: bot ve rapor ona düzenli olarak "çalışıyorum" sinyali gönderir. Sinyal zamanında gelmezse servis seni Telegram'dan ya da e-postayla uyarır.

**Kurulum.** Hesap ve adresler sende; kod adresleri yalnız `.env` dosyasından okur.

1. https://healthchecks.io adresinde ücretsiz hesap aç.
2. **"QuantBIST rapor"** kontrolünü ekle:
   - Schedule: `Cron`, `35 18 * * 1-5`
   - Time zone: `Europe/Istanbul`
   - Grace time: `1 hour`

   Rapor başarılıysa, tatildeyse ya da o gün zaten gönderildiyse servis "başarılı" sinyali alır. Hata verirse ya da yeni veri gelmediyse `/fail` sinyali gider.
3. **"QuantBIST bot"** kontrolünü ekle:
   - Period: `5 minutes`
   - Grace time: `20 minutes`

   Bot her 5 dakikada bir sinyal gönderir.
4. Integrations bölümünden Telegram'ı (ya da e-postayı) bağla.
5. İki kontrolün "Ping URL" adresini `.env` dosyasına yaz:
   ```
   HC_REPORT_URL=https://hc-ping.com/...
   HC_BOT_URL=https://hc-ping.com/...
   ```
6. Botu yeniden başlat. 5 dakika içinde "QuantBIST bot" kontrolü yeşile döner; ilk 18:30 raporundan sonra "QuantBIST rapor" da yeşile döner.

**Alarm tatbikatı (adresler girildikten sonra bir kez; MATURITY S2):**
1. `.venv\Scripts\python -m core.infrastructure.ping --drill` → "QuantBIST rapor" kontrolü DOWN olur.
2. 1–2 dakika içinde Telegram/e-posta alarmı gelmeli. Gelmezse Healthchecks'te Integrations ayarını kontrol et.
3. `.venv\Scripts\python -m core.infrastructure.ping --recover` → kontrol UP olur, "geri geldi" bildirimi gelir.
4. Sonucu (alarm geldi mi, kaç dakikada) bana yazın ya da yerel nöbetçi `gozlemler.md`'ye yazsın; MATURITY S2'de kanıt olarak işlenir. Yanlış alarm testi: normal bir hafta boyunca hiç alarm gelmemesi.

**/durum satırı ("Dışarıdan izleme"):**
- ℹ️ BİLGİ "kurulmadı": adresler yok; genel durumu değiştirmez, uyarı göndermez.
- ✅ "açık; bot sinyali SS:DD, rapor sinyali GG.AA SS:DD": iki adres var, son sinyaller ulaştı.
- ⚠️ UYARI: adreslerden biri eksik, son sinyal ulaşmadı ya da bot sinyali 20 dakikadan eski.
- Sinyal sonuçları `logs/monitoring.json`'da tutulur: yalnız zaman, ulaştı mı, `/fail` mı. Adres hiçbir yerde yazılmaz.

**Güvenlik:**
- Adresler gizlidir; bilen herkes sahte sinyal gönderebilir.
- `scripts\verify.ps1` çıktısında adresler gizlenir.
- Log dosyasına adresler yazılmaz.
- Testler gerçek servise asla sinyal göndermez.

**Arıza:** servise ulaşılamazsa rapor ve bot normal çalışmaya devam eder; log'a yalnız "Monitoring ping failed" yazılır.

**Yarım gün ve tatil:**
- Yarım günlerde rapor yine 18:30'da çalışır.
- Tatilde "tatil" kaydı başarılı sinyali sayılır, bu yüzden yanlış alarm çıkmaz.
- Takvime girmemiş bir tatilde rapor "yeni veri yok" diyerek `/fail` gönderir. Bu durumda alarm doğrudur: `data/bist_holidays.csv` dosyasına bakılmalı.

**Adres yazım hataları (27.10'da yaşandı).** Adrese yanlışlıkla giren boşluklar kendiliğinden silinir. Örnek metin (`<…>`), `https://` eksikliği ya da kodsuz adres `/durum`'da "HC_… biçimi hatalı" diye, adres gösterilmeden yazılır; `--drill` bu durumda hiçbir şey göndermez (`test_ping.AddressTypoTest`).

## 7a. Canlı klasör taşınırsa `logs/` da taşınır (K-93 (7), 18.11.2026)
03.11.2026'da canlı kurulum elle `C:\Projeler\QuantBIST`'ten `QuantBIST-yeni`'ye taşındı, `logs/` taşınmadı. SLO kayıtları (`heartbeats.csv`, `runs.csv`, `freshness.csv`, `restore_tests.csv`) yeni klasörde 03.11 15:14'te sıfırdan başladı ve 1. haftanın (02–09.11) ölçümü kayıtsız saatleri kesinti saydı.
- Kural: klasör taşınırsa ya da yeniden kurulursa, bot durdurulduktan sonra eski `logs/` klasörünün tamamı yenisine kopyalanır, sonra bot başlatılır. Bu bir müdahaledir; S3 sayacı yeniden başlar (K-93 (6)).
- Önlem: cumartesi 21:00'de haftalık seri satırı (`logs/haftalik_slo/seri.csv`, `core/reports/weekly_series.py`) bot kaydının ilk satırını da yazar. Kayıt haftanın başından sonra başlıyorsa satıra "kayıt eksik" yazılır, özet ⚠️ ile gösterir ve o hafta seride sayılmaz.

## 7b. Çalıştırma kayıtları (aranabilir)

Her günlük rapor çalıştırması `logs/daily_<tarih>.log` ve `logs/quantbist.log` dosyalarına tek satırlık bir özet yazar:

    RUN daily id=20261027-183001-4321 status=sent day=2026-10-27 duration=58s

- Tüm çalıştırmalar: `Select-String "RUN daily" logs\quantbist.log`
- Yalnız hatalar: `Select-String "status=failed" logs\quantbist.log`
- `status` değerleri: `sent`, `skipped` (o gün zaten gönderildi), `holiday`, `stale` (yeni veri yok), `busy` (başka çalıştırma sürüyordu), `failed`.

## 7c. Ölçüm kontrolü bu bilgisayarda (K-76)
Tek komut:

    powershell -ExecutionPolicy Bypass -File scripts\olcum.ps1

1. Botun zaten kullandığı saatlik K-64 listesi (30 hisse) verisini indirir ve 02.11.2026 öncesini dondurur. Görüntü `<BACKUP_DIR>\olcum\saatlik_YYYYMMDD_HHMM\` klasörüne yazılır. `BACKUP_DIR` OneDrive'ı gösteriyorsa görüntü oraya gider ve 90 günlük artifact sınırına takılmaz.
2. K-63 ile K-64 saatliği bu görüntü üzerinde iki kez çalıştırır ve iki raporun birebir aynı olup olmadığına bakar.
3. Yerel günlük fiyat deposunu da (holdout öncesi) dondurur.
4. Kısa sonucu `logs\olcum_report.txt`'ye yazar. Bu dosyayı sohbete yapıştırmak yeterli; GitHub'da çalışma izlemek gerekmez.

Botun okuduğu kayıtlara dokunmaz. Kural ya da eşik değiştirmez. Bir tekrarlanabilirlik kontrolüdür, karar ölçümü değildir. Süre birkaç dakikadır. Bot açıkken çalıştırılabilir.

## 7d. Olay kaydı biçimi (K-109, 19.11.2026)

Her arıza, sapma ya da yanlış kayıt aynı biçimle yazılır. Kayıt o günün `docs/DAY_LOG_*` ya da `docs/NIGHT_LOG_*` dosyasında "Olay kaydı" başlığı altında durur; ayrı bir dosya açılmaz (K-106).
Saatler Get-Date'ten ya da olayın kendi kanıtından alınır (1ab). Kayıt sonradan değiştirilmez; düzeltme yeni satırla yapılır (ANAYASA Md. 11).

```
### Olay kaydı OK-<yyyymmdd>-<n>: <tek satır başlık>
- Kayıt: (bu kaydın yazıldığı saat, Get-Date; 19.11 kırmızı takım eki)
- Önem: KRİTİK / YÜKSEK / ORTA / DÜŞÜK
- Ne oldu: (gözlenen etki; başlangıç ve bitiş saati, kanıtıyla)
- Nasıl fark edildi: (alarm, ölçüm, kullanıcı, robot)
- Kök neden: (tek cümle; "neden?" sorusu artık yeni bir şey söylemeyene kadar)
- Düzeltme: (yapılan iş; commit, test, dosya)
- Tekrarını önleme: (kural, test ya da kontrol; nerede yazılı)
- Sayaçlara etkisi: (S2 / S3 / SLO; yok ise "yok")
- Açık kalan: (varsa, Bekleyenler'e)
```

İlk kayıt OK-20261119-1 (tahmini saatler), `docs/NIGHT_LOG_2026-11-19.md` içinde.

## 8. Kesintiler: ne olur, nasıl fark edilir, nasıl toparlanır, kimin işi

Her satırın arkasında bir test var (parantez içinde). "Sistem" = kod kendiliğinden; "Otomasyon" = PC'deki yerel otomasyon; "Kullanıcı" = sen.

| Kesinti | Ne olur (sistem ne yapar) | Nasıl fark edilir | Nasıl toparlanır | Kimin işi |
|---|---|---|---|---|
| Bot açılırken internet/DNS yok | ~7 dk artan aralıklarla yeniden dener (`bootstrap_retries=20`); yanlış token'da hemen durur (`test_bot.StartupNetworkTest`) | Log "Failed run number N of 20"; sonra bot kapanır | Görev 5 dk arayla 3 kez yeniden başlatır | Sistem; hepsi başarısızsa Otomasyon/Kullanıcı: `Start-ScheduledTask "QuantBIST Bot"` |
| PC 18:30'da uykuda/kapalı | Görev uyanınca çalışır (`StartWhenAvailable`) | Rapor geç gelir | Kendiliğinden | Sistem |
| Uyanınca internet geç (rapor) | Hiç fiyat inmezse 1+2+4 dk bekleyip dener (`test_daily.LateInternetTest`) | Log "No price could be downloaded (network?)" | 7 dk'da gelmezse "yeni veri yok", Healthchecks `/fail`, 20:00 uyarısı | Sistem; sonra Kullanıcı: `Start-ScheduledTask "QuantBIST Gunluk Rapor"` |
| PC 20:00'de uykuda | 20:00 kontrolü uyanınca, en fazla 4 saat gecikmeyle bir kez çalışır (`test_scheduler.SleepWakeTest`) | Uyarı mesajı geç gelir | Kendiliğinden | Sistem |
| Telegram 429 / 5xx / ağ hatası (rapor gönderimi) | 3 deneme (5 ve 20 sn ara) (`test_write_safety.SendRetryTest`); metin göndermeden önce `logs/reports/rapor_<gün>.txt`'ye yazılır (`test_forward.ReportTextKeptTest`) | runs.csv `failed`, 20:00 uyarısı | Sonraki çalışma; o günün raporu dosyadan okunur | Sistem |
| Dosya Excel'de açık (rapor sırasında) | Rapor gider; "… kilitli" notu; o dosyaya yazılmaz; doldurulamayan sanal emir bekler (`test_corrupt_files.LockedFileTest`) | Raporun "Veri notları" | Dosyayı kapat; sonraki çalışma yazar | Kullanıcı (dosyayı kapatmak) |
| Dosya Excel'de açık (bot komutu) | İşlem yazılmaz | Bot: "… kilitli … İşlem kaydedilmedi" | Dosyayı kapat, komutu tekrar gönder | Kullanıcı |
| Disk dolu | Rapor yine gider (gönderim diske yazmaz); "… yazılamadı: disk dolu" notu (`test_corrupt_files.LockedFileTest.test_full_disk`) | Rapor notu; `/durum` "Disk" | Yer aç; sonraki çalışma yazar | Kullanıcı |
| Elektrik kesildi, kayıt yarım kaldı | Sonraki ekleme yeni satırdan başlar; yarım satır olduğu gibi kalır (`test_corrupt_files.CutLastLineTest`) | Dosya adı + satır numarasıyla uyarı; "Kayıt sağlığı" | Yarım satırı sil ya da `python -m core.backup --restore` | Kullanıcı |
| Rapor yazılırken PC kapandı | Kilit 1 saat sonra geçersiz; dolum tekrar yazılmaz (`test_runs`) | runs.csv'de o çalışma yok | Açılışta görev çalışır | Sistem |
| Saat geri alındı (saat eşitleme, yanlış saat dilimi) | "Gelecekten" kalan kilit geçersiz sayılır; tüm saatler İstanbul'a göre hesaplanır (`test_runs…clock_change`, `test_data_layer` saat dilimi) | — | Kendiliğinden | Sistem |
| Aynı anda iki rapor çalıştırması | Kilit ikinciyi durdurur; aynı veri günü iki kez gönderilmez (`test_runs`, `test_write_safety`) | runs.csv `skipped` | Kendiliğinden | Sistem |
| İki bot birden | Telegram ikincisini reddeder; log'a tek satır | Log "aynı anda iki bot çalışıyor" | Elle açılan pencereyi kapat | Kullanıcı/Otomasyon |
| Yahoo erişilemez | Eski veri güncel gibi sunulmaz; Yahoo cevap vermediyse o seansın raporu yerine bir kez İş Yatırım kapanışlarıyla "yalnız bilgi" mesajı gider (yalnız gecikmişse gitmez), depoya yazılmaz (`test_second_source`) | `/durum` "Fiyat verisi", runs.csv `stale` | Yahoo gelince kendiliğinden (10 günlük örtüşme) | Sistem |
| İş Yatırım (ikinci kaynak) yanıt vermez | 3 hisse üst üste başarısızsa kontrol durur; adımın 20 dk sınırı (`test_crosscheck`) | Araştırma raporu "ikinci kaynak yanıt vermiyor" | Gerekmez | Sistem |
