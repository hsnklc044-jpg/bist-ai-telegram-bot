"""KUSURLAR S140, the gate's side: `scripts/surum_kapisi.py` leaves the record the updater asks for.

Nothing the gate wrote until now names the merged commit: cikti/slo_son.json has no SHA, the lock is deleted after
the push, cikti/kapi_guc.csv has a short SHA for every run, open or closed. So:
1. `--birlestir` writes the full SHA to cikti/kapi_onay.jsonl BEFORE the push (no record, no push) and cancels it
   when the push fails;
2. `--onay-yaz` checks every row and writes the record without pushing, for what is pushed by hand as before: an
   updater/backup/record-format package (row 7: only with a green dr-drill of the same SHA, and at the weekend for the
   updater, backup and setup files), or a commit that reached the bot branch without a record;
3. `--onay-yaz --sahip-karari N` for an emergency revert the owner excepted in KARARLAR N (as in KARARLAR 33): only
   rows 2, 3, 5 and the automatic brake may be closed. It never pushes and never opens the gate.
The updater and the gate use one file (scripts/kurulum_kurali.py) for the record and for the hours.
The flow runs for real in test_b005_kapi_akisi.py's world. Written before the fix: red first."""

import json
from datetime import datetime
from pathlib import Path, PureWindowsPath
from types import SimpleNamespace

import pytest

from tests.test_b005_guncelleyici_akisi import gun
from tests.test_b005_kapi_akisi import SHA, World, kapi, row

SATURDAY, WEDNESDAY = datetime(2026, 12, 5, 9, 5), datetime(2026, 12, 2, 21, 0)


class Gate(World):
    def __init__(self, *args):
        super().__init__(*args)
        self.drill = (True, "completed/success https://ci.example/drill")
        self.at_push = None

    def install(self):
        super().install()
        self.monkeypatch.setattr(kapi, "_drill", lambda sha: self.drill)

    def fake_run(self, command, **kwargs):
        if command[:2] == ["git", "push"]:
            self.at_push = self.approved()
        return super().fake_run(command, **kwargs)

    @property
    def record(self):
        return self.out / "kapi_onay.jsonl"

    def approved(self):
        return kapi.kural.approved(self.record, SHA)

    def lines(self):
        return [json.loads(x) for x in self.record.read_text(encoding="utf-8").splitlines()] if self.record.exists() else []

    def decision(self, number=48, text=f"05.12.2026 sahibin kararı: istisna: {SHA[:7]}", more=""):
        path = self.out / "koordinator" / "KARARLAR.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text(f"| 4 | eski |\n| {number} | {text} |\n{more}", encoding="utf-8")


@pytest.fixture
def world(tmp_path, monkeypatch, capsys):
    return Gate(tmp_path, monkeypatch, capsys)


# --- --birlestir ---------------------------------------------------------------------------------------------

def test_the_merge_records_the_full_sha_before_it_pushes(world):
    code, text = world.run("--birlestir")

    assert code == 0, text
    assert world.at_push is True and world.approved()
    assert [(x["sha"], x["durum"], x["yol"]) for x in world.lines()] == [(SHA, "onay", "birlestir")]


def test_a_dry_run_and_a_closed_gate_record_nothing(world):
    world.run()
    world.ac = 0
    world.run("--birlestir")
    assert world.lines() == [] and world.pushes() == []


def test_when_the_record_cannot_be_written_nothing_is_pushed(world):
    world.record.mkdir()
    code, text = world.run("--birlestir")

    assert code == 1 and "onay kaydı yazılamadı" in text
    assert world.pushes() == [] and not world.lock.exists()


def test_a_rejected_push_cancels_the_record(world):
    world.push = SimpleNamespace(returncode=1, stdout="", stderr="! [rejected]\n")
    assert world.run("--birlestir")[0] == 1
    assert world.at_push is True and not world.approved()


def test_a_push_that_raises_cancels_the_record_too(world):
    world.push_raises = RuntimeError("git yok")
    with pytest.raises(RuntimeError):
        world.run("--birlestir")
    assert not world.approved() and not world.lock.exists()


