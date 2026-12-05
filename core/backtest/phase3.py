"""
QuantBIST
Aşama 3: the pre-registered hypotheses, judged exactly as docs/RESEARCH_LOG.md fixed them.

    python -m core.backtest.phase3 [--records history.csv --run-date ...]

H1 (low volatility) holds stocks. H2 (index trend) and H3 (turn of the month) hold XU100 or
cash; under plan change 1 (RESEARCH_LOG, 27.10.2026) cash earns the TCMB policy rate net of
withholding tax, and the verdict must also hold at the policy rate minus 3 points. Nothing
here may be tuned after a result is seen; a failed hypothesis is recorded, not adjusted.

Success (all must hold):
- primary: the block-bootstrap interval of the excess return over XU100 is entirely above
  zero, Bonferroni level for the 3 registered hypotheses;
- gate 1: beats XU100 from both starts (2023-08-01 and 2024-01-02);
- gate 2: H1 still beats XU100 without its 5 most profitable stocks; H2/H3 beat XU100 in at
  least 3 of the 4 calendar years 2023–2026;
- gate 3: its maximum drawdown is not worse than XU100's.

D1 (audit B-009, 6c395fa) and the second eye on b1ee9b5 (merkez, 03.12.2026, item 8): H1's original
universe, research._universe("pit", holdout_cut=False), the one a3 was registered with, leaks (its choice of
stocks also reads holdout candles), and whether the D1-corrected universe (stocks judged on candles before
HOLDOUT_START only) is a3's verdict too is the owner's question in the 18.12 package. Until the owner answers,
no official a3 verdict comes out (judge_h1): the D1 row (D1_SUFFIX) and the original row (ORIGINAL_SUFFIX,
labelled as containing look-ahead) are both shown, and the verdict, in the text and in both history rows, is
PENDING_VERDICT. This reverses S104 (a) (712e0a4) for this verdict only. The criteria and thresholds above do
not change. H2 and H3 hold only XU100 and are not affected. H1's recorded verdict is red, 27.10.2026
(docs/RESEARCH_LOG.md:366, 382). The owner's 18.12 question is whether the corrected measurement replaces it, and
it does not unless a dated decision says so. The PENDING_VERDICT text itself does not change.

Official row (merkez, 06.12.2026, K-118, rule (a); the earlier premise "H1 official = the first run after madde
8" is withdrawn): per hypothesis, its first verdict row in the registered history.csv is the official one
(official_rows): H1's 27.10.2026 09:56 row, H2's and H3's 27.10.2026 13:30 rows. Every later run re-measures that
hypothesis, the first run after the owner's madde 8 answer included: its rows carry SEEN_PERIOD and its report
prints research.remeasure_line ("Yeniden ölçüm (bilgi, hüküm değil): kapılar geçerdi" or "... geçmezdi") in place
of the KARAR line. A run without --records cannot be proven official, so it re-measures every hypothesis. Should
the owner reopen H1 with the corrected universe, that needs its own dated decision, a log note and a code change.
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path

from core.backtest.engine import BacktestConfig, compute_metrics, run_backtest
from core.backtest.history import PRICE_INDEX, SEEN_PERIOD
from core.backtest.reliability import contribution, yearly_returns
from core.backtest.research import _universe, remeasure_line, seen_label, seen_line, store_digest
from core.backtest.run import load_frames
from core.backtest.stats import bonferroni_level, bootstrap_excess, excess_returns
from core.market.universe import BENCHMARK
from core.strategy.filters import apply_eligibility
from core.strategy.rules import index_trend_signals, low_volatility_signals, turn_of_month_signals

STARTS = ("2023-08-01", "2024-01-02")
HYPOTHESES = 3  # registered; Bonferroni level is for all three
POSITIONS = 10
WINDOW = 60
TOP_EXCLUDED = 5
NAME = "A3-H1 Düşük oynaklık (60 seans, en sakin 10, aylık)"
POLICY_RATE = "data/cash/policy_rate.csv"
WITHHOLDING = "data/cash/withholding.csv"
STRICT_SPREAD = 0.03  # plan change 1: the verdict must also hold 3 points below the policy rate
MIN_WINNING_YEARS = 3
# second eye on b1ee9b5 (item 8): H1 on both universes, labelled; no official verdict until the owner decides
D1_SUFFIX = " [D1 evreni, düzeltilmiş kod]"
ORIGINAL_SUFFIX = " [özgün evren, bilgi satırı: ileriye bakış içerir]"
ORIGINAL_NOTE = ("  Bilgi satırı: özgün evrende hisse seçimi holdout (02.11.2026 ve sonrası) mumlarına da bakar, yani "
                 "ileriye bakış içerir (B-009); bu satırdan resmî a3 hükmü çıkmaz.")
PENDING_VERDICT = ("sahip kararını bekliyor (18.12 paketi: a3 için de düzeltilmiş evren hüküm sayılsın mı?); bu "
                   "koşudan resmî a3 hükmü çıkmaz")


@dataclass(frozen=True)
class IndexRule:
    name: str
    signals: object  # benchmark frame -> enter / exit / rank frame


H2 = IndexRule("A3-H2 Endeks trendi (XU100 > 200 seans ort., aylık; değilse nakit)", lambda b: index_trend_signals(b, 200))
H3 = IndexRule("A3-H3 Ay dönümü (son 3 + ilk 3 seans XU100; değilse nakit)", lambda b: turn_of_month_signals(b, 3))


def _pct(x) -> str:
    return "-" if x is None or x != x else f"{x * 100:+.1f}%"


def _label(part: dict) -> str:
    """research.seen_label on the window of the run from the first start (the one the history row gives). Only for a
    row with no official verdict (PENDING_VERDICT or the information row): an official screening verdict, H2's and
    H3's included, gets no label, so a rejection stays binding (merkez, 05.12.2026, task 6). A re-measured
    hypothesis's rows carry SEEN_PERIOD (main; merkez, 06.12.2026)."""

    return seen_label(part["runs"][STARTS[0]].equity.index[-1])


