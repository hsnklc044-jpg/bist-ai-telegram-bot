"""
QuantBIST
Strategy research report.

    python -m core.backtest.research
    python -m core.backtest.research --start 2024-01-01
    python -m core.backtest.research --universe today   # biased comparison only

Compares, on the same stocks, costs and period:
- the bot's live signal (with and without the market regime filter)
- a trend rule
- cross-sectional momentum (fixed parameters, with/without regime)
- momentum with walk-forward parameter selection (out-of-sample only)
- equal-weight buy & hold of the same stocks (today's list only), and XU100

The default universe is point-in-time BIST 100 membership: on each day
only that day's members can be bought. Each strategy's daily excess
return over the XU100 getiri endeksi (return index, official files;
audit B-007) gets a block-bootstrap confidence interval, widened for
the number of strategies tested (core/backtest/stats.py). The old
figure against the price index XU100.IS stands beside it. Both are
given for every row, the hold rows too; "XU100 al-tut (fiyat endeksi)"
is the price index and "XU100 getiri endeksi al-tut" the return index.
The excess is "ölçülemedi" when the return index does not cover the
period (K-133 (7)) or falls against the official price index by more
than the data's rounding on any session (K-134, U12;
stats.inconsistent_sessions).

Robustness, below the table: each fixed-rule strategy per calendar year
against XU100 (price and return index, each named), and the same
strategy rerun without the TOP_EXCLUDED stocks that made it the most
money. A result that disappears without a handful of stocks is a bet on
those stocks, not a repeatable rule.
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from core.analytics.provenance import digest
from core.backtest import overfit
from core.backtest.cash import parse_cash_option
from core.backtest.engine import BacktestConfig, buy_and_hold, compute_metrics, run_backtest
from core.backtest.history import RETURN_INDEX, SEEN_PERIOD, wf_params_cell
from core.backtest.reliability import contribution, yearly_returns
from core.backtest.run import HOLDOUT_START, load_frames, tradable_symbols
from core.backtest.stats import (
    bonferroni_level,
    bootstrap_excess,
    excess_returns,
    inconsistent_sessions,
    price_index,
    ratio_ends,
    return_index,
    uncovered_days,
)
from core.backtest.walkforward import walk_forward
from core.market import trust
from core.market.universe import BENCHMARK
from core.strategy.filters import apply_eligibility
from core.strategy.rules import (
    apply_rule,
    momentum_signals,
    regime_filter,
    score_rule,
    trend_rule,
    with_regime,
)

DEFAULT_START = "2023-08-01"
# S171 (15.12.2026): K-134 names policy-rate cash; the owner chose the bot's policy-rate series after withholding
# (KARARLAR 28, Z21 question 4). Without --cash the report counts cash at 0 %. The pre-registered command is pinned:
CASH_POLICY = "rate:data/cash/policy_rate.csv,tax=data/cash/withholding.csv"
K134_ARGS = ("--records", "results/history.csv", "--cash", CASH_POLICY)  # plus --run-date at the run
# above this share of former members without prices the point-in-time result is flagged
MAX_MISSING_SHARE = 0.10
TOP_EXCLUDED = 5  # robustness: rerun without the stocks that made the most money
UNMEASURED = "ölçülemedi"  # no XU100 getiri endeksi for the whole period (K-133 (7), K-134)
RETURN_INDEX_KEY = "XU100 getiri endeksi"  # its name in the data digest (no ticker has a space)
# second eye on c91bd5c (merkez, 03.12.2026), item 3: one row under the table heading, in the verdict column
VERDICT_NOTE = "'XU100', satırın adındaki endekstir."

GRID = [
    dict(lookback=lb, top_n=top, regime=rg)
    for lb in (63, 126, 252)
    for top in (5, 10, 15)
    for rg in (False, True)
]


K134_TOLERANCE = 0.05  # points: K-134 lets the corrected yearly excess exceed the old one by at most this much
K134_RULES = 7  # K-134's rule set: the six tested rows and "XU100 al-tut (fiyat endeksi)"


def k134_lines(rules: list[tuple[str, float | None, float | None]], unmeasured: str) -> list[str]:
    """Merkez 16.12.2026, Y3: K-134's mechanical verdict. `rules` is (name, old, corrected) per rule, the yearly
    excess over the price index and over the return index (fractions; None when not measured). `unmeasured` names
    the K-134 condition that failed (coverage, question 9 or 10), "" when they hold. Each rule is printed in points
    with three decimals and its difference corrected − old; the decision uses the unrounded difference. Then one
    line: "K-134: Geçti" (difference <= 0.05 points for all seven), "K-134: Geçmedi" (one above), "K-134:
    Ölçülemedi" (a condition failed, a figure is missing, or not seven rules), and a note line under it."""

    lines = [f"K-134 karşılaştırması (yıllık fazla getiri, puan; fark = düzeltilmiş − eski; sınır +{K134_TOLERANCE:.2f}"
             " puan):"]
    over: list[str] = []
    missing: list[str] = []
    for name, old, new in rules:
        if old is None or new is None or pd.isna(old) or pd.isna(new):
            missing.append(name)
            lines.append(f"  {name:<40} eski {_pts(old)} · düzeltilmiş {_pts(new)} · fark -")
            continue
        diff = (new - old) * 100
        lines.append(f"  {name:<40} eski {old * 100:+.3f} · düzeltilmiş {new * 100:+.3f} · fark {diff:+.3f}")
        if diff > K134_TOLERANCE:
            over.append(name)
    if unmeasured or missing or len(rules) != K134_RULES:
        why = unmeasured or (f"ölçülmeyen: {', '.join(missing)}" if missing else f"{len(rules)} kural, {K134_RULES} değil")
        return [*lines, "K-134: Ölçülemedi", f"  neden: {why}"]
    if over:
        return [*lines, "K-134: Geçmedi", f"  sınırı aşan: {', '.join(over)}"]
    return [*lines, "K-134: Geçti", f"  yedi kuralın yedisinde fark ≤ +{K134_TOLERANCE:.2f} puan"]


