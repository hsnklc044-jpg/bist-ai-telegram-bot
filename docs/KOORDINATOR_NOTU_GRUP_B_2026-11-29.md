# Koordinatör notu: Grup B ön kayıtları (29.11.2026)

**Konu:** Grup B ön kayıtları (K-133..K-140): dal kurulum zincirine alınsın (yalnız belge).

**Dal:** `claude/on-kayit-grup-b-2911` (uzakta).
**Taban:** `claude/onarim-2911` ucu `08725d0` (v0.99.170 hattı).

Üç commit, yalnız belge:

| Commit | İçerik |
|---|---|
| `84b3c18` | Taslak belge `docs/ON_KAYIT_TASLAK_GRUP_B_2026-11-29.md` |
| `74f8713` | K-133..K-139 `docs/DECISIONS.md`'ye, 7 satır `docs/KARAR_DEFTERI.csv`'ye |
| `5ab6372` | K-140 (K-139 eşiği %5), 1 satır `docs/KARAR_DEFTERI.csv`'ye |

Bu not eklenince dalın ucu değişir; güncel uç için `git ls-remote --heads origin claude/on-kayit-grup-b-2911` bakılır.

## Ne
Denetim raporu 28.11.2026 §7.3'teki Grup B teklifleri K-T2..K-T7, sahibin 29.11.2026 onayıyla ön kayıt oldu.

| K | Konu |
|---|---|
| K-133 | Ortak kurallar ve onay |
| K-134 | Karşılaştırma ölçütü ve risk düzeltmesi (B-007, B-033, B-059) |
| K-135 | Motor muhasebesi (B-008, B-056, B-057, B-035) |
| K-136 | Evren, veri penceresi, holdout sızıntısı (B-009 ve diğerleri) |
| K-137 | İstatistik: bootstrap ve DSR deneme sayısı (B-030, B-034) |
| K-138 | Dolum ve etiket birliği (B-031, B-032, B-027) |
| K-139 | Hesaplanamayan hisse sayısı (B-013, B-043) |
| K-140 | K-139 eşiği: bir çalışmada oran %5'ten büyükse sonuç DOĞRULANAMADI |

Sahibin sözleri: "Taslakları onaylıyorum, DECISIONS'a taşı" ve "eşik değeri %5 olsun".

## İstenen
Bu dalın, kurulum kapısının sırasına göre zincire alınması. Kod, sürüm numarası, CHANGELOG ve canlı davranış değişmiyor. Hiçbir ölçüm çalıştırılmadı; ön kayıt commit'leri ölçümden önce.

## Dikkat edilecekler
1. **K numaraları.** K-133..K-140 bu dalda alındı. Başka bir dalda ya da KARARLAR'da bu numaralar kullanıldıysa birleştirmeden önce çakışma kontrol edilmeli; çakışırsa yeniden numaralamak yerine sahibe haber verilir.
2. **Dosya biçimi.** `docs/DECISIONS.md` CRLF. Yalnız yeni bölüm eklendi. Tabana göre ölçülen fark (`git diff --stat 08725d0..5ab6372`): DECISIONS +85 / −0, KARAR_DEFTERI +8 / −0, taslak belge +93 (yeni dosya). `KARAR_DEFTERI.csv` yalnız ekleme; eski satır değişmedi. CI'daki yalnız-ekleme testi (`tests/test_dalga1_redteam.py`) tam geçmişle çalışmalı.
3. **Zamanlama.** Ölçümler ve ilgili kod 18.12.2026'dan sonra (K-106, K-116, K-133 madde 1 ve 6). Bu dal yalnız kaydı getirir.
4. **Doğrulama.** Yerelde tam test 2141 geçti, ruff temiz. Python 3.13 ile koşturuldu (proje 3.11 hedefliyor); CI sonucu yerine geçmez, kapı kendi CI kontrolünü yapmalı.
5. **K-139.** Yürürlükte, uygulaması (kod) henüz yok. Kod ayrı dalda, kapıdan geçerek hazırlanır.

## Açık (bu dalın dışında)
- 28.11 `seri.csv` satırı ve 24–29.11 `heartbeats.csv` boşlukları sahipte doğrulanmadı. S2 sayacı (2/4, 21.11) 28.11 haftasına bağlı.
- Canlıdaki sürüm (v0.99.165 mi, sonraki mi) doğrulanmadı.
