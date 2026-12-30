"""B-005 (denetim 28.11.2026, Yüksek), part 2: the updater's install flow (`scripts/guncelle.py` main/_main) ran in no test.

The updater is the code that replaces the live bot every hour from 07:40. Its pieces are tested (test_guncelle.py:
versions, the green commit, apply_git, rollback_git, the network wait ...); the order in which `_main` combines them
and what it does when a step fails was not. A wrong order stops the live bot before the new code was proven; a lost
rollback leaves the PC without a bot.

`main()` is run for real. Outside it everything is fake: the paths are a temporary folder, GitHub (`latest_green`,
`fetch`), `run` (backup, pip, ruff, pytest and git), `robocopy`, `stop_bot`/`start_bot`, the Telegram notice and the
clock. Every fake command is recorded in one ordered event list, and a command it does not know is an error, so a new
step cannot slip into the flow unseen. No network, no process is touched, nothing is installed.

Pinned: a step that fails before the "stage" is proven never stops the bot; the stage folder is always removed;
the order backup -> download -> stage tests -> snapshot -> stop -> apply -> stop -> start; a bot that does not start is
rolled back (git reset --hard / copy of the snapshot) and started again, and the summary says so; which outcomes go
to Telegram and which are quiet; one updater at a time (a live lock is respected, a dead or stale one is taken over,
the lock is always removed); the log file is written with the summary as its last line.
"""

import importlib.util
import io
import json
import os
import time
import zipfile
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("guncelle_flow", ROOT / "scripts" / "guncelle.py")
gun = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gun)

SHA = "c" * 40
OLD, NEW = "0.99.165", "0.99.166"
OLD_HEAD = "d" * 40
LOCK_TEXT = "1234 2026-12-02 20:40:00"


def version_file(version):
    return f'__version__ = "{version}"\n'


def release_zip(version, lock="pkg==1\n"):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        z.writestr("repo-ccccccc/core/__init__.py", version_file(version))
        z.writestr("repo-ccccccc/requirements.lock", lock)
        z.writestr("repo-ccccccc/README.md", "x")
    return buffer.getvalue()


