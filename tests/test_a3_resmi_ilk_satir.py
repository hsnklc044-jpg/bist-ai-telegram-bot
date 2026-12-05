"""merkez (06.12.2026, K-118), rule (a) for a3, per hypothesis, in the registered history.csv; the earlier premise "H1
official = the first run after madde 8" is withdrawn.

1. The first verdict row of each hypothesis is official. In the registered history (origin/research-results 068f0b8)
   that is H1's 27.10.2026 09:56 row and H2's and H3's 27.10.2026 13:30 rows (RESEARCH_LOG:366, 382: H1 red on
   27.10.2026). PENDING_VERDICT rows and information rows are not verdict rows (phase3.official_rows).
2. Every later a3 run re-measures those hypotheses, the first run after the owner's madde 8 answer included: its rows
   carry SEEN_PERIOD, and its report prints the REMEASURE line ("Yeniden ölçüm (bilgi, hüküm değil): kapılar geçerdi"
   or "... geçmezdi") in place of "KARAR:" for them. Figures and verdict cells are as computed. A hypothesis with no
   verdict row yet keeps today's text. A run without --records cannot be proven official: every hypothesis is labelled.
3. history.compare(), for a3 and a4 alike: a labelled row beside an unlabelled one says "yeniden ölçüm; resmî sonuç:
   <verdict>", the verdict of the hypothesis's official row (its first verdict row), not of the previous row: in a3
   eight unlabelled runs lie between 27.10 and 14.11. A labelled row after a labelled one says the same, never
   "karar değişti", and when the two results differ also "(önceki yeniden ölçüm: X -> Y, bilgi)": neither is an
   official verdict (merkez, 06.12.2026, compare gap). The research universes compare as before.

The registered history here is synthetic and shaped like the real one: FIELDS_V1 header, the real a3 names and run
dates, synthetic figures. Synthetic candles only (the S104 two-universe market; the cash series is mocked): no
network, no real data."""

from __future__ import annotations

import contextlib
import csv
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from core.backtest import history, phase3, research
from tests.test_s104_d1_iki_evren import _Market

SEEN = "bilgi (görülmüş dönem)"
RUN = "2026-12-19 07:17"  # the first Saturday run after the 18.12 package
STRICT = f" [nakit {chr(0x2212)}3 puan]"  # as phase3.index_records names the strict-cash row
NAMES = [phase3.NAME, phase3.H2.name, phase3.H2.name + STRICT, phase3.H3.name, phase3.H3.name + STRICT]
H1_ONLY, FULL = "2026-10-27 09:56", ["2026-10-27 13:30", "2026-10-28 09:25", "2026-10-28 09:50", "2026-10-28 12:59",
                                     "2026-10-31 13:23", "2026-11-07 14:01", "2026-11-14 14:26"]
PASS = "  Yeniden ölçüm (bilgi, hüküm değil): kapılar geçerdi"
FAIL = "  Yeniden ölçüm (bilgi, hüküm değil): kapılar geçmezdi"
ARROW = chr(0x2192)  # as compare() writes a change


def _registered(path: Path, last: str = "anlamlı değil") -> None:
    """A registered history.csv shaped like the real one: research rows from 26.10, H1 alone on 27.10 09:56, then
    five a3 rows (H1, H2, its strict row, H3, its strict row) in each of seven runs up to 14.11; every a3 verdict
    "anlamlı değil", the 14.11 ones `last`."""

    rows = []
    for run_date in ["2026-10-26 15:28", "2026-10-27 00:10", H1_ONLY, *FULL]:
        rows += [{"run_date": run_date, "universe": universe, "strategy": "Trend kuralı", "cagr": "0.200000",
                  "verdict": "anlamlı değil"} for universe in ("pit", "today")]
        names = NAMES[:1] if run_date == H1_ONLY else NAMES if run_date in FULL else []
        rows += [{"run_date": run_date, "universe": "a3", "period_start": "2023-08-01", "period_end": "2026-10-30",
                  "strategy": name, "cagr": "0.050000", "verdict": last if run_date == FULL[-1] else "anlamlı değil"}
                 for name in names]
    with open(path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, history.FIELDS_V1, lineterminator="\n", restval="")
        writer.writeheader()
        writer.writerows(rows)


