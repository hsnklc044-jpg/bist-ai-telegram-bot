"""Review of the updater package, 30.12.2026, Z2: an unexpected error after the bot's stop left the bot closed.

A `git merge` that timed out raised after stop_bot(): the run ended "HATA: TimeoutExpired" and nothing started the bot
until the watchdog's next :40 (after 23:40 that is 07:40). And after a failed merge the answer of start_bot() was not
read: the message said "çalışmaya devam ediyor" with the bot closed. Now every way out after the stop starts the bot,
and the message says what start_bot() really answered. b005's world. Written before the fix: red first."""

import shutil
import subprocess

import pytest

<<<<<<< HEAD
from tests.test_b005_guncelleyici_akisi import OLD, World, gun
=======
from tests.test_b005_guncelleyici_akisi import NEW, OLD, World, gun
from tests.test_s159_sifirlama_denetimi import Clone
>>>>>>> 3591497 (Test updater second read F1: after a merge that hangs or a reset that fails too, the message hides a mixed folder (red))

CLOSED = "BOT KAPALI, elle bakılmalı"


@pytest.fixture
def world(tmp_path, monkeypatch, capsys):
    return World(tmp_path, monkeypatch, capsys)


def hang_at_merge(world):
    real = world.fake_run

    def run(cmd, cwd=None, timeout=900):
        done = real(cmd, cwd, timeout) if cmd[:2] != ["git", "merge"] else None
        if done is None:
            world.events.append(("run", "git merge"))
            raise subprocess.TimeoutExpired(cmd, timeout)
        return done

    world.fake_run = run


@pytest.mark.parametrize("starts, told", [([True], "Bot yeniden başlatıldı."), ([False], CLOSED)])
def test_an_error_after_the_stop_starts_the_bot_again_and_says_whether_it_runs(world, starts, told):
    hang_at_merge(world)
    world.start_results = list(starts)
    code, summary = world.run()

    assert code == 1 and summary.startswith("HATA: TimeoutExpired") and told in summary
    assert [k for k in world.kinds() if k in ("stop", "start")] == ["stop", "start"]
    assert world.notices == [summary] and world.log_text().strip().endswith(summary)


def test_an_error_while_the_bot_is_being_stopped_starts_it_too(world, monkeypatch):
    world.install()
    monkeypatch.setattr(world, "install", lambda: None)

    def stop():
        world.events.append(("stop", ""))
        raise OSError("schtasks")

    monkeypatch.setattr(gun, "stop_bot", stop)
    code, summary = world.run()
    assert code == 1 and summary.startswith("HATA: OSError")
    assert [k for k in world.kinds() if k in ("stop", "start")][-1] == "start"


def test_a_start_that_raises_is_told_as_closed_and_keeps_the_first_error(world, monkeypatch):
    hang_at_merge(world)
    world.install()
    monkeypatch.setattr(world, "install", lambda: None)

    def start():
        raise RuntimeError("görev yok")

    monkeypatch.setattr(gun, "start_bot", start)
    code, summary = world.run()
    assert code == 1 and summary.startswith("HATA: TimeoutExpired") and CLOSED in summary
    assert "görev yok" in world.log_text()


def test_an_error_before_the_stop_or_in_a_manual_run_never_starts_the_bot(world):
    world.crash_in_backup = True
    assert world.run()[1] == "HATA: RuntimeError: disk yok" and "start" not in world.kinds()

    world.crash_in_backup = False
    hang_at_merge(world)
    code, summary = world.run("--no-restart")
    assert code == 1 and summary.startswith("HATA: TimeoutExpired") and "Bot" not in summary and CLOSED not in summary
    assert "start" not in world.kinds()


def test_a_failed_merge_whose_bot_does_not_start_does_not_say_it_runs(world):
    world.rc["merge"], world.start_results = 1, [False]
    code, summary = world.run()

    assert code == 1 and summary.startswith("KURULMADI") and CLOSED in summary and f"v{OLD}" in summary
    assert "çalışmaya devam ediyor" not in summary


def test_a_failed_merge_in_a_manual_run_says_nothing_of_the_bot(world):
    world.rc["merge"] = 1
    summary = world.run("--no-restart")[1]
    assert "çalışmaya devam ediyor" in summary and CLOSED not in summary and "start" not in world.kinds()
