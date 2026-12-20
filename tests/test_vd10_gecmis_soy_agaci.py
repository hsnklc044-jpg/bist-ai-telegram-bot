"""VD #10 (docs/VERI_DENETIMI_1911.md #10, D-4 veri soy ağacı; 18.12 G0 kapısı): every row of the research history
(history.csv) says which code and which data it was measured with.

- `code_version`: core.__version__ plus the commit `core` was imported from, as provenance.code_version() reads it
  (12 characters) and "-kirli" when that checkout has uncommitted changes: "0.99.178+abc123def456", on this PC as on
  GitHub Actions (S93 (2): the version alone named no commit locally). GITHUB_SHA only stands in without git;
- `data_digest`: K-133 (2)'s data digest (S93 (3)): the raw daily price store, every stock as stored, candles before
  HOLDOUT_START, as `provenance daily` / `show` print it (snap_daily: 56016f…); research.store_digest, the same for
  research, phase3 and a4.

The two columns go at the end of FIELDS. An existing file with the old 14-column header gets only its header line
widened; its rows stay byte for byte (pandas reads their two new cells as NaN, csv.DictReader as None) and
compare() keeps working. Any other header is refused with ValueError and the file is not touched.
Synthetic data only: no network, no real prices, no measurement.
"""

from __future__ import annotations

import contextlib
import csv
import io
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

import core
from core.analytics import provenance
from core.backtest import a4, history, phase3, research
from core.market.universe import BENCHMARK

OLD_FIELDS = ("run_date", "universe", "period_start", "period_end", "strategy", "cagr", "max_drawdown",
              "sharpe", "trades", "excess", "excess_low", "excess_high", "level", "verdict")
VD10_FIELDS = (*OLD_FIELDS, "code_version", "data_digest")  # the two go at the end; the old order stays
NEW_FIELDS = (*VD10_FIELDS, "benchmark",  # S93 (5): the index the excess was measured against, at the end too
              "index_digest", "data_options",  # S93 second eye (03.12.2026): after it, at the end
              "label",  # merkez (05.12.2026): "bilgi (görülmüş dönem)", at the end
              "wf_params")  # DUZELTME_ESLEME_2012 item 6: the parameters walk-forward chose, at the end
# an old file exactly as the 14-column writer left it: "\n", 6 decimals, empty cells, a quoted comma, Turkish letters
OLD_FILE = (
    ",".join(OLD_FIELDS) + "\n"
    "2026-10-24 07:20,pit,2023-08-01,2026-10-23,Trend kuralı,0.300000,-0.300000,0.500000,10,0.010000,-0.100000,"
    "0.200000,0.990000,anlamlı değil\n"
    '2026-10-24 07:20,pit,2023-08-01,2026-10-23,"Momentum 6 ay, en iyi 10",0.250000,-0.350000,0.450000,42,'
    "0.020000,-0.050000,0.090000,0.990000,anlamlı değil\n"
    "2026-10-24 07:20,pit,2023-08-01,2026-10-23,XU100 al-tut,0.140000,-0.250000,0.400000,0,,,,,\n"
).encode("utf-8")
SHA = "abc123def4567890abc123def4567890abc12345"
DIGEST = "d" * 64
RUN = "2026-12-02 15:00"


def _code(commit: str = SHA, clean: bool | None = True):
    """provenance.code_version() as a checkout at `commit` would answer (the real one reads this worktree's git)."""

    return mock.patch("core.analytics.provenance.code_version",
                      return_value=provenance.Code(core.__version__, commit, clean, "core", ""))


def _record(strategy: str = "Trend kuralı", cagr: float = 0.35, verdict: str = history.SIGNIFICANT) -> dict:
    return {"universe": "pit", "period_start": "2023-08-01", "period_end": "2026-11-27", "strategy": strategy,
            "cagr": cagr, "max_drawdown": -0.3, "sharpe": 0.6, "trades": 12, "excess": 0.05, "excess_low": 0.01,
            "excess_high": 0.09, "level": 0.99, "verdict": verdict}


