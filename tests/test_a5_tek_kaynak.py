"""A5, single source (23.12.2026): the S4 first decision and the S5 notice are rebuilt every evening from their own
record files (logs/s4_ilk_karar.json, logs/s5_bildirim.json); there is no waiting list any more.

Two earlier attempts kept the texts in logs/s4_bekleyen_bildirim.json and each audit round found a new way to lose
them: a broken, locked or unwritable list read as empty, and check() wrote the once-only decision file before the
draft and before its text was safe anywhere, so a later failure lost the message for good.

Now the records stay immutable research records; the delivery state is a marker file next to each record
("<record>.gonderildi" after Telegram took it, "<record>.reddedildi" for a message Telegram refuses for good).
check() builds the text of each record before it writes that record and writes the draft before the decision (the S5
notice's text comes after the decision is written). The S4 path's own problems are at most one ERROR line an evening
(release gate row 2 counts them) and none on a normal evening. Not covered by that promise: a drift calculation that
fails writes its own line per view in core/reports/forward.py, and a summary that fails with a non-network error has
bot/handlers.on_error's line beside it (independent audit 24.12.2026, K1 and B1).
Written before the fix: red first. No network, no real wait, every file in tmp_path."""

from __future__ import annotations

import asyncio
import json
import logging
import math
from contextlib import contextmanager, nullcontext
from datetime import date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np
import pandas as pd
import pytest
from telegram.error import BadRequest, Forbidden, NetworkError, RetryAfter, TimedOut

from bot import handlers, scheduler
from core import otonom
from core.backtest import expectations
from core.config import paths
from core.market.calendar import ISTANBUL
from core.reports import forward, s4_decision
from core.reports.forward import VIEW_ORDER

WEDNESDAY = datetime(2027, 1, 6, 21, 0, tzinfo=ISTANBUL)  # the earliest S4 first decision (MATURITY S4)
DAY = WEDNESDAY.date()
DECISION_HEAD = "📏 S4 canlı ölçüm: ilk karar"
NOTICE_HEAD = "🔔 Kural anlamlı çıktı"


def log_of(days=46, excess=0.02):
    """Five views at 5 sessions; 46 days with a constant +2% give the first decision and the S5 notice."""

    start = date(2026, 10, 23)
    return pd.DataFrame([{"source": "daily", "view": view, "day": start + timedelta(days=i), "horizon": 5,
                          "excess": excess, "symbol": "AAA"} for i in range(days) for view in VIEW_ORDER])


def heads(sent):
    return [text.split(" (")[0] for text in sent]


def problems(caplog):
    return [r for r in caplog.records if r.levelno >= logging.WARNING]


def errors(caplog):
    return [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]


def sent_marker(record: Path) -> Path:
    return record.with_name(record.name + ".gonderildi")


def refused_marker(record: Path) -> Path:
    return record.with_name(record.name + ".reddedildi")


@contextmanager
def refuse_writes(fragment: str):
    """Every write whose path holds `fragment` fails as on a locked folder (backup or virus scanner)."""

    real = {name: getattr(Path, name) for name in ("write_text", "write_bytes", "replace", "touch")}

    def guard(name):
        def method(self, *args, **kwargs):
            names = [str(self)] + [str(a) for a in args if isinstance(a, (str, Path))]
            if any(fragment in n for n in names):
                raise PermissionError(13, "locked", str(self))
            return real[name](self, *args, **kwargs)
        return method

    with mock.patch.multiple(Path, **{name: guard(name) for name in real}):
        yield


@contextmanager
def unreadable(path: Path):
    real = Path.read_text

    def read_text(self, *args, **kwargs):
        if self == path:
            raise PermissionError(13, "locked", str(self))
        return real(self, *args, **kwargs)

    with mock.patch.object(Path, "read_text", read_text):
        yield


@pytest.fixture
def world(tmp_path, monkeypatch):
    """The real s4_decision.run, check and the 21:00 job on a synthetic log; every file in tmp_path."""

    files = SimpleNamespace(dir=tmp_path, decision=tmp_path / "s4_ilk_karar.json", drafts=tmp_path / "taslak",
                            notice=tmp_path / "s5_bildirim.json", pending=tmp_path / "s4_bekleyen_bildirim.json",
                            log=log_of())
    monkeypatch.setattr(s4_decision, "DECISION_FILE", files.decision)
    monkeypatch.setattr(s4_decision, "NOTICE_FILE", files.notice)
    monkeypatch.setattr(s4_decision, "DRAFT_DIR", files.drafts)
    monkeypatch.setattr(s4_decision, "PENDING_FILE", files.pending)
    real_check = s4_decision.check

    def check(day, scored, reference, decision=None, drafts=None, notice=None, reasons=None):
        # the live wiring passes the module's paths (or none): either way the files of this test
        assert decision in (None, files.decision) and notice in (None, files.notice)
        return real_check(day, scored, reference, decision=files.decision, drafts=files.drafts,
                          notice=files.notice, reasons=reasons)

    monkeypatch.setattr(s4_decision, "check", check)
    monkeypatch.setattr(forward, "score_log", lambda **kwargs: files.log)
    monkeypatch.setattr(expectations, "load", lambda *args, **kwargs: {})
    monkeypatch.setattr(otonom, "build_summary", lambda now: "ROBOT")
    # S204: the Saturday files. The series functions bind their real paths as defaults, so its lines are canned
    monkeypatch.setattr(otonom, "WEEKLY_DIR", tmp_path / "haftalik_slo")
    monkeypatch.setattr(scheduler, "_weekly_series_lines", lambda now: ["SLO serisi: 1/4"])
    return files


def telegram(sent, fails=lambda text: None):
    """A fake send_message: `fails(text)` gives the exception to raise (None: Telegram took the text)."""

    async def send_message(chat_id, text):
        exc = fails(text)
        if exc is not None:
            raise exc
        sent.append(text)

    return send_message


def evening(monkeypatch, send, now=WEDNESDAY):
    monkeypatch.setattr(scheduler, "now_istanbul", lambda: now)
    context = SimpleNamespace(bot=SimpleNamespace(send_message=send), job=SimpleNamespace(chat_id=42))
    asyncio.run(scheduler.otonom_summary_job(context))


def make_records(files, day=DAY):
    """The records of an evening whose messages did not go (as the 21:00 job writes them), with their texts."""

    return s4_decision.check(day, log_of(), {}, decision=files.decision, drafts=files.drafts, notice=files.notice)


