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

No new threshold for (1): MIN_DAYS, MIN_PERIODS and the 95% interval are the forward module's own.

B-002 (audit 28.11.2026): the decision and the notice files are still written once; their messages wait in
logs/s4_bekleyen_bildirim.json until the bot sent them (`pending`, `mark_sent`), apart from the records.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from datetime import date
from pathlib import Path

import pandas as pd

from core.config.paths import LOG_DIR
from core.config.trading import COMMISSION, SLIPPAGE
from core.reports.forward import (
    SYSTEMATIC,
    T95,
    VIEW_ORDER,
    _drift,
    _verdict,
    not_finite_lines,
    summarize,
)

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
TRIALS = 14  # 9 earlier rules (RESEARCH_LOG) + 5 live views (K-93 (4))


def _t(table: tuple[float, ...], df: int, far: float) -> float:
    return table[df - 1] if 1 <= df <= len(table) else far


def _low99_after_cost(stats) -> float:
    """The 99% lower bound of the mean after cost, on the same independent days as the 95% interval."""

    k = stats.periods or 0
    if k < 2 or math.isnan(stats.high):
        return float("nan")
    se = (stats.high - stats.mean) / _t(T95, k - 1, 1.96)
    return stats.mean - ROUND_TRIP_COST - _t(T99, k - 1, 2.576) * se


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
        views.append({
            "view": view, "verdict": _verdict(stats), "mean": stats.mean, "low": stats.low, "high": stats.high,
            "days": stats.days, "periods": stats.periods, "records": stats.records, "hit_rate": stats.hit_rate,
            "low99_after_cost": _low99_after_cost(stats), "reference": ref["mean"] if ref else None,
            "drift": drift, "reasons": (reasons(rows, ref) if reasons and ref and "sapma" in drift else []),
        })
        if stats.not_finite:  # S105: nothing was computed for this view; every such row is kept
            views[-1]["not_finite"] = list(stats.not_finite)
    return {"rule": RULE, "horizon": PRIMARY_HORIZON, "views": views,
            "first_day": str(part["day"].min()), "last_day": str(part["day"].max())}


