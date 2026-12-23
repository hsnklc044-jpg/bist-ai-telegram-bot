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

B-002 (audit 28.11.2026) and A5 (23.12.2026, single source): the decision and the notice files are written once,
never rewritten, and are the only source of their messages. Every evening `outstanding` rebuilds the text of each
record that has no marker beside it: "<record>.gonderildi" once Telegram took it (`mark_sent`), "<record>.reddedildi"
once Telegram refused it for good (`set_aside`; the full text in s4_reddedilen_<name>_<YYYY-MM-DD>.txt). Existence is
the state, so a marker cannot be broken. The B-002 waiting list logs/s4_bekleyen_bildirim.json is only read, once,
by `migrate`. The S4 path writes at most one ERROR line an evening (`Problems`).
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import NamedTuple

import pandas as pd

from core.config.paths import LOG_DIR
from core.config.trading import COMMISSION, SLIPPAGE
from core.infrastructure.logger import get_logger
from core.reports.forward import (
    SYSTEMATIC,
    T95,
    VIEW_ORDER,
    _drift,
    _verdict,
    not_finite_lines,
    summarize,
)

logger = get_logger(__name__)

PRIMARY_HORIZON = 5
ROUND_TRIP_COST = 2 * (COMMISSION + SLIPPAGE)  # 0.30%
# two-sided 99% Student t by degrees of freedom 1..30; above 30, 2.576
T99 = (63.657, 9.925, 5.841, 4.604, 4.032, 3.707, 3.499, 3.355, 3.250, 3.169, 3.106, 3.055, 3.012, 2.977,
       2.947, 2.921, 2.898, 2.878, 2.861, 2.845, 2.831, 2.819, 2.807, 2.797, 2.787, 2.779, 2.771, 2.763,
       2.756, 2.750)
DECISION_FILE = LOG_DIR / "s4_ilk_karar.json"
DRAFT_DIR = LOG_DIR / "research_log_taslak"
NOTICE_FILE = LOG_DIR / "s5_bildirim.json"
PENDING_FILE = LOG_DIR / "s4_bekleyen_bildirim.json"  # B-002 waiting list: read once by `migrate`, never written
SENT = ".gonderildi"  # A5: beside a record once Telegram took its message (content: the time)
REFUSED = ".reddedildi"  # A5: beside a record whose message Telegram refused for good (`set_aside`)
MIGRATED = ".tasindi"  # A5: beside PENDING_FILE once `migrate` ran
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


def _dumps(data) -> str:
    return json.dumps(data, ensure_ascii=False, indent=1, default=str)


def _write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(_dumps(data), encoding="utf-8")
    tmp.replace(path)


def _decision_message(record: dict) -> str:
    """A5: the first decision's message from its record, the evening it is written and every evening after."""

    return _decision_text(date.fromisoformat(record["date"]), record)


def _notice_message(record: dict) -> str:
    """A5: the S5 notice's message from its record."""

    return _notice_text(date.fromisoformat(record["date"]), record["views"])


def _stored(data) -> dict:
    """What the record file will hold, read back (NaN, numpy numbers through default=str): a text built from it is
    the text every later evening rebuilds from the file."""

    return json.loads(_dumps(data))


def _draft_aside(draft: Path, exc: BaseException) -> None:
    """A5: the decision file of this draft could not be written, so the draft must not stand as a decision. It is
    kept under another name, never deleted or overwritten; the next evening writes the draft and the decision again."""

    try:
        if not draft.exists():
            return
        for n in range(1, 100):
            aside = draft.with_name(draft.name + ".karar_yazilamadi" + (f"-{n}" if n > 1 else ""))
            if not aside.exists():
                draft.rename(aside)
                return
        raise FileExistsError(aside)
    except OSError as err:
        exc.add_note(f"taslak kenara alınamadı: {draft} ({type(err).__name__}: {err})")


def check(day: date, scored: pd.DataFrame, reference: dict, decision: Path = DECISION_FILE,
          drafts: Path = DRAFT_DIR, notice: Path = NOTICE_FILE,
          reasons: Callable[[pd.DataFrame, dict], list[str]] | None = None) -> list[str]:
    """Evening check: the texts of the records written tonight (the first decision once, the S5 notice once); []
    otherwise.

    A5: each text and the draft are built before anything is written, the draft is written before the decision, and
    the text comes from what the file will hold. If a step raises, its record is not written and the next evening
    tries again. The bot sends the messages through `outstanding`, which rebuilds them from the files; this return
    value only says what is new tonight (scripts/s4_kuru_calistirma.py)."""

    current = first_decision(scored, reference, reasons)
    if current is None:
        return []
    messages = []
    if not decision.exists():
        data = {"date": day.isoformat(), **current}
        text = _decision_message(_stored(data))
        draft_text = research_log_draft(day, current)
        draft = drafts / f"{day:%Y-%m-%d}_canli_ilk_karar.md"
        try:
            _stamp(draft, draft_text)  # whole or not at all, before the decision
            _write(decision, data)
        except BaseException as exc:
            _draft_aside(draft, exc)
            raise
        messages.append(text)
    passing = s5_passing(current)
    if passing and not notice.exists():
        data = {"date": day.isoformat(), "rule": "K-93 (4)", "views": passing}
        text = _notice_message(_stored(data))
        _write(notice, data)
        messages.append(text)
    return messages


