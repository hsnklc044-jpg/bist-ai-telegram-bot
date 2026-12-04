"""
QuantBIST
S4 live first decision and the S5 notice (DECISIONS K-93, pre-registered 18.11.2026).

    (1) The first evening on which all five technical views of the daily report (source "daily") are
        mature at the 5-session horizon, each view gets the unchanged `forward._verdict`. The decision
        is written once to logs/s4_ilk_karar.json and never rewritten.
    (2) The same evening a RESEARCH_LOG draft (template below) goes to logs/research_log_taslak/;
        the bot never writes into docs/, the robot copies it on a branch.
    (4) S5 threshold: a mature view whose 99% interval (Bonferroni, 5 views) of the mean excess after
        the round-trip cost is above 0. The bot then writes one Telegram notice with the evidence
        and opens nothing: no setting, book or level changes.

K-141 (pre-registered 04.12.2026, before any mature result): the notice also needs the same records to beat TL
cash. For each record, its return minus cash (TCMB policy rate net of withholding, `macro.policy_cash`, the
research's series) over the same sessions, scored by forward's own entry/exit rule with XU100 replaced by a cash
level series (`cash_bars`); the 99% lower bound of that mean after cost must also be above 0. Not mature, or no
cash series: not measured, no notice. The S4 verdict (1) stays on XU100 alone.

No new threshold for (1): MIN_DAYS, MIN_PERIODS and the 95% interval are the forward module's own.

B-002 (audit 28.11.2026): the decision and the notice files are still written once; their messages wait in
logs/s4_bekleyen_bildirim.json until the bot sent them (`pending`, `mark_sent`), apart from the records.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from core.config.paths import LOG_DIR
from core.config.trading import COMMISSION, SLIPPAGE
from core.reports.forward import SYSTEMATIC, T95, VIEW_ORDER, _drift, _verdict, summarize

PRIMARY_HORIZON = 5
ROUND_TRIP_COST = 2 * (COMMISSION + SLIPPAGE)  # 0.30%
# two-sided 99% Student t by degrees of freedom 1..30; above 30, 2.576
T99 = (63.657, 9.925, 5.841, 4.604, 4.032, 3.707, 3.499, 3.355, 3.250, 3.169, 3.106, 3.055, 3.012, 2.977,
       2.947, 2.921, 2.898, 2.878, 2.861, 2.845, 2.831, 2.819, 2.807, 2.797, 2.787, 2.779, 2.771, 2.763,
       2.756, 2.750)
DECISION_FILE = LOG_DIR / "s4_ilk_karar.json"
DRAFT_DIR = LOG_DIR / "research_log_taslak"
NOTICE_FILE = LOG_DIR / "s5_bildirim.json"
PENDING_FILE = LOG_DIR / "s4_bekleyen_bildirim.json"  # B-002: the messages Telegram has not taken yet
RULE = "K-93 (1)"
S5_RULE = "K-93 (4) + K-141"
TRIALS = 14  # 9 earlier rules (RESEARCH_LOG) + 5 live views (K-93 (4)); K-141 adds no trial
KEYS = ["source", "view", "day", "horizon", "symbol"]  # one scored record (score_log)


def _t(table: tuple[float, ...], df: int, far: float) -> float:
    return table[df - 1] if 1 <= df <= len(table) else far


def _low99_after_cost(stats) -> float:
    """The 99% lower bound of the mean after cost, on the same independent days as the 95% interval."""

    k = stats.periods or 0
    if k < 2 or math.isnan(stats.high):
        return float("nan")
    se = (stats.high - stats.mean) / _t(T95, k - 1, 1.96)
    return stats.mean - ROUND_TRIP_COST - _t(T99, k - 1, 2.576) * se


def cash_bars(bars: Callable[[str], pd.DataFrame], cash, start=None) -> Callable[[str], pd.DataFrame]:
    """K-141: `bars` for `forward.score_log` with XU100 replaced by TL cash, so a record's "excess" becomes its
    return minus cash over the same sessions under forward's own entry/exit rule (one definition, B-031).
    The cash level moves from one XU100 session to the next by `cash.growth` (calendar days, `cash.py`); open and
    close are the same level, so entry open to exit close earns the nights (entry, exit]. Without a cash series
    the frame is empty and no record is scored ("not measured")."""

    from core.market.universe import BENCHMARK

    def wrapped(symbol: str) -> pd.DataFrame:
        if symbol != BENCHMARK:
            return bars(symbol)
        index = bars(BENCHMARK).index
        if start is not None:
            index = index[index >= pd.Timestamp(start)]
        if cash is None or len(index) == 0:
            return pd.DataFrame({"open": [], "close": []}, index=index[:0], dtype=float)
        level, levels = 1.0, [1.0]
        for prev, day in zip(index[:-1], index[1:]):
            level *= cash.growth(prev, day).factor
            levels.append(level)
        series = pd.Series(levels, index=index, dtype=float)
        return pd.DataFrame({"open": series, "close": series})

    return wrapped


def with_cash(scored: pd.DataFrame, cash_scored: pd.DataFrame) -> pd.DataFrame:
    """`scored` with a `vs_cash` column: the same record's return minus TL cash (K-141); NaN where unscored."""

    if scored.empty or cash_scored.empty:
        return scored.assign(vs_cash=float("nan"))
    right = cash_scored.rename(columns={"excess": "vs_cash"})[KEYS + ["vs_cash"]]
    return scored.merge(right, on=KEYS, how="left")


