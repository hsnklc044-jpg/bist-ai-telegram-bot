"""/otonom_dur, /otonom_devam and the 21:00 summary (10.11.2026)."""

import asyncio
import json
import unittest
from datetime import datetime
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

    def test_an_install_after_the_log_rotated_is_seen(self):
        """S178 (15.12.2026): the log rotated at 03:55 and the previous version's start line stayed in
        quantbist.log.1; the 21:04 summary said 'Bugün kurulum yok.' although v0.99.181 was installed at 20:47."""
        logs = otonom.TOOLS_DIR
        logs.mkdir(parents=True, exist_ok=True)
        (logs / "quantbist.log.2").write_text(LOG[0] + "\n", encoding="utf-8")
        (logs / "quantbist.log.1").write_text(LOG[1] + "\n", encoding="utf-8")
        (logs / "quantbist.log").write_text(LOG[2] + "\n", encoding="utf-8")
        with mock.patch("core.reports.slo.measure", return_value=SLO), \
                mock.patch.object(otonom, "LOG_DIR", logs):
            text = otonom.build_summary(NOW)
        self.assertNotIn("Bugün kurulum yok.", text)
        self.assertIn("v0.99.113 (17:44)", text)

    @staticmethod
    def _start(stamp: str, version: str) -> str:
        return f"{stamp},1 | INFO | bot.application | QuantBIST v{version} Telegram bot started (x).\n"

    def _summary(self, logs) -> str:
        with mock.patch("core.reports.slo.measure", return_value=SLO), \
                mock.patch.object(otonom, "LOG_DIR", logs):
            return otonom.build_summary(NOW)

    def test_every_rotated_log_is_read(self):
        """Independent audit 23.12 (S178): only the constant was pinned; a loop that skips one backup stayed green.
        Each backup in turn holds the only earlier start line, so skipping any of them hides the install."""
        for n in range(1, otonom.ROTATED_LOGS + 1):
            with self.subTest(backup=n):
                logs = otonom.TOOLS_DIR / f"tek_{n}"
                logs.mkdir(parents=True)
                (logs / f"quantbist.log.{n}").write_text(self._start("2026-11-09 20:00:00", "0.99.112"), encoding="utf-8")
                (logs / "quantbist.log").write_text(self._start("2026-11-10 17:44:22", "0.99.113"), encoding="utf-8")
                self.assertIn("v0.99.113 (17:44)", self._summary(logs))

    def test_the_rotated_logs_are_read_oldest_first(self):
        """Independent audit 23.12 (S178): reading the backups newest first stayed green but, on a day with only a
        restart of the version installed the day before, reported a false install."""
        logs = otonom.TOOLS_DIR / "sira"
        logs.mkdir(parents=True)
        for n in range(otonom.ROTATED_LOGS, 0, -1):  # .5 oldest (v0.99.109, 05.11) … .1 newest (v0.99.113, 09.11)
            version = f"0.99.{114 - n}"
            (logs / f"quantbist.log.{n}").write_text(self._start(f"2026-11-{10 - n:02d} 20:45:00", version), encoding="utf-8")
        (logs / "quantbist.log").write_text(self._start("2026-11-10 07:00:00", "0.99.113"), encoding="utf-8")
        self.assertIn("Bugün kurulum yok.", self._summary(logs))

    def test_the_previous_start_line_can_be_older_than_the_newest_backup(self):
        """Independent audit 23.12 (S178, T1): the bot can write a whole 5 MB file without a restart. Reading only the
        newest backup then hid the install again, and every test above stayed green."""
        for n in range(2, otonom.ROTATED_LOGS + 1):
            with self.subTest(previous_start_in=n):
                logs = otonom.TOOLS_DIR / f"bos_{n}"
                logs.mkdir(parents=True)
                for quiet in range(1, n):
                    (logs / f"quantbist.log.{quiet}").write_text(
                        "2026-11-10 03:00:00,1 | INFO | bot.scheduler | no start line here\n", encoding="utf-8")
                (logs / f"quantbist.log.{n}").write_text(self._start("2026-11-09 20:00:00", "0.99.112"), encoding="utf-8")
                (logs / "quantbist.log").write_text(self._start("2026-11-10 17:44:22", "0.99.113"), encoding="utf-8")
                self.assertIn("v0.99.113 (17:44)", self._summary(logs))

    def test_every_log_file_is_read_once_and_in_order(self):
        """Independent audit 23.12 (S178, T2 and T3): a wrong order among .2-.5 and a file read twice stayed green.
        Every file holds two installs of the same day, so either one changes the list of installs."""
        logs = otonom.TOOLS_DIR / "bir_kez"
        logs.mkdir(parents=True)
        names = [f"quantbist.log.{n}" for n in range(otonom.ROTATED_LOGS, 0, -1)] + ["quantbist.log"]  # oldest first
        expected = []
        for i, name in enumerate(names):
            starts = [(f"0.99.{100 + 2 * i + k}", f"{8 + i:02d}:{10 + k}") for k in (0, 1)]
            (logs / name).write_text("".join(self._start(f"2026-11-10 {at}:00", v) for v, at in starts), encoding="utf-8")
            expected += [f"• v{v} ({at})" for v, at in starts]
        listed = [line.split(":", 2) for line in self._summary(logs).splitlines() if line.startswith("• v")]
        self.assertEqual([":".join(part[:2]) for part in listed], expected[1:])  # the first start has none before it

    def test_the_summary_reads_as_many_rotated_logs_as_the_logger_keeps(self):
        """Merkez 17.12 (S178): if backupCount changed alone, the summary would silently read too few files."""
        import re
        from pathlib import Path

        source = (Path(otonom.__file__).parent / "infrastructure" / "logger.py").read_text(encoding="utf-8")
        self.assertEqual([int(n) for n in re.findall(r"backupCount=(\d+)", source)], [otonom.ROTATED_LOGS])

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

    monkeypatch.setattr(s4_decision, "run", lambda day, problems=None: [])
    asyncio.run(scheduler.otonom_summary_job(context))
    assert (tmp_path / "haftalik_slo" / "2026-11-14.txt").read_text(encoding="utf-8") == \
        "ROBOT · 14.11\nSLO serisi: 1/4\n"
    bot.send_message.assert_awaited_once()