class World:
    def __init__(self, tmp_path, monkeypatch, capsys):
        self.m, self.capsys = monkeypatch, capsys
        self.home = tmp_path / "home"
        self.project = self.home / "QuantBIST-yeni"
        self.auto = self.home / "QuantBIST_otomasyon"
        (self.project / "core").mkdir(parents=True)
        (self.project / "data").mkdir()
        (self.project / "core" / "__init__.py").write_text(version_file(OLD), encoding="utf-8")
        (self.project / "requirements.lock").write_text("pkg==1\n", encoding="utf-8")
        (self.project / ".git").mkdir()
        self.events, self.notices = [], []
        self.stage = None
        self.clock = datetime(2026, 12, 2, 20, 40)  # outside the 18:00-19:59 report window
        # scenario knobs
        self.sha = SHA
        self.network = "ok"  # "ok" | "down"
        self.latest = NEW
        self.zip_version = NEW
        self.zip_lock = "pkg==1\n"
        self.rc = {"backup": 0, "venv": 0, "pip_stage": 0, "pip_live": 0, "ruff": 0, "pytest": 0,
                   "fetch": 0, "merge": 0}
        self.pytest_out = "2069 passed, 7 skipped in 242.61s"
        self.branch, self.dirty = gun.BRANCH, ""
        self.start_results = [True]
        self.crash_in_backup = False
        self.head, self.head_after_merge = OLD_HEAD, SHA  # S228: the merge moves HEAD to the release
        self.dirty_after_merge = ""
        self.approved = True  # S140: the gate recorded this commit

    # -- fakes --------------------------------------------------------------------------------
    def proc(self, rc=0, out=""):
        return SimpleNamespace(returncode=rc, stdout=out, stderr="")

    def fake_run(self, cmd, cwd=None, timeout=900):
        self.events.append(("run", " ".join(str(c) for c in cmd)))
        text = " ".join(str(c) for c in cmd)
        if "core.backup" in text:
            if self.crash_in_backup:
                raise RuntimeError("disk yok")
            return self.proc(self.rc["backup"])
        if cmd[:4] == ["py", "-3.11", "-m", "venv"]:
            return self.proc(self.rc["venv"])
        if "-m pip install" in text:
            return self.proc(self.rc["pip_live"] if cwd == self.project else self.rc["pip_stage"])
        if "-m ruff" in text:
            return self.proc(self.rc["ruff"])
        if "-m pytest" in text:
            return self.proc(self.rc["pytest"], self.pytest_out)
        if cmd[:3] == ["git", "rev-parse", "HEAD"]:
            return self.proc(0, self.head)
        if cmd[:3] == ["git", "branch", "--show-current"]:
            return self.proc(0, self.branch)
        if cmd[:2] == ["git", "status"]:
            return self.proc(0, self.dirty)
        if cmd[:2] == ["git", "fetch"]:
            return self.proc(self.rc["fetch"])
        if cmd[:3] == ["git", "merge-base", "--is-ancestor"]:  # S159: checked before the bot is stopped
            return self.proc(0)
        if cmd[:3] == ["git", "diff", "--name-only"]:  # KARARLAR 29: what the release itself changes
            return self.proc(0, "core/__init__.py")
        if cmd[:3] == ["git", "merge", "--ff-only"]:
            if self.rc["merge"] == 0:
                self.set_live_version(NEW)
                self.head, self.dirty = self.head_after_merge, self.dirty_after_merge
            return self.proc(self.rc["merge"])
        if cmd[:3] == ["git", "reset", "--hard"]:
            assert cmd[3] == OLD_HEAD
            self.head, self.dirty = OLD_HEAD, ""
            self.set_live_version(OLD)
            return self.proc(0)
        raise AssertionError(f"unexpected command: {cmd}")

    def fake_robocopy(self, src, dst, xf, xd):
        src, dst = Path(src), Path(dst)
        self.events.append(("robocopy", f"{src.name} -> {dst.name}"))
        if dst.name.startswith("quantbist_stage_"):
            self.stage = dst
        if dst == self.project:  # copying a release (or the snapshot) over the live folder
            self.set_live_version(NEW if "onceki" not in src.name else OLD)

    def fake_fetch(self, url):
        self.events.append(("fetch", "zip" if url.endswith(".zip") else "version"))
        if url == gun.version_url(self.sha):
            return version_file(self.latest).encode()
        if url == gun.zip_url(self.sha):
            return release_zip(self.zip_version, self.zip_lock)
        raise AssertionError(f"unexpected url: {url}")

    def fake_latest_green(self, get=None):
        self.events.append(("green", ""))
        if self.network == "down":
            raise OSError("getaddrinfo failed")
        return self.sha

    def set_live_version(self, version):
        (self.project / "core" / "__init__.py").write_text(version_file(version), encoding="utf-8")

    def live_version(self):
        return gun.version_of((self.project / "core" / "__init__.py").read_text(encoding="utf-8"))

    # -- running --------------------------------------------------------------------------------
    def install(self):
        m, g = self.m, gun
        for name, value in {"PROJECT": self.project, "HOME": self.home, "AUTO": self.auto,
                            "PYTHON": self.project / ".venv" / "Scripts" / "python.exe", "LOG": []}.items():
            m.setattr(g, name, value)
        m.setattr(g, "run", self.fake_run)
        m.setattr(g, "robocopy", self.fake_robocopy)
        m.setattr(g, "fetch", self.fake_fetch)
        m.setattr(g, "latest_green", self.fake_latest_green)
        m.setattr(g, "stop_bot", lambda: self.events.append(("stop", "")))
        m.setattr(g, "start_bot", self.fake_start)
        # B-041: the updater is also the bot's watchdog; in this world the bot runs, so the watchdog stays out of it
        m.setattr(g, "bot_processes", lambda: [4242])
        m.setattr(g, "notify", lambda summary: self.notices.append(summary))
        m.setattr(g.time, "sleep", lambda s: None)  # with_network waits 30/60/120 s on a network error
        world = self

        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return world.clock  # read at call time: a test may move the clock during a run

        m.setattr(g, "datetime", Clock)

    def fake_start(self):
        self.events.append(("start", ""))
        return self.start_results.pop(0) if self.start_results else True

    def run(self, *argv):
        self.install()
        if self.approved:
            record = self.home / "QuantBIST-araclar" / "cikti" / "kapi_onay.jsonl"
            record.parent.mkdir(parents=True, exist_ok=True)
            record.write_text(json.dumps({"sha": self.sha, "durum": "onay"}) + "\n", encoding="utf-8")
        code = gun.main(list(argv))
        out = self.capsys.readouterr().out
        summary = next((ln[len("ÖZET: "):] for ln in reversed(out.splitlines()) if ln.startswith("ÖZET: ")), "")
        return code, summary

    # -- reading the record ----------------------------------------------------------------------
    def kinds(self):
        return [k for k, _ in self.events]

    def ran(self, fragment):
        return [d for k, d in self.events if k == "run" and fragment in d]

    def index_of(self, kind, detail=""):
        return next(i for i, (k, d) in enumerate(self.events) if k == kind and detail in d)

    def untouched_bot(self):
        return "stop" not in self.kinds() and "start" not in self.kinds()

    def log_text(self):
        files = sorted((self.auto / "logs").glob("guncelle_*.log"))
        return files[-1].read_text(encoding="utf-8") if files else ""


