"""S105 (merkez kararı 2 (a), 03.12.2026): a forward result that is not finite (NaN or ±inf: an entry open of 0, a
missing close) is a calculation defect. summarize() then computes no mean, interval or hit rate, and the S4 summary
(/performans technical views, the Friday line, the K-93 first decision with its message and RESEARCH_LOG draft) writes
"ölçülemedi (n satır sonlu değil)" and lists the rows. On finite rows every output is byte for byte what it was:
the functions as they were at a1ef159 (copied below) give the same bytes. Synthetic data only."""

from __future__ import annotations

import json
import math
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from core.market.universe import BENCHMARK
from core.reports import forward
from core.reports import s4_decision as s4
from core.reports.forward import MIN_DAYS, MIN_PERIODS, T95, VIEW_ORDER, ViewStats
from core.signals_log import log_signal
from tests.helpers import make_ohlcv

WARN = chr(0x26A0) + chr(0xFE0F)  # the warning sign of forward._drift's text


# --- the functions as they were at a1ef159 (verbatim), for the finite-data comparison ------------------------------


def _summarize_before(rows):
    if rows.empty:
        return None

    horizon = int(rows["horizon"].iloc[0]) if "horizon" in rows else 1
    daily = rows.groupby("day")["excess"].mean().sort_index()
    n = len(daily)
    mean = float(daily.mean())
    apart = daily.iloc[::-1].iloc[::horizon]
    k = len(apart)
    if k > 1:
        t = T95[k - 2] if k - 1 <= len(T95) else 1.96
        half = t * float(apart.std(ddof=1)) / math.sqrt(k)
    else:
        half = float("nan")

    return ViewStats(
        view=str(rows["view"].iloc[0]),
        records=len(rows),
        days=n,
        mean=mean,
        low=mean - half,
        high=mean + half,
        hit_rate=float((rows["excess"] > 0).mean()),
        periods=k,
    )


def _verdict_before(stats):
    if stats.days < MIN_DAYS:
        return f"henüz karar yok ({stats.days}/{MIN_DAYS} gün)"
    if not stats.mature:
        return f"henüz karar yok ({stats.periods}/{MIN_PERIODS} bağımsız dönem)"
    if stats.low > 0:
        return "XU100'ü anlamlı şekilde geçiyor"
    if stats.high < 0:
        return "XU100'ün anlamlı şekilde gerisinde"
    return "XU100'den farkı anlamlı değil"


def _drift_before(stats, ref):
    if ref is None or not stats.mature:
        return ""
    if stats.low <= ref["mean"] <= stats.high:
        return " → geçmişle uyumlu"
    return f" → {WARN} geçmişten anlamlı sapma (nedeni RESEARCH_LOG'a yazılır)"


def _research_log_draft_before(day, decision):
    _p = s4._p
    results = "\n".join(
        f"  - {v['view']}: {_p(v['mean'])} [{_p(v['low'])}, {_p(v['high'])}], {v['days']} gün, "
        f"{v['periods']} bağımsız dönem, isabet %{v['hit_rate'] * 100:.0f} → {v['verdict']}"
        for v in decision["views"])
    drift = "\n".join(
        f"  - {v['view']}: geçmiş {_p(v['reference'])} → {v['drift'] or 'referans yok'}"
        + "".join(f"\n    - neden? {r}" for r in v["reasons"])
        for v in decision["views"])
    passing = s4.s5_passing(decision)
    s5 = ", ".join(f"{v['view']} ({_p(v['low99_after_cost'])})" for v in passing) or "geçen görünüm yok"
    def dmy(text: str) -> str:
        return f"{date.fromisoformat(str(text)[:10]):%d.%m.%Y}"

    return s4.TEMPLATE.format(date=f"{day:%d.%m.%Y}", first_day=dmy(decision["first_day"]),
                              last_day=dmy(decision["last_day"]),
                              min_days=MIN_DAYS, min_periods=MIN_PERIODS, results=results, drift=drift, s5=s5,
                              trials=s4.TRIALS, file=f"{day:%Y-%m-%d}_canli_ilk_karar.md")


