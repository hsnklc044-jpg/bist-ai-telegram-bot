"""
K-129 EK eki (06.12.2026; merkez, K-118; ölçümden önce): fiyat veritabanı okunamazsa K-129 kuralı sessizce kapanmaz.

- Veri tazeliği metni "K-129 denetlenemedi (fiyat veritabanı okunamadı)" der.
- Cumartesi satırı bu notla yazılırsa S2 serisi o satırla ne ilerler ne sıfırlanır: satır beklemededir.
- Ölçüm aynı gün, veritabanı yeniden okununca bir kez tekrarlanır (bot/scheduler.py weekly_series_repeat_job); seri
  ancak tekrar satırıyla güncellenir.
- Veritabanı okunabiliyorsa davranış 7226f5a'daki gibidir.

Veri sentetiktir; ağ ve gerçek Telegram yok. S110 X düzeltmelerinden bağımsızdır (21.12 K-129 EK paketi).
"""

from __future__ import annotations

import asyncio
from datetime import date, datetime
from functools import partial
from types import SimpleNamespace
from unittest import mock

import pytest

from bot import scheduler
from core.market import store
from core.market.calendar import ISTANBUL
from core.market.universe import BENCHMARK
from core.reports import health, slo
from core.reports import weekly_series as ws

DAY, SATURDAY = date(2026, 12, 25), date(2026, 12, 26)
WEEK = (date(2026, 12, 21), date(2026, 12, 22), date(2026, 12, 23), date(2026, 12, 24), DAY)
EARLIER = (date(2026, 12, 5), date(2026, 12, 12), date(2026, 12, 19))
NOTE = "K-129 denetlenemedi (fiyat veritabanı okunamadı)"


def at(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=ISTANBUL)


def ok(name: str) -> slo.SloResult:
    return slo.SloResult(name, health.OK, 1.0, "")


def k129_week(missing=(DAY,)) -> None:
    """The 18:30 records of 21–25.12 (117/117 stocks fresh, XU100 missing on `missing`) and XU100 in the price
    store without 25.12."""

    for day in WEEK:
        slo.record_freshness(day, 117, 117, day not in missing, now=at(day, 18, 32))
    with store._connect() as conn:
        conn.executemany("INSERT OR REPLACE INTO prices VALUES (?, ?, 1, 1, 1, 1, 0)",
                         [(BENCHMARK, d.isoformat()) for d in WEEK if d != DAY])


@pytest.fixture
def unreadable(monkeypatch):
    """The price store cannot be read (a lock); the returned function makes it readable again."""

    real = store.read

    def locked(*args, **kwargs):
        raise OSError("database is locked")

    monkeypatch.setattr(store, "read", locked)
    return lambda: monkeypatch.setattr(store, "read", real)


def test_okunamayinca_metin_k129_denetlenemedi_der_okununca_eski_davranis(unreadable):
    """Veritabanı okunamazken 25.12 kaçak sayılır (%80) ama metin bunu söyler: 'K-129 denetlenemedi (fiyat veritabanı
    okunamadı)'. Okunabilince 7226f5a'daki gibi: 25.12 paydadan çıkar (%100, '(K-129, sayılmadı)'), not yok."""

    k129_week()

    blind = slo.freshness(at(SATURDAY, 21), slo.FRESHNESS_FILE)
    unreadable()
    seen = slo.freshness(at(SATURDAY, 21), slo.FRESHNESS_FILE)

    assert (blind.state, blind.value) == (health.WARN, 0.8)
    assert "25.12 XU100 yok" in blind.text and NOTE in blind.text and "sayılmadı" not in blind.text
    assert (seen.state, seen.value) == (health.OK, 1.0)
    assert "25.12 XU100 yok (K-129, sayılmadı)" in seen.text and NOTE not in seen.text


def test_okunamasa_da_k129_adayi_yoksa_not_yazilmaz(unreadable):
    """Pencerede XU100'ü eksik gün yoksa K-129'un denetlenecek bir şeyi yoktur: not yok, sonuç aynı."""

    k129_week(missing=())

    result = slo.freshness(at(SATURDAY, 21), slo.FRESHNESS_FILE)

    assert (result.state, result.value) == (health.OK, 1.0) and NOTE not in result.text


def _series(tmp_path):
    beats, path = tmp_path / "heartbeats.csv", tmp_path / "seri.csv"
    beats.write_text("at,pid\n2026-11-01T00:00:00+03:00,1\n", encoding="utf-8")
    for saturday in EARLIER:
        ws.record(at(saturday, 21), [ok(n) for n in slo.TARGETS], beats, path)
    return beats, path