@pytest.fixture
def world(tmp_path, monkeypatch, capsys):
    return World(tmp_path, monkeypatch, capsys)


# --- nothing to install ----------------------------------------------------------------------------

def test_during_the_report_window_it_waits_and_does_not_even_ask_github(world):
    world.clock = datetime(2026, 12, 2, 18, 30)
    code, summary = world.run()

    assert code == 0 and summary.startswith("BEKLİYOR")
    assert world.events == [] and world.notices == []


def test_an_unreachable_github_is_reported_quietly_and_the_bot_is_left_alone(world):
    world.network = "down"
    code, summary = world.run()

    assert code == 1 and summary.startswith("BAĞLANTI YOK")
    assert world.kinds().count("green") == len(gun.NETWORK_WAITS) + 1  # tried again after each wait
    assert world.untouched_bot() and world.notices == []  # no network: Telegram cannot be reached either


def test_no_green_commit_is_reported_and_nothing_is_installed(world):
    world.sha = None
    world.fake_latest_green = lambda get=None: None
    code, summary = world.run()

    assert code == 1 and summary.startswith("DURDU: GitHub'da CI'ı yeşil")
    assert world.untouched_bot() and world.ran("core.backup") == []
    assert world.notices == [summary]


def test_the_same_version_is_up_to_date_and_quiet(world):
    world.latest = OLD
    code, summary = world.run()

    assert code == 0 and summary.startswith("GÜNCEL")
    assert world.ran("core.backup") == [] and world.untouched_bot() and world.notices == []


def test_an_older_version_on_github_is_never_installed(world):
    world.latest = "0.99.150"
    code, summary = world.run()

    assert code == 0 and summary.startswith("GÜNCEL") and world.untouched_bot()


# --- steps that fail before the bot is touched -------------------------------------------------------

def test_a_failed_backup_stops_before_anything_is_downloaded(world):
    world.rc["backup"] = 1
    code, summary = world.run()

    assert code == 1 and summary.startswith("DURDU: yedek alınamadı")
    assert "zip" not in [d for k, d in world.events if k == "fetch"]  # only the version was read
    assert world.untouched_bot() and not (world.home / f"QuantBIST_v{NEW}.zip").exists()
    assert world.notices == [summary]


def test_a_zip_with_the_wrong_version_is_refused(world):
    world.zip_version = "0.99.999"
    code, summary = world.run()

    assert code == 1 and summary.startswith("DURDU: indirilen zip beklenen sürüm değil")
    assert world.untouched_bot() and world.ran("-m pytest") == []


