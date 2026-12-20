"""DUZELTME_ESLEME_2012 item 6: a history.csv row already says which code (code_version) and which data (data_digest)
it was measured with, but not which parameters walk-forward chose. Reproducibility (data + commit + parameters ->
the same number) needs them, so the research walk-forward row records them in a new last column, `wf_params`:
the chosen parameter dict of every step in step order, as JSON with sorted keys (deterministic). Other rows (and
phase3/a4) leave it empty. Purely additive record keeping: no number, criterion or selection changes.

Backward compatibility follows the VD #10 pattern: the column goes at the end of FIELDS; a file with the previous
header (ending with `label`) gets only its header line widened, its rows stay byte for byte and read as missing
(csv.DictReader None, pandas NaN); compare() keeps working.
Synthetic prices only: no network, no real data, no measurement.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from core.backtest import history, research
from tests.test_s93_veri_secenekleri import _main, _rows

V5 = ("run_date", "universe", "period_start", "period_end", "strategy", "cagr", "max_drawdown", "sharpe", "trades",
      "excess", "excess_low", "excess_high", "level", "verdict", "code_version", "data_digest", "benchmark",
      "index_digest", "data_options", "label")
V5_FILE = (
    ",".join(V5) + "\n"
    "2026-12-19 07:20,pit,2023-08-01,2026-10-23,Trend kuralı,0.300000,-0.300000,0.500000,10,0.010000,-0.100000,"
    "0.200000,0.990000,anlamlı değil,0.99.178+abc123def456," + "d" * 64 + ",XU100 getiri endeksi,,,"
    "bilgi (görülmüş dönem)\n"
).encode("utf-8")
WF_ROW = "Momentum walk-forward (test dönemleri)"
ONLY = dict(lookback=126, top_n=1, regime=False)


class WalkForwardParametersTest(unittest.TestCase):
    def test_the_walk_forward_row_records_the_chosen_parameters_as_sorted_json(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(research, "GRID", [ONLY]):
            _, rows = _main(Path(tmp))
        wf = [r for r in rows if r["strategy"] == WF_ROW]
        self.assertEqual(len(wf), 1)
        cell = wf[0].get("wf_params")
        self.assertTrue(cell, "walk-forward satırı seçilen parametreleri taşımıyor")
        steps = json.loads(cell)
        self.assertTrue(steps)
        self.assertEqual(steps, [ONLY] * len(steps))  # the one grid entry, chosen at every step
        self.assertEqual(cell, json.dumps(steps, sort_keys=True, ensure_ascii=False, separators=(",", ":")))
        self.assertEqual({r.get("wf_params") for r in rows if r["strategy"] != WF_ROW}, {""})

    def test_the_column_goes_at_the_end(self):
        self.assertEqual(history.FIELDS, (*V5, "wf_params"))

    def test_the_previous_header_is_widened_and_its_old_row_still_loads(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.csv"
            path.write_bytes(V5_FILE)
            history.append_records([{"universe": "pit", "strategy": "Trend kuralı", "cagr": 0.31,
                                     "benchmark": history.RETURN_INDEX, "wf_params": '[{"a":1}]'}], path,
                                   run_date="2026-12-26 07:20", code_version="0.99.178+abc123def456",
                                   data_digest="d" * 64)
            header, rest = path.read_bytes().split(b"\n", 1)
            self.assertEqual(header.decode("utf-8"), ",".join((*V5, "wf_params")))
            self.assertTrue(rest.startswith(V5_FILE.split(b"\n", 1)[1]))  # the old row, byte for byte
            rows = _rows(path)
            df = pd.read_csv(path)
            text = history.compare(path)
        self.assertEqual([r["wf_params"] for r in rows], [None, '[{"a":1}]'])
        self.assertTrue(pd.isna(df["wf_params"].iloc[0]))
        self.assertIn("  Trend kuralı: yıllık +31.0% (önceki +30.0%)", text)


if __name__ == "__main__":
    unittest.main()
