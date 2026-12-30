"""S191 / K-132 (6): the health line of the 21:00 summary (owner's approval of 25.12.2026, KARARLAR 38 and 39).

Four fields: lost messages, last successful report, data freshness, installed fix. Thresholds of the approved table
(S191_ESIK_ONERISI_2312.md, version 2.1): a lost message is red, a missing report is red, data one session behind is
red, an install is never red. A field that cannot be read is "doğrulanmadı", never green, and the line is then red.
The colour goes to data/saglik_satiri.json before the summary is sent. Nothing here may stop or hold back the summary
or the S4 first decision. Written before the code: red first."""

import asyncio
import json
import logging
import threading
import time as clock
from datetime import date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pandas as pd
import pytest

from bot import scheduler
from core import otonom
from core.infrastructure import outbox
from core.market.calendar import ISTANBUL
from core.market.universe import BENCHMARK
from core.reports import daily, runs, s4_decision, saglik_satiri
from core.reports.saglik_satiri import GREEN, RED, UNKNOWN
from tests.helpers import make_ohlcv

NOW = datetime(2026, 12, 30, 21, 0, 0, 350000, tzinfo=ISTANBUL)  # Wednesday
DAY, BEFORE = date(2026, 12, 30), date(2026, 12, 29)
PREVIOUS = datetime(2026, 12, 29, 21, 0, tzinfo=ISTANBUL)
STOCKS = [f"S{i:03d}.IS" for i in range(100)]


def at(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=ISTANBUL)


def start_line(stamp: str, version: str) -> str:
    return f"{stamp},123 | INFO | bot.application | QuantBIST v{version} Telegram bot started (x)."


LOG = ["2026-12-20 08:00:00,001 | INFO | core.market.store | eski satır",
       start_line("2026-12-28 20:47:00", "0.99.199"),
       start_line("2026-12-29 22:52:10", "0.99.200"),
       start_line("2026-12-30 07:00:00", "0.99.200")]


def message(stamp: str, kind: str = "robot özeti", ok: bool = True) -> None:
    outbox.record(kind, "GİZLİ METİN", ok, now=at(stamp), archive=False)


