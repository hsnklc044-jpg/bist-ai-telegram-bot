"""Audit B-040 (KARARLAR 16 (1), 29.11.2026): an ERROR line of the yfinance library does not close gate row 2.

Row 2 closed on any "| ERROR |" line after the bot's start, until the bot restarted. yfinance logs its own
"possibly delisted; no price data found" lines at ERROR (288 such lines in the live log on 16.11), so one
data hiccup kept the gate closed until a restart; on 19.11 the bot was restarted by hand for this, and a
hand restart breaks the S3 criterion "30 days without user intervention" (docs/MATURITY.md). Now only the
logger name decides: an ERROR from the "yfinance" logger (or a child of it) is counted as an external-source
warning; every other ERROR, the bot's own, still closes row 2. A data problem is still caught by row 3
(data freshness SLO).
"""

import importlib.util
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("surum_kapisi", ROOT / "scripts" / "surum_kapisi.py")
kapi = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kapi)

VERSION = "0.99.165"
START = f"2026-11-29 09:00:00,000 | INFO | bot.application | QuantBIST v{VERSION} Telegram bot started (x)."
BEATS = [datetime(2026, 11, 29, 9, 5) + timedelta(minutes=5 * i) for i in range(3)]
YF = ("2026-11-29 09:10:00,457 | ERROR | yfinance | $BERA.IS: possibly delisted; no price data found  "
      "(1d 2026-11-16 -> 2026-11-29)")
OWN = "2026-11-29 09:12:00,817 | ERROR | bot.handlers | Telegram handler failed."


def test_yfinance_error_does_not_close_row_2_and_is_counted():
    ok, detail = kapi.live_health([START, YF], BEATS, VERSION)

    assert ok, detail
    assert "0 ERROR" in detail
    assert "dış kaynak ERROR 1" in detail


def test_child_logger_of_yfinance_is_external_too():
    child = YF.replace("| yfinance |", "| yfinance.data |")

    ok, detail = kapi.live_health([START, child], BEATS, VERSION)

    assert ok, detail
    assert "dış kaynak ERROR 1" in detail


def test_own_error_still_closes_row_2_and_is_the_one_shown():
    ok, detail = kapi.live_health([START, YF, OWN], BEATS, VERSION)

    assert not ok
    assert "1 ERROR" in detail
    assert "dış kaynak ERROR 1" in detail
    assert "bot.handlers" in detail and "BERA" not in detail


def test_own_logger_whose_message_names_yfinance_still_closes_row_2():
    line = "2026-11-29 09:12:00,000 | ERROR | core.market.data | yfinance download failed for XU100"

    ok, detail = kapi.live_health([START, line], BEATS, VERSION)

    assert not ok, detail


def test_logger_name_only_starting_with_yfinance_is_not_external():
    line = YF.replace("| yfinance |", "| yfinance_cache |")

    ok, detail = kapi.live_health([START, line], BEATS, VERSION)

    assert not ok, detail


def test_external_errors_before_the_start_are_not_counted():
    early = YF.replace("2026-11-29 09:10:00,457", "2026-11-29 08:50:00,000")

    ok, detail = kapi.live_health([early, START], BEATS, VERSION)

    assert ok, detail
    assert "dış kaynak" not in detail
