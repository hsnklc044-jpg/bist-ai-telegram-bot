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


# --- independent audit 23.12.2026 (claude/a5-2312 b52015c): no S4 message may be lost on a disk error ------------


def test_tonights_messages_survive_a_locked_file_and_a_failed_send(tmp_path, monkeypatch):
    """The first decision is made once (check writes its file first). With the waiting file locked it was sent but
    saved nowhere, so one failed send lost it for good. It now waits in a side file the next evening merges."""
    path = tmp_path / "s4_bekleyen_bildirim.json"
    path.write_text(json.dumps(["eski"]), encoding="utf-8")
    _unreadable(monkeypatch, path)

    assert s4_decision.pending(["yeni"], path) == ["yeni"]  # Telegram timed out: no mark_sent

    monkeypatch.undo()
    assert s4_decision.pending([], path) == ["eski", "yeni"]
    assert json.loads(path.read_text(encoding="utf-8")) == ["eski", "yeni"]


def test_a_message_sent_while_the_file_was_locked_is_not_sent_again(tmp_path, monkeypatch):
    path = tmp_path / "s4_bekleyen_bildirim.json"
    path.write_text(json.dumps(["eski"]), encoding="utf-8")
    _unreadable(monkeypatch, path)

    s4_decision.pending(["yeni"], path)
    s4_decision.mark_sent("yeni", path)

    monkeypatch.undo()
    assert s4_decision.pending([], path) == ["eski"]


def test_a_failed_write_in_pending_never_raises_and_the_message_comes_back(tmp_path, monkeypatch, caplog):
    """pending() raised on a locked rename (WinError 5/32); the scheduler then dropped every S4 message."""
    path = tmp_path / "s4_bekleyen_bildirim.json"
    path.write_text(json.dumps(["eski"]), encoding="utf-8")
    real = s4_decision._write

    def write(target, data):
        if target == path:
            raise PermissionError("in use")
        return real(target, data)

    monkeypatch.setattr(s4_decision, "_write", write)
    assert s4_decision.pending(["yeni"], path) == ["eski", "yeni"]
    assert [r.levelname for r in caplog.records].count("ERROR") == 1

    monkeypatch.undo()
    assert s4_decision.pending([], path) == ["eski", "yeni"]


def test_a_broken_file_set_aside_is_named_in_one_error_line(tmp_path, caplog):
    path = tmp_path / "s4_bekleyen_bildirim.json"
    path.write_text('["ilk karar", "S5 bild', encoding="utf-8")

    s4_decision.pending(["yeni"], path)

    errors = [r.getMessage() for r in caplog.records if r.levelname == "ERROR"]
    kept = list(tmp_path.glob("s4_bekleyen_bildirim.json.bozuk-*"))
    assert len(errors) == 1 and len(kept) == 1 and kept[0].name in errors[0]


# --- set_aside: the refused message is kept word for word, never lost -------------------------------------------


def test_a_refused_message_stays_waiting_when_its_side_file_cannot_be_written(tmp_path, monkeypatch):
    from pathlib import Path

    path = tmp_path / "s4_bekleyen_bildirim.json"
    path.write_text(json.dumps(["a", "b"]), encoding="utf-8")
    real = Path.write_text

    def write_text(self, *args, **kwargs):
        if ".reddedildi-" in self.name:
            raise PermissionError("folder read-only")
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", write_text)
    s4_decision.set_aside("a", RuntimeError("Bad Request: message is too long"), path)

    monkeypatch.undo()
    assert json.loads(path.read_text(encoding="utf-8")) == ["a", "b"]
    assert not list(tmp_path.glob("*.reddedildi-*"))


def test_two_messages_refused_in_the_same_second_keep_two_side_files_word_for_word(tmp_path):
    import datetime as dt
    from unittest import mock

    path = tmp_path / "s4_bekleyen_bildirim.json"
    first, second = "📏 ilk karar\nikinci satır", "🔔 S5 bildirimi"
    path.write_text(json.dumps([first, second]), encoding="utf-8")
    fixed = dt.datetime(2027, 1, 6, 21, 0, 5)
    with mock.patch("datetime.datetime") as clock:
        clock.now.return_value = fixed
        s4_decision.set_aside(first, RuntimeError("x"), path)
        s4_decision.set_aside(second, RuntimeError("x"), path)

    kept = sorted(tmp_path.glob("*.reddedildi-*"), key=lambda p: len(p.name))
    assert [p.read_text(encoding="utf-8") for p in kept] == [first, second]
    assert json.loads(path.read_text(encoding="utf-8")) == []


def test_set_aside_never_raises_when_the_list_cannot_be_rewritten(tmp_path, monkeypatch):
    path = tmp_path / "s4_bekleyen_bildirim.json"
    path.write_text(json.dumps(["a"]), encoding="utf-8")

    def disk_full(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(s4_decision, "_write", disk_full)
    s4_decision.set_aside("a", RuntimeError("x"), path)
    kept = list(tmp_path.glob("*.reddedildi-*"))
    assert len(kept) == 1 and kept[0].read_text(encoding="utf-8") == "a"


def test_pending_never_raises_when_no_file_can_be_written(tmp_path, monkeypatch):
    path = tmp_path / "s4_bekleyen_bildirim.json"
    path.write_text(json.dumps(["eski"]), encoding="utf-8")

    def disk_full(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(s4_decision, "_write", disk_full)
    assert s4_decision.pending(["yeni"], path) == ["eski", "yeni"]  # tonight they still go


def test_a_half_written_side_file_is_not_read_as_a_side_file(tmp_path):
    path = tmp_path / "s4_bekleyen_bildirim.json"
    (tmp_path / "s4_bekleyen_bildirim.json.ek-20270106-210005.tmp").write_text('["yarim"]', encoding="utf-8")
    assert s4_decision.pending([], path) == []