def s5_passing(decision: dict | None) -> list[dict]:
    return [v for v in (decision or {}).get("views", []) if v["low99_after_cost"] > 0]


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
- **S5 eşiği (K-93 (4), maliyet %0,30 sonrası %99 alt uç > 0):** {s5}
- **Deneme sayısı:** {trials} (9 önceki kural + 5 canlı görünüm). Sonuca göre ölçüt, ufuk ya da görünüm değiştirilmez.
- **Kaynak:** bot taslağı `logs/research_log_taslak/{file}`; RESEARCH_LOG'a değiştirilmeden taşınır.
"""


def research_log_draft(day: date, decision: dict) -> str:
    from core.reports.forward import MIN_DAYS, MIN_PERIODS

    results = "\n".join(
        f"  - {v['view']}: {v['verdict']}, {v['days']} gün, {v['periods']} bağımsız dönem"  # S105: no number
        + "".join(f"\n    - sonlu değil: {r}" for r in v["not_finite"])
        if v.get("not_finite") else
        f"  - {v['view']}: {_p(v['mean'])} [{_p(v['low'])}, {_p(v['high'])}], {v['days']} gün, "
        f"{v['periods']} bağımsız dönem, isabet %{v['hit_rate'] * 100:.0f} → {v['verdict']}"
        for v in decision["views"])
    drift = "\n".join(
        f"  - {v['view']}: geçmiş {_p(v['reference'])} → "
        f"{v['drift'] or ('ölçülemedi' if v.get('not_finite') else 'referans yok')}"
        + "".join(f"\n    - neden? {r}" for r in v["reasons"])
        for v in decision["views"])
    passing = s5_passing(decision)
    s5 = ", ".join(f"{v['view']} ({_p(v['low99_after_cost'])})" for v in passing) or "geçen görünüm yok"
    def dmy(text: str) -> str:
        return f"{date.fromisoformat(str(text)[:10]):%d.%m.%Y}"

    return TEMPLATE.format(date=f"{day:%d.%m.%Y}", first_day=dmy(decision["first_day"]),
                           last_day=dmy(decision["last_day"]),
                           min_days=MIN_DAYS, min_periods=MIN_PERIODS, results=results, drift=drift, s5=s5,
                           trials=TRIALS, file=f"{day:%Y-%m-%d}_canli_ilk_karar.md")


def _decision_text(day: date, decision: dict) -> str:
    lines = [f"📏 S4 canlı ölçüm: ilk karar ({day:%d.%m.%Y}, K-93, 5 seans, maliyet öncesi)"]
    for v in decision["views"]:
        lines.append(f"• {v['view']}: {_p(v['mean'])} [{_p(v['low'])}, {_p(v['high'])}] → {v['verdict']}")
        lines += not_finite_lines(v.get("not_finite", []), "  ")  # S105
    lines.append("Karar bir kez yazıldı (logs/s4_ilk_karar.json); RESEARCH_LOG taslağı hazır. "
                 "Ölçümdür, yatırım önerisi değildir.")
    return "\n".join(lines)


def _notice_text(day: date, passing: list[dict]) -> str:
    lines = [f"🔔 Kural anlamlı çıktı (K-93 (4), {day:%d.%m.%Y}): maliyet (%0,30 gidiş-dönüş) düşüldükten sonra "
             "%99 güven aralığının alt ucu 0'ın üstünde."]
    lines += [f"• {v['view']}: ortalama {_p(v['mean'])}, maliyet sonrası %99 alt uç {_p(v['low99_after_cost'])}, "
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
        _write(notice, {"date": day.isoformat(), "rule": "K-93 (4)", "views": passing})
        messages.append(_notice_text(day, passing))
    return messages


def _waiting(path: Path, level: int = 40) -> list[str] | None:
    """The waiting messages; None when the file exists but could not be read or set aside, so that no caller
    writes over it (merkez 17.12, A5 conditional acceptance). `level` 40 = ERROR: the evening's one line;
    mark_sent passes WARNING so a locked file gives a single ERROR an evening."""
    import logging

    try:
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        if not isinstance(data, list) or not all(isinstance(m, str) for m in data):
            # independent read 17.12: valid JSON of the wrong shape (a dict raised TypeError out of pending(),
            # numbers would have been sent as messages) is a broken file like a cut one
            raise ValueError("S4 waiting file is not a list of strings")
        return data
    except OSError:
        logging.getLogger(__name__).log(level, "S4 bekleyen bildirim dosyası okunamadı, yazılmayacak: %s", path)
        return None
    except ValueError:
        # S169 A5: a broken file was read as [] and the next write replaced it, losing what waited. Keep it aside
        # (the messages can be read from it by hand) and say so in an ERROR line the evening check counts.
        from datetime import datetime

        kept = path.with_name(f"{path.name}.bozuk-{datetime.now():%Y%m%d-%H%M%S}")
        try:
            path.replace(kept)
        except OSError:
            logging.getLogger(__name__).log(level, "S4 bekleyen bildirim dosyası bozuk ve kenara alınamadı, "
                                                   "yazılmayacak: %s", path)
            return None
        logging.getLogger(__name__).error("S4 bekleyen bildirim dosyası bozuk, kenara alındı: %s", kept)
        return []


def _extras(path: Path) -> list[Path]:
    """Independent audit 23.12: side files holding messages the waiting file could not take (see _keep)."""
    if not path.parent.exists():
        return []
    return sorted(p for p in path.parent.glob(f"{path.name}.ek-*") if not p.name.endswith(".tmp"))


def _read_extra(extra: Path) -> list[str]:
    try:
        data = json.loads(extra.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []  # left as it is; nothing writes over it
    return [m for m in data if isinstance(m, str)] if isinstance(data, list) else []


def _keep(messages: list[str], path: Path) -> None:
    """Independent audit 23.12: the first decision and the S5 notice are made once (check writes their files
    first). When the waiting file cannot take tonight's new messages they wait in a dated side file next to it;
    the next evening pending() merges them back. If even that cannot be written, a WARNING names them."""
    import logging
    from datetime import datetime

    if not messages:
        return
    stamp = f"{datetime.now():%Y%m%d-%H%M%S}"
    extra = path.with_name(f"{path.name}.ek-{stamp}")
    n = 1
    while extra.exists():
        n += 1
        extra = path.with_name(f"{path.name}.ek-{stamp}-{n}")
    try:
        _write(extra, messages)
    except OSError:
        logging.getLogger(__name__).warning("S4 bildirimi kenar dosyaya da yazılamadı; yalnız bu akşam gönderilir: "
                                            "%d mesaj", len(messages))


def _forget(message: str, path: Path) -> None:
    """The message leaves every side file that holds it (sent, or set aside); an emptied side file stays as []."""
    import logging

    for extra in _extras(path):
        held = _read_extra(extra)
        if message in held:
            try:
                _write(extra, [m for m in held if m != message])
            except OSError:
                logging.getLogger(__name__).warning("S4 kenar dosyası güncellenemedi: %s", extra.name)


def pending(messages: list[str], path: Path | None = None) -> list[str]:
    """B-002: tonight's new messages added to the ones Telegram has not taken yet; all of them, oldest first.
    A message leaves the list only through mark_sent (or set_aside), so one that could not be sent goes the next
    evening. Independent audit 23.12: this never raises; what the waiting file cannot take waits in a side file."""
    import logging

    path = path or PENDING_FILE
    waiting = _waiting(path)
    extras = _extras(path)
    kept: list[str] = []
    for extra in extras:
        kept += [m for m in _read_extra(extra) if m not in kept]
    known = (waiting or []) + [m for m in kept if m not in (waiting or [])]
    new = [m for m in dict.fromkeys(messages) if m not in known]
    if waiting is None:  # the file stays as it is; tonight's new messages wait in a side file
        _keep(new, path)
        return known + new
    if new or any(m not in waiting for m in kept):
        try:
            _write(path, known + new)
        except OSError:
            logging.getLogger(__name__).error("S4 bekleyen bildirim dosyası yazılamadı; yeni mesajlar kenar "
                                              "dosyada bekliyor: %s", path)
            _keep(new, path)
            return known + new
        for extra in extras:  # merged: emptied, not deleted
            if _read_extra(extra):
                try:
                    _write(extra, [])
                except OSError:
                    logging.getLogger(__name__).warning("S4 kenar dosyası boşaltılamadı: %s", extra.name)
    return known + new


def mark_sent(message: str, path: Path | None = None) -> None:
    """B-002: the bot calls this after Telegram took the message."""

    path = path or PENDING_FILE
    _forget(message, path)
    waiting = _waiting(path, level=30)  # WARNING: pending() already wrote the evening's ERROR line
    if waiting is not None and message in waiting:
        waiting.remove(message)
        try:
            _write(path, waiting)
        except OSError:  # S169 A5: never out of the send loop; the message stays waiting and goes again
            import logging

            logging.getLogger(__name__).exception("S4 bildirimi gönderildi olarak işaretlenemedi")


def set_aside(message: str, error: BaseException, path: Path | None = None) -> None:
    """Merkez 17.12 (A5 condition 2): Telegram refused the message for good (BadRequest); retrying it every evening
    fixes nothing. The text goes word for word to a dated side file next to the waiting list (never cleaned),
    leaves the list, and one ERROR line names the file and the error. If the side file cannot be written the
    message stays waiting: never lost."""
    import logging
    from datetime import datetime

    log = logging.getLogger(__name__)
    path = path or PENDING_FILE
    stamp = f"{datetime.now():%Y%m%d-%H%M%S}"
    kept = path.with_name(f"{path.name}.reddedildi-{stamp}")
    n = 1
    while kept.exists():
        n += 1
        kept = path.with_name(f"{path.name}.reddedildi-{stamp}-{n}")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text(message, encoding="utf-8", newline="\n")
    except OSError:
        log.exception("S4 bildirimi Telegram'ca reddedildi ve kenara yazılamadı; bekleyende kalıyor: %s", error)
        return
    log.error("S4 bildirimi Telegram'ca reddedildi, kenara alındı: %s (%s)", kept.name, error)
    _forget(message, path)
    waiting = _waiting(path, level=30)
    if waiting is not None and message in waiting:
        waiting.remove(message)
        try:
            _write(path, waiting)
        except OSError:
            log.warning("Reddedilen S4 bildirimi bekleyen listeden çıkarılamadı: %s", path)


def run(day: date) -> list[str]:
    """Live wiring: the signal log scored as /performans scores it, with the backtest reference.
    B-002: every message still waiting for Telegram, not only tonight's (`pending`)."""

    from core.backtest.expectations import load as load_expectations
    from core.reports.forward import _drift_reasons, adjusted_bars, score_log

    scored = score_log(horizons=(PRIMARY_HORIZON,))
    return pending(check(day, scored, load_expectations(),
                         reasons=lambda rows, ref: _drift_reasons(rows, ref, adjusted_bars)))


__all__ = ["DECISION_FILE", "DRAFT_DIR", "NOTICE_FILE", "PENDING_FILE", "PRIMARY_HORIZON", "ROUND_TRIP_COST", "T99",
           "TEMPLATE", "check", "first_decision", "mark_sent", "pending", "research_log_draft", "run", "s5_passing",
           "set_aside"]
