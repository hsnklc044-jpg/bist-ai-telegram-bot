"""D1 / B-009 (audit 28.11.2026; DUZELTME_TALIMATI_2811 §D; K-22, K-136): whether a research tool may use a
stock is decided only from its candles before HOLDOUT_START (02.11.2026).

Before the fix `tradable_symbols` ran without `before` in research._universe, candidates, reliability, diagnose and
run.run_report, so the 300-candle rule and the ±20% jump check also read the holdout candles: a stock with 250
candles before the holdout and 60 in it entered the universe (310 >= 300), and a stock whose only jump is inside
the holdout was left out. Synthetic candles only: no network, no real data, no measurement.
"""

from __future__ import annotations

import contextlib
import unittest
from unittest import mock

import numpy as np
import pandas as pd

from core.backtest import candidates, diagnose, reliability, research, run
from core.market.universe import BENCHMARK

HOLDOUT = run.HOLDOUT_START
SHORT = "KISA.IS"  # 250 candles before the holdout + 60 inside it
JUMPER = "SICRAYAN.IS"  # 320 clean candles before the holdout + 60 inside it, one +35% day only inside it
STEADY = ("SABIT1.IS", "SABIT2.IS")  # 400 + 60, clean: in with or without the cut
SYMBOLS = [SHORT, JUMPER, *STEADY]


def _candles(before: int, inside: int, jump_at: int | None = None) -> pd.DataFrame:
    """`before` sessions ending on the last one before HOLDOUT_START, then `inside` sessions from it."""

    index = pd.bdate_range(end=HOLDOUT - pd.Timedelta(days=1), periods=before).append(
        pd.bdate_range(start=HOLDOUT, periods=inside))
    close = 100.0 * 1.0005 ** np.arange(len(index))
    if jump_at is not None:
        close[before + jump_at:] *= 1.35  # beyond the ±20% check; 1 stock of 4, so not a market-wide day
    return pd.DataFrame({"open": close, "high": close * 1.01, "low": close * 0.99, "close": close,
                         "volume": 1_000_000.0}, index=index)


FRAMES = {
    SHORT: _candles(250, 60),
    JUMPER: _candles(320, 60, jump_at=20),
    STEADY[0]: _candles(400, 60),
    STEADY[1]: _candles(400, 60),
    BENCHMARK: _candles(400, 60),
}


class _Stop(Exception):
    """Raised where a tool would start loading prices for its backtest: its stocks are chosen by then."""


def _read(symbol, *args, **kwargs):
    return FRAMES[symbol].copy()


def _panel(index, names, **_):
    return pd.DataFrame(True, index=index, columns=names)


class D1UniverseBeforeHoldoutTest(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        for target, kwargs in (
            ("core.market.store.read", {"side_effect": _read}),
            ("core.market.quality.clean", {"side_effect": lambda df, symbol: df}),
            ("core.market.quality.drop_open_candle", {"side_effect": lambda df: df}),
            ("core.backtest.run.clean", {"side_effect": lambda df, symbol: df}),
            ("core.backtest.run.drop_open_candle", {"side_effect": lambda df: df}),
            ("core.backtest.run.load_universe", {"return_value": list(SYMBOLS)}),
            ("core.market.membership.ever_members", {"return_value": list(SYMBOLS)}),
            ("core.market.membership.membership_panel", {"side_effect": _panel}),
        ):
            stack.enter_context(mock.patch(target, **kwargs))

    def assert_cut(self, kept):
        kept = set(kept)
        self.assertNotIn(SHORT, kept, "250 + 60 candles: the holdout candles filled the 300-candle rule")
        self.assertIn(JUMPER, kept, "a jump seen only inside the holdout left the stock out")
        self.assertLessEqual(set(STEADY), kept)

    def chosen(self, call, load_frames: str) -> list[str]:
        """The symbols `call` asks `load_frames` for; it is stopped there, before any backtest."""

        seen = {}

        def stop(symbols, *args, **kwargs):
            seen["symbols"] = list(symbols)
            raise _Stop

        with mock.patch(load_frames, side_effect=stop), self.assertRaises(_Stop):
            call()
        return seen["symbols"]

    def test_the_synthetic_stocks_show_the_leak_only_without_the_cut(self):
        kept, skipped = run.tradable_symbols(list(SYMBOLS))
        self.assertIn(SHORT, kept)
        self.assertIn(JUMPER, skipped)
        kept, skipped = run.tradable_symbols(list(SYMBOLS), before=HOLDOUT)
        self.assert_cut(kept)

    def test_research_universe(self):
        for universe in ("pit", "today"):
            with self.subTest(universe=universe):
                frames, skipped, _ = research._universe(universe)
                self.assert_cut(s for s, df in frames.items() if not df.empty)
                self.assertIn(SHORT, skipped)
                self.assertNotIn(JUMPER, skipped)

    def test_candidates(self):
        for argv in ([], ["--pit"]):
            with self.subTest(argv=argv):
                self.assert_cut(self.chosen(lambda: candidates.main(argv), "core.backtest.run.load_frames"))

    def test_reliability(self):
        for argv in ([], ["--pit"]):
            with self.subTest(argv=argv):
                self.assert_cut(self.chosen(lambda: reliability.main(argv), "core.backtest.run.load_frames"))

    def test_diagnose(self):
        self.assert_cut(self.chosen(lambda: diagnose.main([]), "core.backtest.diagnose.load_frames"))

    def test_standard_run_report(self):
        self.assert_cut(self.chosen(lambda: run.run_report(), "core.backtest.run.load_frames"))


class D1BoundaryTest(unittest.TestCase):
    """S93 (7): the boundary itself is pinned, not only the 250 + 60 example: 300 candles strictly before
    HOLDOUT_START. A candle on 02.11.2026 or later never counts, one on the last session before always does."""

    CASES = {  # symbol: (candles before the holdout, candles from it on), stays in?
        "K299_60.IS": ((299, 60), False),
        "K299_1.IS": ((299, 1), False),  # the 300th candle falls on HOLDOUT_START itself
        "K300_0.IS": ((300, 0), True),
        "K300_60.IS": ((300, 60), True),
        "K250_60.IS": ((250, 60), False),  # the audit's example (B-009)
    }

    def setUp(self):
        frames = {s: _candles(*counts) for s, (counts, _) in self.CASES.items()}
        frames[BENCHMARK] = _candles(400, 60)
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        for target, kwargs in (
            ("core.market.store.read", {"side_effect": lambda symbol, *a, **k: frames[symbol].copy()}),
            ("core.market.quality.clean", {"side_effect": lambda df, symbol: df}),
            ("core.market.quality.drop_open_candle", {"side_effect": lambda df: df}),
        ):
            stack.enter_context(mock.patch(target, **kwargs))

    def test_300_candles_before_holdout_start_and_no_candle_from_it(self):
        reasons: dict[str, str] = {}
        kept, _ = run.tradable_symbols(list(self.CASES), reasons, before=HOLDOUT)
        for symbol, ((before, _), stays) in self.CASES.items():
            with self.subTest(symbol):
                self.assertEqual(symbol in kept, stays)
                if not stays:
                    self.assertEqual(reasons[symbol], f"kısa geçmiş ({before} mum)")

    def test_without_the_cut_the_holdout_candles_would_fill_the_rule(self):
        kept, _ = run.tradable_symbols(list(self.CASES))
        self.assertLessEqual({"K299_60.IS", "K299_1.IS", "K250_60.IS"}, set(kept))


if __name__ == "__main__":
    unittest.main()
