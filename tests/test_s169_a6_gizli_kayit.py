"""S169 A6 (independent read 10.12.2026; merkez 11.12 Z59): the log scrubber caught only a token written as
digits:secret. A token URL-encoded as digits%3Asecret (an address in a library's error text) and the bot's own
token when its shape differs from the pattern went into the log file. Written before the fix: red first."""

from __future__ import annotations

import logging

from core.infrastructure import logger as qlogger
from core.infrastructure.outbox import scrub_secrets

SECRET = "AAH" + "x" * 32  # 35 characters, a token's secret part


def test_a_url_encoded_token_is_scrubbed():
    text = f"GET /bot123456789%3A{SECRET}/getMe failed; also 123456789%3a{SECRET}"
    out = scrub_secrets(text)
    assert SECRET not in out
    assert out.count("[gizli]") == 2


def test_the_plain_token_is_still_scrubbed():
    assert SECRET not in scrub_secrets(f"token 123456789:{SECRET} leaked")


def test_the_formatter_scrubs_the_bots_own_token_whatever_its_shape(monkeypatch):
    odd = "tok:" + "Z" * 20  # too short for the digits:secret shape, still the configured token
    monkeypatch.setenv("BOT_TOKEN", odd)
    record = logging.LogRecord("x", logging.ERROR, __file__, 1, f"refused: {odd} and {odd.replace(':', '%3A')}",
                               None, None)
    text = qlogger._SecretFreeFormatter(qlogger.LOG_FORMAT).format(record)
    assert odd not in text
    assert "Z" * 20 not in text


def test_the_formatter_leaves_ordinary_lines_alone(monkeypatch):
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    record = logging.LogRecord("x", logging.INFO, __file__, 1, "Telegram bot started", None, None)
    assert qlogger._SecretFreeFormatter(qlogger.LOG_FORMAT).format(record).endswith("Telegram bot started")


# --- independent audit 23.12.2026 (claude/a4a6-2312 71a3a10): the configured token leaves no piece behind ---------


def _format(text: str) -> str:
    record = logging.LogRecord("x", logging.ERROR, __file__, 1, text, None, None)
    return qlogger._SecretFreeFormatter(qlogger.LOG_FORMAT).format(record)


def test_a_configured_token_ending_in_a_dash_leaves_nothing_behind(monkeypatch):
    """The secret alphabet has '-'; the shape pattern stopped before a trailing '-' and the configured-token pass ran
    after it, so the log kept '[gizli]-'."""
    token = "123456789:" + "A" * 34 + "-"
    monkeypatch.setenv("BOT_TOKEN", token)
    assert _format(f"refused {token}").endswith("refused [gizli]")


def test_a_lowercase_encoded_odd_token_is_scrubbed(monkeypatch):
    odd = "tok:" + "Z" * 20
    monkeypatch.setenv("BOT_TOKEN", odd)
    assert "Z" * 20 not in _format(f"url /bot{odd.replace(':', '%3a')}/getMe")


def test_the_outbox_copy_scrubs_the_encoded_odd_token(monkeypatch):
    from core.infrastructure import outbox

    odd = "tok:" + "Z" * 20
    monkeypatch.setenv("BOT_TOKEN", odd)
    assert "Z" * 20 not in outbox.scrub(f"{odd.replace(':', '%3A')} and {odd.replace(':', '%3a')}")


# --- independent recheck 23.12.2026 (d70b1a8): the outbox order must not cut another secret open ----------------


def test_a_short_configured_id_inside_another_token_does_not_open_it(monkeypatch):
    """USER_ID cleaned first cut a piece out of an unconfigured token, so the shape pattern no longer saw it."""
    from core.infrastructure import outbox

    other = "123456789:" + "C" * 35
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    monkeypatch.setenv("USER_ID", "23456789")
    assert "C" * 35 not in outbox.scrub(f"other bot {other} seen")


def test_a_configured_monitoring_address_leaves_no_tail_of_a_longer_one(monkeypatch):
    from core.infrastructure import outbox

    monkeypatch.setenv("HC_REPORT_URL", "https://hc-ping.com/abc")
    assert "def" not in outbox.scrub("ping https://hc-ping.com/abcdef failed")


def test_the_outbox_copy_also_leaves_nothing_of_a_token_ending_in_a_dash(monkeypatch):
    from core.infrastructure import outbox

    token = "123456789:" + "A" * 34 + "-"
    monkeypatch.setenv("BOT_TOKEN", token)
    assert outbox.scrub(f"refused {token}").endswith("refused [gizli]")


# --- second recheck 23.12.2026 (3e89b96): no order at all; every match is found in the original text -------------

import pytest  # noqa: E402

KEYS = ("BOT_TOKEN", "CHAT_ID", "USER_ID", "HC_REPORT_URL", "HC_BOT_URL")
FULL = "123456789:" + "D" * 35


@pytest.fixture
def clean_env(monkeypatch):
    for key in KEYS:
        monkeypatch.delenv(key, raising=False)
    return monkeypatch


def test_a_configured_token_that_is_only_part_of_a_longer_token_does_not_open_it(clean_env):
    """BOT_TOKEN set to the bot id alone: cleaned first, it hid the full token from its pattern."""
    from core.infrastructure import outbox

    clean_env.setenv("BOT_TOKEN", "123456789")
    assert "D" * 10 not in outbox.scrub(f"refused {FULL} here")
    assert "D" * 10 not in _format(f"refused {FULL} here")


def test_an_unconfigured_token_ending_in_a_dash_leaves_nothing_behind(clean_env):
    token = "987654321:" + "E" * 34 + "-"
    assert scrub_secrets(f"other {token} seen") == "other [gizli] seen"


def test_a_secret_glued_to_a_configured_address_does_not_hide_it(clean_env):
    from core.infrastructure import outbox

    clean_env.setenv("HC_BOT_URL", "https://ping.example.org/abc-uuid-123")
    out = outbox.scrub(f"{FULL}https://ping.example.org/abc-uuid-123 failed")
    assert "abc-uuid" not in out and "D" * 10 not in out


def test_an_id_inside_a_configured_address_does_not_open_it(clean_env):
    from core.infrastructure import outbox

    clean_env.setenv("USER_ID", "4455667788")
    clean_env.setenv("HC_REPORT_URL", "https://ping.example.org/x4455667788yz-secret")
    assert "yz-secret" not in outbox.scrub("ping https://ping.example.org/x4455667788yz-secret failed")


def test_a_chat_id_inside_another_token_does_not_open_it(clean_env):
    from core.infrastructure import outbox

    clean_env.setenv("CHAT_ID", "23456789")
    assert "D" * 10 not in outbox.scrub(f"other {FULL} seen")


def test_a_monitoring_address_that_prefixes_another_leaves_no_tail(clean_env):
    from core.infrastructure import outbox

    clean_env.setenv("HC_BOT_URL", "https://hc-ping.com/abc")
    assert "def" not in outbox.scrub("ping https://hc-ping.com/abcdef failed")


@pytest.mark.parametrize("key", KEYS)
def test_every_configured_value_is_scrubbed_in_the_outbox_copy(clean_env, key):
    from core.infrastructure import outbox

    value = "cfg-" + key.lower() + "-value-77"
    clean_env.setenv(key, value)
    assert value not in outbox.scrub(f"text {value} text")
