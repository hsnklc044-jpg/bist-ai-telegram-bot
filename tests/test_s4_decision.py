"""K-93 (1), (2), (4) and K-141: the live first decision, its RESEARCH_LOG draft and the S5 notice, on synthetic data."""

import json
import math
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from core.reports import s4_decision as s4
from core.reports.forward import VIEW_ORDER


def _days(n):
    start = date(2026, 10, 23)
    return [start + timedelta(days=i) for i in range(n)]


def scored(n_days=46, excess=None, views=VIEW_ORDER, horizon=5, vs_cash=None):
    """One record per view and day; `excess(view, i)` gives the result (default alternating ±1%).
    `vs_cash(view, i)`: the same record's return minus TL cash (K-141); no column when None."""

    excess = excess or (lambda view, i: 0.01 if i % 2 else -0.01)
    rows = [{"source": "daily", "view": v, "day": d, "horizon": horizon, "excess": excess(v, i), "symbol": "AAA",
             **({"vs_cash": vs_cash(v, i)} if vs_cash else {})}
            for i, d in enumerate(_days(n_days)) for v in views]
    return pd.DataFrame(rows)


def const(x):
    return lambda view, i: x


class FirstDecisionTest(unittest.TestCase):
    def test_no_decision_until_every_view_is_mature(self):
        self.assertIsNone(s4.first_decision(scored(45), {}))          # 45 days: 9 independent periods
        self.assertIsNone(s4.first_decision(scored(46, views=VIEW_ORDER[:4]), {}))  # one view missing

    def test_decision_uses_the_unchanged_forward_verdict(self):
        d = s4.first_decision(scored(46), {})
        self.assertIsNotNone(d)
        self.assertEqual(d["horizon"], 5)
        self.assertEqual(len(d["views"]), 5)
        for v in d["views"]:
            self.assertEqual(v["verdict"], "XU100'den farkı anlamlı değil")
            self.assertEqual(v["periods"], 10)
        self.assertEqual(d["rule"], "K-93 (1)")

    def test_secondary_horizons_do_not_decide(self):
        frame = pd.concat([scored(46, horizon=20)])
        self.assertIsNone(s4.first_decision(frame, {}))

    def test_drift_against_reference_is_written(self):
        ref = {(v, 5): {"mean": 0.20, "hit_rate": 0.5} for v in VIEW_ORDER}
        d = s4.first_decision(scored(46), ref, reasons=lambda rows, r: ["en etkili 3 hisse olmadan: sürüyor"])
        self.assertTrue(all("sapma" in v["drift"] for v in d["views"]))
        self.assertEqual(d["views"][0]["reasons"], ["en etkili 3 hisse olmadan: sürüyor"])