# --- the text comes from the record itself ----------------------------------------------------------------------


def test_the_texts_rebuilt_from_the_records_are_the_texts_check_returned(world):
    texts = make_records(world)
    assert heads(texts) == [DECISION_HEAD, NOTICE_HEAD]

    assert s4_decision.outstanding(world.decision, world.notice) == [(world.decision, texts[0]),
                                                                     (world.notice, texts[1])]
    assert s4_decision.outstanding() == [(world.decision, texts[0]), (world.notice, texts[1])]  # the module paths


def test_the_round_trip_keeps_nan_numpy_numbers_and_not_finite_rows_word_for_word(tmp_path, monkeypatch):
    """The record is JSON (NaN, numpy numbers through default=str); the message is built from what the file holds,
    so the evening that wrote it and any later evening send the same bytes."""
    views = [{"view": view, "verdict": "XU100'den farkı anlamlı değil", "mean": np.float64(0.0123456789),
              "low": np.float64(-0.004), "high": np.float64(0.0287), "days": np.int64(46), "periods": np.int64(10),
              "records": np.int64(138), "hit_rate": np.float64(0.52), "low99_after_cost": float("nan"),
              "reference": None, "drift": "", "reasons": []} for view in VIEW_ORDER]
    views[0].update(mean=float("nan"), low=float("nan"), high=float("nan"), hit_rate=float("nan"),
                    verdict="ölçülemedi (2 satır sonlu değil)",
                    not_finite=["02.11.2026 ZZZ: inf", "03.11.2026 BBB: nan"])
    views[1].update(low99_after_cost=np.float64(0.0011), days=np.int64(47))  # the S5 notice, numpy numbers
    decision = {"rule": "K-93 (1)", "horizon": 5, "views": views, "first_day": "2026-10-23",
                "last_day": "2026-12-07"}
    monkeypatch.setattr(s4_decision, "first_decision", lambda scored, reference, reasons=None: decision)
    files = dict(decision=tmp_path / "s4_ilk_karar.json", drafts=tmp_path / "taslak",
                 notice=tmp_path / "s5_bildirim.json")

    texts = s4_decision.check(DAY, pd.DataFrame(), {}, **files)

    assert heads(texts) == [DECISION_HEAD, NOTICE_HEAD]
    assert "sonlu değil: 02.11.2026 ZZZ: inf" in texts[0] and "47 gün" in texts[1]
    stored = json.loads(files["decision"].read_text(encoding="utf-8"))
    assert math.isnan(stored["views"][0]["mean"])  # NaN went through the file
    assert s4_decision.outstanding(files["decision"], files["notice"]) == [(files["decision"], texts[0]),
                                                                           (files["notice"], texts[1])]


# --- check(): nothing is written before every text is ready; the draft before the decision -----------------------


def test_a_draft_that_cannot_be_written_leaves_no_decision_and_the_next_evening_tries_again(tmp_path):
    files = dict(decision=tmp_path / "s4_ilk_karar.json", drafts=tmp_path / "taslak",
                 notice=tmp_path / "s5_bildirim.json")
    files["drafts"].write_text("a file where the draft folder should be", encoding="utf-8")

    with pytest.raises(OSError):
        s4_decision.check(DAY, log_of(), {}, **files)
    assert not files["decision"].exists() and not files["notice"].exists()  # the decision is not used up

    files["drafts"].unlink()  # the folder problem is fixed (a test file)
    texts = s4_decision.check(DAY + timedelta(days=1), log_of(47), {}, **files)
    assert heads(texts) == [DECISION_HEAD, NOTICE_HEAD] and "07.01.2027" in texts[0]
    assert json.loads(files["decision"].read_text(encoding="utf-8"))["date"] == "2027-01-07"
    assert [p.name for p in files["drafts"].glob("*.md")] == ["2027-01-07_canli_ilk_karar.md"]


def test_a_draft_text_that_cannot_be_built_leaves_no_file(tmp_path, monkeypatch):
    files = dict(decision=tmp_path / "s4_ilk_karar.json", drafts=tmp_path / "taslak",
                 notice=tmp_path / "s5_bildirim.json")

    def broken(day, decision):
        raise KeyError("hit_rate")

    monkeypatch.setattr(s4_decision, "research_log_draft", broken)
    with pytest.raises(KeyError):
        s4_decision.check(DAY, log_of(), {}, **files)
    assert sorted(p.name for p in tmp_path.rglob("*")) == []


def test_a_decision_that_cannot_be_written_leaves_no_draft_under_its_name_and_comes_again(tmp_path, monkeypatch):
    """The draft is written first; when the decision file then fails, that evening's draft must not stand as if a
    decision had been made: it is kept aside (never deleted) and the next evening writes both."""
    files = dict(decision=tmp_path / "s4_ilk_karar.json", drafts=tmp_path / "taslak",
                 notice=tmp_path / "s5_bildirim.json")
    real = s4_decision._write

    def write(path, data):
        if path == files["decision"]:
            raise PermissionError(13, "locked", str(path))
        return real(path, data)

    monkeypatch.setattr(s4_decision, "_write", write)
    with pytest.raises(PermissionError):
        s4_decision.check(DAY, log_of(), {}, **files)
    assert not files["decision"].exists() and not files["notice"].exists()
    assert not list(files["drafts"].glob("*.md"))
    kept = list(files["drafts"].iterdir())
    assert len(kept) == 1 and kept[0].read_text(encoding="utf-8").startswith("## 06.01.2027")

    monkeypatch.setattr(s4_decision, "_write", real)
    assert heads(s4_decision.check(DAY + timedelta(days=1), log_of(47), {}, **files)) == [DECISION_HEAD, NOTICE_HEAD]
    assert [p.name for p in files["drafts"].glob("*.md")] == ["2027-01-07_canli_ilk_karar.md"]


def test_check_still_returns_only_tonights_new_texts(world):
    texts = make_records(world)
    assert s4_decision.check(DAY + timedelta(days=1), log_of(47), {}, decision=world.decision,
                             drafts=world.drafts, notice=world.notice) == []
    assert [text for _, text in s4_decision.outstanding()] == texts  # unsent: still outstanding


# --- markers: existence is the state; the records never change --------------------------------------------------