def _rows(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _header(path: Path) -> str:
    return path.read_bytes().split(b"\n", 1)[0].decode("utf-8")


def _market():
    index = pd.bdate_range("2026-01-02", periods=30)
    frames = {f"S{i}.IS": pd.DataFrame({c: np.linspace(10.0, 20.0, 30) + i for c in provenance.COLUMNS}, index=index)
              for i in range(3)}
    bench = pd.DataFrame({c: np.linspace(100.0, 90.0, 30) for c in provenance.COLUMNS}, index=index)
    return frames, bench, pd.DataFrame(True, index=index, columns=list(frames))


class _TempFile(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "history.csv"


class NewFileTest(_TempFile):  # (a)
    def test_new_file_has_the_new_header_and_both_fields_on_every_row(self):
        with _code():
            history.append_records([_record(), _record("XU100 al-tut", 0.14, "")], self.path, run_date=RUN,
                                   data_digest=DIGEST)
        self.assertEqual(history.FIELDS, NEW_FIELDS)
        self.assertEqual(_header(self.path), ",".join(NEW_FIELDS))
        rows = _rows(self.path)
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(row["code_version"], f"{core.__version__}+{SHA[:12]}")
            self.assertEqual(row["data_digest"], DIGEST)
        self.assertNotIn(b"\r", self.path.read_bytes())  # lineterminator "\n" stays

    def test_locally_the_code_version_names_the_commit_and_says_when_it_was_dirty(self):  # S93 (2)
        local = {k: v for k, v in os.environ.items() if k != "GITHUB_SHA"}  # this PC, not GitHub Actions
        cases = {
            "temiz": (True, f"{core.__version__}+{SHA[:12]}"),
            "kaydedilmemiş değişiklik": (False, f"{core.__version__}+{SHA[:12]}-kirli"),
            "git durumu okunamadı": (None, f"{core.__version__}+{SHA[:12]}-durum-bilinmiyor"),
        }
        for name, (clean, expected) in cases.items():
            with self.subTest(name), mock.patch.dict(os.environ, local, clear=True), _code(clean=clean):
                self.assertEqual(history.current_code_version(), expected)
                self.assertNotEqual(history.current_code_version(), core.__version__)

    def test_the_commit_comes_from_the_checkout_not_from_github_sha(self):
        other = "f" * 40
        with mock.patch.dict(os.environ, {"GITHUB_SHA": other}), _code():
            self.assertEqual(history.current_code_version(), f"{core.__version__}+{SHA[:12]}")

    def test_without_git_github_sha_stands_in_and_otherwise_the_commit_is_unknown(self):
        local = {k: v for k, v in os.environ.items() if k != "GITHUB_SHA"}
        with mock.patch.dict(os.environ, {"GITHUB_SHA": SHA}), _code(commit="bilinmiyor", clean=None):
            self.assertEqual(history.current_code_version(), f"{core.__version__}+{SHA[:12]}-durum-bilinmiyor")
        with mock.patch.dict(os.environ, local, clear=True), _code(commit="bilinmiyor", clean=None):
            self.assertEqual(history.current_code_version(), f"{core.__version__}+commit-bilinmiyor")

    def test_the_real_checkout_gives_its_own_commit(self):
        """No mock: this worktree's HEAD, as `git rev-parse` reports it (the test is run from a git checkout)."""

        code = provenance.code_version()
        if code.commit == "bilinmiyor":
            self.skipTest("git yok")
        self.assertTrue(history.current_code_version().startswith(f"{core.__version__}+{code.commit[:12]}"))


class OldFileTest(_TempFile):  # (b) and (c)
    def test_old_header_is_widened_in_place_and_the_old_rows_stay_byte_for_byte(self):
        self.path.write_bytes(OLD_FILE)
        old_rows = OLD_FILE.split(b"\n", 1)[1]
        with _code():
            history.append_records([_record()], self.path, run_date=RUN)

        header, rest = self.path.read_bytes().split(b"\n", 1)
        self.assertEqual(header.decode("utf-8"), ",".join(NEW_FIELDS), "başlık genişletilmedi")
        self.assertEqual(rest[:len(old_rows)], old_rows, "eski satırların baytları değişti")
        added = rest[len(old_rows):]
        self.assertEqual(added.count(b"\n"), 1)
        self.assertTrue(added.endswith(b"\n"))
        self.assertNotIn(b"\r", added)

        rows = _rows(self.path)
        self.assertEqual(len(rows), 4)
        for old in rows[:3]:  # csv.DictReader: the old rows have no cell for the new columns
            self.assertIsNone(old["code_version"])
            self.assertIsNone(old["data_digest"])
            self.assertIsNone(old["benchmark"])
        self.assertEqual(rows[3]["strategy"], "Trend kuralı")
        self.assertEqual(rows[3]["code_version"], f"{core.__version__}+{SHA[:12]}")

        df = pd.read_csv(self.path)  # pandas: NaN
        self.assertEqual(list(df.columns), list(NEW_FIELDS))
        self.assertTrue(df["code_version"].iloc[:3].isna().all())
        self.assertTrue(df["data_digest"].iloc[:3].isna().all())
        self.assertTrue(df["benchmark"].iloc[:3].isna().all())

        text = history.compare(self.path)
        self.assertIn(f"2 çalışma, son {RUN}, önceki 2026-10-24 07:20", text)
        self.assertIn("Trend kuralı: yıllık +35.0% (önceki +30.0%) ⚠️ karar değişti", text)
        self.assertIn("anlamlı yüksek 1/2 çalışmada", text)

        widened = self.path.read_bytes()  # from now on a plain append: the header is not touched again
        history.append_records([_record(cagr=0.4)], self.path, run_date="2026-12-09 07:17", data_digest=DIGEST)
        self.assertTrue(self.path.read_bytes().startswith(widened))
        self.assertEqual(len(_rows(self.path)), 5)

    def test_an_unknown_header_is_refused_and_the_file_is_not_touched(self):
        bad = {
            "başka bir tablo": b"tarih,strateji,getiri\n2026-10-24,Trend,0.3\n",
            "eski başlıkta bir sütun eksik": (",".join(OLD_FIELDS[:-1]) + "\n").encode(),
            "eski başlık, sıra farklı": (",".join((OLD_FIELDS[1], OLD_FIELDS[0], *OLD_FIELDS[2:])) + "\n").encode(),
            "yarım genişletilmiş başlık": (",".join((*OLD_FIELDS, "code_version")) + "\n").encode()
                                          + OLD_FILE.split(b"\n", 1)[1],
        }
        for name, content in bad.items():
            with self.subTest(name):
                self.path.write_bytes(content)
                with self.assertRaises(ValueError):
                    history.append_records([_record()], self.path, run_date=RUN)
                self.assertEqual(self.path.read_bytes(), content)


def _official_index(days) -> None:
    """An official XU100 price and return index (core.official.indices) in the test's own official database."""

    from core.official import indices
    from core.official import prices as official

    price = 1000.0 * 1.0003 ** np.arange(len(days))
    total = price * 1.0001 ** np.arange(len(days))  # dividends only ever add: TR/P never falls
    with official._connect() as conn:
        indices._schema(conn)
        conn.executemany("INSERT INTO official_indices VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                         [("XU100", d.date().isoformat(), round(p, 2), round(p, 2), round(p, 2), round(t, 2), 1.0,
                           "test") for d, p, t in zip(days, price, total)])