def _decision_text_before(day, decision):
    _p = s4._p
    lines = [f"{chr(0x1F4CF)} S4 canlı ölçüm: ilk karar ({day:%d.%m.%Y}, K-93, 5 seans, maliyet öncesi)"]
    lines += [f"• {v['view']}: {_p(v['mean'])} [{_p(v['low'])}, {_p(v['high'])}] → {v['verdict']}"
              for v in decision["views"]]
    lines.append("Karar bir kez yazıldı (logs/s4_ilk_karar.json); RESEARCH_LOG taslağı hazır. "
                 "Ölçümdür, yatırım önerisi değildir.")
    return "\n".join(lines)


# --- synthetic records ------------------------------------------------------------------------------------------

DAYS = [d.date() for d in pd.bdate_range("2026-11-02", periods=46)]  # 46 days: 10 independent 5-session periods
REFERENCE = {(v, h): {"mean": 0.0, "hit_rate": 0.5} for v in VIEW_ORDER for h in (5, 20, 60)}


def _scored(bad=None, horizon=5, seed=20261205):
    """Five views x three stocks a day, seeded results; the first view is clearly above XU100, so the drift and S5
    paths run too. `bad` = (view index, day index, value) is put on BBB's row."""

    rng = np.random.default_rng(seed)
    rows = [{"source": "daily", "view": view, "day": day, "horizon": horizon, "symbol": symbol,
             "excess": float(rng.normal(0.015 if k == 0 else 0.002 * (k - 2), 0.01))}
            for k, view in enumerate(VIEW_ORDER) for day in DAYS for symbol in ("AAA.IS", "BBB.IS", "CCC.IS")]
    frame = pd.DataFrame(rows)
    if bad is not None:
        k, i, value = bad
        at = (frame["view"] == VIEW_ORDER[k]) & (frame["day"] == DAYS[i]) & (frame["symbol"] == "BBB.IS")
        frame.loc[at, "excess"] = value
    return frame


def _reasons(rows, ref):
    return [f"sentetik neden ({len(rows)} kayıt)"]


def _evening(frame, tmp: Path, day=date(2027, 1, 6)):
    paths = dict(decision=tmp / "s4_ilk_karar.json", drafts=tmp / "taslak", notice=tmp / "s5_bildirim.json")
    messages = s4.check(day, frame, REFERENCE, reasons=_reasons, **paths)
    drafts = sorted(paths["drafts"].glob("*.md"))
    return {"messages": messages,
            "decision": paths["decision"].read_bytes() if paths["decision"].exists() else b"",
            "draft": drafts[0].read_bytes() if drafts else b"",
            "notice": paths["notice"].read_bytes() if paths["notice"].exists() else b""}


def _technical_block(text: str) -> list[str]:
    lines = text.splitlines()
    start = next(i for i, x in enumerate(lines) if x.startswith("Teknik görünüm"))
    end = lines.index("", start)
    return lines[start:end]


# --- the defect: no number from a row that is not finite --------------------------------------------------------


class SummarizeTest(unittest.TestCase):
    def check(self, bad, text):
        rows = pd.DataFrame({"view": "Pozitif", "horizon": 5,
                             "day": [date(2026, 11, 2), date(2026, 11, 2), date(2026, 11, 3), date(2026, 11, 3)],
                             "symbol": ["AAA.IS", "ZZZ.IS", "AAA.IS", "BBB.IS"],
                             "excess": [0.01, bad, -0.02, 0.03]})
        stats = forward.summarize(rows)
        self.assertTrue(math.isnan(stats.mean), f"a mean was computed: {stats.mean}")
        for value in (stats.low, stats.high, stats.hit_rate):
            self.assertTrue(math.isnan(value), value)
        self.assertEqual((stats.records, stats.days, stats.periods), (4, 2, 1))
        self.assertEqual(stats.not_finite, (f"02.11.2026 ZZZ: {text}",))
        self.assertEqual(forward._verdict(stats), "ölçülemedi (1 satır sonlu değil)")

    def test_inf_from_an_entry_open_of_zero(self):
        self.check(math.inf, "inf")

    def test_minus_inf(self):
        self.check(-math.inf, "-inf")

    def test_nan_from_a_missing_close(self):
        # before: the day's mean skipped the NaN row, so a mean came out of three rows of four without a word
        self.check(math.nan, "nan")


