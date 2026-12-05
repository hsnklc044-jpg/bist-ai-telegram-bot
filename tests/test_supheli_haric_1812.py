"""Second eye on b1ee9b5 (merkez, 03.12.2026), item 2: --exclude-suspects on the 18.12 path.

The option drops the stocks a 30-day second-source summary (crosscheck --days 30) found different. Run in December,
that summary compares closes inside the holdout (from 02.11.2026), so the choice of stocks would read holdout data.
The merkez rule: if the 14.11 run used the option the 18.12 run uses it too, with its window ending before
HOLDOUT_START; if not, the 18.12 run does not use it either.

The repository says the 14.11 run did not use it: no workflow has ever passed --exclude-suspects
(`git log -S exclude-suspects -- .github/workflows/` finds nothing), the research step in force on 14.11
(research.yml at d77bc7b) ran `python -m core.backtest.research ${START:+--start "$START"} $RECORDS --run-date
"$RUN_DATE"`, and that run's research.txt (research-results, runs/2026-11-14_14-26) has no "İkinci kaynakta
şüpheli, dışarıda" line; docs/DATA_CORRECTIONS.md and K-12 say the default run excludes nothing. So the behaviour
stays and this file pins that the 18.12 path does not turn the option on:
- no command in the research workflow passes --exclude-suspects (continuation lines joined);
- research.main without the option hands research_report no suspects and names no option file.
No data is read; research_report is replaced by a recorder.
"""

from __future__ import annotations

import io
import re
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from core.backtest import research

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "research.yml"


def _commands(text: str) -> list[str]:
    """Every shell line of the workflow, with backslash continuations joined."""

    return [line.strip() for line in re.sub(r"[ \t]*\\[ \t]*\r?\n\s*", " ", text).splitlines()]


class TheEighteenthPathDoesNotExcludeSuspectsTest(unittest.TestCase):
    def test_no_workflow_command_passes_the_option(self):
        commands = [c for c in _commands(WORKFLOW.read_text(encoding="utf-8")) if "core.backtest.research" in c
                    and c.lstrip("-# ").startswith(("run:", "python"))]
        self.assertGreaterEqual(len(commands), 3)  # pit, today's list, the price-fix comparison
        for command in commands:
            with self.subTest(command=command):
                self.assertNotIn("--exclude-suspects", command)
                self.assertNotIn("crosscheck/latest.json", command)

    def test_the_continuation_lines_are_joined(self):
        joined = _commands("run: |\n  python -m core.backtest.research \\\n    --exclude-suspects x.json\n")
        self.assertIn("python -m core.backtest.research --exclude-suspects x.json", joined)

    def test_main_without_the_option_excludes_nothing(self):
        calls: list[dict] = []

        def recorder(**kwargs):
            calls.append(kwargs)
            return "rapor"

        with mock.patch.object(research, "research_report", side_effect=recorder), redirect_stdout(io.StringIO()):
            research.main(["--run-date", "2026-12-18 10:00"])
        self.assertEqual(len(calls), 1)
        self.assertIsNone(calls[0]["suspects"])
        self.assertEqual(calls[0]["options"], "")
        self.assertEqual(calls[0]["universe"], "pit")
        self.assertEqual(calls[0]["start"], research.DEFAULT_START)


class TheEighteenthPathDefaultsTest(unittest.TestCase):
    """Second eye on c91bd5c, item 2: the 18.12 command path is pinned to its registered settings, start 2023-08-01
    and 10 positions, by value (not only by name: DEFAULT_START moving would otherwise move the run with it)."""

    def test_main_without_options_measures_from_2023_08_01_with_10_positions(self):
        calls: list[dict] = []

        def recorder(**kwargs):
            calls.append(kwargs)
            return "rapor"

        with mock.patch.object(research, "research_report", side_effect=recorder), redirect_stdout(io.StringIO()):
            research.main(["--run-date", "2026-12-18 10:00"])
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["start"], "2023-08-01")
        self.assertEqual(calls[0]["positions"], 10)
        self.assertIsNone(calls[0]["end"])
        self.assertEqual(research.DEFAULT_START, "2023-08-01")

    def test_the_report_defaults_are_the_same(self):
        import inspect

        parameters = inspect.signature(research.research_report).parameters
        self.assertEqual(parameters["start"].default, "2023-08-01")
        self.assertEqual(parameters["positions"].default, 10)

    def test_costs_are_commission_0_10_and_slippage_0_05_percent_per_side(self):
        """merkez (05.12.2026): research.main has no cost option and research_report builds its BacktestConfig with
        the engine defaults (BacktestConfig(max_positions=positions, cash=cash)); every config of a run and the
        report's cost line are pinned by value (tests/test_maliyet_sabitleri.py ties them to config/trading.py)."""

        from core.backtest.engine import BacktestConfig
        from tests.test_ikinci_goz_c91bd5c_etiket import _synthetic_report

        out = io.StringIO()
        with redirect_stdout(out), self.assertRaises(SystemExit):
            research.main(["--help"])
        for word in ("commission", "slippage", "komisyon", "kayma", "maliyet", "cost", "fee"):
            self.assertNotIn(word, out.getvalue().lower())

        made: list[BacktestConfig] = []

        def recording(*args, **kwargs):
            made.append(BacktestConfig(*args, **kwargs))
            return made[-1]

        with mock.patch.object(research, "BacktestConfig", side_effect=recording):
            text, _ = _synthetic_report()
        self.assertTrue(made)
        self.assertEqual({(c.commission, c.slippage) for c in made}, {(0.001, 0.0005)})
        self.assertIn("Komisyon %0.10 + kayma %0.05 (her yön)", text)

    def test_no_workflow_command_sets_other_positions_or_a_fixed_start(self):
        commands = [c for c in _commands(WORKFLOW.read_text(encoding="utf-8")) if "core.backtest.research" in c
                    and c.lstrip("-# ").startswith(("run:", "python"))]
        self.assertGreaterEqual(len(commands), 3)
        for command in commands:
            with self.subTest(command=command):
                self.assertNotIn("--positions", command)
                # --start only from the manual input (empty on the scheduled run and on the 18.12 path)
                self.assertEqual(command.count("--start"), command.count('${START:+--start "$START"}'))


if __name__ == "__main__":
    unittest.main()
