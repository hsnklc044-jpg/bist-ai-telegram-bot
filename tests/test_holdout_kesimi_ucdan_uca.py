"""Second eye on b1ee9b5 (merkez, 03.12.2026), finding A3: the research report's holdout cut, end to end (K-22).

The earlier research_report test (tests/test_s93_mutantlar.py) runs on candles that end 23.10.2026, so no holdout
candle ever reaches it; two mutants passed the whole suite. This test runs research.research_report twice on two
synthetic markets that are identical before HOLDOUT_START (02.11.2026) and differ only from it on, in both places a
run reads: the candles in the price store (store.read and store.symbols, so the data digest line sees them too) and
the official XU100 rows (price index and getiri endeksi) in the test's own temporary official database (conftest).
The report text and every history record must come out the same.

The two markets are built so that each cut matters on its own:
- KISA.IS has 250 candles before the holdout (fewer than 300) and 60 inside it in market a, none in market b: judged
  on all stored candles it would qualify in a and not in b;
- SICRAYAN.IS has a 35% jump 20 sessions into the holdout in market a only: judged on all stored candles it would be
  left out in a and kept in b;
- the other stocks, XU100.IS and the official rows change level inside the holdout only.

Killed mutants (each a throwaway edit, checked on the branch on 03.12.2026 and reverted):
- M1, research.py: the cut on the official getiri endeksi removed (`total_index[total_index.index < HOLDOUT_START]`);
- M2, research.py research_report: `_universe(universe, holdout_cut=False)` (eligibility judged on holdout candles);
- M4, research.py _universe: `load_frames(symbols, include_holdout=True)` (the pit universe's frames uncut);
- M5, run.py load_frames: the cut at SCREEN_END removed (every caller gets holdout candles).
Adapted from the reviewer's probe IKINCI_GOZ_b1ee9b5/betikler/test_zz_ikinci_goz_holdout_probe.py.

Synthetic candles and the conftest temporary databases only: no network, no real data, no measurement.
"""

from __future__ import annotations

import contextlib
import math
import unittest
from unittest import mock

import numpy as np
import pandas as pd

from core.backtest import research, run
from core.market.universe import BENCHMARK
from core.official import indices, prices

HOLDOUT = run.HOLDOUT_START
SHORT, JUMPER = "KISA.IS", "SICRAYAN.IS"
STEADY = tuple(f"SABIT{i}.IS" for i in range(1, 9))
SYMBOLS = [SHORT, JUMPER, *STEADY]


def _candles(before: int, inside: int, jump_at: int | None = None, drift: float = 0.0005, seed: int = 0,
             holdout_scale: float = 1.0) -> pd.DataFrame:
    """`before` business days ending the day before HOLDOUT_START, then `inside` from it on; the holdout part alone
    is scaled (and jumps), so two calls with the same `before` and seed agree on every pre-holdout candle."""

    index = pd.bdate_range(end=HOLDOUT - pd.Timedelta(days=1), periods=before).append(
        pd.bdate_range(start=HOLDOUT, periods=inside))
    rng = np.random.default_rng(seed)
    close = 100.0 * np.exp(np.cumsum(rng.normal(drift, 0.01, len(index))))
    if jump_at is not None:
        close[before + jump_at:] *= 1.35
    close[before:] *= holdout_scale
    return pd.DataFrame({"open": close, "high": close * 1.01, "low": close * 0.99, "close": close,
                         "volume": 1_000_000.0}, index=index)


def _market(variant: str) -> dict[str, pd.DataFrame]:
    """Markets a and b: identical before HOLDOUT_START, different from it on."""

    if variant == "a":
        frames = {SHORT: _candles(250, 60, seed=1), JUMPER: _candles(320, 60, jump_at=20, seed=2)}
        scale = 1.0
    else:
        frames = {SHORT: _candles(250, 0, seed=1), JUMPER: _candles(320, 60, seed=2, holdout_scale=0.9)}
        scale = 1.1
    frames.update({s: _candles(600, 60, seed=10 + i, holdout_scale=scale) for i, s in enumerate(STEADY)})
    frames[BENCHMARK] = _candles(600, 60, drift=0.0003, seed=5, holdout_scale=scale)
    return frames


