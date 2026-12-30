"""KUSURLAR S228 (b): after the fast-forward nothing checked that the live folder is the release.

`git merge --ff-only` returning 0 was taken as success. Now `git rev-parse HEAD` must be the target commit and
`git status --porcelain --untracked-files=no` must be empty; the result is in the log, and anything else is a failed
install on the existing way back: the merge's own remains are reset, somebody's edit never is (KARARLAR 29), the bot
is started again and the summary says which version is in the folder. Real git in a temporary repository for move_to,
the B-005 world for the flow. Written before the fix: red first."""

import shutil
import subprocess

import pytest

from tests.test_b005_guncelleyici_akisi import NEW, OLD, SHA, gun
from tests.test_b005_guncelleyici_akisi import World as Flow
from tests.test_s159_sifirlama_denetimi import EDIT, NEW_TEXT, OLD_TEXT, Clone, g, git


@pytest.fixture
def clone(tmp_path):
    if shutil.which("git") is None:
        pytest.skip("git yok")
    return Clone(tmp_path / "klon")


def after_merge(clone, action, returncode=0):
    """The real merge runs, then `action` spoils its result while git still says 0."""

    real = clone.run

    def run(cmd, cwd, timeout=900):
        done = real(cmd, cwd, timeout)
        if cmd[1] == "merge":
            action()
            return subprocess.CompletedProcess(cmd, returncode, done.stdout, done.stderr)
        return done

    return run


def head(clone):
    return git(clone.folder, "rev-parse", "HEAD").stdout.strip()


def test_a_verified_move_is_logged(clone, monkeypatch):
    monkeypatch.setattr(g, "LOG", [])
    assert g.move_to(clone.folder, clone.old, clone.sha, run=clone.run) is None
    assert any("doğrulandı" in x and clone.sha[:7] in x for x in g.LOG)
    assert clone.steps[-2:] == ["rev-parse", "status"]


def test_a_head_that_is_not_the_target_is_a_failed_install(clone, monkeypatch):
    monkeypatch.setattr(g, "LOG", [])
    run = after_merge(clone, lambda: git(clone.folder, "reset", "-q", "--hard", clone.old))
    error = g.move_to(clone.folder, clone.old, clone.sha, run=run)

    assert error and "doğrulanamadı" in error and clone.old[:7] in error and clone.sha[:7] in error
    assert any("doğrulanamadı" in x for x in g.LOG)
    assert head(clone) == clone.old


def test_a_release_file_with_other_content_is_reset_to_the_old_commit(clone):
    run = after_merge(clone, lambda: clone.write("a.py", "yarım"))
    error = g.move_to(clone.folder, clone.old, clone.sha, run=run)

    assert "doğrulanamadı" in error and "a.py" in error
    assert head(clone) == clone.old and clone.read("a.py") == OLD_TEXT and clone.read("şema.py") == OLD_TEXT


def test_an_edit_in_another_file_is_a_failed_install_but_is_never_reset(clone):
    run = after_merge(clone, lambda: clone.write("b.py", EDIT))
    error = g.move_to(clone.folder, clone.old, clone.sha, run=run)

    assert "doğrulanamadı" in error and "sıfırlanmadı" in error
    assert clone.read("b.py") == EDIT and clone.read("a.py") == NEW_TEXT


def test_a_check_that_cannot_run_is_not_a_success(clone):
    def run(cmd, cwd, timeout=900):
        if cmd[1] == "rev-parse":
            return subprocess.CompletedProcess(cmd, 128, "", "fatal")
        return clone.run(cmd, cwd, timeout)

    assert "doğrulanamadı" in g.move_to(clone.folder, clone.old, clone.sha, run=run)
    assert head(clone) == clone.old


# --- the flow -------------------------------------------------------------------------------------------------

@pytest.fixture
def world(tmp_path, monkeypatch, capsys):
    return Flow(tmp_path, monkeypatch, capsys)


def test_the_flow_reports_a_wrong_head_as_not_installed_and_starts_the_old_bot(world):
    world.head_after_merge = "f" * 40
    code, summary = world.run()

    assert code == 1 and summary.startswith("KURULMADI") and "doğrulanamadı" in summary
    assert f"v{OLD} çalışmaya devam ediyor" in summary and world.live_version() == OLD
    assert world.index_of("run", "git merge --ff-only") < world.index_of("run", "git reset") < world.index_of("start")
    assert world.notices == [summary]


def test_when_nothing_could_be_reset_the_summary_names_the_version_in_the_folder(world):
    world.dirty_after_merge = " M docs/baska.md"
    code, summary = world.run()

    assert code == 1 and "sıfırlanmadı" in summary and world.ran("git reset") == []
    assert f"v{NEW}" in summary and f"v{OLD} çalışmaya devam ediyor" not in summary
    assert world.kinds().count("start") == 1


def test_a_good_install_is_checked_before_the_bot_starts(world):
    code, summary = world.run()
    assert code == 0 and summary.startswith("KURULDU")
    merge = world.index_of("run", "git merge --ff-only")
    assert ("run", "git rev-parse HEAD") in world.events[merge:world.index_of("start")]
    assert f"doğrulandı: HEAD {SHA[:7]}" in world.log_text()
    assert gun.should_notify(summary)
