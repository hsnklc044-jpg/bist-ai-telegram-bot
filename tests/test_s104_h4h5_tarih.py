"""S104 (c) (merkez kararı 03.12.2026; K-135, K-22, RESEARCH_LOG "a4 ön kaydı"): H4 and H5 must not run before
27.04.2027 (a4's blindness: one cycle in six months, a3 on 27.10.2026). The merkez put K-135's H4/H5 part off to that
date; this pins that nothing an 18.12.2026 run can take computes them earlier.

What was checked (03.12.2026, every *.py, workflow, PowerShell and shell file outside tests/): the H4 and H5 rules
(core.strategy.rules.equal_weight_signals, low_turnover_signals) are used only by core/backtest/a4.py; a4.evaluate and
a4.H4/H5 are used by nothing else; the only caller of the module is research.yml's a4 step, `python -m
core.backtest.a4`, which goes through main() -> run(), and run() loads no price and computes nothing before
OPEN_DATE. No K-135 measurement code exists yet, and no caller turns rebalance_monthly on (S93 (6)). So no guard was
added; these tests fail as soon as another path to H4/H5 appears (a K-135 script must leave H4/H5 out, or bring a
date gate of its own), or main() stops being gated on the real date.
"""

from __future__ import annotations

import contextlib
import io
import re
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from core.backtest import a4
from core.market.calendar import ISTANBUL

REPO = Path(__file__).resolve().parents[1]
ENTRY = re.compile(r"equal_weight_signals|low_turnover_signals|a4\.(evaluate|H4|H5|run|main|_signals)\b|"
                   r"core\.backtest\.a4\b|from core\.backtest import [^\n]*\ba4\b")
ALLOWED = {
    "core/strategy/rules.py",  # the two rules themselves
    "core/backtest/a4.py",  # a4 and its date gate
    ".github/workflows/research.yml",  # `python -m core.backtest.a4`: main() -> run(), gated
}


def _sources():
    for pattern in ("**/*.py", "**/*.yml", "**/*.yaml", "**/*.ps1", "**/*.sh", "**/*.bat", "**/*.cmd"):
        for path in REPO.glob(pattern):
            rel = path.relative_to(REPO).as_posix()
            if rel.startswith(("tests/", ".venv/", "venv/", ".git/")) or "/site-packages/" in rel:
                continue
            yield rel, path


class NoOtherPathToH4H5Test(unittest.TestCase):
    def test_only_a4_and_its_gated_workflow_step_reach_the_h4_and_h5_rules(self):
        found = {rel for rel, path in _sources() if ENTRY.search(path.read_text(encoding="utf-8", errors="replace"))}
        self.assertEqual(found, ALLOWED)

    def test_the_workflow_runs_a4_only_through_its_command_line(self):
        text = (REPO / ".github" / "workflows" / "research.yml").read_text(encoding="utf-8")
        calls = [line.strip() for line in text.splitlines() if ENTRY.search(line)]
        self.assertEqual(len(calls), 1, calls)
        self.assertTrue(calls[0].startswith("python -m core.backtest.a4 "), calls)


class MainIsGatedOnTheRealDateTest(unittest.TestCase):
    def test_on_18_12_2026_main_loads_and_records_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            history = Path(tmp) / "history.csv"
            out = io.StringIO()
            with mock.patch("core.market.calendar.now_istanbul",
                            return_value=datetime(2026, 12, 18, 9, 0, tzinfo=ISTANBUL)), \
                    mock.patch.object(a4, "_universe") as universe, mock.patch.object(a4, "load_frames") as frames, \
                    mock.patch.object(a4, "evaluate") as evaluate, contextlib.redirect_stdout(out):
                a4.main(["--records", str(history), "--run-date", "2026-12-18 09:00"])
            universe.assert_not_called()
            frames.assert_not_called()
            evaluate.assert_not_called()
            self.assertFalse(history.exists())
        self.assertIn("27.04.2027'den önce çalıştırılmadı", out.getvalue())

    def test_the_gate_date_is_the_registered_one(self):
        self.assertEqual(a4.OPEN_DATE.isoformat(), "2027-04-27")


if __name__ == "__main__":
    unittest.main()
