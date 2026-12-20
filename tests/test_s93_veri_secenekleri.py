"""S93 second eye on 8c72a53 (merkez, 03.12.2026), low-priority note: history.csv should say which data options a run
used and which official return index it read, not only the report text.

data_digest stays K-133 (2)'s digest of the raw price store before the holdout (S93 (3)), so it can still be compared
with the registered snapshot (56016f…). Two columns go at the end of history.csv (an older header is widened in place,
its rows stay byte for byte):
- index_digest: the SHA-256 of the official XU100 getiri endeksi the research run read (sessions before
  HOLDOUT_START), the same value as the report's "Veri özeti" line; empty when there is none (GitHub, phase3, a4).
- data_options: the --price-fixes and --exclude-suspects files the run used, each by name and the first 12
  characters of its SHA-256 ("fiyat_duzeltme=<ad>@<özet>; supheli_haric=<ad>@<özet>"); empty without options. The
  report's "Veri özeti" line names them too.
Synthetic prices, the test's own official database and option files only: no network, no real data, no measurement.
"""

from __future__ import annotations

import contextlib
import csv
import hashlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from core.backtest import history, research, stats
from core.backtest.run import HOLDOUT_START
from core.market import store
from core.market.universe import BENCHMARK
from tests.helpers import FakeProvider, offline_market
from tests.test_s93_mutantlar import STOCK, _candles, _official, _paths

V3 = ("run_date", "universe", "period_start", "period_end", "strategy", "cagr", "max_drawdown", "sharpe", "trades",
      "excess", "excess_low", "excess_high", "level", "verdict", "code_version", "data_digest", "benchmark")
V3_FILE = (
    ",".join(V3) + "\n"
    "2026-12-19 07:20,pit,2023-08-01,2026-10-23,Trend kuralı,0.300000,-0.300000,0.500000,10,0.010000,-0.100000,"
    "0.200000,0.990000,anlamlı değil,0.99.178+abc123def456," + "d" * 64 + ",XU100 getiri endeksi\n"
).encode("utf-8")


def _rows(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _main(tmp: Path, *options: str) -> tuple[str, list[dict]]:
    """research.main on one synthetic stock with --records; returns the printed report and the history rows."""

    index, price, total = _paths()
    _official(index, price, total)
    provider = FakeProvider()
    provider.overrides[BENCHMARK] = _candles(index, price)
    provider.overrides[STOCK] = _candles(index, total * 0.05)
    path = tmp / "history.csv"
    out = io.StringIO()
    with offline_market(provider), mock.patch("core.backtest.run.load_universe", return_value=[STOCK]), \
            mock.patch("core.market.membership.ever_members", return_value=[STOCK]), \
            mock.patch("core.market.membership.membership_panel",
                       side_effect=lambda idx, names, **_: pd.DataFrame(True, index=idx, columns=names)), \
            mock.patch.object(research, "GRID", [dict(lookback=126, top_n=1, regime=False)]), \
            mock.patch("core.market.corrections.use_price_fixes", return_value=0), \
            contextlib.redirect_stdout(out):
        store.update([BENCHMARK, STOCK])
        research.main(["--start", "2025-06-01", "--positions", "1", "--records", str(path),
                       "--run-date", "2026-12-19 07:20", *options])
    return out.getvalue(), _rows(path)


class ColumnsTest(unittest.TestCase):
    def test_the_two_columns_go_at_the_end(self):
        self.assertEqual(history.FIELDS, (*V3, "index_digest", "data_options", "label", "wf_params"))  # label: merkez, 05.12.2026

    def test_a_header_that_ends_with_benchmark_is_widened_in_place(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.csv"
            path.write_bytes(V3_FILE)
            history.append_records([{"universe": "pit", "strategy": "Trend kuralı", "cagr": 0.31}], path,
                                   run_date="2026-12-26 07:20", code_version="0.99.178+abc123def456",
                                   data_digest="d" * 64)
            header, rest = path.read_bytes().split(b"\n", 1)
            self.assertEqual(header.decode("utf-8"), ",".join(history.FIELDS))
            self.assertTrue(rest.startswith(V3_FILE.split(b"\n", 1)[1]))  # the old row, byte for byte
            rows = _rows(path)
        self.assertIsNone(rows[0]["index_digest"])
        self.assertEqual(rows[1]["index_digest"], "")


class ResearchRowsTest(unittest.TestCase):
    def test_every_research_row_carries_the_return_index_digest_of_the_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            text, rows = _main(Path(tmp))
            read = stats.return_index()
            index_sha = research._index_digest(read[read.index < HOLDOUT_START])
        self.assertIn(f"resmî XU100 getiri endeksi (600 seans): sha256 {index_sha}", text)
        self.assertGreater(len(rows), 1)
        self.assertEqual({r["index_digest"] for r in rows}, {index_sha})
        self.assertEqual({r["data_options"] for r in rows}, {""})
        self.assertEqual(len({r["data_digest"] for r in rows}), 1)  # data_digest itself is unchanged (S93 (3))
        self.assertRegex(rows[0]["data_digest"], r"^[0-9a-f]{64}$")

    def test_the_data_options_are_named_with_their_file_digests(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixes = Path(tmp) / "fixes.csv"
            fixes.write_text("symbol,date,close\n", encoding="utf-8")
            suspects = Path(tmp) / "suspects.json"
            suspects.write_text('{"differing": ["YOK"]}', encoding="utf-8")
            text, rows = _main(Path(tmp), "--price-fixes", str(fixes), "--exclude-suspects", str(suspects))
            want = (f"fiyat_duzeltme=fixes.csv@{hashlib.sha256(fixes.read_bytes()).hexdigest()[:12]}; "
                    f"supheli_haric=suspects.json@{hashlib.sha256(suspects.read_bytes()).hexdigest()[:12]}")
        self.assertEqual({r["data_options"] for r in rows}, {want})
        self.assertIn(f"seçenekler: {want}", text)


if __name__ == "__main__":
    unittest.main()