def test_a_sent_record_gets_a_marker_and_is_not_outstanding_again(world):
    texts = make_records(world)
    records = (world.decision.read_bytes(), world.notice.read_bytes())

    assert s4_decision.mark_sent(world.decision) is True

    stamp = sent_marker(world.decision).read_text(encoding="utf-8")
    assert datetime.fromisoformat(stamp.strip()).tzinfo is not None  # the time Telegram took it
    assert s4_decision.outstanding() == [(world.notice, texts[1])]
    assert (world.decision.read_bytes(), world.notice.read_bytes()) == records  # the research records unchanged


@pytest.mark.parametrize("content", ['{"date": "2027-01-06", "views": [', '{"a": 1}', "[]", "null", '"text"',
                                     '{"date": "2027-01-06", "views": [{"view": "x"}]}'])
def test_a_record_that_cannot_be_parsed_is_one_error_and_stays(world, caplog, content):
    texts = make_records(world)
    world.decision.write_text(content, encoding="utf-8")

    assert s4_decision.outstanding() == [(world.notice, texts[1])]  # the other record still goes
    assert len(errors(caplog)) == 1 and "s4_ilk_karar.json" in errors(caplog)[0]
    assert world.decision.read_text(encoding="utf-8") == content  # left in place, retried every evening

    caplog.clear()
    s4_decision.outstanding()
    assert len(errors(caplog)) == 1


def test_a_locked_record_is_one_error_not_silent(world, caplog):
    texts = make_records(world)
    with unreadable(world.notice):
        assert s4_decision.outstanding() == [(world.decision, texts[0])]
    assert len(errors(caplog)) == 1 and "s5_bildirim.json" in errors(caplog)[0]
    assert s4_decision.outstanding() == [(world.decision, texts[0]), (world.notice, texts[1])]


# --- the 21:00 job -----------------------------------------------------------------------------------------------


def test_a_normal_evening_writes_no_error_and_no_warning(world, monkeypatch, caplog):
    world.log = log_of(40)  # not mature yet
    sent = []
    evening(monkeypatch, telegram(sent), WEDNESDAY - timedelta(days=1))
    assert sent == ["ROBOT"]

    world.log = log_of()
    evening(monkeypatch, telegram(sent), WEDNESDAY)
    assert heads(sent) == ["ROBOT", "ROBOT", DECISION_HEAD, NOTICE_HEAD]
    assert sent_marker(world.decision).exists() and sent_marker(world.notice).exists()

    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert sent == ["ROBOT"]  # delivered once
    assert problems(caplog) == []


def test_a_marker_that_cannot_be_written_is_one_error_and_the_message_goes_again(world, monkeypatch, caplog):
    sent = []
    with refuse_writes(".gonderildi"):
        evening(monkeypatch, telegram(sent))
    assert heads(sent) == ["ROBOT", DECISION_HEAD, NOTICE_HEAD]
    assert len(errors(caplog)) == 1  # one line for both markers (gate row 2)
    assert not sent_marker(world.decision).exists() and not sent_marker(world.notice).exists()

    caplog.clear()
    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert heads(sent) == ["ROBOT", DECISION_HEAD, NOTICE_HEAD]  # a duplicate rather than a loss
    assert "06.01.2027" in sent[1]  # the text of the evening it was decided
    assert errors(caplog) == []

    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=2))
    assert sent == ["ROBOT"]


def test_a_corrupt_record_is_one_error_every_evening_and_never_silent(world, monkeypatch, caplog):
    make_records(world)
    world.decision.write_text('{"date": "2027-01-06", "vie', encoding="utf-8")
    before = world.decision.read_bytes()
    sent = []
    evening(monkeypatch, telegram(sent))
    assert heads(sent) == ["ROBOT", NOTICE_HEAD]
    assert len(errors(caplog)) == 1 and "s4_ilk_karar.json" in errors(caplog)[0]
    assert world.decision.read_bytes() == before  # never rewritten

    caplog.clear()
    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert sent == ["ROBOT"] and len(errors(caplog)) == 1


def test_summary_through_and_a_bad_request_set_the_message_aside_once(world, monkeypatch, caplog):
    sent = []
    refusal = BadRequest("Message is too long")
    evening(monkeypatch, telegram(sent, lambda text: refusal if text.startswith("📏") else None))  # no raise

    assert heads(sent) == ["ROBOT", NOTICE_HEAD]
    text = s4_decision._decision_text(DAY, json.loads(world.decision.read_text(encoding="utf-8")))
    side = world.dir / "s4_reddedilen_ilk_karar_2027-01-06.txt"
    assert side.read_bytes() == text.encode("utf-8")  # the full text, word for word
    assert refused_marker(world.decision).exists() and not sent_marker(world.decision).exists()
    assert sent_marker(world.notice).exists()
    assert len(errors(caplog)) == 1 and side.name in errors(caplog)[0] and "too long" in errors(caplog)[0]

    caplog.clear()
    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert sent == ["ROBOT"] and problems(caplog) == []  # not sent again, no new ERROR


def test_summary_refused_too_and_a_bad_request_set_nothing_aside(world, monkeypatch, caplog):
    """'Chat not found' is about the chat, not the message: with the summary refused as well nothing is set aside
    and every message goes once the chat works again."""
    with pytest.raises(BadRequest):  # to the error handler as before
        evening(monkeypatch, telegram([], lambda text: BadRequest("Chat not found")))
    assert not list(world.dir.glob("s4_reddedilen_*")) and not list(world.dir.glob("*.reddedildi"))
    assert not list(world.dir.glob("*.gonderildi"))
    assert errors(caplog) == []  # the job itself adds nothing; bot/handlers.on_error writes the one line

    sent = []
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert heads(sent) == ["ROBOT", DECISION_HEAD, NOTICE_HEAD]


def test_a_network_error_sends_the_message_the_next_evening_without_an_error(world, monkeypatch, caplog):
    sent = []
    with pytest.raises(TimedOut):  # a WARNING in bot/handlers.on_error (B-060)
        evening(monkeypatch, telegram(sent, lambda text: TimedOut() if text.startswith("📏") else None))
    assert heads(sent) == ["ROBOT", NOTICE_HEAD]
    assert not sent_marker(world.decision).exists() and not refused_marker(world.decision).exists()
    assert errors(caplog) == []

    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert heads(sent) == ["ROBOT", DECISION_HEAD] and "06.01.2027" in sent[1]

    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=2))
    assert sent == ["ROBOT"] and errors(caplog) == []


