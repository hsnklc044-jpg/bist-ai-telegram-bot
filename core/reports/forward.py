"""
QuantBIST
Live (forward) performance: what happened after the bot spoke.

    python -m core.reports.forward
    /performans   (Telegram)

Backtests can be overfitted; this cannot: it only scores what was
recorded before the outcome was known.

1. Technical views. Every evening the daily report records the score of
   every stock (source "daily", an unbiased sample; /top and /analyze
   rows only reflect what was asked for and are counted separately).
   Each record is scored as if bought at the next session's open and
   held for 5, 20 or 60 sessions, minus XU100 over the same sessions.
   Records from the same day move together, so the confidence interval
   is computed over days (day averages), not over single records. Days
   closer than the holding period share sessions (two 20-session results
   a day apart share 19), so the interval uses only days at least that
   far apart; the mean still uses every day.

2. Paper account. Its recorded value against XU100 over the same days.

No result is shown as a verdict before MIN_DAYS days have matured.
"""

from __future__ import annotations

import argparse
import csv
import math
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from core.config.paths import EQUITY_LOG_FILE, SIGNAL_LOG_FILE
from core.config.thresholds import SIGNAL_VIEW_LABELS
from core.infrastructure.logger import get_logger
from core.market import fills
from core.market.indicators import MIN_HISTORY_LENGTH
from core.market.universe import BENCHMARK
from core.reports.daily import DISCLAIMER, adjusted_bars, pct, read_equity
from core.signals_log import audit_log, log_signal
from core.strategy.score import score_frame

logger = get_logger(__name__)

HORIZONS = (5, 20, 60)
MIN_DAYS = 20
MIN_PERIODS = 10  # non-overlapping holding periods before a verdict
# two-sided 95% Student t values by degrees of freedom; above 30, 1.96
T95 = (12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145,
       2.131, 2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048,
       2.045, 2.042)
VIEW_ORDER = tuple(SIGNAL_VIEW_LABELS.values())
SYSTEMATIC = "daily"
SCREENED = "tara"  # /tara matches (core.screen), measured per criterion
ELIMINATION = "eleme"  # the default /tara elimination's two groups every session (K-53)
EXPLORATION_REFERENCE = ("keşif (tarama dönemi, kullanıcının PC testi, 20 seans, maliyet hariç): elenen grup "
                         "−%3,07 [−5,53; −0,06]")


# =====================================================
# RECORDING
# =====================================================


def log_daily_scores(
    universe: list[str],
    path: Path | str | None = None,
    bars=adjusted_bars,
) -> int:
    """Record today's score of every stock. Returns the number of rows written."""

    path = Path(path or SIGNAL_LOG_FILE)
    already = {
        (r["symbol"], r["data_date"]) for r in _read_log(path) if r["source"] == SYSTEMATIC
    }
    written = 0

    for symbol in universe:
        df = bars(symbol)
        if df.empty or len(df) < MIN_HISTORY_LENGTH:  # Faz C M1-5: the floor /analyze uses
            continue

        last = score_frame(df).iloc[-1]
        day = df.index[-1].date()
        if pd.isna(last["score"]) or (symbol, day.isoformat()) in already:
            continue

        log_signal(
            SYSTEMATIC,
            symbol,
            float(last["score"]),
            SIGNAL_VIEW_LABELS.get(last["signal"], str(last["signal"])),
            day,
            float(df["close"].iloc[-1]),
            path=path,
        )
        written += 1

    return written


def log_elimination_groups(result, path: Path | str | None = None) -> int:
    """Record the kept ("kalan") and eliminated ("elenen") stocks of one engine result, once per
    stock and data day. Score is 0 (no view); the reasons go to `details`."""

    if result.day is None:
        return 0
    path = Path(path or SIGNAL_LOG_FILE)
    already = {(r["symbol"], r["data_date"]) for r in _read_log(path) if r["source"] == ELIMINATION}
    day = result.day.isoformat()
    written = 0
    rows = [(m.symbol, "kalan", "") for m in result.matches] + [(s, "elenen", why) for s, why in result.eliminated]
    for symbol, group, why in rows:
        if (symbol, day) in already:
            continue
        log_signal(ELIMINATION, symbol, 0, group, result.day, details=why, path=path)
        written += 1
    return written


