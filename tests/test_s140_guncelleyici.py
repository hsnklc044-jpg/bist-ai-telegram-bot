"""KUSURLAR S140 (08.12.2026, widened 30.12.2026): the updater installed any CI-green commit of the bot branch.

It asked neither whether the release gate had let that commit in (a cloud session's push would have been installed at
the next :40) nor what time it was: only the report window was checked, so a late CI, a failed install that is tried
again, an old run list from GitHub or a PC that slept over :40 could restart the bot in the session or at 23:40.

Now `scripts/guncelle.py` itself refuses, and both rules live in one file shared with the gate
(`scripts/kurulum_kurali.py`):
1. no install starts in the session (09:40-18:15 on a session day), 18:00-20:00 (every day) or in the 23:40 run; the
   hours are asked again after the trial copy, before the bot is stopped;
2. the commit must have the gate's record (`QuantBIST-araclar\\cikti\\kapi_onay.jsonl`): no file, a broken file,
   another commit or a cancelled record all mean "no". The owner is told once per commit, not every hour.
Every refusal comes before the backup, the download and the bot's stop, so the running bot is never touched.
The flow runs for real in test_b005_guncelleyici_akisi.py's world. Written before the fix: red first."""

import json
import sys
from datetime import datetime, timedelta

import pytest

from tests.test_b005_guncelleyici_akisi import NEW, OLD, SHA, World, gun

WEDNESDAY, SATURDAY, HOLIDAY = (2026, 12, 2), (2026, 12, 5), (2026, 10, 29)


def line(sha=SHA, state="onay"):
    return json.dumps({"zaman": "2026-12-02 19:40", "sha": sha, "durum": state, "yol": "birlestir", "not": ""}) + "\n"


class Hours(World):
    """b005's world whose gate record is written by the test, and whose notices can fail."""

    def __init__(self, *args):
        super().__init__(*args)
        self.approved = False  # b005's World writes the record itself; here each test does
        self.delivered = True
        self.trial_ends = None

    @property
    def record(self):
        return self.home / "QuantBIST-araclar" / "cikti" / "kapi_onay.jsonl"

    def write(self, *lines):
        self.record.parent.mkdir(parents=True, exist_ok=True)
        self.record.write_text("".join(lines), encoding="utf-8")

    def install(self):
        super().install()
        self.m.setattr(gun, "notify", self.fake_notify)

    def fake_notify(self, summary):
        self.notices.append(summary)
        return self.delivered

    def fake_run(self, cmd, cwd=None, timeout=900):
        done = super().fake_run(cmd, cwd, timeout)
        if self.trial_ends and "pytest" in cmd:
            self.clock = self.trial_ends
        return done

    def nothing_happened(self):
        return (self.untouched_bot() and self.live_version() == OLD and self.ran("core.backup") == []
                and ("fetch", "zip") not in self.events and self.ran("git ") == [])


@pytest.fixture
def world(tmp_path, monkeypatch, capsys):
    return Hours(tmp_path, monkeypatch, capsys)


# --- the gate's record ------------------------------------------------------------------------------------

@pytest.mark.parametrize("lines", [
    None,  # no file at all: a new PC, a lost tools folder
    [],
    [line("e" * 40)],
    [line(SHA[:7])],
    ["{yarım satır\n", "[]\n", "null\n", '"' + SHA + '"\n'],
    [line(), line(state="iptal")],
    [line(state="")],
])
def test_a_green_commit_without_the_gates_record_is_not_installed(world, lines):
    if lines is not None:
        world.write(*lines)
    code, summary = world.run()

    assert code == 1 and summary.startswith("KURULMADI") and "kapı" in summary and SHA[:7] in summary
    assert f"v{OLD} çalışmaya devam ediyor" in summary
    assert world.nothing_happened()
    assert world.notices == [summary]


def test_a_record_that_cannot_be_read_counts_as_no_record(world):
    world.record.mkdir(parents=True)  # a folder where the file should be: OSError
    assert world.run()[1].startswith("KURULMADI") and world.nothing_happened()


def test_bytes_that_are_not_utf_8_count_as_no_record(world):
    world.write()
    world.record.write_bytes(b"\xff\xfe" + line().encode("utf-16-le"))
    assert world.run()[1].startswith("KURULMADI") and world.nothing_happened()


def test_one_broken_byte_does_not_lock_every_later_install(world):
    """Review 30.12.2026, Z3: a line written as cp1254 made the whole file unreadable, so --onay-yaz could not help."""

    world.write()
    broken = '{"sha": "%s", "durum": "onay", "not": "güncelleyici şöyle"}\n' % ("e" * 40)
    world.record.write_bytes(broken.encode("cp1254") + line().encode("utf-8"))
    assert world.run()[1].startswith("KURULDU")


def test_a_line_whose_sha_or_state_is_broken_approves_nothing(world):
    world.write()
    world.record.write_bytes(line().encode("utf-8").replace(b'"onay"', b'"ona\xfd"')
                             + line().encode("utf-8").replace(b"cc", b"c\xfd", 1))
    assert world.run()[1].startswith("KURULMADI") and world.nothing_happened()


def test_the_gates_commit_is_installed(world):
    world.write(line("e" * 40), "{yarım satır\n", line())
    code, summary = world.run()
    assert code == 0 and summary.startswith("KURULDU") and world.live_version() == NEW