def test_the_s4_decision_and_s5_notice_follow_the_summary(tmp_path, monkeypatch):
    """K-93: the first decision / S5 notice go out after the summary; a failing check never stops it.
    A5 (23.12.2026): run gives (record, text) pairs; a sent one gets its marker beside the record."""
    from bot import scheduler
    from core.reports import s4_decision

    monkeypatch.setattr(otonom, "build_summary", lambda now: "ROBOT")
    monkeypatch.setattr(scheduler, "now_istanbul", lambda: NOW)
    records = (tmp_path / "s4_ilk_karar.json", tmp_path / "s5_bildirim.json")
    monkeypatch.setattr(s4_decision, "run", lambda day, problems=None: [
        (records[0], "📏 S4 canlı ölçüm: ilk karar"), (records[1], "🔔 Kural anlamlı çıktı")])
    bot = SimpleNamespace(send_message=mock.AsyncMock())
    context = SimpleNamespace(job=SimpleNamespace(chat_id=42), bot=bot)
    asyncio.run(scheduler.otonom_summary_job(context))
    assert [c.args[1] for c in bot.send_message.await_args_list] == \
        ["ROBOT", "📏 S4 canlı ölçüm: ilk karar", "🔔 Kural anlamlı çıktı"]
    assert sorted(p.name for p in tmp_path.glob("*.gonderildi")) == ["s4_ilk_karar.json.gonderildi",
                                                                     "s5_bildirim.json.gonderildi"]

    def broken(day, problems=None):
        raise RuntimeError("veri yok")

    monkeypatch.setattr(s4_decision, "run", broken)
    bot.send_message.reset_mock()
    asyncio.run(scheduler.otonom_summary_job(context))
    assert [c.args[1] for c in bot.send_message.await_args_list] == ["ROBOT"]


@pytest.mark.parametrize("now", [NOW, SATURDAY])
def test_a_summary_that_cannot_be_built_does_not_stop_the_s4_decision(now, tmp_path, monkeypatch, caplog):
    """S226: the job ended there, so that evening's decision was not computed. One line tells that the summary is
    missing; the error's own text stays in the log and no broken text is saved as the week's table."""
    from bot import scheduler
    from core.reports import s4_decision

    def broken(now):
        raise RuntimeError("gizli ayrıntı")

    days = []
    monkeypatch.setattr(otonom, "build_summary", broken)
    monkeypatch.setattr(otonom, "WEEKLY_DIR", tmp_path / "haftalik_slo")
    monkeypatch.setattr(scheduler, "now_istanbul", lambda: now)
    monkeypatch.setattr(scheduler, "_weekly_series_lines", lambda now: ["SLO serisi: 1/4"])
    record = tmp_path / "s4_ilk_karar.json"
    monkeypatch.setattr(s4_decision, "run", lambda day, problems=None: days.append(day) or [(record, "📏 ilk karar")])
    bot = SimpleNamespace(send_message=mock.AsyncMock())
    context = SimpleNamespace(job=SimpleNamespace(chat_id=42), bot=bot)
    asyncio.run(scheduler.otonom_summary_job(context))
    assert days == [now.date()]
    summary, decision = [c.args[1] for c in bot.send_message.await_args_list]
    assert "özeti hazırlanamadı (RuntimeError)" in summary and "gizli" not in summary
    assert ("SLO serisi: 1/4" in summary) == (now.weekday() == 5)
    assert decision == "📏 ilk karar"
    assert (tmp_path / "s4_ilk_karar.json.gonderildi").exists()
    assert not (tmp_path / "haftalik_slo").exists()
    assert [r.levelname for r in caplog.records if "Autonomous summary failed" in r.message] == ["ERROR"]



if __name__ == "__main__":
    unittest.main()