class ResearchRecordsTest(unittest.TestCase):  # (d)
    def test_the_research_records_carry_the_k133_digest_of_the_raw_store(self):  # S93 (3)
        """data_digest is K-133 (2)'s definition of the data, what `provenance daily` prints for the store and `show`
        for snap_daily (56016f…): every stock in the price store as stored, candles before HOLDOUT_START only. Not the
        cleaned universe frames the run measured, not holdout candles, not the official return index."""

        from core.backtest import run
        from core.market import store
        from tests.helpers import FakeProvider, make_ohlcv, offline_market

        symbols = [f"R{i}.IS" for i in range(8)]
        provider = FakeProvider()
        provider.overrides["R0.IS"] = make_ohlcv(rows=620, seed=11, end="2026-11-20")  # 14 candles in the holdout
        grid = [dict(lookback=63, top_n=3, regime=False), dict(lookback=126, top_n=3, regime=False)]
        with tempfile.TemporaryDirectory() as tmp, offline_market(provider), \
                mock.patch("core.backtest.run.load_universe", return_value=symbols), \
                mock.patch("core.market.membership.ever_members", return_value=symbols), \
                mock.patch("core.market.membership.membership_panel",
                           side_effect=lambda index, names, **_: pd.DataFrame(True, index=index, columns=names)), \
                mock.patch.object(research, "GRID", grid), \
                _code(), \
                contextlib.redirect_stdout(io.StringIO()):
            store.update([BENCHMARK, *symbols, "DISARIDA.IS"])  # one stock in the store but not in the universe
            _official_index(pd.bdate_range("2023-01-02", "2026-11-30"))  # with values inside the holdout
            path = Path(tmp) / "history.csv"
            research.main(["--start", "2025-06-01", "--positions", "3", "--records", str(path), "--run-date", RUN])
            rows = _rows(path)
            header = _header(path)
            expected = provenance.describe(provenance.daily_frames(), run.HOLDOUT_START).sha256
            uncut = provenance.digest(provenance.daily_frames())
            measured = provenance.digest(
                {**research._universe("pit")[0], BENCHMARK: research.load_frames([BENCHMARK])[BENCHMARK]})

        self.assertNotEqual(expected, uncut, "the store has holdout candles: the cut must matter")
        self.assertNotEqual(expected, measured)
        self.assertEqual(header, ",".join(NEW_FIELDS))
        self.assertGreater(len(rows), 1)
        for row in rows:
            self.assertEqual(row.get("data_digest"), expected, row["strategy"])
            self.assertEqual(row.get("code_version"), f"{core.__version__}+{SHA[:12]}")

    def test_the_store_digest_is_what_provenance_prints_for_the_store_before_the_holdout(self):
        from core.backtest import run
        from core.market import store
        from tests.helpers import FakeProvider, make_ohlcv, offline_market

        provider = FakeProvider()
        provider.overrides["A.IS"] = make_ohlcv(rows=300, seed=3, end="2026-11-20")
        with offline_market(provider):
            store.update(["A.IS", "B.IS"])
            got = research.store_digest()
            self.assertEqual(got, provenance.describe(provenance.daily_frames(), run.HOLDOUT_START).sha256)
            self.assertIn(f"sha256 {got}", provenance.stamp(provenance.daily_frames(), run.HOLDOUT_START))