def _pts(x) -> str:
    return "-" if x is None or pd.isna(x) else f"{x * 100:+.3f}"


def _pct(x) -> str:
    return "-" if x is None or pd.isna(x) else f"{x * 100:+.1f}%"


def _num(x) -> str:
    return "-" if x is None or pd.isna(x) else f"{x:.2f}"


def store_digest() -> str:
    """VD #10's data_digest as K-133 (2) defines the data (S93 (3)): the SHA-256 of the raw daily price store, every
    stock as stored (no corporate action or price fix applied), candles before HOLDOUT_START only. It is what
    `python -m core.analytics.provenance daily` prints for this store and `show` for snap_daily (56016f…, K-133 (2)),
    so a history row can be checked against the registered snapshot. Not the cleaned universe frames a run measured
    (the code and data/corporate_actions.csv are named by code_version), not the holdout, not the official index."""

    from core.analytics import provenance

    return provenance.describe(provenance.daily_frames(), HOLDOUT_START).sha256


def data_options(price_fixes: str | None = None, exclude_suspects: str | None = None) -> str:
    """The data options a run used, for its report line and history.csv's data_options column (S93 second eye,
    03.12.2026): each option file by name and the first 12 characters of its SHA-256, "" without options."""

    import hashlib
    from pathlib import Path

    parts = []
    for label, path in (("fiyat_duzeltme", price_fixes), ("supheli_haric", exclude_suspects)):
        if path:
            parts.append(f"{label}={Path(path).name}@{hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]}")
    return "; ".join(parts)


def seen_label(last_day) -> str:
    """merkez (05.12.2026, K-118): a result measured only on sessions before HOLDOUT_START is on the period already seen,
    so it is information only: SEEN_PERIOD ("bilgi (görülmüş dönem)"), on the report and on every history.csv row of
    the run. research_report cuts every run there, so every research run carries it; "" for a window reaching the
    holdout. phase3 (a3) uses the same rule, only for rows with no official verdict (task 6). a4 does not: its
    screening window also ends at SCREEN_END, so the rule would label its official 27.04.2027 run too; merkez left a4
    unlabelled (task 5, 05.12.2026)."""

    return SEEN_PERIOD if pd.Timestamp(last_day) < HOLDOUT_START else ""


def seen_line(label: str) -> str:
    """The report line of seen_label's label, the same in the research report and in phase3's."""

    return f"Sonuç türü: {label}: ölçülen dönem holdout başlangıcından ({HOLDOUT_START:%d.%m.%Y}) önce."


def _index_digest(series: pd.Series) -> str:
    """SHA-256 of the official XU100 getiri endeksi a run read (before HOLDOUT_START): its own report line."""

    return digest({RETURN_INDEX_KEY: pd.DataFrame({"close": series})})