def _official(variant: str) -> None:
    """XU100 price index and getiri endeksi rows in the test's official database; b differs in the holdout only."""

    days = pd.bdate_range(end=HOLDOUT - pd.Timedelta(days=1), periods=600).append(
        pd.bdate_range(start=HOLDOUT, periods=60))
    rng = np.random.default_rng(7)
    price = np.round(10000.0 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, len(days)))), 2)
    total = np.round(price * 1.03 ** (np.arange(len(days)) / 252), 2)
    if variant == "b":
        price[600:] = np.round(price[600:] * 1.7, 2)
        total[600:] = np.round(total[600:] * 0.6, 2)
    rows = [("XU100", d.date().isoformat(), p, p, p, t, 1.0, "test") for d, p, t in zip(days, price, total)]
    with prices._connect() as conn:
        indices._schema(conn)
        conn.executemany("INSERT OR REPLACE INTO official_indices VALUES (?, ?, ?, ?, ?, ?, ?, ?)", rows)


def _comparable(records: list[dict]) -> list[dict]:
    return [{k: ("nan" if isinstance(v, float) and math.isnan(v) else v) for k, v in r.items()} for r in records]


class HoldoutRowsNeverReachTheResearchReportTest(unittest.TestCase):
    def _run(self, variant: str) -> tuple[str, list[dict]]:
        frames = _market(variant)
        _official(variant)
        records: list[dict] = []
        with contextlib.ExitStack() as stack:
            for target, kwargs in (
                ("core.market.store.read", {"side_effect": lambda symbol, *a, **k: frames[symbol].copy()}),
                ("core.market.store.symbols", {"return_value": sorted(frames)}),
                ("core.market.quality.clean", {"side_effect": lambda df, symbol: df}),
                ("core.market.quality.drop_open_candle", {"side_effect": lambda df: df}),
                ("core.backtest.run.clean", {"side_effect": lambda df, symbol: df}),
                ("core.backtest.run.drop_open_candle", {"side_effect": lambda df: df}),
                ("core.backtest.run.load_universe", {"return_value": list(SYMBOLS)}),
                ("core.market.membership.ever_members", {"return_value": list(SYMBOLS)}),
                ("core.market.membership.membership_panel",
                 {"side_effect": lambda index, names, **_: pd.DataFrame(True, index=index, columns=names)}),
            ):
                stack.enter_context(mock.patch(target, **kwargs))
            stack.enter_context(mock.patch.object(research, "GRID", [dict(lookback=126, top_n=3, regime=False)]))
            text = research.research_report(start="2025-06-01", positions=3, records=records)
        return text, _comparable(records)

    def test_the_markets_really_differ_inside_the_holdout_only(self):
        a, b = _market("a"), _market("b")
        self.assertEqual(sorted(a), sorted(b))
        for symbol in a:
            before_a, before_b = a[symbol][a[symbol].index < HOLDOUT], b[symbol][b[symbol].index < HOLDOUT]
            pd.testing.assert_frame_equal(before_a, before_b)
        self.assertFalse(a[SHORT][a[SHORT].index >= HOLDOUT].empty)
        self.assertTrue(b[SHORT][b[SHORT].index >= HOLDOUT].empty)
        self.assertNotEqual(a[JUMPER]["close"].iloc[-1], b[JUMPER]["close"].iloc[-1])

    def test_only_holdout_rows_change_and_nothing_in_the_report_does(self):
        text_a, rec_a = self._run("a")
        text_b, rec_b = self._run("b")
        diff = [(x, y) for x, y in zip(text_a.splitlines(), text_b.splitlines()) if x != y]
        self.assertTrue(rec_a, "the report wrote no records")
        self.assertEqual(rec_a, rec_b, f"records changed with holdout rows; text diff: {diff[:6]}")
        self.assertEqual(text_a, text_b, f"report text changed with holdout rows: {diff[:6]}")


if __name__ == "__main__":
    unittest.main()
