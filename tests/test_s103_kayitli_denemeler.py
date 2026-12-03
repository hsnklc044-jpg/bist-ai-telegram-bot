"""S103 and the S93 second eye's finding 1 (merkez, 03.12.2026; K-133 (5), K-93 (4), K-137): DSR's registered trials.

Before: research.registered_trials() counted every run in data/deneyler, nothing pinned Group B's N to 14, and
experiments.verify() ran without a stored head, so a registry cut consistently at its tail lowered N (13 -> 10 in the
second eye) while verify() returned []. Now:
- the 14 registered trials are a versioned list, docs/KAYITLI_DENEMELER.md (core.research.kayitli_denemeler), pinned
  to KAYITLI_N = 14, with the one line that reconciles RESEARCH_LOG's 13 rules with K-93 (4)'s 14 and the head digest
  the registry built from it must contain;
- the live registry is built from the list by one explicit command at measurement time (`kur`): only where there is
  no registry yet, deterministically (the list's date as every timestamp), into a side folder that is renamed into
  place only when its head equals the stored one;
- an experiment registered as a re-measurement (K-133 (5)) is marked in its kayit.json and its runs never count;
- N is 14 only when the registry contains the stored head and its counted trials are exactly the listed ones: a cut
  tail, a second run of a listed trial or an unlisted trial gives no N ("hesaplanmadı") instead of another number.
Temporary registries and lists only; no measurement.
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from core.backtest import research
from core.research import experiments
from core.research import kayitli_denemeler as kd

LIVE = ("canli-guclu-pozitif", "canli-pozitif", "canli-notr", "canli-negatif", "canli-guclu-negatif")
MAIN = ("ana-bot-sinyali", "ana-bot-sinyali-rejim", "ana-trend", "ana-momentum-6ay", "ana-momentum-6ay-rejim",
        "ana-momentum-walk-forward")
PHASE3 = ("a3-h1-dusuk-oynaklik", "a3-h2-endeks-trendi", "a3-h3-ay-donumu")


class _Root(unittest.TestCase):
    """A temporary data/deneyler in place of the real one (experiments.ROOT is looked up when used)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.root = self.tmp / "deneyler"
        patcher = mock.patch.object(experiments, "ROOT", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)

    def files(self, root: Path) -> dict[str, bytes]:
        return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


class ListTest(unittest.TestCase):
    def test_the_committed_list_has_the_14_registered_trials_of_k93(self):
        listed = kd.read()
        self.assertEqual(kd.KAYITLI_N, 14)
        self.assertEqual(tuple(t.name for t in listed.trials), MAIN + PHASE3 + LIVE)
        self.assertEqual([t.no for t in listed.trials], list(range(1, 15)))
        self.assertTrue(all(t.source for t in listed.trials))

    def test_the_list_reconciles_13_and_14_in_one_line(self):
        text = kd.LIST_FILE.read_text(encoding="utf-8")
        line = next(ln for ln in text.splitlines() if ln.startswith("**13 ile 14"))
        for needle in ("6 ana tablo", "4 aday kural", "Aşama 3'ün 3", "5 canlı görünüm", "13 − 4 + 5 = 14"):
            self.assertIn(needle, line)

    def test_the_stored_head_is_the_head_the_list_builds(self):
        listed = kd.read()
        self.assertRegex(listed.head, r"^28:[0-9a-f]{64}$")  # 14 records and 14 counted runs
        self.assertEqual(kd.head_of(listed), listed.head)

    def test_a_list_of_another_length_or_with_a_bad_row_is_refused(self):
        text = kd.LIST_FILE.read_text(encoding="utf-8")
        rows = [ln for ln in text.splitlines() if re.match(r"^\| \d+ \|", ln)]
        cases = {
            "13 rows": text.replace(rows[-1] + "\n", ""),
            "a repeated name": text.replace("| 2 | ana-bot-sinyali-rejim |", "| 2 | ana-bot-sinyali |"),
            "a gap in the numbers": text.replace("| 14 | canli-guclu-negatif |", "| 15 | canli-guclu-negatif |"),
            "no stored head": re.sub(r"Beklenen baş özeti: `[^`]*`", "", text),
        }
        with tempfile.TemporaryDirectory() as tmp:
            for case, changed in cases.items():
                with self.subTest(case):
                    path = Path(tmp) / "liste.md"
                    path.write_text(changed, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        kd.read(path)


class InstallTest(_Root):
    def test_install_builds_the_registry_with_the_stored_head(self):
        listed = kd.read()
        self.assertEqual(kd.install(), listed.head)
        self.assertEqual(experiments.head(self.root), listed.head)
        self.assertEqual(experiments.verify(self.root, expected_head=listed.head), [])
        self.assertEqual(experiments.trial_count(root=self.root), 14)
        record = json.loads((self.root / "a3-h1-dusuk-oynaklik" / experiments.RECORD).read_text(encoding="utf-8"))
        self.assertEqual(record["on_kayit"]["liste"], "docs/KAYITLI_DENEMELER.md")
        self.assertNotIn("yeniden_olcum", record)

    def test_the_same_list_builds_the_same_bytes(self):
        kd.install()
        other = self.tmp / "baska" / "deneyler"
        kd.install(root=other)
        self.assertEqual(self.files(self.root), self.files(other))

    def test_install_never_writes_into_an_existing_registry(self):
        experiments.register("baska", {"s": 1}, "c", "d", {}, root=self.root)
        before = self.files(self.root)
        with self.assertRaises(experiments.RecordExistsError):
            kd.install()
        self.assertEqual(self.files(self.root), before)
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["deneyler"])  # no half-built side folder

    def test_a_list_whose_rows_do_not_give_the_stored_head_installs_nothing(self):
        text = kd.LIST_FILE.read_text(encoding="utf-8").replace("| Trend kuralı |", "| Trend kuralı (değişti) |")
        path = self.tmp / "liste.md"
        path.write_text(text, encoding="utf-8")
        with self.assertRaises(ValueError):
            kd.install(path=path)
        self.assertFalse(self.root.exists())
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["liste.md"])