class OtherCallersTest(unittest.TestCase):
    """phase3 and a4 append to the same history.csv: their rows carry the same K-133 (2) store digest."""

    def test_phase3(self):
        frames, bench, eligible = _market()
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(phase3, "store_digest", return_value=DIGEST, create=True), \
                mock.patch.object(phase3, "_universe", return_value=(frames, [], eligible)), \
                mock.patch.object(phase3, "load_frames", return_value={BENCHMARK: bench}), \
                mock.patch.object(phase3, "evaluate", return_value={}), \
                mock.patch.object(phase3, "report", return_value=""), \
                mock.patch.object(phase3, "extra_report", return_value=""), \
                mock.patch.object(phase3, "records", side_effect=lambda result, **_: [_record("A3-H1")]), \
                mock.patch("core.backtest.cash.load_rate_series", return_value=None), \
                mock.patch.object(phase3, "evaluate_index", return_value={}), \
                mock.patch.object(phase3, "report_index", return_value=""), \
                mock.patch.object(phase3, "index_records", side_effect=lambda result: [_record("A3-H2")]), \
                contextlib.redirect_stdout(io.StringIO()):
            path = Path(tmp) / "history.csv"
            phase3.main(["--records", str(path), "--run-date", RUN])
            rows = _rows(path)
        # H1 on the D1 universe and on the original one (no official verdict yet, item 8), H2, H3
        self.assertEqual([r.get("data_digest") for r in rows], [DIGEST] * 4)

    def test_a4(self):
        frames, bench, eligible = _market()
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(a4, "store_digest", return_value=DIGEST, create=True), \
                mock.patch("core.market.calendar.now_istanbul", return_value=datetime(2027, 4, 27, 7, 17)), \
                mock.patch.object(a4, "_universe", return_value=(frames, [], eligible)), \
                mock.patch.object(a4, "load_frames", return_value={BENCHMARK: bench}), \
                mock.patch.object(a4, "evaluate", return_value={}), \
                mock.patch.object(a4, "report", return_value=""), \
                mock.patch.object(a4, "extra_report", return_value=""), \
                mock.patch.object(a4, "records", side_effect=lambda result, extra=False: [_record("A4")]), \
                contextlib.redirect_stdout(io.StringIO()):
            path = Path(tmp) / "history.csv"
            a4.main(["--records", str(path), "--run-date", "2027-04-27 07:17"])
            rows = _rows(path)
        self.assertEqual([r.get("data_digest") for r in rows], [DIGEST] * 4)  # H4, H5, each with its information row


if __name__ == "__main__":
    unittest.main()