def _universe(universe: str, holdout_cut: bool = True):
    """Symbols, skipped symbols, and the eligibility panel (None for today's list). Which stocks qualify is
    judged on candles before HOLDOUT_START only (K-22; audit B-009): 300 candles before 02.11.2026, and the ±20% jump
    check on those candles alone.

    Side effects of that cut (D1, 6c395fa; S93 (7)): every caller gets the same universe, so the change reaches
    expectations.main (data/view_expectations.csv, the /performans reference research.yml rewrites every
    Saturday), scenarios (run_scenarios, the candle check), phase3 (a3) and a4 as well as this report. A stock with
    fewer than 300 candles before the holdout is left out even when holdout candles would make 300; a stock whose
    only unresolved jump lies in the holdout comes in. Scores, rules and thresholds do not change.

    holdout_cut=False is the original universe (all stored candles judged, as before D1), the one a3 and a4 were
    registered with. Run after 02.11.2026, its choice of stocks reads holdout candles (the B-009 finding itself).
    Who uses which (second eye on b1ee9b5, items 7 and 8; second eye on c91bd5c, item 4):
    - a4: the verdict comes from the D1-corrected universe (K-119 (1) Ç3: the corrected code counts); the original
      universe is only an information row beside it, labelled as containing look-ahead, with no verdict (a4.py);
    - a3 (H1): the owner's B1 = 1 (K-143 (3)): the H1 rows come from the D1-corrected universe (phase3.D1_VERDICT:
      the official verdict of 27.10.2026 stays RED); the original universe is an information row labelled as
      containing look-ahead (phase3.INFO_VERDICT);
    - the /performans reference (expectations.main) keeps the original universe as its official rows, the D1 rows
      beside them (S104 (a), K-133 (4))."""

    before = HOLDOUT_START if holdout_cut else None
    if universe == "today":
        symbols, skipped = tradable_symbols(before=before)
        return load_frames(symbols), skipped, None

    from core.market.membership import ever_members, membership_panel

    symbols, skipped = tradable_symbols(ever_members(), before=before)
    frames = {s: df for s, df in load_frames(symbols).items() if not df.empty}
    index = pd.DatetimeIndex(sorted(set().union(*(df.index for df in frames.values()))))
    return frames, skipped, membership_panel(index, list(frames))


def load_suspects(path) -> set[str]:
    """Codes the second-source check found different (crosscheck --summary)."""

    import json
    from pathlib import Path

    return set(json.loads(Path(path).read_text(encoding="utf-8")).get("differing", []))


def drop_suspects(frames: dict, eligible, suspects: set[str]):
    """frames and eligibility without the suspect stocks; also returns the dropped symbols."""

    dropped = sorted(s for s in frames if s.removesuffix(".IS") in suspects)
    kept = {s: df for s, df in frames.items() if s not in dropped}
    if eligible is not None:
        eligible = eligible[[c for c in eligible.columns if c not in dropped]]
    return kept, eligible, dropped


def registered_trials() -> tuple[int | None, str]:
    """DSR's registered real trials (audit B-034, K-137; S93 (1); S103): Group B's N = 18 (the 14 of K-93 (4),
    K-133 (5) plus the four /tara templates, KARARLAR 28), from the experiment registry data/deneyler checked against
    the versioned list docs/KAYITLI_DENEMELER.md
    (core.research.kayitli_denemeler.registered_n): the registry must contain the list's stored head (a tail cut from
    every file is caught, S93 second eye finding 1) and count exactly the listed trials; a re-measurement is marked in
    the registry and never counts (K-133 (5)). Never a number typed in: K-137 rules out choosing N after a result is
    seen. (18, "") or (None, why) when the registry is missing or does not check out; nothing is written."""

    from core.research import experiments, kayitli_denemeler

    return kayitli_denemeler.registered_n(experiments.ROOT)  # ROOT looked up now, not at import


def _window_return(close: pd.Series, start, end) -> float:
    part = close.loc[start:end]
    return float(part.iloc[-1] / part.iloc[0] - 1) if len(part) > 1 else float("nan")


