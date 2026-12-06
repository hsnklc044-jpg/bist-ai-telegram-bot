"""/otonom_dur, /otonom_devam and the 21:00 summary (10.11.2026)."""

import asyncio
import json
import os
import unittest
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest import mock

import pytest

from core import otonom
from core.market.calendar import ISTANBUL

NOW = datetime(2026, 11, 10, 21, 0, tzinfo=ISTANBUL)  # Tuesday
LOG = ["2026-11-09 20:00:00,1 | INFO | bot.application | QuantBIST v0.99.112 Telegram bot started (x).",
       "2026-11-10 08:00:00,1 | INFO | bot.application | QuantBIST v0.99.112 Telegram bot started (x).",
       "2026-11-10 17:44:22,4 | INFO | bot.application | QuantBIST v0.99.113 Telegram bot started (x).",
       "2026-11-10 20:44:10,1 | INFO | bot.application | QuantBIST v0.99.114 Telegram bot started (x)."]
CHANGELOG = ("## v0.99.114 – 10.11.2026 (/uzun_liste: 6–12 ay modeli BIST 100 sıralaması)\n- x\n"
             "## v0.99.113 – 10.11.2026 (üst alım fiyatı kalıcı kayıt: /uzun_ust)\n")
SLO = [SimpleNamespace(state="✅", name="Rapor teslimi"), SimpleNamespace(state="⚠️", name="Bot ayakta kalma")]


@pytest.fixture(autouse=True)
def _tmp(tmp_path, monkeypatch):
    monkeypatch.setattr(otonom, "STOP_FILE", tmp_path / "otonom_dur.flag")
    monkeypatch.setattr(otonom, "TOOLS_DIR", tmp_path / "araclar")


class FlagTest(unittest.TestCase):
    def test_stop_writes_the_flag_once_and_resume_lifts_both(self):
        self.assertEqual(otonom.stopped(), [])
        self.assertIn("durduruldu", otonom.stop(NOW))
        self.assertTrue(otonom.STOP_FILE.exists())
        self.assertIn("kullanıcı /otonom_dur", otonom.STOP_FILE.read_text(encoding="utf-8"))
        self.assertIn("zaten durdurulmuş", otonom.stop(NOW))
        otonom.brake_file().parent.mkdir(parents=True)
        otonom.brake_file().write_text("fren: aynı gün 2 geri dönüş", encoding="utf-8")
        self.assertEqual(len(otonom.stopped()), 2)
        text = otonom.resume()
        self.assertIn("yeniden açık", text)
        self.assertIn("fren: aynı gün 2 geri dönüş", text)
        self.assertEqual(otonom.stopped(), [])
        self.assertIn("zaten açık", otonom.resume())

    def test_the_commands_are_registered_and_documented(self):
        from bot.handlers import COMMANDS, MENU
        from bot.start import HELP_TEXT

        for name in ("otonom_dur", "otonom_devam"):
            self.assertIn(name, dict(COMMANDS))
            self.assertIn(name, dict(MENU))
            self.assertIn(f"/{name}", HELP_TEXT)

    def test_the_command_answers(self):
        from bot import control
        from tests.test_screen_telegram import fake_update

        sent = []
        asyncio.run(control.otonom_stop_cmd(fake_update(sent), SimpleNamespace(args=[])))
        asyncio.run(control.otonom_resume_cmd(fake_update(sent), SimpleNamespace(args=[])))
        self.assertIn("durduruldu", sent[0][0])
        self.assertIn("yeniden açık", sent[1][0])