@pytest.mark.parametrize("failing", ["ruff", "pytest"])
def test_a_release_that_fails_in_the_stage_is_never_installed(world, failing):
    world.rc[failing] = 1
    world.pytest_out = "FAILED tests/test_x.py::test_a - AssertionError\n1 failed, 2068 passed in 240s"
    code, summary = world.run()

    assert code == 1 and summary.startswith(f"KURULMADI: v{NEW} deneme kopyasında başarısız")
    assert "test_x.py::test_a" in summary or failing == "ruff"  # the failed test is named in the Telegram line
    # S159: read-only git checks (fetch, merge-base) may run before; nothing is merged, reset or stopped
    assert world.untouched_bot() and world.ran("git merge ") == [] and world.ran("git reset") == []
    assert world.live_version() == OLD
    assert not world.stage.exists(), "the stage folder was left behind"
    assert world.notices == [summary]


def test_the_stage_folder_is_removed_after_a_good_run_too(world):
    world.run()

    assert world.stage is not None and not world.stage.exists()


def test_a_changed_package_list_is_proven_in_a_throwaway_venv_first(world):
    world.zip_lock = "pkg==2\n"
    code, summary = world.run()

    assert code == 0, summary
    venv, stage_pip = world.index_of("run", "py -3.11 -m venv"), world.index_of("run", "-m pip install")
    assert venv < stage_pip < world.index_of("run", "-m ruff") < world.index_of("run", "-m pytest")
    assert len(world.ran("-m pip install")) == 2  # the stage first, then the live venv
    assert world.ran("-m pip install")[0] != world.ran("-m pip install")[1]
    assert summary.count("paketler güncellendi") == 1


@pytest.mark.parametrize("knob, text", [("venv", "geçici sanal ortam kurulamadı"), ("pip_stage", "paketleri kurulamadı"),
                                        ("pip_live", "canlı ortamda paket kurulumu başarısız")])
def test_a_package_step_that_fails_leaves_the_bot_and_the_version_alone(world, knob, text):
    world.zip_lock = "pkg==2\n"
    world.rc[knob] = 1
    code, summary = world.run()

    assert code == 1 and text in summary and summary.startswith("KURULMADI")
    assert world.untouched_bot() and world.live_version() == OLD


# --- the install itself ------------------------------------------------------------------------------

def test_a_good_release_installs_in_the_one_safe_order(world):
    code, summary = world.run()

    assert code == 0, summary
    assert summary.startswith(f"KURULDU: v{OLD} → v{NEW}.") and summary.endswith("bot yeniden başlatıldı.")
    assert "2069 passed" in summary and world.live_version() == NEW
    order = [world.index_of("run", "core.backup"), world.index_of("fetch", "zip"), world.index_of("run", "-m ruff"),
             world.index_of("run", "-m pytest"), world.index_of("robocopy", "QuantBIST-yeni -> QuantBIST_onceki"),
             world.index_of("stop"), world.index_of("run", "git merge --ff-only"), world.index_of("start")]
    assert order == sorted(order), world.events
    assert world.kinds().count("stop") == 2 and world.kinds().count("start") == 1  # stopped again after the merge
    assert world.notices == [summary]


def test_the_update_runs_only_from_the_green_commit_and_only_as_a_fast_forward(world):
    world.run()

    assert world.ran("git merge ") == [f"git merge --ff-only {SHA}"]
    assert world.ran("git merge-base") == [f"git merge-base --is-ancestor HEAD {SHA}"]  # S159: before the stop
    assert world.ran("git reset") == [] and world.ran("--force") == []


def test_no_restart_leaves_the_bot_to_the_task_and_says_so(world):
    code, summary = world.run("--no-restart")

    assert code == 0 and world.untouched_bot()
    assert summary.startswith("KURULDU") and summary.endswith("ruff temiz.")


def test_an_unpacked_folder_is_updated_by_copying_not_by_git(world):
    import shutil

    shutil.rmtree(world.project / ".git")
    code, summary = world.run()

    assert code == 0, summary
    assert world.ran("git ") == []
    assert ("robocopy", "repo-ccccccc -> QuantBIST-yeni") in world.events  # the release copied over the live folder
    assert world.live_version() == NEW and world.kinds().count("start") == 1


