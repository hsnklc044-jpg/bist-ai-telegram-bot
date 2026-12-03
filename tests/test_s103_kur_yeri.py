"""S103 registry location (second eye on b1ee9b5, merkez 03.12.2026, item 4): `kur` writes into the measurement
working copy's own data folder (data/deneyler next to its code), and stops with a clear message, writing nothing, when
that data folder (or the registry folder, or a folder above them) is a junction or symbolic link that resolves into
the live install. A link elsewhere, or no link, is not refused.

Temporary folders only: a stand-in "live" folder and a working copy whose data folder is a junction (Windows) or a
symbolic link (elsewhere) into it. The real live folder is never touched; no measurement.
"""

from __future__ import annotations

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from core.research import experiments
from core.research import kayitli_denemeler as kd


def _link(link: Path, target: Path) -> None:
    """A directory junction on Windows (no special rights needed), a symbolic link elsewhere."""

    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    else:
        os.symlink(target, link, target_is_directory=True)


def _unlink(link: Path) -> None:
    """Remove the link itself, never what it points to."""

    if os.name == "nt":
        os.rmdir(link)
    else:
        os.unlink(link)


class RegistryLocationTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.live = self.tmp / "canli"
        (self.live / "data").mkdir(parents=True)
        (self.live / "data" / "market.db").write_bytes(b"canli")
        self.copy = self.tmp / "olcum-kopyasi"
        self.copy.mkdir()

    def linked_data(self, target: Path) -> Path:
        data = self.copy / "data"
        _link(data, target)
        self.addCleanup(_unlink, data)  # runs before the folder's own cleanup
        return data

    def live_files(self) -> list[str]:
        return sorted(p.relative_to(self.live).as_posix() for p in self.live.rglob("*"))

    def test_a_data_folder_linked_into_the_live_install_is_refused_and_nothing_is_written(self):
        data = self.linked_data(self.live / "data")
        before = self.live_files()
        why = kd.live_link(data / "deneyler", live=self.live)
        self.assertIsNotNone(why)
        self.assertIn("canlı", why)
        with self.assertRaises(kd.LiveFolderError) as caught:
            kd.install(root=data / "deneyler", live=self.live)
        self.assertIn("kendi data klasörüne", str(caught.exception))
        self.assertEqual(self.live_files(), before)  # no registry and no half-built side folder in the live data

    def test_a_registry_folder_linked_into_the_live_install_is_refused(self):
        (self.copy / "data").mkdir()
        (self.live / "data" / "deneyler-hedef").mkdir()
        link = self.copy / "data" / "deneyler"
        _link(link, self.live / "data" / "deneyler-hedef")
        self.addCleanup(_unlink, link)
        with self.assertRaises(kd.LiveFolderError):
            kd.install(root=link, live=self.live)
        self.assertEqual(list((self.live / "data" / "deneyler-hedef").iterdir()), [])

    def test_the_copys_own_data_folder_is_used(self):
        root = self.copy / "data" / "deneyler"
        self.assertIsNone(kd.live_link(root, live=self.live))
        self.assertEqual(kd.install(root=root, live=self.live), kd.read().head)
        self.assertTrue((root / experiments.MANIFEST).is_file())
        self.assertEqual(self.live_files(), ["data", "data/market.db"])

    def test_a_link_that_does_not_lead_into_the_live_install_is_not_refused(self):
        elsewhere = self.tmp / "baska-veri"
        elsewhere.mkdir()
        data = self.linked_data(elsewhere)
        self.assertIsNone(kd.live_link(data / "deneyler", live=self.live))
        kd.install(root=data / "deneyler", live=self.live)
        self.assertTrue((elsewhere / "deneyler" / experiments.MANIFEST).is_file())

    def test_the_command_stops_with_a_message_and_writes_nothing(self):
        data = self.linked_data(self.live / "data")
        before = self.live_files()
        out = io.StringIO()
        with mock.patch.object(experiments, "ROOT", data / "deneyler"), mock.patch.object(kd, "LIVE", self.live), \
                contextlib.redirect_stdout(out):
            code = kd.main(["kur"])
        self.assertEqual(code, 1)
        self.assertIn("kurulmadı", out.getvalue())
        self.assertIn("canlı", out.getvalue())
        self.assertEqual(self.live_files(), before)

    def test_the_default_registry_is_the_working_copys_own_data_folder(self):
        import inspect

        from core.config import paths

        default = inspect.signature(experiments.register).parameters["root"].default  # ROOT as imported
        self.assertEqual(default, kd.REPO / "data" / "deneyler")
        self.assertEqual(paths.DATA_DIR, kd.REPO / "data")
        self.assertEqual(kd.LIVE, Path(r"C:\Projeler\QuantBIST-yeni"))