class SummaryTest(unittest.TestCase):
    def test_installs_titles_slos_and_the_record(self):
        record = {"day": "2026-11-10", "branches": {"0.99.114": ["uzun-liste"]},
                  "ci": {"0.99.114": "https://github.com/x/actions/runs/1"}, "rollbacks": 0,
                  "maturity": {"S2": 62}, "next": "slo-kirpma paketi 07:40"}
        text = otonom.summary_text(NOW, LOG, CHANGELOG, SLO, record)
        self.assertIn("yalnız bilgi", text)
        self.assertIn("• v0.99.113 (17:44): üst alım fiyatı kalıcı kayıt: /uzun_ust", text)
        self.assertIn("• v0.99.114 (20:44): /uzun_liste", text)
        self.assertIn("dallar: uzun-liste · CI: https://github.com/x/actions/runs/1", text)
        self.assertIn("Geri dönüş: 0", text)
        self.assertIn("✅ Rapor teslimi · ⚠️ Bot ayakta kalma", text)
        self.assertIn("Olgunluk: S2 %62", text)
        self.assertIn("Yarın sıradaki iş: slo-kirpma paketi 07:40", text)
        self.assertNotIn("?", text.replace("https://", ""))  # information, never a question
        self.assertNotIn("Haftalık SLO tablosu", text)

    def test_a_quiet_day_a_stop_flag_and_saturday(self):
        otonom.stop(NOW)
        saturday = datetime(2026, 11, 14, 21, 0, tzinfo=ISTANBUL)
        with mock.patch("core.reports.slo.lines", return_value=["✅ Rapor teslimi: 100%"]):
            text = otonom.summary_text(saturday, LOG, CHANGELOG, SLO, None)
        self.assertIn("Bugün kurulum yok.", text)
        self.assertIn("Durdurma bayrağı açık", text)
        self.assertIn("Haftalık SLO tablosu", text)
        self.assertIn("Yarın sıradaki iş: kayıt yok", text)

    def test_an_old_record_is_not_shown_as_today(self):
        otonom.day_file().parent.mkdir(parents=True)
        otonom.day_file().write_text(json.dumps({"day": "2026-11-09", "rollbacks": 3, "next": "x"}), encoding="utf-8")
        with mock.patch("core.reports.slo.measure", return_value=SLO), \
                mock.patch.object(otonom, "LOG_DIR", otonom.TOOLS_DIR):
            text = otonom.build_summary(NOW)
        self.assertIn("Geri dönüş: 0", text)
        self.assertIn("Yarın sıradaki iş: x", text)

    def test_a_stale_next_job_is_marked_with_its_date(self):
        """26.11 summary showed the 18.11 next job as tomorrow's (DUZELTME S26)."""
        otonom.day_file().parent.mkdir(parents=True)
        otonom.day_file().write_text(json.dumps({"day": "2026-11-01", "next": "eski is"}), encoding="utf-8")
        with mock.patch("core.reports.slo.measure", return_value=SLO),                 mock.patch.object(otonom, "LOG_DIR", otonom.TOOLS_DIR):
            text = otonom.build_summary(NOW)
        self.assertIn("Yarın sıradaki iş: eski is (⚠️ kayıt 01.11 tarihli, güncel değil)", text)

    def test_the_job_is_scheduled_at_21(self):
        from bot import scheduler

        app = SimpleNamespace(job_queue=mock.Mock())
        self.assertTrue(scheduler.schedule_otonom_summary(app, 42))
        kwargs = app.job_queue.run_daily.call_args.kwargs
        self.assertEqual((kwargs["time"].hour, kwargs["time"].minute, kwargs["chat_id"]), (21, 0, 42))
        self.assertFalse(scheduler.schedule_otonom_summary(app, None))

SATURDAY = datetime(2026, 11, 14, 21, 0, tzinfo=ISTANBUL)


def test_the_saturday_table_is_also_written_to_a_file(tmp_path, monkeypatch):
    """K-17 promised the weekly SLO table in a file; it only ever went to Telegram (12.11.2026)."""
    monkeypatch.setattr(otonom, "WEEKLY_DIR", tmp_path / "haftalik_slo")
    text = "ROBOT\nHaftalık SLO tablosu:\n✅ Rapor teslimi"
    path = otonom.save_weekly(SATURDAY, text)
    assert path == tmp_path / "haftalik_slo" / "2026-11-14.txt"
    assert path.read_text(encoding="utf-8") == text + "\n"


def test_other_days_write_no_weekly_file(tmp_path, monkeypatch):
    monkeypatch.setattr(otonom, "WEEKLY_DIR", tmp_path / "haftalik_slo")
    assert otonom.save_weekly(NOW, "x") is None
    assert not (tmp_path / "haftalik_slo").exists()


