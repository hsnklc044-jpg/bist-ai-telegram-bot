"""merkez (05.12.2026 and 06.12.2026, K-118): "bilgi (görülmüş dönem)" is for rows that carry no official verdict; a
row with an official scan verdict never gets it, because a rejection is binding. For a4:

- the official scan is the first a4 run that writes to the registered history.csv (--records). Its H4 and H5 rows
  stay unlabelled and its report is as before (two KARAR lines). Its information rows (INFO_VERDICT) carry the label,
  as on every run (06.12, (iii));
- every later a4 run re-measures the period already seen: its report says "Sonuç türü: bilgi (görülmüş dönem): ..."
  under its "Evren:" line, naming the official scan, and every row it writes carries the label. In place of each
  KARAR line it says only whether the gates would pass, "Yeniden ölçüm (bilgi, hüküm değil): kapılar geçerdi" or
  "... geçmezdi" (06.12, (ii)). Its verdict cells are computed as before and never replace the official one;
- a run without --records cannot be proven official, so it is labelled too (06.12, (iv));
- history.compare(): a labelled a4 row never says "karar değişti". Beside the official scan, or beside another
  labelled row, it says "yeniden ölçüm; resmî sonuç: ..." with the official row's result, and after a labelled row
  with another result also "(önceki yeniden ölçüm: X -> Y, bilgi)"; research rows compare as before (06.12, (ii); the
  word "resmî sonuç", the official row as its source and the labelled pairs: merkez 06.12,
  tests/test_a3_resmi_ilk_satir.py).

A run is later when the history.csv it appends to already holds an a4 row that is not an information row, i.e. an H4
or H5 verdict row of an earlier run (a4.official_scan). Rows already in history.csv stay byte for byte. Synthetic
candles only (the S104 two-universe market, holdout candles included; tests/test_a4.py's market for the gates): no
network, no real data; a4 is run with a date after its gate on synthetic data only."""

from __future__ import annotations

import contextlib
import csv
import io
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from core.backtest import a4, history, phase3
from core.market.calendar import ISTANBUL
from tests.test_a4 import market
from tests.test_s104_d1_iki_evren import _Market

SEEN = "bilgi (görülmüş dönem)"
FIRST, LATER = "2027-05-01 07:17", "2027-05-08 07:17"  # the first two Saturday runs after OPEN_DATE
THIRD = "2027-05-15 07:17"
ARROW = chr(0x2192)  # as compare() writes a change
LINE = (f"Sonuç türü: {SEEN}: a4'ün resmî taraması {FIRST} koşusudur; bu koşu aynı dönemi yeniden ölçer, resmî "
        "kararın yerine geçmez.")
NO_RECORDS = (f"Sonuç türü: {SEEN}: --records olmadan çalıştı, resmî tarama olduğu kanıtlanamaz; bu koşu dönemi "
              "yeniden ölçer, resmî kararın yerine geçmez.")
PASS = "  Yeniden ölçüm (bilgi, hüküm değil): kapılar geçerdi"
FAIL = "  Yeniden ölçüm (bilgi, hüküm değil): kapılar geçmezdi"
OLD_A3 = ('2026-11-14 07:20,a3,2023-08-01,2026-10-23,"A3-H2 Endeks trendi (XU100 > 200 seans ort., aylık; değilse '
          'nakit)",0.100000,-0.200000,0.400000,12,-0.010000,-0.090000,0.070000,0.983333,anlamlı değil\n')
OTHERS = [  # what research and phase3 append before a4 in the same workflow run
    {"universe": "pit", "strategy": "Bot sinyali (skor>=70, <70 çık)", "verdict": "anlamlı değil", "label": SEEN},
    {"universe": "a3", "strategy": phase3.NAME + phase3.D1_SUFFIX, "verdict": phase3.PENDING_VERDICT, "label": SEEN},
    {"universe": "a3", "strategy": phase3.H2.name, "verdict": "anlamlı değil"},
]


