"""S169 A5 (independent read 10.12.2026): the S4 messages waiting for Telegram (logs/s4_bekleyen_bildirim.json).

A broken file was read as an empty list and the next evening wrote over it, so the waiting messages were lost
without a trace; mark_sent could raise out of the evening's send loop and hold back the messages after it.
Written before the fix: red first. No network."""

from __future__ import annotations

import json

import pytest

from core.reports import s4_decision


def test_a_broken_waiting_file_is_kept_aside_not_overwritten(tmp_path):
    path = tmp_path / "s4_bekleyen_bildirim.json"
    path.write_text('["ilk karar", "S5 bild', encoding="utf-8")  # cut mid-write

    out = s4_decision.pending(["yeni"], path)

    assert out == ["yeni"]
    kept = list(tmp_path.glob("s4_bekleyen_bildirim.json.bozuk*"))
    assert len(kept) == 1
    assert kept[0].read_text(encoding="utf-8") == '["ilk karar", "S5 bild'
    assert json.loads(path.read_text(encoding="utf-8")) == ["yeni"]


def test_a_good_waiting_file_still_keeps_order_and_skips_repeats(tmp_path):
    path = tmp_path / "s4_bekleyen_bildirim.json"
    path.write_text(json.dumps(["eski"]), encoding="utf-8")

    assert s4_decision.pending(["eski", "yeni"], path) == ["eski", "yeni"]
    assert not list(tmp_path.glob("*.bozuk*"))


def test_mark_sent_never_raises_out_of_the_send_loop(tmp_path, monkeypatch):
    path = tmp_path / "s4_bekleyen_bildirim.json"
    path.write_text(json.dumps(["a", "b"]), encoding="utf-8")

    def disk_full(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(s4_decision, "_write", disk_full)
    s4_decision.mark_sent("a", path)  # logged; the message stays waiting and goes again, never lost
    assert json.loads(path.read_text(encoding="utf-8")) == ["a", "b"]


# --- merkez 17.12 (A5 koşullu kabul, 1): a file that exists but cannot be read or set aside is never rewritten --

def _unreadable(monkeypatch, path):
    from pathlib import Path

    real = Path.read_text

    def read_text(self, *args, **kwargs):
        if self == path:
            raise PermissionError("locked by a backup or virus scanner")
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read_text)


def test_a_locked_waiting_file_is_left_alone_and_tonights_messages_still_go(tmp_path, monkeypatch, caplog):
    path = tmp_path / "s4_bekleyen_bildirim.json"
    path.write_text(json.dumps(["eski"]), encoding="utf-8")
    _unreadable(monkeypatch, path)

    assert s4_decision.pending(["yeni"], path) == ["yeni"]
    s4_decision.mark_sent("yeni", path)

    monkeypatch.undo()
    assert json.loads(path.read_text(encoding="utf-8")) == ["eski"]  # the waiting message survives
    assert [r.levelname for r in caplog.records].count("ERROR") == 1  # one line an evening (merkez 17.12)


def test_a_broken_file_that_cannot_be_set_aside_is_not_overwritten(tmp_path, monkeypatch):
    from pathlib import Path

    path = tmp_path / "s4_bekleyen_bildirim.json"
    path.write_text('["ilk karar", "S5 bild', encoding="utf-8")
    real = Path.replace

    def replace(self, target):
        if self == path:
            raise PermissionError("in use")
        return real(self, target)

    monkeypatch.setattr(Path, "replace", replace)

    assert s4_decision.pending(["yeni"], path) == ["yeni"]
    assert path.read_text(encoding="utf-8") == '["ilk karar", "S5 bild'


# --- independent read 17.12 (remote session): valid JSON of the wrong shape is a broken file too -------------


@pytest.mark.parametrize("content", ['{"a": 1}', "[1, 2]", '["ok", 3]', "null", '"text"'])
def test_a_waiting_file_of_the_wrong_shape_is_kept_aside(tmp_path, content):
    """A dict raised TypeError out of pending(); a list of numbers would have been sent as messages."""
    path = tmp_path / "s4_bekleyen_bildirim.json"
    path.write_text(content, encoding="utf-8")

    assert s4_decision.pending(["yeni"], path) == ["yeni"]

    kept = list(tmp_path.glob("s4_bekleyen_bildirim.json.bozuk*"))
    assert len(kept) == 1 and kept[0].read_text(encoding="utf-8") == content
    assert json.loads(path.read_text(encoding="utf-8")) == ["yeni"]
