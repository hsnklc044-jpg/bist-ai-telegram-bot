"""S189 (merkez 16.12.2026 23:05:44): the 18.12 K-134 command sends research's output to a file.

On Windows a redirected stdout uses the ANSI code page (cp1254). k134_lines prints a minus sign and a
less-or-equal sign that cp1254 lacks, so print raised UnicodeEncodeError before append_records ran: no report,
no history row, and K-133 (1)'s single trial spent. research.main must call utf8_output() first
(core/infrastructure/console.py: every command the user runs on the PC does).
"""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SNIPPET = """
from core.backtest import research
rules = [(f"kural {i}", 0.01, 0.0101) for i in range(research.K134_RULES)]
text = "\\n".join(research.k134_lines(rules, ""))
research.research_report = lambda **kwargs: text
research.main([])
"""


class RedirectedOutputTest(unittest.TestCase):
    def test_k134_lines_survive_a_cp1254_pipe(self):
        env = dict(os.environ, PYTHONIOENCODING="cp1254")
        env.pop("PYTHONUTF8", None)
        done = subprocess.run([sys.executable, "-c", SNIPPET], cwd=ROOT, env=env,
                              capture_output=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr.decode("utf-8", "replace"))
        out = done.stdout.decode("utf-8")
        self.assertIn("K-134: Geçti", out)
        self.assertIn(chr(0x2264), out)  # less-or-equal, the sign cp1254 has no byte for
        self.assertIn(chr(0x2212), out)  # minus sign

    def test_main_calls_utf8_output_before_anything_prints(self):
        source = (ROOT / "core" / "backtest" / "research.py").read_text(encoding="utf-8")
        body = source.split("def main(argv: list[str] | None = None) -> None:", 1)[1]
        self.assertLess(body.index("utf8_output()"), body.index("print("))


if __name__ == "__main__":
    unittest.main()
