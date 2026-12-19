"""S195 (owner's G answer, 18.12.2026): gate row 2 does not count one ERROR line, once.

On 17.12.2026 15:35:36 Telegram refused a second connection with the bot's identity and bot.handlers logged one
ERROR. Row 2 closes on any ERROR of the bot since its start, so every install waited for a restart, and a restart
by hand resets the S3 counter. The owner wrote in the coordinator session: the line is not counted "only in the
next first install; the other rows and the other ERRORs stay as they are". The exception is bound to that exact
line (time, level, logger) and to the live SHA on which it happened (4da1da7): after the first install the live
SHA changes and the exception has no effect.
"""

import importlib.util
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("surum_kapisi", ROOT / "scripts" / "surum_kapisi.py")
kapi = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kapi)

VERSION = "0.99.183"
LIVE_SHA = "4da1da773fee76f1c489f9755c7214525d2b7cff"
START = f"2026-12-16 20:49:10,001 | INFO | bot.application | QuantBIST v{VERSION} Telegram bot started (x)."
BEATS = [datetime(2026, 12, 16, 20, 54) + timedelta(minutes=5 * i) for i in range(3)]
S195 = "2026-12-17 15:35:36,499 | ERROR | bot.handlers | Bu token ile başka bir bağlantı var (Conflict)."


def test_the_s195_line_is_not_counted_while_the_live_sha_is_4da1da7():
    ok, detail = kapi.live_health([START, S195], BEATS, VERSION, LIVE_SHA)

    assert ok, detail
    assert "0 ERROR" in detail
    assert "tek seferlik istisna 1 (S195" in detail


def test_after_the_first_install_the_exception_is_gone():
    ok, detail = kapi.live_health([START, S195], BEATS, VERSION, "0" * 40)

    assert not ok
    assert "1 ERROR" in detail


def test_without_a_live_sha_the_line_still_counts():
    ok, _ = kapi.live_health([START, S195], BEATS, VERSION)

    assert not ok


def test_another_error_still_closes_row_2():
    other = "2026-12-17 15:40:00,100 | ERROR | bot.handlers | Telegram handler failed."

    ok, detail = kapi.live_health([START, S195, other], BEATS, VERSION, LIVE_SHA)

    assert not ok
    assert "1 ERROR" in detail


def test_same_time_but_another_logger_or_second_still_counts():
    other_logger = S195.replace("| bot.handlers |", "| bot.scheduler |")
    other_second = S195.replace("15:35:36", "15:35:37")

    assert not kapi.live_health([START, other_logger], BEATS, VERSION, LIVE_SHA)[0]
    assert not kapi.live_health([START, other_second], BEATS, VERSION, LIVE_SHA)[0]


def test_three_beats_are_still_needed():
    assert not kapi.live_health([START, S195], BEATS[:2], VERSION, LIVE_SHA)[0]
