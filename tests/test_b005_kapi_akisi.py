"""B-005 (denetim 28.11.2026, Yüksek), part 1: the release gate's `main()` flow had no test.

`scripts/surum_kapisi.py` is what lets code reach the live bot: nine rows, a lock and a fast-forward push to the
bot branch. Its pure rules are tested (test_claude_rules.py, test_surum_kapisi_*.py); `main()` itself, the part that
combines them, was never run. A wrong "all green" here puts an untested release on the live PC; a wrong "closed"
stops every install.

`main()` is run for real with everything outside it replaced by fakes: the paths are a temporary folder, git, the CI
query, the power state, the SLO measurement and the clock are canned, and `subprocess.run` is a recorder that refuses
any command it does not know (so a new git call in the gate cannot slip in unseen). No network, no real git, no push.

What is pinned: each row can close the gate alone; a closed gate never pushes, not even with --birlestir; an open gate
without --birlestir pushes nothing; the push is exactly `git push origin <sha>:refs/heads/<bot branch>` (never a
force); the lock is taken before and removed after the push, also when the push fails or raises, and a lock that
someone else holds is never removed; a failed push does not overwrite the saved SLO record.
Part 2 (scripts/guncelle.py, the updater) follows in its own file.
"""

import importlib.util
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("surum_kapisi_flow", ROOT / "scripts" / "surum_kapisi.py")
kapi = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kapi)

SHA = "a" * 40
LIVE_HEAD = "b" * 40
TIP = LIVE_HEAD  # the bot branch has not moved since the live install: one package at a time holds
VERSION = "0.99.166"
GOOD_SLO = {"Rapor teslimi": ("✅", 1.0), "Bot ayakta kalma": ("✅", 0.999), "Veri tazeliği": ("✅", 1.0)}


def at(day, hour, minute=0):
    return datetime(2026, 12, day, hour, minute)  # 02.12.2026 is a Wednesday, a session day