def _read_log(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


# =====================================================
# SCORING
# =====================================================


def forward_excess(
    stock: pd.DataFrame, bench: pd.DataFrame, day: date, horizon: int, respect_limit_locks: bool = False
) -> float | None:
    """
    Return of buying at the first open after `day` and selling at the close
    `horizon` sessions later, minus XU100 over the same sessions. None until
    those sessions exist.

    `respect_limit_locks` (K-75 decision 2, audit B-031, K-138; OFF by default, so the registered S4 measure scores as it
    always did, K-133 (4)): a buy on a day locked at the upper limit does not fill (None); a sell on a day locked at the
    lower limit does not fill either, the exit is the open of the first unlocked session after it, and while there is none
    the result is None (the position is still stuck). The rule is core.market.fills; view_excess has the same switch.
    """

    after = stock.index[stock.index > pd.Timestamp(day)]
    if len(after) < horizon:
        return None

    entry, exit_ = after[0], after[horizon - 1]
    if respect_limit_locks:
        return _excess_respecting_locks(stock, bench, entry, horizon)
    own = stock.at[exit_, "close"] / stock.at[entry, "open"] - 1

    window = bench.loc[entry:exit_]
    if window.empty or window.index[-1] != exit_:
        return None
    market = window["close"].iloc[-1] / window["open"].iloc[0] - 1

    return float(own - market)


def _excess_respecting_locks(stock: pd.DataFrame, bench: pd.DataFrame, entry: pd.Timestamp, horizon: int) -> float | None:
    """forward_excess with K-75 decision 2 (core.market.fills, which scores per signal day): the signal day is the session
    before `entry`. None when the buy does not fill, when the exit cannot be told yet (still stuck) and when any of the four prices
    (the buy's and the sell's, the stock's and the benchmark's, the benchmark's at the same session) is not a price: zero,
    negative, infinite or missing, also a benchmark with no session there. A day is left out, not scored with such a price."""

    first = stock.index.get_loc(entry)
    if first == 0:
        return None  # no session before the entry: nothing to call the signal day
    bought = fills.entry_prices(stock, bench).iloc[first - 1]
    sold = fills.sell_exit(stock, bench, horizon).iloc[first - 1]
    with np.errstate(divide="ignore", invalid="ignore"):  # a missing price is NaN here, answered below, not warned about
        result = float((sold["exit"] / bought["entry"] - 1) - (sold["bench_exit"] / bought["bench_entry"] - 1))

    return result if math.isfinite(result) else None


@dataclass
class ViewStats:
    view: str
    records: int
    days: int
    mean: float
    low: float
    high: float
    hit_rate: float
    periods: int | None = None  # days used for the interval: no two share a session
    not_finite: tuple[str, ...] = ()  # S105: rows whose excess is NaN or ±inf; then nothing above is computed

    @property
    def mature(self) -> bool:
        periods = self.days if self.periods is None else self.periods
        return self.days >= MIN_DAYS and periods >= MIN_PERIODS


NOT_FINITE_SHOWN = 10  # S105: rows listed in a text; the decision file keeps all of them


def _row_text(row: dict) -> str:
    """S105: "02.11.2026 ZZZ: inf", the day, the stock and the value of a row that is not finite."""

    day = row.get("day")
    day = f"{day:%d.%m.%Y}" if hasattr(day, "strftime") else str(day)
    symbol = str(row.get("symbol") or "").removesuffix(".IS")
    return f"{day} {symbol}: {row['excess']}" if symbol else f"{day}: {row['excess']}"


def not_finite_lines(rows, indent: str) -> list[str]:
    """S105: the rows that are not finite, one a line; NOT_FINITE_SHOWN of them, then how many more."""

    more = len(rows) - NOT_FINITE_SHOWN
    return [f"{indent}sonlu değil: {r}" for r in rows[:NOT_FINITE_SHOWN]] + (
        [f"{indent}… ve {more} satır daha"] if more > 0 else [])


def summarize(rows: pd.DataFrame) -> ViewStats | None:
    """
    rows: columns day, excess, and horizon (sessions held; 1 when missing), one row per record.
    The mean is over all days; the 95% interval only over days `horizon` records apart, counted
    back from the latest, so that no two of them share a session (Student t for few periods).
    S105: an excess that is not finite (NaN or ±inf: an entry open of 0, a missing close) is a
    calculation defect. Then no mean, interval or hit rate is computed (NaN), the rows are kept in
    `not_finite` and `_verdict` says "ölçülemedi"; finite rows give exactly the numbers as before.
    """

    if rows.empty:
        return None

    horizon = int(rows["horizon"].iloc[0]) if "horizon" in rows else 1
    finite = rows["excess"].astype(float).map(math.isfinite)
    if not finite.all():
        days, nan = rows["day"].nunique(), float("nan")
        return ViewStats(view=str(rows["view"].iloc[0]), records=len(rows), days=days, mean=nan, low=nan,
                         high=nan, hit_rate=nan, periods=-(-days // horizon),
                         not_finite=tuple(_row_text(r) for r in rows[~finite].to_dict("records")))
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


def score_log(
    path: Path | str | None = None,
    horizons: tuple[int, ...] = HORIZONS,
    bars=adjusted_bars,
    respect_limit_locks: bool = False,
) -> pd.DataFrame:
    """One row per (record, horizon) that has matured: source, view, day, horizon, excess, symbol.

    `respect_limit_locks` is forward_excess's switch (K-75 decision 2, K-138), OFF by default so that every report and the S4
    decision score as registered; ON gives the corrected figure to show next to it (K-133 (3)). A record whose exit is still
    stuck at the lower limit has no row until the data goes on."""

    records = pd.DataFrame(_read_log(Path(path or SIGNAL_LOG_FILE)))
    if records.empty:
        return pd.DataFrame(columns=["source", "view", "day", "horizon", "excess", "symbol"])

    # unreadable rows (cut-off line, garbage) are skipped here and counted by audit_log (Kayıt sağlığı)
    records["day"] = pd.to_datetime(records["data_date"], format="%Y-%m-%d", errors="coerce")
    records = records[records["day"].notna() & records["symbol"].fillna("").astype(str).str.strip().ne("")]
    # /tara: one row per criterion (the same stock can meet two criteria on the same day)
    records = records.drop_duplicates(["source", "symbol", "data_date", "view"], keep="last")

    bench = bars(BENCHMARK)
    cache: dict[str, pd.DataFrame] = {}
    out = []

    for r in records.itertuples():
        if r.symbol not in cache:
            cache[r.symbol] = bars(r.symbol)
        day = r.day.date()
        for h in horizons:
            excess = forward_excess(cache[r.symbol], bench, day, h, respect_limit_locks)
            if excess is not None:
                out.append(
                    {"source": r.source, "view": r.view, "day": day, "horizon": h, "excess": excess,
                     "symbol": r.symbol}
                )

    return pd.DataFrame(out, columns=["source", "view", "day", "horizon", "excess", "symbol"])


@dataclass
class PaperStats:
    start: date
    end: date
    days: int
    account: float
    market: float


def paper_vs_market(path: Path | str | None = None, bars=adjusted_bars) -> PaperStats | None:
    equity = read_equity(Path(path or EQUITY_LOG_FILE), "paper")
    if len(equity) < 2:
        return None

    bench = bars(BENCHMARK)["close"]
    start, end = equity.index[0], equity.index[-1]
    market = bench.loc[start:end]
    if len(market) < 2:
        return None

    return PaperStats(
        start=start.date(),
        end=end.date(),
        days=len(equity),
        account=float(equity.iloc[-1] / equity.iloc[0] - 1),
        market=float(market.iloc[-1] / market.iloc[0] - 1),
    )


def _basis_lines(paper: PaperStats) -> list[str]:
    """Talimat C: the same two results against inflation, the dollar and cash (extra lines)."""

    try:
        from core.market import macro

        return [f"  hesap: {macro.four_basis(paper.account, paper.start, paper.end).line()}",
                f"  XU100: {macro.four_basis(paper.market, paper.start, paper.end).line()}"]
    except Exception as exc:  # noqa: BLE001 - extra information only
        return [f"  ⚠️ Dört bazlı sonuç hesaplanamadı: {exc}"]


BARS = "▁▂▃▄▅▆▇█"
CHART_MIN_POINTS = 5


def sparkline(values) -> str:
    """A text chart for Telegram (K-25): lowest value ▁, highest █; a flat series sits in the middle."""

    values = [float(v) for v in values]
    if not values:
        return ""
    low, high = min(values), max(values)
    if high - low <= 1e-12:
        return BARS[3] * len(values)
    return "".join(BARS[round((v - low) / (high - low) * (len(BARS) - 1))] for v in values)


def weekly_chart(path: Path | str | None = None, bars=adjusted_bars, sessions: int = 20) -> str:
    """The paper account and XU100 over its last `sessions` records, side by side; "" when too short."""

    equity = read_equity(Path(path or EQUITY_LOG_FILE), "paper").tail(sessions)
    if len(equity) < CHART_MIN_POINTS:
        return ""
    market = bars(BENCHMARK)["close"].reindex(equity.index, method="ffill").dropna()
    parts = [f"Sanal hesap {sparkline(equity)} {pct(equity.iloc[-1] / equity.iloc[0] - 1)}"]
    if len(market) >= CHART_MIN_POINTS:
        parts.append(f"XU100 {sparkline(market)} {pct(market.iloc[-1] / market.iloc[0] - 1)}")
    return f"📈 Son {len(equity)} seans: " + " | ".join(parts)


# =====================================================
# REPORT
# =====================================================


def _verdict(stats: ViewStats) -> str:
    if stats.not_finite:  # S105: summarize computed nothing
        return f"ölçülemedi ({len(stats.not_finite)} satır sonlu değil)"
    if stats.days < MIN_DAYS:
        return f"henüz karar yok ({stats.days}/{MIN_DAYS} gün)"
    if not stats.mature:
        return f"henüz karar yok ({stats.periods}/{MIN_PERIODS} bağımsız dönem)"
    if stats.low > 0:
        return "XU100'ü anlamlı şekilde geçiyor"
    if stats.high < 0:
        return "XU100'ün anlamlı şekilde gerisinde"
    return "XU100'den farkı anlamlı değil"


def _drift(stats: ViewStats, ref: dict | None) -> str:
    """Live versus the backtest reference (MATURITY S4), only once the measurement is mature:
    a reference outside the live 95% interval is a significant drift whose reasons must be reported."""

    if ref is None or not stats.mature or stats.not_finite:
        return ""
    if stats.low <= ref["mean"] <= stats.high:
        return " → geçmişle uyumlu"
    return " → ⚠️ geçmişten anlamlı sapma (nedeni RESEARCH_LOG'a yazılır)"


def _drift_reasons(rows: pd.DataFrame, ref: dict, bars) -> list[str]:
    """The tested causes of a drift (core.reports.drift); never fatal to the report."""

    from core.market.corrections import load_corporate_actions
    from core.reports.drift import reasons

    try:
        return reasons(rows, ref, bars(BENCHMARK)["close"], load_corporate_actions())
    except Exception as exc:  # noqa: BLE001
        logger.exception("Drift reasons failed")
        return [f"nedenler hesaplanamadı: {exc}"]


SCREEN_MIN_SAMPLES = 30  # matured /tara records before a number is shown (/tara Aşama 4c)


def saved_screen_lines(signal_path=None, saved_path=None, bars=adjusted_bars, scored: pd.DataFrame | None = None) -> list[str]:
    """İleri hedef 3: each saved screen's live result (the "tara" records of its criterion), for Fridays."""

    from core.screen.command import load_saved
    from core.screen.language import ScreenError, parse

    saved = load_saved(saved_path)
    if not saved:
        return []
    if scored is None:
        scored = score_log(signal_path, bars=bars)
    screened = scored[scored["source"] == SCREENED]
    lines = ["📌 Kayıtlı taramalar (canlı; kayıttan sonraki getirinin XU100'den farkı; filtre sonucu, öneri değil):"]
    for name, criteria in sorted(saved.items()):
        try:
            text = parse(criteria).text
        except ScreenError:
            lines.append(f"  {name}: kriter okunamadı")
            continue
        part = screened[screened["view"] == text]
        shown = False
        for h in (20, 5):
            stats = summarize(part[part["horizon"] == h]) if not part.empty else None
            if stats is not None and stats.records >= SCREEN_MIN_SAMPLES:
                lines.append(f"  {name} ({text}): {h} seans {pct(stats.mean)} [{pct(stats.low)}, {pct(stats.high)}] "
                             f"({stats.records} kayıt, {stats.days} gün)")
                shown = True
                break
        if not shown:
            n = int((part["horizon"] == 5).sum()) if not part.empty else 0
            lines.append(f"  {name} ({text}): veri birikiyor ({n}/{SCREEN_MIN_SAMPLES})")
    return lines


def elimination_lines(rows: pd.DataFrame) -> list[str]:
    """İleri hedef 1: the eliminated and the kept group, and the day-by-day difference (elenen −
    kalan), against XU100 after the record. A number only from SCREEN_MIN_SAMPLES eliminated records."""

    lines = ["", "🧹 Eleme filtresi (canlı) → kayıttan sonraki getirinin XU100'den farkı (ortalama, %95 aralık; "
                 "filtre ölçümü, öneri değil)", f"  {EXPLORATION_REFERENCE}"]
    if rows.empty:
        return lines + ["  Henüz olgunlaşmış kayıt yok; veri birikiyor (her akşam BIST 100'ün elenen ve kalan "
                        f"hisseleri kaydedilir, ilk sonuç 5 seans sonra, sayı için en az {SCREEN_MIN_SAMPLES} elenen kaydı)."]
    for h in (5, 20):
        part = rows[rows["horizon"] == h]
        gone, kept = part[part["view"] == "elenen"], part[part["view"] == "kalan"]
        if gone.empty and kept.empty:
            continue
        if len(gone) < SCREEN_MIN_SAMPLES:
            lines.append(f"  {h} seans: veri birikiyor ({len(gone)}/{SCREEN_MIN_SAMPLES} elenen kaydı, {len(kept)} kalan kaydı)")
            continue
        a, b = summarize(gone), summarize(kept)
        diff = (gone.groupby("day")["excess"].mean() - kept.groupby("day")["excess"].mean()).dropna()
        d = summarize(pd.DataFrame({"day": diff.index, "excess": diff.to_numpy(), "horizon": h, "view": "fark"}))
        text = (f"  {h} seans: elenen {pct(a.mean)} [{pct(a.low)}, {pct(a.high)}] ({a.records} kayıt) · "
                f"kalan {pct(b.mean)} [{pct(b.low)}, {pct(b.high)}] ({b.records} kayıt)" if b else
                f"  {h} seans: elenen {pct(a.mean)} [{pct(a.low)}, {pct(a.high)}] ({a.records} kayıt)")
        if d is not None:
            text += f" · fark {pct(d.mean)} [{pct(d.low)}, {pct(d.high)}] ({d.days} gün, {d.periods} bağımsız dönem)"
        lines.append(text)
    return lines


def screening_lines(screened: pd.DataFrame) -> list[str]:
    """The "Taramalar" section: each /tara criterion (with its hash) from the day it was recorded."""

    from core.screen.command import criterion_hash

    lines = ["", "🔎 Taramalar (/tara kriterleri) → kayıttan sonraki getirinin XU100'den farkı (ortalama, %95 "
                 "aralık; filtre sonucu, öneri değil)"]
    if screened.empty:
        return lines + ["  Henüz olgunlaşmış kayıt yok; veri birikiyor (her /tara sonucu kaydedilir, ilk sonuç "
                        f"5 seans sonra, sayı için en az {SCREEN_MIN_SAMPLES} örnek)."]
    for criterion in sorted(screened["view"].unique()):
        for h in (5, 20):
            part = screened[(screened["view"] == criterion) & (screened["horizon"] == h)]
            stats = summarize(part)
            if stats is None:
                continue
            head, tail = f"  {criterion} · {h} seans: ", f" · özet {criterion_hash(criterion)}"
            if stats.records < SCREEN_MIN_SAMPLES:
                lines.append(head + f"veri birikiyor ({stats.records}/{SCREEN_MIN_SAMPLES} örnek)" + tail)
                continue
            lines.append(head + f"{pct(stats.mean)} [{pct(stats.low)}, {pct(stats.high)}] "
                         f"| {stats.records} kayıt, {stats.days} gün, isabet %{stats.hit_rate * 100:.0f} "
                         f"→ {_verdict(stats)}" + tail)
    return lines


def forward_report(
    signal_path: Path | str | None = None,
    equity_path: Path | str | None = None,
    bars=adjusted_bars,
    expectations_path: Path | str | None = None,
) -> str:
    from core.backtest.expectations import CORRECTED
    from core.backtest.expectations import load as load_expectations

    scored = score_log(signal_path, bars=bars)
    reference = load_expectations(expectations_path)  # official: the drift check uses it (K-30, K-93 (2))
    d1_reference = load_expectations(expectations_path, universe=CORRECTED)  # S104 (a): shown beside it
    lines = ["📏 Canlı performans (kayıttan sonra olanlar)", ""]

    systematic = scored[scored["source"] == SYSTEMATIC]
    if systematic.empty:
        lines.append(
            "Teknik görünüm: henüz olgunlaşmış kayıt yok. Günlük rapor her akşam tüm hisseleri "
            "kaydeder; ilk sonuç 5 seans sonra, karar için en az "
            f"{MIN_DAYS} işlem günü gerekir."
        )
    else:
        lines.append("Teknik görünüm → sonraki getirinin XU100'den farkı (ortalama, %95 aralık; maliyet öncesi; "
                     "referans da aynı yöntemle)")
        if reference:
            any_ref = next(iter(reference.values()))
            lines.append(
                f"\"geçmiş\": aynı yöntemle {any_ref['period_start'][:7]} – {any_ref['period_end'][:7]} "
                "(araştırma dönemi; referans, kanıt değil)"
            )
            if d1_reference:
                lines.append("\"geçmiş\": özgün evren (resmî referans); \"D1 evreni\": holdout öncesi mumlarla seçilen "
                             "hisseler (ek satır, K-133 (4))")
        for h in sorted(systematic["horizon"].unique()):
            lines.append(f"{h} seans:")
            part = systematic[systematic["horizon"] == h]
            for view in VIEW_ORDER:
                stats = summarize(part[part["view"] == view])
                if stats is None:
                    continue
                if stats.not_finite:  # S105: no number; the rows that are not finite are listed
                    lines.append(f"  {view:<14} {_verdict(stats)} | {stats.records} kayıt, {stats.days} gün")
                    lines += not_finite_lines(stats.not_finite, "      ")
                    continue
                ref = reference.get((view, int(h)))
                d1 = d1_reference.get((view, int(h)))
                drifted = _drift(stats, ref)
                lines.append(
                    f"  {view:<14} {pct(stats.mean)} [{pct(stats.low)}, {pct(stats.high)}] "
                    f"| {stats.records} kayıt, {stats.days} gün ({stats.periods} bağımsız dönem), "
                    f"isabet %{stats.hit_rate * 100:.0f} "
                    f"→ {_verdict(stats)}"
                    + (f" | geçmiş {pct(ref['mean'])}, isabet %{ref['hit_rate'] * 100:.0f}" if ref else "")
                    + (f"{' ·' if ref else ' |'} D1 evreni {pct(d1['mean'])}, isabet %{d1['hit_rate'] * 100:.0f}"
                       if d1 else "")
                    + drifted
                )
                if "sapma" in drifted:
                    lines += [f"      neden? {r}" for r in _drift_reasons(part[part["view"] == view], ref, bars)]

    lines += screening_lines(scored[scored["source"] == SCREENED])
    lines += elimination_lines(scored[scored["source"] == ELIMINATION])
    try:
        from core.analytics.scenarios import performance_lines

        lines += performance_lines(bars=bars)
    except Exception as exc:  # noqa: BLE001 - the rest of the report still goes out
        lines += ["", f"⚠️ Senaryolar hesaplanamadı: {exc}"]

    asked = scored[~scored["source"].isin([SYSTEMATIC, SCREENED, ELIMINATION])]
    if not asked.empty:
        matured = int((asked["horizon"] == asked["horizon"].min()).sum())
        lines += [
            "",
            f"/top, /analyze ve /watchscan kayıtları: {matured} olgun kayıt (sadece sorulan hisseler; "
            "yanlı örnek, karar için kullanılmaz).",
        ]

    try:
        audit = audit_log(signal_path)
        lines += ["", f"{'⚠️' if audit.problems else '🧾'} Kayıt sağlığı: {audit.text()}"]
        if audit.missing:
            lines.append("  Kaydı olmayan seanslar örneklemi küçültür; sonuçlar düzeltilmez.")
    except (OSError, ValueError) as exc:
        lines += ["", f"⚠️ Kayıt sağlığı denetlenemedi: {exc}"]

    try:
        from core.screen import virtual

        lines += virtual.report_lines()
    except Exception as exc:  # noqa: BLE001 - the rest of the report still goes out
        lines += ["", f"⚠️ Sanal köprü hesaplanamadı: {exc}"]

    paper = paper_vs_market(equity_path, bars=bars)
    lines += ["", "💼 Sanal hesap"]
    if paper is None:
        lines.append("Henüz yeterli kayıt yok (günlük rapor her akşam değeri kaydeder).")
    else:
        lines.append(
            f"{paper.start:%d.%m.%Y} → {paper.end:%d.%m.%Y} ({paper.days} gün): "
            f"hesap {pct(paper.account)}, XU100 {pct(paper.market)}, fark {pct(paper.account - paper.market)}"
        )
        lines += _basis_lines(paper)

    lines += ["", DISCLAIMER]

    return "\n".join(lines)


def weekly_line(
    signal_path: Path | str | None = None,
    equity_path: Path | str | None = None,
    bars=adjusted_bars,
    saved_path: Path | str | None = None,
) -> str:
    """One or two lines for the Friday report; details stay in /performans."""

    scored = score_log(signal_path, bars=bars)
    systematic = scored[scored["source"] == SYSTEMATIC]

    if systematic.empty:
        lines = ["📏 Canlı ölçüm: kayıtlar birikiyor; ilk sonuç 5 seans sonra (/performans)."]
    else:
        horizon = 20 if (systematic["horizon"] == 20).any() else int(systematic["horizon"].min())
        part = systematic[systematic["horizon"] == horizon]
        days = part["day"].nunique()
        views, computed = [], []
        for view in (VIEW_ORDER[0], VIEW_ORDER[-1]):
            stats = summarize(part[part["view"] == view])
            if stats is not None and stats.not_finite:  # S105
                views.append(f"{view} {_verdict(stats)}")
                computed.append(stats)
                continue
            if stats is not None:
                views.append(f"{view} {pct(stats.mean)}")
                computed.append(stats)
        if computed and all(st.mature for st in computed):
            state = "karar verilebilir"
        elif days < MIN_DAYS:
            state = f"{days}/{MIN_DAYS} gün"
        else:
            state = f"{min(st.periods for st in computed)}/{MIN_PERIODS} bağımsız dönem"
        lines = [
            f"📏 Canlı ölçüm ({horizon} seans, XU100'e göre): {'; '.join(views) or '-'} "
            f"({state}; ayrıntı /performans)"
        ]

    paper = paper_vs_market(equity_path, bars=bars)
    if paper is not None:
        lines.append(f"💼 Sanal hesap {pct(paper.account)}, XU100 {pct(paper.market)} ({paper.days} gün)")
    chart = weekly_chart(equity_path, bars=bars)
    if chart:
        lines.append(chart)
    try:
        lines += saved_screen_lines(signal_path, saved_path, bars=bars, scored=scored)
    except Exception:  # noqa: BLE001 - the Friday line still goes out
        logger.exception("Saved screen summary failed")

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    from core.infrastructure.console import utf8_output

    utf8_output()  # Windows console / redirected output is cp1254
    argparse.ArgumentParser(description="QuantBIST live performance").parse_args(argv)
    print(forward_report())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "HORIZONS",
    "MIN_DAYS",
    "forward_excess",
    "forward_report",
    "log_daily_scores",
    "paper_vs_market",
    "score_log",
    "summarize",
    "weekly_line",
]
