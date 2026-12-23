"""
The guard behind "tests never write to the real data/, logs/, docs/ or reports/ folders" (and, on CI, the tools folder's cikti/).

tests/conftest.py takes a snapshot of those folders when the test session
starts and fails the session if anything was created, changed or
deleted. These tests check the guard itself on a temporary folder, and
which folders it is held to (B-020, audit 28.11.2026: it used to be data/
and logs/ only, so a test that wrote into docs/, reports/ or cikti/ went
unnoticed).
"""

import contextlib
import importlib.util
import io
import os
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from core import otonom
from core.config import paths
from tests import conftest
from tests.write_guard import changes, real_folders, snapshot, violation_message


class WriteGuardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "ledger.csv").write_text("id,date\n", encoding="utf-8")
        (self.root / "sub").mkdir()
        (self.root / "sub" / "old.txt").write_text("x", encoding="utf-8")
        self.before = snapshot([self.root])

    def test_nothing_changed(self):
        self.assertEqual(changes(self.before, snapshot([self.root])), [])

    def test_created_file_is_caught(self):
        (self.root / "new.json").write_text("{}", encoding="utf-8")
        self.assertEqual(changes(self.before, snapshot([self.root])), [f"oluşturuldu: {self.root / 'new.json'}"])

    def test_changed_file_is_caught_even_with_the_same_size_and_time(self):
        path = self.root / "ledger.csv"
        stat = path.stat()
        path.write_text("id,DATE\n", encoding="utf-8")  # same size
        os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))  # same time
        self.assertEqual(changes(self.before, snapshot([self.root])), [f"değişti: {path}"])

    def test_appended_file_is_caught(self):
        with open(self.root / "ledger.csv", "a", encoding="utf-8") as fh:
            fh.write("1,2026-10-27\n")
        self.assertEqual(changes(self.before, snapshot([self.root])), [f"değişti: {self.root / 'ledger.csv'}"])

    def test_deleted_file_is_caught(self):
        (self.root / "sub" / "old.txt").unlink()
        self.assertEqual(changes(self.before, snapshot([self.root])), [f"silindi: {self.root / 'sub' / 'old.txt'}"])

    def test_missing_folder_is_fine(self):
        self.assertEqual(snapshot([self.root / "yok"]), {})


class LiveFilesTest(unittest.TestCase):
    def test_files_of_the_running_bot_count_only_on_ci(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "heartbeat.txt").write_text("1", encoding="utf-8")
            (root / "ledger.csv").write_text("x", encoding="utf-8")
            self.assertEqual(set(snapshot([root], strict=False)), {str(root / "ledger.csv")})
            self.assertEqual(len(snapshot([root], strict=True)), 2)



