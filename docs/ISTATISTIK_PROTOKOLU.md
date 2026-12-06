# QuantBIST İstatistik Protokolü v1

TASLAK (06.12.2026, dal claude/f0b-belgeler-0612). Kaynak: KOORDINATOR_TALIMATI_ANA_PLAN_V1.md (19.11.2026), Bölüm 3; sahip onayı K-119. Kurulumda yeni K numarası verilir. Durumlar bu belgede güncellenmez.

**İlke: Eşikler sahibin onayıyla, sonuç görülmeden kesinleşir.**

Bu belge araştırma sonuçlarının hangi ölçütlerle sınanacağını anlatır. Ön kayıt içeriği taşımaz (Bölüm 3). Plan: `docs/ANA_PLAN.md`. Protokolün kodu ve sentetik doğrulama F0b işidir (Ana Plan §5).

---

## 1. Etiketler

Bu belgedeki her sayısal madde iki etiketten birini taşır:

- **K-119 ile onaylı:** Sahip bu eşiği 19.11.2026'da K-119 ile kendi sözleriyle onayladı. K-119'daki onay listesi: "İstatistik Protokolü v1 eşikleri (t ≥ 3, deflated Sharpe ≥ 0,95, 9 varyant ızgarası, 2 kat maliyette çökmeme, ≥10 yıl resmî veri)".
- **öneri — sahip onayı gerekir (K-119 listesinde yok):** Sayı Ana Plan §3'te yazılı, ama K-119'un onay listesinde yok. Sahip onaylamadan kesin eşik sayılmaz.

Bu taslak yeni eşik eklemez. Her sayı kaynaktan aynen alındı.

---

## 2. Hangi ön kayıtlara uygulanır

K-119 uygulama yorumu (2), aynen (kaynak: `docs/DECISIONS.md` satır 35, uç aec7404):

> (2) İstatistik Protokolü v1 eşikleri ve "2 kat maliyette çökmeme" yalnız bundan sonra yazılan ön kayıtlara uygulanır; a4, K-93 ve K-94'e geriye dönük uygulanmaz, orada yalnız bilgi olarak raporlanır (K-103).

Kısaca: eşikler yalnız K-119'dan sonra yazılan ön kayıtlara uygulanır. a4, K-93 ve K-94'e geriye dönük uygulanmaz; orada yalnız bilgi olarak raporlanır (K-103).

---

## 3. Ön kayıt usulü

Ön kayıt sahibindir. İçeriği (hipotez, ölçüt, dönem, deneme sayısı) bu belgeye yazılmaz. Bu bölüm yalnız usulü anlatır.

1. Ön kayıt olmadan ölçüm yapılmaz. Yeni bir ölçüm, backtest ya da araştırma, ön kaydı yazılmadan çalıştırılmaz.
2. Ön kayıt `on-kayit` skill'iyle `docs/DECISIONS.md`'ye yeni bir K numarasıyla girer.
3. Ön kayıt metni değişmez. Kod hatası tarihli bir ek (EK) olarak kaydedilir. Hangi sonucun hüküm sayılacağı EK'te sonuç görülmeden yazılır (Ana Plan Ç3; K-119 uygulama yorumu (1)).

---

## 4. Protokol maddeleri

Maddeler Ana Plan §3'teki sırayla ve aynı numarayla verilir. Eşik taşıyan her satırın sonunda etiketi yazılıdır.

