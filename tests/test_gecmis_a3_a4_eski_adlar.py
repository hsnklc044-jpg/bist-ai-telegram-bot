"""Second eye on c91bd5c (merkez, 03.12.2026), item 5: a3 and a4 rows stored in history.csv under old names, and
how compare() (history.ALIASES, history.py:69) matches them with the rows the current code writes.

Read only, from the committed history (origin/research-results:history.csv, last written 14.11.2026, 5d3fa74):
231 rows (pit 91, today 104, a3 36, a4 0), the FIELDS_V1 header (no benchmark column: compare() reads the price
index). The 36 a3 rows carry five names, copied below as stored (the strict rows with U+2212). No a4 row exists.

- H2 and H3 (4 names, 28 rows): the current code writes the same names against the same index (the price index),
  so compare() continues them: the previous figure is shown and a verdict change would be flagged.
- H1 (1 name, 8 rows, all "anlamlı değil"): the original universe under the plain name. The current code writes no
  row under that name while the owner's decision is pending: the D1 row (D1_SUFFIX) and the original row
  (ORIGINAL_SUFFIX, information only) both carry PENDING_VERDICT. Neither is matched to the old rows: the D1 row is
  another universe, and the information row has no verdict to compare, so no "karar değişti" can come from them.
Synthetic figures only (the names are the stored ones): no market data, no measurement.
"""

from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from core.backtest import a4, history, phase3

STORED_A3 = (  # as stored in history.csv (36 rows: 8, 7, 7, 7, 7)
    "A3-H1 Düşük oynaklık (60 seans, en sakin 10, aylık)",
    "A3-H2 Endeks trendi (XU100 > 200 seans ort., aylık; değilse nakit)",
    "A3-H2 Endeks trendi (XU100 > 200 seans ort., aylık; değilse nakit) [nakit −3 puan]",
    "A3-H3 Ay dönümü (son 3 + ilk 3 seans XU100; değilse nakit)",
    "A3-H3 Ay dönümü (son 3 + ilk 3 seans XU100; değilse nakit) [nakit −3 puan]",
)
STRICT = " [nakit −3 puan]"


def _row(name: str, verdict: str = "anlamlı değil", cagr: float = 0.05) -> dict:
    return {"universe": "a3", "period_start": "2023-08-01", "period_end": "2026-10-30", "strategy": name,
            "cagr": cagr, "max_drawdown": -0.2, "sharpe": 0.4, "trades": 10, "excess": 0.0, "excess_low": -0.1,
            "excess_high": 0.1, "level": 0.983, "verdict": verdict}


class StoredA3NamesTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "history.csv"
        with open(self.path, "w", encoding="utf-8", newline="") as fh:  # the stored file's header and shape
            writer = csv.DictWriter(fh, history.FIELDS_V1, lineterminator="\n")
            writer.writeheader()
            for name in STORED_A3:
                writer.writerow({**_row(name), "run_date": "2026-11-14 14:26"})
        self.d1 = phase3.NAME + phase3.D1_SUFFIX
        self.original = phase3.NAME + phase3.ORIGINAL_SUFFIX
        self.index_rows = (phase3.H2.name, phase3.H2.name + STRICT, phase3.H3.name, phase3.H3.name + STRICT)
        rows = [{**_row(self.d1, phase3.PENDING_VERDICT), "benchmark": history.PRICE_INDEX},
                {**_row(self.original, phase3.PENDING_VERDICT), "benchmark": history.PRICE_INDEX}]
        rows += [{**_row(name, cagr=0.06), "benchmark": history.PRICE_INDEX} for name in self.index_rows]
        history.append_records(rows, self.path, run_date="2026-12-18 10:00", code_version="t", data_digest="t")
        self.lines = {line.strip().split(": yıllık")[0]: line for line in history.compare(self.path).splitlines()
                      if ": yıllık" in line}

    def test_the_index_rules_keep_their_stored_names_and_are_continued(self):
        self.assertEqual(set(self.index_rows), set(STORED_A3[1:]))
        for name in self.index_rows:
            with self.subTest(name=name):
                line = self.lines[name]
                self.assertIn("(önceki +5.0%)", line)
                self.assertNotIn("ölçüt değişti", line)
                self.assertNotIn("karar değişti", line)
                self.assertIn("anlamlı yüksek 0/2 çalışmada", line)

    def test_the_stored_h1_rows_are_matched_to_neither_new_h1_row(self):
        self.assertEqual(phase3.NAME, STORED_A3[0])
        for name in (self.d1, self.original):
            with self.subTest(name=name):
                line = self.lines[name]
                self.assertNotIn("önceki", line)
                self.assertNotIn("karar değişti", line)
        self.assertNotIn(STORED_A3[0], self.lines)  # no row of the new run under the plain name

    def test_no_alias_touches_a3_or_a4(self):
        self.assertEqual(history.ALIASES, {"XU100 al-tut": "XU100 al-tut (fiyat endeksi)"})
        for name in (*STORED_A3, a4.H4.name, a4.H5.name):
            self.assertNotIn(name, history.ALIASES)


if __name__ == "__main__":
    unittest.main()