class RegisteredTrialsTest(_Root):
    def test_n_is_14_from_the_installed_registry(self):
        kd.install()
        self.assertEqual(research.registered_trials(), (14, ""))

    def test_remeasurements_are_marked_and_never_counted(self):
        kd.install()
        experiments.register("k134-olcut-yeniden", {"karar": "K-134", "kural": "K-133 (5)"}, "c", "d", {},
                             root=self.root, remeasurement=True)
        for i in range(3):
            experiments.record_result("k134-olcut-yeniden", {"i": i}, root=self.root)
        record = json.loads((self.root / "k134-olcut-yeniden" / experiments.RECORD).read_text(encoding="utf-8"))
        self.assertIs(record["yeniden_olcum"], True)
        self.assertEqual(experiments.trial_count(root=self.root), 14)
        self.assertEqual(experiments.trial_count("k134-olcut-yeniden", root=self.root), 0)
        self.assertEqual(experiments.remeasurement_count(root=self.root), 3)
        self.assertEqual(experiments.verify(self.root, expected_head=kd.read().head), [])
        self.assertEqual(research.registered_trials(), (14, ""))

    def test_a_tail_cut_everywhere_gives_no_n_instead_of_a_lower_one(self):
        kd.install()
        for name in LIVE[-2:]:  # the last two trials, cut from every file at once
            for path in (self.root / name).iterdir():
                path.unlink()
            (self.root / name).rmdir()
        for name, keep in ((experiments.MANIFEST, -4), (experiments.COUNTER, -2)):
            path = self.root / name
            path.write_text("\n".join(path.read_text(encoding="utf-8").splitlines()[:keep]) + "\n", encoding="utf-8")
        self.assertEqual(experiments.verify(self.root), [])  # the hole the second eye found: nothing to see ...
        self.assertEqual(experiments.trial_count(root=self.root), 12)  # ... and N would have dropped
        n, why = research.registered_trials()
        self.assertIsNone(n)
        self.assertIn("deney kaydı doğrulanamadı", why)
        self.assertIn("kuyruk kesilmiş", why)

    def test_a_second_run_of_a_listed_trial_gives_no_n(self):
        kd.install()
        experiments.record_result("ana-trend", {"yeniden": True}, root=self.root)  # not marked as a re-measurement
        n, why = research.registered_trials()
        self.assertIsNone(n)
        self.assertIn("kayıtlı deneme listesiyle tutmuyor", why)

    def test_an_unlisted_trial_gives_no_n(self):
        kd.install()
        experiments.register("yeni-kural", {"s": 1}, "c", "d", {}, root=self.root)
        experiments.record_result("yeni-kural", {"x": 1}, root=self.root)
        n, why = research.registered_trials()
        self.assertIsNone(n)
        self.assertIn("kayıtlı deneme listesiyle tutmuyor", why)
        self.assertIn("yeni-kural", why)

    def test_without_a_registry_there_is_no_n_and_nothing_is_created(self):
        n, why = research.registered_trials()
        self.assertIsNone(n)
        self.assertIn("deney kaydında deneme yok", why)
        self.assertIn("kayitli_denemeler kur", why)
        self.assertFalse(self.root.exists())


class CommandTest(_Root):
    def run_main(self, *argv: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = kd.main(list(argv))
        return code, out.getvalue()

    def test_check_install_and_check_again(self):
        code, text = self.run_main("denetle")
        self.assertEqual(code, 1)
        self.assertIn("deney kaydında deneme yok", text)
        code, text = self.run_main("kur")
        self.assertEqual(code, 0)
        self.assertIn(f"kuruldu: 14 kayıtlı deneme, baş {kd.read().head}", text)
        before = self.files(self.root)
        code, text = self.run_main("kur")  # a second time: checks, writes nothing
        self.assertEqual(code, 0)
        self.assertIn("zaten kurulu", text)
        self.assertEqual(self.files(self.root), before)
        code, text = self.run_main("denetle")
        self.assertEqual((code, "N = 14" in text), (0, True))

    def test_head_prints_what_the_list_builds(self):
        code, text = self.run_main("bas")
        self.assertEqual((code, text.strip()), (0, kd.read().head))
        self.assertFalse(self.root.exists())


if __name__ == "__main__":
    unittest.main()