def test_the_saturday_job_writes_the_file_before_sending(tmp_path, monkeypatch):
    from bot import scheduler

    monkeypatch.setattr(otonom, "WEEKLY_DIR", tmp_path / "haftalik_slo")
    monkeypatch.setattr(otonom, "build_summary", lambda now: "ROBOT · 14.11")
    monkeypatch.setattr(scheduler, "now_istanbul", lambda: SATURDAY)
    bot = SimpleNamespace(send_message=mock.AsyncMock())
    context = SimpleNamespace(job=SimpleNamespace(chat_id=42), bot=bot)
    monkeypatch.setattr(scheduler, "_weekly_series_lines", lambda now: ["SLO serisi: 1/4"])
    from core.reports import s4_decision

    monkeypatch.setattr(s4_decision, "run", lambda day: [])
    asyncio.run(scheduler.otonom_summary_job(context))
    assert (tmp_path / "haftalik_slo" / "2026-11-14.txt").read_text(encoding="utf-8") == \
        "ROBOT · 14.11\nSLO serisi: 1/4\n"
    bot.send_message.assert_awaited_once()


def test_the_s4_decision_and_s5_notice_follow_the_summary(tmp_path, monkeypatch):
    """K-93: the first decision / S5 notice go out after the summary; a failing check never stops it."""
    from bot import scheduler
    from core.reports import s4_decision

    monkeypatch.setattr(otonom, "build_summary", lambda now: "ROBOT")
    monkeypatch.setattr(scheduler, "now_istanbul", lambda: NOW)
    monkeypatch.setattr(s4_decision, "run", lambda day: ["📏 S4 canlı ölçüm: ilk karar", "🔔 Kural anlamlı çıktı"])
    bot = SimpleNamespace(send_message=mock.AsyncMock())
    context = SimpleNamespace(job=SimpleNamespace(chat_id=42), bot=bot)
    asyncio.run(scheduler.otonom_summary_job(context))
    assert [c.args[1] for c in bot.send_message.await_args_list] == \
        ["ROBOT", "📏 S4 canlı ölçüm: ilk karar", "🔔 Kural anlamlı çıktı"]

    def broken(day):
        raise RuntimeError("veri yok")

    monkeypatch.setattr(s4_decision, "run", broken)
    bot.send_message.reset_mock()
    asyncio.run(scheduler.otonom_summary_job(context))
    assert [c.args[1] for c in bot.send_message.await_args_list] == ["ROBOT"]


TOURS = ("# K-127 (1) robot turu beklentisi\n"
         "gorev,dakika,saatler,gunler\n"
         "quantbist-otonom-sabah,0,7,0-6\n"
         "quantbist-otonom-haftasonu,0,13,0;6\n"
         "quantbist-otonom-aksam,15,20,0-6\n"
         "quantbist-otonom-gece,15,22,0-6\n"
         "quantbist-hazirlik-gece,17,1,0-6\n")
SUNDAY_21 = datetime(2026, 12, 6, 21, 0, tzinfo=ISTANBUL)  # window 05.12 19:00 - 06.12 20:40: six turns
STARTED = ["- 05.12.2026 20:26 Robot turu (quantbist-otonom-aksam) turu başladı",
           "- 05.12.2026 22:29 Robot turu (quantbist-otonom-gece) turu başladı",
           "- 06.12.2026 01:29 Robot hazırlık turu (quantbist-hazirlik-gece) turu başladı",
           "- 06.12.2026 07:12 Robot turu (quantbist-otonom-sabah) turu başladı",
           "- 06.12.2026 07:40 Robot turu bitti: iş yok"]


def _tour_files(tours: str, report: list[str]) -> None:
    cikti = otonom.TOOLS_DIR / "cikti"
    (cikti / "koordinator").mkdir(parents=True, exist_ok=True)
    (cikti / "koordinator" / "beklenen_turlar.csv").write_text(tours, encoding="utf-8")
    (cikti / "OTONOM_RAPOR.md").write_text("# Otonom rapor\n" + "\n".join(report) + "\n", encoding="utf-8")