def research_report(
    start: str = DEFAULT_START,
    end: str | None = None,
    positions: int = 10,
    cash=None,
    universe: str = "pit",
    seed: int = 0,
    records: list[dict] | None = None,
    suspects: set[str] | None = None,
    options: str = "",
) -> str:
    """The report text; with `records`, one dict per table row is appended (for history.csv).
    With `suspects`, those stocks (second source differs) are left out and named in the report.
    `options` (data_options(): the option files the caller applied) is named on the data line and in every record,
    next to the official return index's digest (S93 second eye, 03.12.2026).
    The corrected DSR line uses N = registered_trials() + len(GRID) (audit B-034, K-137): the registered number is
    counted from the experiment registry, never given by hand."""

    frames, skipped, eligible = _universe(universe)
    excluded: list[str] = []
    if suspects:
        frames, eligible, excluded = drop_suspects(frames, eligible, suspects)
    bench = load_frames([BENCHMARK])[BENCHMARK]
    regime = regime_filter(bench)

    def gate(signals):
        return apply_eligibility(signals, eligible) if eligible is not None else signals

    base = BacktestConfig(max_positions=positions, cash=cash)
    rows: list[tuple[str, pd.Series, dict]] = []
    robust: list[tuple[str, pd.Series, list[str], dict | None]] = []

    def add(name, build):
        """build(frames, eligible) -> signals; rebuilt without the best stocks for the robustness check."""

        res = run_backtest(frames, gate(build(frames, eligible)), base, start=start, end=end)
        rows.append((name, res.equity, res.metrics))
        best = list(contribution(res.trades).index[:TOP_EXCLUDED])
        rest = {s: df for s, df in frames.items() if s not in best}
        without = None
        if best and len(rest) > positions:
            rest_eligible = eligible[[c for c in eligible.columns if c in rest]] if eligible is not None else None
            signals = build(rest, rest_eligible)
            if rest_eligible is not None:
                signals = apply_eligibility(signals, rest_eligible)
            without = run_backtest(rest, signals, base, start=start, end=end).metrics
        robust.append((name, res.equity, best, without))

    add("Bot sinyali", lambda fr, el: apply_rule(score_rule(70, 70), fr))
    add("Bot sinyali + rejim filtresi", lambda fr, el: with_regime(apply_rule(score_rule(70, 70), fr), regime))
    add("Trend kuralı", lambda fr, el: apply_rule(trend_rule(), fr))
    add(f"Momentum 6 ay, en iyi {positions}",
        lambda fr, el: momentum_signals(fr, 126, top_n=positions, eligible=el))
    add(f"Momentum 6 ay, en iyi {positions} + rejim",
        lambda fr, el: momentum_signals(fr, 126, top_n=positions, regime=regime, eligible=el))

    wf = walk_forward(
        frames,
        lambda p: momentum_signals(
            frames,
            lookback=p["lookback"],
            top_n=p["top_n"],
            regime=regime if p["regime"] else None,
            eligible=eligible,
        ),
        GRID,
        base,
        start=start,
        end=end,
    )
    wf_name = "Momentum walk-forward (test dönemleri)"
    rows.append((wf_name, wf.equity, wf.metrics))
    wf_params = wf_params_cell(wf.steps)  # history.csv's wf_params (DUZELTME_ESLEME_2012 item 6), record keeping only
    tested = len(rows)
    # merkez 16.12.2026, Y4 (K-134 extra line): the same walk-forward choosing on the training Sharpe above cash. Its
    # results stand only on the extra line; the official row above keeps the raw choice (034c518).
    wf_cash = walk_forward(
        frames,
        lambda p: momentum_signals(
            frames,
            lookback=p["lookback"],
            top_n=p["top_n"],
            regime=regime if p["regime"] else None,
            eligible=eligible,
        ),
        GRID,
        base,
        start=start,
        end=end,
        select="sharpe_excess",
    ) if cash is not None else None

    window = wf.equity.index
    xu = bench["close"].loc[window[0]: window[-1]]
    capital = base.initial_capital
    # B-007 (K-86, K-134): stocks are dividend-adjusted, so the excess is measured against the XU100 getiri
    # endeksi; the price-index figure stays beside it as the old one (K-133 (3)). Holdout values are not read in.
    total_index = return_index()
    total_index = total_index[total_index.index < HOLDOUT_START]
    official_price = price_index()
    official_price = official_price[official_price.index < HOLDOUT_START]
    # K-134's second "ölçülemedi" condition (U12): the return index may not fall against the price index
    broken = inconsistent_sessions(total_index.loc[window[0]: window[-1]], official_price.loc[window[0]: window[-1]])
    # Z21 question 10 (merkez 16.12.2026, Y2): TR/P on the window's first and last common session must have risen
    ends = ratio_ends(total_index.loc[window[0]: window[-1]], official_price.loc[window[0]: window[-1]])
    flat = ends is None or ends[3] <= ends[1]
    tr = (None if uncovered_days(total_index, window) or len(broken) or flat
          else total_index.loc[window[0]: window[-1]])
    if eligible is None:
        # today's list only: an equal-weight hold of stocks that are members
        # *now* is itself survivorship-biased, so it is not shown for "pit"
        ew = buy_and_hold(frames, start=window[0], end=window[-1])
        rows.append(("Eşit ağırlık al-tut (aynı hisseler)", ew, compute_metrics(ew, cash=cash)))
    # S93 (4): XU100.IS is the price index (no dividends); the row says so, the return index has its own row
    rows.append(("XU100 al-tut (fiyat endeksi)", xu, compute_metrics(xu / xu.iloc[0] * capital, cash=cash)))
    if tr is not None:
        rows.append(("XU100 getiri endeksi al-tut", tr, compute_metrics(tr / tr.iloc[0] * capital, cash=cash)))

    level = bonferroni_level(tested)
    if eligible is not None:
        scope = (
            f"Evren: geçmiş BIST 100 üyeliği (her gün yalnızca o günkü üyeler), {len(frames)} hisse"
        )
    else:
        scope = f"Evren: BUGÜNKÜ liste, {len(frames)} hisse (survivorship bias içerir; yalnızca karşılaştırma için)"
    lines = [
        f"Dönem: {window[0].date()} – {window[-1].date()} | {scope}",
        f"Komisyon %{base.commission * 100:.2f} + kayma %{base.slippage * 100:.2f} (her yön) | "
        f"nakit: {repr(cash) if cash is not None else 'faizsiz (%0)'}",
    ]
    label = seen_label(window[-1])  # merkez (05.12.2026): the period already seen is information only
    if label:
        lines.insert(1, seen_line(label))
    if excluded:
        lines.append(f"İkinci kaynakta şüpheli, dışarıda ({len(excluded)}): {', '.join(excluded)}")
    if skipped:
        lines.append(f"Verisi yetersiz, dışarıda ({len(skipped)}): {', '.join(skipped)}")
        share = len(skipped) / (len(skipped) + len(frames))
        if eligible is not None and share > MAX_MISSING_SHARE:
            lines.append(
                f"⚠️ Eski üyelerin %{share * 100:.0f}'i verisiz: sonuçlar survivorship bias taşır, güvenilir değil. "
                "Önce: python -m core.market.update --bist100-history"
            )
        elif eligible is not None:
            lines.append("  (işlemden kalkmış eski üyelerin verisi yoksa sonuçlar hâlâ biraz iyimserdir)")

    prices_sha = store_digest()  # VD #10, K-133 (2): the raw store before the holdout (S93 (3))
    index_sha = _index_digest(total_index) if len(total_index) else ""  # history.csv's index_digest too
    lines.append(f"Veri özeti (K-133 (2): ham fiyat deposu, {HOLDOUT_START:%d.%m.%Y} öncesi): sha256 {prices_sha}"
                 + (f" · resmî XU100 getiri endeksi ({len(total_index)} seans): sha256 {index_sha}" if index_sha else "")
                 + (f" · seçenekler: {options}" if options else ""))
    old_lines: list[str] = []
    k134: list[tuple[str, float | None, float | None]] = []  # Y3: the seven rules' old and corrected excess
    k134_names = [name for name, _, _ in rows[:tested]] + ["XU100 al-tut (fiyat endeksi)"]
    uncovered = 0
    lines += [
        "",
        f"{'Strateji':<42} {'Toplam':>9} {'Yıllık':>8} {'MaxDD':>8} {'Sharpe':>6} {'İşlem':>6}  "
        f"XU100 getiri endeksine göre fazla getiri (yıllık, %{level * 100:.1f} GA)",
        # second eye on c91bd5c, item 3: the verdict words keep a bare "XU100" (history.csv stores them unchanged)
        f"{'':<42} {'':>9} {'':>8} {'':>8} {'':>6} {'':>6}  {VERDICT_NOTE}",
    ]
    for name, equity, m in rows:  # every row, the hold rows too (S93 (4)); Bonferroni still counts `tested`
        stats = None
        old = bootstrap_excess(excess_returns(equity, bench["close"]), level=level, seed=seed)
        missing = uncovered_days(total_index, equity.index)
        uncovered, measured = max(uncovered, missing), not missing and not len(broken) and not flat
        if measured:
            stats = bootstrap_excess(excess_returns(equity, total_index), level=level, seed=seed)
        if name in k134_names:
            k134.append((name, old.mean if old else None, stats.mean if stats else None))
        old_lines.append(f"  {name:<40} " + (
            f"{_pct(old.mean)} [{_pct(old.low)}, {_pct(old.high)}] {old.verdict}" if old else "-"))
        test = (
            f"{_pct(stats.mean)} [{_pct(stats.low)}, {_pct(stats.high)}] {stats.verdict}"
            if stats
            else "" if measured else UNMEASURED
        )
        lines.append(
            f"{name:<42} {_pct(m.get('total_return')):>9} {_pct(m.get('cagr')):>8} "
            f"{_pct(m.get('max_drawdown')):>8} {_num(m.get('sharpe')):>6} {m.get('trades', 0)!s:>6}  {test}"
        )
        if records is not None:
            records.append({
                "universe": universe,
                "period_start": window[0].date().isoformat(),
                "period_end": window[-1].date().isoformat(),
                "strategy": name,
                "cagr": m.get("cagr"),
                "max_drawdown": m.get("max_drawdown"),
                "sharpe": m.get("sharpe"),
                "trades": m.get("trades", 0),
                "excess": stats.mean if stats else None,
                "excess_low": stats.low if stats else None,
                "excess_high": stats.high if stats else None,
                "level": level if stats else None,
                "verdict": stats.verdict if stats else "" if measured else UNMEASURED,
                "data_digest": prices_sha,  # VD #10: the prices this table was measured on
                "index_digest": index_sha,  # S93 second eye: the official return index read ("" when none)
                "data_options": options,  # and the --price-fixes / --exclude-suspects files used
                "benchmark": RETURN_INDEX,  # S93 (5): the ölçüt of excess and verdict (measured or not)
                "label": label,  # merkez (05.12.2026): SEEN_PERIOD, the period already seen
                # DUZELTME_ESLEME_2012 item 6: the parameters the official walk-forward chose (its row only)
                "wf_params": wf_params if name == wf_name else "",
                # the old measure, price index (not in history.csv, whose columns are fixed)
                "excess_price": old.mean if old else None,
                "excess_price_low": old.low if old else None,
                "excess_price_high": old.high if old else None,
                "verdict_price": old.verdict if old else "",
            })
    if uncovered:
        where = (f"dönemin {uncovered} seansında yok" if len(total_index)
                 else "yok (resmî gün sonu veri tabanı bulunamadı; resmî veri GitHub'a taşınmaz, ANAYASA Md. 4: "
                      "bu ölçüm yerelde yapılır)")
        lines.append(f"Fazla getiri {UNMEASURED} (K-133 (7)): XU100 getiri endeksi (resmî, K-86) {where}.")
    if len(broken):
        lines.append(f"Fazla getiri {UNMEASURED} (K-134): XU100 getiri endeksinin fiyat endeksine oranı {len(broken)} "
                     f"seansta yuvarlama payından fazla düştü (ilk {broken[0]:%d.%m.%Y}); temettü bu oranı yalnız "
                     "artırır, seri fiyat endeksiyle tutarsız.")
    if ends is not None:
        lines.append(f"Getiri endeksi ÷ fiyat endeksi oranı (Z21 10. soru): ilk ortak seans {ends[0]:%d.%m.%Y} "
                     f"{ends[1]:.6f} · son ortak seans {ends[2]:%d.%m.%Y} {ends[3]:.6f}")
        if flat:
            lines.append(f"Fazla getiri {UNMEASURED} (Z21 10. soru): oran pencerede artmadı (son ≤ ilk).")
    elif len(total_index) and len(official_price):
        lines.append(f"Fazla getiri {UNMEASURED} (Z21 10. soru): pencerede iki endeksin ortak seansı yok.")
    lines += [
        "",
        "Eski ölçüt, yan yana (K-133 (3)): XU100 fiyat endeksine göre fazla getiri. Hisseler temettü dahil, "
        "XU100.IS temettüsüz; temettü verimi fazla getiri görünür (B-007).",
        *old_lines,
        "",
    ]
    failed = [cond for cond, bad in (("kapsam (K-133 (7))", uncovered), ("9. soru (U12)", len(broken)),
                                     ("Z21 10. soru", flat)) if bad]
    lines += k134_lines(k134, ", ".join(failed))

    lines += _basis_lines(rows, xu, window)
    registered, why = registered_trials()  # K-137: from the registry, never by hand
    lines += [
        "",
        f"GA: blok bootstrap güven aralığı (21 seanslık bloklar). {tested} strateji test edildiği için "
        f"Bonferroni düzeltmeli (%{level * 100:.1f}). Aralık tamamen sıfırın üstünde değilse "
        "strateji XU100 getiri endeksini geçmiş sayılmaz.",
        # K-134: the old line stays on the raw return (K-133 (3), old and new side by side); only the corrected DSR
        # is above cash (KARARLAR 28 (8)). Merkez's scope fix, 15.12.2026 23:59.
        overfit.report_line({name: equity for name, equity, _ in rows[:tested]}),
        overfit.corrected_line({name: equity for name, equity, _ in rows[:tested]},
                               registered, len(GRID), why, cash=cash),
        *(_excess_sharpe_lines(rows, wf_cash) if cash is not None else []),
        trust.RESEARCH_FIXED_LINE,  # O2 (c): not the second-source file's age (merkez 16.12.2026)
        "",
    ]
    lines += _robustness_lines(robust, xu, compute_metrics(xu / xu.iloc[0] * capital).get("cagr"), tr,
                               compute_metrics(tr / tr.iloc[0] * capital).get("cagr") if tr is not None else None)
    lines += [
        "",
        "Walk-forward adımları (24 ay eğitim → 6 ay test; XU100 fiyat endeksi ve getiri endeksi):",
    ]
    for s in wf.steps:
        p = s.params
        lines.append(
            f"  {s.test_start.date()} – {s.test_end.date()}: {p['lookback']} gün, "
            f"en iyi {p['top_n']}, rejim {'açık' if p['regime'] else 'kapalı'} "
            f"| eğitim Sharpe {s.train_sharpe:.2f} | test {_pct(s.test_return)} "
            f"| XU100 fiyat {_pct(_window_return(bench['close'], s.test_start, s.test_end))} · getiri "
            + (_pct(_window_return(tr, s.test_start, s.test_end)) if tr is not None else UNMEASURED)
            + (f" | nakit verisi eksik gün: eğitim {s.train_cash_missing_days} · test {s.cash_missing_days}"
               if cash is not None else "")
        )
    if wf.steps and cash is not None:  # merkez 16.12.2026, O3: the steps' totals, training and test apart
        lines.append(
            f"  Walk-forward toplam nakit verisi eksik gün: eğitim {sum(s.train_cash_missing_days for s in wf.steps)} · "
            f"test {sum(s.cash_missing_days for s in wf.steps)} (adım satırlarının toplamı; eğitim pencereleri "
            "örtüşür, aynı gün birden çok sayılabilir)"
        )
    if wf.steps:
        lines.append(
            f"  Walk-forward sınırı {len(wf.steps) - 1}: her sınırda açık pozisyonlar tasfiye edilir, sonraki parça "
            "nakitle başlar; sınır başına en çok bir gidiş-dönüş maliyeti; tasfiyenin sonuca etkisinin "
            "yönü belirsiz (Z69)"  # merkez 16.12.2026 21:21, O2 (d): no direction claimed
            # merkez 16.12.2026, O2 (b): a piece starts a fresh run, whose interest begins from its first close
            + ("; her test parçasının ilk seansında faiz yok (faiz önceki kapanıştan işler)." if cash is not None
               else ".")
        )

    tests = [s.test_return for s in wf.steps]
    if len(tests) > 1:
        beat = sum(s.test_return > _window_return(bench["close"], s.test_start, s.test_end) for s in wf.steps)
        beat_tr = (f"getiri endeksini geçen {sum(s.test_return > _window_return(tr, s.test_start, s.test_end) for s in wf.steps)}"
                   f"/{len(tests)}" if tr is not None else f"getiri endeksine göre {UNMEASURED}")
        best = max(range(len(tests)), key=tests.__getitem__)
        without_best = float(np.prod([1 + r for i, r in enumerate(tests) if i != best]) - 1)
        lines.append(
            f"  XU100 fiyat endeksini geçen pencere {beat}/{len(tests)} · {beat_tr} | "
            f"medyan test {_pct(float(np.median(tests)))} | en iyi pencere hariç toplam {_pct(without_best)}"
        )

    return "\n".join(lines)