def test_at_most_one_s4_error_an_evening(world, monkeypatch, caplog):
    """A refusal set aside, a marker that cannot be written and a failed check on one evening: one ERROR line."""
    make_records(world)  # yesterday's records, not sent

    def broken(**kwargs):
        raise RuntimeError("veri yok")

    monkeypatch.setattr(forward, "score_log", broken)
    sent = []
    with refuse_writes("s5_bildirim.json.gonderildi"):
        evening(monkeypatch, telegram(sent, lambda text: BadRequest("Message is too long")
                                      if text.startswith("📏") else None))
    assert heads(sent) == ["ROBOT", NOTICE_HEAD]
    lines = errors(caplog)
    assert len(lines) == 1, lines
    assert "S4 decision check failed" in lines[0] and "s4_reddedilen_ilk_karar_2027-01-06.txt" in lines[0]
    assert "s5_bildirim.json" in lines[0]


def test_a_corrupt_record_and_a_failed_check_are_one_error(world, monkeypatch, caplog):
    make_records(world)
    world.notice.write_text("{", encoding="utf-8")

    def broken(**kwargs):
        raise RuntimeError("veri yok")

    monkeypatch.setattr(forward, "score_log", broken)
    sent = []
    evening(monkeypatch, telegram(sent))
    assert heads(sent) == ["ROBOT", DECISION_HEAD]  # a failed check never holds back an unsent message
    assert len(errors(caplog)) == 1 and "S4 decision check failed" in errors(caplog)[0]


def test_a_refused_message_whose_side_file_cannot_be_written_stays(world, monkeypatch, caplog):
    sent = []
    with refuse_writes("s4_reddedilen_"):
        evening(monkeypatch, telegram(sent, lambda text: BadRequest("Message is too long")
                                      if text.startswith("📏") else None))
    assert not refused_marker(world.decision).exists() and not list(world.dir.glob("s4_reddedilen_*"))
    assert len(errors(caplog)) == 1

    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert heads(sent) == ["ROBOT", DECISION_HEAD]  # nothing lost


def test_a_refusal_marker_that_cannot_be_written_keeps_the_side_file_and_tries_again(world, monkeypatch, caplog):
    sent = []
    with refuse_writes(".reddedildi"):
        evening(monkeypatch, telegram(sent, lambda text: BadRequest("Message is too long")
                                      if text.startswith("📏") else None))
    assert (world.dir / "s4_reddedilen_ilk_karar_2027-01-06.txt").exists()
    assert not refused_marker(world.decision).exists() and len(errors(caplog)) == 1

    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert heads(sent) == ["ROBOT", DECISION_HEAD]


# --- migration from logs/s4_bekleyen_bildirim.json (B-002 design) --------------------------------------------------


def test_migration_a_record_still_in_the_old_list_is_sent_and_one_missing_from_it_was_sent(world, monkeypatch,
                                                                                          caplog):
    texts = make_records(world)
    world.pending.write_text(json.dumps([texts[0]], ensure_ascii=False, indent=1), encoding="utf-8")
    old = world.pending.read_bytes()

    sent = []
    evening(monkeypatch, telegram(sent))
    assert heads(sent) == ["ROBOT", DECISION_HEAD]  # still waiting in the old list: sent now
    assert sent_marker(world.notice).exists()  # not in the readable old list: the old design sent it
    assert sent_marker(world.decision).exists()
    assert world.pending.read_bytes() == old  # never deleted or rewritten
    assert problems(caplog) == []


def test_migration_an_empty_old_list_means_both_were_sent(world, monkeypatch):
    make_records(world)
    world.pending.write_text("[]", encoding="utf-8")
    sent = []
    evening(monkeypatch, telegram(sent))
    assert sent == ["ROBOT"]
    assert sent_marker(world.decision).exists() and sent_marker(world.notice).exists()
    assert world.pending.read_text(encoding="utf-8") == "[]"


@pytest.mark.parametrize("content", ['["ilk karar", "S5 bild', '{"a": 1}', "[1, 2]"])
def test_migration_an_unreadable_old_list_counts_as_unsent(world, monkeypatch, content):
    make_records(world)
    world.pending.write_text(content, encoding="utf-8")
    sent = []
    evening(monkeypatch, telegram(sent))
    assert heads(sent) == ["ROBOT", DECISION_HEAD, NOTICE_HEAD]  # a duplicate rather than a loss
    assert world.pending.read_text(encoding="utf-8") == content


def test_migration_a_locked_old_list_counts_as_unsent(world, monkeypatch):
    make_records(world)
    world.pending.write_text("[]", encoding="utf-8")
    sent = []
    with unreadable(world.pending):
        evening(monkeypatch, telegram(sent))
    assert heads(sent) == ["ROBOT", DECISION_HEAD, NOTICE_HEAD]


def test_migration_matches_the_old_message_by_its_first_line(world, monkeypatch):
    """The old list holds the text check() returned then; the first line (kind and date) names the record even if a
    later line was worded differently, so a waiting message is never taken for a sent one."""
    texts = make_records(world)
    world.pending.write_text(json.dumps([texts[0] + "\n(eski sürüm satırı)"], ensure_ascii=False), encoding="utf-8")
    sent = []
    evening(monkeypatch, telegram(sent))
    assert heads(sent) == ["ROBOT", DECISION_HEAD] and sent[1] == texts[0]


def test_a_record_written_after_the_migration_is_sent_although_the_old_list_stays(world, monkeypatch, caplog):
    """The old list is never deleted; a decision made on a later evening is not in it and must still go."""
    world.pending.write_text("[]", encoding="utf-8")
    world.log = log_of(40)
    sent = []
    evening(monkeypatch, telegram(sent), WEDNESDAY - timedelta(days=1))
    assert sent == ["ROBOT"]

    world.log = log_of()
    sent.clear()
    evening(monkeypatch, telegram(sent))
    assert heads(sent) == ["ROBOT", DECISION_HEAD, NOTICE_HEAD]
    assert world.pending.read_text(encoding="utf-8") == "[]"
    assert problems(caplog) == []


