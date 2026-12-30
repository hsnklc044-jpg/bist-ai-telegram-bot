"""Leave a trace (audit 28.11.2026; S146 = B-044, S148 = B-055, S150 = B-045, and S195 of 17.12.2026).

- S146: a failed copy of a sent message, an unreadable saved-screens file, a trial count that could not be written, a
  failed support/resistance block and a failed second USD/TRY source were dropped by a broad except without a line.
  Each is now ONE WARNING (not ERROR: the release gate's row 2 counts ERROR lines) and the answer stays as it was.
- S148: a failed read of TCMB's CPI table is one WARNING; it is still not retried.
- S150: the provenance record called the machine's local time Istanbul time; on a UTC machine (CI) it was 3 hours early.
- S195: the "two bots with one token" ERROR was written once per process, so a conflict that lasted or came back later
  left nothing in the log.

What reaches the log from a network failure or from a message's own copy is the exception's type, never its text: the
text can hold an address with a key, or the message itself.
"""

import logging
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import pytest

from bot import analysis
from core.infrastructure import outbox
from core.market import macro
from core.screen import command

ROOT = Path(__file__).resolve().parents[1]
SECRET = "https://example.invalid/data?key=GIZLI-ANAHTAR"
CPI_HEADER = "period,monthly_pct,annual_pct,published,published_note\n"


def lines(caplog, name: str) -> list[logging.LogRecord]:
    return [r for r in caplog.records if r.name == name and r.levelno >= logging.WARNING]


def one_warning(caplog, name: str) -> logging.LogRecord:
    found = lines(caplog, name)
    assert [r.levelno for r in found] == [logging.WARNING]
    return found[0]


def raising(exc: Exception):
    def broken(*args, **kwargs):
        raise exc

    return broken


# --- S146 ----------------------------------------------------------------------------------------


def test_s146_a_copy_that_could_not_be_written_is_one_warning_without_the_message(caplog, monkeypatch):
    monkeypatch.setattr("builtins.open", raising(PermissionError(f"metin {SECRET}")))
    outbox.record("günlük rapor", "rapor metni", True, now=datetime(2026, 12, 30, 9, 0), archive=False)
    monkeypatch.undo()

    line = one_warning(caplog, "core.infrastructure.outbox")
    text = logging.Formatter().format(line)
    assert "PermissionError" in text and "günlük rapor" in text  # what failed, and whose message has no copy
    assert "rapor metni" not in text and SECRET not in text


def test_s146_a_written_copy_leaves_no_line(caplog):
    outbox.record("bot", "merhaba", True)
    assert lines(caplog, "core.infrastructure.outbox") == []


@pytest.fixture
def damaged_screens(tmp_path):
    path = tmp_path / "damaged.csv"
    path.write_bytes(b"")  # 0 bytes: not even the header
    return path


def test_s146_tara_with_a_damaged_saved_file_still_answers_and_says_so_in_the_log(caplog, damaged_screens):
    query, answer = command.resolve(["rsi<30"], saved_path=damaged_screens)

    assert answer is None and query.text == command.parse("rsi<30").text
    line = one_warning(caplog, "core.screen.command")
    assert "damaged.csv" in logging.Formatter().format(line)  # the reason, with the file's name


def test_s146_tara_aciklama_with_a_damaged_saved_file_still_answers_and_says_so_in_the_log(caplog, damaged_screens):
    text = command.explain_text(["THYAO", "rsi<30"], live=lambda symbols: ({}, None), saved_path=damaged_screens)

    assert "THYAO için fiyat verisi yok" in text
    line = one_warning(caplog, "core.screen.command")
    assert "damaged.csv" in logging.Formatter().format(line)


def test_s146_no_saved_file_and_a_wrong_criterion_are_ordinary(caplog, tmp_path):
    missing = tmp_path / "none.csv"
    assert command.resolve(["rsi<30"], saved_path=missing)[1] is None
    assert command.resolve(["olmayan_alan<30"], saved_path=missing)[0] is None
    assert command.explain_text(["THYAO", "olmayan_alan<30"], saved_path=missing)
    assert lines(caplog, "core.screen.command") == []


def test_s146_a_trial_that_could_not_be_counted_is_one_warning_and_the_list_goes_out(caplog, monkeypatch):
    monkeypatch.setattr(command.universe, "symbols", lambda *a: ["THYAO.IS"])
    monkeypatch.setattr(command.engine, "run", lambda *a: "liste")
    monkeypatch.setattr(command.C, "record_trial", raising(OSError("disk dolu")))

    result = command.screen_list(command.parse("rsi<30"), chat_id=987654321, live=lambda s: ({}, None), suspects={})

    assert result == ("liste", None)
    text = logging.Formatter().format(one_warning(caplog, "core.screen.command"))
    assert "disk dolu" in text and "987654321" not in text


def test_s146_a_failed_level_block_is_one_warning_and_costs_only_the_block(caplog, monkeypatch):
    from core.reports import daily

    monkeypatch.setattr(daily, "adjusted_bars", raising(ValueError("bozuk mum")))

    assert analysis._level_block("THYAO.IS", 3) == ""
    text = logging.Formatter().format(one_warning(caplog, "bot.analysis"))
    assert "THYAO.IS" in text and "bozuk mum" in text


def test_s146_a_short_history_is_an_answer_not_a_failure(caplog):
    assert "seviye hesaplanamadı" in analysis._level_block("YOKYOK.IS", 3)  # nothing in the store
    assert lines(caplog, "bot.analysis") == []


def test_s146_a_failed_second_usd_source_is_one_warning_with_the_type_only(caplog):
    rates = pd.Series([40.0], index=pd.to_datetime(["2026-12-28"]))

    assert macro.second_source_check(rates, today=date(2026, 12, 30), fetch=raising(OSError(SECRET))) is None
    text = logging.Formatter().format(one_warning(caplog, "core.market.macro"))
    assert "OSError" in text and SECRET not in text


def test_s146_a_second_usd_source_without_a_common_day_is_ordinary(caplog):
    rates = pd.Series([40.0], index=pd.to_datetime(["2026-12-28"]))

    assert macro.second_source_check(rates, today=date(2026, 12, 30), fetch=lambda s, start: {}) is None
    assert lines(caplog, "core.market.macro") == []