def _excess_sharpe_lines(rows, wf_cash=None) -> list[str]:
    """K-134's extra lines with a cash model: the Sharpe above cash per row (the table's Sharpe stays raw), and the
    walk-forward whose choice is the training Sharpe above cash (merkez 16.12.2026, Y4): its test results and steps.
    The official walk-forward choice stays on the raw Sharpe, as on 14.11.2026."""

    parts = [f"{name} {_num(m.get('sharpe_excess'))}" for name, _, m in rows if m.get("sharpe_excess") is not None]
    lines = ["Nakde göre fazla getiriden Sharpe (ek satır, K-134; resmî değer tablodaki ham Sharpe): "
             + " · ".join(parts)]
    if wf_cash is None or not wf_cash.steps:
        return [*lines, "Nakit üstü walk-forward seçimi (ek satır, K-134): adım yok."]
    m = wf_cash.metrics
    lines.append(
        f"Nakit üstü walk-forward seçimi (ek satır, K-134; ölçüt değil, resmî seçim ham Sharpe): test toplam "
        f"{_pct(m.get('total_return'))} · yıllık {_pct(m.get('cagr'))} · nakde göre Sharpe "
        f"{_num(m.get('sharpe_excess'))} · ham Sharpe {_num(m.get('sharpe'))} · MaxDD {_pct(m.get('max_drawdown'))}"
    )
    for s in wf_cash.steps:
        p = s.params
        lines.append(
            f"    {s.test_start.date()} – {s.test_end.date()}: {p['lookback']} gün, en iyi {p['top_n']}, rejim "
            f"{'açık' if p['regime'] else 'kapalı'} | eğitim nakit üstü Sharpe {s.train_sharpe:.2f} | test "
            f"{_pct(s.test_return)}"
        )
    return lines


