"""Denetim 28.11.2026, B-003: a Telegram 4xx (wrong, revoked or blocked token, unknown chat) must not carry the bot
token into an error text, quantbist.log, the daily log, logs/runs.csv (and so every backup) or the failure notice in
the owner's chat. httpx 0.28's HTTPStatusError text holds the request URL, and the Bot API URL holds the token.
A 4xx stays final (not retried). Written before the fix: red first."""

import importlib.util
import traceback
from pathlib import Path
from unittest import mock

import httpx
import pytest

from core.reports import daily, runs

TOKEN = "SAHTE-TOKEN"
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "bildir.py"
CONFIG = mock.Mock(bot_token=TOKEN, chat_id=42)
FAILURES = ["telegram 401", "address in an error text"]


def refused(url, json=None, timeout=None):
    """Telegram's answer to a revoked token: 401 with its own description."""

    return httpx.Response(401, json={"ok": False, "error_code": 401, "description": "Unauthorized"},
                          request=httpx.Request("POST", url))


def fake_post(failure, sent):
    """Records every text. Telegram refuses every send (401); or the first send fails with a library error that
    names the address (scrub's job) and the sends after it go out."""

    def post(url, json=None, timeout=None):
        sent.append(json["text"])
        if failure == "telegram 401":
            return refused(url)
        if len(sent) == 1:
            raise RuntimeError(f"istek gönderilemedi: {url}")
        return httpx.Response(200, json={"ok": True}, request=httpx.Request("POST", url))

    return post


def as_a_script(main, argv) -> int:
    """What the updater gets from `python bildir.py`: an uncaught error prints its traceback and exits with 1."""

    try:
        return main(argv)
    except Exception:  # noqa: BLE001 - the interpreter's own behaviour for an uncaught error
        traceback.print_exc()
        return 1


def test_a_refused_send_gives_the_status_and_reason_but_not_the_token():
    calls = []

    def post(url, json=None, timeout=None):
        calls.append(url)
        return refused(url)

    with pytest.raises(Exception) as caught:
        daily.send_telegram("rapor", TOKEN, 42, post=post, sleep=lambda s: pytest.fail("a 4xx was retried"))
    assert TOKEN not in "".join(traceback.format_exception(caught.value))
    assert str(caught.value) == "Telegram HTTP 401: Unauthorized"
    assert len(calls) == 1  # still final: a 4xx is not retried


def test_without_a_telegram_reason_the_status_alone():
    def post(url, json=None, timeout=None):
        return httpx.Response(404, text="<html>yok</html>", request=httpx.Request("POST", url))

    with pytest.raises(Exception) as caught:
        daily.send_telegram("rapor", TOKEN, 42, post=post, sleep=lambda s: pytest.fail("a 4xx was retried"))
    assert str(caught.value) == "Telegram HTTP 404"


@pytest.mark.parametrize("failure", FAILURES)
def test_a_failed_report_leaves_no_token_in_logs_runs_or_the_notice(failure, tmp_path, caplog, capsys):
    sent = []
    with mock.patch("httpx.post", fake_post(failure, sent)), \
            mock.patch.object(daily, "_run", side_effect=lambda args: daily.send_telegram("rapor", TOKEN, 42)), \
            mock.patch("core.infrastructure.settings.require_bot_settings", return_value=CONFIG):
        assert daily.main(["--send", "--no-update", "--log-dir", str(tmp_path / "logs")]) == 1

    assert len(sent) == 2 and "günlük rapor hazırlanamadı" in sent[1]  # the report, then the failure notice
    places = {"bildirim": sent[1], "caplog": caplog.text, "stderr": capsys.readouterr().err,
              "runs.csv": runs.RUNS_FILE.read_text(encoding="utf-8"),
              "daily log": next((tmp_path / "logs").glob("daily_*.log")).read_text(encoding="utf-8")}
    assert [where for where, text in places.items() if TOKEN in text] == []
    assert "failed" in places["runs.csv"]


@pytest.mark.parametrize("failure", FAILURES)
def test_bildir_says_it_failed_without_the_token(failure, capsys):
    spec = importlib.util.spec_from_file_location("bildir_b003", SCRIPT)
    bildir = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bildir)
    sent = []
    with mock.patch("httpx.post", fake_post(failure, sent)), \
            mock.patch.object(bildir, "require_bot_settings", return_value=CONFIG):
        code = as_a_script(bildir.main, ["güncelleme özeti"])

    out, err = capsys.readouterr()
    assert code == 1
    assert "güncelleme özeti" in out and err.strip()  # the text and the failure still reach the updater's log
    assert TOKEN not in out + err