def test_a_record_after_a_torn_line_is_still_read(world):
    world.record.write_text('{"zaman": "2026-12', encoding="utf-8")  # a crash in the middle of a write
    assert world.run("--birlestir")[0] == 0
    assert world.approved()


# --- --onay-yaz ----------------------------------------------------------------------------------------------

def test_onay_yaz_records_an_open_gate_and_never_pushes(world):
    code, text = world.run("--onay-yaz")
    assert code == 0 and world.approved() and world.pushes() == [], text


@pytest.mark.parametrize("close", [
    lambda w: setattr(w, "ac", 0), lambda w: setattr(w, "tests_declared", False),
    lambda w: setattr(w, "ci", (False, "completed/failure")), lambda w: setattr(w, "clock", datetime(2026, 12, 2, 11)),
    lambda w: setattr(w, "fast_forward", False), lambda w: setattr(w, "dirty", " M core/x.py"),
    lambda w: w.slo.update({"Bot ayakta kalma": ("⚠️", 0.96)})])
def test_onay_yaz_records_nothing_when_a_row_is_closed(world, close):
    close(world)
    code, text = world.run("--onay-yaz")
    assert code == 1 and world.lines() == [], text


def test_a_commit_that_is_already_on_the_branch_can_be_recorded_afterwards(world):
    """Pushed by hand or by an older copy of the gate: the updater refuses it until the gate has looked at it."""

    world.tip, world.tip_version = SHA, "0.99.167"
    code, text = world.run("--onay-yaz")
    assert row(text, "5") is True and code == 0 and world.approved(), text


def test_only_onay_yaz_accepts_a_commit_that_is_already_waiting(world):
    """--birlestir and a dry run keep row 5 as it was: a waiting higher version closes the gate."""

    world.tip, world.tip_version = SHA, "0.99.167"
    for flags in ((), ("--birlestir",)):
        code, text = world.run(*flags)
        assert code == 1 and row(text, "5") is False, text
    assert world.pushes() == [] and world.lines() == []


def test_a_commit_already_on_the_branch_is_compared_with_the_live_version(world):
    """tip..SHA is empty then, so an updater change would pass row 7 unseen."""

    world.tip, world.tip_version, world.drill = SHA, "0.99.167", (False, "koşu yok")
    world.changed = ["scripts/guncelle.py"]
    code, text = world.run("--onay-yaz")
    assert ("diff", "--name-only", world.head, SHA) in world.git_calls
    assert code == 1 and row(text, "7") is False and world.lines() == []


def test_another_waiting_package_still_closes_the_record(world):
    world.tip, world.tip_version = "c" * 40, "0.99.167"
    assert world.run("--onay-yaz")[0] == 1 and world.lines() == []


@pytest.mark.parametrize("name, clock, drill, recorded", [
    ("scripts/guncelle.py", SATURDAY, True, True),
    ("scripts/guncelle.py", SATURDAY, False, False),
    ("scripts/guncelle.py", WEDNESDAY, True, False),  # the updater only at the weekend
    ("scripts/kurulum_kurali.py", WEDNESDAY, True, False),
    ("core/backup.py", WEDNESDAY, True, False),
    ("core/signals/store.py", WEDNESDAY, True, True),  # a record format: alone, any evening
    ("requirements.lock", WEDNESDAY, False, False)])
def test_an_alone_package_is_recorded_only_with_its_own_conditions(world, name, clock, drill, recorded):
    world.changed, world.clock = [name], clock
    world.drill = (drill, "dr-drill")
    code, text = world.run("--onay-yaz")
    assert world.approved() is recorded and code == (0 if recorded else 1), text
    assert world.pushes() == []