def _rows(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _main(path: Path | None) -> str:
    out = io.StringIO()
    argv = [] if path is None else ["--records", str(path), "--run-date", RUN]
    with mock.patch.object(phase3, "store_digest", return_value="d" * 64), \
            mock.patch("core.backtest.cash.load_rate_series", return_value=None), \
            contextlib.redirect_stdout(out):
        phase3.main(argv)
    return out.getvalue()


class _Phase3(_Market):
    def h1_passes(self) -> bool:
        frames, _, eligible = research._universe("pit")  # judge_h1's D1 universe, whose block has the KARAR line
        return all(phase3.evaluate(frames, self.bench, eligible)["gates"].values())

    def as_remeasure(self, official: str) -> str:
        """A run's text as a labelled run prints it: each KARAR line replaced by whether its gates would pass."""

        lines = []
        for line in official.split("\n"):
            if line == "  KARAR: " + phase3.PENDING_VERDICT:
                line = PASS if self.h1_passes() else FAIL
            elif line.startswith("  KARAR: "):
                line = PASS if line.startswith("  KARAR: kabul") else FAIL
            lines.append(line)
        return "\n".join(lines)


class OfficialRowsTest(unittest.TestCase):
    def test_the_first_verdict_row_of_each_hypothesis_is_official(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.csv"
            self.assertEqual(phase3.official_rows(path), {})  # no file yet
            _registered(path, last=history.SIGNIFICANT)
            found = phase3.official_rows(path)
        self.assertEqual({key: (row["run_date"], row["strategy"], row["verdict"]) for key, row in found.items()},
                         {"A3-H1": (H1_ONLY, phase3.NAME, "anlamlı değil"),
                          "A3-H2": (FULL[0], phase3.H2.name, "anlamlı değil"),
                          "A3-H3": (FULL[0], phase3.H3.name, "anlamlı değil")})

    def test_pending_and_information_rows_are_not_verdict_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.csv"
            rows = [{"universe": "a3", "strategy": phase3.NAME + suffix, "verdict": phase3.PENDING_VERDICT,
                     "label": SEEN} for suffix in (phase3.D1_SUFFIX, phase3.ORIGINAL_SUFFIX)]
            rows.append({"universe": "pit", "strategy": "Trend kuralı", "verdict": "anlamlı değil"})
            history.append_records(rows, path, run_date=RUN, code_version="t", data_digest="t")
            self.assertEqual(phase3.official_rows(path), {})


class LaterRunTest(_Phase3):
    def test_a_later_run_is_a_labelled_remeasurement_of_every_hypothesis(self):
        with tempfile.TemporaryDirectory() as tmp:
            official = _main(Path(tmp) / "new.csv")  # no a3 row yet: today's first run
            fresh = _rows(Path(tmp) / "new.csv")
            path = Path(tmp) / "history.csv"
            _registered(path)
            stored = path.read_bytes().split(b"\n", 1)[1]
            later = _main(path)
            after = path.read_bytes().split(b"\n", 1)[1]
            rows = _rows(path)[-6:]
        self.assertTrue(after.startswith(stored))  # the stored rows, byte for byte (only the header is widened)
        self.assertEqual([r["label"] for r in fresh], [SEEN] * 2 + [""] * 4)  # H1 pending; H2/H3 official
        self.assertEqual([r["label"] for r in rows], [SEEN] * 6)
        same = [k for k in history.FIELDS if k not in ("run_date", "label")]
        self.assertEqual([{k: r[k] for k in same} for r in rows], [{k: r[k] for k in same} for r in fresh])
        self.assertEqual(official.count("KARAR:"), 3)
        self.assertEqual(later, self.as_remeasure(official))
        self.assertNotIn("KARAR:", later)
        self.assertNotIn("holdout'a girer", later.lower())


class FirstRunTest(_Phase3):
    def test_a_hypothesis_without_a_verdict_row_keeps_todays_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            official = _main(Path(tmp) / "new.csv")
            path = Path(tmp) / "history.csv"
            pending = [{"universe": "a3", "strategy": phase3.NAME + suffix, "verdict": phase3.PENDING_VERDICT,
                        "label": SEEN} for suffix in (phase3.D1_SUFFIX, phase3.ORIGINAL_SUFFIX)]
            pending.append({"universe": "pit", "strategy": "Trend kuralı", "verdict": "anlamlı değil", "label": SEEN})
            history.append_records(pending, path, run_date="2026-12-12 07:17", code_version="t", data_digest="t")
            text = _main(path)
            rows = _rows(path)[3:]
        self.assertEqual(text, official)  # H1 only pending so far, H2/H3 with no row: as today
        self.assertEqual([r["label"] for r in rows], [SEEN] * 2 + [""] * 4)


class NoRecordsTest(_Phase3):
    def test_a_run_without_records_is_labelled_for_every_hypothesis(self):
        with tempfile.TemporaryDirectory() as tmp:
            official = _main(Path(tmp) / "new.csv")
        text = _main(None)
        self.assertEqual(text, self.as_remeasure(official))
        self.assertNotIn("KARAR:", text)


class ReportTest(_Phase3):
    def test_the_remeasure_line_follows_the_computed_gates(self):
        frames, _, eligible = research._universe("pit")
        h1 = phase3.evaluate(frames, self.bench, eligible)
        index = phase3.evaluate_index(phase3.H2, self.bench, None, None)
        for passed, line in ((True, PASS), (False, FAIL)):
            h1_case = {**h1, "gates": dict.fromkeys(h1["gates"], passed)}
            index_case = {**index, "gates": dict.fromkeys(index["gates"], passed),
                          "strict_gates": dict.fromkeys(index["strict_gates"], passed)}
            pairs = ((phase3.report(h1_case, pending=True), phase3.report(h1_case, pending=True, remeasure=True)),
                     (phase3.report(h1_case), phase3.report(h1_case, remeasure=True)),
                     (phase3.report_index(index_case), phase3.report_index(index_case, remeasure=True)))
            for official, remeasured in pairs:
                with self.subTest(passed=passed, block=official.split("\n")[1][:12]):
                    self.assertEqual(remeasured.split("\n"),
                                     [line if x.startswith("  KARAR: ") else x for x in official.split("\n")])
                    self.assertNotIn("KARAR:", remeasured)
                    self.assertNotIn("holdout'a girer", remeasured.lower())


class CompareTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "history.csv"

    def later(self, verdict: str, label: str = SEEN, run_date: str = RUN):
        rows = [{"universe": "a3", "period_start": "2023-08-01", "period_end": "2026-10-30", "strategy": name,
                 "cagr": 0.1, "verdict": verdict, "benchmark": history.PRICE_INDEX, "label": label}
                for name in NAMES[1:]]
        history.append_records(rows, self.path, run_date=run_date, code_version="t", data_digest="t")

    def line(self, name: str) -> str:
        return next(x for x in history.compare(self.path).splitlines() if x.startswith(f"  {name}: "))

    def test_the_official_row_is_quoted_not_the_previous_one(self):
        _registered(self.path, last=history.SIGNIFICANT)  # 27.10 (official) "anlamlı değil", 14.11 significant
        self.later("anlamlı değil")
        for name in NAMES[1:]:
            with self.subTest(name=name):
                self.assertEqual(self.line(name), f"  {name}: yıllık +10.0% (önceki +5.0%) yeniden ölçüm; resmî sonuç: "
                                                  "anlamlı değil | anlamlı değil; anlamlı yüksek 1/8 çalışmada")

    def test_two_labelled_rows_with_different_results_are_no_changed_decision(self):
        # merkez (06.12.2026, compare gap): neither row is an official verdict, so no "karar değişti"; the official
        # result stays, and the change between the two re-measurements is shown as information
        _registered(self.path)
        self.later("anlamlı değil")
        self.later(history.SIGNIFICANT, run_date="2026-12-26 07:17")
        for name in NAMES[1:]:
            with self.subTest(name=name):
                line = self.line(name)
                self.assertNotIn("karar değişti", line)
                self.assertEqual(line, f"  {name}: yıllık +10.0% (önceki +10.0%) yeniden ölçüm; resmî sonuç: anlamlı "
                                       f"değil (önceki yeniden ölçüm: anlamlı değil {ARROW} {history.SIGNIFICANT}, "
                                       f"bilgi) | {history.SIGNIFICANT}; anlamlı yüksek 1/9 çalışmada")

    def test_two_labelled_rows_with_equal_results_get_no_previous_part(self):
        _registered(self.path)
        self.later("anlamlı değil")
        self.later("anlamlı değil", run_date="2026-12-26 07:17")
        self.assertEqual(self.line(phase3.H2.name), f"  {phase3.H2.name}: yıllık +10.0% (önceki +10.0%) yeniden ölçüm; "
                                                    "resmî sonuç: anlamlı değil | anlamlı değil; anlamlı yüksek 0/9 "
                                                    "çalışmada")


if __name__ == "__main__":
    unittest.main()