def test_a_failed_fetch_never_touches_the_bot_and_keeps_the_old_version(world):
    world.rc["fetch"] = 1
    code, summary = world.run()

    assert code == 1 and "git fetch başarısız" in summary and summary.startswith("KURULMADI")
    assert world.live_version() == OLD
    assert world.untouched_bot()  # S159: the fetch comes before the stop
    assert world.ran("git reset") == [] and world.ran("git merge ") == []


def test_a_merge_that_fails_after_the_stop_restarts_the_old_bot_on_the_old_commit(world):
    world.rc["merge"] = 1
    code, summary = world.run()

    assert code == 1 and "ileri sarılamadı" in summary and summary.startswith("KURULMADI")
    assert world.live_version() == OLD
    assert world.kinds().count("stop") == 1 and world.kinds().count("start") == 1  # stopped, then started again
    assert world.ran("git reset") == [f"git reset --hard {OLD_HEAD}"]  # S159 review: a halfway merge is undone first


def test_local_changes_in_the_live_clone_stop_the_update_and_never_touch_the_bot(world):
    world.dirty = " M core/x.py"
    code, summary = world.run()

    assert code == 1 and "yerel değişiklik" in summary
    assert world.live_version() == OLD and world.ran("git merge ") == []
    assert world.untouched_bot()  # S159: checked before the stop


def test_another_branch_is_never_switched(world):
    world.branch = "claude/baska-dal"
    code, summary = world.run()

    assert code == 1 and "dal değiştirilmedi" in summary
    assert world.ran("git merge") == [] and world.ran("git checkout") == []


# --- the rollback -----------------------------------------------------------------------------------

def test_a_bot_that_does_not_start_is_rolled_back_and_started_again(world):
    world.start_results = [False, True]
    code, summary = world.run()

    assert code == 1
    assert summary.startswith("GERİ ALINDI") and "bot çalışıyor" in summary and "BOT KAPALI" not in summary
    assert world.ran("git reset") == [f"git reset --hard {OLD_HEAD}"]
    assert world.live_version() == OLD
    assert world.kinds().count("start") == 2 and world.kinds().count("stop") == 4
    # only reading git may follow the last start
    assert world.index_of("run", "git reset") < len(world.events) - 1 - world.kinds()[::-1].index("start")
    assert [k for k in world.kinds() if k in ("stop", "start")][-1] == "start"
    assert world.notices == [summary]


def test_when_even_the_old_bot_does_not_start_the_summary_calls_for_the_owner(world):
    world.start_results = [False, False]
    code, summary = world.run()

    assert code == 1 and summary.startswith("GERİ ALINDI")
    assert "BOT KAPALI — müdahale gerekiyor" in summary
    assert world.notices == [summary]


def test_an_unpacked_folder_is_rolled_back_from_the_snapshot(world):
    import shutil

    shutil.rmtree(world.project / ".git")
    world.start_results = [False, True]
    code, summary = world.run()

    assert code == 1 and summary.startswith("GERİ ALINDI")
    assert world.ran("git ") == [] and world.live_version() == OLD
    assert any(k == "robocopy" and "QuantBIST_onceki" in d.split(" -> ")[0] for k, d in world.events)


# --- errors, the log and the notices ------------------------------------------------------------------

def test_an_unexpected_exception_is_reported_not_swallowed(world):
    world.crash_in_backup = True
    code, summary = world.run()

    assert code == 1 and summary == "HATA: RuntimeError: disk yok"
    assert world.notices == [summary] and world.untouched_bot()


def test_the_log_file_is_written_and_ends_with_the_summary(world):
    code, summary = world.run()

    log = world.log_text()
    assert log.strip().splitlines()[-1].endswith(summary)
    assert (world.auto / "logs" / "guncelle_20261202-2040.log").exists()


@pytest.mark.parametrize("quiet", ["GÜNCEL: x", "MEŞGUL: x", "BEKLİYOR: x", "BAĞLANTI YOK: x"])
def test_quiet_outcomes_are_not_sent(quiet):
    assert gun.should_notify(quiet) is False