class RealFoldersTest(unittest.TestCase):
    """B-020: the folders the whole run is held to."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for folder in ("docs", "reports", "tools/cikti", "data", "logs"):
            (self.root / folder).mkdir(parents=True)
        (self.root / "docs" / "KARARLAR.md").write_text("K-1\n", encoding="utf-8")
        # the guard reads the repository root and the tools folder when it is asked, not when this module was imported;
        # data/, logs/ and the gate's cikti/ go to the temporary folder too (queue item 83: the real ones are written
        # by the running bot, the robot and the coordinator while the tests run)
        for patcher in (mock.patch.object(paths, "ROOT_DIR", self.root), mock.patch.object(otonom, "TOOLS_DIR", self.root / "tools"),
                        mock.patch.object(paths, "DATA_DIR", self.root / "data"), mock.patch.object(paths, "LOG_DIR", self.root / "logs")):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.gate_output = mock.patch("tests.write_guard._gate_output", return_value=self.root / "tools" / "cikti")
        self.gate_output.start()
        self.addCleanup(mock.patch.stopall)

    def test_the_write_tests_here_snapshot_only_the_temporary_folder(self):
        """Queue item 83 (19.12, 23.12): these tests snapshot real_folders() twice and compare. Pointing at the real data/,
        logs/ and the gate's cikti/, a write by the bot, the robot or the coordinator between the two snapshots failed
        them (reproduced 23.12: a file rewritten every 20 ms in logs/ failed 6 of 6 runs)."""
        for folder in real_folders(strict=True):
            self.assertTrue(Path(folder).is_relative_to(self.root), f"a real folder in the guard's own tests: {folder}")

    def test_outside_ci_data_logs_docs_and_reports_are_watched_and_cikti_is_not(self):
        self.assertEqual(real_folders(strict=False), [paths.DATA_DIR, paths.LOG_DIR, self.root / "docs", self.root / "reports"])

    def test_on_ci_the_tools_cikti_is_watched_too(self):
        self.gate_output.stop()  # this test reads the real wiring to the gate's OUT; it writes nothing
        folders = real_folders(strict=True)

        self.assertEqual(folders[:4], real_folders(strict=False))
        self.assertIn(self.root / "tools" / "cikti", folders)  # core.otonom.TOOLS_DIR's
        # and the release gate's own (scripts/surum_kapisi.py, loaded by path as its tests do): the same folder by default
        spec = importlib.util.spec_from_file_location("surum_kapisi_for_the_guard_test", Path(conftest.__file__).parents[1] / "scripts" / "surum_kapisi.py")
        gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gate)
        self.assertIn(Path(gate.OUT), folders)

    def test_ci_is_what_makes_it_strict_when_nothing_is_said(self):
        with mock.patch.dict(os.environ, {"CI": "true"}):
            self.assertEqual(len(real_folders()), len(real_folders(strict=True)))
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("CI", None)
            self.assertEqual(real_folders(), real_folders(strict=False))

    def test_a_write_into_docs_is_caught(self):
        before = snapshot(real_folders(strict=False), strict=True)
        (self.root / "docs" / "KARARLAR.md").write_text("K-1\nK-2\n", encoding="utf-8")
        (self.root / "docs" / "YENI.md").write_text("x", encoding="utf-8")

        found = changes(before, snapshot(real_folders(strict=False), strict=True))

        self.assertEqual(found, [f"oluşturuldu: {self.root / 'docs' / 'YENI.md'}", f"değişti: {self.root / 'docs' / 'KARARLAR.md'}"])

    def test_a_write_into_reports_is_caught_and_a_deleted_file_too(self):
        (self.root / "reports" / "output").mkdir()
        (self.root / "reports" / "output" / "eski.txt").write_text("x", encoding="utf-8")
        before = snapshot(real_folders(strict=False), strict=True)
        (self.root / "reports" / "output" / "yeni.txt").write_text("x", encoding="utf-8")
        (self.root / "reports" / "output" / "eski.txt").unlink()

        found = changes(before, snapshot(real_folders(strict=False), strict=True))

        self.assertEqual(found, [f"oluşturuldu: {self.root / 'reports' / 'output' / 'yeni.txt'}",
                                 f"silindi: {self.root / 'reports' / 'output' / 'eski.txt'}"])

    def test_a_write_into_cikti_is_caught_on_ci_and_not_looked_at_outside_it(self):
        before_ci = snapshot(real_folders(strict=True), strict=True)
        before_pc = snapshot(real_folders(strict=False), strict=True)
        (self.root / "tools" / "cikti" / "OTONOM_RAPOR.md").write_text("x", encoding="utf-8")

        self.assertEqual(changes(before_ci, snapshot(real_folders(strict=True), strict=True)),
                         [f"oluşturuldu: {self.root / 'tools' / 'cikti' / 'OTONOM_RAPOR.md'}"])
        self.assertEqual(changes(before_pc, snapshot(real_folders(strict=False), strict=True)), [])  # the robot's file on the user's PC

    def test_the_message_names_every_folder_it_watched(self):
        message = violation_message([f"oluşturuldu: {self.root / 'docs' / 'YENI.md'}"], real_folders(strict=True))

        for name in ("data/", "logs/", "docs/", "reports/", "cikti/"):
            self.assertIn(name, message)
        self.assertEqual(message.count("cikti/"), 1)  # the robot's and the gate's folder are one: named once
        self.assertIn(str(self.root / "docs" / "YENI.md"), message)


class SessionHookTest(unittest.TestCase):
    """The hook itself (tests/conftest.py pytest_sessionfinish), on temporary folders standing in for the real ones."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folders = [self.root / "docs", self.root / "reports"]
        for folder in self.folders:
            folder.mkdir()
        (self.root / "docs" / "KARARLAR.md").write_text("K-1\n", encoding="utf-8")
        for patcher in (mock.patch.object(conftest, "_FOLDERS", self.folders),
                        mock.patch.object(conftest, "_BEFORE", snapshot(self.folders, strict=True))):
            patcher.start()
            self.addCleanup(patcher.stop)

    def finish(self):
        session, out = types.SimpleNamespace(exitstatus=0), io.StringIO()
        with contextlib.redirect_stdout(out):
            conftest.pytest_sessionfinish(session, 0)
        return session.exitstatus, out.getvalue()

    def test_a_run_that_touched_nothing_is_left_as_it_was(self):
        self.assertEqual(self.finish(), (0, ""))

    def test_a_run_that_wrote_into_docs_fails_and_says_where(self):
        (self.root / "docs" / "YENI.md").write_text("x", encoding="utf-8")

        status, out = self.finish()

        self.assertEqual(status, 1)
        self.assertIn("Tests touched a real folder (docs/, reports/)", out)
        self.assertIn("YENI.md", out)

    def test_a_run_that_changed_or_deleted_a_report_fails_too(self):
        (self.root / "reports" / "gunluk.txt").write_text("x", encoding="utf-8")
        with mock.patch.object(conftest, "_BEFORE", snapshot(self.folders, strict=True)):
            (self.root / "reports" / "gunluk.txt").unlink()

            status, out = self.finish()

        self.assertEqual(status, 1)
        self.assertIn("gunluk.txt", out)


class SessionGuardTest(unittest.TestCase):
    def test_the_run_is_held_to_the_folders_real_folders_names(self):
        """tests/conftest.py takes the list once when the run starts: data/, logs/, docs/ and reports/ always."""

        self.assertEqual(conftest._FOLDERS[:4], [paths.DATA_DIR, paths.LOG_DIR, paths.ROOT_DIR / "docs", paths.ROOT_DIR / "reports"])
        docs = str(paths.ROOT_DIR / "docs")
        self.assertTrue(any(path.startswith(docs) for path in conftest._BEFORE))  # the tracked documents are in the snapshot
