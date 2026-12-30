"""The updater's own rollback did not read its result (open doubt of the second read, 30.12.2026).

When the new version does not start, `git reset --hard <old>` puts the old one back. Its exit code was ignored: with a
locked file or a leftover index.lock the folder kept the new version, and the owner read "GERİ ALINDI ... geri yüklendi".
Now that sentence needs a reset that ended 0 AND a HEAD that is the old commit. Anything else is "GERİ ALINAMADI" with
the version that really is in the folder; the bot is started in every case, before git is asked anything more. b005's
world, and real git for the reset. Written before the fix: red first."""

import shutil
import subprocess

import pytest

from tests.test_b005_guncelleyici_akisi import NEW, OLD, OLD_HEAD, SHA, World, gun
from tests.test_s159_sifirlama_denetimi import Clone, git

CLOSED = "BOT KAPALI, elle bakılmalı."
TIMEOUT = subprocess.TimeoutExpired("git", 900)


class Rollback(World):
    """The new bot does not start. `reset`: what git reset does ("works", an exit code, an exception, "lies": 0 with
    HEAD where it was); `asked`: what git rev-parse answers after the reset (None: the truth)."""

    def __init__(self, *args):
        super().__init__(*args)
        self.start_results = [False, True]
        self.reset, self.asked, self.at, self.tried = "works", None, OLD_HEAD, False

    def fake_run(self, cmd, cwd=None, timeout=900):
        if cmd[:2] == ["git", "reset"] and self.reset != "works":
            self.events.append(("run", " ".join(cmd)))
            self.tried = True
            if isinstance(self.reset, Exception):
                raise self.reset
            return self.proc(0 if self.reset == "lies" else self.reset)
        if cmd[:2] == ["git", "rev-parse"]:
            self.events.append(("run", " ".join(cmd)))
            if self.tried and isinstance(self.asked, Exception):
                raise self.asked
            if self.tried and self.asked:
                return self.proc(128, "HEAD\n")  # what git prints when it cannot resolve it
            return self.proc(0, self.at + "\n")
        done = super().fake_run(cmd, cwd, timeout)
        if cmd[:2] == ["git", "merge"] and done.returncode == 0:
            self.at = SHA
        if cmd[:2] == ["git", "reset"]:
            self.at, self.tried = OLD_HEAD, True
        return done

    def bot(self):
        return [k for k in self.kinds() if k in ("stop", "start")]


@pytest.fixture
def world(tmp_path, monkeypatch, capsys):
    return Rollback(tmp_path, monkeypatch, capsys)


@pytest.mark.parametrize("starts, told", [([False, True], "Bot yeniden başlatıldı."), ([False, False], CLOSED)])
@pytest.mark.parametrize("reset", [128, 1, TIMEOUT, OSError("git yok"), "lies"])
def test_a_reset_that_did_not_work_names_the_version_in_the_folder(world, reset, starts, told):
    world.reset, world.start_results = reset, list(starts)
    code, summary = world.run()

    assert code == 1 and "GERİ ALINDI" not in summary and "geri yüklendi" not in summary
    assert summary.startswith(f"GERİ ALINAMADI: v{NEW}") and world.live_version() == NEW
    assert f"Klasördeki sürüm: v{NEW} (HEAD {SHA[:7]}); elle bakılmalı." in summary and told in summary
    assert world.bot() == ["stop", "stop", "start", "stop", "stop", "start"]
    assert world.notices == [summary] and gun.should_notify(summary)


@pytest.mark.parametrize("asked", [128, TIMEOUT])
def test_a_head_that_cannot_be_read_is_no_success(world, asked):
    world.asked = asked
    summary = world.run()[1]
    assert summary.startswith("GERİ ALINAMADI") and f"Klasördeki sürüm: v{OLD} (HEAD okunamadı)" in summary


def test_a_version_file_that_cannot_be_read_is_said_so(world, monkeypatch):
    world.reset = 128
    real = world.fake_start

    def start():
        (world.project / "core" / "__init__.py").write_text("yarım", encoding="utf-8")
        return real()

    world.fake_start = start
    assert f"Klasördeki sürüm: okunamadı (HEAD {SHA[:7]})" in world.run()[1]


def test_a_reset_that_stopped_halfway_says_that_the_folder_may_be_mixed(world):
    world.reset = 128
    real = world.fake_start

    def start():
        world.dirty = " M core/x.py"
        return real()

    world.fake_start = start
    assert "eski ve yeni dosyalar karışık olabilir" in world.run()[1]


def test_git_is_asked_after_the_bot_is_started(world):
    world.reset = 128
    world.run()
    last_start = max(i for i, (k, _) in enumerate(world.events) if k == "start")
    assert ("run", "git rev-parse HEAD") in world.events[last_start:]


def test_a_rollback_that_worked_is_told_as_before(world):
    code, summary = world.run()
    assert code == 1 and world.live_version() == OLD
    assert summary == f"GERİ ALINDI: v{NEW} kuruldu ama bot açılmadı; v{OLD} geri yüklendi ve bot çalışıyor."


def test_a_snapshot_that_cannot_be_copied_back_is_told_the_same_way(world):
    shutil.rmtree(world.project / ".git")
    real = world.fake_robocopy

    def robocopy(src, dst, xf, xd):
        if "onceki" in str(src):
            raise RuntimeError("robocopy başarısız (8)")
        real(src, dst, xf, xd)

    world.fake_robocopy = robocopy
    code, summary = world.run()
    assert code == 1 and summary.startswith("GERİ ALINAMADI") and f"Klasördeki sürüm: v{NEW}" in summary
    assert world.bot()[-1] == "start" and "Bot yeniden başlatıldı." in summary


@pytest.mark.parametrize("reset", ["works", 128])
def test_new_packages_that_stay_after_the_rollback_are_said(world, reset):
    """Nothing puts the old packages back, so "v... geri yüklendi" alone was not true for them."""

    world.reset, world.zip_lock = reset, "pkg==2\n"
    assert world.run()[1].endswith(f"Canlı ortamda v{NEW} paketleri kaldı.")


def test_a_reset_that_fails_on_real_git(tmp_path):
    if shutil.which("git") is None:
        pytest.skip("git yok")
    clone = Clone(tmp_path / "klon")
    git(clone.folder, "merge", "-q", "--ff-only", clone.sha)
    (clone.folder / ".git" / "index.lock").write_text("", encoding="utf-8")  # a git that was killed leaves it
    assert gun.rollback_git(clone.folder, clone.old, clone.run) is False
    (clone.folder / ".git" / "index.lock").unlink()
    assert gun.rollback_git(clone.folder, clone.old, clone.run) is True
    assert git(clone.folder, "rev-parse", "HEAD").stdout.strip() == clone.old
