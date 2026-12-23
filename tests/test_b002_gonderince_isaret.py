"""Denetim 28.11.2026, B-002: the bot wrote "sent" before it sent.

- bot/scheduler.py due_alerts stored an alert's date before the send: an alert that did not go was not repeated for
  REPEAT_AFTER_DAYS (3) days, and one failed send stopped the alerts after it (24.11 20:00:21: the outbox says
  "başarısız", alerts_sent.json says sent).
- core/reports/s4_decision.py made the S4 first decision and the S5 notice "once" by writing their files before the
  message went out, and the 21:00 job sent the robot summary first: a failed summary or message lost them for good.
- core/infrastructure/power.py used the battery warning up before the send.

A message is marked only after Telegram took it, each one is tried on its own, and a failure still reaches the error
handler. The decision and notice files and their computation do not change. No network and no real wait.
Written before the fix: red first."""

import asyncio
import json
from datetime import date, datetime, timedelta
from types import SimpleNamespace
from unittest import mock

import pandas as pd
import pytest
from telegram.error import TimedOut

from bot import scheduler
from core import otonom
from core.config import paths
from core.infrastructure import power
from core.market.calendar import ISTANBUL
from core.reports import forward, health, s4_decision
from core.reports.health import CRIT, WARN, Check

TUESDAY = datetime(2026, 11, 24, 20, 0, tzinfo=ISTANBUL)  # the 20:00 alert of 24.11 that did not go
WEDNESDAY = datetime(2027, 1, 6, 21, 0, tzinfo=ISTANBUL)  # the earliest S4 first decision (MATURITY S4)
REPORT = Check("Günlük rapor", CRIT, "bugünün raporu yok")
DISK = Check("Disk", WARN, "0.8 GB boş")


def job_context(send, chat=777):
    return SimpleNamespace(bot=SimpleNamespace(send_message=send), job=SimpleNamespace(chat_id=chat))


def telegram(sent, fails=lambda text: False):
    """A fake send_message: TimedOut for the texts `fails` picks, the others are recorded."""

    async def send_message(chat_id, text):
        if fails(text):
            raise TimedOut()
        sent.append(text)

    return send_message


def heads(sent):
    return [text.split(" (")[0] for text in sent]


# --- 20:00 health alerts (bot/scheduler.py report_watch_job) --------------------------------------------

def watch(checks, send, now):
    with mock.patch.object(health, "health_checks", return_value=checks), \
            mock.patch.object(scheduler, "now_istanbul", return_value=now):
        asyncio.run(scheduler.report_watch_job(job_context(send)))


def test_a_timed_out_alert_leaves_the_state_alone_and_comes_again_at_the_next_run(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "LOG_DIR", tmp_path)
    state = tmp_path / scheduler.ALERT_STATE
    state.write_text(json.dumps({f"Disk|{WARN}": "2026-11-23"}, indent=1), encoding="utf-8")  # went yesterday
    before = state.read_bytes()

    with pytest.raises(TimedOut):  # the failure still reaches the error handler
        watch([REPORT, DISK], telegram([], fails=lambda text: True), TUESDAY)
    assert state.read_bytes() == before

    sent = []
    watch([REPORT, DISK], telegram(sent), TUESDAY + timedelta(days=1))
    assert len(sent) == 1 and "Günlük rapor" in sent[0]  # the disk alert is not due again yet
    assert json.loads(state.read_text(encoding="utf-8")) == {f"Disk|{WARN}": "2026-11-23",
                                                              f"Günlük rapor|{CRIT}": "2026-11-25"}


def test_when_the_first_alert_fails_the_second_still_goes(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "LOG_DIR", tmp_path)
    sent = []
    with pytest.raises(TimedOut):
        watch([REPORT, DISK], telegram(sent, fails=lambda text: "Günlük rapor" in text), TUESDAY)
    assert len(sent) == 1 and "Disk" in sent[0]
    state = json.loads((tmp_path / scheduler.ALERT_STATE).read_text(encoding="utf-8"))
    assert state == {f"Disk|{WARN}": "2026-11-24"}  # only the alert that went out


# --- 21:00 robot summary, S4 first decision and S5 notice (otonom_summary_job, s4_decision.run) -----------

def mature_log():
    """Five views mature at 5 sessions with a constant +2%: the first decision and the S5 notice."""

    days = [date(2026, 10, 23) + timedelta(days=i) for i in range(46)]
    return pd.DataFrame([{"source": "daily", "view": view, "day": day, "horizon": 5, "excess": 0.02,
                          "symbol": "AAA"} for day in days for view in forward.VIEW_ORDER])


@pytest.fixture
def s4_files(tmp_path, monkeypatch):
    """The real s4_decision.run and check on a synthetic mature log; every file in tmp_path."""

    files = {"decision": tmp_path / "s4_ilk_karar.json", "drafts": tmp_path / "taslak",
             "notice": tmp_path / "s5_bildirim.json"}
    check = s4_decision.check
    monkeypatch.setattr(s4_decision, "check", lambda day, scored, reference, reasons=None:
                        check(day, scored, reference, reasons=reasons, **files))
    monkeypatch.setattr(s4_decision, "PENDING_FILE", tmp_path / "s4_bekleyen_bildirim.json")
    monkeypatch.setattr(forward, "score_log", lambda **kwargs: mature_log())
    monkeypatch.setattr(otonom, "build_summary", lambda now: "ROBOT")
    return files


