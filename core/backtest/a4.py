"""
QuantBIST
a4: the pre-registered hypotheses of docs/RESEARCH_LOG.md ("a4 ön kaydı", 28.10.2026), judged
exactly as fixed there. Nothing here may be tuned after a result is seen.

    python -m core.backtest.a4 [--records history.csv --run-date ...]

H4 holds every BIST 100 member with equal slots; H5 the 10 with the lowest 60-session median
TL turnover. Both rebalance monthly, Aşama 3 engine and costs. Success (all must hold):
- primary: block-bootstrap interval of the excess return over XU100 entirely above zero,
  Bonferroni level for the 2 registered hypotheses (97.5%);
- gate 1: beats XU100 from both starts (2023-08-01 and 2024-01-02);
- gate 2: still beats XU100 without its 5 most profitable stocks;
- gate 3: maximum drawdown not worse than XU100's;
- H5 only: the primary criterion also holds with doubled costs.

Budget rule (docs/RESEARCH_PROGRAM.md): the screening does not run before 27.04.2027; before
that date `run` loads no prices and computes nothing.

D1 (audit B-009, 6c395fa), K-119 (1) Ç3 ("Ç3'te düzeltilmiş kod hüküm sayılır") and the second eye on
b1ee9b5 (merkez, 03.12.2026, item 7): B-009 is a code bug, so the official H4 and H5 results are computed
on the D1-corrected universe, research._universe("pit") (stocks judged on candles before HOLDOUT_START
only: fewer than 300 such candles out, a jump only in the holdout in). The original universe,
research._universe("pit", holdout_cut=False), the one a4 was registered with, gives an information row
beside each, named with ORIGINAL_SUFFIX and labelled as containing look-ahead (its choice of stocks also
reads holdout candles), with no verdict; its history row's verdict is INFO_VERDICT. This reverses S104 (a)
(712e0a4) for these verdicts only. The criteria above do not change.

Label (merkez, 05.12.2026 and 06.12.2026, K-118): "bilgi (görülmüş dönem)" (history.SEEN_PERIOD) is for rows
that carry no official verdict; a row with an official scan verdict never gets it, because a rejection is binding.
- The information rows (INFO_VERDICT) carry it on every run, the official scan included.
- The H4 and H5 rows carry it on every run but the official scan, the first a4 run that writes to the registered
  history.csv (official_scan). A run without --records cannot be proven official, so it is labelled too.
- A labelled run re-measures the period already seen. Its report says so under "Evren:" and, in place of each
  KARAR line, says only whether the gates would pass (REMEASURE: "kapılar geçerdi" or "kapılar geçmezdi"). Its
  verdict cells are computed as above and never replace the official one; history.compare() shows the official
  verdict beside such a row instead of "karar değişti".

Run note (merkez, 06.12.2026; a4 has no separate run note, so it is kept here): the registered history.csv is
history.csv on the research-results branch. research.yml's a4 step ("a4 pre-registered hypotheses") writes it, with
that branch checked out at results/ and RUN_DATE the run's Istanbul time (YYYY-MM-DD HH:MM):

    python -m core.backtest.a4 --records results/history.csv --run-date "$RUN_DATE"

The first a4 rows this command writes (on or after OPEN_DATE) are the official scan. Every later run, and any run
without --records, is a re-measurement. a4 rows written to any other file are never the official scan, whatever
their label: the code only sees the path it is given.
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path

from core.backtest.engine import BacktestConfig, compute_metrics, run_backtest
from core.backtest.history import PRICE_INDEX, SEEN_PERIOD
from core.backtest.reliability import contribution
from core.backtest.research import _universe, store_digest
from core.backtest.run import load_frames
from core.backtest.stats import bonferroni_level, bootstrap_excess, excess_returns
from core.market.universe import BENCHMARK
from core.strategy.filters import apply_eligibility
from core.strategy.rules import equal_weight_signals, low_turnover_signals

OPEN_DATE = date(2027, 4, 27)
STARTS = ("2023-08-01", "2024-01-02")
HYPOTHESES = 2
TOP_EXCLUDED = 5
COST_MULTIPLIER = 2
# second eye on b1ee9b5 (item 7): the original universe's information row beside the official (D1) one
ORIGINAL_SUFFIX = " [özgün evren, bilgi satırı: ileriye bakış içerir]"
ORIGINAL_NOTE = ("  Bilgi satırı, hüküm değil: özgün evrende hisse seçimi holdout (02.11.2026 ve sonrası) mumlarına da "
                 "bakar, yani ileriye bakış içerir (B-009). Hüküm, düzeltilmiş kodun D1 evreniyle hesaplanan üstteki "
                 "satırdır (K-119 (1) Ç3).")
INFO_VERDICT = "bilgi satırı, hüküm değil (özgün evren, ileriye bakış içerir)"
# merkez (06.12.2026): a labelled run's line in place of KARAR, saying only whether the gates would pass
REMEASURE = "Yeniden ölçüm (bilgi, hüküm değil)"


@dataclass(frozen=True)
class Rule:
    key: str
    name: str
    positions: int
    signals: object  # (frames, eligible) -> signals
    double_cost_gate: bool


H4 = Rule("H4", "A4-H4 Eşit ağırlık (BIST 100 üyeleri, aylık)", 100, equal_weight_signals, False)
H5 = Rule("H5", "A4-H5 Düşük işlem hacmi (60 seans medyan TL hacim, en düşük 10, aylık)", 10,
          lambda frames, eligible: low_turnover_signals(frames, 60, 10, eligible=eligible), True)


def _pct(x) -> str:
    return "-" if x is None or x != x else f"{x * 100:+.1f}%"


def _signals(rule: Rule, frames, eligible):
    return apply_eligibility(rule.signals(frames, eligible), eligible)


def _xu(bench, equity, capital):
    xu = bench["close"].loc[equity.index[0]: equity.index[-1]]
    return compute_metrics(xu / xu.iloc[0] * capital)


def evaluate(rule: Rule, frames, bench, eligible, seed: int = 0) -> dict:
    config = BacktestConfig(max_positions=rule.positions)
    signals = _signals(rule, frames, eligible)
    runs = {s: run_backtest(frames, signals, config, start=s) for s in STARTS}
    main = runs[STARTS[0]]
    level = bonferroni_level(HYPOTHESES)
    stats = bootstrap_excess(excess_returns(main.equity, bench["close"]), level=level, seed=seed)
    xu = {s: _xu(bench, r.equity, config.initial_capital) for s, r in runs.items()}

    best = list(contribution(main.trades).index[:TOP_EXCLUDED])
    rest = {s: df for s, df in frames.items() if s not in best}
    rest_eligible = eligible[[c for c in eligible.columns if c in rest]]
    without = run_backtest(rest, _signals(rule, rest, rest_eligible), config, start=STARTS[0])

    gates = {
        "primary": stats is not None and stats.low > 0,
        "both_starts": all(runs[s].metrics["cagr"] > xu[s]["cagr"] for s in STARTS),
        "without_best": without.metrics["cagr"] > xu[STARTS[0]]["cagr"],
        "drawdown": main.metrics["max_drawdown"] >= xu[STARTS[0]]["max_drawdown"],
    }
    costly = None
    if rule.double_cost_gate:
        expensive = replace(config, commission=config.commission * COST_MULTIPLIER,
                            slippage=config.slippage * COST_MULTIPLIER)
        costly_run = run_backtest(frames, signals, expensive, start=STARTS[0])
        costly = bootstrap_excess(excess_returns(costly_run.equity, bench["close"]), level=level, seed=seed)
        gates["double_cost"] = costly is not None and costly.low > 0
    return {"rule": rule, "runs": runs, "xu": xu, "stats": stats, "level": level, "best": best,
            "without": without.metrics, "costly": costly, "gates": gates}


def report(result: dict, remeasure: bool = False) -> str:
    """The official block (the D1-corrected universe, K-119 (1) Ç3) with its verdict. `remeasure`, a labelled run
    (merkez, 06.12.2026): no KARAR line; REMEASURE says only whether the gates would pass."""

    gates = result["gates"]
    lines = ["", result["rule"].name, *_body(result)]
    if remeasure:  # the same figures and gates, no verdict: the official scan's stays the binding one
        return "\n".join([*lines, "", f"  {REMEASURE}: kapılar {'geçerdi' if all(gates.values()) else 'geçmezdi'}"])
    lines += ["", "  KARAR: " + ("kabul – holdout'a girer, yalnız canlı ölçüm ve sanal hesap (gerçek para yok)"
                                 if all(gates.values()) else "red – kural ayarlanmaz, sonuç RESEARCH_LOG'a yazılır")]
    return "\n".join(lines)


def extra_report(result: dict) -> str:
    """The same rule on the original universe: the same figures and gates, an information row labelled as
    containing look-ahead, with no verdict."""

    return "\n".join(["", result["rule"].name + ORIGINAL_SUFFIX, ORIGINAL_NOTE, *_body(result)])


def _body(result: dict) -> list[str]:
    runs, xu, stats, gates = result["runs"], result["xu"], result["stats"], result["gates"]
    mark = {True: "✓", False: "✗"}
    level = f"%{result['level'] * 100:.1f} GA"
    lines = []
    for start in STARTS:
        m, x = runs[start].metrics, xu[start]
        lines.append(f"  {start}: yıllık {_pct(m['cagr'])} (XU100 fiyat endeksi {_pct(x['cagr'])}), "
                     f"MaxDD {_pct(m['max_drawdown'])} (XU100 fiyat endeksi {_pct(x['max_drawdown'])}), "
                     f"Sharpe {m['sharpe']:.2f}, işlem {m['trades']}")
    lines += [
        f"  XU100 fiyat endeksine göre fazla getiri (yıllık, {level}): {_pct(stats.mean)} [{_pct(stats.low)}, "
        f"{_pct(stats.high)}] {stats.verdict}" if stats
        else f"  XU100 fiyat endeksine göre fazla getiri ({level}): veri yetersiz",
        f"  En kârlı {TOP_EXCLUDED} hisse ({', '.join(s.removesuffix('.IS') for s in result['best'])}) olmadan "
        f"yıllık {_pct(result['without'].get('cagr'))}",
    ]
    costly = result["costly"]
    if "double_cost" in gates:
        lines.append(f"  İki kat maliyetle fazla getiri: {_pct(costly.mean)} [{_pct(costly.low)}, {_pct(costly.high)}]"
                     if costly else "  İki kat maliyetle fazla getiri: veri yetersiz")
    lines += [
        "",
        f"  {mark[gates['primary']]} birincil ölçüt (aralık sıfırın üstünde)",
        f"  {mark[gates['both_starts']]} kapı 1: iki başlangıçta da XU100 fiyat endeksinin üstünde",
        f"  {mark[gates['without_best']]} kapı 2: en kârlı {TOP_EXCLUDED} hisse olmadan XU100 fiyat endeksinin üstünde",
        f"  {mark[gates['drawdown']]} kapı 3: en büyük düşüş XU100 fiyat endeksinden kötü değil",
    ]
    if "double_cost" in gates:
        lines.append(f"  {mark[gates['double_cost']]} kapı 4: iki kat maliyetle de birincil ölçüt tutuyor")
    return lines


def records(result: dict, extra: bool = False) -> list[dict]:
    """The rule's history row; `extra`: the original universe's information row, named with ORIGINAL_SUFFIX and
    with INFO_VERDICT in place of a verdict. The information row has no official verdict, so it carries SEEN_PERIOD
    on every run (merkez, 06.12.2026); run() labels the H4/H5 row unless the run is the official scan."""

    m, s = result["runs"][STARTS[0]].metrics, result["stats"]
    return [{
        "universe": "a4",
        "period_start": result["runs"][STARTS[0]].equity.index[0].date().isoformat(),
        "period_end": result["runs"][STARTS[0]].equity.index[-1].date().isoformat(),
        "strategy": result["rule"].name + (ORIGINAL_SUFFIX if extra else ""), "cagr": m.get("cagr"), "max_drawdown": m.get("max_drawdown"),
        "sharpe": m.get("sharpe"), "trades": m.get("trades", 0), "excess": s.mean if s else None,
        "excess_low": s.low if s else None, "excess_high": s.high if s else None, "level": result["level"],
        "verdict": INFO_VERDICT if extra else (s.verdict if s else "veri yetersiz"),
        "benchmark": PRICE_INDEX,  # S93 (5): judged against XU100.IS as registered (K-133 (4))
        "label": SEEN_PERIOD if extra else "",  # merkez (06.12.2026): the information row on every run
    }]


def official_scan(path: Path | str) -> dict | None:
    """The history.csv row at `path` that shows a4's official scan was made: the first row of universe "a4" that is
    not an information row (INFO_VERDICT), i.e. an H4 or H5 verdict row. The file is only ever appended to, so it is
    the first a4 run's. None when there is none: no file yet, or only other universes' rows, labelled or not.
    merkez (05.12.2026, K-118): a run made after that scan re-measures the period already seen."""

    path = Path(path)
    if not path.exists():
        return None
    with open(path, encoding="utf-8", newline="") as fh:
        return next((row for row in csv.DictReader(fh)
                     if row.get("universe") == "a4" and row.get("verdict") != INFO_VERDICT), None)


def run(today: date, rows: list | None = None, history: Path | str | None = None) -> str:
    """The screening text; before OPEN_DATE only the reason it did not run. `history` is the history.csv the rows
    go to (main's --records). The run is the official scan only when that file holds no a4 verdict row yet
    (official_scan). Otherwise, and without a history (it cannot be proven official), it re-measures the period
    already seen (merkez, 05-06.12.2026, K-118): SEEN_PERIOD in its report and on every row, no KARAR line. The
    information rows carry SEEN_PERIOD on every run (records)."""

    if today < OPEN_DATE:
        return (f"a4 taraması {OPEN_DATE:%d.%m.%Y}'den önce çalıştırılmadı (deneme bütçesi: 6 ayda bir döngü, "
                "docs/RESEARCH_PROGRAM.md). Ön kayıt: docs/RESEARCH_LOG.md \"a4 ön kaydı\".")
    official = official_scan(history) if history else None  # read before main appends this run's rows
    remeasure = not history or official is not None
    label = SEEN_PERIOD if remeasure else ""  # the H4/H5 rows' label: "" only in the official scan
    frames, _, eligible = _universe("pit")  # D1, the corrected code: the official verdict (K-119 (1) Ç3)
    original, _, original_eligible = _universe("pit", holdout_cut=False)  # registered universe: information row
    bench = load_frames([BENCHMARK])[BENCHMARK]
    prices_sha = store_digest()  # VD #10, K-133 (2): the raw price store before the holdout, for history.csv
    lines = ["a4 – ön kayıtlı hipotezler (docs/RESEARCH_LOG.md \"a4 ön kaydı\").",
             "Evren: geçmiş BIST 100 üyeliği | komisyon %0,10 + kayma %0,05 her yön | Bonferroni 2 hipotez"]
    if official is not None:  # the label line says what the run is; the official scan has none
        lines.append(f"Sonuç türü: {label}: a4'ün resmî taraması {official['run_date']} koşusudur; bu koşu aynı "
                     "dönemi yeniden ölçer, resmî kararın yerine geçmez.")
    elif remeasure:  # merkez (06.12.2026): without --records the run cannot be proven official
        lines.append(f"Sonuç türü: {label}: --records olmadan çalıştı, resmî tarama olduğu kanıtlanamaz; bu koşu "
                     "dönemi yeniden ölçer, resmî kararın yerine geçmez.")
    for rule in (H4, H5):
        result = evaluate(rule, frames, bench, eligible)
        info = evaluate(rule, original, bench, original_eligible)
        lines += [report(result, remeasure=remeasure), extra_report(info)]
        if rows is not None:  # the information row keeps the label records() gives it, on every run
            rows += [{**row, "data_digest": prices_sha, "label": label} for row in records(result)]
            rows += [{**row, "data_digest": prices_sha} for row in records(info, extra=True)]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    from core.infrastructure.console import utf8_output
    from core.market.calendar import now_istanbul

    utf8_output()
    parser = argparse.ArgumentParser(description="a4 pre-registered hypotheses")
    parser.add_argument("--records", default=None, help="append the result to this history CSV")
    parser.add_argument("--run-date", default=None)
    args = parser.parse_args(argv)
    rows: list[dict] = []
    print(run(now_istanbul().date(), rows, history=args.records))
    if args.records and rows:
        from core.backtest.history import append_records

        append_records(rows, args.records, run_date=args.run_date, data_digest=rows[0]["data_digest"])  # VD #10


if __name__ == "__main__":
    main()


__all__ = ["H4", "H5", "INFO_VERDICT", "OPEN_DATE", "ORIGINAL_SUFFIX", "REMEASURE", "Rule", "evaluate",
           "extra_report", "official_scan", "records", "report", "run"]