def _basis_lines(rows, xu: pd.Series, window) -> list[str]:
    """Talimat C: each total also against inflation, the dollar and cash. Extra information only:
    the primary criterion (excess over XU100, RESEARCH_PROGRAM) does not change. `xu` is the price index XU100.IS
    and its row says so (S93 second eye, 03.12.2026, finding 4)."""

    from core.market import macro

    start, end = window[0].date(), window[-1].date()
    try:
        cpi, usd, cash = macro.load_cpi(), macro.load_usdtry(), macro.policy_cash()
    except Exception as exc:  # noqa: BLE001 - the report itself still goes out
        return ["", f"Dört baz hesaplanamadı: {exc}"]
    lines = ["", f"Dört baz, toplam getiri {start:%d.%m.%Y} → {end:%d.%m.%Y} (ek bilgi; birincil ölçüt değişmez):"]
    price_row = ("XU100 fiyat endeksi", xu, {"total_return": float(xu.iloc[-1] / xu.iloc[0] - 1)})
    for name, equity, m in [*rows, price_row]:
        total = m.get("total_return")
        if total is None:
            continue
        line = macro.four_basis(float(total), start, end, cpi=cpi, usd=usd, cash=cash).line()
        lines.append(f"  {name}: {line}")
    return lines


def _robustness_lines(robust, xu: pd.Series, xu_cagr, tr: pd.Series | None = None, tr_cagr=None) -> list[str]:
    """`xu` is the price index XU100.IS; `tr` the XU100 getiri endeksi (None: not measurable). Both are named, and a
    strategy below either one without its best stocks is flagged against that one (S93 (4), K-133 (3))."""

    xu_years = yearly_returns(xu)
    years = list(xu_years.index)
    lines = [
        f"Sağlamlık: yıllara göre getiri ve en kârlı {TOP_EXCLUDED} hisse olmadan yıllık getiri "
        f"(XU100 fiyat endeksi yıllık {_pct(xu_cagr)}; getiri endeksi yıllık "
        f"{_pct(tr_cagr) if tr is not None else UNMEASURED})",
        f"  {'Strateji':<40} " + " ".join(f"{y:>7}" for y in years) + f"  {'5 hisse hariç':>13}  en kârlı hisseler",
        f"  {'XU100 fiyat':<40} " + " ".join(f"{_pct(xu_years.get(y)):>7}" for y in years),
    ]
    if tr is not None:
        tr_years = yearly_returns(tr)
        lines.append(f"  {'XU100 getiri':<40} " + " ".join(f"{_pct(tr_years.get(y)):>7}" for y in years))
    fragile: dict[str, list[str]] = {"fiyat endeksinin": [], "getiri endeksinin": []}
    for name, equity, best, without in robust:
        by_year = yearly_returns(equity)
        cagr = without.get("cagr") if without else None
        for label, bar in (("fiyat endeksinin", xu_cagr), ("getiri endeksinin", tr_cagr if tr is not None else None)):
            if cagr is not None and bar is not None and cagr <= bar:
                fragile[label].append(name)
        lines.append(
            f"  {name:<40} " + " ".join(f"{_pct(by_year.get(y)):>7}" for y in years)
            + f"  {_pct(cagr):>13}  {', '.join(s.removesuffix('.IS') for s in best)}"
        )
    for label, names in fragile.items():
        if names:
            lines.append(
                f"  ⚠️ En kârlı {TOP_EXCLUDED} hisse olmadan XU100 {label} altında: {', '.join(names)}. "
                "Sonuç birkaç hisseye bağlı; tekrarlanabilir bir kural kanıtı değil."
            )
    return lines


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="QuantBIST strategy research")
    parser.add_argument("--start", default=DEFAULT_START)
    parser.add_argument("--end", default=None)
    parser.add_argument("--positions", type=int, default=10)
    parser.add_argument("--cash", default=None, help="none | fixed:0.35 | rate:<csv> | fund:<csv>")
    parser.add_argument(
        "--universe", choices=("pit", "today"), default="pit",
        help="pit: point-in-time BIST 100 members (default); today: today's list (survivorship-biased)",
    )
    parser.add_argument("--records", default=None, help="also append the table rows to this CSV (history)")
    parser.add_argument("--run-date", default=None, help="label of this run in the history (default: now)")
    parser.add_argument("--exclude-suspects", default=None,
                        help="leave out the stocks in this second-source summary (crosscheck --summary)")
    parser.add_argument("--price-fixes", default=None,
                        help="apply one-day close fixes from this CSV (core.market.crosscheck --export)")
    # no option for DSR's registered trials: research_report counts them from the experiment registry (K-137)
    return parser


