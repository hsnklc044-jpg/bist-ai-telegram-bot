"""Audit B-041 (28.11.2026; KARARLAR 16 (2), SOZLER Z17): no watchdog started a bot that had died, so the 20:00
check, the 21:00 summary and the backups did not run until someone started it by hand (16.11 23:01 -> 23:20). The
bot's task restarts only a start that failed, not a bot that ended later.

The hourly updater is now also the bot's watchdog. The bot counts as dead only when no bot process runs AND its
newest heartbeat (logs/heartbeats.csv, every 5 min) is older than 10 minutes or missing: a process query that failed
once never starts a second bot, and a PC waking from sleep keeps its running bot. A dead bot is started again
through its task (start_bot: never a second copy) and the owner is told in one line. A manual "--no-restart" run
never starts it. No process, task or network is touched: they are replaced. Written before the fix: red first."""

import importlib.util
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("guncelle_b041", ROOT / "scripts" / "guncelle.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


class Updater:
    """One hourly run inside the report window (so it stops right after the watchdog, before GitHub)."""

    def __init__(self, tmp: Path, monkeypatch, processes=(), beat_minutes_ago=None, starts=True):
        self.started, self.notified = 0, []
        self.starts = starts
        project = tmp / "proj"
        (project / "core").mkdir(parents=True)
        (project / "core" / "__init__.py").write_text('__version__ = "1.0.0"\n', encoding="utf-8")
        if beat_minutes_ago is not None:
            (project / "logs").mkdir()
            beat = datetime.now().astimezone() - timedelta(minutes=beat_minutes_ago)
            (project / "logs" / "heartbeats.csv").write_text(
                f"zaman,pid\n{(beat - timedelta(minutes=5)).isoformat(timespec='seconds')},16000\n"
                f"{beat.isoformat(timespec='seconds')},16000\n", encoding="utf-8")
        monkeypatch.setattr(g, "PROJECT", project)
        monkeypatch.setattr(g, "HOME", tmp)
        monkeypatch.setattr(g, "AUTO", tmp / "otomasyon")
        monkeypatch.setattr(g, "report_window", lambda now: True)
        monkeypatch.setattr(g, "bot_processes", lambda: list(processes))
        monkeypatch.setattr(g, "start_bot", self.start_bot)
        monkeypatch.setattr(g, "notify", self.notify)

    def start_bot(self) -> bool:
        self.started += 1
        return self.starts

    def notify(self, summary: str) -> bool:
        self.notified.append(summary)
        return True

    def run(self, *argv: str) -> "Updater":
        g._main(list(argv))
        return self


def test_a_dead_bot_is_started_again_and_the_owner_is_told(tmp_path, monkeypatch):
    u = Updater(tmp_path, monkeypatch, beat_minutes_ago=30).run()
    assert u.started == 1
    assert len(u.notified) == 1 and u.notified[0].startswith("BEKÇİ: bot çalışmıyordu")
    assert "yeniden başlatıldı" in u.notified[0]


def test_no_heartbeat_file_and_no_process_is_a_dead_bot_too(tmp_path, monkeypatch):
    u = Updater(tmp_path, monkeypatch).run()
    assert u.started == 1
    assert "nabız kaydı yok" in u.notified[0]


def test_a_restart_that_did_not_take_is_told_as_such(tmp_path, monkeypatch):
    u = Updater(tmp_path, monkeypatch, beat_minutes_ago=30, starts=False).run()
    assert u.started == 1
    assert "yeniden başlatılamadı" in u.notified[0]


def test_a_running_bot_is_left_alone(tmp_path, monkeypatch):
    u = Updater(tmp_path, monkeypatch, processes=[16000], beat_minutes_ago=30).run()
    assert (u.started, u.notified) == (0, [])


def test_no_process_seen_but_a_fresh_heartbeat_is_not_restarted(tmp_path, monkeypatch):
    # a process query that failed once: the bot beat 2 minutes ago, so it runs
    u = Updater(tmp_path, monkeypatch, beat_minutes_ago=2).run()
    assert (u.started, u.notified) == (0, [])


def test_a_manual_no_restart_run_never_starts_the_bot(tmp_path, monkeypatch):
    u = Updater(tmp_path, monkeypatch, beat_minutes_ago=30).run("--no-restart")
    assert (u.started, u.notified) == (0, [])