def evening(monkeypatch, send, now):
    monkeypatch.setattr(scheduler, "now_istanbul", lambda: now)
    asyncio.run(scheduler.otonom_summary_job(job_context(send, chat=42)))


def test_a_failed_summary_no_longer_holds_back_the_s4_messages(s4_files, monkeypatch):
    sent = []
    with pytest.raises(TimedOut):
        evening(monkeypatch, telegram(sent, fails=lambda text: text == "ROBOT"), WEDNESDAY)
    assert heads(sent) == ["📏 S4 canlı ölçüm: ilk karar", "🔔 Kural anlamlı çıktı"]


def test_an_s4_message_that_did_not_go_comes_back_the_next_evening(s4_files, monkeypatch):
    sent = []
    with pytest.raises(TimedOut):
        evening(monkeypatch, telegram(sent, fails=lambda text: text.startswith("🔔")), WEDNESDAY)
    assert heads(sent) == ["ROBOT", "📏 S4 canlı ölçüm: ilk karar"]
    records = (s4_files["decision"].read_bytes(), s4_files["notice"].read_bytes())

    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert heads(sent) == ["ROBOT", "🔔 Kural anlamlı çıktı"]
    assert "06.01.2027" in sent[1]  # the notice of the evening it was written, word for word
    assert (s4_files["decision"].read_bytes(), s4_files["notice"].read_bytes()) == records  # records unchanged

    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=2))
    assert sent == ["ROBOT"]  # delivered once: not again


def test_a_message_telegram_refuses_for_good_is_set_aside_once(s4_files, monkeypatch, caplog):
    """Merkez 17.12 (A5 condition 2): a BadRequest is permanent; retrying it every evening fixed nothing and, after
    A4, locked the gate every evening. It goes to a dated side file (kept, never cleaned) with one ERROR line;
    the other messages of the evening still go."""
    from telegram.error import BadRequest

    sent = []

    async def send_message(chat_id, text):
        if text.startswith("📏"):
            raise BadRequest("Chat not found")
        sent.append(text)

    evening(monkeypatch, send_message, WEDNESDAY)  # no raise: nothing waits to be retried
    assert heads(sent) == ["ROBOT", "🔔 Kural anlamlı çıktı"]
    folder = s4_decision.PENDING_FILE.parent
    kept = list(folder.glob("s4_bekleyen_bildirim.json.reddedildi-*"))
    assert len(kept) == 1 and kept[0].read_text(encoding="utf-8").startswith("📏 S4 canlı ölçüm: ilk karar")
    errors = [r.getMessage() for r in caplog.records if r.levelname == "ERROR"]
    assert len(errors) == 1 and kept[0].name in errors[0] and "Chat not found" in errors[0]

    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert sent == ["ROBOT"]  # not retried
    assert len(list(folder.glob("*.reddedildi-*"))) == 1


def test_a_network_failure_still_waits_for_the_next_evening(s4_files, monkeypatch):
    """Only BadRequest is set aside: TimedOut (a NetworkError) stays waiting (merkez 17.12)."""
    sent = []
    with pytest.raises(TimedOut):
        evening(monkeypatch, telegram(sent, fails=lambda text: text.startswith("📏")), WEDNESDAY)
    assert not list(s4_decision.PENDING_FILE.parent.glob("*.reddedildi-*"))


def test_a_chat_level_refusal_keeps_the_s4_messages_waiting(s4_files, monkeypatch):
    """Independent audit 23.12: 'Chat not found' is about the chat, not the message. When the robot summary to the
    same chat did not go either, nothing is set aside: the messages wait and go once the chat works again."""
    from telegram.error import BadRequest

    async def send_message(chat_id, text):
        raise BadRequest("Chat not found")

    with pytest.raises(BadRequest):
        evening(monkeypatch, send_message, WEDNESDAY)
    assert not list(s4_decision.PENDING_FILE.parent.glob("*.reddedildi-*"))

    sent = []
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert heads(sent)[0] == "ROBOT" and len(sent) == 3  # both S4 messages came back


# --- battery warning (core/infrastructure/power.py, power_job) --------------------------------------------

def test_a_battery_warning_that_did_not_go_is_sent_at_the_next_look():
    sent, tries = [], []

    async def first_fails(chat_id, text):
        tries.append(text)
        if len(tries) == 1:
            raise TimedOut()
        sent.append((chat_id, text))

    context = job_context(first_fails)
    with mock.patch.object(power, "read_status", return_value=(0, 22)), \
            mock.patch.object(scheduler, "_power_watch", power.PowerWatch()), \
            mock.patch.object(scheduler, "now_istanbul", return_value=datetime(2026, 11, 25, 14, 0)):
        with pytest.raises(TimedOut):
            asyncio.run(scheduler.power_job(context))
        asyncio.run(scheduler.power_job(context))  # the next look, 15 minutes later
        asyncio.run(scheduler.power_job(context))
    assert sent == [(777, "Bilgisayar pilde, %22; prize takın")]  # once, after the failure