class World:
    """One run of the gate in a temporary world; `run(*argv)` returns (exit code, printed text)."""

    def __init__(self, tmp_path, monkeypatch, capsys):
        self.monkeypatch, self.capsys = monkeypatch, capsys
        self.live = tmp_path / "live"
        self.tools = tmp_path / "araclar"
        self.out = self.tools / "cikti"
        self.work = tmp_path / "worktree"
        for folder in (self.live / "logs", self.live / "data", self.out, self.work):
            folder.mkdir(parents=True)
        self.clock = at(2, 21, 0)  # evening: the next :40 run (21:40) is outside the session and report windows
        self.tests_declared = True
        self.dirty = ""
        self.ci = (True, "completed/success https://ci.example/1")
        self.ac = 1
        self.slo = dict(GOOD_SLO)
        self.previous_slo = dict(GOOD_SLO)
        self.tip, self.head = TIP, LIVE_HEAD
        self.tip_version, self.live_version = VERSION, VERSION
        self.changed = ["core/market/calendar.py", "tests/test_x.py"]
        self.fast_forward = True
        self.push = SimpleNamespace(returncode=0, stdout="To origin\n", stderr="")
        self.push_raises = None
        self.fetch = SimpleNamespace(returncode=0, stdout="", stderr="")
        self.hangs = set()  # {"fetch"}, {"push"}: that git command never ends by itself
        self.broken_git = set()  # {"status"}, {"diff"}: that git command fails: exit 128 and nothing on stdout
        self.sha_known = True
        self.git_calls, self.commands = [], []
        self.write_live_facts()

    def write_live_facts(self, errors=(), beats=4):
        started = f"2026-12-01 20:45:57 | INFO | bot.application | QuantBIST v{self.live_version} Telegram bot started (chat_id=1)."
        (self.live / "logs" / "quantbist.log").write_text(
            "\n".join([started, *errors]) + "\n", encoding="utf-8")
        rows = ["at,pid"] + [f"2026-12-01T21:{50 + i:02d}:00+03:00,27652" for i in range(beats)]
        (self.live / "logs" / "heartbeats.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")

    def fake_git(self, *args):
        self.git_calls.append(args)
        if args[0] in self.broken_git:
            return None
        if args[:2] == ("status", "--porcelain"):
            return self.dirty
        if args == ("rev-parse", "HEAD"):
            return self.head
        if args == ("rev-parse", f"origin/{kapi.BRANCH}"):
            return self.tip
        if args == ("show", "HEAD:pyproject.toml"):
            return f'[project]\nversion = "{self.live_version}"\n'
        if args == ("show", f"origin/{kapi.BRANCH}:pyproject.toml"):
            return f'[project]\nversion = "{self.tip_version}"\n'
        if args[:2] == ("diff", "--name-only"):
            return "\n".join(self.changed)
        raise AssertionError(f"unexpected git call: {args}")

    def fake_run(self, command, **kwargs):
        self.commands.append(command)
        if command[1] in self.hangs:
            if kwargs.get("timeout") is None:
                raise AssertionError(f"no timeout, the gate would wait for ever: {command}")
            raise subprocess.TimeoutExpired(command, kwargs["timeout"])
        if command[:2] == ["git", "fetch"]:
            return self.finished(self.fetch, kwargs)
        if command[:3] == ["git", "merge-base", "--is-ancestor"]:
            return SimpleNamespace(returncode=0 if self.fast_forward else 1, stdout="", stderr="")
        if command[:2] == ["git", "push"]:
            if self.push_raises:
                raise self.push_raises
            return self.finished(self.push, kwargs)
        if command[0] == "git":
            out = self.fake_git(*command[1:])
            return SimpleNamespace(returncode=128 if out is None else 0, stdout=out or "", stderr="")
        raise AssertionError(f"unexpected command: {command}")

    @staticmethod
    def finished(result, kwargs):
        """The canned result; its text also goes to the file the gate passed as stdout, if it passed one."""

        if hasattr(kwargs.get("stdout"), "write"):
            kwargs["stdout"].write((result.stdout + result.stderr).encode("utf-8"))
        return result

    def install(self):
        m, kp = self.monkeypatch, kapi
        m.setattr(kp, "LIVE", self.live)
        m.setattr(kp, "TOOLS", self.tools)
        m.setattr(kp, "OUT", self.out)
        m.setattr(kp, "STOP_FLAGS", (self.live / "data" / "otonom_dur.flag", self.out / "otonom_dur.flag"))
        m.setattr(kp, "LOCK", self.out / "birlestirme.lock")
        m.setattr(kp.subprocess, "run", self.fake_run)
        m.setattr(kp, "resolve_full_sha", lambda sha, cwd=None: SHA if self.sha_known else None)
        m.setattr(kp, "_ci", lambda sha: self.ci)
        m.setattr(kp, "_ac_line_status", lambda: self.ac)
        m.setattr(kp, "_slo_now", lambda: self.slo)
        clock = self.clock

        class Clock(datetime):
            @classmethod
            def now(cls, tz=None):
                return clock

        m.setattr(kp, "datetime", Clock)
        m.setattr(sys, "path", list(sys.path))  # main() puts the live folder on sys.path
        m.chdir(self.work)
        if self.previous_slo is not None:
            (self.out / "slo_son.json").write_text(json.dumps(self.previous_slo, ensure_ascii=False), encoding="utf-8")

    def run(self, *flags):
        self.install()
        argv = ["abc1234", *(["--testler-gecti"] if self.tests_declared else []), *flags]
        code = kapi.main(argv)
        return code, self.capsys.readouterr().out

    def pushes(self):
        return [c for c in self.commands if c[:2] == ["git", "push"]]

    @property
    def lock(self):
        return self.out / "birlestirme.lock"

    @property
    def saved_slo(self):
        path = self.out / "slo_son.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


@pytest.fixture
def world(tmp_path, monkeypatch, capsys):
    return World(tmp_path, monkeypatch, capsys)


def rows(text):
    """{full row label: passed} from the printed ✅/❌ lines. Two rows carry the number 0, so the number alone is no key."""

    found = {}
    for line in text.splitlines():
        if line[:1] in ("✅", "❌") and ":" in line:
            found[line[2:].split(":", 1)[0]] = line[0] == "✅"
    return found


def row(text, prefix):
    """Whether the one row whose label starts with `prefix` passed."""

    hits = [ok for label, ok in rows(text).items() if label.startswith(prefix)]
    assert len(hits) == 1, f"{prefix!r} matched {len(hits)} rows in:\n{text}"
    return hits[0]


# --- the happy path ---------------------------------------------------------------------------------

def test_all_rows_pass_and_the_gate_is_open_without_pushing(world):
    code, text = world.run()

    assert code == 0, text
    assert "KAPI: AÇIK" in text
    assert set(rows(text).values()) == {True}
    assert len(rows(text)) == 10  # rows 0 (two), 1 ... 8
    assert world.pushes() == [] and not world.lock.exists()


