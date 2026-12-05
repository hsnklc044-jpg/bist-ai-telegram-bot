"""merkez (05.12.2026, K-118), task 5: the window rule of research.seen_label for phase3 (a3) and a4.

- phase3 (a3): every run measures candles up to SCREEN_END (load_frames, K-22), so before HOLDOUT_START. Its report
  says "Sonuç türü: bilgi (görülmüş dönem): ..." under its "Evren:" line, and the H1 history rows carry the label
  (research.seen_label on the row's own window). The label only describes the measured period: H1 still gives no
  official verdict (PENDING_VERDICT in the text and in both H1 rows, madde 8). Task 6 (merkez, 05.12.2026): the H2
  and H3 rows carry the official screening verdict and so no label (tests/test_a3_etiket_daralt.py).
- a4's official run on 27.04.2027 (OPEN_DATE) leaves its H4 and H5 verdict rows unlabelled. That run's window does
  not end after HOLDOUT_START, though: the screening window is 2023-08-01 – 30.10.2026 (docs/RESEARCH_PROGRAM.md §2)
  and load_frames cuts at SCREEN_END whenever it runs, so the window rule would label it too. The test pins both
  facts. merkez (05-06.12.2026) labels a4 by other criteria: its information rows on every run, and its H4 and H5
  rows on every run but the official scan, the first a4 run in the registered history.csv
  (tests/test_a4_etiket_sonraki_kosu.py).
- Rows already in history.csv stay byte for byte; a header from before the label column is only widened.
Synthetic candles only (the S104 two-universe market, holdout candles included): no network, no real data."""

from __future__ import annotations

import contextlib
import csv
import io
import tempfile
from pathlib import Path
from unittest import mock

from core.backtest import a4, history, phase3, research, run
from tests.test_s104_d1_iki_evren import _Market

SEEN = "bilgi (görülmüş dönem)"
LINE = f"Sonuç türü: {SEEN}: ölçülen dönem holdout başlangıcından ({run.HOLDOUT_START:%d.%m.%Y}) önce."
OLD_A3 = ('2026-11-14 07:20,a3,2023-08-01,2026-10-23,"A3-H2 Endeks trendi (XU100 > 200 seans ort., aylık; değilse '
          'nakit)",0.100000,-0.200000,0.400000,12,-0.010000,-0.090000,0.070000,0.983333,anlamlı değil\n')


def _rows(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


class _Phase3Run(_Market):
    def main(self, path: Path) -> str:
        out = io.StringIO()
        with mock.patch.object(phase3, "store_digest", return_value="d" * 64), \
                mock.patch("core.backtest.cash.load_rate_series", return_value=None), \
                contextlib.redirect_stdout(out):
            phase3.main(["--records", str(path), "--run-date", "2026-12-18 10:00"])
        return out.getvalue()


class Phase3Test(_Phase3Run):
    def test_the_h1_text_and_rows_carry_the_label_and_still_no_official_verdict(self):
        text, rows = phase3.judge_h1(self.bench)
        lines = text.splitlines()
        at = next(i for i, line in enumerate(lines) if line.startswith("Evren:"))
        self.assertEqual(lines[at + 1], LINE)
        self.assertEqual([r.get("label") for r in rows], [SEEN, SEEN])
        self.assertEqual({r["period_end"] for r in rows}, {"2026-10-30"})  # the window the label describes
        # madde 8: the label does not answer the owner's question; no official a3 verdict comes out
        self.assertEqual([r["verdict"] for r in rows], [phase3.PENDING_VERDICT] * 2)
        self.assertEqual(text.count("KARAR:"), 1)
        self.assertIn("KARAR: " + phase3.PENDING_VERDICT, text)
        self.assertNotIn("KARAR: kabul", text)
        self.assertNotIn("KARAR: red", text)

    def test_a_run_writes_the_label_on_the_h1_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = self.main(Path(tmp) / "history.csv")
            rows = _rows(Path(tmp) / "history.csv")
        self.assertIn(LINE, text)
        self.assertEqual(len(rows), 6)  # H1 on both universes, H2 and H3 each with its strict-cash row
        self.assertEqual([r["label"] for r in rows], [SEEN] * 2 + [""] * 4)  # H1 pending; H2/H3 official (task 6)
        self.assertEqual([r["verdict"] for r in rows[:2]], [phase3.PENDING_VERDICT] * 2)


class OldRowsTest(_Phase3Run):
    def test_rows_already_in_history_stay_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.csv"
            old = (",".join(history.FIELDS_V1) + "\n" + OLD_A3).encode("utf-8")  # as research-results stores it
            path.write_bytes(old)
            self.main(path)
            header, rest = path.read_bytes().split(b"\n", 1)
            rows = _rows(path)
        self.assertEqual(header.decode("utf-8"), ",".join(history.FIELDS))  # only the header line is widened
        self.assertTrue(rest.startswith(OLD_A3.encode("utf-8")))  # the old row, byte for byte
        self.assertIsNone(rows[0]["label"])  # it reads as a row without a label
        # H1 pending; H2 re-measured, because the stored row is H2's first verdict row, its official one (merkez,
        # 06.12.2026, rule (a); was "" * 2 under task 6); H3, with no row yet, official (task 6)
        self.assertEqual([r["label"] for r in rows[1:]], [SEEN] * 2 + [SEEN] * 2 + [""] * 2)


class A4Test(_Market):
    def test_the_official_27_04_2027_run_stays_unlabelled(self):
        rows: list[dict] = []
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(a4, "store_digest", return_value="d" * 64):
            # merkez (06.12.2026, (iv)): only the first a4 run that writes to the registered history.csv is the
            # official scan; a run without one is labelled (tests/test_a4_etiket_sonraki_kosu.py)
            text = a4.run(a4.OPEN_DATE, rows, history=Path(tmp) / "history.csv")
        self.assertEqual(len(rows), 4)  # H4 and H5, each with its information row
        # merkez (06.12.2026, (iii)): the H4 and H5 verdict rows stay unlabelled; the information rows (INFO_VERDICT)
        # carry the label on every run, this one included (was [""] * 4)
        self.assertEqual([r.get("label", "") for r in rows], ["", SEEN] * 2)
        self.assertNotIn(SEEN, text)
        # the open point: its window ends at SCREEN_END (K-22), not after HOLDOUT_START, although the store holds
        # holdout candles, so the window rule alone would label this official run
        self.assertEqual({r["period_end"] for r in rows}, {"2026-10-30"})
        self.assertEqual(research.seen_label(rows[0]["period_end"]), SEEN)
