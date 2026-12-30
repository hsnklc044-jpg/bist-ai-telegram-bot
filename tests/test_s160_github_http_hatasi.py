"""KUSURLAR S160 (08.12.2026; merkez K-118): the updater read GitHub's HTTP errors as "no network".

with_network caught OSError; urllib's HTTPError is a URLError, which is an OSError. B-039 took 403 and 429 out
(quota or refusal, asked once). Any other answer GitHub gave (401, 404, 5xx) was still asked four times over
3.5 minutes and ended "BAĞLANTI YOK", a quiet outcome: if the repository were made private or renamed (the API then
answers 404), the updates would stop without a word to the owner.

Now an HTTP error other than 403/429 is a named outcome, "GITHUB HATASI <code>", logged and sent to the owner once
while it lasts (the same path as B-039's refusals, S75): 401 and 404 at once, never asked again in the run; 5xx is
a server error, so it is waited for like a network error first (30, 60, 120 s) and named only if it lasts. A real
DNS or connection error still waits quietly as before. 403/429 stay B-039's. Written before the fix: red first."""

import email.message
import importlib.util
import json
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("guncelle_s160", ROOT / "scripts" / "guncelle.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

SHA = "a" * 40


def http_error(code: int, reason: str = "Not Found") -> urllib.error.HTTPError:
    hdrs = email.message.Message()
    hdrs["x-ratelimit-remaining"] = "57"  # GitHub sends its quota headers with every answer; this is not a quota
    return urllib.error.HTTPError(g.API, code, reason, hdrs, None)


def asking(*answers):
    """A GitHub request that gives `answers` in turn (an exception is raised); `calls` counts the requests."""
    calls, queue = [], list(answers)

    def latest():
        calls.append(1)
        answer = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(answer, Exception):
            raise answer
        return answer

    return latest, calls


@pytest.mark.parametrize("code", [401, 404])
def test_401_and_404_are_a_github_error_at_once_not_no_network(code):
    latest, calls = asking(http_error(code))
    waits = []

    with pytest.raises(g.GitHubError) as error:
        g.with_network(latest, sleep=waits.append)

    assert error.value.code == code
    assert calls == [1] and waits == []  # GitHub answered: asked once, no 3.5-minute wait


def test_a_5xx_is_waited_for_like_the_network_and_named_if_it_lasts():
    latest, calls = asking(http_error(502, "Bad Gateway"))
    waits = []

    with pytest.raises(g.GitHubError) as error:
        g.with_network(latest, sleep=waits.append)

    assert error.value.code == 502
    assert waits == list(g.NETWORK_WAITS) and len(calls) == len(g.NETWORK_WAITS) + 1


def test_a_5xx_that_passes_is_only_a_wait():
    latest, calls = asking(http_error(503, "Service Unavailable"), SHA)
    waits = []

    assert g.with_network(latest, sleep=waits.append) == SHA
    assert waits == [g.NETWORK_WAITS[0]]


def test_403_and_429_stay_b039s():
    for code in (403, 429):
        latest, _ = asking(http_error(code, "Forbidden"))
        with pytest.raises(g.GitHubRefused) as refused:
            g.with_network(latest, sleep=lambda s: None)
        assert not isinstance(refused.value, g.GitHubError)


def test_a_dns_error_still_waits_quietly():
    latest, calls = asking(urllib.error.URLError("[Errno 11001] getaddrinfo failed"))
    waits = []

    with pytest.raises(g.NoNetwork):
        g.with_network(latest, sleep=waits.append)

    assert waits == list(g.NETWORK_WAITS)


class Updater:
    """Hourly runs (--no-restart) that only ask GitHub's API; each run's answer is given to hours(). A successful
    answer names the installed version, so it ends quietly "GÜNCEL". urlopen is replaced, waits are recorded."""

    def __init__(self, tmp: Path, monkeypatch):
        self.answer, self.notified, self.waits = None, [], []
        project = tmp / "proj"
        (project / "core").mkdir(parents=True)
        (project / "core" / "__init__.py").write_text('__version__ = "1.0.0"\n', encoding="utf-8")
        monkeypatch.setattr(g, "PROJECT", project)
        monkeypatch.setattr(g, "HOME", tmp)
        monkeypatch.setattr(g, "AUTO", tmp / "otomasyon")
        monkeypatch.setattr(g, "closed_hour", lambda now, start=True: None)  # S140: the real clock never decides
        monkeypatch.setattr(g, "notify", self.notify)
        monkeypatch.setattr(urllib.request, "urlopen", self.urlopen)
        real = g.with_network
        monkeypatch.setattr(g, "with_network", lambda fn, sleep=None: real(fn, sleep=self.waits.append))

    def urlopen(self, request, timeout):
        if isinstance(self.answer, Exception):
            raise self.answer
        url = request.full_url
        body = (json.dumps({"workflow_runs": [{"head_sha": SHA, "head_branch": g.BRANCH, "conclusion": "success"}]})
                if url.startswith(g.API) else '__version__ = "1.0.0"\n')

        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def read(self):
                return body.encode()

        return Response()

    def notify(self, summary: str) -> bool:
        self.notified.append(summary)
        return True

    def hours(self, capsys, *answers) -> list[str]:
        told = []
        for answer in answers:
            self.answer = answer
            g._main(["--no-restart"])
            told.append(capsys.readouterr().out.split("ÖZET: ")[-1].strip())
        return told


def test_a_404_is_named_logged_and_told_once_while_it_lasts(tmp_path, monkeypatch, capsys):
    u = Updater(tmp_path, monkeypatch)

    told = u.hours(capsys, http_error(404), http_error(404))

    assert all(s.startswith("GITHUB HATASI 404") for s in told)
    assert "HTTP 404" in told[0] and "v1.0.0" in told[0] and "BAĞLANTI YOK" not in told[0]
    assert g.should_notify(told[0])
    assert u.notified == told[:1]  # told once while it lasts (S75's path)
    assert u.waits == []
    assert any("GitHub HTTP 404" in line for line in g.LOG)  # in the run's log


def test_a_401_after_a_404_is_news(tmp_path, monkeypatch, capsys):
    u = Updater(tmp_path, monkeypatch)

    u.hours(capsys, http_error(404), http_error(401, "Unauthorized"))

    assert [s.split(":")[0] for s in u.notified] == ["GITHUB HATASI 404", "GITHUB HATASI 401"]


def test_a_lasting_5xx_is_named_and_told_once(tmp_path, monkeypatch, capsys):
    u = Updater(tmp_path, monkeypatch)

    told = u.hours(capsys, http_error(503, "Service Unavailable"), http_error(503, "Service Unavailable"))

    assert all(s.startswith("GITHUB HATASI 503") for s in told)
    assert len(u.notified) == 1
    assert u.waits == list(g.NETWORK_WAITS) * 2  # waited for in each run, as a network error is


def test_once_github_answers_the_next_error_is_news_again(tmp_path, monkeypatch, capsys):
    u = Updater(tmp_path, monkeypatch)

    told = u.hours(capsys, http_error(404), None, http_error(404))

    assert told[1].startswith("GÜNCEL")
    assert len(u.notified) == 2


def test_a_dns_error_still_ends_quietly(tmp_path, monkeypatch, capsys):
    u = Updater(tmp_path, monkeypatch)

    told = u.hours(capsys, urllib.error.URLError("[Errno 11001] getaddrinfo failed"))

    assert told[0].startswith("BAĞLANTI YOK")
    assert u.notified == []
    assert u.waits == list(g.NETWORK_WAITS)