def test_the_alone_row_names_the_other_code_in_the_package(world):
    """İ7: "tek başına" was printed for a mixed package too. A line for the reader; the row's answer is as it was."""

    world.changed, world.clock = ["scripts/guncelle.py", "core/x.py", "tests/test_x.py", "docs/A.md"], SATURDAY
    code, text = world.run("--onay-yaz")
    assert code == 0 and "pakette başka kod da var: ['core/x.py']" in text

    world.changed = ["scripts/guncelle.py", "tests/test_x.py"]
    assert "pakette başka kod" not in world.run("--onay-yaz")[1]


@pytest.mark.parametrize("day, recorded", [(4, False), (5, True), (6, True)])
def test_friday_is_not_yet_the_weekend_for_the_updater(world, day, recorded):
    world.changed, world.clock = ["scripts/guncelle.py"], datetime(2026, 12, day, 21, 0)
    assert world.run("--onay-yaz")[0] == (0 if recorded else 1) and world.approved() is recorded


def test_onay_yaz_keeps_the_limit_of_installs_a_day(world):
    starts = [f"2026-12-02 {h:02d}:45:00 | INFO | bot.application | QuantBIST v0.99.{150 + h} Telegram bot started (chat_id=1)."
              for h in (7, 8, 12, 20)]
    world.write_live_facts(errors=starts)
    world.tip, world.tip_version = SHA, "0.99.167"
    code, text = world.run("--onay-yaz")
    assert code == 1 and row(text, "5") is False and world.lines() == [], text


def test_the_gate_itself_still_never_merges_an_alone_package(world):
    world.changed, world.clock = ["scripts/guncelle.py"], SATURDAY
    code, text = world.run("--birlestir")
    assert code == 1 and row(text, "7") is False and world.pushes() == [] and world.lines() == []


# --- the owner's exception for an emergency revert --------------------------------------------------------------

def sick(world):
    world.write_live_facts(errors=["2026-12-01 22:00:00 | ERROR | core.reports.daily | gönderilemedi"])  # row 2
    world.slo["Bot ayakta kalma"] = ("⚠️", 0.96)  # row 3
    world.tip, world.tip_version = "c" * 40, "0.99.167"  # row 5: the release that did not start waits on the branch


def test_an_owners_decision_records_a_revert_past_rows_2_3_and_5_without_pushing(world):
    sick(world)
    (world.out / "otonom_dur.flag").write_text("otomatik fren", encoding="utf-8")
    world.decision()
    code, text = world.run("--onay-yaz", "--sahip-karari", "48")

    assert code == 0 and "KAPI: KAPALI" in text and world.approved(), text
    assert world.pushes() == []
    assert world.lines()[0]["not"] == "KARARLAR 48; aranmayan satırlar: 0 fren, 2, 3, 5"


@pytest.mark.parametrize("close", [
    lambda w: setattr(w, "tests_declared", False), lambda w: setattr(w, "clock", datetime(2026, 12, 2, 11)),
    lambda w: setattr(w, "fast_forward", False), lambda w: setattr(w, "ac", 0),
    lambda w: setattr(w, "dirty", " M core/x.py"),
    lambda w: (setattr(w, "changed", ["core/backup.py"]), setattr(w, "drill", (False, "koşu yok"))),
    lambda w: (w.live / "data" / "otonom_dur.flag").write_text("dur", encoding="utf-8")])
def test_the_other_rows_and_the_owners_own_stop_flag_have_no_exception(world, close):
    sick(world)
    world.decision()
    close(world)
    code, text = world.run("--onay-yaz", "--sahip-karari", "48")
    assert code == 1 and world.lines() == [], text


@pytest.mark.parametrize("number", ["47", "8", "x", ".*", ""])
def test_a_decision_that_is_not_in_the_file_is_no_exception(world, number):
    sick(world)
    world.decision()
    assert world.run("--onay-yaz", "--sahip-karari", number)[0] != 0
    assert world.lines() == []


