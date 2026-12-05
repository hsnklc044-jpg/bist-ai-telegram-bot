"""S104 (a) (merkez kararı 03.12.2026; K-133 (4), K-119 (1)) and the second eye on b1ee9b5 (merkez, 03.12.2026,
items 7 and 8): D1 (audit B-009) beside the original universe.

D1 made research._universe judge stocks on candles before HOLDOUT_START only, for every caller. The original
universe (tradable_symbols without the cut, the path a3 and a4 were registered with) also reads holdout candles when
it chooses stocks. a4: B-009 is a code bug and K-119 (1) Ç3 says the corrected code's result is the verdict, so a4's
official verdict comes from the D1 universe and the original one is an information row labelled as containing
look-ahead, with no verdict. a3: no owner word yet (18.12 package), so no official a3 verdict comes out: both rows are
shown, labelled, with a verdict that says it awaits the owner's decision. The /performans reference
(data/view_expectations.csv, core.backtest.expectations) keeps its official rows ("pit", original universe) and gets
D1 rows ("pit-d1") beside them; /performans shows both, labelled, and its drift check (K-30, K-93 (2)) still uses the
official one. The research report itself keeps the D1 universe (B-009 fixes it).

Synthetic candles only (as in the D1 test: one stock with 250 + 60 candles, one whose only jump is in the holdout,
eight clean ones): no network, no real data, no measurement; a4 is run with a date after its gate on synthetic data only.
"""

from __future__ import annotations

import contextlib
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from core.backtest import a4, expectations, phase3, research, run
from core.market.universe import BENCHMARK
from core.reports import forward
from core.signals_log import log_signal
from tests.helpers import make_ohlcv

HOLDOUT = run.HOLDOUT_START
SHORT = "KISA.IS"  # 250 candles before the holdout + 60 in it: only the original universe has it
JUMPER = "SICRAYAN.IS"  # one +35% jump, only in the holdout: only the D1 universe has it
STEADY = tuple(f"SABIT{i}.IS" for i in range(1, 9))  # clean: in either universe; more than the 5 best left out
SYMBOLS = [SHORT, JUMPER, *STEADY]
ORIGINAL = {SHORT, *STEADY}
D1 = {JUMPER, *STEADY}


def _candles(before: int, inside: int, jump_at: int | None = None, drift: float = 0.0005, seed: int = 0):
    index = pd.bdate_range(end=HOLDOUT - pd.Timedelta(days=1), periods=before).append(
        pd.bdate_range(start=HOLDOUT, periods=inside))
    rng = np.random.default_rng(seed)
    close = 100.0 * np.exp(np.cumsum(rng.normal(drift, 0.01, len(index))))
    if jump_at is not None:
        close[before + jump_at:] *= 1.35
    return pd.DataFrame({"open": close, "high": close * 1.01, "low": close * 0.99, "close": close,
                         "volume": 1_000_000.0}, index=index)


FRAMES = {
    SHORT: _candles(250, 60, seed=1),
    JUMPER: _candles(320, 60, jump_at=20, seed=2),
    **{symbol: _candles(400, 60, seed=10 + i) for i, symbol in enumerate(STEADY)},
    BENCHMARK: _candles(400, 60, drift=0.0003, seed=5),
}