def test_a_cancelled_record_can_be_given_again(world):
    world.write(line(), line(state="iptal"), line())
    assert world.run()[1].startswith("KURULDU")


def test_the_owner_hears_of_an_unapproved_commit_once_and_a_later_record_installs_it(world):
    first = world.run()
    again = world.run()

    assert first[0] == 1 and again[0] == 0 and again[1].startswith("ATLANDI")
    assert world.notices == [first[1]] and world.nothing_happened()
    world.write(line())
    assert world.run()[1].startswith("KURULDU")


def test_a_notice_that_was_not_delivered_is_told_again(world):
    world.delivered = False
    assert world.run()[0] == 1 and world.run()[0] == 1
    assert len(world.notices) == 2


def test_another_unapproved_commit_is_news(world):
    world.run()
    world.sha = "9" * 40
    assert world.run()[0] == 1 and len(world.notices) == 2


def test_an_installed_version_needs_no_record(world):
    """The day this package is installed by the old updater, the new one finds nothing newer: quiet, no record asked."""

    world.latest = OLD
    code, summary = world.run()
    assert code == 0 and summary.startswith("GÜNCEL") and world.notices == []


def test_a_failed_install_is_tried_again_at_the_next_hour_with_the_same_record(world):
    world.write(line())
    world.rc["fetch"] = 1
    assert world.run()[1].startswith("KURULMADI: git fetch")
    world.rc["fetch"], world.clock = 0, world.clock + timedelta(hours=1)
    assert world.run()[1].startswith("KURULDU")


def test_a_bot_that_does_not_start_is_rolled_back_without_asking_for_a_record(world):
    world.write(line())
    world.start_results = [False, True]
    assert world.run()[1].startswith("GERİ ALINDI") and world.live_version() == OLD


# --- the hours ----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("day, hour, minute", [
    (WEDNESDAY, 9, 40), (WEDNESDAY, 11, 40), (WEDNESDAY, 17, 40), (WEDNESDAY, 18, 40), (WEDNESDAY, 19, 40),
    (WEDNESDAY, 23, 40), (WEDNESDAY, 23, 5), (SATURDAY, 18, 40), (SATURDAY, 23, 40), (HOLIDAY, 23, 40), (WEDNESDAY, 20, 0)])
def test_no_install_starts_in_a_closed_hour(world, day, hour, minute):
    world.write(line())
    world.clock = datetime(*day, hour, minute)
    code, summary = world.run()

    assert code == 0 and summary.startswith("BEKLİYOR"), summary
    assert world.events == [] and world.notices == []


@pytest.mark.parametrize("day, hour", [(WEDNESDAY, 7), (WEDNESDAY, 8), (WEDNESDAY, 20), (WEDNESDAY, 22),
                                       (SATURDAY, 11), (SATURDAY, 17), (SATURDAY, 22), (HOLIDAY, 11)])
def test_the_open_hours_still_install(world, day, hour):
    world.write(line())
    world.clock = datetime(*day, hour, 40)
    assert world.run()[1].startswith("KURULDU")


@pytest.mark.parametrize("start, trial_ends", [
    (datetime(*WEDNESDAY, 9, 25), datetime(*WEDNESDAY, 9, 45)),  # a PC that woke late: the session opened meanwhile
    (datetime(*WEDNESDAY, 9, 25), datetime(*WEDNESDAY, 9, 37)),  # three minutes left: the stop would fall into it
    (datetime(*SATURDAY, 17, 40), datetime(*SATURDAY, 18, 2)),
])
def test_a_trial_copy_that_ends_in_a_closed_hour_does_not_stop_the_bot(world, start, trial_ends):
    world.write(line())
    world.zip_lock = "pkg==2\n"  # new packages: the live environment must not be touched either
    world.clock, world.trial_ends = start, trial_ends
    code, summary = world.run()

    assert code == 0 and summary.startswith("BEKLİYOR") and world.notices == []
    assert world.untouched_bot() and world.live_version() == OLD
    assert len(world.ran("-m pip install")) == 1  # the throwaway environment only
    assert not any("onceki" in d for _, d in world.events)
    world.clock, world.trial_ends = start.replace(hour=20, minute=40), None
    assert world.run()[1].startswith("KURULDU")


def test_the_22_40_run_may_finish_after_23_00(world):
    """The 23:40 rule closes the last run of the day, not the end of the one before it."""

    world.write(line())
    world.clock, world.trial_ends = datetime(*WEDNESDAY, 22, 40), datetime(*WEDNESDAY, 23, 4)
    assert world.run()[1].startswith("KURULDU")


def test_a_dead_bot_is_started_in_a_closed_hour_too(world, monkeypatch):
    world.clock = datetime(*WEDNESDAY, 11, 40)
    monkeypatch.setattr(gun, "watch_bot", lambda: "BEKÇİ: bot çalışmıyordu")

    assert world.run()[1].startswith("BEKLİYOR") and world.notices == ["BEKÇİ: bot çalışmıyordu"]


def test_without_the_calendar_every_weekday_counts_as_a_session_day(monkeypatch):
    """A broken calendar must neither open the session nor stop the weekend's repair."""

    monkeypatch.setitem(sys.modules, "core.market.calendar", None)
    assert gun.session_day(datetime(*HOLIDAY).date()) is True
    assert gun.session_day(datetime(*SATURDAY).date()) is False