def _cash_stats(rows: pd.DataFrame):
    """The vs-cash summary of one view's rows, None when there is nothing to summarize."""

    if "vs_cash" not in rows:
        return None
    rows = rows.dropna(subset=["vs_cash"])
    return summarize(rows.assign(excess=rows["vs_cash"])) if not rows.empty else None


def first_decision(scored: pd.DataFrame, reference: dict,
                   reasons: Callable[[pd.DataFrame, dict], list[str]] | None = None) -> dict | None:
    """The decision once all five views are mature at the primary horizon; None before."""

    if scored.empty:
        return None
    part = scored[(scored["source"] == SYSTEMATIC) & (scored["horizon"] == PRIMARY_HORIZON)]
    views = []
    for view in VIEW_ORDER:
        rows = part[part["view"] == view]
        stats = summarize(rows)
        if stats is None or not stats.mature:
            return None
        ref = reference.get((view, PRIMARY_HORIZON))
        drift = _drift(stats, ref).replace(" → ", "", 1)
        cash = _cash_stats(rows)
        views.append({
            "view": view, "verdict": _verdict(stats), "mean": stats.mean, "low": stats.low, "high": stats.high,
            "days": stats.days, "periods": stats.periods, "records": stats.records, "hit_rate": stats.hit_rate,
            "low99_after_cost": _low99_after_cost(stats),
            "mean_vs_cash": cash.mean if cash else None,
            "low99_vs_cash_after_cost": _low99_after_cost(cash) if cash and cash.mature else float("nan"),
            "reference": ref["mean"] if ref else None,
            "drift": drift, "reasons": (reasons(rows, ref) if reasons and ref and "sapma" in drift else []),
        })
    return {"rule": RULE, "horizon": PRIMARY_HORIZON, "views": views,
            "first_day": str(part["day"].min()), "last_day": str(part["day"].max())}


def _beats_cash(view: dict) -> bool:
    """K-141; NaN (not measured, or a decision written before K-141) never passes."""

    return view.get("low99_vs_cash_after_cost", float("nan")) > 0


def s5_passing(decision: dict | None) -> list[dict]:
    """K-93 (4) and K-141 together: above 0 after cost against XU100 and against TL cash."""

    return [v for v in (decision or {}).get("views", []) if v["low99_after_cost"] > 0 and _beats_cash(v)]


def _xu100_only(decision: dict | None) -> list[dict]:
    """Views that pass K-93 (4) alone but not K-141: shown in the draft, never notified."""

    return [v for v in (decision or {}).get("views", []) if v["low99_after_cost"] > 0 and not _beats_cash(v)]


def _p(x) -> str:
    """The report's own format ("+%1,49"), as in the drift reasons of the same draft (dry run 18.11)."""

    from core.reports.daily import pct

    return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else pct(x, 2)


