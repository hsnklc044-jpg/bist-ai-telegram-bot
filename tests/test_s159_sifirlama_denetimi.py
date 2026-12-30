"""The owner's condition on the updater package (KARARLAR 29, 16.12.2026): `git reset --hard` after a failed
`git merge --ff-only` is guarded by `git status --porcelain`.

S159's review made a failed merge put the tree back on the old commit, so that a checkout that stopped halfway (a
locked file on Windows) does not stay. But the trial copy takes minutes: a tracked file the owner edits in the live
folder in that time also makes the merge fail, and the reset would throw the edit away. So:

1. right before the merge the tree is looked at again: a local change stops the install, nothing is merged or reset;
2. after a failed merge only the merge's own remains are reset: a changed file that the release does not touch is
   somebody's edit, so nothing is reset and the owner is told to look;
3. in every case the bot is started again.

Real git in a temporary repository; only the merge step that stops halfway is played. Written before the fix: red
first."""

import importlib.util
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("guncelle_sifirlama", ROOT / "scripts" / "guncelle.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
       "GIT_COMMITTER_EMAIL": "t@t"}
OLD_TEXT, NEW_TEXT, EDIT = "eski\n", "yeni\n", "sahibin satırı\n"


def git(cwd, *args, check=True):
    return subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=", "-c", "core.autocrlf=false",
                           *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", env=ENV, check=check)


class Clone:
    """A clone on the bot branch at the old commit; the release changes a.py and şema.py, never b.py."""

    def __init__(self, folder: Path):
        self.folder = folder
        folder.mkdir()
        git(folder, "init", "-q")
        git(folder, "checkout", "-q", "-b", g.BRANCH)
        for name in ("a.py", "b.py", "şema.py"):
            self.write(name, OLD_TEXT)
        self.old = self.commit("old")
        self.write("a.py", NEW_TEXT)
        self.write("şema.py", NEW_TEXT)
        self.sha = self.commit("release")
        git(folder, "reset", "-q", "--hard", self.old)
        self.steps, self.halfway, self.edit_before_merge = [], False, None

    def commit(self, message):
        git(self.folder, "add", "-A")
        git(self.folder, "commit", "-q", "-m", message)
        return git(self.folder, "rev-parse", "HEAD").stdout.strip()

    def write(self, name, text):
        (self.folder / name).write_text(text, encoding="utf-8", newline="\n")

    def read(self, name):
        return (self.folder / name).read_text(encoding="utf-8")

    def run(self, cmd, cwd, timeout=900):
        assert cmd[0] == "git"
        self.steps.append(cmd[1])
        if cmd[1] == "merge" and self.halfway:  # the checkout wrote şema.py, then a.py was locked
            self.write("şema.py", NEW_TEXT)
            if self.edit_before_merge:
                self.write(self.edit_before_merge, EDIT)
            return subprocess.CompletedProcess(cmd, 1, "", "error: unable to unlink old 'a.py'")
        return git(cwd, *cmd[1:], check=False)


@pytest.fixture
def clone(tmp_path):
    if shutil.which("git") is None:
        pytest.skip("git yok")
    return Clone(tmp_path / "klon")


def test_a_clean_tree_moves_to_the_release(clone):
    assert g.move_to(clone.folder, clone.old, clone.sha, run=clone.run) is None
    assert (clone.read("a.py"), clone.read("şema.py")) == (NEW_TEXT, NEW_TEXT)
    assert "reset" not in clone.steps


@pytest.mark.parametrize("name", ["a.py", "b.py"])
def test_an_edit_made_during_the_trial_copy_is_never_merged_over_or_reset(clone, name):
    clone.write(name, EDIT)
    error = g.move_to(clone.folder, clone.old, clone.sha, run=clone.run)

    assert "yerel değişiklik" in error and name in error
    assert clone.read(name) == EDIT
    assert "merge" not in clone.steps and "reset" not in clone.steps
    assert git(clone.folder, "rev-parse", "HEAD").stdout.strip() == clone.old


def test_a_merge_that_stops_halfway_is_reset_because_only_its_own_files_changed(clone):
    clone.halfway = True
    error = g.move_to(clone.folder, clone.old, clone.sha, run=clone.run)

    assert "ileri sarılamadı" in error
    assert clone.steps.index("status") < clone.steps.index("merge") < clone.steps.index("reset")
    assert clone.read("şema.py") == OLD_TEXT  # a non-ASCII name is the release's own file too
    assert git(clone.folder, "status", "--porcelain").stdout == ""


def test_after_a_failed_merge_a_file_the_release_does_not_touch_stops_the_reset(clone):
    clone.halfway, clone.edit_before_merge = True, "b.py"
    error = g.move_to(clone.folder, clone.old, clone.sha, run=clone.run)

    assert "b.py" in error and "sıfırlanmadı" in error
    assert clone.read("b.py") == EDIT and "reset" not in clone.steps


@pytest.mark.parametrize("failing", ["status", "diff"])
def test_when_git_cannot_tell_nothing_is_reset(clone, failing):
    clone.halfway = True
    real = clone.run

    def run(cmd, cwd, timeout=900):
        if cmd[1] == failing and "merge" in clone.steps:
            clone.steps.append(cmd[1])
            return subprocess.CompletedProcess(cmd, 128, "", "fatal")
        return real(cmd, cwd, timeout)

    error = g.move_to(clone.folder, clone.old, clone.sha, run=run)
    assert "sıfırlanmadı" in error and "reset" not in clone.steps


def test_when_the_status_cannot_be_read_before_the_merge_nothing_is_merged(clone):
    def run(cmd, cwd, timeout=900):
        clone.steps.append(cmd[1])
        return subprocess.CompletedProcess(cmd, 128, "", "fatal")

    assert g.move_to(clone.folder, clone.old, clone.sha, run=run)
    assert clone.steps == ["status"]