def test_open_gate_with_birlestir_pushes_exactly_a_fast_forward_and_frees_the_lock(world):
    code, text = world.run("--birlestir")

    assert code == 0, text
    assert world.pushes() == [["git", "push", "origin", f"{SHA}:refs/heads/{kapi.BRANCH}"]]
    assert "--force" not in " ".join(world.pushes()[0]) and "+" not in world.pushes()[0][-1]
    assert f"BİRLEŞTİ {SHA[:7]}" in text
    assert not world.lock.exists()
    assert world.saved_slo == {k: list(v) for k, v in GOOD_SLO.items()}


def test_the_power_state_of_every_run_is_appended_to_the_power_log(world):
    world.run()
    world.run()

    lines = (world.out / "kapi_guc.csv").read_text(encoding="utf-8").splitlines()
    assert lines[0] == "zaman,sha,guc" and len(lines) == 3 and lines[1].endswith(f"{SHA[:7]},şebeke")


# --- one closed row closes the gate, and a closed gate never pushes ------------------------------------

def closing(world, prefix, mutate, expect_text=None):
    mutate(world)
    code, text = world.run("--birlestir")
    assert code == 1, text
    assert "KAPI: KAPALI" in text
    failed = [label for label, ok in rows(text).items() if not ok]
    assert len(failed) == 1 and failed[0].startswith(prefix), (prefix, failed, text)  # that row alone closed it
    assert world.pushes() == [], "a closed gate pushed"
    assert not world.lock.exists()
    if expect_text:
        assert expect_text in text
    return text


def test_row_0_a_stop_flag_closes_the_gate(world):
    closing(world, "0 durdurma", lambda w: (w.live / "data" / "otonom_dur.flag").write_text("dur", encoding="utf-8"), "otonom_dur.flag")


def test_row_0_a_local_change_in_the_live_folder_closes_the_gate(world):
    text = closing(world, "0 canlı", lambda w: setattr(w, "dirty", " M core/x.py"))
    assert "core/x.py" in text


def test_row_1_tests_not_declared_close_the_gate(world):
    closing(world, "1", lambda w: setattr(w, "tests_declared", False), "BEYAN YOK")


def test_row_1_a_red_ci_closes_the_gate(world):
    closing(world, "1", lambda w: setattr(w, "ci", (False, "completed/failure https://ci.example/2")), "failure")


def test_row_2_a_live_version_that_logs_an_error_closes_the_gate(world):
    error = "2026-12-01 22:00:00 | ERROR | core.reports.daily | gönderilemedi"
    world.write_live_facts(errors=[error])
    closing(world, "2", lambda w: None, "1 ERROR")


def test_row_2_an_external_library_error_does_not_close_it(world):
    """B-040: a yfinance ERROR line is counted but never closes row 2."""

    world.write_live_facts(errors=["2026-12-01 22:00:00 | ERROR | yfinance | possibly delisted"])
    code, text = world.run()

    assert row(text, "2") is True and code == 0, text
    assert "dış kaynak ERROR 1" in text


def test_row_2_fewer_than_three_heartbeats_close_the_gate(world):
    world.write_live_facts(beats=2)
    closing(world, "2", lambda w: None, "2 yaşam sinyali")


def test_row_3_a_worse_slo_closes_the_gate(world):
    closing(world, "3", lambda w: w.slo.update({"Bot ayakta kalma": ("⚠️", 0.96)}), "Bot ayakta kalma")


def test_row_3_without_a_previous_record_the_gate_stays_closed(world):
    world.previous_slo = None
    closing(world, "3", lambda w: None, "önceki kayıt yok")
    assert world.saved_slo is None


def test_row_4_a_session_hour_install_closes_the_gate(world):
    world.clock = at(2, 11, 0)  # CI +25 min, the 11:40 run: inside 09:40-18:15 on a Wednesday
    closing(world, "4", lambda w: None, "seans saatinde")


def test_row_4_a_slow_ci_that_would_install_at_23_40_closes_the_gate(world):
    """S207: the usual 25 minutes give 22:40, a slow CI gives 23:40; main() has to ask merge_window."""

    world.clock = at(2, 22, 5)
    closing(world, "4", lambda w: None, "kullanılmaz")


def test_row_4_a_weekend_is_open_all_day(world):
    world.clock = datetime(2026, 12, 5, 11, 0)  # Saturday
    code, text = world.run()

    assert row(text, "4") is True and code == 0, text


