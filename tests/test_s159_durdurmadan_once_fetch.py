"""KUSURLAR S159 (08.12.2026): the updater stopped the bot before `git fetch`.

guncelle_20261208-2040.log: 20:46:47 the "QuantBIST Bot" task was stopped, 20:46:58 `git fetch` ended 128 (Could not
resolve host: github.com), 20:46:59 the bot was started again, "KURULMADI: git fetch başarısız". Nothing was
installed, yet heartbeats.csv has a gap of 6 min 36 s (pid 18572 last 20:45:41, pid 31420 first 20:52:17).

Now everything that decides whether the clone can move runs while the bot still runs: the branch, a clean tree,
`git fetch` and the fast-forward check (`git merge-base --is-ancestor HEAD <sha>`). The bot is stopped only when the
install is certain; after the stop only `git merge --ff-only` runs. A failed fetch, a commit that cannot be
fast-forwarded to and "nothing new" never stop the bot; a merge that still fails after the stop starts the old
version again as before (merkez 08.12, K-118: tests a, b, c). Git, the bot, the network and the copies are replaced;
the folders are temporary. Written before the fix: red first."""

import importlib.util
import io
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("guncelle_s159", ROOT / "scripts" / "guncelle.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

SHA = "c" * 40
OLD = "0" * 40
NO_HOST = "fatal: unable to access 'https://github.com/x.git/': Could not resolve host: github.com"


def release_zip(version: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("bist-ai-telegram-bot-x/core/__init__.py", f'__version__ = "{version}"\n')
    return buf.getvalue()


class Updater:
    """One hourly run that may restart the bot (no --no-restart), in a git clone at v1.0.0. `events` keeps the order
    of the git steps and of the bot's stops and starts. The exit code of a git step is set per step."""

    def __init__(self, tmp: Path, monkeypatch, version: str = "1.0.1", half_merge: bool = False, **codes: int):
        self.version, self.half_merge = version, half_merge
        self.codes = {"fetch": codes.get("fetch", 0), "merge-base": codes.get("ancestor", 0),
                      "merge": codes.get("merge", 0)}
        self.events, self.notified, self.git, self.moved = [], [], [], False
        self.project = tmp / "proj"
        (self.project / "core").mkdir(parents=True)
        (self.project / ".git").mkdir()
        (self.project / "core" / "__init__.py").write_text('__version__ = "1.0.0"\n', encoding="utf-8")
        monkeypatch.setattr(g, "PROJECT", self.project)
        monkeypatch.setattr(g, "HOME", tmp)
        monkeypatch.setattr(g, "AUTO", tmp / "otomasyon")
        monkeypatch.setattr(g, "closed_hour", lambda now, start=True: None)  # S140: the real clock never decides
        monkeypatch.setattr(g, "gate_approved", lambda sha: True)  # S140: the gate recorded the commit
        monkeypatch.setattr(g, "watch_bot", lambda: None)  # B-041's watchdog: the bot runs
        monkeypatch.setattr(g, "with_network", lambda fn, sleep=None: SHA)
        monkeypatch.setattr(g, "fetch", self.fetch)
        monkeypatch.setattr(g, "run", self.run)
        monkeypatch.setattr(g, "robocopy", lambda src, dst, xf, xd: None)
        monkeypatch.setattr(g, "locks_differ", lambda a, b: False)
        monkeypatch.setattr(g, "stop_bot", lambda: self.events.append("stop"))
        monkeypatch.setattr(g, "start_bot", self.start_bot)
        monkeypatch.setattr(g, "notify", self.notify)

    def fetch(self, url: str) -> bytes:
        if url == g.version_url(SHA):
            return f'__version__ = "{self.version}"\n'.encode()
        if url == g.zip_url(SHA):
            return release_zip(self.version)
        raise AssertionError(f"beklenmeyen adres: {url}")

    def run(self, cmd, cwd, timeout=900):
        if cmd[0] != "git":  # backup, ruff, pytest: all pass
            return subprocess.CompletedProcess(cmd, 0, "1 passed in 0.1s\n", "")
        step = cmd[1]
        self.events.append(f"git {step}")
        self.git.append(cmd[1:])
        code = self.codes.get(step, 0)
        out = {"rev-parse": (SHA if self.moved else OLD) + "\n", "branch": g.BRANCH + "\n"}.get(step, "")
        err = NO_HOST if step == "fetch" and code else ""
        if step == "merge" and (code == 0 or self.half_merge):
            # the clone moved, or (half_merge) the checkout stopped halfway: either way new files are in the folder
            (self.project / "core" / "__init__.py").write_text(f'__version__ = "{self.version}"\n', encoding="utf-8")
        if step == "merge" and code == 0:
            self.moved = True  # S228: HEAD is the release from here on
        if step == "reset":  # git reset --hard <old>: the old commit's files again
            (self.project / "core" / "__init__.py").write_text('__version__ = "1.0.0"\n', encoding="utf-8")
        return subprocess.CompletedProcess(cmd, code, out, err)

    def start_bot(self) -> bool:
        self.events.append("start")
        return True

    def notify(self, summary: str) -> bool:
        self.notified.append(summary)
        return True

    def bot(self) -> list[str]:
        return [e for e in self.events if e in ("stop", "start")]

    def installed(self) -> str:
        return g.version_of((self.project / "core" / "__init__.py").read_text(encoding="utf-8"))


def summary(capsys) -> str:
    return capsys.readouterr().out.split("ÖZET: ")[-1].strip()


def test_an_offline_fetch_never_stops_the_bot(tmp_path, monkeypatch, capsys):
    # (a) 08.12 20:46: git fetch -> 128, Could not resolve host
    u = Updater(tmp_path, monkeypatch, fetch=128)

    assert g._main([]) == 1
    told = summary(capsys)
    assert u.bot() == []  # never stopped, so never restarted: no heartbeat gap
    assert "git merge" not in u.events
    assert told.startswith("KURULMADI") and "git fetch başarısız" in told and "v1.0.0 çalışmaya devam ediyor" in told
    assert u.installed() == "1.0.0"


def test_a_commit_that_cannot_be_fast_forwarded_never_stops_the_bot(tmp_path, monkeypatch, capsys):
    # (b) the green commit is not a descendant of the installed one: --ff-only would refuse it after the stop
    u = Updater(tmp_path, monkeypatch, ancestor=1, merge=1)

    assert g._main([]) == 1
    told = summary(capsys)
    assert u.bot() == []
    assert "git merge" not in u.events  # decided by the fast-forward check, not by a merge attempt
    assert "git merge-base" in u.events
    assert told.startswith("KURULMADI") and "ileri sarılamaz" in told
    assert u.installed() == "1.0.0"


def test_nothing_new_never_stops_the_bot(tmp_path, monkeypatch, capsys):
    u = Updater(tmp_path, monkeypatch, version="1.0.0")

    assert g._main([]) == 0
    assert summary(capsys).startswith("GÜNCEL")
    assert u.events == []  # not even a git step


def test_no_network_at_github_never_stops_the_bot(tmp_path, monkeypatch, capsys):
    u = Updater(tmp_path, monkeypatch)

    def offline(fn, sleep=None):
        raise g.NoNetwork("getaddrinfo failed")

    monkeypatch.setattr(g, "with_network", offline)

    assert g._main([]) == 1
    assert summary(capsys).startswith("BAĞLANTI YOK")
    assert u.events == []


def test_a_real_update_fetches_first_then_stops_moves_and_restarts(tmp_path, monkeypatch, capsys):
    u = Updater(tmp_path, monkeypatch)

    assert g._main([]) == 0
    told = summary(capsys)
    at = u.events.index
    assert at("git fetch") < at("git merge-base") < at("stop") < at("git merge") < at("start")
    assert u.bot() == ["stop", "stop", "start"]  # as before: stopped once more after the move, then started
    assert told.startswith("KURULDU: v1.0.0 → v1.0.1") and "bot yeniden başlatıldı" in told
    assert u.installed() == "1.0.1"


def test_a_merge_that_still_fails_after_the_stop_starts_the_old_version(tmp_path, monkeypatch, capsys):
    # (c) today's safe return is kept: the check passed, the merge after the stop did not
    u = Updater(tmp_path, monkeypatch, merge=1)

    assert g._main([]) == 1
    told = summary(capsys)
    assert u.bot() == ["stop", "start"]
    assert told.startswith("KURULMADI") and "ileri sarılamadı" in told and "v1.0.0 çalışmaya devam ediyor" in told
    assert u.installed() == "1.0.0"


def test_a_merge_that_stops_halfway_after_the_stop_is_reset_before_the_old_bot_starts(tmp_path, monkeypatch, capsys):
    # merkez review of 350d920 (09.12.2026): on Windows a locked file can stop the checkout halfway. Starting the old
    # bot on that mixed tree leaves every later run at "local changes" until a manual repair (an S3 intervention).
    u = Updater(tmp_path, monkeypatch, merge=1, half_merge=True)

    assert g._main([]) == 1
    at = u.events.index
    assert at("stop") < at("git merge") < at("git reset") < at("start")
    assert ["reset", "--hard", OLD] in u.git
    assert u.installed() == "1.0.0"  # the old bot starts from the old commit's files
    assert summary(capsys).startswith("KURULMADI")


def test_a_halfway_merge_is_reset_in_a_no_restart_run_too(tmp_path, monkeypatch, capsys):
    u = Updater(tmp_path, monkeypatch, merge=1, half_merge=True)

    assert g._main(["--no-restart"]) == 1
    assert u.bot() == []
    assert ["reset", "--hard", OLD] in u.git and u.installed() == "1.0.0"
    assert summary(capsys).startswith("KURULMADI")