class PerformansTest(unittest.TestCase):
    def test_a_zero_entry_open_is_olculemedi_with_the_row_listed(self):
        frames = {BENCHMARK: make_ohlcv(rows=300, seed=99), "AAA.IS": make_ohlcv(rows=300, seed=1),
                  "ZZZ.IS": make_ohlcv(rows=300, seed=2)}
        index = frames["ZZZ.IS"].index
        frames["ZZZ.IS"].loc[index[201], "open"] = 0.0  # the entry session after the record

        def bars(symbol):
            return frames.get(symbol, pd.DataFrame())

        with tempfile.TemporaryDirectory() as tmp:
            log, equity = Path(tmp) / "signal_log.csv", Path(tmp) / "equity_log.csv"
            for symbol in ("AAA.IS", "ZZZ.IS"):
                log_signal("daily", symbol, 80, "Güçlü pozitif", index[200].date(), path=log)
            with np.errstate(divide="ignore", invalid="ignore"):
                text = forward.forward_report(log, equity, bars=bars)
                weekly = forward.weekly_line(log, equity, bars=bars)

        block = _technical_block(text)
        lines = [x for x in block if x.startswith("  Güçlü pozitif")]
        self.assertEqual(lines, ["  Güçlü pozitif  ölçülemedi (1 satır sonlu değil) | 2 kayıt, 1 gün"] * 3)
        self.assertEqual(block.count(f"      sonlu değil: {index[200]:%d.%m.%Y} ZZZ: inf"), 3)  # 5, 20, 60 sessions
        self.assertFalse([x for x in block if "%inf" in x or "%nan" in x], block)
        self.assertIn("Güçlü pozitif ölçülemedi (1 satır sonlu değil)", weekly)
        self.assertNotIn("%inf", weekly)


class FirstDecisionTest(unittest.TestCase):
    def test_the_view_is_olculemedi_and_its_row_listed(self):
        d = s4.first_decision(_scored(bad=(0, 10, math.inf)), REFERENCE, _reasons)
        self.assertIsNotNone(d)  # every view still has its 46 days: the K-93 evening is the same
        first = d["views"][0]
        self.assertEqual(first["verdict"], "ölçülemedi (1 satır sonlu değil)")
        self.assertEqual(first["not_finite"], [f"{DAYS[10]:%d.%m.%Y} BBB: inf"])
        for key in ("mean", "low", "high", "hit_rate", "low99_after_cost"):
            self.assertTrue(math.isnan(first[key]), key)
        self.assertEqual((first["drift"], first["reasons"]), ("", []))  # no drift from a number never computed
        self.assertNotIn(VIEW_ORDER[0], [v["view"] for v in s4.s5_passing(d)])
        clean = s4.first_decision(_scored(), REFERENCE, _reasons)
        self.assertEqual(d["views"][1:], clean["views"][1:])  # the other four views are untouched

    def test_message_file_and_draft_name_the_row(self):
        row = f"{DAYS[10]:%d.%m.%Y} BBB: nan"
        with tempfile.TemporaryDirectory() as tmp:
            out = _evening(_scored(bad=(0, 10, math.nan)), Path(tmp))
        message, draft = out["messages"][0], out["draft"].decode("utf-8")
        self.assertIn(f"• {VIEW_ORDER[0]}: — [—, —] → ölçülemedi (1 satır sonlu değil)\n  sonlu değil: {row}\n",
                      message)
        self.assertEqual(json.loads(out["decision"])["views"][0]["not_finite"], [row])
        self.assertIn(f"  - {VIEW_ORDER[0]}: ölçülemedi (1 satır sonlu değil), 46 gün, 10 bağımsız dönem\n"
                      f"    - sonlu değil: {row}\n", draft)
        self.assertIn(f"  - {VIEW_ORDER[0]}: geçmiş +%0,00 → ölçülemedi\n", draft)
        self.assertNotIn("%nan", message + draft)
        self.assertNotIn("referans yok", draft)