def test_a_migration_that_cannot_be_recorded_makes_no_new_decision_that_evening(world, monkeypatch, caplog):
    """If the migration cannot be recorded, a record written that evening could later be taken for an old one:
    check() waits a day (one ERROR line), nothing is lost."""
    world.pending.write_text("[]", encoding="utf-8")
    sent = []
    with refuse_writes("s4_bekleyen_bildirim.json."):
        evening(monkeypatch, telegram(sent))
    assert sent == ["ROBOT"] and not world.decision.exists()
    assert len(errors(caplog)) == 1

    caplog.clear()
    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert heads(sent) == ["ROBOT", DECISION_HEAD, NOTICE_HEAD] and "07.01.2027" in sent[1]
    assert errors(caplog) == []


def test_an_old_list_that_appears_after_the_first_evening_never_marks_a_record_sent(world, monkeypatch):
    """Rolled back to a B-002 version and installed again: that version can leave a logs/s4_bekleyen_bildirim.json
    (it writes one only with a new message; [] once that went) after this design already ran. A record the new design wrote and could not send is not in that list
    and must still go; the migration is recorded on the first evening even when there was no list to migrate."""
    world.log = log_of(40)
    sent = []
    evening(monkeypatch, telegram(sent), WEDNESDAY - timedelta(days=1))  # first evening of this design, no list
    assert sent == ["ROBOT"]

    world.log = log_of()
    with pytest.raises(TimedOut):
        evening(monkeypatch, telegram(sent, lambda text: TimedOut() if text.startswith("📏") else None))
    world.pending.write_text("[]", encoding="utf-8")  # the rolled-back version sent nothing of it

    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=2))
    assert heads(sent) == ["ROBOT", DECISION_HEAD]


# --- audit 23.12.2026 on 12ae280 (F1-F4) ---------------------------------------------------------------------------


def evening_handled(monkeypatch, send, now=WEDNESDAY):
    """The 21:00 job as the bot runs it: an exception it raises goes to bot/handlers.on_error, which writes that
    evening's line for it (ERROR, or a WARNING for a network failure), so caplog holds every line of the evening."""

    try:
        evening(monkeypatch, send, now)
    except Exception as exc:  # noqa: BLE001 - python-telegram-bot hands it to the error handler
        context = SimpleNamespace(error=exc, job=SimpleNamespace(name=scheduler.OTONOM_JOB, chat_id=42))
        asyncio.run(handlers.on_error(None, context))


def warnings_naming(caplog, name):
    return [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING and name in r.getMessage()]


NOT_NETWORK = {  # send failures that bot/handlers.on_error writes as an ERROR line
    "Forbidden": lambda: Forbidden("Forbidden: bot was blocked by the user"),
    "RetryAfter": lambda: RetryAfter(30),
    "RuntimeError": lambda: RuntimeError("beklenmeyen hata"),
}
S4_FAILURES = {**NOT_NETWORK, "BadRequest": lambda: BadRequest("Message is too long"), "TimedOut": TimedOut}


SUMMARY_FAILURES = {**NOT_NETWORK, "BadRequest": lambda: BadRequest("Chat not found")}  # an ERROR in on_error too (A4)


@pytest.mark.parametrize("s4_failure", sorted(S4_FAILURES))
@pytest.mark.parametrize("summary_failure", sorted(SUMMARY_FAILURES))
def test_summary_failed_and_an_s4_send_failure_is_one_error_and_the_message_waits(world, monkeypatch, caplog,
                                                                                  summary_failure, s4_failure):
    """F1: the summary's own ERROR line (bot/handlers.on_error) marks the evening. An S4 message that fails as well,
    whatever the failure, keeps no marker, adds no second ERROR line and goes the next evening (612b0b9 wrote one
    line; 12ae280 wrote two when both failed with the same non-network error)."""
    summary_error, s4_error = SUMMARY_FAILURES[summary_failure](), S4_FAILURES[s4_failure]()
    sent = []
    evening_handled(monkeypatch, telegram(sent, lambda text: summary_error if text == "ROBOT"
                                          else s4_error if text.startswith("📏") else None))
    assert heads(sent) == [NOTICE_HEAD]
    lines = errors(caplog)
    assert len(lines) == 1, lines  # gate row 2: one evening, one ERROR line
    assert not sent_marker(world.decision).exists() and not refused_marker(world.decision).exists()
    assert not list(world.dir.glob("s4_reddedilen_*"))
    assert sent_marker(world.notice).exists()

    caplog.clear()
    sent.clear()
    evening_handled(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert heads(sent) == ["ROBOT", DECISION_HEAD] and "06.01.2027" in sent[1]
    assert problems(caplog) == []

    sent.clear()
    evening_handled(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=2))
    assert sent == ["ROBOT"]  # delivered once


@pytest.mark.parametrize("s4_failure", sorted(S4_FAILURES))
@pytest.mark.parametrize("summary_failure", ["Forbidden", "NetworkError", "TimedOut"])
def test_s4_messages_kept_while_the_summary_failed_are_named_in_one_warning(world, monkeypatch, caplog,
                                                                            summary_failure, s4_failure):
    """F3: with the summary failed, an S4 send failure (a BadRequest after a network failure of the summary
    included) was logged nowhere. It is one WARNING line naming the records (a WARNING does not close the gate);
    the next evening, a normal one, writes none."""
    network = {"NetworkError": lambda: NetworkError("httpx.ConnectError: getaddrinfo failed"), "TimedOut": TimedOut}
    summary_error = {**NOT_NETWORK, **network}[summary_failure]()
    s4_error = S4_FAILURES[s4_failure]()
    sent = []
    evening_handled(monkeypatch, telegram(sent, lambda text: summary_error if text == "ROBOT" else s4_error))
    assert sent == []
    named = warnings_naming(caplog, "s4_ilk_karar.json")
    assert len(named) == 1, named
    assert "s5_bildirim.json" in named[0] and s4_failure in named[0]
    assert len(errors(caplog)) == (0 if summary_failure in network else 1)  # on_error's line for the summary
    assert not list(world.dir.glob("*.gonderildi")) and not list(world.dir.glob("*.reddedildi"))
    assert not list(world.dir.glob("s4_reddedilen_*"))

    caplog.clear()
    sent.clear()
    evening_handled(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert heads(sent) == ["ROBOT", DECISION_HEAD, NOTICE_HEAD]
    assert problems(caplog) == []


@pytest.mark.parametrize("s4_failure", sorted(NOT_NETWORK))
def test_summary_through_and_an_s4_failure_that_is_no_refusal_is_one_error_and_goes_later(world, monkeypatch, caplog,
                                                                                          s4_failure):
    """F2: Forbidden, RetryAfter or another exception on an S4 message while the summary went through. The message
    was not delivered, so it keeps no marker; the job raises nothing and writes one ERROR line naming it; the next
    evening delivers it, once."""
    s4_error = NOT_NETWORK[s4_failure]()
    sent = []
    evening(monkeypatch, telegram(sent, lambda text: s4_error if text.startswith("📏") else None))  # raises nothing
    assert heads(sent) == ["ROBOT", NOTICE_HEAD]
    lines = errors(caplog)
    assert len(lines) == 1, lines
    assert "s4_ilk_karar.json" in lines[0] and s4_failure in lines[0]
    assert not sent_marker(world.decision).exists() and not refused_marker(world.decision).exists()
    assert not list(world.dir.glob("s4_reddedilen_*"))
    assert sent_marker(world.notice).exists()

    caplog.clear()
    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert heads(sent) == ["ROBOT", DECISION_HEAD] and "06.01.2027" in sent[1]
    assert problems(caplog) == []

    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=2))
    assert sent == ["ROBOT"]


