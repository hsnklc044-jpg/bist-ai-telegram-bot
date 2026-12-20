"""S93 (5) (merkez ikinci gözü 02.12.2026; D2/CI): the research history says which index each excess and verdict were
measured against, and the measurement against the XU100 getiri endeksi is a local one.

D2 moved the research excess from the price index XU100.IS to the XU100 getiri endeksi (official files, K-86).
Official data is not carried to GitHub (ANAYASA Md. 4; DataStore: personal use only), so on GitHub Actions the new
excess is "ölçülemedi" and the K-134 measurement runs on this PC. history.csv gets a `benchmark` (ölçüt) column at
the end: research rows name the return index, phase3 and a4 rows the price index they are judged against (K-133 (4):
their pre-registrations keep their own criterion). A row written before the column was measured against XU100.IS
by every writer (research, phase3, a4), so compare() reads an empty cell as the price index. compare() does not call
a change of benchmark a change of decision, and counts significant runs only among runs against the same benchmark,
leaving out "ölçülemedi" runs. A file with the VD #10 header gets only its header line widened.
Synthetic data only: no network, no real prices, no measurement.
"""

from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pandas as pd

from core.backtest import a4, history, phase3, research

OLD = ("run_date", "universe", "period_start", "period_end", "strategy", "cagr", "max_drawdown", "sharpe", "trades",
       "excess", "excess_low", "excess_high", "level", "verdict")
VD10 = (*OLD, "code_version", "data_digest")
NEW = (*VD10, "benchmark", "index_digest", "data_options",  # these two: S93 second eye, 03.12.2026
       "label",  # merkez, 05.12.2026
       "wf_params")  # DUZELTME_ESLEME_2012 item 6
VD10_FILE = (
    ",".join(VD10) + "\n"
    "2026-12-02 15:00,pit,2023-08-01,2026-10-23,Trend kuralı,0.300000,-0.300000,0.500000,10,0.010000,-0.100000,"
    "0.200000,0.990000,anlamlı değil,0.99.178+abc123def456," + "d" * 64 + "\n"
).encode("utf-8")
RETURN, PRICE = "XU100 getiri endeksi", "XU100 fiyat endeksi"


def _record(verdict: str = "anlamlı değil", benchmark: str | None = RETURN, cagr: float = 0.3) -> dict:
    row = {"universe": "pit", "period_start": "2023-08-01", "period_end": "2026-10-23", "strategy": "Trend kuralı",
           "cagr": cagr, "max_drawdown": -0.3, "sharpe": 0.5, "trades": 10, "excess": 0.01, "excess_low": -0.1,
           "excess_high": 0.2, "level": 0.99, "verdict": verdict}
    if benchmark is not None:
        row["benchmark"] = benchmark
    return row