def test_row_5_a_second_package_closes_the_gate(world):
    closing(world, "5", lambda w: (setattr(w, "tip", "c" * 40), setattr(w, "tip_version", "0.99.167")))


def test_row_5_a_branch_tip_with_the_live_version_is_not_pending(world):
    """K-95: a docs/tests merge keeps the live version, the updater never installs it, so it blocks nothing."""

    world.tip, world.tip_version = "c" * 40, VERSION
    code, text = world.run()

    assert row(text, "5") is True and code == 0, text


def test_row_5_four_installs_the_same_day_close_the_gate(world):
    """installs_on counts a "bot started" line whose version differs from the one before it, on the day."""

    def started(hour, version):
        return f"2026-12-02 {hour:02d}:45:00 | INFO | bot.application | QuantBIST v{version} Telegram bot started (chat_id=1)."

    day = [started(7, "0.99.161"), started(8, "0.99.162"), started(9, "0.99.163"), started(10, VERSION)]
    (world.live / "logs" / "quantbist.log").write_text(
        "\n".join([started(19, "0.99.160").replace("2026-12-02", "2026-12-01"), *day]) + "\n", encoding="utf-8")
    beats = ["at,pid"] + [f"2026-12-02T11:{i:02d}:00+03:00,27652" for i in range(10, 14)]  # after the last start
    (world.live / "logs" / "heartbeats.csv").write_text("\n".join(beats) + "\n", encoding="utf-8")
    code, text = world.run("--birlestir")

    assert code == 1 and row(text, "5") is False, text
    assert row(text, "2") is True  # the live version itself is healthy; only the install count closes the gate
    assert "kurulan 4" in text
    assert world.pushes() == []


def test_row_6_a_chain_that_is_not_a_fast_forward_closes_the_gate(world):
    closing(world, "6", lambda w: setattr(w, "fast_forward", False))


def test_row_7_a_package_that_touches_the_updater_closes_the_gate(world):
    text = closing(world, "7", lambda w: setattr(w, "changed", ["core/x.py", "scripts/guncelle.py"]))
    assert "scripts/guncelle.py" in text


def test_row_7_every_alone_file_is_refused(world):
    for name in kapi.ALONE:
        world.changed = [name]
        _, text = world.run()
        assert row(text, "7") is False, name


def test_row_8_battery_power_closes_the_gate(world):
    closing(world, "8", lambda w: setattr(w, "ac", 0), "pil")


def test_row_8_an_unknown_power_state_counts_as_not_mains(world):
    closing(world, "8", lambda w: setattr(w, "ac", None), "bilinmiyor")


# --- refusals before the rows -----------------------------------------------------------------------

def test_an_unresolvable_sha_returns_2_and_checks_nothing(world):
    world.sha_known = False
    code, text = world.run("--birlestir")

    assert code == 2 and "SHA çözümlenemedi" in text
    assert world.git_calls == [] and world.pushes() == []


def test_running_from_the_live_folder_is_refused(world, monkeypatch):
    world.work = world.live / "logs"  # a folder inside the live install
    code, text = world.run("--birlestir")

    assert code == 2 and "canlı klasörden çalıştırılamaz" in text
    assert world.pushes() == []


# --- the lock and the push ------------------------------------------------------------------------------

def test_a_lock_held_by_another_session_stops_the_merge_and_is_left_alone(world):
    world.out.mkdir(exist_ok=True)
    world.lock.write_text("başka oturum", encoding="utf-8")
    code, text = world.run("--birlestir")

    assert code == 1 and "başka bir oturum birleştiriyor" in text
    assert world.pushes() == []
    assert world.lock.read_text(encoding="utf-8") == "başka oturum"  # not ours: never deleted


def test_a_failed_push_returns_its_code_frees_the_lock_and_keeps_the_old_slo_record(world):
    world.push = SimpleNamespace(returncode=1, stdout="", stderr="! [rejected] non-fast-forward\n")
    code, text = world.run("--birlestir")

    assert code == 1
    assert "non-fast-forward" in text and "BİRLEŞTİ" not in text
    assert not world.lock.exists()
    assert world.saved_slo == {k: list(v) for k, v in GOOD_SLO.items()}  # the previous record, untouched


def test_the_lock_is_freed_even_when_the_push_raises(world):
    world.push_raises = RuntimeError("git yok")
    world.install()
    with pytest.raises(RuntimeError):
        kapi.main(["abc1234", "--testler-gecti", "--birlestir"])

    assert not world.lock.exists()