def test_two_s4_failures_with_the_summary_through_are_one_error_line(world, monkeypatch, caplog):
    sent = []
    evening(monkeypatch, telegram(sent, lambda text: None if text == "ROBOT" else Forbidden("Forbidden: blocked")))
    assert sent == ["ROBOT"]
    lines = errors(caplog)
    assert len(lines) == 1 and "s4_ilk_karar.json" in lines[0] and "s5_bildirim.json" in lines[0]
    assert not list(world.dir.glob("*.gonderildi")) and not list(world.dir.glob("*.reddedildi"))

    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert heads(sent) == ["ROBOT", DECISION_HEAD, NOTICE_HEAD]


def test_run_gives_its_problems_to_migrate(world, caplog):
    """F4 (a): a migration that cannot be recorded is a line of the evening's one ERROR, not a line of its own."""
    world.pending.write_text("[]", encoding="utf-8")
    found = s4_decision.Problems()
    with refuse_writes("s4_bekleyen_bildirim.json."):
        assert s4_decision.run(DAY, found) == []
    assert errors(caplog) == []  # nothing written before the evening ends
    assert len(found.lines) == 1 and "s4_bekleyen_bildirim.json" in found.lines[0]
    assert not world.decision.exists()
    found.write()
    assert len(errors(caplog)) == 1


def test_migration_keeps_a_record_it_cannot_read_unsent(world, monkeypatch, caplog):
    """F4 (b): with a readable old list a record missing from it counts as sent, but one the migration cannot read
    is never marked: it stays outstanding (a duplicate rather than a loss) and the migration is still recorded."""
    make_records(world)
    world.pending.write_text("[]", encoding="utf-8")
    sent = []
    with unreadable(world.decision):
        evening(monkeypatch, telegram(sent))
    assert sent == ["ROBOT"]
    assert sent_marker(world.notice).exists() and not sent_marker(world.decision).exists()
    assert (world.dir / "s4_bekleyen_bildirim.json.tasindi").exists()
    lines = errors(caplog)
    assert len(lines) == 1 and "s4_ilk_karar.json" in lines[0] and "check failed" not in lines[0]

    sent.clear()
    evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert heads(sent) == ["ROBOT", DECISION_HEAD]


@pytest.mark.parametrize("content", ["[1, 2]", '["x", 2]', '{"a": 1}', '"metin"'])
def test_migration_an_old_list_that_is_not_a_list_of_texts_is_its_warning_and_no_error(world, monkeypatch, caplog,
                                                                                        content):
    """F4 (c): only a list of strings is the B-002 list; anything else counts as unreadable, with its WARNING."""
    make_records(world)
    world.pending.write_text(content, encoding="utf-8")
    sent = []
    evening(monkeypatch, telegram(sent))
    assert heads(sent) == ["ROBOT", DECISION_HEAD, NOTICE_HEAD]
    named = warnings_naming(caplog, "s4_bekleyen_bildirim.json")
    assert len(named) == 1 and "okunamadı" in named[0]
    assert errors(caplog) == []
    assert (world.dir / "s4_bekleyen_bildirim.json.tasindi").exists()


def test_the_one_s4_error_line_carries_the_first_exceptions_traceback(caplog):
    """F4 (d)."""
    first, second = RuntimeError("ilk"), ValueError("ikinci")
    for exc in (first, second):
        try:
            raise exc
        except Exception:  # noqa: BLE001 - each gets a traceback
            pass
    found = s4_decision.Problems()
    found.add("a", first)
    found.add("b")
    found.add("c", second)
    found.write()
    found.write()  # nothing left: no second line
    records = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert len(records) == 1 and records[0].getMessage() == "S4 bildirimi: a | b | c"
    assert records[0].exc_info[1] is first
    assert first.__traceback__ is not None and records[0].exc_info[2] is first.__traceback__


def test_a_failed_check_writes_its_traceback_with_the_evenings_line(world, monkeypatch, caplog):
    boom = RuntimeError("veri yok")

    def broken(**kwargs):
        raise boom

    monkeypatch.setattr(forward, "score_log", broken)
    evening(monkeypatch, telegram([]))
    records = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert len(records) == 1 and records[0].exc_info[1] is boom


def test_mark_sent_says_false_when_the_marker_cannot_be_written(world, caplog):
    """F4 (e)."""
    make_records(world)
    with refuse_writes(".gonderildi"):
        assert s4_decision.mark_sent(world.decision) is False
    lines = errors(caplog)
    assert len(lines) == 1 and "s4_ilk_karar.json.gonderildi" in lines[0]

    found = s4_decision.Problems()
    with refuse_writes(".gonderildi"):
        assert s4_decision.mark_sent(world.notice, found) is False
    assert len(found.lines) == 1 and len(errors(caplog)) == 1  # the given Problems holds it
    assert [key for key, _ in s4_decision.outstanding()] == [world.decision, world.notice]


