"""Audit B-061 (KARARLAR 16 (2), 29.11.2026): a release that failed its trial copy is not tested again every hour.

Audit report 28.11 B-061 (guncelle.py, bildir.py:30): when the newest green commit failed the trial copy, the hourly
updater downloaded and tested the same commit again each hour and sent the same "KURULMADI" message each time
(21.11: 11 identical messages). Now the failed commit (its SHA, so a later commit with the same version number is
still tested) is remembered next to the lock and logs; the next runs end quietly with "ATLANDI" until a newer green
commit appears. The owner hears about the failure once.

bildir.py also sent every updater message to the outbox journal as "günlük rapor" (send_telegram's default
source); the updater's messages are now recorded as "güncelleyici" (core.infrastructure.outbox.SOURCES).
"""

import importlib.util
import io
import subprocess
import types
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("guncelle_b061", ROOT / "scripts" / "guncelle.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

SHA = "a" * 40
NEXT_SHA = "b" * 40


def release_zip(version: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("bist-ai-telegram-bot-x/core/__init__.py", f'__version__ = "{version}"\n')
    return buf.getvalue()


class Updater:
    """The updater with the network, the copies and the subprocesses replaced; the folders are temporary."""

    def __init__(self, tmp: Path, monkeypatch, version: str = "1.0.1"):
        self.version, self.sha = version, SHA
        self.commands, self.notified = [], []
        project = tmp / "proj"
        (project / "core").mkdir(parents=True)
        (project / "core" / "__init__.py").write_text('__version__ = "1.0.0"\n', encoding="utf-8")
        monkeypatch.setattr(g, "PROJECT", project)
        monkeypatch.setattr(g, "HOME", tmp)
        monkeypatch.setattr(g, "AUTO", tmp / "otomasyon")
        monkeypatch.setattr(g, "closed_hour", lambda now, start=True: None)  # S140: the real clock never decides
        monkeypatch.setattr(g, "gate_approved", lambda sha: True)  # S140: the gate recorded the commit
        monkeypatch.setattr(g, "with_network", lambda fn, sleep=None: self.sha)
        monkeypatch.setattr(g, "fetch", self.fetch)
        monkeypatch.setattr(g, "run", self.run)
        monkeypatch.setattr(g, "robocopy", lambda src, dst, xf, xd: None)
        monkeypatch.setattr(g, "locks_differ", lambda a, b: False)
        self.delivered = True
        monkeypatch.setattr(g, "notify", self.notify)

    def notify(self, summary: str) -> bool:
        self.notified.append(summary)
        return self.delivered

    def fetch(self, url: str) -> bytes:
        if url == g.version_url(self.sha):
            return f'__version__ = "{self.version}"\n'.encode()
        if url == g.zip_url(self.sha):
            return release_zip(self.version)
        raise AssertionError(f"beklenmeyen adres: {url}")

    def run(self, cmd, cwd, timeout=900):
        self.commands.append(cmd)
        if "pytest" in cmd:  # the trial copy fails
            return subprocess.CompletedProcess(cmd, 1, "FAILED tests/test_x.py::test_y - boom\n1 failed in 1.0s\n", "")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    def tests_run(self) -> int:
        return sum("pytest" in c for c in self.commands)


def summary(capsys) -> str:
    return capsys.readouterr().out.split("ÖZET: ")[-1].strip()


def test_a_failed_release_is_reported_once_and_not_tested_again(tmp_path, monkeypatch, capsys):
    u = Updater(tmp_path, monkeypatch)

    assert g._main(["--no-restart"]) == 1
    first = summary(capsys)
    assert first.startswith("KURULMADI: v1.0.1 deneme kopyasında başarısız")
    assert "bu commit yeniden denenmeyecek" in first  # the owner is told that a new commit is needed
    assert u.tests_run() == 1 and u.notified == [first]

    u.commands.clear()
    assert g._main(["--no-restart"]) == 0
    second = summary(capsys)
    assert second.startswith("ATLANDI: v1.0.1 (aaaaaaa)")
    assert u.commands == []  # no backup, no download test, no pytest
    assert u.notified == [first]  # quiet: the owner already knows
    assert not g.should_notify(second)


def test_a_newer_green_commit_is_tested_again(tmp_path, monkeypatch, capsys):
    u = Updater(tmp_path, monkeypatch)
    g._main(["--no-restart"])
    capsys.readouterr()

    u.sha = NEXT_SHA  # same version number, new commit: it may carry the fix
    assert g._main(["--no-restart"]) == 1
    assert summary(capsys).startswith("KURULMADI")
    assert u.tests_run() == 2 and len(u.notified) == 2


def test_a_failure_whose_message_was_not_sent_is_tested_and_told_again(tmp_path, monkeypatch, capsys):
    """Review 30.12.2026, Z1: the commit was remembered before the message was tried, so without Telegram the next run
    said "bildirildi" and the owner never heard that the release was dropped."""

    u = Updater(tmp_path, monkeypatch)
    u.delivered = False
    assert g._main(["--no-restart"]) == 1 and g._main(["--no-restart"]) == 1
    assert u.tests_run() == 2 and len(u.notified) == 2 and not g.failed_path().exists()

    u.delivered = True
    assert g._main(["--no-restart"]) == 1 and g._main(["--no-restart"]) == 0
    assert u.tests_run() == 3 and len(u.notified) == 3


def test_a_memory_that_cannot_be_written_does_not_hide_the_result(tmp_path, monkeypatch, capsys):
    u = Updater(tmp_path, monkeypatch)
    (tmp_path / "otomasyon" / g.FAILED_NAME).mkdir(parents=True)  # OSError on write

    assert g._main(["--no-restart"]) == 1
    assert u.notified[0].startswith("KURULMADI: v1.0.1 deneme kopyasında başarısız")


@pytest.mark.parametrize("bildir, sent", [(0, True), (1, False), (OSError("yok"), False),
                                          (subprocess.TimeoutExpired("bildir", 120), False)])
def test_notify_says_whether_the_message_really_went_out(monkeypatch, bildir, sent):
    """The memories of B-061 and S75 (and S140's) rest on this answer; the flow tests replace notify()."""

    def run(cmd, cwd, timeout=900):
        if isinstance(bildir, Exception):
            raise bildir
        return subprocess.CompletedProcess(cmd, bildir, "", "")

    monkeypatch.setattr(g, "run", run)
    assert g.notify("KURULMADI: x") is sent


def test_the_memory_is_read_safely(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "AUTO", tmp_path)
    assert not g.failed_before(SHA)  # no file yet
    g.remember_failed(SHA, "1.0.1")
    assert g.failed_before(SHA) and not g.failed_before(NEXT_SHA)
    g.failed_path().write_text("{bozuk", encoding="utf-8")
    assert not g.failed_before(SHA)  # a broken file means "test it", never a crash
    assert g.failed_path().parent == tmp_path  # next to the lock and logs, outside the project


def test_bildir_records_its_messages_as_the_updater(monkeypatch):
    spec_b = importlib.util.spec_from_file_location("bildir_b061", ROOT / "scripts" / "bildir.py")
    b = importlib.util.module_from_spec(spec_b)
    spec_b.loader.exec_module(b)
    sent = []
    monkeypatch.setattr(b, "require_bot_settings", lambda: types.SimpleNamespace(bot_token="t", chat_id=1))
    monkeypatch.setattr(b, "send_telegram", lambda text, token, chat, **kw: sent.append(kw))

    assert b.main(["deneme"]) == 0
    assert sent == [{"source": "güncelleyici"}]

    from core.infrastructure import outbox

    assert "güncelleyici" in outbox.SOURCES