<<<<<<< HEAD
=======


def test_a_foreign_edit_and_a_bot_that_does_not_start_name_the_version_in_the_folder(world):
    world.dirty_after_merge, world.start_results = " M docs/baska.md", [False]  # S228: verified, nothing reset
    summary = world.run()[1]
    assert f"Klasörde v{NEW} var, {CLOSED}" in summary and "başlatıldı" not in summary


# --- the folder may be mixed (the second read of 30.12.2026, F1) ------------------------------------------------

MIXED = "Klasör temiz değil, eski ve yeni dosyalar karışık olabilir; elle bakılmalı."


def spoil(world, step, status=None):
    """`step` ("merge" or "reset") leaves a file of the release behind; a merge hangs, a reset answers 128. `status`:
    what git status does from then on ("fails", "raises")."""

    real, spoiled = world.fake_run, []

    def run(cmd, cwd=None, timeout=900):
        if cmd[:2] == ["git", step]:
            world.events.append(("run", f"git {step}"))
            world.dirty = " M core/__init__.py"
            spoiled.append(step)
            if step == "merge":
                raise subprocess.TimeoutExpired(cmd, timeout)
            return world.proc(128)
        if cmd[:2] == ["git", "status"] and spoiled and status:
            world.events.append(("run", "git status"))
            if status == "raises":
                raise subprocess.TimeoutExpired(cmd, timeout)
            return world.proc(128)
        done = real(cmd, cwd, timeout)
        if cmd[:2] == ["git", "merge"]:  # the merge that fails halfway, before the reset
            world.dirty = " M core/__init__.py"
        return done

    world.fake_run = run


def asked_after_the_start(world):
    """git may hang: the bot's start does not wait for the note."""

    return ("run", "git status") in [(k, d[:10]) for k, d in world.events[world.index_of("start"):]]


@pytest.mark.parametrize("status", [None, "fails", "raises"])
@pytest.mark.parametrize("starts, told", [([True], "Bot yeniden başlatıldı."), ([False], CLOSED)])
def test_an_error_that_leaves_a_mixed_folder_says_so_after_the_bot_is_started(world, starts, told, status):
    spoil(world, "merge", status)
    world.start_results = list(starts)
    code, summary = world.run()

    assert code == 1 and summary.startswith("HATA: TimeoutExpired") and summary.endswith(f"{told} {MIXED}")
    assert asked_after_the_start(world)
    assert world.notices == [summary]


@pytest.mark.parametrize("status", [None, "fails", "raises"])
@pytest.mark.parametrize("starts, told", [([True], "var, bot onunla başlatıldı."), ([False], f"var, {CLOSED}")])
def test_a_reset_that_fails_too_is_not_told_as_the_old_version_running(world, starts, told, status):
    world.rc["merge"], world.start_results = 1, list(starts)
    spoil(world, "reset", status)  # git status answers until the reset: only the note's own question fails
    code, summary = world.run()

    assert code == 1 and summary.startswith("KURULMADI") and "çalışmaya devam ediyor" not in summary
    assert summary.endswith(f"Klasörde v{OLD} {told} {MIXED}") and asked_after_the_start(world)


def test_a_reset_that_fails_in_a_manual_run_says_nothing_of_the_bot(world):
    world.rc["merge"] = 1
    spoil(world, "reset")
    assert world.run("--no-restart")[1].endswith(f"Klasörde v{OLD} var. {MIXED}")


def test_the_note_on_real_git(tmp_path, monkeypatch):
    if shutil.which("git") is None:
        pytest.skip("git yok")
    clone = Clone(tmp_path / "klon")
    monkeypatch.setattr(gun, "PROJECT", clone.folder)
    assert gun.folder_note() == ""
    clone.write("a.py", "yarım")
    assert gun.folder_note() == f" {MIXED}"
    monkeypatch.setattr(gun, "PROJECT", tmp_path / "yok")  # no such folder: git cannot even start
    assert gun.folder_note() == f" {MIXED}"
>>>>>>> 3591497 (Test updater second read F1: after a merge that hangs or a reset that fails too, the message hides a mixed folder (red))