# --- A5: delivery state beside the records -----------------------------------------------------------------------


class Message(NamedTuple):
    """An S4 message still to send: `key` is the record file it is rebuilt from, `text` the message."""

    key: Path
    text: str


class Problems:
    """A5 (7): the S4 path's problems of one evening, written as ONE ERROR line (release gate row 2 counts ERROR
    lines). The functions below take one; given none, a function writes its own line when it ends."""

    def __init__(self) -> None:
        self.lines: list[str] = []
        self.exc: BaseException | None = None

    def add(self, line: str, exc: BaseException | None = None) -> None:
        self.lines.append(line)
        if self.exc is None and exc is not None:
            self.exc = exc  # its traceback goes with the line

    def write(self) -> None:
        if not self.lines:
            return
        lines, exc = self.lines, self.exc
        self.lines, self.exc = [], None
        logger.error("S4 bildirimi: %s", " | ".join(lines),
                     exc_info=(type(exc), exc, exc.__traceback__) if exc is not None else None)


@contextmanager
def _evening(problems: Problems | None):
    own = problems is None
    found = Problems() if own else problems
    try:
        yield found
    finally:
        if own:
            found.write()


def _marker(path: Path, suffix: str) -> Path:
    return path.with_name(path.name + suffix)


def _done(record: Path) -> bool:
    return _marker(record, SENT).exists() or _marker(record, REFUSED).exists()


def _stamp(path: Path, content: str) -> None:
    """A marker or side file, whole or not at all (written beside, then renamed)."""

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(content.encode("utf-8"))
    tmp.replace(path)


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _why(exc: BaseException) -> str:
    return f"{type(exc).__name__}: {exc}"


def _records(decision: Path | None, notice: Path | None):
    """Oldest first: the decision is always written before (or on the evening of) the notice."""

    return ((decision or DECISION_FILE, _decision_message), (notice or NOTICE_FILE, _notice_message))


def outstanding(decision: Path | None = None, notice: Path | None = None,
                problems: Problems | None = None) -> list[Message]:
    """A5: the messages still to send, oldest first, each rebuilt from its record (defaults DECISION_FILE,
    NOTICE_FILE). A record with a marker beside it is done. A record that cannot be read or parsed is one line of the
    evening's ERROR and is skipped; it stays where it is and is tried again every evening. Never raises."""

    out = []
    with _evening(problems) as found:
        for record, build in _records(decision, notice):
            try:
                if not record.exists() or _done(record):
                    continue
                text = build(json.loads(record.read_text(encoding="utf-8")))
            except Exception as exc:  # noqa: BLE001 - reported, never silent, never fatal
                found.add(f"{record.name} okunamadı ({_why(exc)}); dosya yerinde, her akşam yeniden denenir")
                continue
            out.append(Message(record, text))
    return out


def mark_sent(key: Path, problems: Problems | None = None) -> bool:
    """A5: the bot calls this after Telegram took the message of record `key`: "<record>.gonderildi" (the time).
    If it cannot be written: one line of the evening's ERROR, and the message goes again the next evening (a
    duplicate rather than a loss). Never raises."""

    with _evening(problems) as found:
        try:
            _stamp(_marker(key, SENT), _now() + "\n")
        except Exception as exc:  # noqa: BLE001
            found.add(f"{key.name} gönderildi ama {key.name}{SENT} yazılamadı ({_why(exc)}); "
                      "yarın yeniden gönderilir (kayıp yerine çift)")
            return False
    return True


def set_aside(key: Path, text: str, reason, day: date | None = None, problems: Problems | None = None) -> bool:
    """A5 (5): Telegram refused the message of record `key` for good (a BadRequest while the robot summary to the
    same chat went through). The full text goes to s4_reddedilen_<name>_<YYYY-MM-DD>.txt beside the record (<name>:
    ilk_karar, s5_bildirim; the date of `day`, default today), then "<record>.reddedildi"; one line of the evening's
    ERROR. If either file cannot be written, the message stays outstanding and is tried again the next evening.
    Never raises."""

    day = day or date.today()
    side = key.with_name(f"s4_reddedilen_{key.stem.removeprefix('s4_')}_{day:%Y-%m-%d}.txt")
    why = _why(reason) if isinstance(reason, BaseException) else str(reason)
    with _evening(problems) as found:
        try:
            _stamp(side, text)
        except Exception as exc:  # noqa: BLE001
            found.add(f"{key.name}: Telegram reddetti ({why}); yan dosya {side.name} yazılamadı ({_why(exc)}); "
                      "mesaj bekliyor, yarın yeniden denenir")
            return False
        try:
            _stamp(_marker(key, REFUSED), f"{_now()}\n{why}\n{side.name}\n")
        except Exception as exc:  # noqa: BLE001
            found.add(f"{key.name}: Telegram reddetti ({why}); tam metin {side.name}; {key.name}{REFUSED} "
                      f"yazılamadı ({_why(exc)}); yarın yeniden denenir")
            return False
        found.add(f"{key.name}: Telegram reddetti ({why}); tam metin {side.name}; yeniden gönderilmez")
    return True


