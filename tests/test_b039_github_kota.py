"""Audit B-039 (KARARLAR 16 (2), 29.11.2026): a GitHub 403 or 429 answer is not "no network".

guncelle_20261121-2140.log: the API quota for unauthenticated requests (60 an hour per address; the gate,
durum.py and the sessions ask the same API) was used up and GitHub answered HTTP 403. with_network took the
HTTPError for a network error (HTTPError is a URLError, which is an OSError): it asked three more times
(30, 60, 120 s), ended "BAĞLANTI YOK" (a quiet outcome, so the owner heard nothing) and the install slipped
an hour. GitHub's REST API docs (read 29.11.2026): over a rate limit the answer is 403 or 429 with
x-ratelimit-remaining 0; do not retry before x-ratelimit-reset (UTC epoch seconds) or, when present,
retry-after seconds; requests made while limited may get the integration banned. So a 403/429 is asked
once, named as a quota (or a refusal) in the log and in the summary, and the summary goes to Telegram.
"""

import email.message
import importlib.util
import urllib.error
from datetime import datetime
from pathlib import Path

import pytest

PATH = Path(__file__).resolve().parents[1] / "scripts" / "guncelle.py"
spec = importlib.util.spec_from_file_location("guncelle", PATH)
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

RESET = 1795800300  # x-ratelimit-reset, UTC epoch seconds


def http_error(code: int, **headers: str) -> urllib.error.HTTPError:
    hdrs = email.message.Message()
    for name, value in headers.items():
        hdrs[name.replace("_", "-")] = value
    return urllib.error.HTTPError(g.API, code, "rate limit exceeded", hdrs, None)


def asking(error):
    calls = []

    def latest():
        calls.append(1)
        raise error

    return latest, calls


def test_quota_403_is_asked_once_and_is_not_no_network():
    latest, calls = asking(http_error(403, x_ratelimit_remaining="0", x_ratelimit_reset=str(RESET)))
    waits = []

    with pytest.raises(g.GitHubRefused) as refused:
        g.with_network(latest, sleep=waits.append)

    assert calls == [1] and waits == []
    assert refused.value.code == 403 and refused.value.quota
    assert refused.value.reset == datetime.fromtimestamp(RESET)


def test_429_with_retry_after_is_a_quota_too():
    latest, calls = asking(http_error(429, retry_after="60"))

    with pytest.raises(g.GitHubRefused) as refused:
        g.with_network(latest, sleep=lambda s: None)

    assert calls == [1] and refused.value.quota and refused.value.retry_after == 60


def test_quota_summary_names_the_quota_and_reset_and_goes_to_telegram():
    summary = g.refused_summary(g.GitHubRefused(403, "0", datetime(2026, 11, 21, 22, 5), None), "0.99.120")

    assert summary.startswith("KOTA DOLU")
    assert "HTTP 403" in summary and "22:05" in summary and "v0.99.120" in summary
    assert "BAĞLANTI YOK" not in summary
    assert g.should_notify(summary)


def test_403_without_quota_headers_is_a_refusal_not_a_network_error():
    latest, calls = asking(http_error(403))

    with pytest.raises(g.GitHubRefused) as refused:
        g.with_network(latest, sleep=lambda s: None)
    summary = g.refused_summary(refused.value, "0.99.120")

    assert calls == [1] and not refused.value.quota
    assert summary.startswith("REDDEDİLDİ") and "HTTP 403" in summary
    assert g.should_notify(summary)


def test_no_network_is_still_retried_as_before():
    latest, calls = asking(urllib.error.URLError("getaddrinfo failed"))
    waits = []

    with pytest.raises(g.NoNetwork):
        g.with_network(latest, sleep=waits.append)

    assert waits == list(g.NETWORK_WAITS) and len(calls) == len(g.NETWORK_WAITS) + 1
