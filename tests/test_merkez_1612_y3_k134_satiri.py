"""Merkez 16.12.2026, Y3: K-134's verdict is mechanical and printed with enough precision.

For each of the seven rules the old (price index) and the corrected (return index) yearly excess are printed in
points with three decimals, with their difference (corrected − old). Then one line: "K-134: Geçti" when the
difference is at most 0.05 points for all seven, "K-134: Geçmedi" when one exceeds it, "K-134: Ölçülemedi" when the
coverage, question 9 (U12) or question 10 does not hold. The table's "+3.0%" cannot tell 2.96 from 3.04: their
difference is 0.08 points, which fails K-134."""

from __future__ import annotations

import unittest

from core.backtest import research
from tests import test_olcum_d2_getiri_endeksi as d2

SIX = [(f"Kural {i}", 0.0100, 0.0100) for i in range(6)]


class K134LinesTest(unittest.TestCase):
    def test_296_and_304_print_alike_in_the_table_but_fail_k134(self):
        self.assertEqual(research._pct(0.0296), research._pct(0.0304))  # both "+3.0%": the reason for Y3
        text = "\n".join(research.k134_lines([*SIX, ("Kural 6", 0.0296, 0.0304)], unmeasured=""))
        self.assertIn("eski +2.960 · düzeltilmiş +3.040 · fark +0.080", text)
        self.assertIn("\nK-134: Geçmedi\n", text + "\n")
        self.assertIn("Kural 6", text.split("K-134: Geçmedi")[1])

    def test_all_within_the_tolerance_passes(self):
        text = "\n".join(research.k134_lines([*SIX, ("Kural 6", 0.0350, 0.0300 + 0.0005)], unmeasured=""))
        self.assertIn("fark -0.450", text)
        self.assertIn("\nK-134: Geçti", "\n" + text)
        text = "\n".join(research.k134_lines([*SIX, ("Kural 6", 0.0300, 0.03049)], unmeasured=""))
        self.assertIn("K-134: Geçti", text)  # an increase of 0.049 points is within 0.05

    def test_a_missing_condition_makes_it_unmeasured(self):
        text = "\n".join(research.k134_lines([*SIX, ("Kural 6", 0.03, None)], unmeasured="Z21 10. soru"))
        self.assertIn("K-134: Ölçülemedi", text)
        self.assertIn("Z21 10. soru", text)
        self.assertNotIn("K-134: Geçti", text)
        self.assertNotIn("K-134: Geçmedi", text)

    def test_seven_rules_are_needed(self):
        text = "\n".join(research.k134_lines(SIX, unmeasured=""))
        self.assertIn("K-134: Ölçülemedi", text)


class ReportCarriesTheLineTest(unittest.TestCase):
    def test_the_report_has_the_seven_rows_and_one_verdict_line(self):
        text, _rows = d2._report()
        verdicts = [ln for ln in text.splitlines() if ln.startswith("K-134: ")]
        self.assertEqual(len(verdicts), 1)
        self.assertIn(verdicts[0], ("K-134: Geçti", "K-134: Geçmedi"))
        block = text.split("K-134 karşılaştırması")[1].split(verdicts[0])[0]
        self.assertEqual(block.count(" · fark "), 7)
        self.assertIn("XU100 al-tut (fiyat endeksi)", block)

    def test_an_unmeasured_return_index_gives_olculemedi(self):
        text, _rows = d2._report(drop=("2026-03-02", 0.99))
        self.assertIn("\nK-134: Ölçülemedi", text)
        text, _rows = d2._report(official=False)
        self.assertIn("\nK-134: Ölçülemedi", text)


if __name__ == "__main__":
    unittest.main()
