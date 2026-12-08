"""S139 (08.12.2026): the updater's Telegram notices went into logs/telegram_giden.jsonl as "günlük rapor".

guncelle.py runs scripts/bildir.py after each install; bildir.py called send_telegram without `source=`, so the
daily report's default was recorded (the "günlük rapor" lines 1-2 s after each KURULDU line, 04.12-07.12). The
updater has its own source in core.infrastructure.outbox.SOURCES: "güncelleyici". Written before the fix: red first.
"""

import importlib.util
import json
from pathlib import Path
from unittest import mock

import httpx

from core.infrastructure import outbox

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "bildir.py"
CONFIG = mock.Mock(bot_token="SAHTE-TOKEN", chat_id=42)
UPDATER = "güncelleyici"


def load_bildir():
    spec = importlib.util.spec_from_file_location("bildir_s139", SCRIPT)
    bildir = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bildir)
    return bildir


def test_bildir_passes_the_updater_source_to_the_sender():
    bildir = load_bildir()
    calls = []

    def fake_send(text, token, chat_id, **kwargs):
        calls.append(kwargs)

    with mock.patch.object(bildir, "send_telegram", fake_send), \
            mock.patch.object(bildir, "require_bot_settings", return_value=CONFIG):
        assert bildir.main(["güncelleme özeti"]) == 0

    assert len(calls) == 1
    assert calls[0].get("source") == UPDATER
    assert UPDATER in outbox.SOURCES


def test_the_updater_notice_is_recorded_as_guncelleyici():
    bildir = load_bildir()

    def post(url, **kwargs):  # Telegram took it; nothing leaves the test
        return httpx.Response(200, json={"ok": True}, request=httpx.Request("POST", url))

    with mock.patch("httpx.post", post), \
            mock.patch.object(bildir, "require_bot_settings", return_value=CONFIG):
        assert bildir.main(["güncelleme özeti"]) == 0

    rows = [json.loads(line) for line in outbox.OUTBOX_FILE.read_text(encoding="utf-8").splitlines()]
    assert [(r["kaynak"], r["sonuc"]) for r in rows] == [(UPDATER, "gönderildi")]
    assert "güncelleme özeti" in rows[0]["metin"]