# --- finite rows: the same bytes as before ----------------------------------------------------------------------


class FiniteUnchangedTest(unittest.TestCase):
    def assertSameStats(self, new, old):
        if old is None:
            self.assertIsNone(new)
            return
        for name in ("view", "records", "days", "mean", "low", "high", "hit_rate", "periods"):
            a, b = getattr(new, name), getattr(old, name)
            both_nan = isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b)
            self.assertTrue(a == b or both_nan, f"{name}: {a!r} != {b!r}")
        self.assertEqual(getattr(new, "not_finite", ()), ())

    def test_summarize_verdict_and_drift(self):
        rng = np.random.default_rng(5)
        empty = pd.DataFrame(columns=["view", "day", "excess"])
        self.assertSameStats(forward.summarize(empty), _summarize_before(empty))
        for trial in range(80):
            n_days, per_day = int(rng.integers(1, 90)), int(rng.integers(1, 5))
            frame = pd.DataFrame({"view": "Nötr", "day": np.repeat(np.arange(n_days), per_day),
                                  "excess": rng.normal(rng.normal(0, 0.01), 0.02, n_days * per_day)})
            if trial % 4:
                frame["horizon"] = int(rng.choice([1, 5, 20, 60]))
            new, old = forward.summarize(frame), _summarize_before(frame)
            self.assertSameStats(new, old)
            self.assertEqual(forward._verdict(new), _verdict_before(old))
            for ref in (None, {"mean": 0.0}, {"mean": 0.05}, {"mean": -0.05}):
                self.assertEqual(forward._drift(new, ref), _drift_before(old, ref))

    def test_performans_friday_line_and_k93_evening_byte_for_byte(self):
        scored = pd.concat([_scored(horizon=h, seed=s) for h, s in ((5, 1), (20, 2), (60, 3))], ignore_index=True)
        frames = {s: make_ohlcv(rows=300, seed=i) for i, s in enumerate((BENCHMARK, "AAA.IS", "BBB.IS", "CCC.IS"))}

        def run():
            with tempfile.TemporaryDirectory() as tmp:
                tmp = Path(tmp)
                ref = tmp / "exp.csv"
                ref.write_text("view,horizon,mean,hit_rate,days,records,period_start,period_end,universe,generated\n"
                               + "".join(f"{v},{h},0.001,0.5200,700,9000,2023-08-01,2026-10-16,pit,2026-10-27\n"
                                         for v in VIEW_ORDER for h in (5, 20)), encoding="utf-8")
                with mock.patch.object(forward, "score_log", return_value=scored), \
                        mock.patch.object(forward, "_drift_reasons", side_effect=lambda rows, r, b: ["neden"]):
                    text = forward.forward_report(tmp / "log.csv", tmp / "eq.csv", bars=frames.get,
                                                  expectations_path=ref)
                    weekly = forward.weekly_line(tmp / "log.csv", tmp / "eq.csv", bars=frames.get)
                return {"report": text, "weekly": weekly, **_evening(scored[scored["horizon"] == 5], tmp)}

        new = run()
        with mock.patch.multiple(forward, summarize=_summarize_before, _verdict=_verdict_before,
                                 _drift=_drift_before), \
                mock.patch.multiple(s4, summarize=_summarize_before, _verdict=_verdict_before, _drift=_drift_before,
                                    research_log_draft=_research_log_draft_before,
                                    _decision_text=_decision_text_before):
            old = run()
        self.assertEqual(len(new["messages"]), 2)  # the first decision and the S5 notice
        self.assertIn("geçmişten anlamlı sapma", new["report"])
        for key in new:
            self.assertEqual(new[key], old[key], key)


if __name__ == "__main__":
    unittest.main()