def _old_list(path: Path) -> list[str] | None:
    """The B-002 waiting list, or None when it cannot be read or is not a list of texts."""

    try:
        waiting = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if isinstance(waiting, list) and all(isinstance(m, str) for m in waiting):
        return waiting
    return None


def _head(text: str) -> str:
    return text.split("\n", 1)[0]


def migrate(pending: Path | None = None, decision: Path | None = None, notice: Path | None = None,
            problems: Problems | None = None) -> bool:
    """A5 (8): once, on the first evening of this design, from the B-002 waiting list (default PENDING_FILE), which
    is never written or deleted.

    A record without a marker whose message is still in the list (matched by its first line: kind and date) was
    not sent and goes as usual; one missing from a readable list was sent by the old design and gets
    "<record>.gonderildi"; with the list unreadable every record counts as unsent (a duplicate rather than a loss).
    Then "<list>.tasindi" records that it ran, also when there was no list: a list that appears later (a rollback
    to a B-002 version) and a record written on a later evening are never taken for sent. True when the migration
    is recorded; False when it could not be (one line of the evening's ERROR): `run` then writes no new record that
    evening. Never raises."""

    pending = pending or PENDING_FILE
    done = _marker(pending, MIGRATED)
    with _evening(problems) as found:
        try:
            if done.exists():
                return True
            present = pending.exists()
        except OSError as exc:
            found.add(f"{pending.name} denetlenemedi ({_why(exc)}); bu akşam yeni kayıt yazılmaz")
            return False
        waiting = _old_list(pending) if present else []
        if waiting is None:
            logger.warning("S4: %s okunamadı; işaretsiz kayıtlar gönderilmemiş sayılır (kayıp yerine çift)",
                           pending.name)
        notes = [] if present else [f"{pending.name} yok; taşınacak kayıt yok"]
        for record, build in _records(decision, notice) if present else ():
            try:
                if not record.exists() or _done(record):
                    continue
                head = _head(build(json.loads(record.read_text(encoding="utf-8"))))
            except Exception:  # noqa: BLE001 - unsent; outstanding reports a record it cannot read
                continue
            if waiting is None or any(_head(m) == head for m in waiting):
                notes.append(f"{record.name}: gönderilmemiş")
                continue
            try:
                _stamp(_marker(record, SENT), f"{_now()}\ntaşındı: {pending.name} listesinde yoktu, eski düzen "
                                              "göndermişti\n")
                notes.append(f"{record.name}: gönderilmiş sayıldı")
            except Exception as exc:  # noqa: BLE001
                found.add(f"{record.name}{SENT} yazılamadı ({_why(exc)}); eski düzen göndermişti, bu akşam yeniden "
                          "gönderilir (kayıp yerine çift)")
        try:
            _stamp(done, _now() + "\n" + "".join(f"{n}\n" for n in notes))
        except Exception as exc:  # noqa: BLE001
            found.add(f"{pending.name} taşınması kaydedilemedi ({_why(exc)}); bu akşam yeni karar yazılmaz, "
                      "yarın yeniden denenir")
            return False
        if present:
            logger.info("S4: %s taşındı (%s)", pending.name, "; ".join(notes) or "işaretsiz kayıt yok")
    return True


def run(day: date, problems: Problems | None = None) -> list[Message]:
    """Live wiring: `migrate` (once), `check` on the signal log scored as /performans scores it with the backtest
    reference, then every message still to send (`outstanding`), not only tonight's. A failing check never holds
    back an older message: it is one line of the evening's ERROR ("S4 decision check failed") and the next evening
    tries again."""

    with _evening(problems) as found:
        try:
            from core.backtest.expectations import load as load_expectations
            from core.reports.forward import _drift_reasons, adjusted_bars, score_log

            if migrate(PENDING_FILE, DECISION_FILE, NOTICE_FILE, found):
                check(day, score_log(horizons=(PRIMARY_HORIZON,)), load_expectations(), decision=DECISION_FILE,
                      drafts=DRAFT_DIR, notice=NOTICE_FILE,
                      reasons=lambda rows, ref: _drift_reasons(rows, ref, adjusted_bars))
        except Exception as exc:  # noqa: BLE001 - one line of the evening's ERROR, with its traceback
            found.add(f"S4 decision check failed ({_why(exc)})", exc)
        return outstanding(DECISION_FILE, NOTICE_FILE, found)


__all__ = ["DECISION_FILE", "DRAFT_DIR", "NOTICE_FILE", "PENDING_FILE", "PRIMARY_HORIZON", "REFUSED",
           "ROUND_TRIP_COST", "SENT", "T99", "TEMPLATE", "Message", "Problems", "check", "first_decision",
           "mark_sent", "migrate", "outstanding", "research_log_draft", "run", "s5_passing", "set_aside"]
