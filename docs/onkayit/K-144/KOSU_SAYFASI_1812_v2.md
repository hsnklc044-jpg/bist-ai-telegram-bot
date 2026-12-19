# 18.12 K-134 koşu sayfası (TASLAK, merkez denetimi bekliyor)

Kaynak: koordinatörün KOSU_PLANI_1812.md'si ve ekleri (16.12 23:42'ye kadar). Bu sayfa yeni kural koymaz; çelişirse plan kazanır.
Kabuk: Git Bash. Her satır tek tek ve doğrudan çalıştırılır (betiğe sarılmaz; kanca satırı görsün).
Yapıştırmadan önce düz yazıyla değiştirilecekler: `<WT>` = koşu worktree'si (ör. /c/Projeler/QuantBIST-araclar/wt-kosu-1812), `<SHA>` = 18.12 20:15 kapı kanıtındaki 40 karakter, `<HH:MM>` = Get-Date dakikası.
Bir satır beklenen sonucu vermezse DUR, merkeze yaz; sonraki satıra geçme.

> **17.12 PROVASI: 15. satır GERÇEK depoyla ASLA koşulmaz.** 4-8. satırlar gerçek veriyi kurar; arkasından 15 koşulursa tek deneme harcanır (K-133 (1)).
> Provada 15. satır yalnız adı "prova" içeren ayrı bir worktree'de, 4-8 ATLANARAK koşulur; depo şu araçla kurulur (sha256 90b4be007cbf…, yalnız tarihleri görüntüden alır, fiyatlar uydurma):
> `/c/Projeler/QuantBIST-yeni/.venv/Scripts/python.exe -I -B "/c/Users/hsnkl/Yeni klasör/quantbist-talimatlar/sentetik_depo_prova_1812.py" <PROVA_WT> /c/Projeler/QuantBIST-araclar/veri-klon/daily-snapshot-41880444802.zip`
> Provada 11 ve 12. satırlar kayıtlı özetten FARKLI çıkmalı; 56016f59… görülürse depo gerçektir: DUR.

**Satır 0 (18.12, koşudan önce: botun 21:00 işi bitti mi, KOSU_PLANI:35).** Beklenen: iki satır (backup_catch_up, otonom_summary). Yoksa bekle.

```
grep -a "^2026-12-18 21:" /c/Projeler/QuantBIST-yeni/logs/quantbist.log | grep -a "executed successfully" | grep -a -E "backup_catch_up|otonom_summary"
```

| # | Komut | Beklenen |
|---|---|---|
| 1 | `git -C <WT> --no-optional-locks rev-parse HEAD` | `<SHA>` |
| 2 | `grep -c utf8_output <WT>/core/backtest/research.py` | 1 ya da fazla (S189) |
| 3 | `sha256sum "/c/Users/hsnkl/Yeni klasör/quantbist-talimatlar/goruntuden_depo_1812.py"` | 0a947d07f511… |
| 4 | `/c/Projeler/QuantBIST-yeni/.venv/Scripts/python.exe -I -B "/c/Users/hsnkl/Yeni klasör/quantbist-talimatlar/goruntuden_depo_1812.py" <WT>` | "TUTUYOR", çıkış 0 |
| 5 | `mkdir -p <WT>/data/macro` | sessiz |
| 6 | `cp /c/Projeler/QuantBIST-yeni/data/official.db <WT>/data/official.db` | sessiz |
| 7 | `cp /c/Projeler/QuantBIST-yeni/data/macro/cpi_local.csv /c/Projeler/QuantBIST-yeni/data/macro/usdtry.csv <WT>/data/macro/` | sessiz |
| 8 | `sha256sum <WT>/data/official.db <WT>/data/macro/cpi_local.csv <WT>/data/macro/usdtry.csv` | 75bb15ac… · 1cd1b63f… · edff1bcd… (farklıysa merkeze) |
| 9 | `cd <WT> && /c/Projeler/QuantBIST-yeni/.venv/Scripts/python.exe -B -m core.research.kayitli_denemeler kur` | "kuruldu: 18 kayıtlı deneme" |
| 10 | `cd <WT> && /c/Projeler/QuantBIST-yeni/.venv/Scripts/python.exe -B -m core.research.kayitli_denemeler denetle` | "N = 18" |
| 11 | `cd <WT> && /c/Projeler/QuantBIST-yeni/.venv/Scripts/python.exe -B -m core.analytics.provenance daily` | sha256 56016f5992f458527a3100321379a11a5a6753730e0e1fbc848ce30505508a18 |
| 12 | `cd <WT> && /c/Projeler/QuantBIST-yeni/.venv/Scripts/python.exe -B -c "from core.backtest.research import _index_digest; from core.backtest.stats import return_index; from core.backtest.run import HOLDOUT_START; s=return_index(); s=s[s.index<HOLDOUT_START]; print(len(s), _index_digest(s))"` | `8956 cf063f22aa5f3376c6c00686f36aa53de711bb67bc46f91ea4d26e264782f0c4` |
| 13 | `ls /c/Projeler/QuantBIST-yeni/results/history.csv` | "No such file" → history_once = YOK (dosya varsa sha256'sını yaz) |
| 14 | `mkdir -p <WT>/kanit` | sessiz |
| 15 | aşağıdaki koşu satırı, **run_in_background ile** (10 ile 12 dk; ön plan sınırı 10 dk) | son satır `cikis=0` |
| 16 | `head -c 7 <WT>/kanit/K134_rapor_1812.txt; echo; grep -c "^K-134: " <WT>/kanit/K134_rapor_1812.txt` | `Dönem:` ve 1 |
| 17 | 13. satır yeniden | koşudan öncekiyle aynı |
| 18 | merkeze tek mesaj: rapor yolu, `<SHA>`, history_once, "SHA: … · BİTTİ …" satırı | denetim aracını merkez çalıştırır |

Koşu satırı (15):

```
cd <WT> && PYTHONIOENCODING=utf-8 /c/Projeler/QuantBIST-yeni/.venv/Scripts/python.exe -B -m core.backtest.research --records results/history.csv --run-date "2026-12-18 <HH:MM>" --cash rate:data/cash/policy_rate.csv,tax=data/cash/withholding.csv 2> <WT>/kanit/K134_hata_1812.txt | tee <WT>/kanit/K134_rapor_1812.txt; rc=${PIPESTATUS[0]}; echo "SHA: <SHA> · BİTTİ $(date '+%d.%m.%Y %H:%M:%S') · cikis=$rc" | tee <WT>/kanit/K134_bitis_1812.txt
```

`tee` kullanılan satırda kabuğun `$?` değeri tee'nindir; python çökse de 0 görünür. Çıkış kodu yalnız `PIPESTATUS` ile okunur.

## Deneme durumu
17.12 00:5x, f85fb7e, scratch kopya, tamamen sentetik veri, ağ kapalı, canlı venv:
- Denendi: 2, 3, 9, 10, 11, 12, 13, 14, 15, 16. 11 ve 12 sentetik özet verdi (beklenen); 15: cikis=0, BİTTİ 00:52:45, rapor önceki provayla 0 satır fark, ağ 0.
- Burada denenmedi: 1 (kopya git değil), 4 (araç 16.12'de ayrıca denendi: TUTUYOR), 5-8 (canlıdan kopyalama), 17, 18.