class _Market(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        for target, kwargs in (
            ("core.market.store.read", {"side_effect": lambda symbol, *a, **k: FRAMES[symbol].copy()}),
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
        self.bench = run.load_frames([BENCHMARK])[BENCHMARK]

    def spy(self, module, name: str) -> list[set]:
        """Record the stocks each call of module.name gets (its first argument), then call the real one."""

        seen: list[set] = []
        real = getattr(module, name)

        def wrapper(*args, **kwargs):
            frames = args[1] if name == "evaluate" and module is a4 else args[0]
            seen.append({s for s, df in frames.items() if not df.empty})
            return real(*args, **kwargs)

        patcher = mock.patch.object(module, name, side_effect=wrapper)
        patcher.start()
        self.addCleanup(patcher.stop)
        return seen


class UniverseTest(_Market):
    def test_the_original_universe_is_still_there_and_d1_stays_the_default(self):
        original, skipped, _ = research._universe("pit", holdout_cut=False)
        self.assertEqual({s for s, df in original.items() if not df.empty}, ORIGINAL)
        self.assertIn(JUMPER, skipped)
        cut, skipped, _ = research._universe("pit")
        self.assertEqual({s for s, df in cut.items() if not df.empty}, D1)
        self.assertIn(SHORT, skipped)


class A3Test(_Market):
    """Second eye on b1ee9b5 (merkez, 03.12.2026), item 8: a3's original path leaks (its choice of stocks reads
    holdout candles, B-009) and the owner has not yet said whether the corrected universe is a3's verdict (18.12
    package). Until then no official a3 verdict comes out: both rows are shown, labelled, and the verdict says it
    awaits the owner's decision."""

    def test_h1_shows_both_rows_labelled_and_no_official_verdict(self):
        seen = self.spy(phase3, "evaluate")
        text, rows = phase3.judge_h1(self.bench)
        self.assertEqual(seen, [D1, ORIGINAL])
        self.assertEqual([r["strategy"] for r in rows],
                         [phase3.NAME + phase3.D1_SUFFIX, phase3.NAME + phase3.ORIGINAL_SUFFIX])
        self.assertEqual({r["universe"] for r in rows}, {"a3"})
        self.assertEqual([r["verdict"] for r in rows], [phase3.PENDING_VERDICT] * 2)
        self.assertIn("18.12", phase3.PENDING_VERDICT)
        self.assertIn("ileriye bakış içerir", phase3.ORIGINAL_SUFFIX)
        d1, original = text.split(phase3.NAME + phase3.ORIGINAL_SUFFIX)
        self.assertIn(phase3.NAME + phase3.D1_SUFFIX, d1)
        self.assertEqual(text.count("KARAR:"), 1)
        self.assertIn("KARAR: " + phase3.PENDING_VERDICT, d1)
        self.assertNotIn("KARAR: kabul", text)
        self.assertNotIn("KARAR: red", text)
        self.assertIn("ileriye bakış içerir", original)
        self.assertNotIn("KARAR:", original)


class A4Test(_Market):
    """Second eye on b1ee9b5 (merkez, 03.12.2026), item 7, and K-119 (1) Ç3 ("Ç3'te düzeltilmiş kod hüküm sayılır"):
    B-009 is a code bug, so a4's official verdict comes from the D1-corrected universe; the original universe is an
    information row, labelled as containing look-ahead, with no verdict."""

    def test_after_its_gate_official_on_the_d1_universe_and_the_original_as_an_information_row(self):
        seen = self.spy(a4, "evaluate")
        rows: list[dict] = []
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(a4, "store_digest", return_value="d" * 64):
            # the official scan: the first a4 run in the registered history.csv (merkez, 06.12.2026; a run without
            # one is a labelled re-measurement and prints no KARAR line)
            text = a4.run(a4.OPEN_DATE, rows, history=Path(tmp) / "history.csv")
        self.assertEqual(seen, [D1, ORIGINAL, D1, ORIGINAL])  # H4, then H5
        self.assertEqual([r["strategy"] for r in rows],
                         [a4.H4.name, a4.H4.name + a4.ORIGINAL_SUFFIX, a4.H5.name, a4.H5.name + a4.ORIGINAL_SUFFIX])
        self.assertEqual([r["verdict"] for r in rows[1::2]], [a4.INFO_VERDICT] * 2)
        self.assertNotIn(a4.INFO_VERDICT, [r["verdict"] for r in rows[::2]])
        self.assertIn("ileriye bakış içerir", a4.ORIGINAL_SUFFIX)
        self.assertEqual(text.count("KARAR:"), 2)  # the two official verdicts, both from the D1 universe
        self.assertEqual(text.count(a4.ORIGINAL_SUFFIX), 2)
        h4_info = text.split(a4.H4.name + a4.ORIGINAL_SUFFIX)[1].split(a4.H5.name)[0]
        h5_info = text.split(a4.H5.name + a4.ORIGINAL_SUFFIX)[1]
        for block in (h4_info, h5_info):
            self.assertNotIn("KARAR:", block)
            self.assertIn("ileriye bakış içerir", block)

    def test_before_its_gate_nothing_is_loaded(self):
        with mock.patch.object(a4, "_universe") as universe:
            a4.run(date(2027, 4, 26), [])
        universe.assert_not_called()


class ExpectationsTest(_Market):
    def test_the_reference_file_has_official_and_d1_rows_and_load_reads_the_official_ones(self):
        seen = self.spy(expectations, "expectations")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "view_expectations.csv"
            expectations.main(["--out", str(path), "--start", "2025-08-01"])
            self.assertEqual(seen, [ORIGINAL, D1])
            official = expectations.load(path)
            extra = expectations.load(path, universe=expectations.CORRECTED)
            text = path.read_text(encoding="utf-8")
        self.assertTrue(official)
        self.assertEqual(set(official), set(extra))
        self.assertEqual({r["universe"] for r in official.values()}, {expectations.OFFICIAL})
        self.assertEqual({r["universe"] for r in extra.values()}, {expectations.CORRECTED})
        self.assertEqual((expectations.OFFICIAL, expectations.CORRECTED), ("pit", "pit-d1"))
        self.assertEqual(text.count(",pit,"), len(official))
        self.assertEqual(text.count(",pit-d1,"), len(extra))

    def test_a_file_with_official_rows_only_loads_as_before(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "exp.csv"
            path.write_text("view,horizon,mean,hit_rate,days,records,period_start,period_end,universe,generated\n"
                            "Pozitif,5,0.001,0.5,700,9000,2023-08-01,2026-10-16,pit,2026-10-27\n", encoding="utf-8")
            self.assertEqual(list(expectations.load(path)), [("Pozitif", 5)])
            self.assertEqual(expectations.load(path, universe=expectations.CORRECTED), {})


class PerformansTest(unittest.TestCase):
    def test_both_reference_rows_are_shown_and_labelled(self):
        frames = {BENCHMARK: make_ohlcv(rows=300, seed=99), "AAA.IS": make_ohlcv(rows=300, seed=1)}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            log = root / "signal_log.csv"
            index = frames["AAA.IS"].index
            for i in (200, 210):
                log_signal("daily", "AAA.IS", 80, "Güçlü pozitif", index[i].date(), path=log)
            ref = root / "exp.csv"
            ref.write_text(
                "view,horizon,mean,hit_rate,days,records,period_start,period_end,universe,generated\n"
                "Güçlü pozitif,5,0.012300,0.5500,700,9000,2023-08-01,2026-10-16,pit,2026-12-19\n"
                "Güçlü pozitif,5,0.010100,0.5400,700,8900,2023-08-01,2026-10-16,pit-d1,2026-12-19\n",
                encoding="utf-8")
            text = forward.forward_report(log, root / "equity.csv", bars=lambda s: frames.get(s, pd.DataFrame()),
                                          expectations_path=ref)
        line = next(x for x in text.splitlines() if "Güçlü pozitif" in x and "kayıt" in x)
        self.assertIn("geçmiş +%1,2, isabet %55 · D1 evreni +%1,0, isabet %54", line)
        self.assertIn("\"geçmiş\": özgün evren (resmî referans); \"D1 evreni\": holdout öncesi mumlarla seçilen "
                      "hisseler (ek satır, K-133 (4))", text)


if __name__ == "__main__":
    unittest.main()