def _hypothesis(name: str) -> str:
    """The registered hypothesis a row belongs to: the first word of its name ("A3-H1", "A3-H2", "A3-H3"), the same
    for its universe and cash variants."""

    return name.split(" ", 1)[0]


def official_rows(path: Path | str) -> dict[str, dict]:
    """The official row of each a3 hypothesis in the history.csv at `path`, by hypothesis (_hypothesis): its first
    verdict row, i.e. the first row of universe "a3" for it whose verdict is a verdict. PENDING_VERDICT is none, and
    an information row (ORIGINAL_SUFFIX) is none either. The file is only ever appended to, so that row is the first
    such run's: in the registered history H1's 27.10.2026 09:56 row, H2's and H3's 27.10.2026 13:30 rows (merkez,
    06.12.2026, rule (a)). Empty when there is no file yet."""

    path = Path(path)
    if not path.exists():
        return {}
    found: dict[str, dict] = {}
    with open(path, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            name, verdict = row.get("strategy") or "", row.get("verdict") or ""
            if row.get("universe") == "a3" and verdict and verdict != PENDING_VERDICT \
                    and not name.endswith(ORIGINAL_SUFFIX):
                found.setdefault(_hypothesis(name), row)
    return found


def remeasured(official: dict | None, name: str) -> bool:
    """This run re-measures the hypothesis of `name`: the registered history.csv already holds its official row
    (official_rows), or the run has no history.csv (`official` None: without --records it cannot be proven
    official). merkez, 06.12.2026, rule (a)."""

    return official is None or _hypothesis(name) in official


def _signals(frames, eligible):
    return apply_eligibility(low_volatility_signals(frames, WINDOW, POSITIONS, eligible=eligible), eligible)


def _xu_curve(bench, equity, capital):
    xu = bench["close"].loc[equity.index[0]: equity.index[-1]]
    return xu / xu.iloc[0] * capital


def _xu(bench, equity, capital):
    return compute_metrics(_xu_curve(bench, equity, capital))


def evaluate(frames, bench, eligible, seed: int = 0) -> dict:
    config = BacktestConfig(max_positions=POSITIONS)
    runs = {s: run_backtest(frames, _signals(frames, eligible), config, start=s) for s in STARTS}
    main = runs[STARTS[0]]
    level = bonferroni_level(HYPOTHESES)
    stats = bootstrap_excess(excess_returns(main.equity, bench["close"]), level=level, seed=seed)
    xu = {s: _xu(bench, r.equity, config.initial_capital) for s, r in runs.items()}

    best = list(contribution(main.trades).index[:TOP_EXCLUDED])
    rest = {s: df for s, df in frames.items() if s not in best}
    rest_eligible = eligible[[c for c in eligible.columns if c in rest]]
    without = run_backtest(rest, _signals(rest, rest_eligible), config, start=STARTS[0])

    gates = {
        "primary": stats is not None and stats.low > 0,
        "both_starts": all(runs[s].metrics["cagr"] > xu[s]["cagr"] for s in STARTS),
        "without_best": without.metrics["cagr"] > xu[STARTS[0]]["cagr"],
        "drawdown": main.metrics["max_drawdown"] >= xu[STARTS[0]]["max_drawdown"],
    }
    return {"runs": runs, "xu": xu, "stats": stats, "level": level, "best": best,
            "without": without.metrics, "gates": gates}


def report(result: dict, pending: bool = False, remeasure: bool = False) -> str:
    """The H1 block with its KARAR line (kabul or red from the gates). `pending` (judge_h1; second eye on b1ee9b5,
    item 8): the D1 universe's block, named with D1_SUFFIX, whose KARAR line is PENDING_VERDICT instead.
    `remeasure` (merkez, 06.12.2026, rule (a)): H1 is re-measured, so in place of either KARAR line the block says
    only whether the gates would pass (research.remeasure_line); everything else is as above."""

    gates = result["gates"]
    verdict = PENDING_VERDICT if pending else (
        "kabul – yalnız canlı ölçüme alınır (gerçek para yok)" if all(gates.values())
        else "red – kural ayarlanmaz, sonuç RESEARCH_LOG'a yazılır")
    label = _label(result) if pending else ""  # merkez (05.12.2026): only with no official verdict (task 6)
    lines = [
        "Aşama 3 – ön kayıtlı hipotezler (docs/RESEARCH_LOG.md; H2/H3 nakdi: plan değişikliği 1).",
        f"Evren: geçmiş BIST 100 üyeliği | {POSITIONS} pozisyon | komisyon %0,10 + kayma %0,05 her yön",
        *([seen_line(label)] if label else []),
        "",
        NAME + (D1_SUFFIX if pending else ""),
        *_h1_lines(result),
        "",
        remeasure_line(all(gates.values())) if remeasure else "  KARAR: " + verdict,
    ]
    return "\n".join(lines)


def extra_report(result: dict) -> str:
    """H1 on the original universe: the same figures and gates, an information row labelled as containing
    look-ahead, with no KARAR line (second eye on b1ee9b5, item 8)."""

    return "\n".join(["", NAME + ORIGINAL_SUFFIX, ORIGINAL_NOTE, *_h1_lines(result)])


def judge_h1(bench, remeasure: bool = False) -> tuple[str, list[dict]]:
    """H1 on the D1-corrected universe and on the original one, the one a3 was registered with (it leaks, B-009):
    both labelled, and no official verdict until the owner decides (PENDING_VERDICT; 18.12 package). The report
    text and the history rows, the D1 row first. `remeasure`: the registered history already holds H1's official
    row (main), so the D1 block prints the remeasure line in place of its KARAR line."""

    frames, _, eligible = _universe("pit")
    corrected = evaluate(frames, bench, eligible)
    frames, _, eligible = _universe("pit", holdout_cut=False)
    original = evaluate(frames, bench, eligible)
    return (report(corrected, pending=True, remeasure=remeasure) + "\n" + extra_report(original),
            records(corrected, pending=True) + records(original, extra=True))


def _h1_lines(result: dict) -> list[str]:
    runs, xu, stats, gates = result["runs"], result["xu"], result["stats"], result["gates"]
    mark = {True: "✓", False: "✗"}
    lines = []
    for start in STARTS:
        m, x = runs[start].metrics, xu[start]
        lines.append(f"  {start}: yıllık {_pct(m['cagr'])} (XU100 fiyat endeksi {_pct(x['cagr'])}), "
                     f"MaxDD {_pct(m['max_drawdown'])} (XU100 fiyat endeksi {_pct(x['max_drawdown'])}), "
                     f"Sharpe {m['sharpe']:.2f}, işlem {m['trades']}")
    level = f"%{result['level'] * 100:.1f} GA"
    lines += [
        f"  XU100 fiyat endeksine göre fazla getiri (yıllık, {level}): {_pct(stats.mean)} [{_pct(stats.low)}, "
        f"{_pct(stats.high)}] {stats.verdict}" if stats
        else f"  XU100 fiyat endeksine göre fazla getiri ({level}): veri yetersiz",
        f"  En kârlı {TOP_EXCLUDED} hisse ({', '.join(s.removesuffix('.IS') for s in result['best'])}) olmadan "
        f"yıllık {_pct(result['without'].get('cagr'))}",
        "",
        f"  {mark[gates['primary']]} birincil ölçüt (aralık sıfırın üstünde)",
        f"  {mark[gates['both_starts']]} kapı 1: iki başlangıçta da XU100 fiyat endeksinin üstünde",
        f"  {mark[gates['without_best']]} kapı 2: en kârlı {TOP_EXCLUDED} hisse olmadan XU100 fiyat endeksinin üstünde",
        f"  {mark[gates['drawdown']]} kapı 3: en büyük düşüş XU100 fiyat endeksinden kötü değil",
    ]
    return lines


def _judge_index(rule: IndexRule, bench, cash, seed: int) -> dict:
    frames = {BENCHMARK: bench}
    signals = {BENCHMARK: rule.signals(bench)}
    config = BacktestConfig(max_positions=1, cash=cash)
    runs = {s: run_backtest(frames, signals, config, start=s) for s in STARTS}
    main = runs[STARTS[0]]
    stats = bootstrap_excess(excess_returns(main.equity, bench["close"]), level=bonferroni_level(HYPOTHESES), seed=seed)
    xu = {s: _xu(bench, r.equity, config.initial_capital) for s, r in runs.items()}
    ours = yearly_returns(main.equity)
    theirs = yearly_returns(_xu_curve(bench, main.equity, config.initial_capital))
    wins = int(sum(ours[y] > theirs[y] for y in ours.index if y in theirs.index))
    gates = {
        "primary": stats is not None and stats.low > 0,
        "both_starts": all(runs[s].metrics["cagr"] > xu[s]["cagr"] for s in STARTS),
        "years": wins >= MIN_WINNING_YEARS,
        "drawdown": main.metrics["max_drawdown"] >= xu[STARTS[0]]["max_drawdown"],
    }
    return {"runs": runs, "xu": xu, "stats": stats, "gates": gates, "years": (wins, len(ours))}


def evaluate_index(rule: IndexRule, bench, cash, strict_cash, zero_cash_too: bool = False, seed: int = 0) -> dict:
    """H2/H3: judged with the policy-rate cash, and again with the stricter cash (both must pass).
    With zero_cash_too, also run with 0% cash, for information only."""

    main = _judge_index(rule, bench, cash, seed)
    strict = _judge_index(rule, bench, strict_cash, seed)
    zero = _judge_index(rule, bench, None, seed) if zero_cash_too else None
    return {**main, "rule": rule, "level": bonferroni_level(HYPOTHESES), "strict": strict,
            "strict_gates": strict["gates"], "zero": zero}


def _index_lines(label: str, part: dict) -> list[str]:
    lines = [f"  [{label}]"]
    for start in STARTS:
        m, x = part["runs"][start].metrics, part["xu"][start]
        lines.append(f"    {start}: yıllık {_pct(m['cagr'])} (XU100 {_pct(x['cagr'])}), MaxDD {_pct(m['max_drawdown'])} "
                     f"(XU100 {_pct(x['max_drawdown'])}), Sharpe {m['sharpe']:.2f}, işlem {m['trades']}, "
                     f"piyasada %{m.get('exposure', 0.0) * 100:.0f}")
    stats = part["stats"]
    lines.append(f"    fazla getiri: {_pct(stats.mean)} [{_pct(stats.low)}, {_pct(stats.high)}] {stats.verdict}"
                 if stats else "    fazla getiri: veri yetersiz")
    lines.append(f"    XU100'ün üstünde kalınan takvim yılı: {part['years'][0]}/{part['years'][1]}")
    return lines


def report_index(result: dict, remeasure: bool = False) -> str:
    """The H2 or H3 block with its KARAR line; `remeasure` (merkez, 06.12.2026, rule (a)): the hypothesis is
    re-measured, so in place of the KARAR line the block says only whether the gates would pass."""

    mark = {True: "✓", False: "✗"}
    names = {"primary": "birincil ölçüt (aralık sıfırın üstünde)", "both_starts": "kapı 1: iki başlangıçta da XU100'ün üstünde",
             "years": f"kapı 2: en az {MIN_WINNING_YEARS} takvim yılında XU100'ün üstünde",
             "drawdown": "kapı 3: en büyük düşüş XU100'den kötü değil"}
    lines = ["", result["rule"].name,
             f"  Fazla getiri aralığı yıllık, %{result['level'] * 100:.1f} GA (Bonferroni, 3 hipotez)"]
    lines += _index_lines("nakit: politika faizi, stopajlı", result)
    lines += _index_lines("nakit: politika faizi − 3 puan, stopajlı", result["strict"])
    if result["zero"] is not None:
        z = result["zero"]["runs"][STARTS[0]].metrics
        lines.append(f"  [bilgi: nakit %0] {STARTS[0]}: yıllık {_pct(z['cagr'])}, MaxDD {_pct(z['max_drawdown'])}")
    lines.append("")
    for key, text in names.items():
        lines.append(f"  {mark[result['gates'][key]]}/{mark[result['strict_gates'][key]]} {text}  (politika / −3 puan)")
    accepted = all(result["gates"].values()) and all(result["strict_gates"].values())
    if remeasure:  # the same figures and gates, no verdict: the official row's stays the binding one
        return "\n".join([*lines, "", remeasure_line(accepted)])
    lines += ["", "  KARAR: " + ("kabul – yalnız canlı ölçüme alınır (gerçek para yok)" if accepted
                                 else "red – kural ayarlanmaz, sonuç RESEARCH_LOG'a yazılır")]
    return "\n".join(lines)


def index_records(result: dict) -> list[dict]:
    rows = []
    for part, suffix in ((result, ""), (result["strict"], " [nakit −3 puan]")):
        m, s = part["runs"][STARTS[0]].metrics, part["stats"]
        rows.append({
            "universe": "a3",
            "period_start": part["runs"][STARTS[0]].equity.index[0].date().isoformat(),
            "period_end": part["runs"][STARTS[0]].equity.index[-1].date().isoformat(),
            "strategy": result["rule"].name + suffix, "cagr": m.get("cagr"), "max_drawdown": m.get("max_drawdown"),
            "sharpe": m.get("sharpe"), "trades": m.get("trades", 0), "excess": s.mean if s else None,
            "excess_low": s.low if s else None, "excess_high": s.high if s else None, "level": result["level"],
            "verdict": s.verdict if s else "veri yetersiz",
            "benchmark": PRICE_INDEX,  # S93 (5): judged against XU100.IS as registered (K-133 (4))
            # no label: the official screening verdict stays binding (merkez, 05.12.2026, task 6); main labels both
            # rows when the run re-measures the hypothesis (rule (a), 06.12.2026)
        })
    return rows


def records(result: dict, extra: bool = False, pending: bool = False) -> list[dict]:
    """The H1 history row. judge_h1 (second eye on b1ee9b5, item 8): `pending`, the D1 universe's row (D1_SUFFIX);
    `extra`, the original universe's row (ORIGINAL_SUFFIX); both with PENDING_VERDICT in place of a verdict."""

    m, s = result["runs"][STARTS[0]].metrics, result["stats"]
    return [{
        "universe": "a3",
        "period_start": result["runs"][STARTS[0]].equity.index[0].date().isoformat(),
        "period_end": result["runs"][STARTS[0]].equity.index[-1].date().isoformat(),
        "strategy": NAME + (ORIGINAL_SUFFIX if extra else D1_SUFFIX if pending else ""), "cagr": m.get("cagr"), "max_drawdown": m.get("max_drawdown"), "sharpe": m.get("sharpe"),
        "trades": m.get("trades", 0), "excess": s.mean if s else None, "excess_low": s.low if s else None,
        "excess_high": s.high if s else None, "level": result["level"],
        "verdict": PENDING_VERDICT if extra or pending else (s.verdict if s else "veri yetersiz"),
        "benchmark": PRICE_INDEX,  # S93 (5): judged against XU100.IS as registered (K-133 (4))
        "label": _label(result) if extra or pending else "",  # only with no official verdict (task 6)
    }]


def main(argv: list[str] | None = None) -> None:
    from core.infrastructure.console import utf8_output

    utf8_output()
    parser = argparse.ArgumentParser(description="Aşama 3 pre-registered hypotheses")
    parser.add_argument("--records", default=None, help="append the result to this history CSV")
    parser.add_argument("--run-date", default=None)
    args = parser.parse_args(argv)
    # merkez (06.12.2026, rule (a)): read before anything is appended; None without --records (see remeasured)
    official = official_rows(args.records) if args.records else None

    from core.backtest.cash import load_rate_series

    bench = load_frames([BENCHMARK])[BENCHMARK]
    # both universes, labelled; no official verdict until the owner decides (item 8)
    text, rows = judge_h1(bench, remeasure=remeasured(official, NAME))
    print(text)
    cash = load_rate_series(POLICY_RATE, WITHHOLDING)
    strict = load_rate_series(POLICY_RATE, WITHHOLDING, spread=STRICT_SPREAD)
    for rule in (H2, H3):
        index_result = evaluate_index(rule, bench, cash, strict, zero_cash_too=True)
        again = remeasured(official, rule.name)
        print(report_index(index_result, remeasure=again))
        index_rows = index_records(index_result)
        rows += [{**row, "label": SEEN_PERIOD} for row in index_rows] if again else index_rows
    if args.records:
        from core.backtest.history import append_records

        # VD #10, K-133 (2): the raw price store before the holdout (S93 (3)), on every row
        append_records(rows, args.records, run_date=args.run_date, data_digest=store_digest())


if __name__ == "__main__":
    main()


__all__ = ["D1_SUFFIX", "H2", "H3", "IndexRule", "ORIGINAL_SUFFIX", "PENDING_VERDICT", "evaluate", "evaluate_index",
           "extra_report", "index_records", "judge_h1", "official_rows", "records", "remeasured", "report",
           "report_index"]
