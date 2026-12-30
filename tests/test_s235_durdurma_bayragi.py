"""KUSURLAR S235 (review of the updater package, 30.12.2026): /otonom_dur says "canlı kurulum yapılmaz", but only the
release gate looked at the flag. A package merged before the flag was still installed at the next :40.

Now the updater skips like in a closed hour while either flag exists (the gate's STOP_FLAGS: the owner's
data/otonom_dur.flag and the automatic brake's cikti/otonom_dur.flag). It looks before it asks GitHub, after the trial
copy, and right before the bot's stop. A path that cannot be read counts as a flag. The owner is told once per flag.
The watchdog is not blocked, and once the bot is stopped the run always finishes: a flag set in that minute must not
leave the PC without a bot. b005's world. Written before the fix: red first."""

from datetime import datetime, timedelta
from pathlib import Path, PureWindowsPath

import pytest

from tests.test_b005_guncelleyici_akisi import NEW, OLD, World, gun
from tests.test_b005_kapi_akisi import kapi


class Flags(World):
    def __init__(self, *args):
        super().__init__(*args)
        self.delivered, self.flag_at = True, None
        self.owner = self.project / "data" / "otonom_dur.flag"
        self.brake = self.home / "QuantBIST-araclar" / "cikti" / "otonom_dur.flag"

    def set(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("02.12.2026 20:41 kullanıcı /otonom_dur\n", encoding="utf-8")

    def install(self):
        super().install()
        self.m.setattr(gun, "notify", self.fake_notify)

    def fake_notify(self, summary):
        self.notices.append(summary)
        return self.delivered

    def fake_run(self, cmd, cwd=None, timeout=900):
        done = super().fake_run(cmd, cwd, timeout)
        if self.flag_at and self.flag_at in " ".join(str(c) for c in cmd):
            self.set(self.owner)
        return done

    def fake_robocopy(self, src, dst, xf, xd):
        super().fake_robocopy(src, dst, xf, xd)
        if self.flag_at == "snapshot" and "onceki" in Path(dst).name:
            self.set(self.owner)


@pytest.fixture
def world(tmp_path, monkeypatch, capsys):
    return Flags(tmp_path, monkeypatch, capsys)


@pytest.mark.parametrize("which", ["owner", "brake"])
def test_no_install_while_either_flag_exists_and_the_next_run_after_it_installs(world, which):
    path = getattr(world, which)
    world.set(path)
    code, summary = world.run()

    assert code == 0 and summary.startswith("BEKLİYOR: durdurma bayrağı var") and path.parent.name in summary
    assert world.events == [] and world.live_version() == OLD  # GitHub is not asked, nothing is touched
    assert world.log_text().count("durdurma bayrağı") == 1
    path.unlink()
    assert world.run()[1].startswith("KURULDU")


def test_the_updater_and_the_gate_look_at_the_same_two_files(monkeypatch):
    live = PureWindowsPath(str(kapi.LIVE))
    monkeypatch.setattr(gun, "PROJECT", live)
    monkeypatch.setattr(gun, "HOME", live.parent)
    assert set(gun.flag_paths()) == {PureWindowsPath(str(p)) for p in kapi.STOP_FLAGS}


@pytest.mark.parametrize("error", [PermissionError(13, "erişim yok"), OSError(5, "aygıt hatası"),
                                   NotADirectoryError(20, "klasör değil")])
def test_a_flag_path_that_cannot_be_read_counts_as_a_flag(world, error):
    real = Path.lstat

    def lstat(self):
        if self == world.brake:
            raise error
        return real(self)

    world.m.setattr(Path, "lstat", lstat)
    code, summary = world.run()
    assert code == 0 and summary.startswith("BEKLİYOR: durdurma bayrağı var") and "okunamadı" in summary
    assert world.events == []


def test_the_owner_hears_of_a_flag_once_and_of_the_next_one_again(world):
    world.set(world.owner)
    for _ in range(3):
        world.run()
    assert len(world.notices) == 1

    world.set(world.owner)  # written again (another line, a newer time): still the same flag
    world.run()
    assert len(world.notices) == 1

    world.set(world.brake)  # a second flag is news, the first is not told as news again
    world.run()
    world.run()
    assert len(world.notices) == 2

    world.owner.unlink()
    world.run()
    world.run()
    assert len(world.notices) == 2  # the flag that stayed is not told again
    world.set(world.owner)  # gone in one run, back in the next: a new flag
    world.run()
    assert len(world.notices) == 3


def test_a_flag_notice_that_was_not_delivered_is_told_again(world):
    world.set(world.owner)
    world.delivered = False
    world.run()
    world.delivered = True
    world.run()
    world.run()
    assert len(world.notices) == 2


def test_a_broken_memory_of_the_notice_never_stops_the_run(world):
    world.set(world.owner)
    world.auto.mkdir(parents=True, exist_ok=True)
    for text in ("{yarım", "[]", "null", '{"yollar": 5}'):
        (world.auto / gun.FLAGS_NAME).write_text(text, encoding="utf-8")
        assert world.run()[1].startswith("BEKLİYOR")
    world.owner.unlink()
    (world.auto / gun.FLAGS_NAME).write_text("{yarım", encoding="utf-8")
    assert world.run()[1].startswith("KURULDU")


@pytest.mark.parametrize("when", ["-m pytest", "snapshot"])
def test_a_flag_set_during_the_run_stops_it_before_the_bot_is_stopped(world, when):
    world.flag_at = when
    code, summary = world.run()

    assert code == 0 and summary.startswith("BEKLİYOR") and "durdurma bayrağı var" in summary and NEW in summary
    assert world.untouched_bot() and world.live_version() == OLD and world.ran("git merge ") == []
    assert world.notices == [summary]
    world.flag_at = None
    world.owner.unlink()
    assert world.run()[1].startswith("KURULDU")


def test_a_flag_set_during_the_trial_copy_leaves_the_live_packages_alone(world):
    world.zip_lock, world.flag_at = "pkg==2\n", "-m pytest"
    world.run()
    assert len(world.ran("-m pip install")) == 1  # the throwaway environment only


def test_a_flag_set_after_the_live_packages_says_that_they_changed(world):
    world.zip_lock, world.flag_at = "pkg==2\n", "snapshot"
    summary = world.run()[1]
    assert summary.startswith("BEKLİYOR") and "paketler güncellendi" in summary and world.untouched_bot()


@pytest.mark.parametrize("starts, end", [([True], "KURULDU"), ([False, True], "GERİ ALINDI")])
def test_after_the_stop_the_run_always_finishes_and_the_own_rollback_works(world, starts, end):
    world.flag_at, world.start_results = "git merge --ff-only", starts
    assert world.run()[1].startswith(end) and [k for k in world.kinds() if k in ("stop", "start")][-1] == "start"


def test_a_manual_run_is_stopped_by_the_flag_too(world):
    world.set(world.owner)
    assert world.run("--no-restart")[1].startswith("BEKLİYOR") and world.live_version() == OLD


def test_the_watchdog_starts_a_dead_bot_while_the_flag_exists(world):
    world.set(world.owner)
    world.install()
    world.m.setattr(gun, "bot_processes", lambda: [])
    world.install = lambda: None
    world.run()
    assert world.kinds() == ["start"]
    assert [n.split(":")[0] for n in world.notices] == ["BEKÇİ", "BEKLİYOR"]


def test_in_a_closed_hour_the_flag_changes_nothing(world):
    world.set(world.owner)
    world.clock = datetime(2026, 12, 2, 11, 40)
    assert "seans" in world.run()[1] and world.notices == []
    world.clock += timedelta(hours=9)
    assert "durdurma bayrağı" in world.run()[1] and len(world.notices) == 1
