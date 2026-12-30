"""S224: JSON leaves U+2028, U+2029 and U+0085 as they are, and str.splitlines() ends a line there. The archive cut such
a message into two lines that can no longer be read, in the only copy there is."""

import json
from datetime import datetime, timedelta

import pytest

from core.infrastructure import outbox
from core.market.calendar import ISTANBUL

NOW = datetime(2026, 12, 30, 21, 0, tzinfo=ISTANBUL)


@pytest.mark.parametrize("code", [0x2028, 0x2029, 0x85])
def test_the_archive_keeps_a_message_with_a_line_separator_whole(tmp_path, code):
    path = tmp_path / "telegram_giden.jsonl"
    text = f"bir{chr(code)}iki"
    outbox.record("bot", text, True, NOW - timedelta(days=40), path, archive=False)
    outbox.record("bot", text, True, NOW, path, archive=False)

    assert outbox.archive(NOW, path) == 1

    for file in (path, tmp_path / "telegram_giden_2026-11.jsonl"):
        lines = [line for line in file.read_text(encoding="utf-8").split("\n") if line]
        assert [json.loads(line)["metin"] for line in lines] == [text]
