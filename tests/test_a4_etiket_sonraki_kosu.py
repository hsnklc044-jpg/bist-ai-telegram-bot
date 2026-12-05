"""merkez (05.12.2026, K-118): "bilgi (görülmüş dönem)" is for re-measurement rows that carry no official verdict; a
row with an official scan verdict never gets it, because a rejection is binding. For a4:

- the first official scan (planned 27.04.2027, OPEN_DATE) stays unlabelled. tests/test_etiket_phase3_a4.py pins it
  for a run with no history; here its report and rows are the same when the history.csv it appends to holds only
  other universes' rows (research and a3 rows, labelled ones included);
- every later a4 run re-measures the period already seen: its report says "Sonuç türü: bilgi (görülmüş dönem): ..."
  under its "Evren:" line, and every history.csv row it writes (H4, H5 and their information rows) carries the
  label. Its verdicts are computed as before and never replace the official one: the line names the official scan.

A run is later when the history.csv it appends to (--records) already holds an a4 row that is not an information
row (INFO_VERDICT), i.e. an H4 or H5 verdict row of an earlier run (a4.official_scan). Rows already in history.csv
stay byte for byte. Synthetic candles only (the S104 two-universe market, holdout candles included): no network, no
real data; a4 is run with a date after its gate on synthetic data only."""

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
from tests.test_s104_d1_iki_evren import _Market

SEEN = "bilgi (görülmüş dönem)"
FIRST, LATER = "2027-05-01 07:17", "2027-05-08 07:17"  # the first two Saturday runs after OPEN_DATE
LINE = (f"Sonuç türü: {SEEN}: a4'ün resmî taraması {FIRST} koşusudur; bu koşu aynı dönemi yeniden ölçer, kararı "
        "resmî kararın yerine geçmez.")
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


class _A4Run(_Market):
    def main(self, path: Path, run_date: str) -> str:
        out = io.StringIO()
        now = datetime.strptime(run_date, "%Y-%m-%d %H:%M").replace(tzinfo=ISTANBUL)
        with mock.patch.object(a4, "store_digest", return_value="d" * 64), \
                mock.patch("core.market.calendar.now_istanbul", return_value=now), \
                contextlib.redirect_stdout(out):
            a4.main(["--records", str(path), "--run-date", run_date])
        return out.getvalue()


class LaterRunTest(_A4Run):
    def test_a_run_after_the_official_scan_carries_the_label_in_its_report_and_on_every_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.csv"
            first = self.main(path, FIRST)
            later = self.main(path, LATER)
            rows = _rows(path)
        self.assertEqual([r["run_date"] for r in rows], [FIRST] * 4 + [LATER] * 4)
        self.assertEqual([r["label"] for r in rows], [""] * 4 + [SEEN] * 4)  # the official scan stays unlabelled
        self.assertNotIn(SEEN, first)
        lines = later.splitlines()
        at = next(i for i, line in enumerate(lines) if line.startswith("Evren:"))
        self.assertEqual(lines[at + 1], LINE)
        self.assertEqual(later.count(SEEN), 1)
        # the label only says what the run is: the same figures, verdicts and KARAR lines as the official scan
        same = [k for k in history.FIELDS if k not in ("run_date", "label")]
        self.assertEqual([{k: r[k] for k in same} for r in rows[4:]], [{k: r[k] for k in same} for r in rows[:4]])
        self.assertEqual(later.replace(LINE + "\n", ""), first)


class FirstScanTest(_A4Run):
    def test_the_first_official_scan_stays_unlabelled_beside_other_universes_rows(self):
        with mock.patch.object(a4, "store_digest", return_value="d" * 64):
            alone = a4.run(a4.OPEN_DATE, [])  # no history at all (tests/test_etiket_phase3_a4.py)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.csv"
            history.append_records(OTHERS, path, run_date=FIRST, code_version="t", data_digest="t")
            text = self.main(path, FIRST)
            rows = _rows(path)
        self.assertEqual(text, alone + "\n")
        self.assertEqual([r["universe"] for r in rows], ["pit", "a3", "a3"] + ["a4"] * 4)
        self.assertEqual([r["label"] for r in rows[3:]], [""] * 4)
        self.assertNotIn(SEEN, text)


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
        self.assertEqual([r["label"] for r in rows], [None] + [""] * 4 + [SEEN] * 4)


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
            append(FIRST, universe="a4", strategy=a4.H4.name + a4.ORIGINAL_SUFFIX, verdict=a4.INFO_VERDICT)
            self.assertIsNone(a4.official_scan(path))  # an information row carries no verdict
            append(FIRST, universe="a4", strategy=a4.H4.name, verdict="anlamlı değil")
            append(LATER, universe="a4", strategy=a4.H4.name, verdict="anlamlı değil", label=SEEN)
            found = a4.official_scan(path)
        self.assertEqual((found["run_date"], found["strategy"], found["label"]), (FIRST, a4.H4.name, ""))


if __name__ == "__main__":
    unittest.main()