def test_notlu_cumartesi_satiri_seriyi_ne_ilerletir_ne_sifirlar(tmp_path, unreadable):
    """26.12 satırı notla yazılırsa beklemededir: seri 3/4'te kalır (ne 4 ne 0) ve özet bunu söyler."""

    k129_week()
    beats, path = _series(tmp_path)
    others = [ok(n) for n in slo.TARGETS if n != "Veri tazeliği"]

    row = ws.record(at(SATURDAY, 21), [*others, slo.freshness(at(SATURDAY, 21), slo.FRESHNESS_FILE)], beats, path)
    rows = ws.read(path)

    assert row.get("not_k129") == NOTE and row["Veri tazeliği"] == health.WARN
    assert ws.slo_streak(rows) == 3
    assert any(line.startswith("⏳ 2026-12-26") and NOTE in line for line in ws.summary_lines(rows))


@pytest.fixture
def saturday(tmp_path, monkeypatch):
    """The Saturday 21:00 job with the test's series files; the other six SLOs on target, Veri tazeliği measured."""

    from core import otonom
    from core.reports import s4_decision

    k129_week()
    beats, path = _series(tmp_path)
    read = ws.read
    monkeypatch.setattr(ws, "record", partial(ws.record, beats=beats, path=path))
    monkeypatch.setattr(ws, "read", lambda where=path: read(where))  # record() calls read(path) itself
    monkeypatch.setattr(ws, "backfill", lambda *args, **kwargs: [])
    monkeypatch.setattr(slo, "measure", lambda now, folder=None: [
        slo.freshness(now, slo.FRESHNESS_FILE) if n == "Veri tazeliği" else ok(n) for n in slo.TARGETS])
    monkeypatch.setattr(otonom, "build_summary", lambda now: "ROBOT")
    monkeypatch.setattr(otonom, "WEEKLY_DIR", tmp_path / "haftalik_slo")
    monkeypatch.setattr(s4_decision, "run", lambda day: [])
    sent: list[str] = []

    async def send_message(chat_id, text, **kwargs):
        sent.append(text)

    queue = mock.Mock()
    context = SimpleNamespace(bot=SimpleNamespace(send_message=send_message), job=SimpleNamespace(chat_id=7, name=None),
                              job_queue=queue)

    def run(job, hour: int, minute: int = 0) -> None:
        with mock.patch.object(scheduler, "now_istanbul", return_value=at(SATURDAY, hour, minute)):
            asyncio.run(job(context))

    return SimpleNamespace(run=run, sent=sent, queue=queue)


def test_cumartesi_notlu_satirda_ayni_gun_veritabani_okununca_bir_kez_tekrar_olcer(saturday, unreadable):
    """21:00 veritabanı okunamıyor: satır notlu, seri 3/4'te bekler, tek seferlik tekrar işi kurulur. 21:15 hâlâ
    okunamıyor: iş kendini 15 dakika sonraya kurar, satıra ve seriye dokunmaz, mesaj atmaz. 21:30 okunuyor: ölçüm
    bir kez tekrarlanır, 26.12 satırı yenisiyle değişir (25.12 paydadan çıkar), seri 4/4 olur ve bir mesaj gider."""

    saturday.run(scheduler.otonom_summary_job, 21)
    assert ws.read()[-1].get("not_k129") == NOTE and ws.slo_streak(ws.read()) == 3
    (first,) = saturday.queue.run_once.call_args_list
    assert first.args[0] is scheduler.weekly_series_repeat_job and first.kwargs["when"] == scheduler.WEEKLY_REPEAT_WAIT
    assert NOTE in saturday.sent[0]

    saturday.run(scheduler.weekly_series_repeat_job, 21, 15)
    assert saturday.queue.run_once.call_count == 2 and len(saturday.sent) == 1
    assert ws.read()[-1].get("not_k129") == NOTE

    unreadable()
    saturday.run(scheduler.weekly_series_repeat_job, 21, 30)
    rows = ws.read()
    assert [r["hafta"] for r in rows] == [*(d.isoformat() for d in EARLIER), SATURDAY.isoformat()]
    assert (rows[-1]["not_k129"], rows[-1]["Veri tazeliği"]) == ("", health.OK)
    assert ws.slo_streak(rows) == 4 and saturday.queue.run_once.call_count == 2
    assert len(saturday.sent) == 2 and "SLO serisi: 4/4" in saturday.sent[1]


def test_okunabilen_veritabaninda_cumartesi_satiri_hemen_sayilir_tekrar_kurulmaz(saturday):
    """Eski davranış: veritabanı okunuyorsa 26.12 satırı notsuz yazılır, seri hemen 4/4, tekrar işi kurulmaz."""

    saturday.run(scheduler.otonom_summary_job, 21)

    assert not ws.read()[-1].get("not_k129") and ws.slo_streak(ws.read()) == 4
    assert saturday.queue.run_once.call_count == 0
    assert NOTE not in saturday.sent[0]