1. **Veri.** Geçmiş testler resmî kapanış verisiyle ve en az 10 yıl üzerinde yapılır (K-85'in uygulanması). Yahoo yalnız güncel izleme içindir.
   - En az 10 yıl resmî veri: **K-119 ile onaylı**.
2. **Kıyas.** XU100 değil, **temettü dahil getiri endeksi** kullanılır: TL ve USD bazında, ayrıca TÜFE ile reel olarak. Kod adları (XU100_CF…) DataStore'da doğrulanmalı.
3. **Anlamlılık.**
   - t ≥ 3 (Harvey–Liu–Zhu): **K-119 ile onaylı**.
   - Deflated Sharpe ≥ 0,95, ham N ile hesaplanır: **K-119 ile onaylı**.
   - Kart başına 9 komşu varyant ızgarası N'ye eklenir: **K-119 ile onaylı**.
   - N < 5 ise PBO yerine "uygulanamaz" yazılır: **öneri — sahip onayı gerekir (K-119 listesinde yok)**.
   - Minimum Track Record Length (MinTRL) her raporda verilir.
4. **N sayımı.** Ham N kodla otomatik sayılır. A3-H2, T1, T2, F4 ve daha önceki 9 kural dahildir.
   - "Daha önceki 9 kural" sayısı: **öneri — sahip onayı gerekir (K-119 listesinde yok)**.
5. **Doğrulama düzeni.**
   - Parametre uydurulmadığı için CPCV gerekmez.
   - Tam örneklem, rejim kırılımları ve **bir kez açılan holdout** kullanılır.
   - 3 yıldan kısa bir holdout yalnız "çürütülmedi" diye raporlanabilir: **öneri — sahip onayı gerekir (K-119 listesinde yok)**.
6. **Sentetik doğrulama zorunludur.** Gerçek veriye geçmeden önce test hattı sinyalsiz ve ekilmiş sinyalli veride sınanır. Geçiş şartı Ana Plan §2'deki G1 kapısındadır.
7. **Maliyet.** Ön kayıtlı model + gerçekçi model + 2 kat maliyet. Kayma tabanı ve yarım fark, Abdi–Ranaldo ya da EDGE yöntemiyle tahmin edilir. Kaynaksız varsayımlar "varsayım" diye işaretlenir.
   - 2 kat maliyette çökmeme: **K-119 ile onaylı**. Ana Plan Ç4'te: Kural 2 kat maliyette çöküyorsa hüküm "geçmedi" olur.
8. **Durdurma ölçütü (ileri test).** Düşüş ya da su altında kalma süresi, geçmiş testin bootstrap dağılımının %95'lik dilimini aşarsa ileri test durdurulup incelenir.
   - %95'lik dilim: **öneri — sahip onayı gerekir (K-119 listesinde yok)**.
9. **İleri test birimi.** Aylık bir kural için birim aydır. En az 12 yeniden dengeleme yapılır ve gölge geçmiş testle fark izlenir.
   - En az 12 yeniden dengeleme: **öneri — sahip onayı gerekir (K-119 listesinde yok)**.
   - "0,5%/ay" sınırı: **öneri — sahip onayı gerekir (K-119 listesinde yok)**. Kaynaktaki "kaynaksız öneri" notu aynen korunur:

     > "0,5%/ay" sınırı kaynaksız bir önerimdir; sahip onaylarsa kullanılır.

---

## 5. Sayısal maddelerin listesi

Madde numarası Bölüm 4'teki (Ana Plan §3) numaradır.

| Madde | Sayısal ifade | Etiket |
|---|---|---|
| 3 | t ≥ 3 | K-119 ile onaylı |
| 3 | Deflated Sharpe ≥ 0,95 (ham N ile) | K-119 ile onaylı |
| 3 | 9 komşu varyant ızgarası | K-119 ile onaylı |
| 7 | 2 kat maliyette çökmeme | K-119 ile onaylı |
| 1 | En az 10 yıl resmî veri | K-119 ile onaylı |
| 3 | N < 5 ise PBO yerine "uygulanamaz" | öneri — sahip onayı gerekir (K-119 listesinde yok) |
| 4 | N sayımında "daha önceki 9 kural" | öneri — sahip onayı gerekir (K-119 listesinde yok) |
| 5 | 3 yıldan kısa holdout yalnız "çürütülmedi" | öneri — sahip onayı gerekir (K-119 listesinde yok) |
| 8 | Durdurma ölçütü: %95'lik dilim | öneri — sahip onayı gerekir (K-119 listesinde yok) |
| 9 | En az 12 yeniden dengeleme | öneri — sahip onayı gerekir (K-119 listesinde yok) |
| 9 | "0,5%/ay" sınırı (kaynaksız öneri) | öneri — sahip onayı gerekir (K-119 listesinde yok) |
