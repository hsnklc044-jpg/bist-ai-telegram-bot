"""KUSURLAR S75 (30.11.2026, a side effect of B-039): while GitHub keeps answering 403/429, every hourly run sent the
same "KOTA DOLU" or "REDDEDİLDİ" summary to Telegram again (bildir.py sends directly; B-061's quieting covers only a
release whose trial copy failed). Before B-039 the same state was quiet ("BAĞLANTI YOK").

Now the kind of refusal the owner was told is remembered next to the lock and logs: the same kind is told once while
it lasts, a different kind is told, and once GitHub answers again the next refusal is news again. A run without an
answer (no network) does not end it. A refusal whose message could not be sent is not remembered, so the next hour
tries again. Written before the fix: red first."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("guncelle_s75", ROOT / "scripts" / "guncelle.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)

SHA = "a" * 40


def quota():
    return g.GitHubRefused(429, "0", None, 60)


def refusal():
    return g.GitHubRefused(403, None, None, None)


class Updater:
    """Hourly runs that only ask GitHub; each run's answer is given to hour(). GitHub's newest green release is the
    installed one, so an answer ends quietly with "GÜNCEL". The folders are temporary."""

    def __init__(self, tmp: Path, monkeypatch, delivered: bool = True):
        self.answer = None
        self.notified, self.delivered = [], delivered
        project = tmp / "proj"
        (project / "core").mkdir(parents=True)
        (project / "core" / "__init__.py").write_text('__version__ = "1.0.0"\n', encoding="utf-8")
        monkeypatch.setattr(g, "PROJECT", project)
        monkeypatch.setattr(g, "HOME", tmp)
        monkeypatch.setattr(g, "AUTO", tmp / "otomasyon")
        monkeypatch.setattr(g, "closed_hour", lambda now, start=True: None)  # S140: the real clock never decides
        monkeypatch.setattr(g, "with_network", self.ask)
        monkeypatch.setattr(g, "fetch", lambda url: b'__version__ = "1.0.0"\n')
        monkeypatch.setattr(g, "notify", self.notify)

    def ask(self, fn, sleep=None):
        if isinstance(self.answer, Exception):
            raise self.answer
        return SHA

    def notify(self, summary: str) -> bool:
        self.notified.append(summary)
        return self.delivered

    def hours(self, *answers) -> list[str]:
        for answer in answers:
            self.answer = answer
            g._main(["--no-restart"])
        return [s.split(":")[0] for s in self.notified]


def test_the_same_quota_refusal_hour_after_hour_is_told_once(tmp_path, monkeypatch):
    assert Updater(tmp_path, monkeypatch).hours(quota(), quota(), quota()) == ["KOTA DOLU"]


def test_the_same_plain_refusal_is_told_once_and_a_different_kind_is_told(tmp_path, monkeypatch):
    told = Updater(tmp_path, monkeypatch).hours(refusal(), refusal(), quota(), quota())
    assert told == ["REDDEDİLDİ", "KOTA DOLU"]


def test_once_github_answers_the_next_refusal_is_news_again(tmp_path, monkeypatch):
    # the answer in between ends quietly ("GÜNCEL") and ends the refusal
    assert Updater(tmp_path, monkeypatch).hours(quota(), None, quota()) == ["KOTA DOLU", "KOTA DOLU"]


def test_a_run_without_network_does_not_end_the_refusal(tmp_path, monkeypatch):
    assert Updater(tmp_path, monkeypatch).hours(quota(), g.NoNetwork("x"), quota()) == ["KOTA DOLU"]


def test_a_refusal_whose_message_was_not_sent_is_tried_again_next_hour(tmp_path, monkeypatch):
    told = Updater(tmp_path, monkeypatch, delivered=False).hours(quota(), quota())
    assert told == ["KOTA DOLU", "KOTA DOLU"]