class LiveFolderItselfTest(unittest.TestCase):
    """Second eye on c91bd5c (76cc081 gap): a registry root that is the live folder itself or under it, with no link
    involved, is refused too: by `kur` (live_link, install, main) and by experiments.register and record_result.
    A stand-in live folder in a temporary folder (experiments.LIVE and kd.LIVE patched); the real one is never touched."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.live = self.tmp / "canli"
        (self.live / "data").mkdir(parents=True)
        (self.live / "data" / "market.db").write_bytes(b"canli")
        self.root = self.live / "data" / "deneyler"

    def live_files(self) -> list[str]:
        return sorted(p.relative_to(self.live).as_posix() for p in self.live.rglob("*"))

    def register(self, root: Path) -> Path:
        return experiments.register("a4-ornek", {"soru": "deneme"}, "abc1234", "sha256:00", {}, root=root)

    def test_the_live_folder_itself_and_every_folder_under_it_is_refused_without_a_link(self):
        for root in (self.live, self.live / "data", self.root, self.root / "alt"):
            why = kd.live_link(root, live=self.live)
            self.assertIsNotNone(why, root)
            self.assertIn("canlı", why)
        for root in (self.tmp / "canli-kopya" / "data" / "deneyler", self.tmp / "deneyler", self.tmp):
            self.assertIsNone(kd.live_link(root, live=self.live), root)  # a sibling with the same prefix is not live

    def test_install_into_the_live_data_folder_is_refused_and_nothing_is_written(self):
        before = self.live_files()
        with self.assertRaises(kd.LiveFolderError) as caught:
            kd.install(root=self.root, live=self.live)
        self.assertIn("canlı klasöre hiçbir şey yazılmadı", str(caught.exception))
        self.assertEqual(self.live_files(), before)

    def test_the_command_stops_when_the_registry_is_in_the_live_folder(self):
        before = self.live_files()
        out = io.StringIO()
        with mock.patch.object(experiments, "ROOT", self.root), mock.patch.object(kd, "LIVE", self.live), \
                mock.patch.object(experiments, "LIVE", self.live), contextlib.redirect_stdout(out):
            code = kd.main(["kur"])
        self.assertEqual(code, 1)
        self.assertIn("kurulmadı", out.getvalue())
        self.assertIn("canlı", out.getvalue())
        self.assertEqual(self.live_files(), before)

    def test_register_refuses_the_live_folder_and_writes_nothing(self):
        before = self.live_files()
        with mock.patch.object(experiments, "LIVE", self.live):
            for root in (self.root, self.live):
                with self.assertRaises(experiments.LiveFolderError):
                    self.register(root)
        self.assertEqual(self.live_files(), before)
        self.assertIs(kd.LiveFolderError, experiments.LiveFolderError)

    def test_register_refuses_a_data_folder_linked_into_the_live_folder(self):
        copy = self.tmp / "olcum-kopyasi"
        copy.mkdir()
        _link(copy / "data", self.live / "data")
        self.addCleanup(_unlink, copy / "data")
        before = self.live_files()
        with mock.patch.object(experiments, "LIVE", self.live), self.assertRaises(experiments.LiveFolderError):
            self.register(copy / "data" / "deneyler")
        self.assertEqual(self.live_files(), before)

    def test_record_result_refuses_the_live_folder_and_writes_nothing(self):
        self.register(self.root)  # the stand-in is not under the real live folder, so this is allowed
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        with mock.patch.object(experiments, "LIVE", self.live), self.assertRaises(experiments.LiveFolderError):
            experiments.record_result("a4-ornek", {"sharpe": 0.1}, root=self.root)
        self.assertEqual({p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}, before)
        self.assertEqual(experiments.trial_count(root=self.root), 0)

    def test_a_registry_outside_the_live_folder_is_written_as_before(self):
        root = self.tmp / "olcum-kopyasi" / "data" / "deneyler"
        with mock.patch.object(experiments, "LIVE", self.live):
            self.register(root)
            self.assertEqual(experiments.record_result("a4-ornek", {"sharpe": 0.1}, root=root), 1)
        self.assertEqual(experiments.LIVE, Path(r"C:\Projeler\QuantBIST-yeni"))


if __name__ == "__main__":
    unittest.main()
