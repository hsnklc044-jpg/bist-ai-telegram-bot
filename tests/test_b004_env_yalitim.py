"""Denetim 28.11.2026, B-004: run in the install folder, the test suite must not pick up the real .env (BOT_TOKEN,
CHAT_ID, BACKUP_DIR...): one test that forgets a patch could then message the real chat or write to the real backup
folder. core.infrastructure.settings calls load_dotenv(ROOT_DIR / ".env"), which never overwrites a variable that is
already set, so tests/conftest.py sets these keys to "" before any core import. An empty value reads as a missing
one, so every run is the CI one (CI has no .env). Written before the fix: red first."""

import os
from unittest import mock

import dotenv

from core import backup
from core.config.paths import DATA_DIR
from core.infrastructure import settings

KEYS = ("BOT_TOKEN", "CHAT_ID", "USER_ID", "HC_REPORT_URL", "HC_BOT_URL", "BACKUP_DIR", "DAILY_REPORT_AT",
        "QUANTBIST_PRICE_SOURCE_KEY")


def test_conftest_blanks_the_secret_and_live_path_keys():
    assert {key: os.environ.get(key) for key in KEYS} == dict.fromkeys(KEYS, "")


def test_a_dotenv_file_cannot_bring_its_values_into_the_test_run(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(f"BOT_TOKEN=123:ABC\nCHAT_ID=987654321\nBACKUP_DIR={tmp_path / 'gercek_yedek'}\n",
                        encoding="utf-8")
    with mock.patch.dict(os.environ):  # put back as it was, also when red
        dotenv.load_dotenv(env_file)  # what settings.py does with the install folder's .env
        got = {"BOT_TOKEN": os.environ["BOT_TOKEN"], "bot_token": settings.load_settings().bot_token,
               "chat_id": settings.load_settings().chat_id, "backup_dir": backup.backup_dir()}
    assert got == {"BOT_TOKEN": "", "bot_token": "", "chat_id": 0, "backup_dir": DATA_DIR / "backups"}
    assert (settings.settings.bot_token, settings.settings.chat_id) == ("", 0)  # nor the settings made at import


def test_an_empty_value_reads_as_a_missing_one(monkeypatch):
    """Why "" is safe: every reader treats it as unset (a guard for the fix, green before it too)."""

    from bot import scheduler
    from core.infrastructure import ping
    from core.market import sources

    monkeypatch.setitem(sources.REGISTRY, "deneme", lambda key: f"kaynak {key}")

    def readings():
        s = settings.load_settings()
        return (s.bot_token, s.chat_id, s.user_id, ping.address(ping.REPORT_ENV), ping.address(ping.BOT_ENV),
                backup.backup_dir(), scheduler.report_time(),
                sources.configured({**os.environ, sources.NAME_ENV: "deneme"}))

    for key in KEYS:
        monkeypatch.setenv(key, "")
    blank = readings()
    for key in KEYS:
        monkeypatch.delenv(key)
    assert readings() == blank == ("", 0, 0, "", "", DATA_DIR / "backups", None, None)