def _rows(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _as_remeasure(official: str, line: str) -> str:
    """The official scan's text as a labelled run prints it: `line` under "Evren:", and in place of each KARAR line
    whether its gates would pass."""

    out = []
    for text in official.split("\n"):
        if text.startswith("  KARAR: "):
            text = PASS if text.startswith("  KARAR: kabul") else FAIL
        out.append(text)
        if text.startswith("Evren:"):
            out.append(line)
    return "\n".join(out)


class _A4Run(_Market):
    def main(self, path: Path | None, run_date: str) -> str:
        out = io.StringIO()
        now = datetime.strptime(run_date, "%Y-%m-%d %H:%M").replace(tzinfo=ISTANBUL)
        argv = [] if path is None else ["--records", str(path), "--run-date", run_date]
        with mock.patch.object(a4, "store_digest", return_value="d" * 64), \
                mock.patch("core.market.calendar.now_istanbul", return_value=now), \
                contextlib.redirect_stdout(out):
            a4.main(argv)
        return out.getvalue()


class LaterRunTest(_A4Run):
    def test_a_run_after_the_official_scan_is_labelled_and_prints_no_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.csv"
            first = self.main(path, FIRST)
            later = self.main(path, LATER)
            rows = _rows(path)
        self.assertEqual([r["run_date"] for r in rows], [FIRST] * 4 + [LATER] * 4)
        # the official scan: H4 and H5 unlabelled, their information rows labelled; the later run: every row
        self.assertEqual([r["label"] for r in rows], ["", SEEN] * 2 + [SEEN] * 4)
        self.assertEqual(first.count("KARAR: "), 2)
        self.assertNotIn(SEEN, first)
        self.assertEqual(later, _as_remeasure(first, LINE))
        self.assertNotIn("KARAR:", later)
        self.assertNotIn("holdout'a girer", later.lower())
        self.assertEqual(later.count(FAIL), 2)  # neither rule passes its gates on this market
        # the label only says what the run is: the same figures and verdict cells as the official scan
        same = [k for k in history.FIELDS if k not in ("run_date", "label")]
        self.assertEqual([{k: r[k] for k in same} for r in rows[4:]], [{k: r[k] for k in same} for r in rows[:4]])


class FirstScanTest(_A4Run):
    def test_the_official_scan_labels_only_its_information_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            alone = self.main(Path(tmp) / "new.csv", FIRST)  # a registered history.csv with nothing in it yet
            path = Path(tmp) / "history.csv"
            history.append_records(OTHERS, path, run_date=FIRST, code_version="t", data_digest="t")
            text = self.main(path, FIRST)
            rows = _rows(path)
        self.assertEqual(text, alone)  # research and a3 rows, labelled or not, do not make it a later run
        self.assertEqual([r["universe"] for r in rows], ["pit", "a3", "a3"] + ["a4"] * 4)
        self.assertEqual([r["verdict"] == a4.INFO_VERDICT for r in rows[3:]], [False, True] * 2)
        self.assertEqual([r["label"] for r in rows[3:]], ["", SEEN] * 2)  # H4, its information row, H5, its row
        self.assertEqual(text.count("KARAR: "), 2)
        self.assertNotIn(SEEN, text)


class NoRecordsTest(_A4Run):
    def test_a_run_without_records_cannot_be_proven_official_and_is_labelled(self):
        with tempfile.TemporaryDirectory() as tmp:
            official = self.main(Path(tmp) / "history.csv", FIRST)
        text = self.main(None, FIRST)
        self.assertEqual(text, _as_remeasure(official, NO_RECORDS))
        self.assertNotIn("KARAR:", text)
        rows: list[dict] = []
        with mock.patch.object(a4, "store_digest", return_value="d" * 64):
            a4.run(a4.OPEN_DATE, rows)  # no history at all
        self.assertEqual([r["label"] for r in rows], [SEEN] * 4)


class OldRowsTest(_A4Run):
    def test_rows_already_in_history_stay_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.csv"
            path.write_bytes((",".join(history.FIELDS_V1) + "\n" + OLD_A3).encode("utf-8"))  # as research-results has it
            self.main(path, FIRST)
            official = path.read_bytes()
            self.main(path, LATER)
            after = path.read_bytes()
            rows = _rows(path)
        header, rest = official.split(b"\n", 1)
        self.assertEqual(header.decode("utf-8"), ",".join(history.FIELDS))  # the first append widens the header only
        self.assertTrue(rest.startswith(OLD_A3.encode("utf-8")))  # the stored row, byte for byte
        self.assertTrue(after.startswith(official))  # the official scan's rows too: a later run only appends
        self.assertEqual([r["label"] for r in rows], [None] + ["", SEEN] * 2 + [SEEN] * 4)


class ReportTest(unittest.TestCase):
    def test_a_labelled_run_says_only_whether_the_gates_would_pass(self):
        accepted = a4.evaluate(a4.H5, *market(bench_drift=-0.0005))  # tests/test_a4.py: every gate passes
        rejected = a4.evaluate(a4.H4, *market(bench_drift=0.004))
        self.assertTrue(all(accepted["gates"].values()))
        self.assertFalse(all(rejected["gates"].values()))
        self.assertIn("holdout'a girer", a4.report(accepted))  # the official text is unchanged
        for result, line in ((accepted, PASS), (rejected, FAIL)):
            with self.subTest(line=line):
                official, remeasured = a4.report(result), a4.report(result, remeasure=True)
                self.assertEqual(remeasured.split("\n"),
                                 [line if x.startswith("  KARAR: ") else x for x in official.split("\n")])
                self.assertNotIn("KARAR:", remeasured)
                self.assertNotIn("holdout'a girer", remeasured.lower())


class CompareTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "history.csv"

    def append(self, run_date: str, universe: str, verdict: str, label: str = ""):
        row = {"universe": universe, "period_start": "2023-08-01", "period_end": "2026-10-30",
               "strategy": {"a4": a4.H4.name, "today": "Trend kuralı (bugün)"}.get(universe, "Trend kuralı"),
               "cagr": 0.1, "verdict": verdict, "benchmark": history.PRICE_INDEX, "label": label}
        history.append_records([row], self.path, run_date=run_date, code_version="t", data_digest="t")

    def line(self, name: str = a4.H4.name) -> str:
        return next(x for x in history.compare(self.path).splitlines() if x.startswith(f"  {name}: "))

    def test_the_official_scan_beside_a_remeasurement_is_not_a_changed_decision(self):
        self.append(FIRST, "a4", "anlamlı değil")  # the official scan
        self.append(LATER, "a4", history.SIGNIFICANT, label=SEEN)
        self.assertEqual(self.line(), f"  {a4.H4.name}: yıllık +10.0% (önceki +10.0%) yeniden ölçüm; resmî sonuç: "
                                      f"anlamlı değil | {history.SIGNIFICANT}; anlamlı yüksek 1/2 çalışmada")

    def test_the_official_verdict_is_named_also_when_the_remeasurement_agrees(self):
        self.append(FIRST, "a4", "anlamlı değil")
        self.append(LATER, "a4", "anlamlı değil", label=SEEN)
        self.assertIn(" (önceki +10.0%) yeniden ölçüm; resmî sonuç: anlamlı değil | anlamlı değil", self.line())

    def test_a4_rows_have_a_heading_name(self):
        self.append(FIRST, "a4", "anlamlı değil")
        self.assertIn("[a4 ön kayıtlı] dönem 2023-08-01", history.compare(self.path))

    def test_two_labelled_a4_rows_are_no_changed_decision(self):
        # merkez (06.12.2026, compare gap): neither row is an official verdict; the official result stays, and the
        # change between the two re-measurements is shown as information
        self.append(FIRST, "a4", "anlamlı değil")  # the official scan
        self.append(LATER, "a4", "anlamlı değil", label=SEEN)
        self.append(THIRD, "a4", history.SIGNIFICANT, label=SEEN)
        line = self.line()
        self.assertNotIn("karar değişti", line)
        self.assertEqual(line, f"  {a4.H4.name}: yıllık +10.0% (önceki +10.0%) yeniden ölçüm; resmî sonuç: anlamlı "
                               f"değil (önceki yeniden ölçüm: anlamlı değil {ARROW} {history.SIGNIFICANT}, bilgi) | "
                               f"{history.SIGNIFICANT}; anlamlı yüksek 1/3 çalışmada")

    def test_two_equal_labelled_a4_rows_get_no_previous_part(self):
        self.append(FIRST, "a4", history.SIGNIFICANT)  # the official scan
        self.append(LATER, "a4", "anlamlı değil", label=SEEN)
        self.append(THIRD, "a4", "anlamlı değil", label=SEEN)
        self.assertEqual(self.line(), f"  {a4.H4.name}: yıllık +10.0% (önceki +10.0%) yeniden ölçüm; resmî sonuç: "
                                      f"{history.SIGNIFICANT} | anlamlı değil; anlamlı yüksek 1/3 çalışmada")

    def test_research_rows_compare_as_before(self):
        names = {"pit": "Trend kuralı", "today": "Trend kuralı (bugün)"}
        for universe in names:
            self.append(FIRST, universe, "anlamlı değil")  # a research row from before the label column
            self.append(LATER, universe, history.SIGNIFICANT, label=SEEN)
        for universe, name in names.items():
            with self.subTest(universe=universe, rows="etiketsiz, etiketli"):
                line = self.line(name)
                self.assertIn(f"karar değişti: anlamlı değil {ARROW} {history.SIGNIFICANT}", line)
                self.assertNotIn("yeniden ölçüm", line)
        for universe in names:
            self.append(THIRD, universe, "anlamlı değil", label=SEEN)
        for universe, name in names.items():
            with self.subTest(universe=universe, rows="iki etiketli"):
                line = self.line(name)
                self.assertIn(f"karar değişti: {history.SIGNIFICANT} {ARROW} anlamlı değil", line)
                self.assertNotIn("yeniden ölçüm", line)


class OfficialScanTest(unittest.TestCase):
    def test_the_marker_is_an_a4_row_that_is_not_an_information_row(self):
        def append(run_date, **row):
            history.append_records([row], path, run_date=run_date, code_version="t", data_digest="t")

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.csv"
            self.assertIsNone(a4.official_scan(path))  # no file yet
            append("2026-12-19 07:17", universe="pit", strategy="Bot sinyali (skor>=70, <70 çık)",
                   verdict="anlamlı değil", label=SEEN)
            append("2026-12-19 07:17", universe="a3", strategy=phase3.H2.name, verdict="anlamlı değil")
            self.assertIsNone(a4.official_scan(path))  # other universes' rows, labelled or not
            append(FIRST, universe="a4", strategy=a4.H4.name + a4.ORIGINAL_SUFFIX, verdict=a4.INFO_VERDICT, label=SEEN)
            self.assertIsNone(a4.official_scan(path))  # an information row carries no verdict
            append(FIRST, universe="a4", strategy=a4.H4.name, verdict="anlamlı değil")
            append(LATER, universe="a4", strategy=a4.H4.name, verdict="anlamlı değil", label=SEEN)
            found = a4.official_scan(path)
        self.assertEqual((found["run_date"], found["strategy"], found["label"]), (FIRST, a4.H4.name, ""))


if __name__ == "__main__":
    unittest.main()