TEMPLATE = """## {date} – Canlı ölçüm ilk kararı (K-93)

- **Soru:** Günlük raporun 5 teknik görünümü, kayıttan sonraki 5 seansta XU100'den farklı mı?
- **Veri:** `data/signal_log.csv` kaynak `daily`, kayıt günleri {first_day} – {last_day}; giriş ertesi açılış, \
çıkış 5. seans kapanışı, XU100 aynı seanslar (`core.reports.forward`). İleri veri; holdout'a dokunulmadı.
- **Ölçüt (K-93 (1), değişmedi):** `forward._verdict`: en az {min_days} gün ve {min_periods} bağımsız dönem; \
%95 aralık 0'ın üstünde "geçiyor", altında "gerisinde", içeriyorsa "farkı anlamlı değil". Maliyet öncesi.
- **Sonuç:**
{results}
- **Backtest–canlı sapması (K-30):**
{drift}
- **S5 eşiği (K-93 (4) ve K-141: XU100'e ve TL nakde göre, maliyet %0,30 sonrası %99 alt uç > 0):** {s5}
- **Deneme sayısı:** {trials} (9 önceki kural + 5 canlı görünüm). Sonuca göre ölçüt, ufuk ya da görünüm değiştirilmez.
- **Kaynak:** bot taslağı `logs/research_log_taslak/{file}`; RESEARCH_LOG'a değiştirilmeden taşınır.
"""


def research_log_draft(day: date, decision: dict) -> str:
    from core.reports.forward import MIN_DAYS, MIN_PERIODS

    results = "\n".join(
        f"  - {v['view']}: {_p(v['mean'])} [{_p(v['low'])}, {_p(v['high'])}], {v['days']} gün, "
        f"{v['periods']} bağımsız dönem, isabet %{v['hit_rate'] * 100:.0f} → {v['verdict']}; "
        f"TL nakde göre (K-141, bilgi) {_p(v.get('mean_vs_cash'))}"
        for v in decision["views"])
    drift = "\n".join(
        f"  - {v['view']}: geçmiş {_p(v['reference'])} → {v['drift'] or 'referans yok'}"
        + "".join(f"\n    - neden? {r}" for r in v["reasons"])
        for v in decision["views"])
    passing = s5_passing(decision)
    s5 = ", ".join(f"{v['view']} (XU100 {_p(v['low99_after_cost'])}, nakit {_p(v['low99_vs_cash_after_cost'])})"
                   for v in passing) or "geçen görünüm yok"
    half = _xu100_only(decision)
    if half:
        s5 += "; XU100'ü geçip nakdi geçemeyen: " + ", ".join(
            f"{v['view']} (nakit {_p(v.get('low99_vs_cash_after_cost'))})" for v in half)
    def dmy(text: str) -> str:
        return f"{date.fromisoformat(str(text)[:10]):%d.%m.%Y}"

    return TEMPLATE.format(date=f"{day:%d.%m.%Y}", first_day=dmy(decision["first_day"]),
                           last_day=dmy(decision["last_day"]),
                           min_days=MIN_DAYS, min_periods=MIN_PERIODS, results=results, drift=drift, s5=s5,
                           trials=TRIALS, file=f"{day:%Y-%m-%d}_canli_ilk_karar.md")


def _decision_text(day: date, decision: dict) -> str:
    lines = [f"📏 S4 canlı ölçüm: ilk karar ({day:%d.%m.%Y}, K-93, 5 seans, maliyet öncesi)"]
    lines += [f"• {v['view']}: {_p(v['mean'])} [{_p(v['low'])}, {_p(v['high'])}] → {v['verdict']}"
              for v in decision["views"]]
    lines.append("Karar bir kez yazıldı (logs/s4_ilk_karar.json); RESEARCH_LOG taslağı hazır. "
                 "Ölçümdür, yatırım önerisi değildir.")
    return "\n".join(lines)