def main(argv: list[str] | None = None) -> None:
    from core.infrastructure.console import utf8_output

    utf8_output()  # S189: the 18.12 command redirects stdout (cp1254); k134_lines prints signs cp1254 lacks
    args = build_parser().parse_args(argv)

    if args.price_fixes:
        from core.market.corrections import PriceFixGateError, use_price_fixes

        try:
            days = use_price_fixes(args.price_fixes)
        except PriceFixGateError as exc:  # data/price_fix_approvals.csv decides
            print(f"Fiyat düzeltmeleri uygulanmadı: {exc} ({args.price_fixes})")
            return
        print(f"Fiyat düzeltmeleri açık: {days} gün ({args.price_fixes})\n")

    records: list[dict] = []
    print(
        research_report(
            start=args.start,
            end=args.end,
            positions=args.positions,
            cash=parse_cash_option(args.cash),
            universe=args.universe,
            records=records,
            suspects=load_suspects(args.exclude_suspects) if args.exclude_suspects else None,
            options=data_options(args.price_fixes, args.exclude_suspects),
        )
    )
    if args.records:
        from core.backtest.history import append_records

        # VD #10: every row carries the digest of the prices this run measured (the same on each record)
        append_records(records, args.records, run_date=args.run_date,
                       data_digest=records[0]["data_digest"] if records else "")


if __name__ == "__main__":
    main()
