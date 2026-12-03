"""Second eye on c91bd5c (merkez, 03.12.2026), item 3: labels in the research report.

- The data-trust line (research.py, trust.research_line) names the index its "anlamlı yüksek" is judged against:
  the XU100 getiri endeksi, the research verdict's ölçüt (not a bare "XU100").
- The table's verdict column gets one explanatory row under its heading: "'XU100', satırın adındaki endekstir."
  The verdict words themselves and the values stored in history.csv do not change.
Synthetic data only (tests.helpers.offline_market): no network, no real prices, no measurement.
"""

from __future__ import annotations

import unittest
from unittest import mock

import pandas as pd

from core.backtest import history, research, stats
from core.market import trust

NOTE = "'XU100', satırın adındaki endekstir."
HEADING = "XU100 getiri endeksine göre fazla getiri"


def _synthetic_report() -> tuple[str, list[dict]]:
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
    return text, records


class TrustLineNamesTheIndexTest(unittest.TestCase):
    def test_the_level_3_line_names_the_return_index(self):
        line = trust.research_line(trust.Trust(3, "Yahoo"))
        self.assertIn("XU100 getiri endeksinden anlamlı yüksek çıkan sonuçlar ön bulgu sayılır", line)
        self.assertNotIn("XU100'den", line)

    def test_the_level_1_and_2_line_is_unchanged(self):
        self.assertEqual(trust.research_line(trust.Trust(1, "BIST")),
                         f"Veri güveni: {trust.Trust(1, 'BIST').label()}; geçti kararı verilebilir.")


class VerdictColumnNoteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text, cls.records = _synthetic_report()
        cls.lines = cls.text.splitlines()

    def test_one_note_row_right_under_the_heading_in_the_verdict_column(self):
        heading = next(i for i, line in enumerate(self.lines) if HEADING in line and line.startswith("Strateji"))
        note = self.lines[heading + 1]
        self.assertEqual(note.strip(), NOTE)
        self.assertEqual(note.index(NOTE), self.lines[heading].index(HEADING))  # the verdict column's own place
        self.assertEqual(self.text.count(NOTE), 1)

    def test_the_trust_line_in_the_report_names_the_index(self):
        line = next(line for line in self.lines if line.startswith("Veri güveni:"))
        self.assertNotIn("XU100'den", line)

    def test_history_values_do_not_change(self):
        self.assertTrue(self.records)
        for record in self.records:
            self.assertNotIn(NOTE, " ".join(str(v) for v in record.values()))
            self.assertIn(record["verdict"], {"XU100'den anlamlı yüksek", "XU100'den anlamlı düşük", "anlamlı değil",
                                              "", research.UNMEASURED})
        self.assertEqual(history.SIGNIFICANT, "XU100'den anlamlı yüksek")
        words = {stats.ExcessStats(mean=0.1, low=low, high=high, level=0.99, days=300).verdict
                 for low, high in ((0.01, 0.2), (-0.2, -0.01), (-0.1, 0.1))}
        self.assertEqual(words, {"XU100'den anlamlı yüksek", "XU100'den anlamlı düşük", "anlamlı değil"})


if __name__ == "__main__":
    unittest.main()
