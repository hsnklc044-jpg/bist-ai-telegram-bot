"""22.12.2026 DNS line (owner, coordinator session, 22.12: "İstisna veriyorum"): gate row 2 skips one ERROR, once.

On 22.12.2026 18:33:42 a short DNS outage (getaddrinfo 11002, 18:32:31-18:33:17 ping and Telegram retry warnings)
made __main__ log "Screen subscriptions failed". Row 2 counts every ERROR since the bot's start and the bot is never
restarted by hand, so every install waited. As with S195 the exception is bound to that exact line (time, level,
logger) and to the live SHA it happened on (7bdbee1); after the first install the live SHA changes and it has no
effect. S195 keeps its own binding.
"""

import importlib.util
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("surum_kapisi", ROOT / "scripts" / "surum_kapisi.py")
kapi = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kapi)

VERSION = "0.99.184"
LIVE_SHA = "7bdbee152b4b8be0691e3d6e2714150631d15745"
START = f"2026-12-21 20:52:21,001 | INFO | bot.application | QuantBIST v{VERSION} Telegram bot started (x)."
BEATS = [datetime(2026, 12, 21, 20, 57) + timedelta(minutes=5 * i) for i in range(3)]
DNS = "2026-12-22 18:33:42,282 | ERROR | __main__ | Screen subscriptions failed"


def test_the_dns_line_is_not_counted_while_the_live_sha_is_7bdbee1():
    ok, detail = kapi.live_health([START, DNS], BEATS, VERSION, LIVE_SHA)

    assert ok, detail
    assert "0 ERROR" in detail
    assert "tek seferlik istisna 1 (sahip 22.12: 2026-12-22 18:33:42 __main__)" in detail


def test_after_the_first_install_the_dns_exception_is_gone():
    ok, detail = kapi.live_health([START, DNS], BEATS, VERSION, "0" * 40)

    assert not ok
    assert "1 ERROR" in detail


def test_another_second_or_logger_still_counts():
    other_second = DNS.replace("18:33:42", "18:33:43")
    other_logger = DNS.replace("__main__", "bot.handlers")
    for line in (other_second, other_logger):
        ok, _ = kapi.live_health([START, line], BEATS, VERSION, LIVE_SHA)
        assert not ok


def test_a_second_error_after_the_dns_line_still_closes_row_2():
    later = "2026-12-22 19:00:00,000 | ERROR | __main__ | something else"
    ok, detail = kapi.live_health([START, DNS, later], BEATS, VERSION, LIVE_SHA)

    assert not ok
    assert "1 ERROR" in detail


def test_the_dns_line_does_not_count_on_the_s195_sha_and_s195_not_on_7bdbee1():
    s195 = "2026-12-17 15:35:36,499 | ERROR | bot.handlers | Conflict"
    assert not kapi.one_time_exception(DNS, "4da1da773fee76f1c489f9755c7214525d2b7cff")
    assert not kapi.one_time_exception(s195, LIVE_SHA)
    assert kapi.one_time_exception(DNS, LIVE_SHA)


def test_another_message_in_the_same_second_and_logger_still_counts():
    other = "2026-12-22 18:33:42,900 | ERROR | __main__ | Daily report failed"
    ok, detail = kapi.live_health([START, other], BEATS, VERSION, LIVE_SHA)

    assert not ok
    assert "1 ERROR" in detail


def test_without_a_live_sha_the_dns_line_still_counts():
    ok, _ = kapi.live_health([START, DNS], BEATS, VERSION)

    assert not ok