class _TempFile(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "history.csv"

    def append(self, run: str, *records: dict) -> None:
        history.append_records(list(records), self.path, run_date=run, code_version="0.99.178+abc123def456",
                               data_digest="d" * 64)


class BenchmarkColumnTest(_TempFile):
    def test_the_column_follows_the_vd10_columns_and_names_the_values(self):
        self.assertEqual(history.FIELDS, NEW)
        self.assertEqual((history.RETURN_INDEX, history.PRICE_INDEX), (RETURN, PRICE))

    def test_a_vd10_header_is_widened_in_place_and_its_rows_stay_byte_for_byte(self):
        self.path.write_bytes(VD10_FILE)
        self.append("2026-12-09 07:17", _record())
        header, rest = self.path.read_bytes().split(b"\n", 1)
        self.assertEqual(header.decode("utf-8"), ",".join(NEW))
        old_row = VD10_FILE.split(b"\n", 1)[1]
        self.assertTrue(rest.startswith(old_row))
        with open(self.path, encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
        self.assertIsNone(rows[0]["benchmark"])
        self.assertEqual(rows[1]["benchmark"], RETURN)

    def test_compare_does_not_call_a_new_benchmark_a_new_decision(self):
        self.append("2026-11-28 07:17", _record("anlamlı değil", benchmark=None))  # before the column: XU100.IS
        self.append("2026-12-19 07:17", _record("XU100'den anlamlı yüksek"))
        text = history.compare(self.path)
        self.assertNotIn("karar değişti", text)
        self.assertIn(f"ölçüt değişti: {PRICE} → {RETURN}; karar karşılaştırılmaz", text)
        self.assertIn("anlamlı yüksek 1/1 çalışmada", text)  # the price-index run is not counted with it
        self.assertIn(f"ölçüt {RETURN}", text)

    def test_against_the_same_benchmark_a_new_verdict_is_still_a_new_decision(self):
        self.append("2026-12-19 07:17", _record("anlamlı değil"))
        self.append("2026-12-26 07:17", _record("XU100'den anlamlı yüksek"))
        text = history.compare(self.path)
        self.assertIn("⚠️ karar değişti: anlamlı değil → XU100'den anlamlı yüksek", text)
        self.assertIn("anlamlı yüksek 1/2 çalışmada", text)

    def test_an_unmeasured_run_is_not_counted_as_a_measured_one(self):
        self.append("2026-12-19 07:17", _record("XU100'den anlamlı yüksek"))
        self.append("2026-12-26 07:17", _record("ölçülemedi"))
        self.append("2027-01-02 07:17", _record("ölçülemedi"))
        self.assertIn("anlamlı yüksek 1/1 çalışmada", history.compare(self.path))

    def test_with_no_measured_run_there_is_no_count(self):  # GitHub Actions: no official data, every run unmeasured
        self.append("2026-12-19 07:17", _record("ölçülemedi"))
        self.append("2026-12-26 07:17", _record("ölçülemedi"))
        text = history.compare(self.path)
        self.assertIn("Trend kuralı: yıllık +30.0% (önceki +30.0%) | ölçülemedi", text)
        self.assertNotIn("0/0", text)


class WritersTest(unittest.TestCase):
    def test_research_rows_name_the_return_index_and_say_the_measurement_is_local(self):
        from core.market import store
        from core.market.universe import BENCHMARK
        from tests.helpers import offline_market

        symbols = [f"R{i}.IS" for i in range(6)]
        records: list[dict] = []
        with offline_market(), mock.patch("core.backtest.run.load_universe", return_value=symbols), \
                mock.patch("core.market.membership.ever_members", return_value=symbols), \
                mock.patch("core.market.membership.membership_panel",
                           side_effect=lambda index, names, **_: pd.DataFrame(True, index=index, columns=names)), \
                mock.patch.object(research, "GRID", [dict(lookback=63, top_n=3, regime=False)]):
            store.update([BENCHMARK, *symbols])
            text = research.research_report(start="2025-06-01", positions=3, records=records)
        self.assertTrue(records)
        self.assertEqual({r["benchmark"] for r in records}, {RETURN})
        self.assertIn("ANAYASA Md. 4", text)  # no official database here, as on GitHub Actions
        self.assertIn("yerelde", text)

    def test_phase3_and_a4_rows_name_the_price_index_they_are_judged_against(self):
        days = pd.bdate_range("2023-08-01", periods=5)
        run = SimpleNamespace(metrics={"cagr": 0.1, "max_drawdown": -0.2, "sharpe": 0.3, "trades": 4},
                              equity=pd.Series(1.0, index=days))
        part = {"runs": {phase3.STARTS[0]: run}, "stats": None, "level": 0.98}
        rows = [
            *phase3.records(part),
            *phase3.index_records({**part, "rule": phase3.H2, "strict": part}),
            *a4.records({**part, "rule": a4.H4}),
        ]
        self.assertEqual(len(rows), 4)
        self.assertEqual({r["benchmark"] for r in rows}, {PRICE})


if __name__ == "__main__":
    unittest.main()