class RobotToursTest(unittest.TestCase):
    """G0 (4): a robot turn that silently did not start reached no one; only the 21:00 summary goes to Telegram."""

    def test_a_missing_turn_is_a_warning_with_the_last_start(self):
        _tour_files(TOURS, STARTED)
        self.assertEqual(otonom.robot_tours_line(SUNDAY_21),
                         "⚠️ Robot turu eksik: 2 (son: 06.12 07:12) · son 26 saatte beklenen 6: "
                         "quantbist-otonom-haftasonu 06.12 13:00, quantbist-otonom-aksam 06.12 20:15")

    def test_every_turn_started(self):
        _tour_files(TOURS, [*STARTED, "- 06.12.2026 13:03 Robot turu (quantbist-otonom-haftasonu) turu başladı",
                            "- 06.12.2026 20:26 Robot turu (quantbist-otonom-aksam) turu başladı"])
        self.assertEqual(otonom.robot_tours_line(SUNDAY_21),
                         "✅ Robot turları: son 26 saatte beklenen 6, eksik 0 (son: 06.12 20:26)")

    def test_a_missing_or_unreadable_file_is_a_warning(self):
        self.assertEqual(otonom.robot_tours_line(SUNDAY_21),
                         "⚠️ Robot turları: beklenen_turlar.csv okunamadı (FileNotFoundError)")
        _tour_files(TOURS, STARTED)
        (otonom.TOOLS_DIR / "cikti" / "OTONOM_RAPOR.md").unlink()
        self.assertEqual(otonom.robot_tours_line(SUNDAY_21),
                         "⚠️ Robot turları: OTONOM_RAPOR.md okunamadı (FileNotFoundError)")
        _tour_files("gorev,dakika,saatler\nquantbist-otonom-sabah,0,7\n", STARTED)
        self.assertEqual(otonom.robot_tours_line(SUNDAY_21),
                         "⚠️ Robot turları: beklenen_turlar.csv okunamadı (KeyError)")

    def test_an_old_list_is_not_trusted(self):
        """sistem_kontrol k_turlar: a list older than 30 days is unverified (K-127 (9))."""
        _tour_files(TOURS, STARTED)
        old = (SUNDAY_21 - timedelta(days=40)).timestamp()
        os.utime(otonom.TOOLS_DIR / "cikti" / "koordinator" / "beklenen_turlar.csv", (old, old))
        self.assertEqual(otonom.robot_tours_line(SUNDAY_21),
                         "⚠️ Robot turları: doğrulanmadı, beklenen_turlar.csv 40 günlük")

    def test_a_sunday_night_turn_that_started_after_midnight(self):
        monday = datetime(2026, 12, 7, 21, 0, tzinfo=ISTANBUL)
        sunday_night = "gorev,dakika,saatler,gunler\npazar-gecesi,30,23,0\n"
        _tour_files(sunday_night, ["- 07.12.2026 00:05 Robot turu (pazar-gecesi) turu başladı"])
        self.assertEqual(otonom.robot_tours_line(monday),
                         "✅ Robot turları: son 26 saatte beklenen 1, eksik 0 (son: 07.12 00:05)")
        _tour_files(sunday_night, ["- 07.12.2026 00:16 Robot turu (pazar-gecesi) turu başladı"])  # 46 min late
        self.assertEqual(otonom.robot_tours_line(monday),
                         "⚠️ Robot turu eksik: 1 (son: 07.12 00:16) · son 26 saatte beklenen 1: "
                         "pazar-gecesi 06.12 23:30")

    def test_the_21_00_summary_carries_the_line_next_to_the_stale_record_note(self):
        _tour_files(TOURS, STARTED)
        otonom.day_file().write_text(json.dumps({"day": "2026-12-03", "next": "eski is"}), encoding="utf-8")
        with mock.patch("core.reports.slo.measure", return_value=SLO), \
                mock.patch.object(otonom, "LOG_DIR", otonom.TOOLS_DIR):
            lines = otonom.build_summary(SUNDAY_21).splitlines()
        self.assertIn(otonom.robot_tours_line(SUNDAY_21), lines)
        self.assertIn("Yarın sıradaki iş: eski is (⚠️ kayıt 03.12 tarihli, güncel değil)", lines)
        self.assertTrue(any(line.startswith("⚠️ Robot turu eksik: 2 (son: 06.12 07:12)") for line in lines))



if __name__ == "__main__":
    unittest.main()
