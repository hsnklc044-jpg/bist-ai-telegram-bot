"""Second eye on c91bd5c (merkez, 03.12.2026), item 6: the `--universe today` branch of research._universe.

The end-to-end holdout test (test_holdout_kesimi_ucdan_uca.py) and the holdout tests cover the point-in-time
universe; a mutant that dropped the cut from today's list (M4b) survived them all. These tests cover the branch:
today's list is judged on candles before HOLDOUT_START only, the report and research.main reach it with that cut,
and only holdout_cut=False (the original universe) leaves the cut out. No data is read: the symbol list and the
frames are stand-ins.
"""

from __future__ import annotations

import io
import unittest
from contextlib import redirect_stdout
from unittest import mock

from core.backtest import research


class _Stop(Exception):
    pass


class TodaysListHoldoutCutTest(unittest.TestCase):
    def universe(self, *args, **kwargs):
        with mock.patch.object(research, "tradable_symbols", return_value=(["A.IS"], ["B.IS"])) as symbols, \
                mock.patch.object(research, "load_frames", return_value={"A.IS": "kare"}) as frames:
            got = research._universe(*args, **kwargs)
        return got, symbols, frames

    def test_todays_list_is_judged_on_candles_before_the_holdout(self):
        got, symbols, frames = self.universe("today")
        symbols.assert_called_once_with(before=research.HOLDOUT_START)
        frames.assert_called_once_with(["A.IS"])
        self.assertEqual(got, ({"A.IS": "kare"}, ["B.IS"], None))  # no eligibility panel for today's list

    def test_only_the_original_universe_leaves_the_cut_out(self):
        _, symbols, _ = self.universe("today", holdout_cut=False)
        symbols.assert_called_once_with(before=None)

    def test_the_report_and_the_command_reach_it_with_the_cut(self):
        with mock.patch.object(research, "_universe", side_effect=_Stop) as universe:
            with self.assertRaises(_Stop):
                research.research_report(universe="today")
            with self.assertRaises(_Stop), redirect_stdout(io.StringIO()):
                research.main(["--universe", "today", "--run-date", "2026-12-18 10:00"])
        self.assertEqual([c.args for c in universe.call_args_list], [("today",), ("today",)])
        self.assertEqual([c.kwargs for c in universe.call_args_list], [{}, {}])  # holdout_cut keeps its default


if __name__ == "__main__":
    unittest.main()