# --- S143: a git command that fails or never ends ---------------------------------------------------------

def test_a_failed_fetch_closes_the_gate(world):
    """The rows about the bot branch would judge the last fetched state, not the remote's: never ✅ on that."""

    world.fetch = SimpleNamespace(returncode=128, stdout="", stderr="fatal: unable to access the remote\n")
    text = closing(world, "0 uzak bot dalı", lambda w: None, "çıkış 128")
    assert "unable to access the remote" in text


def test_a_fetch_that_never_ends_closes_the_gate(world):
    closing(world, "0 uzak bot dalı", lambda w: w.hangs.add("fetch"), "bitmedi")


def test_a_push_that_never_ends_is_an_unknown_result_never_a_success(world):
    world.hangs.add("push")
    world.slo["Rapor teslimi"] = ("✅", 0.999)  # differs from the saved record, so a write would show
    code, text = world.run("--birlestir")

    assert "KAPI: AÇIK" in text and len(world.pushes()) == 1
    assert code not in (0, None), text
    assert "❌ SONUÇ BİLİNMİYOR" in text and f"git ls-remote origin refs/heads/{kapi.BRANCH}" in text
    assert "BİRLEŞTİ" not in text
    assert not world.lock.exists()
    assert world.saved_slo == {k: list(v) for k, v in GOOD_SLO.items()}  # not recorded as an install


def test_a_git_status_that_fails_is_not_a_clean_live_folder(world):
    """`git status` prints nothing both when the folder is clean and when git itself fails."""

    closing(world, "0 canlı", lambda w: w.broken_git.add("status"), "git status")


def test_a_git_diff_that_fails_is_not_a_package_without_exceptions(world):
    closing(world, "7", lambda w: w.broken_git.add("diff"), "git diff")


def test_the_time_limit_holds_when_a_helper_process_keeps_the_output_open():
    """git fetch and push start git-remote-https; killing git leaves it alive with the output still open. Reading a
    pipe to its end would wait for it, so on Windows the time limit would not be one. Real processes, no git."""

    child = "import time; print('child', flush=True); time.sleep(20)"
    parent = f"import subprocess, sys; print('parent', flush=True); subprocess.run([sys.executable, '-c', {child!r}])"
    began = time.monotonic()
    code, text = kapi._run_limited([sys.executable, "-c", parent], cwd=ROOT.anchor, timeout=4)

    assert code is None  # None: not finished in time
    assert time.monotonic() - began < 15
    assert "parent" in text
    child = "import sys; sys.stdout.buffer.write('ş'.encode()); raise SystemExit(5)"  # bytes: any console code page
    assert kapi._run_limited([sys.executable, "-c", child], cwd=ROOT.anchor, timeout=60) == (5, "ş")


# --- the records --------------------------------------------------------------------------------------------

def test_slo_kaydet_writes_the_record_even_when_the_gate_is_closed(world):
    world.ac = 0
    world.slo = {"Rapor teslimi": ("✅", 0.995), "Bot ayakta kalma": ("✅", 0.999), "Veri tazeliği": ("✅", 1.0)}
    code, text = world.run("--slo-kaydet")

    assert code == 1 and "KAPI: KAPALI" in text and "SLO kaydı" in text
    assert world.saved_slo["Rapor teslimi"] == ["✅", 0.995]


def test_a_critical_slo_prints_the_brake_line(world):
    world.slo["Veri tazeliği"] = ("🛑", 0.5)
    code, text = world.run()

    assert "FREN: KRİTİK SLO ['Veri tazeliği']" in text
    assert code == 1  # a critical SLO is also a worse SLO: row 3 closes


def test_a_renamed_updater_or_backup_file_is_still_an_exception(tmp_path):
    """S223: git names a renamed file only by its new name unless told not to, so moving scripts/guncelle.py away
    left row 7 at "yok". A real git repo, no network."""

    def git(*args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=tmp_path,
                              check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()

    git("init", "-q")
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "guncelle.py").write_text("print('updater')\n" * 20, encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "one")
    before = git("rev-parse", "HEAD")
    git("mv", "scripts/guncelle.py", "scripts/yeni_ad.py")
    git("commit", "-q", "-m", "two")

    changed = kapi.changed_files(before, git("rev-parse", "HEAD"), tmp_path)

    assert kapi.alone_files(changed) == ["scripts/guncelle.py"]
    assert kapi.changed_files("0" * 40, before, tmp_path) is None  # git failed: unknown, never "no files"
