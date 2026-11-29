"""Second eye on S67 (29.11.2026), S69: the token pattern began with a word boundary, so a token written right after
"bot" without the api.telegram.org/bot prefix (file download address, address with a port, urllib3 text) stayed in
the log line. Fake token, no network. Written before the fix: red first."""

import pytest

from core.infrastructure.outbox import scrub_secrets
from core.reports.verify import redact

FAKE = "123456789:" + "A" * 35


@pytest.mark.parametrize("line", [
    f"GET https://api.telegram.org/file/bot{FAKE}/documents/a.pdf",
    f"Max retries exceeded with url: /bot{FAKE}/sendMessage",
    f'https://api.telegram.org:443 "POST /bot{FAKE}/sendMessage HTTP/1.1" 200',
    f"https://api.telegram.org:443/bot{FAKE}/getMe",
])
def test_a_token_glued_to_bot_is_not_written(line):
    out = scrub_secrets(line)

    assert "A" * 35 not in out
    assert "[gizli]" in out


@pytest.mark.parametrize("line", [
    "2026-11-29 07:12:08,123 | INFO | core | sha256:" + "a" * 64,
    "commit 0da17b939f95ec56aee3823c801702cd6946a524 12345:" + "b" * 40,
])
def test_an_ordinary_line_is_left_as_it_is(line):
    assert scrub_secrets(line) == line


def test_the_verify_report_removes_a_glued_token_too():
    out = redact(f"url: /bot{FAKE}/sendMessage", secrets={})  # {}: nothing is read from .env

    assert "A" * 35 not in out and "[BOT_TOKEN]" in out
