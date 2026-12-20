"""merkez (05.12.2026, K-118): the 18.12 measurement runs on a period already seen, so its result is information only.

The label "bilgi (görülmüş dönem)" goes on the research report (a "Sonuç türü:" line under "Dönem:") and on every
history.csv row a research run writes. A run measured only on sessions before HOLDOUT_START (02.11.2026) gets it:
research_report always cuts there, so every research run does. history.csv has no note column (data_options names
the option files, run_date keys the runs in compare(), verdict is the verdict), so the label is a new last column,
`label`. A file with the previous header gets only its header line widened: its rows stay byte for byte and read as
rows without a label (csv.DictReader None, pandas NaN; compare() unchanged). Other writers (phase3, a4) leave it empty.
No verdict, threshold, period, universe or cost changes. Synthetic data only."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import pandas as pd

from core.backtest import history, research
from core.backtest.run import HOLDOUT_START
from tests.test_s93_veri_secenekleri import V3, _main, _rows

SEEN = "bilgi (görülmüş dönem)"
V4 = (*V3, "index_digest", "data_options")  # the header before the label
V4_FILE = (
    ",".join(V4) + "\n"
    "2026-12-03 07:20,pit,2023-08-01,2026-10-30,Trend kuralı,0.300000,-0.300000,0.500000,10,0.010000,-0.100000,"
    "0.200000,0.990000,anlamlı değil,0.99.178+abc123def456," + "d" * 64 + ",XU100 getiri endeksi," + "e" * 64 + ",\n"
).encode("utf-8")


class ResearchRunTest(unittest.TestCase):
    def test_the_report_and_every_history_row_carry_the_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            text, rows = _main(Path(tmp))
        lines = text.splitlines()
        at = next(i for i, line in enumerate(lines) if line.startswith("Dönem:"))
        self.assertEqual(lines[at + 1],
                         f"Sonuç türü: {SEEN}: ölçülen dönem holdout başlangıcından ({HOLDOUT_START:%d.%m.%Y}) önce.")
        self.assertGreater(len(rows), 1)
        self.assertEqual({r.get("label") for r in rows}, {SEEN})

    def test_the_label_follows_the_measured_window(self):
        self.assertEqual(research.seen_label(HOLDOUT_START - pd.Timedelta(days=3)), SEEN)
        self.assertEqual(research.seen_label(HOLDOUT_START), "")


class HistoryFileTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "history.csv"

    def append(self, **record):
        row = {"universe": "pit", "strategy": "Trend kuralı", "cagr": 0.31, "benchmark": history.RETURN_INDEX, **record}
        history.append_records([row], self.path, run_date="2026-12-18 10:00", code_version="0.99.178+abc123def456",
                               data_digest="d" * 64)

    def test_the_label_column_goes_at_the_end(self):
        self.assertEqual(history.FIELDS, (*V4, "label", "wf_params"))  # wf_params: DUZELTME_ESLEME_2012 item 6
        self.assertEqual(history.SEEN_PERIOD, SEEN)

    def test_the_previous_header_is_widened_and_its_rows_read_without_a_label(self):
        self.path.write_bytes(V4_FILE)
        self.append(label=SEEN)
        header, rest = self.path.read_bytes().split(b"\n", 1)
        self.assertEqual(header.decode("utf-8"), ",".join((*V4, "label", "wf_params")))
        self.assertTrue(rest.startswith(V4_FILE.split(b"\n", 1)[1]))  # the old row, byte for byte
        self.assertEqual([r["label"] for r in _rows(self.path)], [None, SEEN])
        self.assertTrue(pd.isna(pd.read_csv(self.path)["label"].iloc[0]))
        self.assertIn("  Trend kuralı: yıllık +31.0% (önceki +30.0%)\n", history.compare(self.path))

    def test_a_row_without_a_label_is_written_empty(self):  # phase3 and a4 records carry none
        self.append()
        self.assertEqual(_rows(self.path)[0].get("label"), "")


if __name__ == "__main__":
    unittest.main()