def raw_line(text: str) -> None:
    with open(outbox.OUTBOX_FILE, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(text + "\n")


def state(**record) -> None:
    saglik_satiri.STATE_FILE.write_text(json.dumps(record), encoding="utf-8")


def saved() -> dict:
    return json.loads(saglik_satiri.STATE_FILE.read_text(encoding="utf-8"))


def report(stamp: str, status: str = "sent", day: date | None = DAY) -> None:
    runs.record_run(at(stamp), status, day, now=at(stamp))


def prices(monkeypatch, bench_end=DAY, stocks_end=DAY, late: int = 0, now=NOW) -> list[str]:
    """100 stocks (the first `late` end at 29.12) and XU100; the wall clock fill_benchmark reads is fixed.
    The list returned fills with the symbols that are read."""

    frames = {s: make_ohlcv(rows=30, seed=i, end=str(BEFORE if i < late else stocks_end))
              for i, s in enumerate(STOCKS)}
    frames[BENCHMARK] = make_ohlcv(rows=30, seed=999, end=str(bench_end)) if bench_end else pd.DataFrame()
    read = []

    def bars(symbol):
        read.append(symbol)
        return frames.get(symbol, pd.DataFrame())

    monkeypatch.setattr(daily, "adjusted_bars", bars)
    monkeypatch.setattr("core.market.universe.load_universe", lambda: list(STOCKS))
    monkeypatch.setattr("core.market.calendar.now_istanbul", lambda: now)
    return read


@pytest.fixture
def healthy(monkeypatch):
    """An ordinary Wednesday evening: every field can be read and is green."""

    message("2026-12-29 21:00:04")
    message("2026-12-30 18:32:00", "günlük rapor")
    report("2026-12-29 18:30:05", day=BEFORE)
    report("2026-12-30 18:30:06")
    prices(monkeypatch)


def line_of(now=NOW, log=LOG) -> str:
    return saglik_satiri.add("Başlık", now, log).splitlines()[1]


# --- the whole line ------------------------------------------------------------------------------------------


def test_a_healthy_evening_is_one_green_line(healthy):
    text = saglik_satiri.add("🤖 Başlık\nBugün kurulum yok.", NOW, LOG)
    assert text == ("🤖 Başlık\n"
                    "🟢 Sağlık: kaybolan mesaj 0 · son rapor 30.12 18:30 · veri 30.12 · "
                    "kurulan düzeltme v0.99.200 (29.12 22:52)\n"
                    "Bugün kurulum yok.")


def test_the_state_file_holds_colour_fields_date_and_time_and_no_content(healthy):
    line = line_of()
    record = saved()
    assert (record["gun"], record["zaman"], record["renk"]) == ("2026-12-30", "2026-12-30T21:00:00+03:00", "yeşil")
    assert record["pencere_basi"] == "2026-12-29T21:00:00+03:00"
    assert {k: v["durum"] for k, v in record["alanlar"].items()} == dict.fromkeys(
        ("kaybolan_mesaj", "son_rapor", "veri", "kurulan_duzeltme"), "yeşil")
    assert record["satir"] == line
    assert "GİZLİ" not in saglik_satiri.STATE_FILE.read_text(encoding="utf-8")
    assert [p.name for p in saglik_satiri.STATE_FILE.parent.glob("saglik_satiri*")] == ["saglik_satiri.json"]


def test_one_red_field_makes_the_line_red(healthy):
    message("2026-12-30 18:33:42", "günlük rapor", ok=False)
    assert line_of().startswith("🔴 Sağlık: kaybolan mesaj 1 (günlük rapor 1) · son rapor 30.12 18:30 · veri 30.12")
    assert saved()["renk"] == "kırmızı"


def test_first_run_ever_nothing_can_be_read_and_nothing_is_green(monkeypatch):
    prices(monkeypatch, bench_end=None)
    assert line_of(log=[]) == ("🔴 Sağlık: kaybolan mesaj doğrulanmadı · son rapor doğrulanmadı · "
                               "veri doğrulanmadı · kurulan düzeltme doğrulanmadı")
    assert saved()["renk"] == "kırmızı" and saved()["pencere_basi"] is None
    assert {v["durum"] for v in saved()["alanlar"].values()} == {"doğrulanmadı"}


@pytest.mark.parametrize("name", ["lost_messages", "last_report", "freshness", "installs"])
def test_a_field_that_fails_is_unverified_alone_and_leaves_a_warning(healthy, monkeypatch, caplog, name):
    monkeypatch.setattr(saglik_satiri, name, fail)
    with caplog.at_level(logging.WARNING):
        line = line_of()
    assert line.startswith("🔴") and line.count("doğrulanmadı") == 1
    assert [r.levelname for r in caplog.records] == ["WARNING"]


def test_there_is_no_open_p1_field(healthy):
    assert "P1" not in line_of()


# --- the window: the start of the previous 21:00 summary ---------------------------------------------------------


@pytest.mark.parametrize("moment, expected", [
    ("2026-12-30 21:00:00", "2026-12-30 21:00:00"), ("2026-12-30 20:59:59", "2026-12-29 21:00:00"),
    ("2026-12-31 00:40:00", "2026-12-30 21:00:00"), ("2026-07-01 21:05:00", "2026-07-01 21:00:00")])
def test_evening_is_the_last_21_00_in_istanbul(moment, expected):
    got = saglik_satiri.evening(at(moment))
    assert got == at(expected) and got.utcoffset() == timedelta(hours=3)  # +03:00 in winter and in summer


def test_the_summary_time_is_the_scheduler_s():
    assert saglik_satiri.SUMMARY_AT == scheduler.OTONOM_AT


def test_the_state_file_gives_the_exact_start_of_the_previous_summary(healthy):
    state(zaman="2026-12-29T22:10:00+03:00")  # the PC slept: the summary ran late
    message("2026-12-29 21:30:00", "sağlık uyarısı", ok=False)  # before it: already in that evening's line
    message("2026-12-29 22:10:03")
    assert saglik_satiri.window(NOW) == at("2026-12-29 22:10:00")
    assert "kaybolan mesaj 0" in line_of()


@pytest.mark.parametrize("content", [None, "{yarım", "[]", '{"zaman": 5}', '{"zaman": "dün"}',
                                     '{"zaman": "2027-01-05T21:00:00+03:00"}'])
def test_without_a_usable_state_file_the_outbox_locates_the_previous_summary(healthy, content):
    if content is not None:
        saglik_satiri.STATE_FILE.write_text(content, encoding="utf-8")
    assert saglik_satiri.window(NOW) == PREVIOUS


def test_an_old_state_file_does_not_widen_the_window(healthy):
    """The state could not be written yesterday, but yesterday's summary is in the outbox."""

    state(zaman="2026-12-27T21:00:00+03:00")
    assert saglik_satiri.window(NOW) == PREVIOUS


def test_the_window_reaches_over_evenings_without_a_summary():
    state(zaman="2026-12-27T21:00:00+03:00")
    message("2026-12-27 21:00:05")
    message("2026-12-28 20:00:00", "sağlık uyarısı", ok=False)
    assert lost().state == RED


def test_a_second_run_of_the_same_evening_keeps_the_window(healthy):
    message("2026-12-30 18:33:42", "günlük rapor", ok=False)
    assert "kaybolan mesaj 1 (günlük rapor 1)" in line_of()
    message("2026-12-30 21:00:03")
    assert "kaybolan mesaj 1 (günlük rapor 1)" in line_of(NOW + timedelta(minutes=5))
    assert saved()["pencere_basi"] == "2026-12-29T21:00:00+03:00"


def test_a_second_run_keeps_the_start_of_a_previous_summary_that_ran_late():
    """Only the first run's file knows 22:10; the outbox alone would say 21:00."""

    message("2026-12-29 22:10:03")
    state(zaman="2026-12-30T21:00:00+03:00", pencere_basi="2026-12-29T22:10:00+03:00")
    assert saglik_satiri.window(NOW + timedelta(minutes=5)) == at("2026-12-29 22:10:00")


# --- field 1: lost messages -------------------------------------------------------------------------------------


def lost(now=NOW):
    return saglik_satiri.lost_messages(now, saglik_satiri.window(now))


def test_yesterday_s_failed_summary_counts_as_lost():
    state(zaman="2026-12-29T21:00:00+03:00")
    message("2026-12-29 21:01:25", ok=False)
    assert (lost().state, lost().text) == (RED, "kaybolan mesaj 1 (robot özeti 1)")
    saglik_satiri.STATE_FILE.unlink()  # and without the state file too
    assert lost().state == RED


def test_the_losses_are_counted_by_source_and_an_older_loss_is_not_counted():
    message("2026-12-29 20:59:59", "bot", ok=False)
    message("2026-12-29 21:00:04")
    message("2026-12-29 21:00:09", "S4 kararı", ok=False)
    message("2026-12-30 09:30:00", "bot", ok=False)
    message("2026-12-30 09:31:00", "bot", ok=False)
    assert lost().text == "kaybolan mesaj 3 (bot 2, S4 kararı 1)"


def test_no_message_is_missed_or_counted_twice_between_two_evenings():
    """The outbox keeps whole seconds: a failure in the second of the start belongs to the next evening."""

    state(zaman="2026-12-29T21:00:00+03:00")
    message("2026-12-29 21:00:04")
    message("2026-12-30 21:00:00", "bot", ok=False)
    assert lost().state == GREEN
    state(zaman="2026-12-30T21:00:00+03:00", pencere_basi="2026-12-29T21:00:00+03:00")
    message("2026-12-30 21:00:04")
    assert lost(NOW + timedelta(days=1)).text == "kaybolan mesaj 1 (bot 1)"


def test_no_outbox_is_unverified():
    state(zaman="2026-12-29T21:00:00+03:00")
    assert (lost().state, lost().text) == (UNKNOWN, "kaybolan mesaj doğrulanmadı")


def test_a_summary_that_left_no_outbox_line_is_unverified():
    """The state says the previous summary started; neither 'sent' nor 'failed' was recorded for it."""

    state(zaman="2026-12-29T21:00:00+03:00")
    message("2026-12-30 18:32:00", "günlük rapor")
    assert lost().state == UNKNOWN


def test_previous_summary_not_located_a_loss_since_yesterday_is_red_and_none_is_unverified():
    message("2026-12-29 12:00:00", "bot", ok=False)  # before yesterday 21:00
    message("2026-12-30 18:32:00", "günlük rapor")
    assert saglik_satiri.window(NOW) is None and lost().state == UNKNOWN
    message("2026-12-30 18:33:42", "günlük rapor", ok=False)
    assert (lost().state, lost().text) == (RED, "kaybolan mesaj 1 (günlük rapor 1)")


@pytest.mark.parametrize("bad", ['{"zaman": "2026-12-30T1', "[1]", '{"kaynak": "bot"}',
                                 '{"zaman": "2026-12-30T10:00:00+03:00", "kaynak": "bot", "sonuc": "belki"}'])
def test_a_broken_line_inside_the_window_is_unverified_unless_a_loss_is_known(bad):
    message("2026-12-29 21:00:04")
    raw_line(bad)
    message("2026-12-30 18:32:00", "günlük rapor")
    assert lost().state == UNKNOWN
    message("2026-12-30 18:33:00", "günlük rapor", ok=False)
    assert lost().state == RED


def test_a_broken_line_older_than_the_window_is_ignored():
    raw_line('{"zaman": "2026-12-0')  # outbox.archive keeps an unreadable line in the file for good
    message("2026-12-28 21:00:04")
    message("2026-12-29 21:00:04")
    assert lost().state == GREEN


def test_a_unicode_line_separator_in_a_message_is_no_broken_line():
    message("2026-12-29 21:00:04")
    outbox.record("bot", f"a{chr(0x2028)}b{chr(0x85)}c", True, now=at("2026-12-30 10:00:00"), archive=False)
    assert lost().state == GREEN


def test_a_window_longer_than_the_outbox_keeps_is_unverified():
    message("2026-11-20 21:00:04")
    message("2026-12-30 18:32:00", "günlük rapor")
    assert saglik_satiri.lost_messages(NOW, at("2026-11-20 21:00:00")).state == UNKNOWN


# --- field 2: the last successful report --------------------------------------------------------------------------


@pytest.mark.parametrize("status", ["sent", "skipped", "holiday"])
def test_a_finished_report_after_18_15_of_the_due_day_is_green(status):
    report("2026-12-29 18:30:05", day=BEFORE)
    report("2026-12-30 18:15:00", status)
    field = saglik_satiri.last_report(NOW)
    assert field.state == GREEN
    assert field.text == ("son rapor 30.12 18:15" if status == "sent" else "son rapor 29.12 18:30")


@pytest.mark.parametrize("stamp, status", [("2026-12-30 18:14:59", "sent"), ("2026-12-30 18:30:06", "failed"),
                                           ("2026-12-30 18:30:06", "stale")])
def test_no_finished_report_of_the_due_day_is_red(stamp, status):
    report("2026-12-29 18:30:05", day=BEFORE)
    report(stamp, status)
    field = saglik_satiri.last_report(NOW)
    assert field.state == RED and field.text.endswith(" (30.12 raporu gitmedi)")


def test_a_run_dated_after_the_summary_proves_nothing():
    report("2026-12-29 18:30:05", day=BEFORE)
    report("2026-12-30 23:00:00")
    assert saglik_satiri.last_report(NOW).state == RED


def test_only_failed_runs_are_red_without_a_last_report():
    report("2026-12-30 18:30:06", "failed")
    field = saglik_satiri.last_report(NOW)
    assert (field.state, field.text) == (RED, "son rapor yok (30.12 raporu gitmedi)")


@pytest.mark.parametrize("now, due", [
    ("2027-01-03 21:00:00", "2026-12-31"),  # Sunday after the New Year holiday (a Friday)
    ("2027-01-01 21:00:00", "2026-12-31"),  # the holiday itself
    ("2026-12-27 21:00:00", "2026-12-25"),  # an ordinary Sunday
    ("2026-12-31 00:40:00", "2026-12-30"),  # a late summary after midnight
])
def test_weekends_and_holidays_ask_for_the_last_session_s_report(now, due):
    before = date.fromisoformat(due) - timedelta(days=1)
    report(f"{before} 18:30:00")
    assert saglik_satiri.last_report(at(now)).state == RED
    report(f"{due} 18:30:00")
    assert saglik_satiri.last_report(at(now)).state == GREEN


def test_no_run_record_is_unverified():
    assert saglik_satiri.last_report(NOW).state == UNKNOWN
    runs.RUNS_FILE.write_text(",".join(runs.FIELDS) + "\n", encoding="utf-8")
    field = saglik_satiri.last_report(NOW)
    assert (field.state, field.text) == (UNKNOWN, "son rapor doğrulanmadı")


def test_a_broken_run_row_is_unverified_only_while_the_report_is_not_proved():
    report("2026-12-29 18:30:05", day=BEFORE)
    with open(runs.RUNS_FILE, "a", encoding="utf-8", newline="") as fh:
        fh.write("2026-12-30T18:3,bozuk\n")
    assert saglik_satiri.last_report(NOW).state == UNKNOWN
    report("2026-12-30 19:30:00")
    assert saglik_satiri.last_report(NOW).state == GREEN


# --- field 3: data freshness ---------------------------------------------------------------------------------------


def test_the_index_of_the_expected_session_is_green_without_reading_the_stocks(monkeypatch):
    read = prices(monkeypatch)
    field = saglik_satiri.freshness(NOW)
    assert (field.state, field.text) == (GREEN, "veri 30.12")
    assert set(read) == {BENCHMARK}


def test_k129_98_percent_of_the_stocks_stand_in_for_a_missing_index_candle(monkeypatch):
    prices(monkeypatch, bench_end=BEFORE, late=2)
    assert saglik_satiri.freshness(NOW).state == GREEN
    prices(monkeypatch, bench_end=BEFORE, late=3)
    field = saglik_satiri.freshness(NOW)
    assert (field.state, field.text) == (RED, "veri 29.12 (1 seans geride)")


def test_two_sessions_behind(monkeypatch):
    prices(monkeypatch, bench_end=date(2026, 12, 28), stocks_end=date(2026, 12, 28))
    assert saglik_satiri.freshness(NOW).text == "veri 28.12 (2 seans geride)"


def report_day(tmp_path) -> date:
    paths = daily.Paths(*(tmp_path / name for name in ("ledger.csv", "orders.csv", "alerts.csv", "equity.csv")))
    return daily.build_daily(paths, STOCKS).day


def test_an_empty_index_is_unverified_although_the_report_takes_the_expected_day(monkeypatch, tmp_path):
    prices(monkeypatch, bench_end=None)
    assert report_day(tmp_path) == DAY  # daily.py falls back to the calendar: it would be a false green
    field = saglik_satiri.freshness(NOW)
    assert (field.state, field.text) == (UNKNOWN, "veri doğrulanmadı")


@pytest.mark.parametrize("bench_end, late", [(DAY, 0), (BEFORE, 2), (BEFORE, 3)])
def test_the_field_s_day_is_the_report_s_own_day(monkeypatch, tmp_path, bench_end, late):
    prices(monkeypatch, bench_end=bench_end, late=late)
    day = report_day(tmp_path)
    field = saglik_satiri.freshness(NOW)
    assert field.text.startswith(f"veri {day:%d.%m}") and (field.state == GREEN) == (day == DAY)


@pytest.mark.parametrize("now", ["2027-01-01 21:00:00", "2027-01-02 21:00:00", "2027-01-03 21:00:00"])
def test_a_holiday_and_the_weekend_after_it_expect_the_session_before(monkeypatch, now):
    last = date(2026, 12, 31)
    prices(monkeypatch, bench_end=last, stocks_end=last, now=at(now))
    assert saglik_satiri.freshness(at(now)).state == GREEN
    prices(monkeypatch, bench_end=DAY, stocks_end=DAY, now=at(now))
    assert saglik_satiri.freshness(at(now)).state == RED


def test_the_data_field_does_not_use_price_check(monkeypatch):
    from core.reports import health

    monkeypatch.setattr(health, "price_check", mock.Mock(side_effect=AssertionError("S192")))
    prices(monkeypatch)
    assert saglik_satiri.freshness(NOW).state == GREEN


# --- field 5: installed fixes ---------------------------------------------------------------------------------------


def test_installs_since_the_previous_summary_late_evening_included():
    log = [*LOG, start_line("2026-12-30 20:47:33", "0.99.201"), start_line("2026-12-30 21:00:00", "0.99.202")]
    field = saglik_satiri.installs(NOW, PREVIOUS, log)
    assert (field.state, field.text) == \
        (GREEN, "kurulan düzeltme v0.99.200 (29.12 22:52), v0.99.201 (30.12 20:47)")


def test_an_install_before_the_previous_summary_is_not_shown():
    field = saglik_satiri.installs(NOW, at("2026-12-29 22:52:11"), LOG)
    assert (field.state, field.text) == (GREEN, "kurulan düzeltme yok")


@pytest.mark.parametrize("log", [
    [],
    ["2026-12-30 03:55:00,001 | INFO | x | y"],  # rotated away: an install before 03:55 would not be seen
    [start_line("2026-12-30 07:00:00", "0.99.200")],  # the log begins after the previous summary
    ["2026-12-20 08:00:00,001 | INFO | x | y", start_line("2026-12-30 07:00:00", "0.99.200")],  # from which version?
])
def test_installs_that_cannot_be_told_are_unverified(log):
    field = saglik_satiri.installs(NOW, PREVIOUS, log)
    assert (field.state, field.text) == (UNKNOWN, "kurulan düzeltme doğrulanmadı")


def test_installs_without_a_located_previous_summary_are_unverified():
    assert saglik_satiri.installs(NOW, None, LOG).state == UNKNOWN


def test_many_installs_stay_short():
    log = [LOG[0], start_line("2026-12-28 20:00:00", "0.99.0"),
           *(start_line(f"2026-12-30 {h:02d}:00:00", f"0.99.{h}") for h in range(1, 10))]
    text = saglik_satiri.installs(NOW, PREVIOUS, log).text
    assert text.count("v0.99.") == saglik_satiri.INSTALLS_SHOWN == 5 and text.endswith(" ve 4 sürüm daha")
    assert "v0.99.9 " in text  # the newest ones are the ones shown


# --- isolation: the summary and the S4 decision always run ------------------------------------------------------------


def job(monkeypatch, sent, now=NOW):
    """The real 21:00 job with the real build_summary; only the slow and the outside parts are stand-ins."""

    folder = saglik_satiri.STATE_FILE.parent
    monkeypatch.setattr(scheduler, "now_istanbul", lambda: now)
    monkeypatch.setattr(otonom, "branches_line", lambda: "dallar")
    monkeypatch.setattr(otonom, "outside_copy_line", lambda folder, now: "kopya")
    monkeypatch.setattr(otonom, "LOG_DIR", folder)
    monkeypatch.setattr(otonom, "WEEKLY_DIR", folder / "haftalik_slo")
    monkeypatch.setattr("core.reports.slo.measure", lambda now: [SimpleNamespace(state="✅", name="SLO")])
    decided = []
    monkeypatch.setattr(s4_decision, "run", lambda day, problems=None: decided.append(day) or [])
    (folder / "quantbist.log").write_text("\n".join(LOG) + "\n", encoding="utf-8")

    async def send(chat_id, text):
        sent.append((text, saglik_satiri.STATE_FILE.exists()))

    context = SimpleNamespace(bot=SimpleNamespace(send_message=send), job=SimpleNamespace(chat_id=42))
    asyncio.run(scheduler.otonom_summary_job(context))
    return decided


def fail(*args, **kwargs):
    raise RuntimeError("sağlık satırı bozuk")


def test_the_line_is_in_the_summary_and_the_file_is_written_before_the_send(healthy, monkeypatch):
    sent = []
    assert job(monkeypatch, sent) == [DAY]
    (text, written), = sent
    assert written
    assert text.splitlines()[1].startswith("🟢 Sağlık: ") and text.count("Sağlık: ") == 1
    assert "Bugün kurulum yok." in text  # the summary's own lines did not change


@pytest.mark.parametrize("broken", ["add", "measure", "window", "save"])
def test_a_broken_health_line_never_stops_the_summary_or_s4(healthy, monkeypatch, caplog, broken):
    monkeypatch.setattr(saglik_satiri, broken, fail)
    sent = []
    with caplog.at_level(logging.WARNING):
        assert job(monkeypatch, sent) == [DAY]
    (text, _), = sent
    line = text.splitlines()[1]
    assert line.startswith("🔴 Sağlık") and "doğrulanmadı" in line
    assert "Bugün kurulum yok." in text and "SLO: ✅ SLO" in text
    levels = {r.levelname for r in caplog.records}
    assert "WARNING" in levels and "ERROR" not in levels


def test_a_file_that_cannot_be_written_leaves_the_old_one_and_the_line_says_so(healthy, caplog):
    state(zaman="2026-12-29T21:00:00+03:00", gun="2026-12-29")
    before = saglik_satiri.STATE_FILE.read_bytes()
    with mock.patch("core.reports.saglik_satiri.os.replace", side_effect=PermissionError("kilitli")), \
            caplog.at_level(logging.WARNING):
        line = line_of()
    assert line.startswith("🔴 Sağlık: kaybolan mesaj 0") and line.endswith(" · kayıt dosyası doğrulanmadı")
    assert saglik_satiri.STATE_FILE.read_bytes() == before
    assert not list(saglik_satiri.STATE_FILE.parent.glob("saglik_satiri*.tmp"))
    assert [r.levelname for r in caplog.records] == ["WARNING"]


def test_a_hanging_field_does_not_hold_back_the_summary(healthy, monkeypatch, caplog):
    release = threading.Event()
    monkeypatch.setattr(saglik_satiri, "TIMEOUT", 0.5)
    monkeypatch.setattr(saglik_satiri, "freshness", lambda now: release.wait(30))
    began = clock.monotonic()
    try:
        with caplog.at_level(logging.WARNING):
            line = line_of()
        assert clock.monotonic() - began < 15
    finally:
        release.set()
    assert line.startswith("🔴") and "veri doğrulanmadı" in line and "kaybolan mesaj 0" in line
    assert saved()["renk"] == "kırmızı" and saved()["alanlar"]["veri"]["durum"] == "doğrulanmadı"
    assert any(r.levelname == "WARNING" for r in caplog.records)


def test_a_summary_that_crashes_leaves_no_file_of_today(healthy, monkeypatch):
    """The robot reads a missing file, or one that is not of today, as unverified (the approved proposal)."""

    monkeypatch.setattr(otonom, "summary_text", fail)
    sent = []
    assert job(monkeypatch, sent)  # S226: the S4 step runs all the same
    [(text, file_there)] = sent
    assert "özeti hazırlanamadı" in text and "Sağlık" not in text and not file_there
    assert not saglik_satiri.STATE_FILE.exists()


def test_a_message_lost_on_the_evening_of_a_crashed_summary_is_told_the_next_evening(healthy, monkeypatch):
    """S226: the line sent in place of the summary is not a summary; the next window begins at the last real one."""

    build = otonom.build_summary
    outbox.OUTBOX_FILE.unlink()
    message("2026-12-28 21:00:04")
    message("2026-12-29 14:00:00", "bot", ok=False)

    async def record_and_send(chat_id, text):
        outbox.record(outbox.current_source(), text, True, now=PREVIOUS, archive=False)

    monkeypatch.setattr(scheduler, "now_istanbul", lambda: PREVIOUS)
    monkeypatch.setattr(otonom, "build_summary", fail)
    monkeypatch.setattr(s4_decision, "run", lambda day, problems=None: [])
    context = SimpleNamespace(bot=SimpleNamespace(send_message=record_and_send), job=SimpleNamespace(chat_id=42))
    asyncio.run(scheduler.otonom_summary_job(context))
    monkeypatch.setattr(otonom, "build_summary", build)
    assert "hazırlanamadı" in outbox.OUTBOX_FILE.read_text(encoding="utf-8")
    assert "🔴" in line_of() and "kaybolan mesaj 1 (bot 1)" in line_of()


def test_the_state_file_is_the_bot_s_own_and_git_ignores_it():
    root = Path(saglik_satiri.__file__).resolve().parents[2]
    assert "data/saglik_satiri.json" in (root / ".gitignore").read_text(encoding="utf-8").splitlines()
    source = (root / "core" / "reports" / "saglik_satiri.py").read_text(encoding="utf-8")
    assert 'STATE_FILE = DATA_DIR / "saglik_satiri.json"' in source