def test_a_notice_text_that_cannot_be_built_leaves_no_notice_file(tmp_path, monkeypatch):
    """F4 (f): the notice is written once; its text is built before the file, so a text that cannot be built leaves
    no record that every later evening would fail to rebuild."""
    files = dict(decision=tmp_path / "s4_ilk_karar.json", drafts=tmp_path / "taslak",
                 notice=tmp_path / "s5_bildirim.json")
    real = s4_decision._notice_text

    def broken(day, passing):
        raise KeyError("low99_after_cost")

    monkeypatch.setattr(s4_decision, "_notice_text", broken)
    with pytest.raises(KeyError):
        s4_decision.check(DAY, log_of(), {}, **files)
    assert files["decision"].exists() and not files["notice"].exists()

    monkeypatch.setattr(s4_decision, "_notice_text", real)
    assert heads(s4_decision.check(DAY + timedelta(days=1), log_of(47), {}, **files)) == [NOTICE_HEAD]
    assert [key for key, _ in s4_decision.outstanding(files["decision"], files["notice"])] == [files["decision"],
                                                                                              files["notice"]]


# --- recheck 23.12.2026 on db39bd3 (nits N2, N3) -------------------------------------------------------------------


def summary_down():
    return NetworkError("httpx.ConnectError: getaddrinfo failed")


def assert_kept_in_one_warning(world, caplog, kept: Path, other: Path):
    """The evening's S4 lines when the summary failed with a network error and only `kept` stayed outstanding."""

    named = warnings_naming(caplog, kept.name)
    assert len(named) == 1, named
    assert "BadRequest" in named[0] and other.name not in named[0]
    assert warnings_naming(caplog, other.name) == []
    assert errors(caplog) == []  # on_error writes the summary's network failure as a WARNING
    assert not sent_marker(kept).exists() and not refused_marker(kept).exists()
    assert not list(world.dir.glob("s4_reddedilen_*"))


def test_f3_one_kept_decision_while_the_summary_failed_is_named_in_one_warning(world, monkeypatch, caplog):
    """N3 (a): the summary fails with a network error, the first decision gets a BadRequest and the S5 notice goes.
    The one record kept is named in one WARNING and the notice that went is not; no ERROR, no marker; the next
    evening delivers it, once. Pins `if waiting:` against `len(waiting) > 1` and `len(waiting) == len(extra)`."""
    sent = []
    evening_handled(monkeypatch, telegram(sent, lambda text: summary_down() if text == "ROBOT"
                                          else BadRequest("Message is too long") if text.startswith(DECISION_HEAD)
                                          else None))
    assert heads(sent) == [NOTICE_HEAD]
    assert_kept_in_one_warning(world, caplog, kept=world.decision, other=world.notice)
    assert sent_marker(world.notice).exists()

    caplog.clear()
    sent.clear()
    evening_handled(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert heads(sent) == ["ROBOT", DECISION_HEAD] and "06.01.2027" in sent[1]
    assert problems(caplog) == []

    sent.clear()
    evening_handled(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=2))
    assert sent == ["ROBOT"]  # delivered once


def test_f3_one_kept_notice_alone_outstanding_while_the_summary_failed_is_named_in_one_warning(world, monkeypatch,
                                                                                               caplog):
    """N3 (b): evening 1 the summary goes and the S5 notice times out; evening 2 only the notice is outstanding, the
    summary fails with a network error and the notice gets a BadRequest. One WARNING names the notice and not the
    decision; no ERROR, no marker; the next evening delivers it, once."""
    sent = []
    evening_handled(monkeypatch, telegram(sent, lambda text: TimedOut() if text.startswith(NOTICE_HEAD) else None))
    assert heads(sent) == ["ROBOT", DECISION_HEAD]
    assert sent_marker(world.decision).exists() and not sent_marker(world.notice).exists()
    assert errors(caplog) == []
    assert [key for key, _ in s4_decision.outstanding()] == [world.notice]

    caplog.clear()
    sent.clear()
    evening_handled(monkeypatch, telegram(sent, lambda text: summary_down() if text == "ROBOT"
                                          else BadRequest("Message is too long")), WEDNESDAY + timedelta(days=1))
    assert sent == []
    assert_kept_in_one_warning(world, caplog, kept=world.notice, other=world.decision)

    caplog.clear()
    sent.clear()
    evening_handled(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=2))
    assert heads(sent) == ["ROBOT", NOTICE_HEAD] and "06.01.2027" in sent[1]
    assert problems(caplog) == []

    sent.clear()
    evening_handled(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=4))  # Sunday: Saturday writes logs/
    assert sent == ["ROBOT"]  # delivered once


NOT_MODIFIED = {  # as the test text, and as Telegram words it (python-telegram-bot drops "Bad Request: ")
    "short": "Message is not modified",
    "telegram": "Bad Request: message is not modified: specified new message content and reply markup are exactly "
                "the same as a current content and reply markup of the message",
}


@pytest.mark.parametrize("wording", sorted(NOT_MODIFIED))
def test_message_is_not_modified_after_the_summary_went_is_a_warning_in_on_error_and_goes_later(world, monkeypatch,
                                                                                               caplog, wording):
    """N2: the summary goes and the first decision gets BadRequest('Message is not modified'). Nothing was refused
    for good, so nothing is set aside (no .reddedildi, no side file); the job raises it to bot/handlers.on_error,
    which writes one WARNING and no ERROR; the next evening delivers the message, once."""
    refusal = BadRequest(NOT_MODIFIED[wording])
    sent = []
    evening_handled(monkeypatch, telegram(sent, lambda text: refusal if text.startswith(DECISION_HEAD) else None))
    assert heads(sent) == ["ROBOT", NOTICE_HEAD]
    assert not refused_marker(world.decision).exists() and not list(world.dir.glob("s4_reddedilen_*"))
    assert not sent_marker(world.decision).exists() and sent_marker(world.notice).exists()
    assert errors(caplog) == []
    lines = [r.getMessage() for r in problems(caplog)]
    assert len(lines) == 1, lines  # on_error's line: only a raised exception reaches it
    assert lines[0] == f"Telegram'a mesaj gönderilemedi: {scheduler.OTONOM_JOB} (BadRequest: {refusal})"

    caplog.clear()
    sent.clear()
    evening_handled(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=1))
    assert heads(sent) == ["ROBOT", DECISION_HEAD] and "06.01.2027" in sent[1]
    assert problems(caplog) == []

    sent.clear()
    evening_handled(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=2))
    assert sent == ["ROBOT"]  # delivered once


# --- independent audit 24.12.2026 on 90dd4d5: changes that stayed green (T1, U5) ----------------------------------


