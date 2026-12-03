"""Second eye on b1ee9b5 (merkez, 03.12.2026), A4 and item 5: the a3 (phase3 H1), a4 and view-expectations lines
that compare with XU100 said a bare "XU100". These are judged against XU100.IS, the price index (no dividends; the
history rows' benchmark column says so), so the lines now say "XU100 fiyat endeksi". Text only: the figures, the
gates and the verdicts do not change. core/reports/forward.py (/performans) is handled in its own package.

Not in this item: the verdict word itself ("XU100'den anlamlı yüksek", stats.ExcessStats.verdict) is shared with
the research report and stored in history.csv's verdict column, so the checks below leave it out (it is a stored
value, not a line label here).

Synthetic markets of tests/test_phase3.py, tests/test_a4.py and tests/test_s104_d1_iki_evren.py only; no network,
no real data, no measurement.
"""

from __future__ import annotations

import io
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from core.backtest import a4, expectations, phase3
from tests.test_a4 import market as a4_market
from tests.test_phase3 import market as phase3_market
from tests.test_s104_d1_iki_evren import _Market

BARE = re.compile(r"XU100(?! fiyat endeksi)(?!\.IS)")
LABEL = "XU100 fiyat endeksi"


def _labels(lines: list[str], result: dict) -> str:
    """The lines with the stored verdict word (stats.ExcessStats.verdict) taken out."""

    text = "\n".join(lines)
    return text.replace(result["stats"].verdict, "<karar>") if result["stats"] else text


class PhaseThreeH1LinesTest(unittest.TestCase):
    def test_every_xu100_in_the_h1_lines_is_the_price_index(self):
        result = phase3.evaluate(*phase3_market(bench_drift=-0.0005))
        text = _labels(phase3._h1_lines(result), result)
        self.assertIn("<karar>", text)
        self.assertEqual(BARE.findall(text), [], text)
        self.assertIn(f"({LABEL} ", text)
        self.assertIn(f"{LABEL}ne göre fazla getiri", text)
        self.assertIn(f"kapı 1: iki başlangıçta da {LABEL}nin üstünde", text)
        self.assertIn(f"kapı 3: en büyük düşüş {LABEL}nden kötü değil", text)


class AFourBodyTest(unittest.TestCase):
    def test_every_xu100_in_the_rule_block_is_the_price_index(self):
        for rule in (a4.H4, a4.H5):
            with self.subTest(rule=rule.key):
                result = a4.evaluate(rule, *a4_market(bench_drift=-0.0005))
                text = _labels(a4._body(result), result)
                self.assertEqual(BARE.findall(text), [], text)
                self.assertIn(f"{LABEL}ne göre fazla getiri", text)
                self.assertIn(f"kapı 2: en kârlı {a4.TOP_EXCLUDED} hisse olmadan {LABEL}nin üstünde", text)


class ExpectationsHeaderTest(_Market):
    def test_the_header_line_names_the_price_index(self):
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(out):
            expectations.main(["--out", str(Path(tmp) / "view_expectations.csv"), "--start", "2025-08-01"])
        lines = [x for x in out.getvalue().splitlines() if "tutmak" in x]
        self.assertEqual(len(lines), 2)  # the official and the D1 table
        for line in lines:
            self.assertIn(f"{LABEL}ne göre fark", line)
            self.assertEqual(BARE.findall(line), [])


if __name__ == "__main__":
    unittest.main()
