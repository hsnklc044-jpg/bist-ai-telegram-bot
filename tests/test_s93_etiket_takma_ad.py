"""S93 second eye on 8c72a53 (merkez, 03.12.2026), finding 4, and S104 (b).

Finding 4: the research report's four-basis section (Talimat C, research._basis_lines) ended with a plain "XU100" row,
the only place left where the price index XU100.IS was not named as one; it is now "XU100 fiyat endeksi" like the
robustness and walk-forward lines.

S104 (b): S93 (4) renamed the research table's price-index hold row from "XU100 al-tut" to "XU100 al-tut (fiyat
endeksi)". history.csv keeps the rows written before under the old name (rows are never rewritten), so the history
reader takes the old name as an alias of the new one: the row is compared with its previous run and counted with its
own history, instead of looking like a new strategy. A row's name is shown as it was written. No data file is read:
the four-basis figures are stubbed and the history files are the test's own.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pandas as pd

from core.backtest import history, research

OLD, NEW = "XU100 al-tut", "XU100 al-tut (fiyat endeksi)"


class BasisLabelTest(unittest.TestCase):  # finding 4
    def test_the_price_index_row_says_it_is_the_price_index(self):
        days = pd.bdate_range("2025-01-01", periods=30)
        xu = pd.Series(range(100, 130), index=days, dtype=float)
        with mock.patch("core.market.macro.load_cpi"), mock.patch("core.market.macro.load_usdtry"), \
                mock.patch("core.market.macro.policy_cash"), \
                mock.patch("core.market.macro.four_basis", return_value=SimpleNamespace(line=lambda: "nominal +%29")):
            lines = research._basis_lines([("Trend kuralı", xu, {"total_return": 0.1})], xu, days)
        self.assertIn("  XU100 fiyat endeksi: nominal +%29", lines)
        self.assertFalse([line for line in lines if line.startswith("  XU100:")], lines)


def _row(strategy: str, cagr: float, verdict: str = "", benchmark: str | None = None) -> dict:
    row = {"universe": "pit", "period_start": "2023-08-01", "period_end": "2026-10-23", "strategy": strategy,
           "cagr": cagr, "max_drawdown": -0.25, "sharpe": 0.4, "trades": 0, "excess": None, "excess_low": None,
           "excess_high": None, "level": None, "verdict": verdict}
    if benchmark is not None:
        row["benchmark"] = benchmark
    return row


class HoldRowAliasTest(unittest.TestCase):  # S104 (b)
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "history.csv"

    def append(self, run: str, *rows: dict) -> None:
        history.append_records(list(rows), self.path, run_date=run, code_version="0.99.178+abc123def456",
                               data_digest="d" * 64)

    def test_the_old_name_is_the_same_row(self):
        self.assertEqual(history.ALIASES, {OLD: NEW})
        self.append("2026-11-28 07:20", _row(OLD, 0.14))  # before S93 (4): no verdict, no benchmark column
        self.append("2026-12-19 07:20", _row(NEW, 0.15, "XU100'den anlamlı düşük", history.RETURN_INDEX))
        text = history.compare(self.path)
        self.assertIn(f"  {NEW}: yıllık +15.0% (önceki +14.0%) ölçüt değişti: {history.PRICE_INDEX} → "
                      f"{history.RETURN_INDEX}; karar karşılaştırılmaz | XU100'den anlamlı düşük; "
                      "anlamlı yüksek 0/1 çalışmada", text)

    def test_runs_under_either_name_count_together(self):
        self.append("2026-11-21 07:20", _row(OLD, 0.13, "anlamlı değil", history.PRICE_INDEX))
        self.append("2026-11-28 07:20", _row(NEW, 0.14, history.SIGNIFICANT, history.PRICE_INDEX))
        text = history.compare(self.path)
        self.assertIn(f"  {NEW}: yıllık +14.0% (önceki +13.0%) ⚠️ karar değişti: anlamlı değil → "
                      f"{history.SIGNIFICANT} | {history.SIGNIFICANT}; anlamlı yüksek 1/2 çalışmada", text)

    def test_a_name_is_shown_as_it_was_written(self):
        self.append("2026-11-28 07:20", _row(OLD, 0.14))
        self.assertIn(f"  {OLD}: yıllık +14.0%", history.compare(self.path))


if __name__ == "__main__":
    unittest.main()