def _notice_text(day: date, passing: list[dict]) -> str:
    lines = [f"🔔 Kural anlamlı çıktı (K-93 (4) ve K-141, {day:%d.%m.%Y}): maliyet (%0,30 gidiş-dönüş) düşüldükten "
             "sonra %99 güven aralığının alt ucu hem XU100'e hem TL nakde (politika faizi, stopajlı) göre 0'ın üstünde."]
    lines += [f"• {v['view']}: XU100'e göre ortalama {_p(v['mean'])}, %99 alt uç {_p(v['low99_after_cost'])}; "
              f"nakde göre ortalama {_p(v['mean_vs_cash'])}, %99 alt uç {_p(v['low99_vs_cash_after_cost'])}; "
              f"{v['days']} gün, {v['periods']} bağımsız dönem" for v in passing]
    lines.append("Kanıt: logs/s4_ilk_karar.json ve logs/s5_bildirim.json. Bu yalnız bildirimdir: hiçbir şey açılmadı, "
                 "hiçbir ayar değişmedi. S5 kullanıcı kararıdır ve S4'ün tamamen kapanmasını gerektirir. "
                 "Yatırım önerisi değildir.")
    return "\n".join(lines)


def _write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    tmp.replace(path)


def check(day: date, scored: pd.DataFrame, reference: dict, decision: Path = DECISION_FILE,
          drafts: Path = DRAFT_DIR, notice: Path = NOTICE_FILE,
          reasons: Callable[[pd.DataFrame, dict], list[str]] | None = None) -> list[str]:
    """Evening check: messages to send (the first decision once, the S5 notice once); [] otherwise."""

    current = first_decision(scored, reference, reasons)
    if current is None:
        return []
    messages = []
    if not decision.exists():
        _write(decision, {"date": day.isoformat(), **current})
        drafts.mkdir(parents=True, exist_ok=True)
        (drafts / f"{day:%Y-%m-%d}_canli_ilk_karar.md").write_text(research_log_draft(day, current),
                                                                   encoding="utf-8", newline="\n")
        messages.append(_decision_text(day, current))
    passing = s5_passing(current)
    if passing and not notice.exists():
        _write(notice, {"date": day.isoformat(), "rule": S5_RULE, "views": passing})
        messages.append(_notice_text(day, passing))
    return messages


def _waiting(path: Path) -> list[str]:
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    except (OSError, ValueError):
        return []


def pending(messages: list[str], path: Path | None = None) -> list[str]:
    """B-002: tonight's new messages added to the ones Telegram has not taken yet; all of them, oldest first.
    A message leaves the list only through mark_sent, so one that could not be sent goes the next evening."""

    path = path or PENDING_FILE
    waiting = _waiting(path)
    new = [m for m in messages if m not in waiting]
    if new:
        _write(path, waiting + new)
    return waiting + new


def mark_sent(message: str, path: Path | None = None) -> None:
    """B-002: the bot calls this after Telegram took the message."""

    path = path or PENDING_FILE
    waiting = _waiting(path)
    if message in waiting:
        waiting.remove(message)
        _write(path, waiting)


def run(day: date) -> list[str]:
    """Live wiring: the signal log scored as /performans scores it, with the backtest reference, and scored a
    second time against TL cash (K-141; the same bars, read once). B-002: every message still waiting for
    Telegram, not only tonight's (`pending`)."""

    from core.backtest.expectations import load as load_expectations
    from core.market.macro import policy_cash
    from core.reports.forward import _drift_reasons, adjusted_bars, score_log

    cache: dict[str, pd.DataFrame] = {}

    def bars(symbol: str) -> pd.DataFrame:
        if symbol not in cache:
            cache[symbol] = adjusted_bars(symbol)
        return cache[symbol]

    scored = score_log(horizons=(PRIMARY_HORIZON,), bars=bars)
    start = None if scored.empty else min(scored["day"]) - timedelta(days=10)
    cash_scored = score_log(horizons=(PRIMARY_HORIZON,), bars=cash_bars(bars, policy_cash(), start))
    return pending(check(day, with_cash(scored, cash_scored), load_expectations(),
                         reasons=lambda rows, ref: _drift_reasons(rows, ref, adjusted_bars)))


__all__ = ["DECISION_FILE", "DRAFT_DIR", "NOTICE_FILE", "PENDING_FILE", "PRIMARY_HORIZON", "ROUND_TRIP_COST", "S5_RULE",
           "T99", "TEMPLATE", "cash_bars", "check", "first_decision", "mark_sent", "pending", "research_log_draft", "run",
           "s5_passing", "with_cash"]