@pytest.mark.parametrize("loud", ["KURULDU: x", "KURULMADI: x", "DURDU: x", "GERİ ALINDI: x", "HATA: x"])
def test_every_other_outcome_is_sent(loud):
    assert gun.should_notify(loud) is True


# --- one updater at a time -------------------------------------------------------------------------------

def test_the_lock_is_removed_after_every_run(world):
    world.run()
    assert not (world.auto / "guncelle.lock").exists()

    world.rc["backup"] = 1
    world.run()
    assert not (world.auto / "guncelle.lock").exists()


def lock(world, owner="4321", age_hours=0.0):
    world.auto.mkdir(parents=True, exist_ok=True)
    path = world.auto / "guncelle.lock"
    path.write_text(f"{owner} 2026-12-02 20:00:00", encoding="utf-8")
    if age_hours:
        old = time.time() - age_hours * 3600
        os.utime(path, (old, old))
    return path


def tasklist(world, alive):
    def fake(cmd, **kwargs):
        assert cmd[0] == "tasklist"
        return SimpleNamespace(stdout="python.exe  4321 Console" if alive else "", returncode=0)

    world.m.setattr(gun.subprocess, "run", fake)


def test_a_live_lock_makes_this_run_step_aside(world):
    path = lock(world)
    tasklist(world, alive=True)
    code, summary = world.run()

    assert code == 0 and summary.startswith("MEŞGUL")
    assert world.events == []  # nothing ran
    assert path.exists(), "a lock that is not ours was removed"


def test_a_lock_of_a_dead_process_is_taken_over(world):
    lock(world)
    tasklist(world, alive=False)
    code, summary = world.run()

    assert code == 0 and summary.startswith("KURULDU")
    assert not (world.auto / "guncelle.lock").exists()


def test_a_lock_older_than_an_hour_is_taken_over_without_asking_tasklist(world):
    lock(world, age_hours=2)
    world.m.setattr(gun.subprocess, "run", lambda *a, **k: pytest.fail("tasklist asked for a stale lock"))
    code, summary = world.run()

    assert code == 0 and summary.startswith("KURULDU")


# --- the review of 30.12.2026, small gaps -----------------------------------------------------------------

def test_a_lock_with_broken_bytes_is_taken_over_instead_of_stopping_updates_for_an_hour(world):
    world.auto.mkdir(parents=True, exist_ok=True)
    (world.auto / "guncelle.lock").write_bytes(b"\xff\xfe\x00")
    code, summary = world.run()
    assert code == 0 and summary.startswith("KURULDU") and not (world.auto / "guncelle.lock").exists()


def test_a_log_that_cannot_be_written_does_not_stop_the_message(world, monkeypatch):
    real = Path.write_text

    def full_disk(self, *args, **kwargs):
        if self.name.startswith("guncelle_"):
            raise OSError("disk dolu")
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", full_disk)
    code, summary = world.run()
    assert code == 0 and world.notices == [summary]


def test_a_refusal_that_is_not_told_again_still_ends_the_log_with_the_summary(world):
    """The status tool reads the last line of the newest log."""

    def refuse(get=None):
        raise gun.GitHubRefused(403, "0", None, 60)

    world.fake_latest_green = refuse
    world.auto.mkdir(parents=True, exist_ok=True)
    (world.auto / gun.REFUSED_NAME).write_text('{"tur": "KOTA DOLU"}', encoding="utf-8")
    _, summary = world.run()

    assert summary.startswith("KOTA DOLU") and world.notices == [] and "(S75)" in world.log_text()
    assert world.log_text().strip().endswith(summary)


def test_a_watchdog_that_fails_never_stops_the_update(world):
    world.install()
    world.m.setattr(gun, "bot_processes", lambda: 1 / 0)
    world.install = lambda: None
    code, summary = world.run()
    assert code == 0 and summary.startswith("KURULDU") and "bekçi çalışamadı" in world.log_text()
