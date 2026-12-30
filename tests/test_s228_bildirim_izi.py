"""KUSURLAR S228 (a): a Telegram notice of the updater that fails left no trace in any file.

`_main` writes logs/guncelle_<time>.log and sends the notice after that, so "Telegram'a bildirilemedi" went only to a
console nobody sees. Now the failure is in the run's log: the exception's type or the HTTP status and nothing else
(never the URL, the token, the chat id or the text around them). The summary stays the last line: the status tools
read it there. Written before the fix: red first."""

import subprocess
from types import SimpleNamespace

import pytest

from tests.test_b005_guncelleyici_akisi import World, gun

REAL_NOTIFY = gun.notify
# Built at run time, as tests/test_repo_secrets.py asks: no token-shaped string may sit in a tracked file.
TOKEN = "123456789" + ":" + "AA" + "FAKE" * 8
CHAT = "777000777"
URL = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
TRACE = "Traceback (most recent call last):\n  File \"bildir.py\", line 40, in main\n"


class Notices(World):
    """b005's world with the real notify(); bildir.py's own run is played, and logged as run() logs it."""

    def __init__(self, *args):
        super().__init__(*args)
        self.bildir = SimpleNamespace(returncode=0, stdout="", stderr="")

    def install(self):
        super().install()
        self.m.setattr(gun, "notify", REAL_NOTIFY)

    def fake_run(self, cmd, cwd=None, timeout=900):
        if not str(cmd[1]).endswith("bildir.py"):
            return super().fake_run(cmd, cwd, timeout)
        if isinstance(self.bildir, Exception):
            raise self.bildir
        gun.log(f"$ bildir.py -> {self.bildir.returncode}")
        gun.LOG.extend("    " + x for x in self.bildir.stderr.splitlines())
        return self.bildir


@pytest.fixture
def world(tmp_path, monkeypatch, capsys):
    return Notices(tmp_path, monkeypatch, capsys)


def failed(stderr, code=1):
    return SimpleNamespace(returncode=code, stdout="", stderr=stderr)


@pytest.mark.parametrize("bildir, reason", [
    (failed(TRACE + "core.reports.daily.TelegramSendError: Telegram HTTP 401: Unauthorized\n"), "TelegramSendError, HTTP 401"),
    (failed(TRACE + f"httpx.ConnectError: [Errno 11001] getaddrinfo failed {URL}\n"), "ConnectError"),
    (failed(TRACE + "ConnectionError: Telegram HTTP 502\n"), "ConnectionError, HTTP 502"),
    (failed(TRACE + f"RuntimeError: chat {CHAT}\n{URL}\nson satır\n"), "RuntimeError"),
    (failed(f"{URL} {CHAT}\n", code=2), "çıkış kodu 2"),
    (failed("", code=1), "çıkış kodu 1"),
    (subprocess.TimeoutExpired([URL, CHAT], 120), "TimeoutExpired"),
    (OSError(f"{URL} {CHAT}"), "OSError"),
])
def test_a_failed_notice_is_in_the_runs_log_without_any_secret(world, bildir, reason):
    world.bildir = bildir
    code, summary = world.run()
    lines = world.log_text().splitlines()

    assert code == 0 and summary.startswith("KURULDU")  # a lost notice never changes the install's result
    assert [x.split("] ", 1)[1] for x in lines if "bildirilemedi" in x] == [f"Telegram'a bildirilemedi: {reason}"]
    assert lines[-1].endswith(summary)
    for secret in (TOKEN, TOKEN.split(":")[1], CHAT, "api.telegram.org"):
        assert secret not in "\n".join(lines)


def test_a_notice_that_went_out_leaves_the_log_as_it_was(world):
    code, summary = world.run()
    assert code == 0 and "bildir" not in world.log_text()
    assert world.log_text().strip().endswith(summary)


def test_the_watchdogs_lost_notice_is_in_the_log_too(world, monkeypatch):
    monkeypatch.setattr(gun, "watch_bot", lambda: "BEKÇİ: bot çalışmıyordu")
    world.bildir = failed(TRACE + f"httpx.ReadTimeout: {URL}\n")
    world.latest = "0.99.165"  # nothing new: the run itself sends nothing
    code, summary = world.run()

    assert summary.startswith("GÜNCEL") and "Telegram'a bildirilemedi: ReadTimeout" in world.log_text()
    assert TOKEN not in world.log_text() and world.log_text().strip().endswith(summary)


def test_the_log_is_on_the_disk_before_the_notice_is_tried(world):
    seen = []
    real = world.fake_run

    def run(cmd, cwd=None, timeout=900):
        if str(cmd[1]).endswith("bildir.py"):
            seen.append(world.log_text())
        return real(cmd, cwd, timeout)

    world.fake_run = run
    _, summary = world.run()
    assert len(seen) == 1 and seen[0].strip().endswith(summary)
