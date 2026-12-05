"""
S110 (KUSURLAR): 25.12.2026 Cuma, BIST açık. Yahoo bütün hisselerin günlük mumunu verir, XU100.IS'in mumunu vermez
(2023, 2024 ve 2025'te de 25 Aralık XU100 satırı yok). baaaf21'de günlük canlı çalışmanın işleri (bot/scheduler.py)
o gün ve ertesi seans 28.12'de ne yapar?

Her iş için üç soru: (a) çöker ya da durur mu, (b) `| ERROR |` satırı yazar mı, (c) sessizce bayat ya da yanlış veri
kullanır mı. Gözlenen güvenli davranış normal testle sabitlenir. Güvensiz davranışın testi güvenli beklentiyi yazar ve
xfail(strict=True, raises=AssertionError) ile işaretlidir; üretim kodu değişmedi.

Merkez kararı (03.12): kayıtlı canlı S4 yolu kodda ve veride değişmez, eksik XU100 satırı elle doldurulmaz. S4 / ileri
ölçüm testleri yalnız bugünkü davranışı sabitler, değişiklik önermez.

K-129 EK (06.12.2026; ölçümden önce; merkezin S110 kararı): Veri tazeliği SLO'su K-129 gününü paydadan çıkarır.
`test_k129ek_*` testleri ve özet testi kuralı, korumaları ve metni sınar; b6fc480'de kırmızıydılar.

Veri sentetiktir (tests/helpers.make_ohlcv, testin geçici market.db'si); ağ, gerçek data/*.db ve gerçek Telegram yok.
Hisse adları gerçek listelerden (data/universe.csv ve 25.12.2026 BIST 100 üyeliği), fiyatları sentetik.
Bulgular: QuantBIST-araclar/cikti/koordinator/s110_0612/bulgular.md
"""

from __future__ import annotations

import asyncio
import csv
import logging
from collections import Counter
from contextlib import ExitStack, contextmanager
from datetime import date, datetime
from types import SimpleNamespace
from unittest import mock

import pandas as pd
import pytest

from bot import scheduler
from core.market import store
from core.market.calendar import ISTANBUL, is_session_day
from core.market.universe import BENCHMARK, load_universe
from core.reports import daily, forward, health, runs, slo
from core.screen import command, subscriptions
from core.screen import universe as screen_universe
from tests.helpers import make_ohlcv

DAY, BEFORE, NEXT = date(2026, 12, 25), date(2026, 12, 24), date(2026, 12, 28)
UNIVERSE = load_universe()
STOCK = UNIVERSE[0]
SYMBOLS = sorted(set(UNIVERSE) | set(screen_universe.symbols("bist100", today=DAY)))
# every module that imported now_istanbul by name (the calendar's own one covers drop_open_candle and the rest)
CLOCK = ("core.market.calendar", "core.reports.daily", "core.reports.health", "core.reports.runs", "core.signals_log",
         "core.ledger.paper", "core.alerts.log", "bot.scheduler")
XFAIL = {"strict": True, "raises": AssertionError}


def _sessions(df: pd.DataFrame) -> pd.DataFrame:
    return df[[is_session_day(t.date()) for t in df.index]]


FRAMES = {s: _sessions(make_ohlcv(rows=400, seed=i, end="2027-02-26")) for i, s in enumerate(SYMBOLS)}
XU100 = _sessions(make_ohlcv(rows=400, seed=999, end="2027-02-26"))


def _rows(symbol: str, df: pd.DataFrame) -> list[tuple]:
    return [(symbol, t.date().isoformat(), float(o), float(h), float(lo), float(c), float(v))
            for t, o, h, lo, c, v in zip(df.index, df["open"], df["high"], df["low"], df["close"], df["volume"],
                                         strict=True)]


ROWS = {s: _rows(s, df) for s, df in FRAMES.items()}
XU100_ROWS = _rows(BENCHMARK, XU100)


def market(until: date = DAY, bench_until: date = BEFORE, xu_has_day: bool = False, xu_missing=()) -> None:
    """The test's market.db as Yahoo leaves it: the stocks up to `until`, XU100 up to `bench_until` and, unless
    `xu_has_day`, never a 25.12 row (it does not come later either); nor the days in `xu_missing`."""

    end, bench_end = until.isoformat(), bench_until.isoformat()
    gaps = {d.isoformat() for d in xu_missing} | (set() if xu_has_day else {DAY.isoformat()})
    rows = [r for s in SYMBOLS for r in ROWS[s] if r[1] <= end]
    rows += [r for r in XU100_ROWS if r[1] <= bench_end and r[1] not in gaps]
    with store._connect() as conn:
        conn.executemany("INSERT OR REPLACE INTO prices VALUES (?, ?, ?, ?, ?, ?, ?)", rows)


def close(symbol: str, day: date, column: str = "close") -> float:
    df = XU100 if symbol == BENCHMARK else FRAMES[symbol]
    return float(df.loc[pd.Timestamp(day), column])


@contextmanager
def at(now: datetime):
    with ExitStack() as stack:
        for name in CLOCK:
            stack.enter_context(mock.patch(f"{name}.now_istanbul", return_value=now))
        yield


def when(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=ISTANBUL)


def errors(caplog) -> list[str]:
    return [f"{r.name}: {r.getMessage()[:300]}" for r in caplog.records if r.levelno >= logging.ERROR]


def context(sent: list, name: str | None = None):
    async def send_message(chat_id, text, **kwargs):
        sent.append(text)

    return SimpleNamespace(bot=SimpleNamespace(send_message=send_message),
                           job=SimpleNamespace(chat_id=7, name=name), job_queue=mock.Mock())


def subscribe(name: str, criteria: str, now: datetime) -> None:
    command._append_saved(command.SCREENS_FILE, name, criteria, now)
    answer = subscriptions.subscribe_text([name], 7, now=now)
    assert answer.startswith("🔔 Abone olundu"), answer