def test_the_evenings_error_line_is_written_although_the_job_raises(world, monkeypatch, caplog):
    """T1: the decision times out (the job raises it to on_error) and the S5 notice gets a Forbidden (a line of the
    evening's ERROR). Written after `raise failed` instead of in the `finally`, that line would be lost."""
    failures = {DECISION_HEAD: TimedOut, NOTICE_HEAD: lambda: Forbidden("Forbidden: blocked")}
    sent = []
    with pytest.raises(TimedOut):
        evening(monkeypatch, telegram(sent, lambda text: next((make() for head, make in failures.items()
                                                               if text.startswith(head)), None)))
    assert sent == ["ROBOT"]
    lines = errors(caplog)
    assert len(lines) == 1 and "s5_bildirim.json" in lines[0] and "Forbidden" in lines[0], lines
    assert "s4_ilk_karar.json" not in lines[0]  # the network failure is on_error's WARNING


@pytest.mark.parametrize("summary_failure, count", [("Forbidden", 2), ("TimedOut", 1)])
def test_a_failed_summary_and_a_failed_check_keep_both_lines(world, monkeypatch, caplog, summary_failure, count):
    """T1, B1 (a), accepted: the summary's failure is on_error's line (an ERROR unless it is a network failure) and
    the failed check is the S4 path's own ERROR line; neither hides the other."""
    def broken(**kwargs):
        raise RuntimeError("veri yok")

    monkeypatch.setattr(forward, "score_log", broken)
    summary_error = {**NOT_NETWORK, "TimedOut": TimedOut}[summary_failure]()
    evening_handled(monkeypatch, telegram([], lambda text: summary_error))
    lines = errors(caplog)
    assert len(lines) == count, lines
    assert len([line for line in lines if "S4 decision check failed" in line]) == 1


def test_a_run_that_raises_is_the_evenings_error_line_and_the_summary_goes(world, monkeypatch, caplog):
    """U5: run() reports its own failures; if it raises all the same, the job writes the line, with the traceback."""
    boom = RuntimeError("beklenmeyen hata")

    def broken(day, problems=None):
        raise boom

    monkeypatch.setattr(s4_decision, "run", broken)
    sent = []
    evening(monkeypatch, telegram(sent))
    assert sent == ["ROBOT"]
    records = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert len(records) == 1 and records[0].exc_info[1] is boom
    assert "S4 decision check failed (RuntimeError: beklenmeyen hata)" in records[0].getMessage()


@pytest.mark.parametrize("why", ["not json", "not utf-8", "locked"])
def test_migration_an_old_list_that_cannot_be_read_is_its_warning_and_no_error(world, monkeypatch, caplog, why):
    """U5: with `_old_list` catching only OSError or only ValueError the messages still went, so the tests above
    stayed green; the evening then had an ERROR line and no migration."""
    make_records(world)
    world.pending.write_bytes({"not json": b'["ilk karar", "S5 bild', "not utf-8": b"[\"\xff\"]", "locked": b"[]"}[why])
    sent = []
    with unreadable(world.pending) if why == "locked" else nullcontext():
        evening(monkeypatch, telegram(sent))
    assert heads(sent) == ["ROBOT", DECISION_HEAD, NOTICE_HEAD]
    named = warnings_naming(caplog, "s4_bekleyen_bildirim.json")
    assert len(named) == 1 and "okunamadı" in named[0]
    assert errors(caplog) == []
    assert (world.dir / "s4_bekleyen_bildirim.json.tasindi").exists()


def test_a_decision_text_that_cannot_be_built_leaves_no_file(tmp_path, monkeypatch):
    """U5: the decision is written once, so its message is built first (the notice's twin is F4 (f) above)."""
    files = dict(decision=tmp_path / "s4_ilk_karar.json", drafts=tmp_path / "taslak",
                 notice=tmp_path / "s5_bildirim.json")

    def broken(day, decision):
        raise KeyError("verdict")

    monkeypatch.setattr(s4_decision, "_decision_text", broken)
    with pytest.raises(KeyError):
        s4_decision.check(DAY, log_of(), {}, **files)
    assert sorted(p.name for p in tmp_path.rglob("*")) == []


def test_migration_a_sent_marker_that_cannot_be_written_is_one_error_and_a_duplicate(world, monkeypatch, caplog):
    """U5: the old design sent both records; the notice's marker cannot be written during the migration. The message
    goes once more (a duplicate rather than a loss), in one ERROR line, and the migration is recorded."""
    make_records(world)
    world.pending.write_text("[]", encoding="utf-8")
    sent = []
    with refuse_writes("s5_bildirim.json.gonderildi"):
        evening(monkeypatch, telegram(sent))
    assert heads(sent) == ["ROBOT", NOTICE_HEAD]
    assert sent_marker(world.decision).exists() and not sent_marker(world.notice).exists()
    assert (world.dir / "s4_bekleyen_bildirim.json.tasindi").exists()
    lines = errors(caplog)
    assert len(lines) == 1 and "eski düzen göndermişti" in lines[0], lines


# --- S204: a Saturday evening of these tests ---------------------------------------------------------------------


def test_a_saturday_evening_writes_nothing_under_the_real_logs(world, monkeypatch):
    """S204: on a Saturday the 21:00 job also writes the weekly SLO table and its series (K-17, K-93 (3)). In this
    world they belong to tmp_path, like every other file. A write that aims at the real logs/ is named and refused
    here (both writers make their folder first), so this test cannot leave a file there itself."""
    real_logs, touched = paths.LOG_DIR, []

    def watched(name):
        real = getattr(Path, name)

        def method(self, *args, **kwargs):
            if real_logs in (self, *self.parents):
                touched.append(f"{name} {self.name}")
                raise PermissionError(13, "the real logs folder", str(self))
            return real(self, *args, **kwargs)
        return method

    sent = []
    with mock.patch.multiple(Path, **{name: watched(name)
                                      for name in ("mkdir", "write_text", "write_bytes", "touch", "replace")}):
        evening(monkeypatch, telegram(sent), WEDNESDAY + timedelta(days=3))

    assert touched == []
    assert (world.dir / "haftalik_slo" / "2027-01-09.txt").read_text(encoding="utf-8") == sent[0] + "\n"
    assert sent[0].startswith("ROBOT") and heads(sent[1:]) == [DECISION_HEAD, NOTICE_HEAD]