class S5ThresholdTest(unittest.TestCase):
    def test_t99_matches_scipy(self):
        try:
            from scipy import stats
        except ImportError:  # pragma: no cover
            self.skipTest("scipy yok")
        for df in range(1, 31):
            self.assertAlmostEqual(s4.T99[df - 1], stats.t.ppf(0.995, df), places=2)

    def test_hand_computed_threshold(self):
        d = s4.first_decision(scored(46, excess=lambda v, i: 0.02, vs_cash=const(0.01)), {})
        # constant +2%: sd 0, so low99 = 0.02 - 0.003 > 0 for every view (and +1% against cash, K-141)
        self.assertEqual([v["view"] for v in s4.s5_passing(d)], list(VIEW_ORDER))
        v = d["views"][0]
        self.assertAlmostEqual(v["low99_after_cost"], 0.02 - s4.ROUND_TRIP_COST)

    def test_cost_alone_blocks(self):
        d = s4.first_decision(scored(46, excess=lambda v, i: 0.002), {})  # +0.2% < 0.3% cost
        self.assertEqual(s4.s5_passing(d), [])

    def test_95_significant_is_not_enough(self):
        # alternate +3% / +0.5% on apart days: 95% low > 0 but 99% low after cost < 0
        def ex(v, i):
            return 0.03 if (i // 5) % 2 else 0.001
        d = s4.first_decision(scored(46, excess=ex), {})
        v = d["views"][0]
        self.assertEqual(v["verdict"], "XU100'ü anlamlı şekilde geçiyor")
        self.assertLess(v["low99_after_cost"], 0)
        self.assertEqual(s4.s5_passing(d), [])

    def test_cost_matches_trading_config(self):
        from core.config.trading import COMMISSION, SLIPPAGE

        self.assertAlmostEqual(s4.ROUND_TRIP_COST, 2 * (COMMISSION + SLIPPAGE))


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.paths = dict(decision=self.dir / "s4_ilk_karar.json", drafts=self.dir / "taslak",
                          notice=self.dir / "s5_bildirim.json")

    def run_check(self, frame, day=date(2027, 1, 6)):
        return s4.check(day, frame, {}, **self.paths)

    def test_nothing_before_maturity(self):
        self.assertEqual(self.run_check(scored(40)), [])
        self.assertFalse(self.paths["decision"].exists())
        self.assertFalse(self.paths["drafts"].exists())

    def test_first_decision_written_once_with_draft(self):
        msgs = self.run_check(scored(46))
        self.assertEqual(len(msgs), 1)
        self.assertIn("S4 canlı ölçüm: ilk karar", msgs[0])
        saved = json.loads(self.paths["decision"].read_text(encoding="utf-8"))
        self.assertEqual(saved["date"], "2027-01-06")
        draft = next(self.paths["drafts"].glob("*.md")).read_text(encoding="utf-8")
        self.assertIn("## 06.01.2027 – Canlı ölçüm ilk kararı (K-93)", draft)
        for field in ("Soru", "Veri", "Ölçüt", "Sonuç", "Backtest–canlı sapması", "Deneme sayısı"):
            self.assertIn(field, draft)
        # later evenings do not rewrite the decision, even when the data changed
        self.assertEqual(self.run_check(scored(60, excess=lambda v, i: 0.01 if i % 3 else -0.02),
                                        date(2027, 1, 20)), [])
        self.assertEqual(json.loads(self.paths["decision"].read_text(encoding="utf-8")), saved)

    def test_xu100_alone_sends_no_notice(self):
        """K-141: before 04.12.2026 this frame sent the S5 notice; without the cash condition it no longer does."""

        msgs = self.run_check(scored(46, excess=lambda v, i: 0.02, vs_cash=const(0.002)))
        self.assertEqual(len(msgs), 1)
        self.assertIn("S4 canlı ölçüm: ilk karar", msgs[0])
        self.assertFalse(self.paths["notice"].exists())

    def test_s5_notice_once_with_evidence_and_opens_nothing(self):
        before = sorted(p.name for p in self.dir.iterdir())
        msgs = self.run_check(scored(46, excess=lambda v, i: 0.02, vs_cash=const(0.01)))
        self.assertEqual(len(msgs), 2)
        notice = msgs[1]
        self.assertIn("Kural anlamlı çıktı", notice)
        self.assertIn("%99", notice)
        self.assertIn("maliyet", notice)
        self.assertIn("hiçbir şey açılmadı", notice)
        self.assertEqual(self.run_check(scored(47, excess=lambda v, i: 0.02, vs_cash=const(0.01)), date(2027, 1, 7)), [])
        self.assertEqual(json.loads(self.paths["notice"].read_text(encoding="utf-8"))["rule"], "K-93 (4) + K-141")
        written = sorted(p.name for p in self.dir.iterdir())
        self.assertEqual(sorted(set(written) - set(before)), ["s4_ilk_karar.json", "s5_bildirim.json", "taslak"])


class S5CashTest(unittest.TestCase):
    """K-141: a view reaches the S5 notice only if it also beats TL cash after cost (99% lower bound > 0)."""

    def test_beating_xu100_but_not_cash_sends_no_notice(self):
        d = s4.first_decision(scored(46, excess=const(0.02), vs_cash=const(0.002)), {})  # +0.2% < 0.3% cost
        self.assertTrue(all(v["low99_after_cost"] > 0 for v in d["views"]))  # (a) alone would pass
        self.assertAlmostEqual(d["views"][0]["low99_vs_cash_after_cost"], 0.002 - s4.ROUND_TRIP_COST)
        self.assertEqual(s4.s5_passing(d), [])

    def test_both_conditions_pass(self):
        d = s4.first_decision(scored(46, excess=const(0.02), vs_cash=const(0.01)), {})
        self.assertEqual([v["view"] for v in s4.s5_passing(d)], list(VIEW_ORDER))
        v = d["views"][0]
        self.assertAlmostEqual(v["mean_vs_cash"], 0.01)
        self.assertAlmostEqual(v["low99_vs_cash_after_cost"], 0.01 - s4.ROUND_TRIP_COST)

    def test_cash_not_measured_blocks_the_notice(self):
        for frame in (scored(46, excess=const(0.02)),  # no cash column at all
                      scored(46, excess=const(0.02), vs_cash=lambda v, i: 0.01 if i >= 40 else float("nan"))):
            d = s4.first_decision(frame, {})
            self.assertTrue(math.isnan(d["views"][0]["low99_vs_cash_after_cost"]))  # not mature: "ölçülemedi"
            self.assertEqual(s4.s5_passing(d), [])

    def test_cash_leaves_the_s4_verdict_alone(self):
        plain = s4.first_decision(scored(46, excess=const(0.02)), {})
        with_cash = s4.first_decision(scored(46, excess=const(0.02), vs_cash=const(-0.05)), {})
        for a, b in zip(plain["views"], with_cash["views"]):
            self.assertEqual((a["verdict"], a["mean"], a["low"], a["high"]), (b["verdict"], b["mean"], b["low"], b["high"]))

    def test_draft_and_notice_name_both_conditions(self):
        d = s4.first_decision(scored(46, excess=const(0.02), vs_cash=const(0.002)), {})
        draft = s4.research_log_draft(date(2027, 1, 6), d)
        self.assertIn("K-141", draft)
        self.assertIn("geçen görünüm yok", draft)
        self.assertIn("XU100'ü geçip nakdi geçemeyen", draft)
        notice = s4._notice_text(date(2027, 1, 6), s4.s5_passing(
            s4.first_decision(scored(46, excess=const(0.02), vs_cash=const(0.01)), {})))
        self.assertIn("TL nakde", notice)
        self.assertIn("K-141", notice)


class CashBarsTest(unittest.TestCase):
    """K-141 cash is scored by forward's own entry/exit rule: XU100 replaced by a cash level series."""

    def frames(self):
        idx = pd.DatetimeIndex(["2027-01-04", "2027-01-05", "2027-01-06", "2027-01-07", "2027-01-08",
                                "2027-01-11", "2027-01-12"])
        flat = pd.DataFrame({"open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0, "volume": 1}, index=idx)
        return {"XU100.IS": flat * 2, "AAA.IS": flat}

    def test_cash_level_grows_by_calendar_days(self):
        from core.backtest.cash import FixedRate
        from core.reports.forward import forward_excess

        frames = self.frames()
        bars = s4.cash_bars(frames.__getitem__, FixedRate(0.365))
        cash = bars("XU100.IS")
        self.assertIs(bars("AAA.IS"), frames["AAA.IS"])  # stocks untouched
        # record on 04.01: entry 05.01 open, exit (5 sessions) 11.01 close -> nights (05.01, 11.01] = 6 days
        own_minus_cash = forward_excess(frames["AAA.IS"], cash, date(2027, 1, 4), 5)
        self.assertAlmostEqual(own_minus_cash, -((1 + 0.001) ** 6 - 1))

    def test_no_cash_series_means_not_measured(self):
        from core.reports.forward import forward_excess

        frames = self.frames()
        cash = s4.cash_bars(frames.__getitem__, None)("XU100.IS")
        self.assertIsNone(forward_excess(frames["AAA.IS"], cash, date(2027, 1, 4), 5))

    def test_score_log_scores_against_cash_end_to_end(self):
        """The live path: the real score_log on a signal log, once against XU100 and once against cash."""
        from core.backtest.cash import FixedRate
        from core.reports.forward import score_log

        frames = self.frames()
        log = Path(tempfile.mkdtemp()) / "signal_log.csv"
        log.write_text("logged_at,source,symbol,score,view,data_date,price,details\n"
                       "2027-01-04 18:30,daily,AAA.IS,70,Pozitif,2027-01-04,100,\n", encoding="utf-8")
        plain = score_log(log, horizons=(5,), bars=frames.__getitem__)
        cash = score_log(log, horizons=(5,), bars=s4.cash_bars(frames.__getitem__, FixedRate(0.365)))
        joined = s4.with_cash(plain, cash)
        self.assertAlmostEqual(joined["excess"].iloc[0], 0.0)  # flat stock against flat XU100
        self.assertAlmostEqual(joined["vs_cash"].iloc[0], -((1 + 0.001) ** 6 - 1))

    def test_with_cash_joins_on_the_record(self):
        frame = scored(46, excess=const(0.02))
        cash = frame.assign(excess=0.005)
        joined = s4.with_cash(frame, cash.iloc[5:])
        self.assertEqual(len(joined), len(frame))
        self.assertTrue(joined["vs_cash"].iloc[:5].isna().all())
        self.assertTrue((joined["vs_cash"].iloc[5:] == 0.005).all())
        self.assertTrue(s4.with_cash(frame, frame.iloc[:0])["vs_cash"].isna().all())


if __name__ == "__main__":
    unittest.main()