def read_csv(path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


# ---------------------------------------------------------------------------------------------------------------
# daily_report_job (and the Windows task: the same daily.main --send)
# ---------------------------------------------------------------------------------------------------------------


@pytest.fixture
def daily_run(tmp_path, monkeypatch):
    """daily.main through scheduler.daily_report_job with the test's files. Left out, because they never read XU100:
    the backup line (disk), the macro update (network), the Friday model refit (core/ml/signal_filter.py has no XU100)
    and scenario cards (research data up to SCREEN_END 30.10.2026), and the first-source notice."""

    real_paths, real_main = daily.Paths, daily.main
    monkeypatch.setattr(daily, "Paths", lambda *a, **k: real_paths(tmp_path / "ledger.csv", tmp_path / "orders.csv",
                                                                   tmp_path / "alerts.csv", tmp_path / "equity.csv"))
    monkeypatch.setattr(forward, "EQUITY_LOG_FILE", tmp_path / "equity.csv")
    monkeypatch.setattr(daily, "main", lambda argv: real_main(
        [str(tmp_path / "logs") if a == "logs" else a for a in argv]))
    sent: list[str] = []
    monkeypatch.setattr(daily, "send_telegram", lambda text, *a, **k: sent.append(text))
    monkeypatch.setattr("core.infrastructure.settings.require_bot_settings",
                        lambda: SimpleNamespace(bot_token="x", chat_id=1))
    for name in ("_update_macro", "_refit_signal_model", "_refresh_scenario_cards", "_first_source_connection"):
        monkeypatch.setattr(daily, name, lambda *a, **k: None)
    monkeypatch.setattr(daily, "_with_backup_line", lambda text: text)

    def run(until: date, bench_until: date, now: datetime) -> list[str]:
        def yahoo(symbols, update=None, sleep=None):  # store.update's statuses for an answer without new XU100 row
            market(until, bench_until)
            return dict.fromkeys(symbols, "incremental")

        monkeypatch.setattr(daily, "update_prices", yahoo)
        sent.clear()
        with at(now):
            asyncio.run(scheduler.daily_report_job(SimpleNamespace()))
        return list(sent)

    return run


def test_gunluk_rapor_isi_25_12_gonderir_error_yazmaz_ve_28_12_kendiliginden_duzelir(daily_run, tmp_path, caplog):
    """25.12 18:30: rapor gider, veri günü 25.12, K-129 notu var (B-006 doğrulandı); sanal hesap değeri, canlı ölçüm
    ('daily') ve eleme kayıtları 25.12 tarihli. Tazelik kaydı xu100=0 (Veri tazeliği SLO'su o günü kaçırır). ERROR yok.
    28.12 18:30: XU100'ün 28.12 mumu gelir; not kalkar, rapor normal."""

    caplog.set_level(logging.INFO)
    sent = daily_run(DAY, BEFORE, when(DAY, 18, 30))

    last = runs.read_runs()[-1]
    assert (last.status, last.data_day) == ("sent", DAY.isoformat())
    assert "25.12.2026 kapanışı" in sent[0]
    assert "XU100 eksik: 25.12.2026 mumu gelmedi; önceki kapanış (24.12.2026) kullanıldı" in sent[0]
    assert errors(caplog) == []
    fresh = read_csv(slo.FRESHNESS_FILE)[-1]
    assert (fresh["date"], fresh["have"], fresh["total"], fresh["xu100"]) == (DAY.isoformat(), "117", "117", "0")
    logged = Counter((r["source"], r["data_date"]) for r in read_csv(tmp_path / "signal_log.csv"))
    assert logged[("daily", DAY.isoformat())] == len(UNIVERSE)
    assert logged[("eleme", DAY.isoformat())] == 100
    assert [r["date"] for r in read_csv(tmp_path / "equity.csv")] == [DAY.isoformat()]

    sent = daily_run(NEXT, NEXT, when(NEXT, 18, 30))

    last = runs.read_runs()[-1]
    assert (last.status, last.data_day) == ("sent", NEXT.isoformat())
    assert "28.12.2026 kapanışı" in sent[0] and "XU100 eksik" not in sent[0]
    assert errors(caplog) == []
    assert read_csv(slo.FRESHNESS_FILE)[-1]["xu100"] == "1"


def test_yahoo_xu100_icin_yeni_satir_vermeyince_guncelleme_basarisiz_sayilmaz(monkeypatch):
    """Yahoo XU100'e 24.12'ye kadar veri verir: store.update 'incremental' der, 'failed' ya da 'empty' değil. Bu yüzden
    Ö56'nın 'Yahoo yok' yolu (10 dakika bekleyip yeniden deneme, ikinci kaynak mesajı) açılmaz; gün K-129 ile 25.12."""

    from core.market import provider as provider_module
    from tests.helpers import FakeProvider

    fake = FakeProvider()
    monkeypatch.setattr(provider_module, "_provider", fake)
    symbols = [BENCHMARK, *UNIVERSE[:3]]
    market(BEFORE, BEFORE)
    for s in UNIVERSE[:3]:
        fake.overrides[s] = FRAMES[s].loc[:str(DAY)]
    fake.overrides[BENCHMARK] = XU100.loc[:str(BEFORE)]

    status = daily.update_prices(symbols, sleep=lambda seconds: pytest.fail("ağ beklemesine girmemeli"))

    assert set(status.values()) == {"incremental"}
    assert (store.last_date(BENCHMARK), store.last_date(UNIVERSE[0])) == (BEFORE, DAY)


# ---------------------------------------------------------------------------------------------------------------
# signal_track_job (hourly, during the session)
# ---------------------------------------------------------------------------------------------------------------


def test_saatlik_sinyal_takibi_25_12_xu100_okumaz(tmp_path, monkeypatch, caplog):
    """K-65 saatlik takip yalnız açık sinyallerin hisselerinin saatlik mumlarını ister; XU100 eksikliği bu işi etkilemez."""

    from core.signals import live
    from core.signals import store as book

    path = tmp_path / "signals.db"
    monkeypatch.setattr(live, "SIGNALS_DB", path)
    conn = book.connect(path)
    try:
        book.add(conn, BEFORE, STOCK, 10.0)
    finally:
        conn.close()
    asked = []
    monkeypatch.setattr("core.market.hourly.load_hourly",
                        lambda tickers, **kw: asked.append(list(tickers)) or SimpleNamespace(frames={}))
    sent: list[str] = []
    caplog.set_level(logging.INFO)

    with at(when(DAY, 11, 5)):
        asyncio.run(scheduler.signal_track_job(context(sent)))

    assert asked == [[STOCK]]
    assert sent == [] and errors(caplog) == []


# ---------------------------------------------------------------------------------------------------------------
# report_watch_job (20:00) and the health checks it calls
# ---------------------------------------------------------------------------------------------------------------


@pytest.fixture
def watch(tmp_path, monkeypatch):
    monkeypatch.setattr("core.config.paths.LOG_DIR", tmp_path / "logs")  # the alert state file

    def run(day: date) -> list[str]:
        runs.record_run(when(day, 18, 30), "sent", day)
        sent: list[str] = []
        with at(when(day, 20)):
            asyncio.run(scheduler.report_watch_job(context(sent, scheduler.WATCH_JOB)))
        return sent

    return run


def _alert(sent: list[str], name: str) -> str | None:
    return next((t for t in sent if f"· {name} ·" in t), None)


KNOWN = "XU100 25.12 mumu yok (K-129, bilinen; hisselerin en az %98'inde var)"


def test_20_kontrolu_25_12_yalniz_fiyat_uyarisi_gonderir_k129_boslugu_bilinen(watch, caplog):
    """25.12 20:00: 'Fiyat verisi' UYARI'sı gider (XU100 1 seans geride; etkisi ve yapılacağı yanlış yönlendirir:
    hisseler güncel, sorun internet değil). S110 X1: XU100'ün K-129 boşluğu 'Veri kalitesi'nde bilinen bir bilgidir,
    uyarı değildir; 'Veri kalitesi' gönderilmez. ERROR yok. 28.12 20:00: 'Fiyat verisi' düzelir, 'Veri kalitesi' yine
    yalnız bilgi. 7226f5a'da iki akşam da 'Veri kalitesi' UYARI'sı gidiyordu."""

    caplog.set_level(logging.INFO)
    market(DAY, BEFORE)
    sent = watch(DAY)
    with at(when(DAY, 20)):
        check = health.data_quality_check(when(DAY, 20))

    price = _alert(sent, "Fiyat verisi")
    assert "XU100 son kapanış 24.12.2026; 1 seans geride" in price
    assert "Etkisi: rapor ve uyarılar eski fiyatlarla hesaplanır" in price
    assert "Yapılacak: internet bağlantısı; ertesi gün kendiliğinden düzelir" in price
    assert _alert(sent, "Veri kalitesi") is None
    assert check.state == health.INFO and KNOWN in check.text
    assert errors(caplog) == []

    market(NEXT, NEXT)
    sent = watch(NEXT)

    assert _alert(sent, "Fiyat verisi") is None and _alert(sent, "Veri kalitesi") is None
    assert errors(caplog) == []


def test_veri_kalitesi_k129_boslugunu_30_seans_bilgi_olarak_yazar_uyari_gondermez(tmp_path):
    """'Veri kalitesi' son 30 seansa bakar; XU100'ün 25.12 boşluğu 05.02.2027 akşamına kadar pencerededir.
    S110 X1: hisselerin en az %98'inde 25.12 mumu var, gün bilinen K-129 günüdür: durum BİLGİ, uyarı gitmez.
    08.02.2027'de pencereden çıkar. 7226f5a'da UYARI'ydı ve 25.12–04.02 arasında 13 kez gönderiliyordu."""

    from core.market import quality

    market(date(2027, 2, 8), date(2027, 2, 8))
    assert quality.recent_sessions(date(2027, 2, 5))[0] == DAY
    assert quality.recent_sessions(date(2027, 2, 8))[0] == NEXT

    with at(when(date(2027, 2, 5), 20)):
        inside = health.data_quality_check(when(date(2027, 2, 5), 20))
    with at(when(date(2027, 2, 8), 20)):
        after = health.data_quality_check(when(date(2027, 2, 8), 20))

    assert inside.state == health.INFO and KNOWN in inside.text
    assert scheduler.due_alerts([inside], when(date(2027, 2, 5), 20), tmp_path / "alerts_sent.json") == []
    assert "XU100" not in after.text


def _quality_alerts_on_29_12(watch, xu_has_day: bool) -> list[str]:
    """28.12 akşamı kontrol bir kez çalışır; 29.12'de bir hissede yeni, gerçek bir veri sorunu (sıfır kapanış) çıkar."""

    market(NEXT, NEXT, xu_has_day=xu_has_day)
    watch(NEXT)
    market(date(2026, 12, 29), date(2026, 12, 29), xu_has_day=xu_has_day)
    with store._connect() as conn:
        conn.execute("UPDATE prices SET open = 0, high = 0, low = 0, close = 0 WHERE symbol = ? AND date = ?",
                     (STOCK, "2026-12-29"))
    return watch(date(2026, 12, 29))


def test_xu100_tamken_yeni_veri_sorunu_ayni_aksam_bildirilir(watch):
    """Karşılaştırma: XU100'de 25.12 varken 29.12'deki yeni sorun 29.12 20:00'de bildirilir."""

    quality = _alert(_quality_alerts_on_29_12(watch, xu_has_day=True), "Veri kalitesi")
    assert quality is not None and STOCK.removesuffix(".IS") in quality


def test_xu100_boslugu_varken_yeni_veri_sorunu_ayni_aksam_bildirilir(watch):
    """S110 X1: 29.12'de çıkan yeni, gerçek bir veri sorunu (sıfır kapanış) XU100'ün 25.12 boşluğu pencerede olsa da
    29.12 20:00'de bildirilir; bilinen K-129 boşluğu uyarı anahtarını tutmaz. 7226f5a'da 28.12'de gönderilen
    'Veri kalitesi|⚠️' anahtarı yeni sorunu 31.12'ye kadar susturuyordu."""

    quality = _alert(_quality_alerts_on_29_12(watch, xu_has_day=False), "Veri kalitesi")
    assert quality is not None and STOCK.removesuffix(".IS") in quality


# ---------------------------------------------------------------------------------------------------------------
# prediction_ledger_job (19:15): the prediction ledger (K-110/K-112) and the filter record's 20-session results
# ---------------------------------------------------------------------------------------------------------------


@pytest.fixture
def ledger(tmp_path, monkeypatch):
    """Geçici tahmin defteri: bir hisse satırı ve bir XU100 satırı, ikisi de 18.12'de yazılmış, son tarih 25.12,
    hedef hiç gelmez. baaaf21'in docs/TAHMIN_DEFTERI.csv'sinde bu aralıkta otomatik satır yok; risk yeni satırdadır."""

    from core.research import tahmin_defteri as td

    def row(**values):
        out = dict.fromkeys(td.COLUMNS, "")
        out.update(tarih="2026-12-18", kayit_turu="tahmin", kaynak="s110", yon="yukari", tetik_turu="hemen",
                   son_tarih=DAY.isoformat(), isaretleme="otomatik", cozum_kurali="K-110", **values)
        return out

    path, results = tmp_path / "TAHMIN_DEFTERI.csv", tmp_path / "tahmin_sonuclari.csv"
    td.write([row(id="T-S110-1", varlik=STOCK.removesuffix(".IS"), sembol=STOCK, hedef_seviye="1000000"),
              row(id="T-S110-2", varlik="XU100", sembol=BENCHMARK, hedef_seviye="100000000")], path)
    monkeypatch.setattr(td, "LEDGER", path)
    monkeypatch.setattr(td, "RESULTS", results)
    return results


def _ledger_job(day: date) -> list[str]:
    sent: list[str] = []
    with at(when(day, 19, 15)):
        asyncio.run(scheduler.prediction_ledger_job(context(sent)))
    return sent


def test_tahmin_defteri_isi_25_12_ve_28_12_coker_degil_error_yazmaz(ledger, caplog):
    """25.12 19:15: son tarihi gelmeyen satır işaretlenmez. 28.12 19:15: iki satır da işaretlenir ve mesaj gider."""

    caplog.set_level(logging.INFO)
    market(DAY, BEFORE)
    assert _ledger_job(DAY) == []
    market(NEXT, NEXT)
    sent = _ledger_job(NEXT)

    assert len(sent) == 1 and "T-S110-1" in sent[0] and "T-S110-2" in sent[0]
    assert errors(caplog) == []


@pytest.mark.xfail(**XFAIL, reason="S110: son tarihi 25.12 olan satırın XU100'e göre getirisi XU100'ün 24.12 kapanışıyla "
                                   "sessizce hesaplanır")
def test_tahmin_defteri_xu100_goreli_getiriyi_24_12_kapanisiyla_doldurmaz(ledger):
    """Modülün kendi kuralı: eksik veri alanı boş bırakır. Güvenli beklenti: XU100'ün 25.12 kapanışı yokken
    getiri_xu100_goreli boş. Bugün: 24.12 kapanışı 25.12'ninmiş gibi kullanılır."""

    market(NEXT, NEXT)
    _ledger_job(NEXT)
    row = {r["id"]: r for r in read_csv(ledger)}["T-S110-1"]
    tl = close(STOCK, DAY) / close(STOCK, date(2026, 12, 18)) - 1
    stale = tl - (close(BENCHMARK, BEFORE) / close(BENCHMARK, date(2026, 12, 18)) - 1)
    assert row["getiri_xu100_goreli"] == "", f"24.12 kapanışıyla hesaplanmış: {stale:.4f}"


@pytest.mark.xfail(**XFAIL, reason="S110: XU100 satırı son tarih 25.12'nin kapanışı hiç gelmeden 24.12 kapanışına göre "
                                   "sonuçlanır ve sonuç tarihi 25.12 yazılır")
def test_tahmin_defteri_xu100_satiri_son_gun_kapanisi_olmadan_sonuclanmaz(ledger):
    """K-110: pencere tarih < kapanış ≤ son_tarih. XU100'de 25.12 hiç yokken güvenli beklenti: satır bekler ya da
    'olculemez' olur. Bugün: 28.12'de 'tutmadi, 2026-12-25' yazılır."""

    market(NEXT, NEXT)
    _ledger_job(NEXT)
    row = {r["id"]: r for r in read_csv(ledger)}.get("T-S110-2")
    assert row is None or row["sonuc"] == "olculemez", row


@pytest.fixture
def filter_record(ledger):
    from core.screen import filtre_kayitlari as fk

    def add(written: date, ref: date) -> None:
        fk.append_records([fk.Record(STOCK.removesuffix(".IS"), ["s110"], ref, close(STOCK, ref))], written)

    return add


def test_filtre_sonucu_20_seansi_takvime_gore_sayar(filter_record):
    """S110 X4: 01.12 referanslı kaydın 20. seansı takvime göre 29.12'dir. Sonuç 29.12 akşamı, bitiş 29.12; XU100'e
    göre getiri aynı iki günle (01.12 → 29.12). 7226f5a'da: XU100 günleriyle sayıldığı için 30.12 (21 seans)."""

    from core.screen import filtre_kayitlari as fk

    filter_record(date(2026, 12, 2), date(2026, 12, 1))
    for day in (date(2026, 12, 29), date(2026, 12, 30)):
        market(day, day)
        _ledger_job(day)

    (row,) = read_csv(fk.RESULTS)
    assert (row["bitis_tarihi"], row["isaretlendi"], row["not"]) == ("2026-12-29", "2026-12-29", "")
    nominal = close(STOCK, date(2026, 12, 29)) / close(STOCK, date(2026, 12, 1)) - 1
    xu100 = close(BENCHMARK, date(2026, 12, 29)) / close(BENCHMARK, date(2026, 12, 1)) - 1
    assert float(row["xu100_goreli_yuzde"]) == pytest.approx(100 * (nominal - xu100), abs=1e-3)


def test_filtre_kaydi_bitisi_25_12_olunca_xu100_sonucu_beklemede_kalir(filter_record):
    """S110 X4/X5: 27.11 referanslı kaydın 20. seansı 25.12'dir. 25.12 akşamı sonuç yazılır (nominal hisse kapanışıyla);
    XU100'ün 25.12 kapanışı olmadığından XU100'e göre sonuç boş kalmaz, beklemede kalır ve 'not' nedenini söyler.
    7226f5a'da: 25.12 akşamı satır yok (XU100 günleriyle bitiş 28.12)."""

    from core.screen import filtre_kayitlari as fk

    filter_record(date(2026, 11, 30), date(2026, 11, 27))
    market(DAY, BEFORE)
    _ledger_job(DAY)

    (row,) = read_csv(fk.RESULTS)
    assert (row["bitis_tarihi"], row["xu100_goreli_yuzde"]) == ("2026-12-25", "")
    assert row["nominal_yuzde"] and row["not"] == "beklemede: XU100 25.12.2026 kapanışı yok"


def test_filtre_kaydi_referans_25_12_xu100_sonucu_beklemede_kalir_veri_gelince_tamamlanir(filter_record):
    """S110 X5: referansı 25.12 olan kayıt (28.12 sabahı yazılır) 25.01.2027'de sonuçlanır. XU100'e göre sonuç kalıcı boş
    kalmaz: 'beklemede: XU100 25.12.2026 kapanışı yok' yazılır, sonraki akşamlarda tekrar yazılmaz. XU100'ün 25.12
    mumu bir gün gelirse ertesi akşam tamamlanmış satır eklenir (ekleme-yalnız dosya; kayıt başına son satır geçerli).
    7226f5a'da: 'not' boştu ve satır kalıcıydı."""

    from core.screen import filtre_kayitlari as fk

    filter_record(NEXT, DAY)
    market(date(2027, 1, 25), date(2027, 1, 25))
    _ledger_job(date(2027, 1, 25))
    market(date(2027, 1, 26), date(2027, 1, 26))
    _ledger_job(date(2027, 1, 26))

    (row,) = read_csv(fk.RESULTS)
    assert row["bitis_tarihi"] == "2027-01-25" and row["nominal_yuzde"] and row["xu100_goreli_yuzde"] == ""
    assert row["not"] == "beklemede: XU100 25.12.2026 kapanışı yok"

    market(date(2027, 1, 27), date(2027, 1, 27), xu_has_day=True)  # the 25.12 candle arrives after all
    _ledger_job(date(2027, 1, 27))

    first, done = read_csv(fk.RESULTS)
    assert first == row and (done["bitis_tarihi"], done["isaretlendi"], done["not"]) == ("2027-01-25", "2027-01-27", "")
    nominal = close(STOCK, date(2027, 1, 25)) / close(STOCK, DAY) - 1
    xu100 = close(BENCHMARK, date(2027, 1, 25)) / close(BENCHMARK, DAY) - 1
    assert float(done["xu100_goreli_yuzde"]) == pytest.approx(100 * (nominal - xu100), abs=1e-3)

    market(date(2027, 2, 9), date(2027, 2, 9), xu_has_day=True)  # GRACE is over: a completed record stays as it is
    _ledger_job(date(2027, 2, 9))
    assert read_csv(fk.RESULTS) == [first, done]


def test_filtre_kaydi_referans_25_12_grace_bitince_k129_dolgusuyla_kesinlesir(filter_record):
    """S110 X4/X5 eki: XU100'ün 25.12 kapanışı hiç gelmez (Yahoo son üç yılın 25 Aralık'ını sonradan doldurmadı).
    GRACE (20. seanstan sonra fiyat veritabanında 10 XU100 seansı) bitene kadar kayıt beklemede kalır; bitince K-129
    dolgusuyla (XU100'ün önceki kapanışı) son satır yazılır ve kayıt kesinleşir: 'K-129 dolgusu: XU100 25.12 kapanışı
    yok, 24.12 kapanışı kullanıldı'. Sonra yeni satır yazılmaz. cfb8c03'te kayıt sonsuza dek beklemede kalırdı."""

    from core.screen import filtre_kayitlari as fk

    filter_record(NEXT, DAY)
    for day in (date(2027, 1, 25), date(2027, 2, 5)):  # the 20th session, then the 9th XU100 session after it
        market(day, day)
        _ledger_job(day)
    (waiting,) = read_csv(fk.RESULTS)
    assert waiting["not"] == "beklemede: XU100 25.12.2026 kapanışı yok"

    for day in (date(2027, 2, 8), date(2027, 2, 9)):  # 08.02: the 10th XU100 session after the 20th, GRACE is over
        market(day, day)
        _ledger_job(day)

    rows = read_csv(fk.RESULTS)
    assert len(rows) == 2, rows
    first, final = rows
    assert first == waiting and (final["bitis_tarihi"], final["isaretlendi"]) == ("2027-01-25", "2027-02-08")
    assert final["not"] == "K-129 dolgusu: XU100 25.12 kapanışı yok, 24.12 kapanışı kullanıldı"
    nominal = close(STOCK, date(2027, 1, 25)) / close(STOCK, DAY) - 1
    xu100 = close(BENCHMARK, date(2027, 1, 25)) / close(BENCHMARK, BEFORE) - 1
    assert float(final["xu100_goreli_yuzde"]) == pytest.approx(100 * (nominal - xu100), abs=1e-3)


def test_filtre_kaydi_bitisi_25_12_grace_bitince_k129_dolgusuyla_kesinlesir(filter_record):
    """Aynı kural, 20. seansı 25.12 olan kayıtta (referans 27.11): 08.01.2027'ye kadar beklemede; 11.01.2027'de (25.12'den
    sonraki 10. XU100 seansı) K-129 dolgusuyla kesinleşir; 12.01'de yeni satır yok."""

    from core.screen import filtre_kayitlari as fk

    filter_record(date(2026, 11, 30), date(2026, 11, 27))
    market(DAY, BEFORE)
    _ledger_job(DAY)
    market(date(2027, 1, 8), date(2027, 1, 8))
    _ledger_job(date(2027, 1, 8))
    (waiting,) = read_csv(fk.RESULTS)
    assert waiting["not"] == "beklemede: XU100 25.12.2026 kapanışı yok"

    for day in (date(2027, 1, 11), date(2027, 1, 12)):
        market(day, day)
        _ledger_job(day)

    rows = read_csv(fk.RESULTS)
    assert len(rows) == 2, rows
    first, final = rows
    assert first == waiting and (final["bitis_tarihi"], final["isaretlendi"]) == ("2026-12-25", "2027-01-11")
    assert final["not"] == "K-129 dolgusu: XU100 25.12 kapanışı yok, 24.12 kapanışı kullanıldı"
    nominal = close(STOCK, DAY) / close(STOCK, date(2026, 11, 27)) - 1
    xu100 = close(BENCHMARK, BEFORE) / close(BENCHMARK, date(2026, 11, 27)) - 1
    assert float(final["xu100_goreli_yuzde"]) == pytest.approx(100 * (nominal - xu100), abs=1e-3)


# ---------------------------------------------------------------------------------------------------------------
# otonom_summary_job (21:00) and the weekly SLO series (Saturday)
# ---------------------------------------------------------------------------------------------------------------


WEEK_OF_25 = (date(2026, 12, 21), date(2026, 12, 22), date(2026, 12, 23), BEFORE, DAY)
WEEK_OF_31 = (NEXT, date(2026, 12, 29), date(2026, 12, 30), date(2026, 12, 31))
SATURDAY, NEXT_SATURDAY = date(2026, 12, 26), date(2027, 1, 2)


def _freshness_rows(path, days, missing=(DAY,), have: int = 117) -> None:
    """The rows the 18:30 runs write (daily._record_freshness; xu100=0 is written as it is): XU100 fresh except on
    the `missing` days, when `have` of the 117 universe stocks are fresh (all of them on the other days)."""

    for day in days:
        slo.record_freshness(day, have if day in missing else 117, 117, day not in missing, path=path,
                             now=when(day, 18, 32))


def test_otonom_ozeti_25_12_veri_tazeligi_k129_ile_hedefte_error_yok(tmp_path, monkeypatch, caplog):
    """21:00 özeti 'Veri tazeliği' SLO'sunu ✅ yazar: K-129 EK ile 25.12 paydadan çıkar (117/117 hisse taze, XU100
    mumu yok). b6fc480'de (baaaf21 kodu) burada ⚠️ vardı. S4 kontrolü (s4_decision.run) çöker değil. ERROR yok."""

    from core import otonom
    from core.reports import s4_decision

    caplog.set_level(logging.INFO)
    market(DAY, BEFORE)
    _freshness_rows(slo.FRESHNESS_FILE, WEEK_OF_25)
    monkeypatch.setattr(otonom, "branches_line", lambda: "✅ Dallar: test")  # git, not XU100
    for name in ("DECISION_FILE", "NOTICE_FILE", "PENDING_FILE"):
        monkeypatch.setattr(s4_decision, name, tmp_path / f"{name}.json")
    monkeypatch.setattr(s4_decision, "DRAFT_DIR", tmp_path / "taslak")
    sent: list[str] = []

    with at(when(DAY, 21)):
        asyncio.run(scheduler.otonom_summary_job(context(sent)))

    assert len(sent) == 1 and "✅ Veri tazeliği" in sent[0]
    assert errors(caplog) == []


def _s2_streak(tmp_path, measured: dict) -> int:
    """S2 'SLO'lar art arda 4 hafta hedefte' (weekly_series): 05.12, 12.12 ve 19.12 hedefte, sonra verilen cumartesi
    ölçümleri. Diğer altı SLO hedefte varsayılır; yalnız Veri tazeliği gerçek kayıttan ölçülür."""

    from core.reports import weekly_series as ws

    beats, series = tmp_path / "heartbeats.csv", tmp_path / "seri.csv"
    beats.write_text("at,pid\n2026-11-01T00:00:00+03:00,1\n", encoding="utf-8")
    others = [slo.SloResult(n, health.OK, 1.0, "") for n in slo.TARGETS if n != "Veri tazeliği"]
    for saturday in (date(2026, 12, 5), date(2026, 12, 12), date(2026, 12, 19)):
        ws.record(when(saturday, 21), [*others, slo.SloResult("Veri tazeliği", health.OK, 1.0, "")], beats, series)
    for saturday, result in measured.items():
        ws.record(when(saturday, 21), [*others, result], beats, series)
    return ws.slo_streak(ws.read(series))


def test_k129ek_25_12_paydadan_cikar_ve_26_12_s2_satiri_tutar(tmp_path):
    """K-129 EK (06.12.2026; ölçümden önce). 25.12 üç koşulu taşır: takvim seansı; 19:00'a kadar 117/117 taze;
    ölçüm anında XU100'ün 25.12 mumu fiyat veritabanında yok. Gün paydadan çıkar: 4/4 seans, %100, metinde
    '25.12 XU100 yok (K-129, sayılmadı)'. 26.12 cumartesi satırı tutar, S2 serisi 4/4.
    b6fc480'de (baaaf21 kodu): %80 (4/5), seri 0."""

    market(DAY, BEFORE)
    _freshness_rows(slo.FRESHNESS_FILE, WEEK_OF_25)

    result = slo.freshness(when(SATURDAY, 21), slo.FRESHNESS_FILE)

    assert (result.state, result.value) == (health.OK, 1.0)
    assert "4/4 seans" in result.text and "25.12 XU100 yok (K-129, sayılmadı)" in result.text
    assert _s2_streak(tmp_path, {SATURDAY: result}) == 4


def test_k129ek_dort_haftada_ikinci_gun_kacak_sayilir_ve_02_01_satiri_tutmaz(tmp_path):
    """Koruma: herhangi 4 haftada en çok bir seans paydadan çıkar. 31.12 de üç koşulu taşır ama 25.12'den sonraki
    4 hafta içinde: kaçak sayılır ('31.12 XU100 yok (K-129: 4 haftada ikinci gün, sayıldı)'). 02.01.2027 satırı
    tutmaz (3/4, %75); 26.12'de 4/4 olan seri 0'a döner. 25.12 yine paydadan çıkmış kalır."""

    market(date(2026, 12, 31), date(2026, 12, 31), xu_missing=(date(2026, 12, 31),))
    _freshness_rows(slo.FRESHNESS_FILE, (*WEEK_OF_25, *WEEK_OF_31), missing=(DAY, date(2026, 12, 31)))

    first = slo.freshness(when(SATURDAY, 21), slo.FRESHNESS_FILE)
    second = slo.freshness(when(NEXT_SATURDAY, 21), slo.FRESHNESS_FILE)

    assert (first.state, first.value) == (health.OK, 1.0)
    assert (second.state, second.value) == (health.WARN, 0.75)
    assert "31.12 XU100 yok (K-129: 4 haftada ikinci gün, sayıldı)" in second.text
    assert _s2_streak(tmp_path, {SATURDAY: first}) == 4
    assert _s2_streak(tmp_path, {SATURDAY: first, NEXT_SATURDAY: second}) == 0


def test_k129ek_xu100_sonradan_gelirse_gecikmedir_kacak_sayilir(tmp_path):
    """XU100'ün 25.12 mumu 19:00'dan sonra ama ölçümden önce geldiyse bu gecikmedir: gün kaçak sayılır (%80, K-129
    notu yok). Karşılaştırma: mum ölçüm anında hâlâ yoksa aynı gün paydadan çıkar."""

    _freshness_rows(slo.FRESHNESS_FILE, WEEK_OF_25)
    market(DAY, DAY, xu_has_day=True)

    late = slo.freshness(when(SATURDAY, 21), slo.FRESHNESS_FILE)
    with store._connect() as conn:
        conn.execute("DELETE FROM prices WHERE symbol = ? AND date = ?", (BENCHMARK, DAY.isoformat()))
    absent = slo.freshness(when(SATURDAY, 21), slo.FRESHNESS_FILE)

    assert (late.state, late.value) == (health.WARN, 0.8)
    assert "25.12 XU100 yok" in late.text and "K-129" not in late.text
    assert (absent.state, absent.value) == (health.OK, 1.0)


def test_k129ek_19a_kadar_evrenin_yuzde_98i_taze_degilse_kacak_sayilir(tmp_path):
    """19:00'a kadar evrenin %98'inden azı tazeyse (114/117 = %97,4) gün kaçaktır; 19:30'daki 117/117 satırı
    sayılmaz. Sınır: 115/117 (%98,3) yeterlidir ve gün paydadan çıkar. Eşik değişmedi."""

    market(DAY, BEFORE)
    low, enough = tmp_path / "az.csv", tmp_path / "yeter.csv"
    _freshness_rows(low, WEEK_OF_25, have=114)
    slo.record_freshness(DAY, 117, 117, False, path=low, now=when(DAY, 19, 30))
    _freshness_rows(enough, WEEK_OF_25, have=115)

    under = slo.freshness(when(SATURDAY, 21), low)
    over = slo.freshness(when(SATURDAY, 21), enough)

    assert (under.state, under.value) == (health.WARN, 0.8) and "K-129" not in under.text
    assert (over.state, over.value) == (health.OK, 1.0) and "25.12 XU100 yok (K-129, sayılmadı)" in over.text


def test_k129ek_fiyat_veritabani_okunamazsa_hicbir_gun_paydadan_cikmaz(tmp_path, monkeypatch):
    """XU100'ün yokluğu ölçüm anında kanıtlanamazsa (fiyat veritabanı okunamıyor) hiçbir gün dışarıda kalmaz:
    25.12 kaçak sayılır ve metin 'K-129 denetlenemedi (fiyat veritabanı okunamadı)' der (K-129 EK eki; cumartesi
    satırı için tests/test_k129ek_okunamadi.py). Karşılaştırma: okunabilince paydadan çıkar."""

    market(DAY, BEFORE)
    _freshness_rows(slo.FRESHNESS_FILE, WEEK_OF_25)
    readable = slo.freshness(when(SATURDAY, 21), slo.FRESHNESS_FILE)

    def unreadable(*args, **kwargs):
        raise OSError("market.db okunamadı")

    monkeypatch.setattr(store, "read", unreadable)
    blind = slo.freshness(when(SATURDAY, 21), slo.FRESHNESS_FILE)

    assert (readable.state, readable.value) == (health.OK, 1.0)
    assert (blind.state, blind.value) == (health.WARN, 0.8) and "(K-129, sayılmadı)" not in blind.text
    assert "K-129 denetlenemedi (fiyat veritabanı okunamadı)" in blind.text


# ---------------------------------------------------------------------------------------------------------------
# morning_screens_job (28.12 09:30) and the evening subscriptions (after the 25.12 report)
# ---------------------------------------------------------------------------------------------------------------


K129_NOTE = ("⚠️ XU100 eksik: 25.12.2026 mumu gelmedi; önceki kapanış (24.12.2026) kullanıldı, XU100 değişimi ve "
             "göreli güç buna göre.")  # /tara's line (core/screen/command.py), the same in every message


def test_sabah_tablosu_28_12_25_12_kapanisiyla_gelir_filtre_kaydi_25_12(caplog):
    """28.12 09:30: beklenen seans 25.12; K-129 dolgusuyla bütün hisseler taranır, tablo 'son kapanış 25.12.2026'.
    Filtre kayıtlarının referans günü 25.12. S110 X6: mesaj /tara'daki 'XU100 eksik' notunu taşır (7b98f4b'de yoktu).
    ERROR yok."""

    from core.screen import filtre_kayitlari as fk

    caplog.set_level(logging.INFO)
    market(DAY, BEFORE)
    subscribe("s110_hepsi", "kapanis>0 ele=hayir", when(NEXT, 8))
    sent: list[str] = []

    with at(when(NEXT, 9, 30)):
        asyncio.run(scheduler.morning_screens_job(context(sent)))

    text = "\n".join(sent)
    assert "son kapanış 25.12.2026 · 100 hisse" in text and "hazırlanamadı" not in text
    assert text.count(K129_NOTE) == 1
    records = read_csv(fk.RECORDS)
    assert len(records) == 100 and {r["referans_tarihi"] for r in records} == {DAY.isoformat()}
    assert errors(caplog) == []


def test_abonelik_25_12_aksami_hisseleri_25_12_ile_tarar(caplog):
    """Raporun ardından abonelik (daily._screen_subscriptions): 100 hisse 25.12 verisiyle listelenir. S110 X6: mesaj
    /tara'daki 'XU100 eksik' notunu taşır (7b98f4b'de yoktu)."""

    caplog.set_level(logging.INFO)
    market(DAY, BEFORE)
    subscribe("s110_hepsi", "kapanis>0 ele=hayir", when(DAY, 12))
    sent: list[str] = []

    with at(when(DAY, 18, 40)):
        daily._screen_subscriptions(DAY, sent.append)

    assert len(sent) == 1 and "veri 25.12.2026" in sent[0] and "İlk liste: 100 hisse" in sent[0]
    assert K129_NOTE in sent[0].splitlines()
    assert errors(caplog) == []


def test_abonelik_mesaji_xu100_dolgusunu_soyler():
    """S110 X6: ölçüt XU100'e göre (gg_20) ve XU100 doldurulmuşken abonelik mesajı /tara'daki notun aynısını taşır.
    7b98f4b'de not yoktu (K-129 uygulama notu: abonelik ve sabah mesajına eklenmemişti)."""

    market(DAY, BEFORE)
    subscribe("s110_gg", "gg_20>0 ele=hayir", when(DAY, 12))
    sent: list[str] = []
    with at(when(DAY, 18, 40)):
        daily._screen_subscriptions(DAY, sent.append)
    assert len(sent) == 1 and "veri 25.12.2026" in sent[0]
    assert K129_NOTE in sent[0].splitlines()


def test_dolgusuz_gunde_abonelik_ve_sabah_mesaji_degismez():
    """Koruma: XU100'ün de 25.12 mumu varsa dolgu yoktur. Abonelik mesajı, notsuz biçimlendiricinin
    (subscriptions._message, note="") verdiğiyle bayt bayt aynıdır; sabah mesajında not yoktur."""

    from core.screen import universe as scan_universe

    market(DAY, DAY, xu_has_day=True)
    subscribe("s110_hepsi", "kapanis>0 ele=hayir", when(DAY, 12))
    evening: list[str] = []
    with at(when(DAY, 18, 40)):
        daily._screen_subscriptions(DAY, evening.append)
        frames = {s: daily.adjusted_bars(s) for s in scan_universe.symbols("bist100", today=DAY)}
    expected = subscriptions._message("s110_hepsi", "kapanis>0 ele=hayir", DAY, sorted(frames), None, "", frames)
    morning: list[str] = []
    with at(when(NEXT, 9, 30)):
        asyncio.run(scheduler.morning_screens_job(context(morning)))

    assert evening == [expected]
    assert morning and not any("XU100 eksik" in text for text in morning)


# ---------------------------------------------------------------------------------------------------------------
# the regime filter (rejim=, K-51)
# ---------------------------------------------------------------------------------------------------------------


def _regime_input(monkeypatch, query: str, frames) -> tuple:
    """engine.run on 25.12 20:00; the last XU100 day each regime.labels call received."""

    from core.market import regime
    from core.screen import engine
    from core.screen.language import parse

    seen, real = [], regime.labels

    def spy(bench_close, frames, eligible):
        seen.append(bench_close.index[-1].date())
        return real(bench_close, frames, eligible)

    monkeypatch.setattr(regime, "labels", spy)
    with at(when(DAY, 20)):
        result = engine.run(parse(query), frames, daily.adjusted_bars(BENCHMARK), set(), actions=[])
    return result, seen


def test_rejim_bist100_taramasi_25_12_etiketini_doldurulmus_xu100_ile_hesaplar(monkeypatch):
    """evren=bist100: rejim 25.12 için hesaplanır (genişlik 25.12 kapanışlarıyla, trend ve oynaklık XU100'ün 24.12
    kapanışıyla; /tara cevabındaki K-129 notu bunu söyler)."""

    market(DAY, BEFORE)
    with at(when(DAY, 20)):
        frames = {s: daily.adjusted_bars(s) for s in screen_universe.symbols("bist100", today=DAY)}
    result, seen = _regime_input(monkeypatch, "kapanis>0 rejim=yukselis ele=hayir", frames)
    assert result.day == DAY and result.bench_note and seen == [DAY]


@pytest.mark.xfail(**XFAIL, reason="S110: bist100 dışı evrende (izleme, bist30) rejim= 25.12 taramasına 24.12'nin rejim "
                                   "etiketini uygular; today_label K-129 dolgusunu görmez")
def test_rejim_izleme_evreni_25_12_taramasinda_25_12_etiketini_kullanir(monkeypatch):
    """Güvenli beklenti: tarama günü 25.12 ise rejim etiketi de 25.12'nin. Bugün: regime.today_label XU100'ün son
    günü 24.12'nin etiketini (24.12 genişliğiyle) verir; mesajda bir not yok."""

    market(DAY, BEFORE)
    with at(when(DAY, 20)):
        frames = {s: daily.adjusted_bars(s) for s in UNIVERSE[:5]}
    result, seen = _regime_input(monkeypatch, "kapanis>0 rejim=yukselis evren=izleme ele=hayir", frames)
    assert result.day == DAY
    assert seen == [DAY], seen


# ---------------------------------------------------------------------------------------------------------------
# what writes and scores the S4 / forward records (core.reports.forward, s4_decision)
# ---------------------------------------------------------------------------------------------------------------


def test_s4_yolu_18_12_kaydini_5_seansta_dusurur_24_12_kaydini_kayik_olcer(tmp_path):
    """Yalnız sabitler (merkez 03.12: kayıtlı S4 yolu değişmez). forward_excess XU100'ü doldurmaz:
    - 18.12 kaydı: 5. seans 25.12; XU100'de 25.12 yok, sonuç hiç oluşmaz (gün S4 örnekleminden kalıcı düşer);
    - 24.12 kaydı: hisse 25.12 açılışından, XU100 28.12 açılışından ölçülür (bir seans kayık fark);
    - 21.12 ve 25.12 kayıtları hizalı. Aynı kural 20 ve 60 seansta da birer günü düşürür."""

    from core.signals_log import log_signal

    market(date(2026, 12, 31), date(2026, 12, 31))
    path = tmp_path / "s4.csv"
    for day in (date(2026, 12, 17), date(2026, 12, 18), date(2026, 12, 21), BEFORE, DAY):
        log_signal("daily", STOCK, 1.0, "Nötr", day, 1.0, path=path)
    with at(when(date(2026, 12, 31), 21)):
        scored = forward.score_log(path, horizons=(5,))

    excess = dict(zip(scored["day"], scored["excess"], strict=True))
    assert sorted(excess) == [date(2026, 12, 17), date(2026, 12, 21), BEFORE]
    shifted = (close(STOCK, date(2026, 12, 31)) / close(STOCK, DAY, "open") - 1
               - (close(BENCHMARK, date(2026, 12, 31)) / close(BENCHMARK, NEXT, "open") - 1))
    assert excess[BEFORE] == pytest.approx(shifted)


def test_cuma_satiri_sanal_hesabi_xu100un_24_12_kapanisiyla_karsilastirir(tmp_path, monkeypatch):
    """Cuma raporunun canlı ölçüm satırı (forward.weekly_line → paper_vs_market): hesap 25.12'ye kadar, XU100 24.12'ye
    kadar. Değer K-129 dolgusuyla aynıdır ve aynı rapordaki 'XU100 eksik' notu bunu söyler (güvenli)."""

    market(DAY, BEFORE)
    equity = tmp_path / "equity.csv"
    equity.write_text("date,account,value,cash,invested,positions\n2026-12-21,paper,100000,100000,0,0\n"
                      "2026-12-25,paper,101000,101000,0,0\n", encoding="utf-8")
    with at(when(DAY, 18, 40)):
        paper = forward.paper_vs_market(equity)
    assert paper.end == DAY
    assert paper.market == pytest.approx(close(BENCHMARK, BEFORE) / close(BENCHMARK, date(2026, 12, 21)) - 1)


# ---------------------------------------------------------------------------------------------------------------
# portfolio_health_job (Saturday 26.12 10:00) and the paper signal book
# ---------------------------------------------------------------------------------------------------------------


def _portfolio_health(tmp_path, monkeypatch, saturday: date, equity_days: list[date]) -> list[str]:
    from core.ledger.book import Entry
    from core.reports import portfolio_health

    class Today(date):
        @classmethod
        def today(cls):
            return saturday

    equity = tmp_path / "equity.csv"
    with open(equity, "w", encoding="utf-8", newline="") as fh:
        fh.write("date,account,value,cash,invested,positions\n")
        for i, day in enumerate(equity_days):
            fh.write(f"{day.isoformat()},paper,{100000 + 100 * i},90000,{10000 + 100 * i},1\n")
    monkeypatch.setattr(portfolio_health, "date", Today)
    monkeypatch.setattr("core.config.paths.EQUITY_LOG_FILE", equity)
    entries = [Entry(date(2026, 11, 25), "paper", STOCK, "buy", 100, 100.0, 0.0)]
    sent: list[str] = []
    with mock.patch("core.ledger.book.load_ledger", return_value=entries), at(when(saturday, 10)):
        asyncio.run(scheduler.portfolio_health_job(context(sent)))
    return sent


def _sessions_between(first: date, last: date) -> list[date]:
    return [d for d in pd.date_range(first, last).date if is_session_day(d)]


def test_portfoy_sagligi_26_12_bist100u_sessizce_24_12de_bitirmez(tmp_path, monkeypatch):
    """S110 X8: 'Son 4 hafta (27.11.2026 – 25.12.2026)' hesabı 25.12'ye kadar; BIST 100 XU100'ün 24.12 kapanışıyla
    ölçülür (K-129 günü). Rapor bunu not düşer: 'XU100 eksik: 25.12.2026 mumu yok; BIST 100 karşılaştırması
    24.12.2026 kapanışıyla'. 7226f5a'da not yoktu."""

    market(DAY, BEFORE)
    sent = _portfolio_health(tmp_path, monkeypatch, date(2026, 12, 26), _sessions_between(date(2026, 11, 27), DAY))
    lines = sent[0].splitlines()
    (at_line,) = [i for i, x in enumerate(lines) if "Son 4 hafta" in x]
    assert "27.11.2026 – 25.12.2026" in lines[at_line]
    assert "XU100 eksik: 25.12.2026 mumu yok; BIST 100 karşılaştırması 24.12.2026 kapanışıyla" in lines[at_line + 1]


def test_portfoy_sagligi_02_01_kendiliginden_hizalanir(tmp_path, monkeypatch, caplog):
    """Ertesi cumartesi (02.01.2027) dönem 31.12'de biter ve XU100'ün 31.12 mumu var: karşılaştırma hizalı. ERROR yok."""

    caplog.set_level(logging.INFO)
    market(date(2026, 12, 31), date(2026, 12, 31))
    days = _sessions_between(date(2026, 12, 4), date(2026, 12, 31))
    sent = _portfolio_health(tmp_path, monkeypatch, date(2027, 1, 2), days)
    (line,) = [x for x in sent[0].splitlines() if "Son 4 hafta" in x]
    bench = close(BENCHMARK, date(2026, 12, 31)) / close(BENCHMARK, date(2026, 12, 4)) - 1
    assert "04.12.2026 – 31.12.2026" in line and f"BIST 100 {daily.pct(bench)}," in line
    assert "XU100 eksik" not in sent[0]
    assert errors(caplog) == []


def test_sinyal_defteri_25_12_giris_islemi_bist100_karsilastirmasini_kalici_kapatir(tmp_path):
    """K-70: kapanan sanal sinyallerin BIST 100 karşılaştırması işlemin kendi giriş ve çıkış günleriyle yapılır.
    Girişi 25.12 olan işlemde XU100 açılışı hiç olmayacağından karşılaştırma bütün defter için kalıcı kapanır;
    metin bunu söyler ('karşılaştırması yok (1/2 işlemde endeks verisi)'). Görünür, sessiz değil; düzelmez."""

    from core.signals import store as book

    market(date(2026, 12, 31), date(2026, 12, 31))
    conn = book.connect(tmp_path / "signals.db")
    try:
        trades = ((date(2026, 12, 18), UNIVERSE[1], "2026-12-21", "2026-12-23"), (BEFORE, STOCK, "2026-12-25", "2026-12-30"))
        for created, symbol, entry, exit_ in trades:
            sid = book.add(conn, created, symbol, 10.0)
            with conn:
                conn.execute("UPDATE signals SET status = 'hedef', entry_date = ?, entry_price = 10, exit_date = ?, "
                             "exit_price = 10.5, r = 0.05 WHERE id = ?", (entry, exit_, sid))
        with at(when(date(2026, 12, 31), 20)):
            result = book.performance(conn, daily.raw_bars)
    finally:
        conn.close()

    assert (result.closed, result.compared, result.bench_mean) == (2, 1, None)
    assert "BIST 100 karşılaştırması yok (1/2 işlemde endeks verisi)" in book.performance_text(result)