@pytest.mark.parametrize("text", [
    "16.12.2026 sahibin kararı: güncelleyici paketini onaylıyorum",  # KARARLAR 29: an approval, no exception
    f"onay: {SHA[:7]} kurulsun",
    "05.12.2026 sahibin kararı: istisna ver",  # no commit named
    f"istisna: {'e' * 7}",
    f"istisna: {SHA[:6]}",
    f"{SHA[:7]} için istisna yoktur",  # the second read, F3: the owner's no opened the rows
    f"istisna yoktur: {SHA[:7]}",
    f"{SHA[:7]} için istisna vermiyorum",
    f"istisna: yok, {SHA[:7]} beklesin",
    f"istisna {SHA[:7]}",
    f"istisna:{SHA[:7]}"])
def test_a_decision_that_is_not_an_exception_for_this_commit_is_refused(world, text):
    """Review 30.12.2026, Z4: any number in the file opened rows 2, 3 and 5."""

    sick(world)
    world.decision(text=text)
    code, printed = world.run("--onay-yaz", "--sahip-karari", "48")
    assert code == 1 and world.lines() == [] and f"'istisna: {SHA[:7]}'" in printed


@pytest.mark.parametrize("more, recorded", [
    (f"| 48 ek | geri alma için istisna: {SHA[:7]} |\n", True),
    (f"| 48 ek 2 | geri alma için istisna: {SHA[:7]} |\n", True),
    (f"| 48 ek | geri alma {SHA[:7]} |\n", False),
    (f"| 49 | istisna: {SHA[:7]} |\n", False),
    (f"| 48x | istisna: {SHA[:7]} |\n", False)])
def test_the_commit_may_be_named_in_a_later_addition_to_the_same_decision(world, more, recorded):
    """The revert's SHA is often known after the decision; KARARLAR is only appended to ("| 47 ek |")."""

    sick(world)
    world.decision(text="05.12.2026 sahibin kararı: istisna ver", more=more)
    assert world.run("--onay-yaz", "--sahip-karari", "48")[0] == (0 if recorded else 1)
    assert world.approved() is recorded


def test_without_the_decisions_file_there_is_no_exception(world):
    sick(world)
    assert world.run("--onay-yaz", "--sahip-karari", "48")[0] == 1 and world.lines() == []


@pytest.mark.parametrize("flags", [("--sahip-karari", "48"), ("--birlestir", "--sahip-karari", "48"),
                                   ("--birlestir", "--onay-yaz"), ("--onay-yaz", "--sahip-karari")])
def test_flags_that_do_not_go_together_are_refused_before_anything_is_checked(world, flags):
    world.decision()
    assert world.run(*flags)[0] == 2
    assert world.git_calls == [] and world.lines() == [] and world.pushes() == []


# --- one source -----------------------------------------------------------------------------------------------

def test_the_gate_and_the_updater_share_the_hours_and_the_record(monkeypatch):
    assert kapi.kural is gun.kural and kapi.window_ok is gun.kural.window_ok
    # C:\Projeler\... is one plain name for Path on Linux (CI), so both sides are read as Windows paths there too
    monkeypatch.setattr(gun, "HOME", PureWindowsPath(str(kapi.LIVE)).parent)
    assert gun.approval_record() == PureWindowsPath(str(kapi.approval_record()))
    assert "scripts/kurulum_kurali.py" in kapi.ALONE


def test_the_updater_reads_what_the_gate_wrote(world, monkeypatch):
    world.run("--birlestir")
    monkeypatch.setattr(gun, "approval_record", lambda: world.record)
    assert gun.gate_approved(SHA) and not gun.gate_approved("e" * 40)


def test_the_drill_is_asked_by_its_workflow_name(monkeypatch):
    asked = {"workflow_runs": [
        {"name": "CI", "status": "completed", "conclusion": "success", "html_url": "u1", "head_sha": SHA},
        {"name": "Disaster recovery drill (Windows)", "status": "completed", "conclusion": "failure", "html_url": "u2",
         "head_sha": SHA}]}
    monkeypatch.setattr(kapi, "_get_json", lambda url: asked)
    assert kapi._ci(SHA)[0] is True and kapi._drill(SHA)[0] is False
    name = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "dr-drill.yml").read_text(encoding="utf-8")
    assert f"name: {kapi.DRILL}\n" in name
